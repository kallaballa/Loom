#!/usr/bin/env python3
"""m9model: the mirror checker of the M9 plan.

Three offices, all deterministic (sorted findings, no clock, no randomness):

1. --gate    verify the committed model (evidence/plan/m9-model.tsv) is
             internally closed AND agrees with the spec's own sentences
             (loom-1.0-spec.md sections 2, 2.1, 2.2, 2.3, 3, 3.1, 3.2, 5.8
             and 7: the assumption set, the evergreen invariant, the
             atomic image, the stage distinction, the page, the crash
             story and the two runtime interfaces) AND agrees with the
             1.1 plan's own backend sentences (the extracted backend, the
             trust-base tier, the harness sentence, the runtime
             parameterization and the total dependency order), AND pins
             the ledger's M9 artifact rows, the OBS-008 declined boundary
             (F-M9-3's record) and the axiom register's toolchain row.
2. --dump    print the canonical rendering of the model; loomcore/DumpM9.lean
             must print this byte-for-byte (the mirror-to-Lean round trip).
3. --corpus  refuse every committed corpus mutant in
             evidence/plan/m9-corpus/ (a mutant is a corrupted model that
             must FAIL the same checks, under its pinned law) and write
             evidence/plan/m9-corpus.txt; exits 1 if any mutant is
             accepted or refused under the wrong law.

The mirror is not the normative artifact (the Lean definitions and the
committed harnesses are, at V2, the level D-59 assigns); its office is red
observability, today, plus the round-trip target the Lean dump must match,
plus the three findings the M9 audit recorded (F-M9-1, F-M9-2, F-M9-3),
each pinned on both sides of the record it names.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
MODEL = "evidence/plan/m9-model.tsv"
SPEC = "loom-1.0-spec.md"
PLAN = "loom-1.1-plan.md"
LEDGER = "evidence/plan/obligations.tsv"
AXIOMS = "evidence/plan/axioms.tsv"
CORPUS = "evidence/plan/m9-corpus"
EVIDENCE = "evidence/plan/m9-corpus.txt"


def load_model(text):
    rows = []
    for i, line in enumerate(text.splitlines(), 1):
        if i == 1 or not line.strip():
            continue
        cols = line.split("\t")
        if len(cols) != 3:
            raise ValueError("model line %d: expected 3 tab-separated columns" % i)
        rows.append((cols[0], cols[1], cols[2]))
    return rows


def _by_kind(rows, kind):
    return [(k, v) for k2, k, v in rows if k2 == kind]


def _dict(rows, kind):
    return dict(_by_kind(rows, kind))


def check_model(rows):
    """Internal closure of the model. Empty list means the model is closed.

    The closure is two-sided (F-M7-7's repair, inherited from birth): every
    committed cell must hold its expected value, and *no other cell may
    exist* — an unexpected or duplicate (kind, key) row is refused, so the
    model is closed at exactly the cells this checker pins and a silently
    added row reddens the mirror instead of passing unrendered
    (render_dump covers the pinned kinds only, so an unpinned row would
    also fall outside the DumpM9.lean round trip).
    """
    f = []

    def cell(kind, key, expected, detail):
        v = _dict(rows, kind).get(key)
        if v != expected:
            f.append("%s: %s is %r, expected %r (%s)" % (kind, key, v, expected, detail))
        return v

    seen = {}
    for kind, key, _value in rows:
        if (kind, key) in seen:
            f.append("model: duplicate cell (%s, %s) appears twice" % (kind, key))
        seen[(kind, key)] = True

    cell("assumption", "s1", "same-toolchain-version",
         "S1: same toolchain version (2.1, D-14)")
    cell("assumption", "s2", "same-target",
         "S2: same target (2.1, D-14)")
    cell("assumption", "s3", "same-flags",
         "S3: same flags (2.1, D-14)")
    cell("assumption", "s4", "same-path-normalization",
         "S4: same path normalization (2.1, D-14)")
    cell("assumption", "closure", "closed-ended",
         "the assumption set is closed-ended, so it cannot grow silently (2.1, D-14)")
    cell("assumption", "growth", "fifth-requires-editing-d14",
         "adding a fifth assumption requires editing D-14 (2.1, D-14)")
    cell("assumption", "missing", "lint-error",
         "a missing assumption is a lint error and not a judgement call (2.1, D-14)")
    cell("image", "identity", "bit-identical",
         "two compilations at the same level produce a bit-identical main image (2, D-14)")
    cell("image", "status", "evergreen-invariant",
         "the claim is an evergreen engineering invariant, not a closed theorem, and no agent may report it proven (2.2, D-14)")
    cell("image", "theorem", "conditional-on-closure",
         "Theorem 2.1 is the conditional form: it holds exactly while the closure of Theorem 1.2 holds of the implementation (2.3, D-14)")
    cell("image", "scope", "main-image-not-unit",
         "the main image is not a unit; it is atomically valid (3, D-15)")
    cell("atomic", "sentence", "never-partially-evaluated",
         "the main image is atomically valid: it is never observed partially evaluated (3, D-15)")
    cell("atomic", "window", "none",
         "there is no window in which part of a program exists and part does not (3, D-15)")
    cell("injection", "kind", "stage-distinction",
         "a runtime injection API is a stage distinction, not a trust gate (3.1, D-15)")
    cell("injection", "safety", "consumer-compile-time-type",
         "a runtime value's safety is decided by its consumer's compile-time type (3.1, D-15)")
    cell("injection", "gate", "none-g8-rejected",
         "a new trust gate g8 for runtime injection is rejected; no gate g0..g7 is added for it (3.1, 3.2, D-15)")
    cell("builds", "count", "three",
         "three independent builds of the same source at the same level and target (the 1.1 plan's harness sentence, OBS-048)")
    cell("builds", "discipline", "independent-bit-identical",
         "the three independent builds must be bit-identical (the 1.1 plan's harness sentence, OBS-048)")
    cell("builds", "scope", "covers-llvm-codegen",
         "the image-determinism harness now also covers LLVM's codegen output (the 1.1 plan's harness sentence, OBS-056)")
    cell("llvm", "target", "ir",
         "the first backend targets LLVM IR (D-64, ratified)")
    cell("llvm", "tier", "extracted-not-verified",
         "the first backend is extracted, not verified (the 1.1 plan's backend paragraph, D-64)")
    cell("llvm", "trust-base", "v2",
         "LLVM sits in the trust base at V2, the corpus tier (D-64, D-59)")
    cell("llvm", "boundary", "never-past-level-e",
         "the pinned toolchain never leaks past level E into the emitted image (g1's boundary, the 1.1 plan's backend paragraph)")
    cell("llvm", "assumption", "pinned-toolchain",
         "the pinned LLVM/clang toolchain is a registered assumption (the 1.1 plan's backend paragraph, D-62, D-64)")
    cell("page", "unit", "fixed-size-btree-node",
         "a page is the fixed-size unit of a B-tree, its own layout (5.8, D-33)")
    cell("page", "storage", "pre-allocated",
         "a page is PRE-ALLOCATED: its storage is reserved before its contents are written, and writing a page performs no dynamic allocation (5.8, D-33)")
    cell("page", "write", "copy-on-write-single-step",
         "a persistent write is copy-on-write: the new page is built in its pre-allocated storage and the tree's pointer is replaced in one step (5.8, D-33)")
    cell("crash", "half-written", "unrepresentable",
         "a power loss either publishes the whole new page or publishes nothing, and a half-written page is unrepresentable (5.8, D-33)")
    cell("crash", "durability", "requires-pre-allocation",
         "a crash story that claims durability without the pre-allocation rule is a defect (5.8, D-33)")
    cell("crash", "publish", "allocates-nothing",
         "the step that publishes the new page allocates nothing and cannot fail part-way (5.8, D-33)")
    cell("runtime", "interfaces", "two",
         "the runtime is exactly two interfaces, a scheduler and an allocator, and no third runtime interface exists (7, D-8, D-6)")
    cell("runtime", "scheduler", "handler-of-async",
         "the scheduler is the handler installed at the top of the stack (7.1, D-8)")
    cell("runtime", "allocator", "stage-0-parameter",
         "the allocator is a stage-0 parameter with a global default (7.2, D-6)")
    cell("runtime", "third", "none",
         "a third interface, or a second type parameter on either, is a defect and not a dialect choice (7.4, D-8)")
    expected_keys = set(EXPECTED_CELLS)
    for kind, key in sorted(seen):
        if (kind, key) not in expected_keys:
            f.append(
                "model: unexpected cell (%s, %s) — the model is closed at the committed cells "
                "and an unpinned row also falls outside the DumpM9.lean round trip (F-M7-7)"
                % (kind, key)
            )
    return f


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


def _section(text, number):
    m = re.search(r"^#{2,3} %s(?:\.|\s).*?$" % re.escape(number), text, re.M)
    if not m:
        return None
    rest = text[m.end():]
    stop = re.compile(r"^## \d" if "." not in number else r"^#{2,3} \d", re.M)
    nxt = stop.search(rest)
    return rest[: nxt.start()] if nxt else rest


def _clean(text):
    return " ".join(
        re.sub(r"\s*\[D-\d+\]", "", text.replace("`", "").replace("**", "")).split()
    )


def _flat(section_text):
    return _clean(section_text or "")


def verify_against_spec(spec_text, rows):
    """Agreement of the model with the spec's own sentences of 2, 2.1, 2.2,
    2.3, 3, 3.1, 3.2, 5.8 and 7."""
    f = []
    sec2 = _flat(_section(spec_text, "2"))
    sec21 = _flat(_section(spec_text, "2.1"))
    sec22 = _flat(_section(spec_text, "2.2"))
    sec23 = _flat(_section(spec_text, "2.3"))
    sec3 = _flat(_section(spec_text, "3"))
    sec31 = _flat(_section(spec_text, "3.1"))
    sec32 = _flat(_section(spec_text, "3.2"))
    sec58 = _flat(_section(spec_text, "5.8"))
    sec7 = _flat(_section(spec_text, "7"))
    for num, sec, needle in (
        ("2", sec2, "Two compilations at the same level produce a bit-identical main image"),
        ("2.1", sec21, "The claim holds under exactly four assumptions"),
        ("2.1", sec21, "The set is closed-ended"),
        ("2.1", sec21, "adding a fifth assumption requires editing D-14, so the set cannot grow silently"),
        ("2.1", sec21, "A missing assumption is a lint error and not a judgement call"),
        ("2.1", sec21, "same toolchain version"),
        ("2.1", sec21, "same target"),
        ("2.1", sec21, "same flags"),
        ("2.1", sec21, "same path normalization"),
        ("2.1", sec21, "an absolute path or a symlink leaking into the image"),
        ("2.2", sec22, "it is not a closed theorem"),
        ("2.2", sec22, "No agent may report this claim as \"proven\""),
        ("2.3", sec23, "For a fixed assumption tuple (S1,S2,S3,S4)"),
        ("2.3", sec23, "two compilations that reach the same level produce a bit-identical main image"),
        ("2.3", sec23, "it holds exactly while the closure of Theorem 1.2 holds of the implementation"),
        ("3", sec3, "the main image is atomically valid: it is never observed partially evaluated"),
        ("3", sec3, "The main image is not a unit"),
        ("3", sec3, "There is no window in which part of a program exists and part does not"),
        ("3.1", sec31, "It is a stage distinction"),
        ("3.1", sec31, "A runtime value's safety is decided by its consumer's compile-time type"),
        ("3.1", sec31, "No gate g0..g7 is added for it"),
        ("3.2", sec32, "Validity at the granularity of a single declaration of the main image is rejected"),
        ("3.2", sec32, "A new trust gate g8 for runtime injection is also rejected"),
        ("5.8", sec58, "its storage is reserved before its contents are written, and writing a page performs no dynamic allocation"),
        ("5.8", sec58, "A page write that allocates is a defect and not a dialect choice"),
        ("5.8", sec58, "the tree's pointer to the old page is replaced by a pointer to the new one, in one step"),
        ("5.8", sec58, "a power loss either publishes the whole new page or publishes nothing, and a half-written page is unrepresentable"),
        ("5.8", sec58, "durability without pre-allocation is a claim that a step which can fail part-way is atomic"),
        ("5.8", sec58, "No dynamic allocation inside a page write, and no durability claim without the pre-allocation rule, is the law of this subsection"),
        ("5.8", sec58, "the page's layout is observed at the epoch binary and its publish at the epoch process"),
        ("7", sec7, "The runtime is exactly two interfaces, a scheduler and an allocator, and no third runtime interface exists"),
        ("7.1", sec7, "The scheduler is the handler installed at the top of the stack"),
        ("7.2", sec7, "The allocator is a stage-0 parameter with a global default"),
        ("7.4", sec7, "Each interface is parameterized by exactly one type parameter and returns exactly one value of that parameter's type"),
    ):
        if needle not in sec:
            f.append("spec %s: %r is not found" % (num, needle))
    return f


def _plan_pins(root):
    """The 1.1 plan's own M9 sentences, read from the ratified plan's words:
    the backend paragraph (the extracted tier, the trust base, the
    boundary, the toolchain registration), the harness sentence (three
    builds, bit-identical, covering codegen, plus atomicity), the runtime
    parameterization sentence, the total dependency order (F-M9-1's
    record), the D-64 decision row, and the M8 and M9 exit cells (the
    exit cells govern the exit-clause closed world)."""
    f = []
    root = Path(root)
    plan = root / PLAN
    if not plan.exists():
        return ["plan: the 1.1 plan is missing"]
    plan_text = plan.read_text(encoding="utf-8")
    flat = _clean(plan_text)
    if ("code generation targeting LLVM IR, with the pinned LLVM/clang toolchain as a registered "
            "assumption and LLVM in the trust base at V2") not in flat:
        f.append("plan: the backend paragraph's LLVM sentence is not found (the backend office pin)")
    if "never leaking past level E into the emitted image (g1's boundary)" not in flat:
        f.append("plan: the backend paragraph's boundary sentence is not found (the g1 boundary pin)")
    if ("The image-determinism harness (three independent builds of the same source at the same "
            "level and target must be bit-identical, OBS-048) now also covers LLVM's codegen output "
            "(OBS-056), plus the atomicity runtime test (OBS-020)") not in flat:
        f.append("plan: the harness sentence is not found (the three-builds pin)")
    if ("A verified backend (CompCert-style translation validation or a verified IR pass chain) is a "
            "separate milestone gated on the ledger") not in flat:
        f.append("plan: the verified-backend gate sentence is not found (the tier pin)")
    if ("the runtime test suite (persistence, OBS-054) is V2 harness evidence against the reference "
            "runtime") not in flat:
        f.append("plan: the runtime harness sentence is not found (the persistence pin)")
    if "they are axioms.tsv rows with §7 pointers" not in flat:
        f.append("plan: the runtime parameterization sentence is not found (the D-62 pin)")
    if ("Dependency order is total: M2 → M3 → M4 → M5 → M6 → M7 → M8 → M9, with M1 the root") not in flat:
        f.append("plan: the total dependency order sentence is not found (F-M9-1's record)")
    if ("the first backend is extracted, targeting LLVM IR; LLVM sits in the trust base at V2; "
            "verified-backend work is gated on the ledger") not in flat:
        f.append("plan: the D-64 decision row's wording is not found (the D-64 pin)")
    m9_cell = None
    m8_cell = None
    for line in plan_text.splitlines():
        if re.match(r"^\|\s*`M9`\s*\|", line):
            m9_cell = line
        if re.match(r"^\|\s*`M8`\s*\|", line):
            m8_cell = line
    if m9_cell is None:
        f.append("plan: the milestone table has no M9 row (the exit-cell pin)")
    else:
        cell = _clean(m9_cell)
        if "three independent builds bit-identical, covering LLVM's codegen output" not in cell:
            f.append("plan: the M9 exit cell does not name the three bit-identical builds covering codegen (the exit pin)")
        if "atomicity red test observed" not in cell:
            f.append("plan: the M9 exit cell does not name the observed atomicity red test (the exit pin)")
        if "a committed, lint-pinned file" not in cell:
            f.append("plan: the M9 exit cell does not name the committed, lint-pinned assumption file (the exit pin)")
    # F-M9-1's pin, the other side: M8's exit cell names the eight decidable
    # gates and its discharges are OBS-015, 040, 042 — the predecessor the
    # total order names, whose exit M9's audit demands.
    if m8_cell is None:
        f.append("plan: the milestone table has no M8 row (F-M9-1's pin, the other side)")
    else:
        cell = _clean(m8_cell)
        if "eight decidable checks, each with a committed refusal" not in cell:
            f.append("plan: the M8 exit cell does not name the eight committed refusals (F-M9-1's pin)")
        if "OBS-015, 040, 042" not in cell:
            f.append("plan: the M8 cell does not name OBS-015, 040, 042 (F-M9-1's pin)")
    return f


def ledger_findings(root):
    """The M9 artifact pin: the ledger's five M9 rows point at exactly
    Assumptions.lean and the four committed harnesses, all at V2 (the
    F-M9-2 record: OBS-007 is V2 yet its artifact lives in loomcore/,
    where the 1.1 plan's plan_levels rule permits it), OBS-008 stays the
    DECLINED evergreen boundary (F-M9-3's record: the ledger's own
    '(evergreen)' wording against 2.2's not-proven sentence), and the
    axiom register carries the pinned toolchain. A drifted ledger or
    axiom register reddens the mirror."""
    f = []
    root = Path(root)
    path = root / LEDGER
    if not path.exists():
        return ["ledger: the obligation ledger is missing"]
    rows = {}
    for line in path.read_text(encoding="utf-8").splitlines()[1:]:
        cols = line.split("\t")
        if len(cols) == 7:
            rows[cols[0]] = cols
    expected = {
        "OBS-007": ("V2", "M9", "loomcore/Assumptions.lean"),
        "OBS-020": ("V2", "M9", "tests/image_atomicity.py"),
        "OBS-048": ("V2", "M9", "tests/image_determinism.py"),
        "OBS-054": ("V2", "M9", "tests/persistence.py"),
        "OBS-056": ("V2", "M9", "tests/llvm_codegen_determinism.py"),
    }
    for oid, (level, milestone, artifact) in expected.items():
        row = rows.get(oid)
        if row is None:
            f.append("ledger: %s has no row (the M9 artifact pin)" % oid)
        elif (row[4], row[5], row[6]) != (level, milestone, artifact):
            f.append(
                "ledger: %s is (%s, %s, %s), expected (%s, %s, %s) (the M9 artifact pin%s)"
                % (oid, row[4], row[5], row[6], level, milestone, artifact,
                   "; F-M9-2's record: OBS-007 is V2 with a loomcore artifact, permitted by plan_levels"
                   if oid == "OBS-007" else "")
            )
    # F-M9-3's arm, both sides: OBS-008 stays the DECLINED row whose claim
    # is pinned verbatim ('Theorem 2.1: level identity is stable under
    # reordering' — a wording §2.3's own heading does not carry, the
    # finding's record), and its artifact points at the honesty register —
    # the declined boundary of the same section whose harness rows are
    # M9's. A silent re-levelling or re-wording of OBS-008 reddens.
    row = rows.get("OBS-008")
    if row is None:
        f.append("ledger: OBS-008 has no row (F-M9-3's pin: the declined evergreen boundary)")
    elif (row[4] != "DECLINED"
          or row[2] != "Theorem 2.1: level identity is stable under reordering"
          or row[6] != "loom-1.1-plan.md honesty"):
        f.append(
            "ledger: OBS-008 is (%s, %r, %s), expected the DECLINED row pinned verbatim at "
            "'Theorem 2.1: level identity is stable under reordering' pointing at the honesty "
            "register (F-M9-3's pin: the wording record against 2.3's own heading, and the "
            "harness discharges the invariant by evidence, never by proof)"
            % (row[4], row[2], row[6])
        )
    # The axiom register's toolchain row: the pinned LLVM/clang toolchain
    # is a registered assumption (D-62, D-64), and the runtime interfaces
    # stay registered parameters.
    apath = root / AXIOMS
    if not apath.exists():
        f.append("axioms: the axiom register is missing (the toolchain registration pin)")
    else:
        axioms = [l.split("\t")[0] for l in apath.read_text(encoding="utf-8").splitlines()[1:] if l.strip()]
        if axioms != ["loom_pinned_llvm_toolchain", "runtime_scheduler_interface", "runtime_allocator_interface"]:
            f.append(
                "axioms: the register carries %r, expected the pinned LLVM/clang toolchain and the "
                "two runtime interfaces (D-62, D-64)"
                % axioms
            )
    return f


def render_dump(rows):
    d = {kind: dict(_by_kind(rows, kind)) for kind in
         ("assumption", "image", "atomic", "injection", "builds", "llvm", "page", "crash", "runtime")}
    lines = [
        "assumption: s1 %s s2 %s s3 %s s4 %s closure %s growth %s missing %s"
        % (d["assumption"].get("s1", ""), d["assumption"].get("s2", ""), d["assumption"].get("s3", ""),
           d["assumption"].get("s4", ""), d["assumption"].get("closure", ""),
           d["assumption"].get("growth", ""), d["assumption"].get("missing", "")),
        "image: identity %s status %s theorem %s scope %s"
        % (d["image"].get("identity", ""), d["image"].get("status", ""),
           d["image"].get("theorem", ""), d["image"].get("scope", "")),
        "atomic: sentence %s window %s"
        % (d["atomic"].get("sentence", ""), d["atomic"].get("window", "")),
        "injection: kind %s safety %s gate %s"
        % (d["injection"].get("kind", ""), d["injection"].get("safety", ""), d["injection"].get("gate", "")),
        "builds: count %s discipline %s scope %s"
        % (d["builds"].get("count", ""), d["builds"].get("discipline", ""), d["builds"].get("scope", "")),
        "llvm: target %s tier %s trust-base %s boundary %s assumption %s"
        % (d["llvm"].get("target", ""), d["llvm"].get("tier", ""), d["llvm"].get("trust-base", ""),
           d["llvm"].get("boundary", ""), d["llvm"].get("assumption", "")),
        "page: unit %s storage %s write %s"
        % (d["page"].get("unit", ""), d["page"].get("storage", ""), d["page"].get("write", "")),
        "crash: half-written %s durability %s publish %s"
        % (d["crash"].get("half-written", ""), d["crash"].get("durability", ""), d["crash"].get("publish", "")),
        "runtime: interfaces %s scheduler %s allocator %s third %s"
        % (d["runtime"].get("interfaces", ""), d["runtime"].get("scheduler", ""),
           d["runtime"].get("allocator", ""), d["runtime"].get("third", "")),
    ]
    return "\n".join(lines) + "\n"


def run_gate(root, model_rel=MODEL):
    root = Path(root)
    text = (root / model_rel).read_text(encoding="utf-8")
    rows = load_model(text)
    findings = check_model(rows)
    spec = (root / SPEC).read_text(encoding="utf-8") if (root / SPEC).exists() else ""
    findings += verify_against_spec(spec, rows)
    findings += ledger_findings(root)
    findings += _plan_pins(root)
    return findings


CORPUS_EXPECTATIONS = {
    "obs-007-fifth-assumption.tsv": ("assumption-set-closed-ended", "assumption: growth is"),
    "obs-020-trust-gate-g8.tsv": ("injected-values-are-stage-distinctions", "injection: gate is"),
    "obs-048-flag-drift.tsv": ("same-tuple-same-bytes", "assumption: s3 is"),
    "obs-054-allocating-write.tsv": ("page-write-allocates-nothing", "page: storage is"),
    "obs-056-codegen-drift.tsv": ("llvm-codegen-tuple-deterministic", "builds: scope is"),
}


def run_corpus(root=PROJECT):
    """Refuse every committed corpus mutant; returns (lines, ok)."""
    root = Path(root)
    lines = ["loom-m9-corpus: one committed falsifier input per discharged OBS row", ""]
    refused = 0
    accepted = []
    corpus = sorted((root / CORPUS).glob("*.tsv"))
    for path in corpus:
        try:
            rows = load_model(path.read_text(encoding="utf-8"))
            findings = check_model(rows)
            spec = (root / SPEC).read_text(encoding="utf-8") if (root / SPEC).exists() else ""
            findings += verify_against_spec(spec, rows)
        except ValueError as e:
            findings = [str(e)]
        law, expected = CORPUS_EXPECTATIONS.get(path.name, (None, None))
        if findings and expected is not None and expected not in "\n".join(findings):
            accepted.append(path.name)
            lines.append(
                "corpus=%s REFUSED verdict=FAIL law=%s UNPINNED (the findings do not name the pinned law)"
                % (path.name, law or "?")
            )
        elif findings:
            refused += 1
            lines.append("corpus=%s REFUSED verdict=FAIL law=%s" % (path.name, law or "?"))
        else:
            accepted.append(path.name)
            lines.append("corpus=%s ACCEPTED verdict=PASS (the mutant was not refused)" % path.name)
    lines.append("")
    lines.append("summary: inputs=%d refused=%d accepted=%d" % (len(corpus), refused, len(accepted)))
    return lines, (not accepted)


def main(argv=None):
    ap = argparse.ArgumentParser(description="the M9 mirror checker")
    ap.add_argument("--root", default=str(PROJECT))
    ap.add_argument("--model", default=None, help="check this model file instead of the committed one")
    ap.add_argument("--gate", action="store_true")
    ap.add_argument("--dump", action="store_true")
    ap.add_argument("--corpus", action="store_true")
    args = ap.parse_args(argv)
    root = Path(args.root)
    if args.dump:
        sys.stdout.write(render_dump(load_model((root / (args.model or MODEL)).read_text(encoding="utf-8"))))
        return 0
    if args.corpus:
        lines, ok = run_corpus(root)
        out = "\n".join(lines) + "\n"
        sys.stdout.write(out)
        (root / EVIDENCE).write_text(out, encoding="utf-8")
        return 0 if ok else 1
    findings = run_gate(root, args.model or MODEL)
    for f in sorted(findings):
        print("FAIL %s" % f)
    print("m9model: %d findings" % len(findings))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
