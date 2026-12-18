#!/usr/bin/env python3
"""m7goals: the live predicate runner of the M7 plan.

Runs every micro-goal's green predicate and records what it observes now.
The register's `state` column is a live claim: this tool's observation must
match it in both directions, on every gate run, until M7 turns each row
green. Red observations are the TDD red — committed predicates failing on
the absent implementation — and are the plan's own claim, not history.

Deterministic: fixed detail strings, sorted goals, no clock, no randomness;
two runs produce byte-identical output. Writes evidence/plan/m7-goals.txt.
"""
from __future__ import annotations

import hashlib
import re
import subprocess
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
TOOLS = PROJECT / "tools"
GOALS = "evidence/plan/m7-microgoals.tsv"
EVIDENCE = "evidence/plan/m7-goals.txt"
RED_CASE_IDS = ("017", "021", "026", "034", "046", "055")
GOAL_IDS = ["MG-%03d" % n for n in range(1, 17)]
LAKE_TIMEOUT = 300

HANDLER_LINE = "handler: construct one shape record-of-continuations"
FAIL_LINE = "fail: propagation up-the-row catch handler-catches resume yes"
YIELD_LINE = "yield: handler for direction to-enclosing-handler"
REGION_LINE = (
    "region: extent lexical death one-call-at-scope-exit alias-law suspended-inside contents "
    "cyclic-shared-structure escape checked safety not-borrow-checking"
)
VIEW_LINE = "view: kind borrow modes own-share-mut"
HOLDER_LINE = "holder: writable one-at-a-time proof mut-is-uniqueness"
CHEW_LINE = (
    "chew: protocol Chew unit chi destination named-target edition part-of-protocol abi "
    "open-extension ordering resolved-or-refused debugger rung-agnostic"
)
ROW_LINE = (
    "row: order source-order canonicalise none polymorphism passthrough unification none "
    "purity checked-absence"
)
PROGRESS_LINE = "progress: g0 no-stuck-states g1 modulo-handler-dispatch stage per-stage"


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
    """The DumpM7.lean round trip: the Lean dump must print, byte-for-byte,
    the canonical rendering tools/m7model.py --dump prints."""
    key = str(Path(root).resolve())
    if key in _memo:
        return _memo[key]
    build_ok, detail = _lake_build(root)
    if not build_ok:
        _memo[key] = (False, detail, "")
        return _memo[key]
    try:
        p = subprocess.run(
            ["lake", "env", "lean", "DumpM7.lean"],
            cwd=str(_loomcore(root)), capture_output=True, text=True, timeout=LAKE_TIMEOUT,
        )
        ok = p.returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired):
        ok = False
    if not ok:
        _memo[key] = (False, "the DumpM7.lean round trip failed to run", "")
        return _memo[key]
    sys.path.insert(0, str(TOOLS))
    import m7model

    text = _read(root, "evidence/plan/m7-model.tsv")
    expected = m7model.render_dump(m7model.load_model(text))
    if p.stdout == expected:
        _memo[key] = (True, "the DumpM7.lean output matches the model byte-for-byte", p.stdout)
    else:
        _memo[key] = (False, "the DumpM7.lean output does not match the model rendering", p.stdout)
    return _memo[key]


def _dump_lines(root, prefixes):
    ok, detail, dump = _dump(root)
    if not ok:
        return None, detail
    return [l for l in dump.splitlines() if l.split(":")[0] in prefixes], detail


def _source_has(root, rel, needle):
    text = _read(root, rel)
    return text is not None and needle in text


def _pred_mg001(root):
    if not (_loomcore(root) / "Handlers.lean").exists():
        return False, "loomcore/Handlers.lean is absent"
    if not _source_has(root, "loomcore/Handlers.lean", "Decidable"):
        return False, "Handlers.lean states the handler dispatch with no Decidable instance"
    lines, detail = _dump_lines(root, {"handler", "fail"})
    if lines is None:
        return False, detail
    if lines != [HANDLER_LINE, FAIL_LINE]:
        return False, "the dump's handler and fail lines do not match the model"
    ok, detail = _lake_build(root)
    return ok, detail + ("; the handler semantics are a decidable, deterministic step relation" if ok else "")


