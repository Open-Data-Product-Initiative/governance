import sys
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from meeting_calendar import calendar, write_calendars
from meeting_index import meeting_index

NOW = datetime(2026, 12, 1, tzinfo=timezone.utc)


def unfold(text):
    return text.replace('\r\n ', '')


class MeetingCalendarTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.root = Path(self.directory.name)
        folder = self.root / 'tsc/meetings'
        (folder / '2027').mkdir(parents=True)
        (folder / '2027/tsc-2027-01-19.md').write_text('# TSC meeting\n<!-- meeting-status: planned -->\n')
        (folder / 'next-meeting.json').write_text(json.dumps({'nextMeeting': {
            'startsAt': '2026-12-11T17:00:00+04:00', 'details': 'Open meeting; all are welcome, really.',
            'joinUrl': 'https://example.org/join', 'agendaUrl': 'https://example.org/agenda'}}))
        (folder / 'schedule-2027.json').write_text(json.dumps({'joinUrl': 'https://example.org/join', 'startsAt': [
            '2027-02-16T19:00:00+04:00', '2027-01-19T19:00:00+04:00', '2026-12-11T17:00:00+04:00']}))

    def tearDown(self):
        self.directory.cleanup()

    def test_writes_one_file_per_meeting_and_a_series(self):
        out = self.root / '_site'
        self.assertEqual(write_calendars(self.root, out, NOW), 3)
        single = (out / 'tsc/meetings/calendar/tsc-2026-12-11.ics').read_bytes().decode()
        self.assertTrue(single.startswith('BEGIN:VCALENDAR\r\nVERSION:2.0\r\n'))
        self.assertTrue(single.endswith('END:VCALENDAR\r\n'))
        self.assertEqual(single.count('BEGIN:VEVENT'), 1)
        lines = unfold(single).split('\r\n')
        # 17:00 at UTC+04:00 is 13:00 UTC; without endsAt the meeting lasts an hour.
        self.assertIn('DTSTART:20261211T130000Z', lines)
        self.assertIn('DTEND:20261211T140000Z', lines)
        self.assertIn('UID:tsc-2026-12-11@opendataproducts.org', lines)
        self.assertIn('LOCATION:https://example.org/join', lines)
        self.assertIn('URL:https://example.org/agenda', lines)
        description = next(line for line in lines if line.startswith('DESCRIPTION:'))
        self.assertIn('all are welcome\\, really.\\nAgenda: https://example.org/agenda\\nJoin: https://example.org/join', description)
        series = (out / 'tsc/meetings/tsc-meetings.ics').read_bytes().decode()
        self.assertEqual(series.count('BEGIN:VEVENT'), 3, 'a meeting in both files is listed once')
        self.assertLess(series.index('DTSTART:20261211'), series.index('DTSTART:20270119'))
        self.assertIn('DTSTART:20270119T150000Z', series)
        self.assertIn('/tsc/meetings/2027/tsc-2027-01-19.md', unfold(series))
        self.assertTrue((out / 'tsc/meetings/calendar/tsc-2027-02-16.ics').is_file())

    def test_lines_are_folded_at_75_octets(self):
        event = {'startsAt': '2027-01-19T19:00:00+04:00', 'endsAt': '2027-01-19T20:30:00+04:00',
                 'details': 'Überlänge ' * 30}
        text = calendar([event], 'Test', NOW)
        for line in text.split('\r\n'):
            self.assertLessEqual(len(line.encode('utf-8')), 75)
        self.assertIn('DTEND:20270119T163000Z', text)
        self.assertIn('Überlänge ' * 30, unfold(text).replace('\\n', '\n'))

    def test_page_links_to_calendar_files(self):
        page = meeting_index(self.root, NOW)
        block = page.split('id="next-meeting"', 1)[1].split('</section>', 1)[0]
        self.assertIn('href="/governance/tsc/meetings/calendar/tsc-2026-12-11.ics"', block)
        schedule = page.split('<section class="index-section meeting-schedule">', 1)[1].split('</section>', 1)[0]
        self.assertIn('href="https://opendataproducts.org/governance/tsc/meetings/tsc-meetings.ics"', schedule)
        self.assertIn('href="webcal://opendataproducts.org/governance/tsc/meetings/tsc-meetings.ics"', schedule)

if __name__ == '__main__': unittest.main()
