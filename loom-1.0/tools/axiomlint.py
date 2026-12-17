#!/usr/bin/env python3
"""axiomlint: the axiom-register gate of OBS-057 (D-62).

Scans loomcore/**/*.lean for `axiom` and `opaque` declarations and refuses
any that evidence/plan/axioms.tsv does not register; verifies every
registered row carries a spec pointer that names a real heading of the
spec. Delivered with the M2 plan because it needs no Lean: over an absent
or empty loomcore/ it passes vacuously, and its refusal arm is witnessed
by the committed fixture evidence/plan/m2-corpus/obs-057-unregistered-axiom.lean
(--selftest). Deterministic: findings are sorted, no clock, no randomness.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
AXIOMS = "evidence/plan/axioms.tsv"
SPEC = "loom-1.0-spec.md"
LEAN_ROOT = "loomcore"

AXIOM_RE = re.compile(r"^\s*(?:axiom|opaque)\s+(\w+)", re.M)
HEADING_RE = re.compile(r"^#{2,3} (\d+(?:\.\d+)?)(?:\.|\s)", re.M)


def registered_axioms(root):
    path = Path(root) / AXIOMS
    if not path.exists():
        return {}, ["the axiom register %s is missing" % AXIOMS]
    names, findings = {}, []
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines()[1:], 2):
        if not line.strip():
            continue
        cols = line.split("\t")
        if len(cols) != 3:
            findings.append("%s:%d: expected 3 tab-separated columns" % (AXIOMS, i))
            continue
        name, spec_ptr, _desc = cols
        if name in names:
            findings.append("%s:%d: axiom %s is registered twice" % (AXIOMS, i, name))
        names[name] = spec_ptr
    return names, findings


def spec_headings(root):
    path = Path(root) / SPEC
    if not path.exists():
        return set()
    return set(HEADING_RE.findall(path.read_text(encoding="utf-8")))


def check(root, lean_root=LEAN_ROOT):
    """Returns (findings, axioms_found). Findings empty means the gate passes."""
    root = Path(root)
    names, findings = registered_axioms(root)
    headings = spec_headings(root)
    for name, ptr in sorted(names.items()):
        pts = [p.strip() for p in ptr.split("-")]
        for p in pts:
            if p not in headings:
                findings.append(
                    "%s: registered axiom %s points at %r, which names no heading of the spec"
                    % (AXIOMS, name, p)
                )
    found = []
    base = root / lean_root
    if base.exists():
        for path in sorted(base.rglob("*.lean")):
            for m in AXIOM_RE.finditer(path.read_text(encoding="utf-8")):
                name = m.group(1)
                found.append(name)
                if name not in names:
                    findings.append(
                        "%s: unregistered axiom '%s' (no row in %s with its name)"
                        % (path.relative_to(root), name, AXIOMS)
                    )
    return findings, found


def selftest():
    """The committed refusal arm: the corpus fixture must be refused."""
    fixture = PROJECT / "evidence/plan/m2-corpus/obs-057-unregistered-axiom.lean"
    if not fixture.exists():
        return False, "the committed fixture is missing"
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / AXIOMS).parent.mkdir(parents=True, exist_ok=True)
        (root / AXIOMS).write_text(
            (PROJECT / AXIOMS).read_text(encoding="utf-8"), encoding="utf-8"
        )
        (root / SPEC).write_text((PROJECT / SPEC).read_text(encoding="utf-8"), encoding="utf-8")
        lean = root / "loomcore"
        lean.mkdir()
        (lean / "Fixture.lean").write_text(fixture.read_text(encoding="utf-8"), encoding="utf-8")
        findings, found = check(root)
        ok = bool(findings) and found == ["loom_evil_interface"] and any(
            "unregistered axiom 'loom_evil_interface'" in f for f in findings
        )
        return ok, ("REFUSED" if ok else "NOT-REFUSED")


def main(argv=None):
    ap = argparse.ArgumentParser(description="the axiom-register gate (OBS-057, D-62)")
    ap.add_argument("--root", default=str(PROJECT))
    ap.add_argument("--lean-root", default=LEAN_ROOT)
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)
    if args.selftest:
        ok, verdict = selftest()
        print("axiomlint selftest: unregistered-axiom fixture %s (%s)" % (verdict, "loom_evil_interface"))
        return 0 if ok else 1
    findings, found = check(args.root, args.lean_root)
    for f in sorted(findings):
        print("FAIL %s" % f)
    print("axiomlint: %d registered, %d found in %s, %d findings" % (
        len(registered_axioms(args.root)[0]), len(found), args.lean_root, len(findings)))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
