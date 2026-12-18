#!/usr/bin/env python3
"""m8goals: the live predicate runner of the M8 plan.

Runs every micro-goal's green predicate and records what it observes now.
The register's `state` column is a live claim: this tool's observation must
match it in both directions, on every gate run, until M8 turns each row
green. Red observations are the TDD red — committed predicates failing on
the absent implementation — and are the plan's own claim, not history.

Deterministic: fixed detail strings, sorted goals, no clock, no randomness;
two runs produce byte-identical output. Writes evidence/plan/m8-goals.txt.
"""
from __future__ import annotations

import hashlib
import re
import subprocess
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
TOOLS = PROJECT / "tools"
GOALS = "evidence/plan/m8-microgoals.tsv"
EVIDENCE = "evidence/plan/m8-goals.txt"
RED_CASE_IDS = ("015", "040", "042")
GOAL_IDS = ["MG-%03d" % n for n in range(1, 17)]
LAKE_TIMEOUT = 300

SLOT_LINE = (
    "slot: key signature two-fills one-key-defect resolution level-B binding level-E unfilled "
    "link-time-error-names-slot filler stage-0-only cache-key fill-change-own-key"
)
INIT_LINE = "init: runs once-before-main emit refused epoch process failure aborts-names-initializer"
GATES_LINE = (
    "gates: closure g0-g7 count eight ninth none fields four-fields decidable named-refusal-check "
    "send-sync not-a-gate levels g0-A g1-E g2-A g3-B g4-A g5-C g6-C g7-E"
)
CAPS_LINE = (
    "caps: bijection list-equals-cap-sections gate exactly-one two-totals two-rules-never-one "
    "count eight"
)
CONVERSIONS_LINE = "conversions: registry shell-paths-registered count nine limit registered-not-correct"
BOUNDARY_LINE = (
    "boundary: slot-fill-office gates-file-level-E init-office ledger-names-Init-lean "
    "bijections-owner M1-rows-stay"
)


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
    """The DumpM8.lean round trip: the Lean dump must print, byte-for-byte,
    the canonical rendering tools/m8model.py --dump prints."""
    key = str(Path(root).resolve())
    if key in _memo:
        return _memo[key]
    build_ok, detail = _lake_build(root)
    if not build_ok:
        _memo[key] = (False, detail, "")
        return _memo[key]
    try:
        p = subprocess.run(
            ["lake", "env", "lean", "DumpM8.lean"],
            cwd=str(_loomcore(root)), capture_output=True, text=True, timeout=LAKE_TIMEOUT,
        )
        ok = p.returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired):
        ok = False
    if not ok:
        _memo[key] = (False, "the DumpM8.lean round trip failed to run", "")
        return _memo[key]
    sys.path.insert(0, str(TOOLS))
    text = _read(root, "evidence/plan/m8-model.tsv")
    import importlib.util

    spec = importlib.util.spec_from_file_location("m8model_dump", TOOLS / "m8model.py")
    m8model = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m8model)
    expected = m8model.render_dump(m8model.load_model(text))
    if p.stdout == expected:
        _memo[key] = (True, "the DumpM8.lean output matches the model byte-for-byte", p.stdout)
    else:
        _memo[key] = (False, "the DumpM8.lean output does not match the model rendering", p.stdout)
    return _memo[key]


def _dump_lines(root, prefixes):
    ok, detail, dump = _dump(root)
    if not ok:
        return None, detail
    return [l for l in dump.splitlines() if l.split(":")[0] in prefixes], detail


def _source_has(root, rel, needle):
    text = _read(root, rel)
    return text is not None and needle in text


def _declared(root, rel, name, kinds=("def", "theorem")):
    """F-M8-9's repair: a declaration is a line-anchored statement, not a
    substring — a comment carrying the theorem's name satisfies nothing,
    and a doc comment mentioning gate_check is not a second semantics.
    The needle must appear as `kind name` at a declaration position; the
    one-gates-law's spread scan reads only non-comment lines."""
    text = _read(root, rel)
    if text is None:
        return False
    return re.search(
        r"^\s*(?:private\s+)?(?:%s)\s+%s\b" % ("|".join(kinds), re.escape(name)),
        text,
        re.M,
    ) is not None


def _live_has(root, rel, needle):
    """True when a non-comment line carries the needle (the one-gates-law's
    spread arm): a `-- gate_check` doc mention in a sibling file is prose,
    not a second semantics, and may not redden a legitimate implementation."""
    text = _read(root, rel)
    if text is None:
        return False
    return any(
        needle in line for line in text.splitlines() if not line.strip().startswith("--")
    )


