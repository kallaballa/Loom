#!/usr/bin/env python3
"""m6goals: the live predicate runner of the M6 plan.

Runs every micro-goal's green predicate and records what it observes now.
The register's `state` column is a live claim: this tool's observation must
match it in both directions, on every gate run, until M6 turns each row
green. Red observations are the TDD red — committed predicates failing on
the absent implementation — and are the plan's own claim, not history.

Deterministic: fixed detail strings, sorted goals, no clock, no randomness;
two runs produce byte-identical output. Writes evidence/plan/m6-goals.txt.
"""
from __future__ import annotations

import hashlib
import subprocess
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
TOOLS = PROJECT / "tools"
GOALS = "evidence/plan/m6-microgoals.tsv"
EVIDENCE = "evidence/plan/m6-goals.txt"
RED_CASE_IDS = ("037", "038", "039")
GOAL_IDS = ["MG-%03d" % n for n in range(1, 13)]
LAKE_TIMEOUT = 300

INT_LINE = (
    "int: width target-fact width-choice none overflow fail-Overflow overflow-kind row-fact-not-panic "
    "stage0-overflow decided-at-G0 unsigned-story none"
)
WRAPPING_LINE = (
    "wrapping: operators none surface add_wrapping-sub_wrapping-mul_wrapping spelling visible-typed-call "
    "registration conversions-registry"
)
SENDSYNC_LINE = (
    "sendsync: kind ordinary-classes level B check typechecker-against-signature gate none "
    "region not-a-thread-boundary"
)
CHECKER_LINE = (
    "checker: artifact Statics-executed deterministic yes fence-corpus green mutation-corpus red "
    "refusal-corpus red"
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
    """The DumpM6.lean round trip: the Lean dump must print, byte-for-byte,
    the canonical rendering tools/m6model.py --dump prints."""
    key = str(Path(root).resolve())
    if key in _memo:
        return _memo[key]
    build_ok, detail = _lake_build(root)
    if not build_ok:
        _memo[key] = (False, detail, "")
        return _memo[key]
    try:
        p = subprocess.run(
            ["lake", "env", "lean", "DumpM6.lean"],
            cwd=str(_loomcore(root)), capture_output=True, text=True, timeout=LAKE_TIMEOUT,
        )
        ok = p.returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired):
        ok = False
    if not ok:
        _memo[key] = (False, "the DumpM6.lean round trip failed to run", "")
        return _memo[key]
    sys.path.insert(0, str(TOOLS))
    import m6model

    text = _read(root, "evidence/plan/m6-model.tsv")
    expected = m6model.render_dump(m6model.load_model(text))
    if p.stdout == expected:
        _memo[key] = (True, "the DumpM6.lean output matches the model byte-for-byte", p.stdout)
    else:
        _memo[key] = (False, "the DumpM6.lean output does not match the model rendering", p.stdout)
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
    if not (_loomcore(root) / "IntLaw.lean").exists():
        return False, "loomcore/IntLaw.lean is absent"
    if not _source_has(root, "loomcore/IntLaw.lean", "Decidable"):
        return False, "IntLaw.lean states the overflow boundary with no Decidable instance"
    lines, detail = _dump_lines(root, "int:")
    if lines is None:
        return False, detail
    if lines != [INT_LINE]:
        return False, "the dump's int line does not match the model"
    ok, detail = _lake_build(root)
    return ok, detail + ("; the Int overflow boundary is a decidable, deterministic check" if ok else "")


def _pred_mg002(root):
    if not _source_has(root, "loomcore/IntLaw.lean", "theorem int_overflow_checked"):
        return False, "theorem int_overflow_checked is not stated in IntLaw.lean"
    if not (_loomcore(root) / "FalsifiersM6.lean").exists():
        return False, "loomcore/FalsifiersM6.lean is absent"
    ok, detail = _lake_build(root)
    return ok, detail + ("; overflow raises fail(Overflow) for every width, and its falsifier is refuted" if ok else "")


def _pred_mg003(root):
    if not _source_has(root, "loomcore/IntLaw.lean", "theorem no_operator_wraps"):
        return False, "theorem no_operator_wraps is not stated in IntLaw.lean"
    text = _read(root, "loomcore/RedM6.lean")
    if text is None or "red_case_m6_obs_038" not in text:
        return False, "the committed wrapping red case is absent from RedM6.lean"
    ok, detail = _lake_build(root)
    return ok, detail + ("; no operator wraps, and the wrapping-operator red case is committed" if ok else "")


