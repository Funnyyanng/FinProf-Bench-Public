"""Identity-aware scoring from two stored position records."""

from collections import Counter, defaultdict
from core import need, interval
import dataset as review
from rules import parse, score_full, papers, merge, CHOICES
from dataset import jobs, mainjobs
from receipts import receipt, as_record

AXES = dict(d="depth", q="quality")
POSITIONS = CHOICES[:2]
FIELDS = ("gain", "rival", "boundary", "error", "source")


def counts(rows, key):
    return dict(Counter(str(r[key]) for r in rows))


def groups(rows, key):
    out = defaultdict(list)
    for r in rows:
        out[r[key]].append(r)
    return dict(out)


ASTRA = "astra"
OLD = ("ds", "km")


def collection(data, method):
    """Legacy arms only read their own archived answers, linked by identical inputs."""
    if method in OLD:
        return [
            (j, data.get(j["key"]), j["key"])
            for j in jobs()
            if j["kind"] == "natural" and j["code"] == method
        ]
    need(method in ("first", "fixed", ASTRA), "未注册读法")
    out = []
    for j in mainjobs():
        r = receipt(data, j["key"], method != "first", method == ASTRA)
        out.append((j["source"], as_record(r), r["id"] if r else j["key"]))
    return out


def score(data, method):
    items = review.historical()
    order_rows = []
    cites = {}
    join = {}
    for j, r, key in collection(data, method):
        i, o = j["id"], j["order"]
        obj = parse(r)
        meta = dict(
            method=method,
            id=i,
            domain=items[i]["domain"],
            cluster=items[i]["cluster"],
            order=o,
            key=key,
        )
        s = {a: score_full(j, obj, a) for a in AXES}
        order_rows.append(
            dict(
                **meta,
                complete=bool(
                    r and r.get("status") == "ok" and r.get("finish") == "stop"
                ),
                parsed=bool(obj),
                both_valid=all(x["accepted"] is not None for x in s.values()),
                **{a + "_" + k: v for a, row in s.items() for k, v in row.items()},
                depth_reason=obj.get("rd"),
                quality_reason=obj.get("rq"),
            )
        )
        join[i, o] = s
        if not any(x["accepted"] for x in s.values()):
            continue
        for m, (v, doc) in enumerate(zip(("a", "b"), papers(i, "natural", o))):
            side = POSITIONS[m ^ o]
            z = dict(**meta, side=side, **dict(zip(FIELDS, obj[v])))
            for k in FIELDS:
                t = z[k]
                z[k + "_text"] = (
                    (
                        items[i]["case"]["sources"][t - 1]
                        if k == "source"
                        else doc[t]["text"]
                    )
                    if t
                    else None
                )
            cites[i, side, o] = z
    need(len(join) == len(order_rows) == 76, "双序位置数")
    pairs = []
    for i, t in sorted(items.items()):
        for a, axis in AXES.items():
            meta = dict(
                method=method, id=i, axis=axis, domain=t["domain"], cluster=t["cluster"]
            )
            for col, prefix in (("raw", "raw_"), ("accepted", "")):
                x, y = [join[i, o][a][col] for o in (0, 1)]
                d, reason = merge(x, y)
                meta.update(
                    {
                        prefix + k: v
                        for k, v in dict(
                            first=x, second=y, decision=d, reason=reason
                        ).items()
                    }
                )
            direction = d in POSITIONS
            row = dict(
                **meta,
                stable=d in CHOICES,
                direction=direction,
                tie=d == "tie",
                review=d not in CHOICES,
                dispute=reason in ("same_position", "tie_switch"),
                missing=reason in ("missing", "invalid"),
                insufficient=reason in ("one_insufficient", "both_insufficient"),
                screen_ok=x is not None and y is not None,
            )
            if direction:
                u, v = [cites[i, d, o] for o in (0, 1)]
                indices = FIELDS[: 3 if a == "d" else 4]
                common = [k for k in indices if u[k] and u[k] == v[k]]
                row.update(
                    same_role=bool(common),
                    matched_fields=common,
                    same_source=u["source"] == v["source"] != 0,
                    win_error=bool(u["error"] or v["error"]),
                    has_both=bool(common) and u["source"] == v["source"] != 0,
                )
            need(
                sum(
                    int(row[k])
                    for k in ("direction", "tie", "dispute", "insufficient", "missing")
                )
                == 1,
                "非互斥分类",
            )
            pairs.append(row)
    return order_rows, pairs, cites


