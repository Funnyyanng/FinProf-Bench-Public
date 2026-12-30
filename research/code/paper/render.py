"""Optional research-paper typesetting. Input is the editable Markdown next to this script."""

import csv, re, sys
from pathlib import Path
import layout as v
from layout import ml, teal, navy, slate, muted, ink, line, pale, white
from layout import rect, seg, txt, wrap, width

links = [
    "https://aclanthology.org/2021.emnlp-main.300/",
    "https://arxiv.org/abs/2311.11944",
    "https://arxiv.org/abs/2306.05685",
    "https://arxiv.org/abs/2507.16248",
    "https://arxiv.org/abs/2604.21006",
    "https://arxiv.org/abs/2608.04374",
    "https://pdf.dfcfw.com/pdf/H301_AP202504221660638244_1.pdf#page=1",
]


def parse(text):
    lines = [x.strip() for x in text.strip().splitlines() if x.strip()]
    if lines[0].startswith('<a id="ch'):
        lines = lines[2:]
    title = lines.pop(0).lstrip("# ")
    info = [x.strip() for x in lines.pop(0)[4:-3].split("|")]
    blocks = []
    while lines:
        x = lines.pop(0)
        if x.startswith("<!--"):
            marker = x[4:-3].strip().split()
            rows = []
            while lines and lines[0].startswith("|"):
                rows.append([s.strip() for s in lines.pop(0).strip("|").split("|")])
            heads, align, *body = rows
            if marker[0] == "fig":
                blocks.append(("fig", (marker[1], heads, body)))
            else:
                blocks.append(
                    (
                        "table",
                        (
                            heads,
                            body,
                            [int(w) for w in marker[1].split(",")],
                            ["right" if ":" in s else "left" for s in align],
                        ),
                    )
                )
        elif x.startswith("- ["):
            m = re.fullmatch(r"- \[([^]]+)\]\(#ch(\d)\)　(.+?)　([0-9–]+)", x)
            if not m:
                raise ValueError(x)
            blocks.append(("toc", m.groups()))
        elif x.startswith("##"):
            blocks.append(("sec", x.lstrip("# ")))
        elif x.startswith("_"):
            blocks.append(("note", x[1:-1]))
        elif x.startswith("> "):
            blocks.append(("take", x[2:]))
        elif re.match(r"^\[\d\]", x):
            blocks.append(("ref", x))
        else:
            blocks.append(("para", x))
    return title, info, blocks


def paint_header(n, title, info):
    section, note, source = info
    key = f"page-{n}"
    v.doc.bookmarkPage(key)
    if n in (2, 4, 9, 12, 18, 19):
        v.doc.addOutlineEntry(section if n != 19 else "附录与参考资料", key)
    v.doc.addOutlineEntry(f"{n:02d}   {title}", key, level=int(n > 1))
    if n > 1:
        v.doc.linkRect(
            "目录", "page-1", (ml, v.H - 78, v.right, v.H - 52), relative=0, thickness=0
        )
        txt(v.right, 69, "返回目录", 8.8, "s", muted, "right")
    txt(ml, 34, "FinProf-Bench", 11.7, "a", navy)
    x = ml + 91
    seg(x, 25, x, 35, line, 1)
    txt(x + 11, 33.4, "金融研究报告评测", 8.9, "s", muted)
    txt(
        v.right,
        33.4,
        "跨题材研究版    /    2026.12",
        9,
        "s",
        muted,
        "right",
    )
    seg(ml, 46, v.right, 46, line, 0.8)
    seg(ml, 46, ml + 55, 46, teal, 2.1)
    seg(ml, 790, v.right, 790, line, 0.7)
    txt(ml, 805, note, 8.15, "s", muted, maxw=456)
    txt(ml, 820, source, 8.2, "s", teal, maxw=420)
    txt(v.right, 815, f"{n:02d}  /  {v.pages:02d}", 9.2, "a", muted, "right")
    if n == 1:
        txt(ml, 76, "研究报告    /    金融文本评测", 10.4, "b", teal)
        txt(v.right, 76, "2026 年 12 月 30 日", 10, "s", muted, "right")
        txt(ml, 120, title, 22.9, "b", navy, maxw=v.mw)
    else:
        txt(ml, 69, section, 10, "b", teal)
        txt(ml, 101, title, 20.6, "b", ink, maxw=v.mw)


