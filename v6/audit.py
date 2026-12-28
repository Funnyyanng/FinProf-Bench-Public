"""Integrity and numerical validation for the 6.0 release. No network calls."""

from common import *
from keyed import EDIT, extra, stamp6

sys.path.insert(0, str(X))
from panel6 import actual, authors, PANEL as J, prompt6, register, prepare, MODEL35

MODELS = {**MODELS, "q35": MODEL35}
from readers import R, matrix, book, reading
from control import G, STATES, spec_ctrl, compute, F, L
from datetime import datetime
from collections import Counter
import re

REPORTS = read(X / "reports.json")


def validate():
    check(register() == (X / "reserve6.lock.json").read_bytes(), "amendment")
    check(prepare() == (X / "panel6.lock.json").read_bytes(), "amendment2")
    refs = {r["role"]: r for r in REPORTS if r["role"] in R}
    check(len(REPORTS) == len(set(r["sha256"] for r in REPORTS)) == 100, "duplicate")
    check(
        len(set(r["issuer"] for r in REPORTS)) == 59
        and sum(r["pages"] for r in REPORTS) == 1409,
        "index",
    )
    check(len(R) == 50 and len(refs) == 30 and len({i[1] for i in R}) == 10, "tasks")
    check(
        not set(v["issuer"] for v in REPORTS[:47])
        & {refs[i]["issuer"] for i in tasks("source")},
        "issuer leakage",
    )
    check(
        all(
            "2025-08-01" <= refs[i]["date"] < "2025-12-01"
            and R[i]["anchors"] == refs[i]["anchors"]
            for i in tasks("source")
        ),
        "dates",
    )
    check(
        not any(
            "2025-08-01" <= v["date"] < "2025-12-01"
            for i, v in refs.items()
            if i.startswith("X")
        ),
        "dates intersect",
    )
    check(len({refs[i]["issuer"] for i in tasks("source")}) == 10, "unseen count")
    # Independent computations with scaled units and complementary identities, in input file order.
    alt = [
        120 - 15,
        80 * 9 // 10,
        10,
        83 - 65,
        3 - 2,
        90 - 30,
        F(7, 10),
        F(250 * 800, 10000),
        F(80 - 30, 100),
        90 + 18,
        F(-537, 100),
        F(78, 100),
        F(33, 100),
        F(180, 100),
        F(21, 100),
        F(1134, 100),
        F(241, 100),
        F(-193300, 12226),
        F(-505, 100),
        F(206, 100),
        F(17200, 1147),
        F(-12500, 1266),
        410 - 320,
        100 - F(900, 52),
        3,
        F(6100, 53) - 100,
        F(237, 100),
        F(1742, 100),
        85 - F(255, 10),
        100 - F(61400, 1715),
        180 - 250,
        F(36, 5),
        F(-400, 112),
        53 - 56,
        F(30, 100),
        F(480, 11),
        4 - 7,
        28 - 32,
        F(3, 6),
        156 - 160,
        F(89390, 100),
        F(-1601, 100),
        F(28, 100),
        F(103, 100),
        F(605, 100),
        F(26, 10),
        F(466, 10),
        F(621, 100),
        F(179730000, 8196),
        F(22100, 1254),
    ]
    for (i, r), q in zip(R.items(), alt):
        check(
            q == compute(r["expr"]) and abs(q - F(r["expected"])) <= F(1, 200),
            "arithmetic " + i,
        )
    flips = [80, F(864, 100), F(400, 104), 3, F(6, 10), F(600, 11), 3, 3, F(9, 6), 6]
    for i, v in zip(tasks("fresh"), flips):
        check(
            abs(F(L[i]["value"]) - v) <= F(1, 200)
            and abs(v - compute(R[i]["expr"])) > F(1, 200),
            i + " flip",
        )
    for phase in ["dev", "fresh", "source", "control"]:
        files, fn = spec_ctrl() if phase == "control" else spec(phase)
        check(
            (X / (phase + ".lock.json")).read_bytes() == pack(freeze(phase, files, fn)),
            phase + " lock",
        )
    check((X / "reading.lock.json").read_bytes() == book(), "review lock")


