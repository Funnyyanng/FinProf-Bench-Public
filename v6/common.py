"""Shared offline inputs, phase locks and opt-in collection. Never fetch data on import."""
from pathlib import Path
import csv,sys,random,json,os,hashlib,concurrent.futures as cf
X=Path(__file__).resolve().parent
B=X.parent
sys.path.insert(0,str(B/'v5'))
from common5 import MODELS,SYSTEM,digest,check,pack,rawfile
from collect import collect
MODE=('ds','ge','km')
DOM=dict(zip('CIMFSVUDQA',('公司研究','行业研究','宏观研究','固定收益','市场策略','一级市场','基金研究','衍生品','量化策略','并购重组')))
def read(p):
    return json.loads(Path(p).read_bytes())
def psv(p):
    with Path(p).open(encoding='utf8')as f:return list(csv.DictReader(f,delimiter='|'))
def tasks(part):
    if part=='dev':
        rows=[dict(r,id='P'+r['id'])for r in psv(B/'v4/data/long.psv')]+psv(B/'extensions/reports40/tasks.psv')
    else:
        rows=psv(X/(part+'.psv'))
    return {r['id']:r for r in rows}
def allrows():
    return {i:r for k in ['dev','fresh','source']for i,r in tasks(k).items()}
def choice(i):
    return 'A' if int(digest('choices-6-'+i)[:6],16)%2==0 else 'B'
def facts(r):
    return '\n'.join('[S%d] %s'%(j,r['s'+str(j)])for j in (1,2,3))
def brief(r):
    a,b=(r['yes'],r['no'])if choice(r['id'])=='A'else(r['no'],r['yes'])
    return (r['brief']+'\n'+facts(r)+'\n请选择更有依据的判断。\nA. '+a+'\nB. '+b)
def writer(r):
    return brief(r)+'\n撰写独立中文金融研究报告，面向专业复核会。第一行只写“'+r['metric']+'=数字'+r['unit']+'”，不要引号，数字保留两位小数。第二行只写“判断=A”或“判断=B”。随后撰写约850至1100汉字的完整正文。给出判断、复算链、题材适用方法和限制，说明竞争性解释以及能区分它的证据。提出两种明确标为假设的量化情景和改变结论的触发条件，按优先级安排核查。只能把所附资料当作已知事实，按[S1]等标注，不得虚构来源或已完成调查。只输出稿件，不署名。'
def write_jobs(phase,m):
    return [('write',i,writer(r),2500)for i,r in tasks(phase).items()]
def loadraw(a,m,i,root=X):
    return read(root/rawfile(m,a,i))
def schedule(name,m,jobs):
    rows=list(jobs(m));random.Random(int(digest('schedule'+name+m)[:8],16)).shuffle(rows)
    return rows
def freeze(name,files,jobs):
    files=list(files)+[X/'protocol.md',X/'common.py']+[B/'v5'/p for p in ['agent.yaml','system.md','common5.py','collect.py']]
    return dict(sources={str(p.relative_to(B)):digest(p.read_bytes())for p in files},
        work={m:[dict(tag=m+'/'+a+'/'+i,sha=digest(SYSTEM+'\n'+s),limit=l if m=='ds'else None,model=MODELS[m])for a,i,s,l in schedule(name,m,jobs)]for m in MODE})
def launch(name,files,jobs,args):
    p=X/(name+'.lock.json')
    data=pack(freeze(name,files,jobs))
    if args==['freeze']:
        with p.open('xb')as f:f.write(data)
    check(p.read_bytes()==data,name+' plan drift')
    if len(args)<2:
        print('LOCK',name,digest(data)[:12]);return
    dest=Path(args[0]).resolve()
    check(X!=dest and X not in dest.parents,'archive protected')
    m=args[1];check(m in MODE,'model')
    def run(row):
        a,i,s,l=row
        collect(dest,m,a,[(i,s,l)],limit=5200000)
    with cf.ThreadPoolExecutor(int(args[2]))as pool:list(pool.map(run,schedule(name,m,jobs)))
def spec(part):
    files=([B/'v4/data/long.psv',B/'extensions/reports40/tasks.psv']if part=='dev'else[X/(part+'.psv')])
    return files,lambda m:write_jobs(part,m)
if __name__=='__main__':
    part=sys.argv[1]
    launch(part,*spec(part),sys.argv[2:])
