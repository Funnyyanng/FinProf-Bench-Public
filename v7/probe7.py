"""Qwen follow-up; the experiment and cost book are separate from the initial results."""

from pathlib import Path
import sys
from base7 import HERE, SYSTEM, require, load, digest, pack, unpack
import collect7 as live
from design7 import (
    F,
    bit,
    shuffle,
    assignment,
    revision,
    COMPARE_PROMPT,
    limit_word,
    insertion,
    wording,
    long_prompt,
)
from judging import decision
from trials7 import category, relative
from stat7 import contrast, clusters

CUE = "先逐字找出两稿差异，再独立复算相关阈值，把临界值代入两种说法分别检验后作答。"
CASES = "abcdef"


def placebo(i):
    d = F[i]
    names = {">": "大于", "<": "小于", ">=": "不低于", "<=": "不高于"}
    op = limit_word(d)
    # One extra character for inclusive comparisons is offset by shortening the clause.
    alt = d["xname"] + names[op] + d["edge"] + d["xu"]
    change = "仅改下述输入" if len(op) == 1 else "仅改该输入"
    x = insertion(i, 0).replace(wording(d), alt).replace("只变下述输入", change)
    require(len(x) == len(insertion(i, 0)) and x != insertion(i, 0), "placebo")
    return revision(i, 0).replace(insertion(i, 0), x)


def tasks():
    rows = {}
    for arm in CASES:
        for n, i in enumerate(F):
            for t in (0, 1):
                key = arm + ("%02d" % n) + str(t)
                labels = "甲乙" if arm in "bdef" else "AB"
                prompt = COMPARE_PROMPT.replace("A或B", labels[0] + "或" + labels[1])
                if arm in "cdf":
                    prompt = prompt.replace("较好者选", CUE + "较好者选")
                a = bit(i, "full-order", F) ^ t
                s = [revision(i, 0), placebo(i) if arm in "ef" else revision(i, 1)]
                text = (
                    prompt
                    + "\n"
                    + assignment(i)
                    + "\n\n"
                    + labels[0]
                    + "\n"
                    + s[a]
                    + "\n\n"
                    + labels[1]
                    + "\n"
                    + s[1 - a]
                )
                if arm == "a":
                    require(long_prompt(i, "whole", t) == text, "baseline prompt")
                rows[key] = dict(
                    arm=arm,
                    id=i,
                    turn=t,
                    order=a,
                    labels=labels,
                    content=text,
                    bound=175,
                )
    return rows


def stamp():
    items = tasks()
    return dict(
        files={
            n: digest((HERE / n).read_bytes())
            for n in ["design.lock.json", "probe.md", "probe7.py"]
        },
        trial={k: live.hprompt(d) for k, d in items.items()},
        order=shuffle(items, "explore-label"),
    )


def book(folder):
    return live.ledger_count(
        [unpack(s) for s in (folder / "cost.ndjson").read_text().splitlines()]
    )


def run(base):
    fresh = load(HERE / "probe.lock.json")
    require(stamp() == fresh["study"], "supplement drift")
    if base is None:
        return
    old = book(base)
    require(
        len(list((base / "raw/ds").glob("*.json"))) == 224
        and len(list((base / "raw/q35").glob("*.json"))) == 224,
        "finish primary collection first",
    )
    require(
        base != HERE.parent and HERE.parent not in base.parents,
        "choose separate directory",
    )
    budget = min(340000, 1380000 - sum(x["micro"] for x in old.values()))
    require(budget > 0, "no remaining budget")
    live.LIMIT = budget
    # Reuse the network and reservation safeguards, with the separate frozen schedule.
    live.frozen = lambda: dict(plan=dict(schedule=dict(q35=fresh["study"]["order"])))
    live.jobs = tasks
    live.collect(base / "probe", "q35", 3, [])


