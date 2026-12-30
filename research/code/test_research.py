"""Independent invariants for the five-chapter research edition."""

import tempfile
import unittest
from collections import Counter
from pathlib import Path

from core import DATA, ROOT, read, sha, table
import research as r


class StudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = {
            p.name: p.read_bytes()
            for p in (ROOT / "results").iterdir()
            if p.is_file() and not p.name.startswith(".")
        }
        cls.positions = r.rows(cls.files, "positions")
        cls.selected = [
            z["id"] for z in r.rows(cls.files, "screen") if z["included"] == "True"
        ]
        cls.errors = r.rows(cls.files, "errors")
        cls.cards = read(DATA / "edit_cards.json")

    def test_material_source_is_not_a_draft(self):
        catalog, cases = r.materials(self.files)
        self.assertEqual(len(catalog), 50)
        self.assertEqual(len(set(x["题材"] for x in catalog)), 10)
        sources = [x["机构"] for x in catalog if x["机构"]]
        self.assertEqual((len(sources), len(set(sources))), (30, 28))
        self.assertEqual(
            [
                sum(z[k] for z in cases)
                for k in ("原稿数", "方向正确", "两项通过", "双序入组")
            ],
            [150, 142, 125, 38],
        )

    def test_do_not_merge_units_with_development(self):
        detail, totals = r.error_study(self.errors, self.cards)
        self.assertEqual([x["pairs"] for x in totals], [100, 100, 40, 40])
        gains = [
            (x["flow"], x["kind"], x["raw_escape"] - x["guarded_escape"])
            for x in detail
            if x["stage"] == "error" and x["raw_escape"] != x["guarded_escape"]
        ]
        self.assertEqual(
            gains, [("ds", "单位", 5), ("ds", "数值", 1), ("km", "单位", 9)]
        )
        for row in totals:
            self.assertEqual(row["raw_kept"], row["guarded_kept"])
            self.assertEqual(
                row["raw_escape"] - row["guarded_escape"],
                row["guarded_review"] - row["raw_review"],
            )

    def test_broken_match_fails(self):
        for records in (self.errors[1:], self.errors + self.errors[:1]):
            with self.assertRaises(ValueError):
                r.error_study(records, self.cards)

    def test_position_must_be_unique_and_complete(self):
        votes = [x for x in self.positions if x["method"] == "astra"]
        for rows in (
            votes[1:],
            votes + votes[:1],
            [dict(votes[0], both_valid="False")] + votes[1:],
        ):
            with self.assertRaises(ValueError):
                r.paired_study(rows, self.selected)

    def test_swap_uses_identity_and_controls_keep_separate(self):
        example = [
            dict(
                method="astra",
                id="xx",
                order=str(i),
                both_valid="True",
                d_accepted=d,
                q_accepted="tie",
            )
            for i, d in enumerate(("left", "right"))
        ]
        ex = r.paired_study(example + [dict(example[0], method="first")], ["xx"])[0]
        self.assertEqual((ex["depth"], ex["quality"]), ("left", "tie"))
        example[-1]["d_accepted"] = "left"
        self.assertEqual(r.paired_study(example, ["xx"])[0]["depth"], "review")

    def test_denominators_and_disagreement(self):
        pairs = r.paired_study(self.positions, self.selected)
        self.assertEqual(
            Counter(x["group"] for x in pairs),
            {"胜者相同": 20, "胜者不同": 6, "平局且无转审": 3, "至少一项转审": 9},
        )
        self.assertEqual(r.matrix(pairs)[-1], ["合计", 2, 28, 3, 5, 38])
        self.assertEqual(
            [p["id"] for p in pairs if p["group"] == "胜者不同"],
            "XA2 XC2 XI1 XQ1 XV1 YC1".split(),
        )

    def test_export_copies_only_declared_files_and_never_overwrites(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "evidence"
            r.export(target, self.files)
            records = table(target / "inventory.csv")
            self.assertEqual(len(records), 102)
            for row in records:
                self.assertEqual(sha(target / row["study_path"]), row["sha256"])
            with self.assertRaises(ValueError):
                r.export(target, self.files)

    def test_cross_check_inputs_before_export(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "modified"
            with self.assertRaises(ValueError):
                r.export(target, dict(self.files, **{"anchors.csv": b"wrong\n"}))
            self.assertFalse(target.exists())


if __name__ == "__main__":
    unittest.main()
