"""Build two answer-free review kits and validate partial or full independent returns."""

from pathlib import Path
from functools import lru_cache
import argparse
import re
import sys
from core8 import (
    TOPICS,
    DUO,
    archive,
    assignment,
    keyorder,
    need,
    uniq,
    print_case,
    sha,
    pack,
    table,
    sheet,
    fresh,
)
from field8 import SUBSET
from rubric8 import numbered, segments, DIMS, GUIDE
from cards8 import pair
from transfer8 import packet as evidence
from panel8 import packet as effect
from audit8 import packet as choice
from probe8 import context, candidates
from stats8 import kappa, groups, spearman, confusion

SLOTS = ("R1", "R2")
HEADERS = ("票号", "材料指纹", "任务", "档位", *DIMS, "结论", "句号", "把握", "理由")
A = "单篇"
B = "比较"
D = "核句"
LEVELS = "1 复述材料　2 完成加工　3 说明机制　4 得出有用的新判断　5 给出可区分解释或改变决策的检验"
INSTRUCTIONS = """# 金融研报独立盲评

请以个人判断作答。不要与另一位评阅者沟通，不需要查询作者、搜索答案或使用自动评分工具。全部情境只限研究练习，附加条件均以题设为准。请勿填写姓名、机构或其他可识别身份的内容。

先做第一部分的 10 篇单稿与第二部分的 10 道比较。第三部分 30 道比较及第四部分 67 道核句可另行完成。可分次评阅。请保留原始顺序及全部行，没做的题将各答题栏完全留空，不要补零。所有已答题均需填写把握（1 较低，2 中等，3 较高）及 6 到 240 字的具体理由。

- 单篇先独立定整体档位（1 至 5），再按下表评六个维度（0 至 4）。不用机械相加。句号栏填最能说明判断的一处原句编号，结论栏留空。应区分有依据的延期判断与空泛风险提示。
- 比较仅据本次委托选择贡献更大的一篇，结论填甲、乙、平或疑。相同为平，证据不足以判断优劣为疑。有胜稿时填该稿中的一个关键句编号，平或疑填 0。不要按篇幅和语气判断。
- 核句只选择确实写出所问量的候选，可用上下句澄清指代。纠正错误时明确给出正确口径也算，只有数值相同、仅作算式输入或无关门槛则不算。结论填“有”或“无”，句号填所有命中编号，以英文逗号分隔。无命中填 0。

可直接打开“评阅.html”，离线保存作答 CSV。页面不会自动上传或持久保存。关闭前导出并保管返回文件。也可阅读“材料.md”并用 UTF-8 编辑“答题.csv”，不要更改票号、指纹和任务类型。两种方式任选一种。评阅结果只交给本研究组织者。"""


def guidance():
    return (
        "\n\n".join(
            [INSTRUCTIONS, "## 单篇档位\n\n" + LEVELS, "## 各维评分依据"]
            + [
                f"**{n}**　"
                + "　".join(str(j) + " " + v for j, v in enumerate(GUIDE[n]))
                for n in DIMS
            ]
        )
        + "\n"
    )


@lru_cache(None)
def samples():
    tasks, man = archive()
    z = {}

    def add(stage, i, kind, case, ts, target, **kw):
        ticket = stage + "-" + i
        need(ticket not in z, "盲题重复")
        z[ticket] = dict(
            stage=stage,
            id=i,
            condition=kind,
            case=case,
            texts=list(ts),
            target=target,
            **kw,
        )

    for j, h in enumerate(TOPICS):
        ids = [i for i in tasks if i[0] in "XY" and i[1] == h and i not in SUBSET]
        i = keyorder(ids, "blind-A")[0]
        w = ["ge", "ds", "km"][j % 3]
        add("A", i, w, assignment(tasks[i]), [man[i, w]["answer"]], None)
        b = SUBSET[j]
        need(b[1] == h, "题材顺序")
        add("B", b, "whole", *pair(b, "whole"))
        phase = ("given", "open")[j % 2]
        add("C", "T" + h, phase, *evidence("T" + h, phase))
        for stage, fn, n, estates in (
            ("E", effect, "HL", ["west", "east", "equal"]),
            ("F", choice, "WJ", ["right", "both", "left"]),
        ):
            i = n[j % 2] + h
            s = estates[(j + (stage == "F")) % 3]
            task, p, answer = fn(i, s)
            add(stage, i, s, task, p, answer["target"])
    for i, r in candidates().items():
        if not r["candidates"]:
            continue
        task = assignment(tasks[r["id"]])
        item = r["probe"]
        ask = (
            item["question"]
            + " 单位为"
            + item["unit"]
            + "。候选句编号为 "
            + ", ".join(map(str, r["candidates"]))
        )
        add(
            "D",
            i,
            "claim",
            task,
            [context(r)],
            None,
            extra=ask,
            allowed=list(r["candidates"]),
        )
    need(len(z) == 117, "盲题数")
    return z


