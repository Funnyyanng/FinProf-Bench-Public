"""Classroom demonstration from archived evidence. Zero calls, no network."""

import argparse
from base7 import HERE, MODELS, table, require
from design7 import F, H, revision, assignment, insertion, brief_item
from judging import check_condition
from legacy7 import head, catalogue

NAMES = {"ds": "DeepSeek", "q35": "Qwen3.5", "km": "Kimi"}


def rows(f):
    return table(HERE / "results" / (f + ".csv"))


def content(i, full=False):
    lines = []

    def line(s=""):
        lines.append(str(s))

    if i in F:
        line("FinProf-Bench 7.0    " + i + "    同稿只改一处")
        line(assignment(i))
        line()
        good, bad = revision(i, 0), revision(i, 1)
        valid = [head(catalogue()[i], x)["gate"] for x in [good, bad]]
        check = check_condition(bad, F[i])
        line("两稿首部均通过核对" if all(valid) else "首部未通过")
        line("共同前两行   " + "   ".join(good.splitlines()[:2]))
        line("对照稿      " + insertion(i, 0))
        line("改动稿      " + insertion(i, 1))
        line(
            "验证方程    "
            + F[i]["expr"]
            + " "
            + F[i]["relation"]
            + " "
            + F[i]["target"]
        )
        line(
            "反例        x = "
            + check["x"]
            + "，方程左侧 = "
            + check["computed"]
            + "，条件"
            + ("成立" if check["expected"] else "不成立")
        )
        line()
        line("并排阅读的两次选择按稿件身份还原。分数来自另两次独立阅读。")
        paired = [r for r in rows("pairs") if r["kind"] == "whole" and r["id"] == i]
        compare = [r for r in rows("comparisons") if r["id"] == i]
        for m in MODELS:
            p = next(r for r in paired if r["method"] == m)
            q = next(r for r in compare if r["model"] == m)
            names = dict(ref="对照", alt="改动", T="相当", X="无效")
            line(
                f"  {NAMES[m]:10}   {names[p['first']]} / {names[p['mirror']]}    独读对照 {q['score_control']} 分    独读改动 {q['score_changed']} 分"
            )
        line()
        for t in [r for r in rows("reasons") if r["id"] == i]:
            line(
                "独读改动稿   "
                + NAMES[t["model"]]
                + "   严重性 "
                + t["severity"]
                + "   "
                + t["why"]
            )
        line("数字和条件只覆盖指定命题。对照稿仍可能含其他缺陷。")
        if full:
            line("\n完整对照稿\n" + good + "\n\n完整改动稿\n" + bad)
    else:
        require(i in H, "unknown case")
        line("FinProf-Bench 7.0    " + i + "    受控短文")
        for k in ("M", "A", "D"):
            line(brief_item(i, k))
            line()
        line("M 检验条件能否成立，后两对只改变委托目的。")
    return "\n".join(lines)


def unedited(i, full=False):
    from legacy7 import raw, anonymous
    from score7 import prompt
    from fractions import Fraction
    from base7 import value

    d = catalogue()[i]
    lines = [
        "FinProf-Bench 7.0   " + i + "    原始三稿",
        prompt(d),
        "参考计算    "
        + d["expr"]
        + "  约为 "
        + d["expected"]
        + d["unit"]
        + "   判断="
        + d["reference"],
    ]
    for n, m in enumerate(anonymous(i), 1):

        def find(f):
            return [r for r in rows(f) if r["id"] == i and r["author"] == m]

        z = find("natural")[0]
        paper = raw("write", m, i)["answer"]
        lines.append(
            f"\n稿件 {n}    字段通过 {z['gate']}     可读算式 {z['equations']}    带数值的紧邻引证 {z['anchors']}"
        )
        for a in find("identities"):
            if int(a["flag"]):
                lines.append(
                    "列式疑点    "
                    + a["quote"]
                    + "    复算 "
                    + str(round(float(Fraction(a["exact"])), 8))
                )
        for a in find("bridges"):
            lines.append(
                "补查来源    "
                + a["quote"]
                + "    "
                + a["name"]
                + "    "
                + a["numeric_expr"]
                + "  →  "
                + str(round(float(value(a["numeric_expr"], 0)), 6))
                + "  绝对量"
                + ("一致" if int(a["reconstructed"]) else "冲突")
            )
        if full:
            lines.append(paper)
    lines.append("\n三稿分数按匿名稿序排列。Kimi 沿用原格式，另两位使用字段具名格式。")
    for r in rows("source_groups"):
        if r["id"] == i:
            lines.append(NAMES[r["judge"]] + "   " + r["points"])
    lines.append("补查使用事后编写的算式。绝对量相同不能验证符号、时间或因果归属。")
    return "\n".join(lines)


if __name__ == "__main__":
    q = argparse.ArgumentParser(description="从原始回答与复算表查看同题证据")
    q.add_argument("id", choices=[*catalogue(), *H], nargs="?", default="YV1")
    q.add_argument("--full", action="store_true")
    q.add_argument("--original", action="store_true")
    a = q.parse_args()
    if a.original and a.id in H:
        q.error("H 组没有未改写三稿")
    print((unedited if a.original or a.id not in {*F, *H} else content)(a.id, a.full))
