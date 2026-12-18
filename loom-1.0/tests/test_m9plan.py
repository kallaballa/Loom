"""Tests for the Loom 1.1 M9 plan gate set: green arms, red arms, locality,
exit codes, the micro-goal live-state invariant, the corpus refusal arms,
determinism, manifest and the independent re-check."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import m9planlint as ML  # noqa: E402
import m9goals  # noqa: E402
from m9plan_mutations import MUTATIONS, build_mutated_root  # noqa: E402
from m9goal_mutations import GOAL_MUTATIONS  # noqa: E402
from m9plan_falsify import run_suite  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SIX = [
    "m9_anchors",
    "m9_goals",
    "m9_mutations",
    "m9_ordering",
    "m9_scope",
    "m9_witness",
]
CORPUS_TSV = [
    "obs-007-fifth-assumption.tsv",
    "obs-020-trust-gate-g8.tsv",
    "obs-048-flag-drift.tsv",
    "obs-054-allocating-write.tsv",
    "obs-056-codegen-drift.tsv",
]
PINNED_LAWS = {
    "obs-007-fifth-assumption.tsv": "assumption-set-closed-ended",
    "obs-020-trust-gate-g8.tsv": "injected-values-are-stage-distinctions",
    "obs-048-flag-drift.tsv": "same-tuple-same-bytes",
    "obs-054-allocating-write.tsv": "page-write-allocates-nothing",
    "obs-056-codegen-drift.tsv": "llvm-codegen-tuple-deterministic",
}


def _foreign_lint_verdicts(root, rules):
    """Run the lint of a copied root without importing it into this process."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("m9planlint_foreign", root / "tools/m9planlint.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.run_rules(root, rules)


def register_states():
    states = {}
    text = (ROOT / "evidence/plan/m9-microgoals.tsv").read_text(encoding="utf-8")
    for i, line in enumerate(text.splitlines()):
        if i == 0 or not line.strip():
            continue
        cols = line.split("\t")
        states[cols[0]] = cols[6]
    return states


def live_verdicts():
    return {r["id"]: r["verdict"] for r in m9goals.observe(ROOT)}


class M9PlanGreen(unittest.TestCase):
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


class M9PlanRed(unittest.TestCase):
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
                failed = [r for r in failed if r != "m9_witness" or rule == "m9_witness"]
                self.assertEqual(
                    failed,
                    [rule],
                    "mutation %r reddened %s, not only %s" % (_desc, failed, rule),
                )


class M9PlanCli(unittest.TestCase):
    def test_exit_0_on_the_gated_set(self):
        rc = subprocess.call([sys.executable, str(ROOT / "tools/m9planlint.py")])
        self.assertEqual(rc, 0)

    def test_exit_1_on_a_mutated_root(self):
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", *MUTATIONS[0][2:4])
            rc = subprocess.call(
                [sys.executable, str(ROOT / "tools/m9planlint.py"), "--root", str(root)]
            )
            self.assertEqual(rc, 1)

    def test_exit_2_on_an_unknown_rule(self):
        rc = subprocess.call(
            [sys.executable, str(ROOT / "tools/m9planlint.py"), "--rule", "nope"],
            stdout=subprocess.DEVNULL,
        )
        self.assertEqual(rc, 2)

    def test_json_mode_reports_all_six_rules(self):
        out = subprocess.run(
            [sys.executable, str(ROOT / "tools/m9planlint.py"), "--json"],
            capture_output=True,
            text=True,
        )
        data = json.loads(out.stdout)
        self.assertEqual([r["rule"] for r in data["rules"]], SIX)
        self.assertTrue(all(r["verdict"] == "pass" for r in data["rules"]))


class M9RegisterState(unittest.TestCase):
    """The live-state invariant: every register row's state matches what
    tools/m9goals.py observes now, in both directions. These arms stay
    green across the whole red-to-green transition of M9."""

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


