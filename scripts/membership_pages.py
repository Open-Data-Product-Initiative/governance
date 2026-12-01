"""Public participation pages, rendered from the central registry."""
from html import escape

JOIN = '/governance/tsc/join/'
NOMINATE = 'https://github.com/Open-Data-Product-Initiative/governance/issues/new?template=tsc-nomination.md'

def card(member):
    name = escape(member['name'])
    title = escape(member.get('title') or '')
    org = escape(member.get('organization') or 'Affiliation not listed')
    photo = escape(member.get('photo') or '', quote=True)
    profile = escape(member.get('profile') or '', quote=True)
    assignments = ', '.join(member.get('maintains') or [])
    assignments = f'<p class="member-assignment">Recorded maintainer: {escape(assignments)}</p>' if assignments else ''
    role = 'TSC member' if member['status'] in ('active', 'existing_tsc_member') and 'tsc_member' in member['roles'] else ('Existing industry participant' if 'existing_industry_advisor' in member['roles'] else 'Core team')
    status = {'voting': 'Voting member', 'non-voting': 'Non-voting member', 'unverified': 'Voting status unverified'}[member['votingStatus']]
    perspective = ', '.join(p.replace('-', ' ').title() for p in member.get('perspectives', [])) or 'Perspective not yet recorded'
    link = f'<a href="{profile}">Professional profile</a>' if profile else ''
    return f'<article class="member-card"><img src="{photo}" alt="" loading="lazy"><div><p class="member-org">{org}</p><h3>{name}</h3><p>{title}</p><p class="member-status">{role} · {status}</p><p class="member-status">{escape(perspective)}</p>{assignments}{link}</div></article>'

def recruitment():
    return '''<section class="membership-cta"><div><p class="membership-eyebrow">BUILD WITH US</p><h2>Help shape the future of data product standards</h2><p>We welcome platform implementers, adopting organizations, independent experts and organizations planning to implement our specifications to participate in the development and governance of open data product standards.</p><a class="membership-button" href="/governance/tsc/join/">Join the Technical Steering Committee</a></div></section>'''

def tsc_members(registry):
    members = [m for m in registry['members'] if 'tsc_member' in m['roles'] and m['status'] in ('existing_tsc_member', 'active')]
    cards = ''.join(card(m) for m in members)
    core_cards = ''.join(card(m) for m in registry['members'] if 'core_team' in m['roles'] and m['status'] not in ('resigned', 'removed', 'inactive'))
    return '''<section class="member-section"><div class="member-heading"><p class="membership-eyebrow">PEOPLE AND PERSPECTIVES</p><h2>Current TSC voting members</h2><p>The existing industry advisor group has been confirmed as current voting members. Voting follows the Technical Charter; historical appointment details have not been supplied.</p></div><div class="member-grid">''' + cards + '''</div></section><section class="member-section"><div class="member-heading"><h2>Maintainers and core team</h2><p>The team responsible for technical development and operational work.</p></div><div class="member-grid">''' + core_cards + '''</div></section>
<section class="operating-model"><p class="membership-eyebrow">HOW WE WORK</p><h2>From direction to delivery</h2><p>The adopted model connects technical oversight, maintainer-led work and open participation. Individual appointments and delegations remain subject to authorized decisions.</p><div class="model-flow"><div><strong>Technical Steering Committee</strong><span>Direction and oversight</span></div><span class="model-arrow" aria-hidden="true">→</span><div><strong>Specification maintainers</strong><span>Technical preparation and coordination</span></div><span class="model-arrow" aria-hidden="true">→</span><div><strong>Development and releases</strong><span>Execution under approved procedures</span></div></div><p class="model-community">Open community participation throughout</p></section>''' + recruitment()

def join_page():
    return '''<main class="membership-page"><div class="membership-wrap"><nav class="index-breadcrumb" aria-label="Breadcrumb"><a href="/governance/">Governance</a><span>/</span><a href="/governance/tsc/">TSC</a><span>/</span><span>Join</span></nav><header class="join-hero"><div><p class="membership-eyebrow">OPEN DATA PRODUCTS GOVERNANCE</p><h1>Help shape the future of data product standards</h1><p>Join the Open Data Products governance community and contribute to the development of open, interoperable standards for data and AI products.</p><div class="join-actions"><a class="membership-button" href="''' + NOMINATE + '''">Submit a TSC nomination</a><a href="/governance/tsc/">Explore the TSC →</a></div></div><img src="/governance/assets/governance/collaborative-governance.webp" alt="People collaborating on an open standard"></header>
<div class="join-notice"><strong>TSC nominations are open.</strong> The membership model has been accepted. An individual appointment and voting rights require an authorized TSC decision.</div>
<section class="join-section"><p class="membership-eyebrow">BRING YOUR PERSPECTIVE</p><h2>Who should join?</h2><p>Whether you are building a platform, adopting standards or contributing expertise, your experience can help shape practical, interoperable standards.</p><div class="join-grid"><article><h3>Platform implementers</h3><p>Catalogs, marketplaces, AI, data infrastructure and integration platforms.</p></article><article><h3>Adopters and future adopters</h3><p>Enterprises, public organizations, researchers, data spaces and industry ecosystems.</p></article><article><h3>Independent experts</h3><p>Data and AI product practitioners, standards specialists and interoperability experts.</p></article></div></section>
<section class="join-section join-two"><div><p class="membership-eyebrow">PARTICIPATE</p><h2>Shape standards together</h2><p>Bring real implementation needs into the discussion, contribute to roadmap priorities and collaborate across the ecosystem. Participation offers visibility as a contributor to an LF AI &amp; Data project, but does not guarantee proposal acceptance or preferential treatment.</p></div><div><h3>What to expect</h3><p>The membership model expects a monthly online meeting of about 60 minutes, asynchronous proposal review and participation in decisions. It welcomes diverse expertise without requiring a prior code contribution, software purchase or separate membership fee.</p><p>Existing charter rules and LF policies apply. Individual appointments and voting rights require an authorized decision.</p></div></section>
<section class="membership-cta"><div><p class="membership-eyebrow">GET STARTED</p><h2>Bring your experience to the conversation</h2><p>Submit an expression of interest or explore the proposal process. Community participation is open without TSC membership.</p><a class="membership-button" href="''' + NOMINATE + '''">Submit a TSC nomination</a><div class="join-links"><a href="/governance/tsc/">Explore the TSC</a><a href="/governance/proposals/">Browse enhancement proposals</a><a href="https://github.com/Open-Data-Product-Initiative/governance/blob/main/tsc/MEMBERSHIP.md">Read governance documentation</a></div></div></section></div></main>'''
