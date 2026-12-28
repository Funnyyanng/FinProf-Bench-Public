"""Index-level controls and optional local PDF verification. No reports are downloaded."""

import argparse
import logging
from pathlib import Path
import re
import unicodedata
from core8 import DATA, archive, read, sha, pack, need, fresh, uniq, evaluate
from claims8 import indicators
from transfer8 import items, provenance
from cards8 import cards

LOG = DATA / "pdf_checks.json"


def normalize(text):
    return re.sub(
        r"[\s,，]", "", unicodedata.normalize("NFKC", text).lower().replace("−", "-")
    )


def mapping():
    docs = provenance()
    prior = archive()[0]
    dts = uniq(
        [
            (item["reference"], item)
            for item in items().values()
            if item["id"].startswith("T")
        ]
    )
    rows = []
    need(
        len(docs) == 101 and len(set(d["sha256"] for d in docs.values())) == 101,
        "清单与内容指纹",
    )
    for k, r in docs.items():
        need(0 < r["page"] <= r["pages"] and re.fullmatch("[0-9A-Z]+", k), "页码或代号")
        extra = dts.get(k, {})
        rows.append(
            dict(
                **r,
                task_A=r["role"] if r["role"] in prior else "",
                task_C=extra.get("id", ""),
                C_anchors=extra.get("anchors", ""),
                C_statement=extra.get("base", ""),
            )
        )
    return rows


def extract(folder, amac):
    import pypdf

    logging.getLogger("pypdf").setLevel(logging.ERROR)
    docs = []
    for r in mapping():
        i = r["id"]
        p = amac if i == "AMAC" else folder / (i + ".pdf")
        digest = sha(p)
        need(digest == r["sha256"], "PDF 版本不符 " + i)
        with p.open("rb") as stream:
            reader = pypdf.PdfReader(stream)
            pages = len(reader.pages)
            need(pages == r["pages"], "页数 " + i)
            text = normalize(reader.pages[r["page"] - 1].extract_text())
        need(text, i + " 无法提取")
        obs = dict(
            id=i, sha256=digest, page=r["page"], pages=pages, page_sha256=sha(text)
        )
        for k in ["anchors", "C_anchors"]:
            targets = r[k].split()
            missed = [t for t in targets if normalize(t) not in text]
            need(not missed, i + " 锚点未匹配 " + str(missed))
            obs[k] = targets
        docs.append(obs)
    return dict(version=pypdf.__version__, source=sha(Path(__file__)), docs=docs)


def inventory():
    register = read(LOG)
    need(register["source"] == sha(Path(__file__)), "提取器摘要")
    obs = uniq([(r["id"], r) for r in register["docs"]])
    rows = mapping()
    for r in rows:
        raw = obs[r["id"]]
        need(
            all(r[k] == raw[k] for k in ("pages", "page", "sha256"))
            and re.fullmatch("[a-f0-9]{64}", raw["page_sha256"]),
            "核对日志失配",
        )
        for k in ("anchors", "C_anchors"):
            need(raw[k] == r[k].split(), "核对词不一致")
        r.update(
            extracted_sha=raw["page_sha256"],
            anchors_n=len(raw["anchors"]),
            C_anchors_n=len(raw["C_anchors"]),
        )
    a = [r for r in rows if r["task_A"]]
    c = [r for r in rows if r["task_C"]]
    need(
        len(rows) == len(obs)
        and len(a) == 30
        and len(c) == 10
        and not ({r["issuer"] for r in a} & {r["issuer"] for r in c}),
        "来源范围",
    )
    tasks, _ = archive()
    by_a = {r["task_A"]: r for r in a}
    by_c = {r["task_C"]: r for r in c}
    by_b = cards()
    links = []
    for k, d in tasks.items():
        src = by_a.get(k, {})
        links.append(
            dict(
                stage="A",
                id=k,
                domain=d["domain"],
                document=src.get("id", "SIM"),
                page=src.get("page", ""),
                issuer=src.get("issuer", ""),
                question=d["brief"],
                formula=d["expr"],
                result=str(evaluate(d["expr"])),
                part_B=k in by_b,
                part_D=k + "a" in indicators(),
            )
        )
    for k, d in items().items():
        src = by_c.get(k, {})
        links.append(
            dict(
                stage="C",
                id=k,
                domain=d["domain"],
                document=src.get("id", "SIM"),
                page=src.get("page", ""),
                issuer=src.get("issuer", ""),
                question=d["brief"],
                formula=d["expr"],
                result=str(evaluate(d["expr"])),
                part_B=False,
                part_D=False,
            )
        )
    return (
        dict(
            n=len(rows),
            unique_names=len({r["issuer"] for r in rows}),
            A=len(a),
            A_names=len({r["issuer"] for r in a}),
            C=len(c),
            C_names=len({r["issuer"] for r in c}),
            legacy_anchors=sum(bool(r["anchors"]) and r["id"] != "AMAC" for r in rows),
            legacy_unique=len({r["issuer"] for r in rows if r["id"] != "AMAC"}),
            with_url=sum(bool(r["url"]) for r in rows),
            lib=register["version"],
        ),
        dict(sources=rows, questions=links),
    )


def main():
    ap = argparse.ArgumentParser(
        description="可选的本地原件重查，输入 ID.pdf 与额外的 AMAC 月报"
    )
    ap.add_argument("folder", type=Path)
    ap.add_argument("amac", type=Path)
    ap.add_argument("--export", type=Path, help="另存新日志，不覆盖已有文件")
    args = ap.parse_args()
    obj = extract(args.folder, args.amac)
    if args.export:
        fresh(args.export, pack(obj))
    if LOG.exists():
        old = read(LOG)
        need(
            obj["docs"] == old["docs"],
            "原件或提取内容不同，请用 pypdf==" + old["version"],
        )
    print(
        "已核对",
        len(obj["docs"]),
        "份文件的指纹、页数及指定页的预列锚点。原文含义仍需人工复核。",
    )


if __name__ == "__main__":
    main()
