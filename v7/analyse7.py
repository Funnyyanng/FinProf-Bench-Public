"""Offline rebuild of every table used by the 7.0 report. See also v6/analysis6.py."""

import argparse
from pathlib import Path
from base7 import HERE, V6, require, digest, load, pack, sheet
from design7 import (
    F,
    H,
    writer,
    manuscript,
    insertion,
    wording,
    limit_word,
    NEGATE,
    SHIFT,
)
from evidence7 import inspect
from legacy7 import compute_legacy
from trials7 import decode, resolve, totals, states_summary
from standalone7 import standalone
from diagnostics7 import extras, reasons
from probe7 import analyse
from options7 import inspect_modes
from arithmetic7 import natural


def data_map():
    rows = []
    for i, d in F.items():
        rows.append(
            dict(
                id=i,
                writer=writer(i),
                article=digest(manuscript(i)),
                formula=d["expr"],
                op=d["relation"],
                target=d["target"],
                edge=d["edge"],
                expected=limit_word(d),
                kind="cutoff" if i in SHIFT else "equality",
                good=insertion(i, False),
                other=insertion(i, True),
            )
        )
    for i, d in H.items():
        rows.append(
            dict(
                id=i,
                writer="project",
                article="",
                formula=d["expr"],
                op=d["relation"],
                target=d["target"],
                edge=d["edge"],
                expected=limit_word(d),
                kind="complement" if i in NEGATE else "direct",
                good=wording(d, False, i in NEGATE),
                other=wording(d, True, i in NEGATE),
            )
        )
    return rows


def sources():
    r = load(V6 / "reports.json")
    use = [s for s in r if s["role"][:1] in ("X", "Y") and len(s["role"]) == 3]
    y = [s for s in use if s["role"].startswith("Y")]
    return dict(
        total=len(r),
        pages=sum(x["pages"] for x in r),
        issuers=len(set(s["issuer"] for s in r)),
        pages_checked=sum(bool(x["anchors"]) for x in r),
        urls=sum(bool(s["url"]) for s in r),
        used=len(use),
        authors=len(set(s["issuer"] for s in use)),
        Ydomains=len(set(s["role"][1] for s in y)),
    )


def build(root=HERE):
    raw, meta, billing = inspect(root)
    old, groups, quotes, choices = compute_legacy()
    t, s, z = decode(raw)
    pairs = resolve(t)
    by, extra, goals, fit = totals(pairs)
    single, relation = standalone(s, pairs)
    checks, route, stress, simple = extras(pairs, t, s)
    checks["reason_audit"], explanations = reasons(s)
    probe, probe_rows = analyse(root, raw)
    fixed_meta = load(V6 / "results/summary.json")["meta"]
    meta.update(
        primary_probe_micro=meta["upper_micro"] + probe["micro"],
        old_raw=sum(fixed_meta["finish"].values()),
    )
    meta.update(
        through_probe_micro=meta["primary_probe_micro"] + old["prior_micro"],
        through_probe_outputs=meta["saved"] + probe["saved"] + meta["old_raw"],
    )
    require(
        meta["through_probe_micro"] <= 10_000_000
        and meta["primary_probe_micro"] <= 1_380_000,
        "budget through first probe",
    )
    settings, setting_rows = inspect_modes(
        root, old["prior_micro"], meta["primary_probe_micro"]
    )
    meta["new_recorded_micro"] = meta["primary_probe_micro"] + settings["settled"]
    meta["all_saved_answers"] = meta["through_probe_outputs"] + settings["saved"]
    meta["slot_valid"] = dict(
        pair=sum(r["vote"] != "X" for r in t.values()),
        state=sum(r["vote"] != "X" for r in z),
        solo=sum(r["valid"] for r in s.values()),
    )
    native, supp = natural()
    summary = dict(
        natural=native,
        meta=meta,
        sources=sources(),
        legacy=old,
        primary=by,
        baseline=extra,
        goals=goals,
        state=states_summary(z),
        solo=single,
        post=checks,
        probe=probe,
        options=settings,
    )
    tables = {
        **supp,
        "source_groups": groups,
        "source_quotes": quotes,
        "source_contrasts": choices,
        "conditions": data_map(),
        "trials": list(t.values()),
        "pairs": pairs,
        "independent": list(s.values()),
        "comparisons": relation,
        "goal": fit,
        "states": z,
        "routing": route,
        "reasons": explanations,
        "stress": stress,
        "shortcuts": simple,
        "probe": probe_rows,
        "cost": billing,
        "options": setting_rows,
    }
    return {
        "summary.json": pack(summary),
        **{k + ".csv": sheet(r) for k, r in tables.items()},
    }


def verify(out, write=False, root=HERE):
    bundle = build(root)
    if write:
        out.mkdir(parents=True, exist_ok=True)
    for name, data in bundle.items():
        if write:
            (out / name).write_bytes(data)
        require((out / name).read_bytes() == data, "results differ " + name)
    print("PASS rebuilt summary and", len(bundle) - 1, "CSV files")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--out", type=Path, default=HERE / "results")
    parser.add_argument("--source", type=Path, default=HERE)
    args = parser.parse_args()
    verify(args.out, args.write, args.source)
