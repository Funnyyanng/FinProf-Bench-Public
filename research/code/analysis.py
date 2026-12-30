"""Extra robustness checks for the research report. No change to the registered votes."""

from collections import Counter
from fractions import Fraction as F
from core import interval, need, TOPICS
from evidence import groups
from dataset import historical, population


def paired(t):
    data = historical()
    queue = {r["题号"]: r["核查提示"] for r in t["复核清单"]}
    sub = groups([x for x in t["judgments"] if x["method"] == "astra"], "id")
    rows = []
    for i, ab in sub.items():
        d, q = sorted(ab, key=lambda r: r["axis"])
        direction = d["direction"] and q["direction"]
        stable = d["stable"] and q["stable"]
        strict = d.get("same_source", False) and len(d.get("matched_fields", [])) == 3
        rows.append(
            dict(
                id=i,
                cluster=d["cluster"],
                domain=d["domain"],
                source="constructed" if d["cluster"].startswith("拟题/") else "adapted",
                pairing="-".join(data[i]["authors"]),
                depth=d["decision"],
                quality=q["decision"],
                stable=stable,
                directional=direction,
                opposed=direction and d["decision"] != q["decision"],
                same=direction and d["decision"] == q["decision"],
                d_trace=bool(d.get("has_both")),
                d_strict=strict,
                flag=queue[i],
                prioritized=queue[i] != "常规抽查",
            )
        )
    result = {
        k: interval(rows, lambda g: sum(r[k] for r in g) / len(g))
        for k in (
            "stable",
            "directional",
            "opposed",
            "same",
            "d_trace",
            "d_strict",
            "prioritized",
        )
    }
    for col in ("pairing", "source"):
        result[col] = {
            label: dict(
                n=len(part),
                **{
                    k: sum(r[k] for r in part)
                    for k in ("stable", "directional", "opposed", "same", "d_strict")
                },
            )
            for label, part in groups(rows, col).items()
        }
    result["mixed"] = dict(
        Counter(
            str(x["depth"] == "tie") + "|" + str(x["quality"] == "tie")
            for x in rows
            if x["stable"]
        )
    )
    loo = []
    for axis in ("depth", "quality"):
        orig = [
            x for x in t["judgments"] if x["method"] == "astra" and x["axis"] == axis
        ]
        for topic in TOPICS.values():
            g = [x for x in orig if x["domain"] != topic]
            loo.append(
                dict(
                    axis=axis,
                    exclude=topic,
                    n=len(g),
                    stable=sum(r["stable"] for r in g),
                    win=sum(r["direction"] for r in g),
                    rate=sum(r["stable"] for r in g) / len(g),
                )
            )
    return result, dict(intersection=rows, leaveout=loo)


def motivating_case():
    sources = population()[0]["YV1"]
    text = sources["s1"] + sources["s2"] + sources["s3"]
    need(all(str(v) in text.replace(",", "") for v in (1475, 1254, 1270)), "题面基数")
    return dict(
        qoq=round(float(100 * F(221, 1254)), 2),
        yoy=round(float(100 * F(205, 1270)), 2),
        flat_drop=round(float(100 * F(221, 1475)), 2),
        stress=round(float(100 * (F(1475, 1254) * F(4, 5) - 1)), 2),
    )
