"""Offline reader. The rating guide and answers stay separate from the writer prompts."""

from html import escape
from core import TOPICS
from dataset import population, historical
import bench


def e(s):
    return escape(str(s), quote=True)


def example(i, pairs):
    x = bench.card(i)
    t, r, g, o = (x[k] for k in ("commission", "reference", "guide", "origin"))
    source = "构造情境 · 题目所给事实只在此情境下成立"
    if "issuer" in o:
        source = f"{e(o['issuer'])}　《{e(o['title'])}》 第 {e(o['page'])} 页　·　{e(o['date'])}（{e(o['scope'])}）"
    more = (
        f'<a href="评审对照.html#pair-{i}">打开这道题的两份原稿与双序意见 ↗</a>'
        if i in pairs
        else "本题未进入历史同题比较。"
    )
    material = "".join(
        f'<div class="line"><b>S{j}</b><span>{e(v)}</span></div>'
        for j, v in enumerate(t["sources"], 1)
    )
    tips = "".join(
        f'<div class="line"><b>{name}</b><span>{e(g[key])}</span></div>'
        for key, name in [("method", "方法"), ("rival", "辨析"), ("boundary", "边界")]
    )
    return f"""<article id="case-{i}" {"" if i == "XU2" else "hidden"}>
<small>{e(t["domain"])}　/　{i}</small>
<h2>{e(t["question"])}</h2>
{material}<p class="meta">{source}</p>
<details class="review"><summary>查看参考与评审指引</summary>
<h3>{e(r["metric"])}　{e(r["value"])}{e(r["unit"])}</h3>
<p>算式　<code>{e(r["expr"])}</code>　　判断　{e(r["option"])} · {e(r["supported_statement"])}</p>
<p>{e(t["focus"])}</p>{tips}
<p class="meta">这里列举一种可检验的分析路径。评阅时应接受有充分依据的其他解释。</p>
{more}</details>
<p class="cmd">查看任务卡　<code>python3 -B bench.py card {i}</code></p></article>"""


def scales():
    dims = {}
    for k, row in bench.definitions()[0].items():
        levels = "".join(f"<li>{e(row[str(a)])}</li>" for a in range(5))
        dims.setdefault(row["dimension"], []).append(
            f'<section data-item="{k}"><h3>{k}　{e(row["name"])}</h3><ol start="0">{levels}</ol></section>'
        )
    return "".join(
        f'<details><summary>{e(name)}</summary><div class="bands">{"".join(rows)}</div></details>'
        for name, rows in dims.items()
    )


def build():
    items = population()[0]
    pairs = historical()
    groups = []
    for topic in TOPICS.values():
        cards = [i for i, t in items.items() if t["domain"] == topic]
        choices = "".join(
            f'<option value="{i}" {"selected" if i == "XU2" else ""}>{i}　{e(items[i]["brief"])}</option>'
            for i in cards
        )
        groups.append(
            f'<optgroup label="{e(topic)} · {len(cards)} 题">{choices}</optgroup>'
        )
    return (
        header
        + "".join(groups)
        + """</select></div>
<button id="prev">上一题</button><button id="next">下一题</button></nav>
<noscript>启用浏览器内置脚本可切换委托。命令行可用 bench.py catalog 列出全部任务。</noscript>
"""
        + "".join(example(k, pairs) for k in items)
        + """<aside><small>共用量表　/　8 个维度 · 24 项</small>
<h2>什么证据足以支持这个档位？</h2>
<p>展开维度查看三项判据。每项由 0 至 4 档递进。尚未评阅的项目留空。单篇评审还要记录引句、材料号和具体理由。</p>"""
        + scales()
        + footer
    ).encode("utf-8")


header = """<!doctype html>
<html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>FinProf-Bench · 基准题本</title>
<style>
*{box-sizing:border-box}body{color:#192f3c;background:#f5f5f0;margin:0;font:16px/1.75 "PingFang SC","Microsoft YaHei",sans-serif}
header{background:#143342;color:white;border-bottom:4px solid #c78643}
header>div,main{max-width:1010px;padding:24px 30px;margin:auto}
h1,h2,h3,p{margin:0 0 12px}h1{font:600 32px/1.3 Georgia,serif}h1 span{font-size:20px;padding-left:1em}header p{color:#dbefe9;margin-bottom:0;font-size:15px}
nav{display:flex;gap:9px;align-items:flex-end;margin-bottom:22px;flex-wrap:wrap}
nav div {flex:1;min-width:min(270px,100%)}label{font-size:14px;color:#334f57;display:block}
select,button{cursor:pointer;padding:8px 13px;border:1px solid #a3b8b4;border-radius:6px;font:inherit;line-height:24px;color:#143342;background:white;height:45px}
select{width:100%;text-overflow:ellipsis}button:hover,button:focus{background:#e4efeb}
article,aside{padding:24px 32px;margin-bottom:22px;background:white;border-radius:8px;border:1px solid #d7dfda}
small,b,a,summary{color:#10665e;font-weight:650}small{letter-spacing:.08em}a{overflow-wrap:anywhere}
h2{font-size:20px;line-height:1.58;margin:7px 0 18px;font-weight:600}h3{font-size:17px}
.line{display:flex;gap:10px;padding:10px 0;border-top:1px solid #dce6e3}.line b{flex:0 0 43px}
.meta,.cmd,footer{color:#536873;margin:12px 0 0;font-size:14px}
details{border-top:1px solid #c6d9d4}summary{cursor:pointer;padding:11px 0}
.review{background:#eef6f3;padding:0 18px;border:0;border-radius:6px;margin:18px 0 14px}
.review[open]{padding-bottom:17px}.review .meta{margin-bottom:10px}
code{font:15px/1.5 ui-monospace,Menlo,monospace;overflow-wrap:anywhere;color:#85431d}
.bands{display:grid;grid-template-columns:repeat(3,1fr);gap:20px}
ol{padding-left:22px;font-size:15px}li{padding-bottom:6px}li::marker{color:#116b60;font-weight:bold}
@media(max-width:780px){.bands{grid-template-columns:1fr;gap:0}header>div,main,article,aside{padding:16px}nav div{flex-basis:100%}h2{font-size:18px}h1{font-size:25px}h1 span{font-size:17px}}
</style>
<header><div><h1>FinProf-Bench<span>基准题本</span></h1>
<p>10 类题材 · 50 项委托　　供评审者查阅。发给写作者的题面请用 bench.py prompts 单独导出。</p></div></header>
<main><nav><div><label for="pick">按题材选择委托</label><select id="pick">"""

footer = """</aside><footer>FinProf-Bench　·　完整操作见 code/README.md。全部内容随包提供，切换题目无需联网。</footer></main>
<script>
const menu=document.getElementById("pick"), articles=[...document.querySelectorAll("article")];
function render(id){
 if(!articles.some(a=>a.id==="case-"+id)) id="XU2";
 menu.value=id;
 for(const a of articles){
   a.hidden=a.id!=="case-"+id;
   a.querySelector("details").open=false;
 }
}
function change(){location.hash=menu.value;render(menu.value)}
menu.onchange=change;
for(const [btn,step] of [["prev",-1],["next",1]]){
 document.getElementById(btn).onclick=()=>{
 menu.selectedIndex=(menu.selectedIndex+step+menu.length)%menu.length;
 change()};
}
window.onhashchange=()=>render(location.hash.slice(1));
render(location.hash.slice(1));
</script></html>
"""
