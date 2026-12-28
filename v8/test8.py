"""Offline regression, boundary, negative and metamorphic tests. Fixtures never enter the results."""

from decimal import Decimal as D
from fractions import Fraction
import itertools
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import core8 as io
import rubric8 as depth
import contrast8 as comp
import plan8
import audit8 as causes
import panel8 as bounds
import transfer8 as transfer
import probe8 as probe
import claims8 as claims
import cards8
import collect8 as intake
import transport8
import stats8 as st
import replay8
import blind8
import review8
import refine8
import extend8
import contextlib
import offline8
import guard8
import mechanisms8
import crosscheck8 as alt
import sources8
import analyse8
import compare8
import missing8, split8, reader8, verify8, release8, bundle8
import diagnostics8 as diag
from trace8 import inspect_sample


def sample(**changes):
    obj = dict(
        s=1,
        a=1,
        b=2,
        c=3,
        w="核对单只平均到账额能检验增长能否持续。",
        f=0,
        r=dict.fromkeys(depth.DIMS, 3),
    )
    obj.update(changes)
    return io.pack(obj).decode()


TEXT = "合同金额为八十元。若未回款则应收不变。先查银行流水。"
TASK = dict(
    question="到账是否可证？",
    domain="公司研究",
    sources=["甲方只披露合同金额。"],
    focus="核对现金。",
)
PAIR = ("回款依赖验收。应查银行流水。", "收入披露了八十元。")


def pick(name="甲", line=1, **extra):
    return json.dumps(
        dict(pick=name, line=line, why="核对验收相关的内容。", **extra),
        ensure_ascii=False,
    )


class Core(unittest.TestCase):
    def test_decimal_arithmetic(self):
        self.assertEqual(io.evaluate("(1.10-1)/(0.5+0.5)"), Fraction(1, 10))

    def test_operator_precedence(self):
        self.assertEqual(io.evaluate("3*(2-4)-12/(-3)"), -2)

    def test_expression_limits(self):
        for t in (
            "A1+2",
            "1e2",
            "1//3",
            "abs(8)",
            "2**3",
            "2/0",
            "0x10",
            "1.0.0",
            "1" * 181,
            ".3",
            "2,4",
            "+",
            "二",
        ):
            with self.subTest(t=t), self.assertRaises(ValueError):
                io.evaluate(t)

    def test_sign(self):
        self.assertEqual(io.scalar("-10.50"), -Fraction(21, 2))

    def test_no_json_duplicates(self):
        with self.assertRaises(ValueError):
            io.unpack('{"a":1,"a":0}')

    def test_no_missing_values(self):
        for v in ("NaN", "Infinity", "-Infinity"):
            with self.assertRaises(ValueError):
                io.unpack(v)

    def test_write_once(self):
        with TemporaryDirectory() as t:
            f = Path(t) / "a"
            io.fresh(f, b"first")
            with self.assertRaises(FileExistsError):
                io.fresh(f, b"second")
            self.assertEqual(f.read_bytes(), b"first")

    def test_csv_hygiene(self):
        for s in ("=1+1", "-cmd", "\r=2", "@abc", "　+dd", "＝YES", "\ufeff@A"):
            self.assertTrue(io.safe(s).startswith("'"))
        self.assertEqual(io.safe(-3), -3)

    def test_csv_roundtrip(self):
        with TemporaryDirectory() as t:
            f = Path(t) / "x"
            row = dict(q='一句,\n"核实"')
            io.fresh(f, io.sheet([row]))
            self.assertEqual(io.table(f), [row])

    def test_bad_csv(self):
        for raw in (b"a,a\n1,2", b"a,b\n1", b"a,b\n1,2,3"):
            with TemporaryDirectory() as t:
                p = Path(t) / "x.csv"
                p.write_bytes(raw)
                with self.assertRaises(ValueError):
                    io.table(p)

    def test_relative(self):
        for value in ("/a", "v8/../README", "v8//x", "c:x", "../", r"a\b"):
            with self.assertRaises(ValueError):
                io.relative(value)

    def test_symbolic_link(self):
        with TemporaryDirectory() as t:
            p = Path(t)
            (p / "link").symlink_to(p)
            with patch.object(io, "ROOT", p), self.assertRaises(ValueError):
                io.relative("link/z")

    def test_archive(self):
        a, m = io.archive()
        self.assertEqual((len(a), len(m), len(io.historical_files())), (50, 150, 154))

    def test_gate_rounding_inclusive(self):
        d = dict(metric="净增", unit="%", expr="1", reference="B")
        self.assertTrue(io.gate(d, "净增=1.005%\n判断=B")["fields"])
        self.assertFalse(io.gate(d, "净增=1.0051%\n判断=B")["fields"])

    def test_gate_option(self):
        d = dict(metric="净增", unit="%", expr="0", reference="A")
        self.assertEqual(io.gate(d, "净增=0%\n判断=B")["option"], "wrong")
        self.assertFalse(io.gate(d, "净增=0\n判断=A")["fields"])

    def test_tasks_alternatives(self):
        for d in io.archive()[0].values():
            s = io.assignment(d)
            self.assertIn(d["reference"] + ". " + d["yes"], s["question"])

    def test_source_reconciliation(self):
        z, s = sources8.inventory()
        self.assertEqual((z["A_names"], z["C_names"], len(s["sources"])), (28, 10, 101))
        self.assertEqual(
            sum(bool(r["task_C"]) and r["C_anchors_n"] > 0 for r in s["sources"]), 10
        )

    def test_normalization(self):
        self.assertEqual(sources8.normalize("Ａ−１,２０ ０ 万"), "a-1200万")

    def test_alt_arithmetic(self):
        for p in [
            io.DATA / "probes.psv",
            io.DATA / "transfer.psv",
            io.ROOT / "v6/results/tasks.csv",
        ]:
            for r in io.table(p, "|" if p.suffix == ".psv" else ","):
                x = r["expr"].lstrip("'")
                exact = io.evaluate(x)
                self.assertLess(
                    abs(alt.evaluate(x) - D(exact.numerator) / D(exact.denominator)),
                    D("1e-18"),
                )


