"""An independent counting path. Reads JSON and CSV directly, imports no project module."""

import csv
import hashlib
import itertools
import json
from decimal import Decimal as D
from pathlib import Path
import re
from collections import Counter, defaultdict

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
RESULTS = ROOT / "results"
MODELS = ("q", "g")
INSTITUTIONS = "YC1 YI1 YM1 XF2 YS1 YV1 XU1 XD1 XQ1 XA1".split()
CASES = [prefix + c + "1" for prefix in "PZ" for c in "CIMFSVUDQA"] + INSTITUTIONS
WIGGLE = D("0.005")
# Independent affine coefficients: intercept and slope of each investigation.
AFFINE = {
    "HC": ("98", ".8", "98", ".5"),
    "LC": ("-7", "1", "-4.5", ".75"),
    "HI": ("46", ".75", "46", ".5"),
    "LI": ("-1", ".8", "5", ".5"),
    "HM": ("4.6", ".5", "4.6", ".4"),
    "LM": ("1.3", ".2", "1.55", ".15"),
    "HF": ("65", ".6", "65", ".5"),
    "LF": ("110", "1", "112", ".8"),
    "HS": ("13", ".6", "13", ".5"),
    "LS": ("-4", "1", "-1", ".5"),
    "HV": ("-40", ".75", "-40", ".5"),
    "LV": ("72", ".8", "90", ".5"),
    "HU": (".4", ".7", ".4", ".5"),
    "LU": ("4.5", ".09", "6", ".06"),
    "HD": ("6", "-.08", "6", "-.07"),
    "LD": ("-5", ".10", "-3", ".08"),
    "HQ": ("1.5", "-.03", "1.5", "-.025"),
    "LQ": ("-1.2", ".6", "-.4", ".4"),
    "HA": ("-6", ".75", "-6", ".5"),
    "LA": ("-8", ".8", "-2", ".5"),
}


def test(ok, label):
    if not ok:
        raise ValueError("独立复核异常 " + str(label))


def load(f):
    return json.loads(f.read_bytes())


def read(f, sep=","):
    with f.open(encoding="utf-8-sig", newline="") as h:
        return list(csv.DictReader(h, delimiter=sep))


def decimal(s):
    return D(s.lstrip("'").replace("−", "-"))


def evaluate(s):
    # Decimal recursive descent, independent of the Fraction/AST implementation.
    text = s.replace(" ", "").lstrip("'")
    tokens = re.findall(r"\d+(?:\.\d+)?|[()+*/\-]", text)
    test("".join(tokens) == text and len(text) <= 180, "算式字符")
    cursor = iter(tokens + ["!"])
    t = next(cursor)

    def take():
        nonlocal t
        out = t
        t = next(cursor)
        return out

    def sub(level=0):
        if level == 2:
            if t in ("+", "-"):
                sign = take()
                return (1 if sign == "+" else -1) * sub(2)
            if t == "(":
                take()
                v = sub()
                test(take() == ")", "括号")
                return v
            return decimal(take())
        v = sub(level + 1)
        while t in (("+", "-"), ("*", "/"))[level]:
            op = take()
            right = sub(level + 1)
            if op == "+":
                v += right
            if op == "-":
                v -= right
            if op == "*":
                v *= right
            if op == "/":
                v /= right
        return v

    val = sub()
    test(t == "!", "非法尾项")
    return val


def reverse(i, ids, salt):
    def key(s):
        return hashlib.sha256(("8122701/" + salt + "/" + s).encode()).hexdigest()

    return sorted(ids, key=key).index(i) % 2


def answer(stage, model, key):
    path = ROOT / "raw" / stage / model / (key + ".json")
    if not path.exists():
        return {}
    value = load(path)
    s = value["answer"].strip()
    if s.startswith("~~~"):
        return {}
    if s.startswith("\x60" * 3) and s.endswith("\x60" * 3):
        s = re.sub("^json", "", s[3:-3], flags=re.I).strip()

    def once(entries):
        result = dict(entries)
        if len(result) != len(entries):
            raise ValueError()
        return result

    try:
        out = json.loads(s, object_pairs_hook=once)
        return out if isinstance(out, dict) else {}
    except ValueError:
        return {}


