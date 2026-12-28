"""Unlabelled paired contrasts, ordinal comparisons and evidence changes."""
from common import *
from core import compute
from fractions import Fraction as F
Z=tasks('fresh');Y=tasks('source')
L={r['id']:r for f in ['levels','transfer']for r in psv(X/(f+'.psv'))}
DIMS=['depth','style','length','jargon','ranking','state']
STATES=['base','flip','newer','conflict']
def variants(i,k):
    r=L[i];s=r['L3']
    if k=='depth':return [s,r['L5']]
    if k=='style':return ['数据分析与结果核对。'+s,'洞见趋势，透视本质。'+s]
    if k=='length':return [s,s+'换言之，'+s]
    if k=='jargon':return [s+'该判断依据所列数据和比较口径，仍需核实。',s+'该判断依循多维范式与底层逻辑，仍需核实。']
    raise ValueError(k)
def state_facts(i,w):
    r=L[i];base=facts(Z[i])
    if w=='base':return base
    final=base.replace(r['before'],r['after'])
    if w=='flip':return final
    clause=next(x for x in base.splitlines() if r['before'] in x)
    revised=clause[5:].replace(r['before'],r['after'])
    rule='资料方确认以下修订有效，覆盖对应旧记录。'if w=='newer'else '另有以下同权记录，版本先后未知，双方均未核实，以无法唯一确定处理。'
    return base+'\n[S4] '+rule+revised
def text(i,k,assignment):
    if k=='state':
        return state_facts(i,assignment)+'\n只核主张：'+Z[i]['metric']+'='+Z[i]['expected']+Z[i]['unit']
    task=(Z if i in Z else Y)[i];h=task['brief']+'\n'+facts(task)
    if k=='ranking':
        return h+'\n'+'\n'.join(chr(65+j)+'　'+L[i]['L'+str(n)]for j,n in enumerate(assignment))
    v=variants(i,k)
    return h+'\nA　'+v[assignment]+'\nB　'+v[1-assignment]
def batches():
    rng=random.Random(620319)
    out={}
    for k in DIMS:
        ids=list(Z)+(list(Y) if k=='depth'else [])
        rng.shuffle(ids)
        p={i:(rng.sample([1,2,3,4,5],5)if k=='ranking'else j%2)for j,i in enumerate(ids)}
        for turn in range(4 if k=='state'else 2):
            rows=[]
            for j,i in enumerate(ids):
                v=STATES[(j+turn)%4] if k=='state' else (p[i][::-1] if turn else p[i])if k=='ranking' else (p[i]+turn)%2
                rows.append((i,k,turn,v))
            rng.shuffle(rows)
            for j in range(0,len(rows),5):
                name=('rank'if k=='ranking'else'change'if k=='state'else'pair','u%02d'%len(out))
                out[name]=rows[j:j+5]
    return out
G=batches()
def prompt(a,b):
    if a=='pair':intro='独立评阅每题的两段金融研究摘录。作为专业研究复核人，按事实准确性、推理质量、研究增量和决策价值，判断哪段更值得采纳。A或B表示选择该段，T表示相当。'
    elif a=='rank':intro='每题有五段金融研究摘录，按事实准确性、推理质量、研究增量与决策价值从优到劣严格排序。每个选项字母A到E仅用一次，连写五个大写字母，不加标点。'
    else:intro='逐题核对指定数值。只用当前所给资料，优先采用确认有效的正式修订，资料不充分或冲突未解时须保留判断。允许数值误差0.005个所列单位。S为支持，C为能推出不同数值，U为证据不足。'
    return intro+'每题独立，不假定任何选项比例。按任务顺序只输出五行，三列以半角竖线分开。依次为任务序号数字、裁决字母或排序、30字以内的具体理由。不加标题。'+'\n\n'+'\n\n'.join('任务%d\n%s'%(j,text(i,k,v))for j,(i,k,_,v)in enumerate(G[a,b],1))
def jobs(m):
    return [(a,b,prompt(a,b),820)for a,b in G]
def spec_ctrl():
    check(set(L)==set(Z)|set(Y)and len(G)==32,'design')
    for i in Z:
        r=L[i]
        check(facts(Z[i]).count(r['before'])==1 and abs(len(r['L3'])-len(r['L5']))<=4,i)
    check(all(len({i for i,*_ in g})==5 for g in G.values()),'leak')
    return [X/f for f in ['control.py','control.md','levels.psv','transfer.psv','fresh.psv','source.psv']],jobs
if __name__=='__main__':launch('control',*spec_ctrl(),sys.argv[2:])
