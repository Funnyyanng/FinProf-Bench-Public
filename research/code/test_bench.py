"""Run with python3 -B -m unittest -v test_bench or use verify.py."""

import unittest
from fractions import Fraction
from core import evaluate, unpack, segments, ROOT, safe, select, interval
from rules import merge, parse, valid_vector, score_full, normalize
from dataset import historical, mainjobs, flow
from receipts import eligible, receipt, validate_order, verify_receipts
from audit import inspect
from style import admissible
from controlled import amount, check_quote, choose
import run


class Inputs(unittest.TestCase):
    def test_exact(self):
        self.assertEqual(evaluate("0.52-(-0.26)"), Fraction(39, 50))

    def test_forbidden(self):
        for x in [
            "",
            "True",
            "f()",
            "3**4",
            "4/0",
            "1e2",
            "1_000",
            "1//2",
            "a+b",
            "2" * 181,
            "(",
        ]:
            with self.subTest(x=x), self.assertRaises(ValueError):
                evaluate(x)

    def test_json(self):
        for bad in ['{"x":1,"x":2}', "[Infinity]", "NaN", "[1]junk"]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                unpack(bad)

    def test_csv(self):
        for s in ["=X", " @x", "＋1", "-2", "\t1", "　-3"]:
            self.assertTrue(safe(s).startswith("'"))

    def test_offsets(self):
        t = "甲1.07亿。 \n 乙；再查！"
        p = segments(t)
        self.assertEqual(len(p), 3)
        for x in p.values():
            self.assertEqual(t[x["start"] : x["end"]], x["text"])

    def test_blank(self):
        with self.assertRaises(ValueError):
            segments(" \n")

    def test_sample(self):
        self.assertEqual(
            [
                flow()[k]
                for k in [
                    "total",
                    "head",
                    "eligible",
                    "within_length",
                    "pairs",
                    "clusters",
                ]
            ],
            [150, 125, 102, 48, 38, 36],
        )

    def test_cutoff(self):
        r = dict(
            id="k",
            left_sha="x",
            right_sha="y",
            fields=True,
            finished=True,
            ratio=Fraction(115, 100),
        )
        self.assertEqual(select([r], 115), [r])
        for tag in ("finished", "fields"):
            self.assertEqual(select([dict(r, **{tag: False})], 115), [])
        self.assertEqual(
            select([dict(r, ratio=r["ratio"] + Fraction(1, 100000))], 115), []
        )

    def test_no_leak(self):
        a = dict(id="a", domain="c", cluster="h", sources=["aa"], hashes=["bb"])
        b = dict(id="b", domain="d", cluster="i", sources=["cc"], hashes=["dd"])
        self.assertTrue(admissible(a, b))
        for k in a:
            self.assertFalse(admissible(a, dict(b, **{k: a[k]})))

    def test_boundaries(self):
        for v, out in [
            ("105.005", "verified"),
            ("105.0051", "contradiction"),
            ("104.99499", "contradiction"),
        ]:
            self.assertEqual(inspect("PC1", f"终端销量={v}万件\n判断=A")["status"], out)

    def test_examples(self):
        for suffix, expected in [
            ("", "verified"),
            ("-conflict", "contradiction"),
            ("-unknown", "unverified"),
        ]:
            text = (ROOT / "examples" / ("PC1" + suffix + ".txt")).read_text(
                encoding="utf-8"
            )
            r = inspect("PC1", text)
            self.assertEqual(r["status"], expected)
            if suffix == "-conflict":
                self.assertIn("equation", [x["check"] for x in r["items"]])
                self.assertIn("option_repeat", [x["check"] for x in r["items"]])

    def test_unbound(self):
        self.assertEqual(
            inspect("-", "终端销量=105万件\n判断=A")["status"], "unverified"
        )

    def test_decoy_number(self):
        self.assertEqual(
            inspect("PC1", "终端销量=95万件\n判断=A\n对照值=105万件")["status"],
            "contradiction",
        )

    def test_unit(self):
        self.assertEqual(amount("100", "基点"), amount(1, "百分点"))
        self.assertNotEqual(amount(1, "百分点"), amount(1, "%"))
        self.assertEqual(
            check_quote("产量", amount(2, "万片"), "产量为2片"), "conflict"
        )
        self.assertEqual(
            check_quote("产量", amount(2, "万片"), "产量为2片或2万片"), "unresolved"
        )

    def test_unknown(self):
        self.assertIsNone(choose(None, []))
        self.assertEqual(choose([[1], [-1]], [dict(options=[1, -1])]), "D")