def _pred_mg001(root):
    if not (_loomcore(root) / "Gates.lean").exists():
        return False, "loomcore/Gates.lean is absent"
    if not _source_has(root, "loomcore/Gates.lean", "Decidable"):
        return False, "Gates.lean states the eight gate checks with no Decidable instance"
    lines, detail = _dump_lines(root, {"gates"})
    if lines is None:
        return False, detail
    if lines != [GATES_LINE]:
        return False, "the dump's gates line does not match the model"
    ok, detail = _lake_build(root)
    return ok, detail + ("; the eight trust gates are eight decidable checks, closed at g0..g7" if ok else "")


def _pred_mg002(root):
    if not _declared(root, "loomcore/Gates.lean", "gates_refuse_their_named_object", ("theorem",)):
        return False, "theorem gates_refuse_their_named_object is not stated in Gates.lean"
    if not _declared(root, "loomcore/RedM8.lean", "red_case_m8_obs_042"):
        return False, "the committed ninth-gate red case is absent from RedM8.lean"
    ok, detail = _lake_build(root)
    return ok, detail + ("; each gate refuses its named object and the refusal message names it, and the red case is committed" if ok else "")


def _pred_mg003(root):
    text = _read(root, "loomcore/Gates.lean")
    if text is None:
        return False, "loomcore/Gates.lean is absent"
    for needle in ("gates_closed_at_eight", "send_sync_is_not_a_gate"):
        if not _declared(root, "loomcore/Gates.lean", needle, ("theorem",)):
            return False, "theorem %s is not stated in Gates.lean" % needle
    ok, detail = _lake_build(root)
    return ok, detail + ("; the gate identifiers are closed at g0..g7, a ninth gate does not exist, and Send/Sync is no gate" if ok else "")


def _pred_mg004(root):
    sys.path.insert(0, str(TOOLS))
    import axiomlint

    lc = _loomcore(root)
    gates = lc / "Gates.lean"
    init = lc / "Init.lean"
    if not gates.exists():
        return False, "loomcore/Gates.lean is absent"
    if not init.exists():
        return False, "loomcore/Init.lean is absent"
    if not _live_has(root, "loomcore/Gates.lean", "Decidable"):
        return False, "Gates.lean states no Decidable instance"
    if not _live_has(root, "loomcore/Init.lean", "Decidable"):
        return False, "Init.lean states no Decidable instance"
    if not _live_has(root, "loomcore/Gates.lean", "gate_check"):
        return False, "Gates.lean states no gate check relation (the one-gates-law has no object)"
    for p in sorted(lc.glob("*.lean")):
        if p.name == "Gates.lean":
            continue
        if _live_has(root, "loomcore/%s" % p.name, "gate_check"):
            return False, "a second gates semantics exists: %s states a gate check relation (the one-gates-law)" % p.name
    findings, _found = axiomlint.check(root)
    if findings:
        return False, "axiomlint refuses loomcore/ (%d findings)" % len(findings)
    return True, "the two M8 artifacts exist, declare no unregistered axiom, and the one-gates-law holds"


def _pred_mg005(root):
    if not _declared(root, "loomcore/Gates.lean", "signature_is_the_key", ("theorem",)):
        return False, "theorem signature_is_the_key is not stated in Gates.lean"
    lines, detail = _dump_lines(root, {"slot"})
    if lines is None:
        return False, detail
    if lines != [SLOT_LINE]:
        return False, "the dump's slot line does not match the model"
    ok, d = _lake_build(root)
    return ok, d + ("; the key of a filled slot is the signature and never the fill" if ok else "")


def _pred_mg006(root):
    if not _declared(root, "loomcore/Gates.lean", "slot_fill_binds_at_level_E", ("theorem",)):
        return False, "theorem slot_fill_binds_at_level_E is not stated in Gates.lean"
    if not _declared(root, "loomcore/RedM8.lean", "red_case_m8_obs_015"):
        return False, "the committed two-fills red case is absent from RedM8.lean"
    ok, detail = _lake_build(root)
    return ok, detail + ("; the fill is bound at level E, and the two-fills red case is committed" if ok else "")


def _pred_mg007(root):
    if not _declared(root, "loomcore/Gates.lean", "filler_downward_dependence", ("theorem",)):
        return False, "theorem filler_downward_dependence is not stated in Gates.lean"
    ok, detail = _lake_build(root)
    return ok, detail + ("; a filler depends on stage-0 values and on no stage-1 value" if ok else "")


