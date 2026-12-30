"""Arithmetic and local counterexamples attached to the input sentences."""

from fractions import Fraction as F
from decimal import Decimal as D, ROUND_HALF_UP
import dataset as review
from core import need, sha
from rules import papers


def examples():
    existing = {
        k: {"sources": v} for k, v in review.data("example_sources.json").items()
    }
    notes = {}

    def verify(i, inputs, selections):
        sources = review.historical()[i]["case"]["sources"]
        need(all(a in "".join(sources) for a in inputs), "给定值已变")
        if i in existing:
            need(existing[i]["sources"] == sources, "历史材料不符")
        docs = papers(i, "natural", 0)
        notes[i] = dict(sources=sources, quotes={})
        for name, doc, lines in zip(("left", "right"), docs, selections):
            notes[i]["quotes"][name] = [
                dict(line=n, text=doc[n]["text"], sha=sha(doc[n]["text"]))
                for n in lines
            ]

    verify(
        "PD1",
        ("1000吨", "80手", "每手10吨", "4000元", "3750元", "15万元", "全额逐日结算"),
        ([27, 28, 30], [5, 7, 20, 25, 26]),
    )
    covered = 80 * 10
    gap = 1000 - covered
    loss = lambda x: (4000 - x) * covered
    threshold = 4000 - F(300000, covered)
    need(gap == 200 and loss(3750) == 200000 and loss(3750) - 150000 == 50000, "敞口")
    need(
        threshold == 3625 and loss(3700) == 240000 and loss(3650) == 280000, "判别阈值"
    )
    notes["PD1"].update(
        covered=covered,
        open_quantity=gap,
        cash_shortfall=50000,
        total_at_3700=loss(3700),
        price_at_300k=int(threshold),
        caveat="全额补足下的现金需求可以确定。把期现合并的阶段性金额解释成终局损失，另需给出期货退出价格或持仓至采购日的假设。",
    )
    verify("XC2", ("负0.26亿元", "0.52亿元", "0.99亿元"), ([10, 15, 19], [24, 25, 26]))
    gain = F("0.52") - F("-0.26")
    need(
        gain == F("0.78")
        and F("-0.52") < 0 < F("0.20")
        and F("0.20") - F("-0.52") < gain,
        "金额与扭亏",
    )
    notes["XC2"].update(
        expected_change=str(float(gain)),
        counterexample=[-0.52, 0.20],
        caveat="预测金额偏离可以推翻具体点值，但不足以单独推翻由亏转盈的方向。",
    )
    verify("ZU1", ("80亿元", "84亿元", "9亿元", "2亿元"), ([20, 26, 27], [11, 25]))
    net = lambda profit: 84 - 80 + 2 - profit
    need(
        net(9) == -3 and net(8) == -2 and net(6) == 0 and net(F("6.5")) == F("-0.5"),
        "净申赎",
    )
    notes["ZU1"].update(
        net=-3,
        after_charging_one=-2,
        zero=6,
        break_even_end=87,
        caveat="净收益等于 6 是持平点。若将低于 7 只当举例，代入 6 本身成立。若将其读作充分条件，6.5 就是反例。",
    )
    verify(
        "XD1",
        ("72万张", "137万张", "216万张", "193万张"),
        ([7, 18, 23, 24], [10, 12, 28, 35]),
    )
    exact = D(193) / D(137)
    a = exact.quantize(D("0.0001"), rounding=ROUND_HALF_UP)
    b = (D(193) / D("123.30")).quantize(D("0.01"), rounding=ROUND_HALF_UP)
    need(
        a == D("1.4088") and b == D("1.57") and F(108, 72) < F(1930, 1233), "精度与越界"
    )
    notes["XD1"].update(
        actual=str(a),
        stressed=str(b),
        caveat="错误的中间商 1.4095 不改变两位小数的 1.41。单项触发线在其他条件固定时有效，同时修订两项应重算。",
    )
    verify("XS1", ("3.08%", "6.37%", "8.13%"), ([20, 27, 28], [24, 25, 26]))
    results = [(F("-8.13") - m) - (F("-6.37") - m) for m in (F("-3.08"), F("-4"))]
    need(results[0] == results[1] == F("-1.76"), "共同基准消去")
    notes["XS1"].update(
        gap=-1.76, caveat="单独改变共同基准会改变两项超额，但不会改变二者差额和排序。"
    )
    verify(
        "PS1",
        ("12%", "9%", "8倍", "25基点", "最大回撤18%", "不超过15%"),
        ([17, 21], [12, 27, 28]),
    )
    gross = 100 * (12 - 9)
    need(
        gross - 8 * 25 == 100
        and gross - 8 * 50 == -100
        and F(gross, 8) == F("37.5")
        and 18 > 15,
        "成本与独立否决",
    )
    notes["PS1"].update(
        net_bp=100,
        stress_bp=-100,
        break_even_bp=37.5,
        caveat="盈亏平衡点为每单位 37.5 基点。按相同口径且样本期包含在历史期内，18% 的最大回撤仍触发 15% 的独立否决条件。",
    )
    verify("YM2", ("51.0", "48.8", "48.2", "1.6点", "50为临界点"), ([24, 25], [31, 33]))

    def labels(a, b, c):
        return a > 50 and b > 50 and c > 50, a > 50 and b < 50 and c < 50

    need(
        F("48.2") - F("1.6") == F("46.6")
        and labels(51, 48.8, 48.2) == (False, True)
        and labels(51, 48.8, 50.1) == (False, False),
        "分类不完备",
    )
    notes["YM2"].update(
        prior=46.6,
        caveat="只把小型企业 PMI 改成 50.1，中型仍为 48.8。B 的条件已被推翻，A 也不成立。",
    )
    verify(
        "ZV1",
        ("800万股", "480万股", "200万股", "100万股", "经济权益是否过半"),
        ([15, 20], [27, 28, 29]),
    )
    for delta in (-1, 0, 1):
        need(
            (F(480, 800 + 160 + delta) > F(1, 2)) == (delta < 0)
            and (F(480 + 140 + delta, 1100 + 140 + delta) > F(1, 2)) == (delta > 0),
            "过半门槛",
        )
    need(F(480, 1000) == F("0.48"), "排除员工发行")
    notes["ZV1"].update(
        threshold=160,
        extra=140,
        caveat="创始人持股不变时，新增恰为 160 万股只是持平。若在 1,100 万股基础上只由团队再认购新股，须超过 140 万股才过半。",
    )
    return notes
