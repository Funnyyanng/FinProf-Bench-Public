"""Manual rubric workbench. Does not request, train or simulate an automatic judge."""

import argparse
from itertools import product
from pathlib import Path
import sys
from core8 import V, read, need, pack, fresh, sha
from offline8 import html
from rubric8 import DIMS, GUIDE, WEIGHTS, ordinal, diagnostic
from review8 import validate, LEVELS
from guard8 import filter_inference


def catalog():
    """The browser uses the exact Python tier map, indexed by the six-digit base-five rating."""
    return "".join(str(ordinal(list(p))) for p in product(range(5), repeat=6))


def render():
    example = read(V / "examples/paired.json")
    return html(
        "reader",
        dict(
            dims=DIMS,
            guide=GUIDE,
            weights=WEIGHTS,
            lookup=catalog(),
            levels=LEVELS,
            example=example,
        ),
    )


def check(data):
    need(
        type(data) is dict
        and set(data) == {"version", "case", "reading", "origin"}
        and data["version"] == "8.0"
        and data["origin"] == "manual",
        "需要本版手工评阅文件",
    )
    d = data["case"]
    case = validate(d)
    need(len(d["texts"]) == 1, "只接受一篇手工评阅")
    text = d["texts"][0]
    z = diagnostic(case, text, pack(data["reading"]).decode("utf-8"))
    need(z["valid"], "评阅缺少必要字段")
    risk = filter_inference(text, z)
    reasons = z["reasons"][:]
    if risk in ("heading", "label"):
        reasons.append("推论句疑似标题或标签")
    return dict(
        origin="manual",
        sha256=sha(pack(data)),
        review=z,
        guard=risk or "no_alert",
        level=z["level"] if not reasons else None,
        follow_up=reasons,
        note="仅复算您填写的六维等级并检查位置，未进行模型评审。不能作为项目专家盲评回收。",
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description="手工评阅页的生成与答卷复算。全部离线")
    sub = cli.add_subparsers(dest="cmd", required=True)
    sub.add_parser("create").add_argument("output", type=Path)
    sub.add_parser("check").add_argument("input", type=Path)
    args = cli.parse_args()
    if args.cmd == "create":
        fresh(args.output, render())
    else:
        sys.stdout.buffer.write(pack(check(read(args.input))))
