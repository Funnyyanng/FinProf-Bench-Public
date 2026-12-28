"""Secondary, post hoc checks. Protocol in diagnostics.md. Do not edit the original grades."""

from collections import Counter
from fractions import Fraction
import random
from core8 import SEED, DUO, archive, assignment, need, uniq, evaluate
from stats8 import groups, avg, div, confusion
from plan8 import qt
from rubric8 import DIMS
from cards8 import cards
from claims8 import indicators, scan, magnitude

EDITS = {"no_mech": (0,), "l4": (4, 5), "foil": (1, 3), "polish": ()}
TOL = Fraction(1, 200)


def difference(a, b, which):
    delta = tuple(x - y for x, y in zip(map(int, a), map(int, b)))
    need(
        len(a) == len(b) == len(delta) == 6 and all(abs(d) <= 4 for d in delta), "量表"
    )
    if not which:
        return delta, None
    subtotal = sum(delta[j] for j in which)
    contrast = Fraction(subtotal, len(which)) - Fraction(
        sum(delta) - subtotal, 6 - len(which)
    )
    return delta, float(contrast)


def ci_unequal(rs):
    """Resample domain clusters together, weighting by the number of valid pairs retained."""
    rng = random.Random(SEED)
    pairs = []
    for _, r in sorted(groups(rs, "topic").items()):
        observed = [a["contrast"] for a in r if a["contrast"] is not None]
        pairs.append((sum(observed), len(observed)))
    k = len(pairs)
    values = []
    for _ in range(10000):
        p = 0.0
        n = 0
        for j in range(k):
            x, m = pairs[int(k * rng.random())]
            p += x
            n += m
        if n:
            values.append(p / n)
    values.sort()
    return (
        [round(qt(values, v), 6) for v in (0.025, 0.975)] if values else None,
        len(values),
    )


def estimate(rows, ci=False):
    valid = [r for r in rows if r["paired"]]
    n = len(rows)
    gaps = [r["contrast"] for r in valid if r["contrast"] is not None]
    out = dict(
        n=n,
        valid=len(valid),
        missing=n - len(valid),
        same=sum(not any(r[z] for z in DIMS) for r in valid),
        shift=[avg(r[z] for r in valid) for z in DIMS],
        up=sum(x > 0 for x in gaps),
        tie=sum(x == 0 for x in gaps),
        down=sum(x < 0 for x in gaps),
        mean=avg(gaps),
    )
    if gaps:
        limit = (n - len(gaps)) * 8
        out["bound"] = [div(sum(gaps) + j * limit, n) for j in (-1, 1)]
        if ci:
            out["ci"], out["nonempty"] = ci_unequal(rows)
    return out


def items(t):
    rows = []
    for (i, m), group in groups(t["individual"], "id", "model").items():
        vs = uniq([(v["variant"], v) for v in group])
        a = vs["l5"]
        for name, focus in EDITS.items():
            b = vs[name]
            ok = a["valid"] and b["valid"]
            delta, c = (
                difference(a["vector"], b["vector"], focus)
                if ok
                else ((None,) * 6, None)
            )
            rows.append(
                dict(
                    id=i,
                    model=m,
                    topic=a["topic"],
                    edit=name,
                    focus=[DIMS[j] for j in focus],
                    complete_key=a["key"],
                    other_key=b["key"],
                    paired=ok,
                    **dict(zip(DIMS, delta)),
                    contrast=c,
                )
            )
    need(len(rows) == 240, "分项对照数量")
    out = {}
    for mode, group in groups(rows, "edit").items():
        need(len(group) == 60 and len(groups(group, "topic")) == 10, "题材分层")
        out[mode] = dict(
            estimate(group, True),
            models={m: estimate([r for r in group if r["model"] == m]) for m in DUO},
        )
    return out, dict(dimension_edits=rows)


def overlap(sources, expr):
    """Only mark exact numeric collisions up to the fixed D tolerance. No semantic conclusion."""
    target = abs(evaluate(expr))
    return [
        j
        for j, src in enumerate(sources, 1)
        if any(abs(x - target) <= TOL for x in magnitude(src))
    ]


