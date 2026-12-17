#!/usr/bin/env python3
"""m1_independent_check: re-derive every M1 plan gate from scratch.

Imports nothing from tools/ or validation/: the anchors, register,
ordering, scope, mutation and witness checks are re-implemented here
against the raw files, and the committed evidence is verified against
fresh runs of the committed tools (used only as the reference artifacts).
Prints one line per check and exits 1 on any failure.
"""
import csv
import hashlib
import re
import shutil
import subprocess
import tempfile
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVIDENCE = ROOT / "evidence" / "plan"

FAILED = []
EXIT_CLAUSES = {
    "exit:planlint",
    "exit:mutations",
    "exit:determinism",
    "exit:manifest",
    "exit:independent",
}


def check(name, ok):
    print("%s %s" % ("OK  " if ok else "FAIL", name))
    if not ok:
        FAILED.append(name)


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def fresh(args):
    p = subprocess.run([sys.executable] + args, cwd=ROOT, capture_output=True, text=True)
    return p.returncode, p.stdout


def m1_discharges(plan_text):
    ids = []
    for line in plan_text.splitlines():
        if not re.match(r"^\|\s*`M1`\s*\|", line):
            continue
        for tok in re.split(r"[,\s]+", line.split("|")[3]):
            if re.match(r"^OBS-\d{3}$", tok):
                ids.append(tok)
            elif re.match(r"^\d{3}$", tok):
                ids.append("OBS-" + tok)
    return sorted(set(ids))