def _pred_mg008(root):
    if not _declared(root, "loomcore/Gates.lean", "fill_change_changes_own_cache_key", ("theorem",)):
        return False, "theorem fill_change_changes_own_cache_key is not stated in Gates.lean"
    ok, detail = _lake_build(root)
    return ok, detail + ("; a fill change changes the fill's cache key and never the key of a use" if ok else "")


def _pred_mg009(root):
    text = _read(root, "loomcore/Init.lean")
    if text is None:
        return False, "loomcore/Init.lean is absent"
    for needle in ("initializer_runs_once_before_main", "initializer_may_not_emit"):
        if not _declared(root, "loomcore/Init.lean", needle, ("theorem",)):
            return False, "theorem %s is not stated in Init.lean" % needle
    if not _declared(root, "loomcore/RedM8.lean", "red_case_m8_obs_040"):
        return False, "the committed emitting-initializer red case is absent from RedM8.lean"
    lines, detail = _dump_lines(root, {"init"})
    if lines is None:
        return False, detail
    if lines != [INIT_LINE]:
        return False, "the dump's init line does not match the model"
    ok, d = _lake_build(root)
    return ok, d + ("; an initializer runs once before main and may not emit, and the red case is committed" if ok else "")


def _pred_mg010(root):
    if not _declared(root, "loomcore/Init.lean", "failing_initializer_aborts_named", ("theorem",)):
        return False, "theorem failing_initializer_aborts_named is not stated in Init.lean"
    ok, detail = _lake_build(root)
    return ok, detail + ("; a failing initializer aborts start before main and the abort names the initializer" if ok else "")


def _pred_mg011(root):
    if _read(root, "loomcore/RedM8.lean") is None:
        return False, "loomcore/RedM8.lean is absent"
    missing = [i for i in RED_CASE_IDS if not _declared(root, "loomcore/RedM8.lean", "red_case_m8_obs_%s" % i)]
    if missing:
        return False, "RedM8.lean is missing the red cases for obs-%s" % ", ".join(missing)
    if not (_loomcore(root) / "FalsifiersM8.lean").exists():
        return False, "loomcore/FalsifiersM8.lean is absent"
    ok, detail = _lake_build(root)
    return ok, detail + ("; all three red cases are proved to decide false, and the theorem falsifiers are refuted" if ok else "")


def _pred_mg012(root):
    if not _declared(root, "loomcore/Gates.lean", "caps_bijection_rederived", ("theorem",)):
        return False, "theorem caps_bijection_rederived is not stated in Gates.lean"
    lines, detail = _dump_lines(root, {"caps"})
    if lines is None:
        return False, detail
    if lines != [CAPS_LINE]:
        return False, "the dump's caps line does not match the model"
    ok, d = _lake_build(root)
    return ok, d + ("; the capability list and the cap sections are a bijection, re-derived mechanically" if ok else "")


def _pred_mg013(root):
    if not _declared(root, "loomcore/Gates.lean", "shell_paths_registered", ("theorem",)):
        return False, "theorem shell_paths_registered is not stated in Gates.lean"
    lines, detail = _dump_lines(root, {"conversions"})
    if lines is None:
        return False, detail
    if lines != [CONVERSIONS_LINE]:
        return False, "the dump's conversions line does not match the model"
    ok, d = _lake_build(root)
    return ok, d + ("; every shell capability path crosses a registered named conversion, re-derived mechanically" if ok else "")


def _pred_mg014(root):
    if not _declared(root, "loomcore/Gates.lean", "caps_cross_exactly_one_gate", ("theorem",)):
        return False, "theorem caps_cross_exactly_one_gate is not stated in Gates.lean"
    ok, detail = _lake_build(root)
    return ok, detail + ("; each capability crosses exactly one gate, and the two totals are checked by two rules and never by one" if ok else "")


