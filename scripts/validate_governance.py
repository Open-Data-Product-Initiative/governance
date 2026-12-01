#!/usr/bin/env python3
"""Validate source records and, when a Git base is supplied, lifecycle transitions."""
import argparse, datetime, json, re, subprocess, sys
from pathlib import Path
from urllib.parse import unquote, urlsplit
import yaml
from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]
PROPOSAL_SECTIONS = ['Summary','Problem Statement','Proposed Changes','Decision History']
PROPOSAL_IMPACT_SECTIONS = ['Impact and open questions', 'Impact on Implementations']
DECISION_SECTIONS = ['Rationale','Voting results','Recorded objections','Implementation responsibilities','References']
TRANSITIONS = {'draft':{'proposed','withdrawn'},'proposed':{'community-review','deferred','withdrawn'},'community-review':{'accepted','rejected','deferred','withdrawn'},'deferred':{'proposed','community-review','withdrawn'},'accepted':{'implementation','superseded'},'implementation':{'released','superseded'},'released':{'superseded'},'rejected':set(),'withdrawn':set(),'superseded':set()}
errors=[]
def fail(path,msg): errors.append(f'{path}: {msg}')
class UniqueLoader(yaml.SafeLoader):
    pass

def unique_mapping(loader, node, deep=False):
    result = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in result: raise ValueError(f'duplicate YAML key: {key}')
        result[key] = loader.construct_object(value_node, deep=deep)
    return result
UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, unique_mapping)

def normalize(value):
    if isinstance(value, (datetime.date, datetime.datetime)): return value.isoformat()
    if isinstance(value, dict): return {k: normalize(v) for k,v in value.items()}
    if isinstance(value, list): return [normalize(v) for v in value]
    return value

def parse(text):
    match=re.match(r'\A---\s*\n(.*?)\n---\s*\n', text, re.S)
    if not match: raise ValueError('missing YAML front matter')
    data=normalize(yaml.load(match.group(1),Loader=UniqueLoader))
    if not isinstance(data,dict): raise ValueError('metadata must be a mapping')
    return data, text[match.end():]
def load(kind):
    schema=json.loads((ROOT/'schemas'/f'{kind}.schema.json').read_text())
    validator=Draft202012Validator(schema,format_checker=FormatChecker())
    result={}
    folder='proposals' if kind=='proposal' else 'decisions'
    prefix='ODEP' if kind=='proposal' else 'DEC'
    for p in sorted((ROOT/folder).glob('*.md')):
        if p.name in ('README.md','TEMPLATE.md'): continue
        try:
            d,body=parse(p.read_text())
            for e in validator.iter_errors(d): fail(p.relative_to(ROOT),f'{list(e.absolute_path)} {e.message}')
            ident=d.get('id')
            if not isinstance(ident,str): continue
            if ident in result: fail(p,'duplicate identifier '+ident)
            if p.stem != ident or not re.fullmatch(prefix+r'-[0-9]{4,}',ident): fail(p,'filename and identifier must match')
            result[ident]=(d,p)
            def has_content(section):
                m=re.search(r'^## '+re.escape(section)+r'\s*\n(.*?)(?=^## |\Z)',body,re.M|re.S)
                if not m: return False
                content=re.sub(r'<!--.*?-->', '', m.group(1), flags=re.S)
                content=re.sub(r'^> \*\*Guidance:\*\*.*$', '', content, flags=re.M)
                return bool(content.strip())
            for section in PROPOSAL_SECTIONS if kind=='proposal' else DECISION_SECTIONS:
                if not has_content(section): fail(p,'missing or empty section '+section)
            if kind == 'proposal' and not any(has_content(section) for section in PROPOSAL_IMPACT_SECTIONS):
                fail(p,'missing or empty impact section')
        except (ValueError,yaml.YAMLError) as e: fail(p,str(e))
    return result

def expedited_acceptance(before, after, decision):
    """Recognize a recorded review exception, not the authority behind it."""
    exception = decision.get('reviewException') or {}
    return (before in ('draft', 'proposed') and after == 'accepted'
            and decision.get('outcome') == 'accepted'
            and bool(str(exception.get('approvedBy') or '').strip())
            and bool(str(exception.get('rationale') or '').strip()))

