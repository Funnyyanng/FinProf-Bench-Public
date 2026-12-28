"""Deterministic offline analysis. Missing slots are kept in their planned positions."""

from pathlib import Path
import argparse
from collections import Counter
from core8 import pack, sheet, need, fresh, sha, OUT, MODELS, read
from replay8 import Archive, STAGES
from collect8 import lockfile
from profiles8 import field, ladder
from sources8 import inventory
from separate8 import separation
import missing8
import compare8
from diagnostics8 import items as item_analysis, collision, resolution
from trials8 import paired, transfer
from mining8 import local_claims
from effects8 import effects
from mechanisms8 import mechanisms
from baselines8 import shortcuts
from robust8 import natural, context_checks, routes, statements, posthoc
from robust8 import leave_claim_out

DESIGN = dict(zip(STAGES, [330, 3540, 480, 134, 840, 720, 320]))


def coverage(arc):
    n = len(arc.calls)
    need(Counter(r["stage"] for r in arc.calls) == DESIGN and n == 6364, "计划数")
    for k in STAGES:
        arc.meta[k]["locked"] = read(lockfile(k))["at"]
    meta = {}
    for m, name in MODELS.items():
        rows = [r for r in arc.calls if r["model"] == m]
        z = Counter()
        for v in rows:
            z[v["status"]] += 1
        meta[m] = dict(
            name=name,
            scheduled=len(rows),
            saved=sum(r["saved"] for r in rows),
            finish=dict(z),
            errors=sum(r["failures"] for r in rows),
            prompt=sum(r["prompt_tokens"] or 0 for r in rows) if m != "k" else None,
            completion=sum(r["completion_tokens"] or 0 for r in rows)
            if m != "k"
            else None,
        )
    return dict(
        planned=n,
        saved=sum(r["saved"] for r in arc.calls),
        errors=len(arc.faults),
        missing=sum(not r["saved"] for r in arc.calls),
        models=meta,
        stages=arc.meta,
        human_returns=0,
        mode="frozen_responses",
    )


def build(arc=None):
    if arc is None:
        arc = Archive()
    arc.complete()
    summary = dict(version="8.0", collection=coverage(arc))
    tables = dict(receipts=arc.calls, attempts=arc.faults)

    def add(name, result):
        obj, frames = result
        need(name not in summary and not (set(frames) & set(tables)), "重复输出")
        summary[name] = obj
        tables.update(frames)

    add("sources", inventory())
    add("baseline", shortcuts())
    for label, fn in [
        ("A", field),
        ("B", paired),
        ("ladder", ladder),
        ("C", transfer),
        ("D", local_claims),
        ("E", effects),
        ("F", mechanisms),
    ]:
        add(label, fn(arc))
    for label, fn in [
        ("robustness", natural),
        ("order", context_checks),
        ("selection", routes),
        ("cross", statements),
        ("guard", posthoc),
        ("claim_sensitivity", leave_claim_out),
    ]:
        add(label, fn(tables))
    add("G", separation(arc, tables["transfer_votes"]))
    add("specificity", item_analysis(tables))
    add("referral", collision(tables))
    add("resolution", resolution(tables))
    add("revisions", compare8.summary(tables))
    add("unreturned", missing8.sensitivity(tables))
    missing8.check(summary)
    need(
        summary["G"]["prior"]["direct"] == summary["C"]["results"]["audit"]["adapt"],
        "旧直接比较计数",
    )
    # Every scheduled response belongs to exactly one primary reading table.
    keyset = {(r["stage"], r["model"], r["key"]) for r in arc.calls}
    seen = set()
    for stage, names in zip(
        STAGES,
        [
            ["natural"],
            ["trials", "individual"],
            ["transfer_votes"],
            ["claim_reviews"],
            ["panel_votes"],
            ["mechanism_votes"],
            ["refine_votes"],
        ],
    ):
        for name in names:
            for r in tables[name]:
                key = (stage, r["model"], r["key"])
                need(key in keyset and key not in seen, "回放未对齐 " + str(key))
                seen.add(key)
    need(keyset == seen, "遗漏输入")
    summary["tables"] = {k: len(data) for k, data in tables.items()}
    return summary, tables


def encode(summary, tables):
    frames = {k + ".csv": sheet(data) for k, data in tables.items()}
    frames["summary.json"] = pack(summary)
    frames["index.json"] = pack({k: sha(b) for k, b in frames.items()})
    return frames


def write_new(folder, frames):
    folder = Path(folder)
    need(
        not folder.is_symlink()
        and (not folder.exists() or folder.is_dir() and not list(folder.iterdir())),
        "请使用新的空目录",
    )
    for name, data in frames.items():
        fresh(folder / name, data)


def compare(folder, frames):
    folder = Path(folder)
    need(
        not folder.is_symlink()
        and set(frames) == {p.name for p in folder.iterdir() if p.name != ".DS_Store"},
        "结果目录缺失或含额外文件",
    )
    for name, blob in frames.items():
        f = folder / name
        need(
            not f.is_symlink() and f.is_file() and f.read_bytes() == blob,
            "重算不一致 " + name,
        )


def main():
    ap = argparse.ArgumentParser(description="离线全量回放。默认与封存表逐字节核对")
    ap.add_argument("--new", type=Path, help="只写入空目录")
    args = ap.parse_args()
    summary, tables = build()
    frames = encode(summary, tables)
    if args.new:
        write_new(args.new, frames)
    else:
        compare(OUT, frames)
    print("已复算", len(tables), "张数据表与两份 JSON。")
    print(
        "计划",
        summary["collection"]["planned"],
        "原始回答",
        summary["collection"]["saved"],
    )
    print("B 主要比较", summary["B"]["main"])


if __name__ == "__main__":
    main()
