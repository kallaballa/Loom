#!/usr/bin/env python3
"""m9_independent_check: re-derive every M9 plan gate from scratch.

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
    "exit:threebuilds",
    "exit:atomicity",
    "exit:assumptions",
}
EXPECTED_OBS = ["OBS-%03d" % n for n in (7, 20, 48, 54, 56)]
EXPECTED_ARTIFACTS = {
    "OBS-007": "loomcore/Assumptions.lean",
    "OBS-020": "tests/image_atomicity.py",
    "OBS-048": "tests/image_determinism.py",
    "OBS-054": "tests/persistence.py",
    "OBS-056": "tests/llvm_codegen_determinism.py",
}
PINNED_REASONS = {
    "obs-007-fifth-assumption.tsv": "assumption growth",
    "obs-020-trust-gate-g8.tsv": "injection gate",
    "obs-048-flag-drift.tsv": "assumption s3",
    "obs-054-allocating-write.tsv": "page storage",
    "obs-056-codegen-drift.tsv": "builds scope",
}
PINNED_LAWS = {
    "obs-007-fifth-assumption.tsv": "assumption-set-closed-ended",
    "obs-020-trust-gate-g8.tsv": "injected-values-are-stage-distinctions",
    "obs-048-flag-drift.tsv": "same-tuple-same-bytes",
    "obs-054-allocating-write.tsv": "page-write-allocates-nothing",
    "obs-056-codegen-drift.tsv": "llvm-codegen-tuple-deterministic",
}
EXPECTED_CELLS = {
    ("assumption", "s1"): "same-toolchain-version",
    ("assumption", "s2"): "same-target",
    ("assumption", "s3"): "same-flags",
    ("assumption", "s4"): "same-path-normalization",
    ("assumption", "closure"): "closed-ended",
    ("assumption", "growth"): "fifth-requires-editing-d14",
    ("assumption", "missing"): "lint-error",
    ("image", "identity"): "bit-identical",
    ("image", "status"): "evergreen-invariant",
    ("image", "theorem"): "conditional-on-closure",
    ("image", "scope"): "main-image-not-unit",
    ("atomic", "sentence"): "never-partially-evaluated",
    ("atomic", "window"): "none",
    ("injection", "kind"): "stage-distinction",
    ("injection", "safety"): "consumer-compile-time-type",
    ("injection", "gate"): "none-g8-rejected",
    ("builds", "count"): "three",
    ("builds", "discipline"): "independent-bit-identical",
    ("builds", "scope"): "covers-llvm-codegen",
    ("llvm", "target"): "ir",
    ("llvm", "tier"): "extracted-not-verified",
    ("llvm", "trust-base"): "v2",
    ("llvm", "boundary"): "never-past-level-e",
    ("llvm", "assumption"): "pinned-toolchain",
    ("page", "unit"): "fixed-size-btree-node",
    ("page", "storage"): "pre-allocated",
    ("page", "write"): "copy-on-write-single-step",
    ("crash", "half-written"): "unrepresentable",
    ("crash", "durability"): "requires-pre-allocation",
    ("crash", "publish"): "allocates-nothing",
    ("runtime", "interfaces"): "two",
    ("runtime", "scheduler"): "handler-of-async",
    ("runtime", "allocator"): "stage-0-parameter",
    ("runtime", "third"): "none",
}
SPEC_NEEDLES = (
    ("2", "Two compilations at the same level produce a bit-identical main image"),
    ("2.1", "The claim holds under exactly four assumptions"),
    ("2.1", "The set is closed-ended"),
    ("2.1", "adding a fifth assumption requires editing D-14, so the set cannot grow silently"),
    ("2.1", "A missing assumption is a lint error and not a judgement call"),
    ("2.1", "same toolchain version"),
    ("2.1", "same target"),
    ("2.1", "same flags"),
    ("2.1", "same path normalization"),
    ("2.1", "an absolute path or a symlink leaking into the image"),
    ("2.2", "it is not a closed theorem"),
    ("2.2", "No agent may report this claim as \"proven\""),
    ("2.3", "For a fixed assumption tuple (S1,S2,S3,S4)"),
    ("2.3", "two compilations that reach the same level produce a bit-identical main image"),
    ("2.3", "it holds exactly while the closure of Theorem 1.2 holds of the implementation"),
    ("3", "the main image is atomically valid: it is never observed partially evaluated"),
    ("3", "The main image is not a unit"),
    ("3", "There is no window in which part of a program exists and part does not"),
    ("3.1", "It is a stage distinction"),
    ("3.1", "A runtime value's safety is decided by its consumer's compile-time type"),
    ("3.1", "No gate g0..g7 is added for it"),
    ("3.2", "Validity at the granularity of a single declaration of the main image is rejected"),
    ("3.2", "A new trust gate g8 for runtime injection is also rejected"),
    ("5.8", "its storage is reserved before its contents are written, and writing a page performs no dynamic allocation"),
    ("5.8", "A page write that allocates is a defect and not a dialect choice"),
    ("5.8", "the tree's pointer to the old page is replaced by a pointer to the new one, in one step"),
    ("5.8", "a power loss either publishes the whole new page or publishes nothing, and a half-written page is unrepresentable"),
    ("5.8", "durability without pre-allocation is a claim that a step which can fail part-way is atomic"),
    ("5.8", "No dynamic allocation inside a page write, and no durability claim without the pre-allocation rule, is the law of this subsection"),
    ("5.8", "the page's layout is observed at the epoch binary and its publish at the epoch process"),
    ("7", "The runtime is exactly two interfaces, a scheduler and an allocator, and no third runtime interface exists"),
    ("7.1", "The scheduler is the handler installed at the top of the stack"),
    ("7.2", "The allocator is a stage-0 parameter with a global default"),
    ("7.4", "Each interface is parameterized by exactly one type parameter and returns exactly one value of that parameter's type"),
)
PLAN_NEEDLES = (
    "code generation targeting LLVM IR, with the pinned LLVM/clang toolchain as a registered "
    "assumption and LLVM in the trust base at V2",
    "never leaking past level E into the emitted image (g1's boundary)",
    "The image-determinism harness (three independent builds of the same source at the same "
    "level and target must be bit-identical, OBS-048) now also covers LLVM's codegen output "
    "(OBS-056), plus the atomicity runtime test (OBS-020)",
    "A verified backend (CompCert-style translation validation or a verified IR pass chain) is a "
    "separate milestone gated on the ledger",
    "the runtime test suite (persistence, OBS-054) is V2 harness evidence against the reference "
    "runtime",
    "they are axioms.tsv rows with §7 pointers",
    "Dependency order is total: M2 → M3 → M4 → M5 → M6 → M7 → M8 → M9, with M1 the root",
    "the first backend is extracted, targeting LLVM IR; LLVM sits in the trust base at V2; "
    "verified-backend work is gated on the ledger",
)
DELIVERED_MANIFEST_SUBSET = (
    "loom-1.1-M9-plan.md",
    "evidence/plan/m9-microgoals.tsv",
    "evidence/plan/m9-model.tsv",
    "evidence/plan/m9-corpus/obs-007-fifth-assumption.tsv",
    "evidence/plan/m9-corpus/obs-020-trust-gate-g8.tsv",
    "evidence/plan/m9-corpus/obs-048-flag-drift.tsv",
    "evidence/plan/m9-corpus/obs-054-allocating-write.tsv",
    "evidence/plan/m9-corpus/obs-056-codegen-drift.tsv",
    "evidence/plan/m9-corpus.txt",
    "evidence/plan/m9-dump.txt",
    "evidence/plan/m9-goals.txt",
    "evidence/plan/m9-gate-all.txt",
    "evidence/plan/m9-falsifiers.txt",
    "tools/m9model.py",
    "tools/m9goals.py",
    "tools/m9planlint.py",
    "tools/m9plan_mutations.py",
    "tools/m9goal_mutations.py",
    "tools/m9plan_falsify.py",
    "tools/m9plan_determinism.py",
    "tools/m9drill.py",
    "validation/m9_independent_check.py",
    "tests/test_m9plan.py",
    "evidence/plan/m9-drill.txt",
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


def table_m9_discharges(plan_text):
    ids = []
    for line in plan_text.splitlines():
        if not re.match(r"^\|\s*`M9`\s*\|", line):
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
    """The model's assumption, image, atomicity, injection, builds, LLVM,
    page, crash and runtime cells, re-derived independently and two-sided
    (F-M7-7): every committed cell must hold its value, no cell may be
    missing, none may be duplicated, and none may exist outside the
    committed set."""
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
    m9plan = read("loom-1.1-M9-plan.md")
    plan = read("loom-1.1-plan.md")
    ledger = read("evidence/plan/obligations.tsv")
    decisions = read("loom-1.0-decisions.md")
    goals = load_tsv("evidence/plan/m9-microgoals.tsv", 8)
    ledger_rows = {}
    for line in ledger.splitlines()[1:]:
        if line.strip():
            cols = line.split("\t")
            ledger_rows[cols[0]] = cols

    ledger_m9 = sorted(o for o, c in ledger_rows.items() if len(c) == 7 and c[5] == "M9")
    check(
        "the ledger's M9 rows are exactly the five obligations",
        ledger_m9 == EXPECTED_OBS,
    )
    check(
        "the milestone table's M9 cell and the ledger agree exactly (no divergence)",
        table_m9_discharges(plan) == ledger_m9,
    )

    # --- the M9 plan document, re-derived --------------------------------
    logged = set(int(m) for m in re.findall(r"^## D-(\d+):", decisions, re.M))
    bad_obs = [o for o in re.findall(r"OBS-(\d{3})", m9plan) if "OBS-" + o not in ledger_rows]
    check("every OBS-n the M9 plan cites resolves in the ledger", not bad_obs)
    bad_d = [d for d in re.findall(r"(?<![\w-])D-(\d+)(?![\w-])", m9plan) if int(d) not in logged]
    check("every D-n the M9 plan cites resolves in the decision log", not bad_d)
    check("the five discharged ids are each named in the M9 plan",
          all(o in m9plan for o in EXPECTED_OBS))
    check("the three exit clauses are each named in the M9 plan",
          all(c in m9plan for c in EXIT_CLAUSES))
    bad_exit = [w for w in re.findall(r"exit:([a-z0-9-]+)", m9plan) if "exit:" + w not in EXIT_CLAUSES]
    check("every exit clause the M9 plan cites is one of the three", not bad_exit)
    check("every corpus law is named in the M9 plan (the law pin, F-M6-5 inherited)",
          all(law in m9plan for law in PINNED_LAWS.values()))

    # --- the register, re-derived ----------------------------------------
    ids = [g[0] for g in goals if g]
    check("the register has 16 micro-goal rows and all rows are 8 columns",
          len(goals) == 16 and all(g is not None for g in goals))
    check("register ids are unique and contiguous MG-001..MG-016",
          ids == ["MG-%03d" % i for i in range(1, 17)])
    check("the M9 plan names every micro-goal id", all(i in m9plan for i in ids))
    red_ok = all(
        re.match(r"^(?:mutation-m9|mutation-goal):[a-z0-9_-]+$", loc)
        or re.match(r"^corpus:\S+\.tsv$", loc)
        or re.match(r"^goal-red:MG-\d{3}$", loc)
        for g in goals for loc in g[1].split()
    )
    green_ok = all(
        re.match(r"^(?:rule-m9|rule-plan|rule-m[2-7]):[a-z0-9_]+$", loc)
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
    check("no discharge is outside M9's commitments", not outside)
    check("every commitment of M9 is discharged by at least one goal",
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
    rows = model_rows("evidence/plan/m9-model.tsv")
    check("the committed model is closed under the assumption, image, atomicity, page, crash and runtime laws",
          closure_findings(rows) == [])
    check("the committed model agrees with the spec's own sentences",
          spec_findings(rows) == [])
    flat_plan = _clean(plan)
    check("the committed model's plan pins hold (the backend, harness, runtime and order sentences)",
          all(needle in flat_plan for needle in PLAN_NEEDLES))
    refused = 0
    reasons_ok = True
    corpus_files = sorted(p.name for p in (ROOT / "evidence/plan/m9-corpus").iterdir())
    for name in corpus_files:
        mrows = model_rows("evidence/plan/m9-corpus/" + name)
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
          refused == len(corpus_files) and len(corpus_files) == 5)
    check("every corpus refusal's reason matches its pinned law (re-derived)",
          reasons_ok)
    corpus_ev = read("evidence/plan/m9-corpus.txt")
    check("the committed corpus evidence refuses all five inputs",
          "refused=5 accepted=0" in corpus_ev
          and all(("corpus=%s " % n) in corpus_ev for n in corpus_files))
    laws = re.findall(r"corpus=(\S+) REFUSED verdict=FAIL law=(\S+)$", corpus_ev, re.M)
    check("every corpus refusal names its pinned law",
          dict(laws) == PINNED_LAWS and len(laws) == 5)

    # --- F-M7-5's pin, re-derived -------------------------------------------
    table_rows = {}
    for line in m9plan.splitlines():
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

    # --- F-M9-1's predecessor convention, re-derived --------------------------
    check("M8's committed register is absent at this delivery, and the exit gate must refuse (F-M9-1)",
          not (ROOT / "evidence/plan/m8-microgoals.tsv").exists()
          and "MG-016" in read("evidence/plan/m9-goals.txt")
          and any("MG-016 state=red" in l for l in read("evidence/plan/m9-goals.txt").splitlines()))

    # --- F-M7-8's seed independence, re-derived -----------------------------
    import os

    seed_outs = []
    for seed in ("0", "1"):
        env = dict(os.environ)
        env["PYTHONHASHSEED"] = seed
        pr = subprocess.run(
            [sys.executable, str(ROOT / "tools/m9planlint.py")],
            cwd=ROOT, capture_output=True, text=True, env=env,
        )
        seed_outs.append(pr.stdout)
    check("a fresh m9planlint run is byte-identical under PYTHONHASHSEED=0 and =1 (F-M7-8, re-derived)",
          seed_outs[0] == seed_outs[1] and "summary: rules=6 pass=6 fail=0" in seed_outs[0])

    # --- the mutation sets, re-derived -------------------------------------
    m9_mut_rules = re.findall(r'\(\s*\n\s*"(m9_[a-z_]+)"', read("tools/m9plan_mutations.py"))
    m9lint_rules = set(re.findall(r'"(m9_[a-z_]+)": rule_', read("tools/m9planlint.py")))
    check(
        "the m9 mutation module carries exactly one committed mutation per rule",
        sorted(m9_mut_rules) == sorted(m9lint_rules) == sorted(set(m9_mut_rules)),
    )
    goal_falsifiers = re.findall(r'\(\s*\n\s*"(m9-mg-\d{3}-[a-z0-9-]+)",\s*\n\s*"(MG-\d{3})"',
                                 read("tools/m9goal_mutations.py"))
    green_goals = {g[0] for g in goals if g[6] == "green"}
    check("every green goal carries exactly one committed falsifier and red goals none",
          {m[1] for m in goal_falsifiers} == green_goals)

    # --- the ledger rows and the three findings' pins ---------------------
    ok = True
    for oid in EXPECTED_OBS:
        row = ledger_rows.get(oid)
        if row is None or row[5] != "M9" or row[4] != "V2":
            ok = False
    check("every discharged OBS row is a V2 M9 ledger row", ok)
    check("the five artifacts are exactly Assumptions.lean and the four harnesses (the M9 pin)",
          {o: ledger_rows[o][6] for o in EXPECTED_OBS} == EXPECTED_ARTIFACTS)
    check("the OBS-008 claim wording is pinned verbatim (F-M9-3's record)",
          ledger_rows["OBS-008"][2] == "Theorem 2.1: level identity is stable under reordering"
          and ledger_rows["OBS-008"][4] == "DECLINED"
          and ledger_rows["OBS-008"][6] == "loom-1.1-plan.md honesty")
    m9_cell = next((l for l in plan.splitlines() if re.match(r"^\|\s*`M9`\s*\|", l)), "")
    m8_cell = next((l for l in plan.splitlines() if re.match(r"^\|\s*`M8`\s*\|", l)), "")
    check("the M9 exit cell names the three builds, the observed red test and the lint-pinned file (the exit pin)",
          "three independent builds bit-identical, covering LLVM's codegen output" in _clean(m9_cell)
          and "atomicity red test observed" in _clean(m9_cell)
          and "a committed, lint-pinned file" in _clean(m9_cell))
    check("the M8 exit cell names the eight committed refusals and OBS-015, 040, 042 (F-M9-1's pin)",
          "eight decidable checks, each with a committed refusal" in _clean(m8_cell)
          and "OBS-015, 040, 042" in _clean(m8_cell))
    with open(ROOT / "evidence" / "plan" / "axioms.tsv", encoding="utf-8") as fh:
        axioms = [l.split("\t")[0] for l in fh.read().splitlines()[1:] if l.strip()]
    check(
        "the axiom register carries the pinned toolchain and the two registered interfaces",
        axioms == ["loom_pinned_llvm_toolchain", "runtime_scheduler_interface", "runtime_allocator_interface"],
    )

    # --- fresh runs vs committed evidence ---------------------------------
    rc, lint_out = fresh(["tools/m9planlint.py"])
    check("a fresh m9planlint run is green (exit 0)", rc == 0)
    committed = (EVIDENCE / "m9-gate-all.txt").read_text(encoding="utf-8")
    check("the committed m9-gate-all.txt is reproduced byte-for-byte",
          re.sub(r"^root: .*$", "root: x", committed, flags=re.M)
          == re.sub(r"^root: .*$", "root: x", lint_out, flags=re.M))

    committed_f = (EVIDENCE / "m9-falsifiers.txt").read_text(encoding="utf-8")
    rc, falsify_out = fresh(["tools/m9plan_falsify.py"])
    check("a fresh m9plan_falsify run is green (exit 0)", rc == 0)
    check("the committed m9-falsifiers.txt is reproduced byte-for-byte (read before the run)",
          committed_f == falsify_out)
    green_n = len([g for g in goals if g[6] == "green"])
    check("the falsifier suite reports the derived count of mutations, all red and surgical",
          ("mutations=%d red_observed=%d not_observed=0 locality_exact=%d locality_violations=0"
           % (6 + green_n, 6 + green_n, 6 + green_n)) in falsify_out
          and all("locality=EXACT" in l for l in committed_f.splitlines() if "RED-OBSERVED" in l))

    committed_g = (EVIDENCE / "m9-goals.txt").read_text(encoding="utf-8")
    rc, goals_out = fresh(["tools/m9goals.py", str(ROOT)])
    check("a fresh m9goals run agrees with the register (exit 0)", rc == 0)
    check("the committed m9-goals.txt is reproduced byte-for-byte (read before the run)",
          committed_g == goals_out)
    live = {l.split()[0]: l.split()[1].split("=")[1] for l in goals_out.splitlines()
            if l.startswith("MG-")}
    check("every register state matches the live observation",
          all(live[g[0]] == g[6] for g in goals))

    committed_d = (EVIDENCE / "m9-drill.txt").read_text(encoding="utf-8")
    rc, drill_out = fresh(["tools/m9drill.py"])
    check("a fresh protocol drill is green (exit 0)", rc == 0)
    check("the committed m9-drill.txt is reproduced byte-for-byte (read before the run)",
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
    committed_u = (EVIDENCE / "m9-dump.txt").read_text(encoding="utf-8")
    rc, dump_out = fresh(["tools/m9model.py", "--dump"])
    check("a fresh m9model dump run is green and the committed m9-dump.txt is reproduced byte-for-byte",
          rc == 0 and committed_u == dump_out)
    d2 = _d(rows)
    expected_dump = "\n".join([
        "assumption: s1 %s s2 %s s3 %s s4 %s closure %s growth %s missing %s" % (
            d2.get("assumption", {}).get("s1", ""), d2.get("assumption", {}).get("s2", ""),
            d2.get("assumption", {}).get("s3", ""), d2.get("assumption", {}).get("s4", ""),
            d2.get("assumption", {}).get("closure", ""), d2.get("assumption", {}).get("growth", ""),
            d2.get("assumption", {}).get("missing", "")),
        "image: identity %s status %s theorem %s scope %s" % (
            d2.get("image", {}).get("identity", ""), d2.get("image", {}).get("status", ""),
            d2.get("image", {}).get("theorem", ""), d2.get("image", {}).get("scope", "")),
        "atomic: sentence %s window %s" % (
            d2.get("atomic", {}).get("sentence", ""), d2.get("atomic", {}).get("window", "")),
        "injection: kind %s safety %s gate %s" % (
            d2.get("injection", {}).get("kind", ""), d2.get("injection", {}).get("safety", ""),
            d2.get("injection", {}).get("gate", "")),
        "builds: count %s discipline %s scope %s" % (
            d2.get("builds", {}).get("count", ""), d2.get("builds", {}).get("discipline", ""),
            d2.get("builds", {}).get("scope", "")),
        "llvm: target %s tier %s trust-base %s boundary %s assumption %s" % (
            d2.get("llvm", {}).get("target", ""), d2.get("llvm", {}).get("tier", ""),
            d2.get("llvm", {}).get("trust-base", ""), d2.get("llvm", {}).get("boundary", ""),
            d2.get("llvm", {}).get("assumption", "")),
        "page: unit %s storage %s write %s" % (
            d2.get("page", {}).get("unit", ""), d2.get("page", {}).get("storage", ""),
            d2.get("page", {}).get("write", "")),
        "crash: half-written %s durability %s publish %s" % (
            d2.get("crash", {}).get("half-written", ""), d2.get("crash", {}).get("durability", ""),
            d2.get("crash", {}).get("publish", "")),
        "runtime: interfaces %s scheduler %s allocator %s third %s" % (
            d2.get("runtime", {}).get("interfaces", ""), d2.get("runtime", {}).get("scheduler", ""),
            d2.get("runtime", {}).get("allocator", ""), d2.get("runtime", {}).get("third", "")),
    ]) + "\n"
    check("the committed dump rendering is re-derived from the model independently",
          committed_u == expected_dump)

    rc, det_out = fresh(["tools/m9plan_determinism.py"])
    check("the m9 determinism harness is green (exit 0)", rc == 0)
    check("the m9 harness reports no failed check", " fail=0" in det_out)
    check("the committed determinism record carries the pinned-seed checks (F-M7-8)",
          "PYTHONHASHSEED=0" in det_out and "PYTHONHASHSEED=1" in det_out)

    # --- the manifests verify ---------------------------------------------
    # The m9 manifest is verified entry-by-entry, whatever its length (the
    # F-M6-6 repair, inherited), and the delivered baseline subset must be
    # pinned — the implementation's transition grows it, never shrinks it.
    m9_entries = {}
    for entry in read("evidence/plan/m9-manifest.txt").splitlines():
        digest, path = entry.split("  ", 1)
        m9_entries[path] = digest
    ok = all(
        rel in m9_entries
        and (ROOT / rel).exists()
        and hashlib.sha256((ROOT / rel).read_bytes()).hexdigest() == m9_entries[rel]
        for rel in DELIVERED_MANIFEST_SUBSET
    ) and all(
        (ROOT / rel).exists()
        and hashlib.sha256((ROOT / rel).read_bytes()).hexdigest() == digest
        for rel, digest in m9_entries.items()
    )
    check("the m9 manifest verifies (sha256, every entry live, the delivered subset pinned, %d files)"
          % len(m9_entries), ok)
    # The sibling manifests are verified entry-by-entry, never by
    # hardcoded count (F-M9-5's repair, the F-M6-6 discipline applied to
    # every sibling): a count pin is transition state, not evidence.
    for name, rel in (
        ("m7", "evidence/plan/m7-manifest.txt"),
        ("m6", "evidence/plan/m6-manifest.txt"),
        ("m5", "evidence/plan/m5-manifest.txt"),
        ("m4", "evidence/plan/m4-manifest.txt"),
        ("m3", "evidence/plan/m3-manifest.txt"),
        ("m2", "evidence/plan/m2-manifest.txt"),
        ("m1", "evidence/plan/m1-manifest.txt"),
        ("plan", "evidence/plan/manifest.txt"),
    ):
        ok = True
        entries = [l for l in read(rel).splitlines() if l.strip()]
        if not entries:
            ok = False
        for entry in entries:
            digest, path = entry.split("  ", 1)
            p = ROOT / path
            if not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest() != digest:
                ok = False
        check("the %s manifest verifies (sha256, every entry live, %d files)" % (name, len(entries)), ok)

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
    # The parent gates whose green is machine-independent run first and
    # must be green; m3planlint and m2planlint run last and on a copy of
    # the tree, because their fresh goal-runner runs rewrite live evidence
    # this Lean-less machine cannot reproduce (M2's and M3's committed goal
    # evidence was last regenerated on a machine with the pinned Lean
    # toolchain), and a run on the real tree would dirty the file the next
    # gate's manifest check reads. For those two the demand is green, or
    # red *only* on that recorded boundary — anything else is a real
    # defect. The copy isolates the rewrite: the tree this check leaves
    # behind is the tree it found.
    for tool in ("loomlint", "planlint", "m1planlint", "m4planlint",
                 "m5planlint", "m6planlint", "m7planlint"):
        rc, out = fresh(["tools/%s.py" % tool])
        check("a fresh %s run is green (exit 0)" % tool, rc == 0)
    import shutil
    import tempfile

    def fresh_on_copy(tool):
        with tempfile.TemporaryDirectory() as td:
            copy = Path(td) / "copy"
            shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            p = subprocess.run([sys.executable, "tools/%s.py" % tool], cwd=str(copy),
                               capture_output=True, text=True)
            return p.returncode, p.stdout

    rc, out = fresh_on_copy("m3planlint")
    m3_bound = ("evidence/plan/m3-goals.txt" in out
                and ("not reproduced" in out or "does not verify" in out))
    check("a fresh m3planlint run is green, or red only on the Lean-bound goal evidence it cannot reproduce here",
          rc == 0 or (rc == 1 and m3_bound and "summary: rules=6 pass=5 fail=1" in out))
    rc, out = fresh_on_copy("m2planlint")
    m2_bound = (
        "the live observation disagrees with the register's state column" in out
        and "the committed goal evidence is not reproduced" in out
    )
    check("a fresh m2planlint run is green, or red only on the Lean-less boundary its honesty note records",
          rc == 0 or (rc == 1 and m2_bound and "summary: rules=6 pass=5 fail=1" in out))

    print()
    print("m9 independent check: %s (%d failures)" % ("PASS" if not FAILED else "FAIL", len(FAILED)))
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
