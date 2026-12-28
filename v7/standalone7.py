"""Same-report comparisons. 'Extra' refers to alerts on control versions, not proven false alarms."""

from base7 import MODELS, WEIGHTS, mark
from design7 import F, SHIFT, writer
from stat7 import ratio, clusters, contrast, wilson


def compare(scores, method="points"):
    if None in scores:
        return "invalid"
    a, b = scores
    if method == "severity":
        a, b = -a, -b
    return "hit" if a > b else "tie" if a == b else "wrong"


def solo_pairs(singles, pairs):
    index = {(r["id"], r["kind"], r["method"]): r for r in pairs}
    rows = []
    for i in F:
        for m in MODELS:
            a, b = (singles[i, m, t] for t in (0, 1))
            va, vb = a["points"], b["points"]
            direct = index[i, "whole", m]["hit"]
            rows.append(
                dict(
                    id=i,
                    model=m,
                    writer=writer(i),
                    change="shift" if i in SHIFT else "equality",
                    score_control=va,
                    score_changed=vb,
                    delta=None if None in (va, vb) else va - vb,
                    grade=compare([va, vb]),
                    sev_control=a["severity"],
                    sev_changed=b["severity"],
                    severity=compare([a["severity"], b["severity"]], "severity"),
                    joint=direct,
                    extract=index[i, "extract", m]["hit"],
                    found=a["inside"],
                    found_changed=b["inside"],
                )
            )
    return rows


def rate_flags(rows, fn):
    a = [r for r in rows if r["seeded"] == 0]
    b = [r for r in rows if r["seeded"] == 1]
    p = sum(fn(r) for r in b)
    u = sum(fn(r) for r in a)
    return dict(
        n=len(a),
        alerts=p,
        miss=len(b) - p,
        extra=u,
        recall=ratio(p, len(b)),
        extra_rate=ratio(u, len(a)),
        load=ratio(p + u, len(rows)),
    )


def sensitivity(singles):
    variants = {
        "default": list(WEIGHTS),
        "equal": [1] * 9,
        "domain0": list(WEIGHTS[:8]) + [0],
        "domain40": [3 * w for w in WEIGHTS[:8]] + [160],
    }
    for j in range(9):
        variants["drop" + str(j + 1)] = [
            0 if k == j else w for k, w in enumerate(WEIGHTS)
        ]
    rates = {}
    for name, w in variants.items():

        def score(i, m):
            ab = [singles[i, m, t] for t in [0, 1]]
            return compare([mark(r["vector"], w) if r["valid"] else None for r in ab])

        rates[name] = sum(score(i, m) == "hit" for i in F for m in MODELS)
    return rates


def standalone(singles, pairs):
    out = {}
    issues = solo_pairs(singles, pairs)
    for m in ["pool", *MODELS, "Y", "Z", "shift", "equality", "no_self"]:

        def ok(t):
            return m in ("pool", t["model"], t["id"][0], t["change"]) or (
                m == "no_self" and t["writer"] != t["model"]
            )

        g = [r for r in issues if ok(r)]
        s = [r for r in singles.values() if ok(r)]

        def flags(sev):
            return rate_flags(s, lambda r: r["valid"] and r["severity"] >= sev)

        n = sum(r["grade"] != "invalid" for r in g)
        a = dict(
            n=len(g),
            complete=n,
            mean_delta=ratio(sum(r["delta"] for r in g if r["delta"] is not None), n),
            invalid=sum(not r["valid"] for r in s),
            body=sum(r["body_ok"] for r in s),
            full=sum(r["full_ok"] for r in s),
            strict_alert=flags(3),
            alert=flags(2),
            inside=rate_flags(s, lambda r: r["inside"]),
            pinpoint=rate_flags(s, lambda r: r["inside"] and r["severity"] >= 2),
            incomplete=rate_flags(s, lambda r: not r["valid"] or r["severity"] >= 2),
            rule=rate_flags(s, lambda r: not r["rule_ok"]),
            severity_hit=sum(r["severity"] == "hit" for r in g),
            joint=sum(r["joint"] for r in g),
            both=sum(r["joint"] and r["grade"] == "hit" for r in g),
            neither=sum(not r["joint"] and r["grade"] != "hit" for r in g),
            **{k: sum(r["grade"] == k for r in g) for k in ["hit", "wrong", "tie"]},
        )
        a.update(
            wilson=wilson(a["hit"], len(g)) if m in MODELS else None,
            valid_rate=ratio(a["hit"], n),
        )
        out[m] = a

    def sum_by(fn):
        return [sum(fn(r) for r in issues if r["id"] == i) for i in F]

    base = sum_by(lambda r: r["grade"] == "hit")
    out["pool"]["ci"] = clusters(base, 3)["ci"]
    out["pool"]["joint_minus_solo"] = contrast(sum_by(lambda r: r["joint"]), base, 3)
    out["pool"]["weights"] = sensitivity(singles)
    out["pool"]["dimension_change"] = [
        sum(
            singles[i, m, 0]["vector"][j] > singles[i, m, 1]["vector"][j]
            for i in F
            for m in MODELS
            if all(singles[i, m, t]["valid"] for t in (0, 1))
        )
        for j in range(9)
    ]
    out["pool"]["budgeted_review"] = {
        "cued": rate_flags(
            list(singles.values()),
            lambda r: not r["rule_ok"] or not r["valid"] or r["severity"] >= 2,
        ),
        "numeric": rate_flags(list(singles.values()), lambda r: not r["gate"]),
    }
    return out, issues
