from copy import deepcopy
import base64
import hashlib
import re
import unittest
from pathlib import Path
from urllib.parse import unquote, urlsplit
from lxml import html as H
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
                article, = doc.xpath('//main/article')
                heading, = doc.xpath('//main//h1')
                title = heading.text_content() if edition == 'reader-v2' else ''
                with self.subTest(paper=name, layout=edition):
                    prose = deepcopy(article)
                    for ui in prose.xpath('.//*[@data-code-ui]'):
                        ui.drop_tree()
                    self.assertEqual(normalize(source.text_content()), normalize(title + ' ' + prose.text_content()))
                    for tag in ('h2','h3','table','pre','img','details','summary','blockquote'):
                        self.assertEqual(len(source.xpath('.//'+tag)), len(article.xpath('.//'+tag)), tag)
                    self.assertEqual(len(source.xpath('.//a')), len(article.xpath('.//a[not(@class="code-gutter")]')))
                    self.assertEqual([n.text_content() for n in source.xpath('.//pre')], [n.text_content() for n in article.xpath('.//pre')])
                    self.assertEqual(doc.xpath('//a[@class="original"]/@href'),[r.github_file(name, self.rev)])
                    self.assertEqual(doc.xpath('//link[@rel="canonical"]/@href'),[r.SITE + f'reader/{slug}/'])
                    choice, = doc.xpath('//label[select[@id="provenloom-reader"]]')
                    self.assertEqual(choice.text.strip(), 'Provenloom Reader')
                    self.assertEqual(choice.getprevious().xpath('./select/@id'), ['size'])
                    self.assertEqual(choice.xpath('.//option/text()'), ['Original', 'Reader v2'])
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

    def test_offline_build_is_deterministic(self):
        self.assertEqual(self.routes,r.reader_routes())

    def test_unsupported_content_fails(self):
        for link in ('ftp://example.net/x','//example.net/x','../outside'):
            with self.assertRaises(ValueError):
                r.map_link(link,self.rev)
        for element in ('iframe','form','object'):
            with self.assertRaises(ValueError):
                r.cleaned(H.fragment_fromstring(f'<{element}></{element}>',create_parent='div'),self.rev)

if __name__ == '__main__':
    unittest.main(verbosity=2)
