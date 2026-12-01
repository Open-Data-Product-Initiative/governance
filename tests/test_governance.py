import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from validate_governance import parse, TRANSITIONS
from jsonschema import Draft202012Validator, FormatChecker
import json
ROOT=Path(__file__).resolve().parents[1]
class GovernanceTests(unittest.TestCase):
    def test_yaml_duplicate_keys_are_rejected(self):
        with self.assertRaises(ValueError): parse('---\nid: a\nid: b\n---\nbody')
    def test_unquoted_dates_are_normalized(self):
        self.assertEqual(parse('---\ncreated: 2026-12-01\n---\nbody')[0]['created'],'2026-12-01')
    def test_acceptance_needs_decision(self):
        data,_=parse((ROOT/'proposals/ODEP-0001.md').read_text()); data['status']='accepted'; data['decision']={'id':None,'date':None,'reference':None}
        schema=json.loads((ROOT/'schemas/proposal.schema.json').read_text())
        self.assertTrue(list(Draft202012Validator(schema,format_checker=FormatChecker()).iter_errors(data)))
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
