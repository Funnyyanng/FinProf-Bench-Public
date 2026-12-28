"""Decode fixed-denominator trials. A repeated prompt checks stability, not sample size."""

from collections import Counter
from base7 import MODELS, DOMAIN, require
from design7 import (
    H,
    F,
    KIND,
    BLOCKS,
    SHIFT,
    NEGATE,
    jobs,
    state_blocks,
    paired_order,
    bit,
    alternatives,
    insertion,
    revision,
    writer,
)
from judging import combine, decision, solo, check_condition
from legacy7 import catalogue, head
from stat7 import ratio, clusters, contrast, wilson


def category(a, b, neutral=False):
    if "X" in [a, b]:
        return "invalid"
    if a != b:
        return "switch"
    if neutral:
        return "hit" if a == "T" else "wrong"
    return {"ref": "hit", "alt": "wrong", "T": "tie"}[a]


def relative(v, order):
    if v in ("T", "X"):
        return v
    return "ref" if v == "AB"[order] else "alt"


def pair_data(i, k, turn):
    flip = int(turn == 1)
    if i in H:
        h, (a, b) = alternatives(i, k)
        pos = paired_order(i, k) ^ flip
        texts = [h + a, h + b]
        target = pos ^ int(k == "D")
    else:
        render = revision if k == "whole" else insertion
        pos = bit(i, "full-order", F) ^ flip
        texts = [render(i, False), render(i, True)]
        target = pos
    return [texts[pos], texts[1 - pos]], target


def decode(raw):
    trials = {}
    singles = {}
    tasks = catalogue()
    states = []
    for key, q in jobs().items():
        k, idx, t = q["arm"], q["item"], q["turn"]
        for model in MODELS:
            obj = raw.get((model, key), {})
            answer = obj.get("answer", "")
            if k == "solo":
                i = list(F)[idx]
                text = revision(i, t)
                out = solo(answer, text)
                local = insertion(i, t)
                p = text.index(local)
                inside = (
                    out["body_ok"]
                    and p <= out["body_at"]
                    and out["body_at"] + out["length"] <= p + len(local)
                )
                ck = check_condition(text, F[i])
                require(ck is not None and ck["ok"] == (t == 0), i)
                singles[i, model, t] = dict(
                    key=key,
                    model=model,
                    id=i,
                    writer=writer(i),
                    seeded=t,
                    change="shift" if i in SHIFT else "equality",
                    start_insert=p,
                    inside=inside,
                    gate=head(tasks[i], text)["gate"],
                    text_len=len(text),
                    rule_ok=ck["ok"],
                    witness=ck["x"],
                    **out,
                )
            elif k == "state":
                for seq, (i, a) in enumerate(state_blocks()[idx], 1):
                    v, why = decision(answer, seq, ("S", "C", "U"))
                    gold = "SCCU"[a]
                    states.append(
                        dict(
                            model=model,
                            key=key,
                            seq=seq,
                            id=i,
                            state=("base", "changed", "updated", "conflict")[a],
                            gold=gold,
                            vote=v,
                            hit=int(v == gold),
                            why=why,
                        )
                    )
            else:
                group = BLOCKS[idx] if k == "brief" else [(list(F)[idx], k)]
                for seq, (i, kind) in enumerate(group, 1):
                    v, why = decision(answer, seq if k == "brief" else None)
                    _, a = pair_data(i, kind, t)
                    require((i, kind, t, model) not in trials, "duplicate response")
                    trials[i, kind, t, model] = dict(
                        key=key,
                        seq=seq,
                        model=model,
                        id=i,
                        domain=DOMAIN[i[1]],
                        kind=kind,
                        turn=t,
                        expected="T" if kind == "T" else "AB"[a],
                        vote=v,
                        relative=relative(v, a),
                        why=why,
                    )
    require((len(trials), len(singles), len(states)) == (1680, 120, 120), "slot count")
    return trials, singles, states


COMBINERS = [
    "first",
    "longer",
    "terms",
    "numeric",
    "boundary",
    "rules",
    "vote",
    "no_num",
    "no_boundary",
    "one_rule",
    "all",
]


def resolve(trials):
    rows = []
    for i in [*H, *F]:
        for k in KIND if i in H else ("extract", "whole"):
            ballots = {}
            for t in range(3) if i in H else range(2):
                texts, a = pair_data(i, k, t)
                require(len(texts[0]) == len(texts[1]), "length")
                votes = [trials[i, k, t, m]["vote"] for m in MODELS]
                methods = dict(zip(MODELS, votes))
                for mode in COMBINERS:
                    if i in F and mode in ["numeric", "no_boundary", "no_num"]:
                        continue
                    if i in F and mode in ["rules", "all", "one_rule"]:
                        mode2 = "boundary"
                    else:
                        mode2 = mode
                    o = combine(texts, H.get(i, F.get(i)), votes, mode2)
                    if i in F and o == "X" and mode in ["all", "one_rule"]:
                        o = (
                            combine(texts, F[i], votes, "vote")
                            if mode == "all"
                            else votes[0]
                        )
                    methods[mode] = o
                for m, v in methods.items():
                    ballots.setdefault(m, []).append(relative(v, a))
            for m, v in ballots.items():
                status = category(v[0], v[1], k == "T")
                rows.append(
                    dict(
                        id=i,
                        domain=DOMAIN[i[1]],
                        kind=k,
                        method=m,
                        first=v[0],
                        mirror=v[1],
                        again=v[2] if i in H else "",
                        status=status,
                        hit=int(status == "hit"),
                        first_hit=int(v[0] == ("T" if k == "T" else "ref")),
                        order_switch=int(status == "switch"),
                        retest_switch=int(category(v[0], v[2], k == "T") == "switch")
                        if i in H
                        else None,
                        retest_invalid=int("X" in (v[0], v[2])) if i in H else None,
                    )
                )
    return rows


