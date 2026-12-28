"""Offline scoring for a new manuscript or a user-supplied research assignment."""

import argparse
import re
import unicodedata
from fractions import Fraction
from pathlib import Path
from base7 import DIMS, WEIGHTS, DOMAIN, WORDS, pack, digest, load, require, mark, value
from legacy7 import catalogue, head
from design7 import F
from arithmetic7 import anchors, equations
from judging import quote_location, check_condition

PROFILES = {
    "复核": "能否追溯来源、版本、计算步骤和事实边界",
    "投委会": "目标、约束、情景、价值判断和行动阈值能否衔接",
    "行业": "可比口径、供需、产业链传导和替代解释是否充分",
    "风控": "敞口、压力条件、预警和应对是否匹配",
    "学术": "识别条件、预测可检验性、潜在混杂和外推是否说明",
}
GUIDE = {
    "范围": "明确对谁、在何时、解决什么问题",
    "证据": "关键事实有原始依据，数字、时点和单位能交叉核验",
    "方法": "方法适用，计算、基期和分母可还原",
    "机制": "区分相关与因果，并提出可区分的竞争解释",
    "风险": "说明可能改变判断的关键遗漏和量化情景",
    "洞察": "由证据推出新增、可检验的认识",
    "边界": "交代何时失效及应优先追查的事项",
    "表达": "结论清楚，事实、假设和建议可分辨",
}


def validate(d):
    require(
        type(d) is dict and set(d) == set(next(iter(catalogue().values()))),
        "题目字段与模板不一致",
    )
    require(
        all(type(v) is str and v.strip() and len(v) <= 4000 for v in d.values()),
        "题面字段不能为空或超长",
    )
    require(
        d["domain"] in DOMAIN.values() and d["reference"] in ("A", "B"),
        "题材或答案无效",
    )
    require(re.fullmatch("[A-Za-z][A-Za-z0-9_-]{1,30}", d["id"]), "题号")
    require(
        len(d["metric"]) < 100
        and not any(c in d["metric"] + d["unit"] for c in "\r\n="),
        "首行字段",
    )
    require(
        d["yes"] != d["no"] and re.fullmatch(r"[0-9.+\-*/() ]{1,128}", d["expr"]),
        "须用不同选项和常数四则式",
    )
    require(
        re.fullmatch(r"[+-]?[0-9]{1,24}(?:\.[0-9]{1,20})?", d["expected"])
        and abs(value(d["expr"], 0) - Fraction(d["expected"])) <= Fraction(1, 200),
        "参考值与算式不符",
    )
    if d["id"] in catalogue():
        require(d == catalogue()[d["id"]], "新题须用不同编号")
    return d


def prompt(d):
    options = [d["yes"], d["no"]] if d["reference"] == "A" else [d["no"], d["yes"]]
    return "\n".join(
        [
            d["brief"],
            *["[S%d] " % i + d["s" + str(i)] for i in (1, 2, 3)],
            "A. " + options[0],
            "B. " + options[1],
            "第一行写 "
            + d["metric"]
            + "=数字"
            + d["unit"]
            + "。第二行写 判断=A 或 判断=B。随后写正文，说明复算、关键依据、替代解释、风险及反转条件。",
        ]
    )


def check_input(d, text, slot, goal):
    validate(d)
    require(
        type(text) is str and text.strip() and len(text) <= 100000,
        "稿件为空或超过十万字符",
    )
    require(type(slot) is int and slot in (1, 2, 3), "稿位应为 1 至 3")
    require(goal in PROFILES, "委托用途")


def binding(d, text, slot, goal):
    return dict(
        schema="finprof.v7-form",
        task=d["id"],
        task_sha=digest(pack(d)),
        slot=slot,
        doc_sha=digest(text),
        purpose=goal,
        guide_sha=digest(pack([GUIDE, WEIGHTS, PROFILES[goal]])),
    )


def make_form(d, text, slot, goal, reader):
    check_input(d, text, slot, goal)
    require(
        re.fullmatch("[a-z][a-z0-9_-]{1,31}", reader), "使用小写英文评审编号，不填姓名"
    )
    return dict(
        **binding(d, text, slot, goal),
        reader=reader,
        scores={k: None for k in DIMS},
        fit=None,
        severity=None,
        quote="",
        source="",
        reason="",
    )


