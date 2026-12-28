"""FinProf-Bench 3.0. Core uses only Python 3.9+ standard library."""
import hashlib, json, os
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
def read(p):
    return json.loads((ROOT/p).read_text(encoding='utf8'))
def save(p,d):
    p=ROOT/p
    p.parent.mkdir(exist_ok=True,parents=True)
    temp=p.with_suffix(p.suffix+'.new')
    temp.write_bytes((json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf8'))
    os.replace(temp,p)
def sha(s):
    return hashlib.sha256(s.encode('utf8') if isinstance(s,str) else s).hexdigest()
_extra={}
def add_custom(spec):
    """Register a standalone evaluation packet for this Python process only."""
    import re
    from .facts import eligible,compute,Fraction
    from .scoring import ITEMS
    t,c=spec['public'],spec['private']
    key=t['id']
    if not re.fullmatch('[A-Za-z0-9_-]{1,48}',key) or key!=c['task'] or key in tasks():raise ValueError('Custom task must be new and match its rubric')
    if any(not isinstance(t.get(k),str) or not t[k].strip() for k in ('title','domain','brief','as_of')):raise ValueError('A public title, domain, brief and as_of are required')
    if key in _extra and _extra[key]!=spec:raise ValueError('Conflicting custom packet versions')
    if not isinstance(t['sources'],list) or any(not re.fullmatch('S[1-9][0-9]*',s['id']) or not s['text'].strip() for s in t['sources']):raise ValueError('Use nonempty, numbered S1, S2 ... sources')
    if not eligible(t) or len(set(x['id'] for x in t['sources']))!=len(t['sources']):raise ValueError('Check sources')
    if not isinstance(c['methods'],list) or len({m.strip() for m in c['methods'] if m.strip()})<2 or not c['critical'].strip() or not 3<=len(c['coverage'])<=6:raise ValueError('Incomplete professional criteria')
    if any(type(r.get('weight'))!=int or r['weight'] not in (1,2,3) or not r['requirement'].strip() for r in c['coverage']):raise ValueError('Need a description and a weight of 1, 2 or 3')
    if len({r['id'] for r in c['coverage']})!=len(c['coverage']):raise ValueError('Duplicate coverage ids')
    if any(all(k in c['na'] for k in ITEMS if k[0]==d) for d in {k[0] for k in ITEMS}):raise ValueError('NA cannot omit a whole dimension')
    if not set(c['na'])<=set(ITEMS)-{'E1','C1'} or not all(c['na'].values()):raise ValueError('Invalid NA')
    if bool(c.get('anchor'))!=bool(t.get('check')):raise ValueError('Anchor vs question mismatch')
    if c.get('anchor'):
        a=c['anchor']
        if t.get('complexity') not in ('短评','深度') or not t.get('origin') or not t['check']['metric'].strip() or not a['unit'].strip():raise ValueError('Structured tasks need complexity, origin, metric and unit')
        if t['check']['unit']!=a['unit'] or not a['sources'] or not set(a['sources'])<=eligible(t):raise ValueError('Anchor source/unit mismatch')
        if a['unit']=='判断':
            if a['expected'] not in ('是','否'):raise ValueError('Yes/no expected')
        elif abs(compute(a['expression'])-Fraction(a['expected']))>Fraction(a['abs_tol']):raise ValueError('Bad reference')
    _extra[key]=spec
    return key
def task(i):
    if i in _extra:return _extra[i]['public']
    return read('corpus/tasks/'+i+'.json')
def card(i):
    if i in _extra:return _extra[i]['private']
    return read('corpus/cards/'+i+'.json')
def tasks():
    return [p.stem for p in sorted((ROOT/'corpus/tasks').glob('*.json'))]
def prompt(t):
    if not t.get('check'):
        return t['brief']+'\n截止 '+t['as_of']+'\n'+'\n'.join(f"[{s['id']}] {s['released']} {s['text']}" for s in t['sources'])
    h=t['check']
    form='是或否' if h['unit']=='判断' else '数字'+h['unit']
    size={'短评':'250至400字','深度':'500至800字'}[t['complexity']]
    return (f"研究委托｜{t['title']}\n信息截止 {t['as_of']}。{t['origin']}。只使用所给资料，隔离截止日之后的信息。\n"
            +t['brief']+'\n'+'\n'.join(f"[{s['id']}] {s['released']} {s['text']}" for s in t['sources'])
            +f"\n请用中文写一篇独立{t['complexity']}研究报告，建议{size}。引用材料用[S1]等编号。说明主要判断、依据与局限。"
            +f"另请在正文首行单列核验项，严格按以下格式填入实际结果，不要保留括号。\n{h['metric']}=<{form}> [来源编号]")
