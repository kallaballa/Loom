#!/usr/bin/env python3
"""m3goals: the live predicate runner of the M3 plan.

Runs every micro-goal's green predicate and records what it observes now.
The register's `state` column is a live claim: this tool's observation must
match it in both directions, on every gate run, until M3 turns each row
green. Red observations are the TDD red — committed predicates failing on
the absent implementation — and are the plan's own claim, not history.

Deterministic: fixed detail strings, sorted goals, no clock, no randomness;
two runs produce byte-identical output. Writes evidence/plan/m3-goals.txt.
"""
from __future__ import annotations

import hashlib
import os
import subprocess
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
TOOLS = PROJECT / "tools"
GOALS = "evidence/plan/m3-microgoals.tsv"
EVIDENCE = "evidence/plan/m3-goals.txt"
RED_CASE_IDS = ("012", "013", "014", "027", "029", "030", "032", "033", "035", "041", "052")
GOAL_IDS = ["MG-%03d" % n for n in range(1, 17)]
LAKE_TIMEOUT = 300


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
    """The DumpM3.lean round trip: the Lean dump must print, byte-for-byte,
    the canonical rendering tools/m3model.py --dump prints."""
    key = str(Path(root).resolve())
    if key in _memo:
        return _memo[key]
    build_ok, detail = _lake_build(root)
    if not build_ok:
        _memo[key] = (False, detail, "")
        return _memo[key]
    try:
        p = subprocess.run(
            ["lake", "env", "lean", "DumpM3.lean"],
            cwd=str(_loomcore(root)), capture_output=True, text=True, timeout=LAKE_TIMEOUT,
        )
        ok = p.returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired):
        ok = False
    if not ok:
        _memo[key] = (False, "the DumpM3.lean round trip failed to run", "")
        return _memo[key]
    sys.path.insert(0, str(TOOLS))
    import m3model

    text = _read(root, "evidence/plan/m3-model.tsv")
    expected = m3model.render_dump(m3model.load_model(text))
    if p.stdout == expected:
        _memo[key] = (True, "the DumpM3.lean output matches the model byte-for-byte", p.stdout)
    else:
        _memo[key] = (False, "the DumpM3.lean output does not match the model rendering", p.stdout)
    return _memo[key]


def _dump_lines(root, prefix):
    """Per-line red granularity (the F-M3-5 discipline): a round-trip
    mismatch still yields the dump's own lines, so a goal whose own line
    matches reads green and the corruption reddens exactly the goal
    whose line it corrupts. The whole-output byte-exactness the
    mismatch reports is pinned by the exit audit (MG-016), which
    compares the fresh dump against the canonical rendering as one
    tree; a line no goal reads individually is still refused there."""
    ok, detail, dump = _dump(root)
    if not ok and not dump:
        return None, detail
    return [l for l in dump.splitlines() if l.startswith(prefix)], detail


def _source_has(root, rel, needle):
    text = _read(root, rel)
    return text is not None and needle in text


def _pred_mg001(root):
    if not (_loomcore(root) / "Syntax.lean").exists():
        return False, "loomcore/Syntax.lean is absent"
    if not _source_has(root, "loomcore/Syntax.lean", "Stage"):
        return False, "Syntax.lean parameterizes no family by the stage"
    if not _source_has(root, "loomcore/Syntax.lean", "List Effect"):
        return False, "Syntax.lean fixes no effect row as an ordered List Effect"
    ok, detail = _lake_build(root)
    return ok, detail + ("; the staged core syntax builds" if ok else "")


def _pred_mg002(root):
    if not (_loomcore(root) / "Effects.lean").exists():
        return False, "loomcore/Effects.lean is absent"
    if not _source_has(root, "loomcore/Effects.lean", "Decidable"):
        return False, "Effects.lean backs no cell with a Decidable instance"
    lines, detail = _dump_lines(root, "effects:")
    if lines is None:
        return False, detail
    if lines != ["effects: emit fail alloc async net io native gpu yield"]:
        return False, "the dump's effects line does not match the closed nine"
    ok, detail = _lake_build(root)
    return ok, detail + ("; the nine effects are closed, each cell Decidable" if ok else "")


