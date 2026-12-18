#!/usr/bin/env python3
"""m3_independent_check: re-derive every M3 plan gate from scratch.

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
    "exit:decidability",
    "exit:stage0closure",
    "exit:refusals",
}
EXPECTED_OBS = [
    "OBS-%03d" % n
    for n in (12, 13, 14, 27, 29, 30, 32, 33, 35, 41, 52)
]
NINE = ["emit", "fail", "alloc", "async", "net", "io", "native", "gpu", "yield"]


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


def table_m3_discharges(plan_text):
    ids = []
    for line in plan_text.splitlines():
        if not re.match(r"^\|\s*`M3`\s*\|", line):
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
    """The model's statics and effects laws, re-derived independently."""
    f = []
    d = _d(rows)
    eff = d.get("effect", {})
    ids = (eff.get("id") or "").split()
    if ids != NINE:
        f.append("effect ids %r" % ids)
    if eff.get("count") != str(len(ids)):
        f.append("effect count %r" % eff.get("count"))
    for name in NINE:
        cells = (eff.get(name) or "").split()
        try:
            stage = cells[cells.index("stage") + 1:cells.index("arity")]
            arity = cells[cells.index("arity") + 1:cells.index("legal")]
            legal = " ".join(cells[cells.index("legal") + 1:cells.index("row")])
        except (ValueError, IndexError):
            f.append("effect %s malformed" % name)
            continue
        if not stage or any(s not in ("G0", "G1") for s in stage):
            f.append("effect %s stage %r" % (name, stage))
        if arity not in (["0"], ["1"]):
            f.append("effect %s arity %r" % (name, arity))
        if legal not in ("stage-0-function", "run-time-function", "row-declaring-function"):
            f.append("effect %s legal %r" % (name, legal))
    s0 = d.get("stage0", {})
    if (s0.get("id") or "").split() != ["emit", "fail"]:
        f.append("stage0 ids %r" % s0.get("id"))
    if (d.get("let", {}).get("stage0-effects") or "").split() != ["emit", "fail"]:
        f.append("let effects %r" % d.get("let", {}).get("stage0-effects"))
    if d.get("dependence", {}).get("rule") != "type-on-G0-only":
        f.append("dependence %r" % d.get("dependence", {}).get("rule"))
    fin = d.get("fin", {})
    if fin.get("checked-boundary") != "Fin.wrap":
        f.append("fin boundary %r" % fin.get("checked-boundary"))
    if fin.get("literal") != "stage-0":
        f.append("fin literal %r" % fin.get("literal"))
    if fin.get("bound") != "fixed-by-use-type":
        f.append("fin bound %r" % fin.get("bound"))
    ident = d.get("ident", {})
    if ident.get("Name") != "declared" or ident.get("Infix") != "elaborates":
        f.append("ident positions %r/%r" % (ident.get("Name"), ident.get("Infix")))
    if ident.get("disjoint") != "yes" or ident.get("Infix-declaration") != "none":
        f.append("ident disjoint %r/%r" % (ident.get("disjoint"), ident.get("Infix-declaration")))
    pur = d.get("purity", {})
    if pur.get("no-row") != "pure" or pur.get("enforcement") != "checked" or pur.get("omitted-effect") != "refused":
        f.append("purity %r" % pur)
    rt = d.get("runtime", {})
    if (rt.get("id") or "").split() != ["scheduler", "allocator"]:
        f.append("runtime ids %r" % rt.get("id"))
    for i in ("scheduler", "allocator"):
        if rt.get(i) != "param 1 returns 1 row no":
            f.append("runtime %s %r" % (i, rt.get(i)))
    if rt.get("stage0") != "no":
        f.append("runtime stage0 %r" % rt.get("stage0"))
    conv = d.get("conv", {})
    if conv.get("free") != "to_result" or conv.get("named") != "ok" or conv.get("implicit-coercion") != "none":
        f.append("conv %r" % conv)
    if d.get("g2", {}).get("exists") != "no" or d.get("stage2", {}).get("value") != "no":
        f.append("g2/stage2 %r/%r" % (d.get("g2", {}).get("exists"), d.get("stage2", {}).get("value")))
    core = d.get("core", {})
    if core.get("syntax") != "staged-families" or core.get("row") != "ordered List Effect":
        f.append("core %r" % core)
    return f


