"""Local side-by-side evidence reader. Build static, escaped markup without external assets."""

from html import escape
from core import ROOT as HERE
import dataset as review
from core import need
from rules import papers

DISPLAY = dict(
    astra="Astra · 扩展覆盖",
    fixed="Astra · 固定上限",
    first="Astra · 首次",
    ds="DeepSeek",
    km="Kimi",
)
AXIS = {"depth": "分析深度", "quality": "专业质量"}
POINTS = dict(gain="增量推理", rival="竞争解释", boundary="失效条件", error="重大错误")
LABELS = {
    "left": "左稿",
    "right": "右稿",
    "tie": "相当",
    "insufficient": "不足",
    "review": "转审",
    None: "未采纳",
}
REASONS = dict(
    stable_tie="稳定相当",
    stable_direction="稳定胜者",
    same_position="总选同一位置",
    tie_switch="相当与胜负切换",
    missing="缺少有效票",
    both_insufficient="两序均不足",
    one_insufficient="一序不足",
    invalid="无效",
)


def oriented(v, o):
    return {"left": "right", "right": "left"}.get(v, v) if o else v


def badge(raw, o, issue):
    s = LABELS[oriented(raw, o)]
    note = "" if issue == "ok" or raw is None else " · 未采纳"
    return "<b>" + s + note + "</b>"


