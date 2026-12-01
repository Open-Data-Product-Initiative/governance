#!/usr/bin/env python3
"""Generate GitHub Pages from governance Markdown and the main-site shell."""
import html,json,re,shutil
from pathlib import Path
from urllib.parse import unquote
import markdown
from validate_governance import ROOT,parse,validate

out=ROOT/'_site'; shutil.rmtree(out,ignore_errors=True);out.mkdir()
shell=(ROOT/'assets/site-shell.html').read_text()
base='https://github.com/Open-Data-Product-Initiative/governance/blob/main/'
routes={'README.md':'','tsc/README.md':'tsc/','tsc/meetings/readme.md':'tsc/meetings/','proposals/README.md':'proposals/','decisions/README.md':'decisions/','policies/README.md':'policies/','roadmap/README.md':'roadmap/'}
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
        return f'[{label}]('+('/governance/'+routes[target] if target in routes else (base.replace('/blob/','/tree/') if (ROOT/target).is_dir() else base)+target)+fragment+')'
    return markdown.markdown(re.sub(r'\[([^\]]+)\]\(([^ )]+)\)',link,text),extensions=['tables','fenced_code'])
def page(route,title,content):
    p=out/route/'index.html';p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(shell.replace('{{TITLE}}',html.escape(title)).replace('{{CONTENT}}',content).replace('{{CANONICAL}}','https://opendataproducts.org/governance/'+route))
if validate(): raise SystemExit('Validation failed')
for path,route in routes.items():
    content=render(path)
    if path=='README.md':
        content='<h1>Open Data Products Governance</h1><p>Open, transparent and community-driven governance for the Open Data Products specification family under LF AI &amp; Data.</p>'+content.replace('<h1>Open Data Products governance</h1>','')
    if path=='proposals/README.md':
        content+='<h2>All proposals</h2><p>Statuses include draft, proposed, community review, accepted, rejected, deferred, implementation, released, withdrawn and superseded. Approval is subject to the charter.</p><ul>'+''.join(f'<li><a href="/governance/proposals/{p.stem}/">{html.escape(p.stem)}: {html.escape(parse(p.read_text())[0]["title"])}</a> — {html.escape(parse(p.read_text())[0]["status"])}</li>' for p in sorted((ROOT/'proposals').glob('ODEP-*.md')))+'</ul>'
    if path=='decisions/README.md':
        records=sorted((ROOT/'decisions').glob('DEC-*.md'))
        if records: content+='<h2>Recorded decisions</h2><ul>'+''.join(f'<li><a href="/governance/decisions/{p.stem}/">{html.escape(p.stem)}: {html.escape(parse(p.read_text())[0]["title"])}</a> — {html.escape(parse(p.read_text())[0]["date"])}</li>' for p in records)+'</ul>'
    if path=='tsc/meetings/readme.md':
        content+='<ul>'+''.join(f'<li><a href="{base}{p.relative_to(ROOT).as_posix()}">{html.escape(p.stem)}</a></li>' for p in sorted((ROOT/'tsc/meetings').glob('20*/*.md'),reverse=True))+'</ul>'
    page(route,'Open Data Products Governance',content)
for kind,folder,prefix in [('proposals','proposals','ODEP-'),('decisions','decisions','DEC-')]:
    records=[]
    for p in sorted((ROOT/folder).glob(prefix+'*.md')):
        d,_=parse(p.read_text());d['url']=f'https://opendataproducts.org/governance/{folder}/{p.stem}/';records.append(d)
    (out/(kind+'.json')).write_text(json.dumps(records,indent=2,default=str)+'\n')
(out/'roadmap.json').write_text(json.dumps({'status':'historical','source':'https://github.com/Open-Data-Product-Initiative/governance/blob/main/roadmap/odps-roadmap.md','currentCommitments':[]},indent=2)+'\n')
print('Generated',len(routes),'pages and three registries')
