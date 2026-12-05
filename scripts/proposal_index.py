"""Render proposal discovery from source records without inferring approval."""
from html import escape


def groups(proposals, decisions):
    ordered = sorted(proposals, key=lambda p: (p['updated'] or '', p['id']), reverse=True)
    by_id = {decision['id']: decision for decision in decisions}
    approved = []
    for proposal in proposals:
        decision = by_id.get((proposal.get('decision') or {}).get('id'))
        if decision and decision['outcome'] == 'accepted' and proposal['id'] in decision['relatedProposals']:
            approved.append((decision['date'], proposal))
    approved.sort(key=lambda pair: (pair[0], pair[1]['id']), reverse=True)
    return {
        'recently-edited': [(p, p['updated']) for p in ordered if p['status'] != 'accepted'][:10],
        'recently-approved': [(p, date) for date, p in approved[:10]],
        'all-proposals': [(p, p['updated']) for p in ordered],
        'in-draft': [(p, p['updated']) for p in ordered if p['status'] == 'draft'][:10],
        'in-review': [(p, p['updated']) for p in ordered if p['status'] == 'community-review'][:10],
    }


def proposal_index(proposals, decisions, guidance=""):
    data = groups(proposals, decisions)
    def section(key, title, description, empty, date_label='Updated', icon=''):
        rows = []
        for proposal, date in data[key]:
            lead = proposal.get('lead') or {}
            ident = escape(proposal['id'])
            status = escape(proposal['status'].replace('-', ' ').title())
            title_text = escape(proposal['title'])
            date_text = escape(date) if date else ''
            date_markup = f'<time datetime="{date_text}">{date_text}</time>' if date else 'Not yet recorded'
            lead_text = escape(lead.get('name', 'Unassigned'))
            status_class = escape(proposal['status'], quote=True)
            rows.append(f'<li><a class="index-row proposal-row" href="/governance/proposals/{ident}/">'
                        f'<span class="proposal-row-heading"><span class="index-id">{ident}</span>'
                        f'<span class="index-status proposal-status-{status_class}">{status}</span></span>'
                        f'<span class="index-row-title">{title_text}</span>'
                        f'<span class="index-row-meta"><span>Lead: {lead_text}</span>'
                        f'<span>{date_label}: {date_markup}</span></span></a></li>')
        contents = '<ul class="index-list">'+''.join(rows)+'</ul>' if rows else f'<p class="index-empty">{empty}</p>'
        icon_markup = f'<i class="fa-solid fa-{icon} index-heading-icon" aria-hidden="true"></i>' if icon else ''
        return (f'<section class="index-section" id="{key}"><div class="index-section-heading">'
                f'<h2>{icon_markup}{title}</h2><p>{description}</p></div>{contents}</section>')
    edited = section('recently-edited','Recently edited','Up to 10 recently updated proposals that have not been accepted.','No unaccepted proposals have been recorded.', icon='pen-to-square')
    approved = section('recently-approved','Recently approved','Up to 10 proposals with an accepted decision, ordered by decision date.','No approved proposals have been recorded.','Decided', icon='circle-check')
    all_proposals = section('all-proposals','All proposals','The complete proposal register, ordered by most recently updated.','No proposals have been recorded yet.')
    draft = section('in-draft','In draft','Up to 10 drafts, ordered by most recently updated.','No proposals are currently in draft.')
    review = section('in-review','In review','Up to 10 proposals in community review, ordered by most recently updated.','No proposals are currently in community review.')
    return ('''<main class="index-page"><div class="index-wrap"><nav class="index-breadcrumb" aria-label="Breadcrumb"><a href="/governance/">Governance</a><span aria-hidden="true">/</span><span>Proposals</span></nav>
<header class="index-header proposal-index-hero"><div class="proposal-index-intro"><p class="index-eyebrow">OPEN DATA PRODUCTS GOVERNANCE</p><h1>Enhancement proposals</h1><p>Explore ideas, follow community review and see how proposals move toward a decision.</p></div><a class="proposal-guide-callout" href="#submit-proposal"><span>HAVE AN IDEA?</span><strong>How to make a proposal</strong><span>See the steps to get started →</span></a></header>
''' + review + '<div class="index-grid recent-proposals-grid">' + edited + approved + '</div>' + all_proposals + '<div class="index-grid">' + draft + '</div><section class="index-guide" id="submit-proposal">' + guidance + '</section></div></main>')
