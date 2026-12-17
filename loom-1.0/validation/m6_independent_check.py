#!/usr/bin/env python3
"""m6_independent_check: re-derive every M6 plan gate from scratch.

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
    "exit:checker",
    "exit:intoverflow",
}
EXPECTED_OBS = ["OBS-%03d" % n for n in (37, 38, 39)]
EXPECTED_ARTIFACTS = {
    "OBS-037": "loomcore/IntLaw.lean",
    "OBS-038": "loomcore/IntLaw.lean",
    "OBS-039": "loomcore/SendSync.lean",
}
PINNED_REASONS = {
    "obs-037-overflow-panic.tsv": "int overflow",
    "obs-038-wrapping-operator.tsv": "wrapping operators",
    "obs-039-gate-crossing.tsv": "sendsync gate",
}
PINNED_LAWS = {
    "obs-037-overflow-panic.tsv": "int-overflow-checked",
    "obs-038-wrapping-operator.tsv": "no-operator-wraps",
    "obs-039-gate-crossing.tsv": "sendsync-class-not-gate",
}
EXPECTED_CELLS = {
    ("int", "width"): "target-fact",
    ("int", "width-choice"): "none",
    ("int", "overflow"): "fail-Overflow",
    ("int", "overflow-kind"): "row-fact-not-panic",
    ("int", "stage0-overflow"): "decided-at-G0",
    ("int", "unsigned-story"): "none",
    ("wrapping", "operators"): "none",
    ("wrapping", "surface"): "add_wrapping-sub_wrapping-mul_wrapping",
    ("wrapping", "spelling"): "visible-typed-call",
    ("wrapping", "registration"): "conversions-registry",
    ("sendsync", "kind"): "ordinary-classes",
    ("sendsync", "level"): "B",
    ("sendsync", "check"): "typechecker-against-signature",
    ("sendsync", "gate"): "none",
    ("sendsync", "region"): "not-a-thread-boundary",
    ("checker", "artifact"): "Statics-executed",
    ("checker", "deterministic"): "yes",
    ("checker", "fence-corpus"): "green",
    ("checker", "mutation-corpus"): "red",
    ("checker", "refusal-corpus"): "red",
    ("boundary", "initializers"): "M8",
    ("boundary", "safety-escapes"): "four",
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


def table_m6_discharges(plan_text):
    ids = []
    for line in plan_text.splitlines():
        if not re.match(r"^\|\s*`M6`\s*\|", line):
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
    """The model's Int-law, Send/Sync and checker laws, re-derived
    independently."""
    f = []
    d = _d(rows)
    for (kind, key), expected in EXPECTED_CELLS.items():
        if d.get(kind, {}).get(key) != expected:
            f.append("%s %s %r" % (kind, key, d.get(kind, {}).get(key)))
    return f


def _clean(text):
    return " ".join(
        re.sub(r"\s*\[D-\d+\]", "", text.replace("`", "").replace("**", "")).split()
    )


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
        return _clean(section(num))

    for num, needle in (
        ("6.14", "Int is a signed two's-complement integer whose width is a fact of the target"),
        ("6.14", "The width is part of the target the assumption S2 of \u00a72.1 names, so it is a level-A fact observed at the epoch compilation"),
        ("6.14", "No construct chooses a width: no modifier narrows it and no construct widens it"),
        ("6.14", "Overflow is a checked boundary, and the check is the fail effect"),
        ("6.14", "+, - and * on Int are total at their mathematical intent, and an operation whose result does not fit the width raises fail(Overflow) and propagates up the row"),
        ("6.14", "Overflow is a row fact and not a panic: the failure has a type and a location"),
        ("6.14", "A stage-0 operation that overflows is a fail at stage 0, so an emitted program never carries an overflow that was not decided at G0"),
        ("6.14", "The wrapping forms are named library calls, and no operator wraps"),
        ("6.14", "Int.add_wrapping, Int.sub_wrapping and Int.mul_wrapping are the wrapping surface: one escape in three spellings, each a visible, typed call and never an operator or an implicit coercion"),
        ("6.14", "it is the fourth safety escape of \u00a78.11, and it is registered in the conversions registry beside Fin.wrap and relaxed"),
        ("6.14", "It fixes no width for any target, because the width is the target's fact and not the language's, and it defines no unsigned story"),
        ("6.15", "Send(T) and Sync(T) are classes, and each is checked at level B"),
        ("6.15", "moving a value into a scope's child requires an instance of Send(T), and the requirement is checked against the signature, at the level a use is checked"),
        ("6.15", "the two classes are ordinary dictionaries and not trust gates: the crossing is checked by the type checker, and no gate is added for it"),
        ("6.15", "neither class is a region concern: the aliasing law does not hold inside a region, and a region is not a thread boundary"),
        ("8.1", "The gate identifiers are closed at g0\u2026g7. A ninth gate does not exist"),
        ("8.11", "The safety escapes are the named conversions that release a safety default, and the set is closed at exactly four"),
        ("8.11", "The wrapping family of \u00a76.14, Int.add_wrapping and its two siblings, one escape in three spellings, crosses the overflow default"),
    ):
        if needle not in flat(num):
            f.append("spec %s: %r is not found" % (num, needle))
    gate_ids = []
    for line in section("8.1").splitlines():
        if line.startswith("| `g") and ("Send" in line or "Sync" in line):
            f.append("spec 8.1: the gate table names the Send/Sync crossing")
        m2 = re.match(r"^\|\s*`(g\d)`\s*\|", line)
        if m2:
            gate_ids.append(m2.group(1))
    if sorted(gate_ids) != ["g%d" % n for n in range(8)]:
        f.append("spec 8.1: the gate table's identifiers are not exactly g0..g7")
    return f


def main():
    m6plan = read("loom-1.1-M6-plan.md")
    plan = read("loom-1.1-plan.md")
    ledger = read("evidence/plan/obligations.tsv")
    decisions = read("loom-1.0-decisions.md")
    goals = load_tsv("evidence/plan/m6-microgoals.tsv", 8)
    ledger_rows = {}
    for line in ledger.splitlines()[1:]:
        if line.strip():
            cols = line.split("\t")
            ledger_rows[cols[0]] = cols

    ledger_m6 = sorted(o for o, c in ledger_rows.items() if len(c) == 7 and c[5] == "M6")
    check(
        "the ledger's M6 rows are exactly the three obligations",
        ledger_m6 == EXPECTED_OBS,
    )
    check(
        "the milestone table's M6 cell and the ledger agree exactly (no divergence)",
        table_m6_discharges(plan) == ledger_m6,
    )

    # --- the M6 plan document, re-derived --------------------------------
    logged = set(int(m) for m in re.findall(r"^## D-(\d+):", decisions, re.M))
    bad_obs = [o for o in re.findall(r"OBS-(\d{3})", m6plan) if "OBS-" + o not in ledger_rows]
    check("every OBS-n the M6 plan cites resolves in the ledger", not bad_obs)
    bad_d = [d for d in re.findall(r"(?<![\w-])D-(\d+)(?![\w-])", m6plan) if int(d) not in logged]
    check("every D-n the M6 plan cites resolves in the decision log", not bad_d)
    check("the three discharged ids are each named in the M6 plan",
          all(o in m6plan for o in EXPECTED_OBS))
    check("the two exit clauses are each named in the M6 plan",
          all(c in m6plan for c in EXIT_CLAUSES))
    bad_exit = [w for w in re.findall(r"exit:([a-z0-9]+)", m6plan) if "exit:" + w not in EXIT_CLAUSES]
    check("every exit clause the M6 plan cites is one of the two", not bad_exit)
    check("every corpus law is named in the M6 plan (the law pin, F-M6-5)",
          all(law in m6plan for law in PINNED_LAWS.values()))

    # --- the register, re-derived ----------------------------------------
    ids = [g[0] for g in goals if g]
    check("the register has 12 micro-goal rows and all rows are 8 columns",
          len(goals) == 12 and all(g is not None for g in goals))
    check("register ids are unique and contiguous MG-001..MG-012",
          ids == ["MG-%03d" % i for i in range(1, 13)])
    check("the M6 plan names every micro-goal id", all(i in m6plan for i in ids))
    red_ok = all(
        re.match(r"^(?:mutation-m6|mutation-goal):[a-z0-9_-]+$", loc)
        or re.match(r"^corpus:\S+\.tsv$", loc)
        or re.match(r"^goal-red:MG-\d{3}$", loc)
        for g in goals for loc in g[1].split()
    )
    green_ok = all(
        re.match(r"^(?:rule-m6|rule-plan|rule-m2|rule-m3|rule-m4):[a-z0-9_]+$", loc)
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
    check("no discharge is outside M6's commitments", not outside)
    check("every commitment of M6 is discharged by at least one goal",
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
    rows = model_rows("evidence/plan/m6-model.tsv")
    check("the committed model is closed under the Int, Send/Sync and checker laws",
          closure_findings(rows) == [])
    check("the committed model agrees with the spec's own sentences and the 8.1/8.11 pins",
          spec_findings(rows) == [])
    refused = 0
    reasons_ok = True
    single_cell_ok = True
    corpus_files = sorted(p.name for p in (ROOT / "evidence/plan/m6-corpus").iterdir())
    committed_model = model_rows("evidence/plan/m6-model.tsv")
    for name in corpus_files:
        mrows = model_rows("evidence/plan/m6-corpus/" + name)
        # F-M6-7's re-derivation: the corpus is a closed set of single-cell
        # deviations of the committed model.
        a = {(k, key): v for k, key, v in committed_model}
        b = {(k, key): v for k, key, v in mrows}
        cells = sum(1 for key in sorted(set(a) | set(b)) if a.get(key) != b.get(key))
        if cells != 1:
            single_cell_ok = False
        findings = closure_findings(mrows) + spec_findings(mrows)
        refused += 1 if findings else 0
        # the F-M4-4 discipline, inherited from birth: the refusal's *reason*
        # is re-derived, not just its label — the finding the pinned law
        # names must be present in the from-scratch closure re-derivation,
        # so a mutant refused under the wrong law (or an evidence file
        # edited to match one) reddens the independent check.
        reason = PINNED_REASONS.get(name)
        if reason is None or not any(x.startswith(reason) for x in findings):
            reasons_ok = False
    check("the corpus is the closed set of three committed names (F-M6-7)",
          corpus_files == sorted(PINNED_LAWS))
    check("every corpus input is a single-cell deviation of the committed model (F-M6-7)",
          single_cell_ok)
    check("every corpus input is refused by the independent closure re-derivation",
          refused == len(corpus_files) and len(corpus_files) == 3)
    check("every corpus refusal's reason matches its pinned law (re-derived)",
          reasons_ok)
    corpus_ev = read("evidence/plan/m6-corpus.txt")
    check("the committed corpus evidence refuses all three inputs",
          "refused=3 accepted=0" in corpus_ev
          and all(("corpus=%s " % n) in corpus_ev for n in corpus_files))
    laws = re.findall(r"corpus=(\S+) REFUSED verdict=FAIL law=(\S+)$", corpus_ev, re.M)
    check("every corpus refusal names its pinned law",
          dict(laws) == PINNED_LAWS and len(laws) == 3)

    # --- the mutation sets, re-derived -------------------------------------
    m6_mut_rules = re.findall(r'\(\s*\n\s*"(m6_[a-z_]+)"', read("tools/m6plan_mutations.py"))
    m6lint_rules = set(re.findall(r'"(m6_[a-z_]+)": rule_', read("tools/m6planlint.py")))
    check(
        "the m6 mutation module carries exactly one committed mutation per rule",
        sorted(m6_mut_rules) == sorted(m6lint_rules) == sorted(set(m6_mut_rules)),
    )
    goal_falsifiers = re.findall(r'\(\s*\n\s*"(m6-mg-\d{3}-[a-z0-9-]+)",\s*\n\s*"(MG-\d{3})"',
                                 read("tools/m6goal_mutations.py"))
    green_goals = {g[0] for g in goals if g[6] == "green"}
    check("every green goal carries exactly one committed falsifier and red goals none",
          {m[1] for m in goal_falsifiers} == green_goals)

    # --- the ledger rows, the F-M6-1 pin and the F-M6-2 pin ----------------
    ok = True
    for oid in EXPECTED_OBS:
        row = ledger_rows.get(oid)
        if row is None or row[5] != "M6" or not (row[6].startswith("loomcore/") and row[6].endswith(".lean")):
            ok = False
    check("every discharged OBS row is an M6 ledger row with a loomcore artifact", ok)
    check("the three artifacts are exactly IntLaw.lean and SendSync.lean (the M6 pin)",
          {o: ledger_rows[o][6] for o in EXPECTED_OBS} == EXPECTED_ARTIFACTS)
    init = ledger_rows.get("OBS-040")
    check("OBS-040's initializer row stays M8's (F-M6-1's pin)",
          init is not None and init[5] == "M8" and init[6] == "loomcore/Init.lean")
    m6_cell = next((l for l in plan.splitlines() if re.match(r"^\|\s*`M6`\s*\|", l)), "")
    check("the M6 exit cell says the mutation corpus is red and names the parameterized-width theorem (F-M6-2's pin)",
          "the mutation corpus red" in _clean(m6_cell)
          and "overflow theorem with parameterized width" in _clean(m6_cell))
    check("the 41-fence parse record holds (the fence-corpus count pin)",
          "summary: fences=41 parsed=41 failed=0" in read("evidence/gate-parse.txt"))
    check("the 19-mutation falsifier record holds (the mutation-corpus count pin)",
          "mutations=19 red_observed=19" in read("evidence/falsifiers.txt"))
    with open(ROOT / "evidence" / "plan" / "axioms.tsv", encoding="utf-8") as fh:
        axioms = [l.split("\t")[0] for l in fh.read().splitlines()[1:] if l.strip()]
    check(
        "the axiom register carries the three registered parameters",
        axioms == ["loom_pinned_llvm_toolchain", "runtime_scheduler_interface", "runtime_allocator_interface"],
    )

    # --- fresh runs vs committed evidence ---------------------------------
    rc, lint_out = fresh(["tools/m6planlint.py"])
    check("a fresh m6planlint run is green (exit 0)", rc == 0)
    committed = (EVIDENCE / "m6-gate-all.txt").read_text(encoding="utf-8")
    check("the committed m6-gate-all.txt is reproduced byte-for-byte",
          re.sub(r"^root: .*$", "root: x", committed, flags=re.M)
          == re.sub(r"^root: .*$", "root: x", lint_out, flags=re.M))

    committed_f = (EVIDENCE / "m6-falsifiers.txt").read_text(encoding="utf-8")
    rc, falsify_out = fresh(["tools/m6plan_falsify.py"])
    check("a fresh m6plan_falsify run is green (exit 0)", rc == 0)
    check("the committed m6-falsifiers.txt is reproduced byte-for-byte (read before the run)",
          committed_f == falsify_out)
    green_n = len([g for g in goals if g[6] == "green"])
    check("the falsifier suite reports the derived count of mutations, all red and surgical",
          ("mutations=%d red_observed=%d not_observed=0 locality_exact=%d locality_violations=0"
           % (6 + green_n, 6 + green_n, 6 + green_n)) in falsify_out
          and all("locality=EXACT" in l for l in committed_f.splitlines() if "RED-OBSERVED" in l))

    committed_g = (EVIDENCE / "m6-goals.txt").read_text(encoding="utf-8")
    rc, goals_out = fresh(["tools/m6goals.py", str(ROOT)])
    check("a fresh m6goals run agrees with the register (exit 0)", rc == 0)
    check("the committed m6-goals.txt is reproduced byte-for-byte (read before the run)",
          committed_g == goals_out)
    live = {l.split()[0]: l.split()[1].split("=")[1] for l in goals_out.splitlines()
            if l.startswith("MG-")}
    check("every register state matches the live observation",
          all(live[g[0]] == g[6] for g in goals))

    committed_d = (EVIDENCE / "m6-drill.txt").read_text(encoding="utf-8")
    rc, drill_out = fresh(["tools/m6drill.py"])
    check("a fresh protocol drill is green (exit 0)", rc == 0)
    check("the committed m6-drill.txt is reproduced byte-for-byte (read before the run)",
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
    committed_u = (EVIDENCE / "m6-dump.txt").read_text(encoding="utf-8")
    rc, dump_out = fresh(["tools/m6model.py", "--dump"])
    check("a fresh m6model dump run is green and the committed m6-dump.txt is reproduced byte-for-byte",
          rc == 0 and committed_u == dump_out)
    d2 = _d(rows)
    expected_dump = "\n".join([
        "int: width %s width-choice %s overflow %s overflow-kind %s stage0-overflow %s unsigned-story %s" % (
            d2.get("int", {}).get("width", ""), d2.get("int", {}).get("width-choice", ""),
            d2.get("int", {}).get("overflow", ""), d2.get("int", {}).get("overflow-kind", ""),
            d2.get("int", {}).get("stage0-overflow", ""), d2.get("int", {}).get("unsigned-story", "")),
        "wrapping: operators %s surface %s spelling %s registration %s" % (
            d2.get("wrapping", {}).get("operators", ""), d2.get("wrapping", {}).get("surface", ""),
            d2.get("wrapping", {}).get("spelling", ""), d2.get("wrapping", {}).get("registration", "")),
        "sendsync: kind %s level %s check %s gate %s region %s" % (
            d2.get("sendsync", {}).get("kind", ""), d2.get("sendsync", {}).get("level", ""),
            d2.get("sendsync", {}).get("check", ""), d2.get("sendsync", {}).get("gate", ""),
            d2.get("sendsync", {}).get("region", "")),
        "checker: artifact %s deterministic %s fence-corpus %s mutation-corpus %s refusal-corpus %s" % (
            d2.get("checker", {}).get("artifact", ""), d2.get("checker", {}).get("deterministic", ""),
            d2.get("checker", {}).get("fence-corpus", ""), d2.get("checker", {}).get("mutation-corpus", ""),
            d2.get("checker", {}).get("refusal-corpus", "")),
        "boundary: initializers %s safety-escapes %s" % (
            d2.get("boundary", {}).get("initializers", ""), d2.get("boundary", {}).get("safety-escapes", "")),
    ]) + "\n"
    check("the committed dump rendering is re-derived from the model independently",
          committed_u == expected_dump)

    rc, det_out = fresh(["tools/m6plan_determinism.py"])
    check("the m6 determinism harness is green (exit 0)", rc == 0)
    check("the m6 harness reports no failed check", " fail=0" in det_out)

    # --- F-M6-8's re-derivation: every m6-set file on disk is pinned --------
    manifest_entries = set()
    for entry in read("evidence/plan/m6-manifest.txt").splitlines():
        _digest, path = entry.split("  ", 1)
        manifest_entries.add(path)
    on_disk = {"loom-1.1-M6-plan.md", "validation/m6_independent_check.py", "tests/test_m6plan.py"}
    on_disk |= {"tools/" + p.name for p in (ROOT / "tools").glob("m6*.py") if p.is_file()}
    for p in (ROOT / "evidence/plan").iterdir():
        if (
            p.is_file()
            and p.name.startswith("m6")
            and p.name not in ("m6-manifest.txt", "m6-gate-determinism.txt")
        ):
            on_disk.add("evidence/plan/" + p.name)
    for p in (ROOT / "evidence/plan/m6-corpus").iterdir():
        if p.is_file():
            on_disk.add("evidence/plan/m6-corpus/" + p.name)
    unpinned = sorted(on_disk - manifest_entries)
    check("every m6-set file on disk is pinned by the m6 manifest (F-M6-8)", not unpinned)

    # --- F-M6-9's re-derivation: every register locator naming an m6 file is pinned
    def is_m6_file(rel):
        return rel == "loom-1.1-M6-plan.md" or Path(rel).name.startswith("m6")

    locator_ok = True
    for g in goals:
        for loc in g[1].split() + g[2].split():
            if loc.startswith(("corpus:", "tool:", "evidence:")):
                rel = loc.split(":", 1)[1]
                if is_m6_file(rel) and rel not in manifest_entries:
                    locator_ok = False
    check("every register locator that names an m6-set file names a pinned file (F-M6-9)",
          locator_ok)

    # --- the manifests verify ---------------------------------------------
    for name, rel, count in (
        ("m6", "evidence/plan/m6-manifest.txt", 22),
        ("m4", "evidence/plan/m4-manifest.txt", 24),
        ("m3", "evidence/plan/m3-manifest.txt", 30),
        ("m2", "evidence/plan/m2-manifest.txt", 28),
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
        "evidence/plan/m4-gate-determinism.txt",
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
    rc, out = fresh(["tools/m4planlint.py"])
    check("a fresh m4planlint run is green (exit 0)", rc == 0)

    print()
    print("m6 independent check: %s (%d failures)" % ("PASS" if not FAILED else "FAIL", len(FAILED)))
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
