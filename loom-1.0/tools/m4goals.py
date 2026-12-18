#!/usr/bin/env python3
"""m4goals: the live predicate runner of the M4 plan.

Runs every micro-goal's green predicate and records what it observes now.
The register's `state` column is a live claim: this tool's observation must
match it in both directions, on every gate run, until M4 turns each row
green. Red observations are the TDD red — committed predicates failing on
the absent implementation — and are the plan's own claim, not history.

Deterministic: fixed detail strings, sorted goals, no clock, no randomness;
two runs produce byte-identical output. Writes evidence/plan/m4-goals.txt.
"""
from __future__ import annotations

import hashlib
import subprocess
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
TOOLS = PROJECT / "tools"
GOALS = "evidence/plan/m4-microgoals.tsv"
EVIDENCE = "evidence/plan/m4-goals.txt"
RED_CASE_IDS = ("009", "010", "011", "018", "045")
GOAL_IDS = ["MG-%03d" % n for n in range(1, 13)]
LAKE_TIMEOUT = 300

DISCIPLINE_LINE = (
    "discipline: argument bare-pattern-binder scrutinee parameter-or-earlier-structural-binder "
    "general-chain returns-to-head-refused check decidable-deterministic-cacheable"
)
EVALUATOR_LINE = (
    "evaluator: artifact loomcore/Evaluator.lean recursion structural-over-syntax "
    "terminates yes deterministic yes"
)
EMISSION_LINE = "emission: order dataflow-source-order pure-function-of-source yes"


def _loomcore(root):
    return Path(root) / "loomcore"


def _read(root, rel):
    p = Path(root) / rel
    return p.read_text(encoding="utf-8") if p.exists() else None


def _lake_build(root, _memo={}):
    key = str(Path(root).resolve())
    if key in _memo:
        return _memo[key]
    lc = _loomcore(root)
    if not (lc / "lean-toolchain").exists():
        _memo[key] = (False, "loomcore/ is absent (M2's pinned scaffold is not implemented)")
        return _memo[key]
    try:
        p = subprocess.run(
            ["lake", "build"], cwd=str(lc), capture_output=True, text=True, timeout=LAKE_TIMEOUT
        )
        ok = p.returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired):
        ok = False
    _memo[key] = (ok, "lake build green" if ok else "lake build failed (toolchain unavailable or rejected the sources)")
    return _memo[key]


def _dump(root, _memo={}):
    """The DumpM4.lean round trip: the Lean dump must print, byte-for-byte,
    the canonical rendering tools/m4model.py --dump prints."""
    key = str(Path(root).resolve())
    if key in _memo:
        return _memo[key]
    build_ok, detail = _lake_build(root)
    if not build_ok:
        _memo[key] = (False, detail, "")
        return _memo[key]
    try:
        p = subprocess.run(
            ["lake", "env", "lean", "DumpM4.lean"],
            cwd=str(_loomcore(root)), capture_output=True, text=True, timeout=LAKE_TIMEOUT,
        )
        ok = p.returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired):
        ok = False
    if not ok:
        _memo[key] = (False, "the DumpM4.lean round trip failed to run", "")
        return _memo[key]
    sys.path.insert(0, str(TOOLS))
    import m4model

    text = _read(root, "evidence/plan/m4-model.tsv")
    expected = m4model.render_dump(m4model.load_model(text))
    if p.stdout == expected:
        _memo[key] = (True, "the DumpM4.lean output matches the model byte-for-byte", p.stdout)
    else:
        _memo[key] = (False, "the DumpM4.lean output does not match the model rendering", p.stdout)
    return _memo[key]


def _dump_lines(root, prefix):
    ok, detail, dump = _dump(root)
    if not ok:
        return None, detail
    return [l for l in dump.splitlines() if l.startswith(prefix)], detail


def _source_has(root, rel, needle):
    text = _read(root, rel)
    return text is not None and needle in text


