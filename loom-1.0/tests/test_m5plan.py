"""Tests for the Loom 1.1 M5 plan gate set: green arms, red arms, locality,
exit codes, the micro-goal live-state invariant, the corpus refusal arms,
the round-trip corpus shape arms, determinism, manifest and the
independent re-check."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import m5planlint as ML  # noqa: E402
import m5goals  # noqa: E402
from m5plan_mutations import MUTATIONS, build_mutated_root  # noqa: E402
from m5goal_mutations import GOAL_MUTATIONS  # noqa: E402
from m5plan_falsify import run_suite  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SIX = [
    "m5_anchors",
    "m5_goals",
    "m5_mutations",
    "m5_ordering",
    "m5_scope",
    "m5_witness",
]
CORPUS_TSV = [
    "obs-025-copy-constructor.tsv",
    "obs-028-escape-hatch.tsv",
    "obs-031-row-canonicalised.tsv",
    "obs-036-fourth-modifier.tsv",
    "obs-053-open-authorisation.tsv",
]
PINNED_LAWS = {
    "obs-025-copy-constructor.tsv": "special-members-closed",
    "obs-028-escape-hatch.tsv": "hygiene-total",
    "obs-031-row-canonicalised.tsv": "row-source-order",
    "obs-036-fourth-modifier.tsv": "layout-modifiers-closed",
    "obs-053-open-authorisation.tsv": "authorization-closed",
}
ROUNDTRIP_LOOM = [
    "rt-01-pure-function.loom",
    "rt-02-row-source-order.loom",
    "rt-03-row-single-effect.loom",
    "rt-04-destructor.loom",
    "rt-05-layout-packed-align.loom",
    "rt-06-layout-vector.loom",
    "rt-07-infix-elaborates.loom",
    "rt-08-match-structural.loom",
]


def _foreign_lint_verdicts(root, rules):
    """Run the lint of a copied root without importing it into this process."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("m5planlint_foreign", root / "tools/m5planlint.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.run_rules(root, rules)


def register_states():
    states = {}
    text = (ROOT / "evidence/plan/m5-microgoals.tsv").read_text(encoding="utf-8")
    for i, line in enumerate(text.splitlines()):
        if i == 0 or not line.strip():
            continue
        cols = line.split("\t")
        states[cols[0]] = cols[6]
    return states


def live_verdicts():
    return {r["id"]: r["verdict"] for r in m5goals.observe(ROOT)}


class M5PlanGreen(unittest.TestCase):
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


class M5PlanRed(unittest.TestCase):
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
                failed = [r for r in failed if r != "m5_witness" or rule == "m5_witness"]
                self.assertEqual(
                    failed,
                    [rule],
                    "mutation %r reddened %s, not only %s" % (_desc, failed, rule),
                )


class M5PlanCli(unittest.TestCase):
    def test_exit_0_on_the_gated_set(self):
        rc = subprocess.call([sys.executable, str(ROOT / "tools/m5planlint.py")])
        self.assertEqual(rc, 0)

    def test_exit_1_on_a_mutated_root(self):
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", *MUTATIONS[0][2:4])
            rc = subprocess.call(
                [sys.executable, str(ROOT / "tools/m5planlint.py"), "--root", str(root)]
            )
            self.assertEqual(rc, 1)

    def test_exit_2_on_an_unknown_rule(self):
        rc = subprocess.call(
            [sys.executable, str(ROOT / "tools/m5planlint.py"), "--rule", "nope"],
            stdout=subprocess.DEVNULL,
        )
        self.assertEqual(rc, 2)

    def test_json_mode_reports_all_six_rules(self):
        out = subprocess.run(
            [sys.executable, str(ROOT / "tools/m5planlint.py"), "--json"],
            capture_output=True,
            text=True,
        )
        data = json.loads(out.stdout)
        self.assertEqual([r["rule"] for r in data["rules"]], SIX)
        self.assertTrue(all(r["verdict"] == "pass" for r in data["rules"]))


