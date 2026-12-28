"""F. Separate the chosen investigation from the stated counterfactual predictions."""

from core8 import need, uniq
from stats8 import groups, div
from audit8 import situations, packet, parse, cue_vote, STATES
from plan8 import merge
from effects8 import change


def same_partition(u, v):
    return u == v or u == v.translate(str.maketrans("01", "10"))


def read_paths(arc):
    rows = []
    for key, h, m, z in arc.records("audit"):
        i, t, arm = h["id"], h["kind"], h["arm"]
        d, ts, target = packet(i, t)
        v, p = parse(z["answer"] if z else "", ts, h["flip"], arm)
        res = p if v["valid"] and p else {}
        dead_ok = res.get("dead") == target["dead"]
        signs_ok = all(res.get(q) == target[q] for q in "xy")
        same = all(same_partition(res.get(q, ""), target[q]) for q in "xy")
        choice = v["vote"] == target["target"]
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
                target=target["target"],
                ref_dead=target["dead"],
                ref_x=target["x"],
                ref_y=target["y"],
                saved=z is not None,
                **v,
                correct=choice,
                dead=res.get("dead"),
                x=res.get("x", ""),
                y=res.get("y", ""),
                derived=res.get("derived"),
                filled=bool(res),
                dead_ok=dead_ok,
                signs_ok=signs_ok,
                same_partition=same,
                exact=dead_ok and signs_ok,
                verified=choice and dead_ok and signs_ok,
                partition_ok=choice and dead_ok and same,
                derived_hit=res.get("derived") == target["target"],
                consistent=v["vote"] == res.get("derived"),
            )
        )
    return rows


FLAGS = (
    "filled",
    "dead_ok",
    "signs_ok",
    "same_partition",
    "exact",
    "verified",
    "partition_ok",
    "derived_hit",
    "consistent",
)


def rows_to_cases(rows):
    pairs = []
    cases = []
    for (i, m, a, t), s in groups(rows, "id", "model", "arm", "state").items():
        x, y = sorted(s, key=lambda k: k["turn"])
        need(x["target"] == y["target"] and x["flip"] != y["flip"], "原序与换序")
        pairs.append(
            dict(
                id=i,
                domain=x["domain"],
                model=m,
                arm=a,
                state=t,
                target=x["target"],
                first=x["vote"],
                second=y["vote"],
                **merge(x, y, x["target"]),
                **{k: int(x[k] and y[k]) for k in FLAGS},
            )
        )
    for (i, m, a), s in groups(pairs, "id", "model", "arm").items():
        d = uniq([(x["state"], x) for x in s])
        x, y, z = [d[t] for t in STATES]
        need((x["target"], y["target"], z["target"]) == (0, 1, 2), "方向")
        cases.append(
            dict(
                id=i,
                domain=x["domain"],
                model=m,
                arm=a,
                left=x["hit"],
                right=y["hit"],
                both=z["hit"],
                **{
                    k + n: int(all(t[k] for t in seq))
                    for k in ("hit", *FLAGS)
                    for n, seq in (("4", (x, y)), ("6", (x, y, z)))
                },
                always_one=int(
                    x["stable"] and y["stable"] and x["first"] == y["first"]
                ),
            )
        )
    return pairs, cases


def cues():
    z = []
    for i in situations():
        vs = []
        for t in STATES:
            d, ts, ref = packet(i, t)
            a = cue_vote(d, ts)
            b = cue_vote(d, ts[::-1])
            need(b == (a ^ 1 if a < 2 else a), "顺序")
            vs.append(a == ref["target"])
        z.append(
            dict(
                id=i,
                left=vs[0],
                right=vs[1],
                both=vs[2],
                hit4=all(vs[:2]),
                hit6=all(vs),
            )
        )
    return z


def count(rows, keys):
    return dict(n=len(rows), **{k: sum(r[k] for r in rows) for k in keys})


def estimates(rows):
    out = count(rows, ("left", "right", "both", "hit4", "hit6", "always_one"))
    out.update(rate=div(out["hit4"], len(rows)))
    if all(x["arm"] == "map" for x in rows):
        out.update(count(rows, [k + n for k in FLAGS for n in "46"]))
        out["rescued"] = sum(x["derived_hit4"] > x["hit4"] for x in rows)
        out["lost"] = sum(x["derived_hit4"] < x["hit4"] for x in rows)
    return out


def mechanisms(arc):
    rows = read_paths(arc)
    pairs, cases = rows_to_cases(rows)
    maps = [x for x in rows if x["arm"] == "map"]
    words = cues()
    need(
        (len(rows), len(pairs), len(cases), len(maps)) == (720, 360, 120, 240),
        "F组计数",
    )
    out = {}
    for a, xs in groups(cases, "arm").items():
        out[a] = dict(
            all=estimates(xs),
            domain={d: estimates(g) for d, g in groups(xs, "domain").items()},
            models={m: estimates(g) for m, g in groups(xs, "model").items()},
        )
    return (
        dict(
            summary=out,
            paired=change(cases, intervention="map"),
            derived=change(cases, "derived_hit4", base="map", intervention="map"),
            diagnostic=count(maps, ("valid", "correct", *FLAGS)),
            cue=count(words, ("left", "right", "both", "hit4", "hit6")),
        ),
        dict(
            mechanism_votes=rows,
            mechanism_pairs=pairs,
            mechanism=cases,
            mechanism_cues=words,
        ),
    )
