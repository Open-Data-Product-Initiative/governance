import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from import_tsc_nominations import import_issues, MARKER


class NominationImportTests(unittest.TestCase):
    def test_existing_nomination_prefix_is_not_duplicated(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'proposals').mkdir()
            issue = {'number': 83, 'title': 'TSC nomination: Petr Mikeska (Dawiso)', 'state': 'open',
                     'html_url': 'https://example.com/83', 'body': MARKER + '\n- [x] I confirm the nominee agrees to this public nomination and publication of the information provided.'}
            self.assertEqual(import_issues([issue], root), ['ODEP-0001'])
            text = (root / 'proposals/ODEP-0001.md').read_text()
            self.assertEqual(__import__('yaml').safe_load(text.split('---', 2)[1])['title'], issue['title'])
            self.assertIn('# ' + issue['title'], text)

    def test_consent_idempotence_and_inert_content(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'proposals').mkdir()
            issue = {'number': 4, 'title': 'Nomination: <Alex> & team', 'state': 'open', 'html_url': 'https://github.com/example/repo/issues/4',
                     'body': MARKER + '\n- [x] I confirm the nominee agrees to this public nomination and publication of the information provided.\n<script>alert(1)</script> [bad](missing.md)'}
            self.assertEqual(import_issues([issue], root), ['ODEP-0001'])
            text = (root / 'proposals/ODEP-0001.md').read_text()
            self.assertIn('&lt;script&gt;', text)
            self.assertNotIn('[bad](missing.md)', text)
            self.assertIn('status: draft', text)
            self.assertEqual(__import__('yaml').safe_load(text.split('---', 2)[1])['title'], 'TSC nomination: Nomination: <Alex> & team')
            self.assertIn('# TSC nomination: Nomination: &lt;Alex&gt; &amp; team', text)
            self.assertEqual(import_issues([issue], root), [])

    def test_skips_unconsented_unrelated_and_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'proposals').mkdir()
            base = {'number': 1, 'state': 'open', 'html_url': 'https://example.com/1'}
            self.assertEqual(import_issues([{**base, 'body': MARKER + '\n- [ ] I confirm the nominee agrees to this public nomination and publication of the information provided.'},
                                            {**base, 'number': 2, 'body': 'Other issue'},
                                            {**base, 'number': 3, 'state': 'closed', 'body': MARKER}], root), [])


if __name__ == '__main__':
    unittest.main()
