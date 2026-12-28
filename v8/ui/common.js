const DATA=JSON.parse(document.getElementById('records').textContent);
const root=document.getElementById("root");
function e(tag,cls='',txt=''){
  let x=document.createElement(tag);
  if(cls)x.className=cls;
  if(txt!=='' && txt!==null && txt!==undefined)x.textContent=txt;
  return x;
}
function box(cls,...children){const x=e('div',cls); x.append(...children); return x;}
function btn(txt,fn,cls=''){
  const b=e('button',cls,txt); b.type='button'; b.addEventListener('click',fn); return b;
}
function select(title,opts,current,fn){
  const x=e('select'); x.ariaLabel=title; x.setAttribute("aria-label",title);
  for (const [val,txt] of opts) x.add(new Option(txt,val));
  x.value=current; x.addEventListener('change',()=>fn(x.value)); return x;
}
function head(title,desc){
  const brand=box('brand',e('span','sig','FP'),e('b','', 'FinProf-Bench'),e('span','edition','8.0'));
  return box('mast',box('top',brand,e('span','local','离线版　·　无外部请求')),e('h1','',title),e('p','lead',desc));
}
function fold(title,contents,open=false){
  const d=e('details'); d.open=open; d.append(e('summary','',title),typeof contents==='string'?e('div','text',contents):contents);return d;
}
function label(name,input){
  let l=e('label','field'); l.append(e('span','micro',name),input); return l;
}
function rows(headers,records){
  const t=e('table');const row=(parent,tag,values)=>{
    const tr=e('tr'); for (let val of values) tr.append(e(tag,'',val===null?'—':String(val))); parent.append(tr);
  };
  row(t.createTHead(),'th',headers);const b=t.createTBody();for(let r of records) row(b,'td',r);return box('tablebox',t);
}
function metrics(entries){
  return box("metrics",...entries.map(([tag,value,sub])=>box("metric",e('div','micro',tag),e('strong','',value),e('div','detail',sub))));
}
function block(title,text,kind=""){
  return box("paper "+kind,e("h3","",title),e("div","text",text));
}
