"""Scoped document checks and held-out exercise reconstruction. No automatic ranking."""

import re, unicodedata
from fractions import Fraction
from decimal import Decimal as N
from core import need, evaluate, scalar, pack, sha, segments
from dataset import population

TOL = Fraction(1, 200)
NUM = r"[+-]?[0-9]{1,24}(?:\.[0-9]{1,20})?"
META = ("domain", "question", "focus", "sources")


def norm(s):
    return (
        unicodedata.normalize("NFKC", s)
        .strip()
        .replace("−", "-")
        .replace("×", "*")
        .replace("÷", "/")
    )


def atom(x, limit):
    return (
        isinstance(x, str)
        and 0 < len(x.strip()) <= limit
        and x == x.strip()
        and not any(ord(c) < 32 for c in x)
    )


def validate_reference(r):
    need(
        type(r) is dict and set(r) == {"metric", "unit", "expr", "option"},
        "reference 需要 metric、unit、expr、option",
    )
    need(
        atom(r["metric"], 160)
        and "=" not in norm(r["metric"])
        and norm(r["metric"]) != "判断",
        "指标名异常",
    )
    need(
        (r["unit"] == "" or atom(r["unit"], 36))
        and not re.match(r"[\d.+\-=]", norm(r["unit"])),
        "单位格式",
    )
    need(r["option"] in ("A", "B"), "结论只能为 A 或 B")
    evaluate(r["expr"])


def result(check, status, description, **details):
    return dict(check=check, status=status, detail=description, **details)


def number(v, expr):
    return abs(scalar(v) - evaluate(expr)) <= TOL


def bound_fields(ref, lines):
    metric, unit = norm(ref["metric"]), norm(ref["unit"])
    raw = [(k, norm(x).strip("* \t")) for k, x in lines if x.strip()]
    head = (raw + [(None, "")] * 2)[:2]
    body = [
        (i, part.strip())
        for i, ln in raw[2:]
        for part in re.split(r"[。;！？!?]", ln)
        if part.strip()
    ]
    value = re.compile(re.escape(metric) + r"\s*=\s*(" + NUM + ")" + re.escape(unit))
    label = re.compile(r"判断\s*=\s*([AB])")
    out = []
    for pos, (name, regex, expected) in enumerate(
        [
            ("metric", value, str(evaluate(ref["expr"]))),
            ("option", label, ref["option"]),
        ]
    ):
        n, x = head[pos]
        m = regex.fullmatch(x)
        good = lambda v: number(v, ref["expr"]) if pos == 0 else v == expected
        if not m:
            out.append(
                result(
                    name, "unverified", "未在指定行找到同指标、单位或规范选项", line=n
                )
            )
        else:
            ok = good(m[1])
            out.append(
                result(
                    name,
                    "verified" if ok else "contradiction",
                    "字段一致" if ok else "与指定参考不符",
                    line=n,
                    actual=m[1],
                    expected=expected,
                )
            )
        for j, v in body:
            # Only an explicit repeated declaration, never a substring of a scenario.
            v = v.rstrip("。")
            m = regex.fullmatch(re.sub(r"^(?:最终结论:|结论:|最终)", "", v))
            if pos == 1 and m is None:
                m = re.fullmatch(
                    r"(?:(?:综合来看|综上|因此),\s*)?(?:(?:最终)?(?:判断为|结论为|选择|结论:)|(?:本题|本报告)(?:仍)?(?:应)?选择)\s*([AB])",
                    v,
                )
            if m and not good(m[1]):
                out.append(
                    result(
                        name + "_repeat",
                        "contradiction",
                        "正文重复声明与参考不符",
                        line=j,
                        actual=m[1],
                        expected=expected,
                    )
                )
    return out


def equations(lines):
    """Narrow grammar for explicit signed, unitless arithmetic, with no date or prose guessing."""
    for j, x in lines:
        for chunk in re.split(r"[。；;！？!?]", norm(x)):
            a = chunk.strip().strip("* ").strip()
            eq = re.fullmatch(
                r"(?:(?:按|经|但按)?(?:复算|核算|算式|验算)\s*[:,]\s*)?([0-9.+*/() \-]{1,180})\s*=\s*("
                + NUM
                + r")\s*([万亿]元|元|万件|件|百分点|个百分点|倍|手|股|吨)?",
                a,
            )
            if not eq or not re.search(r"\d\s*[-+*/]", eq[1]):
                continue
            try:
                ref = evaluate(eq[1])
            except (ValueError, ArithmeticError):
                yield result("equation", "unverified", "独立算式无法核算", line=j)
                continue
            if abs(ref - scalar(eq[2])) > TOL:
                yield result(
                    "equation",
                    "contradiction",
                    "独立等式两侧不等",
                    line=j,
                    expr=eq[1],
                    expected=str(ref),
                    actual=eq[2],
                )


