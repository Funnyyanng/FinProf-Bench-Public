"""Exploratory checks, kept separate from locked endpoints. No changes to the scoring key."""

from itertools import combinations
from collections import Counter
from core8 import DUO, need, uniq
from rubric8 import DIMS, points, vector
from profiles8 import WCHOICES, agreement
from stats8 import groups, kappa, spearman, avg, div, direction


def natural(tables):
    records = tables["natural"]
    master = tables["manuscripts"]
    both = []
    weights = []
    for (i, w), rows in groups(records, "id", "writer").items():
        ix = {r["model"]: r for r in rows}
        q, g = ix["q"], ix["g"]
        ok = q["valid"] and g["valid"]
        s = dict(
            id=i,
            writer=w,
            domain=q["topic"],
            passed=q["fields"],
            valid=ok,
            both=ok and q["publish"] is not None and g["publish"] is not None,
            same_level=ok and q["level"] == g["level"],
            same_source=ok and bool(q["source"]) and q["source"] == g["source"],
            **{
                "same_" + a: ok
                and bool(q.get(a + "_text"))
                and q[a + "_id"] == g[a + "_id"]
                for a in "abc"
            },
        )
        s["same_chain"] = all(
            s[k] for k in ("same_source", "same_a", "same_b", "same_c")
        )
        s["same_level_reviewable"] = s["same_level"] and s["both"]
        both.append(s)
    for (i, m), rs in groups(
        [x for x in records if x["model"] in DUO], "id", "model"
    ).items():
        for a, b in combinations(sorted(rs, key=lambda k: k["writer"]), 2):

            def route(weights):
                return direction(
                    *(
                        points(r["vector"], weights) if r["valid"] else None
                        for r in (a, b)
                    )
                )

            out = {k: route(w) for k, w in WCHOICES.items()}
            weights.append(
                dict(id=i, model=m, left=a["writer"], right=b["writer"], **out)
            )
    dims = {}
    for k, name in enumerate(DIMS):
        base = [t for t in both if t["valid"]]
        ix = uniq([((x["id"], x["writer"], x["model"]), x) for x in records])
        a, b = [
            [vector(ix[x["id"], x["writer"], m]["vector"])[k] for x in base]
            for m in DUO
        ]
        dims[name] = dict(
            n=len(base),
            same=sum(x == y for x, y in zip(a, b)),
            kappa=kappa(a, b, True),
            rho=spearman(a, b),
            q=avg(a),
            g=avg(b),
        )
    answered = [t for t in weights if t["base"] != "missing"]
    robustness = {}
    for k in WCHOICES:
        robustness[k] = dict(
            n=len(answered),
            different=sum(x["base"] != x[k] for x in answered),
            opposed=sum({x["base"], x[k]} == {"higher", "lower"} for x in answered),
            tie=sum(x[k] == "tie" for x in answered),
        )

    def cross(rs):
        return {
            k: sum(t[k] for t in rs)
            for k in (
                "valid",
                "both",
                "same_level",
                "same_level_reviewable",
                "same_source",
                "same_a",
                "same_b",
                "same_c",
                "same_chain",
            )
        }

    supplement = {}
    trip = [x for x in master if x["k"] is not None]
    for m in DUO:
        z = [x for x in trip if x[m] is not None]
        supplement[m] = dict(
            n=len(z), rho=spearman([x[m] for x in z], [x["k"] for x in z])
        )
    return dict(
        full=cross(both),
        ready=cross([t for t in both if t["both"]]),
        dims=dims,
        weights=robustness,
        shared=agreement([r for r in master if r["both"]]),
        supplement=supplement,
    ), dict(location=both, natural_weights=weights)


def statements(tables):
    pos = {}
    for r in tables["claims"]:
        if r["positive"]:
            pos.setdefault((r["id"], r["writer"]), set()).add(r["line"])
    rows = []
    for r in tables["natural"]:
        k = (r["id"], r["writer"])
        if k not in pos or r["model"] not in DUO:
            continue
        hits = {j: r.get(j + "_id") in pos[k] for j in "abc"}
        rows.append(
            dict(
                id=k[0],
                writer=k[1],
                model=r["model"],
                valid=r["valid"],
                candidates=sorted(pos[k]),
                any_hit=any(hits.values()),
                **hits,
            )
        )
    return {
        m: dict(
            n=len(z),
            **{k: sum(x[k] for x in z) for k in ("valid", "any_hit", "a", "b", "c")},
        )
        for m, z in groups(rows, "model").items()
    }, dict(cross_probe=rows)


def agreement_routes(rows, stage):
    # The decision below uses identities and model-provided quantities only.
    out = []
    for (i, state), z in groups(rows, "id", "state").items():
        need(len(z) == len(set((r["model"], r["turn"]) for r in z)) == 4, "四份意见")

        def decide(k):
            label = z[0][k]
            return (
                label if label in (0, 1, 2) and all(t[k] == label for t in z) else None
            )

        raw = decide("vote")
        derived = decide("derived")
        reports = {(r["x"], r["y"], r.get("dead")) for r in z}
        strict = derived if len(reports) == 1 else None
        truth = z[0]["target"]
        need(all(t["target"] == truth for t in z), "情境冲突")
        out.append(
            dict(
                stage=stage,
                id=i,
                state=state,
                target=truth,
                choice=raw,
                rule=derived,
                shared=strict,
            )
        )
    return out


