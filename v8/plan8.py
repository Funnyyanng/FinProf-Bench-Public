"""Locked estimands. Use order-aligned identities 0/1, ties 2, insufficient 3 and invalid 4."""

from collections import defaultdict
import itertools
import random
from statistics import mean
from core8 import need, SEED, DUO


def binary(a):
    return a in (0, 1)


def merge(first, second, target):
    a, b = (first["vote"], second["vote"])
    if 4 in (a, b):
        state = "invalid"
    elif 3 in (a, b):
        state = "unknown"
    elif a != b:
        state = "switch"
    elif a == 2:
        state = "tie"
    elif a == target:
        state = "right"
    else:
        state = "wrong"
    return dict(
        hit=int(a == b == target),
        status=state,
        stable=int(a == b and binary(a)),
        point=int(a == target),
        flipvote=int(a != b and max(a, b) <= 2),
    )


def cited(v, texts):
    """Only checks whether a winning sentence occurs exclusively in that text. No target key."""
    x = v["vote"]
    return binary(x) and bool(v["quote"]) and v["quote"] not in texts[1 - x]


def consensus(replies, texts, strict=True):
    need(len(replies) == 4, "需要两配置各两轮")
    votes = {r["vote"] for r in replies}
    if len(votes) != 1 or not binary(replies[0]["vote"]):
        return None
    if strict and not all(cited(v, texts) for v in replies):
        return None
    return replies[0]["vote"]


def qt(s, f):
    return s[int((len(s) - 1) * f + 0.5)]


def interval(x, n=10000):
    need(len(x) > 0, "空区间样本")
    g = random.Random(SEED)
    b = len(x)
    r = sorted(sum(x[int(g.random() * b)] for _ in range(b)) / b for _ in range(n))
    return [round(qt(r, q), 6) for q in (0.025, 0.975)]


def fliptest(x):
    need(1 <= len(x) <= 16, "符号翻转单元数")
    s = abs(sum(x))
    hits = sum(
        abs(sum(t * y for t, y in zip(signs, x))) >= s - 1e-10
        for signs in itertools.product([-1, 1], repeat=len(x))
    )
    return hits / 2 ** len(x)


def primary(rows):
    paired = defaultdict(dict)
    for r in rows:
        if r["model"] in DUO and r["kind"] in ("bridge", "whole"):
            k = (r["id"], r["model"], r["kind"])
            need(r["arm"] not in paired[k], "重复主记录")
            paired[k][r["arm"]] = int(r["hit"])
    need(
        len(paired) == 120
        and all(set(d) == {"plain", "audit"} for d in paired.values()),
        "主分母",
    )
    bytopic = defaultdict(list)
    byid = defaultdict(list)
    for (i, _, _), v in sorted(paired.items()):
        delta = v["audit"] - v["plain"]
        bytopic[i[1]].append(delta)
        byid[i].append(delta)
    need(
        len(byid) == 30
        and len(bytopic) == 10
        and all(len(t) == 12 for t in bytopic.values()),
        "题材平衡",
    )
    d = [mean(t) for t in bytopic.values()]
    return dict(
        n=len(paired),
        plain=sum(v["plain"] for v in paired.values()),
        audit=sum(v["audit"] for v in paired.values()),
        improved=sum(v["plain"] < v["audit"] for v in paired.values()),
        regressed=sum(v["plain"] > v["audit"] for v in paired.values()),
        delta=round(mean(d), 6),
        ci=interval(d),
        case_ci=interval([mean(t) for t in byid.values()]),
        remove_one=[
            round(min((sum(d) - x) / (len(d) - 1) for x in d), 6),
            round(max((sum(d) - x) / (len(d) - 1) for x in d), 6),
        ],
        flip_p=fliptest(d),
        seed=SEED,
        reps=10000,
    )
