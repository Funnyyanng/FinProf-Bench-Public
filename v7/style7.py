"""Rebuild the Chinese research report with ReportLab. PDF is not needed by the core CLI."""

from pathlib import Path
import os, re

X = Path(__file__).resolve().parent
ROOT = X.parent
import json
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

f = "/System/Library/Fonts/"
for k, p, i in [
    ("s", f + "STHeiti Light.ttc", 1),
    ("b", f + "STHeiti Medium.ttc", 1),
    ("h", f + "Supplemental/Songti.ttc", 0),
    ("r", f + "Supplemental/Arial.ttf", 0),
    ("a", f + "Supplemental/Arial Bold.ttf", 0),
]:
    path = os.getenv("FP_FONT_" + k.upper(), p)
    pdfmetrics.registerFont(TTFont(k, path, subfontIndex=i if path == p else 0))
R = json.loads((X / "results/summary.json").read_bytes())
names = {
    "ds": "DeepSeek",
    "km": "Kimi",
    "qw": "Qwen3",
    "q35": "Qwen3.5",
    "ge": "Gemini",
    "pool": "配置合计",
}
J = ("ds", "q35", "km")
P = R["primary"]
U = R["solo"]
B = R["baseline"]
G = R["goals"]
O = R["post"]
A = R["legacy"]
S = R["sources"]
Z = R["state"]
K = R["meta"]
V = R["natural"]


def start(total=21):
    global W, H, mw, right, doc, pages, output
    pages = total
    W, H = A4
    mw = W - ml * 2
    right = W - ml
    output = ROOT / "output/pdf/FinProf-Bench_7.0_研究报告.pdf"
    output.parent.mkdir(parents=True, exist_ok=True)
    doc = canvas.Canvas(str(output), pagesize=A4, invariant=1, pageCompression=1)
    doc.setTitle("FinProf-Bench 7.0 | 数字算对以后，AI 能识别金融研报中的推理错误吗？")
    doc.setAuthor("FinProf-Bench")
    doc.setSubject("面向十类金融研究的可复算评测与自动评审验证")
    doc.setCreator("FinProf-Bench 7.0")
    doc.showOutline()


def finish():
    assert page == pages
    doc.save()
    if warnings:
        raise ValueError(warnings)
    print(output.name)


ink = "#122F40"
navy = "#102B3A"
slate = "#304B5A"
muted = "#435E6C"
teal = "#006C63"
mint = "#6DE0C5"
pale = "#E4F3EF"
sea = "#1D8E80"
light = "#F1F5F5"
white = "#FFFFFF"
copper = "#AC4A20"
sand = "#FFF2E6"
amber = "#EBAC62"
line = "#D8E3E4"
ml = 42
warnings = []


def col(hex):
    return colors.HexColor(hex)


def rect(x, y, w, h, c, r=0):
    doc.setFillColor(col(c))
    if r:
        doc.roundRect(x, H - y - h, w, h, r, stroke=0, fill=1)
    else:
        doc.rect(x, H - y - h, w, h, stroke=0, fill=1)


def seg(x, y, x2, y2, c=line, w=0.6):
    doc.setStrokeColor(col(c))
    doc.setLineWidth(w)
    doc.line(x, H - y, x2, H - y2)


def dot(x, y, r, c):
    doc.setFillColor(col(c))
    doc.circle(x, H - y, r, stroke=0, fill=1)


def width(t, sz, font):
    return pdfmetrics.stringWidth(str(t), font, sz)


def txt(x, y, t, sz=10.3, font="s", c=ink, align="left", maxw=None):
    t = str(t)
    if y < sz or y > H - 3:
        warnings.append((page, "height", y, t))
    w = width(t, sz, font)
    if maxw and w > maxw + 0.3:
        warnings.append((page, "width", int(w), int(maxw), t[:40]))
    start = x - w if align == "right" else x - w / 2 if align == "center" else x
    if start < -1 or start + w > W + 1:
        warnings.append((page, "edge", round(start, 2), round(start + w, 2), t[:30]))
    if any(ord(ch) not in pdfmetrics.getFont(font).face.charWidths for ch in t):
        warnings.append(
            (
                page,
                "glyph",
                font,
                "".join(
                    sorted(
                        set(
                            ch
                            for ch in t
                            if ord(ch) not in pdfmetrics.getFont(font).face.charWidths
                        )
                    )
                ),
            )
        )
    doc.setFillColor(col(c))
    doc.setFont(font, sz)
    doc.drawString(start, H - y, t)


