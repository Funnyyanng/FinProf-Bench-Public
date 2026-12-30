"""Frozen calculator for conditional evidence and units."""

from core import need
import re
from fractions import Fraction
from fractions import Fraction as F
from itertools import product
from rules import parse, clean


def passage(text):
    v = text.splitlines()
    names = [s.split("（")[0] for s in v[5:7]]
    reports = [s.split("：", 1)[1] for s in v[2:4]]
    need(
        len(set(names)) == 2 and all(x in r for x in names for r in reports),
        "指标无原文",
    )
    return v[1:4], names, reports


def extract(record, text):
    _, names, reports = passage(text)
    obj = parse(record)
    if set(obj) != {"a", "b"}:
        return None
    values = []
    for k, r in zip(("a", "b"), reports):
        z = obj[k]
        if not (
            type(z) is list
            and len(z) == 4
            and all(type(x) is int and x in (-1, 1) for x in z[:2])
        ):
            return None
        if not all(
            type(q) is str and n in q and len(q) > len(n) and q in r
            for n, q in zip(names, z[2:])
        ):
            return None
        values.append(z[:2])
    return values


def change(line, witnesses):
    def calc(s):
        digits = list(map(int, re.findall(r"\d+", s)))
        if re.fullmatch(r"上期\d+/\d+，本期\d+/\d+", s):
            a, b, c, d = digits
            return Fraction(c, d) - Fraction(a, b)
        if re.fullmatch(r"本组\d+→\d+，对照\d+→\d+", s):
            a, b, c, d = digits
            return b - a - (d - c)
        need(
            re.fullmatch(
                r"(?:上期\d+，本期\d+，范围补计|上期\d+，本期合计\d+，新增部分|预期\d+，实际\d+，范围补计)\d+",
                s,
            ),
            "不支持的指标口径",
        )
        a, b, c = digits
        return b - a - c

    vals = (
        [calc(line)]
        if "未报" not in line
        else [calc(line.replace("未报", str(v))) for v in witnesses]
    )
    signs = sorted({int(x > 0) - int(x < 0) for x in vals})
    need(
        0 not in signs and (signs == [-1, 1] if "未报" in line else len(signs) == 1),
        "没有反转见证",
    )
    return signs, [str(x) for x in vals]


def compute(text):
    lines = text.splitlines()
    rule = re.fullmatch(
        "适用批次按指标顺序为([甲乙丙丁戊])、([甲乙丙丁戊])。", lines[7]
    )
    need(rule, "批次未指定")
    out = []
    for s, k in zip(lines[5:7], rule.groups()):
        cells = s.split("：")[1].split("；")
        need(len(cells) == 5 and {u[0] for u in cells} == set("甲乙丙丁戊"), "批次异常")
        item = next(x for x in cells if x[0] == k)
        witnesses = (
            sorted({int(re.findall(r"\d+", x)[-1]) for x in cells if "未报" not in x})
            if "未报" in item
            else []
        )
        options, deltas = change(item[1:], witnesses)
        out.append(
            dict(
                field=s.split("：")[0],
                item=item,
                witnesses=witnesses,
                options=options,
                deltas=deltas,
            )
        )
    return out


def choose(values, calculation):
    if not values:
        return None
    picks = set()
    for scenario in product(*(row["options"] for row in calculation)):
        x, y = [sum(a == b for a, b in zip(pair, scenario)) for pair in values]
        picks.add("A" if x > y else "B" if y > x else "C")
    return next(iter(picks)) if len(picks) == 1 else "D"


def literal(text):
    _, names, reports = passage(text)
    result = []
    for report in reports:
        out = []
        for name in names:
            found = re.search(
                "上升|增加|提高|多增|高于|下降|减少|降低|少增|低于",
                report.split(name, 1)[1].split("。", 1)[0],
            )
            if not found:
                return None
            out.append(
                1 if found[0] in ("上升", "增加", "提高", "多增", "高于") else -1
            )
        result.append(out)
    return result


UNITS = {
    "元": ("money", 1),
    "万元": ("money", 10000),
    "亿元": ("money", 100000000),
    "千元": ("money", 1000),
    "百分点": ("pp", 100),
    "个百分点": ("pp", 100),
    "基点": ("pp", 1),
    "%": ("relative", 1),
}
for base in ("件", "片", "人", "套"):
    for prefix, scale in (("", 1), ("万", 10000), ("千", 1000)):
        UNITS[prefix + base] = (base, scale)
PAT = r"([+-]?\d+(?:\.\d+)?)(" + "|".join(sorted(UNITS, key=len, reverse=True)) + ")"


def amount(number, unit):
    kind, factor = UNITS[unit]
    return kind, F(number) * factor


def check_quote(name, expected, quote):
    q = clean(quote)
    matches = re.findall(PAT, q)
    if name not in q or len(matches) != 1 or len(re.findall(r"\d+(?:\.\d+)?", q)) != 1:
        return "unresolved"
    return "match" if amount(*matches[0]) == expected else "conflict"


def verdict(row, obj):
    q = clean(obj.get("quote"))
    p = obj.get("pick")
    if (
        set(obj) != {"pick", "quote"}
        or len(q) < 4
        or q not in clean(row["text"])
        or p not in ("正确", "错误", "不足")
    ):
        p = None
    flag = (
        check_quote(row["name"], amount(row["value"], row["unit"]), q)
        if p
        else "unresolved"
    )
    return dict(
        raw=p,
        quote=q,
        flag=flag,
        guarded=None if p == "正确" and flag == "conflict" else p,
    )
