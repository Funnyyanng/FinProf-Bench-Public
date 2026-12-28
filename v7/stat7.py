"""Question-paired statistics, including exact sign randomisation on integer contrasts."""

import math
import random
from collections import Counter
from functools import lru_cache
from base7 import require


def ratio(n, d):
    return round(n / d, 6) if d else None


def wilson(x, n):
    if not n:
        return [None, None]
    require(0 <= x <= n, "counts")
    z = 1.959963984540054
    p = x / n
    a = p + z * z / (2 * n)
    b = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return [round(min(1, max(0, (a + i * b) / (1 + z * z / n))), 6) for i in [-1, 1]]


@lru_cache(maxsize=40)
def resample(v, den):
    """Inputs are integer cluster totals; denominators are equal across clusters."""
    require(v and den > 0, "empty cluster")
    n = len(v)
    if len(set(v)) == 1:
        return (ratio(v[0], den),) * 2
    rng = random.Random(7033121)
    draws = sorted(sum(rng.choices(v, k=n)) for _ in range(10000))
    return tuple(ratio(draws[j], den * n) for j in (249, 9749))


def sign_flip(d):
    """Exact two-sided probability under within-question exchangeability; no independence of votes."""
    counts = {0: 1}
    for delta in d:
        nxt = Counter()
        for a, n in counts.items():
            nxt[a - delta] += n
            nxt[a + delta] += n
        counts = nxt
    return round(
        sum(n for a, n in counts.items() if abs(a) >= abs(sum(d))) / (2 ** len(d)), 9
    )


def clusters(v, den):
    return dict(
        n=len(v) * den,
        hit=sum(v),
        rate=ratio(sum(v), len(v) * den),
        ci=list(resample(tuple(v), den)),
    )


def contrast(x, y, den):
    require(len(x) == len(y) and bool(x), "pairing")
    d = [a - b for a, b in zip(x, y)]
    return dict(
        delta=ratio(sum(d), len(d) * den),
        ci=list(resample(tuple(d), den)),
        permutation=sign_flip(d),
        positive=sum(a > 0 for a in d),
        negative=sum(a < 0 for a in d),
        tie=d.count(0),
    )


def kappa(left, right):
    require(len(left) == len(right), "response alignment")
    n = len(left)
    same = sum(a == b for a, b in zip(left, right))
    l = Counter(left)
    r = Counter(right)
    chance = sum(l[key] * r[key] for key in set(l) | set(r))
    return dict(
        n=n,
        same=same,
        agreement=ratio(same, n),
        kappa=ratio(n * same - chance, n * n - chance),
    )
