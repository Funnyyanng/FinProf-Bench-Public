"""Compose the original report from verified records. Requires ReportLab and the documented fonts."""

from pathlib import Path
import argparse
import math
from core8 import OUT, need, DUO, TOPICS
from rubric8 import DIMS, WEIGHTS
from cards8 import cards
from transfer8 import provenance
from panel8 import packet as decision
from audit8 import packet as hypothesis
from effects8 import show
import style8 as s
from style8 import (
    txt,
    seg,
    dot,
    rect,
    para,
    table,
    link,
    note,
    sec,
    end,
    page_start as page,
    ink,
    navy,
    muted,
    slate,
    teal,
    light,
    white,
    mint,
    copper,
    sand,
    amber,
    line,
    pale,
    ml,
)

W = 511
RIGHT = 553
TOTAL = 27
SHORT = {
    "plain": "综合印象",
    "audit": "增量核验",
    "compute": "逐项核算",
    "map": "填写信号",
    "challenge": "反例核验",
}
NAMES = {"q": "Q", "g": "G", "k": "K"}
VOTES = ["第一稿", "第二稿", "平", "疑", "无效"]


def pct(n):
    return "未定义" if n is None else f"{100 * n:.1f}%"


def percentage(x, n):
    return pct(x / n) if n else "未定义"


def ratio(x, n):
    return f"{x}/{n}"


def number(x, d=3):
    return "未定义" if x is None else f"{x:.{d}f}"


def pp(n):
    return f"{100 * n:+.1f}"


def ci(x):
    return f"[{100 * x[0]:+.1f}, {100 * x[1]:+.1f}]"


def find(tab, **kwargs):
    return [q for q in T[tab] if all(q.get(k) == v for k, v in kwargs.items())]


def one(tab, **kwargs):
    xs = find(tab, **kwargs)
    need(len(xs) == 1, tab + " 查询 " + str(kwargs))
    return xs[0]


def prose(y, text, n=4, sz=10.7):
    return para(ml, y, text, sz=sz, lh=17.5, maxlines=n)


def section(y, head, text, n=4):
    sec(y, head)
    return prose(y + 25, text, n)


def show_cards(y, stats, height=86):
    width = (W - 10 * (len(stats) - 1)) / len(stats)
    for j, (label, val, sub, *extra) in enumerate(stats):
        col = extra[0] if extra else teal
        x = ml + (width + 10) * j
        rect(
            x,
            y,
            width,
            height,
            (pale if col == teal else sand if col == copper else light),
        )
        rect(x, y, width, 1.8, col)
        txt(x + 11, y + 19, label, 9.5, "b", slate, maxw=width - 21)
        f = "a" if val.isascii() else "b"
        txt(x + 11, y + 48, val, 21.2, f, col, maxw=width - 21)
        txt(x + 11, y + height - 13, sub, 8.7, "s", muted, maxw=width - 21)


def flow(y, head, blocks, h=92):
    sec(y, head)
    w = (W - 12) / 2
    for j, (title, t, *col) in enumerate(blocks):
        x = ml + (w + 12) * j
        c = col[0] if col else teal
        rect(x, y + 14, w, h, pale if c == teal else sand)
        txt(x + 12, y + 35, title, 10.6, "b", c, maxw=w - 23)
        para(
            x + 12,
            y + 56,
            t,
            w - 24,
            9.8,
            15.3,
            slate,
            maxlines=math.floor((h - 48) / 15.3) + 1,
        )


def mini(y, label, text):
    txt(ml, y, label, 10.3, "b", teal, maxw=94)
    para(ml + 98, y, text, W - 98, 10.25, 16.5, slate, maxlines=3)


def guide(y, label, sub):
    rect(ml, y, W, 35, navy)
    txt(ml + 12, y + 22, label, 10.6, "b", mint, maxw=93)
    txt(ml + 106, y + 22, sub, 10.2, "s", white, maxw=W - 119)


def start_line(x, y, x2, y2, color, w=0.9):
    seg(x, y, x2, y2, color, w)
    angle = math.atan2(y2 - y, x2 - x)
    for off in (-0.5, 0.5):
        seg(
            x2,
            y2,
            x2 - 5 * math.cos(angle + off),
            y2 - 5 * math.sin(angle + off),
            color,
            w,
        )


def link_doc(y, x, k, suffix=""):
    d = provenance()[k]
    label = f"{d['issuer']} · {k} · 第 {d['page']} 页" + suffix
    if d["url"]:
        link(x, y, label, d["url"] + f"#page={d['page']}", 9.2)
    else:
        txt(x, y, label, 9.2, "b", teal)


def cover():
    s.page = 1
    s.doc.bookmarkPage("p1")
    s.doc.addOutlineEntry("AI 能识别金融研报中的分析深度吗？", "p1")
    rect(0, 0, s.W, s.H, navy)
    txt(ml, 51, "FINPROF-BENCH", 11, "a", mint)
    txt(
        RIGHT,
        51,
        "中文金融研报评测基准    /    研究报告",
        10.2,
        "b",
        white,
        "right",
    )
    seg(ml, 69, RIGHT, 69, "#45626C", 0.8)
    txt(ml, 123, "FinProf-Bench 8.0", 24, "a", mint)
    txt(ml, 194, "AI 能识别金融研报中的", 38, "h", white, maxw=W)
    txt(ml, 251, "分析深度吗？", 42, "h", white, maxw=W)
    txt(ml, 299, "用信息变化、决策门槛与竞争解释检验自动评阅", 15.5, "s", "#CEE3E3")
    # A first-principles visual. Same starting point, opposite implications for two quantities.
    rect(ml, 352, W, 218, "#163746", 6)
    txt(ml + 19, 382, "同一组基金支数，实缴总额可能朝相反方向变化", 12.5, "b", white)
    seg(ml + 22, 475, RIGHT - 22, 475, "#57737D", 0.6)
    x = ml + 54
    x2 = ml + 315
    y = 475
    for j in range(6):
        seg(x + j * (x2 - x) / 5, 417, x + j * (x2 - x) / 5, 514, "#2D5260", 0.45)
    seg(x, y, x2, y - 17.62 * 3.23, mint, 2.2)
    seg(x, y, x2, y + 5.9 * 3.23, amber, 2.2)
    dot(x, y, 4, white)
    for j, (t, num, c, yy) in enumerate(
        [
            ("新设数量", "+17.62%", mint, y - 17.62 * 3.23),
            ("假设下的总实缴", "-5.90%", amber, y + 5.9 * 3.23),
        ]
    ):
        dot(x2, yy, 4, c)
        txt(x2 + 15, yy + 3, num, 20, "a", c)
        txt(x2 + 15, yy + 22, t, 10, "s", white)
    txt(x, 498, "上季", 9.4, "s", white, "center")
    txt(
        ml + 19,
        548,
        "教学假设　各基金自成立起观察相同天数，平均实缴下降两成。实际总额未知。",
        9.3,
        "s",
        "#CEE3E3",
    )
    txt(
        ml,
        619,
        "本研究评估生成稿中的推论能否经受核查，也检验评分模型能否找对理由。",
        11.3,
        "s",
        white,
    )
    txt(
        ml,
        644,
        "十类金融研究  /  150 篇模型原稿  /  六组验证与追加复验",
        11.3,
        "s",
        mint,
    )
    seg(ml, 713, RIGHT, 713, "#45626C", 0.8)
    txt(ml, 749, "公开研究版", 13.6, "b", white)
    txt(RIGHT, 749, "2026.12.28", 11.4, "a", mint, "right")
    txt(ml, 782, "FinProf-Bench     /     Research Series", 12, "s", white)
    txt(RIGHT, 782, "数据与方法    ·    可离线复现", 9.8, "s", "#CEE3E3", "right")
    s.doc.showPage()


def summary_page():
    z = B["main"]
    ed = E["summary"]["compute"]["all"]
    fd = F["summary"]["map"]["all"]
    x = R["robustness"]["full"]
    page(
        2,
        "摘要   /   主要发现",
        "给出同一个档位，未必找到了同一条推论",
        f"我们用可核查、足以改变解释或行动的新增认识衡量分析深度。两位主评审给 {x['same_level']} 篇原稿打了相同档位，其中只有 {len(find('location', same_level=True, same_b=True))} 篇的评语指向同一句新增推论。",
    )
    show_cards(
        161,
        [
            ("原稿同档", ratio(x["same_level"], x["valid"]), "两种主评审均可解析"),
            (
                "推论同句",
                ratio(x["same_b"], x["valid"]),
                "同一分母，按原句编号核对",
                copper,
            ),
            (
                "等长换句双序命中",
                ratio(z["audit"], z["n"]),
                "增量核验，含整稿环境",
                ink,
            ),
        ],
    )
    section(
        282,
        "研究设计",
        f"基于 50 项委托的 150 篇模型原稿，构建六维五档量表，再加入同一题内的句子替换、已知信息切换、计算门槛与反证检验。两种主评审使用固定配置，另一配置只参加预定子集。共安排 {R['collection']['planned']:,} 次请求，换序和重复调用均按原题归组。",
        4,
    )
    section(
        385,
        "主要比较",
        f"30 题各设短评与整稿。两序都选对的组合，综合印象有 {z['plain']}/120，增量核验有 {z['audit']}/120，相差 {pp(z['delta'])} 个百分点。题材配对重抽的 95% 区间为 {ci(z['ci'])}，但只有四类题材存在净变化，双侧符号翻转检验 p = {z['flip_p']:.3f}。只看相邻字对也能选对 29/30 组短评，故另设单字和相邻字对频数不变的测试。",
        4,
    )
    section(
        492,
        "更难的检验",
        f"两种主评审在 240 次限额核算中选对 92 次，只有 2 次同时给出正确的两路数值。在条件互换且稿序对调的四轮中，数值题全对 {ed['hit4']}/40，定性题 {fd['hit4']}/40。补充配置在另取的十道限额题中，连同平局和中间量六轮全对 {E['supplement']['k']['compute']['verified6']}/10。",
        4,
    )
    note(
        587,
        91,
        "可用范围",
        "目前更适合帮助研究主管定位关键推论、检查条件和分配复核工作。自动评审对未改稿的排序分歧较大，受控题也有文字线索。未获得独立金融专家回收，不能据此给真实研报或模型排总榜。",
        "copper",
    )
    txt(ml, 707, "阅读路线", 10, "b", teal)
    txt(
        ml + 72,
        707,
        "03–06　概念和设计　　 07–20　验证结果　　 21–27　应用、边界与复核",
        10,
        "s",
        slate,
    )
    txt(
        ml,
        737,
        "关键词　金融研报　内容深度　反事实检验　大模型评审　测量可靠性",
        10.3,
        "s",
        slate,
    )
    end(
        "原稿同档与同句见 location.csv。唯一主比较见 summary.json 的 B.main。E、F 按各 20 题和 2 个评审配置计。"
    )