def validate(base=None):
    proposals=load('proposal'); decisions=load('decision')
    from members import load_members
    if (ROOT/'tsc/members.yaml').exists():
        _, member_issues = load_members(ROOT)
        errors.extend(member_issues)
    for ident,(d,p) in proposals.items():
        for target_spec in (d.get('targetReleases') or {}):
            if target_spec not in d.get('specifications', []) and target_spec not in d.get('products', []): fail(p,'target release references an unlisted specification or product '+target_spec)
        for ref in d.get('relatedProposals',[])+d.get('supersedes',[])+([d['supersededBy']] if d.get('supersededBy') else []):
            if ref not in proposals or ref==ident: fail(p,'invalid proposal reference '+str(ref))
        dec=d.get('decision') or {}; did=dec.get('id')
        if did:
            if did not in decisions: fail(p,'missing decision '+str(did))
            else:
                record,_=decisions[did]
                if ident not in record.get('relatedProposals',[]): fail(p,'decision does not reference proposal')
                if dec.get('date') != record.get('date'): fail(p,'decision date mismatch')
                if dec.get('reference') != '../decisions/'+did+'.md': fail(p,'decision reference must link to the decision record')
                if d.get('status') in ('accepted','implementation','released') and record.get('outcome')!='accepted': fail(p,'decision outcome is not accepted')
        if base:
            relative=p.relative_to(ROOT).as_posix()
            old=subprocess.run(['git','show',f'{base}:{relative}'],cwd=ROOT,capture_output=True,text=True)
            if old.returncode==0:
                try:
                    previous,_=parse(old.stdout); before=previous.get('status'); after=d.get('status')
                    if before!=after and after not in TRANSITIONS.get(before,set()):
                        # Bootstrap the initial process only when its own recorded TSC decision accepts it.
                        bootstrap = ident == 'ODEP-0001' and before == 'draft' and after == 'accepted' and did == 'DEC-0001' and did in decisions and decisions[did][0].get('outcome') == 'accepted'
                        expedited = bool(did and did in decisions and expedited_acceptance(before, after, decisions[did][0]))
                        if not (bootstrap or expedited): fail(p,f'illegal transition {before} → {after}')
                except (ValueError,yaml.YAMLError) as e: fail(p,'cannot parse base: '+str(e))
            elif d.get('status') != 'draft': fail(p,'new proposals must begin as draft')
    if base:
        oldfiles=subprocess.run(['git','ls-tree','-r','--name-only',base,'proposals','decisions'],cwd=ROOT,capture_output=True,text=True)
        if oldfiles.returncode: fail(base,'cannot inspect base revision')
        else:
            for name in oldfiles.stdout.splitlines():
                if re.fullmatch(r'(proposals/ODEP|decisions/DEC)-[0-9]{4,}\.md',name) and not (ROOT/name).exists(): fail(name,'records cannot be deleted or identifiers reused')
    for ident,(d,p) in decisions.items():
        for ref in d.get('relatedProposals',[]):
            if ref not in proposals: fail(p,'missing proposal '+ref)
    # Local Markdown links; skip historical external URLs and generated site paths.
    for p in ROOT.rglob('*.md'):
        if '.git' in p.parts or p.name=='TEMPLATE.md': continue
        text=p.read_text()
        for url in re.findall(r'(?<!!)\[[^\]]+\]\(([^\s)]+)(?:\s+[^)]*)?\)',text):
            u=urlsplit(url)
            if u.scheme or u.netloc or not u.path or u.path.startswith('/'): continue
            target=(p.parent/unquote(u.path)).resolve()
            if not target.exists(): fail(p.relative_to(ROOT),'broken link '+url)
    return errors
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--base');args=ap.parse_args()
    issues=validate(args.base)
    if issues: print('\n'.join(map(str,issues)),file=sys.stderr);sys.exit(1)
    print('Governance validation passed')
