#!/usr/bin/env python3
"""Generate GitHub Pages from governance Markdown and the main-site shell."""
import hashlib,html,json,re,shutil
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import unquote, urlencode
from xml.etree import ElementTree as ET
import markdown
from validate_governance import ROOT,parse,validate
from proposal_index import proposal_index
from proposal_dates import proposal_record
from decision_index import decision_index
from meeting_index import meeting_index
from members import load_members
from membership_pages import tsc_members, join_page, role_page, recruitment
from roadmap import build_roadmap, render_roadmap

out=ROOT/'_site'; shutil.rmtree(out,ignore_errors=True);out.mkdir()
shell=(ROOT/'assets/site-shell.html').read_text()
base='https://github.com/Open-Data-Product-Initiative/governance/blob/main/'
routes={'README.md':'','tsc/README.md':'tsc/','tsc/meetings/readme.md':'tsc/meetings/','proposals/README.md':'proposals/','decisions/README.md':'decisions/','policies/README.md':'policies/','roadmap/README.md':'roadmap/'}
site_url = 'https://opendataproducts.org/governance/'
page_metadata = {
    '': ('Open Data Products Governance', 'Explore the people, proposals, decisions, policies and meetings shaping Open Data Products standards governance.'),
    'tsc/': ('Technical Steering Committee', 'Learn about the Open Data Products Technical Steering Committee, its members, responsibilities and governance.'),
    'tsc/meetings/': ('TSC Meetings and Minutes', 'Find Open Data Products Technical Steering Committee meeting information and historical minutes.'),
    'tsc/join/': ('Join the Technical Steering Committee', 'Explore the Open Data Products TSC membership model and how to submit a nomination.'),
    'tsc/role/': ('TSC Member Role', 'Learn about the responsibilities and expectations of an Open Data Products TSC member.'),
    'proposals/': ('Enhancement Proposals', 'Browse Open Data Products enhancement proposals and learn how to propose a change and take part in review.'),
    'decisions/': ('Governance Decisions', 'Explore Open Data Products governance decisions, their rationale and related enhancement proposals.'),
    'policies/': ('Governance Policies and Practices', 'Find the Open Data Products Technical Charter, participation policies and governance practices.'),
    'roadmap/': ('Standards Roadmap', 'Explore proposed and accepted Open Data Products specification and product changes and their target versions.'),
}
for p in (ROOT/'proposals').glob('ODEP-*.md'): routes[p.relative_to(ROOT).as_posix()]=f'proposals/{p.stem}/'
for p in (ROOT/'decisions').glob('DEC-*.md'): routes[p.relative_to(ROOT).as_posix()]=f'decisions/{p.stem}/'
def render(path):
    text=(ROOT/path).read_text()
    if text.startswith('---\n'): _,text=parse(text)
    def link(m):
        label,url=m.group(1),m.group(2)
        if re.match(r'\w+://|mailto:|#',url): return m.group(0)
        target=(Path(path).parent/unquote(url.split('#')[0])).as_posix()
        import posixpath
        target=posixpath.normpath(target)
        fragment=('#'+url.split('#',1)[1]) if '#' in url else ''
        if target.startswith('assets/governance/') and (ROOT / target).is_file():
            return f'[{label}](/governance/{target}{fragment})'
        return f'[{label}]('+('/governance/'+routes[target] if target in routes else (base.replace('/blob/','/tree/') if (ROOT/target).is_dir() else base)+target)+fragment+')'
    return markdown.markdown(re.sub(r'\[([^\]]+)\]\(([^ )]+)\)',link,text),extensions=['tables','fenced_code','toc'])
def latest_records(folder, prefix, date_field):
    records = []
    for p in (ROOT / folder).glob(prefix + '-*.md'):
        data = proposal_record(p, ROOT) if folder == 'proposals' else parse(p.read_text())[0]
        records.append(data)
    return sorted(records, key=lambda record: (record[date_field] or '', record['id']), reverse=True)[:3]

