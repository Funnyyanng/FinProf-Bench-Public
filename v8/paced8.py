"""Optional extra spacing for the smaller study while other calls are in progress."""

import argparse
import time
from pathlib import Path
import collect8


def main():
    ap = argparse.ArgumentParser(description="C 组单线程，并在原有频控上额外间隔 7 秒")
    ap.add_argument("--live", required=True, choices=["q", "g"])
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()
    previous = collect8.Pace.wait

    def spaced(self, n):
        previous(self, n)
        time.sleep(7)

    collect8.Pace.wait = spaced
    try:
        collect8.collect("transfer", a.live, a.out, 1)
    finally:
        collect8.Pace.wait = previous


if __name__ == "__main__":
    main()