def _pred_mg001(root):
    if not (_loomcore(root) / "Totality.lean").exists():
        return False, "loomcore/Totality.lean is absent"
    if not _source_has(root, "loomcore/Totality.lean", "Decidable"):
        return False, "Totality.lean states the discipline with no Decidable instance"
    lines, detail = _dump_lines(root, "discipline:")
    if lines is None:
        return False, detail
    if lines != [DISCIPLINE_LINE]:
        return False, "the dump's discipline line does not match the model"
    ok, detail = _lake_build(root)
    return ok, detail + ("; the D-51 discipline is a decidable, deterministic check" if ok else "")


def _pred_mg002(root):
    if not _source_has(root, "loomcore/Totality.lean", "theorem termination_soundness"):
        return False, "theorem termination_soundness is not stated in Totality.lean"
    if not (_loomcore(root) / "FalsifiersM4.lean").exists():
        return False, "loomcore/FalsifiersM4.lean is absent"
    ok, detail = _lake_build(root)
    return ok, detail + ("; every chain the discipline admits terminates, and its falsifier is refuted" if ok else "")


def _pred_mg003(root):
    if not _source_has(root, "loomcore/Totality.lean", "theorem wrapper_falsifier_refused"):
        return False, "theorem wrapper_falsifier_refused is not stated in Totality.lean"
    text = _read(root, "loomcore/RedM4.lean")
    if text is None or "red_case_m4_obs_011" not in text:
        return False, "the committed wrapper red case is absent from RedM4.lean"
    ok, detail = _lake_build(root)
    return ok, detail + ("; the wrapper falsifier is a committed red theorem" if ok else "")


def _pred_mg004(root):
    sys.path.insert(0, str(TOOLS))
    import axiomlint

    totality = _loomcore(root) / "Totality.lean"
    evaluator = _loomcore(root) / "Evaluator.lean"
    if not totality.exists():
        return False, "loomcore/Totality.lean is absent"
    if not evaluator.exists():
        return False, "loomcore/Evaluator.lean is absent"
    if "Decidable" not in totality.read_text(encoding="utf-8"):
        return False, "Totality.lean states the discipline with no Decidable instance"
    if not _loomcore(root).exists():
        return False, "loomcore/ is absent (the axiom gate has no object)"
    findings, _found = axiomlint.check(root)
    if findings:
        return False, "axiomlint refuses loomcore/ (%d findings)" % len(findings)
    return True, "the two M4 artifacts exist, declare no unregistered axiom, and the D-63 one-artifact law holds"


def _pred_mg005(root):
    if not (_loomcore(root) / "Evaluator.lean").exists():
        return False, "loomcore/Evaluator.lean is absent"
    if not _source_has(root, "loomcore/Evaluator.lean", "stage0_eval"):
        return False, "Evaluator.lean defines no stage0_eval"
    if not _source_has(root, "loomcore/Evaluator.lean", "Syntax"):
        return False, "Evaluator.lean recurses over no Syntax"
    lines, detail = _dump_lines(root, "evaluator:")
    if lines is None:
        return False, detail
    if lines != [EVALUATOR_LINE]:
        return False, "the dump's evaluator line does not match the model"
    ok, d = _lake_build(root)
    return ok, d + ("; the stage-0 evaluator is structural recursion over Syntax, the D-63 artifact" if ok else "")


def _pred_mg006(root):
    if not _source_has(root, "loomcore/Evaluator.lean", "theorem stage0_eval_terminates"):
        return False, "theorem stage0_eval_terminates is not stated in Evaluator.lean"
    ok, detail = _lake_build(root)
    return ok, detail + ("; stage-0 evaluation terminates for all inputs given the discipline" if ok else "")


def _pred_mg007(root):
    if not _source_has(root, "loomcore/Evaluator.lean", "theorem emission_order_deterministic"):
        return False, "theorem emission_order_deterministic is not stated in Evaluator.lean"
    lines, detail = _dump_lines(root, "emission:")
    if lines is None:
        return False, detail
    if lines != [EMISSION_LINE]:
        return False, "the dump's emission line does not match the model"
    ok, d = _lake_build(root)
    return ok, d + ("; the emitted program is a pure function of the source, one total order" if ok else "")


