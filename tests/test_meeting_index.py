import sys
import tempfile
import unittest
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
            page = meeting_index(root)
            self.assertLess(page.index('id="year-2026"'), page.index('id="year-2024"'))
            self.assertLess(page.index('New &lt;meeting&gt;'), page.index('Early'))
            self.assertIn('/tsc/meetings/2026/tsc-2026-12-01.md', page)
    def test_empty_state(self):
        with tempfile.TemporaryDirectory() as directory:
            self.assertIn('No meeting records have been published yet.', meeting_index(directory))

if __name__ == '__main__': unittest.main()