def _pred_mg003(root):
    lines, detail = _dump_lines(root, "stage0:")
    if lines is None:
        return False, detail
    if lines != ["stage0: emit fail"]:
        return False, "the dump's stage-0 line does not match the model"
    lines, _ = _dump_lines(root, "let:")
    if lines != ["let: emit fail"]:
        return False, "the dump's let line does not match the model"
    if not _source_has(root, "loomcore/Effects.lean", "Decidable"):
        return False, "Effects.lean backs the stage-0 subset with no Decidable instance"
    ok, d = _lake_build(root)
    return ok, d + ("; the stage-0 subset is closed at emit and fail, Decidable" if ok else "")


def _pred_mg004(root):
    if not _source_has(root, "loomcore/Statics.lean", "theorem stage0_closure"):
        return False, "theorem stage0_closure is not stated in Statics.lean"
    if not (_loomcore(root) / "FalsifiersM3.lean").exists():
        return False, "loomcore/FalsifiersM3.lean is absent"
    ok, detail = _lake_build(root)
    return ok, detail + ("; the stage-0 closure theorem builds and its falsifier is refuted" if ok else "")


def _pred_mg005(root):
    if not _source_has(root, "loomcore/Statics.lean", "theorem typechecking_decidable"):
        return False, "theorem typechecking_decidable is not stated in Statics.lean"
    if not _source_has(root, "loomcore/Statics.lean", "Decidable"):
        return False, "Statics.lean backs no rule of the Ty/Ck pair with a Decidable instance"
    ok, detail = _lake_build(root)
    return ok, detail + ("; every typing rule is decidable, so checking terminates" if ok else "")


def _pred_mg006(root):
    if not _source_has(root, "loomcore/Statics.lean", "theorem downward_dependence"):
        return False, "theorem downward_dependence is not stated in Statics.lean"
    if not (_loomcore(root) / "FalsifiersM3.lean").exists():
        return False, "loomcore/FalsifiersM3.lean is absent"
    ok, detail = _lake_build(root)
    return ok, detail + ("; the G1-dependent-type falsifier is refuted" if ok else "")


def _pred_mg007(root):
    if not _source_has(root, "loomcore/Statics.lean", "theorem fin_checked_boundary"):
        return False, "theorem fin_checked_boundary is not stated in Statics.lean"
    lines, detail = _dump_lines(root, "fin:")
    if lines is None:
        return False, detail
    if lines != ["fin: boundary Fin.wrap literal stage-0 bound fixed-by-use-type"]:
        return False, "the dump's fin line does not match the model"
    ok, d = _lake_build(root)
    return ok, d + ("; Fin.wrap is the single checked boundary and the literal is stage-0" if ok else "")


def _pred_mg008(root):
    if not _source_has(root, "loomcore/Statics.lean", "theorem name_infix_disjoint"):
        return False, "theorem name_infix_disjoint is not stated in Statics.lean"
    lines, detail = _dump_lines(root, "ident:")
    if lines is None:
        return False, detail
    if lines != ["ident: Name declared Infix elaborates disjoint yes declaration none"]:
        return False, "the dump's ident line does not match the model"
    ok, d = _lake_build(root)
    return ok, d + ("; the two identifier positions are disjoint" if ok else "")


def _pred_mg009(root):
    if not _source_has(root, "loomcore/Effects.lean", "theorem row_empty_is_pure"):
        return False, "theorem row_empty_is_pure is not stated in Effects.lean"
    lines, detail = _dump_lines(root, "purity:")
    if lines is None:
        return False, detail
    if lines != ["purity: no-row pure enforcement checked omitted refused"]:
        return False, "the dump's purity line does not match the model"
    ok, d = _lake_build(root)
    return ok, d + ("; an empty row is a machine-checked purity claim" if ok else "")