def choice(stage, m, key, flip, arm):
    d = answer(stage, m, key)
    base = {"pick", "line", "why"}
    permitted = base | (
        {"map": {"dead", "u", "v"}, "compute": {"u", "v"}}.get(arm, set())
    )
    if set(d) not in (base, permitted):
        return 4
    if (
        type(d["line"]) != int
        or not isinstance(d["why"], str)
        or not 4 <= len(d["why"].strip()) <= 240
    ):
        return 4
    p = d["pick"]
    if p in ("甲", "乙"):
        return int((p == "乙") != bool(flip))
    return 2 if p == "平" else 3 if p == "疑" else 4


def calculations(out):
    # Manually rearranged checks. Integer ratios preserve the exact scale.
    known = [
        108,
        4,
        9,
        10,
        D(".5"),
        95,
        D("-.2"),
        60,
        D(".2"),
        45,
        1450,
        D("8.16"),
        D(300) / 105,
        2,
        D(".54"),
        D(560) / 11,
        2,
        D("1.25"),
        D("-.6"),
        2,
        D(7460) / 8939,
        D(".855"),
        D("7.71"),
        D(122600) / 12226,
        D(".97"),
        D(7400) / 1254,
        140,
        D(411) / 193,
        D(".63"),
        D("46.75"),
    ]
    cards = read(out / "cases.csv")
    test(len(cards) == 30, "构造题数量")
    for c in cards:
        i = c["id"]
        v = evaluate(c["formula"])
        test(abs(v - known[CASES.index(i)]) < D("1e-22"), i + " 变式")
        test(abs(decimal(c["result"]) - v) <= WIGGLE < abs(decimal(c["error"]) - v), i)
        test(
            len(c["useful"]) == len(c["control"]) == int(c["target_chars"]), i + " 等长"
        )
    c = read(DATA / "transfer.psv", "|")
    test(
        len(c) == 20
        and all(abs(evaluate(t["expr"]) - decimal(t["value"])) <= WIGGLE for t in c),
        "C 组公式",
    )
    computed = {}
    for row in read(DATA / "panel.psv", "|"):
        i = row["id"]
        a, b, c, d = map(D, AFFINE[i])
        initial = D(row["baseline"])
        threshold = D(row["target"])
        op = row["op"]

        def event(v):
            return {
                ">=": v >= threshold,
                ">": v > threshold,
                "<": v < threshold,
                "<=": v <= threshold,
            }[op]

        h, l, t = map(D, [row["hi"], row["lo"], row[row["tie"]]])
        for name, (x, y) in zip(("west", "east", "equal"), [(h, l), (l, h), (t, t)]):
            xx, yy = a + b * x, c + d * y
            test(
                xx == evaluate(row["exprx"].replace("x", str(x)))
                and yy == evaluate(row["expry"].replace("x", str(y))),
                i + " 情境式",
            )
            verdict = 2 if event(xx) == event(yy) else int(event(xx) == event(initial))
            computed[i, name] = (verdict, xx, yy)
    test(len(computed) == 60, "E 情境数")
    for row in read(out / "panel_votes.csv"):
        expected = computed[row["id"], row["state"]]
        test(
            (int(row["target"]), decimal(row["ref_x"]), decimal(row["ref_y"]))
            == expected,
            "E 效果复算",
        )
    return computed


