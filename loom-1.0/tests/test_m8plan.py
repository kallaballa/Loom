"""Tests for the Loom 1.1 M8 plan gate set: green arms, red arms, locality,
exit codes, the micro-goal live-state invariant, the corpus refusal arms,
determinism, manifest and the independent re-check."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import m8planlint as ML  # noqa: E402
import m8goals  # noqa: E402
from m8plan_mutations import MUTATIONS, build_mutated_root  # noqa: E402
from m8goal_mutations import GOAL_MUTATIONS  # noqa: E402
from m8plan_falsify import run_suite  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SIX = [
    "m8_anchors",
    "m8_goals",
    "m8_mutations",
    "m8_ordering",
    "m8_scope",
    "m8_witness",
]
CORPUS_TSV = [
    "obs-015-two-fills.tsv",
    "obs-040-emitting-initializer.tsv",
    "obs-042-ninth-gate.tsv",
]
PINNED_LAWS = {
    "obs-015-two-fills.tsv": "signature-is-key",
    "obs-040-emitting-initializer.tsv": "initializer-no-emit",
    "obs-042-ninth-gate.tsv": "gates-closed-at-eight",
}


def _foreign_lint_verdicts(root, rules):
    """Run the lint of a copied root without importing it into this process."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("m8planlint_foreign", root / "tools/m8planlint.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.run_rules(root, rules)


def register_states():
    states = {}
    text = (ROOT / "evidence/plan/m8-microgoals.tsv").read_text(encoding="utf-8")
    for i, line in enumerate(text.splitlines()):
        if i == 0 or not line.strip():
            continue
        cols = line.split("\t")
        states[cols[0]] = cols[6]
    return states


def live_verdicts():
    return {r["id"]: r["verdict"] for r in m8goals.observe(ROOT)}


class M8PlanGreen(unittest.TestCase):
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


class M8PlanRed(unittest.TestCase):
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
                failed = [r for r in failed if r != "m8_witness" or rule == "m8_witness"]
                self.assertEqual(
                    failed,
                    [rule],
                    "mutation %r reddened %s, not only %s" % (_desc, failed, rule),
                )


class M8PlanCli(unittest.TestCase):
    def test_exit_0_on_the_gated_set(self):
        rc = subprocess.call([sys.executable, str(ROOT / "tools/m8planlint.py")])
        self.assertEqual(rc, 0)

    def test_exit_1_on_a_mutated_root(self):
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", *MUTATIONS[0][2:4])
            rc = subprocess.call(
                [sys.executable, str(ROOT / "tools/m8planlint.py"), "--root", str(root)]
            )
            self.assertEqual(rc, 1)

    def test_exit_2_on_an_unknown_rule(self):
        rc = subprocess.call(
            [sys.executable, str(ROOT / "tools/m8planlint.py"), "--rule", "nope"],
            stdout=subprocess.DEVNULL,
        )
        self.assertEqual(rc, 2)

    def test_json_mode_reports_all_six_rules(self):
        out = subprocess.run(
            [sys.executable, str(ROOT / "tools/m8planlint.py"), "--json"],
            capture_output=True,
            text=True,
        )
        data = json.loads(out.stdout)
        self.assertEqual([r["rule"] for r in data["rules"]], SIX)
        self.assertTrue(all(r["verdict"] == "pass" for r in data["rules"]))


class M8RegisterState(unittest.TestCase):
    """The live-state invariant: every register row's state matches what
    tools/m8goals.py observes now, in both directions. These arms stay
    green across the whole red-to-green transition of M8."""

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


