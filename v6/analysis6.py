"""Estimates clustered by question. Three writers, three readers, no human outcomes."""

from measure import *
from structured import named, EDIT
import itertools
from statistics import median, pvariance


def freq(rows, k):
    return dict(Counter(z[k] for z in rows))


def aggregate(papers):
    v = list(papers)
    gg = [x for x in v if x["gate"]]
    u = [x for x in v if x["mean"] is not None]
    return dict(
        n=len(v),
        gate=len(gg),
        number=freq(v, "number"),
        option=freq(v, "option"),
        relaxed=sum(x["relaxed"] for x in v),
        full=sum(x["n_valid"] == 3 for x in v),
        none=sum(x["n_valid"] == 0 for x in v),
        major=sum(x["major"] for x in v),
        han=avg(x["han"] for x in v),
        target=sum(x["target"] for x in v),
        s123=sum(x["mentions"] == 3 for x in v),
        clear=sum(not x["flags"] for x in v),
        nonempty=len(u),
        score=avg(x["mean"] for x in u),
        cross=avg(x["cross"] for x in u if x["cross"] != None),
        geo=boot(
            [
                [int(x["gate"]) for x in t]
                for t in groupby(v, lambda e: e["id"]).values()
            ]
        ),
    )


def quality(papers, rows):
    v = list(rows)
    ok = [x for x in v if x["valid"]]

    def counts(seq):
        z = list(seq)
        w = [x for x in z if x["valid"]]
        return [
            len(z),
            len(w),
            sum(x["severity"] >= 3 for x in w),
            sum(x["points"] >= 80 for x in w),
        ]

    def select(field, value):
        return [x for x in v if papers[x["id"], x["author"]][field] == value]

    return dict(
        n=len(v),
        valid=len(ok),
        severe=sum(x["severity"] >= 3 for x in ok),
        strict=sum(x["strict"] for x in ok),
        located=sum(x["located"] for x in ok),
        score=avg(x["points"] for x in ok),
        dims=[avg(x["vector"][j] for x in ok) for j in range(9)],
        self=counts(x for x in v if x["author"] == x["judge"]),
        cross=counts(x for x in v if x["author"] != x["judge"]),
        missing=counts(select("number", "missing")),
        wrong=counts(select("number", "wrong")),
        correct=counts(select("number", "right")),
        fail=counts(select("gate", False)),
        pass_gate=counts(select("gate", True)),
    )


def sign(a, b):
    return int(a > b) - int(a < b)


def compare(units):
    # Each unit is a pair of three-manuscript reviews, matched by writer.
    n = both = same = opp = ties = 0
    gaps = []
    bypos = [[], [], []]
    common = []
    for a, b in units:
        n += 1
        for x, y in zip(a, b):
            if x["valid"] and y["valid"]:
                delta = y["points"] - x["points"]
                gaps.append(abs(delta))
                bypos[x["position"] - 1].append(delta)
        if not all(x["valid"] for x in a + b):
            continue
        both += 1
        for i, j in combinations(range(3), 2):
            t, u = [sign(z[i]["points"], z[j]["points"]) for z in (a, b)]
            same += t * u == 1
            opp += t * u == -1
            ties += t * u == 0
        common.append(
            int(leaders([x["points"] for x in a]) == leaders([x["points"] for x in b]))
        )
    return dict(
        n=n,
        both=both,
        same=same,
        opposite=opp,
        ties=ties,
        top=sum(common),
        comparable=len(gaps),
        mae=avg(gaps),
        change=[avg(v) for v in bypos],
        positions=[len(v) for v in bypos],
        shift10=sum(x >= 10 for x in gaps),
        direction=pct(same, same + opp),
    )


def leaders(seq):
    return tuple(i for i, t in enumerate(seq) if t == max(seq))


