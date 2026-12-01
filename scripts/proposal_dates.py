"""Derive proposal dates from committed Git history for generated views."""
import subprocess
from validate_governance import parse


def proposal_record(path, root):
    data, _ = parse(path.read_text())
    result = subprocess.run(
        ['git', 'log', '--follow', '--format=%cI', '--', str(path.relative_to(root))],
        cwd=root, capture_output=True, text=True,
    )
    dates = [line[:10] for line in result.stdout.splitlines() if line.strip()] if result.returncode == 0 else []
    # Existing records may predate their import into this repository.
    data['created'] = data.get('created') or (dates[-1] if dates else None)
    data['updated'] = dates[0] if dates else data.get('updated')
    return data
