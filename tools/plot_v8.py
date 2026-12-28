"""Build the README graphic using the two fixed verification tasks, without dependencies."""

import csv
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "v8/results/decision_checks.csv"
FIGURE = ROOT / "docs/figures/depth-v8.svg"
STEPS = (
    ("correct", "选对结论"),
    ("consistent_and_correct", "且自报依据能推出选择"),
    ("weaker_verified", "且两条路径的作用都判对"),
    ("verified", "且全部中间量正确"),
)


def count(study, data):
    rows = [r for r in data if r["study"] == study]
    cases = Counter(r["id"] for r in rows)
    seen = {(r["id"], r["model"], r["state"], r["turn"]) for r in rows}
    if (len(cases) != 20 or set(cases.values()) != {12} or len(seen) != 240
            or Counter(r["model"] for r in rows) != {"q": 120, "g": 120}):
        raise ValueError("Expected 20 tasks, two configurations, three states, both orders")
    result = []
    previous = set(range(len(rows)))
    for key, _ in STEPS:
        if not all(r[key] in {"True", "False"} for r in rows):
            raise ValueError(key)
        passed = {i for i, r in enumerate(rows) if r[key] == "True"}
        if not passed <= previous:
            raise ValueError("The displayed conditions must be nested on these observations")
        result.append(len(passed))
        previous = passed
    return result


def chart():
    with DATA.open(encoding="utf-8-sig", newline="") as f:
        data = list(csv.DictReader(f))
    values = [count(s, data) for s in ("E", "F")]
    ink, soft = "#113242", "#476575"
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 980 408" width="980" height="408" role="img" aria-labelledby="title desc">',
        '<title id="title">答对以后，推导也正确吗？</title>',
        f'<desc id="desc">两种主评审各题换序，按三种条件合计。定量组逐层通过数为 {values[0]}，定性组为 {values[1]}，分母各 240 次。</desc>',
        '<rect width="980" height="408" fill="#f5f9f9" rx="16"/>',
        '<g font-family="Arial, PingFang SC, Microsoft YaHei, Noto Sans CJK SC, sans-serif">',
    ]

    def label(x, y, text, size=18, color=ink, weight=400, align="start"):
        out.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
                   f'fill="{color}" text-anchor="{align}">{text}</text>')

    label(30, 46, "答对以后，推导也正确吗？", 27, weight=700)
    label(946, 44, "FINPROF-BENCH   /   8.0", 15, "#006c63", 700, "end")
    label(30, 78, "20 题 × 2 种评审配置 × 3 种条件 × 2 种顺序。每组共 240 次，逐行增加核验要求。", 17, soft)
    label(30, 133, "通过条件", 18, soft, 600)
    for j, (_, desc) in enumerate(STEPS):
        label(30, 185 + 52*j, desc, 18, weight=600 if j in (0, 3) else 400)
    for i, (title, color) in enumerate([("定量  ·  决策门槛", "#00766d"), ("定性  ·  竞争解释", "#af4a26")]):
        x = 297 + 349*i
        label(x, 133, title, 19, color, 700)
        for j, n in enumerate(values[i]):
            y = 178 + 52*j
            out.append(f'<rect x="{x}" y="{y-9}" width="244" height="18" fill="#dce7e9"/>')
            out.append(f'<rect x="{x}" y="{y-9}" width="{n*244/240:.3f}" height="18" fill="{color}"/>')
            label(x+301, y+8, n, 24, color, 700, "end")
    out.append('<path d="M30 147H947 M30 361H947" fill="none" stroke="#c1d5d9"/>')
    label(30, 391, "灰色底条代表 240 次。定量题核对两项计算结果，定性题核对排除的成因和全部信号预测。", 16, soft)
    return "\n".join([*out, "</g>", "</svg>", ""]).encode("utf-8")


if __name__ == "__main__":
    raw = chart()
    if sys.argv[1:] == ["--check"]:
        if FIGURE.read_bytes() != raw:
            sys.exit("Figure out of sync")
        print("PASS: README figure matches decision_checks.csv")
    elif not sys.argv[1:]:
        FIGURE.parent.mkdir(exist_ok=True, parents=True)
        FIGURE.write_bytes(raw)
    else:
        sys.exit("Usage: python3 tools/plot_v8.py [--check]")