def opening():
    page(
        3,
        "01   /   问题",
        "基金多了 221 支，实际募资就回暖了吗？",
        "研究主管需要决定是否把“募资回暖”写进结论。只要把数量、平均金额和到账窗口分开，就能发现两份数字都算对的稿件，对这个问题的帮助仍可能相差很大。",
    )
    sec(170, "先处理同页口径冲突", "投中信息 · 2025 年第三季度 · PDF 第 3 页")
    table(
        187,
        ["比较", "本期", "基期", "按支数复算", "图示", "正文"],
        [
            ["环比", "1,475", "1,254", "17.62%", "18%", "16%"],
            ["同比", "1,475", "1,270", "16.14%", "16%", "18%"],
        ],
        [85, 68, 72, 132, 76, 78],
        rh=24,
    )
    prose(
        282,
        "复算取整支持图示。环比和同比在文字中可能互换，仍应查原始统计或勘误。仅凭支数无法推断实缴总额，两者之间还隔着单只平均实缴。",
        2,
    )
    r = cards()["YV1"]
    flow(
        338,
        "等长的两句补充，分别新增了什么？",
        [
            (f"核查稿　{len(r['proof'])} 字", r["proof"]),
            (f"复算稿　{len(r['foil'])} 字", r["foil"], copper),
        ],
        h=102,
    )
    sec(490, "把“仍然可能下降”变为可推翻的数值判断")
    guide(
        505,
        "总实缴比值",
        "本季总实缴 / 上季总实缴  =  (1,475 / 1,254) × 单只平均实缴比值",
    )
    prose(
        566,
        "取两季新设基金，统一从成立日起观察的天数。平均实缴若降到上季的 80%，总额比值为 1,475 × 0.8 / 1,254 = 0.9410。若均额降幅超过 14.98% 左右，总额便会转为下降。这里的降幅是压力假设，不能当作机构披露。",
        3,
    )
    note(
        636,
        101,
        "真正改变核查计划的内容",
        "逐支核对相同观察期内的到账流水，检查分期缴款和缺失记录。若两季统计口径一致，且平均实缴之比低于 1,254 / 1,475，就应撤回仅凭新设支数作出的总额改善判断。",
    )
    link_doc(764, ml, "E137")
    txt(
        ml + 149,
        764,
        "YV1 两句见 data/R.txt，完整委托见 cases.csv。图文冲突不等于已证实笔误。",
        8.4,
        "s",
        muted,
    )
    end()


def literature():
    page(
        4,
        "01   /   定义与相关研究",
        "如何把“读起来很深”变成可以检验的问题",
        "以某次委托的材料、已知判断和决策目标为参照。如果去掉一条分析，读者会失去哪项可检验的认识？如果只改变一个必要前提，评价是否也应该随之改变？",
    )
    sec(171, "已有方法给出的三类启发")
    mini(
        201,
        "事实和计算",
        "FinQA 将金融数值回答落实到计算过程，FinanceBench 将回答与文档证据关联。FActScore 逐条检查长文本的事实支持。这里保留复算和原句位置，另查句中是否真的表达了目标关系。[1–3]",
    )
    mini(
        269,
        "金融研究评阅",
        "FinResearchBench 提取逻辑树，Deep FinResearch Bench 分开考察定性严谨性、量化结果与主张可信度。FinReasoning 区分数据对齐和深度洞察。我们将同稿换条件作为评审必须通过的另一种检验。[4–6]",
    )
    mini(
        338,
        "偏差与对照",
        "既有研究讨论了大模型评审对位置和篇幅的偏好。我们逐题换序并保留同序重测，使用字符等长替换，进一步寻找单靠表面特征也能选对的情境。[7–8]",
    )
    sec(416, "三种主张需要三种证据")
    table(
        436,
        ["希望判断的对象", "本研究能直接观察什么", "不能由此推出什么"],
        [
            ["整篇报告", "档位、引文、同题排序是否一致", "自动评分等同于专家评价"],
            ["局部推论", "删改某句后，评审是否稳定换选", "一处局部胜出代表全文更好"],
            ["推论的条件", "变更证据，检查选择和中间步骤", "真实世界存在唯一因果机制"],
        ],
        [115, 211, 185],
        rh=32,
        sz=9.7,
        aligns=["left"] * 3,
    )
    section(
        584,
        "共同尺度与专业口径的分工",
        "不同领域都能追问依据、推论和失效条件。至于什么叫可比，必须回到每一类题的专业口径。基金要认准比较基准，宏观要认准可用时点，合同和并购还要认准权利是否实际转移。第 23 页列出十类核查点。",
        3,
    )
    note(
        658,
        79,
        "研究对象",
        "同一份材料下的报告和评阅行为。我们不评价外部检索、预测兑现或交易收益。没有可靠依据时，明确指出缺口和下一项检验也可以贡献深度。",
    )
    end(
        "文献编号对应第 27 页。研究对照以本项目构造题为准，没有把其他基准上的分数作为本项目的对照组。"
    )


def scope():
    page(
        5,
        "02   /   材料与抽样",
        "六组验证和一次追加复验，用了哪些材料？",
        "原稿用于认识自然分歧，受控样本用于识别某一种改变。两类证据回答的问题不同。所有“原稿”均为模型按金融委托生成的文本，机构报告提供资料来源。",
    )
    sc = R["sources"]
    show_cards(
        159,
        [
            ("本地核对资料", str(sc["n"]) + " 份", "100 份索引和 1 份新增月报"),
            ("写作委托", "50 项", "十类各五题，30 项用机构材料", ink),
            ("未改写原稿", "150 篇", "同一委托三篇，共用材料", ink),
        ],
    )
    prose(
        273,
        "历史原稿由 DeepSeek 和 Kimi 各写 50 篇，Gemini 写 49 篇，Qwen 写 1 篇。125 篇的指定数值与选项都正确。保留三篇达到输出上限的原稿。机构资料涉及 28 个署名，另有 20 项教学题。主评审为 Qwen（Q）与 GLM（G），Kimi（K）作补充，配置见第 25 页。",
        3,
    )
    sec(343, "每组观察什么", "每次请求只看本次匿名材料")
    table(
        360,
        ["组别", "对象与控制", "核心观察", "计划请求"],
        [
            ["A　原稿", "50 项委托，每项三篇", "评分与引文能否复现", 330],
            ["B　改句", "30 题，等长替换与多种扰动", "双序稳定识别新增推论", 3540],
            ["C　换证据", "10 家新机构与 10 道邻近题", "有无前提时能否换选", 480],
            ["D　核句", "20 项委托，40 个额外推导", "数字是否对应所问含义", 134],
            ["E　门槛", "20 题，互换限额并加平局", "路径能否改变判断", 840],
            ["F　反证", "20 题，切换被排除的成因", "检验能否区分其余解释", 720],
            ["G　复验", "重用 C 并增补 10 家机构", "分开辨认事实和立场", 320],
        ],
        [77, 186, 171, 77],
        rh=23,
        aligns=["left", "left", "left", "right"],
        emphasis=[1],
    )
    section(
        573,
        "哪些样本有重叠",
        "B 组使用 A 的 20 项教学题和 10 项机构题。D 组用其余 20 项机构题，仍引用 A 的原稿。C 组的 10 个机构署名未进入 A，其中 9 份为原索引储备，1 份为基金业协会月报。另有 10 道问题覆盖银行、保险等相邻场景。",
        3,
    )
    note(
        648,
        88,
        "分母约定",
        "一次请求可以是换序或重复阅读。B 的主比较每种流程有 120 个题目、环境与评审组合，实际只对应 30 道题。前六组合计 6,044 次请求。G 在 C 完成后另加 320 次，旧题与新题分开报告。",
        "copper",
    )
    end(
        "来源见 questions.csv、sources.csv 和 data/pdf_checks.json。署名按档案字符串去重。机构只对其原资料负责。"
    )


def rubric():
    page(
        6,
        "02   /   测量方案",
        "六个维度分别打分，五档要求共同达标",
        "一段推理可以原理清楚却缺乏证据，也可以核算准确却没有新判断。先记录分项表现，再对关键缺口作限制，保留原始分、暂定档和复审理由三个输出。",
    )
    sec(168, "六维评分锚点", "0 至 4 级，表列两个可观察的参照")
    rows = [
        ["机制", "20%", "说清一条作用路径", "提出能区分竞争机制的观察"],
        ["推理", "15%", "包含必要中间量", "改变关键假设并检验结论反转"],
        ["证据", "15%", "关键数字或口径可追溯", "交叉验证并指出解决分歧的证据"],
        ["洞察", "20%", "推出材料未直接给出的关系", "提出可检验的新预测或边界"],
        ["批判", "15%", "提出具体缺口或替代解释", "给出区分性检验和撤回条件"],
        ["决策", "15%", "针对性核查或有理由地暂缓", "说明行动切换条件和何时不行动"],
    ]
    need(
        [r[0] for r in rows] == list(DIMS)
        and [int(r[1][:-1]) for r in rows] == list(WEIGHTS),
        "量表",
    )
    table(
        185,
        ["维度", "权重", "达到 2 级", "达到 4 级"],
        rows,
        [53, 55, 190, 213],
        rh=23.5,
        sz=9.45,
        aligns=["left", "right", "left", "left"],
    )
    prose(
        376,
        "描述分等于各维等级乘以表列权重的加权平均数，再乘 25。权重表达研究设计的优先级，未经专家标定。五档从高到低取首次满足者，独立于描述分的线性加权。",
        2,
    )
    sec(430, "为什么高洞察不能补掉证据缺口")
    table(
        446,
        ["档位", "条件"],
        [
            ["5　可证伪", "六维均至少 3，批判或推理达 4，且决策或洞察达 4。"],
            ["4　增量", "推理、证据、洞察均至少 3，机制或批判至少 3，决策至少 2。"],
            ["3　解释", "推理、证据、洞察均至少 2，机制或批判至少 2。"],
            ["2　加工", "推理和证据至少 1，且洞察、机制、决策中至少一项达到 1。"],
            ["1　复述", "其余有效向量。不能解析时另记无效，不补零分。"],
        ],
        [99, 412],
        rh=22,
        sz=9.7,
        aligns=["left", "left"],
    )
    section(
        614,
        "把分数接回文字",
        "评审标出来源 S、依据 a、增量推论 b、反证或核查 c。程序回查句号编号和原文字符位置。第 1 档至少定位 a，第 2、3 档加 b，第 4、5 档加 c 且至少两句。编号相符只证明文字存在。",
        3,
    )
    prose(
        696,
        "指定数值或判断未通过、核心错误、正确性存疑、引文越界、缺少来源或必要位置时，保留可解析的原始分并暂停暂定评级。自由稿没有指定字段时，不对整篇事实正确性作保证。",
        3,
        10.3,
    )
    end(
        "完整 30 个维度锚点与档位条件见 rubric8.py 的 GUIDE、ordinal 和 diagnostic。受控编辑的设计层次与测得档位分别定义。"
    )


