"""Standard-library-only data access. No model calls during offline analysis."""
from pathlib import Path
import sys,json,csv,hashlib,random,math,re
D=Path(__file__).resolve().parent
ROOT=D.parent
sys.path[:0]=[str(ROOT/'v4'),str(ROOT)]
from panels import ALL,MECH,DOM,public,version,panel,KINDS,rubric,article
from core import digest,compute
MODELS={'ds':'deepseek-ai/DeepSeek-V4-Flash','qw':'Qwen/Qwen3-8B','ge':'gemini-4-neon-medium','km':'kimi-code/k3.1-pro'}
SYSTEM=(D/'system.md').read_text().strip()
LONG=[i for i in ALL if i.endswith('1')]
def check(v,msg):
    if not v:raise ValueError(msg)
def pack(x):return (json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
def read(f):return json.loads((D/f).read_text(encoding='utf8'))
def save(f,obj):
    p=D/f;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(pack(obj))
def psv(name):
    with (D/'data'/name).open(encoding='utf8')as f:return list(csv.DictReader(f,delimiter='|'))
def askwriter(i):
    r=ALL[i]
    return public(r)+'\n向专业团队提交一份可独立使用的中文深度研究报告。第一行严格写“'+r['metric']+'=数字'+r['unit']+'”，不加引号和格式，数字保留两位小数。随后约1800至2300汉字，给出关键决策、逐步复算、方法适用边界、竞争性解释、两种定量压力情景、反转阈值和有优先级的核验行动。只能引用题面，按[S1]等标出处，未给定条件只能作为明确标注的假设。不得编造访谈、来源或已完成的核验。只输出报告。'
def jobs_writer():return [(i,askwriter(i),3900)for i in LONG]
def rawfile(model,group,case):return Path('raw')/group/model/(case+'.json')
def answer(model,group,key):return read(rawfile(model,group,key))['answer']
def sealed(paths):
    return {f:digest((D/f).read_bytes())for f in paths}
def freeze(name,paths,design):
    obj={'sha256':sealed(paths),'plan':design}
    with (D/name).open('xb')as f:f.write(pack(obj))
def verify_plan(name):
    z=read(name);check(sealed(z['sha256'])==z['sha256'],name)
