#!/usr/bin/env python3
"""m9goals: the live predicate runner of the M9 plan.

Runs every micro-goal's green predicate and records what it observes now.
The register's `state` column is a live claim: this tool's observation must
match it in both directions, on every gate run, until M9 turns each row
green. Red observations are the TDD red — committed predicates failing on
the absent implementation — and are the plan's own claim, not history.

Deterministic: fixed detail strings, sorted goals, no clock, no randomness;
two runs produce byte-identical output. Writes evidence/plan/m9-goals.txt.
"""
from __future__ import annotations

import hashlib
import re
import subprocess
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
TOOLS = PROJECT / "tools"
GOALS = "evidence/plan/m9-microgoals.tsv"
EVIDENCE = "evidence/plan/m9-goals.txt"
RED_CASE_IDS = ("007", "020", "048", "054", "056")
GOAL_IDS = ["MG-%03d" % n for n in range(1, 17)]
LAKE_TIMEOUT = 300
RUN_TIMEOUT = 120

ASSUMPTION_LINE = (
    "assumption: s1 same-toolchain-version s2 same-target s3 same-flags s4 same-path-normalization "
    "closure closed-ended growth fifth-requires-editing-d14 missing lint-error"
)
IMAGE_LINE = "image: identity bit-identical status evergreen-invariant theorem conditional-on-closure scope main-image-not-unit"
ATOMIC_LINE = "atomic: sentence never-partially-evaluated window none"
INJECTION_LINE = "injection: kind stage-distinction safety consumer-compile-time-type gate none-g8-rejected"
BUILDS_LINE = "builds: count three discipline independent-bit-identical scope covers-llvm-codegen"
LLVM_LINE = "llvm: target ir tier extracted-not-verified trust-base v2 boundary never-past-level-e assumption pinned-toolchain"
PAGE_LINE = "page: unit fixed-size-btree-node storage pre-allocated write copy-on-write-single-step"
CRASH_LINE = "crash: half-written unrepresentable durability requires-pre-allocation publish allocates-nothing"
RUNTIME_LINE = "runtime: interfaces two scheduler handler-of-async allocator stage-0-parameter third none"

HARNESS_RED_INPUTS = {
    "tests/image_atomicity.py": (
        "evidence/plan/m9-corpus/obs-020-trust-gate-g8.tsv",
        "injected-values-are-stage-distinctions",
    ),
    "tests/image_determinism.py": (
        "evidence/plan/m9-corpus/obs-048-flag-drift.tsv",
        "same-tuple-same-bytes",
    ),
    "tests/llvm_codegen_determinism.py": (
        "evidence/plan/m9-corpus/obs-056-codegen-drift.tsv",
        "llvm-codegen-tuple-deterministic",
    ),
    "tests/persistence.py": (
        "evidence/plan/m9-corpus/obs-054-allocating-write.tsv",
        "page-write-allocates-nothing",
    ),
}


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
    """The DumpM9.lean round trip: the Lean dump must print, byte-for-byte,
    the canonical rendering tools/m9model.py --dump prints."""
    key = str(Path(root).resolve())
    if key in _memo:
        return _memo[key]
    build_ok, detail = _lake_build(root)
    if not build_ok:
        _memo[key] = (False, detail, "")
        return _memo[key]
    try:
        p = subprocess.run(
            ["lake", "env", "lean", "DumpM9.lean"],
            cwd=str(_loomcore(root)), capture_output=True, text=True, timeout=LAKE_TIMEOUT,
        )
        ok = p.returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired):
        ok = False
    if not ok:
        _memo[key] = (False, "the DumpM9.lean round trip failed to run", "")
        return _memo[key]
    sys.path.insert(0, str(TOOLS))
    import m9model

    text = _read(root, "evidence/plan/m9-model.tsv")
    expected = m9model.render_dump(m9model.load_model(text))
    if p.stdout == expected:
        _memo[key] = (True, "the DumpM9.lean output matches the model byte-for-byte", p.stdout)
    else:
        _memo[key] = (False, "the DumpM9.lean output does not match the model rendering", p.stdout)
    return _memo[key]


def _dump_lines(root, prefixes):
    ok, detail, dump = _dump(root)
    if not ok:
        return None, detail
    return [l for l in dump.splitlines() if l.split(":")[0] in prefixes], detail