class Instrument(unittest.TestCase):
    def test_sentences(self):
        text = " \r\n甲：0.15亿元； 乙，文本！\n   丙？ 末行"
        seg = depth.segments(text)
        self.assertEqual(len(seg), 4)
        for x in seg.values():
            self.assertEqual(text[x["start"] : x["end"]], x["text"])

    def test_repetition_still_located(self):
        seq = depth.segments("回款。回款。")
        self.assertNotEqual(seq[1]["start"], seq[2]["start"])

    def test_empty_manuscript(self):
        for s in (" \n", "文" * 100001):
            with self.assertRaises(ValueError):
                depth.segments(s)

    def test_dimensions(self):
        self.assertEqual(sum(depth.WEIGHTS), 100)
        self.assertEqual(len(depth.GUIDE), 6)
        self.assertTrue(all(len(x) == 5 for x in depth.GUIDE.values()))

    def test_points(self):
        self.assertEqual(depth.points("444444"), 100)
        self.assertEqual(depth.points("000000"), 0)
        self.assertEqual(depth.points("400400"), 40)

    def test_weight_check(self):
        for w in ([0] * 6, [1] * 5, [-1] + [10] * 5):
            with self.assertRaises(ValueError):
                depth.points("123432", w)

    def test_levels(self):
        for level, vec in enumerate(
            ["000000", "111111", "222222", "333333", "443344"], 1
        ):
            with self.subTest(vec=vec):
                self.assertEqual(depth.ordinal(vec), level)

    def test_no_compensation(self):
        self.assertLess(depth.ordinal("440444"), 3)
        self.assertLess(depth.ordinal("444400"), 4)
        self.assertLess(depth.ordinal("444333"), 5)

    def test_all_profiles_monotone(self):
        for v0 in itertools.product(range(5), repeat=6):
            v = list(v0)
            before = depth.ordinal(v)
            for j in range(6):
                if v[j] == 4:
                    continue
                v[j] += 1
                after = depth.ordinal(v)
                v[j] -= 1
                self.assertGreaterEqual(after, before)

    def test_wrong_vector(self):
        for v in ([True] * 6, [-1] * 6, "000005", "12", [1.0] * 6):
            with self.assertRaises(ValueError):
                depth.vector(v)

    def test_json_extract(self):
        self.assertEqual(
            depth.parse_single("\x60\x60\x60json\n" + sample() + "\x60\x60\x60", 1)[
                "r"
            ],
            "333333",
        )

    def test_extra_payload(self):
        self.assertFalse(depth.diagnostic(TASK, TEXT, sample(extra="x"))["valid"])

    def test_bad_source(self):
        self.assertFalse(depth.diagnostic(TASK, TEXT, sample(s=2))["valid"])

    def test_malformed_role(self):
        for v in [dict(a=False), dict(f=3), dict(w=""), dict(r={})]:
            self.assertFalse(depth.diagnostic(TASK, TEXT, sample(**v))["valid"])

    def test_correct_graph(self):
        d = depth.diagnostic(TASK, TEXT, sample())
        self.assertEqual(d["level"], 4)
        self.assertEqual(d["graph"]["refs"]["b"]["text"], "若未回款则应收不变。")
        self.assertEqual(d["graph"]["semantics"], "unverified")

    def test_unlocated(self):
        for update in [
            dict(s=0),
            dict(b=39),
            dict(a=0),
            dict(c=0),
            dict(f=1),
            dict(f=2),
        ]:
            z = depth.diagnostic(TASK, TEXT, sample(**update))
            self.assertTrue(z["valid"])
            self.assertIsNone(z["score"])

    def test_bad_number(self):
        z = depth.diagnostic(TASK, TEXT, sample(), False)
        self.assertEqual(z["raw_score"], 75)
        self.assertIsNone(z["level"])

    def test_same_sentence(self):
        self.assertIsNone(depth.diagnostic(TASK, TEXT, sample(a=2, c=2))["level"])

    def test_header_flag(self):
        self.assertEqual(
            guard8.heading("**四、假设情景与触发条件**\n正文。", 1), "heading"
        )

    def test_no_flag(self):
        for s in (
            "回款增长10%。",
            "**一、回款未达门槛，会触发复核。**",
            "**一、现金流下降**",
            "一、金额3.5亿元",
        ):
            self.assertFalse(guard8.heading(s, 1))

    def test_labels(self):
        self.assertEqual(guard8.heading("判断=A", 1), "label")
        self.assertEqual(guard8.heading("判断=A", 88), "absent")


