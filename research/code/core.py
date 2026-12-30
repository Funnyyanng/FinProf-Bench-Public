"""Strict input, rational arithmetic, clause indices and frozen selection policy."""

import ast, csv, hashlib, io, json, re
from fractions import Fraction
from pathlib import Path
from collections import defaultdict
from math import floor, ceil
from random import Random

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
TOPICS = dict(
    zip(
        "CIMFSVUDQA",
        "公司研究 行业研究 宏观研究 固定收益 市场策略 一级市场 基金研究 衍生品 量化策略 并购重组".split(),
    )
)


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(blob):
    if isinstance(blob, Path):
        blob = blob.read_bytes()
    if isinstance(blob, str):
        blob = blob.encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


def pack(x):
    return (
        json.dumps(x, ensure_ascii=False, allow_nan=False, indent=2, sort_keys=True)
        + "\n"
    ).encode("utf-8")


def uniq(pairs):
    d = dict(pairs)
    need(len(d) == len(pairs), "重复的键")
    return d


def unpack(s):
    def invalid(x):
        raise ValueError("不接受非有限数")

    return json.loads(s, object_pairs_hook=uniq, parse_constant=invalid)


def read(p):
    return unpack(Path(p).read_bytes())


def table(path, sep=","):
    with Path(path).open(encoding="utf-8-sig", newline="") as fh:
        r = csv.DictReader(fh, delimiter=sep)
        need(r.fieldnames and len(r.fieldnames) == len(set(r.fieldnames)), "表头异常")
        rows = list(r)
        need(
            all(None not in x and None not in x.values() for x in rows),
            f"行宽异常 {path}",
        )
        return rows


def safe(x):
    if isinstance(x, (list, dict, tuple)):
        x = json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    if type(x) is str and re.match(
        r"^(?:[\s\x00-\x20\ufeff]*[=+@\-\uFF1D\uFF0B\uFF0D\uFF20]|[\t\r\n])", x
    ):
        return "'" + x
    return x


def sheet(rows, columns=None):
    data = list(rows)
    cols = columns or list(dict.fromkeys(k for d in data for k in d))
    need(cols, "没有列名")
    b = io.StringIO(newline="")
    w = csv.DictWriter(b, cols, lineterminator="\n")
    w.writeheader()
    for row in data:
        w.writerow({key: safe(val) for key, val in row.items()})
    return b.getvalue().encode("utf-8-sig")


def evaluate(s):
    """Bounded arithmetic on decimal literals. No calls, powers, variables or binary floats."""
    need(
        type(s) is str and re.fullmatch(r"[\d.+\-/()* ]{1,180}", s, re.ASCII),
        "只接受有限长度的常数四则式",
    )
    s = s.strip()
    try:
        root = ast.parse(s, mode="eval").body
    except (SyntaxError, ValueError):
        raise ValueError("参考式语法")

    def visit(n):
        if isinstance(n, ast.Constant):
            lit = ast.get_source_segment(s, n)
            need(re.fullmatch(r"\d{1,24}(\.\d{1,20})?", lit), "数值格式")
            return Fraction(lit)
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.USub, ast.UAdd)):
            return visit(n.operand) * (-1 if isinstance(n.op, ast.USub) else 1)
        if isinstance(n, ast.BinOp):
            a, b = visit(n.left), visit(n.right)
            if isinstance(n.op, ast.Mult):
                return a * b
            if isinstance(n.op, ast.Add):
                return a + b
            if isinstance(n.op, ast.Sub):
                return a - b
            if isinstance(n.op, ast.Div):
                need(b, "分母为零")
                return a / b
        raise ValueError("不支持的算式")

    return visit(root)


def scalar(s):
    need(
        type(s) is str and re.fullmatch(r"[+-]?[0-9]{1,24}(?:\.[0-9]{1,20})?", s),
        "数值格式",
    )
    return Fraction(s)


def assignment(d):
    a, b = (d["yes"], d["no"]) if d["reference"] == "A" else (d["no"], d["yes"])
    return {
        "domain": d["domain"],
        "question": d["brief"]
        + " 核算"
        + d["metric"]
        + "（"
        + (d["unit"] or "题面单位")
        + "），并回答 A. "
        + a
        + " B. "
        + b
        + "。解释计算、替代解释及失效条件。",
        "sources": [d[x] for x in ("s1", "s2", "s3")],
        "focus": d["special"],
    }


def gate(d, text):
    lines = [x.strip() for x in text.splitlines() if x.strip()]
    v, h = (lines + ["", ""])[:2]
    a = re.fullmatch(
        re.escape(d["metric"])
        + r"=([+-]?[0-9]{1,24}(?:\.[0-9]{1,20})?)"
        + re.escape(d["unit"]),
        v,
    )
    n = (
        "missing"
        if not a
        else (
            "right"
            if abs(scalar(a[1]) - evaluate(d["expr"])) <= Fraction(1, 200)
            else "wrong"
        )
    )
    z = (
        "missing"
        if not re.fullmatch("判断=[AB]", h)
        else ("right" if h[-1] == d["reference"] else "wrong")
    )
    return dict(number=n, option=z, fields=(n == "right" and z == "right"))


def segments(text):
    """One-indexed clause references. Intervals are Python Unicode offsets [start,end)."""
    need(
        type(text) is str and text.strip() and len(text) <= 100000,
        "稿件为空或超过十万字符",
    )
    out = {}
    for m in re.finditer(r"[^\n\r。；！？;!?]+[。；！？;!?]*|[。；！？;!?]+", text):
        t = m[0].strip()
        if not t:
            continue
        off = m.start() + len(m[0]) - len(m[0].lstrip())
        out[len(out) + 1] = dict(start=off, end=off + len(t), text=t)
    need(out, "缺少可读正文")
    return out


def size(s):
    return len("".join(s.split()))


def select(rows, cap):
    kept = defaultdict(list)
    for r in rows:
        if r["fields"] and r["finished"] and 100 * r["ratio"] <= cap:
            kept[r["id"]].append(r)
    key = lambda r: (r["ratio"], sha("matched-v1/" + r["left_sha"] + r["right_sha"]))
    return [min(kept[i], key=key) for i in sorted(kept)]


def interval(rows, stat, draws=3000):
    # Entire shared clusters are drawn together. Quantiles use outer order statistics.
    groups = defaultdict(list)
    for r in rows:
        need(r.get("cluster"), "缺少独立分组字段")
        groups[r["cluster"]].append(r)
    ordered = [groups[k] for k in sorted(groups)]
    result = dict(
        groups=len(ordered),
        n=len(rows),
        estimate=stat(rows),
        draws=draws,
        valid=0,
        lo=None,
        hi=None,
    )
    if len(ordered) < 2 or result["estimate"] is None:
        return result
    rng = Random(815001)
    vals = []
    for _ in range(draws):
        w = stat([item for _ in ordered for item in rng.choice(ordered)])
        if w is not None:
            vals.append(w)
    result["valid"] = len(vals)
    if len(vals) >= draws * 0.95:
        vals.sort()
        result.update(
            lo=vals[floor((len(vals) - 1) * 0.025)],
            hi=vals[ceil((len(vals) - 1) * 0.975)],
        )
    return result
