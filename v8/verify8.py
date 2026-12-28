"""One command to verify the final, frozen release. This entry point has no collection mode."""

import sys


def offline(event, args):
    # This is an accidental-use guard for this invocation, not a sandbox for untrusted code.
    if event.startswith(("socket.", "subprocess.")) or event in (
        "os.system",
        "os.posix_spawn",
        "os.exec",
        "os.fork",
        "os.spawn",
    ):
        raise RuntimeError("离线复核禁止访问网络或启动外部程序")
    if event == "open" and args:
        path = str(args[0]).lower().replace("\\", "/")
        if path.endswith((".key", "/.env")) or "/.config/finprof/" in path:
            raise RuntimeError("离线复核禁止读取本机凭据")


def preflight():
    from core8 import need, sha, read
    from release8 import SEAL, ROOT, file_bytes

    need(SEAL.is_file() and not SEAL.is_symlink(), "未找到 8.0 封存清单")
    data = read(SEAL)
    need(data["version"] == "8.0" and type(data["files"]) is dict, "清单版本")
    for key, h in data["files"].items():
        need(
            key.startswith(("v6/", "v8/")) and sha(file_bytes(ROOT, key)) == h,
            "文件缺失或变化 " + key,
        )
    return len(data["files"])


def run():
    import unittest
    import analyse8, crosscheck8, release8, test8
    from core8 import OUT, need

    print("FinProf-Bench 8.0  |  Python", sys.version.split()[0], " |  离线复核")
    count = preflight()
    print("文件指纹", count, "项")
    a = analyse8.Archive()
    s, t = analyse8.build(a)
    analyse8.compare(OUT, analyse8.encode(s, t))
    c = s["collection"]
    print(
        "输入",
        c["planned"],
        "项，已存档",
        c["saved"],
        "项，最终未回",
        c["missing"],
        "项",
    )
    print("逐字节重建", len(t), "张 CSV 与 2 份 JSON")
    crosscheck8.run()
    release8.check_bindings(a)
    need(release8.verify_manifest(s, t) == count, "清单不等")
    print("封存材料、报告、两个交互页、两套盲评材料及示例核对通过")
    suite = unittest.defaultTestLoader.loadTestsFromModule(test8)
    result = unittest.TextTestRunner(stream=sys.stdout, verbosity=1).run(suite)
    need(
        result.wasSuccessful() and not result.skipped and result.testsRun >= 130,
        "回归测试失败或数量不足",
    )
    print("PASS  |  FinProf-Bench 8.0")
    return result.testsRun


def main():
    sys.dont_write_bytecode = True
    sys.addaudithook(offline)
    try:
        if len(sys.argv) > 1:
            raise ValueError(
                "复核命令不需要参数。请在 code/ 中运行 python3 -B verify.py"
            )
        run()
    except (
        ValueError,
        RuntimeError,
        OSError,
        KeyError,
        TypeError,
        IndexError,
        AssertionError,
    ) as e:
        print("FAIL  |  " + str(e), file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
