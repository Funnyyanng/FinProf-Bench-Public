"""A local input lock, transport receipts and deterministic replay. No automatic live calls."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import importlib
import os
from pathlib import Path
import re
import threading
import time
from core8 import V, RAW, MODELS, need, digest, keyorder, utc, pack, sha, read, fresh
from rubric8 import SYSTEM
from transport8 import check_now, infer


def module(stage):
    need(
        stage in ("field", "contrast", "transfer", "probe", "panel", "audit"),
        "未知采集阶段",
    )
    return importlib.import_module(stage + "8")


def build(stage):
    experiment = module(stage)
    jobs = experiment.jobs()
    inputs = [V / (p + "8.py") for p in ("core", "rubric", "transport", "collect")]
    prompts = {}
    for key, d in jobs.items():
        need(
            re.fullmatch("[A-Za-z0-9_-]{2,60}", key)
            and type(d["limit"]) is int
            and 1 <= d["limit"] <= 1200,
            "非法代号或上限",
        )
        need(
            d["models"]
            and set(d["models"]) <= MODELS.keys()
            and len(set(d["models"])) == len(d["models"]),
            "模型",
        )
        prompts[key] = sha(pack(d))
    order = {
        m: keyorder([k for k, x in jobs.items() if m in x["models"]], stage + "-" + m)
        for m in MODELS
    }
    return jobs, dict(
        files=digest(inputs + experiment.sources()),
        requests=prompts,
        system=sha(SYSTEM),
        models=MODELS,
        order=order,
    )


def lockfile(stage):
    return V / (stage + ".lock.json")


def freeze(stage):
    jobs, spec = build(stage)
    fresh(lockfile(stage), pack(dict(at=utc(), spec=spec)))
    print(
        "locked",
        stage,
        len(jobs),
        {k: len(v) for k, v in spec["order"].items()},
        sha(lockfile(stage)),
    )


def frozen(stage):
    payload = read(lockfile(stage))
    jobs, spec = build(stage)
    need(payload["spec"] == spec, "锁定输入、程序或请求变化 " + stage)
    return jobs, payload


def receipt(d):
    return sha(SYSTEM + "\n" + d["prompt"])


def validate(row, stage, key, m, d, stamp):
    need(
        row["key"] == key
        and row["stage"] == stage
        and row["model"] == MODELS[m]
        and row["hash"] == receipt(d),
        "回答绑定异常",
    )
    need(
        row["limit"] == (None if m == "k" else d["limit"])
        and stamp <= row["start"] <= row["end"],
        "起止时间或输出上限",
    )
    need(
        type(row["answer"]) is str and row["answer_sha"] == sha(row["answer"]),
        "原答摘要",
    )
    if m != "k":
        t = row["usage"]
        need(
            row["reported"] == MODELS[m]
            and t["prompt_tokens"] + t["completion_tokens"] == t["total_tokens"],
            "模型名或用量",
        )
        need(
            row["check"]["rates"] == {"prompt": "0", "completion": "0"}
            and row["check"]["model"] == MODELS[m],
            "费率核对",
        )
    else:
        need(
            not row["usage"] and row["check"]["client"].startswith("kimi, version"),
            "本地模型",
        )
    return row


def saved(stage):
    jobs, lock = frozen(stage)
    base = RAW / stage
    expected = {(m, k) for m, order in lock["spec"]["order"].items() for k in order}
    got = {}
    for p in sorted(base.glob("*/*.json")):
        m, k = p.parent.name, p.stem
        need(
            (m, k) in expected and (m, k) not in got and not p.is_symlink(),
            "多余记录 " + p.name,
        )
        got[m, k] = validate(read(p), stage, k, m, jobs[k], lock["at"])
    attempts = []
    for p in sorted((base / "attempts").glob("*/*.json")):
        m = p.parent.name
        a = read(p)
        need(
            (m, a["key"]) in expected
            and a["model"] == MODELS[m]
            and lock["at"] <= a["start"] <= a["end"],
            "故障记录",
        )
        attempts.append(a)
    return jobs, expected, got, attempts


class Pace:
    def __init__(self):
        self.guard = threading.Lock()
        self.entries = []

    def wait(self, amount):
        need(amount < 40000, "过长请求")
        while True:
            with self.guard:
                now = time.monotonic()
                self.entries = [(t, x) for t, x in self.entries if now - t < 61]
                if sum(x for _, x in self.entries) + amount <= 40000:
                    self.entries.append((now, amount))
                    return
                pause = max(0.1, self.entries[0][0] + 61 - now)
            time.sleep(pause)


def collect(stage, m, out, workers):
    need(1 <= workers <= (2 if m == "k" else 4), "并发数")
    jobs, lock = frozen(stage)
    order = lock["spec"]["order"][m]
    need(order, "该组无此配置")
    base = Path(out).resolve() / stage
    dest = base / m
    faults = base / "attempts" / m
    for p in (dest, faults):
        p.mkdir(parents=True, exist_ok=True)
    gate = Pace()
    stop = threading.Event()
    auth = check_now(m)
    probed = time.monotonic()
    check_lock = threading.Lock()

    def execute(key):
        nonlocal probed, auth
        d = jobs[key]
        f = dest / (key + ".json")
        if f.exists():
            validate(read(f), stage, key, m, d, lock["at"])
            return 0
        past = len(list(faults.glob(key + ".*.json")))
        for j in range(past, 2):
            if stop.is_set():
                return 0
            if j > 0:
                time.sleep(9)
            if m != "k":
                gate.wait(len(d["prompt"]) + len(SYSTEM) + d["limit"] + 80)
            if stop.is_set():
                return 0
            with check_lock:
                if m != "k" and time.monotonic() - probed >= 600:
                    auth = check_now(m)
                    probed = time.monotonic()
                rate = auth
            start = utc()
            try:
                result = infer(m, d)
            except Exception as err:
                status = getattr(err, "code", 0)
                fault = dict(
                    model=MODELS[m],
                    key=key,
                    status=status,
                    error=type(err).__name__,
                    start=start,
                    end=utc(),
                )
                fresh(faults / (key + "." + str(j) + ".json"), pack(fault))
                print("transport", key, j, fault["error"], status, flush=True)
                if (
                    isinstance(err, ValueError)
                    or status in (400, 401, 402, 403, 404)
                    or (m == "k" and j == 1)
                ):
                    stop.set()
                    raise RuntimeError("检查端点或额度后再继续") from None
                continue
            obj = dict(
                stage=stage,
                key=key,
                start=start,
                end=utc(),
                model=MODELS[m],
                limit=None if m == "k" else d["limit"],
                hash=receipt(d),
                answer_sha=sha(result["answer"]),
                check=rate,
                **result,
            )
            fresh(f, pack(obj))
            validate(obj, stage, key, m, d, lock["at"])
            return 1
        return -1

    lockname = base / (".writing-" + m)
    fd = os.open(lockname, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    try:
        with ThreadPoolExecutor(max_workers=workers) as executor:
            for pos, _ in enumerate(executor.map(execute, order), 1):
                if pos % 10 == 0 or pos == len(order):
                    print(utc(), stage, m, pos, len(order), flush=True)
    finally:
        os.close(fd)
        lockname.unlink()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(
        description="封存设计，或在明确授权后为单个端点采集到指定目录"
    )
    ap.add_argument("stage")
    opt = ap.add_mutually_exclusive_group(required=True)
    opt.add_argument("--freeze", action="store_true")
    opt.add_argument("--live", choices=MODELS)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--workers", type=int, default=1)
    a = ap.parse_args()
    if a.freeze:
        freeze(a.stage)
    else:
        if a.out is None:
            ap.error("请指定 --out")
        collect(a.stage, a.live, a.out, a.workers)
