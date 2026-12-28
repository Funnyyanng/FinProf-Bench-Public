"""Candidate retrieval for preregistered, task-specific numeric inferences.
A number match alone is not a semantic match. Units, sign, subject, scope and denial matter.
"""

import re
import unicodedata
from fractions import Fraction
from core8 import evaluate, table, DATA, uniq, need, archive, sha
from rubric8 import segments
from field8 import SUBSET

DIGITS = re.compile(
    r"(?<![\d.])(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]{1,24})(?:\.[0-9]{1,20})?(?!\d)"
)


def magnitude(sentence):
    line = unicodedata.normalize("NFKC", sentence)
    return [Fraction(n.group().replace(",", "")) for n in DIGITS.finditer(line)]


def indicators():
    q = table(DATA / "probes.psv", "|")
    d = uniq([(r["id"], r) for r in q])
    tasks, _ = archive()
    need(
        {i + s for i in tasks if i[0] in "XY" and i not in SUBSET for s in "ab"}
        == set(d),
        "问题编号",
    )
    return d


def scan(article, probe):
    target = abs(evaluate(probe["expr"]))
    c = segments(article)
    return {
        j: row
        for j, row in c.items()
        if any(abs(target - t) <= Fraction(1, 200) for t in magnitude(row["text"]))
    }


def anon(pid, text):
    return sha(pid + "|" + text)[:12]


def candidates():
    _, raw = archive()
    out = {}
    for pid, probe in sorted(indicators().items()):
        for (i, w), r in raw.items():
            if pid[:-1] != i:
                continue
            article = r["answer"]
            key = anon(pid, article)
            need(key not in out, "冲突")
            out[key] = dict(
                pid=pid,
                id=i,
                author=w,
                text=article,
                probe=probe,
                candidates=scan(article, probe),
            )
    return out
