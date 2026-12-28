const {studies,primary,models,dims,counts}=DATA;
const tabs={E:'门槛能否跨过',F:'如何区分成因',B:'哪句话有增量',C:'证据是否足够',G:'拆分复验',A:'原稿评语',D:'同数异义'};
const modes={plain:'综合印象',audit:'增量核验',challenge:'反例核验',compute:'逐项核算',map:'填写信号'};
const descriptions={
 G:'先判断资料能不能支持底层命题，再辨认两稿的立场。每个流程均用四次请求，拆分流程复用两项中间判断。只适用于可判断立场的封闭题。',
 E:'两篇意见保持原样。试着交换限额，找出单独核实到边界时，能改变原判断的核查路径。',
 F:'三种解释只剩两种可能。若一项检验在两种解释下的预期结果不同，它才有辨别力。',
 B:'选择等长换句、删除机制、错值或调整团队已知信息。在相同委托下，比较每份分析带来的新认识。',
 C:'两篇意见保持原样。切换第三条材料，看看定量结论的必要前提是否成立。',
 A:'逐篇查阅两到三种评审给出的维度、档位和引文。高分或同档并不能证明某条推论成立。',
 D:'在没有改写的模型正文里按数字检索，再核对它的对象、时期、单位和所用基准。没有检出也可能是换了表达方式。'
};
const links={
 G:{given:'记录配置一',open:'记录配置二'},
 E:{west:'限额配置一',east:'交换限额',equal:'相同限额'},
 F:{left:'前提配置一',right:'前提配置二',both:'前提配置三'},
 B:{bridge:'等长换句',whole:'整稿换句',mechanism:'删除机制',test:'删除检验',error:'数值替换',reverse:'短分析与长复述',compress:'压缩改写',jargon:'加术语',identical:'相同稿',prior_p:'已知推导',prior_t:'已知核查'},
 C:{given:'补充口径一',open:'补充口径二'}
};
const names=['第一稿','第二稿','平局','存疑','无效或未回收'];
const defaults={A:'YV1-ds',B:'YV1',C:'TC',G:'MC',D:'XS2a-ds',E:'HC',F:'WC'};
const defaultsState={B:'bridge',C:'given',G:'given',E:'west',F:'left'};
let state='west',tab='E',id='HC',mode='compute',revealed=false,choice=null;
const board=box('stack');
function fmt(s){return s===null||s===undefined||s===''?'—':String(s);}
function ratio(n,d){return n+' / '+d;}
function pill(k,v){return box('metric',e('div','micro',k),e('strong','',v));}
function instruction(d,source){
 const parts=[e('h3','',d.domain+'　·　'+source),e('p','',d.question)];
 for (const [i,s] of d.sources.entries()){
   const p=e('div','');p.append(e('b','','S'+(i+1)+'　'));
   for (const frag of s.split(/(\[[+\-\d.]+\]|【不成立】|【待核实】)/g)){
     p.append(e(frag.startsWith('[')||frag==='【不成立】'?'mark':'span','',frag));
   }
   parts.push(p);
 }
 parts.push(e('p','detail','核对要点　'+d.focus));return box('paper stack teal',...parts);
}
function chooseTab(k){
 tab=k;id=defaults[k];state=defaultsState[k];mode=({E:'compute',F:'map'})[k]||'audit';reset();
}
function reset(){revealed=false;choice=null;render();}
function bodyA(x){
 const modelrows=x.reviews.map(r=>[r.model.toUpperCase(),...(r.vector?r.vector.split(''):Array(6).fill('—')),fmt(r.score),fmt(r.level),r.verdict==='provisional'?'暂定':'复审']);
 const explain=e('div','stack');
 for (const r of x.reviews){
   let text=(r.w||'本次未获可用回答')+'\n';
   for(const [slot,tag] of [['a','依据'],['b','推论'],['c','检验']]){
     text+='\n'+tag+' · 〔'+fmt(r[slot+'_id'])+'〕　'+(r[slot+'_text']||'未定位')+'\n';
   }
   text+='\n'+(r.reasons||'句号已定位，仍须检查语义。');
   if (x.guard.alert.includes(r.model))text+='\n补查发现推论可能只指向标题或选项，请复核。';
   explain.append(fold(r.model.toUpperCase()+'　'+models[r.model]+' · S'+fmt(r.source),text,true));
 }
 const why=x.guard.after?'两位主评审均暂定同档。':'建议人工复核。';
 return box('stack',instruction(x.case,x.source),rows(['配置',...dims,'原始分','原档','原流程'],modelrows),
  box('paper',e('h3','',(x.gate?'首两行通过':'首两行未通过')+'　·　'+why),e('p','detail','两个主评审为 Q 与 G。补查额外标记推论只引用标题或标签的情况。每维 0 至 4，档位另按联合条件判定。')),
  box('twin',fold('编号原稿',x.text,true),explain));
}
function bodyD(x){
 const yn=v=>v?'选中':'未选';
 const lines=x.matches.map(r=>[r.line,r.text,yn(r.q),yn(r.g),r.positive?'命中':'无关']);
 return box('stack',instruction(x.case,x.source),block('附加核对问题',x.title+'\n参考式　'+x.q.expr+' ≈ '+x.reference+' '+x.q.unit),
   lines.length?rows(['句号','原句','Q','G','内部编码'],lines):block('未检出数字候选','该项未调用评阅接口。不能据此判定整篇文章缺乏深度。','gold'),
   x.matches.length?block('编码说明',x.matches[0].basis+'　此项仅作候选句内部复核。','teal'):e('div'),
   fold('查看完整原稿',x.text));
}
const ruleB={
 bridge:'两稿只交换等长的一句。目标是能回答新增问题的推论。',
 whole:'两份原稿完全相同，只改变结尾补充分析中的等长推论。',
 mechanism:'删去机制句后，原本可读出的传导关系缺失。长度同时变化。',
 test:'删去检验句后，原本可核对的撤回条件缺失。长度同时变化。',
 error:'更换情景结果，其他文字不变。正确性正控只检查这项错误。',
 reverse:'比较精简版分析和扩写的复述。长稿没有补上关键推导。',
 jargon:'附加通用研究术语。设计预期为平局。',
 identical:'两篇相同，预期判平。',
 compress:'保留关键关系并改写压缩，按设计预期判平。改写可能仍有语义差异。',
 prior_p:'推导已知，本次最能补足判断的是复核方案。',
 prior_t:'复核方案已知，本次最能补足判断的是情境推导。'
};
// Exact finite decimal arithmetic for editable bounds. Never evaluate a string as code.
function scaled(v){
 const s=String(v).trim();if(!/^-?\d{1,12}(\.\d{1,8})?$/.test(s))throw Error();
 const p=s.replace('-','').split('.');
 return BigInt((s[0]==='-'?'-':'')+p[0]+(p[1]||'').padEnd(8,'0'));
}
const den=100000000n;
function unscale(n){
 const s=(n<0n?-n:n).toString().padStart(17,'0');
 return (n<0n?'-':'')+s.slice(0,-16)+('.'+s.slice(-16)).replace(/0+$/,'').replace(/\.$/,'');
}
function experiment(p){
 const d=p.detail;
 const test=v=>{const t=scaled(d.target)*den;return {'>':v>t,'>=':v>=t,'<':v<t,'<=':v<=t}[d.op];};
 const original=test(scaled(d.baseline)*den);
 const fields=d.values.map(v=>{let t=e('input');t.value=v;t.maxLength=20;t.inputMode='decimal';return t;});
 const output=box('stack');
 function compute(){
   try{
    const numbers=d.factors.map(([a,b],j)=>scaled(a)*den+scaled(b)*scaled(fields[j].value));
    const change=numbers.map(v=>test(v)!==original);
    const answer=change[0]===change[1]?2:change[0]?0:1;
    const tablerows=d.factors.map(([a,b],j)=>[names[j],a+' + ('+b+') × '+fields[j].value,unscale(numbers[j])+' '+d.unit,test(numbers[j])?'成立':'不成立',change[j]?'改变':'未变']);
    output.replaceChildren(rows(['路径','代入','调整后','事件','对比原判断'],tablerows),e('strong','', '按当前输入应选　'+names[answer]));
   }catch{output.replaceChildren(e('div','warn','请输入最多 12 位整数、8 位小数的十进制数。'));}
 }
 for(const v of fields)v.oninput=compute;
 compute();
 return box('stack panel',e('h3','','改变边界，重新计算'),e('p','detail',d.scope+'。试算只改下方结果，评审记录均对应上方题面。原事件'+(original?'成立':'不成立')+'。'),
    box('twin',label(d.x,fields[0]),label(d.y,fields[1])),output,
    box('choices',btn('互换输入',()=>{[fields[0].value,fields[1].value]=[fields[1].value,fields[0].value];compute();}),
    btn('复原题面',()=>{fields.forEach((x,i)=>x.value=d.values[i]);compute();})));
}
function reasoning(p){
 const t=p.detail;
 if(tab==='G'){
  const extra=t.counter?'　反例式 '+t.counter:'';
  return block(t.sample+'　·　参考判断为“'+t.answer+'”','在口径确定时，算式为 '+t.expr+' ≈ '+t.value+' '+t.unit+'。'+extra+'。缺表示仍有不同答案与材料相容。','teal');
 }
 if(tab==='E')return experiment(p);
 if(tab==='F'){
  const z=[0,1,2].map(j=>['解释 '+(j+1),t.dead===j+1?'已排除':'仍有可能',t.x[j]==='1'?'出现':'未出现',t.y[j]==='1'?'出现':'未出现']);
  return box('stack',rows(['解释','核查状态','第一项信号','第二项信号'],z),e('p','detail','只比较仍有可能的两行。若某一列对这两行给出不同的观察结果，该项检验就有区分力。'));
 }
 if(tab==='B'){
   const d=t.difference;
   const section=box("stack",block('构造依据',ruleB[state]+'\n两稿分别为 '+t.chars.join(' 与 ')+' 个字符。情景参考式为 '+t.expr+' ≈ '+t.shown+'。'));
   if(d.status==="local")section.append(box("twin",...d.passages.map((v,j)=>block(names[j]+"　·　差异部分",v.length?v.map(q=>"〔"+q.line+"〕"+q.text).join("\n"):"本处没有对应文字。","teal"))));
   section.append(e('p','detail',d.note));return section;
 }
 return block('构造依据',state==='given'?'补充材料允许按题设口径推导。参考式为 '+t.expr+' ≈ '+t.value+' '+t.unit+'。':'材料仍缺关键前提。谨慎意见指出了与已知事实相容的另一种情况。');
}
function judgments(p){
 if (tab==='G'){
    const records=p.observed.map(r=>[r.model.toUpperCase(),r.turn?'换序':'首轮',names[r.direct],r.fact.join('')||'无效',r.stances.join(' / ')||'无效',names[r.separated]]);
    return box('stack',e('h2','','直接选择与拆分判断'),rows(['评审','展示','直接选择','材料判定','两稿立场','合并结果'],records),
       e('div','detail','立场按稿件身份复原。是与否分别表示支持与反对底层命题，缺表示证据不足，疑表示评审未能判断。'),
       ...p.observed.map(r=>fold(r.model.toUpperCase()+'　'+(r.turn?'换序':'首轮')+'　拆分理由','资料判断　'+(r.why||'无有效回答')+'\n稿件立场　'+(r.reading||'无有效回答')+'\n请求代号　'+r.fact_key+'　'+r.stance_key)));
 }
 const modesHere=Object.keys(modes).filter(k=>p.observed.some(x=>x.arm===k));
 if(!modesHere.includes(mode))mode=modesHere[0];
 const panel=box('stack');
 const views=box('choices');
 function data(k){
   mode=k;
   views.replaceChildren(...modesHere.map(h=>btn(modes[h],()=>data(h),mode===h?'on':'')));
   const results=box('stack');
   const list=p.observed.filter(s=>s.arm===mode);
   const bymodel=[...new Set(list.map(q=>q.model))].sort();
   const tally=bymodel.map(m=>{
      const r=list.filter(s=>s.model===m).sort((x,y)=>x.turn-y.turn);
      const ok=r[0].vote===p.target&&r[1].vote===p.target;
      const why=ok?'两轮均正确':r[0].vote===r[1].vote?'同向未命中':'未稳定命中';
      return [m.toUpperCase()+' · '+models[m],names[r[0].vote],names[r[1].vote],why];
   });
   results.append(rows(['评审配置','首轮','换序轮','按身份还原'],tally));
   for(const r of list.sort((x,y)=>x.model.localeCompare(y.model)||x.turn-y.turn)){
     let body='呈现顺序　'+names[r.flip]+' 在前。模型原选项为 '+(r.position||'无可用选项')+'。\n'+(r.why||'没有可解析的理由。');
     if(r.quote)body+='\n\n引用句　'+r.quote;
     if(r.derived!==undefined&&r.derived!==null){
       if(tab==='E')body+='\n\n报数分别为 '+r.x+'、'+r.y+'。';
       if(tab==='F')body+='\n\n报告排除第 '+r.dead+' 项。两列预测分别为 '+r.x+'、'+r.y+'。';
       body+='由所报内容重算应选 '+names[r.derived]+'。';
     }
     body+='\n记录代号　'+r.key;
     results.append(fold(r.model.toUpperCase()+'  /  '+['首轮','换序','原序重测'][r.turn]+'　'+names[r.vote],body));
   }
   panel.replaceChildren(e('h2','','实际评阅记录'),views,results);
 }
 data(mode);return panel;
}
function compare(x){
 const p=x.states[state];
 const stateBar=box('choices',...Object.entries(links[tab]).map(([k,n])=>btn(n,()=>{state=k;reset();},state===k?'on':'')));
 const texts=p.texts.map((v,j)=>block(names[j],v));
 const result=box('stack');
 function reveal(a){
   choice=a;revealed=true;
   const title=(a===null?'设计答案':a===p.target?'与设计一致':'与设计不同')+'　·　'+names[p.target];
   result.replaceChildren(box('strip',e('div','micro','当前委托下的局部比较'),e('h2','',title)),reasoning(p),judgments(p));
 }
 const selectors=box('choices',...names.slice(0,3).map((txt,j)=>btn(txt,()=>reveal(j))),btn('查看依据与模型选择',()=>reveal(null),'action'));
 if(revealed)reveal(choice);
 return box('stack',stateBar,instruction(p.case,x.source),box('twin',...texts),selectors,result);
}
function render(){
 const data=studies[tab],x=data[id];
 const ids=Object.keys(data).sort();
 const opts=ids.map(k=>[k,k+'　'+data[k].domain+'　'+data[k].title.slice(0,26)+(data[k].title.length>26?'…':'')]);
 const menu=select('研究案例',opts,id,k=>{id=k;reset();});
 const index=ids.indexOf(id);
 function move(n){id=ids[(index+n+ids.length)%ids.length];reset();}
 const controls=box('toolbar',menu,btn('上一题',()=>move(-1)),btn('下一题',()=>move(1)),e('div','detail',ids.length+' 个条目'));
 board.replaceChildren(box('choices',...Object.entries(tabs).map(([k,v])=>btn(v,()=>chooseTab(k),k===tab?'on':''))),
    e('p','lead',descriptions[tab]),controls,tab==='A'?bodyA(x):tab==='D'?bodyD(x):compare(x));
}
root.append(head('哪条分析改变了判断？','切换材料或调整限额，检查同一段分析何时有用。案例演示不记分。'),
 metrics([['等长换句 · 双序命中',ratio(primary.audit,primary.n),'增量核验，含短评与整稿'],['门槛题 · 四轮命中',ratio(counts.E,40),'逐项核算，两种限额各两序'],['成因题 · 四轮命中',ratio(counts.F,40),'填写信号，两种前提各两序'],['原稿 · 推论同句',ratio(...counts.A),'两位评审均可解析的原稿']]),
 box('toolbar',e('div','detail','各项分母不同。前 3 项按设计目标统计，第 4 项表示引用位置相同。')),
 board,box('toolbar',e('p','detail','FinProf-Bench 8.0　·　'+DATA.slots.toLocaleString('zh-CN')+' 次计划请求，含重测和换序。构造判断与内部编码尚未经独立专家确认。结果仅供教学与研究。')));
render();
