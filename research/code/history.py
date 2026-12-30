"""Version-specific diagnostics. Retain original units instead of pooling dissimilar experiments."""

from collections import Counter, defaultdict
from fractions import Fraction
from itertools import combinations
from core import DATA, need, table
import audit
from dataset import data, population


def rows(name):
    return table(DATA / (name + ".csv"))


def early():
    out = {}
    a = rows("audit3")
    passed = [x for x in a if x["读文复核"] == "pass"]
    out["v3"] = dict(
        total=len(a),
        passed=len(passed),
        credibility=dict(Counter(x["可信度"] for x in passed)),
    )
    roles = data("roles31.json")["rows"]
    need(
        len(roles) == 12
        and all(Counter(z["positive"]) == Counter(z["negative"]) for z in roles),
        "角色变换",
    )
    repeated = rows("swap31")
    groups31 = defaultdict(list)
    for x in repeated:
        if x["edit"] == "over":
            groups31[x["task"]].append(x)
    need(
        len(groups31) == 12 and all(len(x) == 8 for x in groups31.values()), "八次换序"
    )
    out["v31"] = dict(
        same=sum(z["vote"] == "T" for z in repeated if z["edit"] == "same"),
        robust=sum(all(x["correct"] == "1" for x in g) for g in groups31.values()),
        role_hit=sum(x["n"] for x in roles),
        role_all=sum(x["n"] == 4 for x in roles),
    )
    b = [x for x in rows("locator4") if x["variant"] == "logic"]
    out["v4"] = {
        m: sum(int(x["joint"]) for x in b if x["reader"] == m)
        for m in ("q15", "gm1", "q17")
    }
    c = [x for x in rows("locator5") if x["kind"] in ("amount", "logic")]
    out["v5"] = {}
    for arm in ("direct", "proof"):
        group = [x for x in c if x["arm"] == arm]
        out["v5"][arm] = dict(
            n=len(group),
            success=sum(x["pair"] == "True" for x in group),
            by_reader=dict(Counter(x["model"] for x in group if x["pair"] == "True")),
        )
    out["v6"] = dict(exceptions=dict(Counter(x["type"] for x in rows("exceptions6"))))
    v = defaultdict(list)
    for x in rows("contrast6"):
        if x["kind"] == "depth":
            v[x["pool"], x["id"], x["model"]].append(x["result"])
    for p in ("Z", "Y"):
        labels = Counter()
        for (pool, i, m), r in v.items():
            if pool != p:
                continue
            need(len(r) == 2, "历史短稿双序")
            labels[
                ("incomplete" if "" in r else r[0] if r[0] == r[1] else "switch")
            ] += 1
        out["v6"][p] = dict(labels)
    pairs = defaultdict(dict)
    for r in rows("whole7"):
        pairs[r["id"], r["model"]][r["turn"]] = r["relative"]
    b = Counter()
    for z in pairs.values():
        need(len(z) == 2, "旧批漏序")
        a, d = z.values()
        b["invalid" if "X" in (a, d) else a if a == d else "switch"] += 1
    out["v7"] = dict(b)
    return out


