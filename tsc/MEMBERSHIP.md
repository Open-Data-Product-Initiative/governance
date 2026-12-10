# TSC membership

The membership model in [ODEP-0003](../proposals/ODEP-0003.md) was accepted by TSC consensus recorded in [DEC-0002](../decisions/DEC-0002.md). The [Technical Charter](../CHARTER.md) and applicable LF Projects policies take precedence. Adoption of the model does not itself appoint individuals or grant voting rights. The current voting roster is recorded in the [membership registry](members.yaml) based on Jarkko Moilanen’s confirmation; historical appointment details have not been supplied. The formal charter scope beyond ODPS remains to be clarified.

## Who can join

We welcome specification maintainers, platform implementers, current and prospective adopting organizations, data and AI product practitioners, and independent experts in standards, interoperability, governance and open source. Relevant experience includes implementation, review, testing, adoption and domain expertise; prior code contribution is not required under the adopted model. No purchase or separate TSC membership fee is required, subject to applicable LF policies.

## Membership lifecycle

1. Self-nominate or be nominated by an organization, with consent to publish appropriate professional information.
2. Maintainers review eligibility, expertise, conflicts, participation expectations and the completeness of the nomination.
3. The eligible TSC considers the nomination and records an authorized appointment or other outcome under the charter.
4. Only after appointment is recorded is the registry updated to show the confirmed role and voting status.
5. Members participate, disclose affiliation changes and conflicts, and seek renewal or resign. Inactivity or removal should be handled fairly with notice, an opportunity to respond and a recorded decision under applicable rules.

Newly appointed members have renewable 12-month terms and are expected to participate in approximately one 60-minute online meeting per month, asynchronous reviews and governance decisions. One voting representative per organization is the default, with justified, documented exceptions where permitted; there is no fixed membership cap. Existing appointments are not terminated retroactively. The existing industry advisor group has been confirmed as current TSC voting members; historical appointment details have not been supplied.

[Submit a nomination](https://github.com/Open-Data-Product-Initiative/governance/issues/new?template=tsc-nomination.md). A nomination does not itself grant membership or voting rights. See [conflict guidance](../policies/conflict-of-interest.md), the [registry](members.yaml), and [meeting records](meetings/readme.md).

### Publishing nomination drafts

Consented open nominations submitted through the TSC nomination issue template trigger an import when opened, edited or reopened. The workflow also checks on a schedule as a fallback. Eligible nominations are copied into draft governance proposals and added as proposed discussion items to the next upcoming TSC meeting agenda. If no future meeting is scheduled, nominations remain queued until a meeting is scheduled. The issue remains the source for discussion; edits after import are not synchronized automatically. A draft is not an appointment or a grant of voting rights. Do not include unnecessary personal information in an issue; the submitted text is published on the governance website and retained in Git history. Closed, unconsented, or non-template issues are not imported.

The repository administrator must configure the Actions secret `TSC_NOMINATION_PUBLISH_TOKEN` with a dedicated fine-grained personal access token for an administrator account that can bypass the current protection on `main`. Limit the token to this repository and grant Contents read and write access. The token must remain valid; rotate it before expiration. A GitHub App would need additional workflow changes to mint installation tokens. The standard `GITHUB_TOKEN` cannot bypass the current required pull request reviews, and its pushes do not trigger the Pages workflow. The workflow validates the generated records and site before pushing; a concurrent update to `main` causes a safe push failure and the next run can retry. Check the Actions run history for failures. Scheduled runs can be delayed by GitHub.
