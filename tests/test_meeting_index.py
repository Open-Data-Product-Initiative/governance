import sys
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from meeting_index import meeting_index

class MeetingIndexTests(unittest.TestCase):
    def test_groups_years_and_preserves_record_titles(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for year, name, title in [('2024','tsc-2024-01-01.md','Older'), ('2026','tsc-2026-01-01.md','Early'), ('2026','tsc-2026-12-01.md','New <meeting>')]:
                folder = root / 'tsc' / 'meetings' / year
                folder.mkdir(parents=True, exist_ok=True)
                (folder / name).write_text('# ' + title + '\n')
            (root / 'tsc/meetings/2026/tsc-2026-12-01.md').write_text('# New <meeting>\n<!-- meeting-status: planned -->\n')
            page = meeting_index(root)
            self.assertIn('PLANNED MEETING', page)
            self.assertIn('View agenda and notes', page)
            self.assertIn('Read minutes', page)
            self.assertLess(page.index('id="year-2026"'), page.index('id="year-2024"'))
            self.assertLess(page.index('New &lt;meeting&gt;'), page.index('Early'))
            self.assertIn('/tsc/meetings/2026/tsc-2026-12-01.md', page)
    def test_empty_state(self):
        with tempfile.TemporaryDirectory() as directory:
            page = meeting_index(directory)
            self.assertIn('No meeting records have been published yet.', page)
            self.assertIn('Next meeting to be announced', page)
            self.assertIn('href="#next-meeting"', page)
            self.assertIn('id="next-meeting"', page)

    def test_upcoming_meeting_and_expiry(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory) / 'tsc/meetings'
            folder.mkdir(parents=True)
            path = folder / 'next-meeting.json'
            event = {'startsAt':'2027-01-15T15:00:00+04:00', 'endsAt':'2027-01-15T16:00:00+04:00',
                     'details':'Online & open', 'agendaUrl':'https://example.org/agenda', 'joinUrl':'https://example.org/join'}
            path.write_text(json.dumps({'nextMeeting': event}))
            page = meeting_index(directory, datetime(2027, 1, 15, 10, tzinfo=timezone.utc))
            self.assertIn('15 January 2027, 15:00 (UTC+04:00)', page)
            self.assertIn('id="next-meeting"', page)
            self.assertIn('Online &amp; open', page)
            self.assertIn('href="https://example.org/join"', page)
            self.assertLess(page.index('NEXT MEETING'), page.index('No meeting records'))
            page = meeting_index(directory, datetime(2027, 1, 15, 13, tzinfo=timezone.utc))
            self.assertIn('Next meeting to be announced', page)
            event.pop('joinUrl')
            path.write_text(json.dumps({'nextMeeting': event}))
            page = meeting_index(directory, datetime(2027, 1, 15, 10, tzinfo=timezone.utc))
            self.assertIn('Contact the TSC for participation details', page)
            event['joinUrl'] = 'javascript:alert(1)'
            path.write_text(json.dumps({'nextMeeting': event}))
            with self.assertRaises(ValueError):
                meeting_index(directory, datetime(2027, 1, 15, 10, tzinfo=timezone.utc))

    def test_schedule_advances_after_existing_meeting(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory) / 'tsc/meetings'
            folder.mkdir(parents=True)
            (folder / 'next-meeting.json').write_text(json.dumps({'nextMeeting': {'startsAt': '2026-12-11T17:00:00+04:00'}}))
            (folder / 'schedule-2027.json').write_text(json.dumps({'joinUrl': 'https://example.org/join', 'startsAt': ['2027-02-16T19:00:00+04:00', '2027-01-19T19:00:00+04:00']}))
            before = meeting_index(directory, datetime(2026, 12, 1, tzinfo=timezone.utc))
            self.assertIn('11 December 2026, 17:00', before)
            after = meeting_index(directory, datetime(2027, 1, 20, tzinfo=timezone.utc))
            self.assertIn('16 February 2027, 19:00', after)
            self.assertIn('19 January', after)
            self.assertIn('href="https://example.org/join"', after)
            self.assertIn('Next meeting to be announced', meeting_index(directory, datetime(2027, 3, 1, tzinfo=timezone.utc)))

if __name__ == '__main__': unittest.main()
