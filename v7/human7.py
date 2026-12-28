"""Generate two separate, empty, mirrored blind forms. No simulated answers are distributed."""

import argparse
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from base7 import digest, sheet, table, require, pack, MODELS, HERE
from design7 import paired_order, shuffle, brief_item, assignment, revision, H
from legacy7 import catalogue, anonymous, raw
from score7 import prompt
from stat7 import kappa, ratio

# Prespecified for future reviewers. Each H task appears once per form.
SHORT = dict(zip(shuffle(H, "human-short"), "MMMNNNCCC EEERRTT AADD".replace(" ", "")))
LONG = "ZU1 ZQ1 ZF1 ZD1 ZA1 YC3 YI1 YM2 YS2 YV1".split()
NATURAL = "PU1 XC1 XI2 XF1 XQ1".split()
COLUMNS = ["编号", "资料摘要", "选择", "原句", "依据"]
INTRO = """# 独立评阅说明

按自己收到的编号作答。只根据题面，先看事实和方法，再看哪一稿更符合委托。稿内提及的 A/B 可能是题设判断，与稿号无关。请独立完成，不在交卷前交换答案、查询评测结果或让模型代评。只交回本人的 回收.csv。请勿填写姓名、单位或联系方式。

- S 是 20 道短文。A 或 B 对应看到的两个版本。
- L 是 10 道双整稿。N 是 5 道三整稿。甲、乙（及丙）按先后对应 A、B（及 C）。三稿只在有唯一较好者时选择该稿。
- 没有唯一更好者填 T，材料不足或无法完成判断填 U。原句复制任一稿 6 到 100 个连续字符，依据说明这句话为什么影响选择。U 可不摘录原句，仍需写明原因。勿改编号或摘要。每一题均须作答，模块可分次完成。
- 先确认受邀者有金融研究背景并同意仅用于本研究。可随时退出。题目含教学情境或处理过的资料，不能据此做交易决策。
"""


def materials(form):
    require(form in ("A", "B"), "form")
    cat = catalogue()
    out = {}
    for part, items in [("S", SHORT), ("L", LONG), ("N", NATURAL)]:
        for idx, i in enumerate(shuffle(items, "reader-" + form + part), 1):
            key = form + part + ("%02d" % idx)
            n = 3 if part == "N" else 2
            base = shuffle(range(n), "order-" + i)
            order = base if form == "A" else list(reversed(base))
            if part == "S":
                full = brief_item(i, SHORT[i], bool(order[0]))
                a, _, b = full.rpartition("\nB ")
                q, _, a = a.rpartition("\nA ")
                texts = [a, b]
            elif part == "L":
                q = assignment(i)
                texts = [revision(i, j) for j in order]
            else:
                q = prompt(cat[i])
                texts = [raw("write", anonymous(i)[j], i)["answer"] for j in order]
            # Semantic labels are private. They never enter the blank forms.
            # S: A = designed direction (result first for T), B = alternative.
            # L: A = control, B = inserted flaw. N: A/B/C = ge/km/ds.
            if part == "S":
                pos = paired_order(i, SHORT[i]) ^ int(SHORT[i] == "D")
                labels = "AB" if pos == 0 else "BA"
            elif part == "L":
                labels = "AB"
            else:
                labels = [{"ge": "A", "km": "B", "ds": "C"}[m] for m in anonymous(i)]
            mapping = {
                chr(65 + j): labels[original] for j, original in enumerate(order)
            }
            mapping.update(T="T", U="U")
            body = (
                key
                + "\n"
                + q
                + "\n\n"
                + "\n\n".join(
                    ("版本 " + "AB"[j] if part == "S" else "稿件 " + "甲乙丙"[j])
                    + "\n"
                    + s
                    for j, s in enumerate(texts)
                )
            )
            out[key] = dict(
                task=i,
                part=part,
                sha=digest(body)[:24],
                text=body,
                choices=texts,
                mapping=mapping,
            )
    return out


def blind_files(form):
    allrows = materials(form)
    files = {"独立评阅说明.md": INTRO.encode("utf8")}
    rows = []
    for key, t in allrows.items():
        files["材料/" + key + ".txt"] = t["text"].encode("utf8")
        rows.append(dict(zip(COLUMNS, [key, t["sha"], "", "", ""])))
    files["回收.csv"] = sheet(rows)
    return files


