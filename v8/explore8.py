"""Standalone teaching explorer. Exact case payloads and choices come from the offline analysis."""

import argparse
from pathlib import Path
from core8 import archive, assignment, need, MODELS, fresh, OUT, evaluate, scalar
from cards8 import pair, cards, PAIRS
from transfer8 import packet as transfer, items, provenance
from panel8 import packet as limits, problems, bounds, value_at, STATES
from audit8 import packet as drill, situations, STATES as HYP
from stats8 import groups
from rubric8 import numbered, DIMS
from effects8 import show
from offline8 import html
from compare8 import changes
from claims8 import candidates
import refine8


def pluck(r, keys):
    return {k: r[k] for k in keys.split() if k in r}


def label_source(x):
    if not x:
        return "教学构造"
    return f"{x['issuer']} · {x['id']} · PDF 第 {x['page']} 页"


def limit_detail(i, t):
    row = problems()[i]
    meta = pluck(row, "metric unit op target x y scope baseline")
    factors = []
    for tag in ("x", "y"):
        point = value_at(row, tag, "0")
        delta = value_at(row, tag, "1") - point
        for k in (row["lo"], row["hi"]):
            need(point + scalar(k) * delta == value_at(row, tag, k), "非线性约束")
        factors.append([show(point), show(delta)])
    moment = limits(i, t)[2]
    return dict(
        **meta,
        factors=factors,
        values=bounds(row, t),
        after=[show(x) for x in moment["after"]],
        changed=moment["changed"],
        prior=moment["prior"],
    )


def page_data(summary, tables):
    tasks, raw = archive()
    books = provenance()
    institutions = {d["role"]: d for d in books.values() if d["role"] in tasks}
    a = {}
    guards = {(r["id"], r["writer"]): r for r in tables["post_guard"]}
    for (i, w), records in groups(tables["natural"], "id", "writer").items():
        a[i + "-" + w] = dict(
            domain=tasks[i]["domain"],
            title=tasks[i]["brief"],
            case=assignment(tasks[i]),
            text=numbered(raw[i, w]["answer"]),
            source=label_source(institutions.get(i)),
            gate=records[0]["fields"],
            guard=guards[i, w],
            reviews=[
                pluck(
                    r,
                    "model score level vector publish verdict reasons source a_id b_id c_id a_text b_text c_text w",
                )
                for r in records
            ],
        )
    studies = {}
    for group, tab in (
        ("B", "trials"),
        ("C", "transfer_votes"),
        ("E", "panel_votes"),
        ("F", "mechanism_votes"),
    ):
        stage = {}
        records = groups(tables[tab], "id", "kind" if group in ("B", "C") else "state")
        if group == "B":
            conditions = PAIRS
            ids = cards()
        elif group == "C":
            conditions = ("given", "open")
            ids = items()
        elif group == "E":
            conditions = STATES
            ids = problems()
        else:
            conditions = HYP
            ids = situations()
        for i in ids:
            states = {}
            origin = None
            for t in conditions:
                if group == "B":
                    d, ts, target = pair(i, t)
                    item = cards()[i]
                    detail = dict(
                        **pluck(item, "expr shown proof foil test"),
                        chars=[len(s) for s in ts],
                        difference=changes(ts),
                    )
                    origin = institutions.get(i)
                elif group == "C":
                    d, ts, target = transfer(i, t)
                    item = items()[i]
                    detail = pluck(item, "expr value unit")
                    origin = books.get(item["reference"])
                elif group == "E":
                    d, ts, r = limits(i, t)
                    target = r["target"]
                    detail = limit_detail(i, t)
                else:
                    d, ts, r = drill(i, t)
                    target = r["target"]
                    detail = r
                rs = [
                    pluck(
                        row,
                        "model key arm turn flip position vote why quote line x y dead derived exact",
                    )
                    for row in records[i, t]
                ]
                states[t] = dict(
                    case=d, texts=ts, target=target, detail=detail, observed=rs
                )
            first = next(iter(states.values()))["case"]
            stage[i] = dict(
                states=states,
                title=first["question"].split(" ")[0],
                domain=first["domain"],
                source=label_source(origin),
            )
        studies[group] = stage
    extra = {}
    by_id = groups(tables["refine_cells"], "id", "state")
    answers = {(x["key"], x["model"]): x for x in tables["refine_votes"]}
    for i in [*items(), *refine8.new_items()]:
        is_new = i in refine8.new_items()
        item = refine8.new_items()[i] if is_new else items()[i]
        states = {}
        for t in refine8.STATES:
            d, ts, target = refine8.packet(i, t)
            responses = []
            for x in by_id[i, t]:
                m = x["model"]
                f, a = [answers[x[key], m] for key in ("fact_key", "stance_key")]
                responses.append(dict(**x, why=f["why"], reading=a["why"]))
            detail = dict(
                sample="追加材料" if is_new else "旧题开发复验",
                answer=refine8.expected(i, t),
                expr=item["expr"],
                counter=item.get("counter", ""),
                unit=item["unit"],
                value=item["shown" if is_new else "value"],
            )
            states[t] = dict(
                case=d, texts=ts, target=target, detail=detail, observed=responses
            )
        extra[i] = dict(
            states=states,
            title=d["question"].split(" ")[0],
            domain=d["domain"],
            source=label_source(books.get(item.get("ref", item.get("reference")))),
        )
    studies["G"] = extra
    dd = {}
    numbers = candidates()
    statements = groups(tables["claims"], "key")
    for k, r in numbers.items():
        label = label_source(institutions.get(r["id"]))
        q = r["probe"]
        dd[r["pid"] + "-" + r["author"]] = dict(
            title=q["question"],
            domain=tasks[r["id"]]["domain"],
            case=assignment(tasks[r["id"]]),
            source=label,
            q=q,
            reference=round(float(evaluate(q["expr"])), 6),
            matches=statements.get(k, []),
            text=numbered(r["text"]),
        )
    restricted = summary["D"]["sentences"]["both"]
    m = summary["B"]["main"]
    return dict(
        models=MODELS,
        dims=DIMS,
        primary=m,
        studies=dict(**studies, A=a, D=dd),
        counts=dict(
            E=summary["E"]["summary"]["compute"]["all"]["hit4"],
            F=summary["F"]["summary"]["map"]["all"]["hit4"],
            D=[restricted["tp"], restricted["tp"] + restricted["fp"]],
            A=[
                summary["robustness"]["full"]["same_b"],
                summary["robustness"]["full"]["valid"],
            ],
        ),
        slots=summary["collection"]["planned"],
    )


def render(summary, tables):
    return html("explore", page_data(summary, tables))


if __name__ == "__main__":
    import analyse8

    p = argparse.ArgumentParser(description="复算并生成全离线证据页")
    p.add_argument("file", type=Path)
    a = p.parse_args()
    s, t = analyse8.build()
    analyse8.compare(OUT, analyse8.encode(s, t))
    fresh(a.file, render(s, t))
