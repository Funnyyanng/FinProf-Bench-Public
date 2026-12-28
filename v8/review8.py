"""Practical single-article diagnostics and mirrored comparisons. No requests unless --live is set."""

import argparse
from pathlib import Path
import sys
from core8 import (
    read,
    pack,
    sha,
    need,
    fresh,
    MODELS,
    DUO,
    evaluate,
    assignment,
    archive,
    gate,
    unpack,
)
from rubric8 import diagnostic, DIMS, SYSTEM, single, segments
from contrast8 import prompt, parse_pair
from plan8 import consensus
from claims8 import scan
from guard8 import filter_inference
from transport8 import infer, check_now
from diagnostics8 import overlap, locate
from compare8 import changes
from replay8 import trace
from profiles8 import history

CASE = ("domain", "question", "sources", "focus")
LEVELS = ("复述", "加工", "解释", "增量", "可证伪")
OLD = "范围 证据 方法 机制 风险 洞察 边界 表达 领域".split()
NOTE = "暂定档只表示两次评阅达到同一量表条件。来源、引用与推论间的逻辑需要复核。不得凭此自动定级投资研究或作出交易决定。"


def clean_str(v, cap=100000):
    need(
        type(v) is str and 0 < len(v.strip()) and len(v) <= cap and "\x00" not in v,
        "文本空白、长度越界或含空字节",
    )
    return v


def validate(d):
    need(
        type(d) is dict
        and set(CASE) | {"texts"} <= set(d) <= set(CASE) | {"texts", "checks"},
        "请提供 domain、question、focus、sources、texts 和可选 checks",
    )
    for k in ("domain", "question", "focus"):
        clean_str(d[k], 5000)
    need(
        type(d["sources"]) is list and 1 <= len(d["sources"]) <= 50,
        "材料应有 1 至 50 条",
    )
    for t in d["sources"]:
        clean_str(t, 20000)
    need(type(d["texts"]) is list and 1 <= len(d["texts"]) <= 2, "需要一份或两份稿件")
    for t in d["texts"]:
        segments(clean_str(t))
    tests = d.get("checks", [])
    need(type(tests) is list and len(tests) <= 25, "最多 25 项复算")
    for v in tests:
        need(
            type(v) is dict and set(v) == {"question", "expr", "unit"},
            "复算要有 question、expr、unit",
        )
        clean_str(v["question"], 1200)
        clean_str(v["unit"], 64)
        evaluate(v["expr"])
    return {k: d[k] for k in CASE}


def jobs(d):
    case = validate(d)
    texts = d["texts"]
    out = {
        f"s{j}": {"prompt": single(case, text), "limit": 420}
        for j, text in enumerate(texts)
    }
    if len(texts) == 2:
        for j in range(2):
            out[f"p{j}"] = dict(
                prompt=prompt(case, texts[j], texts[1 - j], "audit"), limit=240
            )
    return out


def binding(d):
    return sha(pack(dict(job=jobs(d), system=SYSTEM, input=d)))


def plan(d):
    z = jobs(d)
    return dict(
        version="8.0",
        binding=binding(d),
        system=SYSTEM,
        requests=z,
        blank={m: {k: "" for k in z} for m in DUO},
    )


def claims(text, checks, sources=()):
    return [
        dict(
            **q,
            exact=str(evaluate(q["expr"])),
            also_in_source=overlap(sources, q["expr"]),
            approx=round(float(evaluate(q["expr"])), 6),
            candidate_lines=[dict(line=k, **v) for k, v in scan(text, q).items()],
            meaning="只按数字绝对值检索。方向、时间、单位和语义均待核验。",
        )
        for q in checks
    ]


def prompts_for_human(z):
    if not z["valid"]:
        return ["独立通读，补全缺失的评阅。"]
    r = z["review"]
    out = []
    for key, f in [
        ("a", "对照 S%d 核查句〔%d〕的数值、主语和时间口径。" % (r["s"], r["a"])),
        ("b", "若删除句〔%d〕，读者会失去哪条可以检验的推论？" % r["b"]),
        ("c", "句〔%d〕给出的观察能排除哪种竞争解释？什么结果会改变行动？" % r["c"]),
    ]:
        if z["graph"]["refs"][key]["status"] == "exact" and (key != "a" or r["s"]):
            out.append(f)
    return z["reasons"] + out


def article(case, text, answers, checks, fields=None):
    rs = {}
    for m in DUO:
        z = diagnostic(case, text, answers[m], fields)
        z["follow_up"] = prompts_for_human(z)
        if z["valid"]:
            z["dimensions"] = dict(zip(DIMS, map(int, z["review"]["r"])))
            s = z["review"]["s"]
            if s:
                z["evidence"] = case["sources"][s - 1]
        risk = filter_inference(text, z)
        z["inference_guard"] = risk or "no_alert"
        if risk in ("heading", "label"):
            z["follow_up"].insert(
                0, "新增推论疑似指向标题或标签，请改查能支持判断的正文。"
            )
        rs[m] = z
    a, b = [rs[m] for m in DUO]
    level = a["level"] if a["level"] == b["level"] else None
    if any(v["inference_guard"] != "no_alert" for v in rs.values()):
        level = None
    diff = {}
    if a["valid"] and b["valid"]:
        diff = {
            name: abs(a["dimensions"][name] - b["dimensions"][name]) for name in DIMS
        }
    status = "分歧或缺项，请复审" if level is None else "同档，仍需核实证据"
    return dict(
        status=status,
        tentative=level,
        anchor=LEVELS[level - 1] if level else None,
        disagreements=diff,
        checks=claims(text, checks, case["sources"]),
        readers=rs,
    )


