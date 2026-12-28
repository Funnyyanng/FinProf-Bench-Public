"""Amendment 02. Use a distinct backend and output path for all reader jobs."""
from reserve6 import *
from collect import SafeRedirect,u,ledger,stamp,uuid
import urllib.error
MODEL35='Qwen/Qwen3.5-35B-A3B'
PANEL=('ds','q35','km')
def prepare():
    return pack(dict(changes={f:digest((X/f).read_bytes())for f in ['reserve6.lock.json','panel6.py','amend2.md']},judge=MODEL35,previous=['u00','u02']))
def execute35(root,n):
    check(root!=X and X not in root.parents,'archive')
    def run(job):
        a,i,s,l=job
        f=root/rawfile('q35',a,i)
        if f.exists():return
        if not s:
            while not all((root/rawfile(w,'write',i)).exists()for w in authors(i)):time.sleep(4)
            s=prompt6(i,a,root);path=root/'prompts'/a/(i+'.sha')
            path.parent.mkdir(parents=True,exist_ok=True)
            h=digest(SYSTEM+'\n'+s)
            try:
                with path.open('x')as tmp:tmp.write(h)
            except FileExistsError:check(path.read_text()==h,'review drift')
        tag='q35/'+a+'/'+i
        key=(Path.home()/'.config/finprof/siliconflow.key').read_text(encoding='utf-8-sig').strip()
        body=dict(model=MODEL35,messages=[dict(role='system',content=SYSTEM),dict(role='user',content=s)],max_tokens=l,temperature=0,stream=False,enable_thinking=False)
        for j in range(3):
            t=stamp();ref=uuid.uuid4().hex[:16]
            ledger(root,dict(kind='reserve',task=tag,ref=ref,micro=3*(len((s+SYSTEM).encode())+512)+9*l),5200000)
            try:
                req=u.Request('https://api.siliconflow.cn/v1/chat/completions',data=json.dumps(body,ensure_ascii=False).encode(),headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'})
                response=json.load(u.build_opener(SafeRedirect()).open(req,timeout=180));break
            except urllib.error.HTTPError as ex:
                print(tag,ex.code,flush=True)
                if j==2 or ex.code not in (429,500,502,503):raise
                time.sleep(20*(j+1))
        usage={a:int(response['usage'][a])for a in ['prompt_tokens','completion_tokens']}
        ledger(root,dict(kind='settled',task=tag,ref=ref,micro=3*usage['prompt_tokens']+9*usage['completion_tokens']),5200000)
        z=response['choices'][0];out=z['message']['content']or''
        check(out.strip()and key not in out and '<think>'not in out,'invalid')
        r=dict(start=t,end=stamp(),model=MODEL35,tag=tag,prompt_sha=digest(SYSTEM+'\n'+s),max_tokens=l,finish=z['finish_reason'],usage=usage,answer=out.strip())
        f.parent.mkdir(parents=True,exist_ok=True)
        with f.open('xb')as stream:stream.write(pack(r))
        print(tag,len(out),flush=True)
    with cf.ThreadPoolExecutor(n)as pool:list(pool.map(run,jobs('qw')+[(a,i,None,1000)for a,i in matrix('ge')]))
if __name__=='__main__':
    path=X/'panel6.lock.json'
    if sys.argv[1:]==['freeze']:
        with path.open('xb')as f:f.write(prepare())
    check(register()==(X/'reserve6.lock.json').read_bytes()and prepare()==path.read_bytes(),'changes')
    if len(sys.argv)>2:execute35(Path(sys.argv[1]).resolve(),int(sys.argv[2]))