def decode(d, text, slot, goal, reviews):
    results = []
    seen = set()
    bodies = set()
    for r in reviews:
        require(
            type(r) is dict and type(r.get("reader")) is str, "评阅应为一个具名对象"
        )
        target = make_form(d, text, slot, goal, r["reader"])
        require(set(r) == set(target), "评阅字段不全或含额外字段")
        for k, v in binding(d, text, slot, goal).items():
            require(type(r[k]) is type(v) and r[k] == v, "稿件、用途或题目不匹配 " + k)
        uid = r["reader"]
        require(uid not in seen, "评审编号重复")
        seen.add(uid)
        require(
            type(r["scores"]) is dict and set(r["scores"]) == set(DIMS), "维度不完整"
        )
        vec = [r["scores"][k] for k in DIMS]
        points = mark(vec)
        require(
            all(type(r[k]) is int and r[k] in range(5) for k in ("severity", "fit")),
            "严重性和适配限 0 至 4",
        )
        require(
            all(
                type(r[k]) is str and 0 < len(r[k].strip()) <= 2000
                for k in ("quote", "source", "reason")
            ),
            "证据与理由不能为空或超长",
        )
        require(
            r["source"] in ("S1", "S2", "S3", "未提供", "方法"),
            "依据须选 S1、S2、S3、未提供或方法",
        )
        loc = quote_location(text, r["quote"])
        require(loc["excerpt"], "空引文")

        def compact(s):
            return "".join(unicodedata.normalize("NFKC", s).casefold().split())

        sig = (compact(loc["excerpt"]), compact(r["reason"]))
        require(sig not in bodies, "相同引文和理由重复，核实独立性后另行处理")
        bodies.add(sig)
        results.append(
            dict(
                reader=uid,
                points=points,
                fit=r["fit"],
                severity=r["severity"],
                source=r["source"],
                reason=r["reason"],
                vector=vec,
                **loc,
            )
        )
    return results


def evaluate(d, text, reviews=(), slot=1, goal="复核", boundary=False):
    check_input(d, text, slot, goal)
    heads = head(d, text)
    rows = decode(d, text, slot, goal, reviews)
    reasons = []
    if not heads["gate"]:
        reasons.append("首两行关键字段未通过")
    if not heads["has_body"]:
        reasons.append("缺少正文")
    start = quote_location(text, "")["start"]
    body = text[start:]
    arithmetic = equations(body)
    linked = anchors(body, d)
    if any(x["flag"] for x in arithmetic):
        reasons.append("正文列式超出显示精度，请核实输入、单位及舍入")
    condition = None
    if boundary:
        require(d["id"] in F, "该题没有配套临界条件")
        task = F[d["id"]]
        anchor = task["test"] + "，当且仅当" + task["xname"]
        # Inspect one whole, affirmative sentence. A substring may be negated or attributed.
        prefix = "敏感性补充（只变下述输入，其他独立量固定，派生量重算）。"
        pattern = re.compile(
            re.escape(anchor)
            + "(?:"
            + "|".join(WORDS.values())
            + ")"
            + r"[0-9]{1,10}(?:\.[0-9]{1,10})?"
            + re.escape(task["xu"])
            + "。"
        )
        if body.count("当且仅当") == 1:
            for line in body.splitlines():
                statement = line.strip().removeprefix(prefix)
                if pattern.fullmatch(statement):
                    condition = check_condition(statement, task)
                    if condition is not None:
                        condition["原句"] = statement
                        condition["提示"] = (
                            "ok 指此句是否通过指定公式。expected 指在 x 处题设条件是否成立。其他段落的立场和限定需另核。"
                        )
                    break
        if condition is None:
            reasons.append("指定条件缺失或不在语法范围内")
        elif not condition["ok"]:
            reasons.append("存在临界反例")
    if len(rows) < 3:
        reasons.append("不同评审不足三份")
    if any(not x["body_ok"] for x in rows):
        reasons.append("引文未通过正文定位")
    if any(x["severity"] >= 2 for x in rows):
        reasons.append("评审指出局部或更严重缺陷")
    if any(x["fit"] <= 1 for x in rows):
        reasons.append("委托适用性存在分歧或明显不足")
    if rows and max(x["points"] for x in rows) - min(x["points"] for x in rows) >= 20:
        reasons.append("评审分差至少20分")

    def avg(xs):
        return round(sum(xs) / len(xs), 3) if xs else None

    vector = {k: avg([x["vector"][j] for x in rows]) for j, k in enumerate(DIMS)}
    return {
        "任务": d["id"],
        "委托": goal,
        "核对问题": d["special"],
        "字段": heads,
        "正文辅助核查": {
            "可读列式": len(arithmetic),
            "需核对算式": [r for r in arithmetic if r["flag"]],
            "疑似单位换算": [r["quote"] for r in arithmetic if r["unit_candidate"]],
            "紧邻标记数": len(linked),
            "建议补推导": [r["quote"] for r in linked if not r["found"]],
            "限制": "算式位置从正文起算。按显示末位的半个单位比较。来源只核数值绝对量和单位，未命中可能为派生值。",
        },
        "参考": d["expr"] + " ≈ " + d["expected"] + d["unit"] + "  " + d["reference"],
        "指定条件": condition,
        "独立编号数": len(rows),
        "九项权重": dict(zip(DIMS, WEIGHTS)),
        "均值向量": vector,
        "用途适配_另报": avg([x["fit"] for x in rows]),
        "描述性分数": avg([x["points"] for x in rows]),
        "状态": "转复核" if reasons else "通过已设检查",
        "原因": reasons,
        "评阅": rows,
        "说明": "分数不抵消字段或证据问题。尚需核实人员独立性、正文主张、资料支持、相互矛盾和截断。",
    }


