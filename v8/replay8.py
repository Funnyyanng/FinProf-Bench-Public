"""Load only a sealed experiment. An absent key remains an observation, never gets regenerated."""

from collections import Counter
from collect8 import receipt, lockfile
from extend8 import saved
from core8 import ROOT, RAW, MODELS, need, sha
from stats8 import groups

STAGES = ("field", "contrast", "transfer", "probe", "panel", "audit", "refine")


class Archive:
    def __init__(self, stages=STAGES):
        self.plans = {}
        self.answers = {}
        self.calls = []
        self.faults = []
        self.meta = {}
        for stage in stages:
            self.load(stage)

    def load(self, stage):
        jobs, expected, obs, attempts = saved(stage)
        self.plans[stage] = jobs
        self.answers[stage] = obs
        self.faults.extend(dict(stage=stage, **f) for f in attempts)
        tries = groups(attempts, "model", "key")
        allcalls = []
        for m, key in sorted(expected):
            z = obs.get((m, key))
            n = len(tries[MODELS[m], key])
            need(n + int(bool(z)) <= 2, "超出传输重试次数")
            p = RAW / stage / m / (key + ".json")
            q = jobs[key]
            s = dict(
                stage=stage,
                key=key,
                model=m,
                id=q["id"],
                kind=q["kind"],
                request_sha=receipt(q),
                failures=n,
                saved=bool(z),
                file=p.relative_to(ROOT).as_posix() if z else "",
                status="failed" if n else "unsent",
                prompt_tokens=None,
                completion_tokens=None,
                answer_sha="",
                start="",
                end="",
            )
            if z:
                s.update(
                    status=z["finish"],
                    answer_sha=z["answer_sha"],
                    start=z["start"],
                    end=z["end"],
                    prompt_tokens=z["usage"].get("prompt_tokens"),
                    completion_tokens=z["usage"].get("completion_tokens"),
                )
            allcalls.append(s)
        self.calls.extend(allcalls)
        self.meta[stage] = dict(
            lock=sha(lockfile(stage)),
            planned=len(expected),
            saved=len(obs),
            attempt_errors=len(attempts),
            bymodel={
                m: dict(
                    planned=len(g),
                    saved=sum(x["saved"] for x in g),
                    failures=sum(x["failures"] for x in g),
                    prompt_tokens=sum(x["prompt_tokens"] or 0 for x in g)
                    if m != "k"
                    else None,
                    completion_tokens=sum(x["completion_tokens"] or 0 for x in g)
                    if m != "k"
                    else None,
                    finish=dict(Counter(x["status"] for x in g)),
                )
                for m, g in groups(allcalls, "model").items()
            },
        )

    def records(self, stage):
        for key, q in self.plans[stage].items():
            for m in q["models"]:
                v = self.answers[stage].get((m, key))
                yield key, q, m, v

    def complete(self):
        for stage in self.plans:
            need(not list((RAW / stage).glob(".writing-*")), "仍在采集 " + stage)
        need(
            all(x["saved"] or x["failures"] == 2 for x in self.calls),
            "尚有未处理的请求。服务不可用时需另做缺失记录。",
        )


def trace(stage, m, key):
    jobs, expected, obs, attempts = saved(stage)
    need((m, key) in expected, "该任务不在计划中")
    return dict(
        stage=stage,
        recipe=jobs[key],
        endpoint=MODELS[m],
        answer=obs.get((m, key)),
        errors=[x for x in attempts if x["model"] == MODELS[m] and x["key"] == key],
    )