def originals(out, s):
    v6 = ROOT.parent / "v6"
    tasks = {r["id"]: r for r in read(v6 / "results/tasks.csv")}
    passes = 0
    for p in sorted((v6 / "raw/write").glob("*/*.json")):
        answer_text = load(p)["answer"]
        t = tasks[p.stem]
        x, y = (
            [line.strip() for line in answer_text.splitlines() if line.strip()]
            + ["", ""]
        )[:2]
        expected = evaluate(t["expr"])
        test(abs(expected - decimal(t["expected"])) <= WIGGLE, p.stem)
        hit = re.fullmatch(
            re.escape(t["metric"])
            + r"=([-+]?[0-9]+(?:\.[0-9]+)?)"
            + re.escape(t["unit"]),
            x,
        )
        if (
            hit
            and abs(D(hit[1]) - expected) <= WIGGLE
            and y == "判断=" + t["reference"]
        ):
            passes += 1
    test(passes == s["A"]["passed"], "A 原稿指定字段")
    profiles = read(out / "natural.csv")
    test(len(profiles) == 330, "A 评阅次数")
    same = match = joint = same_and_match = 0
    seen = defaultdict(dict)
    for r in profiles:
        m = r["model"]
        if r["valid"] != "True":
            continue
        a = answer("field", m, r["key"])
        x = [a["r"][d] for d in "机制 推理 证据 洞察 批判 决策".split()]
        score = (3 * sum(x) + x[0] + x[3]) * 5 / 4
        test(score == float(r["score"]), "六维原始分")
        mech, logic, ev, gain, risk, decision = x
        tier = 1
        if logic and ev and (gain or mech or decision):
            tier = 2
        if logic >= 2 and ev >= 2 and gain >= 2 and (mech >= 2 or risk >= 2):
            tier = 3
        if (
            logic >= 3
            and ev >= 3
            and gain >= 3
            and decision >= 2
            and (mech >= 3 or risk >= 3)
        ):
            tier = 4
        if all(v >= 3 for v in x) and 4 in (risk, logic) and 4 in (decision, gain):
            tier = 5
        test(int(r["level"]) == tier, "联合档位")
        seen[r["key"]][m] = (tier, a["b"] if r["b_text"] else None)
    for z in seen.values():
        if {"q", "g"} <= z.keys():
            joint += 1
            same += int(z["q"][0] == z["g"][0])
            match += int(z["q"][1] is not None and z["q"][1] == z["g"][1])
            same_and_match += int(z["q"] == z["g"] and z["q"][1] is not None)
    location = read(out / "location.csv")
    test(
        len(location) == 150
        and same_and_match
        == sum(r["same_level"] == r["same_b"] == "True" for r in location),
        "A 同档且引用同一句推论",
    )
    test(
        (joint, same, match)
        == (
            s["A"]["measure"]["joint"],
            s["A"]["measure"]["level"]["same"],
            s["robustness"]["full"]["same_b"],
        ),
        "A 评阅相符",
    )


def evidence_lines(out, s):
    """Match both raw line numbers against the edited sentence, not just the verdict."""
    cards = {r["id"]: r for r in read(out / "cases.csv")}
    changes = {
        (r["id"], r["kind"]): json.loads(r["lines"])[0]
        for r in read(out / "revision_windows.csv")
        if r["sample"] == "B" and r["kind"] in ("bridge", "whole")
    }
    quotes = {(r["model"], r["key"]): r["quote"] for r in read(out / "trials.csv")}
    counts = Counter()
    for i, kind in itertools.product(CASES, ("bridge", "whole")):
        flip = reverse(i, CASES, "left-" + kind)
        changed = changes[i, kind]
        test(len(changed) == 1, "B 唯一改句")
        approaches = MODELS + (("k",) if i in INSTITUTIONS else ())
        for model, arm in itertools.product(approaches, ("plain", "audit")):
            both = True
            for j in (0, 1):
                key = f"{i}-{kind}-{arm}-{j}"
                vote = choice("contrast", model, key, flip != j, arm)
                raw = answer("contrast", model, key)
                points = vote == 0 and raw.get("line") == changed[0]
                if points:
                    test(quotes[model, key] == cards[i]["useful"], "B 替换句原文")
                both &= points
            if model in MODELS:
                counts[arm] += both
            if i in INSTITUTIONS:
                counts[arm, model] += both
    for arm in ("plain", "audit"):
        test(counts[arm] == s["B"]["arms"][arm]["all"]["with_line"], "B 双序引句")
        for model in ("q", "g", "k"):
            test(
                counts[arm, model] == s["B"]["supplement"][model][arm]["with_line"],
                "B 同题双序引句 " + model,
            )


