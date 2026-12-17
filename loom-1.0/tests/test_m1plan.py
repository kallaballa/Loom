"""Tests for the Loom 1.1 M1 plan gate set: green arms, red arms, locality,
exit codes, the micro-goal red arms, determinism, manifest and the
independent re-check."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import m1planlint as ML  # noqa: E402
from m1plan_mutations import (  # noqa: E402
    AXIOMS,
    LEDGER,
    M1PLAN,
    MUTATIONS,
    build_mutated_root,
)
from m1plan_falsify import run_suite  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SIX = [
    "m1_anchors",
    "m1_goals",
    "m1_mutations",
    "m1_ordering",
    "m1_scope",
    "m1_witness",
]


class M1PlanGreen(unittest.TestCase):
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


class M1PlanRed(unittest.TestCase):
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


class M1PlanCli(unittest.TestCase):
    def test_exit_0_on_the_gated_set(self):
        rc = subprocess.call([sys.executable, str(ROOT / "tools/m1planlint.py")])
        self.assertEqual(rc, 0)

    def test_exit_1_on_a_mutated_root(self):
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", *MUTATIONS[0][2:4])
            rc = subprocess.call(
                [sys.executable, str(ROOT / "tools/m1planlint.py"), "--root", str(root)]
            )
            self.assertEqual(rc, 1)

    def test_exit_2_on_an_unknown_rule(self):
        rc = subprocess.call(
            [sys.executable, str(ROOT / "tools/m1planlint.py"), "--rule", "nope"],
            stdout=subprocess.DEVNULL,
        )
        self.assertEqual(rc, 2)

    def test_json_mode_reports_all_six_rules(self):
        out = subprocess.run(
            [sys.executable, str(ROOT / "tools/m1planlint.py"), "--json"],
            capture_output=True,
            text=True,
        )
        data = json.loads(out.stdout)
        self.assertEqual([r["rule"] for r in data["rules"]], SIX)
        self.assertTrue(all(r["verdict"] == "pass" for r in data["rules"]))


class M1RedArms(unittest.TestCase):
    """The committed red arms of micro-goals MG-008..MG-013."""

    def test_mg_008_a_noop_mutation_refuses_the_suite(self):
        out, rc = run_suite(
            [
                (
                    "m1_anchors",
                    "a no-op change that reddens nothing",
                    M1PLAN,
                    lambda t: t,
                )
            ]
        )
        self.assertEqual(rc, 1)
        self.assertIn("NOT-OBSERVED", out)

    def test_mg_009_a_tampered_gate_reddens_the_harness(self):
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", LEDGER, lambda t: t)
            gate = root / "evidence/plan/gate-all.txt"
            gate.write_text(
                gate.read_text(encoding="utf-8").replace("[PASS]", "[FAIL]", 1),
                encoding="utf-8",
            )
            rc = subprocess.call(
                [sys.executable, str(root / "tools/plan_determinism.py")]
            )
            self.assertEqual(rc, 1)

    def test_mg_010_a_tampered_pinned_file_reddens_the_witness(self):
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", LEDGER, lambda t: t + " ")
            results = ML.run_rules(root, {"m1_witness"})
            self.assertEqual(results[0]["verdict"], "fail")
            self.assertTrue(
                any("manifest" in x["detail"] or "verify" in x["detail"] for x in results[0]["findings"]),
                "the tampered pinned file did not redden the manifest check",
            )

    def test_mg_011_an_unregistered_axiom_reddens_the_check(self):
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(
                Path(td) / "m",
                AXIOMS,
                lambda t: t.replace(
                    "runtime_scheduler_interface", "runtime_scheduler_interfac", 1
                ),
            )
            rc = subprocess.call(
                [sys.executable, str(root / "validation/plan_independent_check.py")]
            )
            self.assertEqual(rc, 1)

    def test_mg_012_a_corrupt_ledger_reddens_the_independent_check(self):
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(
                Path(td) / "m",
                LEDGER,
                lambda t: t.replace("OBS-055\t4.2", "OBS-056\t4.2", 1),
            )
            rc = subprocess.call(
                [sys.executable, str(root / "validation/plan_independent_check.py")]
            )
            self.assertEqual(rc, 1)

    def test_mg_013_the_dangling_dialect_pointer_reddens_the_witness(self):
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(
                Path(td) / "m",
                LEDGER,
                lambda t: t.replace(
                    "tools/loomlint.py rule grammar", "tools/loomlint.py rule dialect", 1
                ),
            )
            results = ML.run_rules(root, {"m1_witness"})
            self.assertEqual(results[0]["verdict"], "fail")
            self.assertTrue(
                any("dialect" in x["detail"] for x in results[0]["findings"]),
                "the dangling dialect pointer did not redden the per-OBS audit",
            )


class M1NonVacuity(unittest.TestCase):
    """The committed-evidence audit must audit committed bytes, not bytes
    the audit's own fresh runs have just overwritten (F-M1-4, F-M1-5)."""

    def test_a_tampered_plan_falsifier_record_reddens_the_witness(self):
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", LEDGER, lambda t: t)
            path = root / "evidence/plan/falsifiers.txt"
            path.write_text(
                path.read_text(encoding="utf-8").replace("RED-OBSERVED", "RED-OBSERVE-D", 1),
                encoding="utf-8",
            )
            results = ML.run_rules(root, {"m1_witness"})
            self.assertEqual(results[0]["verdict"], "fail")
            self.assertTrue(
                any("not reproduced" in x["detail"] for x in results[0]["findings"]),
                "the tampered plan falsifier record was silently healed",
            )

    def test_a_tampered_1_0_falsifier_record_reddens_the_per_obs_audit(self):
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", LEDGER, lambda t: t)
            path = root / "evidence/falsifiers.txt"
            lines = path.read_text(encoding="utf-8").splitlines()
            out_lines = []
            hit = False
            for line in lines:
                if not hit and "rule=grammar " in line and "RED-OBSERVED" in line:
                    hit = True
                    out_lines.append(line.replace("RED-OBSERVED", "RED-OBSERVE-D", 1))
                else:
                    out_lines.append(line)
            self.assertTrue(hit, "the committed record has no grammar red line to tamper")
            path.write_text("\n".join(out_lines) + "\n", encoding="utf-8")
            results = ML.run_rules(root, {"m1_witness"})
            self.assertEqual(results[0]["verdict"], "fail")
            self.assertTrue(
                any("no committed red observation" in x["detail"] for x in results[0]["findings"]),
                "the tampered 1.0 falsifier record was silently healed",
            )

    def test_a_tampered_m1_falsifier_record_reddens_the_determinism_harness(self):
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", LEDGER, lambda t: t)
            path = root / "evidence/plan/m1-falsifiers.txt"
            path.write_text(
                path.read_text(encoding="utf-8").replace("RED-OBSERVED", "RED-OBSERVE-D", 1),
                encoding="utf-8",
            )
            rc = subprocess.call([sys.executable, str(root / "tools/m1plan_determinism.py")])
            self.assertEqual(rc, 1, "the tampered m1 falsifier record did not redden the harness")

    def test_a_tampered_pinned_file_reddens_the_manifest_drift_gate(self):
        with tempfile.TemporaryDirectory() as td:
            root = build_mutated_root(Path(td) / "m", LEDGER, lambda t: t)
            path = root / "tools/m1plan_mutations.py"
            path.write_text(path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
            out = subprocess.run(
                [sys.executable, str(root / "tools/m1plan_determinism.py")],
                capture_output=True,
                text=True,
            )
            self.assertEqual(out.returncode, 1, "a drifted pinned file did not redden the harness")
            self.assertIn("the committed m1 manifest verifies", out.stdout)
            self.assertIn("FAIL", out.stdout)


class M1Pipeline(unittest.TestCase):
    def test_falsifier_suite_exits_0_with_six_red(self):
        out = subprocess.run(
            [sys.executable, str(ROOT / "tools/m1plan_falsify.py")],
            capture_output=True,
            text=True,
        )
        self.assertEqual(out.returncode, 0)
        self.assertIn("mutations=6 red_observed=6", out.stdout)

    def test_determinism_harness_exits_0(self):
        out = subprocess.run(
            [sys.executable, str(ROOT / "tools/m1plan_determinism.py")],
            capture_output=True,
            text=True,
        )
        self.assertEqual(out.returncode, 0)
        self.assertIn(" fail=0", out.stdout)

    def test_independent_check_exits_0(self):
        out = subprocess.run(
            [sys.executable, str(ROOT / "validation/m1_independent_check.py")],
            capture_output=True,
            text=True,
        )
        self.assertEqual(out.returncode, 0)
        self.assertIn("m1 independent check: PASS", out.stdout)


if __name__ == "__main__":
    unittest.main()
