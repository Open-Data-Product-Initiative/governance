"""Render proposal discovery from source records without inferring approval."""
from html import escape


def groups(proposals, decisions):
    ordered = sorted(proposals, key=lambda p: (p['updated'], p['id']), reverse=True)
    by_id = {decision['id']: decision for decision in decisions}
    approved = []
    for proposal in proposals:
        decision = by_id.get((proposal.get('decision') or {}).get('id'))
        if decision and decision['outcome'] == 'accepted' and proposal['id'] in decision['relatedProposals']:
            approved.append((decision['date'], proposal))
    approved.sort(key=lambda pair: (pair[0], pair[1]['id']), reverse=True)
    return {
        'recently-edited': [(p, p['updated']) for p in ordered[:10]],
        'recently-approved': [(p, date) for date, p in approved[:10]],
        'all-proposals': [(p, p['updated']) for p in ordered],
        'in-draft': [(p, p['updated']) for p in ordered if p['status'] == 'draft'][:10],
        'in-review': [(p, p['updated']) for p in ordered if p['status'] == 'community-review'][:10],
    }


def proposal_index(proposals, decisions):
    data = groups(proposals, decisions)
    def section(key, title, description, empty, date_label='Updated'):
        rows = []
        for proposal, date in data[key]:
            lead = proposal.get('lead') or {}
            ident = escape(proposal['id'])
            status = escape(proposal['status'].replace('-', ' ').title())
            title_text = escape(proposal['title'])
            date_text = escape(date)
            lead_text = escape(lead.get('name', 'Unassigned'))
            rows.append(f'<li><a class="index-row" href="/governance/proposals/{ident}/">'
                        f'<span class="index-row-main"><span class="index-id">{ident}</span>'
                        f'<span class="index-row-title">{title_text}</span></span>'
                        f'<span class="index-row-meta"><span class="index-status">{status}</span>'
                        f'<span>Lead: {lead_text}</span><span>{date_label}: <time datetime="{date_text}">{date_text}</time></span></span>'
                        f'</a></li>')
        contents = '<ul class="index-list">'+''.join(rows)+'</ul>' if rows else f'<p class="index-empty">{empty}</p>'
        return (f'<section class="index-section" id="{key}"><div class="index-section-heading">'
                f'<h2>{title}</h2><p>{description}</p></div>{contents}</section>')
    edited = section('recently-edited','Recently edited','The 10 most recently updated proposals.','No proposals have been recorded yet.')
    approved = section('recently-approved','Recently approved','Up to 10 proposals with an accepted decision, ordered by decision date.','No approved proposals have been recorded.','Decided')
    all_proposals = section('all-proposals','All proposals','The complete proposal register, ordered by most recently updated.','No proposals have been recorded yet.')
    draft = section('in-draft','In draft','Up to 10 drafts, ordered by most recently updated.','No proposals are currently in draft.')
    review = section('in-review','In review','Up to 10 proposals in community review, ordered by most recently updated.','No proposals are currently in community review.')
    return ('''<main class="index-page"><div class="index-wrap"><nav class="index-breadcrumb" aria-label="Breadcrumb"><a href="/governance/">Governance</a><span aria-hidden="true">/</span><span>Proposals</span></nav>
<header class="index-header"><p class="index-eyebrow">OPEN DATA PRODUCTS GOVERNANCE</p><h1>Enhancement proposals</h1><p>Explore ideas, follow community review and see how proposals move toward a decision.</p><div class="index-actions"><a href="https://github.com/Open-Data-Product-Initiative/governance/blob/main/proposals/README.md">How the proposed process works</a></div></header>
<div class="index-callout"><strong>A process in progress</strong><span>The enhancement process is proposed and awaits formal approval. <a href="/governance/proposals/ODEP-0001/">Read the draft</a>.</span></div>
<div class="index-grid">''' + edited + approved + '</div>' + all_proposals + '<div class="index-grid">' + draft + review + '</div></div></main>')
