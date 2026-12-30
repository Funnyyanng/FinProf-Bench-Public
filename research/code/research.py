"""Five-chapter report: reproduce the study views from the frozen research archive."""

import argparse
import csv
import io
import sys
from collections import Counter, defaultdict
from pathlib import Path

import run
from core import DATA, ROOT, need, read, sha, sheet, table

STUDY = ROOT / "study"
M = "01_materials"
D = "02_data"
E = "03_experiments"
E1, E2, CHECKS = E + "/E1", E + "/E2", E + "/checks"
# Stable original paths keep the original receipts and historical commands usable.
# This register assigns exactly one primary home. Other analyses may reuse the file.
SOURCES = {
    M
    + "/tasks": "data tasks.csv sources.csv guides.psv writer_system.json rubric.tsv related.psv",
    M
    + "/cases": "examples PC1.txt PC1-conflict.txt PC1-unknown.txt PD1/R.txt XU2/L.txt XU2/R.txt XU2/vote0.json XU2/vote1.json ratings.psv",
    M
    + "/scoring": "results 基准题本.html 评分示例.html case_PD1.csv case_XU2.csv dimensions.csv profiles.json form_PD1.json form_XU2.json examples.json",
    D
    + "/archive": "data drafts.json provenance.json tasks_cloud.json archive.json plan.json example_sources.json",
    D + "/sample": "results drafts.csv task_coverage.csv screen.csv summary.json",
    D
    + "/plans": "protocols 目标与验收.md blinding_PROTOCOL.md cloud_PROTOCOL.md cloud_LIMIT.md",
    E1
    + "/inputs": "data edit_cards.json amounts.json unit_cards.json unit_pairs.csv unit_replay.csv",
    E1 + "/protocol": "protocols cloud_UNITS.md",
    E1 + "/observations": "results errors.csv error_pairs.csv",
    E2
    + "/inputs": "data full_prompt.json max.json attempt_order.json boundary.csv paired_reference.csv pairs_reference.csv slot_reference.csv prior_targets.json",
    E2
    + "/protocol": "protocols astra_CAPACITY.md astra_PROTOCOL.md astra_RECOVERY.md astra_STREAM.md",
    E2
    + "/observations": "results attempts.csv positions.csv judgments.csv intersection.csv quotes.csv shared.csv anchors.csv differences.csv leaveout.csv topics.csv 复核清单.csv 评审对照.html",
    CHECKS
    + "/protocol": "protocols cloud_EXTRACT.md v6_amend.md v81_PROTOCOL.md v8_contrast.md",
    CHECKS
    + "/history": "data audit3.csv roles31.json swap31.csv locator4.csv locator5.csv contrast6.csv exceptions6.csv whole7.csv contrast8.csv levels8.csv routing.csv shortcuts8.csv",
    CHECKS
    + "/robustness": "data holdout_blind_sampling.csv holdout_cases.json holdout_catalog.csv holdout_conditions.csv holdout_field_checks.csv holdout_long.json holdout_prose.csv style_reference.csv",
    CHECKS + "/reversal": "data assisted.csv prompts.json reverse_truth.json",
    CHECKS
    + "/observations": "results bias.csv control.csv groups.csv states.csv style.csv",
}
CHOICES = ("left", "right", "tie", "review")
LABELS = ("左稿胜", "右稿胜", "平局", "转审")


def registry():
    files = {}
    for location, group in SOURCES.items():
        folder, *names = group.split()
        for name in names:
            key = folder + "/" + name
            need(key not in files, "归属重复 " + key)
            files[key] = location + "/" + name
    present = {
        p.relative_to(ROOT).as_posix()
        for folder in ("data", "results", "examples", "protocols")
        for p in (ROOT / folder).rglob("*")
        if p.is_file() and not p.name.startswith(".")
    }
    need(present == set(files), "需核实文件归属 " + str(present ^ set(files)))
    need(len(set(files.values())) == len(files), "重组后的同名文件")
    return files


def rows(files, name):
    return list(csv.DictReader(io.StringIO(files[name + ".csv"].decode("utf-8-sig"))))


def by_id(records, key="id"):
    index = {r[key]: r for r in records}
    need(len(index) == len(records), "重复主键 " + key)
    return index


