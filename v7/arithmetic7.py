"""Post-hoc scan for explicit arithmetic in unaltered text. Abstain on ambiguous expressions."""

import re
from fractions import Fraction
from base7 import value, require
from judging import quote_location
from legacy7 import catalogue, raw, anonymous, head

# One character to one character to preserve offset/quote alignment.
NORMAL = str.maketrans("−－＋×÷＝（）：％＊／", "--+*/=():%*/")
# Closed numerical expressions, no mixed units, variables, percentages, thousands or powers.
LEFT = re.compile(r"[0-9.()+*/\- \t]+$")
RIGHT = re.compile(r"[ \t]*([+-]?[0-9]{1,14}(?:\.[0-9]{1,10})?)")
ILLEGAL = r"[A-Za-z0-9%.*/+\-^,_]"


def equations(text):
    """Check printed identities only. A flag asks for review, including of the rounding convention."""
    results = []
    original = text.translate(NORMAL)
    for sep in re.finditer("[=≈]", original):
        k = sep.start()
        left = LEFT.search(original[max(0, k - 160) : k])
        right = RIGHT.match(original, k + 1)
        if left is None or right is None:
            continue
        expr = left[0].strip()
        lo = k - len(left[0].lstrip())
        hi = right.end()
        prior = original[max(0, lo - 160) : lo].rstrip()[-1:]
        after = original[hi : hi + 160].lstrip()
        if (
            not expr
            or len(expr) > 128
            or re.match(ILLEGAL, prior)
            or re.match(ILLEGAL, after)
        ):
            continue
        if (
            expr[0] in "+-"
            and prior not in ("", "=", "≈", "为", ":", "得", "是", "，", "；", "。")
        ) or re.match(r"(万?分之|个?百分点|个?基点|倍?率)", after):
            continue
        # Ban repeated signs and require a binary operation. Suppress ratios in dates.
        if re.search(r"[+*/\-]\s*[+*/\-]", expr) or not re.search(
            r"[\d)]\s*[+*/\-]", expr
        ):
            continue
        if re.match(r"[0-9]{4}[-/][0-9]{1,2}[-/][0-9]{1,2}$", expr):
            continue
        if re.search(
            r"[\d](?:万|亿|个|万亿)?(?:元|股|份|支|吨|天|点|倍|笔|条|万|亿|%)\s*[×÷*/＋+－−\-]\s*$",
            text[max(0, lo - 20) : lo],
        ):
            continue
        try:
            computed = value(expr, 0)
        except (ValueError, SyntaxError, ArithmeticError, RecursionError):
            continue
        amount = right[1]
        shown = Fraction(amount)
        places = len(amount.partition(".")[2])
        tolerance = Fraction(1, 2 * 10**places)
        residual = abs(shown - computed)
        # Reject a partial result such as '= -250元/吨 × 800吨'. Scale issues stay visible.
        if re.match(
            r"(?:[百千万亿]?[元股份支吨天点倍笔条]|万|亿)[ \t]*(?:[*/+\-]|=)", after
        ):
            continue
        units = re.match(r"(万亿|亿|万|千)(元|吨|份|张|股|件|支|笔|手)", after)
        scale = {"万亿": 10**12, "亿": 10**8, "万": 10**4, "千": 10**3}.get(
            units[1] if units else ""
        )
        exchange = bool(
            scale
            and residual > tolerance
            and abs(computed / scale - shown) <= tolerance
        )
        results.append(
            dict(
                start=lo,
                end=hi,
                quote=text[lo:hi],
                left=expr,
                sign=sep[0],
                right=amount,
                exact=str(computed),
                tolerance=str(tolerance),
                gap=str(residual),
                raw_gap=int(residual > tolerance),
                unit_candidate=int(exchange),
                flag=int(residual > tolerance and not exchange),
                wide=int(residual > 2 * tolerance and not exchange),
                context=text[max(0, lo - 20) : hi + 20],
            )
        )
    return results