def archive(dest):
    with ZipFile(dest, "x") as z:
        for form in ("A", "B"):
            for name, s in blind_files(form).items():
                info = ZipInfo(form + "/" + name, (2026, 12, 27, 0, 0, 0))
                info.external_attr = 0o100644 << 16
                z.writestr(info, s, compress_type=ZIP_DEFLATED)


def parse(path, form):
    tasks = materials(form)
    out = {}
    for r in table(path):
        require(list(r) == COLUMNS, "表头改变")
        key = r["编号"]
        require(key in tasks, "编号与回收表不匹配")
        z = tasks[key]
        i = z["task"]
        require(i not in out and r["资料摘要"] == z["sha"], "重复或资料摘要不匹配")
        choice = r["选择"].strip().upper()
        require(choice in z["mapping"] and r["依据"].strip(), "选择与依据不完整 " + key)
        excerpt = r["原句"].strip()
        if choice != "U" or excerpt:
            require(
                6 <= len(excerpt) <= 100 and any(excerpt in s for s in z["choices"]),
                "无法定位原句 " + key,
            )
        out[i] = (z["part"], z["mapping"][choice], choice, excerpt, r["依据"].strip())
    require(len(out) == len(tasks), "缺失题")
    return out


def agreement(a, b):
    require(set(a) == set(b), "两表题目不一致")
    ans = {}
    for part in "SLN":
        ids = sorted(i for i in a if a[i][0] == part)
        u = [i for i in ids if a[i][1] == "U" or b[i][1] == "U"]
        keys = [i for i in ids if i not in u]
        a1 = [a[i][1] for i in keys]
        b1 = [b[i][1] for i in keys]
        ans[part] = dict(
            total=len(ids),
            unavailable=len(u),
            **kappa(a1, b1),
            disagree=[i for i in keys if a[i][1] != b[i][1]],
        )
        if part == "L":
            script = {v["task"]: v for v in materials("A").values()}

            def control(i):
                entry = script[i]
                return entry["mapping"]["AB"[entry["choices"].index(revision(i, 0))]]

            ans[part]["control_rate"] = [
                ratio(sum(t[i][1] == control(i) for i in keys), len(keys))
                for t in (a, b)
            ]
        ans[part]["unavailable_ids"] = u
        ans[part]["disputes"] = [
            dict(
                id=i,
                quotes=[x[i][3] for x in (a, b)],
                reasons=[x[i][4] for x in (a, b)],
            )
            for i in keys
            if a[i][1] != b[i][1]
        ]
    return ans


def model_agreement(a, b):
    """Compare only on the subset where two eligible readers agree. Show coverage explicitly."""
    by = {}
    for row in table(HERE / "results/pairs.csv"):
        i, m, k = row["id"], row["method"], row["kind"]
        if m not in MODELS or not (
            (i in SHORT and SHORT[i] == k) or (i in LONG and k == "whole")
        ):
            continue
        by[i, m] = (
            {"ref": "A", "alt": "B", "T": "T"}.get(row["first"])
            if row["first"] == row["mirror"]
            else None
        )
    for row in table(HERE / "results/source_groups.csv"):
        if row["id"] in NATURAL:
            by[row["id"], row["judge"]] = {"ge": "A", "km": "B", "ds": "C", "tie": "T"}[
                row["winner"]
            ]
    out = {}
    for part in "SLN":
        ids = [
            i for i in a if a[i][0] == part and a[i][1] != "U" and a[i][1] == b[i][1]
        ]
        out[part] = {}
        for m in MODELS:
            covered = [i for i in ids if by[i, m] is not None]
            same = sum(by[i, m] == a[i][1] for i in covered)
            out[part][m] = dict(
                consensus=len(ids),
                covered=len(covered),
                same=same,
                share_all=ratio(same, len(ids)),
                share_covered=ratio(same, len(covered)),
                disagree=sorted(i for i in covered if by[i, m] != a[i][1]),
            )
    return out


def main():
    arg = argparse.ArgumentParser()
    arg.add_argument("--make", type=Path)
    arg.add_argument("--read", nargs=2, type=Path)
    a = arg.parse_args()
    if bool(a.make) == bool(a.read):
        arg.error("选择 --make 或 --read")
    if a.make:
        archive(a.make)
    else:
        left, right = parse(a.read[0], "A"), parse(a.read[1], "B")
        print(
            pack(
                dict(
                    readers=agreement(left, right), models=model_agreement(left, right)
                )
            ).decode()
        )


if __name__ == "__main__":
    main()