def _pred_mg008(root):
    if not _source_has(root, "loomcore/Evaluator.lean", "theorem evaluator_deterministic"):
        return False, "theorem evaluator_deterministic is not stated in Evaluator.lean"
    ok, detail = _lake_build(root)
    return ok, detail + ("; the same value tuple yields the same bytes, proved" if ok else "")


def _pred_mg009(root):
    text = _read(root, "loomcore/RedM4.lean")
    if text is None:
        return False, "loomcore/RedM4.lean is absent"
    missing = [i for i in RED_CASE_IDS if ("red_case_m4_obs_%s" % i) not in text]
    if missing:
        return False, "RedM4.lean is missing the red cases for obs-%s" % ", ".join(missing)
    ok, detail = _lake_build(root)
    return ok, detail + ("; all five red cases are proved to decide false" if ok else "")


def _pred_mg010(root):
    if not (_loomcore(root) / "FalsifiersM4.lean").exists():
        return False, "loomcore/FalsifiersM4.lean is absent"
    ok, detail = _lake_build(root)
    return ok, detail + ("; the four theorem falsifiers are refuted" if ok else "")


def _pred_mg011(root):
    sys.path.insert(0, str(TOOLS))
    import m4model

    runs = []
    for _ in range(3):
        findings = m4model.run_gate(root)
        runs.append(sorted(findings))
    if runs[0] != [] or len({tuple(r) for r in runs}) != 1:
        return False, "the mirror checker is not green (or not deterministic) on the committed model"
    lines, ok = m4model.run_corpus(root)
    if not ok or not any(l.startswith("summary: inputs=5 refused=5 accepted=0") for l in lines):
        return False, "the corpus run does not refuse all five inputs"
    return True, "m4model green against the spec's 2.4 and 2.10, all five corpus inputs refused, deterministic"


def _stack(root, args):
    p = subprocess.run([sys.executable] + args, cwd=str(root), capture_output=True, text=True, timeout=LAKE_TIMEOUT)
    return p.returncode, p.stdout


def _manifest_verifies(root, rel, count):
    text = _read(root, rel)
    if text is None:
        return False
    lines = [l for l in text.splitlines() if l.strip()]
    if len(lines) != count:
        return False
    for line in lines:
        digest, path = line.split("  ", 1)
        p = Path(root) / path
        if not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest() != digest:
            return False
    return True