def scan():
    evidence = []
    articles = []
    links = []
    for i, d in catalogue().items():
        for m in anonymous(i):
            source = raw("write", m, i)
            text = source["answer"]
            # Header contains exactly two nonempty protocol lines in this archive.
            start = quote_location(text, "")["start"]
            h = head(d, text)
            observations = equations(text[start:])
            for r in observations:
                r["start"] += start
                r["end"] += start
                require(text[r["start"] : r["end"]] == r["quote"], "offset")
                evidence.append(dict(id=i, author=m, gate=h["gate"], **r))
            src = anchors(text[start:], d)
            for a in src:
                a["start"] += start
                a["end"] += start
                require(text[a["start"] : a["end"]] == a["quote"], "anchor position")
                links.append(dict(id=i, author=m, gate=h["gate"], **a))
            articles.append(
                dict(
                    id=i,
                    author=m,
                    gate=h["gate"],
                    end=source["finish"],
                    equations=len(observations),
                    unit=sum(r["unit_candidate"] for r in observations),
                    anchors=len(src),
                    trace=sum(int(not r["found"]) for r in src),
                    flag=sum(r["flag"] for r in observations),
                    wide=sum(r["wide"] for r in observations),
                )
            )

    def count(rows):
        return dict(
            n=len(rows),
            covered=sum(r["equations"] > 0 for r in rows),
            formulas=sum(r["equations"] for r in rows),
            unit=sum(r["unit"] for r in rows),
            anchored=sum(r["anchors"] > 0 for r in rows),
            anchors=sum(r["anchors"] for r in rows),
            absent=sum(r["trace"] for r in rows),
            check_source=sum(r["trace"] > 0 for r in rows),
            union=sum(r["trace"] > 0 or r["flag"] > 0 for r in rows),
            seen=sum(r["anchors"] > 0 or r["equations"] > 0 for r in rows),
            flags=sum(r["flag"] for r in rows),
            referred=sum(r["flag"] > 0 for r in rows),
            wide=sum(r["wide"] > 0 for r in rows),
        )

    groups = {
        "all": count(articles),
        "passed": count([r for r in articles if r["gate"]]),
        "other": count([r for r in articles if not r["gate"]]),
    }
    for m in ("ge", "ds", "km", "qw"):
        groups[m] = count([r for r in articles if r["author"] == m])
    return groups, evidence, articles, links


AMOUNT = r"(?<![0-9.,])([0-9]{1,14}(?:\.[0-9]{1,10})?)\s*(个百分点|百分点|个基点|基点|%|万亿元|亿元|千万元|万元|元|万股|亿股|万份|万吨|万张|万手|万件|支|吨|天|倍|点|笔|条|手|张|股|份|件)"
TAGGED = re.compile(AMOUNT + r"[ \t]*\(?[ \t]*(\[S[123]\](?:[ \t]*\[S[123]\])*)")


def numeric(n, unit):
    return Fraction(n), unit.lstrip("个")


def anchors(text, d):
    """Literally present magnitude+unit in any immediately attached source? Not entailment."""
    src = {
        k: {numeric(*p) for p in re.findall(AMOUNT, d[k].translate(NORMAL))}
        for k in ("s1", "s2", "s3")
    }
    out = []
    for match in TAGGED.finditer(text.translate(NORMAL)):
        keys = re.findall("S[123]", match[3])
        lo, hi = match.span()
        found = any(numeric(*match.groups()[:2]) in src[k.lower()] for k in keys)
        out.append(
            dict(
                start=lo,
                end=hi,
                quote=text[lo:hi],
                magnitude=match[1],
                unit=match[2],
                sources="+".join(keys),
                found=found,
                context=text[max(0, lo - 19) : hi + 15],
            )
        )
    return out


def trace(item, d, formula):
    """Bind every source-marked operand to the cited task. The formula is post-hoc AI coding."""
    sources = set()

    def resolve(m):
        k, number = m.groups()
        if not k:
            require(
                number in {"1", "3", "4", "6", "100", "10000"}, "unexpected coefficient"
            )
            return number
        field = "s" + str("abc".index(k) + 1)
        sources.add(field.upper())
        numbers = re.findall(r"[0-9]+(?:\.[0-9]+)?", d[field])
        require(
            number in numbers,
            "missing operand: " + field + " " + number + " " + d["id"],
        )
        return number

    expr = re.sub(r"([abc]?)([0-9]+(?:\.[0-9]+)?)", resolve, formula)
    require(sources and re.fullmatch("[0-9.()+*/-]+", expr), formula)
    result = value(expr, 0)
    places = len(item["magnitude"].partition(".")[2])
    tolerance = Fraction(1, 2 * 10**places)
    delta = abs(abs(result) - Fraction(item["magnitude"]))
    return dict(
        source_inputs="+".join(sorted(sources)),
        numeric_expr=expr,
        computed=str(result),
        half_unit=str(tolerance),
        magnitude_gap=str(delta),
        reconstructed=int(delta <= tolerance),
        beyond_tags=int(not sources.issubset(item["sources"].split("+"))),
    )


def natural():
    from base7 import HERE, table, distinct

    stats, formulas, articles, links = scan()
    tasks = catalogue()
    plan = distinct(
        [
            ((r["id"], r["author"], int(r["offset"])), r)
            for r in table(HERE / "data/bridges.psv", "|")
        ]
    )
    rows = []
    for x in links:
        if x["found"]:
            continue
        k = x["id"], x["author"], x["start"]
        require(k in plan, "unexplained citation")
        q = plan.pop(k)
        rows.append(
            dict(
                **x,
                name=q["name"],
                formula=q["formula"],
                **trace(x, tasks[x["id"]], q["formula"]),
            )
        )
    require(not plan, "unbound source operands")
    stats["recheck"] = dict(
        n=len(rows),
        explained=sum(r["reconstructed"] for r in rows),
        extra_sources=sum(r["beyond_tags"] for r in rows if r["reconstructed"]),
        other=[
            [r["id"], r["author"], r["quote"]] for r in rows if not r["reconstructed"]
        ],
    )
    return stats, dict(
        identities=formulas, natural=articles, anchors=links, bridges=rows
    )
