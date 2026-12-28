"""Evidence audit. Exact arithmetic; citations locate text and do not establish truth."""
import ast, operator, re, unicodedata
from fractions import Fraction
from datetime import date
from . import task,card,read,tasks
OPS={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv}
def compute(expr):
    if not isinstance(expr,str) or len(expr)>240 or not re.fullmatch(r'[0-9()+*/. -]+',expr):
        raise ValueError('Only literals and basic arithmetic are supported')
    def visit(node):
        if isinstance(node,ast.Constant) and type(node.value) in (int,float):
            return Fraction(ast.get_source_segment(expr,node))
        if isinstance(node,ast.UnaryOp) and isinstance(node.op,(ast.USub,ast.UAdd)):
            return (-1 if isinstance(node.op,ast.USub) else 1)*visit(node.operand)
        if isinstance(node,ast.BinOp) and type(node.op) in OPS:
            return OPS[type(node.op)](visit(node.left),visit(node.right))
        raise ValueError('Unsupported arithmetic')
    return visit(ast.parse(expr,mode='eval').body)
def eligible(t):
    return {s['id'] for s in t['sources'] if date.fromisoformat(s['released'])<=date.fromisoformat(t['as_of'])}
def check_tasks():
    urls=read('protocol/sources.json')
    for i in tasks():
        t,c=task(i),card(i)
        if t['id']!=c['task'] or i!=t['id']: raise ValueError(i)
        if {'anchor','coverage','methods','critical','wrong','expected'}&set(t): raise ValueError('private data')
        if len({s['id'] for s in t['sources']})!=len(t['sources']):raise ValueError(i)
        for s in t['sources']:
            if t['origin']=='公开材料摘编':
                if urls[s['locator'].split(':')[0]]['released']!=s['released']: raise ValueError(i)
        if len(c['methods'])<2 or len(c['coverage'])!=4 or not c['critical']: raise ValueError(i)
        a=c['anchor']
        if not set(a['sources'])<=eligible(t) or not a['sources']: raise ValueError(i)
        if a['unit']!=t['check']['unit']: raise ValueError(i)
        if a['unit']=='判断':
            if a['expected'] not in ('是','否') or a['expression']: raise ValueError(i)
        elif Fraction(a['abs_tol'])<0 or abs(compute(a['expression'])-Fraction(a['expected']))>Fraction(a['abs_tol']):
            raise ValueError('Key mismatch '+i)
def norm(s):
    return unicodedata.normalize('NFKC',s).replace('−','-').replace('–','-').replace('﹣','-')
def citations(s):
    groups=re.findall(r'\[([^\]\n]{1,48})\]',norm(s))
    return sorted({x for g in groups for x in re.findall(r'(?<![a-zA-Z0-9])S[0-9]+(?!\d)',g)})
def extract(t,body):
    # Conservative extraction. Do not replace a missed key with an unrelated number.
    def clean(s):
        s=norm(s)
        # Keep arithmetic multiplication separate from Markdown emphasis.
        s=re.sub(r'(?<=[0-9])\s*\*\s*(?=[0-9(])','×',s)
        return re.sub(r'[\s*\x60_<>]','',s)
    name=clean(t['check']['metric'])
    out=[]
    for raw in body.splitlines():
        text=clean(raw)
        for found in re.finditer(re.escape(name)+r'[:=]+',text):
            v=text[found.end():]
            if t['check']['unit']=='判断':
                m=re.match(r'(是|否)(?=$|[。.,，;；【(\[])',v)
                if m: out.append(dict(value=m[1],unit='判断',quote=raw.strip(),refs=citations(raw)))
            else:
                m=re.match(r'([+-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?)(?![\d.])([A-Za-z%\u4e00-\u9fff]*)',v)
                if not m or v[m.end():].startswith(('+','-','/','×','*','÷','=')):continue
                u=m[2]
                if u.lower() in ['bp','bps']:u='基点'
                out.append(dict(value=m[1].replace(',',''),unit=u,quote=raw.strip(),refs=citations(raw)))
    return out
def audit(i,body):
    t,c=task(i),card(i)
    if not c.get('anchor'):
        refs=set(citations(body))
        ids={s['id'] for s in t['sources']}
        return dict(status='unstructured',hits=[],expected=None,unit=None,formula=None,abs_tol=None,required=[],
                    locator_complete=None,cited=sorted(refs),unknown_refs=sorted(refs-ids),late_refs=sorted(refs&(ids-eligible(t))))
    a=c['anchor']
    hits=extract(t,body)
    basic=lambda v:v if a['unit']=='判断' else Fraction(v)
    values={(basic(h['value']),h['unit']) for h in hits}
    if not hits: status='missing'
    elif len(values)>1: status='conflict'
    elif hits[0]['unit']!=a['unit']: status='unit_review'
    else:
        if a['unit']=='判断': ok=hits[0]['value']==a['expected']
        else: ok=abs(compute(a['expression'])-basic(hits[0]['value']))<=Fraction(a['abs_tol'])
        status='pass' if ok else 'contradicted'
    refs=set(citations(body))
    ids={s['id'] for s in t['sources']}
    cover=[set(a['sources'])<=set(h['refs'])<=eligible(t) for h in hits]
    return dict(status=status,hits=hits,expected=a['expected'],unit=a['unit'],formula=a['expression'],
                abs_tol=a['abs_tol'],required=a['sources'],locator_complete=bool(cover) and all(cover),
                cited=sorted(refs),unknown_refs=sorted(refs-ids),late_refs=sorted(refs&(ids-eligible(t))))
VERDICTS=('supported','partial','contradicted','unsupported','unverifiable')
KINDS=('fact','calculation','inference','forecast','judgment')
def claim_metrics(t,body,claims):
    seen=set()
    for r in claims:
        q=r['quote']
        if not q.strip() or q not in body or not r['reason'].strip():raise ValueError('Claim must be located and justified')
        if r['verdict'] not in VERDICTS or r['kind'] not in KINDS or type(r['key'])!=bool:raise ValueError('Invalid annotation')
        if r['quote'] in seen:raise ValueError('Duplicate audited statement')
        seen.add(r['quote'])
        if not set(r['sources'])<=eligible(t):raise ValueError('Unknown or future audit basis')
        if r['verdict'] in ('supported','partial','contradicted') and not r['sources']:raise ValueError('Missing basis')
    def ratio(rows):
        return {'supported':sum(r['verdict']=='supported' for r in rows),'n':len(rows)}
    refs=set(citations(body))
    ids={s['id'] for s in t['sources']}
    return dict(breakdown={v:sum(r['verdict']==v for r in claims) for v in VERDICTS},
        key_facts=ratio([r for r in claims if r['key'] and r['kind'] in ('fact','calculation')]),
        calculations=ratio([r for r in claims if r['kind']=='calculation']),
        reviewed_support=ratio(claims),key_support=ratio([r for r in claims if r['key']]),
        locator_exists=dict(n=len(refs),matched=len(refs&ids)),unverified=[r['quote'] for r in claims if r['verdict']=='unverifiable'])