def locate(sources, texts, expr):
    need(len(texts) == 2, "双稿")
    repeated = overlap(sources, expr)
    index = [list(scan(t, dict(expr=expr))) for t in texts]
    nonempty = [j + 1 for j, r in enumerate(index) if r]
    chosen = nonempty[0] if not repeated and len(nonempty) == 1 else None
    return dict(
        also_in_source=repeated,
        candidate_lines=index,
        look_first=chosen,
        status=(
            "与已知数字重合，逐句对口径"
            if repeated
            else "仅一稿出现，先核语义"
            if chosen
            else "两稿均有同数值，核对关系"
            if nonempty
            else "均无候选，换单位或回读全文"
        ),
    )


def offline(data):
    """A user-facing, numeric-only offline pass. Neither a model score nor a semantic ranking."""
    from review8 import validate

    d = validate(data)
    texts = data["texts"]
    items = data.get("checks", [])
    need(items, "请提供至少一项可复算的 checks")
    out = []
    for r in items:
        res = (
            locate(d["sources"], texts, r["expr"])
            if len(texts) == 2
            else dict(
                also_in_source=overlap(d["sources"], r["expr"]),
                candidate_lines=[list(scan(texts[0], r))],
            )
        )
        res["evidence"] = [
            [dict(line=j, **z) for j, z in scan(t, r).items()] for t in texts
        ]
        out.append(
            dict(
                question=r["question"],
                unit=r["unit"],
                expr=r["expr"],
                exact=str(evaluate(r["expr"])),
                decimal=round(float(evaluate(r["expr"])), 6),
                **res,
            )
        )
    return dict(
        tasks=out,
        notice="按数值绝对值定位，正负号、单位和推导关系都需要复核。算式由使用者指定，未匹配不等于缺乏深度。",
    )


def card_stress():
    rows = []
    for i, c in cards().items():
        sources = c["case"]["sources"]
        ts = c["texts"]
        for kind, a, b in [
            ("bridge", "l5", "foil"),
            ("whole", "full", "shortfall"),
            ("wrong", "l5", "wrong"),
            ("noise", "l5", "foil"),
        ]:
            texts = [ts[a], ts[b]]
            if kind == "noise":
                texts[1] += "另有一份无关记录列出的参考值为" + c["shown"] + "。"
            z = locate(sources, texts, c["expr"])
            rev = locate(sources, texts[::-1], c["expr"])
            p = z["look_first"]
            need(
                rev["look_first"] == (3 - p if p else None)
                and z["candidate_lines"] == rev["candidate_lines"][::-1],
                "换序不等价",
            )
            rows.append(dict(id=i, kind=kind, cohort=c["group"], expr=c["expr"], **z))
    return rows


def collision(t):
    qs = indicators()
    base = archive()[0]
    flagged = {}
    for pid, q in qs.items():
        flagged[pid] = overlap(assignment(base[pid[:-1]])["sources"], q["expr"])
    rows = []
    for r in t["claims"]:
        ref = flagged[r["pid"]]
        rows.append(
            dict(
                key=r["key"],
                line=r["line"],
                id=r["id"],
                pid=r["pid"],
                also_in_source=ref,
                redirect=bool(ref),
                positive=r["positive"],
                both=r["both"],
                any=True,
                filtered=not ref,
                both_filtered=not ref and r["both"],
            )
        )
    sensitivity = {}
    glossary = [
        dict(
            pid=pid,
            id=pid[:-1],
            expr=qs[pid]["expr"],
            also_in_source=v,
            matches=sum(r["pid"] == pid for r in rows),
        )
        for pid, v in flagged.items()
    ]
    for name in ("all", "omit_XS2"):
        s = [r for r in rows if name == "all" or r["id"] != "XS2"]
        q = [r for r in glossary if name == "all" or r["id"] != "XS2"]
        sensitivity[name] = dict(
            n=len(s),
            probes=len(q),
            sent_for_review=sum(bool(r["also_in_source"]) for r in q),
            in_review=sum(r["redirect"] for r in s),
            positive_review=sum(r["redirect"] and r["positive"] for r in s),
            outcomes={
                k: confusion((r["positive"], r[k]) for r in s)
                for k in ("any", "both", "filtered", "both_filtered")
            },
        )
    cases = card_stress()
    for k, rs in groups(cases, "kind").items():
        freq = Counter(r["look_first"] for r in rs)
        sensitivity[k] = dict(
            n=len(rs), right=freq[1], wrong=freq[2], omitted=freq[None]
        )
    return sensitivity, dict(
        collisions=rows, overlap_probes=glossary, formula_hints=cases
    )


