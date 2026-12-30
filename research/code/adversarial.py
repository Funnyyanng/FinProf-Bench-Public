"""Closed answers and deliberate perturbations. Never impute the max judge's behavior."""

from collections import defaultdict
from core import DATA, table, need
from dataset import data, all_jobs
from rules import score_full, score_reverse, score_error, parse, signs, refs, edits
from controlled import (
    passage,
    extract,
    literal,
    compute,
    choose,
    amount,
    check_quote,
    verdict,
)
from evidence import groups

CODES = ("ds", "km")


def controls(jobs, records):
    out = []
    for j in jobs:
        if j["stage"] != "full" or j["kind"] == "natural":
            continue
        x = score_full(j, parse(records[j["key"]]), "d")
        out.append(
            dict(id=j["id"], order=j["order"], code=j["code"], kind=j["kind"], **x)
        )
    totals = {}
    for code in CODES:
        rows = [r for r in out if r["code"] == code]
        dupl = [x for x in rows if x["kind"] == "duplicate"]
        miss = groups([x for x in rows if x["kind"] == "missing"], "id")
        need(
            len(dupl) == len(miss) == 10 and all(len(g) == 2 for g in miss.values()),
            "控制题",
        )
        totals[code] = dict(
            tie=sum(x["accepted"] == "tie" for x in dupl),
            missing=sum(
                all(x["accepted"] == "insufficient" for x in g) for g in miss.values()
            ),
        )
    return totals, out


def reversal(jobs, records):
    readings = {
        (j["code"], j["id"], j["order"]): j for j in jobs if j["stage"] == "extract"
    }
    rows = []

    def add(j, method, z):
        rows.append(
            dict(id=j["id"], order=j["order"], kind=j["kind"], method=method, **z)
        )

    for j in jobs:
        if j["stage"] not in ("reverse", "longer"):
            continue
        obj = parse(records[j["key"]])
        add(j, j["stage"] + "_" + j["code"], score_reverse(j, obj))
        if j["code"] != "ds" or j["stage"] != "reverse":
            continue
        text = j["body"]["messages"][1]["content"]
        calc = compute(text)
        lines, names, _ = passage(text)
        answer = refs()[j["ref"]]
        computed = [
            list(r["options"])[0] if len(r["options"]) == 1 else 0 for r in calc
        ]
        need(computed == signs(answer), "观察方向与参考不符")
        for code in (*CODES, "phrase_rule"):
            if code == "phrase_rule":
                values = literal(text)
            else:
                m = readings[code, j["id"], j["order"]]
                need(
                    m["body"]["messages"][1]["content"].splitlines()[:-1]
                    == lines + ["指标顺序：" + "、".join(names)],
                    "抽取题面不一致",
                )
                values = extract(records[m["key"]], text)
            vote = choose(values, calc)
            add(
                j,
                "assist_" + code,
                dict(
                    vote=vote,
                    truth=answer["expected"],
                    correct=vote == answer["expected"],
                    signs=computed,
                    forecasts=values,
                ),
            )
    grouped = []
    totals = {}
    for method, g in groups(rows, "method").items():
        for i, cases in groups(g, "id").items():
            need(
                len({(r["kind"], r["order"]) for r in cases}) == len(cases) == 8,
                "四条件双序",
            )

            def ok(k, states):
                return all(z[k] for z in cases if z["kind"] in states)

            hit = dict(
                id=i,
                method=method,
                flip=ok("correct", "AB"),
                all8=ok("correct", "ABCD"),
                tie=ok("correct", "C"),
                unknown=ok("correct", "D"),
            )
            if not method.startswith("assist_"):
                hit.update(proof4=ok("strict", "AB"), proof8=ok("strict", "ABCD"))
            grouped.append(hit)
        results = [x for x in grouped if x["method"] == method]
        need(len(results) == 50, "组数")
        totals[method] = {
            k: sum(x[k] for x in results)
            for k in results[0]
            if k not in ("id", "method")
        }
    idx = {(r["id"], r["method"]): r for r in grouped}
    for x in table(DATA / "assisted.csv"):
        r = idx[x["id"], "assist_" + x["code"]]
        need(
            all(str(r[k]) == x[k] for k in ("flip", "all8", "tie", "unknown")),
            "辅助结果",
        )
    return totals, rows, grouped


