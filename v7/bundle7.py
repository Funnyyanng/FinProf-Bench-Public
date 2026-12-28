"""Package a minimal, self-contained research snapshot. Use only the public release manifest."""

import argparse
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from verify import sha, V, REPORT, TITLE, audit, resolve

EXPORT = "FinProf-Bench-7.0.zip"
BLIND = "FinProf-Bench-7.0-blind.zip"
OTHER = ("README.md", "verify.py")


def make(target):
    subprocess.run(
        [sys.executable, "-B", "-X", "utf8", str(V / "verify.py")], check=True
    )
    files = audit()
    if set(files).intersection(OTHER) or "v7/release.json" in files:
        raise ValueError("清单中出现重复的归档入口")
    target.mkdir(exist_ok=True, parents=True)
    final = target / EXPORT
    human = target / BLIND
    report = target / TITLE
    sums = target / "SHA256SUMS.txt"
    if any(f.exists() or f.is_symlink() for f in (final, human, report, sums)):
        raise FileExistsError("请使用新输出目录")
    content = {
        TITLE if p == REPORT else "code/" + p: resolve(p)
        for p in [*files, "v7/release.json"]
    }
    content.update({"code/" + n: V / n for n in OTHER})
    with ZipFile(final, "x") as z:
        for name, p in sorted(content.items()):
            t = ZipInfo(name, (2026, 12, 27, 0, 0, 0))
            t.create_system = 3
            t.external_attr = 0o100644 << 16
            z.writestr(t, p.read_bytes(), compress_type=ZIP_DEFLATED, compresslevel=9)
    with ZipFile(final) as z:
        if (
            z.testzip()
            or sorted(z.namelist()) != sorted(content)
            or any(z.read(k) != p.read_bytes() for k, p in content.items())
        ):
            raise ValueError("ZIP 复查失败")
    subprocess.run(
        [
            sys.executable,
            "-B",
            "-X",
            "utf8",
            str(V / "human7.py"),
            "--make",
            str(human),
        ],
        check=True,
    )
    with ZipFile(human) as z:
        if z.testzip() or len(z.namelist()) != 74:
            raise ValueError("盲评包不完整")
    with report.open("xb") as f:
        f.write(resolve(REPORT).read_bytes())
    with sums.open("xb") as f:
        for p in (report, final, human):
            f.write((sha(p) + "  " + p.name + "\n").encode("ascii"))
    print(len(content), "files", final)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="校验后使用公开清单生成研究包、报告、空白盲评包和校验值")
    ap.add_argument("--make", type=Path, required=True, metavar="OUTPUT_DIR")
    make(ap.parse_args().make)