def _source_has(root, rel, needle):
    text = _read(root, rel)
    return text is not None and needle in text


def _harness_red(root, rel):
    """Run a committed harness's red arm; returns (ok, detail).

    Two runs, both load-bearing (F-M9-4's repair, from birth): the refusal
    arm must refuse the committed corpus input under its pinned law, in
    the structured shape the corpus evidence carries, and the *benign
    control* must accept the committed model — a stub that refuses
    everything, or echoes the law's words without reading the input,
    reddens here and cannot turn a harness goal green."""
    path = Path(root) / rel
    if not path.exists():
        return False, "%s is absent" % rel
    inp, law = HARNESS_RED_INPUTS[rel]
    try:
        p = subprocess.run(
            [sys.executable, str(path), "--red"], cwd=str(root),
            capture_output=True, text=True, timeout=RUN_TIMEOUT,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False, "%s's red arm failed to run" % rel
    refused_line = "corpus=%s REFUSED verdict=FAIL law=%s" % (inp, law)
    if p.returncode != 1:
        return False, "%s's red arm exited %d, expected a refused exit 1" % (rel, p.returncode)
    if refused_line not in p.stdout:
        return False, "%s's red arm does not refuse its committed input under its pinned law" % rel
    try:
        p2 = subprocess.run(
            [sys.executable, str(path), "--red", "--benign", "evidence/plan/m9-model.tsv"],
            cwd=str(root), capture_output=True, text=True, timeout=RUN_TIMEOUT,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False, "%s's benign control failed to run" % rel
    if p2.returncode != 0 or "ACCEPTED" not in p2.stdout:
        return False, "%s's red arm does not accept the committed model (the benign control, F-M9-4)" % rel
    return True, "%s's red arm refuses its committed input under the law %s and accepts the benign control" % (rel, law)


def _axioms_rows(root):
    text = _read(root, "evidence/plan/axioms.tsv")
    if text is None:
        return None
    return [l.split("\t")[0] for l in text.splitlines()[1:] if l.strip()]


def _pred_mg001(root):
    if not (_loomcore(root) / "Assumptions.lean").exists():
        return False, "loomcore/Assumptions.lean is absent"
    if not _source_has(root, "loomcore/Assumptions.lean", "Decidable"):
        return False, "Assumptions.lean states the closure check with no Decidable instance"
    for s in ("S1", "S2", "S3", "S4"):
        if not _source_has(root, "loomcore/Assumptions.lean", s):
            return False, "Assumptions.lean does not name assumption %s" % s
    lines, detail = _dump_lines(root, {"assumption"})
    if lines is None:
        return False, detail
    if lines != [ASSUMPTION_LINE]:
        return False, "the dump's assumption line does not match the model"
    ok, detail = _lake_build(root)
    return ok, detail + ("; the four assumptions are a closed, decidable set" if ok else "")


def _pred_mg002(root):
    if not _source_has(root, "loomcore/Assumptions.lean", "assumption_set_closed"):
        return False, "assumption_set_closed is not stated in Assumptions.lean"
    text = _read(root, "loomcore/RedM9.lean")
    if text is None or "red_case_m9_obs_007" not in text:
        return False, "the committed fifth-assumption red case is absent from RedM9.lean"
    ok, detail = _lake_build(root)
    return ok, detail + ("; a fifth assumption is refused, never grown silently, and the red case is committed" if ok else "")


def _pred_mg003(root):
    sys.path.insert(0, str(TOOLS))
    import axiomlint

    lc = _loomcore(root)
    assumptions = lc / "Assumptions.lean"
    if not assumptions.exists():
        return False, "loomcore/Assumptions.lean is absent"
    text = assumptions.read_text(encoding="utf-8")
    for needle in ("S1", "S2", "S3", "S4", "loom_pinned_llvm_toolchain"):
        if needle not in text:
            return False, "Assumptions.lean does not name %s" % needle
    axioms = _axioms_rows(root)
    if axioms is None:
        return False, "the axiom register is missing"
    if "loom_pinned_llvm_toolchain" not in axioms:
        return False, "the pinned LLVM/clang toolchain is not registered in axioms.tsv"
    if not lc.exists():
        return False, "loomcore/ is absent (the axiom gate has no object)"
    findings, _found = axiomlint.check(root)
    if findings:
        return False, "axiomlint refuses loomcore/ (%d findings)" % len(findings)
    return True, "the four assumptions and the pinned toolchain are named, the toolchain is registered, and axiomlint is green over loomcore/"


def _pred_mg004(root):
    lc = _loomcore(root)
    if not (lc / "Assumptions.lean").exists():
        return False, "loomcore/Assumptions.lean is absent"
    text = _read(root, "evidence/plan/m9-manifest.txt")
    if text is None:
        return False, "the m9 manifest is missing"
    pinned = {}
    for line in text.splitlines():
        if "  " in line:
            digest, rel = line.split("  ", 1)
            p = Path(root) / rel
            pinned[rel] = p.exists() and hashlib.sha256(p.read_bytes()).hexdigest() == digest
    if "loomcore/Assumptions.lean" not in pinned:
        return False, "the m9 manifest does not pin loomcore/Assumptions.lean (the lint-pinned file)"
    if "evidence/plan/m9-model.tsv" not in pinned:
        return False, "the m9 manifest does not pin the committed model"
    for rel, ok in pinned.items():
        if not ok:
            return False, "the pinned file %s does not verify (sha256)" % rel
    return True, "Assumptions.lean is committed and lint-pinned, and every pinned hash verifies live"


def _pred_mg005(root):
    text = _read(root, "tests/image_atomicity.py")
    if text is None:
        return False, "tests/image_atomicity.py is absent"
    for needle in ("injected-values-are-stage-distinctions", "obs-020-trust-gate-g8.tsv"):
        if needle not in text:
            return False, "tests/image_atomicity.py does not carry %s" % needle
    lines, detail = _dump_lines(root, {"atomic", "injection"})
    if lines is None:
        return False, detail
    if lines != [ATOMIC_LINE, INJECTION_LINE]:
        return False, "the dump's atomic and injection lines do not match the model"
    return True, "the atomicity harness holds the committed red test: injected values are a stage distinction, and no g8 exists"


def _pred_mg006(root):
    return _harness_red(root, "tests/image_atomicity.py")


def _pred_mg007(root):
    text = _read(root, "tests/image_determinism.py")
    if text is None:
        return False, "tests/image_determinism.py is absent"
    for needle in ("same-tuple-same-bytes", "obs-048-flag-drift.tsv", "sha256"):
        if needle not in text:
            return False, "tests/image_determinism.py does not carry %s" % needle
    lines, detail = _dump_lines(root, {"image", "builds"})
    if lines is None:
        return False, detail
    if lines != [IMAGE_LINE, BUILDS_LINE]:
        return False, "the dump's image and builds lines do not match the model"
    ok, d = _harness_red(root, "tests/image_determinism.py")
    if not ok:
        return False, d
    return True, "three independent builds are byte-identical under the same assumption tuple, and the flag-drift build is refused"


def _pred_mg008(root):
    text = _read(root, "tests/llvm_codegen_determinism.py")
    if text is None:
        return False, "tests/llvm_codegen_determinism.py is absent"
    for needle in ("llvm-codegen-tuple-deterministic", "obs-056-codegen-drift.tsv", "LLVM"):
        if needle not in text:
            return False, "tests/llvm_codegen_determinism.py does not carry %s" % needle
    lines, detail = _dump_lines(root, {"llvm"})
    if lines is None:
        return False, detail
    if lines != [LLVM_LINE]:
        return False, "the dump's llvm line does not match the model"
    ok, d = _harness_red(root, "tests/llvm_codegen_determinism.py")
    if not ok:
        return False, d
    return True, "the three-build discipline covers LLVM's codegen output, and the codegen-drift build is refused"


def _pred_mg009(root):
    text = _read(root, "tests/persistence.py")
    if text is None:
        return False, "tests/persistence.py is absent"
    for needle in ("page-write-allocates-nothing", "obs-054-allocating-write.tsv"):
        if needle not in text:
            return False, "tests/persistence.py does not carry %s" % needle
    lines, detail = _dump_lines(root, {"page", "crash"})
    if lines is None:
        return False, detail
    if lines != [PAGE_LINE, CRASH_LINE]:
        return False, "the dump's page and crash lines do not match the model"
    return True, "the page is pre-allocated, its publish is one step, and the crash story is the harness's own subject"


def _pred_mg010(root):
    ok, detail = _harness_red(root, "tests/persistence.py")
    if not ok:
        return False, detail
    text = _read(root, "tests/persistence.py")
    if "pre-allocation rule" not in text:
        return False, "tests/persistence.py does not refuse the durability-without-pre-allocation falsifier"
    return True, "the harness refuses the allocating-write input and the durability-without-pre-allocation falsifier"


def _pred_mg011(root):
    for rel, (inp, law) in sorted(HARNESS_RED_INPUTS.items()):
        text = _read(root, rel)
        if text is None:
            return False, "%s is absent" % rel
        for needle in (law, inp, "loom_pinned_llvm_toolchain"):
            if needle not in text:
                return False, "%s does not carry %s" % (rel, needle)
    return True, "each harness pins its law, its committed input and the pinned LLVM/clang toolchain"


def _pred_mg012(root):
    text = _read(root, "loomcore/RedM9.lean")
    if text is None:
        return False, "loomcore/RedM9.lean is absent"
    missing = [i for i in RED_CASE_IDS if ("red_case_m9_obs_%s" % i) not in text]
    if missing:
        return False, "RedM9.lean is missing the red cases for obs-%s" % ", ".join(missing)
    if not (_loomcore(root) / "FalsifiersM9.lean").exists():
        return False, "loomcore/FalsifiersM9.lean is absent"
    ok, detail = _lake_build(root)
    return ok, detail + ("; all five red cases are proved to decide false, and the theorem falsifiers are refuted" if ok else "")


def _pred_mg013(root):
    text = _read(root, "tests/persistence.py")
    if text is None:
        return False, "tests/persistence.py is absent"
    if "runtime_allocator_interface" not in text:
        return False, "tests/persistence.py does not draw its storage from the registered allocator interface"
    axioms = _axioms_rows(root)
    if axioms != ["loom_pinned_llvm_toolchain", "runtime_scheduler_interface", "runtime_allocator_interface"]:
        return False, "the axiom register does not carry the toolchain and the two runtime interfaces"
    lines, detail = _dump_lines(root, {"runtime"})
    if lines is None:
        return False, detail
    if lines != [RUNTIME_LINE]:
        return False, "the dump's runtime line does not match the model"
    return True, "the persistence harness draws its storage from the registered allocator interface, and no third interface exists"


def _pred_mg014(root):
    for rel in sorted(HARNESS_RED_INPUTS):
        ok, detail = _harness_red(root, rel)
        if not ok:
            return False, detail
    text = _read(root, "loomcore/RedM9.lean")
    if text is None or "red_case_m9_obs_007" not in text:
        return False, "the fifth corpus input's Lean red case is absent from RedM9.lean"
    ok, detail = _lake_build(root)
    if not ok:
        return False, detail
    return True, "every corpus input is refused by its harness red arm, the fifth by the Lean red case, each refusal law-pinned"


def _pred_mg015(root):
    sys.path.insert(0, str(TOOLS))
    import m9model

    runs = []
    for _ in range(3):
        findings = m9model.run_gate(root)
        runs.append(sorted(findings))
    if runs[0] != [] or len({tuple(r) for r in runs}) != 1:
        return False, "the mirror checker is not green (or not deterministic) on the committed model"
    lines, ok = m9model.run_corpus(root)
    if not ok or not any(l.startswith("summary: inputs=5 refused=5 accepted=0") for l in lines):
        return False, "the corpus run does not refuse all five inputs"
    return True, "m9model green against the spec's 2, 2.1, 2.2, 2.3, 3, 3.1, 3.2, 5.8 and 7, all five corpus inputs refused, deterministic"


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
    M9 exit audit may trust it (F-M6-6's repair, inherited)."""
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


def _m8_register_all_green(root):
    """F-M9-1's gate (the F-M7-4/F-M7-6 hardened shape-and-predicate-set
    demand, extended to M8): the exit audit's M8 gate demands M8's
    committed register — well-formed, all green, its ids unique, MG-shaped
    and contiguous from MG-001, and *exactly the ids M8's own goal runner
    declares*. A stub runner with no register, a register with a red or
    malformed row, a fabricated one-row register, or a runner that
    declares no predicates at all refuses the gate; an absent M8 plan and
    register — the state at this delivery — refuses it too, because the
    1.1 plan's total dependency order is enforced by a state check, never
    a presence check."""
    text = _read(root, "evidence/plan/m8-microgoals.tsv")
    if text is None:
        return False, (
            "M8's register (evidence/plan/m8-microgoals.tsv) is absent, and M9's exit requires M8's exit "
            "(the 1.1 plan's total dependency order; F-M9-1's gate)"
        )
    ids = []
    for i, line in enumerate(text.splitlines()):
        if i == 0 or not line.strip():
            continue
        cols = line.split("\t")
        if len(cols) != 8 or cols[6] != "green":
            gid = cols[0] if cols else "?"
            return False, "M8's register is malformed or carries a non-green row (%s)" % gid
        if not re.match(r"^MG-\d{3}$", cols[0]):
            return False, "M8's register id %r is not MG-nnn (the F-M7-6 shape demand)" % cols[0]
        if cols[0] in ids:
            return False, "M8's register carries a duplicate row (%s)" % cols[0]
        ids.append(cols[0])
    if not ids:
        return False, "M8's register carries no micro-goal rows"
    if ids != ["MG-%03d" % n for n in range(1, len(ids) + 1)]:
        return False, "M8's register ids are not contiguous MG-001..MG-%03d (the F-M7-6 shape demand)" % len(ids)
    import importlib.util

    path = Path(root) / "tools/m8goals.py"
    if not path.exists():
        return False, "M8's goal runner is absent, and M9's exit requires M8's exit (the total dependency order; F-M9-1's gate)"
    spec = importlib.util.spec_from_file_location("m8goals_regcheck_%d" % abs(hash(str(path))), path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    predicates = getattr(mod, "PREDICATES", None)
    if not predicates:
        return False, "M8's goal runner declares no PREDICATES (a stub runner cannot carry M8's exit, F-M7-6)"
    if set(predicates) != set(ids):
        return False, (
            "M8's register ids and M8's goal runner's predicate ids disagree (the F-M7-6 predicate-set demand)"
        )
    return True, "M8's register is well-formed, all green, and exactly the goals M8's own runner declares"


def _pred_mg016(root):
    results = observe(root, upto=15)
    red = [r["id"] for r in results if r["verdict"] == "red"]
    if red:
        return False, "%d of the fifteen implementation goals are still red" % len(red)
    ok, detail = _m8_register_all_green(root)
    if not ok:
        return False, detail
    checks = []
    rc, out = _stack(root, ["tools/planlint.py"])
    checks.append(("planlint 6/6", rc == 0))
    rc, out = _stack(root, ["tools/loomlint.py"])
    checks.append(("loomlint 16/16", rc == 0))
    rc, out = _stack(root, ["tools/m1planlint.py"])
    checks.append(("m1planlint 6/6", rc == 0))
    for m in ("m2", "m3", "m4", "m5", "m6", "m7"):
        rc, out = _stack(root, ["tools/%splanlint.py" % m])
        checks.append(("%splanlint green" % m, rc == 0))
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
    # F-M9-5's repair: the sibling manifests are verified entry-by-entry,
    # never by hardcoded count — a count pin is transition state, not
    # evidence (the F-M6-6 discipline, applied to every sibling check).
    for rel in (
        "evidence/manifest.txt",
        "evidence/plan/manifest.txt",
        "evidence/plan/m1-manifest.txt",
        "evidence/plan/m2-manifest.txt",
        "evidence/plan/m3-manifest.txt",
        "evidence/plan/m4-manifest.txt",
        "evidence/plan/m5-manifest.txt",
        "evidence/plan/m6-manifest.txt",
        "evidence/plan/m7-manifest.txt",
    ):
        checks.append(("%s verifies entry-by-entry" % rel, _manifest_entries_verify(root, rel)))
    # F-M6-6's repair, inherited: a delivered sibling set's manifest is
    # verified live, entry by entry, whatever its length — never a skip.
    failed = [name for name, ok in checks if not ok]
    if failed:
        return False, "the exit audit stack is not green: %s" % ", ".join(failed)
    return True, "all fifteen goals green; M8 complete; the full stack green; the exit audit passes"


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
    lines = ["loom-m9goals: live observation of the sixteen micro-goal predicates", ""]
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