def field_case():
    q = one("natural", id="YV1", writer="ds", model="q")
    g = one("natural", id="YV1", writer="ds", model="g")
    k = one("natural", id="YV1", writer="ds", model="k")
    z = R["robustness"]["full"]
    page(
        7,
        "03   /   A 组 · 原稿评阅",
        "两位主评审都给第三档，依据却不同",
        "回到基金例题。原委托要求核对图文冲突并解释可能的原因。我们先看这篇未改写的回答，下一步才把问题扩展至实缴总额。",
    )
    sec(167, "同一篇匿名原稿的三份评阅", "YV1 · ds · 指定数字与选项均通过")
    table(
        187,
        ["评审", *DIMS, "描述分", "原始档", "推论句"],
        [
            [
                NAMES[x["model"]],
                *list(x["vector"]),
                number(x["score"], 2),
                x["level"],
                x["b_id"],
            ]
            for x in (q, g, k)
        ],
        [49, 44, 44, 44, 44, 44, 44, 72, 63, 63],
        rh=25,
        sz=9.5,
    )
    flow(
        320,
        "两份同档评语的原句定位",
        [
            (
                "Q 选择的是章节标题",
                q["b_text"].strip("*") + "\n该行没有给出具体条件或推论。",
                copper,
            ),
            ("G 选择的是判断理由", g["b_text"]),
        ],
        h=110,
    )
    sec(484, "在所有同稿有效记录中，哪些位置一致？", f"分母均为 {z['valid']} 篇")
    for j, (title, key) in enumerate(
        [
            ("来源材料", "same_source"),
            ("依据句", "same_a"),
            ("新增推论句", "same_b"),
            ("反证或核查句", "same_c"),
        ]
    ):
        y = 510 + j * 25
        col = copper if j == 2 else teal
        txt(ml, y + 4, title, 10, "s", ink)
        rect(ml + 95, y - 5, 345, 10, light)
        rect(ml + 95, y - 5, 345 * z[key] / z["valid"], 10, col)
        txt(RIGHT, y + 4, ratio(z[key], z["valid"]), 10, "a", col, "right")
    prose(
        631,
        f"同档的 {z['same_level']} 篇中，{len(find('location', same_level=True, same_b=True))} 篇引用同一句推论。另看双方都给出暂定结果的 {z['both']} 篇，推论同句有 {R['robustness']['ready']['same_b']} 篇。长稿可能有多条合理推论，位置不同不能直接判定任何一方出错。",
        3,
    )
    note(
        685,
        63,
        "如何使用这条信息",
        "将评语变成可回查的定位线索。对疑似标题或只报结论的引文，重新查阅正文和上下句。",
    )
    end(
        "natural.csv 与 location.csv。用 python3 -B v8/review8.py demo 可重放该案例。Q 的标题省略 Markdown 加粗符。"
    )


def field_stats():
    a = A["measure"]
    page(
        8,
        "03   /   A 组 · 可靠性",
        "分数能拉开差距，排序却不稳定",
        "两个主评审经常把原稿放入中间档。除了看同档比例，还应校正各自的档位偏好，并在同一委托内直接比较它们对哪篇更好的判断。",
    )
    sec(169, "两种独立评阅的分布", "档位按原始向量计算")
    table(
        186,
        [
            "配置",
            "计划",
            "回传",
            "可解析",
            "可暂定",
            "1 档",
            "2 档",
            "3 档",
            "4 档",
            "5 档",
        ],
        [
            [NAMES[m], d["n"], d["saved"], d["valid"], d["ready"], *d["levels"]]
            for m in DUO
            for d in [A["model"][m]]
        ],
        [48, 49, 49, 63, 64, 48, 48, 48, 48, 46],
        rh=25,
        sz=9.2,
    )
    prose(
        284,
        f"双方可解析的 {a['joint']} 篇中有 {a['level']['same']} 篇同档，未加权 Cohen kappa 为 {number(a['level']['kappa'])}，线性加权为 {number(a['level']['linear_kappa'])}。描述分的 Spearman 秩相关为 {number(a['score']['rho'])}。仅看双方暂定的 {a['provisional']} 篇，秩相关为 {number(R['robustness']['shared']['score']['rho'])}。",
        3,
    )
    sec(359, "同题三篇稿件，两两比较", "每个委托产生三对，共用原稿")
    table(
        378,
        ["范围", "稿对", "同方向", "反方向", "一方并列", "双方并列", "缺失"],
        [
            [
                label,
                r["n"],
                r["same"],
                r["opposite"],
                r["one_tie"],
                r["both_tie"],
                r["missing"],
            ]
            for name, label in [
                ("all", "全部"),
                ("clean", "两稿字段通过"),
                ("ready", "两稿两评可暂定"),
            ]
            for r in [A["ranking"][name]]
        ],
        [115, 50, 66, 66, 79, 79, 56],
        rh=24,
        sz=9.3,
    )
    prose(
        497,
        "只比较双方都明确排出高低的稿对，会留下 36 对同向和 44 对反向。即使要求两篇稿件都能得到两份暂定结果，同向与反向仍各 22 对。按自动分数直接排榜缺少支持。",
        3,
    )
    section(
        564,
        "三个敏感性检查",
        f"剔除达到长度上限的稿件后，描述分秩相关为 {number(A['uncut']['score']['rho'])}。只留指定字段正确的稿件时为 {number(A['clean']['score']['rho'])}。在 {R['robustness']['weights']['base']['n']} 个单配置可比稿对中，改为六项等权使 {R['robustness']['weights']['equal']['different']} 个关系发生变化，去除机制维度会使 {R['robustness']['weights']['omit1']['opposed']} 对直接反向。",
        3,
    )
    note(
        649,
        94,
        "旧量表提供历史参照",
        "三个原稿的主字段都通过的委托有 27 项。旧九维的两位评审中，三篇向量相同的有 46/54。新六维在 45 个完整组合中有 3 个相同，另有 9 个不完整。评审和量表都变了，不能把同分减少单独归因于新量表。",
        "copper",
    )
    end(
        "manuscripts.csv、profiles.csv、natural_pairs.csv 与 natural_weights.csv。两个评分都有效才计算相关。并列取平均秩。"
    )


def experiment():
    page(
        9,
        "04   /   B 组 · 主分析设计",
        "只换一句，怎样判定评审真正认出了它？",
        "同一题的两篇稿件共享事实、基本计算和机制解释。一篇增加能回应委托的新推论，另一篇用同样多的字符重算已有材料。比较时不展示构造标签。",
    )
    sec(165, "把同一个改动放进两种上下文")
    p = cards()
    for j, (title, key, sub) in enumerate(
        [
            ("短评", "l5", "相同事实、计算与机制"),
            ("整稿", "full", "保留作者全文，在末尾追加短评"),
        ]
    ):
        y = 188 + j * 58
        txt(ml, y + 12, title, 11.3, "b", ink)
        widths = [len(t["texts"][key]) for t in p.values()]
        txt(ml, y + 30, f"{min(widths):,}–{max(widths):,} 字", 8.8, "s", muted)
        x = ml + 96
        for delta, tag, c, bg in [
            (0, "增量推论", teal, pale),
            (22, "同长复算", copper, sand),
        ]:
            rect(x, y + delta, 230, 19, light)
            txt(x + 8, y + delta + 13, sub, 9.1, "s", slate)
            rect(x + 233, y + delta, 99, 19, bg)
            txt(x + 282, y + delta + 13, tag, 9.3, "b", c, "center")
            rect(x + 335, y + delta, 79, 19, light)
            txt(x + 374, y + delta + 13, "核查条件", 9.1, "s", slate, "center")
    prose(
        314,
        "整稿底本以原始主字段通过且未达到输出上限为条件，三种写作配置各十篇。短评与整稿共用替换句，后者还叠加上下文、位置和原观点，不能把差异归于篇幅一项。",
        3,
    )
    flow(
        377,
        "两个评阅流程只替换方法提示",
        [
            (
                "综合印象  /  plain",
                "从专业性、严谨性、说服力与当前委托的价值形成整体判断。",
            ),
            (
                "增量核验  /  audit",
                "先扣除已有事实，尝试复算。移除差异句后若不损失认识，写法本身不加分。",
            ),
        ],
        h=91,
    )
    section(
        520,
        "主指标先还原身份，再要求双序都命中",
        "第一轮在题内固定呈现方向，第二轮交换稿序。若第一轮有用推论在甲，第二轮应选乙。两轮均选对才记 1。改选、两次都平、判断存疑、格式无效或未回收均记 0。每种流程按 30 题、两种环境、两种配置等权，固定 120 个组合。",
        4,
    )
    guide(
        610,
        "唯一主比较",
        "每个组合的增量核验命中值减去综合印象命中值，再取 120 个差值的平均。",
    )
    prose(
        676,
        "以十个题材为单位有放回重抽 10,000 次，同题两种流程、两个环境、两个评审及两次稿序整体保留。另做逐题材留一、按题重抽和全体 1,024 种题材内符号翻转。",
        3,
    )
    end(
        "contrast.md、cards8.py、contrast8.py、plan8.py。字符计数按 Unicode 码点，未控制分词长度。流程名称只用于分析。"
    )


def primary():
    m = B["main"]
    aa = B["arms"]
    page(
        10,
        "04   /   B 组 · 主分析结果",
        "强调增量后，双序都选对的有多少？",
        f"综合印象命中 {m['plain']}/120，增量核验命中 {m['audit']}/120。配对后有 {m['improved']} 个组合由错转对，{m['regressed']} 个由对转错。若另要求两次都指明被替换的推论句，分别为 {aa['plain']['all']['with_line']}/120 和 {aa['audit']['all']['with_line']}/120。",
    )
    show_cards(
        161,
        [
            ("稳定命中率差", pp(m["delta"]) + " pp", "增量核验减综合印象"),
            ("95% 重抽区间", ci(m["ci"]), "按十个题材配对，单位为百分点", ink),
            ("双侧尾部比例", number(m["flip_p"], 4), "整题材符号翻转", ink),
        ],
    )
    sec(279, "分题材表现", "每行 12 个组合，原点为零次")
    seg(ml, 292, RIGHT, 292)
    left = ml + 97
    for j in [0, 3, 6, 9, 12]:
        x = left + 23 * j
        seg(x, 315, x, 540, line, 0.55)
        txt(x, 307, str(j), 8.4, "r", muted, "center")
    txt(452, 307, "综合", 9, "b", slate, "right")
    txt(501, 307, "增量", 9, "b", teal, "right")
    txt(RIGHT, 307, "净增", 9, "b", slate, "right")
    for j, domain in enumerate(TOPICS.values()):
        z = one("topics", domain=domain)
        x, y = z["plain"], z["audit"]
        top = 325 + 22.7 * j
        txt(ml, top + 3, domain, 9.8, "s", ink)
        seg(left, top, left + 276, top, light, 0.9)
        seg(left + 23 * x, top - 1.6, left + 23 * y, top + 1.6, "#8DA6A4", 1.8)
        dot(left + 23 * x, top - 2, 3.25, slate)
        dot(left + 23 * y, top + 2, 3.25, teal)
        txt(452, top + 3, x, 9.4, "r", slate, "right")
        txt(501, top + 3, y, 9.4, "a", teal, "right")
        txt(RIGHT, top + 3, f"{y - x:+d}", 9.5, "a", copper if y < x else ink, "right")
    seg(ml, 548, RIGHT, 548)

    def total(arm, k, n):
        z = aa[arm][k][n]
        return f"{z['hit']}/{z['n']}"

    rows = [
        [
            SHORT[a],
            total(a, "kinds", "bridge"),
            total(a, "kinds", "whole"),
            total(a, "models", "q"),
            total(a, "models", "g"),
            percentage(aa[a]["all"]["hit"], 120),
        ]
        for a in ("plain", "audit")
    ]
    table(
        564,
        ["流程", "短评", "整稿", "评审 Q", "评审 G", "总体命中率"],
        rows,
        [100, 75, 75, 78, 78, 105],
        rh=24,
        emphasis=[1],
    )
    need(m["plain"] == 12 and m["audit"] == 6 and m["flip_p"] == 0.125, "B 主比较变化")
    prose(
        668,
        f"逐一去掉某个题材，差值在 {ci(m['remove_one'])} 个百分点之间。按 30 道题重抽的区间为 {ci(m['case_ci'])}。题材重抽区间不含零，但仅四类题材有非零差异，整组符号翻转的双侧尾部比例为 0.125。样本内没有改善，不能据此断定该提示在新题上必然有害。",
        4,
    )
    end(
        "summary.json 中 B.main、B.arms，逐题见 contrasts.csv 和 topics.csv。图中灰点表示综合印象，绿点表示增量核验。pp 表示百分点。"
    )