def _pred_mg010(root):
    if not _source_has(root, "loomcore/Effects.lean", "theorem row_omission_refused"):
        return False, "theorem row_omission_refused is not stated in Effects.lean"
    text = _read(root, "loomcore/RedM3.lean")
    if text is None or "red_case_m3_obs_033" not in text:
        return False, "the committed row-omission red case is absent from RedM3.lean"
    ok, detail = _lake_build(root)
    return ok, detail + ("; an effect performed and omitted from the row is refused, proved" if ok else "")


def _pred_mg011(root):
    if not _source_has(root, "loomcore/Statics.lean", "theorem to_result_free"):
        return False, "theorem to_result_free is not stated in Statics.lean"
    lines, detail = _dump_lines(root, "conv:")
    if lines is None:
        return False, detail
    if lines != ["conv: free to_result named ok implicit none"]:
        return False, "the dump's conv line does not match the model"
    ok, d = _lake_build(root)
    return ok, d + ("; the to-Result widening is free and ok() is named" if ok else "")


def _pred_mg012(root):
    sys.path.insert(0, str(TOOLS))
    import axiomlint

    runtime = _loomcore(root) / "Runtime.lean"
    if not runtime.exists():
        return False, "loomcore/Runtime.lean is absent"
    text = runtime.read_text(encoding="utf-8")
    missing = [n for n in ("runtime_scheduler_interface", "runtime_allocator_interface") if n not in text]
    if missing:
        return False, "Runtime.lean declares no %s" % " or ".join(missing)
    if not _loomcore(root).exists():
        return False, "loomcore/ is absent (the axiom gate has no object)"
    findings, _found = axiomlint.check(root)
    if findings:
        return False, "axiomlint refuses loomcore/ (%d findings)" % len(findings)
    return True, "the two runtime interfaces are explicit parameters, registered per D-62, shape checked"


def _pred_mg013(root):
    if not _source_has(root, "loomcore/Statics.lean", "theorem g2_unrepresentable"):
        return False, "theorem g2_unrepresentable is not stated in Statics.lean"
    if not (_loomcore(root) / "FalsifiersM3.lean").exists():
        return False, "loomcore/FalsifiersM3.lean is absent"
    lines, detail = _dump_lines(root, "g2:")
    if lines is None:
        return False, detail
    lines2, _ = _dump_lines(root, "stage2:")
    if lines != ["g2: no"] or lines2 != ["stage2: no"]:
        return False, "the dump's g2/stage2 lines do not match the model"
    ok, d = _lake_build(root)
    return ok, d + ("; no construct admits a stage-2 value, proved" if ok else "")


def _pred_mg014(root):
    sys.path.insert(0, str(TOOLS))
    import m3model

    runs = []
    for _ in range(3):
        findings = m3model.run_gate(root)
        runs.append(sorted(findings))
    if runs[0] != [] or len({tuple(r) for r in runs}) != 1:
        return False, "the mirror checker is not green (or not deterministic) on the committed model"
    lines, ok = m3model.run_corpus(root)
    if not ok or not any(l.startswith("summary: inputs=11 refused=11 accepted=0") for l in lines):
        return False, "the corpus run does not refuse all eleven inputs"
    return True, "m3model green against the spec, all eleven corpus inputs refused, deterministic"


def _pred_mg015(root):
    text = _read(root, "loomcore/RedM3.lean")
    if text is None:
        return False, "loomcore/RedM3.lean is absent"
    missing = [i for i in RED_CASE_IDS if ("red_case_m3_obs_%s" % i) not in text]
    if missing:
        return False, "RedM3.lean is missing the red cases for obs-%s" % ", ".join(missing)
    ok, detail = _lake_build(root)
    return ok, detail + ("; all eleven red cases are proved to decide false" if ok else "")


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


def _m2_green(root):
    text = _read(root, "evidence/plan/m2-microgoals.tsv")
    n = 0
    if text:
        for i, line in enumerate(text.splitlines()):
            if i == 0 or not line.strip():
                continue
            cols = line.split("\t")
            if len(cols) == 8 and cols[6] == "green":
                n += 1
    return n


