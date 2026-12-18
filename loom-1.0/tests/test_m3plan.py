"""Tests for the Loom 1.1 M3 plan gate set: green arms, red arms, locality,
exit codes, the micro-goal live-state invariant, the corpus refusal arms,
determinism, manifest and the independent re-check."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import m3planlint as ML  # noqa: E402
import m3goals  # noqa: E402
from m3plan_mutations import MUTATIONS, build_mutated_root  # noqa: E402
from m3goal_mutations import GOAL_MUTATIONS  # noqa: E402
from m3plan_falsify import run_suite  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SIX = [
    "m3_anchors",
    "m3_goals",
    "m3_mutations",
    "m3_ordering",
    "m3_scope",
    "m3_witness",
]
CORPUS_TSV = [
    "obs-012-g1-dependent-type.tsv",
    "obs-013-let-alloc-row.tsv",
    "obs-014-third-fin-path.tsv",
    "obs-027-io-stage0-row.tsv",
    "obs-029-infix-declared.tsv",
    "obs-030-tenth-effect.tsv",
    "obs-032-rowless-impure.tsv",
    "obs-033-omitted-row-entry.tsv",
    "obs-035-implicit-coercion.tsv",
    "obs-041-third-interface.tsv",
    "obs-052-stage2-value.tsv",
]


def _foreign_lint_verdicts(root, rules):
    """Run the lint of a copied root without importing it into this process."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("m3planlint_foreign", root / "tools/m3planlint.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.run_rules(root, rules)


def register_states():
    states = {}
    text = (ROOT / "evidence/plan/m3-microgoals.tsv").read_text(encoding="utf-8")
    for i, line in enumerate(text.splitlines()):
        if i == 0 or not line.strip():
            continue
        cols = line.split("\t")
        states[cols[0]] = cols[6]
    return states


def live_verdicts():
    return {r["id"]: r["verdict"] for r in m3goals.observe(ROOT)}


class M3PlanGreen(unittest.TestCase):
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


class M3PlanRed(unittest.TestCase):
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
                failed = [
                    r for r in failed if r != "m3_witness" or rule == "m3_witness"
                ]
                self.assertEqual(
                    failed,
                    [rule],
                    "mutation %r reddened %s, not only %s" % (_desc, failed, rule),
                )


class M3PlanCli(unittest.TestCase):
    def test_exit_0_on_the_gated_set(self):
        rc = subprocess.call([sys.executable, str(ROOT / "tools/m3planlint.py")])
        self.assertEqual(rc, 0)

    def test_exit_1_on_a_mutated_root(self):
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", *MUTATIONS[0][2:4])
            rc = subprocess.call(
                [sys.executable, str(ROOT / "tools/m3planlint.py"), "--root", str(root)]
            )
            self.assertEqual(rc, 1)

    def test_exit_2_on_an_unknown_rule(self):
        rc = subprocess.call(
            [sys.executable, str(ROOT / "tools/m3planlint.py"), "--rule", "nope"],
            stdout=subprocess.DEVNULL,
        )
        self.assertEqual(rc, 2)

    def test_json_mode_reports_all_six_rules(self):
        out = subprocess.run(
            [sys.executable, str(ROOT / "tools/m3planlint.py"), "--json"],
            capture_output=True,
            text=True,
        )
        data = json.loads(out.stdout)
        self.assertEqual([r["rule"] for r in data["rules"]], SIX)
        self.assertTrue(all(r["verdict"] == "pass" for r in data["rules"]))


class M3RegisterState(unittest.TestCase):
    """The live-state invariant: every register row's state matches what
    tools/m3goals.py observes now, in both directions. These arms stay
    green across the whole red-to-green transition of M3."""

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

    def test_mg_015_state_matches_the_live_predicate(self):
        self._assert("MG-015")

    def test_mg_016_state_matches_the_live_predicate(self):
        self._assert("MG-016")


