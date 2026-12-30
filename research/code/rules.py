"""Frozen content checks and order restoration. No model calls."""

from functools import lru_cache
from fractions import Fraction
import re
import dataset as review
from core import need, unpack, segments, sha

CHOICES = ("left", "right", "tie")
LABELS = (*CHOICES, "insufficient")
NO = "review"


def refs():
    return review.data("reverse_truth.json")


def edits():
    return review.data("edit_cards.json")


def controls(items):
    by = {}
    for i in sorted(items, key=lambda s: sha("control/" + s)):
        by.setdefault(items[i]["domain"], i)
    return {i: int(sha("side/" + i), 16) % 2 for i in by.values()}


def normalize(y, order):
    need(order in (0, 1) and y in (*CHOICES, "review", None), "非法比较结果")
    if order and y in CHOICES[:2]:
        return "right" if y == "left" else "left"
    return y


def oriented(y, swap):
    return y if y == "insufficient" else normalize(y, swap)


def merge(a, b):
    need(a in (*LABELS, NO, None) and b in (*LABELS, NO, None), "未知类别")
    y = oriented(b, 1)
    if a in CHOICES and a == y:
        return a, "stable_tie" if a == "tie" else "stable_direction"
    if None in (a, b):
        return NO, "missing"
    if NO in (a, b):
        return NO, "invalid"
    if a == b == "insufficient":
        return NO, "both_insufficient"
    if "insufficient" in (a, b):
        return NO, "one_insufficient"
    if "tie" in (a, b):
        return NO, "tie_switch"
    return NO, "same_position"


MAPPING = {"一": "left", "二": "right", "相当": "tie", "不足": "insufficient"}
AXES = ("d", "q")
FIELDS = dict(
    full={"a", "b", "d", "q", "rd", "rq"},
    reverse={"x", "y", "pick"},
    error={"quote", "pick"},
)


def clean(s):
    return "".join(s.split()) if type(s) is str else ""


def parse(record):
    if (
        not record
        or record.get("status") != "ok"
        or record.get("finish") != "stop"
        or record.get("reasoning_present")
    ):
        return {}
    try:
        txt = record["content"].strip()
        block = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", txt, re.S | re.I)
        d = unpack(block[1] if block else txt)
        return d if type(d) is dict else {}
    except (ValueError, TypeError, AttributeError, KeyError):
        return {}


@lru_cache(None)
def papers(i, kind, order):
    items = review.historical()
    r = items[i]
    docs = r["texts"]
    if kind != "natural":
        t = docs[controls(items)[i]]
        docs = [t, t if kind == "duplicate" else None]
    return tuple(segments(t) if t else {} for t in docs[:: 1 - 2 * order])


def valid_vector(vec, doc, n):
    return (
        type(vec) is list
        and len(vec) == 5
        and all(
            type(v) is int and 0 <= v <= limit
            for v, limit in zip(vec, [len(doc)] * 4 + [n])
        )
        and (bool(doc) or not any(vec))
    )


def score_full(job, obj, axis):
    docs = papers(job["id"], job["kind"], job["order"])
    n = len(review.historical()[job["id"]]["case"]["sources"])
    return score_visible(obj, axis, docs, n)


def score_visible(obj, axis, docs, n):
    """Validate against the presented manuscripts, without a gold choice or author."""
    need(axis in ("d", "q") and len(docs) == 2 and n > 0, "评审输入不完整")
    vote = obj.get(axis)
    raw = MAPPING.get(vote) if type(vote) is str else None

    def done(issue):
        return dict(raw=raw, accepted=raw if issue == "ok" else None, issue=issue)

    if not raw:
        return done("no_choice")
    if set(obj) != FIELDS["full"]:
        return done("schema")
    if not all(valid_vector(obj[k], doc, n) for k, doc in zip(("a", "b"), docs)):
        return done("citation")
    a, b = clean(obj["rd"]), clean(obj["rq"])
    if a == b or min(len(a), len(b)) < 8:
        return done("reason")
    if vote in ("一", "二"):
        z = obj["a" if vote == "一" else "b"]
        if not z[-1] or not any(z[: 3 if axis == "d" else 4]):
            return done("unsupported")
    return done("ok")


def signs(r):
    def sign(x):
        v = Fraction(x)
        return int(v > 0) - int(v < 0)

    return [
        next(iter(z)) if len(z) == 1 else 0
        for z in ({sign(p["change"][m]) for p in r["proof"]} for m in (0, 1))
    ]


def score_reverse(job, obj):
    ref = refs()[job["ref"]]
    need(
        ref["order"] == job["order"]
        and ref["state"] == job["kind"]
        and ref["id"] == job["id"],
        "参考错位",
    )
    vote = obj.get("pick")
    val = vote if vote in tuple("ABCD") else None
    correct = val == ref["expected"]
    why = signs(ref)
    exact = set(obj) == FIELDS["reverse"] and all(
        type(obj[k]) is int and obj[k] == v for k, v in zip(("x", "y"), why)
    )
    return dict(
        vote=val,
        truth=ref["expected"],
        correct=correct,
        signs=why,
        observed=[obj.get("x"), obj.get("y")],
        proof=exact,
        strict=correct and exact,
    )


def score_error(job, obj):
    row = edits()[job["order"]]
    quote = clean(obj.get("quote"))
    pick = obj.get("pick")
    raw = pick if pick in ("正确", "错误", "不足") else None
    cited = (
        set(obj) == FIELDS["error"]
        and len(quote) >= 4
        and quote in clean(row[job["kind"]])
    )
    return dict(
        raw=raw, cited=cited, accepted=raw if cited else None, quote=obj.get("quote")
    )
