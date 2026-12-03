import sys
import tempfile
import shutil
import unittest
from unittest.mock import patch
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from roadmap import build_roadmap, render_roadmap
import validate_governance


def proposal(ident, kind, specs, status='accepted', decision='DEC-0002', **kwargs):
    result = {'id': ident, 'title': 'Change <title>', 'type': kind, 'status': status,
              'specifications': specs, 'decision': {'id': decision}}
    result.update(kwargs)
    return result

class RoadmapTests(unittest.TestCase):
    def setUp(self):
        self.specs = [{'id':'ODPS','name':'Product specification'}, {'id':'ODPC','name':'Catalog'}]
        self.decisions = [{'id':'DEC-0002','outcome':'accepted','relatedProposals':['ODEP-0002','ODEP-0003','ODEP-0004','ODEP-0005']}]

    def test_version_targets_are_per_specification_and_approval_is_required(self):
        proposals = [proposal('ODEP-0002','specification',['ODPS','ODPC'], targetReleases={'ODPS':'4.3','ODPC':'1.2'}),
                     proposal('ODEP-0003','specification',['ODPS'], decision=None, targetRelease='9.0'),
                     proposal('ODEP-0004','specification',['ODPS','ODPC'], targetRelease='5.0'),
                     proposal('ODEP-0005','governance',['ODPS','ODPC'], targetReleases={'ODPS':'1.0'})]
        data = build_roadmap(self.specs, proposals, self.decisions)
        odps, odpc = data['specifications']
        self.assertEqual(next(p['targetVersion'] for p in odps['proposals'] if p['id']=='ODEP-0002'), '4.3')
        self.assertEqual(next(p['targetVersion'] for p in odpc['proposals'] if p['id']=='ODEP-0002'), '1.2')
        self.assertIsNone(next(p['targetVersion'] for p in odpc['proposals'] if p['id']=='ODEP-0004'))
        self.assertNotIn('ODEP-0003', [p['id'] for p in odps['proposals']])
        self.assertEqual(data['crossCutting'], [])
        self.assertNotIn('ODEP-0005', str(data))
        self.assertNotIn('Cross-family and governance', render_roadmap(data))
        page = render_roadmap(data)
        self.assertIn('Target version: Not specified', page)
        self.assertIn('&lt;title&gt;', page)

    def test_target_must_match_an_affected_specification(self):
        repo = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copytree(repo/'schemas', root/'schemas')
            (root/'proposals').mkdir()
            (root/'decisions').mkdir()
            source = (repo/'proposals/ODEP-0001.md').read_text()
            source = source.replace('targetRelease: null', 'targetRelease: null\ntargetReleases: {UNKNOWN: "1.0"}')
            (root/'proposals/ODEP-0001.md').write_text(source)
            shutil.copy(repo/'decisions/DEC-0001.md', root/'decisions/DEC-0001.md')
            with patch.object(validate_governance, 'ROOT', root):
                validate_governance.errors.clear()
                issues = validate_governance.validate()
                self.assertTrue(any('unlisted specification or product UNKNOWN' in issue for issue in issues))
                validate_governance.errors.clear()

    def test_drafts_are_visible_without_being_presented_as_accepted(self):
        draft = proposal('ODEP-0002', 'specification', ['ODPS'], status='draft', decision=None, targetReleases={'ODPS':'4.3'})
        approved = proposal('ODEP-0004', 'specification', ['ODPS'], status='accepted', targetReleases={'ODPS':'4.4'})
        rejected = proposal('ODEP-0003', 'specification', ['ODPS'], status='rejected')
        data = build_roadmap(self.specs, [draft, approved, rejected], self.decisions)
        entries = data['specifications'][0]['proposals']
        by_id = {p['id']: p for p in entries}
        self.assertEqual(by_id['ODEP-0002']['approval'], 'under-consideration')
        self.assertEqual(by_id['ODEP-0002']['targetVersion'], '4.3')
        self.assertIsNone(by_id['ODEP-0002']['decision'])
        self.assertEqual(by_id['ODEP-0004']['approval'], 'accepted')
        self.assertNotIn('ODEP-0003', by_id)
        page = render_roadmap(data)
        self.assertIn('Draft · Not approved', page)
        self.assertIn('Target version: 4.3', page)
        self.assertIn('Approved changes', page)

    def test_governance_and_process_are_excluded_even_with_product_targets(self):
        products = [{'id': 'SDK', 'name': 'Open Data Products SDK'}]
        proposals = [proposal('ODEP-0005', kind, ['ODPS'], products=['SDK'], targetReleases={'SDK':'1.0'}) for kind in ('governance', 'process', 'informational')]
        data = build_roadmap(self.specs, proposals, self.decisions, products)
        self.assertEqual(data['products'][0]['proposals'], [])
        self.assertNotIn('ODEP-0005', str(data))

    def test_missing_specification_is_visible(self):
        p = proposal('ODEP-0002','specification',[], targetRelease='1.0')
        data = build_roadmap(self.specs, [p], self.decisions)
        self.assertEqual(data['unassigned'][0]['id'], 'ODEP-0002')

    def test_proposals_without_any_target_are_listed_once(self):
        products = [{'id': 'SDK', 'name': 'Open Data Products SDK'}]
        proposals = [
            proposal('ODEP-0002', 'specification', ['ODPS', 'ODPC'], status='draft', decision=None),
            proposal('ODEP-0003', 'governance', ['ODPS']),
            proposal('ODEP-0004', 'tooling', [], status='draft', decision=None),
            proposal('ODEP-0005', 'specification', ['ODPS', 'ODPC'], status='draft', decision=None,
                     targetReleases={'ODPS': '4.3'}),
            proposal('ODEP-0006', 'tooling', [], status='rejected', decision=None),
            proposal('ODEP-0007', 'tooling', [], status='accepted', decision=None),
            proposal('ODEP-0008', 'tooling', [], status='draft', decision=None,
                     products=['SDK'], targetReleases={'SDK': '1.0'}),
        ]
        data = build_roadmap(self.specs, proposals, self.decisions, products)
        self.assertEqual([p['id'] for p in data['withoutTargetRelease']], ['ODEP-0004', 'ODEP-0003', 'ODEP-0002'])
        self.assertEqual([p['id'] for p in data['specifications'][0]['proposals']], ['ODEP-0005'])
        self.assertIsNone(data['specifications'][1]['proposals'][0]['targetVersion'])
        self.assertEqual(data['products'][0]['proposals'][0]['id'], 'ODEP-0008')
        page = render_roadmap(data)
        self.assertIn('A release target may not apply to every proposal.', page)
        self.assertEqual(page.count('>ODEP-0002</span>'), 1)
        self.assertIn('Draft · Not approved', page)
        self.assertIn('Type: Governance', page)

    def test_empty_no_target_section_and_legacy_target(self):
        p = proposal('ODEP-0002', 'specification', ['ODPS'], targetRelease='4.3')
        data = build_roadmap(self.specs, [p], self.decisions)
        self.assertEqual(data['withoutTargetRelease'], [])
        self.assertEqual(data['specifications'][0]['proposals'][0]['targetVersion'], '4.3')
        self.assertIn('No eligible proposals without a target release are recorded.', render_roadmap(data))

    def test_sdk_roadmap_uses_product_target_and_proposal_status(self):
        products = [{'id':'SDK', 'name':'Open Data Products SDK'}]
        draft = proposal('ODEP-0004', 'tooling', ['ODPS'], status='draft', decision=None,
                         products=['SDK'], targetReleases={'SDK':'1.0'})
        data = build_roadmap(self.specs, [draft], [], products)
        sdk = data['products'][0]
        self.assertEqual(sdk['proposals'][0]['targetVersion'], '1.0')
        self.assertEqual(sdk['proposals'][0]['approval'], 'under-consideration')
        self.assertEqual(data['specifications'][0]['proposals'], [])
        self.assertEqual(data['crossCutting'], [])
        page = render_roadmap(data)
        self.assertIn('Open Data Products SDK', page)
        self.assertIn('Draft · Not approved', page)
        self.assertIn('Target version: 1.0', page)
        draft['status'] = 'accepted'; draft['decision'] = {'id':'DEC-0002'}
        approved = build_roadmap(self.specs, [draft], self.decisions, products)
        self.assertEqual(approved['products'][0]['proposals'][0]['approval'], 'accepted')
        self.assertEqual(build_roadmap(self.specs, [draft], [], products)['products'][0]['proposals'], [])

if __name__ == '__main__': unittest.main()
