import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from decision_index import decision_index

class DecisionIndexTests(unittest.TestCase):
    def test_order_links_and_escaping(self):
        decisions = [
            {'id':'DEC-0001', 'title':'Old', 'date':'2026-01-01', 'outcome':'accepted', 'authority':'TSC', 'relatedProposals':[]},
            {'id':'DEC-0002', 'title':'<New>', 'date':'2026-12-01', 'outcome':'accepted', 'authority':'TSC', 'relatedProposals':['ODEP-0001']},
        ]
        page = decision_index(decisions)
        self.assertLess(page.index('DEC-0002'), page.index('DEC-0001'))
        self.assertIn('&lt;New&gt;', page)
        self.assertIn('/governance/proposals/ODEP-0001/', page)
        self.assertIn('/governance/tsc/meetings/', page)
    def test_empty_state(self):
        self.assertIn('No structured decisions have been recorded yet.', decision_index([]))

if __name__ == '__main__': unittest.main()
