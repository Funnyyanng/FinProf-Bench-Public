"""One offline entry for the research distribution. All computations use local files."""

import argparse, sys
from pathlib import Path
from core import need, pack, sheet, sha
from dataset import data, historical
import suite, book, worked
import experiments, adversarial, conditions, reader, history, analysis, audit


def offline(event, args):
    if event.startswith(
        (
            "socket.connect",
            "socket.getaddrinfo",
            "socket.sendto",
            "socket.bind",
            "subprocess.",
            "os.system",
            "os.exec",
            "os.posix_spawn",
        )
    ):
        raise RuntimeError("离线复算不允许联网或启动外部程序")


def build():
    main, t = experiments.run()
    main["controlled"], more = adversarial.run()
    t.update(more)
    main["history"] = history.run()
    main["diagnostic"], extra = analysis.paired(t)
    main["opening"] = analysis.motivating_case()
    t.update(extra)
    main["source"] = data("provenance.json")["release"]
    cases = conditions.examples()
    html = reader.display_sheet(t, cases)
    need(
        sha(html) == "c1461405819b382c6c997acc7cea152b4362c6ff8971dc9dcc8c0ceb6bc333c9",
        "对照页与原封存不符",
    )
    files = {k + ".csv": sheet(v) for k, v in t.items()}
    files.update(
        {
            "summary.json": pack(main),
            "examples.json": pack(cases),
            "评审对照.html": html,
        }
    )
    files.update(suite.artifacts())
    files["基准题本.html"] = book.build()
    files.update(worked.artifacts())
    return main, files


def rebuild(dest):
    path = Path(dest)
    need(not path.exists() and not path.is_symlink(), "请指定一个尚不存在的目录")
    result, files = build()
    path.mkdir(parents=True, exist_ok=False)
    for k, v in files.items():
        with (path / k).open("xb") as f:
            f.write(v)
    print(f"{len(files)} 份结果已写入 {path}")
    overview(result)


def overview(s):
    x = s["sample"]
    print(
        f"FinProf-Bench | {len(x['topics'])} 类题材 · {x['n_tasks']} 项委托 · 8 个维度 · 24 项判据"
    )
    print(
        f"历史样本 | {x['total']} 篇中 {x['head']} 篇通过主字段筛选，{x['pairs']} 对进入同题比较"
    )
    print(
        "查看委托与依据请打开 results/基准题本.html。打开 results/评分示例.html 可核查两份示例评分。"
    )
    print("独立金融专家正式回收 0 份。换序一致性不能衡量专家认可程度。")


def demo(i):
    need(i in historical(), "请选择入组委托，例如 XC2、XU2、PD1")
    x = historical()[i]
    print(i, x["case"]["question"], *x["case"]["sources"], sep="\n")
    _, t = experiments.run()
    for r in t["judgments"]:
        if r["method"] == "astra" and r["id"] == i:
            print(r["axis"], r["first"], r["second"], "→", r["decision"], r["reason"])
    for r in t["positions"]:
        if r["method"] == "astra" and r["id"] == i:
            print(
                ["正序（一为左稿）", "倒序（一为右稿）"][r["order"]],
                r["depth_reason"],
                r["quality_reason"],
                sep="\n",
            )
    for r in t["quotes"]:
        if r["id"] == i and r["error"]:
            print("重大错误标记", r["side"], r["error"], r["error_text"])
    print("全文与行号   results/评审对照.html#pair-" + i)


def main():
    sys.addaudithook(offline)
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="mode", required=True)
    sub.add_parser("summary", help="离线重算总览")
    sub.add_parser("rebuild", help="另存结果").add_argument("directory", type=Path)
    sub.add_parser("demo", help="查看一对双序意见").add_argument(
        "id", nargs="?", default="XC2"
    )
    a = sub.add_parser("audit", help="限定字段复核，题号 - 表示无参考")
    a.add_argument("id")
    a.add_argument("text", type=Path)
    q = p.parse_args()
    if q.mode == "summary":
        overview(build()[0])
    elif q.mode == "rebuild":
        rebuild(q.directory)
    elif q.mode == "demo":
        demo(q.id)
    else:
        need(
            q.text.is_file() and q.text.stat().st_size <= 400000,
            "请输入不超过 400 KB 的 UTF-8 纯文本",
        )
        print(
            pack(audit.inspect(q.id, q.text.read_text(encoding="utf-8-sig"))).decode(),
            end="",
        )


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as error:
        sys.exit(str(error))
