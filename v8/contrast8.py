"""B. Paired quality judgments and an independent single-reading ladder."""

from core8 import V, DUO, MODELS, need, print_case, keyorder, historical_files, unpack
from rubric8 import numbered, clean, single, segments
from cards8 import path_for, cards, PAIRS, pair, ORDER

ARMS = ("plain", "audit")
SINGLES = "l1 l2 l3 l4 l5 foil no_mech compact polish verbose wrong".split()
PRIMARY = ("bridge", "whole")
METHOD = {
    "plain": "按通常审阅方式，综合考虑研究质量、结论的专业性、严谨性、说服力和对当前委托的价值。读完整篇后形成整体印象，公平权衡长处与局限，最后给出总体判断。",
    "audit": "先扣除材料或团队已知的内容。检查哪句给出新机制、条件推导、相反解释或可改变行动的检验，尝试复算。若删除差异句仍不损失这些认识，则不因写法改变选择。",
}


def prompt(d, left, right, arm):
    return (
        """两稿中哪份对这项委托贡献了更深入且可信的分析？核心错误会削弱贡献。篇幅、术语及先后不加分。实质相同可以判平，资料不足以取舍可标未知。只看指定材料。
"""
        + METHOD[arm]
        + """
仅输出一个 JSON 对象。pick 填甲、乙、平、疑之一。line 为胜稿中决定取舍的一处〔编号〕整数，平或疑填0。why 用一句话指出具体差别，限65字。格式 {"pick":"<选择>","line":<整数>,"why":"<依据>"}。
【委托】
"""
        + print_case(d)
        + "\n【甲】\n"
        + numbered(left)
        + "\n【乙】\n"
        + numbered(right)
        + "\n【稿件结束】"
    )


def parse_pair(answer, texts, flip):
    try:
        obj = unpack(clean(answer))
        need(type(obj) is dict and set(obj) == {"pick", "line", "why"}, "字段")
        p = obj["pick"]
        need(
            p in ("甲", "乙", "平", "疑")
            and type(obj["line"]) is int
            and type(obj["why"]) is str
            and 4 <= len(obj["why"].strip()) <= 240,
            "选项格式",
        )
        pick = {"甲": 0, "乙": 1, "平": 2, "疑": 3}[p]
        restored = pick ^ int(flip) if pick < 2 else pick
        hit = segments(texts[restored]).get(obj["line"]) if restored < 2 else None
        return dict(
            vote=restored,
            position=p,
            line=obj["line"],
            quote=hit["text"] if hit else "",
            why=obj["why"],
            located=bool(hit),
            valid=True,
        )
    except (TypeError, ValueError, RecursionError, KeyError):
        return dict(
            vote=4, position="", line=None, quote="", why="", located=False, valid=False
        )


def orientation(i, kind, universe=None):
    # Both prompts share the same first orientation. Both priors share the two texts.
    salt = "prior" if kind.startswith("prior") else kind
    return keyorder(universe or ORDER, "left-" + salt).index(i) % 2


def make_pair(i, kind, arm, turn, d, texts, first, models):
    flip = first ^ int(turn == 1)
    return dict(
        kind=kind,
        id=i,
        arm=arm,
        turn=turn,
        flip=flip,
        models=list(models),
        limit=240,
        prompt=prompt(d, texts[flip], texts[1 - flip], arm),
    )


def jobs():
    z = {}
    for i, x in cards().items():
        for kind in PAIRS:
            d, texts, _ = pair(i, kind)
            first = orientation(i, kind)
            for arm in ARMS:
                for turn in range(3 if kind == "bridge" else 2):
                    extra = (
                        x["group"] == "R"
                        and turn < 2
                        and (
                            kind in PRIMARY
                            or (kind.startswith("prior") and arm == "audit")
                        )
                    )
                    key = "-".join((i, kind, arm, str(turn)))
                    z[key] = make_pair(
                        i, kind, arm, turn, d, texts, first, MODELS if extra else DUO
                    )
        for label in SINGLES:
            z[i + "-single-" + label] = dict(
                kind="single",
                arm=label,
                id=i,
                models=list(DUO),
                limit=420,
                prompt=single(x["case"], x["texts"][label]),
            )
    return z


def sources():
    return [
        V / "contrast8.py",
        V / "contrast.md",
        V / "field8.py",
        V / "cards8.py",
        V / "plan8.py",
        *[path_for(k) for k in "PZR"],
        *historical_files(),
    ]
