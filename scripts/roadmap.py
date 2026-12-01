"""Build the roadmap from accepted proposal and decision records."""
from html import escape

SITE = 'https://opendataproducts.org/governance/'


def build_roadmap(specifications, proposals, decisions):
    specs = {item['id']: {'id': item['id'], 'name': item['name'], 'proposals': []} for item in specifications}
    decisions_by_id = {item['id']: item for item in decisions}
    cross_cutting, unassigned = [], []
    for proposal in proposals:
        decision = decisions_by_id.get((proposal.get('decision') or {}).get('id'))
        if proposal['status'] not in ('accepted', 'implementation', 'released') or not decision or decision['outcome'] != 'accepted' or proposal['id'] not in decision['relatedProposals']:
            continue
        names = proposal.get('specifications', [])
        targets = proposal.get('targetReleases') or {}
        legacy_target = proposal.get('targetRelease')
        entry = {'id': proposal['id'], 'title': proposal['title'], 'type': proposal['type'],
                 'status': proposal['status'], 'specifications': names, 'targetReleases': targets,
                 'targetRelease': legacy_target, 'decision': decision['id'],
                 'url': SITE + 'proposals/' + proposal['id'] + '/'}
        # Process, governance and tooling items may affect several specifications without being a versioned specification change.
        if proposal['type'] not in ('specification', 'interoperability'):
            cross_cutting.append(entry)
        elif not names:
            unassigned.append(entry)
        else:
            for ident in names:
                if ident not in specs:
                    specs[ident] = {'id': ident, 'name': ident, 'proposals': []}
                target = targets.get(ident) or (legacy_target if len(names) == 1 else None)
                specs[ident]['proposals'].append({**entry, 'targetVersion': target})
    for spec in specs.values():
        spec['proposals'].sort(key=lambda entry: entry['id'], reverse=True)
    return {'specifications': list(specs.values()), 'crossCutting': sorted(cross_cutting, key=lambda p:p['id'], reverse=True),
            'unassigned': sorted(unassigned, key=lambda p:p['id'], reverse=True),
            'historicalRoadmap': 'https://github.com/Open-Data-Product-Initiative/governance/blob/main/roadmap/odps-roadmap.md'}


def render_roadmap(data):
    def entry(item, spec=None):
        ident = escape(item['id'])
        title = escape(item['title'])
        status = escape(item['status'].replace('-', ' ').title())
        parts = [f'<span class="index-status">{status}</span>']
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
    sections = []
    for spec in data['specifications']:
        entries = ''.join(entry(p, spec['id']) for p in spec['proposals'])
        body = '<ul class="index-list">'+entries+'</ul>' if entries else '<p class="index-empty">No accepted specification changes are recorded yet.</p>'
        sections.append(f'<section class="index-section roadmap-spec" id="spec-{escape(spec["id"], quote=True)}"><div class="index-section-heading">'
                        f'<span class="roadmap-spec-id">{escape(spec["id"])}</span><h2>{escape(spec["name"])}</h2>'
                        '<p>Accepted specification and interoperability proposals</p></div>'+body+'</section>')
    def other_section(title, description, items):
        if not items: return ''
        return (f'<section class="index-section"><div class="index-section-heading"><h2>{title}</h2><p>{description}</p></div>'
                + '<ul class="index-list">'+''.join(entry(item) for item in items)+'</ul></section>')
    other = other_section('Cross-family and governance', 'Accepted proposals that do not represent a specific specification version.', data['crossCutting'])
    other += other_section('Specification not assigned', 'Accepted specification proposals that need a specification target.', data['unassigned'])
    return ('''<main class="index-page"><div class="index-wrap"><nav class="index-breadcrumb" aria-label="Breadcrumb"><a href="/governance/">Governance</a><span aria-hidden="true">/</span><span>Roadmap</span></nav>
<header class="index-header"><p class="index-eyebrow">OPEN DATA PRODUCTS GOVERNANCE</p><h1>Specification roadmap</h1><p>Follow accepted changes across the standards family and see their intended release versions.</p></header>
<div class="index-callout"><strong>Generated from proposals</strong><span>Targets are plans, not release commitments. Missing versions are shown as not specified. <a href="https://github.com/Open-Data-Product-Initiative/governance/blob/main/roadmap/odps-roadmap.md">View the historical ODPS roadmap</a>.</span></div>
<div class="roadmap-grid">''' + ''.join(sections) + '</div>' + other + '</div></main>')
