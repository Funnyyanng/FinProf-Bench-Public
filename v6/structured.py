"""Never backfill the main experiment. Score the alternative format separately."""

from measure import *
from keyed import EDIT

FIELDS = "范围 证据 方法 机制 风险 洞察 边界 表达 领域 严重".split()


def strict_dict(items):
    if len(dict(items)) != len(items):
        raise ValueError("duplicate")
    return dict(items)


def decode_json(raw, j, t):
    invalid = parse_review("", j, t)
    try:
        arr = json.loads(raw, object_pairs_hook=strict_dict)
    except (ValueError, RecursionError):
        return invalid
    if (
        type(arr) != list
        or len(arr) != 3
        or any(type(d) != dict or type(d.get("稿号")) != int for d in arr)
    ):
        return invalid
    if sorted(o["稿号"] for o in arr) != [1, 2, 3]:
        return invalid
    d = next(o for o in arr if o["稿号"] == j)
    if set(d) != set(FIELDS + ["引文", "理由", "稿号"]):
        return invalid
    if any(type(d[k]) != int or d[k] not in range(5) for k in FIELDS):
        return invalid
    if any(type(d[k]) != str or not d[k].strip() for k in ("引文", "理由")):
        return invalid
    q = d["引文"].strip('“”"‘’').strip()
    v = [d[k] for k in FIELDS[:-1]]
    if not q:
        return invalid
    a = t.find(q)
    return dict(
        valid=True,
        strict=True,
        vector=v,
        severity=d["严重"],
        quote=q,
        why=d["理由"],
        offset=a,
        located=6 <= len(q) <= 24 and a >= 0,
        points=score(v),
    )


def named(root):
    allrev = {}
    for m in EDIT:
        for a, i in matrix("ge" if m == "q35" else m):
            v = loadraw("json" + a, m, i, root)["answer"]
            for j, w in enumerate(authors(i, a), 1):
                t = loadraw("write", w, i, root)["answer"]
                allrev[a, i, w, m] = dict(
                    id=i,
                    arm="json" + a,
                    author=w,
                    judge=m,
                    position=j,
                    **decode_json(v, j, t),
                )
    return allrev