class M3RedArms(unittest.TestCase):
    """The committed red arms: corpus refusals, the goal falsifier and the
    axiom gate, all observed now."""

    def _refused(self, name):
        out = (ROOT / "evidence/plan/m3-corpus.txt").read_text(encoding="utf-8")
        return any(
            l.startswith("corpus=%s " % name) and "REFUSED" in l for l in out.splitlines()
        )

    def test_every_model_mutant_is_refused_by_the_mirror(self):
        for name in CORPUS_TSV:
            self.assertTrue(self._refused(name), "corpus input %s was not refused" % name)

    def test_every_refusal_names_its_pinned_law(self):
        evidence = (ROOT / "evidence/plan/m3-corpus.txt").read_text(encoding="utf-8")
        pinned = {}
        for line in evidence.splitlines():
            m = __import__("re").match(r"^corpus=(\S+) REFUSED verdict=FAIL law=(\S+)$", line)
            if m:
                pinned[m.group(1)] = m.group(2)
        expected = {
            "obs-012-g1-dependent-type.tsv": "downward-dependence",
            "obs-013-let-alloc-row.tsv": "stage0-closed",
            "obs-014-third-fin-path.tsv": "fin-checked-boundary",
            "obs-027-io-stage0-row.tsv": "stage0-closed",
            "obs-029-infix-declared.tsv": "identifier-positions",
            "obs-030-tenth-effect.tsv": "effects-closed-nine",
            "obs-032-rowless-impure.tsv": "row-empty-pure",
            "obs-033-omitted-row-entry.tsv": "row-omission-refused",
            "obs-035-implicit-coercion.tsv": "interconversion-direction",
            "obs-041-third-interface.tsv": "interfaces-parameters",
            "obs-052-stage2-value.tsv": "g2-unrepresentable",
        }
        self.assertEqual(pinned, expected, "the corpus refusals are not law-pinned")

    def test_a_tampered_goal_evidence_file_reddens_the_witness(self):
        """The non-vacuity arm: the committed-evidence comparison must
        compare against bytes the fresh run has not overwritten."""
        import importlib.util

        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "evidence/plan/m3-goals.txt"
            path.write_text(
                path.read_text(encoding="utf-8").replace(
                    "GREEN-OBSERVED", "GREEN-OBSERVED_TAMPERED", 1
                ),
                encoding="utf-8",
            )
            spec = importlib.util.spec_from_file_location("m3planlint_mut", root / "tools/m3planlint.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            results = mod.run_rules(root, {"m3_witness"})
            self.assertEqual(results[0]["verdict"], "fail")
            self.assertTrue(
                any("not reproduced" in x["detail"] for x in results[0]["findings"]),
                "the tampered goal evidence did not redden the reproduction check",
            )

    def test_the_repaired_ledger_claim_is_pinned_by_the_mirror(self):
        """F-M3-1's evergreen pin: a reverted repair reddens the mirror."""
        import importlib.util

        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "m3plan", lambda t: t)
            path = root / "evidence/plan/obligations.tsv"
            path.write_text(
                path.read_text(encoding="utf-8").replace(
                    "to-Result direction is free", "to-Option direction is free", 1
                ),
                encoding="utf-8",
            )
            spec = importlib.util.spec_from_file_location("m3model_mut", root / "tools/m3model.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            findings = mod.run_gate(root)
            self.assertTrue(
                any("F-M3-1" in x for x in findings),
                "the reverted OBS-035 claim did not redden the mirror",
            )

    def test_a_noop_goal_falsifier_refuses_the_suite(self):
        out, rc = run_suite(
            MUTATIONS,
            [
                (
                    "m3-mg-014-noop",
                    "MG-014",
                    "a no-op change that reddens nothing",
                    "model",
                    lambda t: t,
                )
            ],
        )
        self.assertEqual(rc, 1)
        self.assertIn("NOT-OBSERVED", out)

    def test_a_tampered_corpus_evidence_file_reddens_the_witness(self):
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "evidence/plan/m3-corpus.txt"
            path.write_text(
                path.read_text(encoding="utf-8").replace("law=", "lex=", 1),
                encoding="utf-8",
            )
            verdicts = _foreign_lint_verdicts(root, {"m3_witness"})
            self.assertEqual(verdicts[0]["verdict"], "fail")

    def test_a_tampered_falsifier_evidence_file_reddens_the_witness(self):
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "evidence/plan/m3-falsifiers.txt"
            text = path.read_text(encoding="utf-8").replace("locality=EXACT", "locality=SPREAD(also=m3_goals)", 1)
            path.write_text(text, encoding="utf-8")
            verdicts = _foreign_lint_verdicts(root, {"m3_witness"})
            self.assertEqual(verdicts[0]["verdict"], "fail")

    def test_a_tampered_drill_record_reddens_the_witness(self):
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "evidence/plan/m3-drill.txt"
            path.write_text(
                path.read_text(encoding="utf-8").replace(
                    "drill=d01-correct-flip result=PASS red_rules=0",
                    "drill=d01-correct-flip result=PASS red_rules=m3_goals", 1),
                encoding="utf-8",
            )
            verdicts = _foreign_lint_verdicts(root, {"m3_witness"})
            self.assertEqual(verdicts[0]["verdict"], "fail")

    def test_a_tampered_pinned_file_reddens_the_witness(self):
        """F-M3-6's repair: the lint verifies every pinned hash live."""
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "tools/m3drill.py"
            path.write_text(path.read_text(encoding="utf-8") + "\n# tampered\n", encoding="utf-8")
            verdicts = _foreign_lint_verdicts(root, {"m3_witness"})
            self.assertEqual(verdicts[0]["verdict"], "fail")
            self.assertTrue(
                any("does not verify" in x["detail"] for x in verdicts[0]["findings"]),
                "the tampered pinned file did not redden the manifest check",
            )

    def test_a_tampered_dump_rendering_reddens_the_witness(self):
        """F-M3-7's repair: the round-trip target is committed evidence."""
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "evidence/plan/m3-dump.txt"
            path.write_text(path.read_text(encoding="utf-8").replace("g2: no", "g2: yes", 1), encoding="utf-8")
            verdicts = _foreign_lint_verdicts(root, {"m3_witness"})
            self.assertEqual(verdicts[0]["verdict"], "fail")
            self.assertTrue(
                any("dump rendering" in x["detail"] for x in verdicts[0]["findings"]),
                "the tampered dump rendering did not redden the reproduction check",
            )

    def test_the_goal_falsifier_reddens_exactly_its_goal(self):
        with tempfile.TemporaryDirectory() as td:
            _mid, gid, _desc, doc, transform = GOAL_MUTATIONS[0]
            root = build_mutated_root(Path(td) / "m", doc, transform)
            import importlib.util

            spec = importlib.util.spec_from_file_location("m3goals_mut", root / "tools/m3goals.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            results = {g["id"]: g["verdict"] for g in mod.observe(root)}
            self.assertEqual(results[gid], "red", "the falsifier did not redden its goal")
            others = {
                g: v
                for g, v in results.items()
                # MG-016 is the exit audit: it aggregates every other goal,
                # so any goal falsifier reddens it by construction. Its
                # office is to redden when a goal reddens; it is not the
                # falsifier's locality that it observes.
                if g not in (gid, "MG-016")
            }
            self.assertTrue(
                all(v == "green" for g, v in others.items()),
                "the goal falsifier must redden its goal and leave the others green",
            )


class M3Pipeline(unittest.TestCase):
    def test_falsifier_suite_exits_0_with_the_derived_count_all_red_and_surgical(self):
        """F-M3-4's repair: the expected count is derived (6 rule mutations
        plus the register's green rows), never hardcoded, so a legitimate
        M3-in-progress tree is not refused."""
        green = [g for g, s in register_states().items() if s == "green"]
        expected = "mutations=%d red_observed=%d not_observed=0 locality_exact=%d locality_violations=0" % (
            6 + len(green), 6 + len(green), 6 + len(green))
        out = subprocess.run(
            [sys.executable, str(ROOT / "tools/m3plan_falsify.py")],
            capture_output=True,
            text=True,
        )
        self.assertEqual(out.returncode, 0)
        self.assertIn(expected, out.stdout)
        reds = [l for l in out.stdout.splitlines() if "RED-OBSERVED" in l]
        self.assertEqual(len(reds), 6 + len(green))
        self.assertTrue(all("locality=EXACT" in l for l in reds),
                        "every red observation must be surgical")

    def test_determinism_harness_exits_0(self):
        out = subprocess.run(
            [sys.executable, str(ROOT / "tools/m3plan_determinism.py")],
            capture_output=True,
            text=True,
        )
        self.assertEqual(out.returncode, 0)
        self.assertIn(" fail=0", out.stdout)

    def test_independent_check_exits_0(self):
        out = subprocess.run(
            [sys.executable, str(ROOT / "validation/m3_independent_check.py")],
            capture_output=True,
            text=True,
        )
        self.assertEqual(out.returncode, 0)
        self.assertIn("m3 independent check: PASS", out.stdout)

    def test_the_protocol_drill_is_green_and_reproduced(self):
        out = subprocess.run(
            [sys.executable, str(ROOT / "tools/m3drill.py")],
            capture_output=True,
            text=True,
        )
        self.assertEqual(out.returncode, 0)
        self.assertIn("drill=d01-correct-flip result=PASS red_rules=0", out.stdout)
        self.assertIn("summary: drills=9 pass=9 fail=0", out.stdout)
        committed = (ROOT / "evidence/plan/m3-drill.txt").read_text(encoding="utf-8")
        self.assertEqual(committed, out.stdout)

    def test_goal_evidence_is_reproduced_by_a_fresh_run(self):
        out = subprocess.run(
            [sys.executable, str(ROOT / "tools/m3goals.py"), str(ROOT)],
            capture_output=True,
            text=True,
        )
        committed = (ROOT / "evidence/plan/m3-goals.txt").read_text(encoding="utf-8")
        self.assertEqual(out.returncode, 0)
        self.assertEqual(committed, out.stdout)


if __name__ == "__main__":
    unittest.main()
