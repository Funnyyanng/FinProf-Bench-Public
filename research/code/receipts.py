"""Verify attempt lineage, regenerated prompts and visible answers, entirely offline."""

from collections import Counter, defaultdict

from core import need, pack, sha
from dataset import mainjobs, data

MODEL = "gpt-6.3-astra"
MAIN_CAP = 12288
SUFFIX = "-capacity"


def payload(j, cap):
    m = j["source"]["body"]["messages"]
    return dict(
        model=MODEL,
        reasoning={"effort": "max"},
        instructions=m[0]["content"],
        input=m[1]["content"],
        service_tier="default",
        store=False,
        max_output_tokens=cap,
    )


def receipt(receipts, key, supplement, extended=False):
    if extended and key + SUFFIX in receipts:
        need(eligible(last_fixed(receipts, key)), "不可覆盖已答")
        return receipts[key + SUFFIX]
    r = receipts.get(key)
    if supplement and r and r["status"] != "completed":
        for suffix in ("-retry", "-recovery"):
            if key + suffix in receipts:
                return receipts[key + suffix]
    return r


def as_record(r):
    # A reasoning-token count is allowed. Never read or save the reasoning itself.
    if not r or r["status"] != "completed" or r.get("stop"):
        return {}
    return dict(status="ok", finish="stop", content=r["content"])


def eligible(record):
    return bool(
        record
        and record.get("status") == "incomplete"
        and record.get("stop") == "max_output_tokens"
        and record.get("content") == ""
        and record.get("reasoning") == record.get("output") == MAIN_CAP
    )


def last_fixed(data, key):
    return data.get(key + "-recovery", data.get(key + "-retry", data.get(key)))


def validate_order(sequence, replies):
    need(
        len(sequence) == len(set(sequence)) and set(sequence) == set(replies),
        "尝试顺序重复或缺失",
    )


def verify_receipts():
    plan = {j["key"]: j for j in mainjobs()}
    records = data("max.json")
    sequence = data("attempt_order.json")
    validate_order(sequence, records)
    groups = defaultdict(list)
    attempts = []
    for ident in sequence:
        key, suffix = ident[:64], ident[64:]
        need(key in plan and suffix in ("", "-recovery", SUFFIX), "未知位置或尝试类型")
        job = plan[key]
        previous = groups[key]
        if not suffix:
            need(not previous, "首轮位置重复")
        elif suffix == "-recovery":
            need(
                previous == [key]
                and records[key]["status"] in ("RemoteDisconnected", "URLError")
                and not records[key].get("content"),
                "仅允许补测空白传输故障",
            )
        else:
            need(
                previous and eligible(records[previous[-1]]) and len(previous) <= 2,
                "仅允许补测无正文的容量中止",
            )
        extended = suffix == SUFFIX
        cap = 24576 if extended else MAIN_CAP
        req = payload(job, cap)
        if extended:
            req["stream"] = True
        record = records[ident]
        need(
            record["id"] == record["key"] == ident
            and record["request"] == sha(pack(req)),
            "题面或评审配置不符",
        )
        status = record["status"]
        if status in ("completed", "incomplete"):
            need(
                record["model"] == MODEL
                and record["effort"] == "max"
                and 0 <= record["reasoning"] <= record["output"] <= cap,
                "模型与输出限制",
            )
            if status == "completed":
                need(as_record(record) and record["content"].strip(), "终态缺少文本")
            else:
                need(eligible(record), "容量中止条件变化")
            if extended:
                need(
                    record.get("transport") == "sse"
                    and record.get("terminal") == "response." + status,
                    "流式终态不完整",
                )
            else:
                need(not record.get("transport"), "固定档传输变化")
        else:
            need(
                status in ("RemoteDisconnected", "URLError")
                and not record.get("content")
                and "output" not in record,
                "未知失效状态",
            )
        previous.append(ident)
        source = job["source"]
        attempts.append(
            dict(
                attempt=ident,
                key=key,
                group="capacity" if extended else job["stage"],
                id=source["id"],
                kind=source["kind"],
                order=source["order"],
                legacy=job["legacy"],
                route=suffix[1:] or "initial",
                transport="sse" if extended else "json",
                status=status,
                output_cap=cap,
                stop=record.get("stop"),
            )
        )
    need(
        set(groups) == set(plan)
        and all(
            sum(records[i]["status"] == "completed" for i in ids) == 1
            for ids in groups.values()
        ),
        "每个位置须有且仅有一份完整终态",
    )
    return dict(
        positions=len(plan),
        attempts=len(attempts),
        count=dict(Counter(r["status"] for r in attempts)),
    ), attempts
