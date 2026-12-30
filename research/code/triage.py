"""Operational review queue. Flags never replace the original pair verdicts."""

from collections import Counter
from evidence import groups, OLD, ASTRA, AXES
from core import need
from reader import REASONS, LABELS, POINTS


def comparable(t):
    order_sets = {}
    for method, rows in groups(t["positions"], "method").items():
        order_sets[method] = {
            i for i, p in groups(rows, "id").items() if all(r["both_valid"] for r in p)
        }
    output = {}
    table = []
    for trial in ("first", "fixed", ASTRA):
        ids = sorted(set.intersection(*(order_sets[k] for k in (trial, *OLD))))
        result = dict(n=len(ids), ids=ids)
        for alias in (trial, *OLD):
            records = [
                v for v in t["judgments"] if v["method"] == alias and v["id"] in ids
            ]
            stats = {}
            for field in AXES.values():
                g = [r for r in records if r["axis"] == field]
                stats[field] = {
                    k: sum(r[k] for r in g)
                    for k in (
                        "stable",
                        "direction",
                        "tie",
                        "dispute",
                        "insufficient",
                        "review",
                    )
                }
                need(
                    len(g)
                    == len(ids)
                    == stats[field]["stable"] + stats[field]["review"],
                    "共同有效样本",
                )
                table.append(
                    dict(
                        sample=trial,
                        method=alias,
                        axis=field,
                        n=len(ids),
                        **stats[field],
                    )
                )
            result[alias] = stats
        output[trial] = result
    return output, table


def triage(t):
    pairs = groups([r for r in t["judgments"] if r["method"] == ASTRA], "id")
    evidence = {(q["id"], q["side"], q["order"]): q for q in t["quotes"]}
    slots = {r["attempt"]: r["route"] for r in t["attempts"]}
    views = {
        (r["id"], r["order"]): slots.get(r["key"], "missing")
        for r in t["positions"]
        if r["method"] == ASTRA
    }
    labels = {
        "initial": "首轮",
        "retry": "重试",
        "recovery": "传输补测",
        "capacity": "容量试验",
        "missing": "缺失",
    }
    queue = []
    for i in sorted(pairs):
        d, q = sorted(pairs[i], key=lambda x: x["axis"])
        tags = []
        if d["review"] or q["review"]:
            tags.append("双序未形成决定")
        if q.get("win_error"):
            tags.append("专业胜者有重大错误标记")
        if d["direction"] and not d.get("has_both"):
            tags.append("深度胜者的同项引文与材料未同时复现")
        if d["direction"] and q["direction"] and d["decision"] != q["decision"]:
            tags.append("两个维度胜者不同")
        line = []
        if q["direction"]:
            for n in (0, 1):
                mark = evidence[i, q["decision"], n]["error"]
                if mark:
                    line.append(f"{['正', '倒'][n]}序第{mark}句")
        queue.append(
            dict(
                题号=i,
                题材=d["domain"],
                核查提示=" / ".join(tags) or "常规抽查",
                分析深度=LABELS[d["decision"]],
                深度依据=REASONS[d["reason"]],
                专业质量=LABELS[q["decision"]],
                专业依据=REASONS[q["reason"]],
                专业胜者错误定位="、".join(line),
                深度胜者重合项目="、".join(
                    POINTS[k] for k in d.get("matched_fields", [])
                ),
                深度胜者同一材料=("是" if d.get("same_source") else "否")
                if d["direction"]
                else "不适用",
                正序=labels[views[i, 0]],
                倒序=labels[views[i, 1]],
                查阅位置=f"评审对照.html#pair-{i}",
            )
        )

    def rank(row):
        v = row["核查提示"]
        return next(
            (
                j
                for j, signal in enumerate(("双序", "重大", "未同时", "不同"))
                if signal in v
            ),
            4,
        )

    queue.sort(key=rank)
    return dict(
        count=len(queue), breakdown=dict(Counter(r["核查提示"] for r in queue))
    ), queue
