"""Audit all realised prompts and price reservations. Analyse the archive, never the network."""

from collections import Counter
from datetime import datetime
import re
from base7 import HERE, MODELS, SYSTEM, require, unpack, load
from design7 import jobs
from collect7 import frozen, hprompt, ledger_count, micro
from stat7 import ratio


def stamp(t):
    v = datetime.fromisoformat(t)
    require(v.utcoffset() is not None, "timezone")
    return v


def inspect(root=HERE):
    plan = frozen()
    alljobs = jobs()
    validkeys = {m + "/" + k for m in MODELS for k in alljobs}
    raw = {}
    meta = {}
    used = {}
    for p in sorted((root / "raw").rglob("*.json")):
        a = load(p)
        m, k = a["key"].split("/")
        ref = a["ref"]
        require(a["key"] in validkeys and p == root / "raw" / m / (k + ".json"), str(p))
        q = alljobs[k]
        require(
            a["model"] == MODELS[m]
            and a["sha"] == hprompt(q)
            and a["max_tokens"] == (None if m == "km" else q["bound"]),
            str(p),
        )
        require(
            stamp(plan["timestamp"]) <= stamp(a["start"]) <= stamp(a["end"]), str(p)
        )
        require(
            type(a["answer"]) is str
            and type(a["finish"]) is str
            and ref not in used
            and re.fullmatch(r"[a-f0-9]{16}", ref),
            str(p),
        )
        require(
            (m == "km" and a["usage"] == {})
            or (
                m != "km"
                and set(a["usage"]) == {"prompt_tokens", "completion_tokens"}
                and all(type(t) is int and t >= 0 for t in a["usage"].values())
            ),
            str(p),
        )
        raw[m, k] = a
        used[ref] = a
    failures = {}
    for p in sorted((root / "attempts").rglob("*.json")):
        r = load(p)
        ref = r["ref"]
        require(
            r["key"] in validkeys
            and p.relative_to(root / "attempts").as_posix()
            == r["key"] + "-" + ref + ".json",
            str(p),
        )
        require(
            ref not in used
            and ref not in failures
            and stamp(plan["timestamp"]) <= stamp(r["start"]) <= stamp(r["end"]),
            str(p),
        )
        failures[ref] = r
    log = [unpack(s) for s in (root / "cost.ndjson").read_text().splitlines()]
    end = ledger_count(log)
    require(
        set(end)
        == {
            k for k, r in {**used, **failures}.items() if not r["key"].startswith("km/")
        },
        "unlinked charges",
    )
    for line in log:
        ref = line["ref"]
        m, k = line["key"].split("/")
        q = alljobs[k]
        a = used[ref] if ref in used else failures[ref]
        require(
            a["key"] == line["key"]
            and stamp(a["start"]) <= stamp(line["at"]) <= stamp(a["end"]),
            "charge linkage",
        )
        if line["kind"] == "reserve":
            limit = micro(m, len((SYSTEM + q["content"]).encode()) + 512, q["bound"])
        else:
            limit = micro(
                m, a["usage"]["prompt_tokens"], a["usage"]["completion_tokens"]
            )
        require(
            line["micro"] == limit
            and ((end[ref]["kind"] == "settled") == (ref in used)),
            line["key"],
        )
    cost = sum(a["micro"] for a in end.values())
    meta.update(
        locked_at=plan["timestamp"],
        requested_slots=len(validkeys),
        saved=len(raw),
        missing=sorted(validkeys - {a["key"] for a in raw.values()}),
        attempt_failures=len(failures),
        upper_micro=cost,
        settled_micro=sum(a["micro"] for a in end.values() if a["kind"] == "settled"),
        last=max(a["end"] for a in raw.values()),
    )
    roll = []
    for m in MODELS:
        for arm in sorted({q["arm"] for q in alljobs.values()}):
            keys = [k for k, q in alljobs.items() if q["arm"] == arm]
            rr = [raw[m, k] for k in keys if (m, k) in raw]
            valid = [r["usage"] for r in rr if r["usage"]]
            roll.append(
                dict(
                    model=m,
                    arm=arm,
                    slots=len(keys),
                    returned=len(rr),
                    capped=sum(r["finish"] == "length" for r in rr),
                    input_tokens=sum(a["prompt_tokens"] for a in valid)
                    if valid
                    else None,
                    output_tokens=sum(a["completion_tokens"] for a in valid)
                    if valid
                    else None,
                    elapsed_mean=ratio(
                        sum(
                            (stamp(a["end"]) - stamp(a["start"])).total_seconds()
                            for a in rr
                        ),
                        len(rr),
                    ),
                    micro=sum(end[r["ref"]]["micro"] for r in rr) if valid else None,
                    failures=sum(
                        a["key"] in {m + "/" + k for k in keys}
                        for a in failures.values()
                    ),
                )
            )
    meta["finishes"] = dict(Counter(a["finish"] for a in raw.values()))
    return raw, meta, roll