def _pred_mg004(root):
    sys.path.insert(0, str(TOOLS))
    import axiomlint

    intlaw = _loomcore(root) / "IntLaw.lean"
    sendsync = _loomcore(root) / "SendSync.lean"
    if not intlaw.exists():
        return False, "loomcore/IntLaw.lean is absent"
    if not sendsync.exists():
        return False, "loomcore/SendSync.lean is absent"
    if "Decidable" not in intlaw.read_text(encoding="utf-8"):
        return False, "IntLaw.lean states no Decidable instance"
    if "Decidable" not in sendsync.read_text(encoding="utf-8"):
        return False, "SendSync.lean states no Decidable instance"
    if not _loomcore(root).exists():
        return False, "loomcore/ is absent (the axiom gate has no object)"
    findings, _found = axiomlint.check(root)
    if findings:
        return False, "axiomlint refuses loomcore/ (%d findings)" % len(findings)
    return True, "the two M6 artifacts exist, declare no unregistered axiom, and the one-artifact law holds"


def _pred_mg005(root):
    if not (_loomcore(root) / "SendSync.lean").exists():
        return False, "loomcore/SendSync.lean is absent"
    if not _source_has(root, "loomcore/SendSync.lean", "Decidable"):
        return False, "SendSync.lean states the class check with no Decidable instance"
    lines, detail = _dump_lines(root, "sendsync:")
    if lines is None:
        return False, detail
    if lines != [SENDSYNC_LINE]:
        return False, "the dump's sendsync line does not match the model"
    ok, d = _lake_build(root)
    return ok, d + ("; Send/Sync are ordinary classes checked against the signature at level B" if ok else "")


def _pred_mg006(root):
    if not _source_has(root, "loomcore/SendSync.lean", "theorem sendsync_checked_at_b"):
        return False, "theorem sendsync_checked_at_b is not stated in SendSync.lean"
    text = _read(root, "loomcore/RedM6.lean")
    if text is None or "red_case_m6_obs_039" not in text:
        return False, "the committed gate-crossing red case is absent from RedM6.lean"
    ok, detail = _lake_build(root)
    return ok, detail + ("; the crossing is a typechecker fact at level B, and no gate is added for it" if ok else "")


def _pred_mg007(root):
    if not (_loomcore(root) / "Typecheck.lean").exists():
        return False, "loomcore/Typecheck.lean is absent"
    if not _source_has(root, "loomcore/Typecheck.lean", "Statics"):
        return False, "Typecheck.lean drives no Statics decidability instances"
    lines, detail = _dump_lines(root, "checker:")
    if lines is None:
        return False, detail
    if lines != [CHECKER_LINE]:
        return False, "the dump's checker line does not match the model"
    ok, d = _lake_build(root)
    return ok, d + ("; the checker is Statics.lean's instances executed, one artifact, never a fork" if ok else "")


def _pred_mg008(root):
    if not _source_has(root, "loomcore/Typecheck.lean", "theorem fence_corpus_green"):
        return False, "theorem fence_corpus_green is not stated in Typecheck.lean"
    ok, detail = _lake_build(root)
    return ok, detail + ("; all 41 fences elaborate and typecheck green" if ok else "")


def _pred_mg009(root):
    text = _read(root, "loomcore/RedM6.lean")
    if text is None:
        return False, "loomcore/RedM6.lean is absent"
    missing = [i for i in RED_CASE_IDS if ("red_case_m6_obs_%s" % i) not in text]
    if missing:
        return False, "RedM6.lean is missing the red cases for obs-%s" % ", ".join(missing)
    if not _source_has(root, "loomcore/Typecheck.lean", "theorem mutation_corpus_refused"):
        return False, "theorem mutation_corpus_refused is not stated in Typecheck.lean"
    ok, detail = _lake_build(root)
    return ok, detail + ("; all three red cases are proved to decide false, and the mutation corpus is refused" if ok else "")


