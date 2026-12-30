"""Read-only verification of a freshly extracted research distribution."""

from pathlib import Path
import re, sys, unittest
from core import ROOT, DATA, read, sha, need, unpack, table
import run, consistency, research, test_bench, test_interface, test_worked, test_research, test_distribution

REPORT = "FinProf-Bench.pdf"


def inventory():
    manifest = ROOT / "SHA256SUMS"
    known = set()
    for line in manifest.read_text(encoding="utf-8").splitlines():
        digest, name = line.split("  ", 1)
        path = Path(name)
        need(
            re.fullmatch("[0-9a-f]{64}", digest)
            and not path.is_absolute()
            and ".." not in path.parts
            and str(path.as_posix()) == name
            and name not in known,
            "清单路径",
        )
        known.add(name)
        f = ROOT / path
        need(
            not f.is_symlink()
            and ROOT in f.resolve().parents
            and f.is_file()
            and sha(f) == digest,
            "文件缺失或已修改 " + name,
        )
    need(
        {
            "run.py",
            "book.py",
            "worked.py",
            "examples/ratings.psv",
            "examples/PD1/R.txt",
            "data/related.psv",
            "results/评分示例.html",
            "suite.py",
            "bench.py",
            "data/guides.psv",
            "test_interface.py",
            "test_distribution.py",
            "receipts.py",
            "data/attempt_order.json",
            "results/基准题本.html",
            "research.py",
            "test_research.py",
            "study/inventory.csv",
            "study/README.md",
            "verify.py",
            "README.md",
            "paper/研究报告.md",
            "data/max.json",
            "results/summary.json",
            "report.sha256",
        }
        <= known,
        "分发清单缺项",
    )
    expected, label = (
        (ROOT / "report.sha256").read_text(encoding="utf-8").strip().split("  ", 1)
    )
    need(
        label == REPORT
        and (ROOT.parent / REPORT).is_file()
        and sha(ROOT.parent / REPORT) == expected,
        "请按压缩包原结构保留同版 PDF 和 code 目录",
    )
    return len(known)


def provenance():
    registry = read(DATA / "provenance.json")["sha256"]
    sources = {
        p.relative_to(ROOT).as_posix(): sha(p)
        for d in ("data", "protocols", "examples")
        for p in (ROOT / d).rglob("*")
        if p.is_file() and p.name != "provenance.json" and not p.name.startswith(".")
    }
    need(registry == sources, "公开研究输入与指纹登记不一致")
    marks = {
        (x["id"], {"L": "left", "R": "right"}[x["side"]]): unpack(x["support"])
        for x in table(DATA / "boundary.csv")
        if int(x["present"])
    }
    need(
        marks
        == {
            (i, side): nums
            for i, side, k, nums in read(DATA / "prior_targets.json")
            if k == "boundary"
        },
        "旧标记与定位基准不一致",
    )


def verify():
    sys.addaudithook(run.offline)
    print("1/4 读取文件指纹，核对归档与同版报告", flush=True)
    count = inventory()
    provenance()
    print(
        f"2/4 已核对 {count} 份文件和报告。按原稿、可见评语与尝试顺序重建结果",
        flush=True,
    )
    summary, outputs = run.build()
    observed = {
        x.name
        for x in (ROOT / "results").iterdir()
        if x.is_file() and not x.name.startswith(".")
    }
    need(set(outputs) == observed, "派生结果文件集合有变")
    for k, v in outputs.items():
        need((ROOT / "results" / k).read_bytes() == v, "派生结果发生差异 " + k)
    nr = research.verify(outputs)
    n = consistency.check(summary, outputs)
    print(
        f"3/4 {len(outputs)} 份结果和 {nr} 份研究视图逐字节一致，核对报告的 {n} 个图表与核心结论",
        flush=True,
    )
    print("4/4 回归测试", flush=True)
    result = unittest.TextTestRunner(stream=sys.stdout, verbosity=1).run(
        unittest.TestSuite(
            unittest.defaultTestLoader.loadTestsFromModule(m)
            for m in (
                test_bench,
                test_interface,
                test_worked,
                test_research,
                test_distribution,
            )
        )
    )
    need(
        result.wasSuccessful() and result.testsRun > 0 and not result.skipped,
        "单元测试失败或有跳过项",
    )
    run.overview(summary)
    print("校验通过")


if __name__ == "__main__":
    try:
        verify()
    except (ValueError, OSError) as err:
        sys.exit("校验失败  " + str(err))
