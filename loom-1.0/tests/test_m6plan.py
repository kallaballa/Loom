"""Tests for the Loom 1.1 M6 plan gate set: green arms, red arms, locality,
exit codes, the micro-goal live-state invariant, the corpus refusal arms,
determinism, manifest and the independent re-check."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import m6planlint as ML  # noqa: E402
import m6goals  # noqa: E402
from m6plan_mutations import MUTATIONS, build_mutated_root  # noqa: E402
from m6goal_mutations import GOAL_MUTATIONS  # noqa: E402
from m6plan_falsify import run_suite  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SIX = [
    "m6_anchors",
    "m6_goals",
    "m6_mutations",
    "m6_ordering",
    "m6_scope",
    "m6_witness",
]
CORPUS_TSV = [
    "obs-037-overflow-panic.tsv",
    "obs-038-wrapping-operator.tsv",
    "obs-039-gate-crossing.tsv",
]
PINNED_LAWS = {
    "obs-037-overflow-panic.tsv": "int-overflow-checked",
    "obs-038-wrapping-operator.tsv": "no-operator-wraps",
    "obs-039-gate-crossing.tsv": "sendsync-class-not-gate",
}


def _foreign_lint_verdicts(root, rules):
    """Run the lint of a copied root without importing it into this process."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("m6planlint_foreign", root / "tools/m6planlint.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.run_rules(root, rules)


def register_states():
    states = {}
    text = (ROOT / "evidence/plan/m6-microgoals.tsv").read_text(encoding="utf-8")
    for i, line in enumerate(text.splitlines()):
        if i == 0 or not line.strip():
            continue
        cols = line.split("\t")
        states[cols[0]] = cols[6]
    return states


def live_verdicts():
    return {r["id"]: r["verdict"] for r in m6goals.observe(ROOT)}


class M6PlanGreen(unittest.TestCase):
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


class M6PlanRed(unittest.TestCase):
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
                failed = [r for r in failed if r != "m6_witness" or rule == "m6_witness"]
                self.assertEqual(
                    failed,
                    [rule],
                    "mutation %r reddened %s, not only %s" % (_desc, failed, rule),
                )


class M6PlanCli(unittest.TestCase):
    def test_exit_0_on_the_gated_set(self):
        rc = subprocess.call([sys.executable, str(ROOT / "tools/m6planlint.py")])
        self.assertEqual(rc, 0)

    def test_exit_1_on_a_mutated_root(self):
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", *MUTATIONS[0][2:4])
            rc = subprocess.call(
                [sys.executable, str(ROOT / "tools/m6planlint.py"), "--root", str(root)]
            )
            self.assertEqual(rc, 1)

    def test_exit_2_on_an_unknown_rule(self):
        rc = subprocess.call(
            [sys.executable, str(ROOT / "tools/m6planlint.py"), "--rule", "nope"],
            stdout=subprocess.DEVNULL,
        )
        self.assertEqual(rc, 2)

    def test_json_mode_reports_all_six_rules(self):
        out = subprocess.run(
            [sys.executable, str(ROOT / "tools/m6planlint.py"), "--json"],
            capture_output=True,
            text=True,
        )
        data = json.loads(out.stdout)
        self.assertEqual([r["rule"] for r in data["rules"]], SIX)
        self.assertTrue(all(r["verdict"] == "pass" for r in data["rules"]))


class M6RegisterState(unittest.TestCase):
    """The live-state invariant: every register row's state matches what
    tools/m6goals.py observes now, in both directions. These arms stay
    green across the whole red-to-green transition of M6."""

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