def landing():
    template = (ROOT / 'assets/governance/landing.html').read_text()
    proposals = latest_records('proposals', 'ODEP', 'updated')
    decisions = latest_records('decisions', 'DEC', 'date')
    def record(item, folder, date_field, status_field):
        ident = html.escape(item['id'])
        title = html.escape(item['title'])
        date = html.escape(item[date_field]) if item[date_field] else ''
        date_markup = f'<time datetime="{date}">{date}</time>' if date else '<span>Not yet recorded</span>'
        status = html.escape(item[status_field].replace('-', ' ').title())
        return (f'<article class="gov-record"><div class="gov-record-meta"><span>{ident}</span>'
                f'<span class="gov-status">{status}</span>{date_markup}</div>'
                f'<h4><a href="/governance/{folder}/{ident}/">{title}</a></h4></article>')
    proposal_html = ''.join(record(d, 'proposals', 'updated', 'status') for d in proposals)
    if not proposal_html:
        proposal_html = '<div class="gov-empty"><p>No proposals have been recorded yet.</p><a href="/governance/proposals/">Learn about proposals</a></div>'
    decision_html = ''.join(record(d, 'decisions', 'date', 'outcome') for d in decisions)
    if not decision_html:
        decision_html = '<div class="gov-empty"><p>No structured decision records have been published yet.</p><a href="/governance/tsc/meetings/">Explore historical meeting minutes</a></div>'
    return template.replace('{{LATEST_PROPOSALS}}', proposal_html).replace('{{LATEST_DECISIONS}}', decision_html).replace('{{RECRUITMENT}}', recruitment())

class DocumentHeadings(HTMLParser):
    def __init__(self):
        super().__init__()
        self.headings = []
        self.current = None
    def handle_starttag(self, tag, attrs):
        if tag == 'h2':
            self.current = [dict(attrs).get('id', ''), '']
    def handle_data(self, data):
        if self.current is not None:
            self.current[1] += data
    def handle_endtag(self, tag):
        if tag == 'h2' and self.current is not None:
            self.headings.append(self.current)
            self.current = None

