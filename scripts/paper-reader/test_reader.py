from copy import deepcopy
import base64
import hashlib
import importlib.util
import json
import subprocess
import tempfile
from unittest.mock import patch
import re
import unittest
from pathlib import Path
from urllib.parse import unquote, urlsplit
from lxml import html as H
from build_field import narration_text, narration_routes
from narration_pacing import COMMA, PARAGRAPH, QUESTION, SEMICOLON, SENTENCE, SHORT_SENTENCE, spoken_phrases
import build_reader as r

class ReaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.routes = r.reader_routes()
        cls.rev = r.revision()

    def test_fidelity_and_selector(self):
        normalize = lambda text: re.sub(r'\s+', ' ', text).strip()
        for name in r.PAPERS:
            slug = Path(name).stem
            source = r.parse(r.read_source(name, self.rev))
            for edition in r.READERS:
                doc = H.fromstring(self.routes[f'{edition}/{slug}/index.html'])
                article, = doc.xpath('//main//article')
                heading, = doc.xpath('//main//h1')
                title = (doc.xpath('//header[@class="paperhead"]')[0].text_content().split(' ↗',1)[1] if edition == 'reader-field' else '')
                with self.subTest(paper=name, layout=edition):
                    prose = deepcopy(article)
                    for ui in prose.xpath('.//*[@data-code-ui]'):
                        ui.drop_tree()
                    self.assertEqual(normalize(source.text_content()), normalize(title + ' ' + prose.text_content()))
                    for tag in ('h2','h3','table','pre','img','details','summary','blockquote'):
                        if tag == 'h2' and edition == 'reader-field':
                            self.assertEqual(len(source.xpath('.//h2')), len(article.xpath('.//h2')) + bool(doc.xpath('//p[@class="subtitle"]')))
                            continue
                        self.assertEqual(len(source.xpath('.//'+tag)), len(article.xpath('.//'+tag)), tag)
                    self.assertEqual(len(source.xpath('.//a')), len(article.xpath('.//a[not(@class="code-gutter")]')))
                    self.assertEqual([n.text_content() for n in source.xpath('.//pre')], [n.text_content() for n in article.xpath('.//pre')])
                    self.assertEqual(doc.xpath('//a[@class="original"]/@href'),[r.github_file(name, self.rev)])
                    self.assertEqual(doc.xpath('//link[@rel="canonical"]/@href'),[r.SITE + f'reader/{slug}/'])
                    pdf, = doc.xpath('//a[@class="paper-pdf"]')
                    self.assertEqual(pdf.text_content(), 'Open PDF')
                    self.assertEqual(pdf.get('href'), f'../../paper-pdf/{slug}.pdf')
                    self.assertEqual(doc.xpath('//*[@id="print"]/@type'), [] if edition == 'reader' else ['button'])
                    choice, = doc.xpath('//label[select[@id="provenloom-reader"]]')
                    self.assertEqual(choice.text.strip(), 'Provenloom Reader')
                    self.assertEqual(choice.getprevious().xpath('./select/@id'), ['size'])
                    self.assertEqual(choice.xpath('.//option/text()'), ['Original', 'Field Edition'])
                    self.assertEqual(choice.xpath('.//option[@selected]/@value'), [f'../../{edition}/{slug}/'])
                    for href in choice.xpath('.//option/@value'):
                        self.assertIn(href.removeprefix('../../')+'index.html', self.routes)
                    for target in doc.xpath('//a[starts-with(@href,"#")]/@href'):
                        self.assertEqual(len(doc.xpath('//*[@id=$id]',id=unquote(target[1:]))),1)
                    for target in article.xpath('.//a/@href'):
                        if target.startswith('../') and not target.startswith('../../'):
                            route = edition + '/' + urlsplit(target).path.removeprefix('../') + 'index.html'
                            self.assertIn(route, self.routes)
                    for kind, key, ext in (('script','src','js'),('link','href','css')):
                        asset = f'{edition}.{ext}'
                        node, = doc.xpath(f'//{kind}[contains(@{key},"/{asset}")]')
                        digest = base64.b64encode(hashlib.sha256(self.routes['reader-assets/'+asset]).digest()).decode()
                        self.assertEqual(node.get('integrity'),'sha256-'+digest)
                        self.assertEqual(node.get(key),'../../reader-assets/'+asset)
                    self.assertFalse(doc.xpath('//iframe | //form | //object | //script[not(@src)]'))
                    if edition == 'reader-field':
                        self.assertEqual(doc.xpath('//audio/@data-source'),['../../reader-audio/'+slug+'.mp3?rev='+self.rev[:12]])
                        self.assertFalse(doc.xpath('//audio/@autoplay | //audio/@src'))
                        self.assertEqual(doc.xpath('//dialog/@id'),['reading-tools'])
                        self.assertEqual(doc.xpath('//dialog/@aria-labelledby'),['tools-title'])
                        self.assertEqual(len(doc.xpath('//article/section[@class="part lead"]')),1)
                        self.assertEqual(doc.xpath('//article//h3/@id'),
                                         [unquote(h[1:]) for h in doc.xpath('//li[@class="level-h3"]/a/@href')])
                        self.assertTrue(doc.xpath('//p[@id="audio-status" and @class="sr-only"]'))
                        self.assertTrue(doc.xpath('//p[@id="audio-error" and @hidden]'))
                        self.assertEqual(doc.xpath('//button[@id="focus"]/text()'), ['Focus section'])
                    else:
                        self.assertFalse(doc.xpath('//*[@id="section-mode" or @id="section-toggle" or @id="focus"]'))
                        self.assertTrue(doc.xpath('//article/h2[not(@data-reader-subtitle)]'))
                        self.assertEqual(bool(doc.xpath('//article/h2[@data-reader-subtitle]')),
                                         name in r.SUBTITLES)

    def test_search_metadata_only_on_canonical_reader(self):
        self.assertEqual(set(r.DESCRIPTIONS), set(r.PAPERS))
        self.assertEqual(len(set(r.DESCRIPTIONS.values())), len(r.PAPERS))
        for name in r.PAPERS:
            slug = Path(name).stem
            with self.subTest(paper=name):
                doc = H.fromstring(self.routes[f'reader/{slug}/index.html'])
                desc = r.DESCRIPTIONS[name]
                self.assertEqual(doc.xpath('//head/meta[@name="description"]/@content'), [desc])
                self.assertEqual(doc.xpath('//meta[@name="description"]/@content'), [desc])
                self.assertTrue(50 <= len(desc) <= 160)
                field = H.fromstring(self.routes[f'reader-field/{slug}/index.html'])
                self.assertEqual(field.xpath('//head/meta[@name="robots"]/@content'), ['noindex,follow'])
                self.assertFalse(field.xpath('//meta[@name="description"]'))
        name = r.PAPERS[0]
        quote_test = 'A "quoted" example & <test> of escaped description text.'
        with patch.dict(r.DESCRIPTIONS, {name: quote_test}):
            routes = r.reader_routes()
        doc = H.fromstring(routes[f'reader/{Path(name).stem}/index.html'])
        self.assertEqual(doc.xpath('//head/meta[@name="description"]/@content'), [quote_test])
        self.assertFalse(doc.xpath('//test'))

    def test_retired_v2_routes_only_forward_to_original(self):
        self.assertNotIn('reader-assets/reader-v2.js', self.routes)
        self.assertNotIn('reader-assets/reader-v2.css', self.routes)
        for name in r.PAPERS:
            slug = Path(name).stem
            doc = H.fromstring(self.routes[f'reader-v2/{slug}/index.html'])
            target = r.SITE + f'reader/{slug}/'
            self.assertEqual(doc.xpath('//link[@rel="canonical"]/@href'), [target])
            self.assertEqual(doc.xpath('//main//a/@href'), [target])
            self.assertFalse(doc.xpath('//article | //select | //script[@src]'))
            code, = doc.xpath('//script/text()')
            digest = base64.b64encode(hashlib.sha256(code.encode()).digest()).decode()
            policy, = doc.xpath('//meta[@http-equiv="Content-Security-Policy"]/@content')
            self.assertIn("'sha256-" + digest + "'", policy)
            self.assertIn('next.hash=location.hash;', code)

    def test_field_focus_from_opening_of_every_paper(self):
        headings = []
        for name in r.PAPERS:
            slug = Path(name).stem
            doc = H.fromstring(self.routes[f'reader-field/{slug}/index.html'])
            head, = doc.xpath('//header[@class="paperhead"]/h1/@id')
            first = doc.xpath('//article/section[2]/h2/@id')[0]
            headings.append((head, first))
        test = Path(__file__).with_name('test_field_interactions.cjs')
        subprocess.run(['node', str(test), json.dumps(headings)], check=True, timeout=10)

    def test_opening_has_published_prose_in_every_edition(self):
        abstract_opening = {
            'evidence-before-execution', 'the-current-state-of-rsa', 'what-fails-beyond-the-breach',
        }
        for name in r.PAPERS:
            slug = Path(name).stem
            for edition in r.READERS:
                doc = H.fromstring(self.routes[f'{edition}/{slug}/index.html'])
                self.assertEqual(len(doc.xpath('//*[@data-reader-menu]')), 1)
                anchor, = doc.xpath('//main//h1/@id')
                openings = doc.xpath('//nav//a[normalize-space()="Opening"]/@href')
                self.assertTrue(openings)
                self.assertEqual(set(openings), {'#'+anchor})
                self.assertEqual(bool(doc.xpath('//article//h2[@id="abstract" and @data-reader-opening]')),
                                 slug in abstract_opening)
                if edition == 'reader-field':
                    lead, = doc.xpath('//article/section[contains(@class," lead")]')
                    self.assertTrue(any(len(p.text_content().strip()) > 100 for p in lead.xpath('./p')))
                    self.assertEqual(bool(lead.xpath('./h2[@id="abstract"]')), slug in abstract_opening)

    def test_table_structure_and_label_sizing(self):
        for name in r.PAPERS:
            slug = Path(name).stem
            source = r.parse(r.read_source(name, self.rev))
            original = [[len(row.xpath('./th|./td')) for row in t.xpath('.//tr')]
                        for t in source.xpath('.//table')]
            for edition in r.READERS:
                page = H.fromstring(self.routes[f'{edition}/{slug}/index.html'])
                tables = page.xpath('//article/div[@class="table-scroll"]//table | //article/section/div[@class="table-scroll"]//table')
                self.assertEqual([[len(row.xpath('./th|./td')) for row in t.xpath('.//tr')] for t in tables], original)
                for table in tables:
                    self.assertEqual(table.getparent().get('tabindex'), '0')
                    self.assertTrue(table.xpath('./thead//th[@scope="col"]'))
                    self.assertFalse(table.xpath('.//td[not(@data-col)]'))
                if slug == 'before-the-alarm':
                    self.assertEqual(tables[0].xpath('./thead//th[1]/@data-col'), ['wide-label'])
                    self.assertEqual(len(tables[0].xpath('./thead//th')), 3)
                if edition == 'reader-field':
                    self.assertEqual(page.xpath('//select[@id="speed"]/option[@selected]/@value'), ['1'])

    def test_narration_pacing_and_word_fidelity(self):
        example = ('After the morning review came to an end, the crew went back to the evidence. '
                   'Could a second observer verify the result? The device read 3.5 and then 1,200; '
                   'the second device showed the same result. Dr. Patel reviewed it. '
                   'Operators in the U.K. verified it too. One, two, and three stay together.')
        parts = list(spoken_phrases(example))
        self.assertEqual([g for _, g in parts], [COMMA, SENTENCE, QUESTION, SEMICOLON, SENTENCE,
                                                SHORT_SENTENCE, SENTENCE, PARAGRAPH])
        self.assertEqual(' '.join(x for x, _ in parts), example)
        self.assertEqual(list(spoken_phrases('2. Choose a useful detector.')),
                         [('2. Choose a useful detector.', PARAGRAPH)])
        self.assertEqual(list(spoken_phrases('The evidence—when it was collected—still mattered.'))[-1][1], PARAGRAPH)
        for name in r.PAPERS:
            doc = r.parse(r.read_source(name, self.rev))
            for group in narration_text(doc):
                for paragraph in group.strip().split('\n\n'):
                    phrases = list(spoken_phrases(paragraph))
                    flat = lambda t: ''.join(t.split())
                    self.assertEqual(flat(''.join(t for t, _ in phrases)), flat(paragraph))
                    self.assertEqual(phrases[-1][1], PARAGRAPH)

    def test_narration_excludes_metadata_and_non_prose(self):
        doc = H.fragment_fromstring(
            '<h1>A paper</h1><p>tilhr · attribution</p><p>Evidence status: draft</p>'
            '<p>This claim is conditional.</p><table><tr><td>not prose</td></tr></table>'
            '<pre>skip code</pre><p>New paragraph.</p>', create_parent='div')
        self.assertEqual(narration_text(doc), ['A paper.\n\nThis claim is conditional.\n\nNew paragraph.\n\n'])

    def test_narration_never_falls_back_to_different_voice(self):
        with patch.dict('os.environ', {}, clear=True), self.assertRaisesRegex(ValueError, 'pinned narrator'):
            narration_routes((), lambda _: None)

    def test_offline_build_is_deterministic(self):
        self.assertEqual(self.routes,r.reader_routes())

    def test_unsupported_content_fails(self):
        for link in ('ftp://example.net/x','//example.net/x','../outside'):
            with self.assertRaises(ValueError):
                r.map_link(link,self.rev)
        for element in ('iframe','form','object'):
            with self.assertRaises(ValueError):
                r.cleaned(H.fragment_fromstring(f'<{element}></{element}>',create_parent='div'),self.rev)

