# Enhancement proposals — draft process

[ODEP-0001](ODEP-0001.md) proposes the following process, pending an authorized decision. It does not create new voting authority or alter existing rules.

Allocate the next sequential, never-reused `ODEP-NNNN` identifier in a pull request, resolving collisions before merge. Authors prepare drafts; maintainers facilitate submission and public review; the TSC or other authority specified by the charter decides. Significant changes would receive at least 14 calendar days of community review. Exceptions and expedited review would require TSC approval and a recorded rationale, consistent with the charter. Editorial fixes may use normal maintainer review.

Proposed transitions: draft → proposed or withdrawn; proposed → community-review, deferred or withdrawn; community-review → accepted, rejected, deferred or withdrawn; deferred → proposed, community-review or withdrawn; accepted → implementation or superseded; implementation → released or superseded; released → superseded. Rejected or withdrawn proposals remain archived; a new proposal can refer to them. Acceptance requires an authorized, linked decision, not a merged PR. Implementation and release require the acceptance decision to remain linked. A superseding proposal must be recorded. Decision records cannot by themselves prove an actual meeting or vote: reviewers must verify the cited evidence.

Use [TEMPLATE.md](TEMPLATE.md). Common sections are mandatory; type-dependent technical sections can say “Not applicable” with a reason. Governance proposals do not need invented technical content. Schemas describe metadata; CI checks form and consistency, not authority.
