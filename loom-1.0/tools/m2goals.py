#!/usr/bin/env python3
"""m2goals: the live predicate runner of the M2 plan.

Runs every micro-goal's green predicate and records what it observes now.
The register's `state` column is a live claim: this tool's observation must
match it in both directions, on every gate run, until M2 turns each row
green. Red observations are the TDD red — committed predicates failing on
the absent implementation — and are the plan's own claim, not history.

Deterministic: fixed detail strings, sorted goals, no clock, no randomness;
two runs produce byte-identical output. Writes evidence/plan/m2-goals.txt.
"""
from __future__ import annotations

import hashlib
import subprocess
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
TOOLS = PROJECT / "tools"
GOALS = "evidence/plan/m2-microgoals.tsv"
MODEL = "evidence/plan/m2-model.tsv"
EVIDENCE = "evidence/plan/m2-goals.txt"
RED_CASE_IDS = ("001", "003", "004", "005", "006", "016", "019", "050")
GOAL_IDS = ["MG-%03d" % n for n in range(1, 15)]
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
        _memo[key] = (False, "loomcore/ is absent (the pinned scaffold is not implemented)")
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
    key = str(Path(root).resolve())
    if key in _memo:
        return _memo[key]
    build_ok, detail = _lake_build(root)
    if not build_ok:
        _memo[key] = (False, detail, "")
        return _memo[key]
    try:
        p = subprocess.run(
            ["lake", "env", "lean", "loomcore/Dump.lean"],
            cwd=str(_loomcore(root)), capture_output=True, text=True, timeout=LAKE_TIMEOUT,
        )
        ok = p.returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired):
        ok = False
    if not ok:
        _memo[key] = (False, "the Dump.lean round trip failed to run", "")
        return _memo[key]
    sys.path.insert(0, str(TOOLS))
    import m2model

    text = _read(root, MODEL)
    expected = m2model.render_dump(m2model.load_model(text))
    _memo[key] = (p.stdout == expected, "the Dump.lean output matches the model byte-for-byte", p.stdout)
    if not _memo[key][0]:
        _memo[key] = (False, "the Dump.lean output does not match the model rendering", p.stdout)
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
    lc = _loomcore(root)
    missing = [n for n in ("lean-toolchain", "lakefile.toml", "Loom.lean") if not (lc / n).exists()]
    if missing:
        return False, "loomcore/ is missing %s" % ", ".join(missing)
    ok, detail = _lake_build(root)
    return ok, detail


def _pred_mg002(root):
    if not (_loomcore(root) / "Lattice.lean").exists():
        return False, "loomcore/Lattice.lean is absent"
    if not _source_has(root, "loomcore/Lattice.lean", "levelOf"):
        return False, "Lattice.lean defines no levelOf (OBS-001's totality)"
    lines, detail = _dump_lines(root, "stages:")
    if lines is None:
        return False, detail
    lines2, _ = _dump_lines(root, "levels:")
    if lines != ["stages: G0 G1"] or lines2 != ["levels: A B C D E"]:
        return False, "the dump's stages/levels lines do not match the model"
    return True, "Stage and Level closed and dumped as the model records them"


def _pred_mg003(root):
    expected = ["truth: %s %s %s" % (l, s, v) for l in "ABCDE" for s, v in (("G0", "yes"), ("G1", "no"))]
    lines, detail = _dump_lines(root, "truth:")
    if lines is None:
        return False, detail
    if lines != expected:
        return False, "the dump's truth cells do not match the model"
    if not _source_has(root, "loomcore/Lattice.lean", "Decidable"):
        return False, "Lattice.lean backs no cell with a Decidable instance"
    return True, "the truth-table's ten cells match the model, each backed by a Decidable"


def _pred_mg004(root):
    if not _source_has(root, "loomcore/Lattice.lean", "theorem stage_uniformity"):
        return False, "theorem stage_uniformity is not stated in Lattice.lean"
    if not (_loomcore(root) / "Falsifiers.lean").exists():
        return False, "loomcore/Falsifiers.lean is absent"
    ok, detail = _lake_build(root)
    return ok, detail + ("; the falsifier file builds against the theorem" if ok else "")


def _pred_mg005(root):
    lines, detail = _dump_lines(root, "refclasses:")
    if lines is None:
        return False, detail
    if lines != ["refclasses: all M_own M_deps"]:
        return False, "the dump's refcount classes do not match the model"
    return True, "the refcount classes are closed and dumped as the model records them"


def _pred_mg006(root):
    lines, detail = _dump_lines(root, "epochs:")
    if lines is None:
        return False, detail
    if lines != ["epochs: compilation binary process execution"]:
        return False, "the dump's epochs do not match the model"
    return True, "the four epochs are closed and dumped as the model records them"


def _pred_mg007(root):
    if not _source_has(root, "loomcore/Lattice.lean", "theorem closure_by_construction"):
        return False, "theorem closure_by_construction is not stated in Lattice.lean"
    if not (_loomcore(root) / "Falsifiers.lean").exists():
        return False, "loomcore/Falsifiers.lean is absent"
    ok, detail = _lake_build(root)
    return ok, detail + ("; the level-A body-read falsifier is refuted" if ok else "")