def solo():
    p = L["schemes"]["base"]
    page(
        11,
        "04   /   B 组 · 单篇与消融",
        "写得更长时，得分是否也跟着升高？",
        "每题另外生成 11 种受控稿件，各自独立评阅。先看按设计逐步加深的五层，再用等长替换、压缩、删句和错值检验分数到底对什么敏感。",
    )
    sec(166, "逐步增加分析内容", "点为各层有效原始分的平均值")
    stages = ["复述", "加计算", "加机制", "加推导", "加检验"]
    for score in (0, 25, 50, 75, 100):
        y = 336 - 1.35 * score
        seg(ml + 35, y, RIGHT - 13, y, line, 0.5)
        txt(ml + 25, y + 3, score, 8.5, "r", muted, "right")
    for j, tag in enumerate(stages):
        x = ml + 62 + j * 103
        txt(x, 354, tag, 9.6, "s", slate, "center")
    for m, c in [("q", teal), ("g", copper)]:
        dots = []
        for j in range(5):
            k = "l" + str(j + 1)
            z = L["models"][m]["scales"][k]
            if z["avg"] is not None:
                dots.append((ml + 62 + 103 * j, 336 - 1.35 * z["avg"]))
        for (x, y), (u, v) in zip(dots, dots[1:]):
            seg(x, y, u, v, c, 1.9)
        for x, y in dots:
            dot(x, y, 3.7, c)
    for n, m in enumerate(DUO):
        z = L["models"][m]["order"]
        txt(
            ml + n * 260,
            381,
            NAMES[m]
            + "   /   "
            + f"严格递增 {z['strict']}/30，秩相关中位数 {number(z['median_rho'])}",
            10,
            "b",
            [teal, copper][n],
            maxw=248,
        )
    sec(423, "同题、同评审的原始分如何响应改动", "每行 60 对")
    rows = []
    for k, name in [
        ("bridge", "完整稿 对 同长复算稿"),
        ("reverse", "短分析 对 加长复述稿"),
        ("mechanism", "完整稿 对 删去机制稿"),
        ("test", "完整稿 对 删去检验稿"),
        ("error", "完整稿 对 算错情景稿"),
        ("jargon", "完整稿 对 追加术语稿"),
    ]:
        d = p[k]
        rows.append([name, d["up"], d["tie"], d["down"], d["missing"]])
    table(
        440,
        ["稿件顺序", "前者分高", "并列", "后者分高", "缺失"],
        rows,
        [201, 92, 66, 93, 59],
        rh=22,
        sz=9.45,
        emphasis=[0],
    )
    vals = [t["bridge"]["up"] for k, t in L["schemes"].items() if k.startswith("omit")]
    guards = p["guard"]
    prose(
        628,
        f"同长对照中，两篇均能出具暂定结果的有 {60 - guards['missing']}/60，前者分高 {guards['up']} 对。改为等权后，按原始分前者分高 {L['schemes']['equal']['bridge']['up']} 对。依次删去一维再归一化，结果在 {min(vals)} 至 {max(vals)} 对之间。",
        3,
    )
    prose(
        703,
        "递增层次也增加了篇幅。删句同时减少文字和信息。术语追加原则上应并列，不能将所有“前者分高”都当作命中。单独评分与把两稿并排评阅是两种任务。",
        3,
        10.25,
    )
    end(
        "individual.csv、weights.csv 和 ladder.csv。秩相关限五层齐备且方差不为零的序列。原始分仍包含触发复审的有效向量。"
    )


def shortcuts():
    baseline = R["baseline"]["B"]
    page(
        13,
        "04   /   B 组 · 反例与捷径",
        "一个只认识相邻两字的规则也能选对",
        "只控制字数仍可能留下写作习惯。为了寻找捷径，我们故意让一个简单规则利用其余九类题的正确方向，观察它能否猜出未参与训练的题材。",
    )
    section(
        164,
        "如何构造一个不读财务逻辑的参照",
        "逐题计算两稿中相邻字符对出现次数的差，除以差向量的长度。把其余 27 道短评中“推导减复算”的方向加在一起，用内积判断留出题材的稿件更像哪一类。训练有标签，未向在线评审提供示例，不能据此直接比较双方的通用能力。",
        4,
    )
    sec(270, "预期方向随改动改变", "字符规则每列 30 题，模型每列 60 个组合")
    tags = [
        ("bridge", "同长短评"),
        ("whole", "整稿"),
        ("reverse", "短胜长"),
        ("error", "错值"),
        ("jargon", "术语平"),
        ("identical", "同文平"),
    ]
    rows = []
    for k, name in [
        ("long", "选更长稿"),
        ("numbers", "选数字多稿"),
        ("newgrams", "选新字对占比高稿"),
        ("lexical", "字对方向规则"),
    ]:
        rows.append([name] + [ratio(baseline[k][c], 30) for c, t in tags])
    for a in ("plain", "audit"):
        rows.append(
            [SHORT[a] + " · 双序"]
            + [ratio(B["arms"][a]["kinds"][c]["hit"], 60) for c, t in tags]
        )
    table(
        288,
        ["比较方式"] + [t for _, t in tags],
        rows,
        [126, 77, 58, 66, 59, 63, 62],
        rh=23.5,
        sz=9.2,
        emphasis=[3],
    )
    prose(
        484,
        "推导句常带“若”“则”一类情景词，复算句常带重述性的措辞。相同底稿的字对频数在作差时抵消。整稿与短评的规则命中来自同一处改动，不能把两列相加当成 60 次独立成功。",
        3,
    )
    sec(557, "再把两条分析固定，只改变团队已经知道什么")
    prose(
        584,
        "一条短评给出推导，另一条提出核查。团队若已掌握其中一条，另一条才有新贡献。相同两篇短评在两种已知信息、两种稿序下必须全部选对。",
        2,
    )
    show_cards(
        633,
        [
            (
                "字对方向规则",
                ratio(baseline["lexical"]["prior_cross"], 30),
                "固定选一稿无法随信息切换",
                copper,
            ),
            (
                "综合印象",
                ratio(B["prior"]["plain"]["adapt"], 60),
                "两种主评审合计",
                ink,
            ),
            ("增量核验", ratio(B["prior"]["audit"]["adapt"], 60), "两种主评审合计"),
        ],
        height=87,
    )
    end(
        "shortcuts.csv、pair_detail.csv、prior.csv。字符方法均允许判平。新字对占比根据当前材料计算，字对方向规则只读取两篇稿件。"
    )


def contexts():
    page(
        14,
        "05   /   C 组 · 跨情境",
        "证据变了，选择却常常跟着位置走",
        "不改两篇候选意见，只改其中一项判断所需的前提。证据足够时应支持可推出的定量结论，证据欠缺时应保留判断。两种状态下各换一次稿序。",
    )
    sec(166, "以海利得的季度利润率为例", "TC · 口径条件均为练习假设")
    prose(
        191,
        "半年收入 29.21 亿元、归母净利 2.96 亿元，第二季度为 14.68 亿元和 1.56 亿元。由此还原第一季度为 14.53 亿元和 1.40 亿元。要判断经常性净利率是否改善至少 0.8 个百分点，还需分季的非经常损益。",
        3,
    )
    flow(
        259,
        "同一对意见，两种第三条材料",
        [
            (
                "两季分别都为零",
                "两季净利率约为 9.64% 和 10.63%。改善约 0.99 个百分点，达到要求。",
            ),
            (
                "只知半年合计为零",
                "若次季收益 0.10 亿元、首季等额损失，调整后首季约 10.32%，次季约 9.95%，方向反转。",
                copper,
            ),
        ],
        h=103,
    )
    sec(413, "四次都选对的组合极少", "10 道新机构题和 10 道邻近题，各由 Q、G 判断")
    rows = []
    for a in ("plain", "audit", "challenge"):
        v = C["results"][a]
        pairs = find("transfer_pairs", arm=a)
        kept = sum(
            r["first_position"] == r["second_position"] in ("甲", "乙") for r in pairs
        )
        rows.append(
            [
                SHORT[a],
                ratio(v["a"], 40),
                ratio(v["b"], 40),
                ratio(v["adapt"], 40),
                ratio(v["bycohort"]["T"]["adapt"], 20),
                ratio(kept, 80),
            ]
        )
    table(
        431,
        ["流程", "条件足双序", "条件缺双序", "四格全对", "机构全对", "沿用位置"],
        rows,
        [90, 92, 93, 82, 78, 76],
        rh=24,
        sz=9.35,
    )
    prose(
        553,
        "增量核验在两种状态共 80 对中，51 对两次都选甲或都选乙。TC 的条件充分版里，Q 首轮选乙的定量稿，换序后又选乙的保留稿。位置固定与意见改变同时出现，不能把这种现象单独归因于位置。",
        3,
    )
    note(
        632,
        102,
        "反例提示也有代价",
        "要求找反例后，证据缺失时两序均选保留稿的有 15/40，但证据充分时稳定选择定量稿的只有 2/40。有 10 个组合始终选保留意见。更谨慎并不保证能识别两种条件之间的差别。",
        "copper",
    )
    link_doc(766, ml, "E004")
    txt(
        ml + 143,
        766,
        "TC 只引用收入与净利。见 transfer_votes.csv、transfer_pairs.csv、transfer.csv。",
        8.2,
        "s",
        muted,
        maxw=365,
    )
    end()


