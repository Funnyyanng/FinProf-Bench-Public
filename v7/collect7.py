"""Explicit live collection into a separate directory. Offline verification never calls send()."""

import argparse
import concurrent.futures as futures
from datetime import datetime, timezone
import json
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path
from base7 import HERE, ROOT, V6, MODELS, SYSTEM, digest, pack, unpack, require, load
from design7 import F, writer, jobs, validate, shuffle

LIMIT = 1380000
RATES = {
    "ds": (30, 90),
    "q35": (4, 32),
}  # tenths of CNY per million, peak/no cache, input <128k


def micro(m, n, k):
    a, b = RATES[m]
    return (a * n + b * k + 9) // 10


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def hprompt(job):
    return digest(SYSTEM + "\n" + job["content"])


def planned(batch, m):
    # The matching trials are scheduled across arms; expensive paired reports come last for ds.
    seq = shuffle(batch, "order." + m)
    return sorted(seq, key=lambda k: batch[k]["arm"] == "whole") if m == "ds" else seq


def record():
    validate()
    source = [
        HERE / p
        for p in [
            "base7.py",
            "design7.py",
            "collect7.py",
            "judging.py",
            "protocol.md",
            "data/finance.psv",
            "data/notes.psv",
            "data/insertions.psv",
        ]
    ]
    source += [ROOT / "v5" / p for p in ["agent.yaml", "system.md"]] + [
        V6 / p for p in ["source.psv", "fresh.psv", "levels.psv"]
    ]
    source += [V6 / "raw/write" / writer(i) / (i + ".json") for i in F]
    j = jobs()
    return dict(
        files={str(p.relative_to(ROOT)): digest(p.read_bytes()) for p in source},
        models=MODELS,
        schedule={m: planned(j, m) for m in MODELS},
        prompts={
            k: dict(sha=hprompt(v), bound=v["bound"], arm=v["arm"])
            for k, v in j.items()
        },
    )


def frozen():
    saved = load(HERE / "design.lock.json")
    require(record() == saved["plan"], "design drift")
    return saved


def ledger_count(entries):
    remaining = {}
    for r in entries:
        ref = r["ref"]
        require(type(r["micro"]) is int and r["micro"] >= 0, "cost")
        if r["kind"] == "reserve":
            require(ref not in remaining, "reused request")
        else:
            prior = remaining[ref]
            require(
                r["kind"] == "settled"
                and prior["kind"] == "reserve"
                and prior["key"] == r["key"]
                and r["micro"] <= prior["micro"],
                "ledger",
            )
        remaining[ref] = r
        require(sum(x["micro"] for x in remaining.values()) <= LIMIT, "cost cap")
    return remaining


def charge(root, kind, ref, key, amount):
    import fcntl

    with (root / "cost.ndjson").open("a+", encoding="utf8") as file:
        fcntl.flock(file, fcntl.LOCK_EX)
        file.seek(0)
        entries = [unpack(s) for s in file]
        event = dict(at=now(), kind=kind, ref=ref, key=key, micro=amount)
        ledger_count(entries + [event])
        file.write(json.dumps(event, sort_keys=True) + "\n")
        file.flush()


class RefuseRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def send(root, m, key, job, ref):
    prompt = job["content"]
    details = dict(usage={}, finish="completed", max_tokens=None)
    if m == "km":
        with tempfile.TemporaryDirectory() as temp:
            d = Path(temp)
            for p in ["agent.yaml", "system.md"]:
                (d / p).write_bytes((ROOT / "v5" / p).read_bytes())
            (d / "skills").mkdir()
            cmd = [
                "kimi",
                "--quiet",
                "--thinking",
                "--agent-file",
                "agent.yaml",
                "--skills-dir",
                "skills",
                "-m",
                MODELS[m],
                "--max-steps-per-turn",
                "1",
                "--max-retries-per-step",
                "1",
                "-p",
                prompt,
            ]
            result = subprocess.run(
                cmd,
                cwd=d,
                timeout=390,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            if result.returncode:
                raise RuntimeError("cli")
            text = result.stdout.decode()
            if not text.strip() or text.startswith("Error code:"):
                raise RuntimeError("service")
    else:
        token = (
            (Path.home() / ".config/finprof/siliconflow.key")
            .read_text(encoding="utf-8-sig")
            .strip()
        )
        require(re.fullmatch(r"[-A-Za-z0-9_.=]{20,150}", token), "invalid credential")
        bound = job["bound"]
        n = len((SYSTEM + prompt).encode()) + 512
        require(n < 128000 and bound >= 1, "input length")
        params = dict(
            model=MODELS[m],
            messages=[
                dict(role="system", content=SYSTEM),
                dict(role="user", content=prompt),
            ],
            max_tokens=bound,
            temperature=0,
            stream=False,
            enable_thinking=False,
        )
        req = urllib.request.Request(
            "https://api.siliconflow.cn/v1/chat/completions",
            data=pack(params),
            headers={
                "Authorization": "Bearer " + token,
                "Content-Type": "application/json",
            },
        )
        charge(root, "reserve", ref, key, micro(m, n, bound))
        with urllib.request.build_opener(RefuseRedirect()).open(req, timeout=180) as f:
            res = json.load(f)
        usage = {
            u: int(res["usage"][u]) for u in ("prompt_tokens", "completion_tokens")
        }
        charge(
            root,
            "settled",
            ref,
            key,
            micro(m, usage["prompt_tokens"], usage["completion_tokens"]),
        )
        part = res["choices"][0]
        text = part["message"]["content"] or ""
        require(token not in text, "private data")
        details.update(usage=usage, finish=part["finish_reason"], max_tokens=bound)
    return dict(answer=text.strip(), **details)


def collect(out, m, workers, stages):
    import fcntl

    plan = frozen()["plan"]
    d = out.resolve()
    require(
        d != ROOT and ROOT not in d.parents and 1 <= workers <= 8,
        "Use separate destination, 1-8 workers",
    )
    jobs7 = jobs()
    (d / "raw" / m).mkdir(parents=True, exist_ok=True)
    (d / "attempts" / m).mkdir(parents=True, exist_ok=True)
    (d / ".locks").mkdir(exist_ok=True)

    def worker(k):
        key = m + "/" + k
        q = jobs7[k]
        p = d / "raw" / (key + ".json")
        with (d / ".locks" / (m + k)).open("a") as reserve:
            fcntl.flock(reserve, fcntl.LOCK_EX)
            if p.exists():
                require(load(p)["sha"] == hprompt(q), k)
                return True
            if stages and q["arm"] not in stages:
                return True
            for t in range(2):
                ref = uuid.uuid4().hex[:16]
                start = now()
                try:
                    ans = send(d, m, key, q, ref)
                except Exception as exc:
                    if isinstance(exc, ValueError):
                        raise
                    code = getattr(exc, "code", 0)
                    fault = dict(
                        key=key,
                        start=start,
                        end=now(),
                        ref=ref,
                        error=type(exc).__name__,
                        status=code,
                    )
                    with (d / "attempts" / m / (k + "-" + ref + ".json")).open(
                        "xb"
                    ) as h:
                        h.write(pack(fault))
                    print(key, "transport", type(exc).__name__, code, flush=True)
                    if code in (400, 401, 402, 403, 404):
                        raise RuntimeError("service unavailable") from None
                    if t == 1:
                        return False
                    time.sleep(18)
                else:
                    with p.open("xb") as h:
                        h.write(
                            pack(
                                dict(
                                    key=key,
                                    model=MODELS[m],
                                    start=start,
                                    end=now(),
                                    ref=ref,
                                    sha=hprompt(q),
                                    **ans,
                                )
                            )
                        )
                    print(key, len(ans["answer"]), ans["finish"], flush=True)
                    return True

    with futures.ThreadPoolExecutor(workers) as pool:
        answers = list(pool.map(worker, plan["schedule"][m]))
        print(m, "transport failures", answers.count(False))


if __name__ == "__main__":
    if sys.argv[1:] == ["--freeze"]:
        with (HERE / "design.lock.json").open("xb") as f:
            f.write(pack(dict(timestamp=now(), plan=record())))
    elif sys.argv[1:]:
        arg = argparse.ArgumentParser()
        arg.add_argument("--live", action="store_true", required=True)
        arg.add_argument("out", type=Path)
        arg.add_argument("model", choices=MODELS)
        arg.add_argument("workers", type=int)
        arg.add_argument("stages", nargs="*")
        args = arg.parse_args()
        collect(args.out, args.model, args.workers, args.stages)
    print(frozen()["timestamp"], len(jobs()), "prompts per model")