class M5RegisterState(unittest.TestCase):
    """The live-state invariant: every register row's state matches what
    tools/m5goals.py observes now, in both directions. These arms stay
    green across the whole red-to-green transition of M5."""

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


class M5RedArms(unittest.TestCase):
    """The committed red arms: corpus refusals, the round-trip corpus shape,
    the goal falsifier, the mirror's pins, all observed now."""

    def _refused(self, name):
        out = (ROOT / "evidence/plan/m5-corpus.txt").read_text(encoding="utf-8")
        return any(
            l.startswith("corpus=%s " % name) and "REFUSED" in l for l in out.splitlines()
        )

    def test_every_model_mutant_is_refused_by_the_mirror(self):
        for name in CORPUS_TSV:
            self.assertTrue(self._refused(name), "corpus input %s was not refused" % name)

    def test_every_refusal_names_its_pinned_law(self):
        evidence = (ROOT / "evidence/plan/m5-corpus.txt").read_text(encoding="utf-8")
        pinned = {}
        for line in evidence.splitlines():
            m = __import__("re").match(r"^corpus=(\S+) REFUSED verdict=FAIL law=(\S+)$", line)
            if m:
                pinned[m.group(1)] = m.group(2)
        self.assertEqual(pinned, PINNED_LAWS, "the corpus refusals are not law-pinned")

    def test_the_roundtrip_corpus_holds_eight_verified_inputs(self):
        out = (ROOT / "evidence/plan/m5-roundtrip.txt").read_text(encoding="utf-8")
        self.assertIn("summary: inputs=8 ok=8 refused=0", out)
        for name in ROUNDTRIP_LOOM:
            self.assertIn("rt=%s shape=OK" % name, out)

    def test_a_tampered_goal_evidence_file_reddens_the_witness(self):
        """The non-vacuity arm: the committed-evidence comparison must
        compare against bytes the fresh run has not overwritten."""
        import importlib.util

        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "evidence/plan/m5-goals.txt"
            path.write_text(
                path.read_text(encoding="utf-8").replace(
                    "detail=loomcore/", "detail=loomcore_x/", 1
                ),
                encoding="utf-8",
            )
            spec = importlib.util.spec_from_file_location("m5planlint_mut", root / "tools/m5planlint.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            results = mod.run_rules(root, {"m5_witness"})
            self.assertEqual(results[0]["verdict"], "fail")
            self.assertTrue(
                any("not reproduced" in x["detail"] for x in results[0]["findings"]),
                "the tampered goal evidence did not redden the reproduction check",
            )

    def test_the_d60_registry_pin_is_enforced_by_the_mirror(self):
        """A drifted ledger artifact reddens the mirror (the D-60
        registry-of-record pin; F-M5-1's ledger side)."""
        import importlib.util

        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "evidence/plan/obligations.tsv"
            path.write_text(
                path.read_text(encoding="utf-8").replace(
                    "V3\tM5\tloomcore/Layout.lean", "V3\tM5\tloomcore/Other.lean", 1
                ),
                encoding="utf-8",
            )
            spec = importlib.util.spec_from_file_location("m5model_mut", root / "tools/m5model.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            findings = mod.run_gate(root)
            self.assertTrue(
                any("D-60 registry-of-record pin" in x for x in findings),
                "the drifted ledger artifact did not redden the mirror",
            )

    def test_the_f_m5_1_divergence_pin_is_enforced_by_the_mirror(self):
        """F-M5-1's evergreen pin: a silent repair of the ratified plan's
        layering bullet reddens the mirror."""
        import importlib.util

        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "loom-1.1-plan.md"
            text = path.read_text(encoding="utf-8")
            self.assertIn("layout modifier closure (OBS-036)", text)
            path.write_text(
                text.replace("layout modifier closure (OBS-036)", "layout modifier closure", 1),
                encoding="utf-8",
            )
            spec = importlib.util.spec_from_file_location("m5model_mut2", root / "tools/m5model.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            findings = mod.run_gate(root)
            self.assertTrue(
                any("F-M5-1" in x for x in findings),
                "the silently repaired divergence did not redden the mirror",
            )

    def test_the_f_m5_2_retired_pointer_pin_is_enforced_by_the_mirror(self):
        """F-M5-2's evergreen pin: a silent repair of spec 6.6's retired
        'M1.5' anchor reddens the mirror."""
        import importlib.util

        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "loom-1.0-spec.md"
            text = path.read_text(encoding="utf-8")
            self.assertIn("M1.5 grows the auditor's cross-document table", text)
            path.write_text(
                text.replace(
                    "M1.5 grows the auditor's cross-document table",
                    "The parser milestone grows the auditor's cross-document table",
                    1,
                ),
                encoding="utf-8",
            )
            spec = importlib.util.spec_from_file_location("m5model_mut3", root / "tools/m5model.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            findings = mod.run_gate(root)
            self.assertTrue(
                any("F-M5-2" in x for x in findings),
                "the silently repaired retired pointer did not redden the mirror",
            )

    def test_the_f_m5_3_stale_residue_pin_is_enforced_by_the_mirror(self):
        """F-M5-3's evergreen pin: a silent repair of spec 6.10's stale
        'of the four effects' residue reddens the mirror."""
        import importlib.util

        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "loom-1.0-spec.md"
            text = path.read_text(encoding="utf-8")
            self.assertIn("of the four effects", text)
            path.write_text(
                text.replace("of the four effects", "of the nine effects", 1),
                encoding="utf-8",
            )
            spec = importlib.util.spec_from_file_location("m5model_mut4", root / "tools/m5model.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            findings = mod.run_gate(root)
            self.assertTrue(
                any("F-M5-3" in x for x in findings),
                "the silently repaired stale residue did not redden the mirror",
            )

    def test_a_noop_goal_falsifier_refuses_the_suite(self):
        out, rc = run_suite(
            MUTATIONS,
            [
                (
                    "m5-mg-011-noop",
                    "MG-011",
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
            path = root / "evidence/plan/m5-corpus.txt"
            path.write_text(
                path.read_text(encoding="utf-8").replace("law=", "lex=", 1),
                encoding="utf-8",
            )
            verdicts = _foreign_lint_verdicts(root, {"m5_witness"})
            self.assertEqual(verdicts[0]["verdict"], "fail")

    def test_a_tampered_corpus_evidence_file_reddens_the_witness_even_with_a_regenerated_manifest(self):
        """The F-M4-3 non-vacuity arm, inherited: the reproduction
        comparison reads the committed bytes before any fresh run, so a
        tampered corpus evidence file reddens the witness even where the
        manifest was regenerated and the live hash check cannot mask the
        vacancy."""
        import hashlib

        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "evidence/plan/m5-corpus.txt"
            path.write_text(
                path.read_text(encoding="utf-8").replace("law=", "lex=", 1),
                encoding="utf-8",
            )
            from m5plan_determinism import MANIFEST_FILES

            manifest = "".join(
                "%s  %s\n" % (hashlib.sha256((root / rel).read_bytes()).hexdigest(), rel)
                for rel in MANIFEST_FILES
                if (root / rel).exists()
            )
            (root / "evidence/plan/m5-manifest.txt").write_text(manifest, encoding="utf-8")
            verdicts = _foreign_lint_verdicts(root, {"m5_witness"})
            self.assertEqual(verdicts[0]["verdict"], "fail")
            self.assertTrue(
                any("not reproduced" in x["detail"] for x in verdicts[0]["findings"]),
                "the tampered corpus evidence did not redden the reproduction check",
            )

    def test_an_unpinned_corpus_refusal_reddens_the_corpus_run_and_the_witness(self):
        """A corpus mutant refused under the wrong law is a refused corpus
        run: the law pinning is load-bearing on both sides."""
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "evidence/plan/m5-corpus/obs-025-copy-constructor.tsv"
            text = path.read_text(encoding="utf-8")
            text = text.replace(
                "special-members\tset\tdestructor-and-copy-constructor",
                "special-members\tset\tdestructor-only",
            )
            text = text.replace("hygiene\tescape-hatch\tnone", "hygiene\tescape-hatch\tambient-capture")
            path.write_text(text, encoding="utf-8")
            out = subprocess.run(
                [sys.executable, str(ROOT / "tools/m5model.py"), "--corpus", "--root", str(root)],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(out.returncode, 0)
            self.assertIn("UNPINNED", out.stdout)
            verdicts = _foreign_lint_verdicts(root, {"m5_witness"})
            self.assertEqual(verdicts[0]["verdict"], "fail")

    def test_a_tampered_falsifier_evidence_file_reddens_the_witness(self):
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "evidence/plan/m5-falsifiers.txt"
            text = path.read_text(encoding="utf-8").replace("locality=EXACT", "locality=SPREAD(also=m5_goals)", 1)
            path.write_text(text, encoding="utf-8")
            verdicts = _foreign_lint_verdicts(root, {"m5_witness"})
            self.assertEqual(verdicts[0]["verdict"], "fail")

    def test_a_tampered_drill_record_reddens_the_witness(self):
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "evidence/plan/m5-drill.txt"
            path.write_text(
                path.read_text(encoding="utf-8").replace(
                    "drill=d01-correct-flip result=PASS red_rules=0",
                    "drill=d01-correct-flip result=PASS red_rules=m5_goals", 1),
                encoding="utf-8",
            )
            verdicts = _foreign_lint_verdicts(root, {"m5_witness"})
            self.assertEqual(verdicts[0]["verdict"], "fail")

    def test_a_tampered_pinned_file_reddens_the_witness(self):
        """The live hash check: the lint verifies every pinned hash."""
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "tools/m5drill.py"
            path.write_text(path.read_text(encoding="utf-8") + "\n# tampered\n", encoding="utf-8")
            verdicts = _foreign_lint_verdicts(root, {"m5_witness"})
            self.assertEqual(verdicts[0]["verdict"], "fail")
            self.assertTrue(
                any("does not verify" in x["detail"] for x in verdicts[0]["findings"]),
                "the tampered pinned file did not redden the manifest check",
            )

    def test_a_tampered_dump_rendering_reddens_the_witness(self):
        """The round-trip target is committed evidence."""
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "evidence/plan/m5-dump.txt"
            path.write_text(path.read_text(encoding="utf-8").replace("escape-hatch none", "escape-hatch some", 1), encoding="utf-8")
            verdicts = _foreign_lint_verdicts(root, {"m5_witness"})
            self.assertEqual(verdicts[0]["verdict"], "fail")
            self.assertTrue(
                any("dump rendering" in x["detail"] for x in verdicts[0]["findings"]),
                "the tampered dump rendering did not redden the reproduction check",
            )

    def test_a_tampered_roundtrip_record_reddens_the_witness(self):
        """The round-trip corpus's committed shape record is evidence."""
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "evidence/plan/m5-roundtrip.txt"
            path.write_text(
                path.read_text(encoding="utf-8").replace(
                    "summary: inputs=8 ok=8 refused=0", "summary: inputs=8 ok=7 refused=1", 1
                ),
                encoding="utf-8",
            )
            verdicts = _foreign_lint_verdicts(root, {"m5_witness"})
            self.assertEqual(verdicts[0]["verdict"], "fail")
            self.assertTrue(
                any("round-trip record is not reproduced" in x["detail"] for x in verdicts[0]["findings"]),
                "the tampered round-trip record did not redden the reproduction check",
            )

    def test_a_shape_violating_roundtrip_input_reddens_the_shape_run_and_the_witness(self):
        """The round-trip corpus's shape laws are load-bearing: a corpus
        input that violates the row's single surface form is refused."""
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "evidence/plan/m5-roundtrip/rt-02-row-source-order.loom"
            path.write_text(
                path.read_text(encoding="utf-8").replace(
                    "-> Page ! net, fail(Bad)", "-> Page\n    effects: net, fail(Bad)", 1
                ),
                encoding="utf-8",
            )
            out = subprocess.run(
                [sys.executable, str(ROOT / "tools/m5model.py"), "--roundtrip", "--root", str(root)],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(out.returncode, 0)
            self.assertIn("REFUSED", out.stdout)
            verdicts = _foreign_lint_verdicts(root, {"m5_witness"})
            self.assertEqual(verdicts[0]["verdict"], "fail")

    def test_the_goal_falsifier_reddens_exactly_its_goal(self):
        with tempfile.TemporaryDirectory() as td:
            _mid, gid, _desc, doc, transform = GOAL_MUTATIONS[0]
            root = build_mutated_root(Path(td) / "m", doc, transform)
            import importlib.util

            spec = importlib.util.spec_from_file_location("m5goals_mut", root / "tools/m5goals.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            results = {g["id"]: g["verdict"] for g in mod.observe(root)}
            self.assertEqual(results[gid], "red", "the falsifier did not redden its goal")
            others = {g: v for g, v in results.items() if g != gid}
            self.assertTrue(
                all(v == "red" for g, v in others.items()),
                "at delivery every other goal is red; the falsifier must not turn one green",
            )


class M5Pipeline(unittest.TestCase):
    def test_falsifier_suite_exits_0_with_the_derived_count_all_red_and_surgical(self):
        """The expected count is derived (6 rule mutations plus the
        register's green rows), never hardcoded, so a legitimate
        M5-in-progress tree is not refused."""
        green = [g for g, s in register_states().items() if s == "green"]
        expected = "mutations=%d red_observed=%d not_observed=0 locality_exact=%d locality_violations=0" % (
            6 + len(green), 6 + len(green), 6 + len(green))
        out = subprocess.run(
            [sys.executable, str(ROOT / "tools/m5plan_falsify.py")],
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
            [sys.executable, str(ROOT / "tools/m5plan_determinism.py")],
            capture_output=True,
            text=True,
        )
        self.assertEqual(out.returncode, 0)
        self.assertIn(" fail=0", out.stdout)

    def test_independent_check_exits_0(self):
        out = subprocess.run(
            [sys.executable, str(ROOT / "validation/m5_independent_check.py")],
            capture_output=True,
            text=True,
        )
        self.assertEqual(out.returncode, 0)
        self.assertIn("m5 independent check: PASS", out.stdout)

    def test_the_protocol_drill_is_green_and_reproduced(self):
        out = subprocess.run(
            [sys.executable, str(ROOT / "tools/m5drill.py")],
            capture_output=True,
            text=True,
        )
        self.assertEqual(out.returncode, 0)
        self.assertIn("drill=d01-correct-flip result=PASS red_rules=0", out.stdout)
        self.assertIn("summary: drills=10 pass=10 fail=0", out.stdout)
        committed = (ROOT / "evidence/plan/m5-drill.txt").read_text(encoding="utf-8")
        self.assertEqual(committed, out.stdout)

    def test_goal_evidence_is_reproduced_by_a_fresh_run(self):
        out = subprocess.run(
            [sys.executable, str(ROOT / "tools/m5goals.py"), str(ROOT)],
            capture_output=True,
            text=True,
        )
        committed = (ROOT / "evidence/plan/m5-goals.txt").read_text(encoding="utf-8")
        self.assertEqual(out.returncode, 0)
        self.assertEqual(committed, out.stdout)


if __name__ == "__main__":
    unittest.main()
