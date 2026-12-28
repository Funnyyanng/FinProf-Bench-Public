"""Expose a small local revision when a stable preference is unavailable. No quality label is assigned."""

from itertools import combinations
from core8 import archive, need, read, pack
from rubric8 import segments
from cards8 import cards, pair
from stats8 import groups, mid


def changes(texts):
    need(len(texts) == 2, "比较需要两稿")
    a, b = frames = [list(segments(v).values()) for v in texts]
    n = min(len(a), len(b))
    left = 0
    while left < n and a[left]["text"] == b[left]["text"]:
        left += 1
    right = 0
    while right < n - left and a[-1 - right]["text"] == b[-1 - right]["text"]:
        right += 1
    widths = [len(s) - left - right for s in frames]
    status = (
        "same"
        if max(widths) == 0
        else "local"
        if left + right and max(widths) <= 3
        else "read_all"
    )
    result = dict(
        status=status,
        prefix=left,
        suffix=right,
        clause_counts=[len(a), len(b)],
        changed_window=widths,
        passages=[],
        note={
            "same": "按分句内容未发现差异，不评版式。",
            "read_all": "差异不局限于一个短片段，需通读两稿。",
            "local": "先回读差异句，核对哪条条件会改变结论。定位不证明内容正确或有用。",
        }[status],
    )
    if status == "local":
        for seq in frames:
            result["passages"].append(
                [dict(line=j + 1, **seq[j]) for j in range(left, len(seq) - right)]
            )
    return result


def summary(t):
    rows = []

    def add(pop, i, k, ts, truth=None):
        x = changes(ts)
        y = changes(ts[::-1])
        need(
            x["status"] == y["status"] and x["passages"] == y["passages"][::-1],
            "交换稿序后定位不一致",
        )
        excerpts = ["".join(z["text"] for z in block) for block in x["passages"]]
        ok = None
        if truth is not None:
            expected = [
                "".join(z["text"] for z in segments(h).values()) if h else ""
                for h in truth
            ]
            ok = excerpts == expected
        rows.append(
            dict(
                sample=pop,
                id=i,
                kind=k,
                status=x["status"],
                prefix=x["prefix"],
                suffix=x["suffix"],
                full_clauses=sum(x["clause_counts"]),
                window_clauses=sum(x["changed_window"]),
                exact=ok,
                lines=[[z["line"] for z in blk] for blk in x["passages"]],
            )
        )

    for i, c in cards().items():
        for k in (
            "bridge",
            "whole",
            "test",
            "mechanism",
            "error",
            "identical",
            "compress",
        ):
            _, ts, _ = pair(i, k)
            truth = dict(
                bridge=(c["proof"], c["foil"]),
                whole=(c["proof"], c["foil"]),
                test=(c["test"], ""),
                mechanism=(c["mech"], ""),
                error=(c["proof"], c["bad"]),
            ).get(k)
            add("B", i, k, ts, truth)
    _, original = archive()
    for i, ms in groups(t["manuscripts"], "id").items():
        ordered = sorted(r["writer"] for r in ms)
        for x, y in combinations(ordered, 2):
            add("A", i, x + "-" + y, [original[i, q]["answer"] for q in (x, y)])
    need(len(rows) == 360, "引文定位对数")
    by = {}
    for z in rows:
        by.setdefault(z["kind"] if z["sample"] == "B" else "natural", []).append(z)

    def count(rs):
        return dict(
            n=len(rs),
            local=sum(x["status"] == "local" for x in rs),
            same=sum(x["status"] == "same" for x in rs),
            broad=sum(x["status"] == "read_all" for x in rs),
            exact=sum(x["exact"] for x in rs) if rs[0]["exact"] is not None else None,
            median_window=mid(r["window_clauses"] for r in rs),
            median_size=mid(r["full_clauses"] for r in rs),
        )

    return {k: count(rs) for k, rs in by.items()}, dict(revision_windows=rows)


if __name__ == "__main__":
    import sys, argparse
    from review8 import validate

    p = argparse.ArgumentParser(description="双稿局部修订对照，只定位不择优")
    p.add_argument("file")
    data = read(p.parse_args().file)
    validate(data)
    sys.stdout.buffer.write(pack(changes(data["texts"])))
