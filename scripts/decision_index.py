"""Render a compact index from structured decision records."""
from html import escape


def decision_index(decisions):
    ordered = sorted(decisions, key=lambda record: (record['date'], record['id']), reverse=True)
    rows = []
    for record in ordered:
        ident = escape(record['id'])
        title = escape(record['title'])
        outcome = escape(record['outcome'].replace('-', ' ').title())
        date = escape(record['date'])
        authority = escape(record['authority'])
        related = ', '.join(f'<a href="/governance/proposals/{escape(p, quote=True)}/">{escape(p)}</a>' for p in record['relatedProposals'])
        related = f'<div class="decision-index-related">Related proposals: {related}</div>' if related else ''
        rows.append(f'<li><article class="decision-index-row"><div class="decision-index-main"><div class="decision-index-id">{ident} <span class="index-status">{outcome}</span></div>'
                    f'<h3><a href="/governance/decisions/{ident}/">{title}</a></h3>'
                    f'<div class="decision-index-meta"><span>{authority}</span>{related}</div></div>'
                    f'<div class="decision-index-date"><span>DECIDED</span><time datetime="{date}">{date}</time></div></article></li>')
    body = '<ul class="decision-index-list">'+''.join(rows)+'</ul>' if rows else '<p class="index-empty">No structured decisions have been recorded yet.</p>'
    return ('''<main class="index-page"><div class="index-wrap"><nav class="index-breadcrumb" aria-label="Breadcrumb"><a href="/governance/">Governance</a><span aria-hidden="true">/</span><span>Decisions</span></nav>
<header class="index-header"><p class="index-eyebrow">OPEN DATA PRODUCTS GOVERNANCE</p><h1>Decision records</h1><p>Explore decisions, their rationale and the proposals they relate to.</p></header>
<div class="index-callout"><strong>Looking for earlier decisions?</strong><span>Historical decisions are preserved in the <a href="/governance/tsc/meetings/">TSC meeting minutes</a>.</span></div>
<section class="index-section decision-index-section"><div class="index-section-heading"><h2>All decisions</h2><p>Structured records, ordered by decision date.</p></div>''' + body + '</section></div></main>')
