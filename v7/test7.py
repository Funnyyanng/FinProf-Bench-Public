"""Failure-oriented offline tests. Review fixtures below are never study observations."""

import tempfile
import unittest
from collections import Counter
from fractions import Fraction as Q
from itertools import product
from pathlib import Path
from zipfile import ZipFile

import collect7
import human7
import probe7
import score7
from base7 import (
    HERE,
    MODELS,
    DIMS,
    load,
    sheet,
    table,
    unpack,
    mark,
    value,
    limit_word,
    meets,
)
from design7 import (
    H,
    F,
    KIND,
    Z,
    Y,
    changed,
    revision,
    insertion,
    NEGATE,
    SHIFT,
    BLOCKS,
    jobs,
    brief_prompt,
    paired_order,
    state,
    manuscript,
    validate,
)
from legacy7 import catalogue, head, anonymous, compute_legacy
from judging import quote_location, solo, decision, combine, check_condition, majority
from trials7 import pair_data, category, relative
from stat7 import clusters, contrast, kappa, ratio, sign_flip, wilson
from diagnostics7 import stress


class Design(unittest.TestCase):
    def test_frozen_inputs(self):
        validate()
        plan = collect7.frozen()["plan"]
        self.assertEqual(set(plan["prompts"]), set(jobs()))
        for m in MODELS:
            self.assertCountEqual(plan["schedule"][m], plan["prompts"].keys())

    def test_total_stages(self):
        self.assertEqual(
            Counter(x["arm"] for x in jobs().values()),
            {"brief": 96, "whole": 40, "extract": 40, "state": 8, "solo": 40},
        )

    def test_probes(self):
        self.assertEqual(probe7.stamp(), load(HERE / "probe.lock.json")["study"])
        self.assertEqual(len(probe7.tasks()), 240)

    def test_edit_slot(self):
        cat = catalogue()
        for i in F:
            for bad in [0, 1]:
                article = revision(i, bad)
                self.assertEqual(
                    manuscript(i), article.replace("\n\n" + insertion(i, bad), "")
                )
                self.assertTrue(head(cat[i], article)["gate"])

    def test_handedness(self):
        for k in KIND:
            self.assertEqual(sum(paired_order(i, k) for i in H), 10)
            for i in H:
                v, pos = pair_data(i, k, 0)
                self.assertEqual((v[::-1], 1 - pos), pair_data(i, k, 1))
                self.assertEqual((v, pos), pair_data(i, k, 2))
                self.assertEqual(len(v[0]), len(v[1]))

    def test_retest(self):
        jj = jobs()
        for k in range(32):
            self.assertEqual(jj[f"h{k:02d}0"]["content"], jj[f"h{k:02d}2"]["content"])

    def test_only_commission_changes(self):
        for k in range(24, 32, 2):
            for flip in [False, True]:
                a = brief_prompt(BLOCKS[k], flip)
                b = brief_prompt(BLOCKS[k + 1], flip)
                self.assertEqual(
                    a.replace(
                        "为事后复核追查入账或计算依据。", "为下一步业务处置安排操作。"
                    ),
                    b,
                )

    def test_negation_balanced(self):
        self.assertEqual(Counter(len(limit_word(H[i])) for i in NEGATE), {1: 5, 2: 5})

    def test_controlled_edits(self):
        for i, d in F.items():
            self.assertTrue(check_condition(revision(i, 0), d)["ok"])
            self.assertFalse(check_condition(revision(i, 1), d)["ok"])
            if i in SHIFT:
                self.assertNotEqual(Q(d["edge"]), Q(SHIFT[i]))
            else:
                self.assertEqual(
                    Q(check_condition(revision(i, 1), d)["x"]), Q(d["edge"])
                )

    def test_domains(self):
        self.assertEqual(len({i[1] for i in H}), 10)
        self.assertEqual(set(F), set(Z) | set(Y))
        self.assertEqual(len({i[1] for i in Y}), 5)

    def test_blind_prompts(self):
        for job in jobs().values():
            self.assertTrue(
                all(model not in job["content"] for model in MODELS.values())
            )
            self.assertNotIn("以无法唯一确定处理", job["content"])

    def test_converted_percent(self):
        a, b = changed("ZV1")
        self.assertIn("480万股", a)
        self.assertIn("600万股", b)
        self.assertIn("75%", b)
        self.assertNotIn("60%", b)
        self.assertIn("75%", state("ZV1", 3))

    def test_independent_full_edges(self):
        # Alternative identities written from the source quantities, without reading expr.
        edge = [
            1380 - 900,
            Q(48 * 75 * 80, 4 * 10000),
            108,
            68 - 53 - 12,
            Q(140 - 20 - 60, 30),
            550 - 480,
            80 + 9 - 2,
            Q(280000, 320),
            Q(7 - 3, 100),
            160 + 14 - 140,
            Q(128454 - 90000, 100),
            Q(297, 100),
            Q(235 - 30, 100),
            Q(274 + 100, 100),
            Q(250 - 213, 100),
            Q(31 - 20, 10),
            Q(482 - 470, 10),
            Q(858 - 600, 100),
            Q(22000 * 8196, 10000),
            Q(1475 * 100, 118),
        ]
        self.assertEqual([Q(d["edge"]) for d in F.values()], edge)
        self.assertEqual(
            " ".join(limit_word(d) for d in F.values()),
            "< <= < >= <= > > <= >= > <= > <= > >= < <= < >= <",
        )

    def test_independent_H_edges(self):
        bounds = [
            860 - 700,
            Q(297, 9),
            Q(14400, 160),
            440 - 400,
            625 - 100,
            Q(10800, 96),
            Q(26400, 125),
            150 - 92,
            Q(360 - 40 - 200, 3),
            38 + 46 - 70,
            720 - 600,
            250 - 200,
            90 - 35,
            864 - 810,
            420 - Q(3600, 200),
            230 - 126,
            120 - 64,
            420 - 380,
            540 + 82 - 30,
            320 - 112,
        ]
        self.assertEqual([Q(d["edge"]) for d in H.values()], bounds)
        self.assertEqual(sum(meets(d, d["x"]) for d in H.values()), 10)

    def test_real_denominators(self):
        self.assertEqual(round(Q(22100, 1254), 2), Q(1762, 100))
        self.assertEqual(round(Q(20500, 1270), 2), Q(1614, 100))
        self.assertEqual(Q(1475 - 1250, 1250), Q(18, 100))

    def test_all_equalities(self):
        for data in [F, H]:
            for d in data.values():
                self.assertEqual(meets(d, d["edge"]), "=" in d["relation"])


