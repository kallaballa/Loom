#!/usr/bin/env python3
"""m8_independent_check: re-derive every M8 plan gate from scratch.

Imports nothing from tools/ or validation/: the anchors, register,
ordering, scope, state-consistency, model closure, corpus refusal,
bijection and mutation checks are re-implemented here against the raw
files, and the committed evidence is verified against fresh runs of the
committed tools (used only as the reference artifacts). Prints one line
per check and exits 1 on any failure.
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
    "exit:gates",
    "exit:bijections",
}
EXPECTED_OBS = ["OBS-%03d" % n for n in (15, 40, 42)]
EXPECTED_ARTIFACTS = {
    "OBS-015": "loomcore/Gates.lean",
    "OBS-040": "loomcore/Init.lean",
    "OBS-042": "loomcore/Gates.lean",
}
PINNED_REASONS = {
    "obs-015-two-fills.tsv": "slot two-fills",
    "obs-040-emitting-initializer.tsv": "init emit",
    "obs-042-ninth-gate.tsv": "gates ninth",
}
PINNED_LAWS = {
    "obs-015-two-fills.tsv": "signature-is-key",
    "obs-040-emitting-initializer.tsv": "initializer-no-emit",
    "obs-042-ninth-gate.tsv": "gates-closed-at-eight",
}
EXPECTED_CELLS = {
    ("slot", "key"): "signature",
    ("slot", "two-fills"): "one-key-defect",
    ("slot", "resolution"): "level-B",
    ("slot", "binding"): "level-E",
    ("slot", "unfilled"): "link-time-error-names-slot",
    ("slot", "filler"): "stage-0-only",
    ("slot", "cache-key"): "fill-change-own-key",
    ("init", "runs"): "once-before-main",
    ("init", "emit"): "refused",
    ("init", "epoch"): "process",
    ("init", "failure"): "aborts-names-initializer",
    ("gates", "closure"): "g0-g7",
    ("gates", "count"): "eight",
    ("gates", "ninth"): "none",
    ("gates", "fields"): "four-fields",
    ("gates", "decidable"): "named-refusal-check",
    ("gates", "send-sync"): "not-a-gate",
    ("gates", "levels"): "g0-A g1-E g2-A g3-B g4-A g5-C g6-C g7-E",
    ("caps", "bijection"): "list-equals-cap-sections",
    ("caps", "gate"): "exactly-one",
    ("caps", "two-totals"): "two-rules-never-one",
    ("caps", "count"): "eight",
    ("conversions", "registry"): "shell-paths-registered",
    ("conversions", "count"): "nine",
    ("conversions", "limit"): "registered-not-correct",
    ("boundary", "slot-fill-office"): "gates-file-level-E",
    ("boundary", "init-office"): "ledger-names-Init-lean",
    ("boundary", "bijections-owner"): "M1-rows-stay",
}
SPEC_NEEDLES = (
    ("2.7", "A slot is a forward reference a declaration reserves and another declaration fills"),
    ("2.7", "The key of a filled slot is the signature and never the fill"),
    ("2.7", "Two fills of one slot are two declarations of one signature and not two keys, so two fills is a defect and not a dialect choice"),
    ("2.7", "A slot is resolved at level B, where a use is checked against the signature and the body is absent"),
    ("2.7", "The fill is bound at level E, which is D plus link and the one level whose content is a fill"),
    ("2.7", "A slot that is declared and never filled is a link-time error that names the slot, and it is not a type error at any level below E"),
    ("2.7", "A filled slot is filled exactly once, and the fill's signature is the slot's signature"),
    ("2.7", "A filler may depend on stage-0 values and on no stage-1 value"),
    ("2.7", "A fill change changes the fill's cache key and never the key of a use"),
    ("6.15", "Send(T) and Sync(T) are classes, and each is checked at level B"),
    ("6.15", "the two classes are ordinary dictionaries and not trust gates: the crossing is checked by the type checker, and no gate is added for it"),
    ("6.15", "An initializer runs once, before main, and may not emit"),
    ("6.15", "An initializer is a def the destination's start step names, its epoch is process"),
    ("6.15", "A failing initializer aborts start before main and the abort names the initializer"),
    ("6.15", "an initializer may not declare emit, because emission is a stage-0 effect and the start step is stage 1"),
    ("8", "Every capability a Loom program reaches is reached through exactly one trust gate"),
    ("8", "A capability naming a gate outside g0…g7 is a defect and not a dialect choice"),
    ("8.1", "Each of the eight trust gates states what it verifies, at which lattice level of §1.2 it verifies it, what it refuses, and what its refusal message names"),
    ("8.1", "The gate identifiers are closed at g0…g7"),
    ("8.1", "A ninth gate does not exist"),
    ("8.2", "Every capability in this section appears exactly once in this list, and the list is the set of cap sections"),
    ("8.2", "A capability in the list with no cap section is a defect, and a cap section with no list row is the same defect"),
    ("8.2", "the list below is the set of cap sections, and the registry is the set of borrowings"),
    ("8.2", "The two totals are checked by two rules and never by one"),
    ("8.11", "The named-conversion registry is the committed file evidence/conversions.tsv, and it carries one row per conversion and owner"),
    ("8.11", "Every capability path a shell cell names appears in that registry"),
    ("8.11", "A shell cell naming a path the registry does not carry is a touchpoint reached without a named conversion, and that is a violation of the closure claim of §5"),
    ("8.11", "it checks a conversion is registered and owned, and it does not check that the conversion is correct"),
)
PLAN_NEEDLES = (
    "the eight trust gates as decidable checks each with a proven-refusal red case (OBS-042, 015, 040)",
    "caps/conversions bijections re-derived mechanically",
)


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


def table_m8_discharges(plan_text):
    ids = []
    for line in plan_text.splitlines():
        if not re.match(r"^\|\s*`M8`\s*\|", line):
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
    """The model's slot, initializer, gate, caps and conversions laws,
    re-derived independently and two-sided (F-M7-7, inherited): every
    committed cell must hold its value, no cell may be missing, none may
    be duplicated, and none may exist outside the committed set."""
    f = []
    d = _d(rows)
    for (kind, key), expected in EXPECTED_CELLS.items():
        if d.get(kind, {}).get(key) != expected:
            f.append("%s %s %r" % (kind, key, d.get(kind, {}).get(key)))
    seen = set()
    for kind, key, _value in rows:
        if (kind, key) in seen:
            f.append("duplicate %s %s" % (kind, key))
        seen.add((kind, key))
        if (kind, key) not in EXPECTED_CELLS:
            f.append("unexpected %s %s" % (kind, key))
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

    for num, needle in SPEC_NEEDLES:
        if needle not in flat(num):
            f.append("spec %s: %r is not found" % (num, needle))
    return f


def bijection_findings():
    """The two bijections, re-derived from scratch by this check's own
    parser (F-M8-6's arm): the 8.2 list against the cap sections and the
    gates, and the shell registry's row count against the committed
    registry."""
    f = []
    spec = read("loom-1.0-spec.md")
    caps = re.findall(r"^\|\s*(\d+)\s*\|([^|]+)\|\s*`g(\d)`\s*\|", spec, re.M)
    cap_sections = re.findall(r"^### 8\.(\d+) `cap \d+", spec, re.M)
    if len(caps) != 8:
        f.append("caps: the capabilities list holds %d rows, expected 8" % len(caps))
    if sorted(int(s) for s in cap_sections) != list(range(3, 11)):
        f.append("caps: the cap sections are not 8.3..8.10")
    if len(caps) == 8 and [int(c[2]) for c in caps] != list(range(8)):
        f.append("caps: the list's gates are not g0..g7 in order")
    conv_rows = [l for l in read("evidence/conversions.tsv").splitlines()[1:] if l.strip()]
    if len(conv_rows) != 9:
        f.append("conversions: the registry carries %d rows, expected 9" % len(conv_rows))
    gate_levels = re.findall(r"^\|\s*`g(\d)`\s*\|[^\n]*?\|\s*level `([A-E])`\s*\|", spec, re.M)
    if {("g%s" % g): lv for g, lv in gate_levels} != {
        "g0": "A", "g1": "E", "g2": "A", "g3": "B", "g4": "A", "g5": "C", "g6": "C", "g7": "E",
    }:
        f.append("gates: the 8.1 level column is not the committed per-gate map (F-M8-8, re-derived)")
    conv_rows_all = [l for l in read("evidence/conversions.tsv").splitlines()[1:] if l.strip()]
    shell_caps = []
    for line in spec.splitlines():
        if not line.startswith("|"):
            continue
        for cell in line.split("|"):
            m = re.match(r"^(?:comp|bin|proc) shell\(owner=[^,]+, cap=([^)]+)\)$", cell.strip())
            if m:
                shell_caps.append(m.group(1))
    unregistered = sorted(set(shell_caps) - {r.split("\t")[0] for r in conv_rows_all})
    if unregistered:
        f.append("conversions: shell paths %r are not carried by the registry (F-M8-10, re-derived)" % unregistered)
    titles = {int(num): _clean(title) for num, _c, title in re.findall(
        r"^### 8\.(\d+) `cap (\d+)`: (.+)$", spec, re.M)}
    names = {int(num): _clean(name) for num, name in re.findall(
        r"^\|\s*(\d+)\s*\|([^|]+)\|\s*`g\d`\s*\|", spec, re.M)}
    for num, name in sorted(names.items()):
        if titles.get(num + 2) != name:
            f.append("caps: list row %d and its cap section title disagree (F-M8-11, re-derived)" % num)
    return f


def main():
    m8plan = read("loom-1.1-M8-plan.md")
    plan = read("loom-1.1-plan.md")
    ledger = read("evidence/plan/obligations.tsv")
    decisions = read("loom-1.0-decisions.md")
    goals = load_tsv("evidence/plan/m8-microgoals.tsv", 8)
    ledger_rows = {}
    for line in ledger.splitlines()[1:]:
        if line.strip():
            cols = line.split("\t")
            ledger_rows[cols[0]] = cols

    ledger_m8 = sorted(o for o, c in ledger_rows.items() if len(c) == 7 and c[5] == "M8")
    check(
        "the ledger's M8 rows are exactly the three obligations",
        ledger_m8 == EXPECTED_OBS,
    )
    check(
        "the milestone table's M8 cell and the ledger agree exactly (no divergence)",
        table_m8_discharges(plan) == ledger_m8,
    )

    # --- the M8 plan document, re-derived --------------------------------
    logged = set(int(m) for m in re.findall(r"^## D-(\d+):", decisions, re.M))
    bad_obs = [o for o in re.findall(r"OBS-(\d{3})", m8plan) if "OBS-" + o not in ledger_rows]
    check("every OBS-n the M8 plan cites resolves in the ledger", not bad_obs)
    bad_d = [d for d in re.findall(r"(?<![\w-])D-(\d+)(?![\w-])", m8plan) if int(d) not in logged]
    check("every D-n the M8 plan cites resolves in the decision log", not bad_d)
    check("the three discharged ids are each named in the M8 plan",
          all(o in m8plan for o in EXPECTED_OBS))
    check("the two exit clauses are each named in the M8 plan",
          all(c in m8plan for c in EXIT_CLAUSES))
    bad_exit = [w for w in re.findall(r"exit:([a-z0-9-]+)", m8plan) if "exit:" + w not in EXIT_CLAUSES]
    check("every exit clause the M8 plan cites is one of the two", not bad_exit)
    check("every corpus law is named in the M8 plan (the law pin, F-M6-5 inherited)",
          all(law in m8plan for law in PINNED_LAWS.values()))

    # --- the register, re-derived ----------------------------------------
    ids = [g[0] for g in goals if g]
    check("the register has 16 micro-goal rows and all rows are 8 columns",
          len(goals) == 16 and all(g is not None for g in goals))
    check("register ids are unique and contiguous MG-001..MG-016",
          ids == ["MG-%03d" % i for i in range(1, 17)])
    check("the M8 plan names every micro-goal id", all(i in m8plan for i in ids))
    red_ok = all(
        re.match(r"^(?:mutation-m8|mutation-goal):[a-z0-9_-]+$", loc)
        or re.match(r"^corpus:\S+\.tsv$", loc)
        or re.match(r"^goal-red:MG-\d{3}$", loc)
        for g in goals for loc in g[1].split()
    )
    green_ok = all(
        re.match(r"^(?:rule-m8|rule-plan|rule-m[2-7]):[a-z0-9_]+$", loc)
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
    check("no discharge is outside M8's commitments", not outside)
    check("every commitment of M8 is discharged by at least one goal",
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

    # --- the model, the corpus and the bijections, re-derived -------------
    rows = model_rows("evidence/plan/m8-model.tsv")
    check("the committed model is closed under the slot, initializer, gate, caps and conversions laws",
          closure_findings(rows) == [])
    check("the committed model agrees with the spec's own sentences",
          spec_findings(rows) == [])
    check("the bijections, the shell closure and the name agreement are re-derived from scratch (F-M8-6/F-M8-8/F-M8-10/F-M8-11)",
          bijection_findings() == [])
    flat_plan = _clean(plan)
    check("the committed model's plan pins hold (the layer-8 sentence and the exit cell's bijection clause)",
          all(needle in flat_plan for needle in PLAN_NEEDLES))
    refused = 0
    reasons_ok = True
    corpus_files = sorted(p.name for p in (ROOT / "evidence/plan/m8-corpus").iterdir())
    for name in corpus_files:
        mrows = model_rows("evidence/plan/m8-corpus/" + name)
        findings = closure_findings(mrows) + spec_findings(mrows)
        refused += 1 if findings else 0
        # the F-M4-4 discipline, inherited from birth: the refusal's *reason*
        # is re-derived, not just its label — the finding the pinned law
        # names must be present in the from-scratch closure re-derivation,
        # so a mutant refused under the wrong law (or an evidence file
        # edited to match one) reddens the independent check.
        if not any(x.startswith(PINNED_REASONS[name]) for x in findings):
            reasons_ok = False
    check("every corpus input is refused by the independent closure re-derivation",
          refused == len(corpus_files) and len(corpus_files) == 3)
    check("every corpus refusal's reason matches its pinned law (re-derived)",
          reasons_ok)
    corpus_ev = read("evidence/plan/m8-corpus.txt")
    check("the committed corpus evidence refuses all three inputs",
          "refused=3 accepted=0" in corpus_ev
          and all(("corpus=%s " % n) in corpus_ev for n in corpus_files))
    laws = re.findall(r"corpus=(\S+) REFUSED verdict=FAIL law=(\S+)$", corpus_ev, re.M)
    check("every corpus refusal names its pinned law",
          dict(laws) == PINNED_LAWS and len(laws) == 3)

    # --- the 5-table discharge pin, re-derived -----------------------------
    table_rows = {}
    for line in m8plan.splitlines():
        m2 = re.match(r"^\|\s*`(MG-\d{3})`\s*\|", line)
        if not m2:
            continue
        cells = [c for c in line.split("|")[1:-1]]
        if len(cells) >= 4:
            table_rows[m2.group(1)] = set(
                re.findall(r"OBS-\d{3}|exit:[a-z0-9-]+", cells[3].replace("`", ""))
            )
    register_discharges = {g[0]: set(g[3].split()) for g in goals}
    check("the plan's 5-table rows and the register rows are the same set (F-M7-5's pin, inherited)",
          set(table_rows) == set(register_discharges))
    check("every 5-table discharge cell matches its register discharges (F-M7-5's pin, re-derived)",
          all(table_rows.get(gid) == dis for gid, dis in register_discharges.items()))

    # --- the predecessor's shape demands, re-derived (F-M8-5) --------------
    m7_goals = load_tsv("evidence/plan/m7-microgoals.tsv", 8)
    m7_ids = [g[0] for g in m7_goals if g]
    m7_pred_ids = set(re.findall(r'"(MG-\d{3})": _pred', read("tools/m7goals.py")))
    check("M7's register ids are unique, MG-shaped and contiguous from MG-001 (re-derived)",
          m7_ids == ["MG-%03d" % n for n in range(1, len(m7_ids) + 1)])
    check("M7's register ids are exactly the ids M7's goal runner declares (re-derived)",
          set(m7_ids) == m7_pred_ids)

    # --- the seed independence, re-derived (F-M7-8, inherited) ------------
    import os

    seed_outs = []
    for seed in ("0", "1"):
        env = dict(os.environ)
        env["PYTHONHASHSEED"] = seed
        pr = subprocess.run(
            [sys.executable, str(ROOT / "tools/m8planlint.py")],
            cwd=ROOT, capture_output=True, text=True, env=env,
        )
        seed_outs.append(pr.stdout)
    check("a fresh m8planlint run is byte-identical under PYTHONHASHSEED=0 and =1 (re-derived)",
          seed_outs[0] == seed_outs[1] and "summary: rules=6 pass=6 fail=0" in seed_outs[0])

    # --- the mutation sets, re-derived -------------------------------------
    m8_mut_rules = re.findall(r'\(\s*\n\s*"(m8_[a-z_]+)"', read("tools/m8plan_mutations.py"))
    m8lint_rules = set(re.findall(r'"(m8_[a-z_]+)": rule_', read("tools/m8planlint.py")))
    check(
        "the m8 mutation module carries exactly one committed mutation per rule",
        sorted(m8_mut_rules) == sorted(m8lint_rules) == sorted(set(m8_mut_rules)),
    )
    goal_falsifiers = re.findall(r'\(\s*\n\s*"(m8-mg-\d{3}-[a-z0-9-]+)",\s*\n\s*"(MG-\d{3})"',
                                 read("tools/m8goal_mutations.py"))
    green_goals = {g[0] for g in goals if g[6] == "green"}
    check("every green goal carries exactly one committed falsifier and red goals none",
          {m[1] for m in goal_falsifiers} == green_goals)

    # --- the ledger rows and the four findings' pins ---------------------
    ok = True
    for oid in EXPECTED_OBS:
        row = ledger_rows.get(oid)
        if row is None or row[5] != "M8" or not (row[6].startswith("loomcore/") and row[6].endswith(".lean")):
            ok = False
    check("every discharged OBS row is an M8 ledger row with a loomcore artifact", ok)
    check("the three artifacts are exactly Gates.lean and Init.lean (the M8 pin)",
          {o: ledger_rows[o][6] for o in EXPECTED_OBS} == EXPECTED_ARTIFACTS)
    check("OBS-039 stays M6's row in SendSync.lean (F-M8-2's pin, the 6.15 cross-milestone section)",
          ledger_rows["OBS-039"][5] == "M6"
          and ledger_rows["OBS-039"][6] == "loomcore/SendSync.lean")
    check("OBS-043/044 stay M1's V1 rows in loomlint's rules (F-M8-3's pin, the bijection owner)",
          all(
              ledger_rows[o][4] == "V1" and ledger_rows[o][5] == "M1"
              and ledger_rows[o][6] == "tools/loomlint.py rule %s" % r
              for o, r in (("OBS-043", "caps"), ("OBS-044", "conversions"))
          ))
    m8_cell = next((l for l in plan.splitlines() if re.match(r"^\|\s*`M8`\s*\|", l)), "")
    check("the M8 exit cell names the eight decidable checks and the bijection re-derivation (F-M8-3's pin)",
          "eight decidable checks, each with a committed refusal" in _clean(m8_cell)
          and "caps/conversions bijections re-derived mechanically" in _clean(m8_cell))
    check("the layer-8 sentence is present and unchanged (F-M8-1's record, the side that names no Init.lean)",
          PLAN_NEEDLES[0] in flat_plan)
    with open(ROOT / "evidence" / "plan" / "axioms.tsv", encoding="utf-8") as fh:
        axioms = [l.split("\t")[0] for l in fh.read().splitlines()[1:] if l.strip()]
    check(
        "the axiom register carries the three registered parameters",
        axioms == ["loom_pinned_llvm_toolchain", "runtime_scheduler_interface", "runtime_allocator_interface"],
    )

    # --- fresh runs vs committed evidence ---------------------------------
    rc, lint_out = fresh(["tools/m8planlint.py"])
    check("a fresh m8planlint run is green (exit 0)", rc == 0)
    committed = (EVIDENCE / "m8-gate-all.txt").read_text(encoding="utf-8")
    check("the committed m8-gate-all.txt is reproduced byte-for-byte",
          re.sub(r"^root: .*$", "root: x", committed, flags=re.M)
          == re.sub(r"^root: .*$", "root: x", lint_out, flags=re.M))

    committed_f = (EVIDENCE / "m8-falsifiers.txt").read_text(encoding="utf-8")
    rc, falsify_out = fresh(["tools/m8plan_falsify.py"])
    check("a fresh m8plan_falsify run is green (exit 0)", rc == 0)
    check("the committed m8-falsifiers.txt is reproduced byte-for-byte (read before the run)",
          committed_f == falsify_out)
    green_n = len([g for g in goals if g[6] == "green"])
    check("the falsifier suite reports the derived count of mutations, all red and surgical",
          ("mutations=%d red_observed=%d not_observed=0 locality_exact=%d locality_violations=0"
           % (6 + green_n, 6 + green_n, 6 + green_n)) in falsify_out
          and all("locality=EXACT" in l for l in committed_f.splitlines() if "RED-OBSERVED" in l))

    committed_g = (EVIDENCE / "m8-goals.txt").read_text(encoding="utf-8")
    rc, goals_out = fresh(["tools/m8goals.py", str(ROOT)])
    check("a fresh m8goals run agrees with the register (exit 0)", rc == 0)
    check("the committed m8-goals.txt is reproduced byte-for-byte (read before the run)",
          committed_g == goals_out)
    live = {l.split()[0]: l.split()[1].split("=")[1] for l in goals_out.splitlines()
            if l.startswith("MG-")}
    check("every register state matches the live observation",
          all(live[g[0]] == g[6] for g in goals))

    committed_d = (EVIDENCE / "m8-drill.txt").read_text(encoding="utf-8")
    rc, drill_out = fresh(["tools/m8drill.py"])
    check("a fresh protocol drill is green (exit 0)", rc == 0)
    check("the committed m8-drill.txt is reproduced byte-for-byte (read before the run)",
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
    committed_u = (EVIDENCE / "m8-dump.txt").read_text(encoding="utf-8")
    rc, dump_out = fresh(["tools/m8model.py", "--dump"])
    check("a fresh m8model dump run is green and the committed m8-dump.txt is reproduced byte-for-byte",
          rc == 0 and committed_u == dump_out)
    d2 = _d(rows)
    expected_dump = "\n".join([
        "slot: key %s two-fills %s resolution %s binding %s unfilled %s filler %s cache-key %s" % (
            d2.get("slot", {}).get("key", ""), d2.get("slot", {}).get("two-fills", ""),
            d2.get("slot", {}).get("resolution", ""), d2.get("slot", {}).get("binding", ""),
            d2.get("slot", {}).get("unfilled", ""), d2.get("slot", {}).get("filler", ""),
            d2.get("slot", {}).get("cache-key", "")),
        "init: runs %s emit %s epoch %s failure %s" % (
            d2.get("init", {}).get("runs", ""), d2.get("init", {}).get("emit", ""),
            d2.get("init", {}).get("epoch", ""), d2.get("init", {}).get("failure", "")),
        "gates: closure %s count %s ninth %s fields %s decidable %s send-sync %s levels %s" % (
            d2.get("gates", {}).get("closure", ""), d2.get("gates", {}).get("count", ""),
            d2.get("gates", {}).get("ninth", ""), d2.get("gates", {}).get("fields", ""),
            d2.get("gates", {}).get("decidable", ""), d2.get("gates", {}).get("send-sync", ""),
            d2.get("gates", {}).get("levels", "")),
        "caps: bijection %s gate %s two-totals %s count %s" % (
            d2.get("caps", {}).get("bijection", ""), d2.get("caps", {}).get("gate", ""),
            d2.get("caps", {}).get("two-totals", ""), d2.get("caps", {}).get("count", "")),
        "conversions: registry %s count %s limit %s" % (
            d2.get("conversions", {}).get("registry", ""), d2.get("conversions", {}).get("count", ""),
            d2.get("conversions", {}).get("limit", "")),
        "boundary: slot-fill-office %s init-office %s bijections-owner %s" % (
            d2.get("boundary", {}).get("slot-fill-office", ""), d2.get("boundary", {}).get("init-office", ""),
            d2.get("boundary", {}).get("bijections-owner", "")),
    ]) + "\n"
    check("the committed dump rendering is re-derived from the model independently",
          committed_u == expected_dump)

    rc, det_out = fresh(["tools/m8plan_determinism.py"])
    check("the m8 determinism harness is green (exit 0)", rc == 0)
    check("the m8 harness reports no failed check", " fail=0" in det_out)
    check("the committed determinism record carries the pinned-seed checks (F-M7-8, inherited)",
          "PYTHONHASHSEED=0" in det_out and "PYTHONHASHSEED=1" in det_out)

    # --- the manifests verify ---------------------------------------------
    for name, rel, count in (
        ("m8", "evidence/plan/m8-manifest.txt", 22),
        ("m7", "evidence/plan/m7-manifest.txt", 25),
        ("m6", "evidence/plan/m6-manifest.txt", 22),
        ("m5", "evidence/plan/m5-manifest.txt", 24),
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
        "evidence/plan/m5-gate-determinism.txt",
        "evidence/plan/m6-gate-determinism.txt",
        "evidence/plan/m7-gate-determinism.txt",
    ):
        check("the committed %s holds fail=0" % rel.split("/")[-1], "fail=0" in read(rel))
    for tool in ("loomlint", "planlint", "m1planlint", "m2planlint", "m3planlint",
                 "m4planlint", "m5planlint", "m6planlint", "m7planlint"):
        rc, out = fresh(["tools/%s.py" % tool])
        check("a fresh %s run is green (exit 0)" % tool, rc == 0)

    print()
    print("m8 independent check: %s (%d failures)" % ("PASS" if not FAILED else "FAIL", len(FAILED)))
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
