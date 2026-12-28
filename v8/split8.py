"""Use G on a new closed question without supplying an answer key. No verdict on overall quality."""

import argparse
from pathlib import Path
import sys
from core8 import DUO, need, pack, sha, read, fresh
from rubric8 import SYSTEM
from review8 import validate, query, clean_str
from refine8 import packet, posture, facts, parse, select
from replay8 import trace


def inputs(i):
    d, t, _ = packet(i, "given")
    alt, _, _ = packet(i, "open")
    return dict(**d, texts=list(t), alternative=alt["sources"][-1])


def plan(d):
    need(
        type(d) is dict
        and set(d)
        == {"question", "focus", "sources", "domain", "texts", "alternative"},
        "请提供两个意见和两种材料",
    )
    x = validate({k: v for k, v in d.items() if k != "alternative"})
    need(len(d["texts"]) == 2, "需要两份意见")
    last = clean_str(d["alternative"], 20000)
    need(last != x["sources"][-1], "两种材料相同")
    y = dict(x, sources=x["sources"][:-1] + [last])
    ts = d["texts"]
    prompts = [facts(x), facts(y), posture(x, ts), posture(x, ts[::-1])]
    z = {
        key: dict(prompt=p, limit=240)
        for key, p in zip(("source1", "source2", "order1", "order2"), prompts)
    }
    return dict(
        system=SYSTEM,
        requests=z,
        binding=sha(pack([d, SYSTEM, z])),
        blank={m: {k: "" for k in z} for m in DUO},
    )


def combine(d, r):
    p = plan(d)
    need(
        type(r) is dict
        and set(r) == {"binding", "responses"}
        and r["binding"] == p["binding"],
        "请核对材料与答卷版本",
    )
    need(
        type(r["responses"]) is dict and set(r["responses"]) == set(DUO),
        "应保留两个槽位",
    )
    out = {}
    labels = ["第一稿", "第二稿", "两稿均吻合", "无法判断", "无有效记录"]
    for m in DUO:
        ans = r["responses"][m]
        need(
            type(ans) is dict
            and set(ans) == set(p["requests"])
            and all(type(x) is str and len(x) <= 100000 for x in ans.values()),
            "保留所有问题，缺失用空字符串",
        )
        fs = [parse(ans["source" + j], "facts") for j in "12"]
        st = [parse(ans["order" + str(j + 1)], "posture", j) for j in range(2)]
        cells = [[select(f["labels"], s["labels"]) for s in st] for f in fs]
        out[m] = dict(
            materials=fs,
            stances=st,
            comparisons=[[labels[k] for k in z] for z in cells],
        )
    results = []
    for j in range(2):
        vs = {x for m in DUO for x in out[m]["comparisons"][j]}
        results.append(
            next(iter(vs))
            if len(vs) == 1 and vs.issubset(set(labels[:2]))
            else "需复核"
        )
    return dict(
        readers=out,
        priority_for_review=results,
        note="只核对一个封闭命题。两份意见若有相同立场、遗漏风险或存在歧义，仍须回到原文。该规则不评价整份研报质量。",
    )


def demo(i="MC"):
    d = inputs(i)
    p = plan(d)
    answers = {}
    for m in DUO:
        row = {}
        for kind in ["facts-given", "facts-open", "posture-0", "posture-1"]:
            t = trace("refine", m, i + "-" + kind)
            h = t["recipe"]
            name = (
                ("source1" if kind == "facts-given" else "source2")
                if kind.startswith("facts")
                else ("order2" if h["flip"] else "order1")
            )
            need(h["prompt"] == p["requests"][name]["prompt"], "原分析与复现不一致")
            row[name] = t["answer"]["answer"] if t["answer"] else ""
        answers[m] = row
    r = dict(binding=p["binding"], responses=answers)
    return dict(case=d, readings=combine(d, r))


def main():
    cli = argparse.ArgumentParser(
        description="将封闭问题的资料判断与意见判读拆开。默认完全离线。"
    )
    sub = cli.add_subparsers(dest="mode", required=True)
    sub.add_parser("demo").add_argument("id", nargs="?", default="MC")
    for name in ("plan", "score", "collect"):
        c = sub.add_parser(name)
        c.add_argument("input", type=Path)
        if name == "score":
            c.add_argument("answers", type=Path)
        if name == "collect":
            c.add_argument(
                "--live",
                action="store_true",
                required=True,
                help="允许将两种材料与稿件分开发送给硅基流动的 Q、G 两端",
            )
            c.add_argument("--save", type=Path, required=True)
    a = cli.parse_args()
    if a.mode == "demo":
        result = demo(a.id)
    else:
        data = read(a.input)
        p = plan(data)
        if a.mode == "plan":
            result = p
        elif a.mode == "score":
            result = combine(data, read(a.answers))
        else:
            need(not a.save.exists() and not a.save.is_symlink(), "请给出新回执路径")
            r = query(p["requests"], p["binding"])
            fresh(a.save, pack(r))
            result = combine(data, r)
    sys.stdout.buffer.write(pack(result))


if __name__ == "__main__":
    main()