class Comparisons(unittest.TestCase):
    def test_restore_orders(self):
        for n, label in enumerate("甲乙平疑"):
            for j in [0, 1]:
                r = comp.parse_pair(pick(label), PAIR, j)
                self.assertEqual(r["vote"], n ^ j if n < 2 else n)

    def test_invalid(self):
        for x in (
            pick("A"),
            pick("甲", True),
            pick("乙", 1, z=0),
            "",
            "[]",
            pick() + "注意",
        ):
            self.assertEqual(comp.parse_pair(x, PAIR, 0)["vote"], 4)

    def test_no_credit_for_absent_quote(self):
        a = comp.parse_pair(pick("甲", 5), PAIR, 0)
        self.assertEqual(a["vote"], 0)
        self.assertFalse(plan8.cited(a, PAIR))

    def test_exclusive(self):
        text = ("相同。不同。", "相同。")
        self.assertFalse(plan8.cited(comp.parse_pair(pick("甲", 1), text, 0), text))
        self.assertTrue(plan8.cited(comp.parse_pair(pick("甲", 2), text, 0), text))

    def test_selective_all_four(self):
        v = comp.parse_pair(pick(), PAIR, 0)
        self.assertEqual(plan8.consensus([v] * 4, PAIR), 0)
        self.assertIsNone(
            plan8.consensus([v] * 3 + [comp.parse_pair(pick("乙"), PAIR, 0)], PAIR)
        )
        with self.assertRaises(ValueError):
            plan8.consensus([v] * 2, PAIR)

    def test_merged_status(self):
        for a, b, t, key, hit in [
            (0, 1, 0, "switch", 0),
            (1, 1, 0, "wrong", 0),
            (2, 2, 2, "tie", 1),
            (2, 2, 1, "tie", 0),
            (1, 1, 1, "right", 1),
            (3, 0, 0, "unknown", 0),
            (4, 3, 4, "invalid", 0),
        ]:
            expected = (key, hit)
            if t > 2:
                t = 1
            result = plan8.merge(dict(vote=a), dict(vote=b), t)
            self.assertEqual((result["status"], result["hit"]), expected)

    def test_fixed_target_counts(self):
        self.assertEqual(len(comp.jobs()), 1710)
        self.assertEqual(sum(len(x["models"]) for x in comp.jobs().values()), 3540)

    def test_equal_changes(self):
        for i, r in cards8.cards().items():
            for arm in comp.PRIMARY:
                _, (a, b), _ = cards8.pair(i, arm)
                self.assertEqual(len(a), len(b))
                self.assertEqual(a.replace(r["proof"], r["foil"]), b)

    def test_minimal_wrong(self):
        for r in cards8.cards().values():
            a, b = r["texts"]["l5"], r["texts"]["wrong"]
            self.assertEqual(a.replace(r["proof"], r["bad"]), b)

    def test_order_counters(self):
        for k in cards8.PAIRS:
            self.assertEqual(sum(comp.orientation(i, k) for i in cards8.ORDER), 15)

    def test_prior_swap(self):
        for i in cards8.ORDER:
            a, x, r = cards8.pair(i, "prior_p")
            b, y, s = cards8.pair(i, "prior_t")
            self.assertEqual(x, y)
            self.assertNotEqual(r, s)
            self.assertEqual(a["sources"][:3], b["sources"][:3])
            self.assertNotEqual(a["sources"][3], b["sources"][3])

    def test_shortening(self):
        for r in cards8.cards().values():
            ts = r["texts"]
            self.assertLess(len(ts["compact"]), min(len(ts["verbose"]), len(ts["l5"])))

    def test_identical(self):
        for i in cards8.ORDER:
            _, (a, b), r = cards8.pair(i, "identical")
            self.assertEqual(a, b)
            self.assertEqual(r, 2)

    def test_crossed(self):
        n = [dict(vote=0)] * 2
        y = [dict(vote=1)] * 2
        self.assertTrue(transfer.crossed(n, y))
        self.assertFalse(transfer.crossed(n, n))

    def test_new_institutions(self):
        docs = transfer.provenance()
        primary = {r["issuer"] for r in docs.values() if r["role"] in io.archive()[0]}
        new = {
            docs[t["reference"]]["issuer"]
            for t in transfer.items().values()
            if t["id"][0] == "T"
        }
        self.assertFalse(primary & new)
        self.assertEqual(len(new), 10)

    def test_swap_only_third(self):
        for i in transfer.items():
            d, p, r = transfer.packet(i, "given")
            e, q, t = transfer.packet(i, "open")
            self.assertEqual(p, q)
            self.assertNotEqual(r, t)
            self.assertEqual(d["sources"][:-1], e["sources"][:-1])
            self.assertNotEqual(d["sources"][-1], e["sources"][-1])

    def test_pair_retest(self):
        tasks = comp.jobs()
        for i in cards8.ORDER:
            for a in comp.ARMS:
                key = i + "-bridge-" + a + "-"
                self.assertEqual(tasks[key + "0"]["prompt"], tasks[key + "2"]["prompt"])
                self.assertNotEqual(
                    tasks[key + "0"]["prompt"], tasks[key + "1"]["prompt"]
                )


class Effects(unittest.TestCase):
    def test_candidates(self):
        c = claims.candidates()
        self.assertEqual(
            (
                len(c),
                sum(bool(r["candidates"]) for r in c.values()),
                sum(len(r["candidates"]) for r in c.values()),
            ),
            (120, 67, 143),
        )

    def test_candidate_sign(self):
        self.assertEqual(
            claims.magnitude("跌−１,２３４.２０%，正负待核。"), [Fraction("1234.20")]
        )
        self.assertIn(1, claims.scan("损失为2.005元。", dict(expr="-2")))
        self.assertNotIn(1, claims.scan("损失为2.006元。", dict(expr="-2")))

    def test_reference(self):
        gold = probe.reference()
        self.assertEqual(sum(len(x["lines"]) for x in gold.values()), 101)

    def test_malformed_candidate(self):
        for ls in [[1, 1], [9], [True], None]:
            self.assertFalse(
                probe.parse_claim(
                    json.dumps(dict(lines=ls, why="核对相关口径。")), [1]
                )["valid"]
            )

    def test_blank_is_valid(self):
        self.assertTrue(
            probe.parse_claim('{"lines":[],"why":"只有门槛数值。"}', [1])["valid"]
        )

    def test_bounds_bigram(self):
        self.assertTrue(bounds.balance())

    def test_equality_threshold(self):
        t = bounds.packet("HC", "east")[2]
        self.assertEqual((t["after"][1], t["target"]), (100, 1))
        r = dict(bounds.problems()["HC"], op=">")
        self.assertEqual(bounds.result(r, ("1", "4"))["target"], 2)

    def test_all_states(self):
        for i in bounds.problems():
            t = [bounds.packet(i, k)[2]["target"] for k in bounds.STATES]
            self.assertEqual(sorted(t), [0, 1, 2])
            self.assertEqual(t[2], 2)

    def test_model_rule(self):
        _, ts, _ = bounds.packet("HC", "west")
        v, u, by_rule = bounds.parse_effect(
            pick("甲", 1, u=98.5, v=101.2), ts, 1, "compute", bounds.problems()["HC"]
        )
        self.assertEqual(list(u), [Fraction("101.2"), Fraction("98.5")])
        self.assertEqual(v["vote"], 1)
        self.assertEqual(by_rule, 0)

    def test_invalid_number_keeps_choice(self):
        _, ts, _ = bounds.packet("HC", "west")
        v, u, rule = bounds.parse_effect(
            pick("甲", 1, u="101万元", v=102), ts, 0, "compute", bounds.problems()["HC"]
        )
        self.assertEqual(v["vote"], 0)
        self.assertIsNone(u)
        self.assertIsNone(rule)

    def test_invalid_number_extra_field(self):
        _, ts, _ = bounds.packet("HC", "west")
        v, _, _ = bounds.parse_effect(
            pick("甲", 1, u=1, v=2, other=3), ts, 0, "compute", bounds.problems()["HC"]
        )
        self.assertFalse(v["valid"])

    def test_qualitative_frequency(self):
        self.assertTrue(causes.balanced())

    def test_qualitative_states(self):
        for i in causes.situations():
            data = [causes.packet(i, k) for k in causes.STATES]
            self.assertEqual([d[2]["target"] for d in data], [0, 1, 2])
            self.assertEqual(len({tuple(d[1]) for d in data}), 1)
            self.assertEqual(len({d[2]["dead"] for d in data}), 3)

    def test_partition_permutations(self):
        for dead in [1, 2, 3]:
            for u, v in itertools.product(
                ["100", "010", "001", "111", "000"], repeat=2
            ):
                p = causes.decide(dead, u, v)
                self.assertEqual(causes.decide(dead, v, u), p ^ 1 if p < 2 else p)
                self.assertEqual(
                    causes.decide(dead, u.translate(str.maketrans("01", "10")), v), p
                )

    def test_equivalence_only(self):
        self.assertTrue(mechanisms8.same_partition("100", "011"))
        self.assertFalse(mechanisms8.same_partition("100", "001"))

    def test_signature_format(self):
        for bad in [
            ("1", "001", "111"),
            (4, "001", "111"),
            (1, 10, "001"),
            (1, "11", "000"),
            (False, "100", "010"),
        ]:
            with self.assertRaises(ValueError):
                causes.decide(*bad)

    def test_qualitative_order(self):
        _, ts, t = causes.packet("WC", "left")
        a, v = causes.parse(
            pick("乙", 1, u=t["y"], v=t["x"], dead=t["dead"]), ts, True, "map"
        )
        self.assertEqual((a["vote"], v["derived"]), (0, 0))

    def test_bad_intermediate(self):
        _, ts, _ = causes.packet("WC", "left")
        a, v = causes.parse(pick("甲", 1, u="01", v="110", dead=9), ts, False, "map")
        self.assertEqual(a["vote"], 0)
        self.assertIsNone(v)

    def test_cue_symmetry(self):
        self.assertEqual(len(mechanisms8.cues()), 20)


