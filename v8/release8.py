"""Enumerated release contents. No worktree history, credential file or provider client state."""

from pathlib import Path, PurePosixPath
import re
from core8 import read, pack, sha, ROOT, V, RAW, OUT, DUO, historical_files, need
from replay8 import STAGES
import split8, review8, blind8, explore8

SEAL = V / "seal.json"
PDF = ROOT / "output/pdf/FinProf-Bench_8.0_研究报告.pdf"
PAPER = "FinProf-Bench-8.0.pdf"
LAB = "FinProf-Bench-8.0-explorer.html"
READ = "FinProf-Bench-8.0-reader.html"
BATCH = "FinProf-Bench-8.0.zip"
PAIR = "FinProf-Bench-8.0-blind.zip"
CODE = """analyse8 audit8 baselines8 blind8 cards8 claims8 collect8 compare8 contrast8 core8 crosscheck8
diagnostics8 effects8 explore8 extend8 field8 guard8 mechanisms8 mining8 missing8 offline8 paced8 panel8
plan8 probe8 profiles8 refine8 replay8 report8 review8 robust8 rubric8 separate8 sources8 split8 stats8
style8 test8 trace8 transfer8 transport8 trials8 release8 verify8 launch8 bundle8 reader8""".split()
DATA = """P.txt R.txt Z.txt adjudication.psv amac.json citations.psv holdout.psv panel.psv paths.psv
pdf_checks.json probes.psv transfer.psv""".split()
PUB = ["verify.py", "README.md", LAB, READ]
FILELIST = [
    *(k + ".py" for k in CODE),
    *(k + ".lock.json" for k in STAGES),
    *(
        k + ".md"
        for k in (*STAGES, "post", "diagnostics", "README", "EVIDENCE", "START")
    ),
    "requirements-report.txt",
    *("data/" + k for k in DATA),
    *(
        "ui/" + k
        for k in ["common.js", "common.css", "blind.js", "explore.js", "reader.js"]
    ),
    *(
        "examples/" + k + ".json"
        for k in ("paired", "closed", "paired-answers", "closed-answers")
    ),
]


def safe_name(name):
    p = PurePosixPath(name)
    need(
        isinstance(name, str)
        and name
        and not p.is_absolute()
        and ".." not in p.parts
        and p.as_posix() == name
        and "\\" not in name
        and ":" not in name
        and all(ord(c) >= 32 for c in name),
        "路径异常",
    )
    return name


def file_bytes(root, key):
    """Refuse every symlink between the named root and a release member."""
    p = Path(root)
    need(not p.is_symlink(), "根目录为链接")
    for part in PurePosixPath(safe_name(key)).parts:
        p = p / part
        need(not p.is_symlink(), "拒绝文件链接 " + key)
    need(p.is_file(), "缺少文件 " + key)
    return p.read_bytes()


def walk(folder):
    need(not folder.is_symlink() and folder.is_dir(), "目录缺失或链接 " + folder.name)
    for p in sorted(folder.iterdir()):
        need(not p.is_symlink(), "请移除目录内的链接 " + p.name)
        if p.is_dir():
            if p.name == "__pycache__":
                need(
                    all(
                        not q.is_symlink() and q.is_file() and q.suffix == ".pyc"
                        for q in p.iterdir()
                    ),
                    "缓存目录含额外文件",
                )
            else:
                yield from walk(p)
        elif p.name != ".DS_Store":
            need(p.is_file(), "非常规文件 " + p.name)
            yield p


def members(summary, tables):
    allowed = {V / k for k in FILELIST}
    allowed.update(OUT / (k + ".csv") for k in tables)
    allowed.update([OUT / "summary.json", OUT / "index.json"])
    for p in walk(RAW):
        rel = p.relative_to(RAW)
        parts = rel.parts
        need(
            parts[0] in STAGES
            and p.suffix == ".json"
            and (
                len(parts) == 3
                and parts[1] in ("q", "g", "k")
                or len(parts) == 4
                and parts[1] == "attempts"
                and parts[2] in ("q", "g", "k")
            )
            and re.fullmatch(r"[A-Za-z0-9_-]+(?:\.[01])?\.json", p.name),
            "回执名异常 " + str(rel),
        )
        allowed.add(p)
    observed = set(walk(V)) - {SEAL}
    need(
        allowed == observed,
        "v8 文件与允许清单不符 " + str(sorted(p.name for p in allowed ^ observed)[:6]),
    )
    h = historical_files()
    need(len(h) == 154 and len(set(h)) == 154, "历史档案范围")
    allowed.update(h)
    return [p.relative_to(ROOT).as_posix() for p in sorted(allowed)]


