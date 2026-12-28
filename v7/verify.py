"""Offline verification for the standalone research archive or the full working tree."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
V = HERE / "v7" if (HERE / "v7").is_dir() else HERE
BASE = V.parent
REPORT = "output/pdf/FinProf-Bench_7.0_研究报告.pdf"
TITLE = "FinProf-Bench-7.0.pdf"
PACKAGED = BASE.name == "code" and (BASE / "verify.py").is_file()


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def unique(items):
    if len(dict(items)) != len(items):
        raise ValueError("清单有重复路径")
    return dict(items)


def resolve(name):
    parts = name.split("/")
    if any(not p or p in (".", "..") or "\\" in p or ":" in p for p in parts):
        raise ValueError("不安全的路径 " + name)
    if name == REPORT and PACKAGED:
        return BASE.parent / TITLE
    p = BASE
    for part in parts:
        p = p / part
        if p.is_symlink():
            raise ValueError("意外的符号链接 " + name)
    return p


def audit():
    manifest = V / "release.json"
    if manifest.is_symlink():
        raise ValueError("清单不能为链接")
    files = json.loads(manifest.read_bytes(), object_pairs_hook=unique)
    if (
        not {
            REPORT,
            "v7/verify.py",
            "v7/README.md",
            "v7/results/summary.json",
            "v7/protocol.md",
            "v7/EVIDENCE.md",
            "v6/results/summary.json",
        }
        <= files.keys()
    ):
        raise ValueError("研究清单不完整")
    for name, expected in files.items():
        f = resolve(name)
        if f.is_symlink() or not f.is_file() or sha(f) != expected:
            raise ValueError("缺失或指纹不匹配 " + name)
    if PACKAGED:
        for n in ("README.md", "verify.py"):
            if resolve(n).read_bytes() != (V / n).read_bytes():
                raise ValueError("入口不一致 " + n)
        known = set(files) | {"README.md", "verify.py", "v7/release.json"}
        unknown = [
            p.relative_to(BASE).as_posix()
            for p in BASE.rglob("*")
            if p.is_file()
            and "__pycache__" not in p.parts
            and p.suffix.lower() in {".py", ".pyw", ".pyd", ".so", ".dylib"}
            and p.relative_to(BASE).as_posix() not in known
        ]
        if unknown:
            raise ValueError("解压目录存在额外程序，请在空目录复现 " + str(unknown))
    return files


def main():
    if sys.version_info < (3, 9):
        raise RuntimeError("需要 Python 3.9 或更高版本")
    files = audit()
    print("PASS", len(files), "file hashes including the research PDF", flush=True)
    for loc, args in [
        (BASE / "v6", ["analysis6.py"]),
        (V, ["analyse7.py"]),
        (V, ["-m", "unittest", "test7"]),
        (V, ["trace7.py", "q35", "f190", "--full"]),
        (V, ["demo7.py", "YV1"]),
        (V, ["score7.py", "examples/custom.json", "examples/custom.txt"]),
    ]:
        subprocess.run(
            [sys.executable, "-B", "-X", "utf8", *args],
            cwd=loc,
            check=True,
            stdout=subprocess.DEVNULL
            if args[0] in {"trace7.py", "demo7.py", "score7.py"}
            else None,
        )
    print(
        "PASS | offline reconstruction | 586 + 672 + 240 + 41 saved answers | 28 CSV tables | 2 summaries | trace, demo and custom input"
    )


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        sys.exit("FAIL | " + str(exc))
