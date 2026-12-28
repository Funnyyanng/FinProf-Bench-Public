"""Reconstruct the aborted replication without executing the archived request driver.
The original file was moved to archive/mode7.py.txt. Verify its original bytes in place.
"""

from collections import Counter
from base7 import HERE, V6, MODELS, SYSTEM, require, digest, load, unpack
from design7 import F, bit, long_prompt, shuffle
from collect7 import ledger_count, micro
from evidence7 import stamp
from judging import decision
from trials7 import category, relative


def check_lock():
    lock = load(HERE / "mode.lock.json")
    plan = lock["plan"]
    for src, sha in plan["files"].items():
        name = "archive/mode7.py.txt" if src == "mode7.py" else src
        require(digest((HERE / name).read_bytes()) == sha, name)
    inputs = {}
    for mode in "ny":
        for j, i in enumerate(F):
            for t in (0, 1):
                k = mode + f"{j:02d}" + str(t)
                inputs[k] = (i, t, long_prompt(i, "whole", t))
    hashes = {k: digest(SYSTEM + "\n" + x[2]) for k, x in inputs.items()}
    require(hashes == plan["digest"], "modes prompts")
    for m in ("km", "q35"):
        require(plan["order"][m] == shuffle(inputs, "options-" + m), "modes queue")
    return lock, inputs


def price_comparison():
    """Retain v6's exact provisional figures and show a separate homogeneous price scenario."""
    old = [load(p) for p in (V6 / "raw").glob("*/q35/*.json")]
    charges = {
        x["task"]: x["micro"]
        for x in (unpack(s) for s in (V6 / "cost.ndjson").read_text().splitlines())
        if x["kind"] == "settled" and x["task"].startswith("q35/")
    }
    require(
        len(charges) == len(old) == 152 and set(charges) == {x["tag"] for x in old},
        "previous endpoint",
    )
    same = 0
    for x in old:
        n, k = x["usage"]["prompt_tokens"], x["usage"]["completion_tokens"]
        require(
            n < 128000
            and charges[x["tag"]] == 3 * n + 9 * k
            and x["start"].startswith("2026-12-27"),
            "earlier tariff",
        )
        same += micro("q35", n, k)
    return dict(n=len(old), previous=sum(charges.values()), same_rate=same)


def inspect_modes(root, prior, new):
    lock, inputs = check_lock()
    base = root / "modes"
    events = [
        unpack(s)
        for s in (base / "cost.ndjson").read_text(encoding="utf8").splitlines()
    ]
    cash = ledger_count(events)
    lookup = {e["key"]: e for e in cash.values()}
    require(
        len(lookup) == len(cash) == 3
        and "ValueError: ledger" in (base / "collector.log").read_text(),
        "partial ledger",
    )
    rows = []
    completed = Counter()
    votes = {}
    amounts = 0
    unmatched = 0
    for m in ("km", "q35"):
        for k, (i, t, prompt) in inputs.items():
            file = base / "raw" / m / (k + ".json")
            key = m + "/" + k
            label = "on" if k.startswith("y") else "off"
            ans = ""
            end = ""
            if file.exists():
                x = load(file)
                require(
                    x["model"] == MODELS[m]
                    and x["key"] == key
                    and x["sha"] == lock["plan"]["digest"][k],
                    "mode identity",
                )
                require(
                    x["thinking"] == (label == "on")
                    and stamp(lock["time"]) <= stamp(x["start"]) <= stamp(x["end"]),
                    "settings",
                )
                if m == "q35":
                    e = lookup[key]
                    u = x["usage"]
                    require(
                        e["ref"] == x["ref"]
                        and e["kind"] == "settled"
                        and e["micro"]
                        == micro(m, u["prompt_tokens"], u["completion_tokens"]),
                        "settled",
                    )
                    amounts += e["micro"]
                ans = x["answer"]
                status = "error" if x["finish"] == "error" else "saved"
                end = x["end"]
            elif key in lookup:
                e = lookup[key]
                require(
                    m == "q35" and label == "on" and e["kind"] == "reserve", "orphan"
                )
                n = len((SYSTEM + prompt).encode()) + 512
                require(n < 128000 and e["micro"] == micro(m, n, 820), "reservation")
                # Deliberately larger than the incomplete collector reserve. Scenario, not a bill.
                unmatched += micro(m, n, 32768 + 820)
                status = "missing_usage"
            else:
                status = "not_sent"
            completed[m, label, status] += 1
            sym, _ = decision(ans)
            votes[m, label, i, t] = relative(sym, bit(i, "full-order", F) ^ t)
            rows.append(
                dict(
                    key=key,
                    id=i,
                    turn=t,
                    model=m,
                    setting=label,
                    status=status,
                    decision=sym if ans else "",
                    end=end,
                )
            )
    balances = {
        m + "_" + a: {
            k: completed[m, a, k]
            for k in ("saved", "error", "missing_usage", "not_sent")
        }
        for m in ["km", "q35"]
        for a in ["off", "on"]
    }
    stats = {}
    for m in ("km", "q35"):
        if all(completed[m, z, "saved"] == 40 for z in ("on", "off")):
            raise ValueError("unexpected complete option contrast")
        for mode in ("on", "off"):
            if completed[m, mode, "saved"] == 40:
                stats[m + "_" + mode] = dict(
                    Counter(
                        category(votes[m, mode, i, 0], votes[m, mode, i, 1]) for i in F
                    )
                )
    reprice = price_comparison()
    combined = (
        prior - reprice["previous"] + reprice["same_rate"] + new + amounts + unmatched
    )
    require(combined < 10000000, "sensitivity estimate")
    return dict(
        status=balances,
        observed_only=stats,
        settled=amounts,
        additional_scenario=unmatched,
        previous=reprice,
        homogeneous_scenario=combined,
        saved=sum(x["saved"] for x in balances.values()),
        attempted=sum(40 - x["not_sent"] for x in balances.values()),
    ), rows