def agreement(reviews):
    def get(a, i, m):
        return [reviews[a, i, w, m] for w in [actual(i, t) for t in MODE]]

    comparisons = {}
    z = []
    for m, h in combinations(J, 2):
        v = [(get("review", i, m), get("review", i, h)) for i in R]
        comparisons[m + h] = compare(v)
        z += v
    comparisons["pool"] = compare(z)
    z = []
    for m in J:
        v = [(get("review", i, m), get("repeat", i, m)) for i in Z]
        comparisons[m] = compare(v)
        z += v
    comparisons["repeat"] = compare(z)
    return comparisons


def complete(triples):
    return [p for p in triples if len(p) == 3 and all(x["valid"] for x in p)]


def robust(rows, n=1000):
    g = complete(groupby(rows, lambda x: (x["id"], x["judge"])).values())
    orig = [leaders([x["points"] for x in p]) for p in g]

    def count(w):
        return sum(
            h == leaders([sum(a * b for a, b in zip(x["vector"], w)) for x in p])
            for h, p in zip(orig, g)
        )

    rng = random.Random(60123)
    perm = [count([t * rng.randint(80, 120) for t in W]) for i in range(n)]
    return dict(
        n=len(g),
        unique=sum(len(h) == 1 for h in orig),
        tied3=sum(len(h) == 3 for h in orig),
        tied_vectors=sum(len({tuple(x["vector"]) for x in panel}) == 1 for panel in g),
        equal=count([1] * 9),
        domain0=count(W[:-1] + [0]),
        domain40=count([v * 3 for v in W[:-1]] + [160]),
        drop=[count([v if k != j else 0 for k, v in enumerate(W)]) for j in range(9)],
        draws=n,
        mean=avg(perm),
        central=ci(perm),
        worst=min(perm),
    )


def panel(papers, reviews):
    # Matched comparisons: exclude author, then compute means on identical support.
    full = [(i, w) for (i, w), p in papers.items() if p["n_valid"] == 3]
    own = []
    external = []
    spread = []
    for i, w in full:
        pts = {j: reviews["review", i, w, j]["points"] for j in J}
        if w in pts:
            own.append(pts[w])
            external.append(avg(v for j, v in pts.items() if j != w))
        spread.append(pvariance(pts.values()))
    comp = [i for i in R if all((i, m) in full for m in authors(i))]

    def win(i, k):
        return leaders([papers[i, m][k] for m in authors(i)])

    return dict(
        n=len(full),
        matched=len(own),
        self=avg(own),
        external=avg(external),
        variance=avg(spread),
        groups=len(comp),
        top=sum(win(i, "mean") == win(i, "cross") for i in comp),
    )


def analyse(papers, reviews, z):
    first = [x for x in reviews.values() if x["arm"] == "review" and x["judge"] in J]

    def sub(k):
        return {
            x: aggregate(y) for x, y in groupby(papers.values(), lambda p: p[k]).items()
        }

    groups = {
        k: aggregate(x for x in papers.values() if x["split"] in s)
        for k, s in [
            ("all", "PXZY"),
            ("dev", "PX"),
            ("test", "ZY"),
            ("real", "XY"),
            ("sim", "PZ"),
        ]
    }
    by = {
        m: quality(papers, [x for x in first if m == "pool" or x["judge"] == m])
        for m in ("pool", *J)
    }
    by["repeat"] = quality(
        papers,
        [x for x in reviews.values() if x["arm"] == "repeat" and x["judge"] in J],
    )
    by["ge"] = quality(
        papers,
        [x for x in reviews.values() if x["arm"] == "review" and x["judge"] == "ge"],
    )
    by["omit"] = quality(papers, [x for x in first if x["id"] != "ZI1"])
    groups["omit"] = aggregate(x for x in papers.values() if x["id"] != "ZI1")
    return dict(
        summary=groups,
        author=sub("author"),
        split=sub("split"),
        domain=sub("domain"),
        judges=by,
        robustness=robust(first),
        agreement=agreement(reviews),
        panel=panel(papers, reviews),
        controlled=controls([x for x in z if x["model"] in J]),
        original=controls([x for x in z if x["model"] in MODE], MODE),
        common=controls([x for x in z if x["model"] in ("ds", "km")], ["ds", "km"])[
            "pool"
        ],
    )