def levels():
    current = {(r["id"], r["writer"]): r for r in population()[3]}
    checks = rows("levels8")
    scores = defaultdict(dict)
    for x in checks:
        k = x["id"], x["writer"]
        need(current[k]["sha"] == x["text_sha"], "原稿不是同一份")
        if x["valid"] == "True":
            scores[k][x["model"]] = x
    valid = [(s["q"], s["g"]) for s in scores.values() if len(s) == 2]
    x, y = [Counter(r[j]["level"] for r in valid) for j in range(2)]
    agree = [(u, v) for u, v in valid if u["level"] == v["level"]]
    n = len(valid)
    pe = sum(x[k] * y[k] for k in x) / n**2
    c = Counter()
    for i, ms in population()[1].items():
        for a, b in combinations(sorted(ms), 2):
            if min(len(scores[i, k]) for k in [a, b]) < 2:
                c["missing"] += 1
                continue
            left, right = [
                Fraction(scores[i, a][j]["score"]) - Fraction(scores[i, b][j]["score"])
                for j in ("q", "g")
            ]
            c[
                "tie"
                if not left or not right
                else "agree"
                if left * right > 0
                else "disagree"
            ] += 1
    routing = [x for x in rows("routing") if x["stage"] == "field"]
    for x in routing:
        text = population()[1][x["id"]][x["variant"]]["answer"]
        need(audit.inspect(x["id"], text)["status"] == x["check"], "核验结果改变")
        old = current[x["id"], x["variant"]]
        need(
            str(old["fields"]) == x["qualified"]
            and old["number"] == x["number"]
            and old["option"] == x["option"],
            "指定字段变化",
        )
    cut = [r for r in routing if r["ordinary8"] and not r["current"]]
    route = {
        k: sum(bool(x[k]) for x in routing) for k in ("ordinary8", "demo8", "current")
    }
    route.update(
        lost_pass=sum(x["qualified"] == "True" for x in cut),
        unqualified_with_vote=sum(
            bool(x["current"]) and x["qualified"] == "False" for x in routing
        ),
        removed=dict(Counter(x["check"] for x in cut)),
        checks=dict(Counter(x["check"] for x in routing)),
    )
    pairs = defaultdict(dict)
    for x in rows("shortcuts8"):
        pairs[x["id"]][x["kind"]] = x["hit"] == "True"
    a = rows("contrast8")
    return dict(
        n=n,
        agreement=len(agree),
        same3=sum(u["level"] == "3" for u, v in agree),
        chance=pe,
        kappa=(len(agree) / n - pe) / (1 - pe),
        same_b=sum(u["b_id"] == v["b_id"] and int(u["b_id"]) > 0 for u, v in agree),
        rank=dict(c),
        route=route,
        lexical=sum(x["bridge"] for x in pairs.values()),
        both=sum(x["prior_p"] and x["prior_t"] for x in pairs.values()),
        contrast={
            k: {
                j: sum(int(x["hit"]) for x in a if x["arm"] == k and x["kind"] == j)
                for j in ["bridge", "whole"]
            }
            for k in ("plain", "audit")
        },
    )


def holdout():
    conditions = rows("holdout_conditions")
    pool = data("holdout_cases.json")

    def idx(x):
        return x["id"], x["kind"], int(x["order"]), int(x["state"])

    label = {idx(x): x for x in conditions}
    need(len(label) == len(pool) == 120, "留出条件数")
    same = 0
    for case in pool:
        ref = label[idx(case)]
        need(int(ref["target"]) == case["target"], "候选身份")
        need(
            int(ref["rule"])
            == audit.rule(case["question"], case["sources"], case["texts"]),
            "复算错误",
        )
        a, b = case["texts"]
        same += (
            len(a) == len(b)
            and Counter(a) == Counter(b)
            and Counter(zip(a, a[1:])) == Counter(zip(b, b[1:]))
        )
    cat = rows("holdout_catalog")
    r = rows("holdout_field_checks")
    t = rows("holdout_prose")
    clean = [{k: v.lstrip("'") for k, v in x.items()} for x in cat]
    previous = {(x["id"], x["kind"]): x for x in r}
    rerun = audit.probes(clean)
    need(len(previous) == len(rerun) == 90, "结构测试数量")
    for z in rerun:
        need(
            all(str(v) == previous[z["id"], z["kind"]][k] for k, v in z.items()),
            "输入或结果变化",
        )
    for z in t:
        x = next(q for q in clean if q["id"] == z["id"])
        task = audit.assignment(x)
        text = (
            x["metric"]
            + "="
            + x["value"]
            + x["unit"]
            + "\n判断="
            + task["reference"]["option"]
            + "\n"
            + z["line"]
        )
        need(audit.verify(task, text)["status"] == z["observed"], "另拟语句不符")
    logs = data("holdout_long.json")["rows"]
    files = {z["id"]: z["sha256"] for z in cat}
    need(all(files[z["id"]] == z["source"] for z in logs), "长文来源")
    return dict(
        issuer_count=len({x["issuer"] for x in cat}),
        domains=len({x["domain"] for x in cat}),
        cases=len(pool),
        balanced=same,
        conditions={
            m: {
                k: sum(
                    x[m] == x["target"] for x in conditions if (x["target"] == "2") == b
                )
                for k, b in [("direction", False), ("tie", True)]
            }
            for m in ("first", "length", "lexical", "mention", "rule")
        },
        initial=sum(x["initial_match"] == "True" for x in r),
        repaired=sum(x["match"] == "True" for x in r),
        prose={
            k: sum(x["expected"] == x["flag"] for x in t if x["expected"] == k)
            for k in ("True", "False")
        },
        inserts=sum(x["match"] for x in logs),
        range=[f(x["nonspace"] for x in logs) for f in (min, max)],
        blind_plan=dict(Counter(x["group"] for x in rows("holdout_blind_sampling"))),
    )


def run():
    return dict(**early(), v8=levels(), v81=holdout())
