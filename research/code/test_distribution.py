"""Public data contracts keep the reproducible inputs separate from service metadata."""

import unittest
from core import DATA, read


class PublicData(unittest.TestCase):
    def test_draft_fields(self):
        drafts = read(DATA / "drafts.json")
        rows = [row for task in drafts.values() for row in task.values()]
        self.assertEqual((len(drafts), len(rows)), (50, 150))
        for row in rows:
            self.assertEqual(
                set(row),
                {
                    "answer",
                    "finish",
                    "max_tokens",
                    "model",
                    "prompt_sha",
                    "record_sha256",
                },
            )

    def test_archive_fields(self):
        archive = read(DATA / "archive.json")
        self.assertEqual(len(archive), 2572)
        for key, row in archive.items():
            self.assertRegex(key, "^[0-9a-f]{64}$")
            self.assertEqual(
                set(row),
                {
                    "content",
                    "finish",
                    "key",
                    "model",
                    "reasoning_present",
                    "request",
                    "status",
                },
            )
            self.assertRegex(row["request"], "^[0-9a-f]{64}$")

    def test_attempt_fields(self):
        records = read(DATA / "max.json")
        order = read(DATA / "attempt_order.json")
        self.assertEqual(len(order), 83)
        self.assertCountEqual(order, list(records))
        for key, row in records.items():
            self.assertEqual((key, key), (row["id"], row["key"]))
            self.assertRegex(key, "^[0-9a-f]{64}(-retry|-recovery|-capacity)?$")
            fields = {"id", "key", "request", "status"}
            if row["status"] in {"completed", "incomplete"}:
                fields.update(
                    {"content", "effort", "model", "output", "reasoning", "stop"}
                )
                self.assertIs(type(row["reasoning"]), int)
                if row.get("transport") == "sse":
                    fields.update({"transport", "terminal"})
            self.assertEqual(set(row), fields)

    def test_plan_fields(self):
        plan = read(DATA / "plan.json")
        self.assertEqual(set(plan), {"model", "cap", "jobs"})
        self.assertEqual(len(plan["jobs"]), 76)
        for row in plan["jobs"]:
            self.assertEqual(set(row), {"cluster", "key", "legacy", "prompt", "stage"})
            self.assertTrue(all(isinstance(v, str) for v in row.values()))
