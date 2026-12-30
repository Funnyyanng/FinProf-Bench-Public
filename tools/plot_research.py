"""Draw the README sensitivity figure from the verified XU2 case, without network access."""

import csv
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "research/code/results/case_XU2.csv"
OUTPUT = ROOT / "docs/figures/xu2-sensitivity.svg"
NAVY, TEAL, RUST, MUTED = "#112f40", "#006d65", "#b2431b", "#485e68"


def render():
    with INPUT.open(encoding="utf-8-sig", newline="") as f:
        rows = {r["label"]: r for r in csv.DictReader(f)}

    def value(row):
        pct = 100 * int(row["num"]) / int(row["den"])
        if row["pct"] != f"{pct:.2f}%" or not 50 <= pct <= 85:
            raise ValueError("XU2 比例或坐标范围变化")
        return pct

    def x(v):
        return 302 + (v - 50) * 14.2

    marks = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="980" height="354" viewBox="0 0 980 354" role="img" aria-labelledby="title desc">',
        '<title id="title">偏股混合基金占新发主动权益基金的比例</title>',
        '<desc id="desc">同样从偏股混合类中减去十四只，重分类保持总数不变，去重同时减少总数。两种处理得到相反结论。</desc>',
        '<rect width="980" height="354" fill="#f6f9f9" rx="12"/>',
        """<g font-family="Inter, Arial, PingFang SC, Microsoft YaHei, Noto Sans CJK SC, sans-serif">""",
    ]

    def text(x, y, s, color=NAVY, size=20, weight=400, anchor="start"):
        marks.append(
            f'<text x="{x:.2f}" y="{y}" fill="{color}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{escape(s)}</text>'
        )

    baseline = rows["存量"]
    base = value(baseline)
    ref = x(base)
    text(30, 39, "新发样本的处理方式", NAVY, 18, 600)
    text(245, 39, "只数", NAVY, 18, 600, "middle")
    text(ref, 39, "存量基准 " + baseline["pct"], MUTED, 18, 600, "middle")
    text(948, 39, "新发占比", NAVY, 18, 600, "end")
    marks.append('<path d="M30 57H950" stroke="#c6d7d7"/>')
    for tick in (50, 60, 70, 80):
        pos = x(tick)
        marks.append(f'<path d="M{pos:.2f} 68V295" stroke="#dce6e6"/>')
        text(pos, 327, f"{tick}%", MUTED, 16, 400, "middle")
    marks.append(
        f'<path d="M{ref:.2f} 57V295" stroke="{NAVY}" stroke-dasharray="5 4" stroke-width="1.6"/>'
    )
    for i, (key, label) in enumerate(
        [
            ("新发", "原始统计"),
            ("重分类13只", "重分类 13 只"),
            ("重分类14只", "重分类 14 只"),
            ("去重14只", "去重 14 只"),
        ]
    ):
        r = rows[key]
        y = 92 + 57 * i
        pct = value(r)
        dot = x(pct)
        color = TEAL if pct > base else RUST
        text(30, y + 7, label, NAVY, 20, 600 if i > 1 else 400)
        text(245, y + 7, r["num"] + " / " + r["den"], MUTED, 18, 400, "middle")
        marks.append(
            f'<path d="M302 {y}H799" fill="none" stroke="#dee7e7" stroke-width="2"/>'
        )
        marks.append(
            f'<path d="M{ref:.2f} {y}H{dot:.2f}" stroke="{color}" stroke-width="4" stroke-linecap="round"/>'
        )
        marks.append(
            f'<circle cx="{dot:.2f}" cy="{y}" r="7" fill="{color}" stroke="white" stroke-width="2"/>'
        )
        text(948, y + 7, r["pct"], color, 22, 700, "end")
    return "\n".join(marks + ["</g>", "</svg>", ""])


if __name__ == "__main__":
    OUTPUT.write_text(render(), encoding="utf-8")
