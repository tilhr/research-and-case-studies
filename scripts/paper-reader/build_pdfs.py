"""Build static PDFs from the same approved, sanitized HTML used by Pages."""
import base64
import os
import re
import shutil
import subprocess
import unicodedata
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urljoin, urlsplit

from lxml import etree, html


def compact(value):
    return re.sub(r'\s+', '', unicodedata.normalize('NFKC', value)).casefold()


def pdf_routes(routes, slugs, site):
    chrome = os.getenv('PROVENLOOM_CHROME') or next((p for c in ('google-chrome', 'chromium') if (p := shutil.which(c))), None)
    if not chrome:
        raise RuntimeError('A local Chromium printer is required')
    css = b'\n'.join(routes[f'reader-assets/{name}.css'] for name in ('reader', 'code-viewer'))
    if re.search(rb'@import|url\s*\(|</style', css, re.I):
        raise ValueError('PDF print stylesheet must be self-contained')
    output = {}
    with TemporaryDirectory(prefix='provenloom-pdf-') as tmp:
        root = Path(tmp)
        for slug in slugs:
            relative = f'reader/{slug}/'
            source = html.fromstring(routes[relative + 'index.html'])
            main, = source.xpath('//main[@id="paper"]')
            node = html.Element('html', lang='en', attrib={'data-theme': 'light'})
            head = etree.SubElement(node, 'head')
            etree.SubElement(head, 'meta', charset='utf-8')
            etree.SubElement(head, 'meta', {
                'http-equiv': 'Content-Security-Policy',
                'content': "default-src 'none'; style-src 'unsafe-inline'; img-src data:; base-uri 'none'; form-action 'none'",
            })
            etree.SubElement(head, 'title').text = source.xpath('string(//title)')
            etree.SubElement(head, 'style').text = css.decode() + '\n@page{size:letter;margin:.65in}'
            layout = etree.SubElement(etree.SubElement(node, 'body'), 'div', {'class': 'layout'})
            layout.append(main)
            for child in main.xpath('./footer | ./div[@id="section-mode"]'):
                child.drop_tree()
            for anchor in main.xpath('.//a[@href]'):
                href = anchor.get('href')
                if href.startswith('#'):
                    continue
                dest = urljoin(site + relative, href)
                if urlsplit(dest).scheme != 'https':
                    raise ValueError(f'Non-HTTPS PDF link in {slug}')
                anchor.set('href', dest)
            for img in main.xpath('.//img[@src]'):
                src = img.get('src')
                if src != '../../reader-assets/beyond-the-breach-trends.svg':
                    raise ValueError(f'Unapproved PDF image in {slug}')
                data = base64.b64encode(routes[src.removeprefix('../../')]).decode('ascii')
                img.set('src', 'data:image/svg+xml;base64,' + data)
            printable = root / (slug + '.html')
            printable.write_bytes(html.tostring(node, encoding='utf-8', doctype='<!doctype html>'))
            target = root / (slug + '.pdf')
            cp = subprocess.run(
                ['node', str(Path(__file__).with_name('print_pdf.cjs')), chrome,
                 str(root / (slug + '-profile')), str(printable), str(target)],
                capture_output=True, timeout=45, check=False,
            )
            if cp.returncode or not target.is_file():
                raise RuntimeError(f'Browser could not print {slug} (exit {cp.returncode})')
            binary = target.read_bytes()
            if not binary.startswith(b'%PDF-') or not 5000 <= len(binary) <= 2_000_000:
                raise ValueError(f'Malformed or oversized PDF: {slug}')
            extracted = subprocess.run(
                ['pdftotext', '-layout', str(target), '-'],
                capture_output=True, text=True, timeout=10, check=True,
            ).stdout
            if any(compact(h.text_content()) not in compact(extracted)
                   for h in main.xpath('.//article//h1 | .//article//h2 | .//article//h3')):
                raise ValueError(f'Missing PDF heading for {slug}')
            output[f'paper-pdf/{slug}.pdf'] = binary
            print(f'Verified full-paper PDF: {slug}')
    return output
