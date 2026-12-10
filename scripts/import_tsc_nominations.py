#!/usr/bin/env python3
"""Turn explicitly consented public nomination issues into draft proposals."""
import html
import json
import re
import subprocess
from pathlib import Path

import yaml
from nomination_agenda import update_agenda

ROOT = Path(__file__).resolve().parents[1]
MARKER = '<!-- tsc-nomination-v1 -->'
CONSENT = re.compile(r'^\s*- \[[xX]\] I confirm the nominee agrees to this public nomination and publication of the information provided\.\s*$', re.M)


def import_issues(issues, root=ROOT):
    folder = root / 'proposals'
    existing = list(folder.glob('ODEP-*.md'))
    numbers = [int(p.stem[5:]) for p in existing if re.fullmatch(r'ODEP-\d{4,}', p.stem)]
    sources = set()
    for path in existing:
        text = path.read_text(encoding='utf-8')
        match = re.match(r'\A---\s*\n(.*?)\n---\s*\n', text, re.S)
        if match:
            metadata = yaml.safe_load(match.group(1)) or {}
            if isinstance(metadata, dict) and metadata.get('discussion'):
                sources.add(metadata['discussion'])
    created = []
    for issue in sorted(issues, key=lambda item: item['number']):
        body = issue.get('body') or ''
        url = issue['html_url']
        if issue.get('pull_request') or issue.get('state') != 'open' or MARKER not in body or not CONSENT.search(body) or url in sources:
            continue
        number = max(numbers, default=0) + 1
        numbers.append(number)
        ident = f'ODEP-{number:04d}'
        issue_title = issue['title']
        title = issue_title if issue_title.lower().startswith('tsc nomination:') else f'TSC nomination: {issue_title}'
        heading = html.escape(title, quote=True).replace('[', '&#91;').replace(']', '&#93;')
        metadata = {'id': ident, 'title': title, 'type': 'governance', 'status': 'draft',
                    'lead': None, 'collaborators': [], 'specifications': [],
                    'products': [], 'targetReleases': {}, 'discussion': url}
        # Render issue content as inert text, not executable HTML or live Markdown.
        content = html.escape(body.replace(MARKER, '').strip(), quote=True).replace('[', '&#91;').replace(']', '&#93;')
        record = ('---\n' + yaml.safe_dump(metadata, sort_keys=False, allow_unicode=True) + '---\n\n'
                  f'# {heading}\n\n## Summary\n\n'
                  f'Public TSC membership nomination submitted in [issue #{issue["number"]}]({url}). '
                  'This draft records an application for consideration; it does not appoint a member or confer voting rights.\n\n'
                  '## Problem Statement\n\nThe TSC needs to consider this nomination under the membership process.\n\n'
                  '## Proposed Changes\n\nConsider the nomination and record any authorized decision. The submitted information is reproduced below.\n\n'
                  f'<pre>{content}</pre>\n\n'
                  '## Impact and open questions\n\nConfirm eligibility, participation, conflicts and the applicable decision process.\n\n'
                  '## Decision History\n\nDraft. No decision has been recorded.\n')
        (folder / f'{ident}.md').write_text(record, encoding='utf-8')
        sources.add(url)
        created.append(ident)
    return created


def main():
    result = subprocess.run(['gh', 'api', '--paginate', '--slurp', 'repos/{owner}/{repo}/issues?state=open&per_page=100'],
                            check=True, capture_output=True, text=True)
    pages = json.loads(result.stdout)
    created = import_issues([issue for page in pages for issue in page])
    update_agenda(ROOT, created)
    print('Created: ' + ', '.join(created) if created else 'No new consented nominations.')


if __name__ == '__main__':
    main()