def phase(k):
    return {"A": 1, "B": 2, "D": 4}.get(k[0], 3)


@lru_cache(None)
def kit(slot):
    need(slot in SLOTS, "匿名槽位")
    data = samples()
    rows = []
    for phase_no in range(1, 5):
        names = [k for k in data if phase(k) == phase_no]
        original = keyorder(names, "presentation")
        mirror = keyorder(names, "crossover")
        for k in keyorder(names, slot + "-order"):
            r = data[k]
            typ = A if phase_no == 1 else D if phase_no == 4 else B
            t = r["texts"]
            flip = 0
            if typ == B:
                flip = (original.index(k) % 2) ^ int(
                    slot == "R2" and mirror.index(k) % 2 == 1
                )
                body = (
                    "甲稿\n" + numbered(t[flip]) + "\n\n乙稿\n" + numbered(t[1 - flip])
                )
            elif typ == D:
                body = r["extra"] + "\n\n" + t[0]
            else:
                body = numbered(t[0])
            public = dict(
                section=phase_no,
                ticket=slot + "-" + sha(slot + "/" + k)[:12],
                kind=typ,
                case=print_case(r["case"]),
                body=body,
            )
            public["stamp"] = "H" + sha(pack(public))
            rows.append((k, flip, public))
    need(len(set(r["ticket"] for _, _, r in rows)) == len(rows), "票号重复")
    return rows


def blank(slot):
    return [
        {
            **{c: "" for c in HEADERS},
            "票号": r["ticket"],
            "材料指纹": r["stamp"],
            "任务": r["kind"],
        }
        for _, _, r in kit(slot)
    ]


def emit(slot):
    from offline8 import html

    docs = [r for _, _, r in kit(slot)]
    text = "\n\n".join(
        "## 第%d部分 · %s · %s\n\n%s\n\n%s"
        % (
            r["section"],
            r["kind"],
            r["ticket"],
            r["case"].replace("\n", "  \n"),
            r["body"].replace("\n", "  \n"),
        )
        for r in docs
    )
    return {
        "说明.md": guidance().encode(),
        "材料.md": (text + "\n").encode(),
        "答题.csv": sheet(blank(slot), HEADERS),
        "评阅.html": html(
            "blind",
            dict(slot=slot, guide=guidance(), docs=docs, fields=HEADERS, dims=DIMS),
        ),
    }


def number(v, n):
    need(
        type(v) is str and re.fullmatch("[1-9][0-9]{0,4}", v) and int(v) <= n,
        "编号或评分越界",
    )
    return int(v)


def parse_return(slot, rows):
    raw = kit(slot)
    need(len(rows) == len(raw), "行数发生变化")
    out = {}
    for line, (k, flip, r) in zip(rows, raw):
        need(
            tuple(line) == HEADERS
            and (line["票号"], line["材料指纹"], line["任务"])
            == (r["ticket"], r["stamp"], r["kind"]),
            "表头、顺序、版本或评阅槽位错误",
        )
        if not any(line[h].strip() for h in HEADERS[3:]):
            continue
        confidence = number(line["把握"], 3)
        why = line["理由"].strip()
        need(6 <= len(why) <= 240 and "\x00" not in why, "理由需 6 至 240 字")
        meta = samples()[k]
        choice = line["结论"]
        evidence = line["句号"]
        if r["kind"] == A:
            need(not choice, "单篇无需填写结论")
            vals = [line[d] for d in DIMS]
            need(all(t in "01234" and len(t) == 1 for t in vals), "维度取值 0 至 4")
            score = number(line["档位"], 5)
            idx = number(evidence, len(segments(meta["texts"][0])))
            extra = dict(vector=list(map(int, vals)))
        else:
            need(not any(line[d] for d in ["档位", *DIMS]), "仅单稿填写维度和档位")
            extra = {}
            if r["kind"] == B:
                need(choice in ("甲", "乙", "平", "疑"), "比较须选甲、乙、平或疑")
                p = "甲乙平疑".index(choice)
                score = p ^ flip if p < 2 else p
                if p >= 2:
                    need(evidence == "0", "平或疑填 0")
                    idx = 0
                else:
                    idx = number(evidence, len(segments(meta["texts"][score])))
            else:
                need(choice in ("有", "无"), "核句须有或无")
                if choice == "无":
                    need(evidence == "0", "未找到须填 0")
                    idx = []
                else:
                    idx = [
                        number(x.strip(), 10000)
                        for x in evidence.replace("，", ",").split(",")
                    ]
                    need(
                        len(set(idx)) == len(idx) and set(idx) <= set(meta["allowed"]),
                        "只选不重复的候选编号",
                    )
                idx = sorted(idx)
                score = idx
        out[k] = dict(
            score=score, confidence=confidence, evidence=idx, why=why, **extra
        )
    return out


