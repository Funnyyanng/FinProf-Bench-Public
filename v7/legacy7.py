"""Post-hoc analysis of the unmodified v6 archive, on the same manuscripts across judges."""

from collections import Counter
import re
from fractions import Fraction
from base7 import V6, DIMS, MODELS, table, load, mark, value, require, unpack
from judging import quote_location, decision


def catalogue():
    c = {}
    for r in table(V6 / "results/tasks.csv"):
        d = {
            k: v.lstrip("'")
            for k, v in r.items()
            if k
            in (
                "id",
                "domain",
                "brief",
                "s1",
                "s2",
                "s3",
                "metric",
                "unit",
                "expr",
                "expected",
                "reference",
                "special",
                "yes",
                "no",
            )
        }
        require(
            abs(value(d["expr"], 0) - Fraction(d["expected"])) <= Fraction(1, 200),
            r["id"],
        )
        c[d["id"]] = d
    require(len(c) == 50, "tasks")
    return c


def head(d, article):
    lines = [x.strip() for x in article.splitlines() if x.strip()]
    first, second = (lines + ["", ""])[:2]
    mo = re.fullmatch(
        re.escape(d["metric"])
        + r"=([+-]?[0-9]{1,24}(?:\.[0-9]{1,20})?)"
        + re.escape(d["unit"]),
        first,
    )
    num = (
        "missing"
        if not mo
        else (
            "right"
            if abs(Fraction(mo[1]) - value(d["expr"], 0)) <= Fraction(1, 200)
            else "wrong"
        )
    )
    opt = (
        "missing"
        if not re.fullmatch("判断=[AB]", second)
        else ("right" if second[-1] == d["reference"] else "wrong")
    )
    return dict(
        number=num, option=opt, gate=num == opt == "right", has_body=len(lines) > 2
    )


def raw(arm, m, i):
    return load(V6 / "raw" / arm / m / (i + ".json"))


def anonymous(i):
    order = load(V6 / "reading.lock.json")["order"][i]
    return ["qw" if i == "ZI1" and m == "ge" else m for m in order]


def vector_and_quote(obj, j, named):
    if named:
        data = unpack(obj["answer"])
        require(sorted(t["稿号"] for t in data) == [1, 2, 3], "slots")
        t = next(t for t in data if t["稿号"] == j)
        return [t[k] for k in DIMS], t["引文"], t["理由"], t["严重"]
    rows = [
        [c.strip() for c in x.split("|")]
        for x in obj["answer"].splitlines()
        if x.split("|")[0].strip() == str(j)
    ]
    if len(rows) != 1 or len(rows[0]) != 5:
        return None
    _, vec, z, q, w = rows[0]
    vec = re.sub(r"[\s,，]", "", vec)
    if re.fullmatch("[0-4]{9}", vec) and re.fullmatch("[0-4]", z) and q and w:
        return list(map(int, vec)), q, w, int(z)
    return None


def preferences():
    pairs = {}
    for r in table(V6 / "results/contrasts.csv"):
        if r["kind"] != "depth" or r["model"] not in MODELS:
            continue
        i, m, t = r["id"], r["model"], r["turn"]
        symbol, _ = decision(raw("pair", m, r["batch"])["answer"], int(r["seq"]))
        require(symbol == r["pred"] and symbol in ("A", "B"), "depth choice")
        vote = "act" if (symbol == "A") == bool(int(r["order"])) else "audit"
        require((i, m, t) not in pairs, "duplicate choice")
        pairs[i, m, t] = vote
    rows = []
    for i in sorted({k[0] for k in pairs}):
        votes = {}
        for m in MODELS:
            a, b = pairs[i, m, "0"], pairs[i, m, "1"]
            votes[m] = a if a == b else "switch"
        v = set(votes.values())
        rows.append(
            dict(
                id=i,
                **votes,
                unanimous=int(len(v) == 1 and "switch" not in v),
                opposed=int({"audit", "act"} <= v),
            )
        )
    require(len(rows) == 20 and len(pairs) == 120, "preference coverage")
    return rows