class Votes(unittest.TestCase):
    def test_schema(self):
        self.assertEqual(
            parse(dict(status="ok", finish="stop", content='```json\n{"k":1}\n```')),
            {"k": 1},
        )
        for s in ("length", "cancelled", None):
            self.assertFalse(parse(dict(status="ok", finish=s, content='{"k":1}')))

    def test_positions(self):
        self.assertEqual(merge("left", "right"), ("left", "stable_direction"))
        self.assertEqual(merge("right", "left"), ("right", "stable_direction"))
        self.assertEqual(merge("left", "left"), ("review", "same_position"))
        self.assertEqual(merge("tie", "tie"), ("tie", "stable_tie"))
        self.assertEqual(merge("tie", "left"), ("review", "tie_switch"))

    def test_no_forced(self):
        for x in ("left", "right", "tie", "review", "insufficient", None):
            for u in ("insufficient", "review", None):
                self.assertEqual(merge(x, u)[0], "review")
                self.assertEqual(merge(u, x)[0], "review")

    def test_commutation(self):
        for a in ("left", "right", "tie", "review", "insufficient", None):
            for b in ("left", "right", "tie", "review", "insufficient", None):
                self.assertEqual(merge(a, b)[0], normalize(merge(b, a)[0], 1))

    def test_bounds(self):
        self.assertTrue(valid_vector([1, 0, 0, 0, 3], {1: "s"}, 3))
        for x in (
            [0, 0, 0, 0, 4],
            [0, 0, 0, -1, 0],
            [True, 0, 0, 0, 1],
            [1],
            [1, 0, 9, 0, 2],
        ):
            self.assertFalse(valid_vector(x, {1: "s"}, 3))
        self.assertFalse(valid_vector([0, 0, 0, 0, 1], {}, 3))

    def test_support(self):
        j = mainjobs()[0]["source"]
        r = dict(
            a=[0, 0, 0, 2, 1],
            b=[0] * 5,
            d="一",
            q="一",
            rd="需要核实额外的财务信息",
            rq="现金流量与合同条件都需核验",
        )
        self.assertIsNone(score_full(j, r, "d")["accepted"])
        self.assertEqual(score_full(j, r, "q")["accepted"], "left")
        self.assertIsNone(score_full(j, dict(r, rq=r["rd"]), "q")["accepted"])
        self.assertIsNone(score_full(j, dict(r, a=[1, 0, 0, 0, 0]), "q")["accepted"])

    def test_observations(self):
        self.assertEqual(
            len({(j["source"]["id"], j["source"]["order"]) for j in mainjobs()}), 76
        )

    def test_bootstrap(self):
        self.assertEqual(interval([dict(cluster="s")], len)["valid"], 0)
        self.assertEqual(
            interval([dict(cluster="a"), dict(cluster="b")], len, 100)["lo"], 2
        )

    def test_duplicate_event(self):
        for events in (["a", "a"], ["b"], ["a", "b"], []):
            with self.assertRaises(ValueError):
                validate_order(events, {"a": {}})

    def test_recovery(self):
        x = dict(
            status="incomplete",
            content="",
            stop="max_output_tokens",
            reasoning=12288,
            output=12288,
        )
        self.assertTrue(eligible(x))
        self.assertFalse(eligible(dict(x, content="{}")))
        y = dict(status="completed", content="valid")
        self.assertEqual(receipt({"a": y, "a-recovery": x}, "a", True), y)
        with self.assertRaises(ValueError):
            receipt({"a": y, "a-capacity": y}, "a", True, True)

    def test_public_attempts(self):
        m, t = verify_receipts()
        self.assertEqual(
            (m["positions"], len(t), m["count"]["completed"], m["count"]["incomplete"]),
            (76, 83, 76, 4),
        )
        self.assertEqual(sum(r["route"] == "recovery" for r in t), 3)
        self.assertEqual(sum(r["route"] == "capacity" for r in t), 4)
        self.assertEqual(len({r["key"] for r in t if r["status"] == "completed"}), 76)

    def test_network_guard(self):
        for event in (
            "socket.connect",
            "socket.getaddrinfo",
            "subprocess.Popen",
            "os.system",
        ):
            with self.assertRaises(RuntimeError):
                run.offline(event, ())


