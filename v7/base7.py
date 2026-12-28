"""Shared, deterministic IO. Importing a module never makes a network request."""

import ast
import csv
import hashlib
import io
import json
import operator
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
V6 = ROOT / "v6"
MODELS = {
    "ds": "deepseek-ai/DeepSeek-V4-Flash",
    "q35": "Qwen/Qwen3.5-35B-A3B",
    "km": "kimi-code/k3.1-pro",
}
SYSTEM = (ROOT / "v5/system.md").read_text(encoding="utf8").strip()
DOMAIN = dict(
    zip(
        "CIMFSVUDQA",
        "公司研究 行业研究 宏观研究 固定收益 市场策略 一级市场 基金研究 衍生品 量化策略 并购重组".split(),
    )
)
DIMS = "范围 证据 方法 机制 风险 洞察 边界 表达 领域".split()
WEIGHTS = (8, 16, 12, 12, 8, 8, 12, 4, 20)


def require(yes, why):
    if not yes:
        raise ValueError(why)


def digest(s):
    return hashlib.sha256(s.encode("utf8") if isinstance(s, str) else s).hexdigest()


def pack(x):
    return (
        json.dumps(x, ensure_ascii=False, sort_keys=True, allow_nan=False, indent=2)
        + "\n"
    ).encode()


def distinct(pairs):
    d = dict(pairs)
    require(len(d) == len(pairs), "duplicate key")
    return d


def unpack(s):
    def fail(_):
        raise ValueError("non-finite JSON")

    return json.loads(s, object_pairs_hook=distinct, parse_constant=fail)


def load(f):
    return unpack(Path(f).read_bytes())


def table(path, sep=","):
    with Path(path).open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file, delimiter=sep)
        require(
            reader.fieldnames and len(set(reader.fieldnames)) == len(reader.fieldnames),
            "duplicate columns",
        )
        rows = list(reader)
        require(
            all(None not in row and None not in row.values() for row in rows), str(path)
        )
        return rows


def indexed(path):
    return distinct([(d["id"], d) for d in table(path, "|")])


def sheet(rows):
    stream = io.StringIO(newline="")
    cols = list(dict.fromkeys(k for r in rows for k in r))
    out = csv.DictWriter(stream, cols, lineterminator="\n")
    out.writeheader()
    for r in rows:
        out.writerow(
            {
                k: (
                    "'" + v
                    if isinstance(v, str)
                    and v.lstrip().startswith(("+", "-", "=", "@"))
                    else v
                )
                for k, v in r.items()
            }
        )
    return ("\ufeff" + stream.getvalue()).encode()


def value(expr, x):
    """Exact base-10 arithmetic for a short design formula, with one variable x."""
    ops = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
    }
    require(type(expr) is str and 0 < len(expr) <= 128, "expression length")
    node = ast.parse(expr, mode="eval")

    def visit(n):
        if type(n) is ast.Name and n.id == "x":
            return Fraction(x)
        if type(n) is ast.Constant and type(n.value) in (int, float):
            s = ast.get_source_segment(expr, n)
            require(
                s.replace(".", "", 1).isascii() and s.replace(".", "", 1).isdigit(),
                "constant",
            )
            return Fraction(s)
        if type(n) is ast.UnaryOp and type(n.op) == ast.USub:
            return -visit(n.operand)
        require(type(n) is ast.BinOp and type(n.op) in ops, "unsupported formula")
        return ops[type(n.op)](visit(n.left), visit(n.right))

    return visit(node.body)


COMPARE = {">": operator.gt, ">=": operator.ge, "<": operator.lt, "<=": operator.le}
WORDS = {">": "高于", ">=": "至少", "<": "低于", "<=": "至多"}


def meets(d, x):
    return COMPARE[d["relation"]](value(d["expr"], x), Fraction(d["target"]))


def limit_word(d):
    """Every study formula is monotone over its specified local domain."""
    b = Fraction(d["edge"])
    require(value(d["expr"], b) == Fraction(d["target"]), d["id"] + ": wrong boundary")
    h = min(b / 2, Fraction(1, 100))
    lo, eq, hi = [meets(d, v) for v in (b - h, b, b + h)]
    require(lo != hi, d["id"] + ": not a crossing")
    return (">" if hi else "<") + ("=" if eq else "")


def mark(scores, weights=WEIGHTS):
    require(
        len(scores) == len(weights) == 9
        and all(type(x) is int and x in range(5) for x in scores),
        "marks",
    )
    require(
        all(type(w) is int and w >= 0 for w in weights) and sum(weights) > 0, "weights"
    )
    return round(sum(s * w for s, w in zip(scores, weights)) * 25 / sum(weights), 6)
