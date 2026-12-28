"""Connect the supplemental study to the unchanged A–F collector at the module dispatch only."""

from contextlib import contextmanager
from pathlib import Path
import argparse
import time
import collect8
import refine8


@contextmanager
def supplemental():
    # Process local. This context is installed once, before starting collector threads.
    original = collect8.module

    def dispatch(name):
        return refine8 if name == "refine" else original(name)

    collect8.module = dispatch
    try:
        yield
    finally:
        collect8.module = original


def saved(stage):
    if stage == "refine":
        with supplemental():
            return collect8.saved(stage)
    return collect8.saved(stage)


def main():
    p = argparse.ArgumentParser(description="只用于 G 组，调用 A 至 F 的原始采集流程")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--freeze", action="store_true")
    g.add_argument("--live", choices=("q", "g"))
    p.add_argument("--out", type=Path)
    a = p.parse_args()
    with supplemental():
        if a.freeze:
            return collect8.freeze("refine")
        if not a.out:
            p.error("请指定保存目录")
        pace = collect8.Pace.wait

        def wait(self, n):
            pace(self, n)
            time.sleep(8)

        collect8.Pace.wait = wait
        try:
            collect8.collect("refine", a.live, a.out, 1)
        finally:
            collect8.Pace.wait = pace


if __name__ == "__main__":
    main()
