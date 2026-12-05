import subprocess
import sys
import unittest
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://opendataproducts.org/governance/'


class MetadataParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.meta = {}
        self.canonical = None
        self.title = ''
        self.in_title = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'meta' and ('name' in attrs or 'property' in attrs):
            self.meta[attrs.get('name', attrs.get('property'))] = attrs.get('content')
        if tag == 'link' and attrs.get('rel') == 'canonical':
            self.canonical = attrs.get('href')
        if tag == 'title':
            self.in_title = True

    def handle_data(self, data):
        if self.in_title:
            self.title += data

    def handle_endtag(self, tag):
        if tag == 'title':
            self.in_title = False


class SiteSEOTests(unittest.TestCase):
    def test_sitemap_and_page_metadata_match_generated_pages(self):
        subprocess.run([sys.executable, 'scripts/generate_site.py'], cwd=ROOT, check=True, capture_output=True)
        out = ROOT / '_site'
        sitemap = ElementTree.parse(out / 'sitemap.xml')
        urls = [element.text for element in sitemap.findall('.//{http://www.sitemaps.org/schemas/sitemap/0.9}loc')]
        pages = list(out.rglob('index.html'))
        expected = {BASE if path.parent == out else BASE + path.parent.relative_to(out).as_posix() + '/'
                    for path in pages}
        self.assertEqual(set(urls), expected)
        self.assertEqual(len(urls), len(set(urls)))
        titles, descriptions = set(), set()
        for path in pages:
            route = path.parent.relative_to(out).as_posix()
            canonical = BASE if route == '.' else BASE + route + '/'
            parsed = MetadataParser()
            content = path.read_text()
            parsed.feed(content)
            self.assertEqual(content.count('<section class="gov-hero">'), 1, route)
            self.assertIn('Open governance.<br><span>Better standards.</span>', content, route)
            if route != '.':
                self.assertIn('gov-landing gov-landing-compact', content, route)
                hero = content.split('<section class="gov-hero">', 1)[1].split('</section>', 1)[0]
                self.assertNotIn('gov-actions', hero, route)
            if route in ('tsc/join', 'tsc/role'):
                self.assertEqual(content.count('collaborative-governance.webp'), 1, route)
            self.assertEqual(content.count('<h1'), 1, route)
            self.assertIn('/governance/assets/governance/landing.css?v=', content, route)
            self.assertEqual(parsed.canonical, canonical)
            self.assertEqual(parsed.meta['og:url'], canonical)
            self.assertEqual(parsed.meta['og:title'], parsed.title)
            self.assertEqual(parsed.meta['og:description'], parsed.meta['description'])
            self.assertTrue(parsed.title and parsed.meta['description'])
            titles.add(parsed.title)
            descriptions.add(parsed.meta['description'])
        self.assertEqual(len(titles), len(pages))
        self.assertEqual(len(descriptions), len(pages))


if __name__ == '__main__':
    unittest.main()
