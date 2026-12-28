"""Replay choices by manuscript identity. Missing, changed and tied responses stay visible."""

from collections import Counter
from contrast8 import parse_pair, PRIMARY
from cards8 import pair, cards
from core8 import DUO, need, uniq, sha
from transfer8 import packet, items, crossed
from plan8 import merge, primary, consensus, cited, interval
from stats8 import avg, groups, div


def material(stage, i, kind):
    if stage == "contrast":
        return pair(i, kind)
    return packet(i, kind)


def votes(arc, stage):
    lines = []
    for key, h, m, z in arc.records(stage):
        kind = h["kind"]
        if kind == "single":
            continue
        i = h["id"]
        d, texts, gold = material(stage, i, kind)
        v = parse_pair(z["answer"] if z else "", texts, h["flip"])
        lines.append(
            dict(
                id=i,
                domain=d["domain"],
                key=key,
                kind=kind,
                model=m,
                arm=h["arm"],
                turn=h["turn"],
                flip=h["flip"],
                target=gold,
                saved=bool(z),
                pick_ok=v["vote"] == gold,
                exclusive=cited(v, texts),
                **v,
            )
        )
    return lines


def opinions(lines, stage):
    out = []
    for (i, m, kind, arm), xs in groups(lines, "id", "model", "kind", "arm").items():
        by = uniq([(t["turn"], t) for t in xs])
        a, b = by[0], by[1]
        need(a["flip"] != b["flip"] and a["target"] == b["target"], "稿序")
        s = merge(a, b, a["target"])
        trace = a["exclusive"] and b["exclusive"]
        retest = by.get(2)
        repeated = None
        if retest:
            need(retest["flip"] == a["flip"] and kind == "bridge", "同序")
            repeated = merge(a, retest, a["target"])
        c = cards()[i]["group"] if stage == "contrast" else i[0]
        out.append(
            dict(
                id=i,
                domain=a["domain"],
                cohort=c,
                kind=kind,
                model=m,
                arm=arm,
                target=a["target"],
                first=a["vote"],
                second=b["vote"],
                again=retest["vote"] if retest else None,
                first_position=a["position"],
                second_position=b["position"],
                **s,
                both_usable=max(a["vote"], b["vote"]) <= 2,
                third_usable=max(a["vote"], b["vote"], retest["vote"]) <= 2
                if retest
                else None,
                repeat_flip=repeated["flipvote"] if repeated else None,
                repeat_hit=repeated["hit"] if repeated else None,
                witness=trace,
                hit_with_witness=bool(s["hit"] and trace),
                retained=a["vote"] if s["stable"] else None,
            )
        )
    return out


def distribution(rows):
    n = len(rows)
    c = Counter(x["status"] for x in rows)
    z = sum(x["hit"] for x in rows)
    stable = sum(x["stable"] for x in rows)
    return dict(
        n=n,
        hit=z,
        rate=div(z, n),
        first=sum(x["point"] for x in rows),
        stable=stable,
        stable0=sum(x["retained"] == 0 for x in rows),
        stable1=sum(x["retained"] == 1 for x in rows),
        with_line=sum(x["hit_with_witness"] for x in rows),
        **{k: c[k] for k in ("tie", "switch", "right", "wrong", "invalid", "unknown")},
    )


def loop(rows, stage):
    a, b = ("prior_p", "prior_t") if stage == "contrast" else ("given", "open")
    out = []
    for (i, m, arm), s in groups(
        [v for v in rows if v["kind"] in (a, b)], "id", "model", "arm"
    ).items():
        rec = uniq([(r["kind"], r) for r in s])
        x, y = rec[a], rec[b]
        need(x["target"] != y["target"], "预期应反向")
        hit = int(x["hit"] and y["hit"])
        if stage == "transfer":
            need(
                hit
                == crossed(
                    [{"vote": x[t]} for t in ("first", "second")],
                    [{"vote": y[t]} for t in ("first", "second")],
                ),
                "交叉检验",
            )
        if hit:
            code = "adapt"
        elif x["retained"] is not None and x["retained"] == y["retained"]:
            code = "fixed" + str(x["retained"])
        elif x["stable"] and y["stable"]:
            code = "reversed"
        elif any(t["status"] == "invalid" for t in (x, y)):
            code = "invalid"
        else:
            code = "unsettled"
        out.append(
            dict(
                id=i,
                domain=x["domain"],
                cohort=x["cohort"],
                model=m,
                arm=arm,
                left_case=a,
                right_case=b,
                left_hit=x["hit"],
                right_hit=y["hit"],
                left_status=x["status"],
                right_status=y["status"],
                outcome=code,
                success=hit,
                evidenced=int(hit and x["witness"] and y["witness"]),
            )
        )
    return out


def loop_summary(rows):
    c = Counter(r["outcome"] for r in rows)
    return dict(
        n=len(rows),
        a=sum(x["left_hit"] for x in rows),
        b=sum(x["right_hit"] for x in rows),
        evidence=sum(x["evidenced"] for x in rows),
        **{
            k: c[k]
            for k in ("adapt", "fixed0", "fixed1", "reversed", "invalid", "unsettled")
        },
    )


def route(lines):
    out = []
    sub = [
        x for x in lines if x["kind"] in PRIMARY and x["model"] in DUO and x["turn"] < 2
    ]
    for (i, kind, arm), xs in groups(sub, "id", "kind", "arm").items():
        _, texts, target = pair(i, kind)
        need(len(set((x["model"], x["turn"]) for x in xs)) == 4, "四次证据")
        choice = consensus(xs, texts, False)
        guard = consensus(xs, texts, True)
        out.append(
            dict(
                id=i,
                kind=kind,
                arm=arm,
                target=target,
                vote=choice,
                guard=guard,
                yes=choice is not None,
                right=choice == target,
                strict=guard is not None,
                correct=guard == target,
            )
        )
    return out


