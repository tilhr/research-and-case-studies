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

    def test_fidelity(self):
        normalize = lambda text: re.sub(r'\s+', ' ', text).strip()
        for name in r.PAPERS:
            route = f'reader/{Path(name).stem}/index.html'
            doc = H.fromstring(self.routes[route])
            article, = doc.xpath('//main/article')
            original = r.parse(r.read_source(name, self.rev))
            with self.subTest(paper=name):
                self.assertEqual(normalize(original.text_content()), normalize(article.text_content()))
                for tag in ('h1','h2','h3','table','pre','img','details','summary','blockquote','a'):
                    self.assertEqual(len(original.xpath('.//'+tag)), len(article.xpath('.//'+tag)), tag)
                self.assertEqual([n.text_content() for n in original.xpath('.//pre')], [n.text_content() for n in article.xpath('.//pre')])
                self.assertEqual(len(article.xpath('.//h1')),1)
                self.assertEqual(doc.xpath('//a[@class="original"]/@href'),[r.github_file(name, self.rev)])
                self.assertEqual(doc.xpath('//link[@rel="canonical"]/@href'),[r.SITE + route.removesuffix('index.html')])
                for target in doc.xpath('//a[starts-with(@href,"#")]/@href'):
                    self.assertEqual(len(doc.xpath('//*[@id=$id]',id=unquote(target[1:]))),1)
                for target in article.xpath('.//a/@href'):
                    if target.startswith('../') and not target.startswith('../../'):
                        route = 'reader/' + urlsplit(target).path.removeprefix('../') + 'index.html'
                        self.assertIn(route, self.routes)
                for kind, key, name in (('script','src','reader.js'),('link','href','reader.css')):
                    node, = doc.xpath(f'//{kind}[contains(@{key},"/{name}")]')
                    digest = base64.b64encode(hashlib.sha256(self.routes['reader-assets/'+name]).digest()).decode()
                    self.assertEqual(node.get('integrity'),'sha256-'+digest)
                    self.assertEqual(node.get(key),'../../reader-assets/'+name)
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
