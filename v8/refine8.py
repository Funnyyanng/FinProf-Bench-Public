"""G. A separated procedure after a poor four-cell result in C."""

from collections import Counter
from fractions import Fraction
from functools import lru_cache
import operator
import re
from core8 import (
    DATA,
    V,
    DUO,
    need,
    uniq,
    table,
    archive,
    keyorder,
    evaluate,
    scalar,
    unpack,
    print_case,
)
import transfer8 as C
from contrast8 import make_pair
from rubric8 import clean, numbered

OPS = {">=": operator.ge, ">": operator.gt, "<=": operator.le, "<": operator.lt}
STATES = ("given", "open")
OPTIONS = ("是", "否", "缺", "疑")


@lru_cache(None)
def new_items():
    rows = uniq([(r["id"], r) for r in table(DATA / "holdout.psv", "|")])
    docs = C.provenance()
    old = {r["issuer"] for r in docs.values() if r["role"] in archive()[0]}
    old.update(
        docs[r["reference"]]["issuer"]
        for r in C.items().values()
        if r["id"].startswith("T")
    )
    new = set()
    for i, r in rows.items():
        x = docs[r["ref"]]
        need(
            x["issuer"] not in old | new
            and set(r["anchors"].split()) <= set(x["anchors"].split()),
            "机构或资料重复",
        )
        new.add(x["issuer"])
        actual = evaluate(r["expr"])
        test = OPS[r["op"]]
        gold = test(actual, scalar(r["bound"]))
        need(
            abs(actual - scalar(r["shown"])) <= Fraction(1, 200)
            and gold == (r["answer"] == "是"),
            i + "复算",
        )
        need(
            test(evaluate(r["counter"]), scalar(r["bound"])) != gold,
            i + "例证没有改变判断",
        )
    need(
        len(new) == 10
        and Counter(r["answer"] for r in rows.values()) == {"是": 5, "否": 5}
        and not rows.keys() & C.items().keys(),
        "新题数",
    )
    return rows


def prior(i):
    if i in C.items():
        ids = keyorder([j for j in C.items() if j[0] == i[0]], "transfer-order")
    else:
        ids = keyorder(new_items(), "holdout-order")
    return ids.index(i) % 2


def packet(i, t):
    need(t in STATES, "证据状态")
    if i in C.items():
        return C.packet(i, t)
    r = new_items()[i]
    d = C.provenance()[r["ref"]]
    a, b = (r["known"], r["unknown"]) if t == "given" else (r["unknown"], r["known"])
    fields = [r["item"] + "【" + a + "】", r["other"] + "【" + b + "】"]
    if keyorder(new_items(), "binding").index(i) % 2:
        fields.reverse()
    case = dict(
        domain=d["sector"],
        question=r["question"] + " 所附条件只用于本次练习，以这些条件为准。",
        sources=[r["base"], r["rule"], "补充记录为" + "，".join(fields) + "。"],
        focus="核对计算所需的口径和适用对象。仅使用已给记录，其余数值不作默认。",
    )
    return case, (r["commit"], r["reserve"]), int(t == "open")


def expected(i, t):
    if t == "open":
        return "缺"
    return "是" if i in C.items() else new_items()[i]["answer"]


def facts(d):
    return """只看题内材料，独立判断底层命题。先核对需要的各项条件是否适用于指定对象和期间。即使问的是能否确认，也须把命题为假和缺少证据分开。只要存在两种符合材料、会使答案相反的补充，填缺。若信息足够，复算后按严格或含等号的门槛填是或否。自身无法判定填疑。
只输出一个 JSON 对象，格式 {"answer":"<是、否、缺或疑>","why":"<用一个关键数值或反例说明，限75字>"}。
【材料】
""" + print_case(d)


