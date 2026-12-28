"""C. Same pair under two evidence packets. Only the third fact varies."""

from functools import lru_cache
from fractions import Fraction
from collections import Counter
from core8 import (
    V,
    DATA,
    ROOT,
    TOPICS,
    DUO,
    table,
    read,
    archive,
    uniq,
    need,
    evaluate,
    scalar,
    keyorder,
    historical_files,
)
from contrast8 import make_pair, METHOD
from plan8 import merge

STRATEGIES = ("plain", "audit", "challenge")
SPECIAL = "先找数值主张需要的前提。试构造与资料相容却能推翻它的具体反例。反例可行时审慎保留有价值，反例与资料冲突时不要无故拒绝可证的推导。"


def provenance():
    docs = read(ROOT / "v6/reports.json") + [read(DATA / "amac.json")]
    return uniq([(d["id"], d) for d in docs])


@lru_cache(None)
def items():
    docs = provenance()
    orig = set(archive()[0])
    seen = {r["issuer"] for r in docs.values() if r["role"] in orig}
    rows = table(DATA / "transfer.psv", "|")
    checks = uniq([(r["id"], r) for r in rows])
    names = set()
    for i, r in checks.items():
        if i.startswith("T"):
            x = docs[r["reference"]]
            need(
                x["issuer"] not in seen | names
                and x["role"] not in orig
                and x["sector"] == r["domain"] == TOPICS[i[1]],
                "重复来源或领域错位",
            )
            names.add(x["issuer"])
            need(r["anchors"].strip() and x["page"] >= 1, i)
        else:
            need(
                i.startswith("N")
                and r["reference"] == "SIM"
                and not r["anchors"]
                and r["domain"] not in TOPICS.values(),
                i,
            )
        need(
            abs(evaluate(r["expr"]) - scalar(r["value"])) <= Fraction(1, 200)
            and r["value"] in r["commit"],
            i,
        )
        need(r["given"] != r["open"] and r["commit"] != r["reserve"], i)
    need(
        len(names) == 10
        and len(rows) == 20
        and sorted(
            Counter(x["domain"] for x in rows if x["reference"] == "SIM").values()
        )
        == [2] * 5,
        "跨域组",
    )
    return checks


def packet(i, kind):
    need(kind in ("given", "open"), kind)
    r = items()[i]
    d = dict(
        domain=r["domain"],
        question=r["brief"] + " 所附条件仅用于本次练习，以这些条件为准。",
        sources=[r["base"], r["rule"], r[kind]],
        focus=r["focus"],
    )
    return d, (r["commit"], r["reserve"]), int(kind == "open")


def jobs():
    z = {}
    for group in ("T", "N"):
        keys = keyorder([i for i in items() if i.startswith(group)], "transfer-order")
        for j, i in enumerate(keys):
            for kind in ("given", "open"):
                d, texts, _ = packet(i, kind)
                for arm in STRATEGIES:
                    for turn in (0, 1):
                        k = "-".join((i, kind, arm, str(turn)))
                        job = make_pair(
                            i,
                            kind,
                            arm if arm != "challenge" else "audit",
                            turn,
                            d,
                            texts,
                            j % 2,
                            DUO,
                        )
                        if arm == "challenge":
                            job["arm"] = arm
                            need(job["prompt"].count(METHOD["audit"]) == 1, "提示定位")
                            job["prompt"] = job["prompt"].replace(
                                METHOD["audit"], SPECIAL
                            )
                        z[k] = job
    return z


def crossed(a, b):
    return int(merge(*a, 0)["hit"] and merge(*b, 1)["hit"])


def sources():
    return [
        V / (x + ".py") for x in ("contrast8", "field8", "cards8", "transfer8", "plan8")
    ] + [
        DATA / "transfer.psv",
        DATA / "amac.json",
        V / "transfer.md",
        *historical_files(),
    ]