def main():
    q = argparse.ArgumentParser(description="离线核对新增研报，支持自编委托")
    q.add_argument("task", help="已有题号或新题 JSON 路径")
    q.add_argument("article", nargs="?", type=Path)
    q.add_argument("--slot", type=int, default=1)
    q.add_argument("--purpose", choices=PROFILES, default="复核")
    q.add_argument("--review", action="append", type=Path, default=[])
    q.add_argument("--prepare", nargs=2, metavar=("READER", "NEW_DIR"))
    q.add_argument("--boundary", action="store_true")
    try:
        a = q.parse_args()
        cat = catalogue()
        d = validate(cat[a.task] if a.task in cat else load(Path(a.task)))
        if a.article is None:
            require(not (a.review or a.prepare or a.boundary), "须指定稿件")
            print(prompt(d))
            return
        text = a.article.read_text(encoding="utf-8-sig")
        if a.prepare:
            require(not a.review and not a.boundary, "制表和导入应分开")
            who, folder = a.prepare
            r = make_form(d, text, a.slot, a.purpose, who)
            path = Path(folder)
            path.mkdir(exist_ok=False)
            (path / "review.json").write_bytes(pack(r))
            msg = prompt(d) + "\n\n待评稿\n" + text + "\n\n独立复核清单\n"
            msg += "\n".join(
                k + "  " + v
                for k, v in {
                    **GUIDE,
                    "领域": d["special"],
                    "用途": PROFILES[a.purpose],
                }.items()
            )
            msg += "\n九项和用途分别打 0 至 4 分，依次为缺失或相反、明显不足、基本、充分、可交叉核验。严重性从 0 至 4 为无、轻微、局部、影响主判断、推翻结论。\n"
            msg += "引文取首两非空行之后连续6至24字。source 填 S1、S2、S3、未提供或方法。reason 写明引文与依据能否支持提法。"
            (path / "待评稿.txt").write_text(msg, encoding="utf8")
            return
        result = evaluate(
            d, text, [load(p) for p in a.review], a.slot, a.purpose, a.boundary
        )
        print(pack(result).decode())
    except (OSError, ValueError, SyntaxError, ArithmeticError, RecursionError) as e:
        q.error(str(e))


if __name__ == "__main__":
    main()
