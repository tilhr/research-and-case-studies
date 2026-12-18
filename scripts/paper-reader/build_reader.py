"""Deterministic Markdown-to-reader build. No network; source entries are explicitly pinned."""
import base64
import hashlib
import re
import subprocess
import sys
from pathlib import Path, PurePosixPath
from urllib.parse import quote, unquote, urlsplit
from lxml import etree, html as H

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from code_viewer import enhance_code
from build_field import SUBTITLES, render_field, narration_routes
REPO = ROOT.parents[1]
BASE = 'https://github.com/tilhr/research-and-case-studies'
SITE = 'https://tilhr.github.io/research-and-case-studies/'
PAPERS = (
    'before-the-alarm.md', 'proof-before-action.md', 'the-current-state-of-rsa.md',
    'evidence-before-execution.md', 'what-fails-beyond-the-breach.md',
)
DESCRIPTIONS = {
    'before-the-alarm.md': 'Assess whether reliability warnings leave operators enough time to decide, act, and verify before a defined harmful outcome.',
    'proof-before-action.md': 'Explore a synthetic release workflow that separates what a check proved, who approved the action, and what actually happened.',
    'the-current-state-of-rsa.md': 'Review evidence on RSA-2048, distinguish practical breaks from research estimates, and examine the transition to post-quantum cryptography.',
    'evidence-before-execution.md': 'Compare three synthetic approval designs for infrastructure automation under stale evidence, revocation, replay, and verifier compromise.',
    'what-fails-beyond-the-breach.md': 'Compare two cyber incident collection streams to see how their methods can produce opposite trends in disruptive records.',
}
ASSET = 'beyond-the-breach-trends.svg'
ASSETS = 'reader-assets'
READERS = ('reader', 'reader-field')
OUTLINE = {'h2', 'h3'}
STATIC_TAGS = set(('h1 h2 h3 h4 h5 h6 p div span hr br ul ol li blockquote em strong del s sup sub code pre '
                   'a img table thead tbody tfoot tr th td details summary dl dt dd kbd').split())
SVG_NS = 'http://www.w3.org/2000/svg'

def require(test, message):
    if not test:
        raise ValueError(message)

def git(*args):
    return subprocess.run(['git', '-C', str(REPO), *args], capture_output=True,
                          check=True, timeout=12).stdout

def revision():
    rev = git('rev-parse', 'HEAD').decode('ascii').strip()
    require(bool(re.fullmatch(r'[0-9a-f]{40}', rev)), 'Invalid Git revision')
    return rev

def read_source(name, rev):
    require(name in (*PAPERS, ASSET), 'Source is not allowlisted')
    mode = git('ls-tree', rev, '--', name).split()
    require(bool(mode) and mode[0] == b'100644' and mode[1] == b'blob', 'Expected a regular tracked source file')
    data = git('show', rev + ':' + name)
    require(len(data) <= 512_000, 'Source exceeds size bound')
    require((REPO / name).read_bytes() == data, 'Source does not match the checkout: ' + name)
    return data

def parse(data):
    result = subprocess.run(['pandoc', '-f', 'gfm', '-t', 'html5', '--no-highlight', '--preserve-tabs'],
                            input=data, capture_output=True, check=True, timeout=12)
    return H.fragment_fromstring(result.stdout.decode(), create_parent='div')

def github_file(path, rev, fragment=''):
    return BASE + '/blob/' + rev + '/' + quote(path, safe='/') + fragment

def map_link(href, rev):
    require(not any(ord(c) < 32 for c in href) and '\\' not in href, 'Unsafe link')
    parts = urlsplit(href)
    if parts.scheme:
        require(parts.scheme == 'https' and bool(parts.hostname) and not parts.username and not parts.password,
                'Only HTTPS citation links are supported')
        return href
    require(not parts.netloc and not parts.query and not parts.path.startswith('/'), 'Unsupported relative URL')
    suffix = '#' + quote(unquote(parts.fragment), safe='-_.~') if parts.fragment else ''
    if not parts.path:
        return suffix
    p = unquote(parts.path)
    decoded = PurePosixPath(p)
    require('..' not in decoded.parts and not decoded.is_absolute(), 'Link leaves source repository')
    if p in PAPERS:
        return '../' + decoded.stem + '/' + suffix
    if p == 'README.md' and parts.fragment == 'published-research':
        return '../../overview/'
    return github_file(p, rev, suffix)

