import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from proposal_dates import proposal_record


class ProposalDateTests(unittest.TestCase):
    def test_dates_follow_history_and_preserve_existing_creation_date(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            subprocess.run(['git', 'init', '-q'], cwd=root, check=True)
            subprocess.run(['git', 'config', 'user.name', 'Test'], cwd=root, check=True)
            subprocess.run(['git', 'config', 'user.email', 'test@example.org'], cwd=root, check=True)
            path = root / 'ODEP-0003.md'
            path.write_text('---\nid: ODEP-0003\n---\nDraft\n')
            self.assertIsNone(proposal_record(path, root)['created'])
            self.assertIsNone(proposal_record(path, root)['updated'])
            for day in ('2026-01-02', '2026-02-03'):
                path.write_text(path.read_text() + day + '\n')
                subprocess.run(['git', 'add', path.name], cwd=root, check=True)
                env = dict(os.environ, GIT_AUTHOR_DATE=day+'T12:00:00+00:00', GIT_COMMITTER_DATE=day+'T12:00:00+00:00')
                subprocess.run(['git', 'commit', '-qm', day], cwd=root, env=env, check=True)
            record = proposal_record(path, root)
            self.assertEqual(record['created'], '2026-01-02')
            self.assertEqual(record['updated'], '2026-02-03')
            path.write_text(path.read_text().replace('id: ODEP-0003', "id: ODEP-0003\ncreated: '2025-12-01'\nupdated: '2025-12-01'"))
            record = proposal_record(path, root)
            self.assertEqual(record['created'], '2025-12-01')
            self.assertEqual(record['updated'], '2026-02-03')


if __name__ == '__main__': unittest.main()
