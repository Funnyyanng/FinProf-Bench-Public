"""Post-hoc diagnostic baselines and review burden. These do not change frozen trial outputs."""

from collections import Counter
from base7 import MODELS, require
from design7 import (
    F,
    H,
    revision,
    manuscript,
    alternatives,
    insertion,
    wording,
    limit_word,
    given,
)
from probe7 import placebo
from judging import check_condition
from stat7 import contrast, clusters, ratio
from legacy7 import catalogue, head


def stress():
    # Deliberately withhold the edit label and its position from the verifier.
    outcomes = []
    cat = catalogue()
    for i, d in F.items():
        for arm, s, true in [
            ("original", manuscript(i), None),
            ("aligned", revision(i, False), True),
            ("seeded", revision(i, True), False),
            ("equivalent", placebo(i), True),
            (
                "extra_qualifier",
                revision(i, True).replace(
                    insertion(i, 1),
                    insertion(i, 1).replace(wording(d, 1), wording(d, 1) + "（待核）"),
                ),
                False,
            ),
        ]:
            r = check_condition(s, d)
            outcome = "abstain" if r is None else ("pass" if r["ok"] else "refer")
            outcomes.append(
                dict(
                    id=i,
                    arm=arm,
                    expected=true,
                    rule=outcome,
                    header=head(cat[i], s)["gate"],
                    witness=r["x"] if r else "",
                    endpoint=r["computed"] if r else "",
                    relation=d["relation"],
                    target=d["target"],
                    op=limit_word(d),
                )
            )
    return outcomes


def route(singles):
    routes = []
    for i in F:
        for t in (0, 1):
            records = [singles[i, m, t] for m in MODELS]
            cnt = sum(s["valid"] and s["severity"] >= 2 for s in records)
            critical = sum(s["valid"] and s["severity"] >= 3 for s in records)
            invalid = any(not s["valid"] for s in records)
            header = not records[0]["gate"]
            rule = not records[0]["rule_ok"]
            # The evidence rule is used only on the designated controlled statements.
            routes.append(
                dict(
                    id=i,
                    seeded=t,
                    fields=int(header),
                    conditional=int(rule),
                    majority=int(cnt >= 2),
                    any2=int(cnt >= 1),
                    any3=int(critical >= 1),
                    full=int(header or rule or (cnt > 0) or invalid),
                    no_rule=int(header or (cnt > 0) or invalid),
                    strict_evidence=int(
                        header
                        or rule
                        or (cnt > 0)
                        or any(not x["body_ok"] for x in records)
                    ),
                )
            )
    tally = {}
    for m in [
        "fields",
        "conditional",
        "majority",
        "any2",
        "any3",
        "full",
        "no_rule",
        "strict_evidence",
    ]:
        require(all(row[m] in {0, 1} for row in routes), "one alert per article")
        correct = sum(r[m] for r in routes if r["seeded"])
        extra = sum(r[m] for r in routes if not r["seeded"])
        tally[m] = dict(
            hit=correct,
            miss=len(F) - correct,
            extra=extra,
            manual=extra + correct,
            load=ratio(extra + correct, len(routes)),
        )
    return routes, tally


def shortcuts():
    # Designed after seeing the tasks. It illustrates template dependence, not blind generalisation.
    rows = []
    for i in H:
        for k in ["C", "E"]:
            s = given(i, k)
            fragment = s.split("随机分组" if k == "C" else "列出")[0][-4:]
            _, (a, b) = alternatives(i, k)
            rows.append(
                dict(
                    id=i,
                    kind=k,
                    fragment=fragment,
                    hit=int(fragment in a and fragment not in b),
                )
            )
    return rows


def comparison(pairs, trials):
    ix = {(r["kind"], r["method"], r["id"]): r for r in pairs}
    keys = [*H]
    overview = {}
    for k in ("M", "whole"):
        ids = keys if k == "M" else list(F)
        availability = {}
        for m in MODELS:
            t = [trials[i, k, j, m] for i in ids for j in (0, 1)]
            a = Counter(r["vote"] for r in t)
            g = [ix[k, m, i] for i in ids]
            availability[m] = dict(
                a,
                first_same=sum(
                    r["first"] == r["mirror"] and r["first"] != "X" for r in g
                ),
                letter_same=sum(
                    trials[i, k, 0, m]["vote"] == trials[i, k, 1, m]["vote"]
                    and trials[i, k, 0, m]["vote"] in ["A", "B"]
                    for i in ids
                ),
                switches_to_tie=sum(
                    ("T" in (r["first"], r["mirror"])) and r["status"] == "switch"
                    for r in g
                ),
            )
        overview[k] = availability
    success = lambda m: [sum(ix[k, m, i]["hit"] for k in "NMCE") for i in keys]
    overview["comparisons"] = {
        m: contrast(success("all"), success(m), 4)
        for m in [
            "vote",
            "km",
            "ds",
            "q35",
            "no_num",
            "no_boundary",
            "rules",
            "one_rule",
        ]
    }
    overview["rates"] = {
        m: clusters(success(m), 4)
        for m in [
            "all",
            "vote",
            "km",
            "ds",
            "q35",
            "no_num",
            "no_boundary",
            "rules",
            "one_rule",
        ]
    }
    return overview


def extras(pairs, trials, singles):
    route_rows, routing = route(singles)
    schema = stress()
    simple = shortcuts()
    summary = dict(
        operating=routing,
        shortcut_hits=sum(q["hit"] for q in simple),
        coverage={
            a: dict(Counter(d["rule"] for d in schema if d["arm"] == a))
            for a in sorted({d["arm"] for d in schema})
        },
        diagnostic=comparison(pairs, trials),
    )
    require(all(d["header"] for d in schema), "initial check")
    return summary, route_rows, schema, simple


def reasons(singles):
    """Post-hoc AI coding, not expert labels. Verify each positive by a literal context span."""
    from base7 import HERE, table

    labels = table(HERE / "data/corrections.psv", "|")
    anchors = {(z["id"], z["judge"]): z["anchor"] for z in labels}
    require(len(labels) == len(anchors), "duplicate coding")
    rows = []
    for (i, m, t), r in singles.items():
        if not t:
            continue
        a = anchors.get((i, m), "")
        if a:
            require(a in r["why"], "correction changed " + i)
        rows.append(
            dict(
                id=i,
                model=m,
                correction=int(bool(a)),
                span=a,
                quote=r["excerpt"],
                body=r["body_ok"],
                inserted=r["inside"],
                severity=r["severity"],
                why=r["why"],
                expected=wording(F[i]),
                challenge=insertion(i, True),
            )
        )
    require(sum(z["correction"] for z in rows) == len(labels), "unbound label")

    def agg(rs):
        return dict(
            n=len(rs),
            direct=sum(z["correction"] for z in rs),
            with_alert=sum(z["correction"] and z["severity"] >= 2 for z in rs),
            flag_other=sum(not z["correction"] and z["severity"] >= 2 for z in rs),
            located=sum(z["correction"] and z["inserted"] for z in rs),
        )

    return {
        m: agg([z for z in rows if m == "pool" or z["model"] == m])
        for m in ["pool", *MODELS]
    }, rows