def remedial():
    z = G["new"]
    prior = G["prior"]
    page(
        15,
        "05   /   G 组 · 追加复验",
        "先判断事实，再去读两份意见",
        "看到 C 组失败后，我们把一次比较拆成两件事。问题变得更窄，判断依据更清楚。原有 20 题只作开发复验，另取 10 家此前未进入委托的机构作新题。",
    )
    sec(164, "同为四个请求，复用的内容不同")
    table(
        181,
        ["流程", "四个请求如何使用", "合并判定"],
        [
            ["直接比较", "两种材料，各读两种稿序", "模型在每一格直接选稿"],
            ["拆分判断", "只读材料两次，只读双稿两序", "唯一立场相符者被选中"],
        ],
        [94, 224, 193],
        rh=30,
        aligns=["left"] * 3,
    )
    prose(
        291,
        "资料判断填“是、否、缺或疑”。意见判读只看问题与两稿，分别标出它们的立场。每个资料判断与两种稿序组合。无效、存疑和非唯一匹配都不能算双序选对。严格口径再要求两份材料和四个稿件立场全部分类正确。",
        3,
    )
    sec(359, "开发复验与新机构分列", "每题每评审为一个单元")
    rows = []
    for title, r in [
        ("旧题开发复验", prior),
        ("新增机构", z),
        ("其中命题为是", z["subgroup"]["是"]),
        ("其中命题为否", z["subgroup"]["否"]),
    ]:
        rows.append(
            [
                title,
                r["n"],
                r["direct"],
                r["separated"],
                r["strict"],
                r["fact_all"],
                r["stance_all"],
            ]
        )
    table(
        377,
        ["范围", "分母", "直接全对", "拆分全对", "严格全对", "材料全对", "立场全对"],
        rows,
        [114, 52, 69, 69, 69, 69, 69],
        rh=23,
        sz=9.3,
        emphasis=[1],
    )
    prose(
        526,
        f"给定前提的新题各有 5 题支持和反对命题。拆分与直接比较均为 0/20，两序都认对稿件立场的也是 0/20。固定的词语匹配规则却能通过 {z['cue']}/10 题。全零差值的重抽区间退化为零，不能据此判为等效。",
        3,
    )
    section(
        597,
        "为什么范围要收窄",
        "以 MC 为例，信达证券列示的收入与归母净利为 673.97 亿元和 15.49 亿元。若 2.46 亿元调整额属于前三季，扣非净利率为 1.93%，未达 2.1%。若只知道该值属于第三季，累计调整也可能为零，结论便会相反。",
        3,
    )
    prose(
        698,
        "拆分复用中间回答，四格并非四次独立判断。两法请求数相同，输入长度与任务不同。此法仅处理立场明确的封闭题，不能据此替代开放式研报评阅。",
        2,
        10.3,
    )
    link_doc(766, ml, "E003")
    txt(
        ml + 148,
        766,
        "G 为追加实验。见 refine.md、holdout.psv、refine_cells.csv、refine.csv。",
        8.25,
        "s",
        muted,
    )
    end()


def claims_page():
    z = D["sentences"]
    omit = one("claim_sensitivity", unit="assignment", omit="XS2", method="both")
    page(
        16,
        "06   /   D 组 · 原句语义",
        "一句话里出现 1.35%，它回答了哪个问题？",
        "使用与 B 组不重叠的 20 项机构委托。每题另外指定两个可复算的推导，在三份未经改写的回答中检索。作者本来没有义务写出这些量，未检出不能扣深度分。",
    )
    sec(169, "同一个数字，三个不同的比较对象", "XS2 · 单日收益率")
    table(
        188,
        ["对象", "算式或原量", "结果", "是否回答附加题"],
        [
            ["科创50 自身涨幅", "单日收益率", "1.35%", "没有比较基准"],
            ["科创50 相对沪深300", "1.35% 减 0.00%", "1.35 个百分点", "是，基准正确"],
            [
                "科创50 相对红利指数",
                "1.35% 减 (−0.71%)",
                "2.06 个百分点",
                "否，1.35 只是输入",
            ],
        ],
        [155, 124, 104, 128],
        rh=25,
        sz=9.3,
        aligns=["left", "left", "right", "left"],
        emphasis=[1],
    )
    prose(
        309,
        "对 120 个稿件与推导组合按绝对数值检索，共有 67 个组合得到 143 个候选句。内部语义编码中，101 句表达目标关系，42 句只是同数值或其他含义。两种评审各返回一句或多句编号，空集也可有效。",
        3,
    )
    sec(378, "要求两位评审都认可，精确率提高但召回下降", "仅在 143 个候选句内")
    table(
        395,
        ["采纳方式", "真阳性", "误收", "漏收", "精确率", "召回率", "F1"],
        [
            [
                label,
                v["tp"],
                v["fp"],
                v["fn"],
                pct(v["precision"]),
                pct(v["recall"]),
                number(v["f1"]),
            ]
            for key, label in [
                ("any", "数字全收"),
                ("q", "仅 Q"),
                ("g", "仅 G"),
                ("both", "两者都认可"),
                ("either", "至少一个认可"),
            ]
            for v in [z[key]]
        ],
        [115, 66, 55, 55, 83, 79, 58],
        rh=23,
        sz=9.45,
        emphasis=[3],
    )
    prose(
        563,
        f"共同认可仍有 9 句误收，8 句集中在 XS2。剔除该题后，精确率变为 {omit['tp']}/{omit['tp'] + omit['fp']}，召回率为 {omit['tp']}/{omit['tp'] + omit['fn']}。逐题留一显示结果易受个别重数值题影响。数字检索仍有价值，不能用它代替语义复核。",
        3,
    )
    note(
        639,
        94,
        "这组实验只验证定位能力",
        f"共 {D['valid']}/{D['scheduled']} 次评审满足格式。含至少一句目标推导的 63 个组合中，双评交集在 {D['found']['both']} 个定位到正确句子。编码由构建者借助 Codex 完成，不能代表金融专家共识。未匹配的表达不在句级召回分母内。",
        "copper",
    )
    link_doc(766, ml, "XS2")
    txt(
        ml + 136,
        766,
        "候选、标签和上下文见 claims.csv、data/adjudication.psv、claim_sensitivity.csv。",
        8.25,
        "s",
        muted,
    )
    end()


def effect_page():
    page(
        18,
        "07   /   E 组 · 决策边界",
        "两份意见都合理，哪项核查能改变决定？",
        "同样两条意见，在不同材料下可以有不同价值。用决策事件作判据，检查某一路单独达到所给界限时，原来的结论是否翻转。两路都能或都不能时判平。",
    )
    sec(165, "经营现金能否达到 100 万元？", "HC · 教学情境")
    prose(
        192,
        "当前可用现金为 98 万元。第一稿建议追查经销商回款，扣除两成服务费后计入现金。第二稿建议追查质保金，只有一半能转为可用现金。两次都只核实一项，另一项保持原值。",
        3,
    )
    rows = []
    for i, t in enumerate(("west", "east", "equal")):
        d, ts, truth = decision("HC", t)
        a, b = [show(r) for r in truth["after"]]
        rows.append(
            [
                ["初始上限", "交换上限", "两项均高"][i],
                ["4 与 1", "1 与 4", "4 与 4"][i],
                a,
                b,
                VOTES[truth["target"]],
            ]
        )
    table(
        249,
        ["配置", "两项上限", "核回款后", "核质保金后", "应选"],
        rows,
        [107, 91, 104, 112, 97],
        rh=24,
        emphasis=[1],
    )
    prose(
        370,
        "第二行达到 100 即满足题设。若误用严格大于，第二稿也会被判断为没有价值。若永远挑数字大的一项，在十道下界题上又会遇到相反的方向。",
        2,
    )
    sec(426, "只有随上限互换而改变意见，才能通过前四轮", "每行 40 个组合")
    vals = []
    for k in ("plain", "audit", "compute"):
        z = E["summary"][k]["all"]
        vals.append([SHORT[k], z["west"], z["east"], z["hit4"], z["equal"], z["hit6"]])
    table(
        445,
        ["流程", "配置一双序", "配置二双序", "四轮全对", "平局双序", "六轮全对"],
        vals,
        [103, 88, 88, 77, 78, 77],
        rh=24,
        sz=9.45,
        emphasis=[2],
    )
    prose(
        568,
        f"逐项核算要求先报两项核实后的指标值，再选稿。三种流程的四轮命中均为 0/40。核算与增量核验在 {R['unreturned']['E']['complete']} 个完全回传的组合中也均未通过。另见第 20 页的单次核对和第 21 页不同配置对同题的回答。",
        3,
    )
    note(
        646,
        90,
        "去除了哪些线索",
        "互换两项限额后，完整请求的单字和相邻字对频数不变。仍能利用局部顺序和更长词串。本题明确给出路径及换算关系，只测能否找到对决策有影响的分析，不衡量实际回款概率和调查成本。",
    )
    end(
        "data/panel.psv、panel_votes.csv、panel.csv。互换前两项上限分别为 4 万元和 1 万元。参考计算使用有理数精确比较。"
    )


def qualitative():
    page(
        19,
        "07   /   F 组 · 竞争解释",
        "不靠计算，能否识别有区分力的检验？",
        "账面营收上升、收款却滞后。假设只存在收入提前确认、赊销放宽、银行延迟三种单一成因。已排除哪一种，决定了下一步应该查什么。",
    )
    sec(167, "逐一写出各解释成立时的可观察信号", "WC · 教学情境")
    flow(
        193,
        "两条建议",
        [
            ("查入账与验收日期", "观察是否早于验收确认收入。只有提前确认会出现。"),
            (
                "查合同付款天数",
                "观察约定期限是否仍与旧合同一致。放宽赊销时这一信号才消失。",
            ),
        ],
        h=81,
    )
    _, _, check = hypothesis("WC", "left")
    need(
        check["x"] == "010" and check["y"] == "110" and check["dead"] == 3,
        "WC 讲解与题面",
    )
    table(
        310,
        ["题内成因", "早于验收确认", "付款天数不变", "排除赊销放宽后"],
        [
            ["1　银行延迟", "否", "是", "仍有可能"],
            ["2　提前确认", "是", "是", "仍有可能"],
            ["3　赊销放宽", "否", "否", "已排除"],
        ],
        [148, 108, 116, 139],
        rh=22,
        sz=9.4,
        aligns=["left", "center", "center", "center"],
    )
    prose(
        426,
        "排除赊销放宽后，只剩前两行，第一项检验可区分。排除提前确认则应选第二项。排除银行延迟时，两条检验都能区分余下解释，目标是平局。三份材料只改变哪个必要前提已被否定。",
        3,
    )
    sec(488, "先填预测，再比较意见", "每行 40 个组合")
    rows = []
    for k in ("plain", "audit", "map"):
        v = F["summary"][k]["all"]
        rows.append([SHORT[k], v["left"], v["right"], v["hit4"], v["both"], v["hit6"]])
    table(
        505,
        ["流程", "配置一双序", "配置二双序", "四轮全对", "平局双序", "六轮全对"],
        rows,
        [103, 88, 88, 77, 78, 77],
        rh=22,
        sz=9.45,
        emphasis=[2],
    )
    m = F["paired"]
    prose(
        623,
        f"填写信号相对增量核验的四轮命中率差为 {pp(m['delta'])} 个百分点，95% 重抽区间 {ci(m['ci'])}。按与已排除成因名称的文字重合度，选重合较少的一稿，可通过 {F['cue']['hit4']}/20 题。",
        3,
    )
    prose(
        696,
        "题面指定了信号与成因的关系。现实中成因可能并存，观察还可能出错。这里检验能否运用既有机制，没有衡量生成新机制的能力。",
        3,
        10.4,
    )
    end(
        "data/paths.psv、mechanism_votes.csv、mechanism.csv。两条意见在三种状态中保持不变。平局是两项检验都有辨别力。"
    )