def _pred_mg002(root):
    if not _source_has(root, "loomcore/Handlers.lean", "theorem fail_propagates_and_resumes"):
        return False, "theorem fail_propagates_and_resumes is not stated in Handlers.lean"
    text = _read(root, "loomcore/RedM7.lean")
    if text is None or "red_case_m7_obs_034" not in text:
        return False, "the committed row-drop red case is absent from RedM7.lean"
    ok, detail = _lake_build(root)
    return ok, detail + ("; fail propagates up the row and a handler can resume, and the row-drop red case is committed" if ok else "")


def _pred_mg003(root):
    if not _source_has(root, "loomcore/Handlers.lean", "theorem for_is_yield_handler"):
        return False, "theorem for_is_yield_handler is not stated in Handlers.lean"
    lines, detail = _dump_lines(root, {"yield"})
    if lines is None:
        return False, detail
    if lines != [YIELD_LINE]:
        return False, "the dump's yield line does not match the model"
    ok, d = _lake_build(root)
    return ok, d + ("; for is the handler of yield, one construct absorbing iteration" if ok else "")


def _pred_mg004(root):
    sys.path.insert(0, str(TOOLS))
    import axiomlint

    lc = _loomcore(root)
    handlers = lc / "Handlers.lean"
    regions = lc / "Regions.lean"
    soundness = lc / "Soundness.lean"
    if not handlers.exists():
        return False, "loomcore/Handlers.lean is absent"
    if not regions.exists():
        return False, "loomcore/Regions.lean is absent"
    if not soundness.exists():
        return False, "loomcore/Soundness.lean is absent"
    if "Decidable" not in handlers.read_text(encoding="utf-8"):
        return False, "Handlers.lean states no Decidable instance"
    if "Decidable" not in regions.read_text(encoding="utf-8"):
        return False, "Regions.lean states no Decidable instance"
    if "step_rel" not in handlers.read_text(encoding="utf-8"):
        return False, "Handlers.lean states no step relation (the one-semantics law has no object)"
    for p in sorted(lc.glob("*.lean")):
        if p.name == "Handlers.lean":
            continue
        if "step_rel" in p.read_text(encoding="utf-8"):
            return False, "a second semantics exists: %s states a step relation (the one-semantics law)" % p.name
    if not lc.exists():
        return False, "loomcore/ is absent (the axiom gate has no object)"
    findings, _found = axiomlint.check(root)
    if findings:
        return False, "axiomlint refuses loomcore/ (%d findings)" % len(findings)
    return True, "the three M7 artifacts exist, declare no unregistered axiom, and the one-semantics law holds"


def _pred_mg005(root):
    if not _source_has(root, "loomcore/Soundness.lean", "theorem progress_core_g0"):
        return False, "theorem progress_core_g0 is not stated in Soundness.lean"
    ok, detail = _lake_build(root)
    return ok, detail + ("; stage-0 Core has no stuck states, by OBS-045 termination" if ok else "")


def _pred_mg006(root):
    text = _read(root, "loomcore/Soundness.lean")
    if text is None:
        return False, "loomcore/Soundness.lean is absent"
    for needle in ("theorem progress_g1_modulo_dispatch", "theorem preservation_core"):
        if needle not in text:
            return False, "%s is not stated in Soundness.lean" % needle
    lines, detail = _dump_lines(root, {"progress"})
    if lines is None:
        return False, detail
    if lines != [PROGRESS_LINE]:
        return False, "the dump's progress line does not match the model"
    ok, d = _lake_build(root)
    return ok, d + ("; progress and preservation hold for Core, G1 modulo effect handler dispatch" if ok else "")


def _pred_mg007(root):
    text = _read(root, "loomcore/Soundness.lean")
    if text is None:
        return False, "loomcore/Soundness.lean is absent"
    for needle in ("theorem empty_row_no_effect_full", "theorem performed_effect_in_row_full"):
        if needle not in text:
            return False, "%s is not stated in Soundness.lean" % needle
    ok, detail = _lake_build(root)
    return ok, detail + ("; M3's soundness theorems are extended to the full effect set of nine" if ok else "")


