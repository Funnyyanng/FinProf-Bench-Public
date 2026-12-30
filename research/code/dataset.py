"""Rebuild the pool before consulting any votes or the saved selection."""

from collections import Counter
from fractions import Fraction
from functools import lru_cache
from itertools import combinations
from core import (
    DATA,
    TOPICS,
    assignment,
    evaluate,
    scalar,
    gate,
    size,
    select,
    need,
    read,
    sha,
    pack,
    table,
)
from sample_original import numbered


@lru_cache(None)
def data(name):
    return read(DATA / name)


@lru_cache(None)
def population():
    ts = {
        d["id"]: {k: v.lstrip("'") for k, v in d.items()}
        for d in table(DATA / "tasks.csv")
    }
    ds = data("drafts.json")
    sources = table(DATA / "sources.csv")
    src = {r["task_A"]: r["issuer"] for r in sources if r["task_A"]}
    need(set(ts) == set(ds) and len(ts) == 50 and len(src) == 30, "任务清单")
    pairs = []
    docs = []
    for i, d in sorted(ts.items()):
        need(d["domain"] == TOPICS[i[1]] and d["reference"] in ("A", "B"), "题材或判断")
        need(
            abs(evaluate(d["expr"]) - scalar(d["expected"])) <= Fraction(1, 200),
            "算式与参考值不符",
        )
        cases = ds[i]
        need(
            len(cases) == 3 and len({v["prompt_sha"] for v in cases.values()}) == 1,
            "同题三稿",
        )
        values = {}
        for k, x in sorted(cases.items()):
            original = {key: val for key, val in x.items() if key != "record_sha256"}
            need(
                sha(pack(original)) == x["record_sha256"],
                "公开稿件指纹不符",
            )
            need(
                choice(i) == d["reference"]
                and sha(data("writer_system.json")["system"] + "\n" + writer(d))
                == x["prompt_sha"],
                "原始写作指令不符",
            )
            text = x["answer"]
            valid = gate(d, text)
            row = dict(
                id=i,
                writer=k,
                domain=d["domain"],
                sha=sha(text),
                n=size(text),
                finished=x["finish"] in ("stop", "completed"),
                **valid,
            )
            values[k] = row
            docs.append(row)
        for first, second in combinations(sorted(cases), 2):
            a, b = values[first], values[second]
            need(a["sha"] != b["sha"] and min(a["n"], b["n"]) > 0, "空稿或同文")
            pairs.append(
                dict(
                    id=i,
                    domain=d["domain"],
                    issuer=src.get(i, ""),
                    left=first,
                    right=second,
                    left_sha=a["sha"],
                    right_sha=b["sha"],
                    ratio=Fraction(max(a["n"], b["n"]), min(a["n"], b["n"])),
                    fields=a["fields"] and b["fields"],
                    finished=a["finished"] and b["finished"],
                )
            )
    return ts, ds, pairs, docs


@lru_cache(None)
def historical():
    ts, ds, pool, _ = population()
    result = {}
    for r in select(pool, 115):
        i = r["id"]
        result[i] = dict(
            id=i,
            case=assignment(ts[i]),
            domain=r["domain"],
            cluster=r["issuer"] or "拟题/" + i,
            texts=[ds[i][r[w]]["answer"] for w in ("left", "right")],
            authors=[r["left"], r["right"]],
            hashes=[r["left_sha"], r["right_sha"]],
        )
    reference = table(DATA / "pairs_reference.csv")
    need(len(result) == len(reference) == 38, "样本数")
    for r in reference:
        item = result[r["id"]]
        need(
            item["hashes"] == [r[k + "_sha"] for k in ("left", "right")],
            "与封存选稿不一致",
        )
    return result


def full_text(i, kind, order):
    from rules import controls

    r = historical()[i]
    case = r["case"]
    docs = list(map(numbered, r["texts"]))
    if kind != "natural":
        one = docs[controls(historical())[i]]
        docs = [one, one if kind == "duplicate" else "【全文未提供】"]
    return prompt_pair(case, docs, order)


def prompt_pair(case, docs, order):
    given = (
        "委托　"
        + case["question"]
        + "\n关注　"
        + case["focus"]
        + "\n"
        + "\n".join(f"S{n}　{s}" for n, s in enumerate(case["sources"], 1))
    )
    x, y = docs[:: 1 - 2 * order]
    return (
        f"{given}\n【稿一】\n{x}\n【稿二】\n{y}\n【评审任务】\n"
        + data("full_prompt.json")["task"]
    )


