"""Explicit quota amendment. No substitutions in the signed archive."""
from common import *
sys.path.insert(0,str(X))
from control import jobs
from readers import matrix,R,names
import time
J=('ds','qw','km')
def actual(i,w):return 'qw' if (i,w)==('ZI1','ge')else w
def authors(i,a='review'):return [actual(i,w)for w in names(i,a)]
def prompt6(i,a,root):
    import readers
    former=readers.loadraw
    # No monkey patch in concurrent workers. Bind the writer lookup in a local copy.
    import types
    fn=readers.reading
    return types.FunctionType(fn.__code__,dict(fn.__globals__,loadraw=lambda group,w,i,p:former(group,actual(i,w),i,p)))(i,a,root)
def register():
    return pack(dict(files={k:digest((X/k).read_bytes()) for k in ['amend.md','reserve6.py','reading.lock.json','control.lock.json']},
       model=MODELS['qw'],writing=digest(SYSTEM+'\n'+writer(R['ZI1'])),review=matrix('ge'),
       control=[(a,b,digest(SYSTEM+'\n'+s))for a,b,s,l in jobs('qw')]))
def execute(root,part):
    check(root!=X and X not in root.parents,'archive')
    if part=='write':
        collect(root,'qw','write',[('ZI1',writer(R['ZI1']),2500)],limit=5200000)
        return
    def run(job):
        a,i,s,l=job
        if not s:
            for _ in range(900):
                if all((root/rawfile(w,'write',i)).exists()for w in authors(i)):break
                time.sleep(2)
            s=prompt6(i,a,root)
            f=root/'prompts'/a/(i+'.sha')
            f.parent.mkdir(parents=True,exist_ok=True)
            h=digest(SYSTEM+'\n'+s)
            try:
                with f.open('x')as file:file.write(h)
            except FileExistsError:check(f.read_text()==h,'review drift')
        collect(root,'qw',a,[(i,s,l)],limit=5200000)
    rows=jobs('qw') if part=='control'else [(a,i,None,1000)for a,i in matrix('ge')]
    with cf.ThreadPoolExecutor(3)as pool:list(pool.map(run,rows))
if __name__=='__main__':
    flag=X/'reserve6.lock.json'
    if sys.argv[1:]==['freeze']:
        with flag.open('xb')as f:f.write(register())
    check(register()==flag.read_bytes(),'amendment')
    if len(sys.argv)>2:execute(Path(sys.argv[2]).resolve(),sys.argv[1])
