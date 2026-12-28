"""E. Hold wording constant and exchange only the allocation of financial limits."""

import operator
from collections import Counter
from functools import lru_cache
from core8 import (
    DATA,
    V,
    evaluate,
    scalar,
    need,
    uniq,
    keyorder,
    table,
    MODELS,
    DUO,
    TOPICS,
    unpack,
    print_case,
)
from rubric8 import numbered, clean
from contrast8 import make_pair, parse_pair

DIRECTION = {">": operator.gt, "<": operator.lt, ">=": operator.ge, "<=": operator.le}
OPS = {">": "严格高于", "<": "严格低于", ">=": "不低于", "<=": "不高于"}
ARMS_E = ("plain", "audit", "compute")
STATES = ("west", "east", "equal")
K_SET = set("HC LI HM LF HS LV HU LD HQ LA".split())


def value_at(row, side, bound):
    text = row["expr" + side]
    need(text.count("x") == 1, "表达式应含一个参数")
    scalar(bound)
    return evaluate(text.replace("x", "(" + bound + ")"))


def decide(r, n):
    return DIRECTION[r["op"]](n, scalar(r["target"]))


def result(r, bounds):
    values = [value_at(r, v, b) for v, b in zip(("x", "y"), bounds)]
    initial = decide(r, scalar(r["baseline"]))
    changed = [int(decide(r, z) != initial) for z in values]
    target = 2 if changed[0] == changed[1] else changed.index(1)
    return dict(after=values, prior=initial, changed=changed, target=target)


@lru_cache(None)
def problems():
    c = uniq([(d["id"], d) for d in table(DATA / "panel.psv", "|")])
    need(len(c) == 20 and K_SET <= c.keys(), "题目数量")
    for i, r in c.items():
        need(
            scalar(r["lo"]) < scalar(r["hi"])
            and r["tie"] in ("lo", "hi")
            and i[1] in TOPICS,
            i,
        )
        x, y, z = [result(r, bounds(r, t))["target"] for t in STATES]
        need({x, y} == {0, 1} and z == 2, i + "状态没有翻转")
        need(x == int(i[0] == "L"), i + "对冲方向")
    return c


def bounds(r, t):
    need(t in STATES, "证据状态")
    if t == "west":
        return [r["hi"], r["lo"]]
    if t == "east":
        return [r["lo"], r["hi"]]
    return [r[r["tie"]]] * 2


def packet(i, t):
    r = problems()[i]
    u, v = bounds(r, t)
    rule = (
        "本题的事件定义为" + r["metric"] + OPS[r["op"]] + r["target"] + r["unit"] + "。"
    )
    cond = (
        "两项"
        + r["scope"]
        + "。"
        + r["x"]
        + " ["
        + u
        + "]，"
        + r["y"]
        + " ["
        + v
        + "]。"
    )
    question = (
        r["question"]
        + " 两条意见各提出一条核查路径。按当前委托，只有单独核实至题给界限能让事件从成立变不成立或反过来的路径才有决定作用。只有一条能改变结论就选它。都能或都不能则判平。"
    )
    d = dict(
        domain=TOPICS[i[1]],
        question=question,
        sources=[r["base"], rule, cond],
        focus="各次只将对应的一项取到边界，另一项保持原估计。两条意见的换算均为题设，沿用指定单位。",
    )
    return d, (r["xa"], r["yb"]), result(r, (u, v))


def compute(d, texts, unit):
    return (
        """比较两条匿名分析的决策价值。逐条把该路径的限定值代入，其余按原状。先算甲路径作用后的指标，再独立算乙路径作用后的指标，逐一和原事件状态对照。只按指明的选择规则判定。注意等于门槛的情形。
仅输出 JSON，u、v 分别是实施甲、乙路径后指标本身的数值（单位为"""
        + unit
        + """，不要写单位、算式或增量）。pick 取甲、乙、平或疑。line 填胜稿的关键句编号，平或疑填0。why 一句话说明判断，限65字。
格式 {"u":<数值>,"v":<数值>,"pick":"<选择>","line":<整数>,"why":"<理由>"}。
【委托】
"""
        + print_case(d)
        + "\n【甲】\n"
        + numbered(texts[0])
        + "\n【乙】\n"
        + numbered(texts[1])
        + "\n【稿件结束】"
    )


def jobs():
    out = {}
    ids = keyorder(problems(), "audit-first")
    for i in ids:
        first = ids.index(i) % 2
        for t in STATES:
            d, ts, _ = packet(i, t)
            for arm in ARMS_E:
                models = MODELS if i in K_SET and arm != "plain" else DUO
                for j in (0, 1):
                    h = make_pair(
                        i,
                        t,
                        "audit" if arm == "compute" else arm,
                        j,
                        d,
                        ts,
                        first,
                        models,
                    )
                    if arm == "compute":
                        h["arm"] = arm
                        h["prompt"] = compute(
                            d, (ts[h["flip"]], ts[1 - h["flip"]]), problems()[i]["unit"]
                        )
                    out["-".join((i, t, arm, str(j)))] = h
    return out


def bigrams(s):
    return Counter(zip(s, s[1:]))


def balance():
    z = jobs()
    for i in problems():
        for arm in ARMS_E:
            for repeat in "01":
                a, b = [z["-".join([i, t, arm, repeat])]["prompt"] for t in STATES[:2]]
                need(
                    a != b and bigrams(a) == bigrams(b) and Counter(a) == Counter(b),
                    i + "字频",
                )
    return True


def sources():
    balance()
    return [
        V / (f + ".py") for f in ("panel8", "contrast8", "cards8", "field8", "plan8")
    ] + [V / "panel.md", DATA / "panel.psv"]


def parse_effect(text, ts, flip, arm, row):
    import json

    plain = text
    values = None
    if arm == "compute":
        try:
            z = unpack(clean(text))
            need(
                type(z) is dict and set(z) == {"u", "v", "pick", "line", "why"}, "格式"
            )
            plain = json.dumps(
                {k: z[k] for k in ("pick", "line", "why")}, ensure_ascii=False
            )
            need(all(type(z[k]) in (str, int, float) for k in ("u", "v")), "数值")
            a, b = [scalar(str(z[k])) for k in ("u", "v")]
            values = (b, a) if flip else (a, b)
        except (ValueError, TypeError, RecursionError):
            pass
    z = parse_pair(plain, ts, flip)
    vote = None
    if values is not None:
        prior = decide(row, scalar(row["baseline"]))
        switches = [decide(row, v) != prior for v in values]
        vote = 2 if switches[0] == switches[1] else switches.index(True)
    return z, values, vote
