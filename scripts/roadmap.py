"""Build a roadmap from proposal states and linked decision records."""
from html import escape

SITE = 'https://opendataproducts.org/governance/'


def build_roadmap(specifications, proposals, decisions, products=()):
    specs = {item['id']: {'id': item['id'], 'name': item['name'], 'proposals': []} for item in specifications}
    product_map = {item['id']: {'id': item['id'], 'name': item['name'], 'proposals': []} for item in products}
    decisions_by_id = {item['id']: item for item in decisions}
    cross_cutting, unassigned = [], []
    for proposal in proposals:
        decision = decisions_by_id.get((proposal.get('decision') or {}).get('id'))
        status = proposal['status']
        if status in ('draft', 'proposed', 'community-review', 'deferred'):
            approval = 'under-consideration'
        elif status in ('accepted', 'implementation', 'released') and decision and decision['outcome'] == 'accepted' and proposal['id'] in decision['relatedProposals']:
            approval = 'accepted'
        else:
            continue
        names = proposal.get('specifications', [])
        product_names = proposal.get('products', [])
        targets = proposal.get('targetReleases') or {}
        legacy_target = proposal.get('targetRelease')
        entry = {'id': proposal['id'], 'title': proposal['title'], 'type': proposal['type'],
                 'status': proposal['status'], 'specifications': names, 'products': product_names, 'targetReleases': targets,
                 'targetRelease': legacy_target, 'decision': decision['id'] if decision else None, 'approval': approval,
                 'url': SITE + 'proposals/' + proposal['id'] + '/'}
        # Process, governance and tooling items may affect several specifications without being a versioned specification change.
        for ident in product_names:
            if ident not in product_map:
                product_map[ident] = {'id': ident, 'name': ident, 'proposals': []}
            product_map[ident]['proposals'].append({**entry, 'targetVersion': targets.get(ident)})
        if proposal['type'] not in ('specification', 'interoperability') and not product_names:
            cross_cutting.append(entry)
        elif proposal['type'] not in ('specification', 'interoperability'):
            continue
        elif not names:
            unassigned.append(entry)
        else:
            for ident in names:
                if ident not in specs:
                    specs[ident] = {'id': ident, 'name': ident, 'proposals': []}
                target = targets.get(ident) or (legacy_target if len(names) == 1 and not product_names else None)
                specs[ident]['proposals'].append({**entry, 'targetVersion': target})
    for spec in specs.values():
        spec['proposals'].sort(key=lambda entry: entry['id'], reverse=True)
    for product in product_map.values():
        product['proposals'].sort(key=lambda entry: entry['id'], reverse=True)
    return {'specifications': list(specs.values()), 'products': list(product_map.values()), 'crossCutting': sorted(cross_cutting, key=lambda p:p['id'], reverse=True),
            'unassigned': sorted(unassigned, key=lambda p:p['id'], reverse=True),
            'historicalRoadmap': 'https://github.com/Open-Data-Product-Initiative/governance/blob/main/roadmap/odps-roadmap.md'}


def render_roadmap(data):
    def entry(item, spec=None):
        ident = escape(item['id'])
        title = escape(item['title'])
        status = escape(item['status'].replace('-', ' ').title())
        pending = item['approval'] == 'under-consideration'
        badge_class = 'roadmap-pending' if pending else 'roadmap-approved'
        badge = status + ' · Not approved' if pending else status
        parts = [f'<span class="index-status {badge_class}">{badge}</span>']
        if spec is not None:
            version = item.get('targetVersion')
            parts.append('Target version: '+(escape(version) if version else 'Not specified'))
        else:
            parts.append('Specifications: '+escape(', '.join(item['specifications']) or 'Not specified'))
            targets = item.get('targetReleases') or {}
            if targets:
                parts.append('Targets: '+escape(', '.join(k+' '+v for k,v in targets.items())))
            elif item.get('targetRelease'):
                parts.append('Target release: '+escape(item['targetRelease']))
            else:
                parts.append('Target release: Not specified')
        return (f'<li><a class="index-row" href="/governance/proposals/{ident}/"><span class="index-row-main">'
                f'<span class="index-id">{ident}</span><span class="index-row-title">{title}</span></span>'
                f'<span class="index-row-meta">{"".join(f"<span>{part}</span>" for part in parts)}</span></a></li>')
    def section(spec, description, kind):
        accepted = [p for p in spec['proposals'] if p['approval'] == 'accepted']
        pending = [p for p in spec['proposals'] if p['approval'] == 'under-consideration']
        body = ''
        for label, items in [('Under consideration', pending), ('Approved changes', accepted)]:
            if items:
                body += '<h3 class="roadmap-group-label">'+label+'</h3><ul class="index-list">'+''.join(entry(p, spec['id']) for p in items)+'</ul>'
        if not body:
            body = '<p class="index-empty">No proposals are recorded for this ' + ('product' if kind == 'product' else 'specification') + ' yet.</p>'
        return (f'<section class="index-section roadmap-spec" id="{kind}-{escape(spec["id"], quote=True)}"><div class="index-section-heading">'
                        f'<span class="roadmap-spec-id">{escape(spec["id"])}</span><h2>{escape(spec["name"])}</h2>'
                        f'<p>{description}</p></div>'+body+'</section>')
    sections = [section(spec, 'Specification and interoperability proposals', 'spec') for spec in data['specifications']]
    product_sections = [section(product, 'Product and tooling proposals', 'product') for product in data.get('products', [])]
    def other_section(title, description, items):
        if not items: return ''
        return (f'<section class="index-section"><div class="index-section-heading"><h2>{title}</h2><p>{description}</p></div>'
                + '<ul class="index-list">'+''.join(entry(item) for item in items)+'</ul></section>')
    other = other_section('Cross-family and governance', 'Governance, process and tooling proposals across the family.', data['crossCutting'])
    other += other_section('Specification not assigned', 'Specification proposals that need a specification target.', data['unassigned'])
    return ('''<main class="index-page"><div class="index-wrap"><nav class="index-breadcrumb" aria-label="Breadcrumb"><a href="/governance/">Governance</a><span aria-hidden="true">/</span><span>Roadmap</span></nav>
<header class="index-header"><p class="index-eyebrow">OPEN DATA PRODUCTS GOVERNANCE</p><h1>Roadmap</h1><p>Explore proposed and accepted changes to the standards family and its products, including their intended release versions.</p></header>
<div class="index-callout"><strong>Generated from proposals</strong><span>Drafts and proposals under review are not approved. Targets are plans, not release commitments; missing versions are shown as not specified.</span></div>
<div class="roadmap-grid">''' + ''.join(sections) + ''.join(product_sections) + '</div>' + other + '</div></main>')
