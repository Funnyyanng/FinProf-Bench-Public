"""Generate standalone resources with no remote dependencies. All manuscript text is inert."""

import json
import base64
import hashlib
from core8 import V, need

UI = V / "ui"


def encode(obj):
    return (
        json.dumps(
            obj,
            ensure_ascii=False,
            allow_nan=False,
            separators=(",", ":"),
            sort_keys=True,
        )
        .replace("&", r"\u0026")
        .replace("<", r"\u003c")
        .replace(">", r"\u003e")
    )


def html(app, obj):
    titles = {
        "blind": "研究报告独立盲评",
        "explore": "金融研究深度核查",
        "reader": "研报深度评阅工作页",
    }
    need(app in titles, "页面名")

    def src(n):
        return (UI / n).read_text(encoding="utf-8")

    js = '"use strict";\n' + src("common.js") + "\n" + src(app + ".js")
    digest = base64.b64encode(hashlib.sha256(js.encode()).digest()).decode()
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; base-uri 'none'; connect-src 'none'; form-action 'none'; style-src 'unsafe-inline'; script-src 'sha256-{digest}'">
<title>{titles[app]} · FinProf-Bench 8.0</title>
<style>{src("common.css")}</style>
</head>
<body><main id="root"><noscript>本页依赖本地脚本。禁用时请直接查阅随附文字材料和数据表。</noscript></main>
<script type="application/json" id="records">{encode(obj)}</script>
<script>{js}</script>
</body></html>
""".encode()
