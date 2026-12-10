"""Render the Field Edition and stage bounded, revision-matched spoken prose."""
import json
import os
from html import escape
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import quote
import re
import subprocess

from lxml import html as H

SUBTITLES = {'before-the-alarm.md', 'the-current-state-of-rsa.md', 'evidence-before-execution.md'}

def render_field(doc, paper, rev, expected, *, site, source, choices, element):
    nodes = list(doc)
    heading = nodes.pop(0)
    if heading.tag != 'h1':
        raise ValueError('First node must be the paper title')
    label = ' '.join(heading.text_content().split())
    heading.tail = None
    header = [element(heading)]
    if paper in SUBTITLES:
        eyebrow = nodes.pop(0)
        if eyebrow.tag != 'h2':
            raise ValueError('Expected a source subtitle')
        eyebrow.tag = 'p'
        eyebrow.set('class', 'subtitle')
        header.append(element(eyebrow))
    byline, status = nodes.pop(0), nodes.pop(0)
    if byline.tag != 'p' or status.tag != 'p' or not status.text_content().startswith('Evidence status:'):
        raise ValueError('Evidence status or bibliographic metadata moved')
    byline.set('class', 'paper-meta')
    status.set('class', 'status-strip')
    header += [element(byline), element(status)]
    opening = H.Element('a', href='#' + quote(heading.get('id'), safe='-_.~'))
    opening.text = 'Opening'
    nav = ['<li>'+element(opening)+'</li>']
    parts = ['<section class="part lead">']
    for node in nodes:
        if node.tag in {'h2', 'h3'}:
            link = H.Element('a', href='#' + quote(node.get('id'), safe='-_.~'))
            link.text = ' '.join(node.text_content().split())
            nav.append('<li class="level-'+node.tag+'">'+element(link)+'</li>')
        if node.tag == 'h2' and 'data-reader-opening' not in node.attrib:
            parts.append('</section><section class="part">')
        if node.tag == 'p' and len(node) == 1 and node[0].tag == 'a' and node[0].get('href') == '../../overview/':
            node.set('class', 'source-overview-link')
        parts.append(H.tostring(node, encoding='unicode', method='html'))
    parts.append('</section>')
    slug = Path(paper).stem
    vals = {**expected, 'TITLE':escape(label), 'HEADER':'\n'.join(header), 'BODY':''.join(parts),
            'CONTENTS':''.join(nav), 'CHOICES':choices, 'CANONICAL':site+'reader/'+slug+'/',
            'PINNED':escape(source,quote=True), 'REV':rev[:12], 'AUDIO':slug+'.mp3', 'SLUG': slug}
    tpl = (Path(__file__).resolve().parent / 'templates' / 'paper-field.html').read_text()
    return re.sub(r'@@([A-Z]+)@@', lambda m:vals[m[1]],tpl).encode()

def narration_text(doc):
    """Plain, already approved prose only; skip metadata, table cells and code."""
    nodes = list(doc)
    blocks = []
    for node in nodes:
        if node.tag in {'table','pre','div','details','figure'}:
            continue
        if node.tag in {'ol','ul'}:
            texts = (item.text_content() for item in node.xpath('./li'))
        elif node.tag in {'p','h1','h2','h3','h4','blockquote'}:
            texts = (node.text_content(),)
        else:
            continue
        for text in texts:
            value = ' '.join(text.split())
            if not value or value.startswith(('← Back to research', 'Evidence status:', 'tilhr ·', 'Tyler Rodgers ·')):
                continue
            if len(value.encode()) > 4500:
                raise ValueError('Speech paragraph exceeds the bounded input')
            blocks.append(value + ('' if value[-1] in '.?!' else '.'))
    if not blocks or sum(len(b.encode()) for b in blocks) > 50_000:
        raise ValueError('Speech input is empty or outside size bounds')
    groups, current = [], ''
    for b in blocks:
        if current and len(current.encode()) + len(b.encode()) > 4800:
            groups.append(current);current = ''
        current += b+'\n\n'
    groups.append(current)
    return groups

def plan_narration(papers, read_document):
    from narration_reuse import fingerprints, load_tracks
    content = {Path(p).stem: narration_text(read_document(p)) for p in papers}
    source = os.environ.get('PROVENLOOM_REUSE_AUDIO')
    target = os.environ.get('PROVENLOOM_EXPORT_AUDIO')
    keys = fingerprints(content) if (source or target) and content else {}
    tracks = load_tracks(Path(source), keys) if source else {}
    return keys, tracks, {slug: groups for slug, groups in content.items() if slug not in tracks}


def narration_routes(papers, read_document):
    """Reuse exact speech tracks; render cache misses without changing the Pages allowlist."""
    from narration_reuse import MAX_MP3, bounded, write_bundle
    keys, tracks, missing = plan_narration(papers, read_document)
    target = os.environ.get('PROVENLOOM_EXPORT_AUDIO')
    if missing or not tracks:
        python = os.environ.get('PROVENLOOM_NARRATOR_PYTHON')
        model_dir = os.environ.get('PROVENLOOM_NARRATOR_MODEL')
        if not python or not model_dir:
            raise ValueError('Prepare the pinned narrator before building the Pages artifact')
        renderer = Path(__file__).with_name('render_narration.py').resolve()
        with TemporaryDirectory(prefix='provenloom-narration-') as directory:
            root = Path(directory)
            manifest = root / 'input.json'
            manifest.write_text(json.dumps(missing, ensure_ascii=False), encoding='utf-8')
            subprocess.run([python, str(renderer), model_dir, str(manifest), directory],
                           check=True, timeout=2400)
            tracks.update({slug: bounded(root / (slug + '.mp3'), MAX_MP3) for slug in missing})
    if target:
        write_bundle(Path(target), keys, tracks)
    print(f'Narration: {len(tracks) - len(missing)} reused, {len(missing)} rendered.')
    return {f'reader-audio/{slug}.mp3': data for slug, data in tracks.items()}
