"""Cross-check example provenance, references, arithmetic and form round trips."""

from pathlib import Path
from tempfile import TemporaryDirectory
from fractions import Fraction as F
import unittest

import bench, worked
from core import ROOT, segments, unpack
from dataset import historical


class WorkedExamples(unittest.TestCase):
    def test_full_manuscripts(self):
        for t, j in [("XU2", 0), ("PD1", 1)]:
            self.assertEqual(worked.original(t), historical()[t]["texts"][j])
            self.assertEqual(
                worked.review(t)[1]["manuscript_sha"], historical()[t]["hashes"][j]
            )
        with self.assertRaises(ValueError):
            worked.original("XC2")

    def test_sources_and_anchors(self):
        for t in worked.SIDES:
            r = worked.review(t)[1]
            raw = segments(worked.original(t))
            materials = bench.card(t)["commission"]["sources"]
            rubric = bench.definitions()[0]
            for k, item in r["profile"]["evidence"].items():
                self.assertGreater(item["source"], 0)
                self.assertEqual(item["material"], materials[item["source"] - 1])
                self.assertEqual(item["anchor"], rubric[k][str(item["score"])])
                self.assertEqual(item["quote"], raw[item["line"]]["text"])
                self.assertIn(item["excerpt"], item["quote"])

    def test_aggregation(self):
        for t, totals in [
            ("XU2", [8, 7, 6, 7, 10, 10, 7, 9]),
            ("PD1", [11, 8, 8, 11, 11, 10, 9, 10]),
        ]:
            p = worked.review(t)[1]["profile"]
            self.assertEqual(p["n_scored"], 24)
            self.assertEqual(
                [d["mean"] for d in p["dimensions"].values()],
                [round(x / 3, 2) for x in totals],
            )
            self.assertNotIn("total", p)
            self.assertEqual(p["coverage"], [True] * 5)
        self.assertEqual(
            worked.review("XU2")[1]["profile"]["evidence"]["M3"]["score"], 0
        )

    def test_no_fabricated_quote(self):
        for k, v in [
            ("excerpt", "不存在的句子"),
            ("line", "24"),
            ("source", "8"),
            ("case", "PD1"),
            ("score", "5"),
        ]:
            entries = worked.labels()["XU2"]
            entries["M3"][k] = v
            with self.assertRaises(ValueError):
                txt = worked.original("XU2")
                bench.profile("XU2", txt, worked.make_form("XU2", txt, entries))

    def test_collect_real_format(self):
        with TemporaryDirectory() as d:
            for t in worked.SIDES:
                root = Path(d) / t
                bench.save(root, bench.create(t, [worked.original(t)]))
                self.assertEqual(bench.collect(root)["profiles"]["M001"]["n_scored"], 0)
                (root / "answers/M001.json").write_bytes(
                    (ROOT / "results" / f"form_{t}.json").read_bytes()
                )
                got = bench.collect(root)
                self.assertIsNone(got["pair"])
                self.assertEqual(got["documents"][0]["status"], "verified")
                self.assertEqual(got["profiles"]["M001"]["reviewer"], worked.AUTHOR)
                self.assertEqual(got["profiles"]["M001"]["n_scored"], 24)

    def test_no_transfer(self):
        with self.assertRaises(ValueError):
            bench.profile("PD1", worked.original("PD1"), worked.review("XU2")[0])

    def test_cash_threshold(self):
        self.assertEqual(worked.margin(3750), (20, 5))
        self.assertEqual(worked.margin("3812.50"), (15, 0))
        self.assertEqual(worked.margin("3812.49")[1], F(8, 10000))
        self.assertEqual(worked.margin(4050), (0, 0))
        self.assertEqual(worked.margin(3750, 20), (20, 0))
        with self.assertRaises(ValueError):
            worked.margin(3750, -1)
        self.assertEqual(worked.scenarios()[2]["after_deadline"], 5)
        self.assertEqual(worked.scenarios()[2]["gap"], "5.00")

    def test_exit_cash_split(self):
        a, b = worked.scenarios()[-2:]
        self.assertEqual(a["required"], b["required"])
        self.assertEqual(a["required"], "28.00")
        self.assertEqual(a["gap"], "13.00")
        self.assertEqual([a["net"], b["net"]], [-18, 2])
        self.assertEqual(worked.at_exit(3750, 3750), 5)
        self.assertEqual(worked.at_exit(3900, 3900) - worked.at_exit(3650, 3900), 20)

    def test_keep_examples_separate(self):
        r = worked.artifacts()
        page = r["评分示例.html"].decode()
        self.assertEqual(page.count('class="item"'), 48)
        self.assertEqual(page.count("<mark>"), 48)
        self.assertNotIn("<script", page)
        self.assertTrue(
            all(
                x["scope"] == "example_only"
                for x in unpack(r["profiles.json"]).values()
            )
        )
        for f in ["max.json", "archive.json", "drafts.json"]:
            self.assertNotIn(
                worked.AUTHOR, (ROOT / "data" / f).read_text(encoding="utf-8")
            )

    def test_literature(self):
        links = [v["url"] for v in worked.related() if v["url"]]
        self.assertEqual(len(set(links)), 5)
        self.assertTrue(
            all(
                a.startswith(("https://arxiv.org/pdf/", "https://aclanthology.org/"))
                for a in links
            )
        )
