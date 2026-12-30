"""Independently link the editable paper to recalculated data and the actual interface."""

import csv, io, re
from core import ROOT, need, unpack
from rules import merge
from dataset import population
from audit import inspect
import bench, suite, worked, research


def check(s, files):
    text = (ROOT / "paper/研究报告.md").read_text(encoding="utf-8")
    blocks = re.findall(r"(?:^\|[^\n]+\|\n)+", text, re.M)
    pages = text.strip().split("\n---\n")
    need(len(blocks) == 21 and len(pages) == 22, "图表页数")
    need(
        all("86.8%" not in p and "Astra" not in p for p in pages[:16] + pages[17:18]),
        "具体评委结果仅列于实验二与附录",
    )

    def rows(idx):
        return [
            [v.strip() for v in a.strip("|").split("|")]
            for a in blocks[idx - 1].splitlines()[2:]
        ]

    def values(idx, matrix, start=1, stop=None):
        actual = [line[start:stop] for line in rows(idx)]
        expected = [[str(x) for x in line] for line in matrix]
        need(actual == expected, f"图表 {idx} 数据偏离 {expected}")

    def csvfile(name):
        return list(
            csv.DictReader(io.StringIO(files[name + ".csv"].decode("utf-8-sig")))
        )

    tasks, docs, *_ = population()
    rubric, guides = bench.definitions()
    need(
        [x[0] for x in rows(1)] == ["定义委托", "核验事实", "评阅报告", "比较同题稿"],
        "图1流程",
    )
    need(
        len(rows(2)) == 3
        and {x[0] for x in rows(2)} == {"评测基准", "被评研报", "评审者"},
        "对象定义",
    )
    comparison = worked.related()
    values(
        3,
        [
            [x[k] for k in ("work", "input", "unit", "depth", "trace")]
            for x in comparison
        ],
        0,
    )
    need(
        len(comparison) == 6
        and all(r["where"] and r["url"].startswith("https://") for r in comparison[:5]),
        "文献索引",
    )
    coverage = csvfile("task_coverage")
    values(4, [(x["topic"], x["commissions"]) for x in coverage], 0, 2)
    for a, b, i, *_ in rows(4):
        need(tasks[i]["domain"] == a and i in guides, "示例题材不符")
    need(len(set(guides)) == len(tasks) == 50 and len(rubric) == 24, "量表与委托")
    x = bench.card("XU2")
    need(
        x["reference"]["option"] == "A"
        and x["origin"]["page"] == "1"
        and x["origin"]["issuer"] == "天风证券",
        "机构卡",
    )
    for k, nums in [(1, ["52", "43"]), (2, ["4536", "2572"])]:
        need(
            all(
                z in rows(5)[k][1].replace(",", "")
                and z in x["commission"]["sources"][k - 1]
                for z in nums
            ),
            "材料摘录",
        )
    need("只数" in rows(5)[3][1] and "A 为新发占比高于存量" in rows(5)[4][1], "题意")
    dims = list(dict.fromkeys(x["dimension"] for x in rubric.values()))
    values(
        6,
        [
            (d, "、".join(x["name"] for x in rubric.values() if x["dimension"] == d))
            for d in dims
        ],
        0,
        2,
    )
    values(7, [(a,) for a in range(5)], 0, 1)
    need(all(rubric["D3"][k] for k in "01234"), "D3 行为锚")
    values(
        8,
        [
            (
                inspect(
                    "PC1",
                    (ROOT / "examples" / f"PC1{suffix}.txt").read_text(
                        encoding="utf-8"
                    ),
                )["status"],
            )
            for suffix in ("", "-conflict", "-unknown")
        ],
        0,
        1,
    )
    values(
        9,
        [
            (f"{r['num']}/{r['den']}", r["pct"], r["versus_stock"])
            for r in csvfile("case_XU2")[:5]
        ],
    )
    need(csvfile("case_XU2")[5]["pct"] in pages[6], "存量情境")
    full = unpack(files["profiles.json"])
    dims_by_case = {}
    rubric_order = list(rubric)
    need(set(full) == {"XU2", "PD1"}, "构造题号")
    for task, block in [("XU2", 20), ("PD1", 21)]:
        draft = worked.original(task)
        form = unpack(files[f"form_{task}.json"])
        record = bench.profile(task, draft, form)
        need(
            record["reviewer"] == worked.AUTHOR
            and full[task]["scope"] == "example_only"
            and record["n_scored"] == 24,
            "示例属性与完整度",
        )
        d = record["dimensions"]
        ev = record["evidence"]
        need(set(ev) == set(rubric_order) and len(rows(block)) == 24, "逐项附录")
        for k, row in zip(rubric_order, rows(block)):
            key, level, link, snippet, why = row
            item = ev[k]
            need(
                key == k + " " + rubric[k]["name"]
                and level == str(item["score"])
                and link == f"{item['line']} / S{item['source']}"
                and snippet
                and snippet in item["quote"]
                and why == item["reason"],
                "原句、依据或档位不符 " + task + "/" + k,
            )
            out = full[task]["profile"]["evidence"][k]
            need(
                all(out[f] == v for f, v in item.items()) and out["excerpt"] == snippet,
                "示例评分页数据",
            )
        dims_by_case[task] = []
        for dim in dims:
            keys = [k for k in rubric if rubric[k]["dimension"] == dim]
            levels = [ev[k]["score"] for k in keys]
            mean = sum(levels) / 3
            need(len(levels) == 3 and round(mean, 2) == d[dim]["mean"], "单篇均值")
            dims_by_case[task].append(
                [dim, "/".join(keys), "/".join(map(str, levels)), format(mean, ".2f")]
            )
    values(10, [x + y[2:] for x, y in zip(dims_by_case["XU2"], dims_by_case["PD1"])], 0)
    sample_cash = csvfile("case_PD1")
    values(
        11,
        [
            [r[k] for k in ("case", "settle", "available", "required", "gap")]
            for r in sample_cash[:4]
        ],
        0,
    )
    need(
        [r["net"] for r in sample_cash[4:]] == ["-18", "2"]
        and all(
            key in pages[10]
            for key in [
                "净损失 18 万元",
                "净节约 2 万元",
                "3,812.50",
                "D3 给 3 档",
                "J3 给 4 档",
            ]
        ),
        "平仓情境或评分",
    )
    need(
        all(
            v in pages[9]
            for v in (
                "均值为 2.33",
                "均值为 2.00",
                "M3 给 0 档",
                "I2 给 4 档",
                "D3 给 2 档",
            )
        ),
        "基金示例解读",
    )
    need(
        [int(x) for x in re.findall(r"^_表 (\d+)　", text, re.M)] == list(range(1, 16)),
        "表号",
    )
    need(
        [int(x) for x in re.findall(r"^_图 (\d+)　", text, re.M)] == list(range(1, 7)),
        "图号",
    )
    sample = s["sample"]
    totals = [sample[k] for k in ("all_pairs", "eligible", "within_length", "pairs")]
    values(12, [(v, 0 if j == 0 else totals[j - 1] - v) for j, v in enumerate(totals)])
    names = {"稿一": "left", "稿二": "right", "相当": "tie"}
    for a, b, _, label in rows(13)[:-1]:
        x = merge(names[a], names[b])[0]
        need(
            x
            == {"稳定选择左稿": "left", "稳定选择右稿": "right", "保留平局": "tie"}.get(
                label, "review"
            ),
            "双序表",
        )
    demo = bench.demo()
    need(all(x["decision"] == "right" for x in demo["result"].values()), "XU2 原票")
    for q in csvfile("quotes"):
        if q["id"] == "XU2":
            expected = (
                ["8", "19", "25", "24", "3"]
                if q["side"] == "left"
                else ["23", "19", "26", "0", "2"]
            )
            need(
                [q[k] for k in ("gain", "rival", "boundary", "error", "source")]
                == expected,
                "XU2 引句",
            )
    z = suite.measure({"XU2": docs["XU2"]["ge"]["answer"]})
    need(
        len(rows(14)) == 4
        and z["overview"]["full"] == 0.02
        and z["overview"]["conditional"] == 1
        and z["macro"] == 0.025,
        "覆盖指标",
    )
    m = sum(int(r["passed"]) / int(r["received"]) for r in coverage) / len(coverage)
    need(
        f"{m:.2%}" in pages[13]
        and f"{sample['head'] / sample['total']:.2%}" in pages[13],
        "宏观与逐稿汇总",
    )
    es = s["controlled"]["errors"]
    values(
        16,
        [
            [cnt]
            + [
                f"{v['raw_' + k]} → {v['guarded_' + k]}"
                for k in ("kept", "escape", "defer_bad")
            ]
            for stage, cnt in [("error", 100), ("units", 40)]
            for v in [es[stage][u] for u in ("ds", "km")]
        ],
    )
    hold = s["history"]["v81"]["conditions"]
    values(
        17,
        [
            (
                f"{r['direction']}/80",
                f"{r['tie']}/40",
                f"{r['direction'] + r['tie']}/120",
            )
            for r in [
                hold[k] for k in ("first", "length", "lexical", "mention", "rule")
            ]
        ],
    )
    values(
        15, [(s["history"]["v7"][k],) for k in ("ref", "alt", "switch", "T", "invalid")]
    )
    n = sample["pairs"]
    methods = s["methods"]
    values(
        19,
        [
            [f"{v['slots']}/{2 * n}", f"{v['pairs']}/{n}"]
            + [v[a][k] for a in ("depth", "quality") for k in ("direction", "tie")]
            for v in [methods[u] for u in ("ds", "km", "first", "fixed", "astra")]
        ],
    )
    for a in ("depth", "quality"):
        for k in ("estimate", "lo", "hi"):
            need(f"{methods['astra'][a]['stable_ci'][k]:.1%}" in pages[18], "附录区间")
    for expected in (
        f"{s['history']['v8']['kappa']:.3f}",
        "独立金融专家正式回收为 0 份",
        s["source"],
    ):
        need(expected in text, "关键文字 " + expected)
    chapters = [
        (2, 3, "研究背景与问题提出"),
        (4, 8, "评测原理与基准构建"),
        (9, 11, "评测案例与跨题材适配"),
        (12, 17, "实验设计与结果分析"),
        (18, 18, "研究总结与未来展望"),
    ]
    for j, (first, last, label) in enumerate(chapters, 1):
        title = f"{j:02d}　{label}"
        span = f"{first:02d}–{last:02d}" if first < last else str(first)
        need(f"[{title}](#ch{j})" in pages[0] and span in pages[0], "目录链接")
        need(
            f'<a id="ch{j}"></a>' in pages[first - 1]
            and f"## {title}" in pages[first - 1],
            "章节缺失",
        )
        for k in range(first, last + 1):
            need(
                f"### {j}.{k - first + 1}　" in pages[k - 1]
                and f"<!-- {title} |" in pages[k - 1],
                "章节与页序不一致",
            )
    for k in ("RQ1", "RQ2", "RQ3"):
        need(k in pages[2] and k in pages[17], "研究问题缺少回应 " + k)
    drafts = csvfile("drafts")
    right = [r for r in drafts if r["option"] == "right"]
    errors = sum(r["number"] == "wrong" for r in right)
    missing = sum(r["number"] == "missing" for r in right)
    need(
        len(right) == s["sample"]["head"] + errors + missing
        and all(
            x in pages[1]
            for x in (
                f"{len(right)} 篇",
                f"{errors} 篇",
                f"{missing} 篇",
                f"{len(right) / len(drafts):.1%}",
                f"{s['sample']['head'] / len(drafts):.1%}",
            )
        ),
        "方向和数值的交叉口径",
    )
    for excerpt in ("创始团队最终持股比例=48.00%", "480/1100=43.64%"):
        need(excerpt in docs["ZV1"]["ds"]["answer"] and excerpt in pages[1], "ZV1 原句")
    need(
        sum(r["id"] == "XU2" and r["fields"] == "True" for r in drafts) == 3,
        "基金题通过数",
    )
    need(
        "至少14只因份额重复计数或归类偏差需剔除（占比降至29÷52≈55.77%以下）"
        in worked.original("XU2"),
        "第 25 句原文",
    )
    detail, totals = research.error_study(
        csvfile("errors"), unpack((ROOT / "data/edit_cards.json").read_bytes())
    )
    for r in totals:
        ref = es[r["stage"]][r["flow"]]
        for mode in ("raw", "guarded"):
            for stat in ("kept", "escape", "review"):
                field = "defer_bad" if stat == "review" else stat
                need(r[mode + "_" + stat] == ref[mode + "_" + field], "回放统计不符")
    change = {
        (r["flow"], r["kind"]): r["raw_escape"] - r["guarded_escape"]
        for r in detail
        if r["stage"] == "error"
    }
    need(
        change
        == {
            (code, kind): {"ds": {"单位": 5, "数值": 1}, "km": {"单位": 9}}[code].get(
                kind, 0
            )
            for code in ("ds", "km")
            for kind in ("单位", "数值", "数字比较", "具名比较")
        }
        and "5 个单位错误和 1 个数值错误" in pages[14]
        and "9 次均来自单位错误" in pages[14],
        "引文核查的作用范围",
    )
    pairs = research.paired_study(
        csvfile("positions"),
        [r["id"] for r in csvfile("screen") if r["included"] == "True"],
    )
    values(18, research.matrix(pairs), 0)
    both = len(s["joint"]["directional"])
    diff = len(s["joint"]["opposite"])
    need(
        all(
            x in pages[16]
            for x in (
                f"{both} 对",
                f"{both - diff} 对",
                f"{diff} 对",
                f"{diff / both:.1%}",
                f"{methods['astra']['depth']['stable_ci']['estimate']:.1%}",
                f"{len(s['joint']['depth_strict'])} 篇",
                "不能用来估计评审准确率",
            )
        ),
        "双序分母与统计量",
    )
    need(
        sorted(p["id"] for p in pairs if p["group"] == "胜者不同")
        == sorted(s["joint"]["opposite"]),
        "跨维度分歧名单不符",
    )
    return len(blocks)
