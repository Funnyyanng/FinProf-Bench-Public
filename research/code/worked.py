"""Two labelled worked examples, separated from historical judge receipts.

The ordinal assessments are supplied inputs. No language model is called here.
The calculations, quote offsets and display fields are reconstructed offline.
"""

from fractions import Fraction as F
from html import escape
from core import need, ROOT, DATA, sha, pack, table, sheet, segments
from dataset import historical
import bench

SIDES = {"XU2": "L", "PD1": "R"}
AUTHOR = "方法示例·AI辅助编制"
NOTICE = "给定档位仅供演示。未计入独立专家回收、历史评委结果或模型排名。"


def related():
    return table(DATA / "related.psv", "|")


def original(task):
    need(task in SIDES, "请选择 XU2 或 PD1")
    side = SIDES[task]
    text = (ROOT / "examples" / task / (side + ".txt")).read_bytes().decode("utf-8")
    need(text == historical()[task]["texts"]["LR".index(side)], "示例与原稿不一致")
    return text


def labels():
    data = table(ROOT / "examples/ratings.psv", "|")
    expected = {(t, k) for t in SIDES for k in bench.definitions()[0]}
    need(
        len(data) == len(expected) and {(v["case"], v["id"]) for v in data} == expected,
        "示例有重复或缺项",
    )
    return {t: {x["id"]: x for x in data if x["case"] == t} for t in SIDES}


def make_form(task, text, entries):
    form = bench.template(task, text)
    form["reviewer"] = AUTHOR
    # The example review found all five topics addressed in each draft.
    # This says nothing about their correctness, recorded in the other items.
    form["coverage"] = [True, True, True, True, True]
    doc = segments(text)
    need(set(form["items"]) == set(entries), "档位集合不符")
    for k, item in form["items"].items():
        row = entries[k]
        n = int(row["line"])
        need(
            row["case"] == task
            and row["id"] == k
            and n in doc
            and row["excerpt"].strip()
            and row["excerpt"] in doc[n]["text"],
            "摘录不匹配 " + task + "/" + k,
        )
        item.update(
            score=int(row["score"]),
            line=n,
            source=int(row["source"]),
            reason=row["reason"],
        )
    return form


def review(task):
    text = original(task)
    entries = labels()[task]
    form = make_form(task, text, entries)
    profile = bench.profile(task, text, form)
    spec = bench.definitions()[0]
    rows = []
    for name, d in profile["dimensions"].items():
        items = [k for k, s in spec.items() if s["dimension"] == name]
        vals = [profile["evidence"][k]["score"] for k in items]
        need(
            d["complete"] and len(vals) == 3 and d["mean"] == round(sum(vals) / 3, 2),
            "评分示例未完成",
        )
        rows.append(
            dict(
                task=task,
                dimension=name,
                items="/".join(items),
                values="/".join(map(str, vals)),
                mean=f"{d['mean']:.2f}",
            )
        )
    result = dict(
        task=task,
        side=SIDES[task],
        manuscript_sha=sha(text),
        notice=NOTICE,
        scope="example_only",
        profile=profile,
        dimensions=rows,
    )
    for k, x in profile["evidence"].items():
        x.update(name=spec[k]["name"], excerpt=entries[k]["excerpt"])
    return form, result


def margin(price, available=15):
    """One-day cash in ten thousands of yuan under the commission's full top-up rule."""
    p = F(price)
    cash = F(available)
    need(p >= 0 and cash >= 0, "不能为负数")
    call = max(F(0), F(4000) - p) * 80 * 10 / 10000
    return call, max(F(0), call - cash)


def at_exit(futures, spot):
    """Saving vs purchase at 4000. One held position, no fees. All values in 万元."""
    return (1000 * (4000 - F(spot)) + 800 * (F(futures) - 4000)) / 10000


def scenarios():
    c = bench.card("PD1")["commission"]["sources"]
    need(
        all(x in c[0] for x in ["1000吨", "80手", "每手10吨", "4000元"])
        and all(x in c[1] for x in ["3750元", "全额逐日结算", "15万元"])
        and "次日中午前" in c[2],
        "题面变更",
    )
    cases = []
    # Each row is a separate experiment. The later closing price is hypothetical.
    for desc, p, a, exit_price in [
        ("给定结算", 3750, 15, None),
        ("按时补资", 3750, 20, None),
        ("推迟到账", 3750, 15, None),
        ("价格临界", F(7625, 2), 15, None),
        ("持仓至平仓甲", 3650, 15, 3650),
        ("持仓至平仓乙", 3650, 15, 3900),
    ]:
        call, gap = margin(p, a)
        fmt = lambda v: format(float(v), ".2f") if v is not None else ""
        net = at_exit(exit_price, 3900) if exit_price is not None else None
        cases.append(
            dict(
                case=desc,
                settle=fmt(p),
                available=fmt(a),
                required=fmt(call),
                gap=fmt(gap),
                close=fmt(exit_price),
                spot=fmt(3900 if exit_price is not None else None),
                net=int(net) if net is not None else "",
                after_deadline=5 if desc == "推迟到账" else 0,
            )
        )
    return cases