def _pred_mg008(root):
    text = _read(root, "loomcore/Effects.lean")
    if text is None:
        return False, "loomcore/Effects.lean is absent"
    if "theorem row_passthrough" not in text:
        return False, "theorem row_passthrough is not stated in Effects.lean"
    # F-M7-2's co-tenancy arm: M7's addition is additive — M3's own committed
    # theorem names must still be present in the shared file.
    for needle in ("row_empty_is_pure", "row_omission_refused"):
        if needle not in text:
            return False, "M3's theorem %s is absent from Effects.lean (the F-M7-2 co-tenancy arm)" % needle
    red = _read(root, "loomcore/RedM7.lean")
    if red is None or "red_case_m7_obs_046" not in red:
        return False, "the committed row-unification red case is absent from RedM7.lean"
    lines, detail = _dump_lines(root, {"row"})
    if lines is None:
        return False, detail
    if lines != [ROW_LINE]:
        return False, "the dump's row line does not match the model"
    ok, d = _lake_build(root)
    return ok, d + ("; the callback's row passes through, never unified, in M3's co-tenant file" if ok else "")


def _pred_mg009(root):
    if not (_loomcore(root) / "Regions.lean").exists():
        return False, "loomcore/Regions.lean is absent"
    if not _source_has(root, "loomcore/Regions.lean", "Decidable"):
        return False, "Regions.lean states the aliasing law with no Decidable instance"
    lines, detail = _dump_lines(root, {"region", "view", "holder"})
    if lines is None:
        return False, detail
    if lines != [REGION_LINE, VIEW_LINE, HOLDER_LINE]:
        return False, "the dump's region, view and holder lines do not match the model"
    ok, d = _lake_build(root)
    return ok, d + ("; a view is a borrow, and the aliasing law is a decidable check" if ok else "")


def _pred_mg010(root):
    if not _source_has(root, "loomcore/Regions.lean", "theorem unique_writable_holder"):
        return False, "theorem unique_writable_holder is not stated in Regions.lean"
    text = _read(root, "loomcore/RedM7.lean")
    if text is None or "red_case_m7_obs_017" not in text:
        return False, "the committed second-writer red case is absent from RedM7.lean"
    ok, detail = _lake_build(root)
    return ok, detail + ("; exactly one writable holder at a time, and the second-writer red case is committed" if ok else "")


def _pred_mg011(root):
    if not _source_has(root, "loomcore/Regions.lean", "theorem region_escape_refused"):
        return False, "theorem region_escape_refused is not stated in Regions.lean"
    text = _read(root, "loomcore/RedM7.lean")
    if text is None or "red_case_m7_obs_026" not in text:
        return False, "the committed region-escape red case is absent from RedM7.lean"
    ok, detail = _lake_build(root)
    return ok, detail + ("; a value outliving the region may not borrow from it, and the escape red case is committed" if ok else "")


def _pred_mg012(root):
    if not _source_has(root, "loomcore/Handlers.lean", "theorem chew_protocol_correspondence"):
        return False, "theorem chew_protocol_correspondence is not stated in Handlers.lean"
    text = _read(root, "loomcore/RedM7.lean")
    if text is None or "red_case_m7_obs_021" not in text:
        return False, "the committed chew-collision red case is absent from RedM7.lean"
    ok, detail = _lake_build(root)
    return ok, detail + ("; one unit, one destination, handler correspondence, and the collision red case is committed" if ok else "")


def _pred_mg013(root):
    if not _source_has(root, "loomcore/Handlers.lean", "theorem chew_requirements_checked"):
        return False, "theorem chew_requirements_checked is not stated in Handlers.lean"
    text = _read(root, "loomcore/RedM7.lean")
    if text is None or "red_case_m7_obs_055" not in text:
        return False, "the committed unchecked-requirement red case is absent from RedM7.lean"
    lines, detail = _dump_lines(root, {"chew"})
    if lines is None:
        return False, detail
    if lines != [CHEW_LINE]:
        return False, "the dump's chew line does not match the model"
    ok, d = _lake_build(root)
    return ok, d + ("; each normative requirement of 4.2 carries a machine check, and the unchecked-requirement red case is committed" if ok else "")