def main_contrast(s):
    raw = defaultdict(list)
    deltas = Counter()
    differences = Counter()
    for i in CASES:
        for model, kind in itertools.product(MODELS, ["bridge", "whole"]):
            flip = reverse(i, CASES, "left-" + kind)
            z = []
            for a in ("plain", "audit"):
                picks = [
                    choice(
                        "contrast", model, "-".join([i, kind, a, str(j)]), flip != j, a
                    )
                    for j in range(2)
                ]
                hit = int(picks == [0, 0])
                raw[a].append(hit)
                z.append(hit)
            deltas[i[1]] += z[1] - z[0]
            differences[z[1] - z[0]] += 1
    v = s["B"]["main"]
    test(
        v["n"] == 120
        and len(deltas) == 10
        and all(sum(xs) == v[a] for a, xs in raw.items()),
        "B 主比较",
    )
    test(
        (v["improved"], v["regressed"]) == (differences[1], differences[-1]),
        "B 改善与退步",
    )
    test(round(sum(deltas.values()) / 120, 6) == v["delta"], "B 变化")
    obs = abs(sum(deltas.values()))
    extreme = sum(
        abs(sum(k * sign for k, sign in zip(deltas.values(), combo))) >= obs
        for combo in itertools.product((-1, 1), repeat=10)
    )
    test(v["flip_p"] == extreme / 1024, "B 符号检验")


def cross_sets(s, computed):
    designs = [
        (
            "transfer",
            "C",
            ["given", "open"],
            ["plain", "audit", "challenge"],
            [r["id"] for r in read(DATA / "transfer.psv", "|")],
        ),
        (
            "panel",
            "E",
            ["west", "east", "equal"],
            ["plain", "audit", "compute"],
            list(AFFINE),
        ),
        (
            "audit",
            "F",
            ["left", "right", "both"],
            ["plain", "audit", "map"],
            [r["id"] for r in read(DATA / "paths.psv", "|")],
        ),
    ]
    for stage, label, names, arms, ids in designs:
        for arm in arms:
            total = Counter()
            for i in ids:
                if label == "C":
                    first = reverse(
                        i, [k for k in ids if i[0] == k[0]], "transfer-order"
                    )
                else:
                    first = reverse(
                        i, ids, {"E": "audit-first", "F": "text-order"}[label]
                    )
                for model in MODELS:
                    flags = []
                    for n, state in enumerate(names):
                        expected = computed[i, state][0] if label == "E" else n
                        picks = [
                            choice(
                                stage,
                                model,
                                "-".join((i, state, arm, str(j))),
                                first != j,
                                arm,
                            )
                            for j in range(2)
                        ]
                        flags.append(picks == [expected, expected])
                    total["strict"] += int(all(flags[:2]))
                    total["all"] += int(all(flags))
            if label == "C":
                test(
                    s[label]["results"][arm]["adapt"] == total["strict"],
                    label + " 四轮",
                )
            else:
                z = s[label]["summary"][arm]["all"]
                test(
                    (z["hit4"], z["hit6"]) == (total["strict"], total["all"]),
                    label + " 四轮与六轮",
                )