def artifacts():
    files = {}
    entries = {}
    for t in SIDES:
        answer, r = review(t)
        files["form_" + t + ".json"] = pack(answer)
        entries[t] = r
    files["profiles.json"] = pack(entries)
    files["dimensions.csv"] = sheet(
        x for r in entries.values() for x in r["dimensions"]
    )
    files["case_PD1.csv"] = sheet(scenarios())
    files["评分示例.html"] = html(entries).encode("utf-8")
    return files


def html(entries):
    # Only static markup. The browser's built-in details/summary shows the underlying text.
    parts = [HEADER]
    for task, r in entries.items():
        name = "基金研究 · 左稿" if task == "XU2" else "衍生品 · 右稿"
        c = bench.card(task)["commission"]
        parts.append(
            f'<article id="{task}"><div class="row"><h2>{task}　{name}</h2><a href="基准题本.html#{task}">回到题本</a></div><p>{escape(c["question"])}</p>'
        )
        parts.append(
            '<div class="sources">'
            + "".join(
                f"<p><b>S{i}</b>　{escape(s)}</p>"
                for i, s in enumerate(c["sources"], 1)
            )
            + "</div>"
        )
        parts.append('<details class="full"><summary>展开整篇原稿与分句编号</summary>')
        for no, q in segments(original(task)).items():
            parts.append(f"<p><b>〔{no}〕</b>{escape(q['text'])}</p>")
        parts.append("</details><section>")
        for d in r["dimensions"]:
            k = d["items"].split("/")[0]
            parts.append(
                f'<a href="#{task}-{k}">{d["dimension"]} <b>{d["mean"]}</b></a>'
            )
        parts.append("</section>")
        for d in r["dimensions"]:
            k = d["items"].split("/")[0]
            parts.append(
                f'<h3 id="{task}-{k}">{d["dimension"]}　{d["mean"]} <a href="#{task}">回到本稿</a></h3>'
            )
            for item in d["items"].split("/"):
                z = r["profile"]["evidence"][item]
                q = escape(z["quote"]).replace(
                    escape(z["excerpt"]), "<mark>" + escape(z["excerpt"]) + "</mark>", 1
                )
                parts.append(f"""<details class="item"><summary><b>{item}　{escape(z["name"])}　{z["score"]} 档</b>　{escape(z["reason"])}</summary>
<p>本档描述　{escape(z["anchor"])}</p>
<p>原句〔{z["line"]}〕　{q}</p>
<p>材料 S{z["source"]}　{escape(z["material"])}</p></details>""")
        parts.append("</article>")
    return "".join(parts) + "</main></html>\n"


HEADER = """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>FinProf-Bench · 八维评分示例</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f3f5f2;color:#142f40;font:16px/1.78 "PingFang SC","Microsoft YaHei",sans-serif}
main,nav{max-width:1000px;padding:18px 30px;margin:auto}header{background:#113547;color:white}
nav{display:flex;flex-wrap:wrap;gap:22px;align-items:center}nav strong{margin-right:auto;font:600 23px Georgia,serif}nav a{color:white}
h1{font-size:29px;line-height:1.4;margin:14px 0}h2{font-size:22px;margin:0}
.row{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap}
article{padding:25px 32px;background:white;border:1px solid #d8e0dc;border-radius:8px;margin:18px 0}
h3{margin:24px 0 4px;font-size:18px;border-bottom:2px solid #13675b;padding-bottom:8px}
h3 a{float:right;font-size:14px;font-weight:400}section{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin:18px 0}
section a{display:flex;justify-content:space-between;align-items:center;gap:6px;padding:12px;background:#ecf5f1;text-decoration:none;border-radius:4px;color:#122f40}
a,b{color:#076359}section b{font-size:20px}a:hover,summary:hover{color:#9b481e}
.sources{border-left:3px solid #137267;padding:8px 15px;background:#f2f6f6;font-size:15px}
.sources p{margin:0}summary{padding:10px 0;cursor:pointer;color:#334e58}details{border-bottom:1px solid #dce3e1}
details p{padding:0 14px;color:#334e58;margin:7px 0 10px}details[open]{background:#f8faf9}
mark{background:#fde9bc;color:#5c3920}article,h3{scroll-margin-top:16px}
@media(max-width:740px){article,main,nav{padding:14px}section{grid-template-columns:repeat(2,minmax(0,1fr))}section a{padding:8px;font-size:14px}section b{font-size:16px}}
</style>
<header><nav><strong>FinProf-Bench</strong><a href="#XU2">基金 XU2</a><a href="#PD1">衍生品 PD1</a></nav></header>
<main><h1>从八维评分查到原句</h1>
<p>每维含三项，均值保留两位小数。点选维度，再展开任一项核查档位、原句与材料。两个案例均由生成式 AI 辅助编制，仅用于演示，未计入历史评审或专家回收。分项均值不能抵消关键错误。</p>"""
