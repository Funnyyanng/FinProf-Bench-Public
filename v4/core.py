"""Pure-Python construction, release inputs and deterministic prompts."""
import csv,hashlib,json,re,sys,math
from pathlib import Path
from fractions import Fraction as F
V=Path(__file__).resolve().parent
ROOT=V.parent
sys.path.insert(0,str(ROOT))
from fpbench.facts import compute
DOM=dict(zip('CIMFSVUDQA','公司研究 行业研究 宏观研究 固收信用 市场策略 一级市场 基金研究 衍生品 量化策略 并购重组'.split()))
MODELS=['q05','gm1','ll1','q15','q17']
JUDGES=['q15','gm1','q17']
def digest(x):return hashlib.sha256(x.encode()if isinstance(x,str)else x).hexdigest()
def load(f):return json.loads((V/f).read_text(encoding='utf8'))
def enc(x):return (json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
def store(f,x):
    p=V/f;p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes(enc(x))
def readrows(name):
    with (V/'data'/name).open(encoding='utf8')as f:return list(csv.DictReader(f,delimiter='|'))
def cases(long=True):
    return {r['id']:r for r in readrows('long.psv' if long else 'short.psv')}
def public(r):
    return '【模拟委托】'+DOM[r['id'][0]]+'｜'+r['title']+'\n'+r['brief']+'\n'+'\n'.join('[S%d] '%j+r['s'+str(j)]for j in [1,2,3])
PARTS=['关键判断与复算','作用机制与专业口径','压力情景与反证','采用条件与核查计划']
def instruction(r,n,anchor=''):
    first='第一行只填“'+r['metric']+'=数字'+r['unit']+'”，数字保留两位小数，无需加正号。'
    common=public(r)+'\n材料均为构造情景。请用中文撰写供专业团队使用的研究备忘录，事实仅限题中内容。标注[S1]等依据，额外情景须声明为假设。'
    if n==-1:return common+first+'随后写一份约250字的短评，给出计算、机制、建议和改变判断的条件。'
    spec=[first+'逐步说明口径、单位与计算步骤。回答核心决策，指出决定结果的约束并尝试独立复算。',
        '解释关键数字之间的传导关系，区分相关与因果。拆出一个常被忽略的机制及一个替代解释，指出能区分两者的观测证据。',
        '按材料给出两个方向不同的假设情景。写出改变哪些变量、怎样核算、何处发生结论反转和哪一点仍无法识别。',
        '向委托人给出附条件的执行建议。按决策影响排序列出需要取得的原始凭证、核验步骤、否定已有判断的条件及后续跟踪安排。'][n]
    prev=('\n首节开头仅供衔接，若有错误请纠正：\n'+anchor[:160])if n else ''
    return common+prev+'\n这是四节深度报告的第%d节《%s》。只写本节正文约750至900个汉字，避免空泛套话，不复述任务。'%(n+1,PARTS[n])+spec
def section_path(m,name):return 'raw/writers/'+m+'/'+name+'.json'
def sections(m,deep=True,where=None):
    return [json.loads(((where or V)/section_path(m,x)).read_text(encoding='utf8')) for x in (['part0','part1','part2','part3']if deep else ['short'])]
def article(m,i,where=None):
    deep=i.endswith('1')
    ss=sections(m,deep,where)
    if not deep:return ss[0]['rows'][i]['text'].strip()
    return '\n\n'.join('## '+PARTS[n]+'\n'+x['rows'][i]['text'].strip() for n,x in enumerate(ss))
