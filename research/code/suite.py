"""Evaluate one writing system with one submission per task. No rater or network access."""

from pathlib import Path
from collections import Counter
from fractions import Fraction
from core import gate, pack, need, sha, TOPICS, size, sheet
from dataset import population, writer, data
from audit import inspect


def stimuli():
    system = data("writer_system.json")["system"]
    return {
        i + ".json": pack(dict(system=system, user=writer(task)))
        for i, task in population()[0].items()
    }


def read_set(folder):
    path = Path(folder)
    need(path.is_dir(), "请输入稿件目录")
    records = {}
    for f in sorted(path.iterdir()):
        if f.name.startswith("."):
            continue
        need(
            f.is_file()
            and not f.is_symlink()
            and f.suffix == ".txt"
            and f.stem in population()[0],
            "文件名应为委托编号.txt",
        )
        need(f.stat().st_size <= 400000, "输入超过400KB")
        records[f.stem] = f.read_bytes().decode("utf-8-sig")
    return records


def measure(records):
    tasks = population()[0]
    need(set(records) <= set(tasks), "含未知委托")
    rows = []
    for i, x in tasks.items():
        text = records.get(i, "")
        need(
            type(text) is str
            and len(text) <= 100000
            and len(text.encode("utf-8")) <= 400000,
            "文本过大",
        )
        present = bool(text.strip())
        fields = gate(x, text)
        audit = inspect(i, text) if present else {}
        status = audit.get("status", "absent")
        ok = fields["fields"] and status == "verified"
        rows.append(
            dict(
                id=i,
                topic=x["domain"],
                present=present,
                n=size(text),
                status=status,
                pass_scoped=ok,
                sha=sha(text) if present else None,
                **fields,
            )
        )

    def totals(rs):
        n = len(rs)
        present = sum(x["present"] for x in rs)
        passed = sum(x["pass_scoped"] for x in rs)
        counts = Counter(r["status"] for r in rs)
        return dict(
            planned=n,
            received=present,
            absent=n - present,
            contradiction=counts["contradiction"],
            unverified=counts["unverified"],
            verified=counts["verified"],
            header=sum(x["fields"] for x in rs),
            passed=passed,
            coverage=present / n,
            full=passed / n,
            conditional=passed / present if present else None,
        )

    topics = {
        name: totals([x for x in rows if x["topic"] == name])
        for name in TOPICS.values()
    }
    macro = sum(Fraction(x["passed"], x["planned"]) for x in topics.values()) / len(
        topics
    )
    return dict(
        overview=totals(rows),
        macro=float(macro),
        topics=topics,
        rows=rows,
        scope="只核对指定字段与显式冲突。整篇专业质量和深度需另评。",
    )


def audit_example():
    """Use an archived pair to give the arithmetic a falsifiable interpretation."""
    task = population()[0]["XU2"]
    need(
        all(s in task["s1"] for s in ("52", "43"))
        and all(s in task["s2"] for s in ("4536", "2572"))
        and "只数" in task["s3"],
        "XU2 材料不符",
    )
    b = Fraction(2572, 4536)
    samples = [
        ("新发", 43, 52),
        ("存量", 2572, 4536),
        ("重分类14只", 29, 52),
        ("重分类13只", 30, 52),
        ("去重14只", 29, 38),
        ("静态四季", 2572 + 43 * 4, 4536 + 52 * 4),
    ]
    output = []
    for label, num, den in samples:
        x = Fraction(num, den)
        output.append(
            dict(
                label=label,
                num=num,
                den=den,
                pct=f"{float(x):.2%}",
                versus_stock="高" if x > b else "相等" if x == b else "低",
            )
        )
    need(Fraction(29, 52) < b < Fraction(30, 52) < Fraction(29, 38), "反例顺序")
    return output


def replay():
    # Coverage by domain only, never aggregate the three returned drafts into a single author.
    tasks, docs, *_ = population()
    matrix = {}
    for j in range(3):
        values = {i: x[sorted(x)[j]]["answer"] for i, x in docs.items()}
        matrix[j] = measure(values)
    out = []
    for name in TOPICS.values():
        per = [v["topics"][name] for v in matrix.values()]
        counts = {
            k: sum(x[k] for x in per)
            for k in (
                "received",
                "absent",
                "contradiction",
                "unverified",
                "verified",
                "header",
                "passed",
            )
        }
        out.append(
            dict(
                topic=name,
                commissions=sum(x["domain"] == name for x in tasks.values()),
                **counts,
            )
        )
    return out


def artifacts():
    return {
        "case_XU2.csv": sheet(audit_example()),
        "task_coverage.csv": sheet(replay()),
    }
