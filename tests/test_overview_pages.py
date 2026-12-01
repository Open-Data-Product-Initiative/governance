import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class OverviewPagesTests(unittest.TestCase):
    def test_overview_content_and_links(self):
        subprocess.run([sys.executable, 'scripts/generate_site.py'], cwd=ROOT, check=True, capture_output=True)
        tsc = (ROOT / '_site/tsc/index.html').read_text()
        policies = (ROOT / '_site/policies/index.html').read_text()
        for page, label in ((tsc, 'TSC'), (policies, 'Policies')):
            self.assertIn('<span>' + label + '</span></nav>', page)
            self.assertIn('overview-section', page)
            self.assertIn('/governance/assets/governance/proposals-index.css', page)
        self.assertIn('/governance/tsc/meetings/', tsc)
        self.assertIn('verified voting-member list', tsc)
        self.assertIn('50% support rule', tsc)
        self.assertIn('No separately approved family-wide policies', policies)
        self.assertIn('/governance/decisions/DEC-0001/', policies)


if __name__ == '__main__': unittest.main()
