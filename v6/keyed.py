"""Exploratory format intervention. Rerun all panels on both affected endpoints."""
from panel6 import *
from collect import collect
EDIT=('ds','q35')
def reform(i,a,root):
    s=prompt6(i,a,root)
    check(s.count('只输出三行，每行五列')==1,'prompt')
    return s.partition('只输出三行，每行五列')[0]+'''返回一个标准 JSON 数组，恰好三个对象，每稿一个。不加说明或代码框。各对象严格使用以下字段（全部必填）。
“稿号”为稿件序号整数。请分别填写九个分数字段“范围”“证据”“方法”“机制”“风险”“洞察”“边界”“表达”“领域”，每个字段一个0至4的整数。另填“严重”为0至4的整数。“引文”为从所评稿逐字摘录的连续6到24字。“理由”为具体核对理由（50字内）。使用标准半角双引号。'''
def extra(m,root):
    for a,i in matrix('ge'if m=='q35'else m):
        yield 'json'+a,i,reform(i,a,root),1000
def stamp6(root):
    return pack(dict(files={n:digest((X/n).read_bytes())for n in ['format.md','keyed.py','panel6.lock.json']},
             jobs={m:[(a,i,digest(SYSTEM+'\n'+s),l)for a,i,s,l in extra(m,root)]for m in EDIT}))
def dispatch(root,m,n):
    check(root!=X and X not in root.parents and m in EDIT,'archive')
    def one(job):
        a,i,s,l=job
        if m=='ds':
            collect(root,'ds',a,[(i,s,l)],limit=5200000);return
        f=root/rawfile(m,a,i)
        if f.exists():return
        tag=m+'/'+a+'/'+i
        key=(Path.home()/'.config/finprof/siliconflow.key').read_text(encoding='utf-8-sig').strip()
        body=dict(model=MODEL35,messages=[dict(role='system',content=SYSTEM),dict(role='user',content=s)],max_tokens=l,temperature=0,stream=False,enable_thinking=False)
        t=stamp();ref=uuid.uuid4().hex[:16]
        ledger(root,dict(kind='reserve',task=tag,ref=ref,micro=3*(len((s+SYSTEM).encode())+512)+9*l),5200000)
        req=u.Request('https://api.siliconflow.cn/v1/chat/completions',data=json.dumps(body,ensure_ascii=False).encode(),headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'})
        response=json.load(u.build_opener(SafeRedirect()).open(req,timeout=180))
        usage={a:int(response['usage'][a])for a in ['prompt_tokens','completion_tokens']}
        ledger(root,dict(kind='settled',task=tag,ref=ref,micro=3*usage['prompt_tokens']+9*usage['completion_tokens']),5200000)
        z=response['choices'][0];out=z['message']['content']or''
        check(out.strip()and key not in out and '<think>'not in out,'invalid')
        r=dict(start=t,end=stamp(),model=MODEL35,tag=tag,prompt_sha=digest(SYSTEM+'\n'+s),max_tokens=l,finish=z['finish_reason'],usage=usage,answer=out.strip())
        f.parent.mkdir(parents=True,exist_ok=True)
        with f.open('xb')as stream:stream.write(pack(r))
        print(tag,len(out),flush=True)
    with cf.ThreadPoolExecutor(n)as pool:list(pool.map(one,extra(m,root)))
if __name__=='__main__':
    root=Path(sys.argv[1]).resolve()
    p=X/'keyed.lock.json'
    if sys.argv[2]=='freeze':
        with p.open('xb')as f:f.write(stamp6(root))
    check(p.read_bytes()==stamp6(root),'freeze')
    if len(sys.argv)>3:dispatch(root,sys.argv[2],int(sys.argv[3]))
