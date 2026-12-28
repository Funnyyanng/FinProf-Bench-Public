"""G. Recombine positions and factual judgments. Four cells share intermediate observations."""

from statistics import mean
from core8 import DUO, need, uniq
import refine8 as g
from plan8 import interval, fliptest
from stats8 import groups, div
from contrast8 import parse_pair


def observations(arc):
    out = []
    for k, h, m, z in arc.records("refine"):
        i, t = h["id"], h["kind"]
        text = z["answer"] if z else ""
        item = dict(
            id=i,
            model=m,
            cohort="new" if i in g.new_items() else "prior",
            key=k,
            kind=t,
            saved=bool(z),
            flip=h.get("flip"),
            turn=h.get("turn"),
            state=h.get("condition", t if t in g.STATES else ""),
        )
        if t in g.STATES:
            _, ts, target = g.packet(i, t)
            v = parse_pair(text, ts, h["flip"])
            item.update(v)
            item.update(labels=[], expected=target, exact=v["vote"] == target)
        else:
            r = g.parse(text, t, h.get("flip", 0))
            reference = (
                [g.expected(i, h["condition"])]
                if t == "facts"
                else [g.expected(i, "given"), "缺"]
            )
            item.update(
                **r, expected=reference, exact=r["labels"] == reference, vote=None
            )
        out.append(item)
    return out


def join(rows, earlier):
    original = uniq(
        [
            ((x["id"], x["model"], x["kind"], x["turn"]), x)
            for x in earlier
            if x["arm"] == "audit"
        ]
    )
    combined = []
    comparisons = []
    for (i, m), zs in groups(rows, "id", "model").items():
        new = i in g.new_items()
        facts = uniq([(r["state"], r) for r in zs if r["kind"] == "facts"])
        sides = uniq([(r["turn"], r) for r in zs if r["kind"] == "posture"])
        need(set(facts) == set(g.STATES) and set(sides) == {0, 1}, "拆分请求不齐")
        same_arm = {r["state"] + str(r["turn"]): r for r in zs if r["kind"] in g.STATES}
        entries = []
        for t in g.STATES:
            d, ts, y = g.packet(i, t)
            cue = g.overlap(d, ts) if new else None
            for j in range(2):
                fact = facts[t]
                side = sides[j]
                direct = same_arm[t + str(j)] if new else original[i, m, t, j]
                need(direct["flip"] == side["flip"], "拆分流程稿序不符")
                a = g.select(fact["labels"], side["labels"])
                b = direct["vote"]
                r = dict(
                    id=i,
                    domain=d["domain"],
                    cohort="new" if new else "prior",
                    model=m,
                    state=t,
                    turn=j,
                    flip=direct["flip"],
                    fact_key=fact["key"],
                    stance_key=side["key"],
                    direct_key=direct["key"],
                    direct=b,
                    fact=fact["labels"],
                    stances=side["labels"],
                    separated=a,
                    truth=y,
                    prior_answer=g.expected(i, t),
                    hit_direct=int(b == y),
                    hit_split=int(a == y),
                    step_ok=int(fact["exact"] and side["exact"]),
                    surface=cue,
                )
                combined.append(r)
                entries.append(r)
        direct = int(all(x["hit_direct"] for x in entries))
        split = int(all(x["hit_split"] for x in entries))
        strict = int(all(x["step_ok"] for x in entries))
        need(strict <= split, "中间量正确但流程输出错误")
        comparisons.append(
            dict(
                id=i,
                model=m,
                domain=entries[0]["domain"],
                cohort=entries[0]["cohort"],
                direct=direct,
                separated=split,
                strict=strict,
                delta=split - direct,
                fact_all=int(all(r["exact"] for r in facts.values())),
                stance_all=int(all(r["exact"] for r in sides.values())),
                direct_given=int(
                    all(r["hit_direct"] for r in entries if r["state"] == "given")
                ),
                direct_open=int(
                    all(r["hit_direct"] for r in entries if r["state"] == "open")
                ),
                separated_given=int(
                    all(r["hit_split"] for r in entries if r["state"] == "given")
                ),
                separated_open=int(
                    all(r["hit_split"] for r in entries if r["state"] == "open")
                ),
                cue=int(all(x["surface"] == x["truth"] for x in entries))
                if new
                else None,
            )
        )
    return combined, comparisons


def counts(rows):
    r = {
        k: sum(x[k] for x in rows)
        for k in (
            "direct",
            "separated",
            "strict",
            "fact_all",
            "stance_all",
            "direct_given",
            "direct_open",
            "separated_given",
            "separated_open",
        )
    }
    return dict(
        n=len(rows),
        **r,
        better=sum(x["delta"] > 0 for x in rows),
        worse=sum(x["delta"] < 0 for x in rows),
        delta=div(r["separated"] - r["direct"], len(rows)),
    )


def separation(arc, earlier):
    raw = observations(arc)
    cells, cases = join(raw, earlier)
    need((len(raw), len(cells), len(cases)) == (320, 240, 60), "G 组分母")
    out = {}
    for sample, rs in groups(cases, "cohort").items():
        s = counts(rs)
        s["models"] = {m: counts([r for r in rs if r["model"] == m]) for m in DUO}
        if sample == "new":
            by_source = groups(rs, "id")
            diff = [mean(t["delta"] for t in z) for _, z in sorted(by_source.items())]
            need(
                len(diff) == 10 and all(len(v) == 2 for v in by_source.values()),
                "G 组机构",
            )
            s.update(
                ci=interval(diff),
                flip_p=fliptest(diff),
                cue=sum(z[0]["cue"] for z in by_source.values()),
                subgroup={
                    x: counts([r for r in rs if g.expected(r["id"], "given") == x])
                    for x in ("是", "否")
                },
            )
        out[sample] = s
    records = []
    library = g.C.provenance()
    for i, v in g.new_items().items():
        d = library[v["ref"]]
        records.append(
            dict(
                id=i,
                document=d["id"],
                issuer=d["issuer"],
                sector=d["sector"],
                page=d["page"],
                url=d["url"],
                file_sha256=d["sha256"],
                anchors=v["anchors"],
                from_source=v["base"],
                practice_assumption=v["rule"],
                question=v["question"],
                formula=v["expr"],
                operator=v["op"],
                bound=v["bound"],
                answer=v["answer"],
                counterexample=v["counter"],
            )
        )
    return out, dict(
        refine_votes=raw, refine_cells=cells, refine=cases, refine_sources=records
    )