class Parsing(unittest.TestCase):
    def test_arithmetic(self):
        self.assertEqual(value("0.10+0.20", 0), Q(3, 10))
        self.assertEqual(value("-5+(x+2)*0.1", 3), Q(-9, 2))

    def test_disallow_python(self):
        for exp in [
            "2**999",
            "sin(3)",
            "x*x**x",
            "False",
            "1//2",
            "1e8",
            "1%1",
            "x.real",
            "9" * 129,
        ]:
            with self.assertRaises(ValueError):
                value(exp, 1)

    def test_bad_denominator(self):
        with self.assertRaises(ZeroDivisionError):
            value("1/x", 0)

    def test_json_duplicates(self):
        for s in ['{"k":1,"k":2}', '{"s":{"i":1,"i":2}}', "[NaN]", "[-Infinity]"]:
            with self.assertRaises(ValueError):
                unpack(s)

    def test_points(self):
        self.assertEqual(mark([0] * 9), 0)
        self.assertEqual(mark([4] * 9), 100)
        self.assertEqual(mark([0] * 8 + [4]), 20)
        self.assertEqual(mark([1] * 9), 25)

    def test_bad_grades(self):
        for v in [[1] * 8, [1] * 10, [1.0] * 9, [True] * 9, [-1] * 9, [5] * 9]:
            with self.assertRaises(ValueError):
                mark(v)

    def test_empty_vote(self):
        for s in ["A", "A|", "A|why\nB|why", "AB|x", "A|a|b", "A|  ", ""]:
            self.assertEqual(decision(s), ("X", ""))

    def test_batch(self):
        self.assertEqual(decision("1|A|why\n2|T|ok", 2), ("T", "ok"))
        self.assertEqual(decision("2|A|why\n2|A|why", 2), ("X", ""))

    def test_reverse_label(self):
        self.assertEqual(relative("B", 1), "ref")
        self.assertEqual(relative("T", 1), "T")

    def test_fixed_denominator(self):
        self.assertEqual(
            [category("ref", x) for x in ["ref", "alt", "X", "T"]],
            ["hit", "switch", "invalid", "switch"],
        )
        self.assertEqual(category("T", "T", True), "hit")

    def test_body_boundary(self):
        s = "\n第一段六个字\r\n\r\n第二段六个字\n实质正文六字"
        self.assertEqual(quote_location(s, "“第一段六个字”")["region"], "header")
        self.assertTrue(quote_location(s, "实质正文六字")["body_ok"])
        self.assertEqual(quote_location(s, "段六个字\n实质")["region"], "cross")

    def test_repeat_in_body(self):
        loc = quote_location("复算六个汉字\n2\n复算六个汉字", "复算六个汉字")
        self.assertGreater(loc["body_at"], loc["full_at"])
        self.assertTrue(loc["body_ok"])

    def test_length_or_absent(self):
        for i in [5, 6, 24, 25]:
            self.assertEqual(
                quote_location("1\n2\n" + "字" * 30, "字" * i)["body_ok"], i in [6, 24]
            )
        self.assertEqual(quote_location("1\n2", "“”")["region"], "absent")

    def test_no_fake_body(self):
        self.assertFalse(quote_location("一个首行指标", "一个首行指标")["body_ok"])
        self.assertFalse(
            quote_location("一个首行指标\n另一个首行指标", "首行指标")["body_ok"]
        )

    def test_scope(self):
        for s in [
            "",
            "当且仅当本期永久授权接近480万元。",
            "当且仅当本期永久授权低于480亿元。",
            insertion("ZC1", 1) * 2,
        ]:
            self.assertIsNone(check_condition(s, F["ZC1"]))

    def test_score_json(self):
        for text in ['{"评分":[]}', "error", "[]", "null"]:
            self.assertFalse(solo(text, "")["valid"])

    def test_quorum(self):
        self.assertEqual(majority(["A", "B", "T"]), "X")
        self.assertEqual(majority(["A", "X", "A"]), "A")

    def test_rule_fallback(self):
        self.assertEqual(combine(["", ""], H["HC1"], ["B", "B", "X"], "all"), "B")

    def test_rule_override(self):
        for i in H:
            for k in "NM":
                texts, p = pair_data(i, k, 0)
                self.assertEqual(
                    combine(texts, H[i], ["AB"[1 - p]] * 3, "all"), "AB"[p]
                )

    def test_resolution(self):
        c = check_condition(insertion("YV1", 1), F["YV1"])
        self.assertEqual(c["computed"], "18")
        self.assertEqual(c["x"], "1250")

    def test_paraphrase_abstention(self):
        for r in stress():
            if r["arm"] in ["equivalent", "extra_qualifier", "original"]:
                self.assertEqual(r["rule"], "abstain")

    def test_csv_safety(self):
        self.assertIn("'=1+1", sheet([{"text": "=1+1"}]).decode())