def example_answers(name, arc):
    """Reproduce the prompts byte for byte. Slot p1 deliberately ignores the third retest."""
    spec = read(V / "examples" / (name + ".json"))
    if name == "paired":
        protocol = "contrast"
        slots = dict(
            s0="YV1-single-l5",
            s1="YV1-single-foil",
            p0="YV1-bridge-audit-1",
            p1="YV1-bridge-audit-0",
        )
        engine = review8
    else:
        need(name == "closed", "示例名")
        protocol = "refine"
        slots = dict(
            source1="MC-facts-given",
            source2="MC-facts-open",
            order1="MC-posture-1",
            order2="MC-posture-0",
        )
        engine = split8
    p = engine.plan(spec)
    replies = {m: {} for m in DUO}
    for slot, key in slots.items():
        job = arc.plans[protocol][key]
        question = p["requests"][slot]
        need(
            all(job[k] == question[k] for k in ("prompt", "limit")),
            "样例原问题不符 " + key,
        )
        for m in DUO:
            item = arc.answers[protocol].get((m, key))
            replies[m][slot] = item["answer"] if item else ""
    r = dict(binding=p["binding"], responses=replies)
    (review8.grade if name == "paired" else split8.combine)(spec, r)
    return pack(r)


def exports(s, t):
    import reader8

    return {
        "verify.py": file_bytes(V, "launch8.py"),
        "README.md": file_bytes(V, "START.md"),
        LAB: explore8.render(s, t),
        READ: reader8.render(),
    }


def blinded():
    return {
        f"{slot}/{k}": data
        for slot in blind8.SLOTS
        for k, data in blind8.emit(slot).items()
    }


def fingerprint(data):
    return {k: sha(v) for k, v in data.items()}


def check_bindings(arc):
    for name in ("paired", "closed"):
        need(
            file_bytes(V, "examples/" + name + "-answers.json")
            == example_answers(name, arc),
            "答卷示例未对齐 " + name,
        )


def manifest(s, t, pdf):
    need(pdf.startswith(b"%PDF-") and b"%%EOF" in pdf[-100:], "非完整 PDF")
    keys = members(s, t)
    data = {k: sha(file_bytes(ROOT, k)) for k in keys}
    return dict(
        version="8.0",
        files=data,
        deliverables={PAPER: sha(pdf), **fingerprint(exports(s, t))},
        blind=fingerprint(blinded()),
    )


def verify_manifest(s, t):
    archived = read(SEAL)
    need(archived.get("version") == "8.0", "封存清单版本")
    # Accommodate reuse of a complete code directory in a different workspace.
    packaged = (ROOT / "verify.py").is_file() or not PDF.is_file()
    if packaged:
        pdf = file_bytes(ROOT.parent, PAPER)
        for key in PUB:
            need(
                sha(file_bytes(ROOT, key)) == archived["deliverables"][key],
                "交付件变化 " + key,
            )
        actual = {p.relative_to(ROOT).as_posix() for p in walk(ROOT)}
        need(
            actual == set(archived["files"]) | set(PUB) | {"v8/seal.json"},
            "code 目录含额外文件或缺件",
        )
    else:
        pdf = file_bytes(ROOT, PDF.relative_to(ROOT).as_posix())
    calculated = manifest(s, t, pdf)
    for section in ("files", "deliverables", "blind"):
        one, two = calculated[section], archived[section]
        mismatch = [x for x in sorted(set(one) | set(two)) if one.get(x) != two.get(x)]
        need(not mismatch, "封存校验失败 " + str(mismatch[:4]))
    need(pack(calculated) == SEAL.read_bytes(), "清单格式与重建不一致")
    return len(calculated["files"])
