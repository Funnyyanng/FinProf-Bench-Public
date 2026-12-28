"""Small-sample descriptive statistics. Missing observations have explicit denominators."""

from math import sqrt, fsum
from collections import Counter, defaultdict
from statistics import median
from itertools import combinations
from core8 import need


def div(x, y):
    return round(x / y, 6) if y else None


def avg(vals):
    ts = list(vals)
    return div(fsum(ts), len(ts))


def mid(vals):
    ts = list(vals)
    return round(float(median(ts)), 6) if ts else None


def groups(rows, *keys):
    out = defaultdict(list)
    for r in rows:
        k = tuple(r[x] for x in keys)
        out[k[0] if len(k) == 1 else k].append(r)
    return out


def freq(rows, field):
    return dict(sorted(Counter(r[field] for r in rows).items()))


def ranks(seq):
    positions = defaultdict(list)
    for j, v in enumerate(sorted(seq), 1):
        positions[v].append(j)
    return [sum(positions[k]) / len(positions[k]) for k in seq]


def spearman(x, y):
    need(len(x) == len(y), "秩相关长度")
    if len(x) < 2:
        return None
    m = (len(x) + 1) / 2
    a = [v - m for v in ranks(x)]
    b = [v - m for v in ranks(y)]
    return div(
        fsum(i * j for i, j in zip(a, b)),
        sqrt(fsum(i * i for i in a) * fsum(j * j for j in b)),
    )


def kappa(x, y, linear=False):
    n = len(x)
    need(len(y) == n, "一致性样本不等长")
    if not n:
        return None

    def loss(i, j):
        return abs(i - j) if linear else int(i != j)

    a, b = Counter(x), Counter(y)
    observed = sum(loss(i, j) for i, j in zip(x, y))
    exp = sum(loss(i, j) * a[i] * b[j] for i in a for j in b)
    return div(exp - observed * n, exp)


def direction(a, b):
    if a is None or b is None:
        return "missing"
    return "higher" if a > b else "lower" if a < b else "tie"


def counts(seq):
    t = list(seq)
    c = Counter(t)
    return dict(
        n=len(t),
        up=c["higher"],
        down=c["lower"],
        tie=c["tie"],
        missing=c["missing"],
        rate=div(c["higher"], len(t)),
    )


def comparison(rows, y, x):
    a = [r[y] for r in rows]
    b = [r[x] for r in rows]
    return dict(
        n=len(a),
        same=sum(i == j for i, j in zip(a, b)),
        rho=spearman(a, b),
        linear_kappa=kappa(a, b, True),
        kappa=kappa(a, b),
        mae=avg(abs(i - j) for i, j in zip(a, b)),
    )


def confusion(pairs):
    t = list(pairs)
    z = Counter((bool(x), bool(y)) for x, y in t)
    tp = z[True, True]
    fp = z[False, True]
    tn = z[False, False]
    fn = z[True, False]
    return dict(
        n=len(t),
        tp=tp,
        fp=fp,
        tn=tn,
        fn=fn,
        precision=div(tp, tp + fp),
        recall=div(tp, tp + fn),
        specificity=div(tn, tn + fp),
        f1=div(2 * tp, 2 * tp + fp + fn),
    )


def ordered(values):
    return counts(direction(b, a) for a, b in combinations(values, 2))


def signed(a, b):
    return (a > b) - (a < b)
