import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
import yaml
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from members import load_members
from membership_pages import tsc_members, join_page

class MembershipTests(unittest.TestCase):
    def test_existing_participants_and_maintainers_are_not_assumed_voters(self):
        data, errors = load_members(ROOT)
        self.assertEqual(errors, [])
        self.assertEqual(len(data['members']), 14)
        self.assertEqual(sum(m['votingStatus'] == 'voting' for m in data['members']), 10)
        people = {m['id']: m for m in data['members']}
        self.assertIn('ODPS', people['jarkko-moilanen']['maintains'])
        self.assertIn('ODPG', people['zaher-abou-shakra']['maintains'])
        self.assertEqual(people['manfred-sorg']['maintains'], [])
        existing = [m for m in data['members'] if m['status'] == 'existing_tsc_member']
        self.assertEqual(len(existing), 10)
        self.assertTrue(all('tsc_member' in m['roles'] and m.get('membershipEvidence') for m in existing))
        self.assertIn('Current TSC voting members', tsc_members(data))
        self.assertIn('Voting member', tsc_members(data))
        self.assertIn('tsc-nomination.md', join_page())

    def test_duplicate_and_unsubstantiated_appointments_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            (root/'tsc').mkdir(); (root/'schemas').mkdir(); (root/'decisions').mkdir()
            shutil.copy(ROOT/'schemas/members.schema.json', root/'schemas/members.schema.json')
            member=load_members(ROOT)[0]['members'][0]
            (root/'tsc/members.yaml').write_text(yaml.safe_dump({'members':[member, member]}))
            self.assertTrue(any('duplicate member id' in issue for issue in load_members(root)[1]))
            member.update(votingStatus='voting', status='active', appointmentDate='2026-12-01', appointmentDecision='DEC-9999', roles=['tsc_member'])
            (root/'tsc/members.yaml').write_text(yaml.safe_dump({'members':[member]}))
            self.assertTrue(any('does not exist' in issue for issue in load_members(root)[1]))
            member['appointmentDecision']=None
            (root/'tsc/members.yaml').write_text(yaml.safe_dump({'members':[member]}))
            self.assertTrue(load_members(root)[1])
            member['status']='existing_tsc_member'
            member.pop('membershipEvidence', None)
            (root/'tsc/members.yaml').write_text(yaml.safe_dump({'members':[member]}))
            self.assertTrue(load_members(root)[1])

    def test_public_registry_and_join_page_are_generated(self):
        import subprocess
        subprocess.run([sys.executable,'scripts/generate_site.py'],cwd=ROOT,check=True,capture_output=True)
        data=json.loads((ROOT/'_site/members.json').read_text())
        self.assertEqual(len(data['members']),14)
        join=(ROOT/'_site/tsc/join/index.html').read_text()
        self.assertIn('Help shape the future of data product standards', join)
        self.assertIn('tsc-nomination.md', join)
        self.assertIn('/governance/tsc/role/', join)
        tsc=(ROOT/'_site/tsc/index.html').read_text()
        self.assertIn('/governance/tsc/role/', tsc.split('</header>', 1)[0])
        self.assertIn('/governance/tsc/role/', join.split('</header>', 1)[0])
        role=(ROOT/'_site/tsc/role/index.html').read_text()
        self.assertIn('What being a TSC member means', role)
        self.assertIn('tsc-nomination.md', role)
        self.assertIn('not a count of deployments using ODPS', role)
        self.assertIn('Individual appointments and voting rights require an authorized decision', join)
        for page, target in ((tsc, '/governance/tsc/role/'), (join, 'tsc-nomination.md'),
                             (role, '/governance/tsc/join/')):
            header = page.split('</header>', 1)[0]
            self.assertIn('tsc-action-hero', header)
            action = header.split('<a class="hero-action"', 1)[1].split('</a>', 1)[0]
            self.assertIn(target, action)

if __name__=='__main__': unittest.main()