def profiles(y, heads, rows):
    rect(ml, y + 2, v.mw, 24, navy)
    for x, t in zip((8, 83, 178, 291, 353, 467), heads):
        txt(ml + x, y + 18, t, 9.7, "b", white)
    colors = ["#913C25", "#F3DAC9", "#E5EBEC", "#BDE1D9", "#006960"]
    for i, (dim, items, a, mean, b, mean2) in enumerate(rows):
        t = y + 26 + i * 24
        if i % 2:
            rect(ml, t, v.mw, 24, "#F4F7F7")
        txt(ml + 8, t + 16, dim, 10.5, "s", ink)
        txt(ml + 83, t + 16, items, 9.8, "r", slate)
        for x, values, avg in [(ml + 178, a, mean), (ml + 353, b, mean2)]:
            for j, num in enumerate(values.split("/")):
                rect(x + j * 32, t + 3.4, 30, 17.2, colors[int(num)])
                txt(
                    x + 15 + j * 32,
                    t + 15.6,
                    num,
                    10.2,
                    "a",
                    white if int(num) in (0, 4) else navy,
                    "center",
                )
            txt(x + 135, t + 16, avg, 10.6, "a", navy, "right")
        seg(ml, t + 24, v.right, t + 24, line, 0.45)
    seg(ml, y + 218, v.right, y + 218, teal, 0.9)


def literature(y, heads, body, ws, draw):
    if draw:
        with (Path(__file__).resolve().parents[1] / "data/related.psv").open(
            encoding="utf-8", newline=""
        ) as f:
            urls = {r["work"]: r["url"] for r in csv.DictReader(f, delimiter="|")}
        rect(ml, y + 2, v.mw, 23, navy)
        x = ml
        for w, h in zip(ws, heads):
            txt(x + 6, y + 17.8, h, 9.6, "b", white, maxw=w - 10)
            x += w
    t = y + 25
    for j, row in enumerate(body):
        lines = []
        for k, (s, w) in enumerate(zip(row, ws)):
            if k == 0 and s.startswith("Deep FinResearch"):
                s = s.replace(" Bench", "\nBench")
            if k == 0 and s.startswith("FinResearchBench"):
                s = s.replace(" [", "\n[")
            preferred_breaks = {
                "整稿、预测、主张": "整稿、\n预测、主张",
                "最大深度得分占 40%，平均叶深得分占 60%": "最大深度得分占 40%，\n平均叶深得分占 60%",
                "区分论点节点和证据节点": "区分论点节点\n和证据节点",
            }
            lines.append(
                wrap(preferred_breaks.get(s, s), w - 13, 9.4, "b" if k == 0 else "s")
            )
        h = max(map(len, lines)) * 12.8 + 11
        if draw:
            if j == len(body) - 1:
                rect(ml, t, v.mw, h, pale)
            elif j % 2:
                rect(ml, t, v.mw, h, "#F2F6F6")
            x = ml
            if urls[row[0]]:
                v.doc.linkURL(
                    urls[row[0]],
                    (ml, v.H - t - h, ml + ws[0], v.H - t),
                    relative=0,
                    thickness=0,
                )
            for k, (ls, w) in enumerate(zip(lines, ws)):
                for n, q in enumerate(ls):
                    txt(
                        x + 6,
                        t + (h - len(ls) * 12.8) / 2 + 10 + n * 12.8,
                        q,
                        9.4,
                        "b" if k == 0 else "s",
                        teal if j == len(body) - 1 or k == 0 else ink,
                        maxw=w - 8,
                    )
                x += w
            seg(ml, t + h, v.right, t + h, line, 0.6)
        t += h
    return t - y