def svg_asset(rev):
    data = read_source(ASSET, rev)
    require(not re.search(rb'<!|<\?', data), 'SVG declarations not allowed')
    tree = etree.fromstring(data, parser=etree.XMLParser(resolve_entities=False, no_network=True))
    safe_tags = set('svg title desc g rect path text circle'.split())
    safe_attrs = set('xmlns width height viewBox role aria-labelledby id x y rx ry fill stroke stroke-width stroke-dasharray stroke-linecap d cx cy r transform font-size font-weight font-family text-anchor opacity'.split())
    for node in tree.iter():
        q = etree.QName(node)
        require(q.namespace == SVG_NS and q.localname in safe_tags, 'Unapproved SVG tag')
        for key, value in node.attrib.items():
            require(key in safe_attrs and not re.search(r'url\s*\(|javascript:', value, re.I), 'Unapproved SVG attribute')
    return data

def cleaned(doc, rev):
    ids = set()
    original_text = doc.text_content()
    for node in list(doc.iterdescendants()):
        tag = node.tag
        require(isinstance(tag, str) and tag in STATIC_TAGS, 'Unapproved Markdown element: ' + str(tag))
        attrs = dict(node.attrib)
        node.attrib.clear()
        if tag in ('h1','h2','h3','h4','h5','h6'):
            ident = attrs.get('id', '')
            require(bool(ident) and ident not in ids and not re.search(r'\s', ident), 'Missing or duplicate heading ID')
            ids.add(ident); node.set('id', ident)
        if tag == 'a':
            node.set('href', map_link(attrs.get('href', ''), rev))
            if 'title' in attrs: node.set('title', attrs['title'])
        if tag == 'img':
            require(attrs.get('src') == ASSET and attrs.get('alt', '').strip(), 'Unapproved image')
            node.set('src', '../../' + ASSETS + '/' + ASSET)
            node.set('alt', attrs['alt']); node.set('width', '900'); node.set('height', '460')
        if tag == 'ol' and attrs.get('start', '').isdigit():
            node.set('start', attrs['start'])
        if tag == 'details':
            node.set('open','open')
        if tag in ('th','td'):
            if tag == 'th': node.set('scope','col')
            alignment = re.search(r'text-align:\s*(left|right|center)', attrs.get('style',''))
            if alignment: node.set('class','align-'+alignment[1])
        if tag == 'table':
            wrap = H.Element('div', {'class':'table-scroll','role':'region','tabindex':'0','aria-label':'Data table; scroll sideways if needed'})
            parent = node.getparent()
            parent.replace(node, wrap); wrap.append(node)
    for node in doc.xpath('.//table'):
        # Preserve native table markup; give label and prose columns room according to their content.
        rows = [row.xpath('./th | ./td') for row in node.xpath('./thead/tr | ./tbody/tr | ./tfoot/tr | ./tr')]
        if rows and len({len(row) for row in rows}) == 1:
            for j, col in enumerate(zip(*rows)):
                lengths = [len(' '.join(cell.text_content().split())) for cell in col]
                widest = max(lengths)
                cls = ('wide-label' if j == 0 and widest >= 35 else
                       'prose-cell' if widest >= 64 else
                       'short-cell' if widest <= 18 else 'regular-cell')
                for cell in col:
                    cell.set('data-col', cls)
    require(original_text == doc.text_content(), 'Reader changed paper text')
    for link in doc.xpath('.//a[starts-with(@href, "#")]'):
        require(unquote(link.get('href')[1:]) in ids, 'Unresolved section link: ' + link.get('href'))
    return doc

def element(node):
    return H.tostring(node, encoding='unicode', method='html', with_tail=False)

