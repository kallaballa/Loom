"""Tests for the Loom 1.1 M2 plan gate set: green arms, red arms, locality,
exit codes, the micro-goal live-state invariant, the corpus refusal arms,
determinism, manifest and the independent re-check."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import m2planlint as ML  # noqa: E402
import m2goals  # noqa: E402
from m2plan_mutations import MUTATIONS, build_mutated_root  # noqa: E402
from m2goal_mutations import GOAL_MUTATIONS  # noqa: E402
from m2plan_falsify import run_suite  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SIX = [
    "m2_anchors",
    "m2_goals",
    "m2_mutations",
    "m2_ordering",
    "m2_scope",
    "m2_witness",
]
CORPUS_TSV = [
    "obs-001-sixth-level.tsv",
    "obs-003-g1-yes.tsv",
    "obs-004-fourth-refclass.tsv",
    "obs-005-fifth-epoch.tsv",
    "obs-006-a-reads-body.tsv",
    "obs-016-trait-two-meanings.tsv",
    "obs-019-image-process-cell.tsv",
    "obs-050-nonmonotone-tier.tsv",
]


def register_states():
    states = {}
    text = (ROOT / "evidence/plan/m2-microgoals.tsv").read_text(encoding="utf-8")
    for i, line in enumerate(text.splitlines()):
        if i == 0 or not line.strip():
            continue
        cols = line.split("\t")
        states[cols[0]] = cols[6]
    return states


def live_verdicts():
    return {r["id"]: r["verdict"] for r in m2goals.observe(ROOT)}


class M2PlanGreen(unittest.TestCase):
    def test_all_six_rules_pass_on_the_gated_set(self):
        results = ML.run_rules(ROOT)
        self.assertEqual(
            [(r["rule"], r["verdict"]) for r in results],
            [(name, "pass") for name in SIX],
        )

    def test_every_rule_has_a_committed_mutation(self):
        self.assertEqual(
            sorted(m[0] for m in MUTATIONS),
            SIX,
            "exactly one committed mutation per rule",
        )

    def test_every_green_goal_has_a_committed_falsifier(self):
        green = {g for g, s in register_states().items() if s == "green"}
        falsified = {m[1] for m in GOAL_MUTATIONS}
        self.assertEqual(green, falsified, "one committed falsifier per green goal")


class M2PlanRed(unittest.TestCase):
    def test_every_committed_mutation_reddens_its_rule(self):
        with tempfile.TemporaryDirectory() as td:
            for i, (rule, _desc, doc, transform) in enumerate(MUTATIONS):
                root = build_mutated_root(Path(td) / ("m%d" % i), doc, transform)
                results = ML.run_rules(root, {rule})
                self.assertEqual(
                    results[0]["verdict"],
                    "fail",
                    "mutation %r did not redden rule %s" % (_desc, rule),
                )

    def test_every_committed_mutation_reddens_exactly_its_own_rule(self):
        with tempfile.TemporaryDirectory() as td:
            for i, (rule, _desc, doc, transform) in enumerate(MUTATIONS):
                root = build_mutated_root(Path(td) / ("m%d" % i), doc, transform)
                results = ML.run_rules(root)
                failed = sorted(
                    r["rule"] for r in results if r["verdict"] == "fail"
                )
                self.assertEqual(
                    failed,
                    [rule],
                    "mutation %r reddened %s, not only %s" % (_desc, failed, rule),
                )


class M2PlanCli(unittest.TestCase):
    def test_exit_0_on_the_gated_set(self):
        rc = subprocess.call([sys.executable, str(ROOT / "tools/m2planlint.py")])
        self.assertEqual(rc, 0)

    def test_exit_1_on_a_mutated_root(self):
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", *MUTATIONS[0][2:4])
            rc = subprocess.call(
                [sys.executable, str(ROOT / "tools/m2planlint.py"), "--root", str(root)]
            )
            self.assertEqual(rc, 1)

    def test_exit_2_on_an_unknown_rule(self):
        rc = subprocess.call(
            [sys.executable, str(ROOT / "tools/m2planlint.py"), "--rule", "nope"],
            stdout=subprocess.DEVNULL,
        )
        self.assertEqual(rc, 2)

    def test_json_mode_reports_all_six_rules(self):
        out = subprocess.run(
            [sys.executable, str(ROOT / "tools/m2planlint.py"), "--json"],
            capture_output=True,
            text=True,
        )
        data = json.loads(out.stdout)
        self.assertEqual([r["rule"] for r in data["rules"]], SIX)
        self.assertTrue(all(r["verdict"] == "pass" for r in data["rules"]))


class M2RegisterState(unittest.TestCase):
    """The live-state invariant: every register row's state matches what
    tools/m2goals.py observes now, in both directions. These arms stay
    green across the whole red-to-green transition of M2."""

    def _assert(self, gid):
        states = register_states()
        live = live_verdicts()
        self.assertIn(gid, states)
        self.assertIn(gid, live)
        self.assertEqual(
            states[gid],
            live[gid],
            "%s: register state %r, live observation %r" % (gid, states[gid], live[gid]),
        )

    def test_mg_001_state_matches_the_live_predicate(self):
        self._assert("MG-001")

    def test_mg_002_state_matches_the_live_predicate(self):
        self._assert("MG-002")

    def test_mg_003_state_matches_the_live_predicate(self):
        self._assert("MG-003")

    def test_mg_004_state_matches_the_live_predicate(self):
        self._assert("MG-004")

    def test_mg_005_state_matches_the_live_predicate(self):
        self._assert("MG-005")

    def test_mg_006_state_matches_the_live_predicate(self):
        self._assert("MG-006")

    def test_mg_007_state_matches_the_live_predicate(self):
        self._assert("MG-007")

    def test_mg_008_state_matches_the_live_predicate(self):
        self._assert("MG-008")

    def test_mg_009_state_matches_the_live_predicate(self):
        self._assert("MG-009")

    def test_mg_010_state_matches_the_live_predicate(self):
        self._assert("MG-010")

    def test_mg_011_state_matches_the_live_predicate(self):
        self._assert("MG-011")

    def test_mg_012_state_matches_the_live_predicate(self):
        self._assert("MG-012")

    def test_mg_013_state_matches_the_live_predicate(self):
        self._assert("MG-013")

    def test_mg_014_state_matches_the_live_predicate(self):
        self._assert("MG-014")


class M2RedArms(unittest.TestCase):
    """The committed red arms: corpus refusals, the goal falsifier and the
    axiom gate's fixture, all observed now."""

    def _refused(self, name):
        out = (ROOT / "evidence/plan/m2-corpus.txt").read_text(encoding="utf-8")
        return any(
            l.startswith("corpus=%s " % name) and "REFUSED" in l for l in out.splitlines()
        )

    def test_every_model_mutant_is_refused_by_the_mirror(self):
        for name in CORPUS_TSV:
            self.assertTrue(self._refused(name), "corpus input %s was not refused" % name)

    def test_every_refusal_names_its_pinned_law(self):
        evidence = (ROOT / "evidence/plan/m2-corpus.txt").read_text(encoding="utf-8")
        pinned = {}
        for line in evidence.splitlines():
            m = __import__("re").match(r"^corpus=(\S+) REFUSED verdict=FAIL law=(\S+)$", line)
            if m:
                pinned[m.group(1)] = m.group(2)
        expected = {
            "obs-001-sixth-level.tsv": "level-closed",
            "obs-003-g1-yes.tsv": "stage-uniformity",
            "obs-004-fourth-refclass.tsv": "refcount-closed",
            "obs-005-fifth-epoch.tsv": "epoch-closed",
            "obs-006-a-reads-body.tsv": "closure-by-construction",
            "obs-016-trait-two-meanings.tsv": "vocab-bijection",
            "obs-019-image-process-cell.tsv": "image-binary-epoch",
            "obs-050-nonmonotone-tier.tsv": "tier-monotone",
            "obs-057-unregistered-axiom.lean": "axiom-registered",
        }
        self.assertEqual(pinned, expected, "the corpus refusals are not law-pinned")

    def test_a_drifted_pinned_file_reddens_the_determinism_harness(self):
        """The manifest drift gate (F-M2-3): a pinned file that drifted since
        the manifest was committed must redden the harness, not be silently
        re-pinned."""
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "tools/m2goal_mutations.py"
            path.write_text(path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
            out = subprocess.run(
                [sys.executable, str(root / "tools/m2plan_determinism.py")],
                capture_output=True,
                text=True,
            )
            self.assertEqual(out.returncode, 1, "a drifted pinned file did not redden the harness")
            self.assertIn("FAIL the committed m2 manifest verifies", out.stdout)

    def test_a_tampered_goal_evidence_file_reddens_the_witness(self):
        """The non-vacuity arm: the committed-evidence comparison must
        compare against bytes the fresh run has not overwritten."""
        import importlib.util

        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "evidence/plan/m2-goals.txt"
            path.write_text(
                path.read_text(encoding="utf-8").replace(
                    "GREEN-OBSERVED", "TAMPERED", 1
                ),
                encoding="utf-8",
            )
            spec = importlib.util.spec_from_file_location("m2planlint_mut", root / "tools/m2planlint.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            results = mod.run_rules(root, {"m2_witness"})
            self.assertEqual(results[0]["verdict"], "fail")
            self.assertTrue(
                any("not reproduced" in x["detail"] for x in results[0]["findings"]),
                "the tampered goal evidence did not redden the reproduction check",
            )

    def test_the_unregistered_axiom_fixture_is_refused(self):
        rc = subprocess.call(
            [sys.executable, str(ROOT / "tools/axiomlint.py"), "--selftest"]
        )
        self.assertEqual(rc, 0)
        self.assertTrue(self._refused("obs-057-unregistered-axiom.lean"))

    def test_axiomlint_passes_over_loomcore(self):
        rc = subprocess.call(
            [sys.executable, str(ROOT / "tools/axiomlint.py")]
        )
        self.assertEqual(rc, 0, "the axiom gate must pass over the built loomcore/")

    def test_a_noop_goal_falsifier_refuses_the_suite(self):
        out, rc = run_suite(
            MUTATIONS,
            [
                (
                    "m2-mg-011-noop",
                    "MG-011",
                    "a no-op change that reddens nothing",
                    "model",
                    lambda t: t,
                )
            ],
        )
        self.assertEqual(rc, 1)
        self.assertIn("NOT-OBSERVED", out)

    def test_the_goal_falsifier_reddens_exactly_its_goal(self):
        with tempfile.TemporaryDirectory() as td:
            _mid, gid, _desc, doc, transform = GOAL_MUTATIONS[0]
            root = build_mutated_root(Path(td) / "m", doc, transform)
            import importlib.util

            spec = importlib.util.spec_from_file_location("m2goals_mut", root / "tools/m2goals.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            results = {g["id"]: g["verdict"] for g in mod.observe(root)}
            self.assertEqual(results[gid], "red", "the falsifier did not redden its goal")
            others = {
                g: v
                for g, v in results.items()
                # MG-014 is the exit audit: it aggregates every other goal,
                # so any goal falsifier reddens it by construction. Its
                # office is to redden when a goal reddens; it is not the
                # falsifier's locality that it observes.
                if g not in (gid, "MG-014")
            }
            self.assertTrue(
                all(v == "green" for g, v in others.items()),
                "the goal falsifier must redden its goal and leave the others green",
            )


class M2Pipeline(unittest.TestCase):
    def test_falsifier_suite_exits_0_with_every_mutation_red(self):
        out = subprocess.run(
            [sys.executable, str(ROOT / "tools/m2plan_falsify.py")],
            capture_output=True,
            text=True,
        )
        self.assertEqual(out.returncode, 0)
        green = sum(1 for s in register_states().values() if s == "green")
        expected = 6 + green
        self.assertIn(
            "mutations=%d red_observed=%d" % (expected, expected), out.stdout
        )

    def test_determinism_harness_exits_0(self):
        out = subprocess.run(
            [sys.executable, str(ROOT / "tools/m2plan_determinism.py")],
            capture_output=True,
            text=True,
        )
        self.assertEqual(out.returncode, 0)
        self.assertIn(" fail=0", out.stdout)

    def test_independent_check_exits_0(self):
        out = subprocess.run(
            [sys.executable, str(ROOT / "validation/m2_independent_check.py")],
            capture_output=True,
            text=True,
        )
        self.assertEqual(out.returncode, 0)
        self.assertIn("m2 independent check: PASS", out.stdout)

    def test_the_protocol_drill_is_green_and_reproduced(self):
        out = subprocess.run(
            [sys.executable, str(ROOT / "tools/m2drill.py")],
            capture_output=True,
            text=True,
        )
        self.assertEqual(out.returncode, 0)
        self.assertIn("drill=d01-correct-flip result=PASS red_rules=0", out.stdout)
        self.assertIn("summary: drills=9 pass=9 fail=0", out.stdout)
        committed = (ROOT / "evidence/plan/m2-drill.txt").read_text(encoding="utf-8")
        self.assertEqual(committed, out.stdout)

    def test_goal_evidence_is_reproduced_by_a_fresh_run(self):
        out = subprocess.run(
            [sys.executable, str(ROOT / "tools/m2goals.py"), str(ROOT)],
            capture_output=True,
            text=True,
        )
        committed = (ROOT / "evidence/plan/m2-goals.txt").read_text(encoding="utf-8")
        self.assertEqual(out.returncode, 0)
        self.assertEqual(committed, out.stdout)


if __name__ == "__main__":
    unittest.main()