class Reconstruction(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s, cls.files = run.build()

    def test_paths(self):
        self.assertEqual(len(self.files), 32)
        self.assertTrue(all("/" not in k for k in self.files))

    def test_conservation(self):
        for v in self.s["methods"].values():
            for k in ["depth", "quality"]:
                x = v[k]
                self.assertEqual(
                    x["direction"]
                    + x["tie"]
                    + x["missing"]
                    + x["insufficient"]
                    + x["dispute"],
                    38,
                )
                self.assertEqual(x["stable"] + x["review"], 38)

    def test_overlap(self):
        self.assertEqual(
            [
                len(self.s["joint"][k])
                for k in ["directional", "opposite", "either", "both", "depth_strict"]
            ],
            [26, 6, 9, 1, 22],
        )

    def test_shared(self):
        self.assertEqual(self.s["shared"]["astra"]["n"], 23)
        self.assertEqual(self.s["shared"]["fixed"]["n"], 20)

    def test_reversal(self):
        z = self.s["controlled"]["flip"]
        self.assertEqual(
            [
                z[k]["flip"]
                for k in (
                    "reverse_ds",
                    "reverse_km",
                    "assist_ds",
                    "assist_km",
                    "assist_phrase_rule",
                )
            ],
            [0, 0, 40, 39, 49],
        )
        self.assertNotIn("astra", z)

    def test_errors(self):
        z = self.s["controlled"]["errors"]
        for m in ["ds", "km"]:
            for arm in z.values():
                d = arm[m]
                self.assertGreaterEqual(d["raw_escape"], d["guarded_escape"])
                self.assertEqual(d["raw_kept"], d["guarded_kept"])
        self.assertEqual(z["units"]["ds"]["guarded_kept"], 23)

    def test_grades(self):
        x = self.s["history"]["v8"]
        self.assertEqual(
            (x["n"], x["same3"], x["rank"]["agree"], x["rank"]["disagree"]),
            (135, 102, 36, 44),
        )
        self.assertEqual(x["route"]["lost_pass"], 0)
        self.assertEqual(sum(x["route"]["removed"].values()), 11)

    def test_book(self):
        import bench
        from dataset import historical

        h = self.files["基准题本.html"].decode()
        rubric, guides = bench.definitions()
        self.assertEqual(h.count('<article id="case-'), 50)
        self.assertEqual(h.count("<optgroup"), 10)
        self.assertEqual(h.count("<section data-item"), 24)
        self.assertNotIn("<script src", h)
        self.assertEqual(h.count("评审对照.html#pair-"), 38)
        for i in guides:
            self.assertEqual(h.count(f'<article id="case-{i}"'), 1)
            self.assertEqual(h.count(f'<option value="{i}"'), 1)
            self.assertEqual(
                h.count(f'评审对照.html#pair-{i}"'), int(i in historical())
            )
        for k in rubric:
            self.assertEqual(h.count(f'<section data-item="{k}"'), 1)

    def test_html(self):
        h = self.files["评审对照.html"].decode()
        for i in historical():
            self.assertEqual(h.count('article id="' + i + '"'), 1)
        self.assertNotIn("<script src=", h)

    def test_layout(self):
        s = self.s["bias"]["astra"]
        self.assertEqual(
            [s[a]["projection"]["same"] for a in ("depth", "quality")], [16, 20]
        )

    def test_cases(self):
        self.assertEqual(
            self.s["opening"], dict(qoq=17.62, yoy=16.14, flat_drop=14.98, stress=-5.90)
        )
        x = unpack(self.files["examples.json"])
        self.assertEqual(x["PD1"]["cash_shortfall"], 50000)

    def test_anchor_not_rationale(self):
        self.assertEqual(self.s["anchors"]["astra"]["error"]["hit_both"], 2)
        self.assertEqual(self.s["anchors"]["astra"]["boundary"]["hit_both"], 9)


if __name__ == "__main__":
    unittest.main()
