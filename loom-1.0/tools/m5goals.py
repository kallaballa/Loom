#!/usr/bin/env python3
"""m5goals: the live predicate runner of the M5 plan.

Runs every micro-goal's green predicate and records what it observes now.
The register's `state` column is a live claim: this tool's observation must
match it in both directions, on every gate run, until M5 turns each row
green. Red observations are the TDD red — committed predicates failing on
the absent implementation — and are the plan's own claim, not history.

Deterministic: fixed detail strings, sorted goals, no clock, no randomness;
two runs produce byte-identical output. Writes evidence/plan/m5-goals.txt.
"""
from __future__ import annotations

import hashlib
import subprocess
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
TOOLS = PROJECT / "tools"
GOALS = "evidence/plan/m5-microgoals.tsv"
EVIDENCE = "evidence/plan/m5-goals.txt"
RED_CASE_IDS = ("025", "028", "031", "036", "053")
GOAL_IDS = ["MG-%03d" % n for n in range(1, 13)]
LAKE_TIMEOUT = 300

SPECIAL_MEMBERS_LINE = (
    "special-members: set destructor-only parameter-modes consume-share-borrow "
    "copy explicit-clone-call forwarding none"
)
LAYOUT_LINE = (
    "layout: modifiers vector-packed-align order vector-packed-align vector-combines-with none "
    "packed-align compose packed-on-atomic refused align-direction raise-only"
)
AUTHORIZATION_LINE = (
    "authorization: table grows-8-to-12 pointers 6.2-6.3-6.4-6.7-authoring "
    "decisions D-2-D-5-D-8-D-18-D-19-D-20 status all-CLOSED"
)
ELABORATION_LINE = (
    "elaboration: artifact loomcore/Elaborate.lean surface-to-core yes "
    "infix-elaborates-to name preserves-typing yes"
)
ROUNDTRIP_LINE = "roundtrip: property elaborate-pretty-elaborate-id inputs 8"
ROUNDTRIP_RUN_LINE = "roundtrip: inputs=8 ok=8 failures=0"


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


def _lean_run(root, _file, _memo={}):
    """Run a single Lean file of loomcore/ with the pinned toolchain
    (`lake env lean <file>`), the Dump/RoundTrip office of the plan."""
    key = (str(Path(root).resolve()), _file)
    if key in _memo:
        return _memo[key]
    build_ok, detail = _lake_build(root)
    if not build_ok:
        _memo[key] = (False, detail, "")
        return _memo[key]
    try:
        p = subprocess.run(
            ["lake", "env", "lean", _file],
            cwd=str(_loomcore(root)), capture_output=True, text=True, timeout=LAKE_TIMEOUT,
        )
        ok = p.returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired):
        ok = False
    if not ok:
        _memo[key] = (False, "the %s run failed (toolchain unavailable or rejected the sources)" % _file, "")
        return _memo[key]
    _memo[key] = (True, "the %s run is green" % _file, p.stdout)
    return _memo[key]


def _dump(root):
    """The DumpM5.lean round trip: the Lean dump must print, byte-for-byte,
    the canonical rendering tools/m5model.py --dump prints."""
    ok, detail, out = _lean_run(root, "DumpM5.lean")
    if not ok:
        return False, detail, ""
    sys.path.insert(0, str(TOOLS))
    import m5model

    text = _read(root, "evidence/plan/m5-model.tsv")
    expected = m5model.render_dump(m5model.load_model(text))
    if out == expected:
        return True, "the DumpM5.lean output matches the model byte-for-byte", out
    return False, "the DumpM5.lean output does not match the model rendering", out


def _dump_lines(root, prefix):
    ok, detail, dump = _dump(root)
    if not ok:
        return None, detail
    return [l for l in dump.splitlines() if l.startswith(prefix)], detail


def _source_has(root, rel, needle):
    text = _read(root, rel)
    return text is not None and needle in text


def _pred_mg001(root):
    if not (_loomcore(root) / "Elaborate.lean").exists():
        return False, "loomcore/Elaborate.lean is absent"
    if not _source_has(root, "loomcore/Elaborate.lean", "Decidable"):
        return False, "Elaborate.lean states the special-member check with no Decidable instance"
    if not _source_has(root, "loomcore/Elaborate.lean", "special_members"):
        return False, "Elaborate.lean defines no special_members check"
    lines, detail = _dump_lines(root, "special-members:")
    if lines is None:
        return False, detail
    if lines != [SPECIAL_MEMBERS_LINE]:
        return False, "the dump's special-members line does not match the model"
    ok, detail = _lake_build(root)
    return ok, detail + ("; the special-member set is a decidable, deterministic check" if ok else "")