def route_summary(rows):
    k = sum(x["strict"] for x in rows)
    z = sum(x["correct"] for x in rows)
    a = sum(x["yes"] for x in rows)
    b = sum(x["right"] for x in rows)
    return dict(
        n=len(rows),
        selected=a,
        correct=b,
        precision=div(b, a),
        strict=k,
        strict_correct=z,
        strict_precision=div(z, k),
        coverage=div(k, len(rows)),
    )


def catalogue():
    result = []
    for i, c in cards().items():
        ts = c["texts"]
        result.append(
            dict(
                id=i,
                cohort=c["group"],
                domain=c["case"]["domain"],
                writer=c["writer"],
                original_sha=c["original"],
                full_chars=len(ts["full"]),
                short_chars=len(ts["l5"]),
                compact_chars=len(ts["compact"]),
                verbose_chars=len(ts["verbose"]),
                target_chars=len(c["proof"]),
                alternative_chars=len(c["foil"]),
                formula=c["expr"],
                result=c["shown"],
                error=c["wrong"],
                prompt=c["case"]["question"],
                useful=c["proof"],
                control=c["foil"],
                falsifier=c["test"],
                full_hash=sha(ts["full"]),
            )
        )
    return result


def paired(arc):
    lines = votes(arc, "contrast")
    rows = opinions(lines, "contrast")
    pop = [r for r in rows if r["model"] in DUO]
    k = [r for r in rows if r["model"] == "k"]
    change = loop(rows, "contrast")
    selective = route(lines)
    byarm = {}
    retest = {}
    prior = {}
    for a, r in groups(pop, "arm").items():
        h = [x for x in r if x["kind"] in PRIMARY]
        kinds = groups(r, "kind")
        byarm[a] = dict(
            all=distribution(h),
            kinds={n: distribution(xs) for n, xs in kinds.items()},
            cohort={n: distribution(xs) for n, xs in groups(h, "cohort").items()},
            models={m: distribution(xs) for m, xs in groups(h, "model").items()},
            ci=interval(
                [
                    avg(x["hit"] for x in xs)
                    for _, xs in sorted(groups(h, "domain").items())
                ]
            ),
            route=route_summary([x for x in selective if x["arm"] == a]),
        )
        bridge = kinds["bridge"]
        complete = [x for x in bridge if x["third_usable"]]
        retest[a] = dict(
            n=len(bridge),
            swapped=sum(s["flipvote"] for s in bridge),
            repeat=sum(s["repeat_flip"] for s in bridge),
            three=len(complete),
            switch_valid=sum(s["flipvote"] for s in complete),
            repeat_valid=sum(s["repeat_flip"] for s in complete),
            stable_repeat=sum(s["repeat_hit"] for s in bridge),
            stable_swap=sum(s["hit"] for s in bridge),
        )
        prior[a] = loop_summary(
            [x for x in change if x["model"] in DUO and x["arm"] == a]
        )
    bytopic = [
        dict(domain=g, arm=a, model=m, **distribution(z))
        for (g, a, m), z in groups(
            [x for x in rows if x["kind"] in PRIMARY], "domain", "arm", "model"
        ).items()
    ]
    detail = [
        dict(arm=a, kind=j, model=m, **distribution(z))
        for (a, j, m), z in groups(rows, "arm", "kind", "model").items()
    ]
    kstudy = {
        m: {
            a: distribution(
                [
                    x
                    for x in rows
                    if x["cohort"] == "R"
                    and x["arm"] == a
                    and x["kind"] in PRIMARY
                    and x["model"] == m
                ]
            )
            for a in byarm
        }
        for m in ("q", "g", "k")
    }
    kstudy["prior"] = {
        m: loop_summary(
            [
                x
                for x in change
                if x["model"] == m and x["arm"] == "audit" and x["cohort"] == "R"
            ]
        )
        for m in ("q", "g", "k")
    }
    return (
        dict(
            main=primary(rows),
            arms=byarm,
            retest=retest,
            prior=prior,
            supplement=kstudy,
            n_pairs=len(pop),
            n_extra=len(k),
        ),
        dict(
            cases=catalogue(),
            trials=lines,
            pairs=rows,
            retention=selective,
            prior=change,
            primary_domains=bytopic,
            pair_detail=detail,
        ),
    )


def transfer(arc):
    lines = votes(arc, "transfer")
    rows = opinions(lines, "transfer")
    changes = loop(rows, "transfer")
    summary = {}
    for a, z in groups(changes, "arm").items():
        s = loop_summary(z)
        s["bycohort"] = {k: loop_summary(v) for k, v in groups(z, "cohort").items()}
        s["bymodel"] = {k: loop_summary(v) for k, v in groups(z, "model").items()}
        s["interval"] = interval(
            [avg(x["success"] for x in t) for _, t in sorted(groups(z, "id").items())]
        )
        summary[a] = s
    comp = groups(changes, "model", "id")
    contrasts = {}
    for other in ["audit", "challenge"]:
        dif = Counter()
        for z in comp.values():
            answers = uniq([(d["arm"], d["success"]) for d in z])
            dif[answers[other] - answers["plain"]] += 1
        contrasts[other] = dict(better=dif[1], worse=dif[-1], same=dif[0])
    return (
        dict(results=summary, changes=contrasts, items=len(items())),
        dict(transfer_votes=lines, transfer_pairs=rows, transfer=changes),
    )