def routes(tables):
    all_rows = []
    summaries = {}
    for name, tab, arm in [
        ("E", "panel_votes", "compute"),
        ("F", "mechanism_votes", "map"),
    ]:
        z = agreement_routes(
            [r for r in tables[tab] if r["model"] in DUO and r["arm"] == arm], name
        )
        need(len(z) == 60, "决策任务数量")
        all_rows += z
        rep = {}
        for key in ("choice", "rule", "shared"):
            kept = [r for r in z if r[key] is not None]
            n = len(kept)
            h = sum(x["target"] == x[key] for x in kept)
            rep[key] = dict(
                n=len(z),
                kept=n,
                withdrawn=len(z) - n,
                right=h,
                precision=div(h, n),
                coverage=div(n, len(z)),
                full=sum(
                    all(r["target"] == r[key] for r in v)
                    for v in groups(z, "id").values()
                ),
            )
        summaries[name] = rep
    return summaries, dict(selective_checks=all_rows)


def context_checks(tables):
    # The observed positive and negative outcomes remain tied to their original case.
    b = [
        r
        for r in tables["pairs"]
        if r["model"] in DUO and r["kind"] in ("bridge", "whole")
    ]
    out = []
    for (i, k, m), z in groups(b, "id", "kind", "model").items():
        a = uniq([(x["arm"], x) for x in z])
        out.append(
            dict(
                id=i,
                domain=z[0]["domain"],
                kind=k,
                model=m,
                plain=a["plain"]["hit"],
                audit=a["audit"]["hit"],
                delta=a["audit"]["hit"] - a["plain"]["hit"],
            )
        )
    c = []
    for label, xs in sorted(groups(out, "domain").items()):
        c.append(
            dict(
                domain=label,
                n=len(xs),
                plain=sum(x["plain"] for x in xs),
                audit=sum(x["audit"] for x in xs),
                delta=avg(x["delta"] for x in xs),
            )
        )
    order = {}
    for key, z in groups(b, "arm").items():
        keys = ["first_position", "second_position"]
        freq = Counter(r[k] or "invalid" for k in keys for r in z)
        complete = [t for t in z if t["both_usable"]]
        order[key] = dict(
            n=len(z),
            usable=len(complete),
            changed=sum(t["flipvote"] for t in complete),
            slots=dict(freq),
            same_position=sum(
                t["first_position"] in ("甲", "乙")
                and t["first_position"] == t["second_position"]
                for t in complete
            ),
        )
    return order, dict(contrasts=out, topics=c)


def posthoc(tables):
    from guard8 import public_items
    from core8 import DATA, table
    from stats8 import confusion

    anon, refs = public_items(tables["natural"])
    meta = uniq([(x["code"], x) for x in table(DATA / "citations.psv", "|")])
    need(set(meta) == {r["code"] for r in anon} and len(meta) == 112, "引文覆盖")
    index = {}
    for r in refs:
        tag = meta.get(r["code"], {})
        r.update(
            internal=tag.get("class", ""),
            basis=tag.get("reason", ""),
            alert=bool(r["reason"]) and r["level"] >= 2,
        )
        index[r["id"], r["writer"], r["model"]] = r
    graded = []
    for t in tables["location"]:
        why = []
        for m in DUO:
            r = index.get((t["id"], t["writer"], m))
            if r and r["alert"]:
                why.append(m)
        before = t["same_level_reviewable"]
        graded.append(
            dict(
                id=t["id"],
                writer=t["writer"],
                before=before,
                alert=why,
                after=before and not why,
            )
        )
    scoped = [x for x in refs if x["member"]]
    dedup = list({r["code"]: r for r in scoped}.values())

    def judge(rs):
        def classify(label):
            return confusion((r["internal"] in label, bool(r["reason"])) for r in rs)

        return dict(
            n=len(rs),
            tags=dict(Counter(r["internal"] for r in rs)),
            kept=dict(Counter(r["internal"] for r in rs if not r["reason"])),
            heading=classify("H"),
            broad=classify("HR"),
        )

    return (
        dict(
            unique=judge(dedup),
            mentions=judge(scoped),
            n=len(refs),
            flagged=sum(t["alert"] for t in refs),
            additional=sum(t["alert"] and t["eligible"] for t in refs),
            both_before=sum(x["before"] for x in graded),
            both_after=sum(x["after"] for x in graded),
        ),
        dict(inference_check=refs, cited_passages=anon, post_guard=graded),
    )


def leave_claim_out(tables):
    from stats8 import confusion
    from core8 import archive

    tasks = archive()[0]
    all_rows = tables["claims"]
    trim = []
    ids = sorted(set(r["id"] for r in tables["opportunities"]))
    need(len(ids) == 20, "只对 D 组的 20 道题逐题剔除")
    for kind, levels in [("assignment", ids), ("topic", sorted({i[1] for i in ids}))]:
        for group in levels:
            off = [i for i in ids if (i if kind == "assignment" else i[1]) == group]
            rows = [r for r in all_rows if r["id"] not in off]
            for k in ("q", "g", "any", "both", "either"):
                trim.append(
                    dict(
                        unit=kind,
                        omit=group,
                        domain=tasks[off[0]]["domain"],
                        method=k,
                        **confusion((z["positive"], z[k]) for z in rows),
                    )
                )
    out = {}
    for (u, k), z in groups(trim, "unit", "method").items():
        out[u + "-" + k] = {
            m: [min(r[m] for r in z), max(r[m] for r in z)]
            for m in ("precision", "recall", "f1")
        }
    return out, dict(claim_sensitivity=trim)
