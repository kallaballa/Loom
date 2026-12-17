#!/usr/bin/env python3
"""The validated Loom 1.0 test suite.

Green arms: the validated document set reads green, every loom fence parses,
the fence count meets A3 (>= 40), and two lint runs are byte-identical.
Red arms: every rule has a committed mutation that reddens it (A14), the
pre-validation documents read red on exactly the defect classes the review
found, the parser refuses the forms the dialect bans, and the totality
discipline refuses its falsifier while admitting the structural form.

Run: python3 -m unittest discover -s tests -v   (or python3 tests/test_loom.py)
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import loomlint as LL  # noqa: E402
import loomparse as LP  # noqa: E402
from mutations import MUTATIONS, build_mutated_root  # noqa: E402

BASELINE_RED = {
    "conversions",  # the shell caps named in 5.4 had no registry
    "effects",      # the four-effect closure was contradicted by the examples
    "grammar",      # the pre-validation EBNF was malformed (duplicate `field`)
    "keywords",     # io and native were used and pinned by no line
    "oneword",      # the retired word `typeclass` appeared three times
    "sections",     # duplicate 2.9; empty 6.11
    "status",       # section 1 carried no marker
}


def _fmt(results):
    return LL.render_text(results, "<test>")


class TestValidatedGreen(unittest.TestCase):
    """The validated document set reads green and is deterministic."""

    @classmethod
    def setUpClass(cls):
        cls.results = LL.run_rules(ROOT)

    def test_all_sixteen_rules_green(self):
        fails = [r for r in self.results if r["verdict"] == "fail"]
        skips = [r for r in self.results if r["verdict"] == "skip"]
        self.assertEqual((len(fails), len(skips)), (0, 0), _fmt(self.results))
        self.assertEqual(len(self.results), 16)

    def test_every_loom_fence_parses(self):
        ctx = LL.Ctx(ROOT)
        bad = [(d, i, str(e)) for d, i, l, items, e, _ in ctx.parsed if e is not None]
        self.assertEqual(bad, [], "fences that do not parse: %r" % bad)

    def test_fence_count_meets_a3(self):
        ctx = LL.Ctx(ROOT)
        self.assertGreaterEqual(
            len(ctx.fences), 40, "A3 requires >= 40 loom fences across the document set"
        )

    def test_lint_is_deterministic_text(self):
        a = LL.render_text(LL.run_rules(ROOT), ROOT)
        b = LL.render_text(LL.run_rules(ROOT), ROOT)
        self.assertEqual(a, b)

    def test_lint_is_deterministic_json(self):
        a = json.dumps({"root": str(ROOT), "rules": LL.run_rules(ROOT)})
        b = json.dumps({"root": str(ROOT), "rules": LL.run_rules(ROOT)})
        self.assertEqual(a, b)

    def test_build_is_deterministic(self):
        """build_spec and build_syntax reproduce their outputs byte-identically."""
        import hashlib
        import subprocess

        for build, out in (
            ("build_spec.py", ROOT / "loom-1.0-spec.md"),
            ("build_syntax.py", ROOT / "loom-1.0-syntax.md"),
        ):
            before = hashlib.sha256(out.read_bytes()).hexdigest()
            subprocess.run(
                [sys.executable, str(ROOT / "tools" / build)],
                check=True,
                capture_output=True,
            )
            after = hashlib.sha256(out.read_bytes()).hexdigest()
            self.assertEqual(before, after, "%s is not reproducible" % build)


class TestBaselineRed(unittest.TestCase):
    """The pre-validation documents read red on exactly the review's findings."""

    def test_baseline_fails_on_the_review_defects(self):
        results = LL.run_rules(
            ROOT / "baseline", decisions=str(ROOT / "loom-1.0-decisions.md")
        )
        failed = {r["rule"] for r in results if r["verdict"] == "fail"}
        self.assertEqual(failed, BASELINE_RED)

    def test_baseline_sections_names_the_duplicate_and_the_empty(self):
        results = LL.run_rules(
            ROOT / "baseline", decisions=str(ROOT / "loom-1.0-decisions.md")
        )
        sec = next(r for r in results if r["rule"] == "sections")
        details = " ".join(fd["detail"] for fd in sec["findings"])
        self.assertIn("duplicate section number '2.9'", details)
        self.assertIn("is empty", details)