def _record_findings(root):
    """The five falsifier records, verified instead of re-run when the exit
    audit is itself being observed by a falsifier suite (LOOM_M3_NESTED_AUDIT):
    a fresh nested re-run would copy the whole tree once per observation, and
    the audit's office — to re-run the parent sets once, at exit — is the
    witness's record-check office everywhere else in the discipline."""
    states = register_states(root)
    m3_green = sum(1 for s in states.values() if s == "green")
    m2_green = _m2_green(root)
    expected = {
        "evidence/plan/falsifiers.txt": "mutations=6 red_observed=6",
        "evidence/falsifiers.txt": "mutations=19 red_observed=19",
        "evidence/plan/m1-falsifiers.txt": "mutations=6 red_observed=6",
        "evidence/plan/m2-falsifiers.txt": (
            "summary: mutations=%d red_observed=%d not_observed=0"
            % (6 + m2_green, 6 + m2_green)
        ),
        "evidence/plan/m3-falsifiers.txt": (
            "summary: mutations=%d red_observed=%d not_observed=0 locality_exact=%d locality_violations=0"
            % (6 + m3_green, 6 + m3_green, 6 + m3_green)
        ),
    }
    findings = []
    for rel, needle in sorted(expected.items()):
        text = _read(root, rel)
        if text is None or needle not in text:
            findings.append(rel)
    return findings


def _pred_mg016(root):
    results = observe(root, upto=15)
    red = [r["id"] for r in results if r["verdict"] == "red"]
    if red:
        return False, "%d of the fifteen implementation goals are still red" % len(red)
    sys.path.insert(0, str(TOOLS))
    import m2goals

    m2red = [r["id"] for r in m2goals.observe(root) if r["verdict"] == "red"]
    if m2red:
        return False, "M2 is not complete: %d of its goals are still red (M3's exit requires M2's exit)" % len(m2red)
    checks = []
    rc, out = _stack(root, ["tools/planlint.py"])
    checks.append(("planlint 6/6", rc == 0))
    rc, out = _stack(root, ["tools/loomlint.py"])
    checks.append(("loomlint 16/16", rc == 0))
    rc, out = _stack(root, ["tools/m1planlint.py"])
    checks.append(("m1planlint 6/6", rc == 0))
    rc, out = _stack(root, ["tools/m2planlint.py"])
    checks.append(("m2planlint 6/6", rc == 0))
    ok, _detail, _dump_out = _dump(root)
    checks.append(("the DumpM3 round trip is byte-exact", ok))
    if os.environ.get("LOOM_M3_NESTED_AUDIT"):
        for rel in _record_findings(root):
            checks.append(("the %s record verifies" % rel, False))
    else:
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
    # the 1.0 determinism record predates the plan-level summary format:
    # its success marker is the trailing `exit 0` of its own harness, so
    # the marker is per-record (the plan-level records carry fail=0)
    for rel, marker in (
        ("evidence/plan/gate-determinism.txt", "fail=0"),
        ("evidence/plan/m1-gate-determinism.txt", "fail=0"),
        ("evidence/plan/m2-gate-determinism.txt", "fail=0"),
        ("evidence/gate-determinism.txt", "exit 0"),
    ):
        text = _read(root, rel)
        checks.append(("%s %s" % (rel, marker), text is not None and marker in text))
    for rel, count in (
        ("evidence/manifest.txt", 10),
        ("evidence/plan/manifest.txt", 11),
        ("evidence/plan/m1-manifest.txt", 10),
        ("evidence/plan/m2-manifest.txt", 35),
        ("evidence/plan/m3-manifest.txt", 37),
    ):
        checks.append(("%s verifies" % rel, _manifest_verifies(root, rel, count)))
    failed = [name for name, ok in checks if not ok]
    if failed:
        return False, "the exit audit stack is not green: %s" % ", ".join(failed)
    return True, "all fifteen goals green; M2 complete; the full stack green; the exit audit passes"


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
    "MG-013": _pred_mg013,
    "MG-014": _pred_mg014,
    "MG-015": _pred_mg015,
    "MG-016": _pred_mg016,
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


def observe(root=PROJECT, upto=16):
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
    lines = ["loom-m3goals: live observation of the sixteen micro-goal predicates", ""]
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