def materials(files):
    tasks = by_id(table(DATA / "tasks.csv"))
    guides = by_id(table(DATA / "guides.psv", "|"))
    sources = by_id([r for r in table(DATA / "sources.csv") if r["task_A"]], "task_A")
    need(set(tasks) == set(guides) and set(sources) <= set(tasks), "题面与指引")
    selected = by_id([r for r in rows(files, "screen") if r["included"] == "True"])
    drafts = defaultdict(list)
    for r in rows(files, "drafts"):
        drafts[r["id"]].append(r)
    need(set(drafts) == set(tasks) and set(selected) <= set(tasks), "原稿归属")
    catalog, cases = [], []
    for i, t in tasks.items():
        src, guide, pair = sources.get(i, {}), guides[i], selected.get(i, {})
        catalog.append(
            {
                "id": i,
                "题材": t["domain"],
                "委托": t["title"],
                "材料": "机构改编" if src else "构造情境",
                "来源编号": src.get("id", ""),
                "机构": src.get("issuer", ""),
                "原页": src.get("page", ""),
                "指定指标": t["metric"],
                "单位": t["unit"],
                "复算式": t["expr"],
                "方法": guide["method"],
                "竞争解释": guide["rival"],
                "改判条件": guide["boundary"],
            }
        )
        group = drafts[i]
        need(len(group) == len({r["writer"] for r in group}) == 3, "三稿对应 " + i)
        cases.append(
            {
                "id": i,
                "题材": t["domain"],
                "原稿数": len(group),
                "方向正确": sum(r["option"] == "right" for r in group),
                "两项通过": sum(r["fields"] == "True" for r in group),
                "双序入组": int(bool(pair)),
                "左稿": pair.get("left", ""),
                "右稿": pair.get("right", ""),
            }
        )
    return catalog, cases


def error_study(records, cards):
    """Recount the two arms from individual responses, before and after referral."""
    pairs = defaultdict(dict)
    for r in records:
        key = (r["stage"], r["code"], r["id"])
        need(r["kind"] not in pairs[key], "正误臂重复")
        pairs[key][r["kind"]] = r
    totals = defaultdict(Counter)
    by_kind = defaultdict(Counter)
    for (stage, code, i), arms in pairs.items():
        need(set(arms) == {"control", "variant"}, "正误对照缺臂")
        a, b = arms["control"], arms["variant"]
        kind = cards[int(i)]["type"] if stage == "error" else "单位换算"
        if stage == "error":
            need(cards[int(i)]["case"] == a["ref"] == b["ref"], "错稿与底题不符")
        for target in (totals[stage, code], by_kind[stage, code, kind]):
            target["pairs"] += 1
            for mode in ("raw", "guarded"):
                target[mode + "_kept"] += a[mode] == "正确"
                target[mode + "_escape"] += b[mode] == "正确"
                target[mode + "_review"] += b[mode] not in ("错误", "正确")
    need(
        {k: v["pairs"] for k, v in totals.items()}
        == {
            (s, c): n for c in ("ds", "km") for s, n in (("error", 100), ("units", 40))
        },
        "正误对数或批次变化",
    )
    return [
        dict(stage=s, flow=c, kind=k, **data)
        for (s, c, k), data in sorted(by_kind.items())
    ], [dict(stage=s, flow=c, **data) for (s, c), data in sorted(totals.items())]


def paired_study(positions, included):
    """Reconstruct identity from displayed sides, without using merged winners."""
    judge = defaultdict(dict)
    for r in positions:
        if r["method"] != "astra":
            continue
        order = int(r["order"])
        need(order in (0, 1) and order not in judge[r["id"]], "双序编号重复或越界")
        need(r["both_valid"] == "True", "补齐批次仍含失效票")
        judge[r["id"]][order] = r
    need(set(judge) == set(included), "原稿与回执的题号不同")
    restore = {"left": "right", "right": "left", "tie": "tie"}
    results = []
    for key, answers in sorted(judge.items()):
        need(set(answers) == {0, 1}, "未取得完整双序")
        record = {"id": key}
        for col, axis in (("d_accepted", "depth"), ("q_accepted", "quality")):
            x, y = answers[0][col], answers[1][col]
            need(x in restore and y in restore, "选择值无效")
            record[axis] = x if x == restore[y] else "review"
        d, q = record["depth"], record["quality"]
        if "review" in (d, q):
            group = "至少一项转审"
        elif "tie" in (d, q):
            group = "平局且无转审"
        else:
            group = "胜者相同" if d == q else "胜者不同"
        results.append(dict(record, group=group))
    return results