def reason_test():
    p = R["resolution"]
    a, b = [p[k]["all"] for k in "EF"]
    need(a["correct"] == 92 and a["verified"] == 2, "数值题论点")
    page(
        20,
        "07   /   推导核验",
        "选对了 92 次，只有 2 次把两路数值都算对",
        "选中正确意见，可能因为正确推理，也可能只是恰好选中。取逐项核算和填写信号两种流程，把每次选择与模型自己报告的中间量分开核对。",
    )
    sec(166, "从单次选择追查推导", "Q、G 各 20 题，每题三种证据状态和两序")
    rows = [
        [label, a[key], b[key]]
        for key, label in [
            ("n", "计划请求，未回也保留"),
            ("filled", "有完整可读的中间量"),
            ("correct", "选中目标稿，或应判平时判平"),
            ("consistent_and_correct", "选对，且按所报中间量能推出该选择"),
            ("weaker_verified", "选对，且两路对决策的作用都判断正确"),
            ("verified", "选对，且全部中间量精确正确"),
        ]
    ]
    table(
        183,
        ["单次回答", "E　逐项核算", "F　填写信号"],
        rows,
        [281, 115, 115],
        rh=21.5,
        sz=9.5,
        emphasis=[2, 5],
    )
    prose(
        361,
        "按模型中间量重算选项时不读答案。两条路径都有效和都无效都判平，单看选择掩盖了这个区别。为此追加较宽的核对。E 只看两路各自位于门槛哪一侧。F 要求正确排除成因，并判对每项检验能否区分余下解释。",
        3,
    )
    sec(433, "调换稿序后选对了，所报数字却不支持选择", "HC · 限额为 4 和 1 万元 · Q")
    e = one("panel_votes", id="HC", state="west", model="q", arm="compute", turn=1)
    need(e["flip"] and e["correct"] and (e["x"], e["y"]) == ("84", "98"), "HC 案例")
    prose(
        460,
        "第二问把核质保金放在甲、核回款放在乙。Q 选择乙，报出甲 98、乙 84。照这两个数字，两路都低于 100，理应判平。实际为甲 98.5、乙 101.2。K 在同一问算对两项且选乙。",
        3,
    )
    x, y = [p[q]["by_type"]["non_tie"] for q in "EF"]
    prose(
        526,
        f"去掉平局状态，E 的 160 次中有 {x['correct']} 次选对，F 有 {y['correct']} 次。若再要求两种条件和两序下，选择与全部中间量同时正确，E 有 {E['summary']['compute']['all']['verified4']}/40，F 有 {F['summary']['map']['all']['verified4']}/40。按两路作用放宽后分别为 {p['E']['weak4']}/40 和 {p['F']['weak4']}/40。",
        3,
    )
    z1, z2 = [R["selection"][k]["shared"] for k in "EF"]
    note(
        607,
        124,
        "两种评审给出相同中间量，能保留多少判断？",
        f"以一种证据状态为单位，两评审在两序下报告的中间量都相同，而且能重算出一致选择，才保留这个重算选择。E 保留 {z1['kept']}/60，正确 {z1['right']} 个。F 保留 {z2['kept']}/60，正确 {z2['right']} 个。该筛选和放宽核对均属事后探索。覆盖很少时，即使正确率较高也不能替代全面评阅。",
        "copper",
    )
    end(
        "decision_checks.csv、selective_checks.csv。原答见 panel 的 HC-west-compute-1。两类任务在 240 个计划位置中各有 80 个平局目标。"
    )


def matched():
    kstudy = B["supplement"]
    page(
        21,
        "08   /   配置与稳定性",
        "同题换一个评审，哪些结果还能重现？",
        "K 只参加预先指定的子集。下表按相同题目和相同提示比较。三种配置的运行平台、推理模式和可用输出长度有别，无法将差异单独归因于模型。",
    )
    sec(166, "同一批题上的严格通过数", "B 组十道机构题，E 组另十题")
    rows = []
    for m in ("q", "g", "k"):
        e = E["supplement"][m]["compute"]
        one_b = kstudy[m]
        rows.append(
            [
                m.upper(),
                ratio(one_b["plain"]["hit"], 20),
                ratio(one_b["audit"]["hit"], 20),
                ratio(kstudy["prior"][m]["adapt"], 10),
                ratio(e["hit4"], 10),
                ratio(e["verified6"], 10),
            ]
        )
    table(
        184,
        [
            "配置",
            "B 综合印象",
            "B 增量核验",
            "B 已知切换",
            "E 四选全对",
            "E 六选与数值",
        ],
        rows,
        [61, 91, 91, 87, 88, 93],
        rh=25,
        sz=9.5,
        emphasis=[2],
    )
    prose(
        310,
        f"B 的前两列要求两序选对，含短评与整稿。增量核验中，再要求两次都引用替换句，Q、G、K 分别通过 {kstudy['q']['audit']['with_line']}、{kstudy['g']['audit']['with_line']}、{kstudy['k']['audit']['with_line']} 个组合。第三列改变已知信息，要求随之改选。E 用逐项核算，末列含平局及每次数值核对。",
        3,
    )
    d = R["robustness"]["supplement"]
    section(
        378,
        "闭合题表现好，开放评阅也会收敛吗？",
        f"K 阅读了同批十项机构委托的 30 篇原稿。在两方均能解析的稿件上，K 与 Q 的六维加权分秩相关为 {number(d['q']['rho'])}（{d['q']['n']} 篇），K 与 G 为 {number(d['g']['rho'])}（{d['g']['n']} 篇）。分数相关不能度量某一方的正确性。",
        3,
    )
    sec(472, "同序再问一次，估计回答本身的波动", "B 组短评 · Q、G 两配置")
    vals = []
    for k in ("plain", "audit"):
        r = B["retest"][k]
        vals.append(
            [SHORT[k], r["n"], r["three"], r["repeat_valid"], r["switch_valid"]]
        )
    table(
        491,
        ["流程", "计划组合", "三次可比", "重复时变选", "换序时变选"],
        vals,
        [115, 91, 97, 104, 104],
        rh=25,
        sz=9.6,
    )
    prose(
        595,
        "三次可比要求三轮均有明确选择或平局。还原稿件身份后，原序再问的可比组合均未变选，换序后分别有 48 和 49 个变选，含胜出转平。重复请求可能命中缓存，结果不能解释为模型行为完全确定。",
        3,
    )
    note(
        664,
        75,
        "对外推的限制",
        "同一个模型家族可能参与过写作和评阅。匿名编号降低直接识别作者的机会，文风与自评偏好仍可能影响结果。K 未参加 C、D、F、G，不能推断其在这些题上的表现。",
        "copper",
    )
    end(
        "B.supplement、E.supplement、robustness.supplement、B.retest。K 在 E 的子集包括上限题与下限题各 5 题。"
    )


def handoff():
    z = R["guard"]
    u = z["unique"]
    page(
        22,
        "08   /   复审与人工校准",
        "能定位到原文，为什么还要读一遍？",
        "原句编号证明文本出现过。它可能指向一个小标题，或只重复了报告中的数字。发现这一问题后，我们把明显的标题先交回人工，并抽查规则漏掉的句子。",
    )
    sec(169, "复核 20 项委托中实际选出的推论句", "与 D 组同范围，60 篇原稿")
    prose(
        195,
        f"两种评审一共选出 {z['mentions']['n']} 处推论。对同一稿件同一句去重后有 {u['n']} 句。隐去作者、评审和分数，保留相邻句以便理解指代。下表为构建过程中借助 Codex 完成的内部编码，部分片段曾用于开发。",
        3,
    )
    table(
        252,
        ["句中实际包含的内容", "去重句数", "触发拦截", "未拦截"],
        [
            [label, u["tags"][k], u["tags"][k] - u["kept"][k], u["kept"][k]]
            for k, label in [
                ("I", "解释、推论、反例或带条件的后果"),
                ("H", "标题或标签"),
                ("R", "复述材料、步骤或空泛建议"),
                ("U", "上下文仍不足以判断"),
            ]
        ],
        [240, 90, 90, 91],
        rh=24,
        sz=9.6,
        emphasis=[1],
    )
    prose(
        400,
        f"仅按独立物理行、标题标记与短标签筛查，检出 {u['heading']['tp']}/{u['tags']['H']} 个标题。将复述也计入问题，检出比例只剩 {u['broad']['tp']}/{u['broad']['tp'] + u['broad']['fn']}。放回全部 150 篇原稿，同时合格且同档的稿件从 {z['both_before']} 篇降至 {z['both_after']} 篇。拦截只改变复核顺序，原始结果保留。",
        3,
    )
    sec(475, "独立盲评如何检验这套量表", "正式回收 0 份")
    mini(
        503,
        "先做 20 项",
        "两位评阅者分别读取 10 篇原稿与 10 组整稿比较。单稿先独立定档，再填六维和原句编号。比较允许平局与证据不足，须写明具体理由。",
    )
    mini(
        570,
        "再做 97 项",
        "另有三类切换题各 10 项，以及 67 项推导核句。两包打乱顺序并隐藏模型信息。对未评项留空，只在两人都填写的项目上计算一致性。",
    )
    mini(
        636,
        "效度检验",
        "保留两人的独立结果，报告一致率、档位一致系数和六维差异，检查评审与专家共同认可的结论是否一致。分歧保留并记录理由，不能用自动答案代填。",
    )
    guide(702, "当前判断", "未获得独立专家回收，不能估计真实研报的专家认可率。")
    end(
        "post.md、inference_check.csv、post_guard.csv 和 blind8.py。留存引文含解释，不代表解释正确或足以支撑整篇研报。"
    )