def pivotal(row, stage):
    """Use reported outcomes only to re-create the two binary decision indicators."""
    if stage == "E":
        from panel8 import DIRECTION
        from core8 import scalar

        compare = DIRECTION[row["op"]]
        limit = scalar(row["threshold"])
        expected = [compare(scalar(row["ref_" + k]), limit) for k in "xy"]
        actual = (
            [compare(scalar(row[k]), limit) for k in "xy"] if row["numeric"] else []
        )
        same = actual == expected
        filled = row["numeric"]
    else:
        need(stage == "F", "适用组别")

        def test(key, removed):
            remaining = [ch for n, ch in enumerate(row[key], 1) if n != removed]
            need(len(remaining) == 2, "成因映射")
            return remaining[0] != remaining[1]

        expected = [test("ref_" + k, row["ref_dead"]) for k in "xy"]
        actual = [test(k, row["dead"]) for k in "xy"] if row["filled"] else []
        same = actual == expected and row["dead_ok"]
        filled = row["filled"]
    need(not row["exact"] or same, "精确中间量必然保留两路状态")
    need(not same or row["derived_hit"], "保留两路状态应可推出正确选择")
    return dict(
        study=stage,
        id=row["id"],
        key=row["key"],
        state=row["state"],
        model=row["model"],
        turn=row["turn"],
        saved=row["saved"],
        valid=row["valid"],
        filled=filled,
        answer=row["vote"],
        truth=row["target"],
        correct=row["correct"],
        expected=expected,
        observed=actual,
        exact=row["exact"],
        verified=row["verified"],
        functional=same,
        consistent_and_correct=row["correct"] and row["derived_hit"],
        weaker_verified=same and row["correct"],
        recomputed=row["derived_hit"],
    )


def resolution(t):
    rows = []
    out = {}
    keys = [
        "saved",
        "valid",
        "filled",
        "correct",
        "exact",
        "verified",
        "functional",
        "consistent_and_correct",
        "weaker_verified",
        "recomputed",
    ]
    for tag, name, arm in (
        ("E", "panel_votes", "compute"),
        ("F", "mechanism_votes", "map"),
    ):
        rs = [pivotal(v, tag) for v in t[name] if v["model"] in DUO and v["arm"] == arm]
        need(
            len(rs) == 240 and Counter(x["truth"] for x in rs) == {0: 80, 1: 80, 2: 80},
            "决策均衡性",
        )

        def total(z):
            return dict(n=len(z), **{k: sum(r[k] for r in z) for k in keys})

        by_kind = {
            "non_tie": [x for x in rs if x["truth"] != 2],
            "tie": [x for x in rs if x["truth"] == 2],
        }
        out[tag] = dict(
            all=total(rs),
            by_type={k: total(v) for k, v in by_kind.items()},
            models={m: total([r for r in rs if r["model"] == m]) for m in DUO},
            weak4=sum(
                all(y["weaker_verified"] for y in vs)
                for vs in groups(by_kind["non_tie"], "id", "model").values()
            ),
        )
        rows.extend(rs)
    return out, dict(decision_checks=rows)


if __name__ == "__main__":
    import sys, argparse
    from core8 import read, pack

    a = argparse.ArgumentParser(
        description="离线核算指定目标量，标记同数值和唯一候选，不调用模型"
    )
    a.add_argument("input")
    sys.stdout.buffer.write(pack(offline(read(a.parse_args().input))))
