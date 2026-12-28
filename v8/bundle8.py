"""Create only a fresh directory. The submitted archive and the two blind kits stay separate."""

from pathlib import Path
from io import BytesIO
import argparse
import zipfile
import re
import analyse8
import release8 as d
from core8 import ROOT, V, OUT, pack, read, need, sha, fresh


def zip_bytes(entries):
    buf = BytesIO()
    with zipfile.ZipFile(buf, mode="w") as target:
        for k, b in sorted(entries.items()):
            z = zipfile.ZipInfo(d.safe_name(k), (2026, 12, 28, 0, 0, 0))
            z.compress_type = zipfile.ZIP_DEFLATED
            z.create_system = 3
            z.external_attr = 0o100644 << 16
            target.writestr(z, b, compresslevel=9)
    with zipfile.ZipFile(buf) as archive:
        need(
            archive.testzip() is None and sorted(entries) == archive.namelist(),
            "ZIP 不完整",
        )
        for k, b in entries.items():
            need(b == archive.read(k), "压缩前后内容变化 " + k)
    return buf.getvalue()


def scan(entries):
    pat = re.compile(
        rb"(?i)(?:\bsk\-[A-Za-z0-9_\-]{18,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|/Users[/][A-Za-z0-9._-]+/|/var[/]folders/|gh[pousr]_[a-zA-Z0-9]{20,}|github_pat_[0-9A-Za-z_]{25,}|bearer +[A-Za-z0-9.=]{20,})"
    )
    for name, b in entries.items():
        need(
            not pat.search(b) and str(ROOT).encode() not in b,
            "存在本机标识或疑似凭据，请查 " + name,
        )


def snapshot():
    archive = analyse8.Archive()
    s, t = analyse8.build(archive)
    analyse8.compare(OUT, analyse8.encode(s, t))
    return archive, s, t


def seal():
    a, s, t = snapshot()
    for key in ("closed", "paired"):
        target = V / "examples" / (key + "-answers.json")
        data = d.example_answers(key, a)
        if not target.exists():
            fresh(target, data)
    d.check_bindings(a)
    pdf = d.PDF.read_bytes()
    obj = d.manifest(s, t, pdf)
    fresh(d.SEAL, pack(obj))
    print("已封存", len(obj["files"]), "项")


def create(dest):
    need(not dest.exists() and not dest.is_symlink(), "请指定尚不存在的交付目录")
    a, s, t = snapshot()
    d.check_bindings(a)
    d.verify_manifest(s, t)
    seal = read(d.SEAL)
    pdf = d.PDF.read_bytes() if d.PDF.is_file() else d.file_bytes(ROOT.parent, d.PAPER)
    directory = d.exports(s, t)
    submitted = {d.PAPER: pdf, **{"code/" + k: v for k, v in directory.items()}}
    submitted.update({"code/" + k: d.file_bytes(ROOT, k) for k in seal["files"]})
    submitted["code/v8/seal.json"] = d.SEAL.read_bytes()
    blind = d.blinded()
    scan(submitted)
    scan(blind)
    extra = {
        d.PAPER: pdf,
        d.LAB: directory[d.LAB],
        d.READ: directory[d.READ],
        d.BATCH: zip_bytes(submitted),
        d.PAIR: zip_bytes(blind),
    }
    dest.mkdir(parents=True, exist_ok=False)
    for k, b in extra.items():
        fresh(dest / k, b)
    fresh(
        dest / "SHA256SUMS.txt",
        "".join(f"{sha(b)}  {k}\n" for k, b in sorted(extra.items())).encode(),
    )
    print("交付完成", len(submitted), "个研究文件和", len(blind), "个盲评文件")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description="仅写入新文件，离线制作封存清单与交付包")
    c = cli.add_subparsers(dest="mode", required=True)
    c.add_parser("seal")
    c.add_parser("build").add_argument("folder", type=Path)
    args = cli.parse_args()
    if args.mode == "seal":
        seal()
    else:
        create(args.folder)
