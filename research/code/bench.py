"""FinProf-Bench research interface for new manuscripts. File input only, no inference."""

import argparse, sys
from functools import lru_cache
from fractions import Fraction
from itertools import combinations
from pathlib import Path
from collections import Counter, defaultdict
from core import (
    DATA,
    ROOT,
    table,
    read,
    need,
    sha,
    pack,
    segments,
    gate,
    assignment,
    select,
    size,
)
from dataset import population, data, prompt_pair
from audit import inspect
from rules import score_visible, merge, clean, CHOICES
from sample_original import numbered
import suite

COVER = [
    "委托与明确结论",
    "数据和复算链",
    "适用方法与关键假设",
    "竞争解释与鉴别证据",
    "改判条件与核查行动",
]
SCOPE = "核验状态覆盖指定字段与可识别的声明。主观维度来自提供的评审记录，绝无自动补分。"


@lru_cache(None)
def definitions():
    r = table(DATA / "rubric.tsv", "\t")
    g = table(DATA / "guides.psv", "|")
    need(
        len(g) == len({x["id"] for x in g}) == 50
        and {x["id"] for x in g} == set(population()[0]),
        "判据卡未对齐",
    )
    need(all(all(x.values()) for x in g + r), "空判据")
    need(
        len(set(x["id"] for x in r)) == len(r) == 24
        and set(Counter(x["dimension"] for x in r).values()) == {3},
        "维度或锚点重复",
    )
    return {x["id"]: x for x in r}, {x["id"]: x for x in g}


def card(task):
    rubric, guides = definitions()
    need(task in guides, "未知委托号")
    t = population()[0][task]
    source = next((r for r in table(DATA / "sources.csv") if r["task_A"] == task), None)
    return dict(
        id=task,
        commission=assignment(t),
        reference=dict(
            metric=t["metric"],
            expr=t["expr"],
            unit=t["unit"],
            value=t["expected"],
            option=t["reference"],
            supported_statement=t["yes"],
        ),
        guide=guides[task],
        coverage=COVER,
        origin=(
            {
                k: source[k]
                for k in [
                    "id",
                    "issuer",
                    "title",
                    "date",
                    "scope",
                    "page",
                    "url",
                    "sha256",
                ]
            }
            if source
            else dict(kind="构造情境")
        ),
    )


def template(task, text):
    return dict(
        packet=sha(pack([card(task), text, definitions()[0]])),
        reviewer="",
        coverage=None,
        items={
            k: dict(score=None, line=None, source=None, reason="")
            for k in definitions()[0]
        },
    )


def profile(task, text, form):
    """Return a dimension only if all of its items have been resolved by the rater."""
    outline = template(task, text)
    lines = segments(text)
    t = card(task)
    need(
        type(form) is dict
        and set(form) == set(outline)
        and form["packet"] == outline["packet"],
        "题本或稿件不一致",
    )
    items = form["items"]
    rubric = definitions()[0]
    need(type(items) is dict and set(items) == set(rubric), "项目号不全")
    person = form["reviewer"]
    need(type(person) is str and len(person) <= 64, "请使用简短评审代号")
    g = defaultdict(list)
    evidence = {}
    for k, spec in rubric.items():
        z = items[k]
        need(
            type(z) is dict and set(z) == set(outline["items"][k]), "项目结构异常 " + k
        )
        dim = spec["dimension"]
        g[dim]
        val = z["score"]
        num = z["line"]
        src = z["source"]
        reason = z["reason"]
        if val is None:
            need(z == outline["items"][k], "未完成项目请恢复空栏 " + k)
            continue
        need(
            bool(clean(person))
            and type(val) is int
            and 0 <= val <= 4
            and len(clean(reason)) >= 8,
            "缺评审代号、等级或具体理由 " + k,
        )
        need(
            type(num) is int
            and 0 <= num <= len(lines)
            and (num > 0 or val == 0)
            and type(src) is int
            and 0 <= src <= len(t["commission"]["sources"]),
            "引句或材料越界 " + k,
        )
        if k[0] in "EMDJ" and val >= 3:
            need(src > 0, "高档事实、方法、深度或边界判断需给出材料号 " + k)
        g[dim].append(val)
        evidence[k] = dict(
            **z,
            anchor=spec[str(val)],
            quote=lines[num]["text"] if num else None,
            material=t["commission"]["sources"][src - 1] if src else None,
        )
    coverage = form["coverage"]
    if "C1" in evidence:
        need(
            type(coverage) is list
            and len(coverage) == 5
            and all(type(x) is bool for x in coverage),
            "C1须核对五项必要内容",
        )
        need(
            evidence["C1"]["score"] == [0, 1, 2, 2, 3, 4][sum(coverage)],
            "必要覆盖档位不符",
        )
    else:
        need(coverage is None, "尚未给出C1")
    return dict(
        reviewer=person,
        packet=form["packet"],
        n_scored=len(evidence),
        n_items=24,
        coverage=coverage,
        dimensions={
            k: dict(
                complete=len(v) == 3,
                n=len(v),
                mean=round(sum(v) / 3, 2) if len(v) == 3 else None,
            )
            for k, v in g.items()
        },
        evidence=evidence,
    )


