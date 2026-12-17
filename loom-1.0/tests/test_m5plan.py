"""Tests for the Loom 1.1 M5 plan gate set: green arms, red arms, locality,
exit codes, the micro-goal live-state invariant, the corpus refusal arms,
determinism, manifest and the independent re-check."""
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
    "obs-028-hygiene-escape.tsv",
    "obs-031-row-canonicalised.tsv",
    "obs-036-fourth-modifier.tsv",
    "obs-053-pointer-drift.tsv",
]
PINNED_LAWS = {
    "obs-025-copy-constructor.tsv": "special-members-closed",
    "obs-028-hygiene-escape.tsv": "hygiene-total",
    "obs-031-row-canonicalised.tsv": "row-order-source",
    "obs-036-fourth-modifier.tsv": "layout-modifiers-closed",
    "obs-053-pointer-drift.tsv": "crossdoc-pointer-consistent",
}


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
    """The committed red arms: corpus refusals, the goal falsifier, the
    mirror's pins, all observed now."""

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

    def test_the_f_m5_1_artifact_pin_is_enforced_by_the_mirror(self):
        """A drifted ledger artifact reddens the mirror (the F-M5-1 pin)."""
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
                any("F-M5-1 pin" in x for x in findings),
                "the drifted ledger artifact did not redden the mirror",
            )

    def test_the_f_m5_1_pin_is_enforced_symmetrically_against_the_plan(self):
        """F-M5-1's other side: a silent repair of the 1.1 plan's layering
        bullet reddens the mirror too."""
        import importlib.util

        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "loom-1.1-plan.md"
            text = path.read_text(encoding="utf-8")
            self.assertIn("the\n   layout modifier closure (OBS-036)", text)
            path.write_text(
                text.replace("the\n   layout modifier closure (OBS-036)", "the\n   layout modifier closure (OBS-025)"),
                encoding="utf-8",
            )
            spec = importlib.util.spec_from_file_location("m5model_mut2", root / "tools/m5model.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            findings = mod.run_gate(root)
            self.assertTrue(
                any("F-M5-1" in x for x in findings),
                "the silently repaired layering bullet did not redden the mirror",
            )

    def test_the_f_m5_2_pointer_pin_is_enforced_by_the_mirror(self):
        """F-M5-2's evergreen pin: a silent repair of the retired M1.5
        pointer reddens the mirror."""
        import importlib.util

        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "loom-1.0-spec.md"
            text = path.read_text(encoding="utf-8")
            needle = "### 6.6 The cross-document authorization for M1.5"
            self.assertIn(needle, text)
            text = text.replace(needle, "### 6.6 The cross-document authorization", 1)
            text = text.replace("M1.5 grows the auditor's", "The auditor's", 1)
            path.write_text(text, encoding="utf-8")
            spec = importlib.util.spec_from_file_location("m5model_mut3", root / "tools/m5model.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            findings = mod.run_gate(root)
            self.assertTrue(
                any("F-M5-2" in x for x in findings),
                "the silently repaired pointer did not redden the mirror",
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
                "special\tset\tcopy-constructor-allowed",
                "special\tset\tdestructor-only",
            )
            text = text.replace("hygiene\tescape-hatch\tnone", "hygiene\tescape-hatch\tescape-allowed")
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


class M5PipelineFalsify(unittest.TestCase):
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

    def test_goal_evidence_is_reproduced_by_a_fresh_run(self):
        out = subprocess.run(
            [sys.executable, str(ROOT / "tools/m5goals.py"), str(ROOT)],
            capture_output=True,
            text=True,
        )
        committed = (ROOT / "evidence/plan/m5-goals.txt").read_text(encoding="utf-8")
        self.assertEqual(out.returncode, 0)
        self.assertEqual(committed, out.stdout)


class M5PipelineDeterminism(unittest.TestCase):
    def test_determinism_harness_exits_0(self):
        out = subprocess.run(
            [sys.executable, str(ROOT / "tools/m5plan_determinism.py")],
            capture_output=True,
            text=True,
        )
        self.assertEqual(out.returncode, 0)
        self.assertIn(" fail=0", out.stdout)


class M5PipelineIndependent(unittest.TestCase):
    def test_independent_check_exits_0(self):
        out = subprocess.run(
            [sys.executable, str(ROOT / "validation/m5_independent_check.py")],
            capture_output=True,
            text=True,
        )
        self.assertEqual(out.returncode, 0)
        self.assertIn("m5 independent check: PASS", out.stdout)


class M5PipelineDrill(unittest.TestCase):
    def test_the_protocol_drill_is_green_and_reproduced(self):
        out = subprocess.run(
            [sys.executable, str(ROOT / "tools/m5drill.py")],
            capture_output=True,
            text=True,
        )
        self.assertEqual(out.returncode, 0)
        self.assertIn("drill=d01-correct-flip result=PASS red_rules=0", out.stdout)
        self.assertIn("drill=d11-shrunk-manifest result=RED-EXPECTED", out.stdout)
        self.assertIn("summary: drills=11 pass=11 fail=0", out.stdout)
        committed = (ROOT / "evidence/plan/m5-drill.txt").read_text(encoding="utf-8")
        self.assertEqual(committed, out.stdout)


class M5Hardening(unittest.TestCase):
    """The committed red arms of the hardening audit's repairs: F-M5-3
    (the model is closed under addition), F-M5-4 (the manifest's file set
    is re-derived) and F-M5-5 (locator closure: cited files must be
    pinned). Each arm was observed green-on-corruption before its
    repair; each must be observed red now."""

    def test_a_prepended_contradicting_model_row_is_refused(self):
        """F-M5-3's arm: before the repair, prepending a contradicting
        row evaded the mirror (the original cell last-wins and the
        mutant was ACCEPTED); the closed schema refuses it now."""
        import importlib.util

        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "evidence/plan/m5-model.tsv"
            path.write_text(
                "hygiene\tescape-hatch\tescape-allowed\n"
                + path.read_text(encoding="utf-8"),
                encoding="utf-8",
            )
            spec = importlib.util.spec_from_file_location("m5model_hard", root / "tools/m5model.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            findings = mod.run_gate(root)
            self.assertTrue(
                any("closed schema" in x or "duplicate cell" in x for x in findings),
                "the prepended contradicting row was not refused by the closed schema",
            )

    def test_an_unknown_model_cell_is_refused(self):
        """F-M5-3's second arm: unknown-kind junk rows are findings, so a
        corpus mutant cannot smuggle a new key past the expected cells."""
        import importlib.util

        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "evidence/plan/m5-model.tsv"
            path.write_text(
                path.read_text(encoding="utf-8") + "escape\thatch\tallowed\n",
                encoding="utf-8",
            )
            spec = importlib.util.spec_from_file_location("m5model_hard2", root / "tools/m5model.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            findings = mod.run_gate(root)
            self.assertTrue(
                any("unknown cell escape hatch" in x for x in findings),
                "the unknown-kind junk row was not refused by the closed schema",
            )

    def test_a_duplicate_model_cell_is_refused(self):
        """F-M5-3's third arm: a duplicate cell is a finding, so a corpus
        mutant cannot append a contradicting row after the original."""
        import importlib.util

        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "evidence/plan/m5-model.tsv"
            path.write_text(
                path.read_text(encoding="utf-8") + "hygiene\tescape-hatch\tescape-allowed\n",
                encoding="utf-8",
            )
            spec = importlib.util.spec_from_file_location("m5model_hard3", root / "tools/m5model.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            findings = mod.run_gate(root)
            self.assertTrue(
                any("duplicate cell hygiene escape-hatch" in x for x in findings),
                "the appended duplicate row was not refused by the closed schema",
            )

    def test_a_shrunk_manifest_reddens_the_witness(self):
        """F-M5-4's arm: before the repair, removing a manifest entry left
        the witness green (every present entry verified, nothing re-derived
        the set); the witness re-derives the closure now."""
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "evidence/plan/m5-manifest.txt"
            lines = path.read_text(encoding="utf-8").splitlines()
            path.write_text(
                "\n".join(l for l in lines if not l.endswith(" tools/m5drill.py")) + "\n",
                encoding="utf-8",
            )
            verdicts = _foreign_lint_verdicts(root, {"m5_witness"})
            self.assertEqual(verdicts[0]["verdict"], "fail")
            self.assertTrue(
                any("is missing" in x["detail"] and "tools/m5drill.py" in x["detail"] for x in verdicts[0]["findings"]),
                "the shrunk manifest did not redden the set re-derivation",
            )

    def test_an_extra_manifest_entry_reddens_the_witness(self):
        """F-M5-4's symmetric arm: a manifest that grew a pin no closure
        names is a refused witness too."""
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "evidence/plan/m5-manifest.txt"
            import hashlib

            path.write_text(
                path.read_text(encoding="utf-8")
                + "%s  evidence/plan/m5-extra.txt\n"
                % hashlib.sha256(b"stale").hexdigest(),
                encoding="utf-8",
            )
            verdicts = _foreign_lint_verdicts(root, {"m5_witness"})
            self.assertEqual(verdicts[0]["verdict"], "fail")
            self.assertTrue(
                any("no closure names" in x["detail"] for x in verdicts[0]["findings"]),
                "the extra manifest entry did not redden the set re-derivation",
            )

    def test_an_unpinned_locator_reddens_the_witness(self):
        """F-M5-5's arm: before the repair, a register row could cite any
        existing file and no rule required the citation to be pinned; the
        witness holds locator closure over the pinning universe now."""
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            (root / "evidence/plan/m5-unpinned.txt").write_text("junk\n", encoding="utf-8")
            path = root / "evidence/plan/m5-microgoals.tsv"
            path.write_text(
                path.read_text(encoding="utf-8").replace(
                    "tool:tools/m5model.py", "evidence:evidence/plan/m5-unpinned.txt", 1
                ),
                encoding="utf-8",
            )
            from m5plan_determinism import MANIFEST_FILES
            import hashlib

            manifest = "".join(
                "%s  %s\n" % (hashlib.sha256((root / rel).read_bytes()).hexdigest(), rel)
                for rel in MANIFEST_FILES
                if (root / rel).exists()
            )
            (root / "evidence/plan/m5-manifest.txt").write_text(manifest, encoding="utf-8")
            verdicts = _foreign_lint_verdicts(root, {"m5_witness"})
            self.assertEqual(verdicts[0]["verdict"], "fail")
            self.assertTrue(
                any("no committed manifest pins" in x["detail"] for x in verdicts[0]["findings"]),
                "the unpinned citation did not redden the locator closure",
            )

    def test_the_locator_closure_holds_over_the_committed_register(self):
        """The positive arm: every locator of the committed register is
        pinned by some committed manifest of the set."""
        import importlib.util

        spec = importlib.util.spec_from_file_location("m5lint_hard", ROOT / "tools/m5planlint.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        ctx = mod.Ctx(ROOT)
        universe = ctx.pinning_universe
        for _lineno, cols in ctx.rows:
            if len(cols) != 8:
                continue
            for cell in (cols[1], cols[2]):
                for loc_ in cell.split():
                    target = None
                    if loc_.startswith(("corpus:", "evidence:", "tool:")):
                        target = loc_.split(":", 1)[1]
                    if target is not None:
                        self.assertIn(target, universe, "locator %s cites an unpinned file" % loc_)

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
