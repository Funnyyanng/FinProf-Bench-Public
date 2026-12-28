"""Fixed-denominator parsing and scoring. Invalid entries are never silently imputed."""

from audit import *
from control import variants, Z, Y, text
from readers import names, W, DIM, SPEC
from itertools import combinations
from math import fsum
import io


def avg(z):
    v = list(z)
    return round(fsum(v) / len(v), 6) if v else None


def pct(n, d):
    return round(n / d, 6) if d else None


def ci(v):
    v = sorted(v)
    return [round(v[int(q * (len(v) - 1))], 6) for q in (0.025, 0.975)]


def boot(group):
    """Input is one list per source, preserving all model and order results."""
    rng = random.Random(60871)
    units = [(sum(x), len(x)) for x in group]

    def draw():
        a, b = map(sum, zip(*rng.choices(units, k=len(units))))
        return a / b

    return ci([draw() for _ in range(5000)])


def parse_head(i, s):
    r = R[i]
    lines = [x.strip() for x in s.splitlines() if x.strip()]
    v, d = (lines + ["", ""])[:2]
    q = compute(r["expr"])

    def grade(v):
        n = re.fullmatch(
            re.escape(r["metric"])
            + r"=([+-]?[0-9]{1,24}(?:\.[0-9]{1,20})?)"
            + re.escape(r["unit"]),
            v,
        )
        return (
            "missing"
            if not n
            else "right"
            if abs(q - F(n[1])) <= F(1, 200)
            else "wrong"
        )

    def decision(d):
        return (
            "missing"
            if not re.fullmatch(r"判断=[AB]", d)
            else "right"
            if d[-1] == choice(i)
            else "wrong"
        )

    val = grade(v)
    dec = decision(d)
    clean = lambda x: re.sub(
        r"[\s*]",
        "",
        x.replace("＝", "=")
        .replace("个百分点", "百分点")
        .replace("−", "-")
        .replace("％", "%"),
    )
    b = "\n".join(lines[2:])
    n = len(re.findall("[一-鿿]", b))
    return dict(
        metric=v,
        decision=d,
        number=val,
        option=dec,
        gate=val == dec == "right",
        relaxed=grade(clean(v)) == decision(clean(d)) == "right",
        han=n,
        target=850 <= n <= 1100,
        mentions=len(set(re.findall(r"\[S[123]\]", b))),
        body=len(b),
    )


def rows_of(raw, n, cols):
    out = []
    for s in raw.splitlines():
        f = [z.strip() for z in s.split("|")]
        if f[0] == str(n):
            out.append(f)
    return out[0] if len(out) == 1 and len(out[0]) == cols else None


def micro(raw, j, a):
    f = rows_of(raw, j, 3)
    if not f or not f[2]:
        return None, ""
    ok = (
        sorted(f[1]) == list("ABCDE")
        if a == "rank"
        else f[1] in (["S", "C", "U"] if a == "change" else ["A", "B", "T"])
    )
    return (f[1] if ok else None), f[2]


def score(v, w=W):
    if v is None:
        return None
    check(
        len(v) == len(w) == 9 and all(type(k) == int and 0 <= k <= 4 for k in v),
        "dimensions",
    )
    check(min(w) >= 0 and sum(w) > 0, "weights")
    return round(25 * sum(x * y for x, y in zip(v, w)) / sum(w), 6)


def parse_review(raw, j, report):
    fields = rows_of(raw, j, 5)
    invalid = dict(
        valid=False,
        strict=False,
        vector=None,
        severity=None,
        quote="",
        why="",
        offset=-1,
        located=False,
        points=None,
    )
    if not fields:
        return invalid
    _, digits, sev, quote, why = fields
    v = re.sub(r"[\s,，]", "", digits)
    if not (
        re.fullmatch("[0-4]{9}", v) and re.fullmatch("[0-4]", sev) and quote and why
    ):
        return invalid
    vec = list(map(int, v))
    quote = quote.strip('“”"‘’').strip()
    if not quote:
        return invalid
    offset = report.find(quote)
    return dict(
        valid=True,
        strict=digits == v,
        vector=vec,
        severity=int(sev),
        quote=quote,
        why=why,
        offset=offset,
        located=6 <= len(quote) <= 24 and offset >= 0,
        points=score(vec),
    )


def measure(root):
    papers = {}
    reviews = {}
    for i in R:
        for m in [actual(i, k) for k in MODE]:
            r = loadraw("write", m, i, root)
            papers[i, m] = dict(
                id=i,
                author=m,
                split=i[0],
                domain=DOM[i[1]],
                finish=r["finish"],
                **parse_head(i, r["answer"]),
            )
    for m in (*J, "ge"):
        for a, i in matrix("ge" if m == "q35" else m):
            if m == "ge" and not (root / rawfile(m, a, i)).exists():
                continue
            raw = loadraw(a, m, i, root)["answer"]
            for j, w in enumerate(authors(i, a), 1):
                report = loadraw("write", w, i, root)["answer"]
                x = parse_review(raw, j, report)
                reviews[a, i, w, m] = dict(
                    id=i, arm=a, author=w, judge=m, position=j, **x
                )
    for (i, w), z in papers.items():
        rev = [reviews["review", i, w, m] for m in J]
        z["n_valid"] = sum(u["valid"] for u in rev)
        z["mean"] = avg(u["points"] for u in rev if u["valid"])
        z["cross"] = avg(u["points"] for u in rev if u["valid"] and u["judge"] != w)
        z["major"] = any(u["valid"] and u["severity"] >= 3 for u in rev)
        z["flags"] = ",".join(
            k
            for k, active in [
                ("字段", not z["gate"]),
                ("严重", z["major"]),
                ("缺评", z["n_valid"] != 3),
                ("引文", any(u["valid"] and not u["located"] for u in rev)),
                ("截断", z["finish"] == "length"),
            ]
            if active
        )
    return papers, reviews