def compare_returns(x, y, output=None):
    """Summaries only. No identifiers, free text or individual decisions in output."""
    out = {}
    for stage in "ABCDEF":
        total = [k for k in samples() if k.startswith(stage + "-")]
        keys = [k for k in total if k in x and k in y]
        s = dict(
            planned=len(total),
            first=sum(k in x for k in total),
            second=sum(k in y for k in total),
            paired=len(keys),
        )
        out[stage] = s
        if not keys:
            continue
        a, b = [[z[k]["score"] for k in keys] for z in (x, y)]
        if stage == "D":
            ab = [
                (j in x[k]["score"], j in y[k]["score"])
                for k in keys
                for j in samples()[k]["allowed"]
            ]
            s["candidate_n"] = len(ab)
            s["same"] = sum(i == j for i, j in ab)
            s["kappa"] = kappa([i for i, _ in ab], [j for _, j in ab])
            if output:
                take = {
                    (r["key"], int(r["line"])): r for r in table(output / "claims.csv")
                }
                common = [
                    (take[(k[2:], j)], j in x[k]["score"])
                    for k in keys
                    for j in samples()[k]["allowed"]
                    if (j in x[k]["score"]) == (j in y[k]["score"])
                ]
                s["agreed_only"] = {
                    m: confusion((label, r[m] == "True") for r, label in common)
                    for m in ("positive", "any", "q", "g", "both")
                }
            continue
        s.update(same=sum(i == j for i, j in zip(a, b)), kappa=kappa(a, b))
        if stage == "A":
            s.update(
                ordinal_kappa=kappa(a, b, True),
                rho=spearman(a, b),
                dimensions={
                    name: kappa(
                        [x[k]["vector"][j] for k in keys],
                        [y[k]["vector"][j] for k in keys],
                        True,
                    )
                    for j, name in enumerate(DIMS)
                },
            )
            if output:
                data = uniq(
                    [
                        ((r["id"], r["writer"], r["model"]), r)
                        for r in table(output / "natural.csv")
                    ]
                )
                z = {}
                for m in DUO:
                    comparisons = []
                    for k in keys:
                        d = samples()[k]
                        r = data[d["id"], d["condition"], m]
                        if r["level"]:
                            comparisons.append(
                                ((x[k]["score"] + y[k]["score"]) / 2, int(r["level"]))
                            )
                    z[m] = dict(
                        n=len(comparisons),
                        rho=spearman(
                            [i for i, _ in comparisons], [j for _, j in comparisons]
                        ),
                    )
                s["model_against_mean"] = z
        else:
            common = {
                k: x[k]["score"] for k in keys if x[k]["score"] == y[k]["score"] != 3
            }
            s["agreed_excluding_unknown"] = len(common)
            s["agree_with_design"] = sum(
                samples()[k]["target"] == v for k, v in common.items()
            )
            if output:
                fn = {
                    "B": "pairs",
                    "C": "transfer_pairs",
                    "E": "panel_pairs",
                    "F": "mechanism_pairs",
                }[stage]
                rows = table(output / (fn + ".csv"))
                results = {}
                for (arm, m), rs in groups(rows, "arm", "model").items():
                    if m not in DUO:
                        continue
                    ix = uniq(
                        [((r["id"], r.get("kind", r.get("state"))), r) for r in rs]
                    )
                    stable = right = 0
                    for k, v in common.items():
                        task = samples()[k]
                        r = ix[task["id"], task["condition"]]
                        a1, a2 = int(r["first"]), int(r["second"])
                        stable += a1 == a2 < 3
                        right += a1 == a2 == v
                    results[arm + "-" + m] = dict(
                        common=len(common), stable=stable, matched=right
                    )
                s["model_both_orders"] = results
    return dict(
        status="unverified_external_inputs",
        note="此处仅汇总输入表，身份、独立完成与专业资质须另行确认。无分歧的子集可能偏易。",
        stages=out,
    )


def main():
    from core8 import OUT

    ap = argparse.ArgumentParser(
        description="导出两套独立盲评材料，或检查并合并匿名返回表。"
    )
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("create")
    p.add_argument("destination", type=Path)
    p = sub.add_parser("read")
    p.add_argument("first", type=Path)
    p.add_argument("second", type=Path)
    a = ap.parse_args()
    if a.cmd == "create":
        a.destination.mkdir(parents=True, exist_ok=False)
        for s in SLOTS:
            for n, b in emit(s).items():
                fresh(a.destination / s / n, b)
        print("两份独立材料已写入新的 R1 和 R2 目录，请分别交给两位评阅者。")
    else:
        first = parse_return("R1", table(a.first))
        second = parse_return("R2", table(a.second))
        need(first and second, "至少一份返回表全部为空，不能当作回收")
        need(first.keys() & second.keys(), "没有共同题目")
        sys.stdout.buffer.write(pack(compare_returns(first, second, OUT)))


if __name__ == "__main__":
    main()
