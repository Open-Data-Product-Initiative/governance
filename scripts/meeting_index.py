"""Present historical meeting records grouped by year without altering them."""
import json
import re
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from urllib.parse import quote, urlsplit
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from hero_actions import hero_action
from meeting_calendar import calendar_url, series_url

BASE = 'https://github.com/Open-Data-Product-Initiative/governance/blob/main/'


def meeting_time(value, zone=None):
    """Parse a meeting time.

    With a named IANA time zone such as Asia/Dubai, a time written without an offset gets
    that zone's offset for its own date, so daylight-saving changes are applied per meeting.
    A time written with an offset must agree with the zone on that date.
    """
    moment = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if zone:
        try:
            tz = ZoneInfo(zone)
        except (ZoneInfoNotFoundError, ValueError):
            raise ValueError(f'unknown time zone: {zone}') from None
        if moment.utcoffset() is None:
            local = moment.replace(tzinfo=tz)
            if (local.astimezone(timezone.utc).astimezone(tz).replace(tzinfo=None) != moment
                    or local.replace(fold=1).utcoffset() != local.utcoffset()):
                raise ValueError(f'{value} is skipped or repeated by a clock change in {zone}; write it with an explicit offset')
            moment = local
        elif moment.utcoffset() != moment.astimezone(tz).utcoffset():
            raise ValueError(f'{value} does not match the {zone} offset on that date')
    if moment.utcoffset() is None:
        raise ValueError('meeting times need a time zone offset or a timeZone')
    return moment


def normalized(event, zone=None):
    """Return a copy of the event whose times carry the offset that applies on their date."""
    zone = event.get('timeZone', zone)
    result = dict(event)
    for field in ('startsAt', 'endsAt'):
        if event.get(field):
            result[field] = meeting_time(event[field], zone).isoformat()
    if zone:
        result['timeZone'] = zone
    return result


def announced_meeting(root):
    path = Path(root) / 'tsc/meetings/next-meeting.json'
    data = json.loads(path.read_text()) if path.exists() else {'nextMeeting': None}
    return normalized(data['nextMeeting']) if data.get('nextMeeting') else None


def scheduled_meetings(root):
    path = root / 'tsc/meetings/schedule-2027.json'
    if not path.exists():
        return []
    data = json.loads(path.read_text())
    url = data['joinUrl']
    parsed = urlsplit(url)
    if parsed.scheme != 'https' or not parsed.netloc:
        raise ValueError('schedule joinUrl must be an HTTPS URL')
    events = []
    for timestamp in data['startsAt']:
        event = normalized({'startsAt': timestamp, 'joinUrl': url,
                            'details': 'Open meeting; all are welcome to join.'}, data.get('timeZone'))
        start = datetime.fromisoformat(event['startsAt'])
        agenda = Path(f'tsc/meetings/{start:%Y}/tsc-{start:%Y-%m-%d}.md')
        if (root / agenda).is_file():
            event['agendaUrl'] = BASE + quote(agenda.as_posix(), safe='/')
        events.append(event)
    return sorted(events, key=lambda event: datetime.fromisoformat(event['startsAt'].replace('Z', '+00:00')))


def combined_meetings(root):
    """Use the announced meeting in place of the scheduled event on its local date."""
    announced = announced_meeting(root)
    events = ([announced] if announced else []) + scheduled_meetings(root)
    by_date = {}
    for event in events:
        date = datetime.fromisoformat(event['startsAt']).date()
        by_date.setdefault(date, event)
    return sorted(by_date.values(), key=lambda event: datetime.fromisoformat(event['startsAt']))


def upcoming_event(root, now=None):
    events = combined_meetings(root)
    for event in events:
        start = datetime.fromisoformat(event['startsAt'].replace('Z', '+00:00'))
        if start.utcoffset() is None:
            raise ValueError('next meeting startsAt must include a time zone offset')
        end = datetime.fromisoformat(event['endsAt'].replace('Z', '+00:00')) if event.get('endsAt') else start.replace(hour=23, minute=59, second=59)
        if end.utcoffset() is None or end < start:
            raise ValueError('next meeting endsAt must include an offset and follow startsAt')
        if (now or datetime.now(timezone.utc)) <= end:
            return event
    return None


def next_meeting(root, now=None):
    event = upcoming_event(root, now)
    if event:
        start = datetime.fromisoformat(event['startsAt'].replace('Z', '+00:00'))
        date = escape(start.strftime('%d %B %Y, %H:%M'))
        offset = start.strftime('%z')
        date += f' (UTC{offset[:3]}:{offset[3:]})'
        details = escape(event.get('details', 'Participation details will be announced.'))
        links = []
        for field, label in [('agendaUrl', 'View agenda'), ('joinUrl', 'Join meeting')]:
            if event.get(field):
                url = event[field]
                parsed = urlsplit(url)
                if parsed.scheme != 'https' or not parsed.netloc:
                    raise ValueError(f'{field} must be an HTTPS URL')
                links.append(f'<a href="{escape(url, quote=True)}">{label}</a>')
        if not event.get('joinUrl'):
            links.append('<a href="https://github.com/Open-Data-Product-Initiative/governance/issues">Contact the TSC for participation details</a>')
        links.append(f'<a href="{escape(calendar_url(event), quote=True)}" type="text/calendar">Add to calendar (.ics)</a>')
        actions = f'<div class="next-meeting-actions">{"".join(links)}</div>' if links else ''
        return (f'<section class="next-meeting" id="next-meeting"><div class="next-meeting-label">NEXT MEETING</div>'
                f'<h2>Upcoming TSC meeting</h2><p class="next-meeting-date"><time datetime="{escape(event["startsAt"], quote=True)}">{date}</time></p>'
                f'<p>{details}</p>{actions}</section>')
    return ('''<section class="next-meeting" id="next-meeting"><div class="next-meeting-label">NEXT MEETING</div>
<h2>Next meeting to be announced</h2><p>A date has not been published yet. <a href="https://github.com/Open-Data-Product-Initiative/governance/issues">Contact the TSC</a> for details or to participate.</p></section>''')