class Statistics(unittest.TestCase):
    def test_mean_ranks(self):
        self.assertEqual(st.ranks([2, 1, 2, 5]), [2.5, 1, 2.5, 4])

    def test_constant_undefined(self):
        self.assertIsNone(st.spearman([1, 1, 1], [2, 3, 4]))
        self.assertIsNone(st.kappa([1, 1], [1, 1]))

    def test_spearman(self):
        self.assertEqual(st.spearman([2, 1, 2, 4], [2, 3, 2, 1]), -1)

    def test_kappa(self):
        self.assertEqual(st.kappa([1, 1, 2, 2], [1, 2, 1, 2]), 0)
        self.assertEqual(st.kappa([1, 2, 3], [1, 2, 3], True), 1)
        self.assertEqual(st.kappa([1, 2], [2, 1]), -1)

    def test_confusion(self):
        v = st.confusion([(True, False), (True, True), (False, True)])
        self.assertEqual(v["f1"], 0.5)
        self.assertIsNone(st.confusion([])["f1"])

    def test_all_directions(self):
        v = st.ordered([1, 3, 1, None])
        self.assertEqual(
            [v[c] for c in ("n", "up", "down", "tie", "missing")], [6, 1, 1, 1, 3]
        )

    def test_zero_difference(self):
        self.assertEqual(plan8.fliptest([0] * 10), 1)
        self.assertEqual(plan8.interval([0] * 10), [0, 0])

    def test_sign_flips(self):
        self.assertEqual(plan8.fliptest([1] * 10), 2 / 1024)
        self.assertEqual(plan8.fliptest([1, -1]), 1)

    def test_seed(self):
        self.assertEqual(plan8.interval([0, 0, 1, 0, 1]), [0.0, 0.8])

    def test_complete_pairs(self):
        z = [
            dict(id=i, model=m, kind=k, arm=a, hit=int(a == "audit"))
            for i, m, k, a in itertools.product(
                cards8.ORDER, io.DUO, comp.PRIMARY, comp.ARMS
            )
        ]
        v = plan8.primary(z)
        self.assertEqual((v["n"], v["delta"], v["ci"]), (120, 1, [1, 1]))
        for bad in (z[1:], z + z[:1]):
            with self.assertRaises(ValueError):
                plan8.primary(bad)