def score_table(y, heads, body, ws, draw):
    if draw:
        t = y + 2
        for j, row in enumerate([heads, *body]):
            hh = 22 if j == 0 else 21
            if j == 0:
                rect(ml, t, v.mw, hh, navy)
            elif ((j - 1) // 3) % 2 == 1:
                rect(ml, t, v.mw, hh, "#F2F6F6")
            if j:
                val = int(row[1])
                rect(
                    ml + ws[0] + 2,
                    t + 2.5,
                    ws[1] - 4,
                    hh - 5,
                    ["#913C25", "#F3DAC9", "#E5EBEC", "#BDE1D9", "#006960"][val],
                )
            x = ml
            for k, (w, z) in enumerate(zip(ws, row)):
                font = "b" if j == 0 or k == 1 else "s"
                color = (
                    white
                    if j == 0 or (k == 1 and val in (0, 4))
                    else (teal if k == 2 else ink)
                )
                align = "center" if k in [1, 2] else "left"
                txt(
                    x + (w / 2 if align == "center" else 5),
                    t + hh / 2 + 3.15,
                    z,
                    9.1 if k == 4 else 9.45,
                    font,
                    color,
                    align,
                    maxw=w - 9,
                )
                x += w
            t += hh
            if j % 3 == 0:
                seg(ml, t, v.right, t, line, 0.65)
    return 2 + 22 + 21 * len(body)


def figure(y, kind, headers, rows, draw):
    if kind == "profile":
        if draw:
            profiles(y, headers, rows)
        return 222
    if kind == "joint":
        # Stable wins, ties and referrals share the same denominator.
        if draw:
            x0, cw, rh = ml + 131, 76, 22
            rect(ml, y + 1, v.mw, rh, navy)
            txt(ml + 9, y + 16, "深度 / 专业质量", 10, "b", white)
            for j, label in enumerate(headers[1:]):
                txt(x0 + (j + 0.5) * cw, y + 16, label, 10, "b", white, "center")
            for i, row in enumerate(rows):
                top = y + 1 + rh * (1 + i)
                rect(ml, top, v.mw, rh, "#F1F5F5" if i < 4 else pale)
                txt(ml + 9, top + 15, row[0], 10, "b", navy)
                for j, val in enumerate(row[1:]):
                    pos = x0 + j * cw
                    fill, fg = ("#F6F8F9", slate) if max(i, j) < 4 else (pale, teal)
                    if max(i, j) < 2:
                        fill, fg = (teal, white) if i == j else ("#FFE5D4", v.copper)
                    rect(pos + 0.5, top + 0.5, cw - 1, rh - 1, fill)
                    txt(pos + cw / 2, top + 15, val, 10.8, "a", fg, "center")
            seg(ml, y + 133, v.right, y + 133, teal, 0.8)
        return 138
    h = {"design": 146, "ratios": 176, "funnel": 146, "split": 89}[kind]
    if not draw:
        return h
    if kind == "design":
        rect(ml, y + 2, v.mw, 23, navy)
        for x, s in zip((ml + 31, ml + 166, ml + 354), headers):
            txt(x, y + 17, s, 9.6, "b", white)
        x = ml + 13
        seg(x, y + 39, x, y + 119, "#98BBBA", 1.3)
        for j, (label, evidence, target) in enumerate(rows):
            t = y + 43 + j * 26
            v.dot(x, t - 3, 7.3, teal if j < 3 else "#436C83")
            txt(x, t, str(j + 1), 8.5, "a", white, "center")
            txt(ml + 31, t, label, 11, "b", ink)
            txt(ml + 166, t, evidence, 10.5, "s", slate)
            txt(ml + 354, t, target, 10.5, "b", teal)
            if j < 3:
                seg(ml + 31, t + 9, v.right, t + 9, line, 0.6)
        seg(ml, y + 134, v.right, y + 134, teal, 1)
    elif kind == "ratios":
        x = ml + 193
        end = v.right - 54
        scale = (end - x) / 40
        base = x + scale * (float(rows[1][2][:-1]) - 50)
        txt(ml, y + 14, "检验情境", 9.2, "b", muted)
        txt(ml + 106, y + 14, "分子 / 分母", 9.2, "b", muted)
        txt(v.right, y + 14, "占比", 9.2, "b", muted, "right")
        for tick in [50, 60, 70, 80, 90]:
            p = x + scale * (tick - 50)
            txt(p, y + 14, str(tick) + "%", 8.4, "r", muted, "center")
            seg(p, y + 23, p, y + 159, line, 0.6)
        seg(base, y + 23, base, y + 159, navy, 1)
        for j, (label, ratio, percent, sign) in enumerate(rows):
            t = y + 37 + j * 28
            txt(ml, t, label, 10.3, "s", ink)
            txt(ml + 106, t, ratio, 10, "r", muted)
            p = x + scale * (float(percent[:-1]) - 50)
            color = {"高": teal, "低": v.copper, "相等": navy}[sign]
            seg(base, t - 3.1, p, t - 3.1, color, 2)
            v.dot(p, t - 3.1, 3.75, color)
            txt(v.right, t, percent, 10.2, "a", color, "right")
        seg(ml, y + 165, v.right, y + 165, line, 0.65)
    elif kind == "funnel":
        x = ml + 155
        txt(ml, y + 14, headers[0], 9.3, "b", muted)
        txt(x, y + 14, "占初始 150 对的比例", 9.3, "s", muted)
        txt(v.right - 70, y + 14, headers[1], 9.3, "b", muted, "right")
        txt(v.right, y + 14, "本步排除", 9.3, "b", muted, "right")
        for j, (label, pairs, lost) in enumerate(rows):
            t = y + 39 + j * 28
            txt(ml, t, label, 10.2, "s", ink)
            rect(x, t - 10, 203, 12, "#E8EFF0")
            rect(x, t - 10, int(pairs) / 150 * 203, 12, teal if j == 3 else "#45768A")
            txt(v.right - 70, t, pairs, 10.6, "a", teal if j == 3 else navy, "right")
            txt(v.right, t, lost, 10.6, "r", slate, "right")
        seg(ml, y + 135, v.right, y + 135, line, 0.6)
    elif kind == "split":
        x = ml
        colors = [teal, "#904329", "#D58552", "#365367", "#839398"]
        for j, (label, count) in enumerate(rows):
            w = int(count) * v.mw / 60
            rect(x, y + 8, w - 1.4, 27, colors[j])
            x += w
            sx = ml + j * 103
            rect(sx, y + 51, 7, 7, colors[j])
            txt(sx + 12, y + 58, label, 9.8, "s", slate)
            txt(sx + 12, y + 76, count + " 次", 11, "b", navy)
    return h


def place(block, y, s, draw):
    kind, x = block
    space = s[0]
    sz, lh = s[1:3]
    if kind == "toc":
        label, chapter, desc, span = x
        if draw:
            txt(ml + 2, y + 16, label, 10.75, "b", navy)
            txt(ml + 199, y + 16, desc, 10, "s", slate)
            txt(v.right - 4, y + 16, span, 10.3, "a", teal, "right")
            seg(ml, y + 23, v.right, y + 23, line)
            v.doc.linkRect(
                label,
                "page-" + str(int(span[:2])),
                (ml, v.H - y - 23, v.right, v.H - y),
                relative=0,
                thickness=0,
            )
        return 25.5
    if kind == "sec":
        if draw:
            txt(ml, y + 15, x, 12.9, "b", teal, maxw=v.mw)
        return 21 + space * 0.60
    if kind == "table":
        heads, body, ws, align = x
        if heads[0] == "基准":
            return literature(y, heads, body, ws, draw) + space
        if len(body) == 24:
            return score_table(y, heads, body, ws, draw) + space
        size = 9.85
        while size > 8 and any(
            width(val, size, "b") > w - 15 or width(val, size, "s") > w - 15
            for row in [heads, *body]
            for val, w in zip(row, ws)
        ):
            size -= 0.15
        rh = 19 + space * 0.46
        if draw:
            v.table(
                y + 3,
                heads,
                body,
                ws,
                rh,
                rh + 1,
                size,
                align,
                [len(body) - 1] if body[-1][0] in ["合计", "Astra 补齐"] else [],
            )
        return 4 + rh * (len(body) + 1) + space * 0.6
    if kind == "fig":
        return figure(y, *x, draw)
    if kind == "take":
        lines = wrap(x, v.mw - 32, 10.4, "s")
        if draw:
            rect(ml, y + 1, v.mw, 17 + len(lines) * 16, pale)
            rect(ml, y + 1, 2.5, 17 + len(lines) * 16, teal)
            for i, t in enumerate(lines):
                txt(ml + 13, y + 21 + 16 * i, t, 10.4, "s", navy, maxw=v.mw - 18)
        return 20 + len(lines) * 16 + space
    font = "h"
    c = ink
    w = v.mw - 6
    x0 = ml
    gap = space
    if kind == "note":
        sz = 8.85
        lh = 13.0
        c = muted
        font = "s"
        gap = space * 1.15
    if kind == "ref":
        sz = 9.7
        lh = 14.25
        c = slate
        font = "s"
        gap = space * 0.68
        w -= 24
        x0 += 24
    if kind == "ref":
        no = int(x[1])
        x = x[4:]
        if draw:
            txt(ml, y + sz, f"[{no}]", 9.6, "a", teal)
    lines = wrap(x, w, sz, font)
    if draw:
        for i, t in enumerate(lines):
            txt(x0, y + sz + i * lh, t, sz, font, c, maxw=w + sz)
        if kind == "ref":
            v.doc.linkURL(
                links[no - 1],
                (ml, v.H - y - len(lines) * lh, v.right, v.H - y),
                relative=0,
                thickness=0,
            )
    return len(lines) * lh + gap


def typeset(n, item):
    title, info, blocks = item
    v.page = n
    paint_header(n, title, info)
    start = 118
    if n == 1:
        txt(ml, 148, blocks.pop(0)[1], 12.6, "s", slate, maxw=v.mw)
        seg(ml, 168, v.right, 168, line, 0.8)
        start = 181

    def fit(s, draw=False):
        y = start
        for b in blocks:
            y += place(b, y, s, draw)
        return y

    sizes = [
        (12, 11.75, 19.6),
        (11.4, 11.6, 19.1),
        (10.6, 11.5, 18.9),
        (9.8, 11.4, 18.6),
        (9, 11.3, 18.35),
        (8.7, 11.2, 18),
        (8, 11.1, 17.75),
        (7.5, 11.05, 17.5),
        (7, 11, 17.3),
        (6.7, 10.95, 17.1),
        (6.1, 10.9, 16.7),
        (5.5, 10.8, 16.45),
        (5.0, 10.7, 16.15),
    ]
    s = next((a for a in sizes if fit(a) <= 780), sizes[-1])
    end = fit(s, True)
    print(n, "size", s[1], "end", round(end, 2))
    if end > 784:
        v.warnings.append((n, "height", end))
    v.doc.showPage()


def main():
    if len(sys.argv) != 2:
        sys.exit("请指定一个新 PDF 路径")
    md = Path(__file__).with_name("研究报告.md").read_text(encoding="utf-8")
    parts = [parse(b) for b in md.strip().split("\n---\n")]
    v.start(sys.argv[1], len(parts))
    for n, t in enumerate(parts, 1):
        typeset(n, t)
    v.finish()


if __name__ == "__main__":
    main()