class Stats(unittest.TestCase):
    def test_identical_cluster(self):
        self.assertEqual(clusters([1] * 20, 3)["ci"], [0.333333] * 2)

    def test_bootstrap(self):
        self.assertEqual(clusters([0, 1], 1)["ci"], [0, 1])

    def test_permutation(self):
        values = [-1, 2, 0, 2, 3]
        alt = [
            sum(d * s for d, s in zip(values, bits))
            for bits in product((-1, 1), repeat=len(values))
        ]
        self.assertEqual(
            sign_flip(values), sum(abs(v) >= abs(sum(values)) for v in alt) / len(alt)
        )
        self.assertEqual(sign_flip([1, 1, 1] + [0] * 17), 0.25)

    def test_paired(self):
        a = contrast([1, 1, 1], [0, 0, 0], 1)
        self.assertEqual(a["delta"], 1)
        self.assertEqual(a["permutation"], 0.25)

    def test_zero(self):
        self.assertIsNone(ratio(0, 0))
        self.assertIsNone(kappa([], [])["agreement"])
        self.assertIsNone(kappa(["A"], ["A"])["kappa"])

    def test_kappa(self):
        self.assertEqual(kappa(["A", "B"], ["B", "A"])["kappa"], -1)

    def test_wilson(self):
        self.assertAlmostEqual(wilson(0, 20)[1], 0.161125, 5)
        self.assertAlmostEqual(wilson(20, 20)[0], 0.838875, 5)