def spec_findings(rows):
    """The model's agreement with the spec's own tables, re-derived."""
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

    d = _d(rows)
    table = []
    for line in section("6.10").splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [re.sub(r"\s*\[D-\d+\]", "", c.strip().replace("`", "")) for c in line.strip().strip("|").split("|")]
        cells = [" ".join(c.split()) for c in cells]
        if len(cells) == 6 and cells[0] in NINE:
            table.append(cells)
    if [c[0] for c in table] != NINE:
        f.append("spec 6.10: the table's rows are %r" % [c[0] for c in table])
    for cells in table:
        model = (d["effect"].get(cells[0]) or "").split()
        try:
            stage = model[model.index("stage") + 1:model.index("arity")]
            arity = model[model.index("arity") + 1:model.index("legal")]
            legal = " ".join(model[model.index("legal") + 1:model.index("row")])
            row = " ".join(model[model.index("row") + 1:])
        except (ValueError, KeyError, IndexError):
            f.append("spec 6.10: %s is malformed in the model" % cells[0])
            continue
        spec_stage = cells[2].replace(" and ", " ").split()
        spec_arity = "0" if cells[3] == "nullary" else ("1" if cells[3].startswith("one argument") else cells[3])
        spec_legal = {
            "a stage-0 function only": "stage-0-function",
            "a run-time function only": "run-time-function",
            "a function that declares the row": "row-declaring-function",
        }.get(cells[4], cells[4])
        if stage != spec_stage or arity != [spec_arity] or legal != spec_legal or row != cells[5]:
            f.append("spec 6.10: %s disagrees (%r vs %r)" % (cells[0], (stage, arity, legal, row), (spec_stage, spec_arity, spec_legal, cells[5])))

    def flat(num):
        return " ".join(re.sub(r"\s*\[D-\d+\]", "", section(num).replace("`", "")).split())

    for num, needle in (
        ("6.4", "exactly two effects, emit and fail"),
        ("2.5", "A type may depend on a stage-0 value and never on a stage-1 value"),
        ("2.5", "reaches the two stage-0 effects the closed vocabulary fixes, emit and fail, and no other"),
        ("2.6", "it is the single checked boundary"),
        ("2.6", "written as a literal whose argument is a stage-0 value"),
        ("2.6", "the bound is fixed by the use's type"),
        ("6.8", "Name is a declared identifier"),
        ("6.8", "Infix is an identifier in operator position"),
        ("6.8", "The two positions are disjoint"),
        ("6.8", "declared by no declaration of its own"),
        ("6.12", "to_result(e) and it is **free**"),
        ("6.12", "written ok()"),
        ("6.12", "never an implicit coercion"),
        ("7", "exactly two interfaces, a scheduler and an allocator, and no third"),
        ("7", "parameterized by exactly one type parameter and returns exactly one value"),
        ("7", "Neither interface takes an effect row"),
        ("7.2", "must not appear in a stage-0 effect row"),
        ("1.1", "G2 (JIT) does not exist"),
        ("1.1", "No value has stage 2"),
    ):
        if needle not in flat(num):
            f.append("spec %s: %r is not found" % (num, needle))
    return f


