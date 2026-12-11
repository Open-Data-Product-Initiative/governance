"""Add newly imported nominations to the next upcoming TSC agenda."""
import html
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

import yaml
from meeting_index import announced_meeting, scheduled_meetings

BASE = 'https://github.com/Open-Data-Product-Initiative/governance/blob/main/'


def update_agenda(root, created, now=None):
    root = Path(root)
    folder = root / 'tsc/meetings'
    pending_file = folder / 'pending-nominations.json'
    pending = json.loads(pending_file.read_text()) if pending_file.exists() else []
    pending = list(dict.fromkeys(pending + created))
    if not pending:
        return
    config_file = folder / 'next-meeting.json'
    config = json.loads(config_file.read_text()) if config_file.exists() else {'nextMeeting': None}
    announced = announced_meeting(root)
    events = ([announced] if announced else []) + scheduled_meetings(root)
    current = now or datetime.now(timezone.utc)
    future = []
    for event in events:
        start = datetime.fromisoformat(event['startsAt'].replace('Z', '+00:00'))
        if start.utcoffset() is None:
            raise ValueError('Meeting start must include a time zone')
        if start > current:
            future.append((start, event))
    if not future:
        pending_file.write_text(json.dumps(pending, indent=2) + '\n')
        print('No future meeting; nominations remain queued for an agenda.')
        return
    start, event = min(future, key=lambda pair: pair[0])
    url = event.get('agendaUrl')
    if url:
        if not url.startswith(BASE):
            raise ValueError('Meeting agenda must be in this governance repository on main')
        relative = Path(url[len(BASE):])
        if not re.fullmatch(r'tsc/meetings/\d{4}/tsc-\d{4}-\d{2}-\d{2}\.md', relative.as_posix()):
            raise ValueError('Unexpected meeting agenda path')
        agenda = root / relative
        if not agenda.is_file():
            raise ValueError('Configured meeting agenda does not exist')
        text = agenda.read_text()
    else:
        relative = Path(f'tsc/meetings/{start:%Y}/tsc-{start:%Y-%m-%d}.md')
        agenda = root / relative
        if agenda.exists():
            text = agenda.read_text()
        else:
            join = event.get('joinUrl', '')
            if join and (urlsplit(join).scheme != 'https' or not urlsplit(join).netloc):
                raise ValueError('Meeting join URL must be HTTPS')
            text = (f'# TSC meeting – {start.day} {start:%B %Y}\n\n'
                    '<!-- meeting-status: planned -->\n\n'
                    '**Status:** Planned. Agenda items are proposed; outcomes will be recorded after discussion.\n\n'
                    f'- **Time:** {start:%H:%M} (UTC{start:%z})\n'
                    + (f'- **Meeting:** [Join the open meeting]({join})\n' if join else '')
                    + '\n## Proposed agenda\n\n## Attendance\n\nTo be recorded.\n\n'
                    '## Discussion notes\n\nTo be recorded.\n\n## Decisions\n\nNo decisions recorded.\n\n'
                    '## Action items\n\nTo be recorded.\n')
        event = {**event, 'agendaUrl': BASE + relative.as_posix()}
        config['nextMeeting'] = event
        config_file.write_text(json.dumps(config, indent=2) + '\n')
    section = re.search(r'(?m)^## Proposed agenda\s*\n', text)
    if not section:
        raise ValueError(f'No proposed agenda section in {relative}')
    end = re.search(r'(?m)^## ', text[section.end():])
    stop = section.end() + end.start() if end else len(text)
    items = text[section.end():stop]
    numbers = [int(n) for n in re.findall(r'(?m)^\s*(\d+)\. ', items)]
    for ident in pending:
        proposal = root / 'proposals' / f'{ident}.md'
        meta = yaml.safe_load(proposal.read_text().split('---', 2)[1])
        if re.search(rf'\b{re.escape(ident)}\b', items):
            continue
        title = html.escape(meta['title'], quote=False).replace('[', '&#91;').replace(']', '&#93;')
        link = os.path.relpath(proposal, agenda.parent)
        number = max(numbers, default=0) + 1
        numbers.append(number)
        items = items.rstrip() + f'\n\n{number}. Consider [{title} ({ident})]({link}).\n\n'
    agenda.parent.mkdir(parents=True, exist_ok=True)
    agenda.write_text(text[:section.end()] + items + text[stop:])
    if pending_file.exists():
        pending_file.unlink()
    print(f'Added nominations to {relative}')