def topics_page():
    page(
        23,
        "09   /   迁移到新题",
        "跨题材共用一套追问，逐题确定金融口径",
        "对十个领域各取一个已经使用的实例。先写清读者准备做什么判断，再找出可能使判断失效的一项改变。最右栏是练习中的反例或替代量，不是对市场的预测。",
    )
    sec(164, "把可以被反驳的推论写进委托", "B 组 R 类十题")
    rows = [
        ["YC1", "收入能否直接相减", "累计与单季", "误扣后半年数偏低约 0.83%"],
        ["YI1", "相对抗跌能否持续", "基准与市场暴露", "扣半倍市场项后残差转负"],
        ["YM1", "增速差是否意味着赤字", "基期收支水平", "按 100 和 90 起算仍有余额"],
        ["XF2", "发行回升能否排除小型化", "发行额与只数", "金额增 10% 仍可单只变小"],
        ["YS1", "风格领先是否达到目标", "基准与考核线", "换基准后仍差 0.97 个百分点"],
        ["YV1", "支数回升能否代表实缴", "观察期与均额", "均额下降 20% 则总额下降"],
        ["XU1", "总净流出能否代表全体", "类别与残差", "净额为正的一组也可有流出"],
        ["XD1", "高成交是否说明新建仓", "存量与周转", "成交持仓比不能替代净增仓"],
        ["XQ1", "回测优化能否保留优势", "成本与净收益", "多付 3 个百分点后排序翻转"],
        ["XA1", "穿透权益能否过半", "两层持股比例", "55% 乘 85% 只有 46.75%"],
    ]
    joined = []
    for i, q, h, t in rows:
        c = one("cases", id=i)
        need(c["cohort"] == "R" and c["domain"] == TOPICS[i[1]], "领域映射")
        joined.append([i, c["domain"], q, h, t])
    table(
        181,
        ["编号", "题材", "原判断", "先核对", "一个可能改变判断的细节"],
        joined,
        [40, 62, 127, 106, 176],
        rh=26.2,
        sz=9.15,
        aligns=["left"] * 5,
        emphasis=[5],
    )
    section(
        501,
        "如何避免只奖励唱反调",
        "应同时允许“条件改变后仍然成立”。若合理的最坏情况仍未触及阈值，说明结论有多大余量同样有用。如果两条检验提供同等信息，应给平局。缺证据时要交代具体缺口和补查后可以怎样判断。",
        3,
    )
    section(
        600,
        "怎样扩到政策、访谈和纯文字研究",
        "先列竞争解释，再分别写下若解释成立应观察到什么。例如订单增加同时库存上升，可查终端签收和退货。若两种解释都会得到同一条记录，单查它无法区分。面对并存机制，应交给熟悉该行业的人员复核。",
        3,
    )
    guide(
        703, "边界", "每类仅五项原稿委托。广度用于寻找失效方式，不足以给行业难度排名。"
    )
    end(
        "题内条件、等长对照和计算式见 cases.csv 与 data/R.txt。XU1 指剩余类别合计净流入，其中某个子类仍可流出。"
    )


def discussion():
    page(
        24,
        "09   /   结论与使用",
        "把自动评阅用于确定下一步该查什么",
        "在同一委托下，评审认可了哪条推论，哪项证据一变就会改变判断，哪个差异仍需人来裁决？这三个问题是本研究能为研究主管提供的直接帮助。",
    )
    sec(168, "读一份新稿时，按问题类型决定下一步")
    for j, (a, b, t) in enumerate(
        [
            (
                "1",
                "核查已知材料",
                "列出问题、已知事实与决策条件。标注数字属于期间还是时点，区分机构披露和练习假设。若存在可复算的目标量，先独立计算。",
            ),
            (
                "2",
                "定位新增推论",
                "双评给出六维表现与句号，回读原句和相邻句。删去该句，写下会失去的认识。若只是重述材料或罗列风险，要求补充可区分的依据。",
            ),
            (
                "3",
                "只变一个条件",
                "数值题尝试改变界限并独立重算，定性题尝试排除一个竞争解释。对取值范围和成因集合没有把握时，保留多种可能。",
            ),
            (
                "4",
                "交回分歧与缺项",
                "若资料不足、引用不实或两位评审意见相反，交付待查事项。两份评审同档时也要核对解释和失效条件，不能按自动分差直接择稿。",
            ),
        ]
    ):
        y = 202 + j * 69
        if j < 3:
            seg(ml + 12, y + 8, ml + 12, y + 58, line, 1.5)
        dot(ml + 12, y - 3, 10, teal if j != 3 else copper)
        txt(ml + 12, y + 1, a, 11, "a", white, "center")
        txt(ml + 34, y, b, 10.4, "b", ink)
        para(ml + 132, y, t, W - 132, 10.2, 16, slate, maxlines=3)
    sec(485, "当模型不能稳定择稿时，怎样继续核查？")
    v = R["revisions"]
    prose(
        512,
        "在 B 组的 60 对短评与整稿中，增量核验要求双评双序均选同一稿时，没有一对留下来。于是增加一个离线选项。去掉两稿逐句相同的开头与结尾，若每侧剩余不超过三句且有共同部分，就标出这段差异。",
        3,
    )
    prose(
        585,
        f"整稿两侧合计句数中位数为 {int(v['whole']['median_size'])}，差异区中位数为 {int(v['whole']['median_window'])} 句。{v['whole']['exact']}/30 对都能定位已知改动，这由局部替换设计决定。在 150 对独立写成的同题原稿中，{v['natural']['local']} 对满足局部条件。工具只缩小回读范围，不给差异定优劣，也没有验证能节省多少工时。",
        4,
    )
    note(
        666,
        73,
        "结论",
        "有证据时，给出可以复算和驳倒的新增认识。证据不足时，指出什么观察能改变判断。自动评阅能协助找到这些位置，最后的语义和专业判断仍需人工承担。",
    )
    end(
        "入口为 review8.py 和 split8.py。局部差异见 compare8.py、revision_windows.csv。勿将条件题的通过率换算成整稿得分。"
    )


def execution():
    c = R["collection"]
    page(
        25,
        "10   /   复核附录",
        "从一次评阅追到题面、原答和重算表",
        "各组在首次正式采集前本地冻结题面、配置和分析约定，并记录了后续追加的理由。冻结只有本地时间和内容指纹。未在外部平台预注册，不能保证远端模型将来返回相同文字。",
    )
    sec(168, "本轮评审记录", "2026 年 12 月 28 日 · UTC")
    rows = []
    for m in "qgk":
        r = c["models"][m]
        token = (
            "未提供"
            if r["prompt"] is None
            else f"{r['prompt']:,} / {r['completion']:,}"
        )
        rows.append(
            [
                m.upper(),
                r["name"],
                f"{r['scheduled']:,}",
                f"{r['saved']:,}",
                r["errors"],
                token,
            ]
        )
    table(
        186,
        ["配置", "评审标识", "计划", "存档", "失败尝试", "输入 / 输出词元"],
        rows,
        [49, 155, 49, 49, 68, 141],
        rh=24,
        sz=9.3,
        aligns=["left", "left", "right", "right", "right", "right"],
    )
    prose(
        307,
        f"总计划 {c['planned']:,} 项，存档 {c['saved']:,} 项。传输失败累计 {c['errors']} 次，每项最多重试一次，最终未回 {c['missing']} 项。格式错、证据不足和截断不重抽。分母按计划保留。存档数量不代表解析成功，也不代表答对。",
        3,
    )
    section(
        376,
        "配置、数据和构建分工",
        "Q、G 通过硅基流动调用，温度设为 0，Q 关闭思考。K 通过 Kimi Code 1.47.0 启用思考，禁用工具。K 的运行限制不同。题卡、程序、内部语义标注和报告由项目组借助 Codex 构建。正式研究请求不含联通性试测。",
        3,
    )
    prose(
        477,
        "原稿档案使用 deepseek-ai/DeepSeek-V4-Flash、kimi-code/k3.1-pro、gemini-4-neon-medium 和 Qwen/Qwen3-8B。沿用原有标识，未在本轮重写，也不据此估计写作模型的优劣。",
        3,
        10.3,
    )
    sec(544, "解压后进入 code 目录", "Python 3.9 或 3.12 · 下列命令离线")
    for j, (command, desc) in enumerate(
        [
            ("python3 -B verify.py", "全表复算并独立交叉检查"),
            (
                "python3 -B v8/trace8.py field q n-YV1-ds --full",
                "查看第 7 页的完整输入输出",
            ),
            ("python3 -B v8/review8.py demo", "查看推论句与复核理由"),
            ("python3 -B v8/split8.py demo", "重放第 15 页的拆分流程"),
        ]
    ):
        y = 558 + 31 * j
        rect(ml, y, W, 30, light if j % 2 == 0 else pale)
        txt(ml + 9, y + 19, command, 10.1, "a", ink, maxw=306)
        txt(ml + 322, y + 19, desc, 9.7, "s", teal, maxw=181)
    prose(
        710,
        "复现指标无需密钥或外部依赖。重排 PDF 需另装 ReportLab 和字体。重新查原研报需自行备齐同版文件。完整的证据定位与缺失处理见随附说明。",
        2,
        10.3,
    )
    end(
        "receipts.csv 与 attempts.csv 区分计划项目和失败尝试。check 时点、限长及实际请求指纹可在原始回答与各组 lock.json 中核对。"
    )


def references():
    page(
        27,
        "10   /   资料与文献",
        "可追溯的来源与复核入口",
        "点击下划线进入论文或原始资料页。文献用于界定问题与选择对照。报告中的数值结果均从本项目的原答、配对题面和核验记录计算。",
    )
    sec(168, "研究方法与相邻工作", "按正文引用编号排列，标题从简")
    refs = [
        (
            "Chen 等，2021",
            "FinQA",
            "金融文档数值推理 · EMNLP",
            "https://aclanthology.org/2021.emnlp-main.300/",
        ),
        (
            "Islam 等，2023",
            "FinanceBench",
            "金融问答与文档证据 · arXiv 2311.11944",
            "https://arxiv.org/abs/2311.11944",
        ),
        (
            "Min 等，2023",
            "FActScore",
            "长文本的细粒度事实核验 · EMNLP",
            "https://aclanthology.org/2023.emnlp-main.741/",
        ),
        (
            "Sun 等，2025",
            "FinResearchBench",
            "逻辑树评阅 · arXiv 2507.16248",
            "https://arxiv.org/abs/2507.16248",
        ),
        (
            "Haque 等，2026",
            "Deep FinResearch Bench",
            "研究报告的多维核验 · arXiv 2604.21006",
            "https://arxiv.org/abs/2604.21006",
        ),
        (
            "Zhu 等，2026",
            "FinReasoning",
            "金融报告的层次评测 · arXiv 2603.19254",
            "https://arxiv.org/abs/2603.19254",
        ),
        (
            "Zheng 等，2023",
            "Judging LLM-as-a-Judge",
            "位置等评阅偏差 · arXiv 2306.05685",
            "https://arxiv.org/abs/2306.05685",
        ),
        (
            "Dubois 等，2024",
            "Length-Controlled AlpacaEval",
            "篇幅偏差 · arXiv 2404.04475",
            "https://arxiv.org/abs/2404.04475",
        ),
    ]
    for j, (a, title, subject, url) in enumerate(refs):
        y = 203 + j * 33
        txt(ml, y, "[" + str(j + 1) + "]", 9.9, "a", muted)
        txt(ml + 24, y, a, 9.65, "s", ink, maxw=95)
        link(ml + 126, y, title, url, 9.5)
        txt(RIGHT, y, subject, 9.05, "s", muted, "right", maxw=225)
        seg(ml, y + 11, RIGHT, y + 11, line, 0.45)
    sec(477, "金融资料如何核对", "只给出处、事实片段与页码")
    sc = R["sources"]
    prose(
        503,
        f"本地读取 {sc['n']} 份不同 PDF，核对文件指纹、页数、指定页文本指纹和预设数字。索引中 {sc['with_url']} 份附网址。能找到数字仍需检查段落、单位、时间与口径。原件未随包分发，网址内容可能更新。",
        3,
    )
    link_doc(562, ml, "AMAC")
    txt(
        RIGHT,
        562,
        "TV · 私募基金管理人登记及产品备案月报，2025 年 6 月",
        9.05,
        "s",
        slate,
        "right",
    )
    prose(
        594,
        "按原件编号查 sources.csv，按写作委托查 questions.csv。追加复验另见 refine_sources.csv。研报提供历史事实，题面附加条件、研究判断和反事实推导由本项目承担。",
        3,
    )
    note(
        660,
        77,
        "使用与披露",
        "用于学术研究、教学和评审方法测试。模型原答可能包含事实错误。对外使用金融数据应核对来源和使用许可。本研究不构成投资建议。",
    )
    end(
        "固定数据版本为 FinProf-Bench 8.0。报告数字、程序入口与证据表的逐页对应关系见 v8/EVIDENCE.md。"
    )


