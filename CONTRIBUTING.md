# Contributing

The [Technical Charter](CHARTER.md) and [LF Projects policies](https://lfprojects.org/policies/) apply. The charter requires Apache-2.0 and Developer Certificate of Origin sign-off for new code contributions through a TSC-approved process, and CC BY 4.0 for documentation, subject to its exceptions. Use `git commit -s` for code. Check rights and applicable licenses before contributing; existing files retain their terms.

Open an issue or pull request to discuss changes. For substantial enhancements use the [proposal template](proposals/TEMPLATE.md) under the process accepted in [DEC-0001](decisions/DEC-0001.md). Minor editorial fixes can be proposed directly for maintainer review under existing practices. Merging a document is not approval of its policy.

## For agents

Read the charter, this file, schemas and proposal/decision records first. Markdown front matter is the source of truth. Generated `/governance/proposals.json`, `decisions.json`, and `roadmap.json` are discovery indexes, not authority. Read the linked document and decision evidence before interpreting status. Never infer approval from a merge or validation. Identifiers are permanent, even after withdrawal. Report missing evidence rather than filling it in. Run `python scripts/validate_governance.py` and `python scripts/generate_site.py` after installing `requirements.txt`.
