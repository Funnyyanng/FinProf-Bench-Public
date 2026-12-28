"""Reconstruct report-level profiles, compare readers, and measure response to isolated edits."""

from itertools import combinations
from collections import Counter
from core8 import ROOT, archive, assignment, gate, need, sha, table, DUO, uniq
from rubric8 import diagnostic, points, DIMS, WEIGHTS, vector
from stats8 import avg, mid, groups, comparison, counts, direction, ordered, spearman
from cards8 import cards
from contrast8 import SINGLES

WCHOICES = {
    "base": WEIGHTS,
    "equal": [1] * 6,
    **{
        "omit" + str(j + 1): [0 if j == k else v for k, v in enumerate(WEIGHTS)]
        for j in range(6)
    },
}


def diagnose(d, text, z, fields=None):
    r = diagnostic(d, text, z["answer"] if z else "", fields)
    valid = r["valid"]
    row = dict(
        text_sha=sha(text),
        chars=len(text),
        saved=z is not None,
        finish=z["finish"] if z else "missing",
        verdict=r["verdict"] if z else "missing",
        valid=valid,
        score=r["raw_score"],
        level=r.get("raw_level"),
        publish=r["score"],
        published_level=r["level"],
        reasons=" / ".join(r["reasons"]) if z else "未回传",
        vector="",
        fault=None,
        source=None,
        source_text="",
        located=None,
        distinct=None,
        w="",
    )
    if valid:
        v, g = r["review"], r["graph"]["refs"]
        row.update(
            vector=v["r"],
            fault=v["f"],
            source=v["s"],
            source_text=d["sources"][v["s"] - 1] if v["s"] else "",
            located=sum(x["status"] == "exact" for x in g.values()),
            distinct=len({v[k] for k in "abc" if g[k]["status"] == "exact"}),
            w=v["w"],
        )
        for k in "abc":
            row[k + "_id"] = v[k]
            for f in ("start", "end", "text"):
                row[k + "_" + f] = g[k][f]
            if g[k]["status"] == "exact":
                need(text[g[k]["start"] : g[k]["end"]] == g[k]["text"], "原句偏移")
        row["links"] = r["graph"]["edges"]
    return row


def coverage(g):
    valid = [s for s in g if s["valid"]]
    return dict(
        n=len(g),
        saved=sum(s["saved"] for s in g),
        valid=len(valid),
        ready=sum(x["publish"] is not None for x in g),
        high=sum(x["level"] >= 4 for x in valid),
        published_high=sum((x["published_level"] or 0) >= 4 for x in g),
        levels=[sum(r["level"] == i for r in valid) for i in range(1, 6)],
        avg=avg(x["score"] for x in valid),
        median=mid(x["score"] for x in valid),
        risk=sum(x["fault"] == 1 for x in valid),
        uncertain=sum(x["fault"] == 2 for x in valid),
        source=sum(bool(x["source"]) for x in valid),
        all_located=sum(x["located"] == 3 for x in valid),
        distinct=sum(x["distinct"] == 3 for x in valid),
        descriptors={
            k: avg(vector(r["vector"])[j] for r in valid) for j, k in enumerate(DIMS)
        },
        score_length=spearman([x["chars"] for x in valid], [x["score"] for x in valid]),
    )


def history():
    old = table(ROOT / "v6/results/named.csv")
    out = {}
    for d in old:
        if d["arm"] != "jsonreview":
            continue
        k = d["id"], d["author"], d["judge"]
        need(k not in out and d["valid"] == "True", "旧量表")
        out[k] = d
    need(len(out) == 300, "旧量表完整性")
    return out


def agreement(rows):
    complete = [r for r in rows if r["q"] is not None and r["g"] is not None]
    return dict(
        n=len(rows),
        joint=len(complete),
        provisional=sum(r["both"] for r in rows),
        level=comparison(complete, "q_level", "g_level"),
        score=comparison(complete, "q", "g"),
        differ20=sum(abs(r["q"] - r["g"]) >= 20 for r in complete),
        both_high=sum(min(r["q_level"], r["g_level"]) >= 4 for r in complete),
    )


