"""Sequential opt-in continuation after quota response. A rejected request still holds its original reserve."""

from reserve6 import *
import urllib.error
from collect import call
from datetime import datetime, timezone


def run(root):
    check(root != X and X not in root.parents, "archive")
    check(register() == (X / "reserve6.lock.json").read_bytes(), "amendment")
    for a, i, s, l in jobs("qw") + [(a, i, None, 1000) for a, i in matrix("ge")]:
        f = root / rawfile("qw", a, i)
        if f.exists():
            continue
        if not s:
            while not all((root / rawfile(w, "write", i)).exists() for w in authors(i)):
                time.sleep(5)
            s = prompt6(i, a, root)
            h = digest(SYSTEM + "\n" + s)
            path = root / "prompts" / a / (i + ".sha")
            path.parent.mkdir(parents=True, exist_ok=True)
            try:
                with path.open("x") as tmp:
                    tmp.write(h)
            except FileExistsError:
                check(path.read_text() == h, "review drift")
        tag = "qw/" + a + "/" + i
        for j in range(3):
            t = datetime.now(timezone.utc).isoformat(timespec="seconds")
            try:
                r = call(root, "qw", s, l, tag, 5200000)
                f.parent.mkdir(parents=True, exist_ok=True)
                with f.open("xb") as out:
                    out.write(
                        pack(
                            dict(
                                start=t,
                                end=datetime.now(timezone.utc).isoformat(
                                    timespec="seconds"
                                ),
                                **r,
                            )
                        )
                    )
                print(tag, len(r["answer"]), flush=True)
                break
            except urllib.error.HTTPError as ex:
                print(tag, ex.code, flush=True)
                if j == 2 or ex.code != 429:
                    raise
                time.sleep((j + 1) * 35)


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve())