class M6RedArms(unittest.TestCase):
    """The committed red arms: corpus refusals, the goal falsifier, the
    mirror's pins, all observed now."""

    def _refused(self, name):
        out = (ROOT / "evidence/plan/m6-corpus.txt").read_text(encoding="utf-8")
        return any(
            l.startswith("corpus=%s " % name) and "REFUSED" in l for l in out.splitlines()
        )

    def test_every_model_mutant_is_refused_by_the_mirror(self):
        for name in CORPUS_TSV:
            self.assertTrue(self._refused(name), "corpus input %s was not refused" % name)

    def test_every_refusal_names_its_pinned_law(self):
        evidence = (ROOT / "evidence/plan/m6-corpus.txt").read_text(encoding="utf-8")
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
            path = root / "evidence/plan/m6-goals.txt"
            path.write_text(
                path.read_text(encoding="utf-8").replace(
                    "detail=loomcore/", "detail=loomcore_x/", 1
                ),
                encoding="utf-8",
            )
            spec = importlib.util.spec_from_file_location("m6planlint_mut", root / "tools/m6planlint.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            results = mod.run_rules(root, {"m6_witness"})
            self.assertEqual(results[0]["verdict"], "fail")
            self.assertTrue(
                any("not reproduced" in x["detail"] for x in results[0]["findings"]),
                "the tampered goal evidence did not redden the reproduction check",
            )

    def test_the_m6_artifact_pin_is_enforced_by_the_mirror(self):
        """A drifted ledger artifact reddens the mirror (the M6 pin)."""
        import importlib.util

        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "evidence/plan/obligations.tsv"
            path.write_text(
                path.read_text(encoding="utf-8").replace(
                    "V3\tM6\tloomcore/IntLaw.lean", "V3\tM6\tloomcore/Other.lean", 1
                ),
                encoding="utf-8",
            )
            spec = importlib.util.spec_from_file_location("m6model_mut", root / "tools/m6model.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            findings = mod.run_gate(root)
            self.assertTrue(
                any("M6 artifact pin" in x for x in findings),
                "the drifted ledger artifact did not redden the mirror",
            )

    def test_the_f_m6_1_initializer_split_pin_is_enforced_by_the_mirror(self):
        """F-M6-1's evergreen pin: a silent reassignment of OBS-040 (the
        initializer law) to M6 reddens the mirror."""
        import importlib.util

        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "evidence/plan/obligations.tsv"
            text = path.read_text(encoding="utf-8")
            self.assertIn("V2\tM8\tloomcore/Init.lean", text)
            path.write_text(
                text.replace("V2\tM8\tloomcore/Init.lean", "V2\tM6\tloomcore/Init.lean", 1),
                encoding="utf-8",
            )
            spec = importlib.util.spec_from_file_location("m6model_mut2", root / "tools/m6model.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            findings = mod.run_gate(root)
            self.assertTrue(
                any("F-M6-1" in x for x in findings),
                "the silently reassigned initializer row did not redden the mirror",
            )

    def test_the_f_m6_2_exit_cell_pin_is_enforced_by_the_mirror(self):
        """F-M6-2's evergreen pin: a silent edit of the M6 exit cell's
        mutation-corpus verdict reddens the mirror."""
        import importlib.util

        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "loom-1.1-plan.md"
            text = path.read_text(encoding="utf-8")
            self.assertIn("the mutation corpus red", text)
            path.write_text(
                text.replace("the mutation corpus red", "the mutation corpus green", 1),
                encoding="utf-8",
            )
            spec = importlib.util.spec_from_file_location("m6model_mut3", root / "tools/m6model.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            findings = mod.run_gate(root)
            self.assertTrue(
                any("F-M6-2" in x for x in findings),
                "the silently edited exit cell did not redden the mirror",
            )

    def test_a_noop_goal_falsifier_refuses_the_suite(self):
        out, rc = run_suite(
            MUTATIONS,
            [
                (
                    "m6-mg-011-noop",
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
            path = root / "evidence/plan/m6-corpus.txt"
            path.write_text(
                path.read_text(encoding="utf-8").replace("law=", "lex=", 1),
                encoding="utf-8",
            )
            verdicts = _foreign_lint_verdicts(root, {"m6_witness"})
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
            path = root / "evidence/plan/m6-corpus.txt"
            path.write_text(
                path.read_text(encoding="utf-8").replace("law=", "lex=", 1),
                encoding="utf-8",
            )
            from m6plan_determinism import MANIFEST_FILES

            manifest = "".join(
                "%s  %s\n" % (hashlib.sha256((root / rel).read_bytes()).hexdigest(), rel)
                for rel in MANIFEST_FILES
                if (root / rel).exists()
            )
            (root / "evidence/plan/m6-manifest.txt").write_text(manifest, encoding="utf-8")
            verdicts = _foreign_lint_verdicts(root, {"m6_witness"})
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
            path = root / "evidence/plan/m6-corpus/obs-037-overflow-panic.tsv"
            text = path.read_text(encoding="utf-8")
            text = text.replace(
                "int\toverflow\tpanic-abort",
                "int\toverflow\tfail-Overflow",
            )
            text = text.replace("sendsync\tgate\tnone", "sendsync\tgate\tg8")
            path.write_text(text, encoding="utf-8")
            out = subprocess.run(
                [sys.executable, str(ROOT / "tools/m6model.py"), "--corpus", "--root", str(root)],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(out.returncode, 0)
            self.assertIn("UNPINNED", out.stdout)
            verdicts = _foreign_lint_verdicts(root, {"m6_witness"})
            self.assertEqual(verdicts[0]["verdict"], "fail")

    def test_a_tampered_falsifier_evidence_file_reddens_the_witness(self):
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "evidence/plan/m6-falsifiers.txt"
            text = path.read_text(encoding="utf-8").replace("locality=EXACT", "locality=SPREAD(also=m6_goals)", 1)
            path.write_text(text, encoding="utf-8")
            verdicts = _foreign_lint_verdicts(root, {"m6_witness"})
            self.assertEqual(verdicts[0]["verdict"], "fail")

    def test_a_tampered_drill_record_reddens_the_witness(self):
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "evidence/plan/m6-drill.txt"
            path.write_text(
                path.read_text(encoding="utf-8").replace(
                    "drill=d01-correct-flip result=PASS red_rules=0",
                    "drill=d01-correct-flip result=PASS red_rules=m6_goals", 1),
                encoding="utf-8",
            )
            verdicts = _foreign_lint_verdicts(root, {"m6_witness"})
            self.assertEqual(verdicts[0]["verdict"], "fail")

    def test_a_tampered_pinned_file_reddens_the_witness(self):
        """The live hash check: the lint verifies every pinned hash."""
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "tools/m6drill.py"
            path.write_text(path.read_text(encoding="utf-8") + "\n# tampered\n", encoding="utf-8")
            verdicts = _foreign_lint_verdicts(root, {"m6_witness"})
            self.assertEqual(verdicts[0]["verdict"], "fail")
            self.assertTrue(
                any("does not verify" in x["detail"] for x in verdicts[0]["findings"]),
                "the tampered pinned file did not redden the manifest check",
            )

    def test_a_tampered_dump_rendering_reddens_the_witness(self):
        """The round-trip target is committed evidence."""
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "evidence/plan/m6-dump.txt"
            path.write_text(path.read_text(encoding="utf-8").replace("operators none", "operators some", 1), encoding="utf-8")
            verdicts = _foreign_lint_verdicts(root, {"m6_witness"})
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

            spec = importlib.util.spec_from_file_location("m6goals_mut", root / "tools/m6goals.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            results = {g["id"]: g["verdict"] for g in mod.observe(root)}
            self.assertEqual(results[gid], "red", "the falsifier did not redden its goal")
            others = {g: v for g, v in results.items() if g != gid}
            self.assertTrue(
                all(v == "red" for g, v in others.items()),
                "at delivery every other goal is red; the falsifier must not turn one green",
            )


class M6HardeningArms(unittest.TestCase):
    """The extension audit's committed red arms: every hardening repair
    (F-M6-3, F-M6-4, F-M6-5, F-M6-6) is observed red on a corruption and
    green on a positive control, so the checks cannot rot into refusals
    that prove nothing."""

    STUB_M5 = (
        "def observe(root=None, upto=12):\n"
        "    return [{\"id\": \"MG5-%03d\" % n, \"verdict\": \"green\", \"detail\": \"stub\"}\n"
        "            for n in range(1, 13)]\n"
    )

    def _root_with_stub(self, td, register=None, m5_manifest=None):
        root = build_mutated_root(Path(td) / "h", "goals", lambda t: t)
        (root / "tools/m5goals.py").write_text(self.STUB_M5, encoding="utf-8")
        if register is not None:
            (root / "evidence/plan/m5-microgoals.tsv").write_text(register, encoding="utf-8")
        if m5_manifest is not None:
            (root / "evidence/plan/m5-manifest.txt").write_text(m5_manifest, encoding="utf-8")
        import importlib.util

        spec = importlib.util.spec_from_file_location("m6goals_hard", root / "tools/m6goals.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return root, mod

    def test_a_stub_m5_runner_without_a_register_does_not_satisfy_the_exit_gate(self):
        """F-M6-3's red arm: the exit audit's M5 gate demands the committed
        register, not merely a runner that observes green."""
        with tempfile.TemporaryDirectory() as td:
            _root, mod = self._root_with_stub(td)
            ok, detail = mod._m5_register_all_green(_root)
            self.assertFalse(ok)
            self.assertIn("register", detail)

    def test_a_stub_m5_runner_with_a_red_register_row_does_not_satisfy_the_exit_gate(self):
        with tempfile.TemporaryDirectory() as td:
            register = (
                "id\tred\tgreen\tdischarges\ttest\tartifact\tstate\tnote\n"
                "MG-001\tgoal-red:MG-001\tgoal-green:MG-001\tOBS-025\ttests/x.py::A::b\tloomcore/Elaborate.lean\tred\tn\n"
                "MG-002\tgoal-red:MG-002\tgoal-green:MG-002\tOBS-028\ttests/x.py::A::b\tloomcore/Elaborate.lean\tgreen\tn\n"
            )
            _root, mod = self._root_with_stub(td, register=register)
            ok, detail = mod._m5_register_all_green(_root)
            self.assertFalse(ok)
            self.assertIn("non-green", detail)

    def test_a_stub_m5_runner_with_an_all_green_register_passes_the_exit_gate(self):
        """F-M6-3's positive control: a well-formed all-green register
        passes the gate, so the refusal above is not vacuous."""
        with tempfile.TemporaryDirectory() as td:
            register = (
                "id\tred\tgreen\tdischarges\ttest\tartifact\tstate\tnote\n"
                "MG-001\tgoal-red:MG-001\tgoal-green:MG-001\tOBS-025\ttests/x.py::A::b\tloomcore/Elaborate.lean\tgreen\tn\n"
                "MG-002\tgoal-red:MG-002\tgoal-green:MG-002\tOBS-028\ttests/x.py::A::b\tloomcore/Elaborate.lean\tgreen\tn\n"
            )
            _root, mod = self._root_with_stub(td, register=register)
            ok, _detail = mod._m5_register_all_green(_root)
            self.assertTrue(ok)

    def test_a_tampered_m5_manifest_fails_the_entry_check(self):
        """F-M6-6's red arm: a delivered M5's manifest is verified
        entry-by-entry — a tampered entry refuses the exit audit."""
        import hashlib

        with tempfile.TemporaryDirectory() as td:
            register = (
                "id\tred\tgreen\tdischarges\ttest\tartifact\tstate\tnote\n"
                "MG-001\tgoal-red:MG-001\tgoal-green:MG-001\tOBS-025\ttests/x.py::A::b\tloomcore/Elaborate.lean\tgreen\tn\n"
            )
            tampered = "%s  loomcore/Elaborate.lean\n" % ("0" * 64)
            _root, mod = self._root_with_stub(td, register=register, m5_manifest=tampered)
            self.assertFalse(mod._manifest_entries_verify(_root, "evidence/plan/m5-manifest.txt"))
            _root2, mod2 = self._root_with_stub(Path(td) / "h2", register=register)
            (_root2 / "loomcore").mkdir(parents=True, exist_ok=True)
            artifact = _root2 / "loomcore/Elaborate.lean"
            artifact.write_bytes(b"def loomElaborate : Nat := 0\n")
            valid = "%s  loomcore/Elaborate.lean\n" % hashlib.sha256(artifact.read_bytes()).hexdigest()
            (_root2 / "evidence/plan/m5-manifest.txt").write_text(valid, encoding="utf-8")
            self.assertTrue(mod2._manifest_entries_verify(_root2, "evidence/plan/m5-manifest.txt"))

    def test_a_ninth_gate_row_reddens_the_mirror(self):
        """F-M6-4's red arm: a ninth gate under any name reddens the
        mirror, even when the row is not the Send/Sync crossing."""
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            spec_path = root / "loom-1.0-spec.md"
            text = spec_path.read_text(encoding="utf-8")
            ninth = ("| `g8` | verifies the spawn crossing `[D-50]` | level `B` | "
                     "refuses a crossing with no dictionary `[D-50]` | the refusal message names the class `[D-50]` |\n")
            i = text.index("| `g7` |")
            j = text.index("\n", i) + 1
            spec_path.write_text(text[:j] + ninth + text[j:], encoding="utf-8")
            import importlib.util

            spec = importlib.util.spec_from_file_location("m6model_g8", root / "tools/m6model.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            findings = mod.run_gate(root)
            self.assertTrue(
                any("g0..g7" in x for x in findings),
                "the ninth gate row did not redden the mirror's closed-set pin",
            )

    def test_a_deleted_gate_row_reddens_the_mirror(self):
        """F-M6-4's second red arm: a silently deleted gate reddens the
        mirror's closed-set pin."""
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            spec_path = root / "loom-1.0-spec.md"
            text = spec_path.read_text(encoding="utf-8")
            i = text.index("| `g7` |")
            j = text.index("\n", i) + 1
            spec_path.write_text(text[:i] + text[j:], encoding="utf-8")
            import importlib.util

            spec = importlib.util.spec_from_file_location("m6model_g7", root / "tools/m6model.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            findings = mod.run_gate(root)
            self.assertTrue(
                any("g0..g7" in x for x in findings),
                "the deleted gate row did not redden the mirror's closed-set pin",
            )

    def test_a_renamed_corpus_law_in_the_plan_reddens_exactly_the_anchors(self):
        """F-M6-5's red arm: a silently renamed law label in the plan
        reddens m6_anchors surgically (the manifest is regenerated, so no
        hash-check spread can mask the locality)."""
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(
                Path(td) / "m",
                "m6plan",
                lambda t: t.replace("int-overflow-checked", "int-overflow-unchecked", 1),
            )
            failed = _foreign_lint_verdicts(root, None)
            reds = sorted(r["rule"] for r in failed if r["verdict"] == "fail")
            self.assertEqual(reds, ["m6_anchors"], "the renamed law reddened %s, not exactly m6_anchors" % reds)


class M6HardeningArms2(unittest.TestCase):
    """The second extension audit's committed red arms: the corpus closed
    set (F-M6-7), the manifest membership pin (F-M6-8) and the locator
    pin (F-M6-9) are each observed red on a corruption and green on a
    positive control."""

    def _regen_manifest(self, root):
        """Regenerate the m6 manifest from the root's own harness module —
        the discipline's regeneration, so no stale-hash spread can mask a
        pin's locality."""
        import hashlib
        import importlib.util

        spec = importlib.util.spec_from_file_location(
            "m6det_%s" % abs(id(root)), root / "tools/m6plan_determinism.py"
        )
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        manifest = "".join(
            "%s  %s\n" % (hashlib.sha256((root / rel).read_bytes()).hexdigest(), rel)
            for rel in mod.MANIFEST_FILES
            if (root / rel).exists()
        )
        (root / "evidence/plan/m6-manifest.txt").write_text(manifest, encoding="utf-8")
        return root

    def _corpus_run(self, root):
        return subprocess.run(
            [sys.executable, str(root / "tools/m6model.py"), "--corpus", "--root", str(root)],
            capture_output=True,
            text=True,
        )

    def test_the_committed_corpus_set_passes_the_closed_corpus_run(self):
        """F-M6-7's positive control: the closed-set run is green on the
        corpus it was committed."""
        p = self._corpus_run(ROOT)
        self.assertEqual(p.returncode, 0)
        self.assertIn("summary: inputs=3 refused=3 accepted=0", p.stdout)

    def test_a_deleted_corpus_input_refuses_the_corpus_run(self):
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "d", "goals", lambda t: t)
            (root / "evidence/plan/m6-corpus/obs-039-gate-crossing.tsv").unlink()
            p = self._corpus_run(root)
            self.assertNotEqual(p.returncode, 0)
            self.assertIn("corpus-set REFUSED", p.stdout)

    def test_a_smuggled_fourth_corpus_input_refuses_the_corpus_run(self):
        """The smuggled file is a correctly-refused single-cell mutant:
        the refusal is not the point — membership is."""
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "s", "goals", lambda t: t)
            model = (root / "evidence/plan/m6-model.tsv").read_text(encoding="utf-8")
            (root / "evidence/plan/m6-corpus/obs-999-smuggled.tsv").write_text(
                model.replace("int\twidth\ttarget-fact", "int\twidth\tlanguage-fact", 1),
                encoding="utf-8",
            )
            p = self._corpus_run(root)
            self.assertNotEqual(p.returncode, 0)
            self.assertIn("corpus-set REFUSED", p.stdout)

    def test_a_multi_cell_corpus_mutant_refuses_the_corpus_run(self):
        """The set stays the committed three; the family drifts — a
        two-cell deviation under a committed name is a refused run."""
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "evidence/plan/m6-corpus/obs-037-overflow-panic.tsv"
            text = path.read_text(encoding="utf-8")
            text = text.replace("wrapping\toperators\tnone", "wrapping\toperators\tadd-sub-mul", 1)
            path.write_text(text, encoding="utf-8")
            p = self._corpus_run(root)
            self.assertNotEqual(p.returncode, 0)
            self.assertIn("MALFORMED", p.stdout)
            self.assertIn("2 cells differ", p.stdout)

    def test_a_shrunken_manifest_reddens_exactly_the_witness(self):
        """F-M6-8's red arm: drop one file from the harness's manifest list,
        regenerate the manifest, and exactly the witness reddens."""
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "w", "goals", lambda t: t)
            det = root / "tools/m6plan_determinism.py"
            text = det.read_text(encoding="utf-8")
            self.assertIn('    "tests/test_m6plan.py",\n', text)
            det.write_text(text.replace('    "tests/test_m6plan.py",\n', "", 1), encoding="utf-8")
            self._regen_manifest(root)
            verdicts = _foreign_lint_verdicts(root, None)
            failed = sorted(r["rule"] for r in verdicts if r["verdict"] == "fail")
            self.assertEqual(failed, ["m6_witness"])
            self.assertTrue(
                any("membership pin" in x["detail"] for r in verdicts for x in r["findings"]),
                "the shrunken manifest did not redden the membership pin",
            )

    def test_an_unpinned_green_locator_reddens_exactly_the_ordering(self):
        """F-M6-9's red arm: a green cell citing an m6 file the manifest does
        not pin reddens exactly the ordering (the manifest is regenerated,
        so no hash-check spread can mask the locality)."""
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "o", "goals", lambda t: t)
            (root / "evidence/plan/m6-notes.md").write_text("scratch notes\n", encoding="utf-8")
            reg = root / "evidence/plan/m6-microgoals.tsv"
            text = reg.read_text(encoding="utf-8")
            old = "goal-green:MG-011 tool:tools/m6model.py"
            self.assertIn(old, text)
            reg.write_text(
                text.replace(old, old + " evidence:evidence/plan/m6-notes.md", 1),
                encoding="utf-8",
            )
            self._regen_manifest(root)
            verdicts = _foreign_lint_verdicts(root, None)
            failed = sorted(r["rule"] for r in verdicts if r["verdict"] == "fail")
            # the ordering's locator pin is the surgical catch; the witness's
            # membership pin co-reddens the same smuggled file by design
            # (F-M6-8's filesystem derivation), and no other rule may fire
            self.assertEqual(failed, ["m6_ordering", "m6_witness"])
            self.assertTrue(
                any(
                    "locator pin" in x["detail"]
                    for r in verdicts
                    if r["rule"] == "m6_ordering"
                    for x in r["findings"]
                ),
                "the unpinned locator did not redden the locator pin",
            )
            self.assertTrue(
                any(
                    "membership pin" in x["detail"]
                    for r in verdicts
                    if r["rule"] == "m6_witness"
                    for x in r["findings"]
                ),
                "the smuggled file did not redden the witness's membership pin",
            )


class M6Pipeline(unittest.TestCase):
    def test_falsifier_suite_exits_0_with_the_derived_count_all_red_and_surgical(self):
        """The expected count is derived (6 rule mutations plus the
        register's green rows), never hardcoded, so a legitimate
        M6-in-progress tree is not refused."""
        green = [g for g, s in register_states().items() if s == "green"]
        expected = "mutations=%d red_observed=%d not_observed=0 locality_exact=%d locality_violations=0" % (
            6 + len(green), 6 + len(green), 6 + len(green))
        out = subprocess.run(
            [sys.executable, str(ROOT / "tools/m6plan_falsify.py")],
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
            [sys.executable, str(ROOT / "tools/m6plan_determinism.py")],
            capture_output=True,
            text=True,
        )
        self.assertEqual(out.returncode, 0)
        self.assertIn(" fail=0", out.stdout)

    def test_independent_check_exits_0(self):
        out = subprocess.run(
            [sys.executable, str(ROOT / "validation/m6_independent_check.py")],
            capture_output=True,
            text=True,
        )
        self.assertEqual(out.returncode, 0)
        self.assertIn("m6 independent check: PASS", out.stdout)

    def test_the_protocol_drill_is_green_and_reproduced(self):
        out = subprocess.run(
            [sys.executable, str(ROOT / "tools/m6drill.py")],
            capture_output=True,
            text=True,
        )
        self.assertEqual(out.returncode, 0)
        self.assertIn("drill=d01-correct-flip result=PASS red_rules=0", out.stdout)
        self.assertIn("summary: drills=10 pass=10 fail=0", out.stdout)
        committed = (ROOT / "evidence/plan/m6-drill.txt").read_text(encoding="utf-8")
        self.assertEqual(committed, out.stdout)

    def test_goal_evidence_is_reproduced_by_a_fresh_run(self):
        out = subprocess.run(
            [sys.executable, str(ROOT / "tools/m6goals.py"), str(ROOT)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(out.returncode, 0)
        committed = (ROOT / "evidence/plan/m6-goals.txt").read_text(encoding="utf-8")
        self.assertEqual(committed, out.stdout)


if __name__ == "__main__":
    unittest.main()
