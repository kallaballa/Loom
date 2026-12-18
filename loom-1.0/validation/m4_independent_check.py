#!/usr/bin/env python3
"""m4_independent_check: re-derive every M4 plan gate from scratch.

Imports nothing from tools/ or validation/: the anchors, register,
ordering, scope, state-consistency, model closure, corpus refusal and
mutation checks are re-implemented here against the raw files, and the
committed evidence is verified against fresh runs of the committed tools
(used only as the reference artifacts). Prints one line per check and
exits 1 on any failure.
"""
import hashlib
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVIDENCE = ROOT / "evidence" / "plan"

FAILED = []
EXIT_CLAUSES = {
    "exit:termination",
    "exit:wrapperfalsifier",
    "exit:determinism",
}
EXPECTED_OBS = ["OBS-%03d" % n for n in (9, 10, 11, 18, 45)]
EXPECTED_ARTIFACTS = {
    "OBS-009": "loomcore/Totality.lean",
    "OBS-010": "loomcore/Totality.lean",
    "OBS-011": "loomcore/Totality.lean",
    "OBS-018": "loomcore/Evaluator.lean",
    "OBS-045": "loomcore/Evaluator.lean",
}
PINNED_REASONS = {
    "obs-009-application-argument.tsv": "discipline argument",
    "obs-010-integer-measure.tsv": "soundness relation",
    "obs-011-wrapper-admitted.tsv": "wrapper verdict",
    "obs-018-scheduler-order.tsv": "emission order",
    "obs-045-fuel-metering.tsv": "evaluator terminates",
}
PINNED_LAWS = {
    "obs-009-application-argument.tsv": "discipline-structural-only",
    "obs-010-integer-measure.tsv": "pattern-subterm-wellfounded",
    "obs-011-wrapper-admitted.tsv": "wrapper-falsifier-refused",
    "obs-018-scheduler-order.tsv": "emission-order-deterministic",
    "obs-045-fuel-metering.tsv": "stage0-eval-terminates",
}
EXPECTED_CELLS = {
    ("discipline", "argument"): "bare-pattern-binder",
    ("discipline", "scrutinee"): "parameter-or-earlier-structural-binder",
    ("discipline", "general-chain"): "returns-to-head-refused",
    ("discipline", "check"): "decidable-deterministic-cacheable",
    ("wrapper", "case"): "f(wrap(y))",
    ("wrapper", "verdict"): "refused",
    ("soundness", "relation"): "pattern-subterm",
    ("soundness", "wellfounded"): "yes",
    ("limit", "Int"): "not-inductive",
    ("limit", "integer-recursion"): "refused",
    ("limit", "fuel"): "none",
    ("limit", "termination-analysis"): "none",
    ("evaluator", "artifact"): "loomcore/Evaluator.lean",
    ("evaluator", "recursion"): "structural-over-syntax",
    ("evaluator", "terminates"): "yes",
    ("evaluator", "deterministic"): "yes",
    ("emission", "order"): "dataflow-source-order",
    ("emission", "pure-function-of-source"): "yes",
    ("consequence", "compilation-terminates"): "yes",
    ("consequence", "typechecking-decidable"): "yes",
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


def load_tsv(rel, ncols):
    rows = []
    for i, line in enumerate(read(rel).splitlines()):
        if i == 0 or not line.strip():
            continue
        cols = line.split("\t")
        rows.append(cols if len(cols) == ncols else None)
    return rows


def table_m4_discharges(plan_text):
    ids = []
    for line in plan_text.splitlines():
        if not re.match(r"^\|\s*`M4`\s*\|", line):
            continue
        for tok in re.split(r"[,\s]+", line.split("|")[3]):
            tok = tok.strip(",`")
            m = re.match(r"^OBS-(\d{3})$", tok)
            if m:
                ids.append(tok)
                continue
            m = re.match(r"^OBS-(\d{3})\s*[\u2013-]\s*(\d{3})$", tok)
            if m:
                ids.extend("OBS-%03d" % n for n in range(int(m.group(1)), int(m.group(2)) + 1))
                continue
            m = re.match(r"^(\d{3})\s*[\u2013-]\s*(\d{3})$", tok)
            if m:
                ids.extend("OBS-%03d" % n for n in range(int(m.group(1)), int(m.group(2)) + 1))
                continue
            if re.match(r"^\d{3}$", tok):
                ids.append("OBS-" + tok)
    return sorted(set(ids))


def model_rows(path):
    rows = []
    for i, line in enumerate(read(path).splitlines()):
        if i == 0 or not line.strip():
            continue
        cols = line.split("\t")
        if len(cols) == 3:
            rows.append(cols)
    return rows


def _d(rows):
    by = {}
    for kind, key, value in rows:
        by.setdefault(kind, {})[key] = value
    return by


def closure_findings(rows):
    """The model's totality and evaluator laws, re-derived independently."""
    f = []
    d = _d(rows)
    for (kind, key), expected in EXPECTED_CELLS.items():
        if d.get(kind, {}).get(key) != expected:
            f.append("%s %s %r" % (kind, key, d.get(kind, {}).get(key)))
    return f


def spec_findings(rows):
    """The model's agreement with the spec's own sentences, re-derived."""
    f = []
    spec = read("loom-1.0-spec.md")

    def section(num):
        m = re.search(r"^#{2,3} %s(?:\.|\s).*?$" % re.escape(num), spec, re.M)
        if not m:
            return ""
        rest = spec[m.end():]
        stop = re.compile(r"^## \d" if "." not in num else r"^#{2,3} \d", re.M)
        nxt = stop.search(rest)
        return rest[: nxt.start()] if nxt else rest

    def flat(num):
        return " ".join(re.sub(r"\s*\[D-\d+\]", "", section(num).replace("`", "")).split())

    for num, needle in (
        ("2.4", "A stage-0 call is structural when the argument it passes is a bare variable that a pattern of an enclosing match arm introduced, and the scrutinee of that match is itself a bare variable"),
        ("2.4", "A stage-0 function is refused when a general call chain returns to its own head"),
        ("2.4", "The wrapper case is the discipline's falsifier, and it is refused"),
        ("2.4", "The discipline is sound because the subterm relation is well-founded"),
        ("2.4", "Every admitted call passes a strict pattern-subterm of the previous argument"),
        ("2.4", "The stated limit: stage 0 does not recurse on Int"),
        ("2.4", "Int is not inductive"),
        ("2.4", "f(n - 1) is an operator expression and is refused"),
        ("2.4", "no fuel, no termination analysis, and no integer recursion at stage 0"),
        ("2.4", "in exchange for a check that is decidable, deterministic and cacheable"),
        ("2.4", "compilation terminates, and type checking is decidable"),
        ("2.4", "Stage-0 evaluation is therefore deterministic and cacheable"),
        ("2.10", "emission order is the deterministic dataflow order of stage-0 evaluation, and it is one total order over the emitted program and never a set of legal schedules"),
        ("2.10", "A compilation of a source that emits is a pure function of that source"),
        ("2.10", "two independent compilations of the same source produce byte-identical emitted output"),
        ("2.10", "an emitter may depend on a stage-0 value and on no stage-1 value"),
    ):
        if needle not in flat(num):
            f.append("spec %s: %r is not found" % (num, needle))
    if flat("2.4").count("The consequence the governing document already claims follows from the discipline and not from the check") != 2:
        f.append("spec 2.4: the F-M4-1 duplication is not exactly two")
    if "M4.1" not in flat("2.4"):
        f.append("spec 2.4: the retired M4.1 pointer is not found (F-M4-2)")
    return f


def main():
    m4plan = read("loom-1.1-M4-plan.md")
    plan = read("loom-1.1-plan.md")
    ledger = read("evidence/plan/obligations.tsv")
    decisions = read("loom-1.0-decisions.md")
    goals = load_tsv("evidence/plan/m4-microgoals.tsv", 8)
    ledger_rows = {}
    for line in ledger.splitlines()[1:]:
        if line.strip():
            cols = line.split("\t")
            ledger_rows[cols[0]] = cols

    ledger_m4 = sorted(o for o, c in ledger_rows.items() if len(c) == 7 and c[5] == "M4")
    check(
        "the ledger's M4 rows are exactly the five obligations",
        ledger_m4 == EXPECTED_OBS,
    )
    check(
        "the milestone table's M4 cell and the ledger agree exactly (no divergence)",
        table_m4_discharges(plan) == ledger_m4,
    )

    # --- the M4 plan document, re-derived --------------------------------
    logged = set(int(m) for m in re.findall(r"^## D-(\d+):", decisions, re.M))
    bad_obs = [o for o in re.findall(r"OBS-(\d{3})", m4plan) if "OBS-" + o not in ledger_rows]
    check("every OBS-n the M4 plan cites resolves in the ledger", not bad_obs)
    bad_d = [d for d in re.findall(r"(?<![\w-])D-(\d+)(?![\w-])", m4plan) if int(d) not in logged]
    check("every D-n the M4 plan cites resolves in the decision log", not bad_d)
    check("the five discharged ids are each named in the M4 plan",
          all(o in m4plan for o in EXPECTED_OBS))
    check("the three exit clauses are each named in the M4 plan",
          all(c in m4plan for c in EXIT_CLAUSES))
    bad_exit = [w for w in re.findall(r"exit:([a-z0-9]+)", m4plan) if "exit:" + w not in EXIT_CLAUSES]
    check("every exit clause the M4 plan cites is one of the three", not bad_exit)

    # --- the register, re-derived ----------------------------------------
    ids = [g[0] for g in goals if g]
    check("the register has 12 micro-goal rows and all rows are 8 columns",
          len(goals) == 12 and all(g is not None for g in goals))
    check("register ids are unique and contiguous MG-001..MG-012",
          ids == ["MG-%03d" % i for i in range(1, 13)])
    check("the M4 plan names every micro-goal id", all(i in m4plan for i in ids))
    red_ok = all(
        re.match(r"^(?:mutation-m4|mutation-goal):[a-z0-9_-]+$", loc)
        or re.match(r"^corpus:\S+\.tsv$", loc)
        or re.match(r"^goal-red:MG-\d{3}$", loc)
        for g in goals for loc in g[1].split()
    )
    green_ok = all(
        re.match(r"^(?:rule-m4|rule-plan|rule-m2|rule-m3):[a-z0-9_]+$", loc)
        or re.match(r"^goal-green:MG-\d{3}$", loc)
        or re.match(r"^(?:tool|evidence):\S+$", loc)
        for g in goals for loc in g[2].split()
    )
    state_ok = all(g[6] in ("red", "green") for g in goals)
    check("every red and green locator is well-formed and every state is red or green",
          red_ok and green_ok and state_ok)
    check("every goal carries at least one red and one green",
          all(g[1].strip() and g[2].strip() for g in goals))
    check(
        "every test locator names an existing test method",
        all(
            (ROOT / g[4].split("::")[0]).exists()
            and g[4].split("::")[2] in read(g[4].split("::")[0])
            for g in goals
        ),
    )
    check("every green goal's artifact exists",
          all((ROOT / g[5]).exists() for g in goals if g[6] == "green"))

    discharges = set()
    outside = []
    for g in goals:
        for tok in g[3].split():
            discharges.add(tok)
            if tok not in set(EXPECTED_OBS) | EXIT_CLAUSES:
                outside.append("%s: %s" % (g[0], tok))
    check("no discharge is outside M4's commitments", not outside)
    check("every commitment of M4 is discharged by at least one goal",
          set(EXPECTED_OBS) | EXIT_CLAUSES <= discharges)

    # --- the shape protocol, re-derived -----------------------------------
    ok = True
    for g in goals:
        gid, red, green, state = g[0], g[1].split(), g[2].split(), g[6]
        if state == "red" and ("goal-red:%s" % gid) not in red:
            ok = False
        if state == "green":
            if ("goal-red:%s" % gid) in red or ("goal-green:%s" % gid) not in green:
                ok = False
    check("the register obeys the red-to-green protocol shape", ok)

    # --- the model and the corpus, re-derived -----------------------------
    rows = model_rows("evidence/plan/m4-model.tsv")
    check("the committed model is closed under the totality and evaluator laws",
          closure_findings(rows) == [])
    check("the committed model agrees with the spec's own sentences and the F-M4-1/F-M4-2 pins",
          spec_findings(rows) == [])
    refused = 0
    reasons_ok = True
    corpus_files = sorted(p.name for p in (ROOT / "evidence/plan/m4-corpus").iterdir())
    for name in corpus_files:
        mrows = model_rows("evidence/plan/m4-corpus/" + name)
        findings = closure_findings(mrows) + spec_findings(mrows)
        refused += 1 if findings else 0
        # F-M4-4's repair: the refusal's *reason* is re-derived, not just
        # its label — the finding the pinned law names must be present in
        # the from-scratch closure re-derivation, so a mutant refused under
        # the wrong law (or an evidence file edited to match one) reddens
        # the independent check, not only the mirror.
        if not any(x.startswith(PINNED_REASONS[name]) for x in findings):
            reasons_ok = False
    check("every corpus input is refused by the independent closure re-derivation",
          refused == len(corpus_files) and len(corpus_files) == 5)
    check("every corpus refusal's reason matches its pinned law (re-derived)",
          reasons_ok)
    corpus_ev = read("evidence/plan/m4-corpus.txt")
    check("the committed corpus evidence refuses all five inputs",
          "refused=5 accepted=0" in corpus_ev
          and all(("corpus=%s " % n) in corpus_ev for n in corpus_files))
    laws = re.findall(r"corpus=(\S+) REFUSED verdict=FAIL law=(\S+)$", corpus_ev, re.M)
    check("every corpus refusal names its pinned law",
          dict(laws) == PINNED_LAWS and len(laws) == 5)

    # --- the mutation sets, re-derived -------------------------------------
    m4_mut_rules = re.findall(r'\(\s*\n\s*"(m4_[a-z_]+)"', read("tools/m4plan_mutations.py"))
    m4lint_rules = set(re.findall(r'"(m4_[a-z_]+)": rule_', read("tools/m4planlint.py")))
    check(
        "the m4 mutation module carries exactly one committed mutation per rule",
        sorted(m4_mut_rules) == sorted(m4lint_rules) == sorted(set(m4_mut_rules)),
    )
    goal_falsifiers = re.findall(r'\(\s*\n\s*"(m4-mg-\d{3}-[a-z0-9-]+)",\s*\n\s*"(MG-\d{3})"',
                                 read("tools/m4goal_mutations.py"))
    green_goals = {g[0] for g in goals if g[6] == "green"}
    check("every green goal carries exactly one committed falsifier and red goals none",
          {m[1] for m in goal_falsifiers} == green_goals)

    # --- the ledger rows and the D-63 pin ----------------------------------
    ok = True
    for oid in EXPECTED_OBS:
        row = ledger_rows.get(oid)
        if row is None or row[5] != "M4" or not (row[6].startswith("loomcore/") and row[6].endswith(".lean")):
            ok = False
    check("every discharged OBS row is an M4 ledger row with a loomcore artifact", ok)
    check("the five artifacts are exactly Totality.lean and Evaluator.lean (the D-63 pin)",
          {o: ledger_rows[o][6] for o in EXPECTED_OBS} == EXPECTED_ARTIFACTS)
    d63 = re.search(r"^## D-63:.*?(?=^## D-64:)", decisions, re.M | re.S)
    check("the D-63 entry names loomcore/Evaluator.lean",
          d63 is not None and "loomcore/Evaluator.lean" in d63.group(0))
    with open(ROOT / "evidence" / "plan" / "axioms.tsv", encoding="utf-8") as fh:
        axioms = [l.split("\t")[0] for l in fh.read().splitlines()[1:] if l.strip()]
    check(
        "the axiom register carries the three registered parameters",
        axioms == ["loom_pinned_llvm_toolchain", "runtime_scheduler_interface", "runtime_allocator_interface"],
    )

    # --- fresh runs vs committed evidence ---------------------------------
    rc, lint_out = fresh(["tools/m4planlint.py"])
    check("a fresh m4planlint run is green (exit 0)", rc == 0)
    committed = (EVIDENCE / "m4-gate-all.txt").read_text(encoding="utf-8")
    check("the committed m4-gate-all.txt is reproduced byte-for-byte",
          re.sub(r"^root: .*$", "root: x", committed, flags=re.M)
          == re.sub(r"^root: .*$", "root: x", lint_out, flags=re.M))

    committed_f = (EVIDENCE / "m4-falsifiers.txt").read_text(encoding="utf-8")
    rc, falsify_out = fresh(["tools/m4plan_falsify.py"])
    check("a fresh m4plan_falsify run is green (exit 0)", rc == 0)
    check("the committed m4-falsifiers.txt is reproduced byte-for-byte (read before the run)",
          committed_f == falsify_out)
    green_n = len([g for g in goals if g[6] == "green"])
    check("the falsifier suite reports the derived count of mutations, all red and surgical",
          ("mutations=%d red_observed=%d not_observed=0 locality_exact=%d locality_violations=0"
           % (6 + green_n, 6 + green_n, 6 + green_n)) in falsify_out
          and all("locality=EXACT" in l for l in committed_f.splitlines() if "RED-OBSERVED" in l))

    committed_g = (EVIDENCE / "m4-goals.txt").read_text(encoding="utf-8")
    rc, goals_out = fresh(["tools/m4goals.py", str(ROOT)])
    check("a fresh m4goals run agrees with the register (exit 0)", rc == 0)
    check("the committed m4-goals.txt is reproduced byte-for-byte (read before the run)",
          committed_g == goals_out)
    live = {l.split()[0]: l.split()[1].split("=")[1] for l in goals_out.splitlines()
            if l.startswith("MG-")}
    check("every register state matches the live observation",
          all(live[g[0]] == g[6] for g in goals))

    committed_d = (EVIDENCE / "m4-drill.txt").read_text(encoding="utf-8")
    rc, drill_out = fresh(["tools/m4drill.py"])
    check("a fresh protocol drill is green (exit 0)", rc == 0)
    check("the committed m4-drill.txt is reproduced byte-for-byte (read before the run)",
          committed_d == drill_out)
    check("the drill accepts the correct flip and refuses all nine deviations",
          "drill=d01-correct-flip result=PASS red_rules=0" in drill_out
          and "summary: drills=10 pass=10 fail=0" in drill_out)
    drill_ids = [l.split()[0] for l in drill_out.splitlines() if l.startswith("drill=")]
    check("the drill record names the ten committed scenarios in order",
          drill_ids == ["drill=" + d for d in (
              "d01-correct-flip", "d02-green-without-falsifier", "d03-green-keeping-goal-red",
              "d04-red-with-premature-falsifier", "d05-red-without-goal-red", "d06-green-without-goal-green",
              "d07-stale-goal-evidence", "d08-silent-green", "d09-tampered-goal-evidence",
              "d10-tampered-corpus-evidence")])
    committed_u = (EVIDENCE / "m4-dump.txt").read_text(encoding="utf-8")
    rc, dump_out = fresh(["tools/m4model.py", "--dump"])
    check("a fresh m4model dump run is green and the committed m4-dump.txt is reproduced byte-for-byte",
          rc == 0 and committed_u == dump_out)
    d2 = _d(rows)
    expected_dump = "\n".join([
        "discipline: argument %s scrutinee %s general-chain %s check %s" % (
            d2.get("discipline", {}).get("argument", ""), d2.get("discipline", {}).get("scrutinee", ""),
            d2.get("discipline", {}).get("general-chain", ""), d2.get("discipline", {}).get("check", "")),
        "wrapper: case %s verdict %s" % (
            d2.get("wrapper", {}).get("case", ""), d2.get("wrapper", {}).get("verdict", "")),
        "soundness: relation %s wellfounded %s" % (
            d2.get("soundness", {}).get("relation", ""), d2.get("soundness", {}).get("wellfounded", "")),
        "limit: Int %s integer-recursion %s fuel %s analysis %s" % (
            d2.get("limit", {}).get("Int", ""), d2.get("limit", {}).get("integer-recursion", ""),
            d2.get("limit", {}).get("fuel", ""), d2.get("limit", {}).get("termination-analysis", "")),
        "evaluator: artifact %s recursion %s terminates %s deterministic %s" % (
            d2.get("evaluator", {}).get("artifact", ""), d2.get("evaluator", {}).get("recursion", ""),
            d2.get("evaluator", {}).get("terminates", ""), d2.get("evaluator", {}).get("deterministic", "")),
        "emission: order %s pure-function-of-source %s" % (
            d2.get("emission", {}).get("order", ""), d2.get("emission", {}).get("pure-function-of-source", "")),
        "consequence: compilation-terminates %s typechecking-decidable %s" % (
            d2.get("consequence", {}).get("compilation-terminates", ""),
            d2.get("consequence", {}).get("typechecking-decidable", "")),
    ]) + "\n"
    check("the committed dump rendering is re-derived from the model independently",
          committed_u == expected_dump)

    rc, det_out = fresh(["tools/m4plan_determinism.py"])
    check("the m4 determinism harness is green (exit 0)", rc == 0)
    check("the m4 harness reports no failed check", " fail=0" in det_out)

    # --- the manifests verify ---------------------------------------------
    for name, rel, count in (
        ("m4", "evidence/plan/m4-manifest.txt", 24),
        ("m3", "evidence/plan/m3-manifest.txt", 30),
        ("m2", "evidence/plan/m2-manifest.txt", 35),
        ("m1", "evidence/plan/m1-manifest.txt", 10),
        ("plan", "evidence/plan/manifest.txt", 11),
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

    # --- the parent sets, through their committed records ------------------
    for rel in (
        "evidence/plan/m1-gate-determinism.txt",
        "evidence/plan/gate-determinism.txt",
        "evidence/plan/m2-gate-determinism.txt",
        "evidence/plan/m3-gate-determinism.txt",
    ):
        check("the committed %s holds fail=0" % rel.split("/")[-1], "fail=0" in read(rel))
    rc, out = fresh(["tools/loomlint.py"])
    check("a fresh loomlint run is green (exit 0)", rc == 0)
    rc, out = fresh(["tools/planlint.py"])
    check("a fresh planlint run is green (exit 0)", rc == 0)
    rc, out = fresh(["tools/m1planlint.py"])
    check("a fresh m1planlint run is green (exit 0)", rc == 0)
    rc, out = fresh(["tools/m2planlint.py"])
    check("a fresh m2planlint run is green (exit 0)", rc == 0)
    rc, out = fresh(["tools/m3planlint.py"])
    check("a fresh m3planlint run is green (exit 0)", rc == 0)

    print()
    print("m4 independent check: %s (%d failures)" % ("PASS" if not FAILED else "FAIL", len(FAILED)))
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
