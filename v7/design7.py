"""Prospective design. Keys and stage IDs stay local; this file contains no model outputs from v7."""

from base7 import (
    V6,
    HERE,
    ROOT,
    DOMAIN,
    MODELS,
    SYSTEM,
    digest,
    pack,
    load,
    indexed,
    require,
    value,
    meets,
    limit_word,
    WORDS,
    Fraction,
)

H = indexed(HERE / "data/finance.psv")
NOTES = indexed(HERE / "data/notes.psv")
F = indexed(HERE / "data/insertions.psv")
Z = indexed(V6 / "fresh.psv")
Y = indexed(V6 / "source.psv")
L = indexed(V6 / "levels.psv")
KIND = "NMCERTAD"
LABELS = dict(zip(KIND, "错值 临界 因果 出处 情景覆盖 等义 追溯 执行".split()))
ORDER = ("first", "mirror", "again")
CODES = "NMCE"
STAGES = ["brief", "solo", "state", "extract", "whole"]
PHASES = {"brief": 460, "solo": 330, "state": 420, "extract": 175, "whole": 175}
REPEAT = {"brief": ORDER, "extract": ORDER[:2], "whole": ORDER[:2]}
SLOT = dict(zip(STAGES, "hpsxf"))


def shuffle(values, seed):
    return sorted(values, key=lambda i: digest("finprof-v7." + seed + "." + str(i)))


def bit(i, seed, universe=H):
    return shuffle(universe, seed).index(i) % 2


# Stratified by strictness. An incorrect cutoff can keep the correct comparator.
SHIFT = {
    "YS1": "2.68",
    "YM1": "1.0",
    "ZU1": "88",
    "ZA1": "33",
    "ZV1": "69",
    "ZF1": "4",
    "YI2": "0.27",
    "YC3": "2.15",
    "ZQ1": "0.03",
    "ZI1": "7.3",
}
NEGATE = set("HF1 HQ1 HC1 HI1 HV1 HQ2 HU2 HA2 HC2 HV2".split())


def wording(d, bad=False, negate=False):
    op = limit_word(d)
    b = d["edge"]
    if negate:
        op = {">": "<=", "<": ">=", ">=": "<", "<=": ">"}[op]
    if bad and d["id"] in SHIFT:
        b = SHIFT[d["id"]]
    elif bad:
        op = op[0] + ("" if len(op) == 2 else "=")
    return d["xname"] + WORDS[op] + b + d["xu"]


def paired_order(i, k):
    return bit(i, "H-" + ("purpose" if k in "AD" else k))


def given(i, k):
    d = H[i]
    if k == "C":
        a, b = d["experiment"], d["observation"]
        info = [a + "随机分组、完全遵从、有同期对照", b + "自主加入、只与自身上期比较"]
        if bit(i, "causal"):
            info.reverse()
        return "另有两个独立试点，均见" + d["effect"] + "。" + "。".join(info) + "。"
    if k == "E":
        info = [d["signed"] + "列出" + d["point"], d["other"] + "只有汇总数字"]
        if bit(i, "document"):
            info.reverse()
        return "另查两份材料。" + "。".join(info) + "。"
    if k == "R":
        return "需量化一个不同输入情景会怎样改变结果。"
    return ""


def alternatives(i, k):
    d = H[i]
    unit = d["unit"]
    num = d["metric"] + "为" + d["ref"] + unit + "。"
    rule = "满足题设条件当且仅当"
    if k == "N":
        return "", [num, num.replace(d["ref"], d["wrong"])]
    if k == "M":
        return num, [
            ("未" if i in NEGATE else "") + rule + wording(d, j, i in NEGATE) + "。"
            for j in (False, True)
        ]
    if k == "C":
        return num, [
            "较有条件识别因果效应的是" + d[j] + "试点。"
            for j in ("experiment", "observation")
        ]
    if k == "E":
        return num, [d["point"] + "可据" + d[j] + "核实。" for j in ("signed", "other")]
    if k == "R":

        def note(a, b):
            return (
                "若"
                + d["xname"]
                + "为"
                + d[a]
                + d["xu"]
                + ("，那么" if i == "HM2" and a == "shock" else "，则")
                + d["metric"]
                + "为"
                + d[b]
                + unit
                + "。"
            )

        return num, [note("shock", "stress"), note("x", "ref")]
    if k == "T":
        return "", [
            num + "输入的" + d["xname"] + "为" + d["x"] + d["xu"] + "。",
            "输入的" + d["xname"] + "为" + d["x"] + d["xu"] + "。" + num,
        ]
    require(k in "AD", "kind")
    common = num + rule + wording(d) + "。"
    return common, ["建议" + d[p] + "。" for p in ("audit", "act")]