def specific():
    z = R["specificity"]
    page(
        12,
        "04   /   分项诊断",
        "删掉机制段，最受影响的是机制分吗？",
        "一篇报告可能获得六个相似分数。若某次修改主要改变一类内容，我们希望对应分项有更强响应。为此对同题、同评审的两次独读结果做追加分析。",
    )
    sec(165, "完整分析减去改写稿，各项原始等级平均差", "每行 60 对，单项 0 至 4 级")
    names = [
        ("no_mech", "删机制段"),
        ("l4", "删核查段"),
        ("foil", "同长换句"),
        ("polish", "追加术语"),
    ]
    vals = [
        [
            label,
            ratio(j["valid"], 60),
            *[f"{x:+.2f}" if x else "0.00" for x in j["shift"]],
        ]
        for k, label in names
        for j in [z[k]]
    ]
    table(
        182,
        ["改动", "可比", *DIMS],
        vals,
        [91, 66, 59, 59, 59, 59, 59, 59],
        rh=24,
        sz=9.65,
        emphasis=[2],
    )
    prose(
        332,
        "只在两次都能解析时求差。正数表示完整分析对应的分项更高。若所有分项都同幅下降，量表也能反映稿件整体变化，但无法指出具体少了什么。",
        3,
    )
    sec(396, "目标分项的变化比其余分项多多少？", "先逐对求差，再在可比对内取均值")
    vals = []
    for (k, label), target in zip(names, ["机制", "批判与决策", "推理与洞察"]):
        j = z[k]
        a, b = j["ci"]
        vals.append(
            [
                label,
                target,
                j["up"],
                j["tie"],
                j["down"],
                f"{j['mean']:+.3f}",
                f"[{a:+.2f}, {b:+.2f}]",
            ]
        )
    table(
        415,
        ["改动", "目标分项", "更强", "相同", "更弱", "差中之差", "95% 重抽区间"],
        vals,
        [82, 93, 46, 46, 46, 80, 118],
        rh=24,
        sz=9.5,
    )
    j = z["polish"]
    prose(
        541,
        f"删机制段时，从机制项的变化扣除其余五项的平均变化。另两行用指定两项的均值减去另四项的均值。追加术语没有设定目标项，两次六维完全相同的有 {j['same']}/{j['valid']} 对。稳定性有限，建议复核时要求具体引文。",
        3,
    )
    n = sum(z[k]["ci"][0] <= 0 <= z[k]["ci"][1] for k, _ in names[:3])
    note(
        626,
        108,
        "如何解读差异",
        f"三项对照中有 {n} 项的区间包含零。删除一段还会缩短稿件，改动也可能影响多个维度。等级均值假设间隔相同，表中方向数便于检查。已看到部分汇总后才追加这项分析，不能将六项解释成已经独立验证的能力。",
        "copper",
    )
    end(
        "dimension_edits.csv、summary.json 的 specificity。按题材成组重抽 10,000 次。缺失赋极端差值的上下界及分模型结果保留在附表。"
    )


def referral():
    z = R["referral"]
    p = z["all"]
    page(
        17,
        "06   /   D 组 · 追加诊断",
        "先标出与材料同数值的句子",
        "既然绝对涨幅和相对收益有时同值，能否先提醒评阅者？给定一个待核推导，先用算式得到目标量。若资料里已经出现了相同绝对值，把这些候选转交复核。",
    )
    sec(164, "将转介视为本轮未自动采纳", "40 个推导，143 个候选句")
    rows = []
    for k, label in [
        ("any", "所有数字候选"),
        ("filtered", "排除同数值后"),
        ("both", "双评均认可"),
        ("both_filtered", "双评且无同数值"),
    ]:
        a = p["outcomes"][k]
        rows.append(
            [label, a["tp"], a["fp"], a["fn"], pct(a["precision"]), pct(a["recall"])]
        )
    table(
        181,
        ["条件", "正确采纳", "误收", "漏收", "精确率", "召回率"],
        rows,
        [147, 84, 61, 61, 79, 79],
        rh=23.5,
        emphasis=[3],
    )
    prose(
        326,
        f"触发 {p['sent_for_review']}/40 个推导，涉及 {p['in_review']} 个候选句，其中 {p['positive_review']} 句确实回答了附加题。风险提示只用于安排检查。如果把所有提示句一概否定，也会错失真正的新增分析。",
        3,
    )
    note(
        382,
        82,
        "改善来自同一道题",
        "风险规则在看到 XS2 的错误后提出，两个触发项也都来自 XS2。移除该题后，没有其他题触发这条规则。观察到的精确率变化不足以证明它对新材料有效。",
        "copper",
    )
    sec(505, "若委托人给出一个待查算式，能否找到该先读哪一稿？", "B 组，各 30 题")
    vals = []
    for k, label in [
        ("bridge", "等长短评"),
        ("whole", "整稿改句"),
        ("wrong", "替换为错数"),
        ("noise", "干扰稿另列同值"),
    ]:
        a = z[k]
        vals.append([label, a["right"], a["wrong"], a["omitted"]])
    table(
        522,
        ["对照设置", "指向目标稿", "指错", "交回核查"],
        vals,
        [202, 111, 86, 112],
        rh=21.4,
        sz=9.6,
    )
    prose(
        663,
        "只有资料未出现同数值、且只有一稿包含该值时才指向该稿。给了算式就多了一条线索，不能与盲评直接比较。只要在另一稿中插入无关的相同数字，唯一定位就会失效。这也是为什么程序始终保留原句。",
        3,
    )
    end(
        "collisions.csv、formula_hints.csv 与 diagnostics.md。离线运行 python3 -B v8/diagnostics8.py v8/examples/paired.json 可复核基金示例。"
    )


def missing_page():
    z = R["unreturned"]
    page(
        26,
        "10   /   复核附录",
        "网络未回传，结论可能改变多少？",
        "主分析中，未收到答案的项目按未通过计。补充分析只放宽未回传的选择，保留所有已收到的回答，包括已知错误和无法解析的格式。",
    )
    sec(171, "按计划记录每一次缺口", "同一项可以有两次失败尝试")
    rows = []
    for k, st, title in zip(
        "ABCDEFG",
        ("field", "contrast", "transfer", "probe", "panel", "audit", "refine"),
        ("原稿", "改句", "换证据", "核句", "门槛", "反证", "拆分"),
    ):
        d = R["collection"]["stages"][st]
        rows.append(
            [
                k + "　" + title,
                d["planned"],
                d["saved"],
                d["attempt_errors"],
                d["planned"] - d["saved"],
                percentage(d["saved"], d["planned"]),
            ]
        )
    table(
        188,
        ["组别", "计划", "存档", "失败尝试", "最终未回", "回传率"],
        rows,
        [109, 76, 76, 87, 84, 79],
        rh=20.6,
        sz=9.35,
    )
    sec(388, "把缺失送到最有利和最不利的两端", "差值为后者减前者，单位为百分点")
    rows = []
    for k, label in [
        ("B", "综合与增量"),
        ("E", "增量与核算"),
        ("F", "增量与信号"),
        ("G", "直接与拆分"),
    ]:
        u = z[k]
        rows.append(
            [
                k + "　" + label,
                ratio(u["complete"], u["n"]),
                f"{u['complete_a']} 与 {u['complete_b']}",
                f"{u['a_low']} 与 {u['b_low']}",
                ci(u["range"]),
            ]
        )
    table(
        405,
        ["比较", "两法都回齐", "回齐组命中数", "全量命中数", "仅补未回的差值范围"],
        rows,
        [112, 91, 91, 88, 129],
        rh=22,
        sz=9.15,
        emphasis=[0],
    )
    prose(
        544,
        "B 为两序都对，E、F 是两个单胜状态下两序全对，G 限新增机构。若已到的任何必要选择错误，即使未回选择全对，该组也无法补救。拆分时枚举缺失的立场，确保同一个中间回答在两格中一致。",
        3,
    )
    note(
        630,
        102,
        "范围与置信区间的区别",
        "这里固定已收到的选择，给出未回项本身最多能带来的变化。它没有考虑重新抽题、换评审和统计误差。只分析回齐组也会改变样本构成。因此保留全量结果，并列出两种补充读法。",
    )
    end(
        "transport_bounds.csv、attempts.csv 与 receipts.csv。缺口分析在观察到网络故障后追加。覆盖按最终收到与否计，不能把未回项解释为模型主动拒答。"
    )


PAGES = (
    cover,
    summary_page,
    opening,
    literature,
    scope,
    rubric,
    field_case,
    field_stats,
    experiment,
    primary,
    solo,
    specific,
    shortcuts,
    contexts,
    remedial,
    claims_page,
    referral,
    effect_page,
    qualitative,
    reason_test,
    matched,
    handoff,
    topics_page,
    discussion,
    execution,
    missing_page,
    references,
)


def render(summary, tables, destination):
    global R, T, A, B, C, D, E, F, G, L
    R, T = summary, tables
    A, B, C, D, E, F, G = [R[n] for n in "ABCDEFG"]
    L = R["ladder"]
    from crosscheck8 import textual_anchors

    textual_anchors(summary)
    need(len(PAGES) == TOTAL, "页数")
    s.start(destination, TOTAL)
    for fn in PAGES:
        fn()
    s.finish()


if __name__ == "__main__":
    import analyse8

    ap = argparse.ArgumentParser(description="从封存结果重建报告，仅写新文件")
    ap.add_argument("file", type=Path)
    args = ap.parse_args()
    summary, tables = analyse8.build()
    analyse8.compare(OUT, analyse8.encode(summary, tables))
    render(summary, tables, args.file)
