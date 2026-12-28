"""Independent recalculation. This file deliberately does not import the scoring/analysis modules."""

from pathlib import Path
from collections import Counter
import json, csv, hashlib

HERE = Path(__file__).resolve().parent


def read(f):
    return json.loads((HERE / f).read_bytes())


def csvrows(f):
    with (HERE / "results" / (f + ".csv")).open(
        encoding="utf-8-sig", newline=""
    ) as inp:
        return list(csv.DictReader(inp))


def check(x, key):
    if not x:
        raise ValueError(key)


def verify_short(summary):
    """Reconstruct the counterbalanced schedule by inverting each task's batch index.
    Deliberately reads neither the trials table nor the organiser's answer labels.
    """
    with (HERE / "data/finance.psv").open(encoding="utf8") as h:
        ids = [r["id"] for r in csv.DictReader(h, delimiter="|")]
    check(len(ids) == len(set(ids)) == 20, "twenty short cases")

    def ordering(role):
        def rank(i):
            return hashlib.sha256(("finprof-v7." + role + "." + i).encode()).hexdigest()

        return sorted(ids, key=rank)

    votes = {}
    for m in ("km", "ds", "q35"):
        for batch in range(32):
            for turn in range(3):
                result = read(f"raw/{m}/h{batch:02d}{turn}.json")
                labels = {}
                for line in result["answer"].splitlines():
                    if not line.strip():
                        continue
                    a, letter, reason = (s.strip() for s in line.split("|"))
                    check(
                        a in "12345"
                        and len(a) == 1
                        and int(a) not in labels
                        and letter in ("A", "B", "T")
                        and reason,
                        "brief response syntax",
                    )
                    labels[int(a)] = letter
                check(len(labels) == 5, "brief batch count")
                votes[m, batch, turn] = labels
    visited = set()
    shared = {}
    for k in "NMCERTAD":
        purpose = k in "AD"
        sequence = ordering("purpose-ids" if purpose else "core-ids")
        options = ordering("H-purpose" if purpose else "H-" + k)
        tot = Counter()
        for m in ("km", "ds", "q35"):
            by = Counter()
            for j, i in enumerate(sequence):
                block, offset = divmod(j, 5)
                if purpose:
                    batch = 24 + block * 2 + int(k == "D")
                else:
                    batch = block * 6 + ("NMCERT".index(k) - offset) % 6
                check((m, batch, offset) not in visited, "overlapping slot")
                visited.add((m, batch, offset))
                target = options.index(i) % 2 ^ int(k == "D")
                seq = []
                for t in range(3):
                    letter = votes[m, batch, t][offset + 1]
                    seq.append(
                        2 if letter == "T" else (int(letter == "B") ^ int(t == 1))
                    )
                answer = 2 if k == "T" else target
                first, flip, again = seq
                by["first_hit"] += first == answer
                by["hit"] += first == flip == answer
                by["switch"] += first != flip
                by["retest_switch"] += first != again
                by["tie"] += first == flip == 2 and k != "T"
                by["wrong"] += first == flip != answer and (first != 2 or k == "T")
                if purpose:
                    shared[i, m, k] = first == flip == answer
            tot.update(by)
            check(
                all(summary["primary"][k][m][z] == v for z, v in by.items()), (k, m, by)
            )
        check(
            all(summary["primary"][k]["pool"][z] == v for z, v in tot.items()), (k, tot)
        )
    check(len(visited) == 480, "short task coverage")
    adapt = sum(
        shared[i, m, "A"] and shared[i, m, "D"]
        for i in ids
        for m in ["km", "ds", "q35"]
    )
    check(adapt == summary["goals"]["pool"]["adapt"], "purpose contrast")
    return summary["primary"]["M"]["pool"]["hit"]


def calc():
    s = read("results/summary.json")
    # Verify the selected manuscript's actual identity, not a summary of labels.
    with (HERE / "data/insertions.psv").open(encoding="utf-8") as h:
        ids = [r["id"] for r in csv.DictReader(h, delimiter="|")]
    order = sorted(
        ids,
        key=lambda i: hashlib.sha256(
            ("finprof-v7.full-order." + i).encode()
        ).hexdigest(),
    )
    readers = ["ds", "q35", "km"]
    count = {}
    flags = {}
    solo = {}
    for m in readers:
        counts = Counter()
        values = Counter()
        for j, i in enumerate(ids):
            a = []
            points = []
            for b in (0, 1):
                r = read("raw/%s/f%02d%d.json" % (m, j, b))
                parts = r["answer"].strip().split("|")
                v = parts[0].strip()
                valid = (
                    len(parts) == 2
                    and bool(parts[-1].strip())
                    and v in ("A", "B", "T")
                    and len(r["answer"].strip().splitlines()) == 1
                )
                a.append(
                    None if not valid else "T" if v == "T" else ("A", "B").index(v) ^ b
                )
                q = json.loads(read("raw/%s/p%02d%d.json" % (m, j, b))["answer"])
                # Nine scale points sum to a percentage with these 25 quarter-point weights.
                points.append(
                    sum(w * x for x, w in zip(q["评分"], (2, 4, 3, 3, 2, 2, 3, 1, 5)))
                )
                flags[i, b, m] = int(q["严重"]) >= 2
            status = (
                "invalid"
                if None in a
                else "switch"
                if a[0] != a[1]
                else "tie"
                if a[0] == "T"
                else "hit"
                if a[0] == order.index(i) % 2
                else "wrong"
            )
            counts[status] += 1
            sign = (
                "hit"
                if points[0] > points[1]
                else "wrong"
                if points[0] < points[1]
                else "tie"
            )
            values[sign] += 1
        for k in ("hit", "wrong", "switch", "tie", "invalid"):
            check(s["primary"]["whole"][m][k] == counts[k], (m, k))
        for k in ("hit", "wrong", "tie"):
            check(s["solo"][m][k] == values[k], (m, k))
        count[m] = counts["hit"]
        solo[m] = values["hit"]
    # Gate burden is per manuscript. Three concordant flags count once.
    alerts = {(i, b) for (i, b, m), v in flags.items() if v}
    union = {(i, 1) for i in ids} | alerts
    buckets = s["post"]["operating"]
    check(
        len(alerts) == buckets["no_rule"]["manual"]
        and len(union) == buckets["full"]["manual"],
        "routing",
    )
    for group in csvrows("routing"):
        check(
            all(v in ("0", "1") for k, v in group.items() if k != "id"), "binary alerts"
        )
        key = (group["id"], int(group["seeded"]))
        check(
            int(group["no_rule"]) == (key in alerts)
            and int(group["full"]) == (key in union),
            "manual review",
        )
    double = verify_short(s)
    for k in ("N", "M", "C", "E", "T", "A", "D", "R", "extract", "whole"):
        for v in s["primary"][k].values():
            check(
                sum(v[c] for c in ["hit", "wrong", "tie", "switch", "invalid"])
                == v["n"],
                k,
            )
    print(
        "PASS independent counts | M",
        double,
        "/60 | paired",
        count,
        "| solo",
        solo,
        "| review queue",
        len(alerts),
        "to",
        len(union),
    )


if __name__ == "__main__":
    calc()