def request(task, texts, order):
    c = assignment(population()[0][task])
    messages = [
        dict(role="system", content=data("full_prompt.json")["system"]),
        dict(role="user", content=prompt_pair(c, list(map(numbered, texts)), order)),
    ]
    return dict(prompt_sha=sha(pack(messages)), messages=messages)


def pair_review(task, texts, forms):
    need(
        len(texts) == len(forms) == 2
        and all(x.strip() for x in texts)
        and texts[0] != texts[1],
        "须有两份不同的完整正文",
    )
    positions = []
    for o, r in enumerate(forms):
        req = request(task, texts, o)
        need(
            type(r) is dict
            and set(r) == {"prompt_sha", "response"}
            and r["prompt_sha"] == req["prompt_sha"],
            "交换了题本或票据",
        )
        obj = r["response"]
        need(obj is None or type(obj) is dict, "回答必须为对象，缺票留空")
        order = texts[:: 1 - 2 * o]
        result = {
            a: score_visible(obj or {}, a, list(map(segments, order)), 3)
            for a in ("d", "q")
        }
        positions.append(dict(**r, order=o, scores=result))
    merged = {}
    for a, label in [("d", "depth"), ("q", "quality")]:
        # Missing replies and received but malformed votes both require review.
        accepted = [
            None if x["response"] is None else (x["scores"][a]["accepted"] or "review")
            for x in positions
        ]
        verdict, reason = merge(*accepted)
        merged[label] = dict(decision=verdict, reason=reason, stable=verdict in CHOICES)
    return dict(positions=positions, merged=merged)


def screen(task, texts, complete):
    need(type(complete) is bool and 1 <= len(texts) <= 100, "一批需同题1至100篇")
    t = population()[0][task]
    rows = []
    pairs = []
    for n, txt in enumerate(texts):
        need(
            type(txt) is str and len(txt.encode("utf-8")) <= 400000,
            "单稿须为不超过400KB的文本",
        )
        segments(txt)
        fields = gate(t, txt)
        report = inspect(task, txt)
        rows.append(
            dict(
                label=f"M{n + 1:03d}",
                digest=sha(txt),
                n=size(txt),
                status=report["status"],
                qualified=fields["fields"],
                finished=complete,
                detail=report,
            )
        )
    need(len(set(x["digest"] for x in rows)) == len(rows), "同批出现完全相同的正文")
    for x, y in combinations(rows, 2):
        ratio = Fraction(max(x["n"], y["n"]), min(x["n"], y["n"]))
        ok = all(v["qualified"] and v["status"] == "verified" for v in (x, y))
        why = (
            "字段待核"
            if not ok
            else "完稿状态未知"
            if not complete
            else "长度超限"
            if ratio > Fraction(115, 100)
            else "可配对"
        )
        pairs.append(
            dict(
                id=task,
                left=x["label"],
                right=y["label"],
                left_sha=x["digest"],
                right_sha=y["digest"],
                ratio=ratio,
                fields=ok,
                finished=complete,
                eligibility=why,
            )
        )
    pick = select(pairs, 115)
    choice = [pick[0]["left"], pick[0]["right"]] if pick else []
    return dict(
        documents=rows,
        selected=choice,
        candidates=[dict(z, ratio=str(z["ratio"])) for z in pairs],
    )


def create(task, texts, complete=False):
    info = card(task)
    pool = screen(task, texts, complete)
    packet = dict(task=task, texts=texts, complete=complete)
    static = {
        "input.json": pack(packet),
        "screen.json": pack(pool),
        "rubric.tsv": (DATA / "rubric.tsv").read_bytes(),
    }
    blank = {}
    ix = {}
    for x, txt in zip(pool["documents"], texts):
        k = x["label"]
        ix[k] = txt
        form = template(task, txt)
        static["single/" + k + ".json"] = pack(
            dict(card=info, packet=form["packet"], text=numbered(txt))
        )
        blank["answers/" + k + ".json"] = pack(form)
    if pool["selected"]:
        for o in range(2):
            req = request(task, [ix[k] for k in pool["selected"]], o)
            name = "vote" + str(o) + ".json"
            static["comparison/" + name] = pack(req)
            blank["answers/" + name] = pack(
                dict(prompt_sha=req["prompt_sha"], response=None)
            )
    return static, blank