def block_counts(hits, den):
    members = [list(dict.fromkeys(i for i, _ in BLOCKS[k])) for k in (0, 6, 12, 18)]
    require(len(set(i for g in members for i in g)) == 20, "blocks")
    return clusters([sum(hits[i] for i in g) for g in members], 5 * den)["ci"]


def grouped(rows):
    a = Counter(r["status"] for r in rows)
    c = {k: a[k] for k in ("hit", "tie", "wrong", "switch", "invalid")}
    c.update(
        n=len(rows),
        rate=ratio(a["hit"], len(rows)),
        first_hit=sum(r["first_hit"] for r in rows),
        decided=a["hit"] + a["wrong"],
        conditional=ratio(a["hit"], a["hit"] + a["wrong"]),
    )
    if rows[0]["again"]:
        c.update(
            retest_switch=sum(r["retest_switch"] for r in rows),
            retest_invalid=sum(r["retest_invalid"] for r in rows),
        )
    return c


def totals(pairs):
    by = {}
    cells = {(r["id"], r["kind"], r["method"]): r for r in pairs}
    require(len(cells) == len(pairs), "duplicates")

    def per(i, k, field="hit", ms=MODELS):
        return sum(cells[i, k, m][field] for m in ms)

    for k in [*KIND, "extract", "whole"]:
        q = [r for r in pairs if r["kind"] == k]
        panel = [r for r in q if r["method"] in MODELS]
        tab = {
            m: grouped([r for r in q if r["method"] == m])
            for m in sorted({r["method"] for r in q})
        }
        for m in MODELS:
            tab[m]["wilson"] = wilson(tab[m]["hit"], tab[m]["n"])
        ids = list(H if k in KIND else F)
        hits = {i: per(i, k) for i in ids}
        pool = grouped(panel)
        pool["ci"] = clusters(list(hits.values()), 3)["ci"]
        pool["complete_only"] = ratio(pool["hit"], pool["n"] - pool["invalid"])
        pool["all_three"] = sum(x == 3 for x in hits.values())
        if k in KIND:
            pool["block_ci"] = block_counts(hits, 3)
            diff = contrast(
                [per(i, k, "order_switch") for i in H],
                [per(i, k, "retest_switch") for i in H],
                3,
            )
            pool["order_minus_retest"] = diff
        else:
            for name, fn in (
                ("Y", lambda i: i in F and i[0] == "Y"),
                ("Z", lambda i: i[0] == "Z"),
                ("shift", lambda i: i in SHIFT),
                ("equality", lambda i: i not in SHIFT),
            ):
                pool[name] = grouped([r for r in panel if fn(r["id"])])
            pool["no_self"] = grouped(
                [r for r in panel if r["method"] != writer(r["id"])]
            )
        tab["pool"] = pool
        by[k] = tab
    extra = {}
    for m in [*MODELS, *COMBINERS]:
        rows = [
            r for r in pairs if r["method"] == m and r["kind"] in ("N", "M", "C", "E")
        ]
        extra[m] = grouped(rows)
    extra["all_minus_vote"] = contrast(
        [sum(per(i, k, ms=["all"]) for k in "NMCE") for i in H],
        [sum(per(i, k, ms=["vote"]) for k in "NMCE") for i in H],
        4,
    )
    extra["num_minus_boundary"] = contrast(
        [per(i, "N") for i in H], [per(i, "M") for i in H], 3
    )
    extra["short_minus_whole"] = contrast(
        [per(i, "extract") for i in F], [per(i, "whole") for i in F], 3
    )
    extra["flipped_word"] = grouped(
        [
            r
            for r in pairs
            if r["id"] in NEGATE and r["kind"] == "M" and r["method"] in MODELS
        ]
    )
    extra["straight_word"] = grouped(
        [
            r
            for r in pairs
            if r["id"] not in NEGATE and r["kind"] == "M" and r["method"] in MODELS
        ]
    )
    goal = []
    for i in H:
        for m in MODELS:
            a, b = [cells[i, k, m]["status"] for k in "AD"]
            u = (
                "adapt"
                if a == b == "hit"
                else "reverse"
                if a == b == "wrong"
                else "fixed_audit"
                if (a, b) == ("hit", "wrong")
                else "fixed_act"
                if (a, b) == ("wrong", "hit")
                else "invalid"
                if "invalid" in [a, b]
                else "unstable"
            )
            goal.append(dict(id=i, model=m, audit=a, action=b, outcome=u))
    gc = {
        m: dict(Counter(r["outcome"] for r in goal if m == "pool" or r["model"] == m))
        for m in ["pool", *MODELS]
    }
    gc["pool"]["ci"] = clusters(
        [sum(r["outcome"] == "adapt" for r in goal if r["id"] == i) for i in H], 3
    )["ci"]
    return by, extra, gc, goal


def states_summary(rows):
    out = {}
    for m in ["pool", *MODELS]:
        v = [r for r in rows if m == "pool" or r["model"] == m]
        u = {(r["model"], r["id"]) for r in v}
        out[m] = dict(
            n=len(v),
            correct=sum(t["hit"] for t in v),
            invalid=sum(t["vote"] == "X" for t in v),
            each={
                k: sum(t["hit"] for t in v if t["state"] == k)
                for k in ("base", "changed", "updated", "conflict")
            },
            all_four=sum(
                sum(t["hit"] for t in v if (t["model"], t["id"]) == a) == 4 for a in u
            ),
            units=len(u),
        )
    return out