def main():
    m3plan = read("loom-1.1-M3-plan.md")
    plan = read("loom-1.1-plan.md")
    ledger = read("evidence/plan/obligations.tsv")
    decisions = read("loom-1.0-decisions.md")
    goals = load_tsv("evidence/plan/m3-microgoals.tsv", 8)
    ledger_rows = {}
    for line in ledger.splitlines()[1:]:
        if line.strip():
            cols = line.split("\t")
            ledger_rows[cols[0]] = cols

    ledger_m3 = sorted(o for o, c in ledger_rows.items() if len(c) == 7 and c[5] == "M3")
    check(
        "the ledger's M3 rows are exactly the eleven obligations",
        ledger_m3 == EXPECTED_OBS,
    )
    check(
        "the milestone table's M3 cell diverges from the ledger by exactly OBS-033",
        sorted(set(ledger_m3) - set(table_m3_discharges(plan))) == ["OBS-033"],
    )

    # --- the M3 plan document, re-derived --------------------------------
    logged = set(int(m) for m in re.findall(r"^## D-(\d+):", decisions, re.M))
    bad_obs = [o for o in re.findall(r"OBS-(\d{3})", m3plan) if "OBS-" + o not in ledger_rows]
    check("every OBS-n the M3 plan cites resolves in the ledger", not bad_obs)
    bad_d = [d for d in re.findall(r"(?<![\w-])D-(\d+)(?![\w-])", m3plan) if int(d) not in logged]
    check("every D-n the M3 plan cites resolves in the decision log", not bad_d)
    check("the eleven discharged ids are each named in the M3 plan",
          all(o in m3plan for o in EXPECTED_OBS))
    check("the three exit clauses are each named in the M3 plan",
          all(c in m3plan for c in EXIT_CLAUSES))
    bad_exit = [w for w in re.findall(r"exit:([a-z0-9]+)", m3plan) if "exit:" + w not in EXIT_CLAUSES]
    check("every exit clause the M3 plan cites is one of the three", not bad_exit)

    # --- the register, re-derived ----------------------------------------
    ids = [g[0] for g in goals if g]
    check("the register has 16 micro-goal rows and all rows are 8 columns",
          len(goals) == 16 and all(g is not None for g in goals))
    check("register ids are unique and contiguous MG-001..MG-016",
          ids == ["MG-%03d" % i for i in range(1, 17)])
    check("the M3 plan names every micro-goal id", all(i in m3plan for i in ids))
    red_ok = all(
        re.match(r"^(?:mutation-m3|mutation-goal):[a-z0-9_-]+$", loc)
        or re.match(r"^corpus:\S+\.tsv$", loc)
        or re.match(r"^goal-red:MG-\d{3}$", loc)
        for g in goals for loc in g[1].split()
    )
    green_ok = all(
        re.match(r"^(?:rule-m3|rule-plan|rule-m2):[a-z0-9_]+$", loc)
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
    check("no discharge is outside M3's commitments", not outside)
    check("every commitment of M3 is discharged by at least one goal",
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
    rows = model_rows("evidence/plan/m3-model.tsv")
    check("the committed model is closed under the statics and effects laws",
          closure_findings(rows) == [])
    check("the committed model agrees with the spec's own tables and sentences",
          spec_findings(rows) == [])
    refused = 0
    corpus_files = sorted(p.name for p in (ROOT / "evidence/plan/m3-corpus").iterdir())
    for name in corpus_files:
        mrows = model_rows("evidence/plan/m3-corpus/" + name)
        refused += 1 if (closure_findings(mrows) or spec_findings(mrows)) else 0
    check("every corpus input is refused by the independent closure re-derivation",
          refused == len(corpus_files) and len(corpus_files) == 11)
    corpus_ev = read("evidence/plan/m3-corpus.txt")
    check("the committed corpus evidence refuses all eleven inputs",
          "refused=11 accepted=0" in corpus_ev
          and all(("corpus=%s " % n) in corpus_ev for n in corpus_files))
    laws = re.findall(r"corpus=(\S+) REFUSED verdict=FAIL law=(\S+)$", corpus_ev, re.M)
    pinned_laws = dict(laws)
    expected_laws = {
        "obs-012-g1-dependent-type.tsv": "downward-dependence",
        "obs-013-let-alloc-row.tsv": "stage0-closed",
        "obs-014-third-fin-path.tsv": "fin-checked-boundary",
        "obs-027-io-stage0-row.tsv": "stage0-closed",
        "obs-029-infix-declared.tsv": "identifier-positions",
        "obs-030-tenth-effect.tsv": "effects-closed-nine",
        "obs-032-rowless-impure.tsv": "row-empty-pure",
        "obs-033-omitted-row-entry.tsv": "row-omission-refused",
        "obs-035-implicit-coercion.tsv": "interconversion-direction",
        "obs-041-third-interface.tsv": "interfaces-parameters",
        "obs-052-stage2-value.tsv": "g2-unrepresentable",
    }
    check("every corpus refusal names its pinned law",
          pinned_laws == expected_laws and len(laws) == 11)

    # --- the mutation sets, re-derived -------------------------------------
    m3_mut_rules = re.findall(r'\(\s*\n\s*"(m3_[a-z_]+)"', read("tools/m3plan_mutations.py"))
    m3lint_rules = set(re.findall(r'"(m3_[a-z_]+)": rule_', read("tools/m3planlint.py")))
    check(
        "the m3 mutation module carries exactly one committed mutation per rule",
        sorted(m3_mut_rules) == sorted(m3lint_rules) == sorted(set(m3_mut_rules)),
    )
    goal_falsifiers = re.findall(r'\(\s*\n\s*"(m3-mg-\d{3}-[a-z0-9-]+)",\s*\n\s*"(MG-\d{3})"',
                                 read("tools/m3goal_mutations.py"))
    green_goals = {g[0] for g in goals if g[6] == "green"}
    check("every green goal carries exactly one committed falsifier and red goals none",
          {m[1] for m in goal_falsifiers} == green_goals)

    # --- the ledger rows and the F-M3-1 repair ----------------------------
    ok = True
    for oid in EXPECTED_OBS:
        row = ledger_rows.get(oid)
        if row is None or row[5] != "M3" or not (row[6].startswith("loomcore/") and row[6].endswith(".lean")):
            ok = False
    check("every discharged OBS row is an M3 ledger row with a loomcore artifact", ok)
    check("the repaired OBS-035 claim names the to-Result direction as free",
          "to-Result direction is free" in ledger_rows["OBS-035"][2])
    with open(ROOT / "evidence" / "plan" / "axioms.tsv", encoding="utf-8") as fh:
        axioms = [l.split("\t")[0] for l in fh.read().splitlines()[1:] if l.strip()]
    check(
        "the axiom register carries the two runtime parameters",
        axioms == ["loom_pinned_llvm_toolchain", "runtime_scheduler_interface", "runtime_allocator_interface"],
    )

    # --- fresh runs vs committed evidence ---------------------------------
    rc, lint_out = fresh(["tools/m3planlint.py"])
    check("a fresh m3planlint run is green (exit 0)", rc == 0)
    committed = (EVIDENCE / "m3-gate-all.txt").read_text(encoding="utf-8")
    check("the committed m3-gate-all.txt is reproduced byte-for-byte",
          re.sub(r"^root: .*$", "root: x", committed, flags=re.M)
          == re.sub(r"^root: .*$", "root: x", lint_out, flags=re.M))

    committed_f = (EVIDENCE / "m3-falsifiers.txt").read_text(encoding="utf-8")
    rc, falsify_out = fresh(["tools/m3plan_falsify.py"])
    check("a fresh m3plan_falsify run is green (exit 0)", rc == 0)
    check("the committed m3-falsifiers.txt is reproduced byte-for-byte (read before the run)",
          committed_f == falsify_out)
    green_n = len([g for g in goals if g[6] == "green"])
    check("the falsifier suite reports the derived count of mutations, all red and surgical",
          ("mutations=%d red_observed=%d not_observed=0 locality_exact=%d locality_violations=0"
           % (6 + green_n, 6 + green_n, 6 + green_n)) in falsify_out
          and all("locality=EXACT" in l for l in committed_f.splitlines() if "RED-OBSERVED" in l))

    committed_g = (EVIDENCE / "m3-goals.txt").read_text(encoding="utf-8")
    rc, goals_out = fresh(["tools/m3goals.py", str(ROOT)])
    check("a fresh m3goals run agrees with the register (exit 0)", rc == 0)
    check("the committed m3-goals.txt is reproduced byte-for-byte (read before the run)",
          committed_g == goals_out)
    live = {l.split()[0]: l.split()[1].split("=")[1] for l in goals_out.splitlines()
            if l.startswith("MG-")}
    check("every register state matches the live observation",
          all(live[g[0]] == g[6] for g in goals))

    committed_d = (EVIDENCE / "m3-drill.txt").read_text(encoding="utf-8")
    rc, drill_out = fresh(["tools/m3drill.py"])
    check("a fresh protocol drill is green (exit 0)", rc == 0)
    check("the committed m3-drill.txt is reproduced byte-for-byte (read before the run)",
          committed_d == drill_out)
    check("the drill accepts the correct flip and refuses all eight deviations",
          "drill=d01-correct-flip result=PASS red_rules=0" in drill_out
          and "summary: drills=9 pass=9 fail=0" in drill_out)
    drill_ids = [l.split()[0] for l in drill_out.splitlines() if l.startswith("drill=")]
    check("the drill record names the nine committed scenarios in order",
          drill_ids == ["drill=" + d for d in (
              "d01-correct-flip", "d02-green-without-falsifier", "d03-green-keeping-goal-red",
              "d04-red-with-premature-falsifier", "d05-red-without-goal-red", "d06-green-without-goal-green",
              "d07-stale-goal-evidence", "d08-silent-green", "d09-tampered-goal-evidence")])
    committed_u = (EVIDENCE / "m3-dump.txt").read_text(encoding="utf-8")
    rc, dump_out = fresh(["tools/m3model.py", "--dump"])
    check("a fresh m3model dump run is green and the committed m3-dump.txt is reproduced byte-for-byte",
          rc == 0 and committed_u == dump_out)
    d2 = _d(rows)
    eff = d2.get("effect", {})
    expected_dump = "\n".join([
        "effects: %s" % eff.get("id", ""),
        *[("effect: %s %s" % (n, eff.get(n, ""))) for n in NINE],
        "stage0: %s" % d2.get("stage0", {}).get("id", ""),
        "let: %s" % d2.get("let", {}).get("stage0-effects", ""),
        "dependence: %s" % d2.get("dependence", {}).get("rule", ""),
        "fin: boundary %s literal %s bound %s" % (
            d2.get("fin", {}).get("checked-boundary", ""), d2.get("fin", {}).get("literal", ""),
            d2.get("fin", {}).get("bound", "")),
        "ident: Name %s Infix %s disjoint %s declaration %s" % (
            d2.get("ident", {}).get("Name", ""), d2.get("ident", {}).get("Infix", ""),
            d2.get("ident", {}).get("disjoint", ""), d2.get("ident", {}).get("Infix-declaration", "")),
        "purity: no-row %s enforcement %s omitted %s" % (
            d2.get("purity", {}).get("no-row", ""), d2.get("purity", {}).get("enforcement", ""),
            d2.get("purity", {}).get("omitted-effect", "")),
        "runtime: %s %s %s stage0 %s" % (
            (d2.get("runtime", {}).get("id", "") or "").split()[0],
            (d2.get("runtime", {}).get("id", "") or "").split()[-1],
            d2.get("runtime", {}).get("scheduler", ""), d2.get("runtime", {}).get("stage0", "")),
        "conv: free %s named %s implicit %s" % (
            d2.get("conv", {}).get("free", ""), d2.get("conv", {}).get("named", ""),
            d2.get("conv", {}).get("implicit-coercion", "")),
        "g2: %s" % d2.get("g2", {}).get("exists", ""),
        "stage2: %s" % d2.get("stage2", {}).get("value", ""),
        "core: %s row %s" % (d2.get("core", {}).get("syntax", ""), d2.get("core", {}).get("row", "")),
    ]) + "\n"
    check("the committed dump rendering is re-derived from the model independently",
          committed_u == expected_dump)

    rc, det_out = fresh(["tools/m3plan_determinism.py"])
    check("the m3 determinism harness is green (exit 0)", rc == 0)
    check("the m3 harness reports no failed check", " fail=0" in det_out)

    # --- the manifests verify ---------------------------------------------
    for name, rel, count in (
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

    print()
    print("m3 independent check: %s (%d failures)" % ("PASS" if not FAILED else "FAIL", len(FAILED)))
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
