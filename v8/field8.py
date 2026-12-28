"""Scope A. Historical reports are read singly, without author, task ID, gate or grades."""

from core8 import V, archive, assignment, historical_files, MODELS, DUO
from rubric8 import single

# One complete triplet per domain for a supplementary endpoint, no cherry-picking by score.
SUBSET = "YC1 YI1 YM1 XF2 YS1 YV1 XU1 XD1 XQ1 XA1".split()


def jobs():
    tasks, records = archive()
    r = {}
    for (i, w), row in records.items():
        text = row["answer"]
        r["n-" + i + "-" + w] = dict(
            id=i,
            writer=w,
            kind="natural",
            limit=420,
            prompt=single(assignment(tasks[i]), text),
            models=list(MODELS if i in SUBSET else DUO),
        )
    return r


def sources():
    return [V / "field8.py", V / "field.md", *historical_files()]