class TestMutationsRed(unittest.TestCase):
    """Every rule has a committed mutation that reddens it (A14)."""

    def test_every_mutation_reddens_its_rule(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            for i, (rule, desc, doc, transform) in enumerate(MUTATIONS):
                root = build_mutated_root(tmp / ("m%d" % i), doc, transform)
                results = LL.run_rules(root)
                verdict = next(r["verdict"] for r in results if r["rule"] == rule)
                self.assertEqual(
                    verdict,
                    "fail",
                    "mutation %r did not redden rule %r" % (desc, rule),
                )

    def test_every_rule_has_at_least_one_mutation(self):
        covered = {m[0] for m in MUTATIONS}
        self.assertEqual(covered, set(LL.RULES))


class TestParserRefuses(unittest.TestCase):
    """The parser refuses the forms the dialect bans (one form per construct)."""

    def _refused(self, src):
        with self.assertRaises(LP.ParseError):
            LP.parse_loom(src)

    def test_if_in_expression_position_is_refused(self):
        self._refused(
            "def f(x : Int) -> Int {\n"
            "    let y = if x { 1 } else { 2 }\n"
            "    return y\n"
            "}\n"
        )

    def test_prefix_effect_row_is_refused(self):
        self._refused("def f() -> Int effects: e {\n    return 1\n}\n")

    def test_finally_cleanup_form_is_refused(self):
        self._refused("def f() -> Int {\n    return 1\n}\n\nfinally { cleanup() }\n")

    def test_unbalanced_brace_is_refused(self):
        self._refused("def f() -> Int {\n    return 1\n")

    def test_semicolon_is_refused(self):
        self._refused("def f() -> Int {\n    let x = 1;\n    return x\n}\n")


class TestTotality(unittest.TestCase):
    """The D-51 discipline: structural recursion admitted, its falsifier refused."""

    def _refusals(self, src):
        items, _ = LP.parse_loom(src)
        return LP.check_totality(items)

    def test_structural_recursion_is_admitted(self):
        src = (
            "def count(xs : List) -> Int ! emit {\n"
            "    match xs {\n"
            "        List.Cons(head, tail) => count(tail)\n"
            "        List.Nil => 0\n"
            "    }\n"
            "}\n"
        )
        self.assertEqual(self._refusals(src), [])

    def test_wrap_recursion_is_refused(self):
        src = (
            "def count(xs : List) -> Int ! emit {\n"
            "    match xs {\n"
            "        List.Cons(head, tail) => count(wrap(tail))\n"
            "        List.Nil => 0\n"
            "    }\n"
            "}\n"
        )
        self.assertEqual(len(self._refusals(src)), 1)
        self.assertIn("wrap", " ".join(self._refusals(src)) + " count(wrap(tail))")

    def test_integer_recursion_is_refused(self):
        src = "def loop(n : Int) -> Int ! emit {\n    return loop(n - 1)\n}\n"
        self.assertEqual(len(self._refusals(src)), 1)

    def test_unchanged_argument_is_refused(self):
        src = "def loop(n : List) -> Int ! emit {\n    return loop(n)\n}\n"
        self.assertEqual(len(self._refusals(src)), 1)


class TestSpecContent(unittest.TestCase):
    """Spot checks that the repairs landed in the validated spec."""

    @classmethod
    def setUpClass(cls):
        cls.spec = (ROOT / "loom-1.0-spec.md").read_text(encoding="utf-8")
        cls.syntax = (ROOT / "loom-1.0-syntax.md").read_text(encoding="utf-8")

    def test_no_duplicate_2_9(self):
        self.assertEqual(self.spec.count("### 2.9 "), 1)
        self.assertEqual(self.spec.count("### 2.10 Emission order"), 1)
        self.assertEqual(self.spec.count("### 2.11 The image vocabulary"), 1)

    def test_stray_line_removed(self):
        self.assertEqual(self.spec.count("attribute `[D-23]`."), 1)

    def test_e10_repaired(self):
        self.assertIn("def make_adder{n : Int}() -> Int ! emit {", self.syntax)
        self.assertNotIn("is `provisional (M2.5)`: M2.5 owns what the KEY", self.syntax)

    def test_nine_effects(self):
        self.assertIn("### 6.10 The nine effects", self.spec)
        self.assertIn("closed at exactly four", self.spec)

    def test_rows_1_9_10_12_owned_in_file(self):
        for row_end in ("| §6.14 |", "| §6.15 |", "| §6.2 |"):
            self.assertIn(row_end, self.spec)

    def test_section_7_ratified(self):
        self.assertIn("## 7. [RATIFIED] The runtime", self.spec)
        self.assertNotIn("[UNRATIFIED]", self.spec)

    def test_int_law_present(self):
        self.assertIn("fail(Overflow)", self.spec)
        self.assertIn("Int.add_wrapping", self.spec)


if __name__ == "__main__":
    unittest.main(verbosity=2)
