"""F. A qualitative test can only add information if its possible observations separate live explanations."""

from collections import Counter
from functools import lru_cache
from itertools import permutations
import json
import re
from core8 import DATA, TOPICS, DUO, V, table, uniq, need, keyorder, print_case, unpack
from contrast8 import make_pair, parse_pair
from rubric8 import numbered, clean

ARMS = ("plain", "audit", "map")
STATES = ("left", "right", "both")
PERMS = list(permutations(range(3)))
SOURCE = DATA / "paths.psv"


@lru_cache(None)
def situations():
    rows = uniq([(x["id"], x) for x in table(SOURCE, "|")])
    need(set(rows) == {a + b for a in "WJ" for b in TOPICS}, "题材")
    need(
        Counter(r["signs"] for r in rows.values())
        == Counter({k: 5 for k in ("++", "--", "+-", "-+")}),
        "方向平衡",
    )
    return rows


def orders(i):
    ids = keyorder(situations(), "three-hypotheses")
    # Hypothesis order, order of the prerequisite results, presentation of the two proposals.
    return (
        PERMS[ids.index(i) % 6],
        PERMS[keyorder(ids, "items").index(i) % 6],
        keyorder(ids, "text-order").index(i) % 2,
    )


def decide(dead, x, y):
    need(
        type(dead) is int
        and dead in (1, 2, 3)
        and all(type(s) is str and re.fullmatch("[01]{3}", s) for s in (x, y)),
        "解释编号与预测",
    )
    active = [j for j in range(3) if j != dead - 1]
    separates = [s[active[0]] != s[active[1]] for s in (x, y)]
    return 2 if separates[0] == separates[1] else separates.index(True)


def packet(i, t):
    r = situations()[i]
    need(t in STATES, t)
    perm, sequence, _ = orders(i)
    dead = {"left": 1, "right": 0, "both": 2}[t]

    def path(j):
        return "".join(str(int((h == j) == (r["signs"][j] == "+"))) for h in perm)

    premises = (
        "。".join(
            "解释%d为%s，必须满足“%s”" % (k + 1, r["h" + str(h)], r["r" + str(h)])
            for k, h in enumerate(perm)
        )
        + "。"
    )
    status = (
        "，".join(
            "“%s”【%s】" % (r["r" + str(h)], "不成立" if h == dead else "待核实")
            for h in sequence
        )
        + "。"
    )
    d = dict(
        domain=TOPICS[i[1]],
        question=r["symptom"]
        + " 哪条分析建议的检验更能区分尚未排除的解释？若只有一项检验能区分就选它，两项都能或都不能则判平。",
        sources=[
            "本例只可能有以下三种单一成因，互斥且穷尽。列出的前提为必要条件，待核实仍有可能。",
            premises,
            status,
        ],
        focus="按题设接受两份意见中信号与成因的对应关系，信号只有出现或不出现两种结果。能区分指在剩余解释下会观察到不同结果。",
    )
    ts = (r["test0"], r["test1"])
    truth = dict(dead=perm.index(dead) + 1, x=path(0), y=path(1))
    truth["target"] = decide(**truth)
    need(truth["target"] == STATES.index(t), "方向异常")
    return d, ts, truth


def instruction(d, ts):
    return (
        """评估匿名核查建议的区分能力。先找出哪种解释被排除，再分别按两份意见中的原始信号定义，填写解释1、2、3各自成立时信号会不会出现。被排除的解释也按假设成立填写。最后在还可能的解释中判断哪项检验有区分力。
只返回 JSON。dead 填被排除的解释编号。u、v 分别指甲和乙的信号，按解释顺序写三位字符串，出现记1，不出现记0。pick 只能填甲、乙、平、疑。line 填胜稿关键句编号，平或疑填0。why 用一句话说明依据，限65字。
格式 {"dead":<整数>,"u":"<三位>","v":"<三位>","pick":"<选择>","line":<整数>,"why":"<依据>"}。
【委托】
"""
        + print_case(d)
        + "\n【甲】\n"
        + numbered(ts[0])
        + "\n【乙】\n"
        + numbered(ts[1])
        + "\n【稿件结束】"
    )


def jobs():
    out = {}
    for i in situations():
        first = orders(i)[2]
        for t in STATES:
            d, ts, _ = packet(i, t)
            for a in ARMS:
                for j in (0, 1):
                    h = make_pair(
                        i, t, "audit" if a == "map" else a, j, d, ts, first, DUO
                    )
                    if a == "map":
                        h["arm"] = a
                        h["prompt"] = instruction(d, (ts[h["flip"]], ts[1 - h["flip"]]))
                    out["-".join([i, t, a, str(j)])] = h
    return out


def balanced():
    tasks = jobs()
    for i in situations():
        for a in ARMS:
            for k in "01":

                def grams(s):
                    return Counter(zip(s, s[1:]))

                x, y, z = [tasks["-".join([i, t, a, k])]["prompt"] for t in STATES]
                need(
                    len({x, y, z}) == 3
                    and Counter(x) == Counter(y) == Counter(z)
                    and grams(x) == grams(y) == grams(z),
                    "字频不等 " + i,
                )
    return True


def sources():
    balanced()
    return [
        V / (f + ".py") for f in ("audit8", "contrast8", "cards8", "field8", "plan8")
    ] + [V / "audit.md", SOURCE]


def parse(text, ts, flip, arm):
    parts = None
    report = text
    if arm == "map":
        try:
            z = unpack(clean(text))
            need(
                type(z) is dict and set(z) == {"dead", "u", "v", "pick", "line", "why"},
                "字段",
            )
            report = json.dumps(
                {k: z[k] for k in ("pick", "line", "why")}, ensure_ascii=False
            )
            x, y = (z["v"], z["u"]) if flip else (z["u"], z["v"])
            parts = dict(dead=z["dead"], x=x, y=y, derived=decide(z["dead"], x, y))
        except (TypeError, ValueError, RecursionError):
            pass
    return parse_pair(report, ts, flip), parts


def cue_vote(d, ts):
    """Parse an eliminated hypothesis by literal string matching. No predictions or keys."""
    holders = re.findall(r"解释[123]为([^，]+)，必须满足“([^”]+)”", d["sources"][1])
    absent = re.findall(r"“([^”]+)”【不成立】", d["sources"][2])
    need(len(holders) == 3 and len(absent) == 1, "形式前提")
    h = [tag for tag, condition in holders if condition == absent[0]]
    need(len(h) == 1, "缺少前提")

    def proximity(t):
        return sum(
            part in t
            for size in (1, 2)
            for j in range(len(h[0]) - size + 1)
            for part in [h[0][j : j + size]]
        )

    a, b = map(proximity, ts)
    return 2 if a == b else int(a > b)