class M8RedArms(unittest.TestCase):
    """The committed red arms: corpus refusals, the goal falsifier, the
    mirror's pins, all observed now."""

    def _refused(self, name):
        out = (ROOT / "evidence/plan/m8-corpus.txt").read_text(encoding="utf-8")
        return any(
            l.startswith("corpus=%s " % name) and "REFUSED" in l for l in out.splitlines()
        )

    def test_every_model_mutant_is_refused_by_the_mirror(self):
        for name in CORPUS_TSV:
            self.assertTrue(self._refused(name), "corpus input %s was not refused" % name)

    def test_every_refusal_names_its_pinned_law(self):
        evidence = (ROOT / "evidence/plan/m8-corpus.txt").read_text(encoding="utf-8")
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
            path = root / "evidence/plan/m8-goals.txt"
            path.write_text(
                path.read_text(encoding="utf-8").replace(
                    "detail=loomcore/", "detail=loomcore_x/", 1
                ),
                encoding="utf-8",
            )
            spec = importlib.util.spec_from_file_location("m8planlint_mut", root / "tools/m8planlint.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            results = mod.run_rules(root, {"m8_witness"})
            self.assertEqual(results[0]["verdict"], "fail")
            self.assertTrue(
                any("not reproduced" in x["detail"] for x in results[0]["findings"]),
                "the tampered goal evidence did not redden the reproduction check",
            )

    def test_the_m8_artifact_pin_is_enforced_by_the_mirror(self):
        """A drifted ledger artifact reddens the mirror (the M8 pin)."""
        import importlib.util

        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "evidence/plan/obligations.tsv"
            path.write_text(
                path.read_text(encoding="utf-8").replace(
                    "V2\tM8\tloomcore/Gates.lean", "V2\tM8\tloomcore/Other.lean", 1
                ),
                encoding="utf-8",
            )
            spec = importlib.util.spec_from_file_location("m8model_mut", root / "tools/m8model.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            findings = mod.run_gate(root)
            self.assertTrue(
                any("M8 artifact pin" in x for x in findings),
                "the drifted ledger artifact did not redden the mirror",
            )

    def test_the_f_m8_1_init_office_pin_is_enforced_by_the_mirror(self):
        """F-M8-1's evergreen pin: a silent reassignment of OBS-040's
        artifact away from the ledger's Init.lean reddens the mirror."""
        import importlib.util

        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "evidence/plan/obligations.tsv"
            text = path.read_text(encoding="utf-8")
            self.assertIn("V2\tM8\tloomcore/Init.lean", text)
            path.write_text(
                text.replace("V2\tM8\tloomcore/Init.lean", "V2\tM8\tloomcore/Gates.lean", 1),
                encoding="utf-8",
            )
            spec = importlib.util.spec_from_file_location("m8model_mut1", root / "tools/m8model.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            findings = mod.run_gate(root)
            self.assertTrue(
                any("F-M8-1" in x for x in findings),
                "the silently reassigned OBS-040 artifact did not redden the mirror",
            )

    def test_the_f_m8_1_layer_list_side_pin_is_enforced_by_the_mirror(self):
        """F-M8-1's other side: a silent edit of the 1.1 plan's layer-8
        sentence (whose artifact list names no Init.lean) reddens the
        mirror, because the finding's record is pinned on both sides."""
        import importlib.util

        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "loom-1.1-plan.md"
            text = path.read_text(encoding="utf-8")
            self.assertIn("each with a proven-refusal red case", text)
            path.write_text(
                text.replace(
                    "each with a proven-refusal red case",
                    "each with a proven-refusal red theorem",
                    1,
                ),
                encoding="utf-8",
            )
            spec = importlib.util.spec_from_file_location("m8model_mut1b", root / "tools/m8model.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            findings = mod.run_gate(root)
            self.assertTrue(
                any("layer-8 sentence" in x for x in findings),
                "the silently edited layer-8 sentence did not redden the mirror",
            )

    def test_the_f_m8_2_crosstenancy_pin_is_enforced_by_the_mirror(self):
        """F-M8-2's evergreen pin: a silent reassignment of OBS-039 (6.15's
        first paragraph, M6's subject) reddens the mirror."""
        import importlib.util

        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "evidence/plan/obligations.tsv"
            text = path.read_text(encoding="utf-8")
            self.assertIn("V3\tM6\tloomcore/SendSync.lean", text)
            path.write_text(
                text.replace("V3\tM6\tloomcore/SendSync.lean", "V3\tM8\tloomcore/SendSync.lean", 1),
                encoding="utf-8",
            )
            spec = importlib.util.spec_from_file_location("m8model_mut2", root / "tools/m8model.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            findings = mod.run_gate(root)
            self.assertTrue(
                any("F-M8-2" in x for x in findings),
                "the silently reassigned OBS-039 row did not redden the mirror",
            )

    def test_the_f_m8_3_bijection_owner_pin_is_enforced_by_the_mirror(self):
        """F-M8-3's evergreen pin: a silent move of OBS-044 (the
        conversions row, M1's own) to M8 reddens the mirror — M8's exit
        clause re-derives the bijections and moves nothing."""
        import importlib.util

        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "evidence/plan/obligations.tsv"
            lines = path.read_text(encoding="utf-8").splitlines()
            out = []
            for line in lines:
                if line.startswith("OBS-044\t"):
                    self.assertIn("V1\tM1\ttools/loomlint.py rule conversions", line)
                    line = line.replace(
                        "V1\tM1\ttools/loomlint.py rule conversions",
                        "V2\tM8\tloomcore/Gates.lean",
                        1,
                    )
                out.append(line)
            path.write_text("\n".join(out) + "\n", encoding="utf-8")
            spec = importlib.util.spec_from_file_location("m8model_mut3", root / "tools/m8model.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            findings = mod.run_gate(root)
            self.assertTrue(
                any("F-M8-3" in x for x in findings),
                "the silently moved OBS-044 row did not redden the mirror",
            )

    def test_the_f_m8_4_slot_office_pin_is_enforced_by_the_mirror(self):
        """F-M8-4's evergreen pin: a silent reassignment of OBS-015's
        artifact away from the gates office reddens the mirror."""
        import importlib.util

        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "evidence/plan/obligations.tsv"
            text = path.read_text(encoding="utf-8")
            self.assertIn("V2\tM8\tloomcore/Gates.lean", text)
            path.write_text(
                text.replace("V2\tM8\tloomcore/Gates.lean", "V2\tM8\tloomcore/Slots.lean", 1),
                encoding="utf-8",
            )
            spec = importlib.util.spec_from_file_location("m8model_mut4", root / "tools/m8model.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            findings = mod.run_gate(root)
            self.assertTrue(
                any("F-M8-4" in x for x in findings),
                "the silently reassigned OBS-015 artifact did not redden the mirror",
            )

    def test_a_noop_goal_falsifier_refuses_the_suite(self):
        out, rc = run_suite(
            MUTATIONS,
            [
                (
                    "m8-mg-015-noop",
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
            path = root / "evidence/plan/m8-corpus.txt"
            path.write_text(
                path.read_text(encoding="utf-8").replace("law=", "lex=", 1),
                encoding="utf-8",
            )
            verdicts = _foreign_lint_verdicts(root, {"m8_witness"})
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
            path = root / "evidence/plan/m8-corpus.txt"
            path.write_text(
                path.read_text(encoding="utf-8").replace("law=", "lex=", 1),
                encoding="utf-8",
            )
            from m8plan_determinism import MANIFEST_FILES

            manifest = "".join(
                "%s  %s\n" % (hashlib.sha256((root / rel).read_bytes()).hexdigest(), rel)
                for rel in MANIFEST_FILES
                if (root / rel).exists()
            )
            (root / "evidence/plan/m8-manifest.txt").write_text(manifest, encoding="utf-8")
            verdicts = _foreign_lint_verdicts(root, {"m8_witness"})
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
            path = root / "evidence/plan/m8-corpus/obs-042-ninth-gate.tsv"
            text = path.read_text(encoding="utf-8")
            text = text.replace("gates\tninth\tg8-exists", "gates\tninth\tnone")
            text = text.replace("init\temit\trefused", "init\temit\tdeclared")
            path.write_text(text, encoding="utf-8")
            out = subprocess.run(
                [sys.executable, str(ROOT / "tools/m8model.py"), "--corpus", "--root", str(root)],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(out.returncode, 0)
            self.assertIn("UNPINNED", out.stdout)
            verdicts = _foreign_lint_verdicts(root, {"m8_witness"})
            self.assertEqual(verdicts[0]["verdict"], "fail")

    def test_a_tampered_falsifier_evidence_file_reddens_the_witness(self):
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "evidence/plan/m8-falsifiers.txt"
            text = path.read_text(encoding="utf-8").replace("locality=EXACT", "locality=SPREAD(also=m8_goals)", 1)
            path.write_text(text, encoding="utf-8")
            verdicts = _foreign_lint_verdicts(root, {"m8_witness"})
            self.assertEqual(verdicts[0]["verdict"], "fail")

    def test_a_tampered_drill_record_reddens_the_witness(self):
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "evidence/plan/m8-drill.txt"
            path.write_text(
                path.read_text(encoding="utf-8").replace(
                    "drill=d01-correct-flip result=PASS red_rules=0",
                    "drill=d01-correct-flip result=PASS red_rules=m8_goals", 1),
                encoding="utf-8",
            )
            verdicts = _foreign_lint_verdicts(root, {"m8_witness"})
            self.assertEqual(verdicts[0]["verdict"], "fail")

    def test_a_tampered_pinned_file_reddens_the_witness(self):
        """The live hash check: the lint verifies every pinned hash."""
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "tools/m8drill.py"
            path.write_text(path.read_text(encoding="utf-8") + "\n# tampered\n", encoding="utf-8")
            verdicts = _foreign_lint_verdicts(root, {"m8_witness"})
            self.assertEqual(verdicts[0]["verdict"], "fail")
            self.assertTrue(
                any("does not verify" in x["detail"] for x in verdicts[0]["findings"]),
                "the tampered pinned file did not redden the manifest check",
            )

    def test_a_tampered_dump_rendering_reddens_the_witness(self):
        """The round-trip target is committed evidence."""
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "evidence/plan/m8-dump.txt"
            path.write_text(path.read_text(encoding="utf-8").replace("count eight", "count nine", 1), encoding="utf-8")
            verdicts = _foreign_lint_verdicts(root, {"m8_witness"})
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

            spec = importlib.util.spec_from_file_location("m8goals_mut", root / "tools/m8goals.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            results = {g["id"]: g["verdict"] for g in mod.observe(root)}
            self.assertEqual(results[gid], "red", "the falsifier did not redden its goal")
            others = {g: v for g, v in results.items() if g != gid}
            self.assertTrue(
                all(v == "red" for g, v in others.items()),
                "at delivery every other goal is red; the falsifier must not turn one green",
            )


class M8HardeningArms(unittest.TestCase):
    """The hardening arms: the F-M8-5 exit gate is observed red on each
    corruption and green on a positive control, so the check cannot rot
    into a refusal that proves nothing; the F-M6-6 manifest repair
    carries its own arm."""

    STUB_PLAIN = (
        "def observe(root=None, upto=16):\n"
        "    return [{\"id\": \"MG-%03d\" % n, \"verdict\": \"green\", \"detail\": \"stub\"}\n"
        "            for n in range(1, 3)]\n"
    )
    STUB_WITH_PREDICATES = (
        "PREDICATES = {\n"
        "    \"MG-001\": lambda root: (True, \"stub\"),\n"
        "    \"MG-002\": lambda root: (True, \"stub\"),\n"
        "}\n"
        "\n"
        "def observe(root=None, upto=16):\n"
        "    return [{\"id\": gid, \"verdict\": \"green\", \"detail\": \"stub\"} for gid in PREDICATES]\n"
    )
    STUB_WITH_PREDICATES_THREE = (
        "PREDICATES = {\n"
        "    \"MG-001\": lambda root: (True, \"stub\"),\n"
        "    \"MG-002\": lambda root: (True, \"stub\"),\n"
        "    \"MG-003\": lambda root: (True, \"stub\"),\n"
        "}\n"
        "\n"
        "def observe(root=None, upto=16):\n"
        "    return [{\"id\": gid, \"verdict\": \"green\", \"detail\": \"stub\"} for gid in PREDICATES]\n"
    )

    def _root_with_stub(self, td, stub, register=None, m7_manifest=None, tag="h"):
        root = build_mutated_root(Path(td) / tag, "goals", lambda t: t)
        (root / "tools/m7goals.py").write_text(stub, encoding="utf-8")
        if register is not None:
            (root / "evidence/plan/m7-microgoals.tsv").write_text(register, encoding="utf-8")
        if m7_manifest is not None:
            (root / "evidence/plan/m7-manifest.txt").write_text(m7_manifest, encoding="utf-8")
        import importlib.util

        spec = importlib.util.spec_from_file_location("m8goals_hard", root / "tools/m8goals.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return root, mod

    def test_a_stub_m7_runner_without_a_register_does_not_satisfy_the_exit_gate(self):
        """F-M8-5's red arm: the exit audit's M7 gate demands the committed
        register, not merely a runner that observes green."""
        with tempfile.TemporaryDirectory() as td:
            _root, mod = self._root_with_stub(td, self.STUB_WITH_PREDICATES)
            ok, detail = mod._m7_register_all_green(_root)
            self.assertFalse(ok)
            self.assertIn("register", detail)

    def test_a_stub_m7_runner_with_a_red_register_row_does_not_satisfy_the_exit_gate(self):
        register = (
            "id\tred\tgreen\tdischarges\ttest\tartifact\tstate\tnote\n"
            "MG-001\tgoal-red:MG-001\tgoal-green:MG-001\tOBS-034\ttests/x.py::A::b\tloomcore/Handlers.lean\tred\tn\n"
            "MG-002\tgoal-red:MG-002\tgoal-green:MG-002\tOBS-017\ttests/x.py::A::b\tloomcore/Regions.lean\tgreen\tn\n"
        )
        with tempfile.TemporaryDirectory() as td:
            _root, mod = self._root_with_stub(td, self.STUB_WITH_PREDICATES, register=register)
            ok, detail = mod._m7_register_all_green(_root)
            self.assertFalse(ok)
            self.assertIn("non-green", detail)

    def test_a_fabricated_one_row_register_does_not_satisfy_the_exit_gate(self):
        """The shape demand's first red arm: a fabricated register with a
        non-MG id refuses the gate, where a weaker check passed it green."""
        register = (
            "id\tred\tgreen\tdischarges\ttest\tartifact\tstate\tnote\n"
            "XX-001\tgoal-red:XX-001\tgoal-green:XX-001\tOBS-034\ttests/x.py::A::b\tloomcore/Handlers.lean\tgreen\tn\n"
        )
        with tempfile.TemporaryDirectory() as td:
            _root, mod = self._root_with_stub(td, self.STUB_WITH_PREDICATES, register=register)
            ok, detail = mod._m7_register_all_green(_root)
            self.assertFalse(ok)
            self.assertIn("not MG-nnn", detail)

    def test_a_stub_runner_with_no_predicates_does_not_satisfy_the_exit_gate(self):
        """The shape demand's second red arm: a runner that declares no
        PREDICATES cannot carry M7's exit, however green its register
        looks."""
        register = (
            "id\tred\tgreen\tdischarges\ttest\tartifact\tstate\tnote\n"
            "MG-001\tgoal-red:MG-001\tgoal-green:MG-001\tOBS-034\ttests/x.py::A::b\tloomcore/Handlers.lean\tgreen\tn\n"
            "MG-002\tgoal-red:MG-002\tgoal-green:MG-002\tOBS-017\ttests/x.py::A::b\tloomcore/Regions.lean\tgreen\tn\n"
        )
        with tempfile.TemporaryDirectory() as td:
            _root, mod = self._root_with_stub(td, self.STUB_PLAIN, register=register)
            ok, detail = mod._m7_register_all_green(_root)
            self.assertFalse(ok)
            self.assertIn("no PREDICATES", detail)

    def test_a_register_disagreeing_with_the_runners_predicates_does_not_satisfy_the_exit_gate(self):
        """The shape demand's third red arm: the register's ids must be
        exactly the ids M7's own runner declares — a register that names
        fewer (or other) goals refuses the gate."""
        register = (
            "id\tred\tgreen\tdischarges\ttest\tartifact\tstate\tnote\n"
            "MG-001\tgoal-red:MG-001\tgoal-green:MG-001\tOBS-034\ttests/x.py::A::b\tloomcore/Handlers.lean\tgreen\tn\n"
            "MG-002\tgoal-red:MG-002\tgoal-green:MG-002\tOBS-017\ttests/x.py::A::b\tloomcore/Regions.lean\tgreen\tn\n"
        )
        with tempfile.TemporaryDirectory() as td:
            _root, mod = self._root_with_stub(td, self.STUB_WITH_PREDICATES_THREE, register=register)
            ok, detail = mod._m7_register_all_green(_root)
            self.assertFalse(ok)
            self.assertIn("predicate-set", detail)

    def test_a_well_formed_stub_satisfies_the_exit_gate(self):
        """The positive control: a runner whose PREDICATES match a
        well-formed all-green register passes the gate, so the refusals
        above are not vacuous."""
        register = (
            "id\tred\tgreen\tdischarges\ttest\tartifact\tstate\tnote\n"
            "MG-001\tgoal-red:MG-001\tgoal-green:MG-001\tOBS-034\ttests/x.py::A::b\tloomcore/Handlers.lean\tgreen\tn\n"
            "MG-002\tgoal-red:MG-002\tgoal-green:MG-002\tOBS-017\ttests/x.py::A::b\tloomcore/Regions.lean\tgreen\tn\n"
        )
        with tempfile.TemporaryDirectory() as td:
            _root, mod = self._root_with_stub(td, self.STUB_WITH_PREDICATES, register=register, tag="h2")
            ok, _detail = mod._m7_register_all_green(_root)
            self.assertTrue(ok)

    def test_a_tampered_m7_manifest_fails_the_entry_check(self):
        """F-M6-6's red arm, inherited: a delivered M7's manifest is
        verified entry-by-entry — a tampered entry refuses the exit
        audit."""
        import hashlib

        register = (
            "id\tred\tgreen\tdischarges\ttest\tartifact\tstate\tnote\n"
            "MG-001\tgoal-red:MG-001\tgoal-green:MG-001\tOBS-034\ttests/x.py::A::b\tloomcore/Handlers.lean\tgreen\tn\n"
        )
        tampered = "%s  loomcore/Handlers.lean\n" % ("0" * 64)
        with tempfile.TemporaryDirectory() as td:
            _root, mod = self._root_with_stub(td, self.STUB_WITH_PREDICATES, register=register, m7_manifest=tampered)
            self.assertFalse(mod._manifest_entries_verify(_root, "evidence/plan/m7-manifest.txt"))
            _root2, mod2 = self._root_with_stub(td, self.STUB_WITH_PREDICATES, register=register, tag="h3")
            (_root2 / "loomcore").mkdir(parents=True, exist_ok=True)
            artifact = _root2 / "loomcore/Handlers.lean"
            artifact.write_bytes(b"def loomHandlers : Nat := 0\n")
            valid = "%s  loomcore/Handlers.lean\n" % hashlib.sha256(artifact.read_bytes()).hexdigest()
            (_root2 / "evidence/plan/m7-manifest.txt").write_text(valid, encoding="utf-8")
            self.assertTrue(mod2._manifest_entries_verify(_root2, "evidence/plan/m7-manifest.txt"))


class M8ExtensionAudit(unittest.TestCase):
    """The second extension audit's committed arms (F-M8-6, F-M8-7, and
    the inherited F-M7-5/F-M7-7/F-M7-8 pins): each hardening repair is
    observed red on the corruption that exposed it, so the checks cannot
    rot into refusals that prove nothing."""

    def test_a_drifted_plan_table_discharge_reddens_exactly_the_scope(self):
        """F-M7-5's red arm, inherited: a discharge edited in the plan's
        own micro-goal table while the register keeps the truth reddens
        m8_scope surgically (the manifest is regenerated, so no hash-check
        spread can mask the locality)."""
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(
                Path(td) / "m",
                "m8plan",
                lambda t: t.replace("| `OBS-042`, `exit:gates` |", "| `OBS-042` |", 1),
            )
            failed = _foreign_lint_verdicts(root, None)
            reds = sorted(r["rule"] for r in failed if r["verdict"] == "fail")
            self.assertEqual(reds, ["m8_scope"], "the drifted table reddened %s, not exactly m8_scope" % reds)

    def test_a_drifted_register_discharge_reddens_exactly_the_scope(self):
        """F-M7-5's red arm, the other side: a discharge edited in the
        register while the plan table keeps the truth reddens m8_scope
        surgically."""
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(
                Path(td) / "m",
                "goals",
                lambda t: t.replace("OBS-042 exit:gates\ttests", "OBS-042\ttests", 1),
            )
            failed = _foreign_lint_verdicts(root, None)
            reds = sorted(r["rule"] for r in failed if r["verdict"] == "fail")
            reds = [r for r in reds if r != "m8_witness"]
            self.assertEqual(reds, ["m8_scope"], "the drifted register reddened %s, not exactly m8_scope" % reds)

    def test_an_out_of_order_gate_column_reddens_the_mirrors_bijection_office(self):
        """F-M8-6's red arm: a corrupted capabilities table whose gates
        are not g0..g7 in order reddens the mirror's bijection
        re-derivation, where a one-sided count accepted it green."""
        import importlib.util

        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(
                Path(td) / "m",
                "m8plan",
                lambda t: t.replace("| 7 | classes | `g6` |", "| 7 | classes | `g7` |", 1),
            )
            # The gate-order probe corrupts the *spec's* capabilities table,
            # not the plan document, so the mutation lands on the spec copy.
            spec_path = root / "loom-1.0-spec.md"
            text = spec_path.read_text(encoding="utf-8")
            self.assertIn("| 7 | classes | `g6` |", text)
            spec_path.write_text(
                text.replace("| 7 | classes | `g6` |", "| 7 | classes | `g7` |", 1),
                encoding="utf-8",
            )
            spec = importlib.util.spec_from_file_location("m8model_bij", root / "tools/m8model.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            findings = mod.run_gate(root)
            self.assertTrue(
                any("not g0..g7 in order" in x for x in findings),
                "the out-of-order gate column did not redden the mirror's bijection office",
            )

    def test_a_missing_cap_section_reddens_the_mirrors_bijection_office(self):
        """F-M8-6's second red arm: a cap section removed from the spec
        reddens the bijection re-derivation on the section side."""
        import importlib.util

        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            spec_path = root / "loom-1.0-spec.md"
            text = spec_path.read_text(encoding="utf-8")
            self.assertIn("### 8.10 `cap 8`: signals", text)
            spec_path.write_text(
                text.replace("### 8.10 `cap 8`: signals", "### 8.10 cap 8: signals", 1),
                encoding="utf-8",
            )
            spec = importlib.util.spec_from_file_location("m8model_bij2", root / "tools/m8model.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            findings = mod.run_gate(root)
            self.assertTrue(
                any("cap sections are 8.3..8.10" in x for x in findings),
                "the removed cap section did not redden the mirror's bijection office",
            )

    def test_a_registry_row_dropped_on_a_rehearsal_root_reddens_exactly_the_witness(self):
        """F-M8-7's red arm: a corrupted conversions registry (a dropped
        row) reddens m8_witness and only it — the witness re-runs the
        mirror's gate, and the mirror's bijection office re-derives the
        registry count on every gate run."""
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            path = root / "evidence/conversions.tsv"
            lines = path.read_text(encoding="utf-8").splitlines()
            self.assertGreater(len(lines), 2)
            path.write_text("\n".join(lines[:-1]) + "\n", encoding="utf-8")
            failed = _foreign_lint_verdicts(root, None)
            reds = sorted(r["rule"] for r in failed if r["verdict"] == "fail")
            self.assertEqual(reds, ["m8_witness"], "the dropped registry row reddened %s, not exactly m8_witness" % reds)

    def test_the_uncorrupted_root_passes_the_witness(self):
        """F-M8-7's positive control: the uncorrupted gated set passes,
        so the refusal above is not vacuous."""
        results = ML.run_rules(ROOT, {"m8_witness"})
        self.assertEqual(results[0]["verdict"], "pass")

    def test_an_extra_model_row_is_refused_by_the_mirror(self):
        """F-M7-7's red arm, inherited: a model with an extra, unpinned
        row reddens the mirror's gate, where the pre-repair closure
        accepted it."""
        import importlib.util

        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "model", lambda t: t + "evil\tlaw\tnone\n")
            spec = importlib.util.spec_from_file_location("m8model_extra", root / "tools/m8model.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            findings = mod.run_gate(root)
            self.assertTrue(
                any("F-M7-7" in x for x in findings),
                "the extra model row did not redden the mirror's closure",
            )

    def test_a_duplicate_model_row_is_refused_by_the_mirror(self):
        """F-M7-7's second red arm, inherited: a duplicated committed cell
        is refused, so the model is closed at exactly one row per cell."""
        import importlib.util

        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(
                Path(td) / "m", "model", lambda t: t + "gates\tcount\tnine\n"
            )
            spec = importlib.util.spec_from_file_location("m8model_dup", root / "tools/m8model.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            findings = mod.run_gate(root)
            self.assertTrue(
                any("duplicate cell" in x for x in findings),
                "the duplicated model row did not redden the mirror's closure",
            )

    def test_a_silently_edited_gate_level_reddens_the_mirrors_bijection_office(self):
        """F-M8-8's red arm: a silent edit of a gate's lattice level in the
        spec's own 8.1 table reddens the mirror's re-derivation, where the
        pre-repair mirror passed it green."""
        import importlib.util

        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", "goals", lambda t: t)
            spec_path = root / "loom-1.0-spec.md"
            lines = spec_path.read_text(encoding="utf-8").splitlines()
            for i, l in enumerate(lines):
                if l.startswith("| `g3` |") and "level `B`" in l:
                    lines[i] = l.replace("level `B`", "level `C`", 1)
                    break
            else:
                self.fail("the g3 row was not found")
            spec_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            spec = importlib.util.spec_from_file_location("m8model_lvl", root / "tools/m8model.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            findings = mod.run_gate(root)
            self.assertTrue(
                any("F-M8-8" in x for x in findings),
                "the silently edited gate level did not redden the mirror",
            )

    def test_the_lint_output_is_identical_under_pinned_hash_seeds(self):
        """F-M7-8's green arm, re-derived here: the gate output is
        byte-identical under two distinct pinned PYTHONHASHSEED values, so
        hash-order independence is a property of the tools, not of the
        machine that happened to run them (the determinism harness pins
        the same comparison on every run)."""
        import os

        envs = []
        for seed in ("0", "1"):
            env = dict(os.environ)
            env["PYTHONHASHSEED"] = seed
            envs.append(env)
        outs = [
            subprocess.run(
                [sys.executable, str(ROOT / "tools/m8planlint.py")],
                capture_output=True, text=True, env=env,
            ).stdout
            for env in envs
        ]
        self.assertEqual(outs[0], outs[1])
        self.assertIn("summary: rules=6 pass=6 fail=0", outs[0])


class M8ThirdAudit(unittest.TestCase):
    """The third extension audit's committed arms (F-M8-9, F-M8-10,
    F-M8-11): each hardening repair is observed red on the corruption that
    exposed it and green on its positive control, so the checks cannot rot
    into refusals that prove nothing."""

    def test_a_comment_shaped_stub_does_not_satisfy_the_declaration_checks(self):
        """F-M8-9's red arm: a `-- theorem ...` comment is not a theorem.
        Before the repair the comment satisfied the presence check; now the
        needle must be a line-anchored declaration."""
        import m8goals

        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "s"
            (root / "loomcore").mkdir(parents=True)
            (root / "loomcore/Gates.lean").write_text(
                "-- theorem signature_is_the_key\n", encoding="utf-8"
            )
            self.assertFalse(
                m8goals._declared(root, "loomcore/Gates.lean", "signature_is_the_key", ("theorem",)),
                "a comment-shaped stub satisfied the line-anchored declaration check",
            )
            (root / "loomcore/Gates.lean").write_text(
                "theorem signature_is_the_key : True := trivial\n", encoding="utf-8"
            )
            self.assertTrue(
                m8goals._declared(root, "loomcore/Gates.lean", "signature_is_the_key", ("theorem",)),
                "a real theorem line must satisfy the declaration check (the positive control)",
            )

    def test_a_comment_mention_of_gate_check_is_not_a_second_semantics(self):
        """F-M8-9's other side: the one-gates-law reads only non-comment
        lines, so a doc comment mentioning gate_check in a sibling file is
        prose, not a second gates semantics — and a real second relation
        is still refused."""
        import importlib.util

        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "g", "goals", lambda t: t)
            lc = root / "loomcore"
            lc.mkdir()
            (lc / "Gates.lean").write_text(
                "def loomGatesDecidable : Nat := 0\ninductive loom_gate_check : Type\n",
                encoding="utf-8",
            )
            (lc / "Init.lean").write_text(
                "def loomInitDecidable : Nat := 0\n-- see gate_check for the gates office\n",
                encoding="utf-8",
            )
            spec = importlib.util.spec_from_file_location("m8goals_c", root / "tools/m8goals.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            ok, detail = mod._pred_mg004(root)
            self.assertTrue(ok, "a comment mention of gate_check falsely reddened MG-004: %s" % detail)
            (lc / "Init.lean").write_text(
                "def loomInitDecidable : Nat := 0\ninductive loom_gate_check_two : Type\n",
                encoding="utf-8",
            )
            ok, detail = mod._pred_mg004(root)
            self.assertFalse(ok, "a real second gate_check was not refused")
            self.assertIn("one-gates-law", detail)

    def test_a_registry_path_renamed_away_from_the_shell_cells_reddens_the_mirror(self):
        """F-M8-10's red arm: the conversions re-derivation is two-sided on
        the shell cells — a registry path the spec's own shell cells name,
        dropped from the registry, reddens the mirror."""
        import importlib.util

        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "r", "goals", lambda t: t)
            path = root / "evidence/conversions.tsv"
            path.write_text(
                path.read_text(encoding="utf-8").replace(
                    "socket\tkernel-tcp", "socketx\tkernel-tcp", 1
                ),
                encoding="utf-8",
            )
            spec = importlib.util.spec_from_file_location("m8model_reg", root / "tools/m8model.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            findings = mod.run_gate(root)
            self.assertTrue(
                any("F-M8-10" in x for x in findings),
                "the renamed registry path did not redden the mirror",
            )

    def test_a_list_name_drifted_from_its_cap_section_title_reddens_the_mirror(self):
        """F-M8-11's red arm: a §8.2 capability name drifted from its cap
        section's own title reddens the bijection office."""
        import importlib.util

        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "n", "goals", lambda t: t)
            path = root / "loom-1.0-spec.md"
            path.write_text(
                path.read_text(encoding="utf-8").replace(
                    "| 5 | addresses | `g4` |", "| 5 | addressez | `g4` |", 1
                ),
                encoding="utf-8",
            )
            spec = importlib.util.spec_from_file_location("m8model_name", root / "tools/m8model.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            findings = mod.run_gate(root)
            self.assertTrue(
                any("F-M8-11" in x for x in findings),
                "the drifted list name did not redden the mirror",
            )

    def test_the_uncorrupted_mirror_stays_green(self):
        """The positive control for F-M8-10 and F-M8-11: the committed set
        passes the mirror's bijection office, so the refusals above are not
        vacuous."""
        import importlib.util

        spec = importlib.util.spec_from_file_location("m8model_pos", ROOT / "tools/m8model.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        self.assertEqual(mod.run_gate(ROOT), [])


class M8Pipeline(unittest.TestCase):
    def test_falsifier_suite_exits_0_with_the_derived_count_all_red_and_surgical(self):
        """The expected count is derived (6 rule mutations plus the
        register's green rows), never hardcoded, so a legitimate
        M8-in-progress tree is not refused."""
        green = [g for g, s in register_states().items() if s == "green"]
        expected = "mutations=%d red_observed=%d not_observed=0 locality_exact=%d locality_violations=0" % (
            6 + len(green), 6 + len(green), 6 + len(green))
        out = subprocess.run(
            [sys.executable, str(ROOT / "tools/m8plan_falsify.py")],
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
            [sys.executable, str(ROOT / "tools/m8plan_determinism.py")],
            capture_output=True,
            text=True,
        )
        self.assertEqual(out.returncode, 0)
        self.assertIn(" fail=0", out.stdout)

    def test_independent_check_exits_0(self):
        out = subprocess.run(
            [sys.executable, str(ROOT / "validation/m8_independent_check.py")],
            capture_output=True,
            text=True,
        )
        self.assertEqual(out.returncode, 0)
        self.assertIn("m8 independent check: PASS", out.stdout)

    def test_the_protocol_drill_is_green_and_reproduced(self):
        out = subprocess.run(
            [sys.executable, str(ROOT / "tools/m8drill.py")],
            capture_output=True,
            text=True,
        )
        self.assertEqual(out.returncode, 0)
        self.assertIn("drill=d01-correct-flip result=PASS red_rules=0", out.stdout)
        self.assertIn("summary: drills=10 pass=10 fail=0", out.stdout)
        committed = (ROOT / "evidence/plan/m8-drill.txt").read_text(encoding="utf-8")
        self.assertEqual(committed, out.stdout)

    def test_goal_evidence_is_reproduced_by_a_fresh_run(self):
        out = subprocess.run(
            [sys.executable, str(ROOT / "tools/m8goals.py"), str(ROOT)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(out.returncode, 0)
        committed = (ROOT / "evidence/plan/m8-goals.txt").read_text(encoding="utf-8")
        self.assertEqual(committed, out.stdout)


if __name__ == "__main__":
    unittest.main()
