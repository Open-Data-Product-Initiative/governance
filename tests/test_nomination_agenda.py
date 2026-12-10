import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from nomination_agenda import BASE, update_agenda
from import_tsc_nominations import import_issues, MARKER


class NominationAgendaTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / 'tsc/meetings').mkdir(parents=True)
        (self.root / 'proposals').mkdir()
        (self.root / 'proposals/ODEP-0009.md').write_text('---\ntitle: "TSC nomination: Petr"\n---\n')
        self.now = datetime(2026, 12, 10, tzinfo=timezone.utc)

    def test_existing_next_agenda_is_updated_once(self):
        path = self.root / 'tsc/meetings/2026/tsc-2026-12-11.md'
        path.parent.mkdir()
        path.write_text('# Meeting\n\n## Proposed agenda\n\n1. Welcome.\n\n## Decisions\n\nNone.\n')
        (self.root / 'tsc/meetings/next-meeting.json').write_text(json.dumps({'nextMeeting': {
            'startsAt': '2026-12-11T17:00:00+04:00', 'agendaUrl': BASE + path.relative_to(self.root).as_posix()}}))
        update_agenda(self.root, ['ODEP-0009'], self.now)
        update_agenda(self.root, ['ODEP-0009'], self.now)
        text = path.read_text()
        self.assertEqual(text.count('ODEP-0009'), 2)  # label and link
        self.assertIn('2. Consider [TSC nomination: Petr (ODEP-0009)](../../../proposals/ODEP-0009.md).', text)
        self.assertIn('## Decisions\n\nNone.', text)

    def test_pending_is_queued_then_scheduled_agenda_created(self):
        update_agenda(self.root, ['ODEP-0009'], self.now)
        pending = self.root / 'tsc/meetings/pending-nominations.json'
        self.assertEqual(json.loads(pending.read_text()), ['ODEP-0009'])
        (self.root / 'tsc/meetings/schedule-2027.json').write_text(json.dumps({
            'joinUrl': 'https://meet.example.org/meeting', 'startsAt': ['2027-01-19T19:00:00+04:00']}))
        update_agenda(self.root, [], self.now)
        agenda = self.root / 'tsc/meetings/2027/tsc-2027-01-19.md'
        self.assertIn('TSC nomination: Petr (ODEP-0009)', agenda.read_text())
        self.assertFalse(pending.exists())
        self.assertEqual(json.loads((self.root / 'tsc/meetings/next-meeting.json').read_text())['nextMeeting']['agendaUrl'],
                         BASE + 'tsc/meetings/2027/tsc-2027-01-19.md')

    def test_past_meeting_is_not_used(self):
        (self.root / 'tsc/meetings/next-meeting.json').write_text(json.dumps({'nextMeeting': {
            'startsAt': '2026-12-09T17:00:00+04:00'}}))
        update_agenda(self.root, ['ODEP-0009'], self.now)
        self.assertTrue((self.root / 'tsc/meetings/pending-nominations.json').exists())

    def test_scheduled_meeting_uses_existing_agenda(self):
        path = self.root / 'tsc/meetings/2027/tsc-2027-01-19.md'
        path.parent.mkdir()
        path.write_text('# Meeting\n\n## Proposed agenda\n\n1. Welcome.\n\n## Decisions\n\nNone.\n')
        (self.root / 'tsc/meetings/schedule-2027.json').write_text(json.dumps({
            'joinUrl': 'https://meet.example.org/meeting', 'startsAt': ['2027-01-19T19:00:00+04:00']}))
        update_agenda(self.root, ['ODEP-0009'], self.now)
        self.assertIn('2. Consider [TSC nomination: Petr (ODEP-0009)]', path.read_text())
        self.assertIn('## Decisions\n\nNone.', path.read_text())

    def test_new_consented_issue_is_imported_and_added_to_agenda(self):
        path = self.root / 'tsc/meetings/2026/tsc-2026-12-11.md'
        path.parent.mkdir()
        path.write_text('# Meeting\n\n## Proposed agenda\n\n1. Welcome.\n')
        (self.root / 'tsc/meetings/next-meeting.json').write_text(json.dumps({'nextMeeting': {
            'startsAt': '2026-12-11T17:00:00+04:00', 'agendaUrl': BASE + path.relative_to(self.root).as_posix()}}))
        issue = {'number': 99, 'title': 'Ada Example', 'state': 'open', 'html_url': 'https://example.com/99',
                 'body': MARKER + '\n- [x] I confirm the nominee agrees to this public nomination and publication of the information provided.'}
        created = import_issues([issue], self.root)
        update_agenda(self.root, created, self.now)
        self.assertEqual(created, ['ODEP-0010'])
        self.assertIn('TSC nomination: Ada Example (ODEP-0010)', path.read_text())


if __name__ == '__main__':
    unittest.main()
