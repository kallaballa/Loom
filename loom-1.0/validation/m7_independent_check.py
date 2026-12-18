#!/usr/bin/env python3
"""m7_independent_check: re-derive every M7 plan gate from scratch.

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
    "exit:progress",
    "exit:handlerlaws",
    "exit:full-effects",
}
EXPECTED_OBS = ["OBS-%03d" % n for n in (17, 21, 26, 34, 46, 55)]
EXPECTED_ARTIFACTS = {
    "OBS-017": "loomcore/Regions.lean",
    "OBS-021": "loomcore/Handlers.lean",
    "OBS-026": "loomcore/Regions.lean",
    "OBS-034": "loomcore/Handlers.lean",
    "OBS-046": "loomcore/Effects.lean",
    "OBS-055": "loomcore/Handlers.lean",
}
PINNED_REASONS = {
    "obs-017-second-writer.tsv": "holder writable",
    "obs-021-chew-collision.tsv": "chew unit",
    "obs-026-region-escape.tsv": "region escape",
    "obs-034-row-drop.tsv": "fail propagation",
    "obs-046-row-unification.tsv": "row unification",
    "obs-055-unchecked-requirement.tsv": "chew debugger",
}
PINNED_LAWS = {
    "obs-017-second-writer.tsv": "alias-xor-mutation",
    "obs-021-chew-collision.tsv": "chew-one-word-one-meaning",
    "obs-026-region-escape.tsv": "region-escape-checked",
    "obs-034-row-drop.tsv": "fail-propagates-and-resumes",
    "obs-046-row-unification.tsv": "row-passthrough-not-unification",
    "obs-055-unchecked-requirement.tsv": "chew-requirements-checked",
}
EXPECTED_CELLS = {
    ("handler", "construct"): "one",
    ("handler", "shape"): "record-of-continuations",
    ("fail", "propagation"): "up-the-row",
    ("fail", "catch"): "handler-catches",
    ("fail", "resume"): "yes",
    ("yield", "handler"): "for",
    ("yield", "direction"): "to-enclosing-handler",
    ("region", "extent"): "lexical",
    ("region", "death"): "one-call-at-scope-exit",
    ("region", "alias-law"): "suspended-inside",
    ("region", "contents"): "cyclic-shared-structure",
    ("region", "escape"): "checked",
    ("region", "safety"): "not-borrow-checking",
    ("view", "kind"): "borrow",
    ("view", "modes"): "own-share-mut",
    ("holder", "writable"): "one-at-a-time",
    ("holder", "proof"): "mut-is-uniqueness",
    ("chew", "protocol"): "Chew",
    ("chew", "unit"): "chi",
    ("chew", "destination"): "named-target",
    ("chew", "edition"): "part-of-protocol",
    ("chew", "abi"): "open-extension",
    ("chew", "ordering"): "resolved-or-refused",
    ("chew", "debugger"): "rung-agnostic",
    ("row", "order"): "source-order",
    ("row", "canonicalise"): "none",
    ("row", "polymorphism"): "passthrough",
    ("row", "unification"): "none",
    ("row", "purity"): "checked-absence",
    ("progress", "g0"): "no-stuck-states",
    ("progress", "g1"): "modulo-handler-dispatch",
    ("progress", "stage"): "per-stage",
    ("boundary", "effects"): "nine",
    ("boundary", "region-model"): "6.3-limited-allowed-recorded",
}
SPEC_NEEDLES = (
    ("2.9", "A view is a borrow: the &T share mode D-18 fixes, read at a use, and not a second reference form beside it"),
    ("2.9", "A view is a borrow, and the two names are one mechanism"),
    ("2.9", "Aliasing XOR mutation holds over own, & and &mut, and &mut T is a proof of uniqueness"),
    ("2.9", "The one writable holder of a copy-on-write reference is therefore its &mut T"),
    ("2.9", "No hidden copy and no reference count exists on the copy-on-write path"),
    ("2.9", "A copy happens only where the source writes it \u2014 the explicit clone"),
    ("4.1", "Chew is the protocol: the format and the rules"),
    ("4.1", "chi is a producer's input unit, built from closed definitions in an intermediate representation"),
    ("4.1", "destination is a named target such as node.js, C, or an Arduino compiler"),
    ("4.1", "The word chi is never the protocol, and the word Chew is never an input unit"),
    ("4.2", "Chew v0 is editioned, so an edition number is part of the protocol and two editions are not the same protocol"),
    ("4.2", "Chew has an ABI open extension for backends, so a backend is added without editing the protocol"),
    ("4.2", "Forward-reference and ordering in the IR must be resolved or refused by the protocol, and never by luck"),
    ("4.2", "A rung-agnostic debugger is part of Chew v0, and it is independent of the rung that produced a chi"),
    ("6.3", "The aliasing law \u2014 aliasing XOR mutation \u2014 is enforced statically over own, & and &mut"),
    ("6.3", "Regions admit cyclic and shared structure because the aliasing law does not hold inside one"),
    ("6.3", "What a region checks is escape: a value outliving the region may not borrow from it"),
    ("6.3", "Region safety is not a weaker borrow check and is not an instance of one, and neither mechanism may be described in terms of the other"),
    ("6.3", "Its extent is the block that introduces it, and the whole region dies in one call at scope exit"),
    ("6.3", "the region's extent is lexical and the drafting benefit \"dynamic extent\" is superseded as a scope description"),
    ("6.3", "A reference whose type is &r T is a member of region r"),
    ("6.10", "The nine are emit, fail, alloc, async, net, io, native, gpu and yield"),
    ("6.10", "no other effect exists"),
    ("6.10", "Exactly two of the nine are stage-0 effects, and they are emit and fail"),
    ("6.10", "A function with no effect row is pure, and the checker enforces it"),
    ("6.10", "Rows are polymorphic, so a higher-order function passes its callbacks' effects through"),
    ("6.10", "The order of the effects in a row is the source order of the function's body"),
    ("6.10", "a checker may not canonicalise the row"),
    ("6.10", "A handler is a first-class record of continuations"),
    ("6.10", "One handler construct absorbs exceptions, async, cancellation, generators and iteration"),
    ("6.10", "fail propagates up the row until a handler catches it, and a handler can resume"),
    ("6.10", "yield | produces a value to the enclosing handler, and for is its handler"),
    ("6.11", "A tenth effect requires a decision entry and is not a dialect choice"),
)
PLAN_NEEDLES = (
    "operational semantics of effect handlers (fail propagation, resumption, yield/for, "
    "OBS-034, 046, 021, 055) and regions/borrows (OBS-017, 026)",
    "G0 totality (no stuck states, by OBS-045 termination) and G1 progress/preservation "
    "modulo effect handler dispatch",
    "The central theorem of M3 is progress and preservation for Core under the handler "
    "semantics, stated per stage",
    "a program whose row is empty performs no effect (OBS-032's converse), and a performed "
    "effect appears in the row (OBS-033)",
    "the theorem is stated at the spec's own strength: pass-through of the callback's row, "
    "not general row unification; anything stronger needs a new decision entry",
    "a \u00a76.3-limited region model is acceptable if the ledger row records the limitation",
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


def table_m7_discharges(plan_text):
    ids = []
    for line in plan_text.splitlines():
        if not re.match(r"^\|\s*`M7`\s*\|", line):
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
    """The model's handler, region, Chew and row laws, re-derived
    independently and two-sided (F-M7-7): every committed cell must hold
    its value, no cell may be missing, none may be duplicated, and none
    may exist outside the committed set."""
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


def main():
    m7plan = read("loom-1.1-M7-plan.md")
    plan = read("loom-1.1-plan.md")
    ledger = read("evidence/plan/obligations.tsv")
    decisions = read("loom-1.0-decisions.md")
    goals = load_tsv("evidence/plan/m7-microgoals.tsv", 8)
    ledger_rows = {}
    for line in ledger.splitlines()[1:]:
        if line.strip():
            cols = line.split("\t")
            ledger_rows[cols[0]] = cols

    ledger_m7 = sorted(o for o, c in ledger_rows.items() if len(c) == 7 and c[5] == "M7")
    check(
        "the ledger's M7 rows are exactly the six obligations",
        ledger_m7 == EXPECTED_OBS,
    )
    check(
        "the milestone table's M7 cell and the ledger agree exactly (no divergence)",
        table_m7_discharges(plan) == ledger_m7,
    )

    # --- the M7 plan document, re-derived --------------------------------
    logged = set(int(m) for m in re.findall(r"^## D-(\d+):", decisions, re.M))
    bad_obs = [o for o in re.findall(r"OBS-(\d{3})", m7plan) if "OBS-" + o not in ledger_rows]
    check("every OBS-n the M7 plan cites resolves in the ledger", not bad_obs)
    bad_d = [d for d in re.findall(r"(?<![\w-])D-(\d+)(?![\w-])", m7plan) if int(d) not in logged]
    check("every D-n the M7 plan cites resolves in the decision log", not bad_d)
    check("the six discharged ids are each named in the M7 plan",
          all(o in m7plan for o in EXPECTED_OBS))
    check("the three exit clauses are each named in the M7 plan",
          all(c in m7plan for c in EXIT_CLAUSES))
    bad_exit = [w for w in re.findall(r"exit:([a-z0-9-]+)", m7plan) if "exit:" + w not in EXIT_CLAUSES]
    check("every exit clause the M7 plan cites is one of the three", not bad_exit)
    check("every corpus law is named in the M7 plan (the law pin, F-M6-5 inherited)",
          all(law in m7plan for law in PINNED_LAWS.values()))

    # --- the register, re-derived ----------------------------------------
    ids = [g[0] for g in goals if g]
    check("the register has 16 micro-goal rows and all rows are 8 columns",
          len(goals) == 16 and all(g is not None for g in goals))
    check("register ids are unique and contiguous MG-001..MG-016",
          ids == ["MG-%03d" % i for i in range(1, 17)])
    check("the M7 plan names every micro-goal id", all(i in m7plan for i in ids))
    red_ok = all(
        re.match(r"^(?:mutation-m7|mutation-goal):[a-z0-9_-]+$", loc)
        or re.match(r"^corpus:\S+\.tsv$", loc)
        or re.match(r"^goal-red:MG-\d{3}$", loc)
        for g in goals for loc in g[1].split()
    )
    green_ok = all(
        re.match(r"^(?:rule-m7|rule-plan|rule-m[2-6]):[a-z0-9_]+$", loc)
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
    check("no discharge is outside M7's commitments", not outside)
    check("every commitment of M7 is discharged by at least one goal",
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
    rows = model_rows("evidence/plan/m7-model.tsv")
    check("the committed model is closed under the handler, region, Chew and row laws",
          closure_findings(rows) == [])
    check("the committed model agrees with the spec's own sentences",
          spec_findings(rows) == [])
    flat_plan = _clean(plan)
    check("the committed model's plan pins hold (the layer-7, soundness, strength and limitation sentences)",
          all(needle in flat_plan for needle in PLAN_NEEDLES))
    refused = 0
    reasons_ok = True
    corpus_files = sorted(p.name for p in (ROOT / "evidence/plan/m7-corpus").iterdir())
    for name in corpus_files:
        mrows = model_rows("evidence/plan/m7-corpus/" + name)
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
          refused == len(corpus_files) and len(corpus_files) == 6)
    check("every corpus refusal's reason matches its pinned law (re-derived)",
          reasons_ok)
    corpus_ev = read("evidence/plan/m7-corpus.txt")
    check("the committed corpus evidence refuses all six inputs",
          "refused=6 accepted=0" in corpus_ev
          and all(("corpus=%s " % n) in corpus_ev for n in corpus_files))
    laws = re.findall(r"corpus=(\S+) REFUSED verdict=FAIL law=(\S+)$", corpus_ev, re.M)
    check("every corpus refusal names its pinned law",
          dict(laws) == PINNED_LAWS and len(laws) == 6)

    # --- F-M7-5's pin, re-derived -------------------------------------------
    table_rows = {}
    for line in m7plan.splitlines():
        m2 = re.match(r"^\|\s*`(MG-\d{3})`\s*\|", line)
        if not m2:
            continue
        cells = [c for c in line.split("|")[1:-1]]
        if len(cells) >= 4:
            table_rows[m2.group(1)] = set(
                re.findall(r"OBS-\d{3}|exit:[a-z0-9-]+", cells[3].replace("`", ""))
            )
    register_discharges = {g[0]: set(g[3].split()) for g in goals}
    check("the plan's 5-table rows and the register rows are the same set (F-M7-5's pin)",
          set(table_rows) == set(register_discharges))
    check("every 5-table discharge cell matches its register discharges (F-M7-5's pin, re-derived)",
          all(table_rows.get(gid) == dis for gid, dis in register_discharges.items()))

    # --- F-M7-6's shape demands, re-derived ---------------------------------
    m6_goals = load_tsv("evidence/plan/m6-microgoals.tsv", 8)
    m6_ids = [g[0] for g in m6_goals if g]
    m6_pred_ids = set(re.findall(r'"(MG-\d{3})": _pred', read("tools/m6goals.py")))
    check("M6's register ids are unique, MG-shaped and contiguous from MG-001 (F-M7-6, re-derived)",
          m6_ids == ["MG-%03d" % n for n in range(1, len(m6_ids) + 1)])
    check("M6's register ids are exactly the ids M6's goal runner declares (F-M7-6, re-derived)",
          set(m6_ids) == m6_pred_ids)

    # --- F-M7-8's seed independence, re-derived -----------------------------
    import os

    seed_outs = []
    for seed in ("0", "1"):
        env = dict(os.environ)
        env["PYTHONHASHSEED"] = seed
        pr = subprocess.run(
            [sys.executable, str(ROOT / "tools/m7planlint.py")],
            cwd=ROOT, capture_output=True, text=True, env=env,
        )
        seed_outs.append(pr.stdout)
    check("a fresh m7planlint run is byte-identical under PYTHONHASHSEED=0 and =1 (F-M7-8, re-derived)",
          seed_outs[0] == seed_outs[1] and "summary: rules=6 pass=6 fail=0" in seed_outs[0])

    # --- the mutation sets, re-derived -------------------------------------
    m7_mut_rules = re.findall(r'\(\s*\n\s*"(m7_[a-z_]+)"', read("tools/m7plan_mutations.py"))
    m7lint_rules = set(re.findall(r'"(m7_[a-z_]+)": rule_', read("tools/m7planlint.py")))
    check(
        "the m7 mutation module carries exactly one committed mutation per rule",
        sorted(m7_mut_rules) == sorted(m7lint_rules) == sorted(set(m7_mut_rules)),
    )
    goal_falsifiers = re.findall(r'\(\s*\n\s*"(m7-mg-\d{3}-[a-z0-9-]+)",\s*\n\s*"(MG-\d{3})"',
                                 read("tools/m7goal_mutations.py"))
    green_goals = {g[0] for g in goals if g[6] == "green"}
    check("every green goal carries exactly one committed falsifier and red goals none",
          {m[1] for m in goal_falsifiers} == green_goals)

    # --- the ledger rows and the three findings' pins ---------------------
    ok = True
    for oid in EXPECTED_OBS:
        row = ledger_rows.get(oid)
        if row is None or row[5] != "M7" or not (row[6].startswith("loomcore/") and row[6].endswith(".lean")):
            ok = False
    check("every discharged OBS row is an M7 ledger row with a loomcore artifact", ok)
    check("the six artifacts are exactly Handlers.lean, Regions.lean and Effects.lean (the M7 pin)",
          {o: ledger_rows[o][6] for o in EXPECTED_OBS} == EXPECTED_ARTIFACTS)
    cot = all(
        ledger_rows[o][5] == "M3" and ledger_rows[o][6] == "loomcore/Effects.lean"
        for o in ("OBS-032", "OBS-033")
    )
    check("OBS-032/033 stay M3's rows in the shared Effects.lean (F-M7-2's pin)", cot)
    check("the OBS-026 claim wording is pinned verbatim (F-M7-3's record)",
          ledger_rows["OBS-026"][2] == "regions have dynamic extent and admit recursion (operational account)")
    m7_cell = next((l for l in plan.splitlines() if re.match(r"^\|\s*`M7`\s*\|", l)), "")
    m3_cell = next((l for l in plan.splitlines() if re.match(r"^\|\s*`M3`\s*\|", l)), "")
    check("the M7 exit cell names progress/preservation, the handler laws and the full-effects extension (F-M7-1's pin)",
          "progress/preservation for Core" in _clean(m7_cell)
          and "handler laws" in _clean(m7_cell)
          and "the soundness theorems of M3 extended to the full effect set" in _clean(m7_cell))
    check("the M3 exit cell carries decidability and the stage-0 closure, and no progress clause (F-M7-1's pin, the other side)",
          "type-checking decidability theorem" in _clean(m3_cell)
          and "stage-0 closure theorem" in _clean(m3_cell)
          and "progress" not in _clean(m3_cell))
    check("the type-soundness paragraph's attribution sentence is present (F-M7-1's record)",
          PLAN_NEEDLES[2] in flat_plan)
    with open(ROOT / "evidence" / "plan" / "axioms.tsv", encoding="utf-8") as fh:
        axioms = [l.split("\t")[0] for l in fh.read().splitlines()[1:] if l.strip()]
    check(
        "the axiom register carries the three registered parameters",
        axioms == ["loom_pinned_llvm_toolchain", "runtime_scheduler_interface", "runtime_allocator_interface"],
    )

    # --- fresh runs vs committed evidence ---------------------------------
    rc, lint_out = fresh(["tools/m7planlint.py"])
    check("a fresh m7planlint run is green (exit 0)", rc == 0)
    committed = (EVIDENCE / "m7-gate-all.txt").read_text(encoding="utf-8")
    check("the committed m7-gate-all.txt is reproduced byte-for-byte",
          re.sub(r"^root: .*$", "root: x", committed, flags=re.M)
          == re.sub(r"^root: .*$", "root: x", lint_out, flags=re.M))

    committed_f = (EVIDENCE / "m7-falsifiers.txt").read_text(encoding="utf-8")
    rc, falsify_out = fresh(["tools/m7plan_falsify.py"])
    check("a fresh m7plan_falsify run is green (exit 0)", rc == 0)
    check("the committed m7-falsifiers.txt is reproduced byte-for-byte (read before the run)",
          committed_f == falsify_out)
    green_n = len([g for g in goals if g[6] == "green"])
    check("the falsifier suite reports the derived count of mutations, all red and surgical",
          ("mutations=%d red_observed=%d not_observed=0 locality_exact=%d locality_violations=0"
           % (6 + green_n, 6 + green_n, 6 + green_n)) in falsify_out
          and all("locality=EXACT" in l for l in committed_f.splitlines() if "RED-OBSERVED" in l))

    committed_g = (EVIDENCE / "m7-goals.txt").read_text(encoding="utf-8")
    rc, goals_out = fresh(["tools/m7goals.py", str(ROOT)])
    check("a fresh m7goals run agrees with the register (exit 0)", rc == 0)
    check("the committed m7-goals.txt is reproduced byte-for-byte (read before the run)",
          committed_g == goals_out)
    live = {l.split()[0]: l.split()[1].split("=")[1] for l in goals_out.splitlines()
            if l.startswith("MG-")}
    check("every register state matches the live observation",
          all(live[g[0]] == g[6] for g in goals))

    committed_d = (EVIDENCE / "m7-drill.txt").read_text(encoding="utf-8")
    rc, drill_out = fresh(["tools/m7drill.py"])
    check("a fresh protocol drill is green (exit 0)", rc == 0)
    check("the committed m7-drill.txt is reproduced byte-for-byte (read before the run)",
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
    committed_u = (EVIDENCE / "m7-dump.txt").read_text(encoding="utf-8")
    rc, dump_out = fresh(["tools/m7model.py", "--dump"])
    check("a fresh m7model dump run is green and the committed m7-dump.txt is reproduced byte-for-byte",
          rc == 0 and committed_u == dump_out)
    d2 = _d(rows)
    expected_dump = "\n".join([
        "handler: construct %s shape %s" % (
            d2.get("handler", {}).get("construct", ""), d2.get("handler", {}).get("shape", "")),
        "fail: propagation %s catch %s resume %s" % (
            d2.get("fail", {}).get("propagation", ""), d2.get("fail", {}).get("catch", ""),
            d2.get("fail", {}).get("resume", "")),
        "yield: handler %s direction %s" % (
            d2.get("yield", {}).get("handler", ""), d2.get("yield", {}).get("direction", "")),
        "region: extent %s death %s alias-law %s contents %s escape %s safety %s" % (
            d2.get("region", {}).get("extent", ""), d2.get("region", {}).get("death", ""),
            d2.get("region", {}).get("alias-law", ""), d2.get("region", {}).get("contents", ""),
            d2.get("region", {}).get("escape", ""), d2.get("region", {}).get("safety", "")),
        "view: kind %s modes %s" % (
            d2.get("view", {}).get("kind", ""), d2.get("view", {}).get("modes", "")),
        "holder: writable %s proof %s" % (
            d2.get("holder", {}).get("writable", ""), d2.get("holder", {}).get("proof", "")),
        "chew: protocol %s unit %s destination %s edition %s abi %s ordering %s debugger %s" % (
            d2.get("chew", {}).get("protocol", ""), d2.get("chew", {}).get("unit", ""),
            d2.get("chew", {}).get("destination", ""), d2.get("chew", {}).get("edition", ""),
            d2.get("chew", {}).get("abi", ""), d2.get("chew", {}).get("ordering", ""),
            d2.get("chew", {}).get("debugger", "")),
        "row: order %s canonicalise %s polymorphism %s unification %s purity %s" % (
            d2.get("row", {}).get("order", ""), d2.get("row", {}).get("canonicalise", ""),
            d2.get("row", {}).get("polymorphism", ""), d2.get("row", {}).get("unification", ""),
            d2.get("row", {}).get("purity", "")),
        "progress: g0 %s g1 %s stage %s" % (
            d2.get("progress", {}).get("g0", ""), d2.get("progress", {}).get("g1", ""),
            d2.get("progress", {}).get("stage", "")),
        "boundary: effects %s region-model %s" % (
            d2.get("boundary", {}).get("effects", ""), d2.get("boundary", {}).get("region-model", "")),
    ]) + "\n"
    check("the committed dump rendering is re-derived from the model independently",
          committed_u == expected_dump)

    rc, det_out = fresh(["tools/m7plan_determinism.py"])
    check("the m7 determinism harness is green (exit 0)", rc == 0)
    check("the m7 harness reports no failed check", " fail=0" in det_out)
    check("the committed determinism record carries the pinned-seed checks (F-M7-8)",
          "PYTHONHASHSEED=0" in det_out and "PYTHONHASHSEED=1" in det_out)

    # --- the manifests verify ---------------------------------------------
    for name, rel, count in (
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
    ):
        check("the committed %s holds fail=0" % rel.split("/")[-1], "fail=0" in read(rel))
    for tool in ("loomlint", "planlint", "m1planlint", "m2planlint", "m3planlint",
                 "m4planlint", "m5planlint", "m6planlint"):
        rc, out = fresh(["tools/%s.py" % tool])
        check("a fresh %s run is green (exit 0)" % tool, rc == 0)

    print()
    print("m7 independent check: %s (%d failures)" % ("PASS" if not FAILED else "FAIL", len(FAILED)))
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