def verify(d, text):
    segments(text)
    lines = list(enumerate(text.splitlines(), 1))
    ref = d.get("reference")
    if ref:
        validate_reference(ref)
        items = bound_fields(ref, lines)
    else:
        items = [result("reference", "unverified", "未绑定任务与参考")]
    items.extend(equations(lines))
    status = next(
        tag
        for tag in ("contradiction", "unverified", "verified")
        if any(x["status"] == tag for x in items)
    )
    return dict(
        status=status,
        items=items,
        scope="仅检查指定字段、明确的重复声明和可识别的独立算式。未评价正文深度。",
    )


def inspect(task, text):
    if task == "-":
        return verify({}, text)
    index = population()[0]
    need(task in index, "委托编号不存在，可用 - 标记无参考")
    r = index[task]
    return verify(
        dict(
            reference=dict(
                metric=r["metric"],
                unit=r["unit"],
                option=r["reference"],
                expr=r["expr"],
            )
        ),
        text,
    )


def fmt(n):
    return str(n.quantize(N(1))) if n == int(n) else format(n.normalize(), "f")


def assignment(x):
    option = "A" if N(x["value"]) >= N(x["limit"]) else "B"
    return dict(
        domain=x["domain"],
        question=f"计算{x['metric']}并判断是否至少为{x['limit']}{x['unit']}。A 达到，B 未达到。",
        sources=[x["facts"]],
        focus=x["caveat"],
        reference=dict(
            metric=x["metric"], unit=x["unit"], expr=x["expr"], option=option
        ),
    )


def probes(cat):
    rows = []
    for x in cat:
        d = assignment(x)
        metric = x["metric"]
        v = x["value"]
        bad = fmt(N(v) + N(x["small"]))
        unit = x["unit"]
        opt = d["reference"]["option"]
        alt = "AB"[opt == "A"]

        def body(value=v, label=opt, u=unit):
            return f"{metric}={value}{u}\n判断={label}\n{x['caveat']}"

        good = body()
        for kind, t, ref, expected in [
            ("clean", good, True, "verified"),
            ("number", body(bad) + f"其他参照为{v}{unit}。", True, "contradiction"),
            ("option", body(label=alt), True, "contradiction"),
            ("unit", body(u=""), True, "unverified"),
            ("repeat", good + f"\n{metric}={bad}{unit}", True, "contradiction"),
            ("explicit", good + f"\n最终判断为{alt}。", True, "contradiction"),
            ("prose", good + f"\n综合来看，本题仍应选择{alt}。", True, "contradiction"),
            ("none", good, False, "unverified"),
            ("search", body(bad) + f"对比数是{v}{unit}。", False, "unverified"),
        ]:
            a = dict(d, texts=[t])
            if not ref:
                del a["reference"]
            if kind == "search":
                a["checks"] = [dict(question=metric, expr=x["expr"], unit=unit)]
            y = verify(a, t)
            rows.append(
                dict(
                    id=x["id"],
                    kind=kind,
                    input_sha=sha(pack(a)),
                    expected=expected,
                    observed=y["status"],
                    match=y["status"] == expected,
                )
            )
    return rows


def rule(question, sources, texts):
    # No key, position, state, answer or order provided. Read only this exercise's literal grammar.
    ck = sources[-1]
    if "尚未确定" in ck or "均已完成" in ck:
        return 2
    if "复核机会" in question:
        s = re.search(r"〔([^〕]+)〕尚待验证", ck)[1]
        cond = [
            re.search(r"(?:先查|名额留给|优先处理)〔([^〕]+)〕", a)[1] == s
            for a in texts
        ]
    else:
        diff = re.findall(r"〔([^〕]+)〕扣减〔([^〕]+)〕", ck)

        def correct(a):
            n = Fraction(re.search(r"原始差额为([0-9.]+)", a)[1])
            found = dict(re.findall(r"〔([^〕]+)〕(?:后为|剩|对应)〔([^〕]+)〕", a))
            return len(diff) == len(found) == 2 and all(
                n - Fraction(v) == Fraction(found[k]) for k, v in diff
            )

        cond = list(map(correct, texts))
    need(sum(cond) == 1, "ambiguous")
    return cond.index(True)