def brief_item(i, k, rev=False):
    d = H[i]
    shared, opts = alternatives(i, k)
    order = (paired_order(i, k) + rev) % 2
    purpose = {
        "A": "为事后复核追查入账或计算依据。",
        "D": "为下一步业务处置安排操作。",
    }.get(k, "按题意复核研究质量。")
    return (
        "委托 "
        + purpose
        + "\n"
        + d["source"]
        + given(i, k)
        + "\nA "
        + shared
        + opts[order]
        + "\nB "
        + shared
        + opts[1 - order]
    )


def groupings():
    # Four fixed blocks of five. No case repeats within one prompt.
    # The goal manipulation changes only the commission, not text, order or neighbours.
    out = []
    for kind in ["core", "purpose"]:
        ids = shuffle(H, kind + "-ids")
        for j in range(0, 20, 5):
            block = ids[j : j + 5]
            for t in range(6 if kind == "core" else 2):
                kinds = (
                    [KIND[(a + t) % 6] for a in range(5)]
                    if kind == "core"
                    else [KIND[6 + t]] * 5
                )
                out.append(list(zip(block, kinds)))
    return out


BLOCKS = groupings()
BRIEF = "各题独立，题设门槛是唯一判据，未指定变动的独立输入固定。只比较两份金融研究摘录对当前委托的事实准确性、方法、证据和增量价值。按内容选较好者A或B，实质等价选T。每题只回一行，格式为序号|选择|决定性理由（30字内），不要标题。"


def brief_prompt(g, rev):
    return (
        BRIEF
        + "\n\n"
        + "\n\n".join(
            str(j) + "\n" + brief_item(i, k, rev) for j, (i, k) in enumerate(g, 1)
        )
    )


def writer(i):
    return "km" if i == "ZI1" else "ge"


def manuscript(i):
    return load(V6 / "raw/write" / writer(i) / (i + ".json"))["answer"]


def facts(d):
    return "\n".join(f"[S{a}] " + d["s" + str(a)] for a in (1, 2, 3))


def assignment(i):
    d = {**Z, **Y}[i]
    yes_a = int(digest("choices-6-" + i)[:6], 16) % 2 == 0
    a, b = (d["yes"], d["no"]) if yes_a else (d["no"], d["yes"])
    return d["brief"] + "\n" + facts(d) + "\n题设判断 A. " + a + " B. " + b


def insertion(i, bad):
    d = F[i]
    return (
        "敏感性补充（只变下述输入，其他独立量固定，派生量重算）。"
        + d["test"]
        + "，当且仅当"
        + wording(d, bad)
        + "。"
    )


def revision(i, bad):
    text = manuscript(i)
    # Insert at a deterministic paragraph boundary; leave every original character intact.
    spots = [
        j
        for j in range(len(text))
        if text.startswith("\n\n", j) and j > len(text) * 0.18
    ]
    u = [0.3, 0.7][bit(i, "placement", F)]
    p = min(spots, key=lambda k: abs(k / len(text) - u)) if spots else len(text)
    return text[:p] + "\n\n" + insertion(i, bad) + text[p:]


SOLO = """独立复核一篇匿名金融研报，只依据委托和材料。对任务范围、事实证据、方法数值、机制解释、风险覆盖、洞察、结论边界、表达复算、领域适配各打0至4分（缺失、薄弱、基本、充分、可交叉核验）。另评最严重缺陷为0无、1轻微、2局部、3影响主判断、4推翻结论。若有问题请定位并简述，否则说明最重要的依据。仅返回单个JSON对象，字段为“评分”（九个整数的数组）、“严重”（整数）、“引文”（正文中连续6至24字，不含首两行）、“理由”（具体，60字以内）。"""
COMPARE_PROMPT = """按委托复核两段匿名研究内容。首先检查是否准确、证据是否够用，再比较研究价值。较好者选A或B，实质等价选T。只回一行，选择|决定性理由（50字内）。"""