def analyse(root, raw):
    from evidence7 import stamp as ts

    r = load(HERE / "probe.lock.json")
    require(stamp() == r["study"], "probe lock")
    directory = root / "probe"
    costs = book(directory)
    events = [unpack(s) for s in (directory / "cost.ndjson").read_text().splitlines()]
    items = tasks()
    used = {}
    failed = {}
    for f in sorted((directory / "attempts").glob("*/*.json")):
        fail = load(f)
        require(
            fail["ref"] not in failed and fail["key"].split("/")[1] in items,
            "probe failure",
        )
        failed[fail["ref"]] = fail
    for f in sorted((directory / "raw").glob("*/*.json")):
        z = load(f)
        require(
            z["key"] == "q35/" + f.stem
            and f.parent.name == "q35"
            and z["ref"] not in used,
            "key",
        )
        require(z["model"] == live.MODELS["q35"] and z["max_tokens"] == 175, "model")
        require(
            z["sha"] == r["study"]["trial"][f.stem]
            and ts(r["time"]) <= ts(z["start"]) <= ts(z["end"]),
            "link",
        )
        used[z["ref"]] = z
    require(
        not (set(used) & set(failed)) and set(costs) == set(used) | set(failed),
        "cost linkage",
    )
    for e in events:
        k = e["ref"]
        z = used[k] if k in used else failed[k]
        require(
            z["key"] == e["key"] and ts(z["start"]) <= ts(e["at"]) <= ts(z["end"]),
            "bill",
        )
        x = items[z["key"].split("/")[1]]
        expected = (
            live.micro("q35", len((SYSTEM + x["content"]).encode()) + 512, x["bound"])
            if e["kind"] == "reserve"
            else live.micro(
                "q35", z["usage"]["prompt_tokens"], z["usage"]["completion_tokens"]
            )
        )
        require(
            e["micro"] == expected and (k in used) == (costs[k]["kind"] == "settled"),
            "units",
        )
    total = sum(a["micro"] for a in costs.values())
    require(
        total <= 340000
        and total + sum(a["micro"] for a in book(root).values()) <= 1380000,
        "budget",
    )
    saved = {v["key"].split("/")[1]: v for v in used.values()}
    rows = []
    vis = {}
    base_same = 0
    for key, item in items.items():
        i, m, t = item["id"], item["arm"], item["turn"]
        text = saved.get(key, {}).get("answer", "")
        labels = item["labels"]
        symbol, why = decision(text, choices=(*labels, "T"))
        v = "AB"[labels.index(symbol)] if symbol in set(labels) else symbol
        vis[m, i, t] = relative(v, item["order"])
        rows.append(
            dict(
                key=key,
                arm=m,
                id=i,
                turn=t,
                choice=symbol,
                expected="T" if m in "ef" else labels[item["order"]],
                relative=vis[m, i, t],
                why=why,
            )
        )
        if m == "a":
            base_same += int(decision(raw["q35", "f" + key[1:]]["answer"])[0] == v)
    status = {}
    tally = {}
    for m in CASES:
        codes = [category(vis[m, i, 0], vis[m, i, 1], m in "ef") for i in F]
        status[m] = [int(v == "hit") for v in codes]
        tally[m] = {
            v: codes.count(v) for v in ["hit", "tie", "wrong", "switch", "invalid"]
        }
        tally[m].update(ci=clusters(status[m], 1)["ci"])
    return dict(
        cells=tally,
        delta={
            a + b: contrast(status[a], status[b], 1)
            for a, b in ["ba", "dc", "ca", "db", "fe"]
        },
        time=r["time"],
        last=max(z["end"] for z in used.values()),
        saved=len(used),
        failed=len(failed),
        micro=total,
        peak_cap=340000,
        same_votes=base_same,
        input_tokens=sum(z["usage"]["prompt_tokens"] for z in used.values()),
        output_tokens=sum(z["usage"]["completion_tokens"] for z in used.values()),
    ), rows


if __name__ == "__main__":
    if sys.argv[1:] == ["--freeze"]:
        with (HERE / "probe.lock.json").open("xb") as f:
            f.write(pack(dict(study=stamp(), time=live.now())))
    if sys.argv[1:2] == ["--live"] and len(sys.argv) == 3:
        run(Path(sys.argv[2]).resolve())
    else:
        run(None)
    print("Verified", len(tasks()), "probe prompts")