def matrix(results):
    counts = Counter((r["depth"], r["quality"]) for r in results)
    table_rows = []
    for d, label in zip(CHOICES, LABELS):
        cells = [counts[d, q] for q in CHOICES]
        table_rows.append([label] + cells + [sum(cells)])
    table_rows.append(["合计"] + [sum(c) for c in zip(*(r[1:] for r in table_rows))])
    return table_rows


def views(files):
    catalog, cases = materials(files)
    detail, totals = error_study(rows(files, "errors"), read(DATA / "edit_cards.json"))
    pairs = paired_study(
        rows(files, "positions"), [r["id"] for r in cases if r["双序入组"]]
    )
    original = by_id(rows(files, "intersection"))
    need(set(original) == {p["id"] for p in pairs}, "两维样本范围")
    for r in pairs:
        need(
            all(original[r["id"]][k] == r[k] for k in ("depth", "quality")),
            "换序还原偏差",
        )
    headers = ["深度与专业质量", *LABELS, "合计"]
    evidence = [
        {"source": name, "study_path": target, "sha256": sha(ROOT / name)}
        for name, target in sorted(registry().items(), key=lambda pair: pair[1])
    ]
    return {
        "inventory.csv": sheet(evidence),
        M + "/tasks.csv": sheet(catalog),
        D + "/sample.csv": sheet(cases),
        E1 + "/by_type.csv": sheet(detail),
        E1 + "/summary.csv": sheet(totals),
        E2 + "/pairs.csv": sheet(pairs),
        E2 + "/matrix.csv": sheet([dict(zip(headers, row)) for row in matrix(pairs)]),
    }


def verify(files):
    generated = views(files)
    for name, content in generated.items():
        need((STUDY / name).read_bytes() == content, "研究视图不一致 " + name)
    return len(generated)


def export(destination, files):
    """Produce a new, grouped research snapshot without moving any original."""
    need(not destination.exists() and not destination.is_symlink(), "需要全新目录")
    derived = views(files)
    paths = registry()
    for name, output in files.items():
        need(output == (ROOT / "results" / name).read_bytes(), "原始结果不一致 " + name)
    destination.mkdir(parents=True, exist_ok=False)
    for name, target in paths.items():
        p = destination / target
        p.parent.mkdir(exist_ok=True, parents=True)
        p.write_bytes((ROOT / name).read_bytes())
    for name, blob in derived.items():
        p = destination / name
        p.parent.mkdir(exist_ok=True, parents=True)
        with p.open("xb") as fd:
            fd.write(blob)
    print(
        f"已按材料、数据、实验导出 {len(paths)} 个文件与 {len(derived)} 张索引及复算表。"
    )


def main():
    parser = argparse.ArgumentParser(
        description="重建研究报告按研究问题编排的证据与实验"
    )
    parser.add_argument("mode", choices=["E1", "E2", "check", "export"])
    parser.add_argument("directory", nargs="?", type=Path)
    args = parser.parse_args()
    if (args.mode == "export") != bool(args.directory):
        parser.error("仅 export 需要提供新目录")
    sys.addaudithook(run.offline)
    _, files = run.build()
    if args.mode == "export":
        export(args.directory, files)
        return
    n = verify(files)
    if args.mode == "check":
        print(f"{n} 张复算表和 {len(registry())} 项归档索引核对通过")
    elif args.mode == "E1":
        for r in table(STUDY / E1 / "summary.csv"):
            print(
                f"{r['stage']} {r['flow']} | 正误各 {r['pairs']} 篇 | "
                f"误放 {r['raw_escape']} → {r['guarded_escape']} | "
                f"正稿保留 {r['raw_kept']} → {r['guarded_kept']} | "
                f"错稿转审 {r['raw_review']} → {r['guarded_review']}"
            )
    else:
        paired = table(STUDY / E2 / "pairs.csv")
        print("行是深度，列是专业质量。按原稿身份计数。")
        print((STUDY / E2 / "matrix.csv").read_text(encoding="utf-8-sig").strip())
        totals = Counter(r["group"] for r in paired)
        print(dict(totals))
        print(
            "胜者不同的题号",
            ", ".join(r["id"] for r in paired if r["group"] == "胜者不同"),
        )


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as error:
        sys.exit(str(error))