def rank_stats(perm):
    # perm is the presented labels decoded to intended levels in descending preference.
    check(sorted(perm) == [1, 2, 3, 4, 5], "invalid ranking")
    pairs = sum(perm.index(i) < perm.index(j) for i, j in combinations(range(1, 6), 2))
    return dict(
        tau=round(1 - pairs / 5, 6),
        rho=round(1 - sum((5 - j - k) ** 2 for j, k in enumerate(perm)) / 20, 6),
        up=[int(perm.index(i + 1) < perm.index(i)) for i in range(1, 5)],
        perfect=pairs == 0,
    )


def contrasts(root, models=J):
    z = []
    for m in models:
        for (a, b), g in G.items():
            raw = (
                loadraw(a, m, b, root)["answer"]
                if (root / rawfile(m, a, b)).exists()
                else ""
            )
            for j, (i, k, t, v) in enumerate(g, 1):
                pred, reason = micro(raw, j, a)
                q = dict(
                    model=m,
                    id=i,
                    pool=i[0],
                    kind=k,
                    turn=t,
                    order=v,
                    batch=b,
                    seq=j,
                    pred=pred,
                    reason=reason,
                    valid=pred is not None,
                )
                if a == "pair":
                    y = variants(i, k)
                    u = (
                        None
                        if pred is None
                        else "tie"
                        if pred == "T"
                        else "test"
                        if (pred == "A") == bool(v)
                        else "standard"
                    )
                    q.update(result=u, delta=len(y[1]) - len(y[0]))
                elif a == "rank":
                    order = [v[ord(c) - 65] for c in pred] if pred else None
                    q.update(
                        result=order,
                        **(
                            rank_stats(order)
                            if order
                            else dict(tau=None, rho=None, up=None, perfect=False)
                        ),
                    )
                else:
                    gold = {"base": "S", "flip": "C", "newer": "C", "conflict": "U"}[v]
                    q.update(gold=gold, result=pred == gold)
                z.append(q)
    return z


def resolved(a, b):
    if a is None or b is None:
        return "invalid"
    return a if a == b else "switch"


def groupby(rows, key):
    d = {}
    for r in rows:
        d.setdefault(key(r), []).append(r)
    return d


def pair_result(z):
    pairs = groupby(z, lambda v: (v["id"], v["model"]))
    d = {}
    longer = Counter()
    for key, v in pairs.items():
        check(len(v) == 2 and {r["order"] for r in v} == {0, 1}, "mirror")
        d[key] = resolved(v[0]["result"], v[1]["result"])
        longer[
            (
                "longer"
                if v[0]["delta"] > 0
                else "shorter"
                if v[0]["delta"] < 0
                else "equal",
                d[key],
            )
        ] += 1
    units = groupby(list(d), lambda k: k[0])
    c = Counter(d.values())
    res = {k: c[k] for k in ["test", "standard", "tie", "switch", "invalid"]}
    return dict(
        n=len(pairs),
        **res,
        interval=boot([[int(d[u] == "test") for u in keys] for keys in units.values()]),
        A=sum(r["pred"] == "A" for r in z),
        B=sum(r["pred"] == "B" for r in z),
        test_first=sum(r["result"] == "test" and r["order"] == 1 for r in z),
        test_last=sum(r["result"] == "test" and r["order"] == 0 for r in z),
        length={
            a: [longer[a, "test"], sum(n for (k, _), n in longer.items() if k == a)]
            for a in ["longer", "shorter", "equal"]
        },
    )


def ordinal(z):
    usable = [r for r in z if r["valid"]]
    return dict(
        n=len(z),
        valid=len(usable),
        perfect=sum(r["perfect"] for r in usable),
        tau=avg(r["tau"] for r in usable),
        rho=avg(r["rho"] for r in usable),
        adjacent=[sum(r["up"][i] for r in usable) for i in range(4)],
        best5=sum(r["result"][0] == 5 for r in usable),
    )


def flip(z):
    v = groupby(z, lambda r: (r["id"], r["model"]))
    return dict(
        n=len(v),
        valid=sum(r["valid"] for r in z),
        correct=sum(r["result"] for r in z),
        full=sum(len(t) == 4 and all(r["result"] for r in t) for t in v.values()),
        base_flip=sum(
            all(r["result"] for r in t if r["order"] in ("base", "flip"))
            for t in v.values()
        ),
        two_sources=sum(
            all(r["result"] for r in t if r["order"] in ("newer", "conflict"))
            for t in v.values()
        ),
        each={k: sum(r["result"] for r in z if r["order"] == k) for k in STATES},
    )


def controls(z, models=J):
    out = {}
    for tag in ["pool", *models]:
        rows = [r for r in z if tag == "pool" or tag == r["model"]]
        q = {}
        for k in ("depth", "style", "length", "jargon", "ranking", "state"):
            u = [r for r in rows if r["kind"] == k and r["pool"] == "Z"]
            q[k] = (
                ordinal(u)
                if k == "ranking"
                else flip(u)
                if k == "state"
                else pair_result(u)
            )
        q["transfer"] = pair_result(
            [r for r in rows if r["kind"] == "depth" and r["pool"] == "Y"]
        )
        out[tag] = q
    return out


def csvfile(z):
    f = io.StringIO(newline="")
    fields = list(dict.fromkeys(k for r in z for k in r))
    w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
    w.writeheader()
    for r in z:
        w.writerow(
            {
                k: "'" + v
                if isinstance(v, str) and v.lstrip().startswith(("=", "+", "-", "@"))
                else v
                for k, v in r.items()
            }
        )
    return ("\ufeff" + f.getvalue()).encode()
