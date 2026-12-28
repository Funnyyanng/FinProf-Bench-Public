"""Separate numerical search from interpretation. Keep unmatched anchors and border cases visible."""

from claims8 import candidates
from probe8 import parse_claim, reference
from core8 import DUO, need, sha
from stats8 import confusion


def local_claims(arc):
    gold = reference()
    records = candidates()
    reviews = []
    lines = []
    translated = []
    pred = {}
    for key, _, m, z in arc.records("probe"):
        d = records[key]
        result = parse_claim(z["answer"] if z else "", d["candidates"])
        pred[key, m] = set(result["lines"])
        reviews.append(
            dict(
                key=key,
                id=d["id"],
                writer=d["author"],
                pid=d["pid"],
                model=m,
                saved=z is not None,
                **result,
            )
        )
    for k, d in sorted(records.items()):
        y = set(gold.get(k, {}).get("lines", []))
        q, g = (pred.get((k, m), set()) for m in DUO)
        need((not d["candidates"]) or all((k, m) in pred for m in DUO), "核查意见缺失")
        a = dict(
            key=k,
            id=d["id"],
            writer=d["author"],
            pid=d["pid"],
            question=d["probe"]["question"],
            text_sha=sha(d["text"]),
        )
        outcomes = {
            "any": set(d["candidates"]),
            "q": q,
            "g": g,
            "both": q & g,
            "either": q | g,
        }
        for j, z in d["candidates"].items():
            lines.append(
                dict(
                    **a,
                    line=j,
                    **z,
                    positive=j in y,
                    **{m: j in v for m, v in outcomes.items()},
                    basis=gold[k]["basis"],
                )
            )
        translated.append(
            dict(
                **a,
                n=len(d["candidates"]),
                positive=bool(y),
                **{m: bool(v) for m, v in outcomes.items()},
                **{m + "_anchored": bool(y & v) for m, v in outcomes.items()},
            )
        )
    scoring = lambda rs: {
        k: confusion((x["positive"], x[k]) for x in rs)
        for k in ["any", "q", "g", "both", "either"]
    }
    summary = dict(
        sentences=scoring(lines),
        combinations=scoring(translated),
        valid=sum(x["valid"] for x in reviews),
        scheduled=len(reviews),
        found={
            k: sum(t[k + "_anchored"] for t in translated)
            for k in ["q", "g", "both", "either"]
        },
    )
    return summary, dict(claim_reviews=reviews, claims=lines, opportunities=translated)