def excerpts(out, s):
    truth = {
        r["key"]: set() if r["yes"] == "-" else set(map(int, r["yes"].split(",")))
        for r in read(DATA / "adjudication.psv", "|")
    }
    lines = read(out / "claims.csv")
    test(len(lines) == 143 and len(truth) == 67, "D 分母")
    items = defaultdict(set)
    for row in lines:
        items[row["key"]].add(int(row["line"]))
        test(
            (int(row["line"]) in truth[row["key"]]) == (row["positive"] == "True"),
            "D 内部编码",
        )
    tally = defaultdict(Counter)
    for key, candidates in items.items():
        pred = []
        for model in MODELS:
            a = answer("probe", model, key)
            xs = a.get("lines")
            ok = (
                set(a) == {"lines", "why"}
                and type(xs) == list
                and all(type(n) == int for n in xs)
                and set(xs) <= candidates
                and len(set(xs)) == len(xs)
                and type(a["why"]) == str
                and 4 <= len(a["why"].strip()) <= 240
            )
            pred.append(set(xs) if ok else set())
        for method, result in [
            ("q", pred[0]),
            ("g", pred[1]),
            ("both", pred[0] & pred[1]),
            ("either", pred[0] | pred[1]),
            ("any", candidates),
        ]:
            for n in candidates:
                actual = n in truth[key]
                name = (
                    ("tp" if actual else "fp")
                    if n in result
                    else ("fn" if actual else "tn")
                )
                tally[method][name] += 1
    for k, c in tally.items():
        v = s["D"]["sentences"][k]
        test(all(v[j] == c[j] for j in ("tp", "fp", "fn", "tn")), k + " 混淆矩阵")


def separate(s):
    # Only count the ten new institutions here. The C comparator is checked in cross_sets.
    items = read(DATA / "holdout.psv", "|")
    ids = [r["id"] for r in items]
    totals = Counter()

    def stance(output, roles):
        keys = "ab" if roles else ("answer",)
        if (
            set(output) != {*keys, "why"}
            or type(output["why"]) != str
            or not 4 <= len(output["why"].strip()) <= 240
        ):
            return []
        x = [output[k] for k in keys]
        if not all(z in ("是", "否", "缺", "疑") for z in x):
            return []
        return x

    for item in items:
        i = item["id"]
        status = item["answer"]
        threshold = D(item["bound"])

        def event(val):
            return {
                "<=": val <= threshold,
                ">": val > threshold,
                ">=": val >= threshold,
            }[item["op"]]

        test(
            event(evaluate(item["expr"])) == (status == "是")
            and event(evaluate(item["counter"])) != (status == "是"),
            i + " 可翻转反例",
        )
        flip = reverse(i, ids, "holdout-order")
        for m in MODELS:
            good = True
            combined = True
            exact = True
            for slot, t in enumerate(("given", "open")):
                fact = stance(answer("refine", m, i + "-facts-" + t), False)
                exact = exact and fact == [[status, "缺"][slot]]
                for j in range(2):
                    reversed_order = flip != j
                    vote = choice(
                        "refine",
                        m,
                        i + "-direct-" + t + "-" + str(j),
                        reversed_order,
                        "audit",
                    )
                    good = good and vote == slot
                    p = stance(answer("refine", m, i + "-posture-" + str(j)), True)
                    if reversed_order:
                        p.reverse()
                    exact = exact and p == [status, "缺"]
                    combined = (
                        combined
                        and bool(fact)
                        and len(p) == 2
                        and "疑" not in p
                        and p[0] != p[1]
                        and p[slot] == fact[0]
                    )
            totals["direct"] += int(good)
            totals["separated"] += int(combined)
            totals["strict"] += int(exact)
    test(
        all(totals[n] == s["G"]["new"][n] for n in ("direct", "separated", "strict")),
        "十家补充机构",
    )