def diagnostics(trace, axis):
    rows = [x for x in trace if x["axis"] == axis]

    def tot(k):
        return sum(bool(r.get(k)) for r in rows)

    result = {
        k: tot(k)
        for k in (
            "direction",
            "tie",
            "review",
            "dispute",
            "insufficient",
            "missing",
            "stable",
            "screen_ok",
            "same_role",
            "same_source",
            "win_error",
            "has_both",
        )
    }
    result.update(
        n=len(rows),
        reason=counts(rows, "reason"),
        raw_reason=counts(rows, "raw_reason"),
    )
    return result


def evidence_summary(cited):
    items = review.historical()
    cases = []
    for i in sorted(items):
        for side in POSITIONS:
            u, v = [cited.get((i, side, k)) for k in (0, 1)]
            if u is None or v is None:
                continue
            cases.append(
                dict(
                    id=i,
                    side=side,
                    domain=items[i]["domain"],
                    cluster=items[i]["cluster"],
                    **{
                        tag: dict(
                            a=u[tag],
                            b=v[tag],
                            present=bool(u[tag] and v[tag]),
                            equal=u[tag] == v[tag] != 0,
                        )
                        for tag in FIELDS
                    },
                )
            )
    stats = {
        tag: dict(
            papers=len(cases),
            both=sum(x[tag]["present"] for x in cases),
            same=sum(x[tag]["equal"] for x in cases),
            one=sum(bool(x[tag]["a"]) != bool(x[tag]["b"]) for x in cases),
        )
        for tag in FIELDS
    }
    return stats, cases


def matched(sets, axis, ref=ASTRA):
    by = {
        c: {x["id"]: x for x in rows if x["axis"] == axis} for c, rows in sets.items()
    }
    result = {}
    for c in OLD:
        rows = []
        for i, u in by[ref].items():
            v = by[c][i]
            rows.append(
                dict(
                    id=i,
                    cluster=u["cluster"],
                    domain=u["domain"],
                    old=v["decision"],
                    new=u["decision"],
                    both=u["stable"] and v["stable"],
                    same=u["stable"] and u["decision"] == v["decision"],
                    **{
                        k: int(u[k]) - int(v[k]) for k in ("stable", "direction", "tie")
                    },
                )
            )

        def contrast(k):
            stat = lambda z: sum(x[k] for x in z) / len(z)
            return dict(
                interval=interval(rows, stat),
                more=sum(x[k] > 0 for x in rows),
                fewer=sum(x[k] < 0 for x in rows),
                omit={
                    t: stat([r for r in rows if r["domain"] != t])
                    for t in sorted({z["domain"] for z in rows})
                },
            )

        result[c] = dict(
            both=sum(x["both"] for x in rows),
            same=sum(x["same"] for x in rows),
            stable=contrast("stable"),
            direction=contrast("direction"),
            tie=contrast("tie"),
            data=rows,
        )
    return result


def compare_quotes(data):
    targets = review.data("prior_targets.json")
    old = review.data("archive.json")
    detail = []
    for c in (*OLD, "first", "fixed", ASTRA):
        scores, votes, links = score(old if c in OLD else data, c)
        for i, side, task, nums in targets:
            doc = papers(i, "natural", 0)[int(side == "right")]
            outcomes = [x for x in votes if x["id"] == i]

            def decide(axis):
                return next(x["decision"] for x in outcomes if x["axis"] == axis)

            one = dict(
                method=c,
                id=i,
                side=side,
                task=task,
                target=nums,
                quotes=[doc[n]["text"] for n in nums],
                depth=decide("depth"),
                quality=decide("quality"),
            )
            matched = []
            for o in (0, 1):
                z = links.get((i, side, o))
                if task == "error":
                    one["rationale" + str(o)] = next(
                        r["quality_reason"]
                        for r in scores
                        if r["id"] == i and r["order"] == o
                    )
                one["line" + str(o)] = z[task] if z else None
                matched.append(
                    dict(
                        valid=bool(z),
                        hit=bool(z and z[task] in nums),
                        near=bool(
                            z and z[task] and any(abs(z[task] - n) <= 1 for n in nums)
                        ),
                        any_role=bool(z and any(z[k] in nums for k in FIELDS[:4])),
                    )
                )
            for tag in ("valid", "hit", "near", "any_role"):
                one[tag + "_either"] = any(r[tag] for r in matched)
                one[tag + "_both"] = all(r[tag] for r in matched)
            detail.append(one)
    result = {}
    for c, rs in groups(detail, "method").items():
        result[c] = {}
        for tag, a in groups(rs, "task").items():
            result[c][tag] = dict(
                n=len(a),
                **{
                    k: sum(x[k] for x in a)
                    for k in a[0]
                    if k.endswith(("_either", "_both"))
                },
            )
    return result, detail
