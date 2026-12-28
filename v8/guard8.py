"""Post hoc routing check on the claimed inference. The locked scoring function is unchanged."""

import re
from core8 import archive, sha, keyorder, need
from rubric8 import segments
from field8 import SUBSET


def heading(text, j):
    s = segments(text)
    if j not in s:
        return "absent"
    frag = s[j]
    start = text.rfind("\n", 0, frag["start"]) + 1
    end = text.find("\n", frag["end"])
    line = text[start : None if end < 0 else end].strip()
    if line != frag["text"]:
        return ""
    stripped = re.sub(r"^\s*#{1,6}\s*", "", line).strip("*_ \t")
    if stripped in (
        "正文",
        "分析",
        "摘要",
        "报告正文",
        "结论",
        "风险提示",
        "判断=A",
        "判断=B",
    ) or re.fullmatch(r"[-—=_*]{3,}", line):
        return "label"
    marker = re.match(
        r"^(?:[一二三四五六七八九十]+[、.．]|[（(][一二三四五六七八九十\d]+[)）]|\d+[.、．])\s*",
        stripped,
    )
    if marker or line.startswith("#") or line.startswith("**") and line.endswith("**"):
        title = stripped[marker.end() :] if marker else stripped
        if re.fullmatch(r"[\u3400-\u9fff和与及/、·\s]{1,24}", title) and not re.search(
            "上升|下降|增加|减少|低于|高于|应当|导致|意味着|不能|不等于|可能|变化为|超过|不支持|不成立",
            title,
        ):
            return "heading"
    return ""


def filter_inference(text, z):
    if not z["valid"] or z.get("raw_level", 1) < 2:
        return ""
    return heading(text, z["review"]["b"])


def public_items(rows):
    source = archive()[1]
    samples = {}
    records = []
    for r in rows:
        i, w = r["id"], r["writer"]
        if r["model"] == "k" or not r["valid"]:
            continue
        text = source[i, w]["answer"]
        j = r["b_id"]
        c = segments(text)
        if j not in c:
            continue
        ref = sha(text + "\n" + str(j))[:12]
        item = dict(
            code=ref,
            before=c.get(j - 1, {}).get("text", ""),
            quote=c[j]["text"],
            after=c.get(j + 1, {}).get("text", ""),
        )
        need(ref not in samples or item == samples[ref], "引文代号冲突")
        member = i[0] in "XY" and i not in SUBSET
        if member:
            samples[ref] = item
        records.append(
            dict(
                id=i,
                writer=w,
                model=r["model"],
                code=ref,
                member=member,
                b=j,
                quote=item["quote"],
                reason=heading(text, j),
                eligible=r["publish"] is not None,
                level=r["level"],
            )
        )
    return [samples[i] for i in keyorder(samples, "reading")], records