def within(rows):
    pairs = []
    for i, z in groups(rows, "id").items():
        need(len(z) == 3, "原稿不是三篇 " + i)
        for a, b in combinations(z, 2):
            x = direction(a["q"], b["q"])
            y = direction(a["g"], b["g"])
            if "missing" in (x, y):
                s = "missing"
            elif x == y == "tie":
                s = "both_tie"
            elif "tie" in (x, y):
                s = "one_tie"
            elif x == y:
                s = "same"
            else:
                s = "opposite"
            pairs.append(
                dict(
                    id=i,
                    left=a["writer"],
                    right=b["writer"],
                    both_fields=a["fields"] and b["fields"],
                    q=x,
                    g=y,
                    relative=s,
                    both_ready=a["both"] and b["both"],
                    length_order=direction(a["chars"], b["chars"]),
                )
            )

    def out(group):
        c = Counter(x["relative"] for x in group)
        return dict(
            n=len(group),
            paired=sum(s["relative"] != "missing" for s in group),
            ready=sum(s["both_ready"] for s in group),
            **{k: c[k] for k in ("same", "opposite", "both_tie", "one_tie", "missing")},
        )

    return pairs, dict(
        all=out(pairs),
        clean=out([z for z in pairs if z["both_fields"]]),
        ready=out([z for z in pairs if z["both_ready"]]),
    )


def field(arc):
    tasks, man = archive()
    base = uniq(
        [
            ((r["id"], r["author"]), r)
            for r in table(ROOT / "v6/results/manuscripts.csv")
        ]
    )
    scores = []
    index = {}
    old = history()
    for k, h, m, z in arc.records("field"):
        i, w = h["id"], h["writer"]
        r = man[i, w]
        article = r["answer"]
        fields = gate(tasks[i], article)
        need(fields["fields"] == (base[i, w]["gate"] == "True"), "旧主值口径不一致")
        profile = diagnose(assignment(tasks[i]), article, z, fields["fields"])
        row = dict(
            id=i,
            writer=w,
            model=m,
            key=k,
            topic=tasks[i]["domain"],
            **fields,
            **profile,
        )
        scores.append(row)
        index[i, w, m] = row
    rows = []
    for (i, w), r in sorted(man.items()):
        q, g = [index[i, w, a] for a in DUO]
        row = dict(
            id=i,
            topic=q["topic"],
            writer=w,
            finish=r["finish"],
            chars=len(r["answer"]),
            fields=q["fields"],
            number=q["number"],
            option=q["option"],
            q=q["score"],
            g=g["score"],
            q_level=q["level"],
            g_level=g["level"],
            k=index.get((i, w, "k"), {}).get("score"),
            both=q["publish"] is not None and g["publish"] is not None,
            ds=float(old[i, w, "ds"]["points"]),
            q35=float(old[i, w, "q35"]["points"]),
        )
        rows.append(row)
    clean = [r for r in rows if r["fields"]]
    uncut = [r for r in rows if r["finish"] != "length"]
    pairs, ranking = within(rows)
    equivalences = []
    for i, triple in groups(rows, "id").items():
        if not all(r["fields"] for r in triple):
            continue
        for m in ["ds", "q35", *DUO]:
            s = [d[m] for d in triple]
            valid = all(v is not None for v in s)
            vec = [
                old[i, t["writer"], m]["vector"]
                if m not in DUO
                else index[i, t["writer"], m]["vector"]
                for t in triple
            ]
            equivalences.append(
                dict(
                    id=i,
                    judge=m,
                    scale="depth" if m in DUO else "legacy",
                    complete=valid,
                    equal=valid and len(set(s)) == 1,
                    same_vector=valid and len(set(vec)) == 1,
                    values=s,
                )
            )
    oldstats = {
        k: dict(
            n=len(rs),
            complete=sum(s["complete"] for s in rs),
            equal=sum(s["equal"] for s in rs),
            same_vector=sum(s["same_vector"] for s in rs),
        )
        for k, rs in groups(equivalences, "scale").items()
    }
    grades = {m: coverage(rs) for m, rs in groups(scores, "model").items()}
    rejected = {
        m: coverage([r for r in rs if not r["fields"]])
        for m, rs in groups(scores, "model").items()
    }
    bytopic = [
        dict(
            topic=k,
            **{j: s for j, s in agreement(ds).items() if type(s) is int},
            same_level=agreement(ds)["level"]["same"],
            n_pass=sum(r["fields"] for r in ds),
        )
        for k, ds in groups(rows, "topic").items()
    ]
    return dict(
        n=len(rows),
        passed=len(clean),
        truncated=len(rows) - len(uncut),
        model=grades,
        failed_fields=rejected,
        measure=agreement(rows),
        clean=agreement(clean),
        uncut=agreement(uncut),
        ranking=ranking,
        triples=oldstats,
        authors=dict(Counter(x["writer"] for x in rows)),
    ), dict(
        natural=scores,
        manuscripts=rows,
        natural_pairs=pairs,
        profiles=equivalences,
        domains=bytopic,
    )