def record_page(path, rendered, kind):
    data = proposal_record(ROOT / path, ROOT) if kind == 'proposal' else parse((ROOT / path).read_text())[0]
    # Front matter supplies the page heading; preserve the remaining Markdown body.
    body = re.sub(r'^<h1(?: [^>]*)?>.*?</h1>\s*', '', rendered, count=1, flags=re.S)
    parser = DocumentHeadings()
    parser.feed(body)
    esc = html.escape
    nav = ''.join(f'<li><a href="#{esc(anchor, quote=True)}">{esc(label)}</a></li>'
                  for anchor, label in parser.headings if anchor)
    if kind == 'proposal':
        group, label = 'proposals', 'Proposals'
        badge = data['status'].replace('-', ' ').title()
        specs = ', '.join(data['specifications']) if data['specifications'] else 'Not specified'
        metadata = [('Proposal lead', data['lead']['name'] if data.get('lead') else 'Not assigned'),
                    ('Type', data['type'].replace('-', ' ').title()),
                    ('Created', data['created'] or 'Not yet recorded'), ('Updated', data['updated'] or 'Not yet recorded'), ('Specifications', specs)]
        if data.get('products'):
            metadata.append(('Products', ', '.join(data['products'])))
        if data.get('implementation', {}).get('owner'):
            metadata.append(('Implementation owner', data['implementation']['owner']['name']))
        if data.get('targetReleases'):
            metadata.append(('Target versions', ', '.join(k+' '+v for k,v in data['targetReleases'].items())))
        if data.get('targetRelease'):
            metadata.append(('Target release', data['targetRelease']))
        if data.get('reviewDeadline'):
            metadata.append(('Review deadline', data['reviewDeadline']))
        if data.get('authors'):
            metadata.append(('Authors', ', '.join(author['name'] for author in data['authors'])))
        if data.get('collaborators'):
            metadata.append(('Collaborators', ', '.join(person['name'] for person in data['collaborators'])))
        related = ''
        url = site_url + 'proposals/' + data['id'] + '/'
        title = data['id'] + ': ' + data['title']
        linkedin = 'https://www.linkedin.com/sharing/share-offsite/?' + urlencode({'url': url})
        twitter = 'https://twitter.com/intent/tweet?' + urlencode({'text': title, 'url': url})
        email = 'mailto:?' + urlencode({'subject': title, 'body': url})
        share = (f'<div class="proposal-share" role="group" aria-label="Share this proposal">'
                 f'<span class="proposal-share-label"><i class="fa-solid fa-share-nodes" aria-hidden="true"></i>Share</span>'
                 f'<a href="{esc(linkedin, quote=True)}" target="_blank" rel="noopener noreferrer"><i class="fa-brands fa-linkedin-in" aria-hidden="true"></i>LinkedIn</a>'
                 f'<a href="{esc(twitter, quote=True)}" target="_blank" rel="noopener noreferrer"><i class="fa-brands fa-x-twitter" aria-hidden="true"></i>X</a>'
                 f'<a href="{esc(email, quote=True)}"><i class="fa-regular fa-envelope" aria-hidden="true"></i>Email</a>'
                 f'<button type="button" class="proposal-copy" data-url="{esc(url, quote=True)}" hidden><i class="fa-solid fa-link" aria-hidden="true"></i>Copy link</button>'
                 f'<span class="proposal-share-status" role="status" aria-live="polite"></span></div>')
    else:
        share = ''
        group, label = 'decisions', 'Decisions'
        badge = data['outcome'].replace('-', ' ').title()
        metadata = [('Decision date', data['date']), ('Authority', data['authority'])]
        links = ', '.join(f'<a href="/governance/proposals/{esc(ident, quote=True)}/">{esc(ident)}</a>'
                          for ident in data['relatedProposals'])
        related = f'<div><dt>Related proposals</dt><dd>{links}</dd></div>' if links else ''
    meta = ''.join(f'<div><dt>{esc(label)}</dt><dd>{esc(value)}</dd></div>' for label, value in metadata) + related
    return (f'<main class="proposal-page"><div class="proposal-wrap">'
            f'<nav class="proposal-breadcrumb" aria-label="Breadcrumb"><a href="/governance/">Governance</a>'
            f'<span aria-hidden="true">/</span><a href="/governance/{group}/">{label}</a>'
            f'<span aria-hidden="true">/</span><span>{esc(data["id"])}</span></nav>'
            f'<header class="proposal-header"><div class="proposal-labels"><span class="proposal-id">{esc(data["id"])}</span>'
            f'<span class="proposal-status">{esc(badge)}</span></div>'
            f'<h1>{esc(data["title"])}</h1><dl class="proposal-metadata">{meta}</dl>{share}</header>'
            f'<div class="proposal-layout"><aside class="proposal-sidebar"><nav aria-label="{kind.title()} sections">'
            f'<h2>On this page</h2><ol>{nav}</ol></nav></aside>'
            f'<div class="proposal-content"><details class="proposal-mobile-nav"><summary>On this page</summary>'
            f'<nav aria-label="{kind.title()} sections"><ol>{nav}</ol></nav></details>'
            f'<article class="proposal-article">{body}</article></div></div></div></main>')

def overview_page(rendered, label):
    heading, rest = rendered.split('</h1>', 1)
    introduction, *sections = re.split(r'(?=<h2(?:\s|>))', rest)
    blocks = ''.join(f'<section class="overview-section">{section}</section>' for section in sections)
    return ('''<main class="index-page overview-page"><div class="index-wrap"><nav class="index-breadcrumb" aria-label="Breadcrumb"><a href="/governance/">Governance</a><span aria-hidden="true">/</span><span>''' + html.escape(label) + '''</span></nav>
<header class="index-header"><p class="index-eyebrow">OPEN DATA PRODUCTS GOVERNANCE</p>''' + heading + '</h1>' + introduction + '</header>' + blocks + '</div></main>')