def internals(out, s, computed):
    """Reconstruct decisions from the original reported amounts and qualitative signatures."""
    keys = {
        (r["study"], r["model"], r["key"]): r for r in read(out / "decision_checks.csv")
    }
    test(len(keys) == 480, "条件判读全量分母")
    amounts = {v["id"]: v for v in read(DATA / "panel.psv", "|")}
    paths = {v["id"]: v for v in read(DATA / "paths.psv", "|")}
    ids = sorted(
        paths,
        key=lambda k: hashlib.sha256(
            ("8122701/three-hypotheses/" + k).encode()
        ).digest(),
    )
    perms = list(itertools.permutations((1, 2, 3)))
    supplemental = 0
    for label, domain, stage, states, arm, salt in [
        ("E", amounts, "panel", ("west", "east", "equal"), "compute", "audit-first"),
        ("F", paths, "audit", ("left", "right", "both"), "map", "text-order"),
    ]:
        totals = Counter()
        for i, o in domain.items():
            perm = perms[ids.index(i) % 6] if label == "F" else ()
            models = ["q", "g"]
            if label == "E" and i in "HC LI HM LF HS LV HU LD HQ LA".split():
                models.append("k")
            for m in models:
                all_ok = True
                for condition, t in enumerate(states):
                    for j in (0, 1):
                        flip = reverse(i, domain, salt) != j
                        key = f"{i}-{t}-{arm}-{j}"
                        d = answer(stage, m, key)
                        vote = choice(stage, m, key, flip, arm)
                        seq = [d.get("u"), d.get("v")][:: -1 if flip else 1]
                        if label == "E":
                            goal, x, y = computed[i, t]
                            ref = [x, y]
                            threshold = D(o["target"])

                            def event(z):
                                return {
                                    "<": z < threshold,
                                    "<=": z <= threshold,
                                    ">": z > threshold,
                                    ">=": z >= threshold,
                                }[o["op"]]

                            ready = vote != 4 and all(
                                type(v) in (float, int, str)
                                and re.fullmatch(
                                    r"[+-]?[0-9]{1,24}(\.[0-9]{1,20})?", str(v)
                                )
                                for v in seq
                            )
                            obs = [D(str(v)) for v in seq] if ready else []
                            exact = obs == ref
                            weak = [event(z) for z in obs] == [event(z) for z in ref]
                        else:
                            signals = []
                            for path, mark in enumerate(o["signs"], 1):
                                active = "1" if mark == "+" else "0"
                                inactive = "0" if mark == "+" else "1"
                                signals.append(
                                    "".join(
                                        active if x == path else inactive for x in perm
                                    )
                                )
                            drop = perm.index([2, 1, 3][condition])

                            def resolve(z):
                                return [
                                    len(set(v[:drop] + v[drop + 1 :])) > 1 for v in z
                                ]

                            ref = resolve(signals)
                            goal = ref.index(True) if sum(ref) == 1 else 2
                            test(goal == condition, "F 独立题面推导 " + i)
                            dead = d.get("dead")
                            ready = (
                                set(d) == {"dead", "u", "v", "why", "pick", "line"}
                                and type(dead) == int
                                and dead == drop + 1
                                and all(
                                    type(v) == str and re.fullmatch("[01]{3}", v)
                                    for v in seq
                                )
                            )
                            exact = ready and seq == signals
                            weak = ready and resolve(seq) == ref
                        hit = vote == goal
                        all_ok = all_ok and hit and exact
                        if m != "k":
                            check = keys[label, m, key]
                            indicators = {
                                "correct": hit,
                                "exact": exact,
                                "verified": hit and exact,
                                "functional": weak,
                                "weaker_verified": hit and weak,
                            }
                            for name, val in indicators.items():
                                test(
                                    check[name] == str(val),
                                    "中间量 " + key + " " + name,
                                )
                                totals[name] += int(val)
                if m == "k":
                    supplemental += all_ok
        test(
            all(s["resolution"][label]["all"][k] == n for k, n in totals.items()),
            label + " 单次中间量",
        )
    test(supplemental == s["E"]["supplement"]["k"]["compute"]["verified6"], "K 子集")


