import unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from validate_governance import parse

ROOT = Path(__file__).resolve().parents[1]

class IssueTemplateTests(unittest.TestCase):
    def test_markdown_templates_are_discoverable_and_proposal_is_brief(self):
        folder = ROOT / '.github/ISSUE_TEMPLATE'
        for name in ('proposal.md', 'feature_request_template.md', 'issue_template.md'):
            metadata, body = parse((folder / name).read_text())
            self.assertTrue(metadata.get('name'), name)
            self.assertTrue(metadata.get('about'), name)
        _, body = parse((folder / 'proposal.md').read_text())
        self.assertEqual(sum(line.startswith('## ') for line in body.splitlines()), 4)

if __name__ == '__main__': unittest.main()