class Intake(unittest.TestCase):
    def test_locks(self):
        for stage, n in analyse8.DESIGN.items():
            with (
                extend8.supplemental()
                if stage == "refine"
                else contextlib.nullcontext()
            ):
                j, p = intake.frozen(stage)
            self.assertEqual(sum(len(x["models"]) for x in j.values()), n)

    def test_lock_mismatch(self):
        p = io.read(intake.lockfile("field"))
        p["spec"]["system"] = "altered"
        with (
            patch.object(intake, "read", return_value=p),
            self.assertRaises(ValueError),
        ):
            intake.frozen("field")

    def test_receipt_guard(self):
        stage, key, m = "field", "n-YV1-ds", "q"
        original = io.read(io.RAW / stage / m / (key + ".json"))
        jobs, lock = intake.frozen(stage)
        for prop, value in [
            ("hash", "x"),
            ("answer", "changed"),
            ("reported", "other"),
            ("start", "2001"),
            ("limit", 1),
            ("stage", "other"),
        ]:
            with self.subTest(field=prop), self.assertRaises(ValueError):
                intake.validate(
                    {**original, prop: value}, stage, key, m, jobs[key], lock["at"]
                )

    def test_token_counts(self):
        key = "n-YV1-ds"
        z = io.read(io.RAW / "field" / "q" / (key + ".json"))
        jobs, locked = intake.frozen("field")
        z["usage"]["total_tokens"] += 1
        with self.assertRaises(ValueError):
            intake.validate(z, "field", key, "q", jobs[key], locked["at"])

    def test_no_live_on_trace(self):
        with patch.object(intake, "infer", side_effect=AssertionError):
            d = inspect_sample("field", "q", "n-YV1-ds", True)
            self.assertIn("评估匿名稿件", d["recipe"]["prompt"])

    def test_not_scheduled(self):
        with self.assertRaises(ValueError):
            replay8.trace("field", "k", "n-PC1-ge")

    def test_missing_retained(self):
        a = replay8.Archive(["field"])
        a.complete()
        missing = [r for r in a.calls if not r["saved"]]
        self.assertTrue(missing)
        self.assertTrue(all(r["failures"] == 2 for r in missing))
        missing[0]["failures"] = 1
        with self.assertRaises(ValueError):
            a.complete()

    def test_live_payload(self):
        self.assertFalse(transport8.payload("q", "abc", 12)["enable_thinking"])
        self.assertNotIn("enable_thinking", transport8.payload("g", "abc", 12))
        with self.assertRaises(ValueError):
            transport8.payload("k", "abc", 12)

    def test_unknown_tariff(self):
        with self.assertRaises(ValueError):
            transport8.zero_status("empty", "q")

    def test_price_change(self):
        fixture = '{"mf":1,"modelName":"Qwen/Qwen3-8B","status":"normal","inputPrice":"0","pricing":[{"specification":"completion","price":"0"},{"specification":"prompt","price":"0"}]},{"mf":2}'
        self.assertEqual(
            transport8.zero_status(fixture, "q")["rates"]["completion"], "0"
        )
        with self.assertRaises(ValueError):
            transport8.zero_status(fixture.replace('"price":"0"', '"price":"1"'), "q")

    def test_no_transport_redirection(self):
        self.assertIsNone(
            transport8.DenyRedirect().redirect_request(None, None, 302, "", {})
        )

    def test_cannot_overwrite_results(self):
        with TemporaryDirectory() as t:
            path = Path(t)
            analyse8.write_new(path, {"demo": b"example"})
            with self.assertRaises(ValueError):
                analyse8.write_new(path, {"demo": b"altered"})
            with self.assertRaises(ValueError):
                analyse8.compare(path, {"demo": b"altered"})


class Review(unittest.TestCase):
    def setUp(self):
        self.d = {**TASK, "texts": [TEXT]}
        self.p = review8.plan(self.d)

    def test_read_only(self):
        with patch.object(review8, "infer", side_effect=AssertionError):
            self.assertIn("s0", review8.plan(self.d)["requests"])

    def test_local_anchors(self):
        v = dict(question="合同金额", unit="元", expr="10*7+10")
        d = {**self.d, "checks": [v]}
        p = review8.plan(d)
        self.assertNotIn("10*7+10", p["requests"]["s0"]["prompt"])
        self.assertNotEqual(p["binding"], self.p["binding"])
        self.assertFalse(review8.claims(TEXT, [v])[0]["candidate_lines"])
        self.assertIn("candidate_lines", review8.claims("合同80元。", [v])[0])

    def test_bad_input(self):
        for patchset in [
            dict(texts=[]),
            dict(texts=[TEXT] * 3),
            dict(texts=[""]),
            dict(extra=True),
            dict(sources="s"),
            dict(sources=[]),
            dict(checks=[None]),
            dict(checks=[dict(unit="元", question="余额", expr="x/9")]),
        ]:
            with self.assertRaises(ValueError):
                review8.plan({**self.d, **patchset})

    def test_changed_source(self):
        r = dict(binding=self.p["binding"], responses=self.p["blank"])
        with self.assertRaises(ValueError):
            review8.grade({**self.d, "sources": ["新的材料"]}, r)

    def test_unscored(self):
        r = dict(binding=self.p["binding"], responses=self.p["blank"])
        self.assertIsNone(review8.grade(self.d, r)["articles"][0]["tentative"])

    def test_no_automatic_average(self):
        r = dict(
            binding=self.p["binding"],
            responses={
                "q": dict(s0=sample()),
                "g": dict(s0=sample(r=dict.fromkeys(depth.DIMS, 2))),
            },
        )
        self.assertIsNone(review8.grade(self.d, r)["articles"][0]["tentative"])

    def test_heading_route(self):
        r = review8.demo()
        self.assertTrue(r["gate"]["fields"])
        self.assertEqual(len(r["legacy"]["ds"]), 9)
        self.assertIsNone(r["result"]["articles"][0]["tentative"])

    def test_quote_support_route(self):
        d = {**TASK, "texts": list(PAIR)}
        p = review8.plan(d)
        r = dict(
            binding=p["binding"],
            responses={
                m: dict(s0=sample(), s1=sample(), p0=pick(), p1=pick("乙"))
                for m in io.DUO
            },
        )
        self.assertEqual(review8.grade(d, r)["pair"]["priority_to_check"], 1)
        r["responses"]["q"]["p1"] = pick("乙", 123)
        self.assertIsNone(review8.grade(d, r)["pair"]["priority_to_check"])

    def test_no_live_long(self):
        d = {**self.d, "texts": ["句。" * 7000]}
        with (
            patch.object(review8, "check_now", side_effect=AssertionError),
            self.assertRaises(ValueError),
        ):
            review8.live(d)

    def test_inert_json(self):
        raw = "</script><img src=x>"
        s = offline8.encode({"s": raw})
        self.assertNotIn("<", s)
        self.assertEqual(io.unpack(s)["s"], raw)