def schedule_section(root, now=None):
    events = combined_meetings(root)
    current = now or datetime.now(timezone.utc)
    next_event = upcoming_event(root, current)
    next_start = datetime.fromisoformat(next_event['startsAt'].replace('Z', '+00:00')) if next_event else None
    events = [event for event in events
              if datetime.fromisoformat(event['startsAt'].replace('Z', '+00:00')).replace(hour=23, minute=59, second=59) >= current
              and datetime.fromisoformat(event['startsAt'].replace('Z', '+00:00')) != next_start]
    if not events:
        return ''
    def date_list(items):
        def label(event):
            start = datetime.fromisoformat(event['startsAt'])
            offset = start.strftime('%z')
            return escape(start.strftime('%A, %d %B %Y, %H:%M') + f' (UTC{offset[:3]}:{offset[3:]})')
        dates = ''.join(f'<li><time datetime="{escape(event["startsAt"], quote=True)}">'
                        f'{label(event)}</time></li>' for event in items)
        return f'<ul class="meeting-schedule-dates">{dates}</ul>'
    remaining = events[3:]
    more = (f'<details class="meeting-schedule-more"><summary>Show all {len(events)} upcoming dates</summary>'
            f'{date_list(remaining)}</details>') if remaining else ''
    join_url = events[0].get('joinUrl')
    join = f'<a href="{escape(join_url, quote=True)}">Join the meeting</a>' if join_url else ''
    return (f'<section class="index-section meeting-schedule"><div class="index-section-heading">'
            f'<h2>More upcoming meetings</h2><p>Times are shown with the UTC offset for each meeting.</p></div>'
            f'{date_list(events[:3])}{more}<p class="meeting-schedule-actions">{join}'
            f'<a href="{escape(series_url(), quote=True)}" type="text/calendar">Add all meetings to calendar (.ics)</a>'
            f'<a href="{escape(series_url("webcal"), quote=True)}">Subscribe for updates</a></p></section>')


def meeting_index(root, now=None):
    root = Path(root)
    meetings = {}
    for path in (root / 'tsc/meetings').glob('20*/*.md'):
        year = path.parent.name
        if not re.fullmatch(r'\d{4}', year):
            continue
        text = path.read_text()
        heading = re.search(r'^#\s+(.+?)\s*$', text, re.MULTILINE)
        status = next((value for value in ('planned', 'confirmed')
                       if f'<!-- meeting-status: {value} -->' in text), None)
        title = heading.group(1) if heading else path.stem
        url = BASE + quote(path.relative_to(root).as_posix(), safe='/')
        meetings.setdefault(year, []).append((path.stem, title, url, status))
    sections = []
    for year in sorted(meetings, reverse=True):
        rows = []
        for _, title, url, status in sorted(meetings[year], reverse=True):
            label = f'{status.upper()} MEETING' if status else 'MEETING RECORD'
            action = 'View agenda and notes' if status else 'Read minutes'
            rows.append(f'<li><a class="meeting-index-row" href="{escape(url, quote=True)}">'
                        f'<span class="meeting-index-label">{label}</span><span class="meeting-index-title">{escape(title)}</span>'
                        f'<span class="meeting-index-action">{action}</span></a></li>')
        sections.append(f'<section class="index-section meeting-index-year" id="year-{year}">'
                        f'<div class="index-section-heading"><h2>{year}</h2><p>Meeting records</p></div>'
                        f'<ul class="meeting-index-list">{"".join(rows)}</ul></section>')
    content = ''.join(sections) if sections else '<section class="index-section"><p class="index-empty">No meeting records have been published yet.</p></section>'
    return ('''<main class="index-page"><div class="index-wrap"><nav class="index-breadcrumb" aria-label="Breadcrumb"><a href="/governance/">Governance</a><span aria-hidden="true">/</span><a href="/governance/tsc/">TSC</a><span aria-hidden="true">/</span><span>Meetings</span></nav>
<header class="index-header tsc-action-hero"><div class="tsc-hero-intro"><p class="index-eyebrow">TECHNICAL STEERING COMMITTEE</p><h1>TSC meetings</h1><p>Explore meeting records and follow the discussions and decisions that shaped the project.</p></div>''' + hero_action('#next-meeting', 'PARTICIPATE', 'Next TSC meeting', 'See meeting details') + '''</header>
''' + next_meeting(root, now) + schedule_section(root, now) + content + '</div></main>')
