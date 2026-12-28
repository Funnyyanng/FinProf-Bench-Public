"""Optional paid collection. Always use a separate destination. The archived evidence is read-only."""
from common5 import *
from datetime import datetime,timezone
import time,os,subprocess as sp,urllib.request as u,urllib.error,uuid,fcntl,tempfile,shutil,concurrent.futures as cf
def stamp():return datetime.now(timezone.utc).isoformat(timespec='seconds')
def ledger(base,event,limit):
    # Costs are in millionths of CNY, both APIs reserved at the same conservative rates.
    with (base/'cost.ndjson').open('a+',encoding='utf8') as f:
        fcntl.flock(f,fcntl.LOCK_EX)
        f.seek(0);outstanding={}
        for l in f:
            x=json.loads(l);outstanding[x['ref']]=x['micro']
        if event['kind']=='reserve' and sum(outstanding.values())+event['micro']>limit:raise RuntimeError('reserve limit')
        f.write(json.dumps(dict(time=stamp(),**event))+'\n')
class SafeRedirect(u.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None
def call(base,m,prompt,lim,task,limit):
    model=MODELS[m]; usage={};finish='completed'
    if m in ['ds','qw']:
        k=(Path.home()/'.config/finprof/siliconflow.key').read_text(encoding='utf-8-sig').strip()
        check(bool(re.fullmatch(r'[-A-Za-z0-9_.=]{20,150}',k)),'key format')
        body=dict(model=model,messages=[dict(role='system',content=SYSTEM),dict(role='user',content=prompt)],max_tokens=lim,temperature=0,stream=False,enable_thinking=False)
        ref=uuid.uuid4().hex[:16]
        ledger(base,dict(kind='reserve',task=task,ref=ref,micro=3*(len((prompt+SYSTEM).encode())+512)+9*lim),limit)
        rq=u.Request('https://api.siliconflow.cn/v1/chat/completions',data=json.dumps(body,ensure_ascii=False).encode(),headers={'Authorization':'Bearer '+k,'Content-Type':'application/json'})
        res=json.load(u.build_opener(SafeRedirect()).open(rq,timeout=160))
        usage={a:int(res['usage'][a])for a in ['prompt_tokens','completion_tokens']}
        ledger(base,dict(kind='settled',task=task,ref=ref,micro=3*usage['prompt_tokens']+9*usage['completion_tokens']),limit)
        msg=res['choices'][0];finish=msg['finish_reason'];out=msg['message']['content'] or ''
        check(k not in out,'privacy')
    else:
        with tempfile.TemporaryDirectory()as work:
            h=Path(work)
            if m=='km':
                for name in ['agent.yaml','system.md']:shutil.copyfile(D/name,h/name)
                (h/'skills').mkdir()
                cmd=['kimi','--quiet','--thinking','--agent-file','agent.yaml','--skills-dir','skills','-m',model,'--max-steps-per-turn','1','--max-retries-per-step','1','-p',prompt]
            else:
                cmd=['agy','--disable-slash-commands','--output-format','json','--model',model,'-p',SYSTEM+'\n'+prompt]
            z=sp.run(cmd,cwd=work,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.PIPE,timeout=360)
            if z.returncode:raise RuntimeError('cli status '+str(z.returncode))
            out=z.stdout.decode()
            if m=='ge':
                x=json.loads(out)
                check(x['status']=='SUCCESS'and x['num_turns']==1,'Gemini turn')
                out=x['response'];usage={k:v for k,v in x.get('usage',{}).items() if k in ('input_tokens','output_tokens','total_tokens')}
    check(out.strip() and '<think>' not in out and 'Error code: 'not in out[:20],'empty or invalid')
    return dict(model=model,tag=task,prompt_sha=digest(SYSTEM+'\n'+prompt),max_tokens=lim if m in ['ds','qw']else None,finish=finish,usage=usage,answer=out.strip())
def collect(base,m,group,jobs,workers=1,limit=8500000):
    if base.resolve()==D.resolve() and not os.getenv('FP5_INITIAL'):raise ValueError('Use fresh output path')
    base.mkdir(exist_ok=True,parents=True)
    def run(j):
        case,prompt,lim=j
        p=base/rawfile(m,group,case)
        if p.exists():
            check(json.loads(p.read_text())['prompt_sha']==digest(SYSTEM+'\n'+prompt),'stale')
            return
        p.parent.mkdir(parents=True,exist_ok=True)
        tag=m+'/'+group+'/'+case
        for a in range(3):
            try:
                t=stamp();v=call(base,m,prompt,lim,tag,limit)
                with p.open('xb')as f:f.write(pack(dict(start=t,end=stamp(),**v)))
                print(tag,len(v['answer']),v['finish'],flush=True)
                return
            except Exception as ex:
                print(tag,'failure',type(ex).__name__,getattr(ex,'code','-'),flush=True)
                if a==2 or isinstance(ex,FileExistsError) or str(ex)=='reserve limit' or getattr(ex,'code',0) in [400,401,402,403,404]:raise
                time.sleep(8*(a+1))
    with cf.ThreadPoolExecutor(workers)as pool:list(pool.map(run,jobs))
if __name__=='__main__':
    dest,model,group,workers=sys.argv[1:]
    if group=='writing':jobs=jobs_writer()
    else:
        from design import schedule
        jobs=schedule(group,Path(dest))
    collect(Path(dest),model,group,jobs,int(workers))