def stylesheet_url(name):
    digest = hashlib.sha256((ROOT / 'assets/governance' / name).read_bytes()).hexdigest()[:16]
    return f'/governance/assets/governance/{name}?v={digest}'

def page(route,title,description,content):
    p=out/route/'index.html';p.parent.mkdir(parents=True,exist_ok=True)
    page_shell = shell
    if route:
        # Reuse the landing hero while keeping the view's own heading as its h1.
        landing_template = (ROOT / 'assets/governance/landing.html').read_text()
        hero = landing_template.split('  <section class="gov-hero">', 1)[1].split('  </section>', 1)[0]
        hero = '<section class="gov-hero">' + hero + '</section>'
        hero = hero.replace('<h1>', '<p class="gov-hero-title">', 1).replace('</h1>', '</p>', 1)
        hero = re.sub(r'<p class="gov-intro">.*?</p><div class="gov-actions">.*?</div>', '', hero, count=1)
        content = '<div class="gov-landing gov-landing-compact">' + hero + '</div>' + content
        page_shell = page_shell.replace('</head>', f'<link rel="stylesheet" href="{stylesheet_url("landing.css")}">\n</head>')
    if not route or route in ('proposals/', 'decisions/', 'tsc/', 'tsc/join/', 'tsc/role/', 'tsc/meetings/', 'roadmap/', 'policies/') or re.fullmatch(r'(?:proposals/ODEP|decisions/DEC)-[0-9]+/', route):
        page_shell = page_shell.replace('<main class="container" style="padding-top: 150px; padding-bottom: 80px; min-height: 55vh;">{{CONTENT}}</main>', '{{CONTENT}}')
        style = 'landing.css' if not route else ('proposals-index.css' if route in ('proposals/', 'decisions/', 'tsc/', 'tsc/join/', 'tsc/role/', 'tsc/meetings/', 'roadmap/', 'policies/') else 'proposal.css')
        page_shell = page_shell.replace('</head>', f'<link rel="stylesheet" href="{stylesheet_url(style)}">\n<link rel="stylesheet" href="{stylesheet_url("membership.css")}">\n</head>')
    if route == 'proposals/':
        page_shell = page_shell.replace('</head>', '<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.7.2/css/all.min.css">\n</head>')
    if re.fullmatch(r'proposals/ODEP-[0-9]+/', route):
        digest = hashlib.sha256((ROOT / 'assets/governance/proposal-share.js').read_bytes()).hexdigest()[:16]
        page_shell = page_shell.replace('</head>', f'<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.7.2/css/all.min.css">\n<script defer src="/governance/assets/governance/proposal-share.js?v={digest}"></script>\n</head>')
    p.write_text(page_shell.replace('{{TITLE}}',html.escape(title, quote=True)).replace('{{DESCRIPTION}}',html.escape(description, quote=True)).replace('{{CANONICAL}}',html.escape(site_url+route, quote=True)).replace('{{CONTENT}}',content))