def main():
    m1plan = read("loom-1.1-M1-plan.md")
    plan = read("loom-1.1-plan.md")
    ledger = read("evidence/plan/obligations.tsv")
    decisions = read("loom-1.0-decisions.md")
    with open(ROOT / "evidence" / "plan" / "m1-microgoals.tsv", newline="", encoding="utf-8") as fh:
        goals = list(csv.DictReader(fh, delimiter="\t"))
    ledger_ids = [l.split("\t")[0] for l in ledger.splitlines()[1:] if l.strip()]

    expected_obs = ["OBS-%03d" % n for n in (2, 22, 23, 24, 43, 44, 47, 51)]
    check(
        "the 1.1 plan's M1 row discharges exactly the eight obligations",
        m1_discharges(plan) == expected_obs,
    )

    # --- the M1 plan document, re-derived --------------------------------
    logged = set(int(m) for m in re.findall(r"^## D-(\d+):", decisions, re.M))
    bad_obs = [o for o in re.findall(r"OBS-(\d{3})", m1plan) if "OBS-" + o not in ledger_ids]
    check("every OBS-n the M1 plan cites resolves in the ledger", not bad_obs)
    bad_d = [d for d in re.findall(r"(?<![\w-])D-(\d+)(?![\w-])", m1plan) if int(d) not in logged]
    check("every D-n the M1 plan cites resolves in the decision log", not bad_d)
    check(
        "the eight discharged ids are each named in the M1 plan",
        all(o in m1plan for o in expected_obs),
    )
    check(
        "the five exit clauses are each named in the M1 plan",
        all(c in m1plan for c in EXIT_CLAUSES),
    )

    # --- the register, re-derived ----------------------------------------
    ids = [g["id"] for g in goals]
    check("the register has 13 micro-goal rows", len(goals) == 13)
    check(
        "register ids are unique and contiguous MG-001..MG-013",
        ids == ["MG-%03d" % i for i in range(1, 14)],
    )
    check("the M1 plan names every micro-goal id", all(i in m1plan for i in ids))
    red_ok = all(
        re.match(r"^(mutation-plan|mutation-1\.0):[a-z0-9_]+$", loc)
        or re.match(r"^(?:test:)?\S+::\w+::\w+$", loc)
        for g in goals
        for loc in g["red"].split()
    )
    green_ok = all(
        re.match(r"^(rule-plan|rule-m1):[a-z0-9_]+$", loc)
        or re.match(r"^(tool|evidence):\S+$", loc)
        for g in goals
        for loc in g["green"].split()
    )
    check("every red and green locator is well-formed", red_ok and green_ok)
    check(
        "every goal carries at least one red and one green",
        all(g["red"].strip() and g["green"].strip() for g in goals),
    )
    def test_path(loc):
        return loc[len("test:"):] if loc.startswith("test:") else loc

    check(
        "every test locator names an existing test method",
        all(
            (ROOT / test_path(t).split("::")[0]).exists()
            and t.split("::")[2] in read(test_path(t).split("::")[0])
            for g in goals
            for t in [g["test"]]
        ),
    )
    check(
        "every artifact exists",
        all((ROOT / g["artifact"]).exists() for g in goals),
    )

    discharges = set()
    outside = []
    for g in goals:
        for tok in g["discharges"].split():
            discharges.add(tok)
            if tok not in set(expected_obs) | EXIT_CLAUSES:
                outside.append("%s: %s" % (g["id"], tok))
    check("no discharge is outside M1's commitments", not outside)
    check(
        "every commitment of M1 is discharged by at least one goal",
        set(expected_obs) | EXIT_CLAUSES <= discharges,
    )

    # --- locator resolution, re-derived ----------------------------------
    plan_mutations = read("tools/plan_mutations.py")
    mut10 = read("tools/mutations.py")
    plan_rules = set(re.findall(r'"(plan_[a-z_]+)"', plan_mutations))
    mut10_rules = set(re.findall(r'"([a-z_]+)"', mut10)) - {"loom-1.0"}
    plan_falsifiers = read("evidence/plan/falsifiers.txt")
    falsifiers10 = read("evidence/falsifiers.txt")
    ok = True
    for g in goals:
        for loc in g["red"].split():
            if loc.startswith("mutation-plan:"):
                rule = loc.split(":")[1]
                if rule not in plan_rules:
                    ok = False
                elif not any(
                    ("rule=%s " % rule) in l and "RED-OBSERVED" in l
                    for l in plan_falsifiers.splitlines()
                ):
                    ok = False
            elif loc.startswith("mutation-1.0:"):
                if loc.split(":")[1] not in mut10_rules:
                    ok = False
    check("every mutation red resolves to a committed mutation and its red observation", ok)
    planlint_src = read("tools/planlint.py")
    planlint_rules = set(re.findall(r'"(plan_[a-z_]+)": rule_', planlint_src))
    m1lint_src = read("tools/m1planlint.py")
    m1lint_rules = set(re.findall(r'"(m1_[a-z_]+)": rule_', m1lint_src))
    ok = True
    for g in goals:
        for loc in g["green"].split():
            if loc.startswith("rule-plan:") and loc.split(":")[1] not in planlint_rules:
                ok = False
            if loc.startswith("rule-m1:") and loc.split(":")[1] not in m1lint_rules:
                ok = False
            if loc.split(":", 1)[0] in ("tool", "evidence") and not (ROOT / loc.split(":", 1)[1]).exists():
                ok = False
    check("every green locator resolves to a real rule or file", ok)

    # --- scope: every plan-manifest file is reached ----------------------
    def locator_path(loc):
        if loc.startswith(("tool:", "evidence:")):
            return loc.split(":", 1)[1]
        if loc.startswith("test:"):
            loc = loc[len("test:"):]
        if "::" in loc:
            return loc.split("::")[0]
        if loc.startswith("mutation-plan:"):
            return "tools/plan_mutations.py"
        if loc.startswith("mutation-1.0:"):
            return "tools/mutations.py"
        return None

    reached = set()
    for g in goals:
        for cell in (g["red"], g["green"], g["test"]):
            for loc in cell.split():
                rel = locator_path(loc)
                if rel and "/" in rel:
                    reached.add(rel)
        reached.add(g["artifact"])
    manifest_lines = read("evidence/plan/manifest.txt").splitlines()
    pinned = [l.split("  ", 1)[1] for l in manifest_lines]
    check("every file pinned by the plan manifest is reached by a goal", set(pinned) <= reached)

    # --- document table <-> register discharges, re-derived --------------
    doc_rows = {}
    for line in m1plan.splitlines():
        m = re.match(r"^\|\s*`(MG-\d{3})`\s*\|", line)
        if m:
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) >= 4:
                doc_rows[m.group(1)] = [
                    tok.strip("`") for tok in re.split(r"[,\s]+", cells[3]) if tok.strip("`")
                ]
    ok = all(
        g["id"] in doc_rows and set(doc_rows[g["id"]]) == set(g["discharges"].split())
        for g in goals
    )
    check("the document's micro-goal table agrees with the register's discharges", ok)

    # --- the falsification itself, re-derived from scratch -----------------
    M1_MUTATIONS = [
        ("m1_anchors", "loom-1.1-M1-plan.md",
         lambda t: t.replace("`OBS-024`", "`OBS-099`", 1)),
        ("m1_goals", "evidence/plan/m1-microgoals.tsv",
         lambda t: t.replace(
             "test_exit_2_on_an_unknown_rule\ttools/planlint.py\tthe CLI contract",
             "test_exit_2_on_an_unknown_rule\ttools/nonexistent.py\tthe CLI contract", 1)),
        ("m1_ordering", "evidence/plan/m1-microgoals.tsv",
         lambda t: t.replace("mutation-plan:plan_pointers", "mutation-plan:plan_nonexistent", 1)),
        ("m1_scope", "evidence/plan/m1-microgoals.tsv",
         lambda t: t.replace(
             "\tloom-1.1-plan.md\tsection coverage",
             "\tREADME.md\tsection coverage", 1)),
        ("m1_witness", "evidence/plan/obligations.tsv",
         lambda t: t.replace("tools/loomlint.py rule grammar", "tools/loomlint.py rule dialect", 1)),
        ("m1_mutations", "tools/m1plan_mutations.py",
         lambda t: t.replace('(\n        "m1_scope",', '(\n        "m1_scope_unused",', 1)),
    ]
    ok = True
    with tempfile.TemporaryDirectory() as td:
        for i, (rule, rel, transform) in enumerate(M1_MUTATIONS):
            src = ROOT / rel
            original = src.read_text(encoding="utf-8")
            if transform(original) == original:
                ok = False
                continue
            root = Path(td) / ("m%d" % i)
            shutil.copytree(ROOT, root, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            target = root / rel
            target.write_text(transform(original), encoding="utf-8")
            p2 = subprocess.run(
                [sys.executable, str(root / "tools/m1planlint.py"), "--root", str(root)],
                capture_output=True, text=True,
            )
            fails = re.findall(r"^\[FAIL\] (\S+)", p2.stdout, re.M)
            if p2.returncode != 1 or fails != [rule]:
                ok = False
    check(
        "every committed mutation, re-applied from scratch, reddens exactly its own rule",
        ok,
    )

    # --- the m1 mutation set, re-derived ---------------------------------
    m1_mutations_src = read("tools/m1plan_mutations.py")
    m1_mut_rules = re.findall(r'\(\s*\n\s*"(m1_[a-z_]+)"', m1_mutations_src)
    check(
        "the m1 mutation module carries exactly one committed mutation per rule",
        sorted(m1_mut_rules) == sorted(m1lint_rules) == sorted(set(m1_mut_rules)),
    )

    # --- fresh runs vs committed evidence --------------------------------
    rc, lint_out = fresh(["tools/m1planlint.py"])
    check("a fresh m1planlint run is green (exit 0)", rc == 0)
    committed = (EVIDENCE / "m1-gate-all.txt").read_text(encoding="utf-8")
    check("the committed m1-gate-all.txt is reproduced byte-for-byte", committed == lint_out)

    rc, falsify_out = fresh(["tools/m1plan_falsify.py"])
    check("a fresh m1plan_falsify run is green (exit 0)", rc == 0)
    check(
        "the committed m1-falsifiers.txt is reproduced byte-for-byte",
        (EVIDENCE / "m1-falsifiers.txt").read_text(encoding="utf-8") == falsify_out,
    )
    check(
        "the m1 falsifier suite reports 6 mutations, all red, local and non-vacuous",
        "mutations=6 red_observed=6 locality_ok=6 vacuous=0 refused=0" in falsify_out,
    )

    rc, det_out = fresh(["tools/m1plan_determinism.py"])
    check("the m1 determinism harness is green (exit 0)", rc == 0)
    check("the m1 harness reports no failed check", " fail=0" in det_out)

    # --- both manifests verify -------------------------------------------
    for name, rel, count in (
        ("plan", "evidence/plan/manifest.txt", 11),
        ("m1", "evidence/plan/m1-manifest.txt", 10),
    ):
        ok = True
        entries = read(rel).splitlines()
        if len(entries) != count:
            ok = False
        for entry in entries:
            digest, path = entry.split("  ", 1)
            p = ROOT / path
            if not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest() != digest:
                ok = False
        check("the %s manifest verifies (sha256, %d files)" % (name, count), ok)

    # --- the witness essentials, re-derived -------------------------------
    rc, planlint_out = fresh(["tools/planlint.py"])
    check("a fresh planlint run is green (exit 0)", rc == 0)
    check(
        "the committed gate-all.txt is reproduced byte-for-byte",
        (EVIDENCE / "gate-all.txt").read_text(encoding="utf-8") == planlint_out,
    )
    rc, out = fresh(["tools/falsify.py"])
    check("the 1.0 falsifier suite is 19/19 red", rc == 0 and "mutations=19 red_observed=19" in out)
    rc, out = fresh(["tools/loomlint.py"])
    check("a fresh loomlint run is green (exit 0)", rc == 0)
    rc, out = fresh(["validation/plan_independent_check.py"])
    check("the plan independent check passes", rc == 0 and "independent check: PASS" in out)

    loom_rules = set(re.findall(r'"([a-z_]+)": rule_', read("tools/loomlint.py")))
    rows = {}
    for line in ledger.splitlines()[1:]:
        if line.strip():
            cols = line.split("\t")
            rows[cols[0]] = cols
    ok = True
    for oid in expected_obs:
        m = re.match(r"^tools/loomlint\.py rule ([a-z_]+)$", rows[oid][6])
        if m:
            if m.group(1) not in loom_rules:
                ok = False
            elif not any(
                ("rule=%s " % m.group(1)) in l and "RED-OBSERVED" in l
                for l in falsifiers10.splitlines()
            ):
                ok = False
        elif rows[oid][6] == "tools/loomparse.py --gate":
            rc2, out2 = fresh(["tools/loomparse.py", "--gate"])
            if rc2 != 0 or out2 != read("evidence/gate-parse.txt"):
                ok = False
        elif rows[oid][6].startswith("evidence/"):
            text = read(rows[oid][6])
            for d in re.findall(r"[\[(]D-(\d+)[\])]", text):
                if int(d) not in logged:
                    ok = False
    check("every discharged OBS gate resolves, is green and has its committed red", ok)

    with open(ROOT / "evidence" / "plan" / "axioms.tsv", newline="", encoding="utf-8") as fh:
        axioms = list(csv.DictReader(fh, delimiter="\t"))
    check(
        "the axiom register has 3 registered parameters",
        len(axioms) == 3
        and {r["axiom"] for r in axioms}
        == {"loom_pinned_llvm_toolchain", "runtime_scheduler_interface", "runtime_allocator_interface"},
    )

    print()
    print("m1 independent check: %s (%d failures)" % ("PASS" if not FAILED else "FAIL", len(FAILED)))
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
