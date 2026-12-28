"""Look up a main-study request locally. No model or online service is required."""

import argparse
from base7 import HERE, SYSTEM, MODELS, load, require, pack, table, digest
from design7 import jobs
from collect7 import frozen, hprompt


def trace(model, key, detail=False):
    require(model in MODELS, "unknown reviewer")
    plan = frozen()["plan"]
    task = jobs().get(key)
    require(task is not None, "unknown key")
    source = HERE / "raw" / model / (key + ".json")
    capture = load(source)
    require(
        capture["key"] == model + "/" + key
        and capture["model"] == MODELS[model]
        and capture["sha"] == hprompt(task) == plan["prompts"][key]["sha"],
        "prompt or record mismatch",
    )
    arm = task["arm"]
    filename = {"solo": "independent", "state": "states"}.get(arm, "trials") + ".csv"
    records = [
        r
        for r in table(HERE / "results" / filename)
        if r["model"] == model and r["key"] == key
    ]
    require(len(records) == (5 if arm in ("state", "brief") else 1), "slot count")
    result = {
        "原始记录": source.relative_to(HERE).as_posix(),
        "记录摘要": digest(source.read_bytes()),
        "提示摘要": capture["sha"],
        "配置": capture["model"],
        "任务": arm,
        "输出终止": capture["finish"],
        "原答": capture["answer"],
        "解析表": "results/" + filename,
        "表中记录": records,
    }
    if detail:
        result["系统提示"] = SYSTEM
        result["用户提示"] = task["content"]
    return result


def main():
    parser = argparse.ArgumentParser(description="核对一条主试回答、原始提示与逐项解析")
    parser.add_argument("model", choices=MODELS)
    parser.add_argument("key", help="主试编号，例如 f190、p191 或 h000")
    parser.add_argument("--full", action="store_true", help="同时输出完整提示")
    args = parser.parse_args()
    try:
        print(pack(trace(args.model, args.key, args.full)).decode("utf8"))
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