def grade(d, r, fields=None):
    case = validate(d)
    z = jobs(d)
    need(
        type(r) is dict
        and set(r) == {"binding", "responses"}
        and r["binding"] == binding(d),
        "稿件、任务或协议与回答不匹配",
    )
    replies = r["responses"]
    need(
        type(replies) is dict and set(replies) == set(DUO),
        "须按两个评阅槽位分别保留回答",
    )
    for answers in replies.values():
        need(
            type(answers) is dict
            and set(answers) == set(z)
            and all(type(v) is str and len(v) <= 100000 for v in answers.values()),
            "回答结构不全，缺失用空字符串",
        )
    outputs = []
    for j, t in enumerate(d["texts"]):
        outputs.append(
            article(
                case,
                t,
                {m: replies[m]["s" + str(j)] for m in DUO},
                d.get("checks", []),
                fields,
            )
        )
    pair = None
    if len(outputs) == 2:
        votes = [
            dict(slot=m, flip=j, **parse_pair(replies[m]["p" + str(j)], d["texts"], j))
            for m in DUO
            for j in (0, 1)
        ]
        k = consensus(votes, d["texts"], True)
        pair = dict(
            comparisons=votes,
            difference=changes(d["texts"]),
            quantitative=[
                dict(
                    question=c["question"],
                    **locate(case["sources"], d["texts"], c["expr"]),
                )
                for c in d.get("checks", [])
            ],
            priority_to_check=k + 1 if k is not None else None,
            reason="四次选择同一稿，且均能指出独有句。只作为核对线索。"
            if k is not None
            else "四次选择或独有引文未通过，交叉复核。",
        )
    return dict(binding=r["binding"], articles=outputs, pair=pair, note=NOTE)


def demo(i="YV1", w="ds"):
    tasks, texts = archive()
    need((i, w) in texts, "旧委托与作者代号组合不存在")
    t = tasks[i]
    a = texts[i, w]["answer"]
    q = dict(
        **assignment(t),
        texts=[a],
        checks=[dict(question=t["metric"], expr=t["expr"], unit=t["unit"] or "原单位")],
    )
    out = {}
    for m in DUO:
        event = trace("field", m, f"n-{i}-{w}")
        need(event["recipe"]["prompt"] == jobs(q)["s0"]["prompt"], "原请求未复原")
        out[m] = dict(s0=event["answer"]["answer"] if event["answer"] else "")
    gate_result = gate(t, a)
    result = grade(q, dict(binding=binding(q), responses=out), gate_result["fields"])
    old = history()
    legacy = {m: dict(zip(OLD, unpack(old[i, w, m]["vector"]))) for m in ("ds", "q35")}
    return dict(id=i, writer=w, gate=gate_result, legacy=legacy, case=q, result=result)


def live(d):
    return query(jobs(d), binding(d))


def query(requests, fingerprint):
    need(
        all(len(h["prompt"]) <= 12000 for h in requests.values()),
        "本工具的在线输入上限为每次 12000 字符，请将要评阅的材料分开",
    )
    results = {}
    for m in DUO:
        check_now(m)
        row = {}
        for k, h in requests.items():
            try:
                z = infer(m, h)
                need(z["reported"] == MODELS[m], "端点返回名称不符")
                row[k] = z["answer"]
            except (OSError, ValueError, RuntimeError, KeyError, IndexError, TypeError):
                print("该次未获有效响应，保留空白", m, k, file=sys.stderr)
                row[k] = ""
        results[m] = row
    return dict(binding=fingerprint, responses=results)


def main():
    ap = argparse.ArgumentParser(
        description="输入一份或两份匿名稿件，生成复核计划。默认只在本地运行。"
    )
    sub = ap.add_subparsers(dest="mode", required=True)
    a = sub.add_parser("demo")
    a.add_argument("id", nargs="?", default="YV1")
    a.add_argument("author", nargs="?", default="ds")
    for name in ("plan", "score", "collect"):
        p = sub.add_parser(name)
        p.add_argument("input", type=Path)
        if name == "score":
            p.add_argument("responses", type=Path)
        if name == "collect":
            p.add_argument(
                "--live",
                required=True,
                action="store_true",
                help="确认将匿名委托、材料和正文发往硅基流动的 q、g 两种配置",
            )
            p.add_argument("--save", type=Path, required=True)
    args = ap.parse_args()
    if args.mode == "demo":
        result = demo(args.id, args.author)
    else:
        d = read(args.input)
        if args.mode == "plan":
            result = plan(d)
        elif args.mode == "score":
            result = grade(d, read(args.responses))
        else:
            need(
                not args.save.exists() and not args.save.is_symlink(),
                "仅允许创建新回执文件",
            )
            r = live(d)
            fresh(args.save, pack(r))
            result = grade(d, r)
    sys.stdout.buffer.write(pack(result))


if __name__ == "__main__":
    main()
