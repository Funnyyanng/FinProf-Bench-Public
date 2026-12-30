"""A source-disjoint and topic-disjoint layout diagnostic."""

from collections import Counter
from math import sqrt
from core import need

POSITIONS = ("left", "right")
AUTHORS = ("ds", "ge", "km")
SCALE = 10**12


def admissible(a, b):
    return (
        a["id"] != b["id"]
        and a["domain"] != b["domain"]
        and a["cluster"] != b["cluster"]
        and not (
            set(a["sources"]) & set(b["sources"]) or set(a["hashes"]) & set(b["hashes"])
        )
    )


def folds(rows):
    return {
        i: [j for j, r in rows.items() if admissible(x, r)] for i, x in rows.items()
    }


def shape(line):
    keep = []
    for c in line:
        symbol = "ALNUM" if c.isalnum() else "SPACE" if c.isspace() else c
        if symbol in ("SPACE", "ALNUM") and keep and keep[-1] == symbol:
            continue
        keep.append(symbol)
    return keep


def han(c):
    return (
        "\u3400" <= c <= "\u4dbf"
        or "\u4e00" <= c <= "\u9fff"
        or "\U00020000" <= c <= "\U0002ebef"
        or "\uf900" <= c <= "\ufaff"
    )


def vector(lines, method):
    if method == "length":
        return sum(not c.isspace() for s in lines for c in s)
    need(method in ("shape", "text", "han"), "特征")
    stream = []
    for s in lines:
        if method == "han":
            stream.extend(c for c in s if han(c))
        else:
            stream.extend(
                ["START", *(shape(s) if method == "shape" else list(s)), "END"]
            )
    return Counter(zip(stream, stream[1:]))


def similarity(x, y):
    if type(x) is int:
        return -abs(x - y)
    if len(x) > len(y):
        x, y = y, x
    dot = sum(v * y.get(k, 0) for k, v in x.items())
    norm = sum(v * v for v in x.values()) * sum(v * v for v in y.values())
    return round(SCALE * dot / sqrt(norm)) if norm else 0


