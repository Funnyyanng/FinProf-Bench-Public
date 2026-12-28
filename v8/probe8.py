"""D. Semantic checks on exact numeric candidates from untouched manuscripts."""

from core8 import (
    V,
    DATA,
    DUO,
    need,
    archive,
    historical_files,
    assignment,
    print_case,
    table,
    unpack,
)
from rubric8 import segments, clean
from claims8 import candidates, indicators


def context(item):
    seq = segments(item["text"])
    hit = set(item["candidates"])
    use = {j + t for j in hit for t in [-1, 0, 1]} & set(seq)
    return "\n".join("〔%d〕%s" % (j, seq[j]["text"]) for j in sorted(use))


def check_prompt(case, probe, rows, text):
    return (
        """查找文章已经明确写出的一个量化推论，不评文风。核对对象、统计期、单位、方向和作者立场。候选可能只是巧合的数字或篇章序号。只能在候选中选，不能用你自己的计算填补原文。相邻句只用于消歧。若文章在说明另一算法或纠正误读时明确给出所问数及含义，也算写明。只输出 JSON，lines 为所有明确表达该命题的候选句编号整数列表，未找到则为空列表。why 用一句话说明理由，例如 {"lines":[],"why":"数字与所问对象不同"}。
【原题】
"""
        + print_case(case)
        + "\n【要找的增量】"
        + probe["question"]
        + " 报告数字须按"
        + probe["unit"]
        + "表达。\n候选句编号 "
        + ",".join(str(n) for n in rows)
        + "\n【原文与上下句】\n"
        + text
    )


def jobs():
    tasks = archive()[0]
    return {
        k: dict(
            kind="probe",
            id=x["id"],
            pid=x["pid"],
            models=list(DUO),
            limit=240,
            prompt=check_prompt(
                assignment(tasks[x["id"]]), x["probe"], x["candidates"], context(x)
            ),
        )
        for k, x in candidates().items()
        if x["candidates"]
    }


def parse_claim(s, allowed):
    try:
        d = unpack(clean(s))
        need(
            type(d) is dict
            and set(d) == {"lines", "why"}
            and type(d["lines"]) is list
            and type(d["why"]) is str
            and 4 <= len(d["why"].strip()) <= 240,
            "佐证格式",
        )
        need(
            all(type(n) is int and n in allowed for n in d["lines"])
            and len(d["lines"]) == len(set(d["lines"])),
            "编号",
        )
        return dict(valid=True, lines=sorted(d["lines"]), why=d["why"])
    except (TypeError, ValueError, RecursionError):
        return dict(valid=False, lines=[], why="")


def reference():
    c = candidates()
    p = indicators()
    out = {}
    for r in table(DATA / "adjudication.psv", "|"):
        k = r["key"]
        entries = [] if r["yes"] == "-" else [int(x) for x in r["yes"].split(",")]
        need(
            k not in out
            and k in c
            and c[k]["pid"] in p
            and r["basis"].strip()
            and set(entries) <= set(c[k]["candidates"]),
            k,
        )
        need(len(entries) == len(set(entries)), k)
        out[k] = dict(lines=sorted(entries), basis=r["basis"])
    need(set(out) == {k for k, x in c.items() if x["candidates"]}, "标注覆盖")
    return out


def sources():
    return [V / (x + ".py") for x in ("probe8", "claims8", "field8")] + [
        DATA / "probes.psv",
        DATA / "adjudication.psv",
        V / "probe.md",
        *historical_files(),
    ]
