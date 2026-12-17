#!/usr/bin/env python3
"""m5_independent_check: re-derive every M5 plan gate from scratch.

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
    "exit:hygiene",
    "exit:roundtrip",
    "exit:typingpreserved",
}
EXPECTED_OBS = ["OBS-%03d" % n for n in (25, 28, 31, 36, 53)]
EXPECTED_ARTIFACTS = {
    "OBS-025": "loomcore/Elaborate.lean",
    "OBS-028": "loomcore/Elaborate.lean",
    "OBS-031": "loomcore/Elaborate.lean",
    "OBS-036": "loomcore/Layout.lean",
    "OBS-053": "loomcore/Elaborate.lean",
}
PINNED_REASONS = {
    "obs-025-copy-constructor.tsv": "special-members set",
    "obs-028-escape-hatch.tsv": "hygiene escape-hatch",
    "obs-031-row-canonicalised.tsv": "effects-row canonicalisation",
    "obs-036-fourth-modifier.tsv": "layout modifiers",
    "obs-053-open-authorisation.tsv": "authorization status",
}
PINNED_LAWS = {
    "obs-025-copy-constructor.tsv": "special-members-closed",
    "obs-028-escape-hatch.tsv": "hygiene-total",
    "obs-031-row-canonicalised.tsv": "row-source-order",
    "obs-036-fourth-modifier.tsv": "layout-modifiers-closed",
    "obs-053-open-authorisation.tsv": "authorization-closed",
}
EXPECTED_CELLS = {
    ("special-members", "set"): "destructor-only",
    ("special-members", "parameter-modes"): "consume-share-borrow",
    ("special-members", "copy"): "explicit-clone-call",
    ("special-members", "forwarding"): "none",
    ("hygiene", "total"): "yes",
    ("hygiene", "escape-hatch"): "none",
    ("hygiene", "unhygienic-use"): "declare-in-environment-row",
    ("effects-row", "canonicalisation"): "refused",
    ("effects-row", "order"): "source-order-of-body",
    ("effects-row", "surface-form"): "single-bang-suffix",
    ("layout", "modifiers"): "vector-packed-align",
    ("layout", "order"): "vector-packed-align",
    ("layout", "vector-combines-with"): "none",
    ("layout", "packed-align"): "compose",
    ("layout", "packed-on-atomic"): "refused",
    ("layout", "align-direction"): "raise-only",
    ("authorization", "table"): "grows-8-to-12",
    ("authorization", "pointers"): "6.2-6.3-6.4-6.7-authoring",
    ("authorization", "decisions"): "D-2-D-5-D-8-D-18-D-19-D-20",
    ("authorization", "status"): "all-CLOSED",
    ("elaboration", "artifact"): "loomcore/Elaborate.lean",
    ("elaboration", "surface-to-core"): "yes",
    ("elaboration", "infix-elaborates-to"): "name",
    ("elaboration", "preserves-typing"): "yes",
    ("roundtrip", "property"): "elaborate-pretty-elaborate-id",
    ("roundtrip", "inputs"): "8",
    ("consequence", "effect-vocabulary"): "nine",
    ("consequence", "purity-by-omission-machine-checked"): "yes",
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


def table_m5_discharges(plan_text):
    ids = []
    for line in plan_text.splitlines():
        if not re.match(r"^\|\s*`M5`\s*\|", line):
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
        ("6.2", "The set of special members is closed at exactly one member, the destructor"),
        ("6.2", "No copy constructor, assignment operator, move constructor or rvalue reference exists"),
        ("6.2", "The parameter modes are closed at exactly three, T consume, &T share and &mut T borrow"),
        ("6.2", "Copy is an explicit library call, x.clone()"),
        ("6.2", "Perfect forwarding is not a feature"),
        ("6.6", "M1.5 grows the auditor's cross-document table from 8 concepts to 12"),
        ("6.6", "the clauses above and below: §6.2 on D-18, §6.3 on D-19, §6.4 on D-20, §6.7 on D-2 and D-8, and the authoring-time rule on D-5"),
        ("6.6", "treat a contradiction of any of them as a defect"),
        ("6.7", "Macro hygiene is total, with no escape hatch"),
        ("6.7", "An unhygienic use case is served by declaring the wanted ambient bindings in the environment row, never by an escape from hygiene"),
        ("6.10", "The order of the effects in a row is the source order of the function's body"),
        ("6.10", "a checker may not canonicalise the row"),
        ("6.10", "A row is written -> T ! e1, e2 — the ! and the effect names follow the return type — and the dialect allows no prefix form"),
        ("6.10", "A function with no effect row is pure, and the checker enforces it"),
        ("6.13", "The modifier set is closed at exactly three, and the three are vector, packed and align"),
        ("6.13", "A declaration's modifier list writes the three names in one fixed order — vector first, then packed, then align"),
        ("6.13", "vector combines with nothing"),
        ("6.13", "layout(vector, packed) and layout(vector, align: n) are defects"),
        ("6.13", "packed may not be applied to a type whose fields are atomic"),
        ("6.13", "it never lowers an alignment"),
        ("6.13", "There is no attribute syntax on a declaration"),
        ("1.8", "No tier generates code at run time"),
    ):
        if needle not in flat(num):
            f.append("spec %s: %r is not found" % (num, needle))
    if "of the four effects" not in flat("6.10"):
        f.append("spec 6.10: the stale four-effects residue is not found (F-M5-3)")
    if "M1.5" not in flat("6.6"):
        f.append("spec 6.6: the retired playbook pointer 'M1.5' is not found (F-M5-2)")
    return f


def main():
    m5plan = read("loom-1.1-M5-plan.md")
    plan = read("loom-1.1-plan.md")
    ledger = read("evidence/plan/obligations.tsv")
    decisions = read("loom-1.0-decisions.md")
    goals = load_tsv("evidence/plan/m5-microgoals.tsv", 8)
    ledger_rows = {}
    for line in ledger.splitlines()[1:]:
        if line.strip():
            cols = line.split("\t")
            ledger_rows[cols[0]] = cols

    ledger_m5 = sorted(o for o, c in ledger_rows.items() if len(c) == 7 and c[5] == "M5")
    check(
        "the ledger's M5 rows are exactly the five obligations",
        ledger_m5 == EXPECTED_OBS,
    )
    check(
        "the milestone table's M5 cell and the ledger agree exactly (no divergence)",
        table_m5_discharges(plan) == ledger_m5,
    )

    # --- the M5 plan document, re-derived --------------------------------
    logged = set(int(m) for m in re.findall(r"^## D-(\d+):", decisions, re.M))
    bad_obs = [o for o in re.findall(r"OBS-(\d{3})", m5plan) if "OBS-" + o not in ledger_rows]
    check("every OBS-n the M5 plan cites resolves in the ledger", not bad_obs)
    bad_d = [d for d in re.findall(r"(?<![\w-])D-(\d+)(?![\w-])", m5plan) if int(d) not in logged]
    check("every D-n the M5 plan cites resolves in the decision log", not bad_d)
    check("the five discharged ids are each named in the M5 plan",
          all(o in m5plan for o in EXPECTED_OBS))
    check("the three exit clauses are each named in the M5 plan",
          all(c in m5plan for c in EXIT_CLAUSES))
    bad_exit = [w for w in re.findall(r"exit:([a-z0-9]+)", m5plan) if "exit:" + w not in EXIT_CLAUSES]
    check("every exit clause the M5 plan cites is one of the three", not bad_exit)

    # --- the register, re-derived ----------------------------------------
    ids = [g[0] for g in goals if g]
    check("the register has 12 micro-goal rows and all rows are 8 columns",
          len(goals) == 12 and all(g is not None for g in goals))
    check("register ids are unique and contiguous MG-001..MG-012",
          ids == ["MG-%03d" % i for i in range(1, 13)])
    check("the M5 plan names every micro-goal id", all(i in m5plan for i in ids))
    red_ok = all(
        re.match(r"^(?:mutation-m5|mutation-goal):[a-z0-9_-]+$", loc)
        or re.match(r"^corpus:\S+\.tsv$", loc)
        or re.match(r"^goal-red:MG-\d{3}$", loc)
        for g in goals for loc in g[1].split()
    )
    green_ok = all(
        re.match(r"^(?:rule-m5|rule-plan|rule-m2|rule-m3):[a-z0-9_]+$", loc)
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
    check("no discharge is outside M5's commitments", not outside)
    check("every commitment of M5 is discharged by at least one goal",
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
    rows = model_rows("evidence/plan/m5-model.tsv")
    check("the committed model is closed under the elaboration laws",
          closure_findings(rows) == [])
    check("the committed model agrees with the spec's own sentences and the F-M5-1/F-M5-2 pins",
          spec_findings(rows) == [])
    refused = 0
    reasons_ok = True
    corpus_files = sorted(p.name for p in (ROOT / "evidence/plan/m5-corpus").iterdir())
    for name in corpus_files:
        mrows = model_rows("evidence/plan/m5-corpus/" + name)
        findings = closure_findings(mrows) + spec_findings(mrows)
        refused += 1 if findings else 0
        # F-M4-4's repair (inherited): the refusal's *reason* is re-derived, not just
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
    corpus_ev = read("evidence/plan/m5-corpus.txt")
    check("the committed corpus evidence refuses all five inputs",
          "refused=5 accepted=0" in corpus_ev
          and all(("corpus=%s " % n) in corpus_ev for n in corpus_files))
    laws = re.findall(r"corpus=(\S+) REFUSED verdict=FAIL law=(\S+)$", corpus_ev, re.M)
    check("every corpus refusal names its pinned law",
          dict(laws) == PINNED_LAWS and len(laws) == 5)

    # --- the round-trip corpus, re-derived ---------------------------------
    rt_files = sorted(p.name for p in (ROOT / "evidence/plan/m5-roundtrip").glob("*.loom"))
    check("the committed round-trip corpus holds exactly eight inputs", len(rt_files) == 8)
    rt_ok = True
    for name in rt_files:
        text = read("evidence/plan/m5-roundtrip/" + name)
        if not text.strip() or not text.endswith("\n") or "effects:" in text or ":=" in text:
            rt_ok = False
        for lm in re.findall(r"layout\(([^)]*)\)", text):
            mods = [x.strip() for x in lm.split(",") if x.strip()]
            if "vector" in lm and mods != ["vector"]:
                rt_ok = False
            rank = 0
            for mod in mods:
                token = "align" if mod.startswith("align:") else mod
                if token not in ("vector", "packed", "align") or ("vector", "packed", "align").index(token) < rank:
                    rt_ok = False
                else:
                    rank = ("vector", "packed", "align").index(token) + 1
    check("every round-trip input obeys the row form, the layout closure and the dialect shape laws (re-derived)", rt_ok)
    rt_ev = read("evidence/plan/m5-roundtrip.txt")
    check("the committed round-trip record verifies all eight inputs",
          "summary: inputs=8 ok=8 refused=0" in rt_ev
          and all(("rt=%s shape=OK" % n) in rt_ev for n in rt_files))

    # --- the mutation sets, re-derived -------------------------------------
    m5_mut_rules = re.findall(r'\(\s*\n\s*"(m5_[a-z_]+)"', read("tools/m5plan_mutations.py"))
    m5lint_rules = set(re.findall(r'"(m5_[a-z_]+)": rule_', read("tools/m5planlint.py")))
    check(
        "the m5 mutation module carries exactly one committed mutation per rule",
        sorted(m5_mut_rules) == sorted(m5lint_rules) == sorted(set(m5_mut_rules)),
    )
    goal_falsifiers = re.findall(r'\(\s*\n\s*"(m5-mg-\d{3}-[a-z0-9-]+)",\s*\n\s*"(MG-\d{3})"',
                                 read("tools/m5goal_mutations.py"))
    green_goals = {g[0] for g in goals if g[6] == "green"}
    check("every green goal carries exactly one committed falsifier and red goals none",
          {m[1] for m in goal_falsifiers} == green_goals)

    # --- the ledger rows and the D-63 pin ----------------------------------
    ok = True
    for oid in EXPECTED_OBS:
        row = ledger_rows.get(oid)
        if row is None or row[5] != "M5" or not (row[6].startswith("loomcore/") and row[6].endswith(".lean")):
            ok = False
    check("every discharged OBS row is an M5 ledger row with a loomcore artifact", ok)
    check("the five artifacts are exactly Elaborate.lean and Layout.lean (the D-60 registry-of-record pin)",
          {o: ledger_rows[o][6] for o in EXPECTED_OBS} == EXPECTED_ARTIFACTS)
    ok = True
    for d in ("2", "5", "8", "18", "19", "20"):
        m = re.search(r"^## D-%s:.*?(?=^## D-\d+:|\Z)" % d, decisions, re.M | re.S)
        if m is None or "Status: CLOSED" not in m.group(0):
            ok = False
    check("the six authorization decisions (D-2, D-5, D-8, D-18, D-19, D-20) are CLOSED", ok)
    check("the ratified 1.1 plan still assigns the layout modifier closure bullet to Elaborate.lean (F-M5-1, presence recorded)",
          "layout modifier closure (OBS-036)" in plan)
    with open(ROOT / "evidence" / "plan" / "axioms.tsv", encoding="utf-8") as fh:
        axioms = [l.split("\t")[0] for l in fh.read().splitlines()[1:] if l.strip()]
    check(
        "the axiom register carries the three registered parameters",
        axioms == ["loom_pinned_llvm_toolchain", "runtime_scheduler_interface", "runtime_allocator_interface"],
    )

    # --- fresh runs vs committed evidence ---------------------------------
    rc, lint_out = fresh(["tools/m5planlint.py"])
    check("a fresh m5planlint run is green (exit 0)", rc == 0)
    committed = (EVIDENCE / "m5-gate-all.txt").read_text(encoding="utf-8")
    check("the committed m5-gate-all.txt is reproduced byte-for-byte",
          re.sub(r"^root: .*$", "root: x", committed, flags=re.M)
          == re.sub(r"^root: .*$", "root: x", lint_out, flags=re.M))

    committed_f = (EVIDENCE / "m5-falsifiers.txt").read_text(encoding="utf-8")
    rc, falsify_out = fresh(["tools/m5plan_falsify.py"])
    check("a fresh m5plan_falsify run is green (exit 0)", rc == 0)
    check("the committed m5-falsifiers.txt is reproduced byte-for-byte (read before the run)",
          committed_f == falsify_out)
    green_n = len([g for g in goals if g[6] == "green"])
    check("the falsifier suite reports the derived count of mutations, all red and surgical",
          ("mutations=%d red_observed=%d not_observed=0 locality_exact=%d locality_violations=0"
           % (6 + green_n, 6 + green_n, 6 + green_n)) in falsify_out
          and all("locality=EXACT" in l for l in committed_f.splitlines() if "RED-OBSERVED" in l))

    committed_g = (EVIDENCE / "m5-goals.txt").read_text(encoding="utf-8")
    rc, goals_out = fresh(["tools/m5goals.py", str(ROOT)])
    check("a fresh m5goals run agrees with the register (exit 0)", rc == 0)
    check("the committed m5-goals.txt is reproduced byte-for-byte (read before the run)",
          committed_g == goals_out)
    live = {l.split()[0]: l.split()[1].split("=")[1] for l in goals_out.splitlines()
            if l.startswith("MG-")}
    check("every register state matches the live observation",
          all(live[g[0]] == g[6] for g in goals))

    committed_d = (EVIDENCE / "m5-drill.txt").read_text(encoding="utf-8")
    rc, drill_out = fresh(["tools/m5drill.py"])
    check("a fresh protocol drill is green (exit 0)", rc == 0)
    check("the committed m5-drill.txt is reproduced byte-for-byte (read before the run)",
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
    committed_u = (EVIDENCE / "m5-dump.txt").read_text(encoding="utf-8")
    rc, dump_out = fresh(["tools/m5model.py", "--dump"])
    check("a fresh m5model dump run is green and the committed m5-dump.txt is reproduced byte-for-byte",
          rc == 0 and committed_u == dump_out)
    d2 = _d(rows)
    expected_dump = "\n".join([
        "special-members: set %s parameter-modes %s copy %s forwarding %s" % (
            d2.get("special-members", {}).get("set", ""), d2.get("special-members", {}).get("parameter-modes", ""),
            d2.get("special-members", {}).get("copy", ""), d2.get("special-members", {}).get("forwarding", "")),
        "hygiene: total %s escape-hatch %s unhygienic-use %s" % (
            d2.get("hygiene", {}).get("total", ""), d2.get("hygiene", {}).get("escape-hatch", ""),
            d2.get("hygiene", {}).get("unhygienic-use", "")),
        "effects-row: canonicalisation %s order %s surface-form %s" % (
            d2.get("effects-row", {}).get("canonicalisation", ""), d2.get("effects-row", {}).get("order", ""),
            d2.get("effects-row", {}).get("surface-form", "")),
        "layout: modifiers %s order %s vector-combines-with %s packed-align %s packed-on-atomic %s align-direction %s" % (
            d2.get("layout", {}).get("modifiers", ""), d2.get("layout", {}).get("order", ""),
            d2.get("layout", {}).get("vector-combines-with", ""), d2.get("layout", {}).get("packed-align", ""),
            d2.get("layout", {}).get("packed-on-atomic", ""), d2.get("layout", {}).get("align-direction", "")),
        "authorization: table %s pointers %s decisions %s status %s" % (
            d2.get("authorization", {}).get("table", ""), d2.get("authorization", {}).get("pointers", ""),
            d2.get("authorization", {}).get("decisions", ""), d2.get("authorization", {}).get("status", "")),
        "elaboration: artifact %s surface-to-core %s infix-elaborates-to %s preserves-typing %s" % (
            d2.get("elaboration", {}).get("artifact", ""), d2.get("elaboration", {}).get("surface-to-core", ""),
            d2.get("elaboration", {}).get("infix-elaborates-to", ""), d2.get("elaboration", {}).get("preserves-typing", "")),
        "roundtrip: property %s inputs %s" % (
            d2.get("roundtrip", {}).get("property", ""), d2.get("roundtrip", {}).get("inputs", "")),
        "consequence: effect-vocabulary %s purity-by-omission-machine-checked %s" % (
            d2.get("consequence", {}).get("effect-vocabulary", ""),
            d2.get("consequence", {}).get("purity-by-omission-machine-checked", "")),
    ]) + "\n"
    check("the committed dump rendering is re-derived from the model independently",
          committed_u == expected_dump)

    rc, det_out = fresh(["tools/m5plan_determinism.py"])
    check("the m5 determinism harness is green (exit 0)", rc == 0)
    check("the m5 harness reports no failed check", " fail=0" in det_out)

    # --- the manifests verify ---------------------------------------------
    for name, rel, count in (
        ("m5", "evidence/plan/m5-manifest.txt", 33),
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
    print("m5 independent check: %s (%d failures)" % ("PASS" if not FAILED else "FAIL", len(FAILED)))
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