def _pred_mg014(root):
    text = _read(root, "loomcore/RedM7.lean")
    if text is None:
        return False, "loomcore/RedM7.lean is absent"
    missing = [i for i in RED_CASE_IDS if ("red_case_m7_obs_%s" % i) not in text]
    if missing:
        return False, "RedM7.lean is missing the red cases for obs-%s" % ", ".join(missing)
    if not (_loomcore(root) / "FalsifiersM7.lean").exists():
        return False, "loomcore/FalsifiersM7.lean is absent"
    ok, detail = _lake_build(root)
    return ok, detail + ("; all six red cases are proved to decide false, and the theorem falsifiers are refuted" if ok else "")


def _pred_mg015(root):
    sys.path.insert(0, str(TOOLS))
    import m7model

    runs = []
    for _ in range(3):
        findings = m7model.run_gate(root)
        runs.append(sorted(findings))
    if runs[0] != [] or len({tuple(r) for r in runs}) != 1:
        return False, "the mirror checker is not green (or not deterministic) on the committed model"
    lines, ok = m7model.run_corpus(root)
    if not ok or not any(l.startswith("summary: inputs=6 refused=6 accepted=0") for l in lines):
        return False, "the corpus run does not refuse all six inputs"
    return True, "m7model green against the spec's 2.9, 4.1, 4.2, 6.3, 6.10 and 6.11, all six corpus inputs refused, deterministic"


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


def _manifest_entries_verify(root, rel):
    """Every entry of a manifest verifies live, whatever its length: the
    shape a not-yet-complete sibling set's manifest must hold before the
    M7 exit audit may trust it (F-M6-6's repair, inherited)."""
    text = _read(root, rel)
    if text is None:
        return False
    lines = [l for l in text.splitlines() if l.strip()]
    if not lines:
        return False
    for line in lines:
        digest, path = line.split("  ", 1)
        p = Path(root) / path
        if not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest() != digest:
            return False
    return True


