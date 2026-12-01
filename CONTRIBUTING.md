# Contributing

The [Technical Charter](CHARTER.md) and [LF Projects policies](https://lfprojects.org/policies/) apply. The charter requires Apache-2.0 and Developer Certificate of Origin sign-off for new code contributions through a TSC-approved process, and CC BY 4.0 for documentation, subject to its exceptions. Use `git commit -s` for code. Check rights and applicable licenses before contributing; existing files retain their terms.

Open an issue or pull request to discuss changes. For substantial enhancements use the [proposal template](proposals/TEMPLATE.md) under the process accepted in [DEC-0001](decisions/DEC-0001.md). Minor editorial fixes can be proposed directly for maintainer review under existing practices. Merging a document is not approval of its policy.

## For agents

Read the charter, this file, schemas and proposal/decision records first. Markdown front matter is the source of truth. Generated `/governance/proposals.json`, `decisions.json`, and `roadmap.json` are discovery indexes, not authority. Read the linked document and decision evidence before interpreting status. Never infer approval from a merge or validation. Identifiers are permanent, even after withdrawal. Report missing evidence rather than filling it in. Run `python scripts/validate_governance.py` and `python scripts/generate_site.py` after installing `requirements.txt`.

## TSC membership and maintainer roles

The [Technical Charter](CHARTER.md) permits the TSC to choose an alternative voting membership approach documented here. The TSC adopted the [membership model](tsc/MEMBERSHIP.md) in [DEC-0002](decisions/DEC-0002.md), accepting [ODEP-0003](proposals/ODEP-0003.md). The model welcomes maintainers, platform implementers, current and prospective adopters and independent experts. Eligible individuals can self-nominate or be nominated by an organization; the TSC considers nominations and makes appointments under the charter. Voting membership belongs to the appointed individual. The model uses renewable 12-month terms for newly appointed members, with participation, affiliation disclosure, renewal and removal procedures described in the [membership guide](tsc/MEMBERSHIP.md) and [conflict guidance](policies/conflict-of-interest.md). A nomination or existing website profile alone does not grant voting rights. The current voting roster is recorded in the [membership registry](tsc/members.yaml), based on Jarkko Moilanen’s confirmation.

Maintainers develop specifications, review contributions, prepare proposals, coordinate implementation and release preparation, and work with the community under the charter and [existing release guide](maintenance/guide.md). The TSC retains oversight and the release alignment described there; maintainers act within the authority and procedures approved under the charter. Anyone may participate through issues, reviews, proposals and public meetings without TSC membership.