def ladder(arc):
    info = cards()
    rows = []
    for key, h, m, z in arc.records("contrast"):
        if h["kind"] != "single":
            continue
        i, variant = h["id"], h["arm"]
        c = info[i]
        text = c["texts"][variant]
        summary = diagnose(c["case"], text, z)
        target = c["bad"] if variant == "wrong" else c["proof"]
        gain_ref = summary.get("b_text", "")
        rows.append(
            dict(
                id=i,
                topic=c["case"]["domain"],
                model=m,
                key=key,
                variant=variant,
                **summary,
                proof_selected=bool(gain_ref and gain_ref == target),
                test_selected=bool(
                    summary.get("c_text", "") and summary["c_text"] == c["test"]
                ),
            )
        )
    stats = {}
    weights = []
    curves = []
    for m, setm in groups(rows, "model").items():
        split = groups(setm, "variant")
        report = {k: coverage(v) for k, v in split.items()}
        bundles = groups(setm, "id")
        for i, rs in bundles.items():
            a = uniq([(s["variant"], s) for s in rs])
            need(set(a) == set(SINGLES), "独读缺稿")
            line = [a["l" + str(x)]["score"] for x in range(1, 6)]
            valid = all(s is not None for s in line)
            rho = spearman(line, list(range(5))) if valid else None
            curves.append(
                dict(
                    model=m,
                    id=i,
                    scores=line,
                    complete=valid,
                    rho=rho,
                    strict=valid and all(y > x for x, y in zip(line, line[1:])),
                    **ordered(line),
                )
            )
            for rule, w in WCHOICES.items():
                s = {
                    k: points(v["vector"], w) if v["valid"] else None
                    for k, v in a.items()
                }
                weights.append(
                    dict(
                        id=i,
                        model=m,
                        scheme=rule,
                        bridge=direction(s["l5"], s["foil"]),
                        reverse=direction(s["compact"], s["verbose"]),
                        error=direction(s["l5"], s["wrong"]),
                        test=direction(s["l5"], s["l4"]),
                        mechanism=direction(s["l5"], s["no_mech"]),
                        compress=direction(s["l5"], s["compact"]),
                        jargon=direction(s["l5"], s["polish"]),
                        simple=direction(s["l5"], s["l2"]),
                        guard=direction(a["l5"]["publish"], a["foil"]["publish"]),
                    )
                )
        ms = [t for t in curves if t["model"] == m]
        rs = [t["rho"] for t in ms if t["rho"] is not None]
        seq = dict(
            n=len(ms),
            complete=sum(x["complete"] for x in ms),
            defined=len(rs),
            median_rho=mid(rs),
            mean_rho=avg(rs),
            strict=sum(x["strict"] for x in ms),
            **{k: sum(x[k] for x in ms) for k in ("up", "down", "tie", "missing")},
        )
        refs = {
            k: dict(
                proof=sum(t["proof_selected"] for t in split[k]),
                test=sum(t["test_selected"] for t in split[k]),
            )
            for k in ["l5", "wrong"]
        }
        stats[m] = dict(scales=report, order=seq, location=refs)
    cols = [
        "bridge",
        "reverse",
        "error",
        "test",
        "mechanism",
        "compress",
        "jargon",
        "simple",
        "guard",
    ]
    totals = {
        k: {t: counts(x[t] for x in s) for t in cols}
        for k, s in groups(weights, "scheme").items()
    }
    return dict(models=stats, schemes=totals), dict(
        individual=rows, ladder=curves, weights=weights
    )
