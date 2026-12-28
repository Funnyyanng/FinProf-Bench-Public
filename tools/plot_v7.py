"""Render the README's topic-by-reviewer matrix from the released, order-aligned decisions."""

import csv
import json
from collections import Counter
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "v7/results"
FIGURE = ROOT / "docs/figures/whole-review-v7.svg"
READERS = {"ds": "DeepSeek", "q35": "Qwen3.5", "km": "Kimi"}
INK = "#0F3040"
PAPER = "#FFFFFF"
PALETTE = {
    "hit": ("✓", "稳定选对", "#007669", PAPER),
    "wrong": ("×", "稳定选错", "#AD3E21", PAPER),
    "switch": ("↔", "选择改变", "#B0D2E7", INK),
    "tie": ("=", "两轮均平", "#E0E7EB", INK),
    "invalid": ("?", "无效", "#F4C478", INK),
}


def rows(name):
    with (DATA / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def matrix():
    topics = [
        r["id"] for r in rows("conditions.csv") if r["kind"] in ("equality", "cutoff")
    ]
    if len(set(topics)) != 20 or "".join(i[0] for i in topics) != "Z" * 10 + "Y" * 10:
        raise ValueError("unexpected topic group")
    records = [
        r for r in rows("pairs.csv") if r["kind"] == "whole" and r["method"] in READERS
    ]
    grid = {(r["method"], r["id"]): r["status"] for r in records}
    if len(grid) != len(records) or len(grid) != 60:
        raise ValueError("incomplete or duplicate decision")
    summary = json.loads((DATA / "summary.json").read_bytes())["primary"]["whole"]
    for model in [*READERS, "pool"]:
        values = grid.values() if model == "pool" else [grid[model, t] for t in topics]
        counts = Counter(values)
        if any(counts[k] != summary[model][k] for k in PALETTE):
            raise ValueError("unexpected outcomes for " + model)
    return topics, grid


def render():
    topics, grid = matrix()
    totals = Counter(grid.values())
    desc = "，".join(f"{x[1]} {totals[k]} 次" for k, x in PALETTE.items())
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1100 368" width="1100" height="368" role="img" aria-labelledby="title desc">',
        '<title id="title">完整研报换序前后的评审结果</title>',
        f'<desc id="desc">{desc}。每列同一题，每行一种评审配置。</desc>',
        '<rect width="1100" height="368" rx="12" fill="#F5F8F9"/>',
        '<g font-family="Arial, PingFang SC, Microsoft YaHei, Noto Sans CJK SC, sans-serif">',
    ]

    def label(x, y, value, size, align="middle", weight=400, color=INK):
        parts.append(
            f'<text x="{x}" y="{y}" text-anchor="{align}" font-size="{size}" '
            f'font-weight="{weight}" fill="{color}">{escape(value)}</text>'
        )

    def tile(x, y, status, size):
        symbol, _, bg, fg = PALETTE[status]
        half = size // 2
        parts.append(
            f'<rect x="{x - half}" y="{y - half}" width="{size}" height="{size}" rx="4" fill="{bg}"/>'
        )
        label(x, y + size * 0.20, symbol, int(size * 0.63), weight=700, color=fg)

    label(30, 46, "同一对研报换序后，评审怎么选？", 28, "start", 700)
    label(1068, 46, "20 题 × 3 种评审配置", 21, "end", 400, "#46616F")
    label(379, 94, "教学题", 20, weight=700)
    label(853, 94, "机构材料改编题", 20, weight=700)
    for j, topic in enumerate(topics):
        x = 172 + j * 46 + (14 if j >= 10 else 0)
        label(x, 128, topic, 17, color="#425C68")
        for i, model in enumerate(READERS):
            tile(x, 161 + 47 * i, grid[model, topic], 40)
    for i, name in enumerate(READERS.values()):
        label(28, 168 + 47 * i, name, 21, "start", 700)
    for j, (key, (_, name, _, _)) in enumerate(PALETTE.items()):
        x = 46 + j * 217
        tile(x, 323, key, 32)
        label(x + 26, 330, f"{name}  {totals[key]}", 20, "start", 600)
    return "\n".join([*parts, "</g>", "</svg>", ""])


if __name__ == "__main__":
    FIGURE.write_bytes(render().encode("utf-8"))
