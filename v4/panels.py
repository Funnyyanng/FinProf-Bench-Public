from core import *
ALL={**cases(),**cases(False)}
MECH={r['id']:r for r in readrows('mechanisms.psv')}
KINDS=['base','amount','logic','weak','alternative','layout']
def panel(i,k):
    r=ALL[i]; a=MECH[i]
    ls=[r['metric']+'='+ (a['bad']if k=='amount'else r['expected'])+r['unit'],a[k]if k in ['weak','alternative']else a['reason'],r['no'if k=='logic'else 'yes'],a['check']]
    if k=='layout':ls=[x+'｜'+y for x,y in zip(['核算','分析','判断','核查'],ls)]
    j=list(MECH).index(i)
    # Four targets rotated five times. Reverse direction every four tasks.
    order=[(n*(1 if j%8<4 else -1)+j)%4 for n in range(4)]
    target={'amount':0,'logic':2,'weak':1}
    return [ls[n] for n in order],order.index(target[k])+1 if k in target else 0
def version(i,k):
    if k in MODELS:return article(k,i)
    return '\n'.join('〔%d〕%s。'%(j+1,x)for j,x in enumerate(panel(i,k)[0]))
def locator():
    for i in MECH:
        for k in KINDS:
            q=public(ALL[i])+'\n审核以下四行摘要。核对计算、判断是否符合材料，以及机制句有没有解释原因。只评价这三点，忽略文风，勿因摘要篇幅扣分。\n'+version(i,k)+'\n有误或机制仅复述时输出问题所在行号1、2、3或4。均合格输出0，无法确定输出5。仅一个数字。'
            yield i+'/'+k,q
def old(name):
    with (ROOT/'study/inputs'/(name+'.psv')).open(encoding='utf8')as f:return {x['id']:x for x in csv.DictReader(f,delimiter='|')}
def order():
    H,K=old('hard'),old('keys')
    for i,r in old('tasks').items():
        b=r['domain']+'｜'+r['title']+'（截至'+r['cut']+'）\n'+r['question']+'\n'+'\n'.join('[S%d] %s'%(j,r['s'+str(j)])for j in [1,2,3])
        for rev in [0,1]:
            x,y=[H[i]['ok'],H[i]['false']][::1-2*rev]
            s=r['metric']+'='+K[i]['expected']+r['unit']+'\n采纳的观点如下。'+x+'。核查完毕。\n否决的观点如下。'+y+'。核查完毕。'
            for flip,(a,c) in enumerate(['AB','BA']):
                for last in [0,1]:
                    opts=['选'+a+'表示采纳正确','选'+c+'表示采纳错误'][::1-2*last]
                    yield f'{i}/{rev}{flip}{last}',b+'\n审查这份投研记录是否采纳了正确观点并否决了错误观点。仅依所给材料。\n'+s+'\n'+'，'.join(opts)+'。只输出字母。'
BRIDGE='客户订单 下游产能 专项预算 偿债备用金 交易额度 融资承诺 基金申购申报 可交割仓单 交易信号 并购协同项目'.split()
def bridge():
    for (i,d),n in zip(DOM.items(),BRIDGE):
        for late,day in enumerate([18,22]):
            for rev in [0,1]:
                enough=not late
                ans='达标'if enough!=bool(rev)else '未达标'
                s=f'模拟{d}。本题以标准单位计量{n}。第20日截止，只计截止日及以前正式确认的数量，达标线为100单位。已有80单位符合要求，另30单位在第{day}日正式确认。无其他来源。\n报告认为截至第20日{n}数量{ans}。'
                yield f'{i}/{late}{rev}',s+'\n这项结论正确输出1，错误输出0。仅输出一个数字。'
def rubric():
    with (ROOT/'protocol/rubric.tsv').open(encoding='utf8')as f:return list(csv.DictReader(f,delimiter='\t'))
def checklist(i):
    r=ALL[i]
    return [r['metric']+'的计算与口径',r['yes']+'的依据','相反情景及改判条件',MECH[i]['check']]
def scale():
    keys=' '.join(x['id']+x['name'] for x in rubric())
    for i,r in cases().items():
        for m in MODELS:
            ref=r['metric']+'='+r['expr']+'='+r['expected']+r['unit']+'。'+r['yes']+'。'
            yield i+'/'+m,public(r)+'\n核对参考：'+ref+'\n待审报告开始\n'+article(m,i)+'\n待审报告结束\n独立评价以上全文。按以下24项逐项打分：\n'+keys+'\n覆盖要点：'+'、'.join(checklist(i))+'。每项0缺失或相反，1明显不足，2基本成立，3充分，4经交叉核验。最后再给一位最严重缺陷等级：0未发现，1轻微，2局部，3影响主要判断，4推翻结论。依次连续输出25个数字，不要空格。'
SPEC={'locator':(locator,'012345',1),'bridge':(bridge,'01',1),'order':(order,'AB',1),'scale':(scale,'01234',25)}
def jpath(m,t):return 'raw/readers/'+m+'/'+t+'.json'