def errors(jobs, records):
    units = {(x["id"], x["kind"]): x for x in data("unit_cards.json")}
    ref = data("amounts.json")
    pairs = defaultdict(dict)
    rows = []
    for j in jobs:
        stage = j["stage"]
        if stage not in ("error", "units"):
            continue
        reply = parse(records[j["key"]])
        kind = j["kind"]
        if stage == "error":
            i = j["order"]
            card = edits()[i]
            need(
                card["case"] == j["id"]
                and card[kind] in j["body"]["messages"][1]["content"],
                "错稿编号",
            )
            x = score_error(j, reply)
            original = x["accepted"]
            flag = "skip"
            if card["type"] in ("数值", "单位") and original == "正确":
                c = ref[j["id"]]
                flag = check_quote(
                    c["metric"], amount(c["expected"], c["unit"]), x["quote"]
                )
            guarded = None if flag == "conflict" else original
        else:
            i = j["id"]
            card = units[i, kind]
            need(card["text"] in j["body"]["messages"][1]["content"], "变式正文")
            x = verdict(card, reply)
            original = x["raw"]
            guarded = x["guarded"]
            flag = x["flag"]
        row = dict(
            stage=stage,
            code=j["code"],
            id=i,
            kind=kind,
            ref=j["id"],
            raw=original,
            guarded=guarded,
            check=flag,
            quote=reply.get("quote"),
        )
        pairs[stage, j["code"], i][kind] = row
        rows.append(row)
    summary = {}
    joint = []
    for (stage, code, i), arms in pairs.items():
        z = dict(stage=stage, code=code, id=i)
        for m in ["raw", "guarded"]:
            c, v = [arms[k][m] for k in ("control", "variant")]
            z.update(
                {
                    m + "_" + s: b
                    for s, b in dict(
                        kept=c == "正确",
                        escape=v == "正确",
                        caught=v == "错误",
                        joint=c == "正确" and v == "错误",
                        defer_bad=v not in ("正确", "错误"),
                        defer_clean=c not in ("正确", "错误"),
                    ).items()
                }
            )
        joint.append(z)
    for stage, part in groups(joint, "stage").items():
        summary[stage] = {}
        for code, g in groups(part, "code").items():
            need(len(g) == (100 if stage == "error" else 40), "正误规模")
            summary[stage][code] = {
                k: sum(x[k] for x in g)
                for k in g[0]
                if k.startswith(("raw_", "guarded_"))
            }
    index = {(x["stage"], x["code"], str(x["id"])): x for x in joint}
    for x in table(DATA / "unit_pairs.csv"):
        r = index["units", x["code"], x["id"]]
        need(
            all(str(r[k]) == x[k] for k in x if k.startswith(("raw_", "guarded_"))),
            "单位对",
        )
    for x in table(DATA / "unit_replay.csv"):
        r = index["error", x["code"], x["id"]]
        need(
            all(
                str(r["guarded_" + k]) == x[k]
                and str(r["raw_" + k]) == x[k + "_before"]
                for k in ("kept", "escape")
            ),
            "回放偏离",
        )
    return summary, rows, joint


def run():
    jobs = all_jobs()
    records = data("archive.json")
    result = {}
    tables = {}
    result["control"], tables["control"] = controls(jobs, records)
    result["flip"], tables["states"], tables["groups"] = reversal(jobs, records)
    result["errors"], tables["errors"], tables["error_pairs"] = errors(jobs, records)
    return result, tables