def _pred_mg015(root):
    sys.path.insert(0, str(TOOLS))
    import importlib.util

    spec = importlib.util.spec_from_file_location("m8model_goals", TOOLS / "m8model.py")
    m8model = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m8model)

    runs = []
    for _ in range(3):
        findings = m8model.run_gate(root)
        runs.append(sorted(findings))
    if runs[0] != [] or len({tuple(r) for r in runs}) != 1:
        return False, "the mirror checker is not green (or not deterministic) on the committed model"
    lines, ok = m8model.run_corpus(root)
    if not ok or not any(l.startswith("summary: inputs=3 refused=3 accepted=0") for l in lines):
        return False, "the corpus run does not refuse all three inputs"
    return True, "m8model green against the spec's 2.7, 6.15, 8.1, 8.2 and 8.11, all three corpus inputs refused, the bijections re-derived, deterministic"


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
    M8 exit audit may trust it (F-M6-6's repair, inherited)."""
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


def _m7_register_all_green(root):
    """F-M8-4's hardened gate (the F-M7-4/F-M7-6 repair, inherited and
    extended to M7): the exit audit's M7 gate demands M7's committed
    register — well-formed, all green, its ids unique, MG-shaped and
    contiguous from MG-001, and *exactly the ids M7's own goal runner
    declares* — not merely a goal runner that observes green. A stub
    runner with no register, a register with a red or malformed row, a
    fabricated one-row register, or a runner that declares no predicates
    at all refuses the gate."""
    text = _read(root, "evidence/plan/m7-microgoals.tsv")
    if text is None:
        return False, (
            "M7's register (evidence/plan/m7-microgoals.tsv) is absent, and M8's exit requires M7's exit "
            "(the 1.1 plan's total dependency order)"
        )
    ids = []
    for i, line in enumerate(text.splitlines()):
        if i == 0 or not line.strip():
            continue
        cols = line.split("\t")
        if len(cols) != 8 or cols[6] != "green":
            gid = cols[0] if cols else "?"
            return False, "M7's register is malformed or carries a non-green row (%s)" % gid
        if not re.match(r"^MG-\d{3}$", cols[0]):
            return False, "M7's register id %r is not MG-nnn (the shape demand)" % cols[0]
        if cols[0] in ids:
            return False, "M7's register carries a duplicate row (%s)" % cols[0]
        ids.append(cols[0])
    if not ids:
        return False, "M7's register carries no micro-goal rows"
    if ids != ["MG-%03d" % n for n in range(1, len(ids) + 1)]:
        return False, "M7's register ids are not contiguous MG-001..MG-%03d (the shape demand)" % len(ids)
    import importlib.util

    path = Path(root) / "tools/m7goals.py"
    if not path.exists():
        return False, "M7's goal runner is absent, and M8's exit requires M7's exit (the total dependency order)"
    spec = importlib.util.spec_from_file_location("m7goals_regcheck_%d" % abs(hash(str(path))), path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    predicates = getattr(mod, "PREDICATES", None)
    if not predicates:
        return False, "M7's goal runner declares no PREDICATES (a stub runner cannot carry M7's exit)"
    if set(predicates) != set(ids):
        return False, (
            "M7's register ids and M7's goal runner's predicate ids disagree (the predicate-set demand)"
        )
    return True, "M7's register is well-formed, all green, and exactly the goals M7's own runner declares"


def _pred_mg016(root):
    results = observe(root, upto=15)
    red = [r["id"] for r in results if r["verdict"] == "red"]
    if red:
        return False, "%d of the fifteen implementation goals are still red" % len(red)
    if not (Path(root) / "tools/m7goals.py").exists():
        return False, (
            "M7's goal runner is absent, and M8's exit requires M7's exit "
            "(the 1.1 plan's total dependency order)"
        )
    ok, detail = _m7_register_all_green(root)
    if not ok:
        return False, detail
    sys.path.insert(0, str(TOOLS))
    import m7goals

    m7red = [r["id"] for r in m7goals.observe(root) if r["verdict"] == "red"]
    if m7red:
        return False, "M7 is not complete: %d of its goals are still red (M8's exit requires M7's exit)" % len(m7red)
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
    rc, out = _stack(root, ["tools/m7planlint.py"])
    checks.append(("m7planlint green", rc == 0))
    rc, out = _stack(root, ["tools/plan_falsify.py"])
    checks.append(("plan falsifier 6/6", rc == 0 and "mutations=6 red_observed=6" in out))
    rc, out = _stack(root, ["tools/falsify.py"])
    checks.append(("1.0 falsifier 19/19", rc == 0 and "mutations=19 red_observed=19" in out))
    rc, out = _stack(root, ["tools/m1plan_falsify.py"])
    checks.append(("m1 falsifier 6/6", rc == 0 and "mutations=6 red_observed=6" in out))
    for m in ("m2", "m3", "m4", "m5", "m6", "m7"):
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
        "evidence/plan/m7-gate-determinism.txt",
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
        ("evidence/plan/m8-manifest.txt", 22),
    ):
        checks.append(("%s verifies" % rel, _manifest_verifies(root, rel, count)))
    failed = [name for name, ok in checks if not ok]
    if failed:
        return False, "the exit audit stack is not green: %s" % ", ".join(failed)
    return True, "all fifteen goals green; M7 complete; the full stack green; the exit audit passes"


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
    lines = ["loom-m8goals: live observation of the sixteen micro-goal predicates", ""]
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
