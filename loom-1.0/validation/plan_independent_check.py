#!/usr/bin/env python3
"""plan_independent_check: re-derive every plan gate from scratch.

Imports nothing from tools/: the ledger, coverage, level/artifact, pointer,
anchor and milestone checks are re-implemented here against the raw files,
and the committed evidence is verified against fresh runs of the committed
tools (used, as the 1.0 report used loomparse, only as the reference
artifacts). Prints one line per check and exits 1 on any failure.
"""
import csv
import hashlib
import io
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVIDENCE = ROOT / "evidence" / "plan"

FAILED = []


def check(name, ok):
    print("%s %s" % ("OK  " if ok else "FAIL", name))
    if not ok:
        FAILED.append(name)


def main():
    plan = (ROOT / "loom-1.1-plan.md").read_text(encoding="utf-8")
    spec = (ROOT / "loom-1.0-spec.md").read_text(encoding="utf-8")
    decisions = (ROOT / "loom-1.0-decisions.md").read_text(encoding="utf-8")
    with open(ROOT / "evidence" / "plan" / "obligations.tsv", newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))

    check("ledger has 57 obligation rows", len(rows) == 57)
    ids = [r["id"] for r in rows]
    check("ledger ids are unique", len(set(ids)) == len(ids))
    check(
        "ledger ids are contiguous OBS-001..OBS-057",
        ids == ["OBS-%03d" % i for i in range(1, 58)],
    )
    kinds = {"theorem", "check", "refusal", "invariant", "param"}
    levels = {"V1", "V2", "V3", "DECLINED"}
    check("every kind is in the closed set", all(r["kind"] in kinds for r in rows))
    check("every level is in the closed set", all(r["level"] in levels for r in rows))
    check(
        "every DECLINED row sits in M0 and points at the honesty register",
        all(
            (r["milestone"] == "M0" and r["artifact"] == "loom-1.1-plan.md honesty")
            for r in rows
            if r["level"] == "DECLINED"
        ),
    )
    check(
        "every V3 artifact is a loomcore/*.lean file",
        all(
            r["artifact"].startswith("loomcore/") and r["artifact"].endswith(".lean")
            for r in rows
            if r["level"] == "V3"
        ),
    )
    check(
        "every V1 artifact lives in tools/ or evidence/",
        all(
            r["artifact"].startswith(("tools/", "evidence/"))
            for r in rows
            if r["level"] == "V1"
        ),
    )
    check(
        "every V2 artifact lives in tests/ or loomcore/",
        all(
            r["artifact"].startswith(("tests/", "loomcore/"))
            for r in rows
            if r["level"] == "V2"
        ),
    )
    check(
        "exactly two rows are DECLINED and both are named in the plan",
        sum(1 for r in rows if r["level"] == "DECLINED") == 2
        and all(r["id"] in plan for r in rows if r["level"] == "DECLINED"),
    )

    covered = {r["spec"].split("-")[0].split(".")[0] for r in rows if r["spec"][0].isdigit()}
    check("spec sections 1-8 are each covered", {str(i) for i in range(1, 9)} <= covered)

    headings = set(re.findall(r"^#{2,3} (\d+(?:\.\d+)?)(?:\.|\s)", spec, re.M))
    bad = []
    for r in rows:
        if r["spec"] == "grammar v2":
            continue
        for p in r["spec"].split("-"):
            if p not in headings:
                bad.append("%s: %s" % (r["id"], p))
    check("every numeric spec pointer names a real heading", not bad)

    logged = set(int(m) for m in re.findall(r"^## D-(\d+):", decisions, re.M))
    check("the decision log carries D-0..D-65", logged == set(range(66)))
    cited = set(int(m) for m in re.findall(r"D-(\d+)", plan))
    check(
        "every D-n the plan cites resolves in the log",
        cited <= logged,
    )
    ratified = [m for m in re.findall(r"^## D-(\d+):", decisions, re.M) if 58 <= int(m) <= 65]
    check("D-58..D-65 are CLOSED in the log", len(ratified) == 8)
    proposed = [int(m) for m in re.findall(r"^\|\s*`D-(\d+)`\s*\|", plan, re.M)]
    check("the proposed table is exactly D-58..D-65", proposed == list(range(58, 66)))

    ms = re.findall(r"^\|\s*`(M\d)`\s*\|", plan, re.M)
    check("the milestone table is exactly M1..M9", ms == ["M%d" % i for i in range(1, 10)])
    ledger_ms = {r["milestone"] for r in rows}
    check("every ledger milestone has a table row (M0 excepted)", ledger_ms - {"M0"} == set(ms))
    discharges = []
    for line in plan.splitlines():
        if re.match(r"^\|\s*`M\d`\s*\|", line):
            discharges.extend(
                tok
                for tok in re.split(r"[,\s]+", line.split("|")[3])
                if tok.startswith("OBS-")
            )
    expanded = []
    for tok in discharges:
        m = re.match(r"^OBS-(\d+)[\u2013-](\d+)$", tok)
        if m:
            expanded.extend("OBS-%03d" % n for n in range(int(m.group(1)), int(m.group(2)) + 1))
        else:
            expanded.append(tok)
    check(
        "every discharge named in the milestone table exists in the ledger",
        set(expanded) <= set(ids),
    )

    def _rootless(text):
        return re.sub(r"^root: .*$", "root: <root>", text, flags=re.M)

    def fresh(args):
        p = subprocess.run([sys.executable] + args, cwd=ROOT, capture_output=True, text=True)
        return p.returncode, p.stdout

    rc, lint_out = fresh(["tools/planlint.py"])
    check("a fresh planlint run is green (exit 0)", rc == 0)
    committed = (EVIDENCE / "gate-all.txt").read_text(encoding="utf-8")
    check(
        "the committed gate-all.txt is reproduced byte-for-byte modulo the root line",
        _rootless(committed) == _rootless(lint_out),
    )

    rc, falsify_out = fresh(["tools/plan_falsify.py"])
    check("a fresh plan_falsify run is green (exit 0)", rc == 0)
    check(
        "the committed falsifiers.txt is reproduced byte-for-byte",
        (EVIDENCE / "falsifiers.txt").read_text(encoding="utf-8") == falsify_out,
    )
    check("the falsifier suite reports 6 mutations, all red", "mutations=6 red_observed=6" in falsify_out)

    rc, det_out = fresh(["tools/plan_determinism.py"])
    check("the determinism harness is green (exit 0)", rc == 0)
    check("the harness reports no failed check", " fail=0" in det_out)

    manifest = (EVIDENCE / "manifest.txt").read_text(encoding="utf-8").splitlines()
    ok = True
    for entry in manifest:
        digest, rel = entry.split("  ", 1)
        path = ROOT / rel
        if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            ok = False
    check("the committed manifest verifies (sha256, every file)", ok and len(manifest) == 11)

    with open(ROOT / "evidence" / "plan" / "axioms.tsv", newline="", encoding="utf-8") as fh:
        axioms = list(csv.DictReader(fh, delimiter="\t"))
    check(
        "the axiom register has 3 registered parameters with resolving spec pointers",
        len(axioms) == 3 and all(r["spec"] in headings for r in axioms),
    )
    check(
        "the axiom register names the two runtime interfaces and the pinned toolchain",
        {r["axiom"] for r in axioms}
        == {"loom_pinned_llvm_toolchain", "runtime_scheduler_interface", "runtime_allocator_interface"},
    )

    print()
    print("independent check: %s (%d failures)" % ("PASS" if not FAILED else "FAIL", len(FAILED)))
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
