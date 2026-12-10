"""Render the Field Edition and stage bounded, revision-matched spoken prose."""
from concurrent.futures import ThreadPoolExecutor
from html import escape
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import quote
import re
import subprocess
import wave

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
        if node.tag == 'h2':
            link = H.Element('a', href='#' + quote(node.get('id'), safe='-_.~'))
            link.text = ' '.join(node.text_content().split())
            nav.append('<li>'+element(link)+'</li>')
            parts.append('</section><section class="part">')
        if node.tag == 'p' and len(node) == 1 and node[0].tag == 'a' and node[0].get('href') == '../../overview/':
            node.set('class', 'source-overview-link')
        parts.append(H.tostring(node, encoding='unicode', method='html'))
    parts.append('</section>')
    slug = Path(paper).stem
    vals = {**expected, 'TITLE':escape(label), 'HEADER':'\n'.join(header), 'BODY':''.join(parts),
            'CONTENTS':''.join(nav), 'CHOICES':choices, 'CANONICAL':site+'reader/'+slug+'/',
            'PINNED':escape(source,quote=True), 'REV':rev[:12], 'AUDIO':slug+'.mp3'}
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

def _ff(args, root, timeout):
    subprocess.run(['ffmpeg','-nostdin','-loglevel','error','-y',*args], cwd=root,
                   check=True, timeout=timeout)

def make_audio(doc):
    groups = narration_text(doc)
    with TemporaryDirectory(prefix='provenloom-narration-') as directory:
        root = Path(directory); sequence = []
        for i, text in enumerate(groups):
            source, wav = f'part-{i}.txt', f'part-{i}.wav'
            (root/source).write_text(text, encoding='utf-8')
            _ff(['-f','lavfi','-i',f'flite=textfile={source}:voice=slt','-t','420',
                 '-ar','24000','-ac','1',wav], root, 50)
            with wave.open(str(root/wav),'rb') as clip:
                seconds = clip.getnframes()/clip.getframerate()
                if not 1 <= seconds < 419:
                    raise ValueError('Speech chunk empty or truncated')
            sequence.append(f"file '{wav}'")
        (root/'parts.txt').write_text('\n'.join(sequence)+'\n',encoding='ascii')
        _ff(['-f','concat','-safe','1','-i','parts.txt','-map_metadata','-1','-codec:a',
             'libmp3lame','-b:a','28k','-ar','24000','paper.mp3'], root, 50)
        audio = (root/'paper.mp3').read_bytes()
        if not 10000 < len(audio) < 8_000_000 or not audio.startswith(b'ID3'):
            raise ValueError('Speech file outside size/format bounds')
        return audio

def narration_routes(papers, read_document):
    with ThreadPoolExecutor(max_workers=3) as pool:
        return {'reader-audio/'+Path(p).stem+'.mp3': data
                for p,data in zip(papers,pool.map(lambda p:make_audio(read_document(p)),papers))}