def collect(folder):
    obj = read(folder / "input.json")
    need(
        type(obj) is dict
        and set(obj) == {"task", "texts", "complete"}
        and type(obj["texts"]) is list,
        "缺输入清单",
    )
    static, blanks = create(**obj)

    def get(name):
        f = folder / name
        need(f.is_file() and not f.is_symlink(), "缺工作文件 " + name)
        return f

    for name, b in static.items():
        need(get(name).read_bytes() == b, "发送材料与输入不一致 " + name)
    current = {
        "answers/" + p.name
        for p in (folder / "answers").iterdir()
        if p.suffix == ".json"
    }
    need(current == set(blanks), "答卷多出或缺失，未评请保留空表")
    results = read(folder / "screen.json")
    task = obj["task"]
    docs = {d["label"]: txt for d, txt in zip(results["documents"], obj["texts"])}
    results["profiles"] = {
        k: profile(task, t, read(get("answers/" + k + ".json")))
        for k, t in docs.items()
    }
    results.update(task=task, scope=SCOPE, pair=None)
    if results["selected"]:
        results["pair"] = pair_review(
            task,
            [docs[k] for k in results["selected"]],
            [read(get(f"answers/vote{o}.json")) for o in (0, 1)],
        )
    return results


def save(folder, files):
    need(not folder.exists() and not folder.is_symlink(), "请改用尚不存在的工作目录")
    folder.mkdir(parents=True, exist_ok=False)
    for k, b in {**files[0], **files[1]}.items():
        f = folder / k
        f.parent.mkdir(exist_ok=True)
        with f.open("xb") as out:
            out.write(b)


def demo():
    ex = ROOT / "examples" / "XU2"
    texts = [(ex / (k + ".txt")).read_text(encoding="utf-8") for k in ("L", "R")]
    cases = screen("XU2", texts, True)
    result = pair_review("XU2", texts, [read(ex / f"vote{o}.json") for o in (0, 1)])
    return dict(
        task="XU2",
        source="封存原稿及既有双序回执",
        status=[d["status"] for d in cases["documents"]],
        selected=cases["selected"],
        result=result["merged"],
        scope="left 代表 M001，right 代表 M002。没有独立专家等级。",
    )


def main():
    from run import offline

    sys.addaudithook(offline)
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="mode", required=True)
    sub.add_parser("demo")
    sub.add_parser("worked", help="查看研究包的单篇示例评分").add_argument(
        "task", choices=["XU2", "PD1"]
    )
    sub.add_parser("catalog")
    for name in ["prompts", "suite"]:
        sub.add_parser(name).add_argument("directory", type=Path)
    sub.add_parser("card").add_argument("task")
    prep = sub.add_parser("prepare")
    prep.add_argument("task")
    prep.add_argument("directory", type=Path)
    prep.add_argument("files", type=Path, nargs="+")
    prep.add_argument(
        "--complete", action="store_true", help="确认本批所有输入均已正常完稿，允许择对"
    )
    sub.add_parser("collect").add_argument("directory", type=Path)
    q = p.parse_args()
    if q.mode == "demo":
        result = demo()
    elif q.mode == "worked":
        import worked

        result = worked.review(q.task)[1]
    elif q.mode == "prompts":
        outputs = suite.stimuli()
        save(q.directory, (outputs, {}))
        result = dict(questions=len(outputs))
    elif q.mode == "suite":
        result = suite.measure(suite.read_set(q.directory))
    elif q.mode == "catalog":
        for k, v in population()[0].items():
            print(k, v["domain"], v["brief"])
        return
    elif q.mode == "card":
        result = card(q.task)
    elif q.mode == "collect":
        result = collect(q.directory)
    else:
        need(
            all(f.is_file() and f.stat().st_size <= 400000 for f in q.files),
            "输入必须是 UTF-8 纯文本文件，每份至多400KB",
        )
        texts = [f.read_bytes().decode("utf-8-sig") for f in q.files]
        files = create(q.task, texts, q.complete)
        save(q.directory, files)
        result = dict(
            task=q.task,
            n=len(texts),
            selected=read(q.directory / "screen.json")["selected"],
            answers=sorted(files[1]),
        )
    print(pack(result).decode(), end="")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError) as e:
        sys.exit(f"无法执行，请核对输入和题本  {e}")