def _pred_mg002(root):
    if not _source_has(root, "loomcore/Elaborate.lean", "theorem hygiene_total"):
        return False, "theorem hygiene_total is not stated in Elaborate.lean"
    if not (_loomcore(root) / "FalsifiersM5.lean").exists():
        return False, "loomcore/FalsifiersM5.lean is absent"
    ok, detail = _lake_build(root)
    return ok, detail + ("; elaboration never captures an unbound name, and its falsifier is refuted" if ok else "")


def _pred_mg003(root):
    if not _source_has(root, "loomcore/Elaborate.lean", "theorem row_order_preserved"):
        return False, "theorem row_order_preserved is not stated in Elaborate.lean"
    text = _read(root, "loomcore/RedM5.lean")
    if text is None or "red_case_m5_obs_031" not in text:
        return False, "the committed row-order red case is absent from RedM5.lean"
    ok, detail = _lake_build(root)
    return ok, detail + ("; the row's source order survives elaboration, never canonicalised" if ok else "")


def _pred_mg004(root):
    if not (_loomcore(root) / "Layout.lean").exists():
        return False, "loomcore/Layout.lean is absent"
    if not _source_has(root, "loomcore/Layout.lean", "Decidable"):
        return False, "Layout.lean states the modifier check with no Decidable instance"
    lines, detail = _dump_lines(root, "layout:")
    if lines is None:
        return False, detail
    if lines != [LAYOUT_LINE]:
        return False, "the dump's layout line does not match the model"
    ok, d = _lake_build(root)
    return ok, d + ("; the layout modifier set, order and precedence are a decidable, deterministic check" if ok else "")


def _pred_mg005(root):
    if not _source_has(root, "loomcore/Elaborate.lean", "authorization_consistent"):
        return False, "Elaborate.lean defines no authorization_consistent check"
    lines, detail = _dump_lines(root, "authorization:")
    if lines is None:
        return False, detail
    if lines != [AUTHORIZATION_LINE]:
        return False, "the dump's authorization line does not match the model"
    ok, d = _lake_build(root)
    return ok, d + ("; the cross-document authorization's pointer consistency is a decidable check" if ok else "")


def _pred_mg006(root):
    if not _source_has(root, "loomcore/Elaborate.lean", "pretty_core"):
        return False, "Elaborate.lean defines no pretty_core"
    if not (_loomcore(root) / "RoundTripM5.lean").exists():
        return False, "loomcore/RoundTripM5.lean is absent"
    ok, detail, out = _lean_run(root, "RoundTripM5.lean")
    if not ok:
        return False, detail
    if ROUNDTRIP_RUN_LINE not in out:
        return False, "the round-trip run does not report inputs=8 ok=8 failures=0"
    ok, d = _lake_build(root)
    return ok, d + ("; pretty-print round-trip over the committed corpus is the identity" if ok else "")


def _pred_mg007(root):
    if not _source_has(root, "loomcore/Elaborate.lean", "theorem elaboration_preserves_typing"):
        return False, "theorem elaboration_preserves_typing is not stated in Elaborate.lean"
    ok, detail = _lake_build(root)
    return ok, detail + ("; a surface program that type-checks elaborates to a Core program that type-checks at the same type" if ok else "")


def _pred_mg008(root):
    sys.path.insert(0, str(TOOLS))
    import re as _re
    import axiomlint

    elaborate = _loomcore(root) / "Elaborate.lean"
    layout = _loomcore(root) / "Layout.lean"
    if not elaborate.exists():
        return False, "loomcore/Elaborate.lean is absent"
    if not layout.exists():
        return False, "loomcore/Layout.lean is absent"
    elaborate_text = elaborate.read_text(encoding="utf-8")
    layout_text = layout.read_text(encoding="utf-8")
    if "Decidable" not in elaborate_text:
        return False, "Elaborate.lean states its checks with no Decidable instance"
    if "Decidable" not in layout_text:
        return False, "Layout.lean states its check with no Decidable instance"
    if not _loomcore(root).exists():
        return False, "loomcore/ is absent (the axiom gate has no object)"
    findings, _found = axiomlint.check(root)
    if findings:
        return False, "axiomlint refuses loomcore/ (%d findings)" % len(findings)
    if len(_re.findall(r"def elaborate\b", elaborate_text)) != 1:
        return False, "the one-artifact law is broken: Elaborate.lean does not define exactly one elaborate"
    if len(_re.findall(r"def pretty_core\b", elaborate_text)) != 1:
        return False, "the one-artifact law is broken: Elaborate.lean does not define exactly one pretty_core"
    return True, "the two M5 artifacts exist, declare no unregistered axiom, and the one-artifact law holds"