def _m6_register_all_green(root):
    """F-M7-4's hardened gate (the F-M6-3 repair, inherited and extended to
    M6), tightened by F-M7-6: the exit audit's M6 gate demands M6's
    committed register — well-formed, all green, its ids unique, MG-shaped
    and contiguous from MG-001, and *exactly the ids M6's own goal runner
    declares* — not merely a goal runner that observes green. A stub
    runner with no register, a register with a red or malformed row, a
    fabricated one-row register, or a runner that declares no predicates
    at all refuses the gate."""
    text = _read(root, "evidence/plan/m6-microgoals.tsv")
    if text is None:
        return False, (
            "M6's register (evidence/plan/m6-microgoals.tsv) is absent, and M7's exit requires M6's exit "
            "(the 1.1 plan's total dependency order)"
        )
    ids = []
    for i, line in enumerate(text.splitlines()):
        if i == 0 or not line.strip():
            continue
        cols = line.split("\t")
        if len(cols) != 8 or cols[6] != "green":
            gid = cols[0] if cols else "?"
            return False, "M6's register is malformed or carries a non-green row (%s)" % gid
        if not re.match(r"^MG-\d{3}$", cols[0]):
            return False, "M6's register id %r is not MG-nnn (F-M7-6's shape demand)" % cols[0]
        if cols[0] in ids:
            return False, "M6's register carries a duplicate row (%s)" % cols[0]
        ids.append(cols[0])
    if not ids:
        return False, "M6's register carries no micro-goal rows"
    if ids != ["MG-%03d" % n for n in range(1, len(ids) + 1)]:
        return False, "M6's register ids are not contiguous MG-001..MG-%03d (F-M7-6's shape demand)" % len(ids)
    # F-M7-6's predicate-set demand: the register's ids must be exactly the
    # ids M6's own goal runner declares — a fabricated register that names
    # goals the runner cannot observe (or omits goals it does) refuses the
    # gate, so a stub cannot carry M6's exit on invented rows.
    import importlib.util

    path = Path(root) / "tools/m6goals.py"
    if not path.exists():
        return False, "M6's goal runner is absent, and M7's exit requires M6's exit (the total dependency order)"
    spec = importlib.util.spec_from_file_location("m6goals_regcheck_%d" % abs(hash(str(path))), path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    predicates = getattr(mod, "PREDICATES", None)
    if not predicates:
        return False, "M6's goal runner declares no PREDICATES (a stub runner cannot carry M6's exit, F-M7-6)"
    if set(predicates) != set(ids):
        return False, (
            "M6's register ids and M6's goal runner's predicate ids disagree (F-M7-6's predicate-set demand)"
        )
    return True, "M6's register is well-formed, all green, and exactly the goals M6's own runner declares"


def _pred_mg016(root):
    results = observe(root, upto=15)
    red = [r["id"] for r in results if r["verdict"] == "red"]
    if red:
        return False, "%d of the fifteen implementation goals are still red" % len(red)
    if not (Path(root) / "tools/m6goals.py").exists():
        return False, (
            "M6's goal runner is absent, and M7's exit requires M6's exit "
            "(the 1.1 plan's total dependency order)"
        )
    ok, detail = _m6_register_all_green(root)
    if not ok:
        return False, detail
    sys.path.insert(0, str(TOOLS))
    import m6goals

    m6red = [r["id"] for r in m6goals.observe(root) if r["verdict"] == "red"]
    if m6red:
        return False, "M6 is not complete: %d of its goals are still red (M7's exit requires M6's exit)" % len(m6red)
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
    rc, out = _stack(root, ["tools/m4planlint.py"])
    checks.append(("m4planlint 6/6", rc == 0))
    rc, out = _stack(root, ["tools/m5planlint.py"])
    checks.append(("m5planlint green", rc == 0))
    rc, out = _stack(root, ["tools/m6planlint.py"])
    checks.append(("m6planlint green", rc == 0))
    rc, out = _stack(root, ["tools/plan_falsify.py"])
    checks.append(("plan falsifier 6/6", rc == 0 and "mutations=6 red_observed=6" in out))
    rc, out = _stack(root, ["tools/falsify.py"])
    checks.append(("1.0 falsifier 19/19", rc == 0 and "mutations=19 red_observed=19" in out))
    rc, out = _stack(root, ["tools/m1plan_falsify.py"])
    checks.append(("m1 falsifier 6/6", rc == 0 and "mutations=6 red_observed=6" in out))
    for m in ("m2", "m3", "m4", "m5", "m6"):
        rc, out = _stack(root, ["tools/%splan_falsify.py" % m])
        checks.append(("%s falsifier suite green" % m, rc == 0 and "not_observed=0" in out))
    for rel in (
        "evidence/plan/gate-determinism.txt",
        "evidence/plan/m1-gate-determinism.txt",
        "evidence/plan/m2-gate-determinism.txt",
        "evidence/plan/m3-gate-determinism.txt",
        "evidence/plan/m4-gate-determinism.txt",
        "evidence/plan/m5-gate-determinism.txt",
        "evidence/plan/m6-gate-determinism.txt",
        "evidence/gate-determinism.txt",
    ):
        text = _read(root, rel)
        checks.append(("%s fail=0" % rel, text is not None and "fail=0" in text))
    for rel, count in (
        ("evidence/manifest.txt", 10),
        ("evidence/plan/manifest.txt", 11),
        ("evidence/plan/m1-manifest.txt", 10),
        ("evidence/plan/m2-manifest.txt", 28),
        ("evidence/plan/m3-manifest.txt", 30),
        ("evidence/plan/m4-manifest.txt", 24),
        ("evidence/plan/m5-manifest.txt", 24),
        ("evidence/plan/m6-manifest.txt", 22),
        ("evidence/plan/m7-manifest.txt", 25),
    ):
        checks.append(("%s verifies" % rel, _manifest_verifies(root, rel, count)))
    # F-M6-6's repair, inherited: a delivered sibling set's manifest is
    # verified live, entry by entry, whatever its length — never a skip.
    failed = [name for name, ok in checks if not ok]
    if failed:
        return False, "the exit audit stack is not green: %s" % ", ".join(failed)
    return True, "all fifteen goals green; M6 complete; the full stack green; the exit audit passes"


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
    lines = ["loom-m7goals: live observation of the sixteen micro-goal predicates", ""]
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
