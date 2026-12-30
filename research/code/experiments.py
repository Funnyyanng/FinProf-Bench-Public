"""Compare three workflows on identical manuscripts and materials."""

import style
from core import need, DATA, table, segments, interval, unpack
from dataset import historical, flow, population, data
from evidence import (
    score,
    matched,
    diagnostics,
    evidence_summary,
    compare_quotes,
    groups,
    OLD,
    ASTRA,
)
from receipts import verify_receipts
from triage import comparable, triage


def check_table(key, rows, index):
    saved = table(DATA / (key + ".csv"))
    ref = {tuple(x[k] for k in index): x for x in saved}
    need(len(saved) == len(rows) == len(ref), key + "数量不符")
    for x in rows:
        k = tuple(str(x[a]) for a in index)
        need(
            k in ref
            and all(
                ("" if x[col] is None else str(x[col])) == value
                for col, value in ref[k].items()
            ),
            f"{key}不符 {k}",
        )


def surface():
    dataset = {
        i: dict(
            v,
            docs=[[c["text"] for c in segments(t).values()] for t in v["texts"]],
            sources=sorted(
                {"".join(z.split()) for z in v["case"]["sources"] if z.strip()}
            ),
        )
        for i, v in historical().items()
    }
    truth, by = style.inputs(dataset, "shape")
    rows = style.count(dataset, truth, by, "shape")
    ref = {x["id"]: x for x in table(DATA / "style_reference.csv")}
    need(len(rows) == len(ref), "样式记录数")
    for x in rows:
        old = ref[x["id"]]
        need(
            x["predicted"] == unpack(old["predicted"])
            and x["hits"] == int(old["hits"])
            and x["training"] == int(old["training"]),
            "样式识别偏离",
        )
    return rows


def joint(rows):
    ds = {k: sorted(g, key=lambda x: x["axis"]) for k, g in groups(rows, "id").items()}
    need(all(len(g) == 2 for g in ds.values()), "维度配对")
    both = [i for i, (a, b) in ds.items() if a["direction"] and b["direction"]]
    opposite = [i for i in both if ds[i][0]["decision"] != ds[i][1]["decision"]]
    return dict(
        directional=both,
        opposite=opposite,
        flagged=[i for i, (a, b) in ds.items() if b.get("win_error")],
        either=[i for i, (a, b) in ds.items() if a["review"] or b["review"]],
        both=[i for i, (a, b) in ds.items() if a["review"] and b["review"]],
        depth_strict=[
            i
            for i, (a, b) in ds.items()
            if a.get("same_source") and len(a.get("matched_fields", [])) == 3
        ],
    )


def run():
    totals = dict(sample=flow())
    t = dict(positions=[], judgments=[], topics=[])
    totals["attempts"], t["attempts"] = verify_receipts()
    t["drafts"] = population()[3]
    t["screen"] = [
        dict(
            r,
            ratio=str(r["ratio"]),
            included=r["id"] in historical()
            and historical()[r["id"]]["hashes"] == [r["left_sha"], r["right_sha"]],
        )
        for r in population()[2]
    ]
    sets = {}
    all_stats = totals["methods"] = {}
    for method in (*OLD, "first", "fixed", ASTRA):
        positions, pairs, links = score(
            data("archive.json" if method in OLD else "max.json"), method
        )
        t["positions"] += positions
        t["judgments"] += pairs
        sets[method] = pairs
        if method == ASTRA:
            t["quotes"] = list(links.values())
            totals["joint"] = joint(pairs)
        active = [z for z in positions if z["both_valid"]]
        valid = sum(len(p) == 2 for p in groups(active, "id").values())
        stats = dict(
            slots=len(active), pairs=valid, evidence=evidence_summary(links)[0]
        )
        for ax, part in groups(pairs, "axis").items():
            stats[ax] = diagnostics(part, ax)
            if method == ASTRA:
                for k in ["stable", "direction"]:
                    stats[ax][k + "_ci"] = interval(
                        part, lambda z: sum(a[k] for a in z) / len(z)
                    )
                for domain, x in groups(part, "domain").items():
                    t["topics"].append(
                        dict(domain=domain, axis=ax, **diagnostics(x, ax))
                    )
        all_stats[method] = stats
    check_table("slot_reference", t["positions"], ["method", "id", "order"])
    check_table("paired_reference", t["judgments"], ["method", "id", "axis"])
    totals["shared"], t["shared"] = comparable(t)
    totals["queue"], t["复核清单"] = triage(t)
    totals["comparison"] = {}
    t["differences"] = []
    for ax in ("depth", "quality"):
        d = matched(sets, ax)
        for m, v in d.items():
            t["differences"] += [dict(x, model=m, axis=ax) for x in v.pop("data")]
        totals["comparison"][ax] = d
    t["style"] = surface()
    totals["bias"], t["bias"] = style.probe(t, t["style"])
    totals["anchors"], t["anchors"] = compare_quotes(data("max.json"))
    return totals, t
