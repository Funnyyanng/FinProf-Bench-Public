"""E. Does a review follow changes in decision-relevant facts?"""

from collections import Counter
from decimal import Decimal
from statistics import mean
from core8 import DUO, MODELS, need, uniq, scalar
from panel8 import packet, problems, STATES, ARMS_E, K_SET, bounds, parse_effect
from plan8 import merge, interval, fliptest
from stats8 import groups, div


def show(v):
    if v is None:
        return ""
    return format(Decimal(v.numerator) / Decimal(v.denominator), "f")


def read_panel(arc):
    rows = []
    for key, h, m, z in arc.records("panel"):
        i, t, arm = h["id"], h["kind"], h["arm"]
        d, ts, truth = packet(i, t)
        r = problems()[i]
        v, nums, inferred = parse_effect(
            z["answer"] if z else "", ts, h["flip"], arm, r
        )
        target = truth["target"]
        exact = bool(nums and list(nums) == truth["after"])
        correct = v["vote"] == target
        error = (
            "other_arm"
            if arm != "compute"
            else "invalid"
            if not v["valid"]
            else "no_values"
            if not nums
            else "exact_right"
            if exact and correct
            else "exact_wrong"
            if exact
            else "inexact_right"
            if correct
            else "inexact_wrong"
        )
        valid_nums = bool(nums and v["valid"])
        rows.append(
            dict(
                id=i,
                domain=d["domain"],
                state=t,
                arm=arm,
                key=key,
                model=m,
                turn=h["turn"],
                flip=h["flip"],
                target=target,
                prior=truth["prior"],
                x_bound=bounds(r, t)[0],
                y_bound=bounds(r, t)[1],
                op=r["op"],
                threshold=r["target"],
                ref_x=show(truth["after"][0]),
                ref_y=show(truth["after"][1]),
                at_threshold=scalar(r["target"]) in truth["after"],
                unit=r["unit"],
                saved=bool(z),
                **v,
                correct=correct,
                x=show(nums[0]) if nums else "",
                y=show(nums[1]) if nums else "",
                numeric=valid_nums,
                exact=exact and valid_nums,
                verified=exact and correct,
                derived=inferred if valid_nums else None,
                derived_hit=valid_nums and inferred == target,
                self_consistent=valid_nums and inferred == v["vote"],
                outcome=error,
            )
        )
    return rows


def collapse(rows):
    out = []
    for (i, m, a, t), s in groups(rows, "id", "model", "arm", "state").items():
        x, y = sorted(s, key=lambda k: k["turn"])
        need(x["target"] == y["target"] and x["flip"] != y["flip"], "状态换序")
        score = merge(x, y, x["target"])
        out.append(
            dict(
                id=i,
                domain=x["domain"],
                model=m,
                arm=a,
                state=t,
                target=x["target"],
                first=x["vote"],
                second=y["vote"],
                **score,
                **{
                    c: int(x[c] and y[c])
                    for c in (
                        "numeric",
                        "exact",
                        "verified",
                        "derived_hit",
                        "self_consistent",
                    )
                },
            )
        )
    return out


def crossing(rows):
    trials = []
    for (i, m, a), s in groups(rows, "id", "model", "arm").items():
        d = uniq([(x["state"], x) for x in s])
        x, y, z = [d[t] for t in STATES]
        need({x["target"], y["target"]} == {0, 1} and z["target"] == 2, "方向")
        trials.append(
            dict(
                id=i,
                domain=x["domain"],
                model=m,
                arm=a,
                direction=i[0],
                west=x["hit"],
                east=y["hit"],
                equal=z["hit"],
                **{
                    k + n: int(all(t[k] for t in seq))
                    for k in (
                        "hit",
                        "numeric",
                        "exact",
                        "verified",
                        "derived_hit",
                        "self_consistent",
                    )
                    for n, seq in (("4", (x, y)), ("6", (x, y, z)))
                },
                always_one=int(
                    x["stable"] and y["stable"] and x["first"] == y["first"]
                ),
            )
        )
    return trials


def estimates(xs):
    n = len(xs)
    s = {
        k: sum(x[k] for x in xs)
        for k in ("west", "east", "equal", "hit4", "hit6", "always_one")
    }
    s.update(n=n, rate=div(s["hit4"], n))
    if all(x["arm"] == "compute" for x in xs):
        for k in ("numeric", "exact", "verified", "derived_hit", "self_consistent"):
            for j in "46":
                s[k + j] = sum(x[k + j] for x in xs)
        s["rescued"] = sum(x["derived_hit4"] > x["hit4"] for x in xs)
        s["lost"] = sum(x["derived_hit4"] < x["hit4"] for x in xs)
    return s


def change(trials, alt="hit4", ref="hit4", base="audit", intervention="compute"):
    rows = []
    for (i, m), s in groups(trials, "id", "model").items():
        v = uniq([(x["arm"], x) for x in s])
        rows.append(
            dict(
                id=i,
                domain=s[0]["domain"],
                model=m,
                delta=v[intervention][alt] - v[base][ref],
            )
        )
    means = [
        mean(r["delta"] for r in z) for _, z in sorted(groups(rows, "domain").items())
    ]
    need(len(rows) == 40 and len(means) == 10, "每种流程应有40题次与10类")
    return dict(
        n=len(rows),
        delta=round(mean(means), 6),
        ci=interval(means),
        p=fliptest(means),
        better=sum(x["delta"] > 0 for x in rows),
        worse=sum(x["delta"] < 0 for x in rows),
        same=sum(x["delta"] == 0 for x in rows),
    )


def errors(rows):
    c = Counter(r["outcome"] for r in rows)
    return dict(
        n=len(rows),
        **{
            k: c[k]
            for k in (
                "invalid",
                "no_values",
                "exact_right",
                "exact_wrong",
                "inexact_right",
                "inexact_wrong",
            )
        },
        derived=sum(r["derived_hit"] for r in rows),
        faithful=sum(r["self_consistent"] for r in rows),
    )


def effects(arc):
    rows = read_panel(arc)
    pairs = collapse(rows)
    trials = crossing(pairs)
    pop = [r for r in trials if r["model"] in DUO]
    nums = [r for r in rows if r["model"] in DUO and r["arm"] == "compute"]
    need(
        (len(rows), len(pairs), len(trials), len(nums)) == (840, 420, 140, 240),
        "E 组计数",
    )
    out = {}
    for a, xs in groups(pop, "arm").items():
        out[a] = dict(
            all=estimates(xs),
            domain={d: estimates(g) for d, g in groups(xs, "domain").items()},
            direction={d: estimates(g) for d, g in groups(xs, "direction").items()},
            models={m: estimates(g) for m, g in groups(xs, "model").items()},
        )
    extra = {
        m: {
            a: estimates(
                [
                    r
                    for r in trials
                    if r["model"] == m and r["id"] in K_SET and r["arm"] == a
                ]
            )
            for a in ARMS_E[1:]
        }
        for m in MODELS
    }
    diag = dict(
        all=errors(nums),
        equal=errors([x for x in nums if x["state"] == "equal"]),
        boundary=errors([x for x in nums if x["at_threshold"]]),
        interior=errors([x for x in nums if not x["at_threshold"]]),
    )
    return (
        dict(
            summary=out,
            paired=change(pop),
            derived=change(pop, "derived_hit4", base="compute"),
            supplement=extra,
            errors=diag,
        ),
        dict(panel_votes=rows, panel_pairs=pairs, panel=trials),
    )
