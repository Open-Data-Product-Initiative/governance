"""Publish TSC meetings as iCalendar (.ics) files built from the meeting schedule."""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

SITE = 'https://opendataproducts.org/governance/'
PAGE = SITE + 'tsc/meetings/'
FOLDER = 'tsc/meetings/'
SERIES_FILE = 'tsc-meetings.ics'
# Meeting records do not state a length; use an hour unless an event sets endsAt.
DEFAULT_DURATION = timedelta(hours=1)
SUMMARY = 'Open Data Products TSC meeting'


def _parse(timestamp):
    value = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
    if value.utcoffset() is None:
        raise ValueError('meeting times must include a time zone offset')
    return value


def _utc(value):
    return value.astimezone(timezone.utc).strftime('%Y%m%dT%H%M%SZ')


def _text(value):
    return (value.replace('\\', '\\\\').replace(';', '\\;').replace(',', '\\,')
            .replace('\r\n', '\\n').replace('\n', '\\n'))


def _fold(line):
    """Fold content lines at 75 octets without splitting UTF-8 characters (RFC 5545 3.1)."""
    parts, current, size = [], '', 0
    for character in line:
        width = len(character.encode('utf-8'))
        if size + width > (75 if not parts else 74):
            parts.append(current)
            current, size = '', 0
        current += character
        size += width
    parts.append(current)
    return '\r\n '.join(parts)


def all_meetings(root):
    """Return the announced next meeting and the published schedule, oldest first, without duplicates."""
    from meeting_index import scheduled_meetings  # imported here: meeting_index links to these files
    path = Path(root) / 'tsc/meetings/next-meeting.json'
    data = json.loads(path.read_text()) if path.exists() else {'nextMeeting': None}
    events = ([data['nextMeeting']] if data['nextMeeting'] is not None else []) + scheduled_meetings(Path(root))
    unique = {}
    for event in events:
        unique.setdefault(_parse(event['startsAt']), event)
    return [unique[start] for start in sorted(unique)]


def file_name(event):
    return f'tsc-{_parse(event["startsAt"]):%Y-%m-%d}.ics'


def calendar_url(event):
    return f'/governance/{FOLDER}calendar/{file_name(event)}'


def series_url(scheme='https'):
    return f'{scheme}://opendataproducts.org/governance/{FOLDER}{SERIES_FILE}'


def _event_lines(event, stamp):
    start = _parse(event['startsAt'])
    end = _parse(event['endsAt']) if event.get('endsAt') else start + DEFAULT_DURATION
    notes = [event.get('details', 'Participation details will be announced.')]
    if event.get('agendaUrl'):
        notes.append('Agenda: ' + event['agendaUrl'])
    if event.get('joinUrl'):
        notes.append('Join: ' + event['joinUrl'])
    notes.append('Meeting information: ' + PAGE)
    lines = ['BEGIN:VEVENT',
             f'UID:tsc-{start:%Y-%m-%d}@opendataproducts.org',
             f'DTSTAMP:{_utc(stamp)}',
             f'DTSTART:{_utc(start)}',
             f'DTEND:{_utc(end)}',
             f'SUMMARY:{_text(SUMMARY)}',
             f'DESCRIPTION:{_text(chr(10).join(notes))}',
             f'URL:{event.get("agendaUrl", PAGE)}']
    if event.get('joinUrl'):
        lines.append(f'LOCATION:{_text(event["joinUrl"])}')
    lines += ['STATUS:CONFIRMED', 'TRANSP:OPAQUE', 'END:VEVENT']
    return lines


def calendar(events, name, now=None):
    stamp = now or datetime.now(timezone.utc)
    lines = ['BEGIN:VCALENDAR', 'VERSION:2.0',
             'PRODID:-//Open Data Product Initiative//Governance site//EN',
             'CALSCALE:GREGORIAN', 'METHOD:PUBLISH', f'X-WR-CALNAME:{_text(name)}',
             'REFRESH-INTERVAL;VALUE=DURATION:P1D', 'X-PUBLISHED-TTL:P1D']
    for event in events:
        lines += _event_lines(event, stamp)
    lines.append('END:VCALENDAR')
    return '\r\n'.join(_fold(line) for line in lines) + '\r\n'


def write_calendars(root, out, now=None):
    """Write one file per meeting plus a subscribable file with every published meeting."""
    events = all_meetings(root)
    folder = Path(out) / FOLDER
    (folder / 'calendar').mkdir(parents=True, exist_ok=True)
    for event in events:
        start = _parse(event['startsAt'])
        name = f'{SUMMARY}, {start:%d %B %Y}'
        (folder / 'calendar' / file_name(event)).write_bytes(calendar([event], name, now).encode('utf-8'))
    (folder / SERIES_FILE).write_bytes(calendar(events, 'Open Data Products TSC meetings', now).encode('utf-8'))
    return len(events)
