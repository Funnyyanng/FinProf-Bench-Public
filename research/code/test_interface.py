"""New usage paths. Filled-in item scores below are synthetic fixtures, never human results."""

from tempfile import TemporaryDirectory
from pathlib import Path
import unittest
from core import ROOT, unpack, sha, read
from dataset import population, historical, full_text, data, mainjobs
from receipts import as_record, receipt
from rules import parse
import bench, suite


class Interface(unittest.TestCase):
    def setUp(self):
        self.x = historical()["XU2"]["texts"]
        self.bl = bench.template("XU2", self.x[0])
        self.r = ROOT / "examples" / "XU2"

    def test_card(self):
        for k in population()[0]:
            c = bench.card(k)
            self.assertEqual(c["guide"]["id"], k)
            self.assertEqual(len(c["commission"]["sources"]), 3)
            self.assertEqual(len(c["coverage"]), 5)

    def test_prompts(self):
        out = suite.stimuli()
        self.assertEqual(len(out), 50)
        for name, content in out.items():
            msg = unpack(content)
            self.assertEqual(set(msg), {"system", "user"})
            self.assertEqual(
                sha(msg["system"] + "\n" + msg["user"]),
                next(iter(population()[1][name[:-5]].values()))["prompt_sha"],
            )

    def test_no_implicit_fill(self):
        z = bench.profile("XU2", self.x[0], self.bl)
        self.assertEqual(len(z["dimensions"]), 8)
        self.assertTrue(all(v["mean"] is None for v in z["dimensions"].values()))

    def test_partial(self):
        self.bl["reviewer"] = "fixture"
        for j, n in enumerate(("D1", "D2", "D3")):
            self.bl["items"][n].update(
                score=2 + j, line=19, source=1, reason="测试资料只用于程序核对"
            )
        x = bench.profile("XU2", self.x[0], self.bl)
        self.assertEqual(x["dimensions"]["分析深度"]["mean"], 3)
        self.assertEqual(x["n_scored"], 3)
        self.assertIsNone(x["dimensions"]["事实证据"]["mean"])

    def test_bind(self):
        with self.assertRaises(ValueError):
            bench.profile("XU2", self.x[1], self.bl)
        with self.assertRaises(ValueError):
            bench.profile("PC1", self.x[0], self.bl)

    def test_invalid_items(self):
        self.bl["reviewer"] = "fixture"
        for score, line, source in [
            (5, 2, 1),
            (3, 0, 1),
            (3, 3999, 1),
            (3, 3, 4),
            (True, 3, 1),
            (4, 2, 0),
        ]:
            self.bl["items"]["D3"].update(
                score=score, line=line, source=source, reason="测试资料只用于程序核对"
            )
            with self.assertRaises(ValueError):
                bench.profile("XU2", self.x[0], self.bl)

    def test_required_content(self):
        self.bl["reviewer"] = "fixture"
        self.bl["items"]["C1"].update(
            score=3, line=2, source=1, reason="测试资料只用于程序核对"
        )
        self.bl["coverage"] = [True] * 5
        with self.assertRaises(ValueError):
            bench.profile("XU2", self.x[0], self.bl)
        self.bl["coverage"][-1] = False
        self.assertEqual(bench.profile("XU2", self.x[0], self.bl)["n_scored"], 1)

    def test_no_answer_leak(self):
        doc, forms = bench.create("XU2", self.x, True)
        for o in (0, 1):
            msg = unpack(doc["comparison/vote%d.json" % o])
            self.assertEqual(
                msg["messages"][1]["content"], full_text("XU2", "natural", o)
            )
            self.assertNotIn("guide", msg)
            self.assertIsNone(unpack(forms["answers/vote%d.json" % o])["response"])

    def test_replay_agreement(self):
        self.assertEqual(bench.demo()["result"]["depth"]["decision"], "right")
        for j in mainjobs():
            i = j["source"]["id"]
            o = j["source"]["order"]
            prompt = bench.request(i, historical()[i]["texts"], o)
            self.assertEqual(j["prompt"], prompt["prompt_sha"])
            if i == "XU2":
                record = receipt(data("max.json"), j["key"], True, True)
                self.assertEqual(
                    parse(as_record(record)), read(self.r / f"vote{o}.json")["response"]
                )

    def test_unknown_finish(self):
        self.assertFalse(bench.screen("XU2", self.x, False)["selected"])
        self.assertTrue(bench.screen("XU2", self.x, True)["selected"])

    def test_exclusion(self):
        z = bench.screen("XU2", [self.x[0], self.x[1] + "\n100+8=102"], True)
        self.assertFalse(z["selected"])
        self.assertEqual(z["documents"][1]["status"], "contradiction")
        with self.assertRaises(ValueError):
            bench.screen("XU2", [self.x[0]] * 2, True)
        with self.assertRaises(ValueError):
            bench.screen("XU2", [""], True)

    def test_missed_vote(self):
        forms = [read(self.r / f"vote{o}.json") for o in range(2)]
        forms[0]["response"] = None
        self.assertEqual(
            bench.pair_review("XU2", self.x, forms)["merged"]["depth"]["decision"],
            "review",
        )
        with self.assertRaises(ValueError):
            bench.pair_review("XU2", self.x, forms[::-1])

    def test_distinct_reasons(self):
        for state in (
            "missing",
            "invalid",
            "both_insufficient",
            "stable_tie",
            "same_position",
        ):
            forms = [read(self.r / f"vote{o}.json") for o in range(2)]
            if state == "missing":
                forms[0]["response"] = None
            elif state == "invalid":
                forms[1]["response"]["a"][0] = 999
            else:
                for f in forms:
                    f["response"]["d"] = {
                        "both_insufficient": "不足",
                        "stable_tie": "相当",
                        "same_position": "一",
                    }[state]
            z = bench.pair_review("XU2", self.x, forms)
            self.assertEqual(z["merged"]["depth"]["reason"], state)
            self.assertEqual(z["merged"]["depth"]["stable"], state == "stable_tie")
            if state not in ("missing", "invalid"):
                self.assertEqual(z["merged"]["quality"]["decision"], "right")

    def test_roundtrip(self):
        with TemporaryDirectory() as d:
            dst = Path(d) / "workspace"
            bench.save(dst, bench.create("XU2", self.x, True))
            self.assertEqual(
                bench.collect(dst)["pair"]["merged"]["depth"]["decision"], "review"
            )
            for n in range(2):
                f = f"vote{n}.json"
                (dst / "answers" / f).write_bytes((self.r / f).read_bytes())
            z = bench.collect(dst)
            self.assertEqual(z["pair"]["merged"], bench.demo()["result"])
            self.assertEqual(z["profiles"]["M001"]["n_scored"], 0)
            (dst / "single/M001.json").write_bytes(b"{}")
            with self.assertRaises(ValueError):
                bench.collect(dst)
            with self.assertRaises(ValueError):
                bench.save(dst, ({}, {}))

    def test_single(self):
        with TemporaryDirectory() as d:
            dst = Path(d) / "workspace"
            bench.save(dst, bench.create("XU2", self.x[:1]))
            self.assertIsNone(bench.collect(dst)["pair"])
            self.assertFalse((dst / "comparison").exists())

    def test_denominator(self):
        z = suite.measure({"XU2": self.x[0]})
        self.assertEqual(z["overview"]["absent"], 49)
        self.assertEqual(z["overview"]["conditional"], 1)
        self.assertAlmostEqual(z["overview"]["full"], 0.02)
        self.assertAlmostEqual(z["macro"], 0.025)
        self.assertIsNone(suite.measure({})["overview"]["conditional"])
        with self.assertRaises(ValueError):
            suite.measure({"UNKNOWN": "x"})

    def test_three_way(self):
        z = suite.measure(
            {
                "XU2": self.x[0],
                "PC1": "终端销量=95万件\n判断=A",
                "PI1": "无法判定",
                "PF1": "  ",
            }
        )
        self.assertEqual(
            [
                z["overview"][k]
                for k in ("absent", "passed", "contradiction", "unverified")
            ],
            [47, 1, 1, 1],
        )

    def test_coverage(self):
        r = suite.replay()
        self.assertEqual(
            [
                sum(x[k] for x in r)
                for k in (
                    "commissions",
                    "received",
                    "passed",
                    "contradiction",
                    "unverified",
                )
            ],
            [50, 150, 125, 23, 2],
        )

    def test_threshold(self):
        self.assertEqual(
            [x["versus_stock"] for x in suite.audit_example()],
            ["高", "相等", "低", "高", "高", "高"],
        )