class ReturnChecks(unittest.TestCase):
    def entry(self, slot="R1", index=0):
        rows = blind8.blank(slot)
        r = rows[index]
        r.update(理由="仅作本地回归测试。", 把握="2", 句号="1")
        if r["任务"] == "单篇":
            r.update(档位="3", **dict.fromkeys(depth.DIMS, "2"))
        if r["任务"] == "比较":
            r.update(结论="甲")
        if r["任务"] == "核句":
            r.update(结论="无", 句号="0")
        return rows

    def test_empty(self):
        self.assertEqual(blind8.parse_return("R1", blind8.blank("R1")), {})

    def test_partial(self):
        for index in [0, 10, 23, 50]:
            self.assertEqual(len(blind8.parse_return("R1", self.entry(index=index))), 1)

    def test_mirror(self):
        r1, r2 = map(blind8.kit, blind8.SLOTS)
        self.assertEqual({r[0] for r in r1}, {r[0] for r in r2})
        self.assertFalse({r[2]["ticket"] for r in r1} & {r[2]["ticket"] for r in r2})
        x, y = [
            dict((key, flip) for key, flip, p in items if p["kind"] == blind8.B)
            for items in (r1, r2)
        ]
        self.assertEqual(sum(x[k] != y[k] for k in x), 20)

    def test_blind_fields(self):
        for _, _, doc in blind8.kit("R1"):
            self.assertEqual(
                set(doc), {"section", "ticket", "kind", "case", "body", "stamp"}
            )

    def test_slot_conflict(self):
        with self.assertRaises(ValueError):
            blind8.parse_return("R2", self.entry())

    def test_short_file(self):
        with self.assertRaises(ValueError):
            blind8.parse_return("R1", self.entry()[1:])

    def test_out_of_range(self):
        for patchset in [
            dict(档位="6"),
            dict(证据="-1"),
            dict(句号="9999"),
            dict(把握="0"),
            dict(理由=""),
            dict(材料指纹="H0"),
        ]:
            r = self.entry()
            r[0].update(**patchset)
            with self.assertRaises(ValueError):
                blind8.parse_return("R1", r)

    def test_ties_require_zero(self):
        r = self.entry(index=10)
        r[10]["结论"] = "平"
        with self.assertRaises(ValueError):
            blind8.parse_return("R1", r)
        r[10]["句号"] = "0"
        self.assertTrue(blind8.parse_return("R1", r))

    def test_candidates_limited(self):
        r = self.entry(index=50)
        r[50].update(结论="有", 句号="9999")
        with self.assertRaises(ValueError):
            blind8.parse_return("R1", r)

    def test_full_alignment(self):
        both = []
        for slot in blind8.SLOTS:
            r = blind8.blank(slot)
            for j, (key, flip, z) in enumerate(blind8.kit(slot)):
                if z["kind"] == blind8.A:
                    r[j].update(档位="2", 句号="1", **dict.fromkeys(depth.DIMS, "2"))
                elif z["kind"] == blind8.B:
                    r[j].update(结论="甲乙"[flip], 句号="1")
                else:
                    r[j].update(结论="无", 句号="0")
                r[j].update(把握="1", 理由="合并程序自测专用。")
            both.append(blind8.parse_return(slot, r))
        result = blind8.compare_returns(*both)["stages"]
        self.assertTrue(all(result[k]["same"] == 10 for k in "ABCEF"))
        self.assertEqual(result["D"]["same"], 143)

    def test_no_answers_in_kit(self):
        bundle = blind8.emit("R1")
        self.assertEqual(set(bundle), {"材料.md", "答题.csv", "说明.md", "评阅.html"})
        for s in ('"target":', '"writer":', '"solution":', '"model":', '"adjustment":'):
            self.assertNotIn(s, bundle["评阅.html"].decode())
        self.assertIn("connect-src 'none'", bundle["评阅.html"].decode())

    def test_files_no_pwd(self):
        blobs = blind8.emit("R2")
        self.assertNotIn(str(io.ROOT).encode(), b"".join(blobs.values()))


class Separation(unittest.TestCase):
    def test_unseen_record_sources(self):
        r = refine8.new_items()
        self.assertEqual(len({x["ref"] for x in r.values()}), 10)
        self.assertEqual(sum(x["answer"] == "否" for x in r.values()), 5)

    def test_rendering_symmetry(self):
        self.assertTrue(refine8.balance())

    def test_orientations(self):
        items = transfer.items()
        locked = transfer.jobs()
        jobs = refine8.jobs()
        for i in items:
            for j in range(2):
                self.assertEqual(
                    locked[f"{i}-open-audit-{j}"]["flip"],
                    jobs[f"{i}-posture-{j}"]["flip"],
                )

    def test_no_answers_in_questions(self):
        for i in refine8.new_items():
            d, ts, _ = refine8.packet(i, "given")
            self.assertTrue(all(t not in refine8.facts(d) for t in ts))
            self.assertTrue(all(s not in refine8.posture(d, ts) for s in d["sources"]))

    def test_match(self):
        for z in ("是", "否"):
            self.assertEqual(refine8.select([z], [z, "缺"]), 0)
            self.assertEqual(refine8.select(["缺"], [z, "缺"]), 1)
            self.assertEqual(refine8.select([z], [z, z]), 2)
            self.assertEqual(refine8.select([], []), 4)
            self.assertEqual(refine8.select(["疑"], [z, "缺"]), 3)

    def test_disagreement(self):
        self.assertEqual(refine8.select(["否"], ["是", "缺"]), 3)

    def test_two_texts(self):
        x = refine8.parse('{"a":"是","b":"缺","why":"识别稿件立场。"}', "posture", 1)
        self.assertEqual(x["labels"], ["缺", "是"])
        self.assertFalse(refine8.parse("{}", "facts")["valid"])

    def test_adapter_reset(self):
        with self.assertRaises(ValueError):
            with extend8.supplemental():
                self.assertEqual(intake.module("refine"), refine8)
                raise ValueError("测试清理")
        with self.assertRaises(ValueError):
            intake.module("refine")

    def test_extra_anchors(self):
        docs = transfer.provenance()
        for i, r in refine8.new_items().items():
            self.assertTrue(
                set(r["anchors"].split()) <= set(docs[r["ref"]]["anchors"].split())
            )

    def test_equal_calls(self):
        z = refine8.jobs()
        self.assertEqual(sum(len(h["models"]) for h in z.values()), 320)
        self.assertEqual(sum(1 for r in z.values() if r["kind"] == "posture"), 60)
        self.assertEqual(sum(1 for r in z.values() if r["kind"] == "facts"), 60)


