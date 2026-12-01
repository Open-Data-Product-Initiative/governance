import sys, unittest, tempfile, shutil
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import validate_governance
from validate_governance import parse, TRANSITIONS
from jsonschema import Draft202012Validator, FormatChecker
import json
ROOT=Path(__file__).resolve().parents[1]
class GovernanceTests(unittest.TestCase):
    def test_short_proposal_and_decision_safeguards(self):
        data = {'id':'ODEP-0003', 'title':'Example', 'type':'specification',
                'status':'draft',
                'lead':None, 'specifications':['ODPS']}
        schema=json.loads((ROOT/'schemas/proposal.schema.json').read_text())
        validator=Draft202012Validator(schema,format_checker=FormatChecker())
        self.assertFalse(list(validator.iter_errors(data)))
        data['status']='proposed'
        self.assertTrue(list(validator.iter_errors(data)))
        data['lead']={'name':'Proposal Lead'}
        self.assertFalse(list(validator.iter_errors(data)))
        data['status']='accepted'
        self.assertTrue(list(validator.iter_errors(data)))

    def test_short_sections_must_contain_actual_content(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            (root/'schemas').mkdir(); (root/'proposals').mkdir()
            shutil.copy(ROOT/'schemas/proposal.schema.json', root/'schemas/proposal.schema.json')
            text=(ROOT/'proposals/TEMPLATE.md').read_text().replace('ODEP-0000', 'ODEP-0003').replace('YYYY-MM-DD', '2026-12-01')
            path=root/'proposals/ODEP-0003.md'
            path.write_text(text)
            with patch.object(validate_governance, 'ROOT', root):
                validate_governance.errors.clear()
                validate_governance.load('proposal')
                self.assertTrue(any('missing or empty section Summary' in e for e in validate_governance.errors))
                self.assertTrue(any('missing or empty impact section' in e for e in validate_governance.errors))
                text=text.replace('> **Guidance:** Briefly describe the change you are proposing.', 'A small change.')
                text=text.replace('> **Guidance:** What problem are you addressing, and who would benefit from solving it?', 'A problem for users.')
                text=text.replace('> **Guidance:** Explain what should change. Link to a design or example if one exists.', 'Change the specification.')
                text=text.replace('> **Guidance:** Describe the main impacts, risks and open questions. Consider compatibility, interoperability, security and privacy where relevant.', 'Compatibility needs review.')
                path.write_text(text)
                validate_governance.errors.clear()
                validate_governance.load('proposal')
                self.assertEqual(validate_governance.errors, [])
    def test_yaml_duplicate_keys_are_rejected(self):
        with self.assertRaises(ValueError): parse('---\nid: a\nid: b\n---\nbody')
    def test_unquoted_dates_are_normalized(self):
        self.assertEqual(parse('---\ncreated: 2026-12-01\n---\nbody')[0]['created'],'2026-12-01')
    def test_acceptance_needs_decision(self):
        data,_=parse((ROOT/'proposals/ODEP-0001.md').read_text()); data['status']='accepted'; data['decision']={'id':None,'date':None,'reference':None}
        schema=json.loads((ROOT/'schemas/proposal.schema.json').read_text())
        self.assertTrue(list(Draft202012Validator(schema,format_checker=FormatChecker()).iter_errors(data)))
    def test_superseded_proposal_requires_replacement(self):
        data,_=parse((ROOT/'proposals/ODEP-0001.md').read_text())
        validator=Draft202012Validator(json.loads((ROOT/'schemas/proposal.schema.json').read_text()))
        data['status']='superseded'
        data.pop('supersededBy', None)
        self.assertTrue(list(validator.iter_errors(data)))
        data['supersededBy']='ODEP-0002'
        self.assertFalse(list(validator.iter_errors(data)))

    def test_released_proposal_requires_versions_and_supporting_evidence(self):
        data,_=parse((ROOT/'proposals/ODEP-0001.md').read_text())
        validator=Draft202012Validator(json.loads((ROOT/'schemas/proposal.schema.json').read_text()),format_checker=FormatChecker())
        data['status']='released'
        data.pop('implementation', None)
        self.assertTrue(list(validator.iter_errors(data)))
        data['implementation']={'references': [], 'releasedIn': ['ODPS 4.3']}
        self.assertTrue(list(validator.iter_errors(data)))
        data['implementation']={'references': ['https://example.org/releases/4.3'], 'releasedIn': []}
        self.assertTrue(list(validator.iter_errors(data)))
        data['implementation']={'references': ['https://example.org/releases/4.3'], 'releasedIn': ['ODPS 4.3']}
        self.assertFalse(list(validator.iter_errors(data)))
    def test_submitted_proposal_requires_named_lead(self):
        data,_=parse((ROOT/'proposals/ODEP-0001.md').read_text())
        schema=json.loads((ROOT/'schemas/proposal.schema.json').read_text())
        validator=Draft202012Validator(schema,format_checker=FormatChecker())
        data['status']='draft'
        self.assertFalse(list(validator.iter_errors(data)))
        data['status']='proposed'
        data['lead']=None
        self.assertTrue(list(validator.iter_errors(data)))
        data['lead']={'name':'Proposal Lead'}
        data['implementation']['owner']={'name':'Implementation Owner'}
        self.assertFalse(list(validator.iter_errors(data)))
    def test_collaborators_are_optional_and_must_have_names(self):
        data,_=parse((ROOT/'proposals/ODEP-0001.md').read_text())
        schema=json.loads((ROOT/'schemas/proposal.schema.json').read_text())
        validator=Draft202012Validator(schema,format_checker=FormatChecker())
        self.assertFalse(list(validator.iter_errors(data)))
        data['collaborators']=[{'name':'Petri Linna'}]
        self.assertFalse(list(validator.iter_errors(data)))
        data['collaborators']=[{'name':' '}]
        self.assertTrue(list(validator.iter_errors(data)))
    def test_draft_cannot_jump_to_accepted(self):
        self.assertNotIn('accepted',TRANSITIONS['draft'])
        self.assertIn('accepted',TRANSITIONS['community-review'])
if __name__=='__main__': unittest.main()
