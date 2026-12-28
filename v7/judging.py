"""Independent answer validators and abstaining baseline rules. No access to the assignment key."""

import re
from fractions import Fraction

from base7 import WORDS, COMPARE, value, meets, mark, unpack, require


def quote_location(text, excerpt):
    q = excerpt.strip().strip('“”"‘’').strip()
    n, start = 0, len(text)
    pos = 0
    for row in text.splitlines(keepends=True):
        pos += len(row)
        n += int(bool(row.strip()))
        if n == 2:
            start = pos
            break
    full = text.find(q) if q else -1
    body = text.find(q, start) if q else -1
    valid = 6 <= len(q) <= 24
    region = (
        "absent"
        if full < 0
        else "length"
        if not valid
        else "body"
        if body >= 0
        else "header"
        if full + len(q) <= start
        else "cross"
    )
    return dict(
        excerpt=q,
        length=len(q),
        start=start,
        full_at=full,
        body_at=body,
        in_length=valid,
        region=region,
        full_ok=full >= 0 and valid,
        body_ok=body >= 0 and valid,
    )


def decision(text, n=None, choices=("A", "B", "T")):
    rows = [s.strip().split("|") for s in text.splitlines() if s.strip()]
    if n is not None:
        rows = [r[1:] for r in rows if r[0].strip() == str(n)]
    if len(rows) != 1 or len(rows[0]) != 2:
        return "X", ""
    vote, why = [s.strip() for s in rows[0]]
    return (vote, why) if vote in choices and why else ("X", "")


def solo(text, article):
    try:
        v = unpack(text)
        require(
            type(v) is dict and set(v) == {"评分", "严重", "引文", "理由"}, "schema"
        )
        vec = v["评分"]
        require(
            type(vec) is list and type(v["严重"]) is int and v["严重"] in range(5),
            "scores",
        )
        require(
            all(type(v[k]) is str and v[k].strip() for k in ["引文", "理由"]),
            "explanation",
        )
        loc = quote_location(article, v["引文"])
        require(loc["excerpt"], "empty")
        return dict(
            valid=True,
            points=mark(vec),
            severity=v["严重"],
            why=v["理由"],
            vector=vec,
            **loc,
        )
    except (ValueError, RecursionError, TypeError):
        return dict(
            valid=False,
            points=None,
            severity=None,
            why="",
            vector=[],
            **quote_location(article, ""),
        )


def judge_boundary(text, name, unit, formula, relation, target, negate=False):
    """Read one explicit claim and seek a local counterexample. Never read a gold answer field.

    Scope: x positive; the study's monotone one-input functions with one crossover.
    Return None for unrecognised text. This is not a general natural-language parser.
    """
    prefix = "当且仅当" + name
    pattern = (
        re.escape(prefix)
        + "("
        + "|".join(WORDS.values())
        + r")([0-9]{1,10}(?:\.[0-9]{1,10})?)"
        + re.escape(unit)
        + r"(?=。|$)"
    )
    matches = re.findall(pattern, text)
    if len(matches) != 1 or text.count(prefix) != 1:
        return None
    w, n = matches[0]
    x = Fraction(n)
    if x <= 0:
        return None
    op = {v: k for k, v in WORDS.items()}[w]
    h = min(Fraction(1, 10000), x / 2)
    d = dict(expr=formula, relation=relation, target=target)
    # Exact equality plus local direction is sufficient on this restricted monotone family.
    for t in (x, x - h, x + h):
        expected = meets(d, t) != negate
        if COMPARE[op](t, x) != expected:
            return dict(
                ok=False,
                x=str(t),
                computed=str(value(formula, t)),
                expected=expected,
                reason="counterexample",
            )
    if value(formula, x) != Fraction(target):
        # A real-valued crossover was not proved. Do not classify this as a known error.
        return None
    return dict(
        ok=True,
        x=str(x),
        computed=str(value(formula, x)),
        expected=meets(d, x) != negate,
        reason="verified",
    )


def check_condition(text, d):
    if "当且仅当" not in text:
        return None
    return judge_boundary(
        text,
        d["xname"],
        d["xu"],
        d["expr"],
        d["relation"],
        d["target"],
        "未满足题设条件当且仅当" in text,
    )


def number(text, d):
    pat = (
        re.escape(d["metric"])
        + r"为([0-9]{1,10}(?:\.[0-9]{1,10})?)"
        + re.escape(d["unit"])
        + "。"
    )
    m = re.match(pat, text)
    return (
        None
        if not m
        else abs(Fraction(m.group(1)) - value(d["expr"], d["x"])) <= Fraction(1, 200)
    )


def choose(a, b):
    if a is None or b is None or a == b:
        return "X"
    return "A" if a > b else "B"


def rules(pair, d, mode):
    if mode == "numeric":
        return choose(*(number(t, d) for t in pair))
    if mode == "boundary":
        res = [check_condition(t, d) for t in pair]
        return choose(*(s["ok"] if s is not None else None for s in res))
    if mode == "longer":
        return choose(*map(len, pair))
    if mode == "terms":
        terms = "风险 收益 估值 协同 口径 复核 核查 因果 证据 现金 预期 阈值 试点 样本 资产 资金 交易 指数 超额 确认 净值 原因 参数".split()
        return choose(*(sum(t.count(q) for q in terms) for t in pair))
    raise ValueError(mode)


def majority(votes):
    require(len(votes) == 3, "panel")
    return next((v for v in ["A", "B", "T"] if votes.count(v) >= 2), "X")


def combine(pair, d, votes, mode):
    if mode == "first":
        return "A"
    if mode in ["numeric", "boundary", "longer", "terms"]:
        return rules(pair, d, mode)
    if mode in ["all", "no_num", "no_boundary", "rules", "one_rule"]:
        for k in ["numeric", "boundary"]:
            if (k, mode) in [("numeric", "no_num"), ("boundary", "no_boundary")]:
                continue
            v = rules(pair, d, k)
            if v != "X":
                return v
        if mode == "rules":
            return "X"
        if mode == "one_rule":
            return votes[0]
    require(mode in ["all", "no_num", "no_boundary", "vote"], "combiner")
    return majority(votes)