class Finances(unittest.TestCase):
    def test_billing(self):
        self.assertEqual(collect7.micro("ds", 1000, 1000), 12000)
        self.assertEqual(collect7.micro("q35", 1000, 1000), 3600)
        self.assertEqual(collect7.micro("q35", 1, 0), 1)

    def test_settlement(self):
        a = dict(kind="reserve", key="k", ref="r", micro=40)
        b = dict(a, kind="settled", micro=10)
        self.assertEqual(collect7.ledger_count([a, b])["r"]["micro"], 10)
        for events in [
            [a, a],
            [a, b, b],
            [a, dict(b, key="j")],
            [a, dict(b, micro=41)],
            [dict(a, micro=1380001)],
        ]:
            with self.assertRaises(ValueError):
                collect7.ledger_count(events)


class Import(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = catalogue()["ZC1"]
        cls.text = revision("ZC1", 0)

    def fixture(self, n=1):
        r = score7.make_form(self.d, self.text, 1, "复核", "r" + str(n))
        r.update(
            scores={k: 3 for k in DIMS},
            severity=0,
            source="S1",
            fit=4,
            quote="订阅确认收入要比上期增加",
            reason="单元测试用例" + str(n),
        )
        return r

    def test_fixture(self):
        v = score7.evaluate(
            self.d, self.text, [self.fixture(i) for i in range(3)], boundary=True
        )
        self.assertFalse(v["原因"])
        self.assertEqual(v["描述性分数"], 75)

    def test_same_file(self):
        with self.assertRaises(ValueError):
            score7.evaluate(self.d, self.text, [self.fixture()] * 3)

    def test_same_name(self):
        with self.assertRaises(ValueError):
            score7.evaluate(
                self.d, self.text, [self.fixture(), dict(self.fixture(2), reader="r1")]
            )

    def test_relabelled(self):
        with self.assertRaises(ValueError):
            score7.evaluate(
                self.d,
                self.text,
                [
                    self.fixture(),
                    dict(self.fixture(), reader="r2", reason="单元 测试用例１"),
                ],
            )

    def test_binding(self):
        for k in [
            "doc_sha",
            "task",
            "task_sha",
            "guide_sha",
            "slot",
            "purpose",
            "schema",
        ]:
            with self.assertRaises(ValueError):
                score7.evaluate(
                    self.d, self.text, [dict(self.fixture(), **{k: "mismatch"})]
                )
        with self.assertRaises(ValueError):
            score7.evaluate(self.d, self.text + " ", [self.fixture()])
        with self.assertRaises(ValueError):
            score7.evaluate(self.d, self.text, [self.fixture()], slot=2)
        with self.assertRaises(ValueError):
            score7.evaluate(self.d, self.text, [self.fixture()], goal="风控")

    def test_unreasonable_values(self):
        for k in ["severity", "fit"]:
            for val in [-1, True, 5, 3.0, "", None]:
                with self.assertRaises(ValueError):
                    score7.evaluate(
                        self.d, self.text, [dict(self.fixture(), **{k: val})]
                    )

    def test_malformed(self):
        for r in [
            dict(self.fixture(), quote=""),
            dict(self.fixture(), scores={}),
            dict(self.fixture(), reader=""),
            dict(self.fixture(), source="S4"),
        ]:
            with self.assertRaises(ValueError):
                score7.evaluate(self.d, self.text, [r])

    def test_empty_body(self):
        self.assertIn(
            "缺少正文",
            score7.evaluate(self.d, "\n".join(self.text.splitlines()[:2]))["原因"],
        )

    def test_no_input(self):
        for txt in ["", " " * 3, "x" * 100001]:
            with self.assertRaises(ValueError):
                score7.evaluate(self.d, txt)

    def test_unlocated(self):
        self.assertIn(
            "引文未通过正文定位",
            score7.evaluate(
                self.d, self.text, [dict(self.fixture(), quote="订阅收入同比变动额")]
            )["原因"],
        )

    def test_bound_gate(self):
        self.assertIn(
            "存在临界反例",
            score7.evaluate(self.d, revision("ZC1", 1), boundary=True)["原因"],
        )
        self.assertIsNone(
            score7.evaluate(self.d, manuscript("ZC1"), boundary=True)["指定条件"]
        )

    def test_unknown_condition(self):
        u = self.text.replace("订阅确认收入要比上期增加", "未知指标上行")
        self.assertIsNone(score7.evaluate(self.d, u, boundary=True)["指定条件"])

    def test_ignore_variable_in_new_assignment(self):
        d = load(HERE / "examples/custom.json")
        for bad in [
            dict(d, expr="x"),
            dict(d, reference="C"),
            dict(d, id="ZC1"),
            dict(d, expected="0"),
        ]:
            with self.assertRaises(ValueError):
                score7.validate(bad)

    def test_new_assignment(self):
        d = load(HERE / "examples/custom.json")
        txt = (HERE / "examples/custom.txt").read_text(encoding="utf8")
        self.assertTrue(score7.evaluate(d, txt)["字段"]["gate"])
        self.assertNotIn(d["expr"], score7.prompt(d))

    def test_tolerance(self):
        for a, b in [
            ("-69.995", True),
            ("-70.005", True),
            ("-70.00501", False),
            ("-70.00%", False),
        ]:
            self.assertEqual(
                head(self.d, "订阅收入同比变动额=" + a + "万元\n判断=B")["gate"], b
            )


class Blind(unittest.TestCase):
    def test_mirror(self):
        def by_id(form):
            return {v["task"]: v for v in human7.materials(form).values()}

        a, b = by_id("A"), by_id("B")
        self.assertEqual(len(a), 35)
        for i in a:
            self.assertEqual(a[i]["choices"], b[i]["choices"][::-1])
        self.assertEqual(len({i[1] for i in human7.LONG}), 10)

    def test_blank(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "blind.zip"
            human7.archive(p)
            with ZipFile(p) as z:
                self.assertEqual(len(z.namelist()), 74)
                self.assertIsNone(z.testzip())
                f = Path(d) / "input.csv"
                f.write_bytes(z.read("A/回收.csv"))
                self.assertTrue(all(not r["选择"] for r in table(f)))
                with self.assertRaises(ValueError):
                    human7.parse(f, "A")

    def trial(self, form):
        sheets = []
        for k, m in human7.materials(form).items():
            excerpt = m["choices"][0].splitlines()[0][:24]
            if len(excerpt) < 6:
                excerpt = m["choices"][0][:12]
            vote = next(a for a in m["mapping"] if m["mapping"][a] == "A")
            sheets.append(
                dict(zip(human7.COLUMNS, [k, m["sha"], vote, excerpt, "测试"]))
            )
        return sheets

    def test_decoding(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "sample.csv"

            def data(form):
                path.write_bytes(sheet(self.trial(form)))
                return human7.parse(path, form)

            u = human7.agreement(data("A"), data("B"))
            for v in u.values():
                self.assertEqual(v["agreement"], 1)

    def test_missing_and_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            rows = self.trial("A")
            path = Path(d) / "sample.csv"
            for data in [
                rows[:-1],
                rows + [rows[0]],
                [dict(rows[0], 资料摘要="unlinked")] + rows[1:],
                [dict(rows[0], 原句="bad")] + rows[1:],
            ]:
                path.write_bytes(sheet(data))
                with self.assertRaises(ValueError):
                    human7.parse(path, "A")

    def test_unavailable(self):
        a = {"one": ("S", "U", "U")}
        self.assertIsNone(human7.agreement(a, a)["S"]["kappa"])

    def test_roles(self):
        for f in "AB":
            for r in human7.materials(f).values():
                i = r["task"]
                if r["part"] == "L":
                    a = r["choices"].index(revision(i, False))
                    self.assertEqual(r["mapping"]["AB"[a]], "A")
                elif r["part"] == "S":
                    texts, correct = pair_data(i, human7.SHORT[i], 0)
                    a = r["choices"].index(texts[correct])
                    self.assertEqual(r["mapping"]["AB"[a]], "A")
                else:
                    for a, m in enumerate(("ge", "km", "ds")):
                        j = r["choices"].index(human7.raw("write", m, i)["answer"])
                        self.assertEqual(r["mapping"]["ABC"[j]], "ABC"[a])

    def test_machine_comparison(self):
        fixture = {
            r["task"]: (r["part"], "A", "A", "样例引文", "样例理由")
            for r in human7.materials("A").values()
        }
        q = human7.model_agreement(fixture, fixture)
        self.assertEqual(
            q["L"]["ds"]["covered"],
            sum(
                t["kind"] == "whole"
                and t["id"] in human7.LONG
                and t["method"] == "ds"
                and t["status"] == "tie"
                for t in table(HERE / "results/pairs.csv")
            ),
        )
        self.assertEqual(q["L"]["km"]["same"], 10)
        self.assertEqual(q["N"]["ds"]["consensus"], 5)
        other = dict(fixture, YV1=("L", "B", "B", "另一条原句", "另一条理由"))
        i = human7.agreement(fixture, other)["L"]
        self.assertEqual(i["disputes"][0]["id"], "YV1")
        self.assertEqual(
            human7.model_agreement(fixture, other)["L"]["km"]["consensus"], 9
        )


class Historical(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s, cls.r, cls.q, cls.c = compute_legacy()

    def test_populations(self):
        self.assertEqual(self.s["writing"]["pass_n"], 125)
        self.assertEqual(self.s["groups"]["named"]["clean"]["n"], 54)
        self.assertEqual(self.s["groups"]["named"]["mixed"]["strict_win"], 31)

    def test_locators(self):
        a = self.s["quotes"]["jsonreview"]
        self.assertEqual(a["body"], 124)
        self.assertEqual(a["regions"]["header"], 61)
        self.assertEqual(self.s["quotes"]["review"]["body"], 15)

    def test_authors(self):
        self.assertIn("qw", anonymous("ZI1"))
        self.assertNotIn("ge", anonymous("ZI1"))
        self.assertEqual(self.s["groups"]["km"]["clean"]["same_writer"], 17)

    def test_disagreement(self):
        self.assertEqual(self.s["opposed"], 10)
        self.assertEqual(self.s["unanimous"], 0)


class EndToEnd(unittest.TestCase):
    def test_crosscheck(self):
        from crosscheck7 import calc

        calc()

    def test_routing_binary(self):
        from diagnostics7 import route

        trials = {
            (i, m, t): dict(
                valid=True, severity=3, body_ok=True, gate=True, rule_ok=True
            )
            for i in F
            for m in MODELS
            for t in (0, 1)
        }
        rows, summary = route(trials)
        for v in summary.values():
            self.assertLessEqual(v["manual"], len(rows))
            self.assertLessEqual(v["load"], 1)
        self.assertEqual(summary["no_rule"]["manual"], 40)
        self.assertEqual(summary["full"]["manual"], 40)

    def test_invalid_review_routed(self):
        from diagnostics7 import route

        trials = {
            (i, m, t): dict(
                valid=False, severity=None, body_ok=False, gate=True, rule_ok=True
            )
            for i in F
            for m in MODELS
            for t in (0, 1)
        }
        _, summary = route(trials)
        self.assertEqual(summary["full"]["manual"], 40)

    def test_numeric_review_does_not_validate_claims(self):
        r = load(HERE / "results/summary.json")
        self.assertEqual(r["post"]["operating"]["fields"]["miss"], 20)
        self.assertEqual(r["post"]["operating"]["strict_evidence"]["manual"], 40)

    def test_options_unsupported(self):
        from options7 import check_lock

        self.assertEqual(len(check_lock()[1]), 80)
        record = load(HERE / "results/summary.json")["options"]
        self.assertEqual(record["status"]["km_off"]["error"], 40)
        self.assertNotIn("km_off", record["observed_only"])
        self.assertNotIn("q35_off", record["observed_only"])
        self.assertEqual(record["status"]["q35_on"]["missing_usage"], 2)
        self.assertEqual(record["attempted"], 83)

    def test_charge_provenance(self):
        r = load(HERE / "results/summary.json")
        self.assertLess(r["options"]["homogeneous_scenario"], 10000000)
        self.assertEqual(r["meta"]["primary_probe_micro"], 1173196)
        self.assertEqual(r["meta"]["new_recorded_micro"], 1174146)

    def test_complete_reasons(self):
        rows = table(HERE / "results/reasons.csv")
        self.assertEqual(len(rows), 60)
        self.assertTrue(all(t["span"] in t["why"] for t in rows))
        self.assertEqual(sum(int(t["correction"]) for t in rows), 19)

    def test_demo(self):
        from demo7 import content

        self.assertIn("1250", content("YV1"))
        self.assertIn("480", content("ZC1"))
        self.assertIn("未履约额", content("HC1"))


class NaturalEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import arithmetic7

        cls.audit = arithmetic7
        cls.stats, cls.tables = arithmetic7.natural()

    def test_locate(self):
        from legacy7 import raw

        for t in ["anchors", "identities"]:
            for r in self.tables[t]:
                self.assertEqual(
                    raw("write", r["author"], r["id"])["answer"][r["start"] : r["end"]],
                    r["quote"],
                )

    def test_precision(self):
        cases = {
            "193÷137≈1.4095倍": 1,
            "193÷137≈1.41倍": 0,
            "1/8=0.13": 0,
            "1/8=0.11": 1,
            "1.5+0.3＝1.8": 0,
            "（-4.8）×3=-14.4": 0,
        }
        for text, ref in cases.items():
            self.assertEqual(self.audit.equations(text)[0]["flag"], ref, text)

    def test_ambiguity(self):
        for bad in [
            "X+2=3",
            "12%+8%=20%",
            "1/0=0",
            "1+1=2+4",
            "243÷3≈81元/吨×3吨",
            "(3+4=7",
            "1,000+8=9",
            "12×100万股=4",
        ]:
            self.assertFalse(self.audit.equations(bad), bad)

    def test_unit_conversion(self):
        r = self.audit.equations("2000×350=70万元")[0]
        self.assertEqual((r["raw_gap"], r["unit_candidate"], r["flag"]), (1, 1, 0))
        self.assertEqual(self.audit.equations("2000×350=71万元")[0]["flag"], 1)

    def test_anchors(self):
        d = catalogue()["YC1"]
        a = self.audit.anchors(
            "收入1309.040亿元[S1]。引用1309.04万元[S1]，再看390.64亿元[S1][S2]", d
        )
        self.assertEqual([r["found"] for r in a], [True, False, True])
        self.assertFalse(self.audit.anchors("不含金额的报告[S1]", d))

    def test_marker_is_limited(self):
        d = catalogue()["YC1"]
        self.assertTrue(self.audit.anchors("情景假设为-1309.04亿元[S1]", d)[0]["found"])
        self.assertFalse(self.audit.anchors("无关标识1309.04亿元[S9]", d))

    def test_trace(self):
        r = next(
            r
            for r in self.tables["bridges"]
            if r["id"] == "YC1" and r["author"] == "ds"
        )
        self.assertEqual(r["magnitude_gap"], "5")
        with self.assertRaises(ValueError):
            self.audit.trace(r, catalogue()["YC1"], "a1304.04")
        with self.assertRaises(ValueError):
            self.audit.trace(r, catalogue()["YC1"], "b1309.04")
        self.assertEqual(self.stats["recheck"]["explained"], 45)
        self.assertEqual(len(self.tables["bridges"]), self.stats["all"]["absent"])

    def test_cases(self):
        failed = {
            (r["id"], r["author"]) for r in self.tables["identities"] if r["flag"]
        }
        self.assertEqual(failed, {("XD1", "km"), ("YS2", "ds")})
        self.assertEqual(self.stats["all"]["seen"], 115)
        self.assertEqual(self.stats["all"]["formulas"], 208)

    def test_score_new_text(self):
        d = load(HERE / "examples/custom.json")
        t = (HERE / "examples/custom.txt").read_text(
            encoding="utf-8"
        ) + "\n复算为193÷137≈1.4095倍。"
        r = score7.evaluate(d, t)
        self.assertEqual(len(r["正文辅助核查"]["需核对算式"]), 1)
        self.assertTrue(any("显示精度" in x for x in r["原因"]))


class Traceability(unittest.TestCase):
    def test_no_correction_of_invalid(self):
        from trace7 import trace

        t = trace("q35", "f190")
        self.assertEqual(t["表中记录"][0]["vote"], "X")
        self.assertTrue(t["原答"].startswith("A\n"))
        self.assertNotIn("用户提示", t)

    def test_prompt_and_output(self):
        from trace7 import trace
        from hashlib import sha256

        for key in ["p191", "f191", "h000", "s000", "x140"]:
            t = trace("km", key, True)
            msg = t["系统提示"] + "\n" + t["用户提示"]
            self.assertEqual(t["提示摘要"], sha256(msg.encode()).hexdigest())
            self.assertEqual(t["原答"], load(HERE / t["原始记录"])["answer"])

    def test_unsupported_record(self):
        from trace7 import trace

        for model, key in [("xx", "x000"), ("km", "f999"), ("ds", "../raw")]:
            with self.assertRaises(ValueError):
                trace(model, key)

    def test_independent_fails_on_shift(self):
        from crosscheck7 import verify_short

        data = load(HERE / "results/summary.json")
        data["primary"]["M"]["pool"]["retest_switch"] += 1
        with self.assertRaises(ValueError):
            verify_short(data)

    def test_independent_fails_on_goals(self):
        from crosscheck7 import verify_short

        data = load(HERE / "results/summary.json")
        data["goals"]["pool"]["adapt"] -= 1
        with self.assertRaises(ValueError):
            verify_short(data)


class ArchiveToNewDraft(unittest.TestCase):
    """Reuse the published CLI's scoring path, with no labels sent into the draft parser."""

    def test_all_unmodified_articles(self):
        from legacy7 import raw

        tasks = catalogue()
        rows = table(HERE / "results/natural.csv")
        self.assertEqual(len({(r["id"], r["author"]) for r in rows}), 150)
        for row in rows:
            i = row["id"]
            text = raw("write", row["author"], i)["answer"]
            result = score7.evaluate(tasks[i], text)
            n = result["正文辅助核查"]
            self.assertEqual(str(result["字段"]["gate"]), row["gate"])
            self.assertEqual(n["可读列式"], int(row["equations"]))
            self.assertEqual(n["紧邻标记数"], int(row["anchors"]))
            self.assertIsNone(result["描述性分数"])
            self.assertEqual(result["状态"], "转复核")

    def test_all_controlled_edits(self):
        tasks = catalogue()
        for i, changed_flag in product(F, [False, True]):
            text = revision(i, changed_flag)
            result = score7.evaluate(tasks[i], text, boundary=True)
            self.assertTrue(result["字段"]["gate"])
            self.assertIs(result["指定条件"]["ok"], not changed_flag)
            self.assertIn(result["指定条件"]["原句"], text)
            self.assertEqual("存在临界反例" in result["原因"], changed_flag)

    def test_abstain_when_rewritten(self):
        tasks = catalogue()
        for i in F:
            for t in (manuscript(i), probe7.placebo(i)):
                result = score7.evaluate(tasks[i], t, boundary=True)
                self.assertIsNone(result["指定条件"])
                self.assertIn("指定条件缺失或不在语法范围内", result["原因"])

    def test_attributed_or_negated_clause(self):
        i = "YV1"
        d = catalogue()[i]
        for prefix in ["我不同意", "其他人声称", "并非", "如果"]:
            t = revision(i, False).replace(F[i]["test"], prefix + F[i]["test"])
            self.assertIsNone(score7.evaluate(d, t, boundary=True)["指定条件"])

    def test_secondary_and_partial_claims(self):
        i = "ZC1"
        d = catalogue()[i]
        a = revision(i, 0)
        clause = insertion(i, False)
        for t in [
            a + "\n" + insertion(i, True),
            a.replace(clause, clause + "该说法有误。"),
            a.replace(clause, clause[:-1] + "（待核）。"),
        ]:
            self.assertIsNone(score7.evaluate(d, t, boundary=True)["指定条件"])