class ArtifactTests(unittest.TestCase):
    @staticmethod
    def stage():
        location = Path(__file__).resolve().parents[1] / 'stage_simulations.py'
        spec = importlib.util.spec_from_file_location('stage_simulations', location)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module.stage_artifact

    def test_failure_leaves_no_partial_artifact(self):
        stage = self.stage()
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            out = folder / '_pages'
            write = Path.write_bytes
            def simulate_disk_error(path, content):
                if path.name == 'bad.js':
                    raise OSError('simulated write failure')
                return write(path, content)
            with patch.object(Path,'write_bytes',simulate_disk_error), self.assertRaises(OSError):
                stage(out,{'index.html':b'complete first file','bad.js':b'never ready'})
            self.assertEqual(list(folder.iterdir()),[])
            hashes = stage(out,{'index.html':b'complete first file','reader-assets/ok.js':b'complete'})
            self.assertEqual(hashes['index.html'],hashlib.sha256(b'complete first file').hexdigest())
            with self.assertRaises(FileExistsError):
                stage(out,{'index.html':b'replacement'})
            self.assertEqual((out/'index.html').read_bytes(),b'complete first file')

    def test_output_route_must_stay_inside_allowlist(self):
        stage = self.stage()
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            for route in ('../outside','/absolute','reader//page','reader/./page'):
                with self.subTest(route=route),self.assertRaises(ValueError):
                    stage(folder/'_pages',{route:b'data'})
            self.assertEqual(list(folder.iterdir()),[])

if __name__ == '__main__':
    unittest.main(verbosity=2)
