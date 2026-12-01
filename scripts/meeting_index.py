"""Present historical meeting records grouped by year without altering them."""
import re
from html import escape
from pathlib import Path
from urllib.parse import quote

BASE = 'https://github.com/Open-Data-Product-Initiative/governance/blob/main/'


def meeting_index(root):
    root = Path(root)
    meetings = {}
    for path in (root / 'tsc/meetings').glob('20*/*.md'):
        year = path.parent.name
        if not re.fullmatch(r'\d{4}', year):
            continue
        heading = re.search(r'^#\s+(.+?)\s*$', path.read_text(), re.MULTILINE)
        title = heading.group(1) if heading else path.stem
        url = BASE + quote(path.relative_to(root).as_posix(), safe='/')
        meetings.setdefault(year, []).append((path.stem, title, url))
    sections = []
    for year in sorted(meetings, reverse=True):
        rows = []
        for _, title, url in sorted(meetings[year], reverse=True):
            rows.append(f'<li><a class="meeting-index-row" href="{escape(url, quote=True)}">'
                        f'<span class="meeting-index-label">MEETING RECORD</span><span class="meeting-index-title">{escape(title)}</span>'
                        f'<span class="meeting-index-action">Read minutes</span></a></li>')
        sections.append(f'<section class="index-section meeting-index-year" id="year-{year}">'
                        f'<div class="index-section-heading"><h2>{year}</h2><p>Meeting records</p></div>'
                        f'<ul class="meeting-index-list">{"".join(rows)}</ul></section>')
    content = ''.join(sections) if sections else '<section class="index-section"><p class="index-empty">No meeting records have been published yet.</p></section>'
    return ('''<main class="index-page"><div class="index-wrap"><nav class="index-breadcrumb" aria-label="Breadcrumb"><a href="/governance/">Governance</a><span aria-hidden="true">/</span><a href="/governance/tsc/">TSC</a><span aria-hidden="true">/</span><span>Meetings</span></nav>
<header class="index-header"><p class="index-eyebrow">TECHNICAL STEERING COMMITTEE</p><h1>TSC meetings</h1><p>Explore meeting records and follow the discussions and decisions that shaped the project.</p></header>
<div class="index-callout"><strong>Meeting schedule</strong><span>A current schedule has not yet been verified. <a href="https://github.com/Open-Data-Product-Initiative/governance/issues">Contact the TSC</a> to request details.</span></div>''' + content + '</div></main>')