class ScaleSensitivity(unittest.TestCase):
    def test_all_ordered_edges(self):
        lookup = reader8.catalog()
        levels = set()
        n = 0
        for idx, v in enumerate(itertools.product(range(5), repeat=6)):
            levels.add(lookup[idx])
            for j in range(6):
                if v[j] == 4:
                    continue
                higher = idx + 5 ** (5 - j)
                if lookup[higher] < lookup[idx]:
                    self.fail((v, j))
                n += 1
        self.assertEqual(len(lookup), 15625)
        self.assertEqual(levels, set("12345"))
        self.assertEqual(n, 75000)

    def test_catalog_alignment(self):
        lookup = reader8.catalog()
        for index, v in enumerate(itertools.product(range(5), repeat=6)):
            if int(lookup[index]) != depth.ordinal(list(v)):
                self.fail(v)
            if (
                depth.points(v)
                != (4 * v[0] + 3 * v[1] + 3 * v[2] + 4 * v[3] + 3 * v[4] + 3 * v[5])
                * 1.25
            ):
                self.fail(v)

    def test_all_high_but_one(self):
        for j in range(6):
            x = [4] * 6
            x[j] = 2
            self.assertLess(depth.ordinal(x), 5)

    def test_specific_change(self):
        self.assertEqual(diag.difference("333333", "233333", (0,))[1], 1)
        self.assertEqual(diag.difference("444444", "222222", (4, 5))[1], 0)
        self.assertEqual(diag.difference("233333", "333333", (0,))[1], -1)
        self.assertIsNone(diag.difference("333333", "222222", ())[1])

    def test_specificity_bounds(self):
        rs = [
            dict(topic="A", paired=True, contrast=1, **dict.fromkeys(depth.DIMS, 1)),
            dict(topic="B", paired=False, contrast=None),
        ]
        v = diag.estimate(rs, True)
        self.assertEqual(v["bound"], [-3.5, 4.5])
        self.assertEqual(v["ci"], [1.0, 1.0])
        self.assertLess(v["nonempty"], 10000)

    def test_alert_absolute_magnitude(self):
        self.assertEqual(
            diag.overlap(["－１．３５％", "1,350.00", "-1.355"], "1.35"), [1, 3]
        )
        self.assertEqual(diag.overlap(["1.35501", "11.35"], "1.35"), [])

    def test_mention_is_only_a_pointer(self):
        texts = ["应收账款增加12万元。", "净负债下降2万元。"]
        self.assertEqual(diag.locate([], texts, "14-2")["look_first"], 1)
        self.assertEqual(diag.locate([], texts[::-1], "14-2")["look_first"], 2)
        self.assertIsNone(diag.locate(["原文有12万元"], texts, "14-2")["look_first"])
        self.assertIsNone(diag.locate([], texts * 1, "10-2")["look_first"])
        self.assertIsNone(
            diag.locate([], [texts[0], texts[1] + "无关值为12。"], "14-2")["look_first"]
        )

    def test_no_hints_for_unsupplied_checks(self):
        with self.assertRaises(ValueError):
            diag.offline({**TASK, "texts": [TEXT]})

    def test_original_offsets(self):
        user = io.read(io.V / "examples/paired.json")
        h = diag.offline(user)["tasks"][0]
        e = h["evidence"][0][0]
        self.assertEqual(user["texts"][0][e["start"] : e["end"]], e["text"])
        self.assertEqual(h["look_first"], 1)
        self.assertFalse(h["also_in_source"])

    def test_known_formulas_not_passed_to_judges(self):
        d = io.read(io.V / "examples/paired.json")
        s = review8.plan(d)
        self.assertTrue(
            all(
                d["checks"][0]["expr"] not in v["prompt"]
                for v in s["requests"].values()
            )
        )


class CaseTools(unittest.TestCase):
    def setUp(self):
        self.d = io.read(io.V / "examples/closed.json")
        self.p = split8.plan(self.d)

    def test_split_example(self):
        self.assertEqual(split8.inputs("MC"), self.d)
        self.assertEqual(len(self.p["requests"]), 4)

    def test_split_blank(self):
        x = split8.combine(
            self.d, dict(binding=self.p["binding"], responses=self.p["blank"])
        )
        self.assertEqual(x["priority_for_review"], ["需复核"] * 2)

    def test_split_match(self):
        f = lambda z: json.dumps({"answer": z, "why": "独立识别资料条件"})
        s = lambda a, b: json.dumps(dict(a=a, b=b, why="只判断匿名意见"))
        d = dict(
            source1=f("否"), source2=f("缺"), order1=s("否", "缺"), order2=s("缺", "否")
        )
        r = dict(binding=self.p["binding"], responses={m: d.copy() for m in io.DUO})
        self.assertEqual(
            split8.combine(self.d, r)["priority_for_review"], ["第一稿", "第二稿"]
        )
        r["responses"]["q"]["order2"] = s("否", "缺")
        self.assertEqual(
            split8.combine(self.d, r)["priority_for_review"], ["需复核", "需复核"]
        )

    def test_invalid_binding(self):
        changed = dict(self.d, alternative="口径已变")
        with self.assertRaises(ValueError):
            split8.combine(
                changed, dict(binding=self.p["binding"], responses=self.p["blank"])
            )

    def test_reject_non_counterfactual(self):
        with self.assertRaises(ValueError):
            split8.plan(dict(self.d, alternative=self.d["sources"][-1]))

    def test_manual_review(self):
        self.assertEqual(
            reader8.check(
                dict(
                    origin="manual",
                    version="8.0",
                    case={**TASK, "texts": [TEXT]},
                    reading=io.unpack(sample()),
                )
            )["level"],
            4,
        )
        with self.assertRaises(ValueError):
            reader8.check(
                dict(
                    origin="R1",
                    version="8.0",
                    case={**TASK, "texts": [TEXT]},
                    reading=io.unpack(sample()),
                )
            )

    def test_manual_revoke(self):
        article = "依据是前两年样本。\\n# 结论\\n再查合并范围。".replace("\\n", "\n")
        r = reader8.check(
            dict(
                origin="manual",
                version="8.0",
                case={**TASK, "texts": [article]},
                reading=io.unpack(sample()),
            )
        )
        self.assertIsNone(r["level"])
        self.assertIn(r["guard"], ("heading", "label"))

    def test_manual_offline(self):
        out = reader8.render().decode()
        self.assertIn("connect-src 'none'", out)
        self.assertNotIn("https://", out)
        self.assertNotIn("<script src=", out)
        self.assertNotIn("fetch(", out)