def inputs(data, method):
    training = folds(data)
    ids = list(data)
    truth = [AUTHORS.index(w) for x in data.values() for w in x["authors"]]
    features = (
        None
        if method == "prior"
        else [vector(doc, method) for item in data.values() for doc in item["docs"]]
    )
    by = []
    for i, test in enumerate(ids):
        neighbours = [
            2 * j + k
            for j, id_ in enumerate(ids)
            if id_ in training[test]
            for k in (0, 1)
        ]
        need(all(k // 2 != i for k in neighbours), "同题泄漏")
        row = []
        for target in [2 * i, 2 * i + 1]:
            row.append(
                [
                    1 if features is None else similarity(features[target], features[k])
                    for k in neighbours
                ]
            )
        by.append((neighbours, *row))
    return truth, by


def unique(x):
    high = max(x)
    return x.index(high) if x.count(high) == 1 else None


def as_name(v):
    return AUTHORS[v] if v is not None else "review"


def evaluate(block, truth, prior=False):
    neighbours, x, y = block
    counts = [0, 0, 0]
    sx = [0, 0, 0]
    sy = [0, 0, 0]
    for k, v, w in zip(neighbours, x, y):
        m = truth[k]
        counts[m] += 1
        sx[m] += v
        sy[m] += w
    if min(counts) == 0:
        return [None, None], counts, None
    if not prior:
        for h in range(3):
            multiplier = counts[(h + 1) % 3] * counts[(h + 2) % 3]
            sx[h] *= multiplier
            sy[h] *= multiplier
    return [unique(sx), unique(sy)], counts, (sx, sy)


def known_pair(scores, pair):
    if scores is None:
        return None
    x, y = scores
    # Independent of the order used to store the pair.
    a, b = sorted(pair)
    forward = x[a] + y[b]
    backward = x[b] + y[a]
    return None if forward == backward else [a, b] if forward > backward else [b, a]


def count(data, truth, by, method):
    rows = []
    for n, (i, r) in enumerate(data.items()):
        pair = truth[2 * n : 2 * n + 2]
        guesses, counts, scores = evaluate(by[n], truth, method == "prior")
        paired = known_pair(scores, pair)
        hits = [a == b for a, b in zip(pair, guesses)]
        out = dict(
            id=i,
            cluster=r["cluster"],
            domain=r["domain"],
            method=method,
            training=len(by[n][0]) // 2,
            support=counts,
            available=min(counts) > 0,
            named=list(map(as_name, pair)),
            predicted=list(map(as_name, guesses)),
            hits=sum(hits),
            review=guesses.count(None),
            both=sum(hits) == 2,
            known_attempt=paired is not None,
            known_hit=paired == pair,
        )
        rows.append(out)
    return rows


def forecast(train, predicted):
    counts = Counter(train)
    # The projection may assign both documents to one writer. Abstain on equal scores.
    scores = [counts.get(x, 0) for x in predicted]
    if scores[0] == scores[1]:
        return None
    return POSITIONS[int(scores[1] > scores[0])]


def probe(tables, shapes):
    from evidence import groups
    from core import table, sha, DATA
    import dataset as review

    items = review.historical()
    keys = {r["id"]: r for r in table(DATA / "pairs_reference.csv")}
    shapes = {r["id"]: r for r in shapes}
    need(set(shapes) == set(items) == set(keys), "来源对应")
    for i, r in keys.items():
        need(
            all(
                sha(t) == r[side + "_sha"]
                for t, side in zip(items[i]["texts"], POSITIONS)
            ),
            "稿件指纹",
        )
        need(
            shapes[i]["named"] == [r[p] for p in POSITIONS]
            and shapes[i]["cluster"] == items[i]["cluster"],
            "历史来源标记",
        )
    pairs = Counter(tuple(sorted(r[k] for k in POSITIONS)) for r in keys.values())
    major, n = pairs.most_common(1)[0]
    selected = {
        i for i, r in keys.items() if tuple(sorted(r[p] for p in POSITIONS)) == major
    }
    need(
        n == len(selected) == 32 and sum(int(q["hits"]) for q in shapes.values()) == 69,
        "旧稿构成",
    )
    result = dict(
        n=n, others=38 - n, shape_hits=sum(r["hits"] for r in shapes.values())
    )
    detail = []
    for method in ("first", "fixed", "astra"):
        result[method] = {}
        selected_rows = [
            x
            for x in tables["judgments"]
            if x["method"] == method and x["id"] in selected
        ]
        for axis, rows in groups(selected_rows, "axis").items():
            winners = {
                x["id"]: keys[x["id"]][x["decision"]] for x in rows if x["direction"]
            }
            cases = []
            for v in rows:
                i = v["id"]
                other = [
                    q
                    for j, q in winners.items()
                    if items[j]["cluster"] != items[i]["cluster"]
                ]
                shape = forecast(other, shapes[i]["predicted"])
                known = forecast(other, shapes[i]["named"])
                cases.append(
                    dict(
                        method=method,
                        axis=axis,
                        id=i,
                        cluster=v["cluster"],
                        n_train=len(other),
                        decision=v["decision"],
                        direction=v["direction"],
                        projection=shape,
                        known=known,
                        projection_matches=v["decision"] == shape,
                        known_matches=v["decision"] == known,
                    )
                )
            detail.extend(cases)
            result[method][axis] = dict(
                n=len(cases),
                wins=len(winners),
                largest=max(Counter(winners.values()).values(), default=0),
                **{
                    k: dict(
                        chosen=sum(x[k] is not None for x in cases),
                        comparable=sum(
                            x[k] is not None and x["direction"] for x in cases
                        ),
                        same=sum(x[k + "_matches"] for x in cases),
                    )
                    for k in ("projection", "known")
                },
            )
    return result, detail