def render(name, rev, expected, reader):
    doc = parse(read_source(name, rev))
    hints = [(pre.get('class') or '').split(' ')[0] for pre in doc.xpath('.//pre[code]')]
    doc = cleaned(doc, rev)
    enhance_code(doc, hints)
    title = doc.xpath('./h1')
    require(len(title) == 1, 'Expected one document title')
    title_text = ' '.join(title[0].text_content().split())
    # A paper without prose before its abstract uses the abstract as its opening.
    heading_nodes = [n for n in doc if n.tag == 'h2']
    section_nodes = heading_nodes[1:] if name in SUBTITLES else heading_nodes
    if section_nodes and section_nodes[0].get('id') == 'abstract':
        first = section_nodes[0]
        prefix = list(doc)[:list(doc).index(first)]
        metadata_count = 4 if name in SUBTITLES else 3
        prefix = prefix[metadata_count:]
        if all(n.tag == 'p' and len(n) == 1 and n[0].tag == 'a'
               and n[0].get('href') == '../../overview/' for n in prefix):
            first.set('data-reader-opening', '')
    opening = H.Element('a', href='#'+quote(title[0].get('id'), safe='_.~-'))
    opening.text = 'Opening'
    links = ['<li>'+element(opening)+'</li>']
    for h in doc.iterdescendants():
        if h.tag not in OUTLINE: continue
        a = H.Element('a', href='#'+quote(h.get('id'), safe='-_.~'))
        a.text = ' '.join(h.text_content().split())
        links.append('<li class="level-'+h.tag+'">'+element(a)+'</li>')
    rows = ''.join(links)
    choices = ''.join(
        f'<option value="../../{route}/{Path(name).stem}/"{" selected" if route == reader else ""}>{label}</option>'
        for route, label in zip(READERS, ('Original', 'Field Edition'))
    )
    if reader == 'reader-field':
        return render_field(doc, name, rev, expected, site=SITE, source=github_file(name, rev),
                            choices=choices, element=element)
    from html import escape
    if name in SUBTITLES:
        subtitle = doc.xpath('./h2')[0]
        subtitle.set('data-reader-subtitle', '')
    tpl = (ROOT / 'templates' / 'paper.html').read_text()
    body = (doc.text or '') + ''.join(H.tostring(n, encoding='unicode', method='html') for n in doc)
    slug = Path(name).stem
    values = {
        'SLUG': slug, 'CHOICES': choices,
        'TITLE': escape(title_text), 'SOURCE': escape(github_file(name, rev), quote=True),
        'DESCRIPTION': escape(DESCRIPTIONS[name], quote=True),
        'CANONICAL': SITE + 'reader/' + Path(name).stem + '/',
        'REV': rev[:12], 'OUTLINE': rows, 'BODY': body, **expected,
    }
    out = re.sub(r'@@([A-Z]+)@@', lambda m: values[m[1]], tpl)
    return out.encode('utf-8')

def legacy_reader_redirect(slug):
    """Keep bookmarked v2 paths, including existing paper section fragments."""
    from html import escape
    target = escape(SITE + 'reader/' + slug + '/', quote=True)
    script = (
        'const next=new URL(document.querySelector("link[rel=canonical]").href);'
        'next.hash=location.hash;location.replace(next.href);'
    )
    digest = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"""<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'sha256-{digest}'; base-uri 'none'; form-action 'none'">"""
        f'<link rel="canonical" href="{target}"><meta name="robots" content="noindex,follow">'
        '<title>Open in Provenloom Reader</title></head>'
        f'<body><main><h1>This paper has moved</h1><p><a href="{target}">Open in Original Reader</a></p></main>'
        f'<script>{script}</script></body></html>'
    ).encode('utf-8')


def reader_routes(*, audio=False, pdf=False):
    rev = revision()
    shared = {name: (ROOT / 'templates' / name).read_bytes() for name in ('code-viewer.css','code-viewer.js')}
    subprocess.run(['node', '--check', '-'], input=shared['code-viewer.js'], check=True, timeout=12)
    integrity = lambda data: 'sha256-' + base64.b64encode(hashlib.sha256(data).digest()).decode('ascii')
    routes = {f'{ASSETS}/{ASSET}': svg_asset(rev)}
    routes.update({f'{ASSETS}/{name}': data for name, data in shared.items()})
    for reader in READERS:
        prefix = reader
        style = (ROOT / 'templates' / f'{prefix}.css').read_bytes() + b'\n' + (ROOT / 'templates' / 'tables.css').read_bytes()
        script = (ROOT / 'templates' / f'{prefix}.js').read_bytes()
        style += b'\n' + (ROOT / 'templates' / 'reader-mobile-menu.css').read_bytes()
        script += b'\n' + (ROOT / 'templates' / 'reader-mobile-menu.js').read_bytes()
        subprocess.run(['node', '--check', '-'], input=script, check=True, timeout=12)
        expected = {'CSS': integrity(style), 'JS': integrity(script),
                    'CODECSS': integrity(shared['code-viewer.css']), 'CODEJS': integrity(shared['code-viewer.js'])}
        routes.update({f'{reader}/{Path(name).stem}/index.html': render(name, rev, expected, reader)
                       for name in PAPERS})
        routes[f'{ASSETS}/{prefix}.css'] = style
        routes[f'{ASSETS}/{prefix}.js'] = script
    for paper in PAPERS:
        slug = Path(paper).stem
        routes[f'reader-v2/{slug}/index.html'] = legacy_reader_redirect(slug)
    if audio:
        routes.update(narration_routes(PAPERS, lambda p: parse(read_source(p, rev))))
    if pdf:
        from build_pdfs import pdf_routes
        routes.update(pdf_routes(routes, (Path(name).stem for name in PAPERS), SITE))
    return routes