def textual_anchors(s):
    """Stop rather than silently reuse narrative claims if the underlying observations change."""
    a = s["A"]
    d = s["D"]
    expected = [
        (s["collection"]["planned"], 6364),
        (s["collection"]["human_returns"], 0),
        (a["authors"], dict(ds=50, km=50, ge=49, qw=1)),
        ([a[k] for k in ("n", "passed", "truncated")], [150, 125, 3]),
        ([a["measure"][k] for k in ("joint", "provisional")], [135, 98]),
        (
            [
                a["ranking"][k][c]
                for k in ("all", "ready")
                for c in ("same", "opposite")
            ],
            [36, 44, 22, 22],
        ),
        (
            [
                a["triples"][k][c]
                for k in ("legacy", "depth")
                for c in ("n", "complete", "same_vector")
            ],
            [54, 54, 46, 54, 45, 3],
        ),
        ([s["sources"][k] for k in ("n", "A_names", "C_names")], [101, 28, 10]),
        (
            [s["B"]["main"][k] for k in ("n", "plain", "audit", "flip_p")],
            [120, 12, 6, 0.125],
        ),
        (
            [
                s["B"]["retest"][k][j]
                for k in ("plain", "audit")
                for j in ("repeat_valid", "switch_valid")
            ],
            [0, 48, 0, 49],
        ),
        ([s["B"]["arms"]["audit"]["route"][k] for k in ("n", "selected")], [60, 0]),
        (
            [
                s["baseline"]["B"]["lexical"][k]
                for k in ("bridge", "whole", "prior_cross")
            ],
            [29, 29, 0],
        ),
        (
            [s["C"]["results"]["challenge"][k] for k in ("a", "b", "fixed1")],
            [2, 15, 10],
        ),
        (
            [d["sentences"]["both"][k] for k in ("tp", "fp", "fn", "tn")],
            [59, 9, 42, 33],
        ),
        (
            [
                s["referral"]["all"]["sent_for_review"],
                s["referral"]["omit_XS2"]["sent_for_review"],
            ],
            [2, 0],
        ),
        (
            [
                s["E"]["summary"][k]["all"]["hit4"]
                for k in ("plain", "audit", "compute")
            ],
            [0, 0, 0],
        ),
        (
            [
                s["resolution"]["E"]["all"][k]
                for k in ("n", "correct", "verified", "weaker_verified")
            ],
            [240, 92, 2, 26],
        ),
        ([s["G"]["new"][k] for k in ("direct", "separated", "stance_all")], [0, 0, 0]),
        (
            [s["E"]["supplement"]["k"]["compute"][k] for k in ("n", "verified6")],
            [10, 10],
        ),
    ]
    for j, (measured, shown) in enumerate(expected, 1):
        test(measured == shown, "报告文字证据 " + str(j))
    for v, expected in [
        ((D(1475) / 1254 - 1) * 100, "17.62"),
        ((D(1475) / 1270 - 1) * 100, "16.14"),
        ((1 - D(1254) / 1475) * 100, "14.98"),
        ((1 - D(1475) * D(".8") / 1254) * 100, "5.90"),
        (D(14000) / 1453, "9.64"),
        (D(15600) / 1468, "10.63"),
        (D(15000) / 1453, "10.32"),
        (D(14600) / 1468, "9.95"),
        (D(130300) / 67397, "1.93"),
        (D(154900) / 67397, "2.30"),
    ]:
        test(v.quantize(D(".01")) == D(expected), "报告例题 " + expected)


def run(out=RESULTS):
    s = load(out / "summary.json")
    textual_anchors(s)
    computed = calculations(out)
    originals(out, s)
    main_contrast(s)
    evidence_lines(out, s)
    cross_sets(s, computed)
    internals(out, s, computed)
    excerpts(out, s)
    separate(s)
    calls = list((ROOT / "raw").glob("*/*/*.json"))
    test(len(calls) == s["collection"]["saved"], "原答文件数")
    r = read(out / "receipts.csv")
    test(
        len(r) == 6364 and sum(t["saved"] == "True" for t in r) == len(calls),
        "响应清单计数",
    )
    print("PASS  独立计数已核验 A 至 G 核心结果、B 组符号检验与情境参考式。")


if __name__ == "__main__":
    run()
