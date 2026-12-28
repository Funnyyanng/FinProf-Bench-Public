"""Trace any logical request to its prompt, raw reply, order restoration and target."""

from argparse import ArgumentParser
import sys
from core8 import archive, assignment, gate, need, pack, MODELS
import refine8 as split
from replay8 import STAGES, trace
from rubric8 import diagnostic, SYSTEM
from contrast8 import parse_pair
from cards8 import cards, pair
from transfer8 import packet as evidence
from panel8 import packet as effect, parse_effect, problems
from audit8 import packet as path_packet, parse as path_parse
from effects8 import show
from probe8 import parse_claim, candidates, reference
from collect8 import receipt


def inspect_sample(stage, model, key, full=False):
    raw = trace(stage, model, key)
    recipe = raw["recipe"]
    i = recipe["id"]
    kind = recipe["kind"]
    text = raw["answer"]["answer"] if raw["answer"] else ""
    details = {}
    if stage == "field":
        tasks, materials = archive()
        t = materials[i, recipe["writer"]]["answer"]
        fields = gate(tasks[i], t)
        details = dict(
            gate=fields,
            reading=diagnostic(assignment(tasks[i]), t, text, fields["fields"]),
        )
    elif kind == "single":
        c = cards()[i]
        details = dict(reading=diagnostic(c["case"], c["texts"][recipe["arm"]], text))
    elif stage == "refine":
        if kind in ("facts", "posture"):
            target = (
                [split.expected(i, recipe["condition"])]
                if kind == "facts"
                else [split.expected(i, "given"), "缺"]
            )
            details = dict(
                target=target, observed=split.parse(text, kind, recipe.get("flip", 0))
            )
        else:
            _, ts, t = split.packet(i, kind)
            details = dict(target=t, judgment=parse_pair(text, ts, recipe["flip"]))
    elif stage == "probe":
        d = candidates()[key]
        details = dict(
            references=reference()[key],
            numbers=d["probe"],
            candidate=list(d["candidates"]),
            judgment=parse_claim(text, d["candidates"]),
        )
    else:
        flip = recipe["flip"]
        arm = recipe["arm"]
        if stage == "panel":
            _, ts, t = effect(i, kind)
            v, num, rule = parse_effect(text, ts, flip, arm, problems()[i])
            gold = t["target"]
            details.update(
                actual=[show(q) for q in t["after"]],
                returned=[show(q) for q in num] if num else None,
                by_rule=rule,
            )
        elif stage == "audit":
            _, ts, t = path_packet(i, kind)
            v, p = path_parse(text, ts, flip, arm)
            gold = t["target"]
            details.update(reference=t, reported=p)
        else:
            need(stage in ("contrast", "transfer"), "任务类型")
            _, ts, gold = (pair if stage == "contrast" else evidence)(i, kind)
            v = parse_pair(text, ts, flip)
        names = ["第一稿", "第二稿", "判平", "存疑", "格式或传输无效"]
        details.update(
            first_shown=names[flip],
            target=names[gold],
            choice=names[v["vote"]],
            judgment=v,
            single_hit=v["vote"] == gold,
            note="稿件按题库身份还原。本次选对不代表双序均正确。",
        )
    r = dict(
        stage=stage,
        key=key,
        model=MODELS[model],
        prompt_sha=receipt(recipe),
        saved=raw["answer"] is not None,
        evaluation=details,
        errors=raw["errors"],
    )
    if full:
        r.update(system=SYSTEM, recipe=recipe, response=raw["answer"])
    return r


def main():
    cli = ArgumentParser(
        description="从计划和记录重建指定请求。使用 --full 显示完整输入、原答与元数据。"
    )
    cli.add_argument("stage", choices=STAGES)
    cli.add_argument("model", choices=MODELS)
    cli.add_argument("key")
    cli.add_argument("--full", action="store_true")
    a = cli.parse_args()
    sys.stdout.buffer.write(pack(inspect_sample(a.stage, a.model, a.key, a.full)))


if __name__ == "__main__":
    main()