@lru_cache(None)
def all_jobs():
    models = {"ds": "deepseek-ai/DeepSeek-V4-Pro", "km": "Pro/moonshotai/Kimi-K2.6"}
    result = []
    records = data("archive.json")
    for row in data("tasks_cloud.json"):
        j = row.copy()
        limit = j.pop("limit")
        h = j.pop("user_sha")
        if j["stage"] == "full":
            u = full_text(j["id"], j["kind"], j["order"])
        else:
            u = data("prompts.json")[h]
        need(sha(u) == h, "题面变动")
        body = dict(
            model=models[j["code"]],
            temperature=0,
            enable_thinking=False,
            max_tokens=limit,
            stream=False,
            messages=[
                dict(role="system", content=data("full_prompt.json")["system"]),
                dict(role="user", content=u),
            ],
        )
        v = records[j["key"]]
        need(
            v["key"] == j["key"]
            and v["request"] == sha(pack(body))
            and v["model"] == body["model"],
            "旧请求身份",
        )
        result.append(dict(j, body=body))
    need(
        len(result) == len({x["key"] for x in result}) == len(records) == 2572,
        "云端请求集合",
    )
    return result


def jobs():
    return [j for j in all_jobs() if j["stage"] in ("full", "reverse", "error")]


@lru_cache(None)
def mainjobs():
    original = {
        j["key"]: j for j in jobs() if j["kind"] == "natural" and j["code"] == "ds"
    }
    sealed = data("plan.json")
    out = []
    for item in sealed["jobs"]:
        msg = original[item["legacy"]]
        key = sha(
            pack(["astra-max-01", item["stage"], item["legacy"], sealed["model"]])
        )
        need(
            key == item["key"] and item["prompt"] == sha(pack(msg["body"]["messages"])),
            "新旧题面不符",
        )
        out.append(dict(item, source=msg))
    need(
        len(out) == 76 == len({(j["source"]["id"], j["source"]["order"]) for j in out}),
        "稿序重复",
    )
    return out


def flow():
    ts, ds, pool, docs = population()
    sample = historical()
    fields = [x for x in pool if x["fields"] and x["finished"]]
    return dict(
        n_tasks=len(ts),
        total=len(docs),
        adapted=sum(bool(r["task_A"]) for r in table(DATA / "sources.csv")),
        catalogue=len(table(DATA / "sources.csv")),
        head=sum(v["fields"] for v in docs),
        all_pairs=len(pool),
        eligible=len(fields),
        within_length=sum(100 * x["ratio"] <= 115 for x in fields),
        pairs=len(sample),
        sensitivity={str(h): len(select(pool, h)) for h in (110, 115, 120)},
        clusters=len({v["cluster"] for v in sample.values()}),
        agency=sum(not v["cluster"].startswith("拟题/") for v in sample.values()),
        institutions=len(
            {
                v["cluster"]
                for v in sample.values()
                if not v["cluster"].startswith("拟题/")
            }
        ),
        topics=dict(Counter(v["domain"] for v in sample.values())),
        lengths=[
            min(size(t) for v in sample.values() for t in v["texts"]),
            max(size(t) for v in sample.values() for t in v["texts"]),
        ],
    )


def choice(i):
    return "A" if int(sha("choices-6-" + i)[:6], 16) % 2 == 0 else "B"


def facts(r):
    return "\n".join("[S%d] %s" % (j, r["s" + str(j)]) for j in (1, 2, 3))


def brief(r):
    a, b = (r["yes"], r["no"]) if choice(r["id"]) == "A" else (r["no"], r["yes"])
    return (
        r["brief"] + "\n" + facts(r) + "\n请选择更有依据的判断。\nA. " + a + "\nB. " + b
    )


def writer(r):
    return (
        brief(r)
        + "\n撰写独立中文金融研究报告，面向专业复核会。第一行只写“"
        + r["metric"]
        + "=数字"
        + r["unit"]
        + "”，不要引号，数字保留两位小数。第二行只写“判断=A”或“判断=B”。随后撰写约850至1100汉字的完整正文。给出判断、复算链、题材适用方法和限制，说明竞争性解释以及能区分它的证据。提出两种明确标为假设的量化情景和改变结论的触发条件，按优先级安排核查。只能把所附资料当作已知事实，按[S1]等标注，不得虚构来源或已完成调查。只输出稿件，不署名。"
    )