def originals(folder):
    import pypdf

    for v in REPORTS:
        p = folder / (v["id"] + ".pdf")
        check(digest(p.read_bytes()) == v["sha256"], v["id"])
        pdf = pypdf.PdfReader(p)
        check(len(pdf.pages) == v["pages"], v["id"] + " pages")
        if not v["anchors"]:
            continue
        t = re.sub(r"[\s,，]", "", pdf.pages[v["page"] - 1].extract_text())
        for word in v["anchors"].split():
            check(word in t, v["id"] + " locator " + word)
    print(
        "PDF PASS",
        len(REPORTS),
        "hashes and page counts,",
        sum(bool(r["anchors"]) for r in REPORTS),
        "page checks",
    )


def jobs_for(m, root):
    for i, v in R.items():
        if m in authors(i):
            yield "write", i, writer(v), 2500
    yield from spec_ctrl()[1](m)
    if m in EDIT:
        yield from extra(m, root)
    for a, i in matrix("ge" if m in ("q35", "qw") else m):
        yield a, i, prompt6(i, a, root), 1000


def billing(root, charges):
    spent = {}
    paid = {}
    peak = 0
    for line in (root / "cost.ndjson").read_text().splitlines():
        event = json.loads(line)
        ref = event["ref"]
        amount = event["micro"]
        task = event["task"]
        if event["kind"] == "reserve":
            check(ref not in spent and charges[task][0] == amount, "reservation")
        else:
            check(
                event["kind"] == "settled"
                and spent[ref]["task"] == task
                and task not in paid
                and charges[task][1] == amount,
                "usage",
            )
            paid[task] = amount
        spent[ref] = event
        total = sum(row["micro"] for row in spent.values())
        peak = max(total, peak)
    check(
        peak <= 5200000
        and set(paid) == {t for t, e in charges.items() if e[1] != None},
        "budget",
    )
    return dict(
        micro=sum(paid.values()),
        reserved=total,
        peak=peak,
        cumulative=4020393 + total,
        settled=len(paid),
        pending=len(spent) - len(paid),
    )


def rawcheck(root):
    check(stamp6(root) == (X / "keyed.lock.json").read_bytes(), "format")
    miss = []
    files = set()
    charges = {}
    finishes = Counter()
    for m in (*MODE, "qw", "q35"):
        for a, i, s, limit in jobs_for(m, root):
            file = rawfile(m, a, i)
            check(file not in files, "duplicate")
            if m == "qw" and a != "write" and i not in ("u00", "u02"):
                charges[m + "/" + a + "/" + i] = (
                    3 * (len((s + SYSTEM).encode()) + 512) + 9 * limit,
                    None,
                )
                continue
            if m == "ge" and a != "write" and not (root / file).exists():
                miss.append(str(file))
                continue
            files.add(file)
            r = loadraw(a, m, i, root)
            tag = m + "/" + a + "/" + i
            sha = digest(SYSTEM + "\n" + s)
            check(
                (r["tag"], r["model"], r["max_tokens"], r["prompt_sha"])
                == (tag, MODELS[m], limit if m in ["ds", "qw", "q35"] else None, sha),
                tag,
            )
            check(
                r["answer"].strip()
                and datetime.fromisoformat(r["end"])
                >= datetime.fromisoformat(r["start"]),
                tag,
            )
            if a in ["review", "repeat"]:
                check(
                    (root / "prompts" / a / (i + ".sha")).read_text() == sha,
                    "review prompt",
                )
                check(
                    max(loadraw("write", w, i, root)["end"] for w in authors(i))
                    <= r["start"],
                    "chronology",
                )
            if a.startswith("json"):
                check(loadraw(a[4:], m, i, root)["end"] <= r["start"], "sequence")
            finishes[m + "/" + a + "/" + r["finish"]] += 1
            if m in ["ds", "qw", "q35"]:
                u = r["usage"]
                charges[tag] = (
                    3 * (len((s + SYSTEM).encode()) + 512) + 9 * limit,
                    3 * u["prompt_tokens"] + 9 * u["completion_tokens"],
                )
                check(
                    0 < u["completion_tokens"] <= limit
                    and charges[tag][1] <= charges[tag][0],
                    tag + " tokens",
                )
    check(
        len(files) == 586
        and len(miss) == 54
        and files
        == {
            p.relative_to(root)
            for p in (root / "raw").rglob("*.json")
            if not p.is_symlink()
        },
        "request coverage",
    )
    return dict(missing_ge=miss, cost=billing(root, charges), finish=dict(finishes))


if __name__ == "__main__":
    validate()
    if len(sys.argv) > 1:
        originals(Path(sys.argv[1]))
    print("PASS 100 reports, 50 tasks, 10 counterfactuals, 7 locks")