class M9RedArms(unittest.TestCase):
    """The committed red arms: corpus refusals, the goal falsifier, the
    mirror's pins, all observed now."""

    def _refused(self, name):
        out = (ROOT / "evidence/plan/m9-corpus.txt").read_text(encoding="utf-8")
        return any(
            l.startswith("corpus=%s " % name) and "REFUSED" in l for l in out.splitlines()
        )

    def test_every_model_mutant_is_refused_by_the_mirror(self):
        for name in CORPUS_TSV:
            self.assertTrue(self._refused(name), "corpus input %s was not refused" % name)

    def test_every_refusal_names_its_pinned_law(self):
        evidence = (ROOT / "evidence/plan/m9-corpus.txt").read_text(encoding="utf-8")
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
            path = root / "evidence/plan/m9-goals.txt"
            path.write_text(
                path.read_text(encoding="utf-8").replace(
                    "detail=loomcore/", "detail=loomcore_x/", 1
                ),
                encoding="utf-8",
            )
            spec = importlib.util.spec_from_file_location("m9planlint_mut", root / "tools/m9planlint.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            results = mod.run_rules(root, {"m9_witness"})
            self.assertEqual(results[0]["verdict"], "fail")
            self.assertTrue(
                any("not reproduced" in x["detail"] for x in results[0]["findings"]),
                "the tampered goal evidence did not redden the reproduction check",
            )

    def test_the_m9_artifact_pin_is_enforced_by_the_mirror(self):
        """A drifted ledger artifact reddens the mirror (the M9 pin)."""
        import importlib.util

        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "evidence/plan/obligations.tsv"
            path.write_text(
                path.read_text(encoding="utf-8").replace(
                    "V2\tM9\ttests/image_atomicity.py", "V2\tM9\ttests/other.py", 1
                ),
                encoding="utf-8",
            )
            spec = importlib.util.spec_from_file_location("m9model_mut", root / "tools/m9model.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            findings = mod.run_gate(root)
            self.assertTrue(
                any("M9 artifact pin" in x for x in findings),
                "the drifted ledger artifact did not redden the mirror",
            )

    def test_the_f_m9_1_predecessor_pin_is_enforced_by_the_mirror(self):
        """F-M9-1's evergreen pin: a silent edit of the total dependency
        order sentence, or of the M8 exit cell, reddens the mirror."""
        import importlib.util

        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "loom-1.1-plan.md"
            text = path.read_text(encoding="utf-8")
            self.assertIn("M7 → M8 → M9", text)
            path.write_text(
                text.replace("M7 → M8 → M9", "M7 → M9", 1),
                encoding="utf-8",
            )
            spec = importlib.util.spec_from_file_location("m9model_mut1", root / "tools/m9model.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            findings = mod.run_gate(root)
            self.assertTrue(
                any("F-M9-1" in x for x in findings),
                "the silently edited dependency order did not redden the mirror",
            )

    def test_the_f_m9_1_m8_cell_pin_is_enforced_by_the_mirror(self):
        """F-M9-1's other side: a silent edit of the M8 exit cell reddens
        the mirror."""
        import importlib.util

        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "loom-1.1-plan.md"
            text = path.read_text(encoding="utf-8")
            self.assertIn("eight decidable checks, each with a committed refusal", text)
            path.write_text(
                text.replace(
                    "eight decidable checks, each with a committed refusal",
                    "eight advisory checks, each with a committed refusal",
                    1,
                ),
                encoding="utf-8",
            )
            spec = importlib.util.spec_from_file_location("m9model_mut2", root / "tools/m9model.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            findings = mod.run_gate(root)
            self.assertTrue(
                any("F-M9-1" in x for x in findings),
                "the silently edited M8 exit cell did not redden the mirror",
            )

    def test_the_f_m9_2_shape_pin_is_enforced_by_the_mirror(self):
        """F-M9-2's evergreen pin: a silent re-levelling or re-assignment of
        OBS-007's row reddens the mirror."""
        import importlib.util

        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "evidence/plan/obligations.tsv"
            text = path.read_text(encoding="utf-8")
            self.assertIn("V2\tM9\tloomcore/Assumptions.lean", text)
            path.write_text(
                text.replace("V2\tM9\tloomcore/Assumptions.lean", "V3\tM9\tloomcore/Assumptions.lean", 1),
                encoding="utf-8",
            )
            spec = importlib.util.spec_from_file_location("m9model_mut3", root / "tools/m9model.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            findings = mod.run_gate(root)
            self.assertTrue(
                any("F-M9-2" in x for x in findings),
                "the silently re-levelled OBS-007 row did not redden the mirror",
            )

    def test_the_f_m9_3_wording_pin_is_enforced_by_the_mirror(self):
        """F-M9-3's evergreen pin: a silent edit of the ledger's OBS-008
        claim wording reddens the mirror."""
        import importlib.util

        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "evidence/plan/obligations.tsv"
            text = path.read_text(encoding="utf-8")
            self.assertIn("Theorem 2.1: level identity is stable under reordering", text)
            path.write_text(
                text.replace(
                    "Theorem 2.1: level identity is stable under reordering",
                    "Theorem 2.1: level identity is stable",
                    1,
                ),
                encoding="utf-8",
            )
            spec = importlib.util.spec_from_file_location("m9model_mut4", root / "tools/m9model.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            findings = mod.run_gate(root)
            self.assertTrue(
                any("F-M9-3" in x for x in findings),
                "the silently edited OBS-008 claim did not redden the mirror",
            )

    def test_the_axiom_register_pin_is_enforced_by_the_mirror(self):
        """The toolchain registration pin: a fourth axiom row, or a dropped
        toolchain row, reddens the mirror."""
        import importlib.util

        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "evidence/plan/axioms.tsv"
            path.write_text(
                path.read_text(encoding="utf-8")
                + "loom_evil_fourth_interface\t7.4\ta fourth runtime interface, never registered\n",
                encoding="utf-8",
            )
            spec = importlib.util.spec_from_file_location("m9model_mut5", root / "tools/m9model.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            findings = mod.run_gate(root)
            self.assertTrue(
                any("axioms:" in x for x in findings),
                "the unregistered fourth interface did not redden the mirror",
            )

    def test_a_tampered_sibling_manifest_entry_reddens_the_witness(self):
        """F-M9-5's red arm: a tampered entry in a sibling manifest reddens
        the witness's entry-by-entry verification, and no count pin can
        mask it — the check is live on every entry, whatever the length."""
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "evidence/plan/m7-manifest.txt"
            path.write_text(
                path.read_text(encoding="utf-8").replace("tools/m7", "tools/m9", 1),
                encoding="utf-8",
            )
            verdicts = _foreign_lint_verdicts(root, {"m9_witness"})
            self.assertEqual(verdicts[0]["verdict"], "fail")
            self.assertTrue(
                any("does not verify entry-by-entry" in x["detail"] for x in verdicts[0]["findings"]),
                "the tampered sibling manifest did not redden the entry-by-entry check",
            )

    def test_a_noop_goal_falsifier_refuses_the_suite(self):
        out, rc = run_suite(
            MUTATIONS,
            [
                (
                    "m9-mg-015-noop",
                    "MG-015",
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
            path = root / "evidence/plan/m9-corpus.txt"
            path.write_text(
                path.read_text(encoding="utf-8").replace("law=", "lex=", 1),
                encoding="utf-8",
            )
            verdicts = _foreign_lint_verdicts(root, {"m9_witness"})
            self.assertEqual(verdicts[0]["verdict"], "fail")

    def test_a_tampered_corpus_evidence_file_reddens_the_witness_even_with_a_regenerated_manifest(self):
        """The F-M4-3 non-vacuity arm, inherited from birth: the
        reproduction comparison reads the committed bytes before any fresh
        run, so a tampered corpus evidence file reddens the witness even
        where the manifest was regenerated and the live hash check cannot
        mask the vacancy."""
        import hashlib

        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "evidence/plan/m9-corpus.txt"
            path.write_text(
                path.read_text(encoding="utf-8").replace("law=", "lex=", 1),
                encoding="utf-8",
            )
            from m9plan_determinism import MANIFEST_FILES

            manifest = "".join(
                "%s  %s\n" % (hashlib.sha256((root / rel).read_bytes()).hexdigest(), rel)
                for rel in MANIFEST_FILES
                if (root / rel).exists()
            )
            (root / "evidence/plan/m9-manifest.txt").write_text(manifest, encoding="utf-8")
            verdicts = _foreign_lint_verdicts(root, {"m9_witness"})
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
            path = root / "evidence/plan/m9-corpus/obs-020-trust-gate-g8.tsv"
            text = path.read_text(encoding="utf-8")
            text = text.replace("injection\tgate\tg8-added", "injection\tgate\tnone-g8-rejected")
            text = text.replace("page\tstorage\tpre-allocated", "page\tstorage\tallocated-on-write")
            path.write_text(text, encoding="utf-8")
            out = subprocess.run(
                [sys.executable, str(ROOT / "tools/m9model.py"), "--corpus", "--root", str(root)],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(out.returncode, 0)
            self.assertIn("UNPINNED", out.stdout)
            verdicts = _foreign_lint_verdicts(root, {"m9_witness"})
            self.assertEqual(verdicts[0]["verdict"], "fail")

    def test_a_tampered_falsifier_evidence_file_reddens_the_witness(self):
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "evidence/plan/m9-falsifiers.txt"
            text = path.read_text(encoding="utf-8").replace("locality=EXACT", "locality=SPREAD(also=m9_goals)", 1)
            path.write_text(text, encoding="utf-8")
            verdicts = _foreign_lint_verdicts(root, {"m9_witness"})
            self.assertEqual(verdicts[0]["verdict"], "fail")

    def test_a_tampered_drill_record_reddens_the_witness(self):
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "evidence/plan/m9-drill.txt"
            path.write_text(
                path.read_text(encoding="utf-8").replace(
                    "drill=d01-correct-flip result=PASS red_rules=0",
                    "drill=d01-correct-flip result=PASS red_rules=m9_goals", 1),
                encoding="utf-8",
            )
            verdicts = _foreign_lint_verdicts(root, {"m9_witness"})
            self.assertEqual(verdicts[0]["verdict"], "fail")

    def test_a_tampered_pinned_file_reddens_the_witness(self):
        """The live hash check: the lint verifies every pinned hash."""
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "tools/m9drill.py"
            path.write_text(path.read_text(encoding="utf-8") + "\n# tampered\n", encoding="utf-8")
            verdicts = _foreign_lint_verdicts(root, {"m9_witness"})
            self.assertEqual(verdicts[0]["verdict"], "fail")
            self.assertTrue(
                any("does not verify" in x["detail"] for x in verdicts[0]["findings"]),
                "the tampered pinned file did not redden the manifest check",
            )

    def test_a_tampered_dump_rendering_reddens_the_witness(self):
        """The round-trip target is committed evidence."""
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "evidence/plan/m9-dump.txt"
            path.write_text(path.read_text(encoding="utf-8").replace("window none", "window some", 1), encoding="utf-8")
            verdicts = _foreign_lint_verdicts(root, {"m9_witness"})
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

            spec = importlib.util.spec_from_file_location("m9goals_mut", root / "tools/m9goals.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            results = {g["id"]: g["verdict"] for g in mod.observe(root)}
            self.assertEqual(results[gid], "red", "the falsifier did not redden its goal")
            others = {g: v for g, v in results.items() if g != gid}
            self.assertTrue(
                all(v == "red" for g, v in others.items()),
                "at delivery every other goal is red; the falsifier must not turn one green",
            )


class M9HardeningArms(unittest.TestCase):
    """The hardening arms: the F-M9-1 exit gate is observed red on each
    corruption and green on a positive control, so the check cannot rot
    into a refusal that proves nothing; the F-M6-6 manifest repair carries
    its own arm; the F-M9-4 harness-stub repair refuses the stub that
    refuses everything."""

    STUB_PLAIN = (
        "def observe(root=None, upto=12):\n"
        "    return [{\"id\": \"MG-%03d\" % n, \"verdict\": \"green\", \"detail\": \"stub\"}\n"
        "            for n in range(1, 3)]\n"
    )
    STUB_WITH_PREDICATES = (
        "PREDICATES = {\n"
        "    \"MG-001\": lambda root: (True, \"stub\"),\n"
        "    \"MG-002\": lambda root: (True, \"stub\"),\n"
        "}\n"
        "\n"
        "def observe(root=None, upto=12):\n"
        "    return [{\"id\": gid, \"verdict\": \"green\", \"detail\": \"stub\"} for gid in PREDICATES]\n"
    )
    STUB_WITH_PREDICATES_THREE = (
        "PREDICATES = {\n"
        "    \"MG-001\": lambda root: (True, \"stub\"),\n"
        "    \"MG-002\": lambda root: (True, \"stub\"),\n"
        "    \"MG-003\": lambda root: (True, \"stub\"),\n"
        "}\n"
        "\n"
        "def observe(root=None, upto=12):\n"
        "    return [{\"id\": gid, \"verdict\": \"green\", \"detail\": \"stub\"} for gid in PREDICATES]\n"
    )

    def _root_with_stub(self, td, stub, register=None, m8_manifest=None, tag="h"):
        root = build_mutated_root(Path(td) / tag, "goals", lambda t: t)
        (root / "tools/m8goals.py").write_text(stub, encoding="utf-8")
        if register is not None:
            (root / "evidence/plan/m8-microgoals.tsv").write_text(register, encoding="utf-8")
        if m8_manifest is not None:
            (root / "evidence/plan/m8-manifest.txt").write_text(m8_manifest, encoding="utf-8")
        import importlib.util

        spec = importlib.util.spec_from_file_location("m9goals_hard", root / "tools/m9goals.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return root, mod

    def test_a_stub_m8_runner_without_a_register_does_not_satisfy_the_exit_gate(self):
        """F-M9-1's red arm: the exit audit's M8 gate demands the committed
        register, not merely a runner that observes green."""
        with tempfile.TemporaryDirectory() as td:
            _root, mod = self._root_with_stub(td, self.STUB_WITH_PREDICATES)
            ok, detail = mod._m8_register_all_green(_root)
            self.assertFalse(ok)
            self.assertIn("register", detail)

    def test_a_stub_m8_runner_with_a_red_register_row_does_not_satisfy_the_exit_gate(self):
        register = (
            "id\tred\tgreen\tdischarges\ttest\tartifact\tstate\tnote\n"
            "MG-001\tgoal-red:MG-001\tgoal-green:MG-001\tOBS-015\ttests/x.py::A::b\tloomcore/Gates.lean\tred\tn\n"
            "MG-002\tgoal-red:MG-002\tgoal-green:MG-002\tOBS-040\ttests/x.py::A::b\tloomcore/Init.lean\tgreen\tn\n"
        )
        with tempfile.TemporaryDirectory() as td:
            _root, mod = self._root_with_stub(td, self.STUB_WITH_PREDICATES, register=register)
            ok, detail = mod._m8_register_all_green(_root)
            self.assertFalse(ok)
            self.assertIn("non-green", detail)

    def test_a_fabricated_one_row_register_does_not_satisfy_the_exit_gate(self):
        """F-M7-6's first red arm, extended to M8: a fabricated register
        with a non-MG id refuses the gate."""
        register = (
            "id\tred\tgreen\tdischarges\ttest\tartifact\tstate\tnote\n"
            "XX-001\tgoal-red:XX-001\tgoal-green:XX-001\tOBS-015\ttests/x.py::A::b\tloomcore/Gates.lean\tgreen\tn\n"
        )
        with tempfile.TemporaryDirectory() as td:
            _root, mod = self._root_with_stub(td, self.STUB_WITH_PREDICATES, register=register)
            ok, detail = mod._m8_register_all_green(_root)
            self.assertFalse(ok)
            self.assertIn("not MG-nnn", detail)

    def test_a_stub_runner_with_no_predicates_does_not_satisfy_the_exit_gate(self):
        """F-M7-6's second red arm, extended to M8: a runner that declares
        no PREDICATES cannot carry M8's exit, however green its register
        looks."""
        register = (
            "id\tred\tgreen\tdischarges\ttest\tartifact\tstate\tnote\n"
            "MG-001\tgoal-red:MG-001\tgoal-green:MG-001\tOBS-015\ttests/x.py::A::b\tloomcore/Gates.lean\tgreen\tn\n"
            "MG-002\tgoal-red:MG-002\tgoal-green:MG-002\tOBS-040\ttests/x.py::A::b\tloomcore/Init.lean\tgreen\tn\n"
        )
        with tempfile.TemporaryDirectory() as td:
            _root, mod = self._root_with_stub(td, self.STUB_PLAIN, register=register)
            ok, detail = mod._m8_register_all_green(_root)
            self.assertFalse(ok)
            self.assertIn("no PREDICATES", detail)

    def test_a_register_disagreeing_with_the_runners_predicates_does_not_satisfy_the_exit_gate(self):
        """F-M7-6's third red arm, extended to M8: the register's ids must
        be exactly the ids M8's own runner declares."""
        register = (
            "id\tred\tgreen\tdischarges\ttest\tartifact\tstate\tnote\n"
            "MG-001\tgoal-red:MG-001\tgoal-green:MG-001\tOBS-015\ttests/x.py::A::b\tloomcore/Gates.lean\tgreen\tn\n"
            "MG-002\tgoal-red:MG-002\tgoal-green:MG-002\tOBS-040\ttests/x.py::A::b\tloomcore/Init.lean\tgreen\tn\n"
        )
        with tempfile.TemporaryDirectory() as td:
            _root, mod = self._root_with_stub(td, self.STUB_WITH_PREDICATES_THREE, register=register)
            ok, detail = mod._m8_register_all_green(_root)
            self.assertFalse(ok)
            self.assertIn("predicate-set", detail)

    def test_a_well_formed_stub_satisfies_the_exit_gate(self):
        """The positive control: a runner whose PREDICATES match a
        well-formed all-green register passes the gate, so the refusals
        above are not vacuous."""
        register = (
            "id\tred\tgreen\tdischarges\ttest\tartifact\tstate\tnote\n"
            "MG-001\tgoal-red:MG-001\tgoal-green:MG-001\tOBS-015\ttests/x.py::A::b\tloomcore/Gates.lean\tgreen\tn\n"
            "MG-002\tgoal-red:MG-002\tgoal-green:MG-002\tOBS-040\ttests/x.py::A::b\tloomcore/Init.lean\tgreen\tn\n"
        )
        with tempfile.TemporaryDirectory() as td:
            _root, mod = self._root_with_stub(td, self.STUB_WITH_PREDICATES, register=register, tag="h2")
            ok, _detail = mod._m8_register_all_green(_root)
            self.assertTrue(ok)

    def test_a_tampered_m8_manifest_fails_the_entry_check(self):
        """F-M6-6's red arm, inherited: a delivered M8's manifest is
        verified entry-by-entry — a tampered entry refuses the check."""
        import hashlib

        register = (
            "id\tred\tgreen\tdischarges\ttest\tartifact\tstate\tnote\n"
            "MG-001\tgoal-red:MG-001\tgoal-green:MG-001\tOBS-015\ttests/x.py::A::b\tloomcore/Gates.lean\tgreen\tn\n"
        )
        tampered = "%s  loomcore/Gates.lean\n" % ("0" * 64)
        with tempfile.TemporaryDirectory() as td:
            _root, mod = self._root_with_stub(td, self.STUB_WITH_PREDICATES, register=register, m8_manifest=tampered)
            self.assertFalse(mod._manifest_entries_verify(_root, "evidence/plan/m8-manifest.txt"))
            _root2, mod2 = self._root_with_stub(td, self.STUB_WITH_PREDICATES, register=register, tag="h3")
            (_root2 / "loomcore").mkdir(parents=True, exist_ok=True)
            artifact = _root2 / "loomcore/Gates.lean"
            artifact.write_bytes(b"def loomGates : Nat := 0\n")
            valid = "%s  loomcore/Gates.lean\n" % hashlib.sha256(artifact.read_bytes()).hexdigest()
            (_root2 / "evidence/plan/m8-manifest.txt").write_text(valid, encoding="utf-8")
            self.assertTrue(mod2._manifest_entries_verify(_root2, "evidence/plan/m8-manifest.txt"))

    def test_a_stub_harness_that_refuses_everything_does_not_satisfy_a_harness_goal(self):
        """F-M9-4's red arm: a stub harness whose --red arm prints the
        pinned law's words and refuses everything — including the benign
        control — cannot turn MG-006 green."""
        import importlib.util

        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            harness = (
                "import sys\n"
                "LAW = 'injected-values-are-stage-distinctions'\n"
                "print('corpus=evidence/plan/m9-corpus/obs-020-trust-gate-g8.tsv "
                "REFUSED verdict=FAIL law=%s' % LAW)\n"
                "sys.exit(1)\n"
            )
            (root / "tests").mkdir(exist_ok=True)
            (root / "tests/image_atomicity.py").write_text(harness, encoding="utf-8")
            spec = importlib.util.spec_from_file_location("m9goals_stub", root / "tools/m9goals.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            ok, detail = mod.PREDICATES["MG-006"](root)
            self.assertFalse(ok)
            self.assertIn("benign control", detail)

    def test_a_stub_harness_that_echoes_the_law_without_reading_the_input_stays_red(self):
        """F-M9-4's second red arm: a stub that accepts the benign control
        but never reads the corpus input cannot fake the structured
        refusal line, because the refusal must name the input it was
        given — the two-run discipline pins both directions."""
        import importlib.util

        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            harness = (
                "import sys\n"
                "print('ACCEPTED')\n"
                "sys.exit(0)\n"
            )
            (root / "tests").mkdir(exist_ok=True)
            (root / "tests/image_atomicity.py").write_text(harness, encoding="utf-8")
            spec = importlib.util.spec_from_file_location("m9goals_stub2", root / "tools/m9goals.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            ok, detail = mod.PREDICATES["MG-006"](root)
            self.assertFalse(ok)


class M9ExtensionAudit(unittest.TestCase):
    """The inherited hardening arms (F-M7-5, F-M7-7, F-M7-8), re-derived
    here: each repair is observed red on the corruption that exposed it,
    so the checks cannot rot into refusals that prove nothing."""

    def test_a_drifted_plan_table_discharge_reddens_exactly_the_scope(self):
        """F-M7-5's red arm: a discharge edited in the plan's own micro-goal
        table while the register keeps the truth reddens m9_scope
        surgically (the manifest is regenerated, so no hash-check spread
        can mask the locality)."""
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(
                Path(td) / "m",
                "m9plan",
                lambda t: t.replace("| `OBS-020`, `exit:atomicity` |", "| `OBS-020` |", 1),
            )
            failed = _foreign_lint_verdicts(root, None)
            reds = sorted(r["rule"] for r in failed if r["verdict"] == "fail")
            self.assertEqual(reds, ["m9_scope"], "the drifted table reddened %s, not exactly m9_scope" % reds)

    def test_a_drifted_register_discharge_reddens_exactly_the_scope(self):
        """F-M7-5's red arm, the other side: a discharge edited in the
        register while the plan table keeps the truth reddens m9_scope
        surgically."""
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(
                Path(td) / "m",
                "goals",
                lambda t: t.replace("OBS-020 exit:atomicity\ttests", "OBS-020\ttests", 1),
            )
            failed = _foreign_lint_verdicts(root, None)
            reds = sorted(r["rule"] for r in failed if r["verdict"] == "fail")
            reds = [r for r in reds if r != "m9_witness"]
            self.assertEqual(reds, ["m9_scope"], "the drifted register reddened %s, not exactly m9_scope" % reds)

    def test_an_extra_model_row_is_refused_by_the_mirror(self):
        """F-M7-7's red arm: a model with an extra, unpinned row reddens
        the mirror's gate."""
        import importlib.util

        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "model", lambda t: t + "evil\tlaw\tnone\n")
            spec = importlib.util.spec_from_file_location("m9model_extra", root / "tools/m9model.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            findings = mod.run_gate(root)
            self.assertTrue(
                any("F-M7-7" in x for x in findings),
                "the extra model row did not redden the mirror's closure",
            )

    def test_a_duplicate_model_row_is_refused_by_the_mirror(self):
        """F-M7-7's second red arm: a duplicated committed cell is refused,
        so the model is closed at exactly one row per cell."""
        import importlib.util

        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(
                Path(td) / "m", "model", lambda t: t + "injection\tgate\tg8-added\n"
            )
            spec = importlib.util.spec_from_file_location("m9model_dup", root / "tools/m9model.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            findings = mod.run_gate(root)
            self.assertTrue(
                any("duplicate cell" in x for x in findings),
                "the duplicated model row did not redden the mirror's closure",
            )

    def test_the_lint_output_is_identical_under_pinned_hash_seeds(self):
        """F-M7-8's green arm, re-derived here: the gate output is
        byte-identical under two distinct pinned PYTHONHASHSEED values, so
        hash-order independence is a property of the tools, not of the
        machine that happened to run them."""
        import os

        envs = []
        for seed in ("0", "1"):
            env = dict(os.environ)
            env["PYTHONHASHSEED"] = seed
            envs.append(env)
        outs = [
            subprocess.run(
                [sys.executable, str(ROOT / "tools/m9planlint.py")],
                capture_output=True, text=True, env=env,
            ).stdout
            for env in envs
        ]
        self.assertEqual(outs[0], outs[1])
        self.assertIn("summary: rules=6 pass=6 fail=0", outs[0])


class M9Pipeline(unittest.TestCase):
    def test_falsifier_suite_exits_0_with_the_derived_count_all_red_and_surgical(self):
        """The expected count is derived (6 rule mutations plus the
        register's green rows), never hardcoded, so a legitimate
        M9-in-progress tree is not refused."""
        green = [g for g, s in register_states().items() if s == "green"]
        expected = "mutations=%d red_observed=%d not_observed=0 locality_exact=%d locality_violations=0" % (
            6 + len(green), 6 + len(green), 6 + len(green))
        out = subprocess.run(
            [sys.executable, str(ROOT / "tools/m9plan_falsify.py")],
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
            [sys.executable, str(ROOT / "tools/m9plan_determinism.py")],
            capture_output=True,
            text=True,
        )
        self.assertEqual(out.returncode, 0)
        self.assertIn(" fail=0", out.stdout)

    def test_independent_check_exits_0(self):
        out = subprocess.run(
            [sys.executable, str(ROOT / "validation/m9_independent_check.py")],
            capture_output=True,
            text=True,
        )
        self.assertEqual(out.returncode, 0)
        self.assertIn("m9 independent check: PASS", out.stdout)

    def test_the_protocol_drill_is_green_and_reproduced(self):
        out = subprocess.run(
            [sys.executable, str(ROOT / "tools/m9drill.py")],
            capture_output=True,
            text=True,
        )
        self.assertEqual(out.returncode, 0)
        self.assertIn("drill=d01-correct-flip result=PASS red_rules=0", out.stdout)
        self.assertIn("summary: drills=10 pass=10 fail=0", out.stdout)
        committed = (ROOT / "evidence/plan/m9-drill.txt").read_text(encoding="utf-8")
        self.assertEqual(committed, out.stdout)

    def test_goal_evidence_is_reproduced_by_a_fresh_run(self):
        out = subprocess.run(
            [sys.executable, str(ROOT / "tools/m9goals.py"), str(ROOT)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(out.returncode, 0)
        committed = (ROOT / "evidence/plan/m9-goals.txt").read_text(encoding="utf-8")
        self.assertEqual(committed, out.stdout)


if __name__ == "__main__":
    unittest.main()