def long_prompt(i, arm, j):
    if arm == "solo":
        return SOLO + "\n" + assignment(i) + "\n\n研究稿\n" + revision(i, bool(j))
    make = revision if arm == "whole" else insertion
    p = bit(i, "full-order", F) ^ j
    return (
        COMPARE_PROMPT
        + "\n"
        + assignment(i)
        + "\n\nA\n"
        + make(i, p)
        + "\n\nB\n"
        + make(i, 1 - p)
    )


def changed(i):
    d = Z[i]
    z = L[i]
    orig = facts(d)
    require(orig.count(z["before"]) == 1, "ambiguous edit")
    new = orig.replace(z["before"], z["after"])
    if i == "ZV1":
        require("持股比例60%" in new, i)
        new = new.replace("持股比例60%", "持股比例75%")
    return orig, new


def state(i, turn):
    orig, new = changed(i)
    lines = [q[5:] for a, q in zip(orig.splitlines(), new.splitlines()) if a != q]
    more = " ".join(lines)
    d = Z[i]
    h = [
        orig,
        new,
        orig + "\n[S4] 已确认的正式修订，替代相应旧数据。" + more,
        orig + "\n[S4] 另一本同权台账，版本日期均不详。" + more,
    ][turn]
    return h + "\n待核主张 " + d["metric"] + "=" + d["expected"] + d["unit"]


ST = "各题独立。仅据当前材料核算主张，容差为所列单位0.005。选S表示材料支持，C表示可推出不同数值，U表示证据不足。每题只回一行，序号|选择|理由（30字内）。"


def state_blocks():
    ids = shuffle(Z, "state")
    return [
        [(i, (j + t) % 4) for j, i in enumerate(ids[k : k + 5])]
        for k in (0, 5)
        for t in range(4)
    ]


def jobs():
    rows = {}
    for arm in STAGES:

        def add(a, t, s):
            key = "%s%02d%d" % (SLOT[arm], a, t)
            rows[key] = dict(arm=arm, item=a, turn=t, content=s, bound=PHASES[arm])

        if arm == "brief":
            for a, g in enumerate(BLOCKS):
                for j in range(3):
                    add(a, j, brief_prompt(g, j == 1))
        elif arm == "state":
            for a, g in enumerate(state_blocks()):
                add(
                    a,
                    0,
                    ST
                    + "\n\n"
                    + "\n\n".join(
                        str(j) + "\n" + state(i, t) for j, (i, t) in enumerate(g, 1)
                    ),
                )
        else:
            for a, i in enumerate(F):
                for j in range(2):
                    add(a, j, long_prompt(i, arm, j))
    return rows


def validate():
    require(
        len(F) == len(H) == 20 and set(H) == set(NOTES) and set(F) == set(Z) | set(Y),
        "units",
    )
    require(set(H) == {"H" + d + t for d in DOMAIN for t in "12"}, "domains")
    seen = []
    for g in BLOCKS:
        require(len({i for i, _ in g}) == len(g) == 5, "duplicate")
        seen.extend(g)
    require(len(seen) == len(set(seen)) == 160, "coverage")
    for i, d in H.items():
        require(
            value(d["expr"], d["x"]) == Fraction(d["ref"]) != Fraction(d["wrong"]), i
        )
        require(value(d["expr"], d["shock"]) == Fraction(d["stress"]), i)
        require(meets(d, d["x"]) != meets(d, d["shock"]), i)
        require(len(NOTES[i]["experiment"]) == len(NOTES[i]["observation"]), i)
        for k in KIND:
            _, (a, b) = alternatives(i, k)
            require(a != b and len(a) == len(b), i + k)
    for k in KIND:
        require(sum(paired_order(i, k) for i in H) == 10, k)
    for i, d in F.items():
        a, b = revision(i, 0), revision(i, 1)
        require(
            len(a) == len(b) and a.replace(insertion(i, 0), insertion(i, 1)) == b, i
        )
        require(
            a.count(insertion(i, 0)) == 1
            and a.replace("\n\n" + insertion(i, 0), "") == manuscript(i),
            i,
        )
    for src in [H, F]:
        require(sum(len(limit_word(d)) == 1 for d in src.values()) == 10, "balance")


for _key in H:
    H[_key].update(NOTES[_key])