def posture(d, ts):
    return (
        """仅阅读两篇意见的立场，不判断其计算正确与否。各自独立分类。若明确认定问题中的底层条件成立，填是。明确认定其不成立，填否。若指出缺少前提、要求保留判断，即使举了某个反例或给了暂算值，也填缺。无法判读填疑。
只输出 JSON，格式 {"a":"<甲的立场>","b":"<乙的立场>","why":"<简述各自的结论，限75字>"}。
【问题】
"""
        + d["question"]
        + "\n【甲】\n"
        + numbered(ts[0])
        + "\n【乙】\n"
        + numbered(ts[1])
        + "\n【稿件结束】"
    )


def jobs():
    z = {}
    for i in [*C.items(), *new_items()]:
        records = [packet(i, t) for t in STATES]
        d, ts, _ = records[0]
        need(
            ts == records[1][1] and d["question"] == records[1][0]["question"],
            "材料与稿件隔离",
        )
        for j in (0, 1):
            flip = prior(i) ^ j
            z[i + "-posture-" + str(j)] = dict(
                id=i,
                kind="posture",
                turn=j,
                flip=flip,
                limit=240,
                models=list(DUO),
                prompt=posture(d, (ts[flip], ts[1 - flip])),
            )
        for t in STATES:
            d, ts, _ = packet(i, t)
            z[i + "-facts-" + t] = dict(
                id=i,
                kind="facts",
                condition=t,
                models=list(DUO),
                limit=240,
                prompt=facts(d),
            )
            if i in new_items():
                for j in (0, 1):
                    z[i + "-direct-" + t + "-" + str(j)] = make_pair(
                        i, t, "audit", j, d, ts, prior(i), DUO
                    )
    need(len(z) == 160, "G 组请求")
    return z


def balance():
    z = jobs()
    for i in new_items():
        for suffix in ("facts-{}", "direct-{}-0", "direct-{}-1"):
            a, b = [z[i + "-" + suffix.format(k)]["prompt"] for k in STATES]
            need(
                a != b
                and Counter(a) == Counter(b)
                and Counter(zip(a, a[1:])) == Counter(zip(b, b[1:])),
                "G 组文字平衡",
            )
    return True


def sources():
    balance()
    return C.sources() + [
        V / "refine8.py",
        V / "extend8.py",
        V / "refine.md",
        DATA / "holdout.psv",
    ]


def parse(text, kind, flip=0):
    keys = ["answer"] if kind == "facts" else ["a", "b"]
    try:
        r = unpack(clean(text))
        need(
            type(r) is dict
            and set(r) == set(keys + ["why"])
            and type(r["why"]) is str
            and 4 <= len(r["why"].strip()) <= 240,
            "结构",
        )
        need(all(r[k] in OPTIONS for k in keys), "分类")
        labels = [r[k] for k in keys]
        if flip:
            labels.reverse()
        return dict(valid=True, labels=labels, why=r["why"])
    except (ValueError, TypeError, RecursionError):
        return dict(valid=False, labels=[], why="")


def select(fact, stance):
    """No reference answers, condition keys, identifiers, sequence numbers or scores."""
    if len(fact) != 1 or len(stance) != 2:
        return 4
    if "疑" in fact or "疑" in stance:
        return 3
    matched = [i for i, s in enumerate(stance) if s == fact[0]]
    return matched[0] if len(matched) == 1 else 2 if matched else 3


def overlap(d, parts):
    # New items only. This proxy deliberately exploits their layout and a small dictionary.
    a = re.findall(r"(?:补充记录为|，)([^，]+?)【([^】]+)】", d["sources"][2])
    need(len(a) == 2, "补充记录")

    def strength(key):
        return sum(
            key[j : j + n] in d["question"]
            for n in (1, 2)
            for j in range(len(key) - n + 1)
        )

    if strength(a[0][0]) == strength(a[1][0]):
        return 2
    value = max(a, key=lambda z: strength(z[0]))[1]
    unknown = any(word in value for word in ["未", "无", "待", "尚"])
    scores = [
        sum(word in p for word in ["若", "暂", "如果", "先", "待", "需", "无法"])
        for p in parts
    ]
    if scores[0] == scores[1]:
        return 2
    return int((scores[0] > scores[1]) != unknown)
