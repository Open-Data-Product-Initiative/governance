import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import validate_governance as governance

class ExpeditedReviewTests(unittest.TestCase):
    def test_early_acceptance_requires_recorded_exception(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for folder in ('schemas', 'proposals', 'decisions'):
                (root/folder).mkdir()
            for name in ('proposal.schema.json', 'decision.schema.json'):
                shutil.copy(ROOT/'schemas'/name, root/'schemas'/name)
            subprocess.run(['git','init','-q'], cwd=root, check=True)
            subprocess.run(['git','config','user.name','Test'], cwd=root, check=True)
            subprocess.run(['git','config','user.email','test@example.org'], cwd=root, check=True)
            proposal={'id':'ODEP-0003', 'title':'Example', 'type':'governance', 'status':'draft', 'lead':{'name':'Lead'}, 'specifications':[]}
            body='\n# Example\n\n## Summary\nSummary.\n\n## Problem Statement\nProblem.\n\n## Proposed Changes\nChanges.\n\n## Impact and open questions\nImpact.\n\n## Decision History\nHistory.\n'
            def write(path, data, content): path.write_text('---\n'+yaml.safe_dump(data,sort_keys=False)+'---\n'+content)
            write(root/'proposals/ODEP-0003.md',proposal,body)
            subprocess.run(['git','add','.'],cwd=root,check=True)
            subprocess.run(['git','commit','-qm','draft'],cwd=root,check=True)
            proposal.update(status='accepted', decision={'id':'DEC-0002','date':'2026-12-01','reference':'../decisions/DEC-0002.md'})
            write(root/'proposals/ODEP-0003.md',proposal,body)
            decision={'id':'DEC-0002','title':'Decision','date':'2026-12-01','relatedProposals':['ODEP-0003'],'authority':'TSC','meeting':'Report','outcome':'accepted'}
            decision_body='\n# Decision\n\n## Rationale\nRationale.\n\n## Voting results\nConsensus.\n\n## Recorded objections\nNone reported.\n\n## Implementation responsibilities\nUnassigned.\n\n## References\nReported.\n'
            path=root/'decisions/DEC-0002.md'
            with patch.object(governance,'ROOT',root):
                write(path,decision,decision_body)
                governance.errors.clear()
                self.assertTrue(any('illegal transition' in issue for issue in governance.validate('HEAD')))
                decision['reviewException']={'approvedBy':'TSC','rationale':'Expedited for a documented reason.'}
                write(path,decision,decision_body)
                governance.errors.clear()
                self.assertEqual(governance.validate('HEAD'),[])
                decision['reviewException']['rationale']=' '
                write(path,decision,decision_body)
                governance.errors.clear()
                self.assertTrue(governance.validate('HEAD'))
                governance.errors.clear()

if __name__ == '__main__': unittest.main()
