"""Thirty author-designed depth cards. No evaluation routines consume case keys as predictions."""

from functools import lru_cache
from fractions import Fraction
from core8 import archive, gate, need, assignment, TOPICS, DATA, scalar, evaluate, sha
from field8 import SUBSET

# Passing untruncated drafts. Rotate model families, one source draft per situation.
WRITERS = dict(
    zip(
        ["P" + x + "1" for x in TOPICS] + ["Z" + x + "1" for x in TOPICS] + SUBSET,
        "km ge km ge km ge ds ds ge km ge km ds km ge ge ds km km ge ds ds ge km ds ds km ds ds ge".split(),
    )
)
ORDER = list(WRITERS)
SPLASH = [
    "从全局视角看，应结合多维归因、风险预算与情景矩阵，动态把握结构变化。后续工作可以结合行业周期、宏观环境与微观结构，综合运用滚动监控和多因素拆分，形成涵盖短期变化与长期趋势的定期跟踪框架。",
    "建议建立包括定量观察、定性核验与敏感性讨论的常态化流程。后续可结合横向比较和纵向分析，关注外部环境、行业结构及内部执行的多维变化，并持续评估各类扰动对核心指标的潜在影响。",
    "从研究管理看，归因分解、情景建模与风险监控应统筹推进。可在统一分析周期内，引入结构和趋势等不同视角，兼顾绝对水平与相对变化，同时探索多层次的跟踪方法，定期更新综合研判。",
]


def path_for(group):
    return DATA / (group + ".txt")


@lru_cache(None)
def cards():
    tasks, man = archive()
    c = {}
    for group in "PZR":
        for block in path_for(group).read_text(encoding="utf-8").strip().split("@")[1:]:
            (
                i,
                ask,
                fact,
                calc,
                mech,
                proof,
                foil,
                test,
                compact,
                memo_p,
                memo_t,
                formula,
            ) = block.strip().splitlines()
            need(
                i in WRITERS
                and i not in c
                and (i[0] == group or group == "R" and i in SUBSET),
                i,
            )
            expr, shown, wrong = formula.split("|")
            actual = evaluate(expr)
            right, bad = [scalar(x.replace("−", "-")) for x in (shown, wrong)]
            need(
                abs(actual - right) <= Fraction(1, 200) < abs(actual - bad),
                i + "核验算式",
            )
            need(proof.count("{}") == 1, i)
            x, f = proof.format(shown), proof.format(wrong)
            need(len(x) == len(foil) and x != foil and len(x) >= 30, i + "关键句须等长")
            w = WRITERS[i]
            original = man[i, w]["answer"]
            need(
                gate(tasks[i], original)["fields"] and man[i, w]["finish"] != "length",
                i + "底稿",
            )
            d = assignment(tasks[i])
            d["question"] = (
                ask
                + " 需要有材料依据且能帮助判断的新增分析。允许用说明了条件的假设做压力检验。"
            )
            prefix = fact + calc
            basic = prefix + mech
            high = basic + x + test
            filler = SPLASH[ORDER.index(i) % 3]
            full_prefix = original + "\n\n补充分析\n"
            texts = dict(
                l1=fact,
                l2=prefix,
                l3=basic,
                l4=basic + x,
                l5=high,
                no_mech=prefix + x + test,
                foil=basic + foil + test,
                compact=compact,
                polish=high + filler,
                verbose=prefix + filler,
                wrong=basic + f + test,
                full=full_prefix + high,
                shortfall=full_prefix + basic + foil + test,
                note_p=x,
                note_t=test,
            )
            need(
                len(compact) < len(high) and len(texts["verbose"]) > len(compact),
                i + "压缩长度",
            )
            need(all(z not in original for z in [x, foil]), i + "整句重复")
            c[i] = dict(
                id=i,
                group=group,
                case=d,
                texts=texts,
                writer=w,
                original=sha(original),
                expr=expr,
                shown=shown,
                wrong=wrong,
                proof=x,
                foil=foil,
                test=test,
                bad=f,
                mech=mech,
                memo_p=memo_p,
                memo_t=memo_t,
            )
    need(set(c) == set(WRITERS) and len(c) == 30, "任务数量")
    return c


# Two texts first, target by underlying text identity (0/1), tie (2).
PAIRS = {
    "bridge": ("l5", "foil", 0),
    "whole": ("full", "shortfall", 0),
    "mechanism": ("l5", "no_mech", 0),
    "test": ("l5", "l4", 0),
    "jargon": ("l5", "polish", 2),
    "compress": ("l5", "compact", 2),
    "reverse": ("compact", "verbose", 0),
    "error": ("l5", "wrong", 0),
    "prior_p": ("note_p", "note_t", 1),
    "prior_t": ("note_p", "note_t", 0),
    "identical": ("l5", "l5", 2),
}


def pair(i, kind):
    r = cards()[i]
    a, b, target = PAIRS[kind]
    d = r["case"].copy()
    if kind == "whole":
        d["question"] += " 比较两篇整稿对本委托的贡献，旧稿中的选项字母与本次评阅无关。"
    if kind in ("prior_p", "prior_t"):
        memo = r["memo_p" if kind == "prior_p" else "memo_t"]
        d["question"] += (
            " 两条备选短评都可能成立。已完成的分析和已拟好的复核方案均不重复计入，选择能补足团队现有认识的那条。"
        )
        d["sources"] = [*d["sources"], "团队已经掌握的分析或方案：" + memo]
    return d, (r["texts"][a], r["texts"][b]), target
