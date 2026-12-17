"""Tests for the Loom 1.1 plan gate set: green arms, red arms, determinism."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import planlint as PL  # noqa: E402
from plan_mutations import MUTATIONS, build_mutated_root  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


class PlanLintGreen(unittest.TestCase):
    def test_all_rules_pass_on_the_gated_set(self):
        results = PL.run_rules(ROOT)
        self.assertEqual(
            [(r["rule"], r["verdict"]) for r in results],
            [
                ("plan_anchors", "pass"),
                ("plan_coverage", "pass"),
                ("plan_milestones", "pass"),
                ("plan_obligations", "pass"),
            ],
        )


class PlanLintRed(unittest.TestCase):
    def test_every_committed_mutation_reddens_its_rule(self):
        with tempfile.TemporaryDirectory() as td:
            for i, (rule, _desc, doc, transform) in enumerate(MUTATIONS):
                root = build_mutated_root(Path(td) / ("m%d" % i), doc, transform)
                results = PL.run_rules(root, {rule})
                self.assertEqual(
                    results[0]["verdict"],
                    "fail",
                    "mutation %r did not redden rule %s" % (_desc, rule),
                )


class PlanLintDeterminism(unittest.TestCase):
    def test_three_runs_are_identical(self):
        outs = [PL.render_text(PL.run_rules(ROOT), str(ROOT)) for _ in range(3)]
        self.assertEqual(outs[0], outs[1])
        self.assertEqual(outs[1], outs[2])


if __name__ == "__main__":
    unittest.main()
