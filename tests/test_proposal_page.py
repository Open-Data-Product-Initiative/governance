import subprocess
import sys
import unittest
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class PageIndex(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.targets = []
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get('id'):
            self.ids.add(attrs['id'])
        if tag == 'a' and attrs.get('href', '').startswith('#'):
            self.targets.append(attrs['href'][1:])

class ProposalPageTests(unittest.TestCase):
    def test_generated_proposal_navigation_and_status(self):
        subprocess.run([sys.executable, 'scripts/generate_site.py'], cwd=ROOT, check=True, capture_output=True)
        page = (ROOT / '_site/proposals/ODEP-0001/index.html').read_text()
        parser = PageIndex()
        parser.feed(page)
        self.assertIn('proposal-status">Accepted<', page)
        self.assertIn('proposal-mobile-nav', page)
        self.assertIn('implementation-plan', parser.targets)
        self.assertTrue(parser.targets)
        self.assertTrue(set(parser.targets).issubset(parser.ids))
        self.assertEqual(page.count('>Open Data Products Governance and Enhancement Proposal Process</h1>'), 1)

    def test_collaborators_are_shown_on_proposal(self):
        subprocess.run([sys.executable, 'scripts/generate_site.py'], cwd=ROOT, check=True, capture_output=True)
        page = (ROOT / '_site/proposals/ODEP-0002/index.html').read_text()
        self.assertIn('Collaborators</dt><dd>Petri Linna</dd>', page)
        self.assertIn('Proposal lead</dt><dd>Jarkko Moilanen</dd>', page)

    def test_decision_uses_same_layout_and_links_related_proposal(self):
        subprocess.run([sys.executable, 'scripts/generate_site.py'], cwd=ROOT, check=True, capture_output=True)
        page = (ROOT / '_site/decisions/DEC-0001/index.html').read_text()
        parser = PageIndex()
        parser.feed(page)
        self.assertIn('proposal-status">Accepted<', page)
        self.assertIn('Decision date</dt><dd>2026-12-01', page)
        self.assertIn('Technical Steering Committee consensus', page)
        self.assertIn('/governance/proposals/ODEP-0001/', page)
        self.assertIn('rationale', parser.targets)
        self.assertTrue(set(parser.targets).issubset(parser.ids))
        self.assertIn('no previous public record of the discussion was provided.', page)

if __name__ == '__main__':
    unittest.main()