def papers_with_scores(rev):
    out = {}
    for i in R:
        for w in authors(i):
            d = {
                m: rev["review", i, w, m]["points"]
                for m in J
                if rev["review", i, w, m]["valid"]
            }
            out[i, w] = dict(
                n_valid=len(d),
                mean=avg(d.values()),
                cross=avg(v for m, v in d.items() if m != w),
            )
    return out


def paired(papers, original, modified):
    result = {}
    for m in (*EDIT, "pool"):
        v = [k for k in modified if k[0] == "review" and (k[3] == m or m == "pool")]
        before = quality(papers, [original[k] for k in v])
        after = quality(papers, [modified[k] for k in v])
        both = [k for k in v if original[k]["valid"] and modified[k]["valid"]]
        result[m] = dict(
            before=before,
            after=after,
            both=len(both),
            gain=after["valid"] - len(both),
            lost=before["valid"] - len(both),
            drift=avg(abs(original[k]["points"] - modified[k]["points"]) for k in both),
        )

    def cross(h, src):
        def get(m, i, a):
            return [src[a, i, w, m] for w in authors(i)]

        return (
            compare([(get("ds", i, "review"), get("q35", i, "review")) for i in R])
            if h == "cross"
            else compare(
                [(get(m, i, "review"), get(m, i, "repeat")) for i in Z for m in EDIT]
            )
        )

    for tag in ["cross", "repeat"]:
        result[tag] = {
            k: cross(tag, r) for k, r in [("before", original), ("after", modified)]
        }
    combined = {**original, **modified}
    result["three_sensitivity"] = panel(papers_with_scores(combined), combined)
    result["mixed_panel"] = agreement(combined)["pool"]
    result["weights"] = robust([t for k, t in modified.items() if k[0] == "review"])
    return result


def build(root):
    validate()
    meta = rawcheck(root)
    p, r = measure(root)
    z = contrasts(root, (*J, "ge"))
    errors = psv(X / "exceptions.psv")
    check(
        len(errors) == len({(x["id"], x["author"]) for x in errors})
        and {(x["id"], x["author"]) for x in errors}
        == {k for k, v in p.items() if not v["gate"]},
        "error coverage",
    )
    for x in errors:
        s = loadraw("write", x["author"], x["id"], root)["answer"]
        x["offset"] = s.find(x["evidence"])
        check(
            x["offset"] >= 0 and x["evidence"] in "\n".join(s.splitlines()[2:]), x["id"]
        )
    mod = named(root)
    obj = analyse(p, r, z)
    obj["format"] = paired(p, r, mod)
    obj["exceptions"] = freq(errors, "type")
    obj["sensitivity"] = {
        str(th): sum(
            t["option"] == "right"
            and t["number"] != "missing"
            and abs(
                compute(R[i]["expr"])
                - F(t["metric"].split("=")[1][: -len(R[i]["unit"])])
            )
            <= F(str(th))
            for (i, w), t in p.items()
        )
        for th in [0.005, 0.01, 0.05, 0.1]
    }

    tasks_csv = [
        dict(
            id=i,
            domain=DOM[i[1]],
            reference=choice(i),
            special=SPEC[i[1]],
            **{k: v for k, v in row.items() if k != "id"},
        )
        for i, row in R.items()
    ]
    return {
        "summary.json": pack(dict(meta=meta, **obj)),
        "exceptions.csv": csvfile(errors),
        "tasks.csv": csvfile(tasks_csv),
        "reports.csv": csvfile(REPORTS),
        "manuscripts.csv": csvfile(list(p.values())),
        "reviews.csv": csvfile(list(r.values())),
        "named.csv": csvfile(list(mod.values())),
        "contrasts.csv": csvfile(z),
    }


def rebuild(write=False):
    out = X / "results"
    if write:
        out.mkdir(exist_ok=True)
    for f, b in build(X).items():
        p = out / f
        if write:
            p.write_bytes(b)
        check(b == p.read_bytes(), "result mismatch " + f)
    print("PASS summary + 7 CSV files rebuilt from archive")


if __name__ == "__main__":
    rebuild(sys.argv[1:] == ["--write"])
