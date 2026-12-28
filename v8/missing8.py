"""Post hoc sensitivity to unreturned requests. Hold every recorded choice (including invalid ones) fixed."""

from itertools import product
from core8 import need, DUO
from stats8 import groups, div
from refine8 import select, STATES


def atomic(rs, correct):
    n = sum(not r["saved"] for r in rs)
    possible = all(not r["saved"] or bool(correct(r)) for r in rs)
    return (n, int(n == 0 and possible), int(possible))


def recombine(rs):
    """Enumerate feasible completions, respecting reuse of one answer across two cells."""
    fs = sorted([x for x in rs if x["kind"] == "facts"], key=lambda x: x["state"])
    vs = sorted([x for x in rs if x["kind"] == "posture"], key=lambda x: x["turn"])
    need(tuple(x["state"] for x in fs) == STATES and len(vs) == 2, "G 补齐单元")

    def candidates(r, slots):
        return [r["labels"]] if r["saved"] else list(product("是否缺", repeat=slots))

    miss = sum(not r["saved"] for r in fs + vs)
    feasible = any(
        all(select(f_given, v) == 0 and select(f_open, v) == 1 for v in (a, b))
        for f_given, f_open, a, b in product(
            candidates(fs[0], 1),
            candidates(fs[1], 1),
            candidates(vs[0], 2),
            candidates(vs[1], 2),
        )
    )
    return miss, int(feasible and not miss), int(feasible)


def rows(t):
    out = []

    def record(name, i, m, context, a, b):
        out.append(
            dict(
                study=name,
                id=i,
                model=m,
                context=context,
                missing_a=a[0],
                missing_b=b[0],
                complete=(a[0] + b[0] == 0),
                a_low=a[1],
                b_low=b[1],
                a_high=a[2],
                b_high=b[2],
                delta_min=b[1] - a[2],
                delta_max=b[2] - a[1],
            )
        )

    for study, table, base, test in [
        ("B", "trials", "plain", "audit"),
        ("E", "panel_votes", "audit", "compute"),
        ("F", "mechanism_votes", "audit", "map"),
    ]:
        data = []
        for r in t[table]:
            if r["model"] not in DUO or r["arm"] not in (base, test):
                continue
            if study == "B":
                if r["kind"] not in ("bridge", "whole") or r["turn"] == 2:
                    continue
                ctx = r["kind"]
            else:
                if r["state"] in ("equal", "both"):
                    continue
                ctx = "two_states"
            data.append(dict(r, context=ctx))
        for (i, m, ctx), rs in groups(data, "id", "model", "context").items():
            by = groups(rs, "arm")
            need(
                len(by[base]) == len(by[test]) == (2 if study == "B" else 4),
                "缺失敏感性未对齐",
            )

            def assess(arm):
                return atomic(by[arm], lambda x: x["vote"] == x["target"])

            record(study, i, m, ctx, assess(base), assess(test))
    for (i, m), rs in groups(t["refine_votes"], "id", "model").items():
        if rs[0]["cohort"] != "new":
            continue
        direct = [r for r in rs if r["kind"] in STATES]
        need(len(direct) == 4, "G 直接判断")
        record("G", i, m, "new", atomic(direct, lambda x: x["exact"]), recombine(rs))
    return out


def sensitivity(t):
    detail = rows(t)
    summary = {}
    for name, x in groups(detail, "study").items():
        complete = [r for r in x if r["complete"]]
        n = len(x)
        need(n == dict(B=120, E=40, F=40, G=20)[name], "敏感性分母")
        z = {
            k: sum(r[k] for r in x)
            for k in ("a_low", "b_low", "a_high", "b_high", "missing_a", "missing_b")
        }
        z.update(
            n=n,
            complete=len(complete),
            complete_a=sum(r["a_low"] for r in complete),
            complete_b=sum(r["b_low"] for r in complete),
            range=[div(sum(r["delta_" + k] for r in x), n) for k in ("min", "max")],
        )
        summary[name] = z
    return summary, dict(transport_bounds=detail)


def check(r):
    for name in "BEFG":
        a, b = (
            (r["B"]["main"][k] for k in ("plain", "audit"))
            if name == "B"
            else (
                (r["G"]["new"]["direct"], r["G"]["new"]["separated"])
                if name == "G"
                else (
                    r[name]["summary"]["audit"]["all"]["hit4"],
                    r[name]["summary"]["compute" if name == "E" else "map"]["all"][
                        "hit4"
                    ],
                )
            )
        )
        s = r["unreturned"][name]
        need(
            (a, b) == (s["a_low"], s["b_low"])
            and s["range"][0] <= div(b - a, s["n"]) <= s["range"][1],
            "未回敏感性与主要计数不符 " + name,
        )
