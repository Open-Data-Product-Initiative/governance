import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from proposal_index import groups, proposal_index

def proposal(n, status='draft', decision=None):
    return {'id': f'ODEP-{n:04d}', 'title': f'Proposal {n}', 'status': status,
            'updated': f'2026-12-{n:02d}', 'lead': {'name': 'Lead'},
            'decision': {'id': decision}}

class ProposalIndexTests(unittest.TestCase):
    def test_limits_order_and_review_filter(self):
        proposals = [proposal(n, 'community-review' if n % 2 == 0 else 'draft') for n in range(1, 15)]
        result = groups(proposals, [])
        self.assertEqual(len(result['recently-edited']), 10)
        self.assertEqual(result['recently-edited'][0][0]['id'], 'ODEP-0014')
        self.assertEqual(len(result['all-proposals']), 14)
        self.assertTrue(all(p['status'] == 'community-review' for p, _ in result['in-review']))
    def test_approved_requires_linked_accepted_decision_and_sorts_by_decision_date(self):
        proposals = [proposal(1, 'accepted', 'DEC-0001'), proposal(2, 'accepted', 'DEC-0002'), proposal(3, 'accepted', 'DEC-0003')]
        decisions = [{'id':'DEC-0001','date':'2026-01-01','outcome':'accepted','relatedProposals':['ODEP-0001']},
                     {'id':'DEC-0002','date':'2026-02-01','outcome':'accepted','relatedProposals':['ODEP-0002']},
                     {'id':'DEC-0003','date':'2026-03-01','outcome':'rejected','relatedProposals':['ODEP-0003']}]
        self.assertEqual([p['id'] for p, _ in groups(proposals, decisions)['recently-approved']], ['ODEP-0002','ODEP-0001'])
    def test_recently_edited_excludes_accepted_before_limiting(self):
        proposals = [proposal(n, 'accepted' if n > 10 else 'draft') for n in range(1, 15)]
        decision = {'id': 'DEC-0001', 'date': '2026-12-15', 'outcome': 'accepted', 'relatedProposals': ['ODEP-0014']}
        proposals[-1]['decision'] = {'id': 'DEC-0001'}
        result = groups(proposals, [decision])
        self.assertEqual([p['id'] for p, _ in result['recently-edited']], [f'ODEP-{n:04d}' for n in range(10, 0, -1)])
        self.assertEqual(result['recently-approved'][0][0]['id'], 'ODEP-0014')
        self.assertEqual(len(result['all-proposals']), 14)
    def test_titles_are_escaped(self):
        p = proposal(1); p['title'] = '<script>bad</script>'
        self.assertNotIn('<script>bad</script>', proposal_index([p], []))
    def test_uncommitted_proposal_without_dates_renders_last(self):
        pending = proposal(2); pending['updated'] = None
        proposals = [pending, proposal(1)]
        self.assertEqual(groups(proposals, [])['recently-edited'][0][0]['id'], 'ODEP-0001')
        self.assertIn('Updated: Not yet recorded', proposal_index(proposals, []))

if __name__ == '__main__': unittest.main()