def _pred_mg012(root):
    results = observe(root, upto=11)
    red = [r["id"] for r in results if r["verdict"] == "red"]
    if red:
        return False, "%d of the eleven implementation goals are still red" % len(red)
    sys.path.insert(0, str(TOOLS))
    import m3goals

    m3red = [r["id"] for r in m3goals.observe(root) if r["verdict"] == "red"]
    if m3red:
        return False, "M3 is not complete: %d of its goals are still red (M4's exit requires M3's exit)" % len(m3red)
    checks = []
    rc, out = _stack(root, ["tools/planlint.py"])
    checks.append(("planlint 6/6", rc == 0))
    rc, out = _stack(root, ["tools/loomlint.py"])
    checks.append(("loomlint 16/16", rc == 0))
    rc, out = _stack(root, ["tools/m1planlint.py"])
    checks.append(("m1planlint 6/6", rc == 0))
    rc, out = _stack(root, ["tools/m2planlint.py"])
    checks.append(("m2planlint 6/6", rc == 0))
    rc, out = _stack(root, ["tools/m3planlint.py"])
    checks.append(("m3planlint 6/6", rc == 0))
    rc, out = _stack(root, ["tools/plan_falsify.py"])
    checks.append(("plan falsifier 6/6", rc == 0 and "mutations=6 red_observed=6" in out))
    rc, out = _stack(root, ["tools/falsify.py"])
    checks.append(("1.0 falsifier 19/19", rc == 0 and "mutations=19 red_observed=19" in out))
    rc, out = _stack(root, ["tools/m1plan_falsify.py"])
    checks.append(("m1 falsifier 6/6", rc == 0 and "mutations=6 red_observed=6" in out))
    rc, out = _stack(root, ["tools/m2plan_falsify.py"])
    checks.append(("m2 falsifier suite green", rc == 0 and "not_observed=0" in out))
    rc, out = _stack(root, ["tools/m3plan_falsify.py"])
    checks.append(("m3 falsifier suite green", rc == 0 and "not_observed=0" in out))
    rc, out = _stack(root, ["tools/m4plan_falsify.py"])
    checks.append(("m4 falsifier suite green", rc == 0 and "not_observed=0" in out))
    for rel in (
        "evidence/plan/gate-determinism.txt",
        "evidence/plan/m1-gate-determinism.txt",
        "evidence/plan/m2-gate-determinism.txt",
        "evidence/plan/m3-gate-determinism.txt",
        "evidence/gate-determinism.txt",
    ):
        text = _read(root, rel)
        checks.append(("%s fail=0" % rel, text is not None and "fail=0" in text))
    for rel, count in (
        ("evidence/manifest.txt", 10),
        ("evidence/plan/manifest.txt", 11),
        ("evidence/plan/m1-manifest.txt", 10),
        ("evidence/plan/m2-manifest.txt", 35),
        ("evidence/plan/m3-manifest.txt", 30),
        ("evidence/plan/m4-manifest.txt", 24),
    ):
        checks.append(("%s verifies" % rel, _manifest_verifies(root, rel, count)))
    failed = [name for name, ok in checks if not ok]
    if failed:
        return False, "the exit audit stack is not green: %s" % ", ".join(failed)
    return True, "all eleven goals green; M3 complete; the full stack green; the exit audit passes"


PREDICATES = {
    "MG-001": _pred_mg001,
    "MG-002": _pred_mg002,
    "MG-003": _pred_mg003,
    "MG-004": _pred_mg004,
    "MG-005": _pred_mg005,
    "MG-006": _pred_mg006,
    "MG-007": _pred_mg007,
    "MG-008": _pred_mg008,
    "MG-009": _pred_mg009,
    "MG-010": _pred_mg010,
    "MG-011": _pred_mg011,
    "MG-012": _pred_mg012,
}


def register_states(root):
    text = _read(root, GOALS)
    states = {}
    if text:
        for i, line in enumerate(text.splitlines()):
            if i == 0 or not line.strip():
                continue
            cols = line.split("\t")
            if len(cols) == 8:
                states[cols[0]] = cols[6]
    return states


def observe(root=PROJECT, upto=12):
    results = []
    for gid in GOAL_IDS:
        n = int(gid[3:])
        if n > upto:
            continue
        ok, detail = PREDICATES[gid](root)
        results.append({"id": gid, "verdict": "green" if ok else "red", "detail": detail})
    return results


def render(root, results):
    states = register_states(root)
    lines = ["loom-m4goals: live observation of the twelve micro-goal predicates", ""]
    mismatches = 0
    for r in results:
        state = states.get(r["id"], "?")
        match = state == r["verdict"]
        if not match:
            mismatches += 1
        mark = "GREEN-OBSERVED" if r["verdict"] == "green" else "RED-OBSERVED"
        flag = "" if match else " MISMATCH register_state=%s" % state
        lines.append("%s state=%s %s detail=%s%s" % (r["id"], state, mark, r["detail"], flag))
    red = sum(1 for r in results if r["verdict"] == "red")
    green = len(results) - red
    lines.append("")
    lines.append("summary: goals=%d red=%d green=%d state_mismatches=%d" % (
        len(results), red, green, mismatches))
    return "\n".join(lines) + "\n", mismatches


def main(argv=None):
    root = PROJECT
    if argv:
        root = Path(argv[0])
    results = observe(root)
    out, mismatches = render(root, results)
    sys.stdout.write(out)
    (Path(root) / EVIDENCE).write_text(out, encoding="utf-8")
    return 1 if mismatches else 0


if __name__ == "__main__":
    sys.exit(main())