def display_sheet(tables, examples):
    rows = tables["judgments"]
    lookup = {(r["id"], r["method"], r["axis"]): r for r in rows}
    orders = {
        (r["id"], r["order"]): r for r in tables["positions"] if r["method"] == "astra"
    }
    cites = {(r["id"], r["order"], r["side"]): r for r in tables["quotes"]}
    stages = {x["attempt"]: x["route"] for x in tables["attempts"]}
    route_text = {
        "initial": "首轮",
        "retry": "限流重试",
        "recovery": "传输补测",
        "capacity": "容量试验",
    }
    docs = review.historical()
    options = []
    content = []
    for i, v in sorted(docs.items()):
        name = i + "　" + v["domain"]
        a, b = [lookup[i, "astra", axis] for axis in AXIS]
        flags = []
        if a["direction"]:
            flags.append("wins")
        if b["direction"]:
            flags.append("quality")
        if a["dispute"] or b["dispute"]:
            flags.append("dispute")
        if a["direction"] and a["decision"] != b["decision"] and b["direction"]:
            flags.append("opposite")
        if a["direction"] and not a.get("has_both"):
            flags.append("mismatch")
        if b.get("win_error"):
            flags.append("flagged")
        routes = [stages.get(orders[i, o]["key"]) for o in (0, 1)]
        if any(t and t != "initial" for t in routes):
            flags.append("recovered")
        if a["tie"]:
            flags.append("ties")
        if a["review"] or b["review"]:
            flags.append("review")
        if i in examples:
            flags.append("case")
        if any(r["error"] for k, r in cites.items() if k[0] == i):
            flags.append("error")
        options.append(
            f'<option value="{i}" data-flags="{" ".join(flags)}">{name}　·　{LABELS[a["decision"]]} / {LABELS[b["decision"]]}</option>'
        )
        part = [
            f'<article id="{i}" hidden><header><small>{name}</small><h2>{escape(v["case"]["question"])}</h2><p>{escape(v["case"]["focus"])}</p></header>'
        ]
        part.append('<section class="sources"><h3>共同材料</h3>')
        for n, t in enumerate(v["case"]["sources"], 1):
            part.append(f'<p id="{i}-S{n}" tabindex="-1"><b>S{n}</b>　{escape(t)}</p>')
        part.append('</section><div class="verdicts">')
        for axis, title in AXIS.items():
            r = lookup[i, "astra", axis]
            color = "ok" if r["direction"] else "neutral" if r["tie"] else "warn"
            part.append(
                f'<div class="stat {color}"><small>{title}</small><strong>{LABELS[r["decision"]]}</strong><span>{REASONS[r["reason"]]}</span></div>'
            )
        part.append("</div>")
        if a["direction"]:
            shared = "、".join(POINTS[k] for k in a["matched_fields"]) or "无"
            source = "相同" if a["same_source"] else "不同"
            part.append(
                f'<p class="id">深度胜者两序引用同一句的项目为 {shared}。关键材料{source}。</p>'
            )
        if b.get("win_error"):
            part.append(
                '<p class="alert">专业胜者至少有一次被标记重大错误。请结合两篇原文判断错误是否改变结论。</p>'
            )
        part.append(
            '<details><summary>同题对照与换序后的方向</summary><div class="scroll"><table><thead><tr><th>批次</th><th>维度</th><th>正序</th><th>倒序还原</th><th>双序判定</th></tr></thead><tbody>'
        )
        for c in DISPLAY:
            for axis, title in AXIS.items():
                r = lookup[i, c, axis]
                part.append(
                    f"<tr><th>{DISPLAY[c]}</th><td>{title}</td><td>{LABELS[r['first']]}</td><td>{LABELS[oriented(r['second'], 1)]}</td><td>{LABELS[r['decision']]}</td></tr>"
                )
        part.append(
            "</tbody></table></div><p>两序列均为证据检查后的身份票。末列要求两次同判胜者或同为相当。资料不足归入转审。</p></details>"
        )
        if i in examples:
            part.append(
                "<aside><b>局部复算</b>　" + escape(examples[i]["caveat"]) + "</aside>"
            )
        part.append('<h3>评委原话和证据</h3><div class="grid">')
        for o, title in enumerate(
            ("正序　稿一为左，稿二为右", "倒序　稿一为右，稿二为左")
        ):
            r = orders[i, o]
            part.append(f'<div class="card"><h4>{title}</h4>')
            for ax, n in (("d", "depth"), ("q", "quality")):
                part.append(
                    "<p><small>"
                    + AXIS[n]
                    + "　"
                    + badge(r[ax + "_raw"], o, r[ax + "_issue"])
                    + "</small></p><p>"
                    + escape(str(r[n + "_reason"] or "未返回完整可读理由"))
                    + "</p>"
                )
            part.append(
                f'<p class="id">{route_text.get(routes[o], "缺票")}　·　位置编号 {r["key"][:14]}…</p></div>'
            )
        part.append(
            '</div><h3>按原稿身份对照引文</h3><p>分句号来自同一份未截断原稿。点击编号查看上下文。零号表示没有定位。两次一致也可能引错。</p><div class="grid">'
        )
        for side, body in zip(("left", "right"), papers(i, "natural", 0)):
            part.append(f'<div class="doc"><h4>{LABELS[side]}</h4>')
            for o in (0, 1):
                links = []
                key = (i, o, side)
                if key in cites:
                    row = cites[key]
                    for k, n in POINTS.items():
                        t = row[k]
                        if t:
                            need(row[k + "_text"] == body[t]["text"], "句号未还原")
                            links.append(
                                f'<button data-jump="{i}-{side}-{t}" title="{escape(row[k + "_text"])}">{n} {t}</button>'
                            )
                        else:
                            links.append("<span>" + n + " 0</span>")
                    if row["source"]:
                        links.append(
                            f'<button data-jump="{i}-S{row["source"]}">材料 S{row["source"]}</button>'
                        )
                    else:
                        links.append("<span>材料 0</span>")
                part.append(
                    '<p class="links"><b>'
                    + ("正序" if not o else "倒序")
                    + "</b>　"
                    + (" ".join(links) or "无合格记录")
                    + "</p>"
                )
            part.append('<div class="paper" tabindex="0">')
            for n, row in body.items():
                found = [
                    t
                    for t in POINTS
                    if any(cites.get((i, o, side), {}).get(t) == n for o in (0, 1))
                ]
                flag = "err" if "error" in found else "hit" if found else ""
                part.append(
                    f'<p tabindex="-1" class="{flag}" id="{i}-{side}-{n}"><small>〔{n}〕</small>{escape(row["text"])}</p>'
                )
            part.append("</div></div>")
        part.append("</div></article>")
        content.append("".join(part))
    html = (HERE / "reader.html").read_text(encoding="utf-8")
    return (
        html.replace("<!--options-->", "".join(options))
        .replace("<!--articles-->", "\n".join(content))
        .encode()
    )