def _pred_mg010(root):
    if not (_loomcore(root) / "FalsifiersM6.lean").exists():
        return False, "loomcore/FalsifiersM6.lean is absent"
    ok, detail = _lake_build(root)
    return ok, detail + ("; the five theorem falsifiers are refuted" if ok else "")


def _pred_mg011(root):
    sys.path.insert(0, str(TOOLS))
    import m6model

    runs = []
    for _ in range(3):
        findings = m6model.run_gate(root)
        runs.append(sorted(findings))
    if runs[0] != [] or len({tuple(r) for r in runs}) != 1:
        return False, "the mirror checker is not green (or not deterministic) on the committed model"
    lines, ok = m6model.run_corpus(root)
    if not ok or not any(l.startswith("summary: inputs=3 refused=3 accepted=0") for l in lines):
        return False, "the corpus run does not refuse all three inputs"
    return True, "m6model green against the spec's 6.14, 6.15, 8.1 and 8.11, all three corpus inputs refused, deterministic"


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
    shape a not-yet-delivered sibling set's manifest must hold before the
    M6 exit audit may trust it (F-M6-6's repair — no silent None-entry
    skip)."""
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


def _m5_register_all_green(root):
    """F-M6-3's repair: the exit audit's M5 gate demands M5's committed
    register — well-formed, all green — not merely a goal runner that
    observes green. A stub runner with no register, or a register with a
    red or malformed row, refuses the gate."""
    text = _read(root, "evidence/plan/m5-microgoals.tsv")
    if text is None:
        return False, (
            "M5's register (evidence/plan/m5-microgoals.tsv) is absent, and M6's exit requires M5's exit "
            "(the 1.1 plan's total dependency order)"
        )
    rows = 0
    for i, line in enumerate(text.splitlines()):
        if i == 0 or not line.strip():
            continue
        cols = line.split("\t")
        rows += 1
        if len(cols) != 8 or cols[6] != "green":
            gid = cols[0] if cols else "?"
            return False, "M5's register is malformed or carries a non-green row (%s)" % gid
    if rows == 0:
        return False, "M5's register carries no micro-goal rows"
    return True, "M5's register is well-formed and all green"


def _pred_mg012(root):
    results = observe(root, upto=11)
    red = [r["id"] for r in results if r["verdict"] == "red"]
    if red:
        return False, "%d of the eleven implementation goals are still red" % len(red)
    if not (Path(root) / "tools/m5goals.py").exists():
        return False, (
            "M5's plan is not delivered: its goal runner is absent, and M6's exit requires M5's exit "
            "(the 1.1 plan's total dependency order)"
        )
    ok, detail = _m5_register_all_green(root)
    if not ok:
        return False, detail
    sys.path.insert(0, str(TOOLS))
    import m5goals

    m5red = [r["id"] for r in m5goals.observe(root) if r["verdict"] == "red"]
    if m5red:
        return False, "M5 is not complete: %d of its goals are still red (M6's exit requires M5's exit)" % len(m5red)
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
    rc, out = _stack(root, ["tools/m5plan_falsify.py"])
    checks.append(("m5 falsifier suite green", rc == 0 and "not_observed=0" in out))
    for rel in (
        "evidence/plan/gate-determinism.txt",
        "evidence/plan/m1-gate-determinism.txt",
        "evidence/plan/m2-gate-determinism.txt",
        "evidence/plan/m3-gate-determinism.txt",
        "evidence/plan/m4-gate-determinism.txt",
        "evidence/plan/m5-gate-determinism.txt",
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
        ("evidence/plan/m6-manifest.txt", 22),
    ):
        checks.append(("%s verifies" % rel, _manifest_verifies(root, rel, count)))
    # F-M6-6's repair: a delivered M5's manifest is verified live, entry
    # by entry, whatever its length — never a silent skip.
    if (Path(root) / "evidence/plan/m5-manifest.txt").exists():
        checks.append((
            "evidence/plan/m5-manifest.txt verifies (every entry, live)",
            _manifest_entries_verify(root, "evidence/plan/m5-manifest.txt"),
        ))
    failed = [name for name, ok in checks if not ok]
    if failed:
        return False, "the exit audit stack is not green: %s" % ", ".join(failed)
    return True, "all eleven goals green; M5 complete; the full stack green; the exit audit passes"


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
    lines = ["loom-m6goals: live observation of the twelve micro-goal predicates", ""]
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
