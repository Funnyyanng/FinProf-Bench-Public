"""Common I/O and fixed archives. All offline entry points use only Python's standard library."""

import ast
import csv
import hashlib
import io
import json
import re
from datetime import datetime, timezone
from fractions import Fraction
from functools import lru_cache
from pathlib import Path

V = Path(__file__).resolve().parent
ROOT = V.parent
DATA = V / "data"
RAW = V / "raw"
OUT = V / "results"
TOPICS = dict(
    zip(
        "CIMFSVUDQA",
        "公司研究 行业研究 宏观研究 固定收益 市场策略 一级市场 基金研究 衍生品 量化策略 并购重组".split(),
    )
)
MODELS = {"q": "Qwen/Qwen3-8B", "g": "THUDM/GLM-4-9B-0414", "k": "kimi-code/k3.1-pro"}
DUO = ("q", "g")
SEED = 8122701


def need(ok, message):
    if not ok:
        raise ValueError(message)


def utc():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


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


def fresh(path, blob):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("xb") as f:
        f.write(blob)


def digest(paths):
    return {p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(paths)}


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


def keyorder(vals, salt):
    return sorted(vals, key=lambda x: sha(str(SEED) + "/" + salt + "/" + str(x)))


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


def historical_files():
    a = ROOT / "v6"
    return [
        a / "results/tasks.csv",
        a / "reports.json",
        a / "results/named.csv",
        a / "results/manuscripts.csv",
        *sorted((a / "raw/write").glob("*/*.json")),
    ]


@lru_cache(None)
def archive():
    rows = table(ROOT / "v6/results/tasks.csv")
    tasks = uniq([(r["id"], {k: v.lstrip("'") for k, v in r.items()}) for r in rows])
    need(len(tasks) == 50, "历史委托数量")
    for i, d in tasks.items():
        need(TOPICS[i[1]] == d["domain"] and d["reference"] in ("A", "B"), i)
        need(
            abs(evaluate(d["expr"]) - scalar(d["expected"])) <= Fraction(1, 200),
            "参考式与留档数值不符 " + i,
        )
    writers = {}
    for path in sorted((ROOT / "v6/raw/write").glob("*/*.json")):
        i = path.stem
        w = path.parent.name
        info = read(path)
        need(
            i in tasks and (i, w) not in writers and info["answer"].strip(), "历史稿件"
        )
        writers[i, w] = info
    need(
        len(writers) == 150
        and all(
            {w for j, w in writers if j == i}
            == {"ds", "km", "ge" if i != "ZI1" else "qw"}
            for i in tasks
        ),
        "历史三稿",
    )
    return tasks, writers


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


def print_case(d):
    return "\n".join(
        [
            d["domain"] + "。" + d["question"],
            *["[S%d] %s" % (j, s) for j, s in enumerate(d["sources"], 1)],
            "专业核对点：" + d["focus"],
        ]
    )


def relative(n):
    need(
        isinstance(n, str)
        and all(
            p and p not in (".", "..") and not set("\\:\x00").intersection(p)
            for p in n.split("/")
        ),
        "非法路径",
    )
    p = ROOT
    for part in n.split("/"):
        p = p / part
        need(not p.is_symlink(), "意外链接 " + n)
    return p
