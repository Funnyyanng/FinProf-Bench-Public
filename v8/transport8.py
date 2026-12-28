"""Optional inference, only used with explicit --live. No function here runs on import."""

import json
import re
import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path
from core8 import MODELS, need, utc, sha
from rubric8 import SYSTEM

PRICE = "https://www.siliconflow.cn/pricing"
SERVICE = "https://api.siliconflow.cn/v1/chat/completions"


class DenyRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kw):
        return None


def zero_status(html, model):
    data = html.replace('\\"', '"')
    name = MODELS[model]
    pos = data.find('"modelName":"' + name + '"')
    start = data.rfind('{"mf":', 0, pos)
    end = data.find('{"mf":', pos)
    need(0 <= start < pos < end and end - start < 50000, "不能确定计价条目")
    block = data[start:end]
    bills = json.JSONDecoder().raw_decode(block.split('"pricing":', 1)[1])[0]
    rates = {i["specification"]: str(i["price"]) for i in bills}
    need(
        rates == {"completion": "0", "prompt": "0"}
        and len(bills) == 2
        and '"status":"normal"' in block
        and '"inputPrice":"0"' in block
        and name in ("Qwen/Qwen3-8B", "THUDM/GLM-4-9B-0414"),
        "非零或未知价格",
    )
    return dict(
        model=name, url=PRICE, observed=utc(), rates=rates, source_sha=sha(html)
    )


def confirm(model):
    if model == "k":
        version = subprocess.run(
            ["kimi", "--version"],
            capture_output=True,
            text=True,
            check=True,
            timeout=12,
        ).stdout.strip()
        need(re.fullmatch(r"kimi, version [0-9.]+", version), "模型客户端版本")
        return dict(model=MODELS[model], observed=utc(), client=version)
    with urllib.request.build_opener(DenyRedirect()).open(PRICE, timeout=45) as r:
        return zero_status(r.read().decode(), model)


def payload(m, text, limit):
    need(m in ("q", "g"), "仅限已核对的模型")
    body = dict(
        model=MODELS[m],
        messages=[dict(role="system", content=SYSTEM), dict(role="user", content=text)],
        stream=False,
        max_tokens=limit,
        temperature=0,
    )
    if m == "q":
        body["enable_thinking"] = False
    return body


def sf_call(m, text, limit):
    info = payload(m, text, limit)
    key = (
        (Path.home() / ".config/finprof/siliconflow.key")
        .read_text(encoding="utf-8-sig")
        .strip()
    )
    need(re.fullmatch("[-A-Za-z0-9_.=]{20,150}", key), "凭据格式")
    req = urllib.request.Request(
        SERVICE,
        data=json.dumps(info, ensure_ascii=False).encode("utf8"),
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + key},
    )
    with urllib.request.build_opener(DenyRedirect()).open(req, timeout=150) as fp:
        data = json.load(fp)
    c = data["choices"][0]
    answer = c["message"].get("content") or ""
    usage = {
        k: data["usage"][k]
        for k in ("completion_tokens", "prompt_tokens", "total_tokens")
    }
    need(
        type(answer) is str and all(type(v) is int and v >= 0 for v in usage.values()),
        "响应类型",
    )
    return dict(
        answer=answer,
        finish=c["finish_reason"],
        usage=usage,
        reported=data.get("model", ""),
    )


def km_call(text):
    with tempfile.TemporaryDirectory(prefix="fp8-") as name:
        d = Path(name)
        (d / "system.md").write_bytes((SYSTEM + "\n").encode())
        (d / "config.yaml").write_bytes(
            b'version: 1\nagent:\n  name: ""\n  system_prompt_path: ./system.md\n  tools: []\n'
        )
        (d / "skills").mkdir()
        command = [
            "kimi",
            "--quiet",
            "--thinking",
            "--agent-file",
            "config.yaml",
            "--skills-dir",
            "skills",
            "-m",
            MODELS["k"],
            "--max-steps-per-turn",
            "1",
            "--max-retries-per-step",
            "1",
            "-p",
            text,
        ]
        q = subprocess.run(
            command,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=390,
            cwd=d,
        )
        if q.returncode or not q.stdout.strip() or q.stdout.startswith(b"Error code:"):
            raise RuntimeError("无回答")
        return dict(answer=q.stdout.decode(), finish="completed", reported="", usage={})


def infer(m, job):
    if m == "k":
        return km_call(job["prompt"])
    return sf_call(m, job["prompt"], job["limit"])


def check_now(m):
    for i in range(3):
        try:
            return confirm(m)
        except (OSError, TimeoutError):
            if i == 2:
                raise
            time.sleep(5)
