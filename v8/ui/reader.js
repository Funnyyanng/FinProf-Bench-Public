const {dims,guide,weights,lookup,levels,example}=DATA;
const newCase={domain:"",question:"",focus:"",sources:[],texts:[""]};
const roleName={a:"依据或中间量",b:"新增推论",c:"反证或后续核查"};
const intro=head("研报里哪一句值得保留？","贴入委托、已知资料和一份研报，先标原句，再逐项判断。分数来自你的选择。内容只留在此页，刷新前请导出。");
const workspace=box("stack"),help=e("p","detail");
const statusText=e("p","warn"); statusText.setAttribute("role","status");
let state=null,dirty=false;
function download(name,data){
  const link=e("a"); const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)+"\n"],{type:"application/json"}));
  link.download=name;link.href=url;document.body.append(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function editorValue(title,value,cap,placeholder,lines=0){
  const k=e(lines?"textarea":"input"); k.value=value;k.maxLength=cap;k.placeholder=placeholder;k.spellcheck=false;
  if(lines)k.rows=lines;
  k.addEventListener("input",()=>{dirty=true;}); return [label(title,k),k];
}
function clean(value,cap){
  return typeof value==="string"&&value.trim().length>0&&[...value].length<=cap&&!value.includes("\0");
}
function inspectCase(c){
  if(!c||typeof c!=="object"||!["domain","focus","question"].every(k=>clean(c[k],5000)))return "请填题材、研究问题和核查重点。";
  if(!Array.isArray(c.sources)||c.sources.length<1||c.sources.length>50||!c.sources.every(x=>clean(x,20000)))return "已知材料至少一行，最多 50 行。每行不超过两万字符。";
  if(!Array.isArray(c.texts)||c.texts.length!==1||!clean(c.texts[0],100000))return "请放入一份非空稿件，最多十万字符。";
  return "";
}
function segments(t){
  const out=[];
  for(const line of t.split("\n")){
    const original=line.trim();
    for(const m of line.matchAll(/[^\n\r。；！？;!?]+[。；！？;!?]*|[。；！？;!?]+/gu)){
      const text=m[0].trim();if(text)out.push({text,line:original});
    }
  }
  return out;
}
function isTitle(s){
  if(!s||s.text!==s.line)return false;
  const line=s.text, raw=line.replace(/^#{1,6}\s*/,"").replace(/^[*_ \t]+|[*_ \t]+$/g,"");
  if(["正文","分析","摘要","报告正文","结论","风险提示","判断=A","判断=B"].includes(raw)||/^[-—=_*]{3,}$/.test(line))return true;
  const marker=raw.match(/^(?:[一二三四五六七八九十]+[、.．]|[（(][一二三四五六七八九十\d]+[)）]|\d+[.、．])\s*/u);
  if(!marker&&!line.startsWith("#")&&!(line.startsWith("**")&&line.endsWith("**")))return false;
  const label=marker?raw.slice(marker[0].length):raw;
  return /^[\u3400-\u9fff和与及/、·\s]{1,24}$/u.test(label)&&!/上升|下降|增加|减少|低于|高于|应当|导致|意味着|不能|不等于|可能|变化为|超过|不支持|不成立/.test(label);
}
function edit(c){
  workspace.replaceChildren();statusText.textContent="";
  const [d,dom]=editorValue("题材",c.domain,5000,"如行业研究"),
    [f,focus]=editorValue("核查重点",c.focus,5000,"要区分的口径、单位或情境"),
    [q,ask]=editorValue("研究问题",c.question,5000,"哪些信息会改变读者的判断？",3),
    [s,src]=editorValue("已知资料　·　每行一条",c.sources.join("\n"),1000000,"注明来源、时间和口径",6),
    [t,body]=editorValue("待评正文",c.texts[0],100000,"可直接粘贴待评文字",14);
  const left=box("panel stack",e("h2","","01　确定判断依据"),box("twin",d,f),q,s);
  const right=box("panel stack",e("h2","","02　选择一篇稿件"),t,
    e("p","detail","已知事实应放在左栏。材料与假设分开写，避免将作者的新增判断误算成已知信息。"));
  const readDraft=()=>({domain:dom.value.trim(),question:ask.value.trim(),focus:focus.value.trim(),sources:src.value.split(/\r?\n/).map(x=>x.trim()).filter(Boolean),texts:[body.value]});
  const begin=()=>{
    const draft=readDraft(), err=inspectCase(draft); if(err){statusText.textContent=err;return;}
    const same=state&&JSON.stringify(state.c)===JSON.stringify(draft);
    if(!same){
      if(state&&!confirm("重新编号会清除本页旧评分与标注。继续吗？"))return;
      state={c:draft,x:{s:0,a:0,b:0,c:0,r:{},f:null,w:""}};
    }
    dirty=true;showRubric();window.scrollTo(0,0);
  };
  workspace.append(box("twin",left,right),box("paging",e("p","detail","不上传内容。浏览器本身的翻译或输入扩展请自行管理。"),btn("标注原句并评阅 →",begin,"action")),statusText);
}
function load(c){
  if(dirty&&!confirm("将清除当前未导出的内容。继续吗？"))return;
  state=null;dirty=false;edit(c);
}
function exampleCase(j){
  return {domain:example.domain,focus:example.focus,question:example.question,sources:example.sources,texts:[example.texts[j]]};
}
function showRubric(){
  const {c,x}=state,sent=segments(c.texts[0]);
  let pg=0;
  workspace.replaceChildren();statusText.textContent="";
  let left=box("panel stack",e("div","micro",c.domain+"　/　"+sent.length+" 句"),e("h2","",c.question),e("p","detail",c.focus));
  const marked=box("stack"),view=box("stack"),stats=box("stack"),summary=box("stack"),srcList=box("stack");
  const set=(name,val)=>{ x[name]=(x[name]===val?0:val); dirty=true;drawLines();refresh(); };
  function drawLines(){
    srcList.replaceChildren(); view.replaceChildren();
    c.sources.forEach((s,j)=>{
      const action=btn("S"+(j+1)+"　"+s,()=>set("s",j+1),x.s===j+1?"on":"");
      action.style.textAlign="left";action.style.overflowWrap="anywhere";action.setAttribute("aria-pressed",x.s===j+1);srcList.append(action);
    });
    sent.slice(pg*10,pg*10+10).forEach(({text},j)=>{
      const n=pg*10+j+1,bar=box("choices");
      for(let [k,name] of Object.entries(roleName)){
        const b=btn(name,()=>set(k,n),x[k]===n?"on":""); b.setAttribute("aria-label",n+" 句设为"+name);b.setAttribute("aria-pressed",x[k]===n);bar.append(b);
      }
      view.append(box("stack",e("div","text","〔"+n+"〕"+text),bar));
    });
    if(sent.length>10){
      let pages=Math.ceil(sent.length/10);
      const prev=btn("上十句",()=>{pg--;drawLines();view.scrollIntoView();}),next=btn("下十句",()=>{pg++;drawLines();view.scrollIntoView();});
      prev.disabled=!pg;next.disabled=pg+1>=pages;
      view.append(box("paging",prev,e("span","micro",(pg+1)+" / "+pages),next));
    }
  }
  const rating=box("panel stack",e("h2","","逐项评阅"),e("p","detail","每一项选文中有依据的最高等级。请先填写自己的判断。"));
  for(let k of dims){
    const opts=[["","请选择"],...guide[k].map((text,j)=>[String(j),j+"　"+text])];
    rating.append(label(k+"　·　"+weights[dims.indexOf(k)]+"%",select(k,opts,x.r[k]==null?"":String(x.r[k]),v=>{
      if(v==="")delete x.r[k];else x.r[k]=Number(v);dirty=true;refresh();
    })));
  }
  const [reason,note]=editorValue("依据与限制　·　4 至 240 字",x.w,240,"为什么该句能改变判断？什么条件会推翻它？",4);
  note.addEventListener("input",()=>{x.w=note.value;refresh();});
  const f=select("核心错误",[["","请独立核查后选择"],["0","没有发现"],["1","发现关键错误"],["2","无法判断"]],x.f==null?"":String(x.f),v=>{x.f=v===""?null:Number(v);dirty=true;refresh();});
  rating.append(label("是否存在足以影响判断的错误",f),reason);
  const exportWork=btn("导出手工评阅 JSON",()=>{download("FinProf-手工评阅.json",{case:c,origin:"manual",version:"8.0",reading:x});dirty=false;},"action");
  function refresh(){
    marked.replaceChildren(e("h3","","你标出的依据"),e("p","detail",x.s?"来源 S"+x.s+"　"+c.sources[x.s-1]:"未选资料来源"));
    for(let [k,title] of Object.entries(roleName))marked.append(e("div","text",title+"　"+(x[k]?("〔"+x[k]+"〕"+sent[x[k]-1].text):"尚未定位")));
    const count=dims.filter(k=>Number.isInteger(x.r[k])).length;
    const score=count===6?dims.reduce((sum,k,j)=>sum+x.r[k]*weights[j]/4,0):null;
    const raw=count<6?0:Number(lookup[dims.reduce((u,k)=>u*5+x.r[k],0)]);
    const why=[];
    if(!x.s)why.push("未定位材料来源");
    if(x.f!==0)why.push(x.f==null?"未核对核心错误":x.f===1?"核心判断有问题":"不能确认判断正误");
    if(!clean(x.w,240)||[...x.w.trim()].length<4)why.push("需写出具体理由");
    for(let k of (raw>=4?"abc":raw>=2?"ab":"a"))if(!x[k])why.push("缺少"+roleName[k]);
    if(raw>=4&&new Set([x.a,x.b,x.c].filter(Boolean)).size===1)why.push("高档仅凭同一句，复核压缩稿");
    if(raw>=2&&isTitle(sent[x.b-1]))why.push("推论疑似只指向标题");
    const tier=raw?(why.length?"待复核":raw+" 档"):"—";
    stats.replaceChildren(metrics([["评分进度",count+" / 6","六维手工判断"],["描述分",score==null?"—":String(score),"满分 100"],["暂定档",tier,raw&&!why.length?levels[raw-1]:"按分项及引文判定"]]));
    summary.replaceChildren(block(count<6?"还需填写 "+(6-count)+" 个维度":why.length?"待复核　·　描述分 "+score:"暂定 "+tier+"　·　"+levels[raw-1]+"　·　描述分 "+score,why.join("　·　")||"原句齐全不能证明关系成立。请再次核对原文、口径与反例。本次为手工试评，未计入基准结果。",why.length?"gold":"teal"));
    exportWork.disabled=!(count===6&&x.f!==null&&[...x.w.trim()].length>=4);
  }
  left.append(e("h3","","点击一条资料作为主要来源"),srcList,e("h3","","标出最重要的句子"),e("p","detail","每类可标一句。再次点击可取消。缺少某类信息时可以留空。"),view);
  drawLines();refresh();
  workspace.append(box("paging",btn("← 编辑材料",()=>edit(c)),btn("导出新稿输入 JSON",()=>download("FinProf-待评输入.json",c))),
     stats,box("grid",left,box("stack",rating,box("panel",marked),summary,exportWork,e("p","detail","填齐六项、判断是否有误并写出理由后可导出。离线复核命令见代码说明。文件含正文，请妥善保管。"))));
}
root.append(intro,box("toolbar",btn("载入示例一",()=>load(exampleCase(0))),btn("载入示例二",()=>load(exampleCase(1))),btn("使用自己的研报",()=>load(newCase))),workspace);
load(exampleCase(0));