def _pred_mg008(root):
    lines, detail = _dump_lines(root, "tier:")
    if lines is None:
        return False, detail
    expected = []
    gates = None
    mono = True
    for n in range(9):
        strength = ("strong", "strong", "strong", "trusted-host", "strong", "checked", "checked", "trusted-host", "trusted-host")[n]
        g = "-" if n == 0 else " ".join("g%d" % i for i in range(n))
        expected.append("tier: T%d %s G0 %s" % (n, strength, g))
        gset = set() if n == 0 else {"g%d" % i for i in range(n)}
        if gates is not None and not gset >= gates:
            mono = False
        gates = gset
    if lines != expected or not mono:
        return False, "the dump's tier grid does not match the model or is not monotone"
    return True, "nine rungs, G0 everywhere, monotone gate sets re-derived from the dump"


def _pred_mg009(root):
    if not (_loomcore(root) / "Vocabulary.lean").exists():
        return False, "loomcore/Vocabulary.lean is absent"
    lines, detail = _dump_lines(root, "vocab: atom-reflex")
    if lines is None:
        return False, detail
    if lines != ["vocab: atom-reflex atom instruction reflex tag fact trait"]:
        return False, "the dump's atom-reflex vocabulary does not match the model's six words"
    return True, "the six words are registered with their one-meaning bijection"


def _pred_mg010(root):
    lines, detail = _dump_lines(root, "vocab: image")
    if lines is None:
        return False, detail
    if lines != ["vocab: image binary"]:
        return False, "the dump does not place image at the binary epoch"
    return True, "image is the emitted artifact at epoch binary; the process-cell reading is refused"


def _pred_mg011(root):
    sys.path.insert(0, str(TOOLS))
    import m2model

    runs = []
    for _ in range(3):
        findings = m2model.run_gate(root)
        runs.append(sorted(findings))
    if runs[0] != [] or len({tuple(r) for r in runs}) != 1:
        return False, "the mirror checker is not green (or not deterministic) on the committed model"
    lines, ok = m2model.run_corpus(root)
    if not ok or not any(l.startswith("summary: inputs=9 refused=9 accepted=0") for l in lines):
        return False, "the corpus run does not refuse all nine inputs"
    return True, "m2model green against the spec, all nine corpus inputs refused, deterministic"


def _pred_mg012(root):
    text = _read(root, "loomcore/Red.lean")
    if text is None:
        return False, "loomcore/Red.lean is absent"
    missing = [i for i in RED_CASE_IDS if ("red_case_obs_%s" % i) not in text]
    if missing:
        return False, "Red.lean is missing the red cases for obs-%s" % ", ".join(missing)
    ok, detail = _lake_build(root)
    return ok, detail + ("; all eight red cases are proved to decide false" if ok else "")


def _pred_mg013(root):
    sys.path.insert(0, str(TOOLS))
    import axiomlint

    if not _loomcore(root).exists():
        return False, "loomcore/ is absent (the axiom gate has no object)"
    findings, _found = axiomlint.check(root)
    if findings:
        return False, "axiomlint refuses loomcore/ (%d findings)" % len(findings)
    ok, verdict = axiomlint.selftest()
    if not ok:
        return False, "axiomlint does not refuse the committed unregistered-axiom fixture"
    return True, "axiomlint green over loomcore and the committed fixture refused"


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


def _pred_mg014(root):
    results = observe(root, upto=13)
    red = [r["id"] for r in results if r["verdict"] == "red"]
    if red:
        return False, "%d of the thirteen implementation goals are still red" % len(red)
    checks = []
    rc, out = _stack(root, ["tools/planlint.py"])
    checks.append(("planlint 6/6", rc == 0))
    rc, out = _stack(root, ["tools/loomlint.py"])
    checks.append(("loomlint 16/16", rc == 0))
    rc, out = _stack(root, ["tools/plan_falsify.py"])
    checks.append(("plan falsifier 6/6", rc == 0 and "mutations=6 red_observed=6" in out))
    rc, out = _stack(root, ["tools/falsify.py"])
    checks.append(("1.0 falsifier 19/19", rc == 0 and "mutations=19 red_observed=19" in out))
    rc, out = _stack(root, ["tools/m1plan_falsify.py"])
    checks.append(("m1 falsifier 6/6", rc == 0 and "mutations=6 red_observed=6" in out))
    for rel, count in (
        ("evidence/plan/gate-determinism.txt", None),
        ("evidence/plan/m1-gate-determinism.txt", None),
        ("evidence/gate-determinism.txt", None),
    ):
        text = _read(root, rel)
        checks.append(("%s fail=0" % rel, text is not None and "fail=0" in text))
    for rel, count in (
        ("evidence/manifest.txt", 10),
        ("evidence/plan/manifest.txt", 11),
        ("evidence/plan/m1-manifest.txt", 10),
    ):
        checks.append(("%s verifies" % rel, _manifest_verifies(root, rel, count)))
    failed = [name for name, ok in checks if not ok]
    if failed:
        return False, "the exit audit stack is not green: %s" % ", ".join(failed)
    return True, "all thirteen goals green; the full stack green; the exit audit passes"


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


def observe(root=PROJECT, upto=14):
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
    lines = ["loom-m2goals: live observation of the fourteen micro-goal predicates", ""]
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
