const {docs,slot,guide,fields,dims}=DATA;
const fresh=()=>docs.map(r=>Object.fromEntries(fields.map((k,n)=>[k,[r.ticket,r.stamp,r.kind][n]||""])));
let entries=fresh(),pos=0,dirty=false;
const main=box("stack"), statusBox=e('p','detail'),counter=e("span","micro");
statusBox.setAttribute("role","status");
const names=['','核心 · 单篇','核心 · 对照','扩展 · 情境','扩展 · 核句'];
const kind=r=>r['任务'];
const touched=r=>fields.slice(3).some(k=>r[k].trim());
const digits=(n,lo=1)=>Array.from({length:n-lo+1},(_,j)=>String(j+lo));
function error(row,index){
  if(!touched(row))return '';
  const d=docs[index],tp=kind(row),pick=row['结论'],ln=row['句号'];
  if(!digits(3).includes(row['把握']))return '请给出把握程度';
  const why=row['理由'].trim();
  if(Array.from(why).length<6 || Array.from(why).length>240)return '请写 6 至 240 字的具体理由';
  if(/^[\s\uFEFF]*[=+@\-＝＋－＠]/.test(why))return '请以正文开头填写理由';
  if(tp==='单篇'){
    if(!digits(5).includes(row['档位']) || dims.some(k=>!digits(4,0).includes(row[k])))return '请补全档位及六维评分';
  } else if(tp==='比较'){
    if(!['甲','乙','平','疑'].includes(pick))return '请选择哪份稿件更有贡献';
    if(['平','疑'].includes(pick))return ln==='0'?'':'平或疑的句号栏请填 0';
  } else {
    if(!['有','无'].includes(pick))return '请选择有无命中';
    if(pick==='无')return ln==='0'?'':'无命中的句号栏请填 0';
    const ns=ln.split(/[,，]/).map(s=>s.trim());
    const available=d.body.split('候选句编号为 ').pop().split('\n')[0].split(', ');
    return ns.some(x=>!available.includes(x))||new Set(ns).size!==ns.length?'请核对候选句编号，逗号分隔且不重复':'';
  }
  const body=tp==='比较'?d.body.split('\n\n乙稿\n')[pick==='甲'?0:1]:d.body;
  return /^[1-9]\d*$/.test(ln)&&body.includes('〔'+ln+'〕')?'':'请填所选稿件中的一个有效句号编号';
}
function show(msg,bad=false){statusBox.textContent=msg;statusBox.className=bad?'warn':'detail';}
function save(name,data,mime){
  const link=e('a'); link.href=URL.createObjectURL(new Blob([data],{type:mime})); link.download=slot+'-'+name;
  document.body.append(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(link.href),4000);
}
function csv(){
  const bad=entries.findIndex((r,i)=>error(r,i));
  if(bad>=0){move(bad);show('第 '+(pos+1)+' 题 · '+error(entries[pos],pos),true);return;}
  if(!entries.some(touched)){show('没有作答。可先保存草稿。',true);return;}
  const quote=x=>'"'+String(x).replaceAll('"','""')+'"';
  const rows=[fields,...entries.map(r=>fields.map(k=>r[k].trim()))];
  save('答题.csv','\uFEFF'+rows.map(r=>r.map(quote).join(',')).join('\r\n')+'\r\n','text/csv;charset=utf-8');
  dirty=false;show('已生成返回表。请确认下载成功并自行保管。');
}
function draft(){
  save('草稿.json',JSON.stringify({slot,pos,entries}),'application/json');
  dirty=false;show('已生成本地草稿。确认文件保存后再退出。');
}
const upload=e('input');
upload.type='file';upload.hidden=true;upload.accept='.json';upload.addEventListener('change',async()=>{
 try{
   const f=upload.files[0]; if(!f)return;
   if(f.size>2000000)throw Error();
   const v=JSON.parse(await f.text()),empty=fresh();
   if(v.slot!==slot||!Number.isInteger(v.pos)||!docs[v.pos]||!Array.isArray(v.entries)||v.entries.length!==docs.length)throw Error();
   v.entries.forEach((r,i)=>{
     if(!r||Object.keys(r).length!==fields.length||fields.some((k,n)=>typeof r[k]!=='string'||r[k].length>1000||(n<3 && r[k]!==empty[i][k])))throw Error();
     const relevant=kind(r)==='单篇'?['结论']:['档位',...dims];
     if(relevant.some(k=>r[k]!==''))throw Error();
   });
   if(dirty){show('请先保存当前草稿，再打开已有草稿。',true);return;}
   entries=v.entries;move(v.pos);show('已从本地草稿恢复。');
 }catch{show('草稿格式、评阅编号或材料版本不匹配。',true);}
 finally{upload.value='';}
});
window.addEventListener('beforeunload',ev=>{if(dirty){ev.preventDefault();ev.returnValue='';}});
function refresh(){
 const ok=entries.map((r,i)=>touched(r)&&!error(r,i));
 counter.textContent='核心 '+ok.slice(0,20).filter(Boolean).length+'/20　扩展 '+ok.slice(20).filter(Boolean).length+'/97';
 const m=error(entries[pos],pos);
 show(m|| (touched(entries[pos])?'本题完整。关闭前请保存。':'未作答，可跳过。'),Boolean(m));
}
function move(i){
 pos=Math.min(docs.length-1,Math.max(0,i));render();window.scrollTo(0,0);
}
function render(){
 const d=docs[pos],r=entries[pos];
 const menu=select('选择题目',docs.map((x,j)=>[j,(touched(entries[j])?error(entries[j],j)?'△ ':'✓ ':'')+(j+1)+'　'+names[x.section]]),pos,j=>move(+j));
 const prev=btn('上一题',()=>move(pos-1)),next=btn('下一题',()=>move(pos+1),'action');
 prev.disabled=pos===0;next.disabled=pos===docs.length-1;
 const write=(k,v)=>{dirty=true;r[k]=v;refresh();};
 const edit=(name,txt,options)=>{
   const obj=select(txt,[['','请选择'],...options.map(x=>[x,x])],r[name],v=>write(name,v));return label(txt,obj);
 };
 const form=box('stack panel',e('h2','',d.kind+'评阅'),e('div','micro',d.ticket));
 if(d.kind==='单篇'){
   form.append(edit('档位','整体档位',digits(5)),e('div','detail','1 复述　2 加工　3 解释　4 增量　5 可证伪'),
    box('quad',...dims.map(n=>edit(n,n,digits(4,0)))));
 }else form.append(edit('结论',d.kind==='核句'?'明确出现所问推论':'哪篇贡献更大',d.kind==='核句'?['有','无']:['甲','乙','平','疑']));
 const ln=e('input');ln.value=r['句号'];ln.placeholder=d.kind==='核句'?'可填多个编号':'原句编号';ln.maxLength=120;
 ln.oninput=()=>write('句号',ln.value.trim());
 const why=e('textarea');why.value=r['理由'];why.placeholder='请给出支持选择的具体依据';why.maxLength=240;why.oninput=()=>write('理由',why.value);
 form.append(box("twin",label('句号编号',ln),edit('把握','把握　1 低 · 3 高',digits(3))),
   e('div','detail',d.kind==='单篇'?'选出最支持判断的一句。':d.kind==='核句'?'多个编号用逗号分隔，无命中填 0。':'选择平或疑时，句号编号填 0。'),
   label('理由　6 至 240 字',why),statusBox,box('paging',prev,btn('清空本题',()=>{entries[pos]=fresh()[pos];dirty=true;render();}),next));
 const views=d.kind==='比较'?d.body.split('\n\n乙稿\n').map((t,i)=>block(i?'乙稿':'甲稿',i?t:t.slice(3))):[block(d.kind==='单篇'?'匿名稿件':'原文与上下句',d.body)];
 main.replaceChildren(box('toolbar spread',menu,counter),box('grid',box('stack',block('研究委托与材料',d.case,'teal'),...views),form));
 refresh();
}
root.append(head('独立评阅　'+slot,'先做 20 道核心题。可跳过未做的题，页面只在当前窗口保留输入。'),
 fold('评阅说明与六维量表',guide.replaceAll('**','').replaceAll('#','').trim()),
 box('toolbar',btn('打开本地草稿',()=>upload.click()),btn('保存草稿',draft),btn('导出答题 CSV',csv,'action'),upload),main);
render();