def _pred_mg009(root):
    text = _read(root, "loomcore/RedM5.lean")
    if text is None:
        return False, "loomcore/RedM5.lean is absent"
    missing = [i for i in RED_CASE_IDS if ("red_case_m5_obs_%s" % i) not in text]
    if missing:
        return False, "RedM5.lean is missing the red cases for obs-%s" % ", ".join(missing)
    ok, detail = _lake_build(root)
    return ok, detail + ("; all five red cases are proved to decide false" if ok else "")


def _pred_mg010(root):
    if not (_loomcore(root) / "FalsifiersM5.lean").exists():
        return False, "loomcore/FalsifiersM5.lean is absent"
    ok, detail = _lake_build(root)
    return ok, detail + ("; the four theorem falsifiers are refuted" if ok else "")


def _pred_mg011(root):
    sys.path.insert(0, str(TOOLS))
    import m5model

    runs = []
    for _ in range(3):
        findings = m5model.run_gate(root)
        runs.append(sorted(findings))
    if runs[0] != [] or len({tuple(r) for r in runs}) != 1:
        return False, "the mirror checker is not green (or not deterministic) on the committed model"
    lines, ok = m5model.run_corpus(root)
    if not ok or not any(l.startswith("summary: inputs=5 refused=5 accepted=0") for l in lines):
        return False, "the corpus run does not refuse all five inputs"
    lines, ok = m5model.run_roundtrip(root)
    if not ok or not any(l.startswith("summary: inputs=8 ok=8 refused=0") for l in lines):
        return False, "the round-trip corpus shape run does not verify all eight inputs"
    return True, "m5model green against the spec's 6.2, 6.6, 6.7, 6.10 and 6.13; five corpus inputs refused; eight round-trip inputs verified; deterministic"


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
    import m4goals

    m4red = [r["id"] for r in m4goals.observe(root) if r["verdict"] == "red"]
    if m4red:
        return False, "M4 is not complete: %d of its goals are still red (M5's exit requires M4's exit)" % len(m4red)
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
    rc, out = _stack(root, ["tools/plan_falsify.py"])
    checks.append(("plan falsifier 6/6", rc == 0 and "mutations=6 red_observed=6" in out))
    rc, out = _stack(root, ["tools/falsify.py"])
    checks.append(("1.0 falsifier 19/19", rc == 0 and "mutations=19 red_observed=19" in out))
    rc, out = _stack(root, ["tools/m1plan_falsify.py"])
    checks.append(("m1 falsifier 6/6", rc == 0 and "mutations=6 red_observed=6" in out))
    for tool in ("m2plan_falsify.py", "m3plan_falsify.py", "m4plan_falsify.py", "m5plan_falsify.py"):
        rc, out = _stack(root, ["tools/" + tool])
        checks.append(("%s green" % tool, rc == 0 and "not_observed=0" in out))
    for rel in (
        "evidence/plan/gate-determinism.txt",
        "evidence/plan/m1-gate-determinism.txt",
        "evidence/plan/m2-gate-determinism.txt",
        "evidence/plan/m3-gate-determinism.txt",
        "evidence/plan/m4-gate-determinism.txt",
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
        ("evidence/plan/m5-manifest.txt", 33),
    ):
        checks.append(("%s verifies" % rel, _manifest_verifies(root, rel, count)))
    failed = [name for name, ok in checks if not ok]
    if failed:
        return False, "the exit audit stack is not green: %s" % ", ".join(failed)
    return True, "all eleven goals green; M4 complete; the full stack green; the exit audit passes"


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
    lines = ["loom-m5goals: live observation of the twelve micro-goal predicates", ""]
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