if validate(): raise SystemExit('Validation failed')
shutil.copytree(ROOT/'assets/governance', out/'assets/governance', ignore=shutil.ignore_patterns('landing.html'))
for path,route in routes.items():
    content=render(path)
    if path=='README.md':
        content=landing()
    if re.fullmatch(r'proposals/ODEP-[0-9]+\.md', path):
        content=record_page(path, content, 'proposal')
    if re.fullmatch(r'decisions/DEC-[0-9]+\.md', path):
        content=record_page(path, content, 'decision')
    if path=='tsc/README.md':
        content=overview_page(content, 'TSC')
        content=content.replace('</header>', '<div class="join-actions"><a class="membership-button" href="/governance/tsc/role/">What being a TSC member means</a><a href="/governance/tsc/join/">Join the TSC →</a></div></header>', 1)
        marker = '<section class="overview-section">'
        first = content.index(marker)
        second = content.index(marker, first + len(marker))
        content = content[:second] + tsc_members(load_members(ROOT)[0]) + content[second:]
    if path=='policies/README.md':
        content=overview_page(content, 'Policies')
    if path=='proposals/README.md':
        proposals = [proposal_record(p, ROOT) for p in sorted((ROOT/'proposals').glob('ODEP-*.md'))]
        decisions = [parse(p.read_text())[0] for p in sorted((ROOT/'decisions').glob('DEC-*.md'))]
        guidance = render('docs/proposal-guide.md')
        guidance = re.sub(r'<(/?)h([12])(?=[ >])', lambda m: '<'+m.group(1)+'h'+str(int(m.group(2))+1), guidance)
        content = proposal_index(proposals, decisions, guidance)
    if path=='decisions/README.md':
        records = [parse(p.read_text())[0] for p in (ROOT/'decisions').glob('DEC-*.md')]
        content = decision_index(records)
    if path=='roadmap/README.md':
        specs = json.loads((ROOT/'roadmap/specifications.json').read_text())
        proposal_data = [parse(p.read_text())[0] for p in (ROOT/'proposals').glob('ODEP-*.md')]
        decision_data = [parse(p.read_text())[0] for p in (ROOT/'decisions').glob('DEC-*.md')]
        content = render_roadmap(build_roadmap(specs, proposal_data, decision_data, json.loads((ROOT/'roadmap/products.json').read_text())))
    if path=='tsc/meetings/readme.md':
        content = meeting_index(ROOT)
    if route in page_metadata:
        title, description = page_metadata[route]
    else:
        data = parse((ROOT/path).read_text())[0]
        title = f'{data["id"]}: {data["title"]}'
        kind = 'enhancement proposal' if path.startswith('proposals/') else 'governance decision'
        state = data.get('status', data.get('outcome', '')).replace('-', ' ')
        description = f'{data["id"]}: {data["title"]}. Open Data Products {kind}; status: {state}.'
    page(route, title + ' | Open Data Products', description, content)
for route, content in (('tsc/join/', join_page()), ('tsc/role/', role_page())):
    title, description = page_metadata[route]
    page(route, title + ' | Open Data Products', description, content)

# This sitemap covers only this deployment, which is mounted under /governance/.
ET.register_namespace('', 'http://www.sitemaps.org/schemas/sitemap/0.9')
urlset = ET.Element('{http://www.sitemaps.org/schemas/sitemap/0.9}urlset')
for route in sorted(set(routes.values()) | {'tsc/join/', 'tsc/role/'}):
    url = ET.SubElement(urlset, '{http://www.sitemaps.org/schemas/sitemap/0.9}url')
    ET.SubElement(url, '{http://www.sitemaps.org/schemas/sitemap/0.9}loc').text = site_url + route
ET.ElementTree(urlset).write(out/'sitemap.xml', encoding='utf-8', xml_declaration=True)
(out/'members.json').write_text(json.dumps(load_members(ROOT)[0], indent=2, ensure_ascii=False)+'\n')
for kind,folder,prefix in [('proposals','proposals','ODEP-'),('decisions','decisions','DEC-')]:
    records=[]
    for p in sorted((ROOT/folder).glob(prefix+'*.md')):
        d=proposal_record(p, ROOT) if kind == 'proposals' else parse(p.read_text())[0];d['url']=f'https://opendataproducts.org/governance/{folder}/{p.stem}/';records.append(d)
    (out/(kind+'.json')).write_text(json.dumps(records,indent=2,default=str)+'\n')
(out/'roadmap.json').write_text(json.dumps(build_roadmap(json.loads((ROOT/'roadmap/specifications.json').read_text()), [parse(p.read_text())[0] for p in (ROOT/'proposals').glob('ODEP-*.md')], [parse(p.read_text())[0] for p in (ROOT/'decisions').glob('DEC-*.md')], json.loads((ROOT/'roadmap/products.json').read_text())),indent=2)+'\n')
print('Generated',len(routes) + 2,'pages and four registries')