class Missingness(unittest.TestCase):
    def test_incomplete_not_dropped(self):
        v = [dict(saved=True, v=1), dict(saved=False, v=0)]
        self.assertEqual(missing8.atomic(v, lambda r: r["v"]), (1, 0, 1))
        v[0]["v"] = 0
        self.assertEqual(missing8.atomic(v, lambda r: r["v"]), (1, 0, 0))

    def test_recorded_error_fixed(self):
        self.assertEqual(
            missing8.atomic([dict(saved=True)], lambda r: False), (0, 0, 0)
        )

    def test_shared_stance_constraint(self):
        in1 = [
            dict(saved=False, kind="facts", labels=[], state=k)
            for k in ("given", "open")
        ]
        agree = [
            dict(saved=True, kind="posture", labels=["是", "缺"], turn=j)
            for j in (0, 1)
        ]
        self.assertEqual(missing8.recombine(in1 + agree), (2, 0, 1))
        agree[1]["labels"] = ["否", "缺"]
        self.assertEqual(missing8.recombine(in1 + agree), (2, 0, 0))

    def test_tie_cannot_give_choice(self):
        fs = [
            dict(saved=True, kind="facts", labels=["是"], state=k)
            for k in ("given", "open")
        ]
        stance = [dict(saved=False, kind="posture", labels=[], turn=j) for j in (0, 1)]
        self.assertEqual(missing8.recombine(fs + stance), (2, 0, 0))


class Distribution(unittest.TestCase):
    def test_names(self):
        for z in (
            "../outside",
            "/etc/foo",
            "./test",
            "test//a",
            "../a",
            "D:\\file",
            "a\\b",
            "a\nb",
            "",
        ):
            with self.assertRaises(ValueError):
                release8.safe_name(z)
        self.assertEqual(release8.safe_name("code/查看实验.html"), "code/查看实验.html")

    def test_unsafe_member(self):
        with TemporaryDirectory() as d:
            t = Path(d)
            (t / "v").mkdir()
            io.fresh(t / "v" / "a", b"ok")
            self.assertEqual(release8.file_bytes(t, "v/a"), b"ok")
            (t / "u").symlink_to(t / "v", target_is_directory=True)
            with self.assertRaises(ValueError):
                release8.file_bytes(t, "u/a")
            with self.assertRaises(ValueError):
                list(release8.walk(t))

    def test_offline_hook(self):
        for event in (
            "socket.connect",
            "socket.sendto",
            "subprocess.Popen",
            "os.system",
        ):
            with self.assertRaises(RuntimeError):
                verify8.offline(event, ())
        with self.assertRaises(RuntimeError):
            verify8.offline("open", ("test.key",))

    def test_zip_stable(self):
        a = {"code/demo.md": b"A", "abc": b"B"}
        self.assertEqual(
            bundle8.zip_bytes(a), bundle8.zip_bytes(dict(reversed(list(a.items()))))
        )
        with self.assertRaises(ValueError):
            bundle8.zip_bytes({"../oops": b""})

    def test_no_secrets(self):
        with self.assertRaises(ValueError):
            bundle8.scan({"demo": ("sk-" + "unusedfixture" * 3).encode()})
        bundle8.scan({"demo": b"safe"})

    def test_omission_in_results(self):
        with TemporaryDirectory() as d:
            f = Path(d)
            data = {"one": b"value"}
            io.fresh(f / "one", b"value")
            analyse8.compare(f, data)
            io.fresh(f / "two", b"")
            with self.assertRaises(ValueError):
                analyse8.compare(f, data)


class DiagnosticMethods(unittest.TestCase):
    def test_shared_context(self):
        c = ["提示。甲句。结尾。", "提示。乙句。结尾。"]
        d = compare8.changes(c)
        self.assertEqual(d["status"], "local")
        self.assertEqual(d["changed_window"], [1, 1])
        self.assertEqual(d["passages"][0][0]["text"], "甲句。")
        self.assertEqual(compare8.changes(c[::-1])["passages"], d["passages"][::-1])

    def test_single_deletion(self):
        d = compare8.changes(["提示。甲句。结尾。", "提示。结尾。"])
        self.assertEqual(d["status"], "local")
        self.assertEqual(d["passages"][1], [])

    def test_multiple_distant_edits(self):
        c = ["同。甲。中。一。二。三。尾。", "同。乙。中。一。二。四。尾。"]
        self.assertEqual(compare8.changes(c)["status"], "read_all")

    def test_no_common_source(self):
        self.assertEqual(compare8.changes(["缺口。", "推导。"])["status"], "read_all")

    def test_identical_content(self):
        self.assertEqual(
            compare8.changes(["甲。\\n乙。".replace("\\n", "\n"), "甲。乙。"])[
                "status"
            ],
            "same",
        )

    def test_no_hidden_winner(self):
        out = compare8.changes(PAIR)
        self.assertTrue(
            set(out).isdisjoint(["winner", "target", "quality", "score", "choice"])
        )

    def test_same_side_counts_for_both(self):
        obs = dict(
            op=">=",
            threshold="10",
            ref_x="10",
            ref_y="12",
            x="11",
            y="11",
            numeric=True,
            id="demo",
            state="equal",
            model="q",
            key="fixture",
            turn=0,
            saved=True,
            valid=True,
            vote=2,
            target=2,
            correct=True,
            verified=False,
            exact=False,
            derived_hit=True,
        )
        r = diag.pivotal(obs, "E")
        self.assertTrue(r["weaker_verified"])
        self.assertFalse(r["verified"])
        different = diag.pivotal(dict(obs, x="5", y="6"), "E")
        self.assertFalse(different["weaker_verified"])
        self.assertTrue(different["consistent_and_correct"])

    def test_only_live_hypotheses(self):
        obs = dict(
            ref_dead=3,
            dead=3,
            dead_ok=True,
            ref_x="010",
            ref_y="110",
            x="011",
            y="001",
            filled=True,
            id="demo",
            state="left",
            model="g",
            key="fixture",
            turn=0,
            saved=True,
            valid=True,
            vote=0,
            target=0,
            correct=True,
            verified=False,
            exact=False,
            derived_hit=True,
        )
        self.assertTrue(diag.pivotal(obs, "F")["weaker_verified"])
        self.assertFalse(
            diag.pivotal(dict(obs, dead=2, dead_ok=False), "F")["weaker_verified"]
        )


if __name__ == "__main__":
    unittest.main()