def wrap(t, maxw, sz, font):
    out = []
    for part in t.split("\n"):
        s = ""
        tokens = re.findall(r"[A-Za-z0-9_+.@%/,\-]+|.", part)
        for z in tokens:
            if s and width(s + z, sz, font) > maxw and z not in "。，、）！？》」”％":
                if s[-1] in "（《“「":
                    out.append(s[:-1].rstrip())
                    s = s[-1] + z
                else:
                    out.append(s.rstrip())
                    s = z.lstrip()
            else:
                s += z
        if s:
            out.append(s.rstrip())
    return out


def para(x, y, t, w=None, sz=10.6, lh=17.2, color=slate, font="s", maxlines=9):
    ls = wrap(t, w or mw, sz, font)
    if len(ls) > maxlines:
        warnings.append((page, "lines", len(ls), maxlines, t[:28]))
    for j, l in enumerate(ls):
        txt(x, y + j * lh, l, sz, font, color)
    return y + len(ls) * lh


def sec(y, t, tag=None):
    rect(ml, y - 12, 3.2, 14, teal)
    txt(ml + 10, y, t, 13.3, "b", ink)
    if tag:
        txt(right, y, tag, 8.7, "s", muted, "right")


def note(y, h, title, t, kind="teal"):
    co, bg = (copper, sand) if kind == "copper" else (teal, pale)
    rect(ml, y, mw, h, bg)
    txt(ml + 15, y + 23, title, 11.4, "b", co)
    para(
        ml + 15,
        y + 43,
        t,
        mw - 30,
        10.1,
        15.5,
        slate,
        maxlines=int((h - 43 - 6) / 15.5) + 1,
    )


def table(y, heads, rows, ws, rh=25, lh=25, sz=9.7, aligns=None, emphasis=None):
    if abs(sum(ws) - mw) > 1:
        raise ValueError(sum(ws))
    if not aligns:
        aligns = ["left"] + ["right"] * (len(ws) - 1)

    def row(t, vals, head, band, highlight=False):
        h = lh if head else rh
        if head:
            rect(ml, t, mw, h, ink)
        elif highlight:
            rect(ml, t, mw, h, pale)
        elif band:
            rect(ml, t, mw, h, light)
        assert len(ws) == len(vals)
        x = ml
        for n, (val, w) in enumerate(zip(vals, ws)):
            a = aligns[n]
            tx = x + (w / 2 if a == "center" else w - 8 if a == "right" else 8)
            f = "b" if head or highlight else "s"
            z = sz - 0.4 if head else sz
            txt(
                tx,
                t + h / 2 + z * 0.34,
                val,
                z,
                f,
                white if head else teal if highlight else ink,
                a,
                w - 13,
            )
            x += w
        if not head:
            seg(ml, t + h, right, t + h, line, 0.4)
        return t + h

    t = row(y, heads, True, False)
    for j, vals in enumerate(rows):
        t = row(t, vals, False, j % 2 == 1, j in (emphasis or []))
    return t


def pct(n):
    return f"{n * 100:.1f}%"


def fmt(n):
    return f"{n:.1f}"


def signed(n):
    return f"{n:+.1f}"


def interval(a):
    return "[" + ", ".join(f"{x:.2f}" for x in a) + "]"


def link(x, y, label, url, sz=9.4):
    txt(x, y, label, sz, "b", teal)
    w = width(label, sz, "b")
    seg(x, y + 2, x + w, y + 2, teal, 0.35)
    doc.linkURL(url, (x, H - y - 3, x + w, H - y + sz), relative=0, thickness=0)


def page_start(n, section, title, lead):
    global page
    assert doc.getPageNumber() == n
    page = n
    doc.bookmarkPage("p" + str(n))
    doc.addOutlineEntry(title or "摘要与主要发现", "p" + str(n))
    rect(0, 0, W, H, white)
    txt(ml, 37, "FINPROF-BENCH   /   7.0", 9.1, "a", teal)
    txt(right, 37, section, 9.1, "b", slate, "right")
    seg(ml, 49, right, 49)
    if title:
        txt(ml, 88, title, 22.3, "h", ink, maxw=mw)
    if lead:
        para(ml, 118, lead, mw, 11, 17.8, slate, maxlines=2)


def end(ref=""):
    if ref:
        para(ml, 766, ref, mw, 8.25, 12.1, muted, maxlines=2)
    seg(ml, 792, right, 792)
    txt(
        ml,
        810,
        "金融研究报告的质量与评审可靠性   /   FinProf-Bench 7.0    ·    公开研究版",
        8.2,
        "s",
        muted,
    )
    txt(right, 810, f"{page:02d}   /   {pages:02d}", 8.8, "a", teal, "right")
    doc.showPage()