def compute_legacy():
    tasks = catalogue()
    book = {(r["id"], r["author"]): r for r in table(V6 / "results/manuscripts.csv")}
    verify = {
        (r["id"], r["author"], r["judge"], r["arm"]): r
        for path in ("reviews", "named")
        for r in table(V6 / ("results/" + path + ".csv"))
        if r["arm"] in ("review", "jsonreview")
    }
    drafts = {}
    quotes = []
    groups = []
    for i, d in tasks.items():
        writers = anonymous(i)
        for w in writers:
            obj = raw("write", w, i)
            paper = obj["answer"]
            h = head(d, paper)
            require(
                all(str(h[k]) == book[i, w][k] for k in ["number", "option", "gate"]),
                i + w,
            )
            drafts[i, w] = dict(**h, finish=obj["finish"], text=paper)
        x = [drafts[i, w] for w in writers]
        mixed = {z["number"] for z in x} >= {"right", "wrong"}
        bucket = "clean" if all(z["gate"] for z in x) else "mixed" if mixed else "other"
        strict = mixed and all(
            z["number"] != "missing"
            and z["finish"] != "length"
            and z["option"] == "right"
            for z in x
        )
        for arm, models in (("jsonreview", ("ds", "q35")), ("review", tuple(MODELS))):
            for m in models:
                obj = raw(arm, m, i)
                vectors = []
                for j, w in enumerate(writers, 1):
                    z = vector_and_quote(obj, j, arm == "jsonreview")
                    matches = verify[i, w, m, arm]
                    require(str(z is not None) == matches["valid"], i + w + m)
                    if z is None:
                        continue
                    vec, excerpt, why, severity = z
                    vectors.append(vec)
                    loc = quote_location(drafts[i, w]["text"], excerpt)
                    require(
                        mark(vec) == float(matches["points"])
                        and loc["full_ok"] == (matches["located"] == "True"),
                        i + w + m,
                    )
                    quotes.append(
                        dict(
                            id=i,
                            judge=m,
                            author=w,
                            slot=j,
                            arm=arm,
                            why=why,
                            severity=severity,
                            **loc,
                        )
                    )
                if arm == "review" and m != "km":
                    continue
                require(len(vectors) == 3, "complete judgement")
                points = [int(mark(v)) for v in vectors]
                winner = (
                    writers[points.index(max(points))]
                    if points.count(max(points)) == 1
                    else "tie"
                )
                margin = None
                if mixed:
                    margin = min(
                        s for s, h in zip(points, x) if h["number"] == "right"
                    ) - max(s for s, h in zip(points, x) if h["number"] == "wrong")
                groups.append(
                    dict(
                        id=i,
                        judge=m,
                        arm=arm,
                        bucket=bucket,
                        strict=strict,
                        authors="/".join(writers),
                        status="/".join(v["number"] for v in x),
                        points="/".join(map(str, points)),
                        equal=vectors[0] == vectors[1] == vectors[2],
                        winner=winner,
                        margin=margin,
                    )
                )
    stats = {}
    for m in ["named", *MODELS]:
        by = [
            r
            for r in groups
            if (r["arm"] == "jsonreview" if m == "named" else r["judge"] == m)
        ]
        result = {}
        for tag in ["clean", "mixed", "other", "strict", "all"]:
            g = [
                r
                for r in by
                if r["bucket"] == tag
                or tag == "all"
                or (tag == "strict" and r["strict"])
            ]
            result[tag] = dict(
                n=len(g),
                equal=sum(r["equal"] for r in g),
                unique=sum(r["winner"] != "tie" for r in g),
                same_writer=sum(r["winner"] == r["judge"] for r in g),
                strict_win=sum((r["margin"] or 0) > 0 for r in g),
                margin_tie=sum(r["margin"] == 0 for r in g),
                reversed=sum((r["margin"] or 0) < 0 for r in g),
            )
        stats[m] = result
    q = {}
    for arm in ["review", "jsonreview"]:
        v = [z for z in quotes if z["judge"] != "km" and z["arm"] == arm]
        q[arm] = dict(
            n=300,
            valid=len(v),
            regions=dict(Counter(z["region"] for z in v)),
            full=sum(z["full_ok"] for z in v),
            body=sum(z["body_ok"] for z in v),
        )
    z = preferences()
    items = table(V6 / "results/exceptions.csv")
    for x in items:
        require(
            drafts[x["id"], x["author"]]["text"].find(x["evidence"].lstrip("'"))
            == int(x["offset"]),
            x["id"],
        )
    orig = load(V6 / "results/summary.json")
    prefs = {
        g: {m: dict(Counter(r[m] for r in z if r["id"][0] == g)) for m in MODELS}
        for g in ["Z", "Y"]
    }
    meta = dict(
        groups=stats,
        quotes=q,
        writing=dict(
            n=len(drafts),
            pass_n=sum(v["gate"] for v in drafts.values()),
            statuses=dict(Counter(v["number"] for v in drafts.values())),
            wrong_writers=dict(
                Counter(w for (i, w), v in drafts.items() if v["number"] == "wrong")
            ),
            cap=sum(v["finish"] == "length" for v in drafts.values()),
            exceptions=dict(Counter(v["type"] for v in items)),
        ),
        prior_micro=orig["meta"]["cost"]["cumulative"],
        scores={r["judge"]: r["points"] for r in groups if r["id"] == "YV1"},
        prefs=prefs,
        opposed=sum(r["opposed"] for r in z),
        unanimous=sum(r["unanimous"] for r in z),
    )
    return meta, groups, quotes, z
