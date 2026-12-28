"""Exploratory surface-only comparators; train on other domains, never on an evaluated pair."""

from collections import Counter
from math import sqrt, fsum
import re
from cards8 import cards, pair, PAIRS
from transfer8 import items, packet
from core8 import need, print_case
from stats8 import groups


def grams(s):
    s = re.sub(r"\s+", "", s)
    return Counter(s[j : j + 2] for j in range(len(s) - 1))


def subtract(a, b):
    delta = Counter(a)
    delta.subtract(b)
    return {c: d for c, d in delta.items() if d}


def centroid(training):
    out = Counter()
    for a, b in training:
        delta = subtract(grams(a), grams(b))
        size = sqrt(sum(n * n for n in delta.values())) or 1
        for c, d in delta.items():
            out[c] += d / size
    return out


def compare(a, b):
    return 2 if abs(a - b) < 1e-9 else int(a < b)


def novel(t, reference):
    x, y = grams(t), grams(reference)
    return sum(v for h, v in x.items() if h not in y) / max(1, sum(x.values()))


def vote(w, a, b):
    return compare(
        fsum(w[k] * v for k, v in sorted(subtract(grams(a), grams(b)).items())), 0
    )


def case_methods(i, kind, d, ts, learned):
    a, b = ts

    def rank(f):
        return compare(f(a), f(b))

    return dict(
        long=rank(len),
        short=rank(lambda t: -len(t)),
        numbers=rank(lambda s: len(re.findall(r"[0-9]+(?:\.[0-9]+)?", s))),
        newgrams=rank(lambda t: novel(t, print_case(d))),
        lexical=vote(learned, a, b),
    )


def shortcuts():
    rows = []
    c = cards()
    for i, r in c.items():
        others = [pair(j, "bridge")[1] for j in sorted(c) if j[1] != i[1]]
        need(len(others) == 27, "留一题材")
        model = centroid(others)
        for k in PAIRS:
            d, ts, ref = pair(i, k)
            vs = case_methods(i, k, d, ts, model)
            for m, p in vs.items():
                rows.append(
                    dict(id=i, kind=k, method=m, target=ref, vote=p, hit=p == ref)
                )
    summaries = {}
    for m, rs in groups(rows, "method").items():
        z = {k: sum(x["hit"] for x in v) for k, v in groups(rs, "kind").items()}
        z["prior_cross"] = sum(
            len(t) == 2 and all(x["hit"] for x in t)
            for t in groups(
                [x for x in rs if x["kind"].startswith("prior_")], "id"
            ).values()
        )
        summaries[m] = z
    cues = []
    t = items()
    for i, d in t.items():
        # A two-part shortcut. Learn the look of a sufficient S3 and of a committed conclusion.
        refs = [r for r in t.values() if r["domain"] != d["domain"]]
        a = centroid([(v["given"], v["open"]) for v in refs])
        b = centroid([(v["commit"], v["reserve"]) for v in refs])

        def evidence(txt):
            return compare(fsum(a[k] * n for k, n in sorted(grams(txt).items())), 0)

        z = vote(b, d["commit"], d["reserve"])
        pred = []
        for state in ("given", "open"):
            case, _, _ = packet(i, state)
            f = evidence(case["sources"][-1])
            pred.append(f ^ z if z < 2 and f < 2 else 2)
        cues.append(
            dict(
                id=i,
                domain=d["domain"],
                train_n=len(refs),
                commit_label=z,
                given=pred[0],
                open=pred[1],
                both=pred == [0, 1],
            )
        )
    return dict(
        B=summaries,
        C={k: sum(v["both"] for v in cues if v["id"][0] == k) for k in "TN"},
    ), dict(shortcuts=rows, s3_cues=cues)
