#!/usr/bin/env python3
"""m8model: the mirror checker of the M8 plan.

Three offices, all deterministic (sorted findings, no clock, no randomness):

1. --gate    verify the committed model (evidence/plan/m8-model.tsv) is
             internally closed AND agrees with the spec's own sentences
             (loom-1.0-spec.md sections 2.7, 6.15, 8.1, 8.2 and 8.11:
             slot fill, the initializer law, the eight trust gates, the
             capabilities list and the named conversions) AND agrees with
             the 1.1 plan's layer-8 sentence and its M8 exit cell, AND
             pins the ledger's M8 artifact rows (OBS-015/040/042), the
             Init.lean attribution gap (F-M8-1), the §6.15 cross-milestone
             section (F-M8-2) and the M1-owned bijection rows (F-M8-3).
2. --dump    print the canonical rendering of the model; loomcore/DumpM8.lean
             must print this byte-for-byte (the mirror-to-Lean round trip).
3. --corpus  refuse every committed corpus mutant in
             evidence/plan/m8-corpus/ (a mutant is a corrupted model that
             must FAIL the same checks, under its pinned law) and write
             evidence/plan/m8-corpus.txt; exits 1 if any mutant is
             accepted or refused under the wrong law.

The mirror is not the normative artifact (the Lean definitions are, at
V3, the level D-59 assigns); its office is red observability, today,
plus the round-trip target the Lean dump must match, plus the mechanical
re-derivation of the two bijections the M8 exit cell names (the caps
list against the cap sections, and the shell capability paths against
the committed registry), re-derived here today so the exit clause is
observable before the Lean re-derivation lands.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
MODEL = "evidence/plan/m8-model.tsv"
SPEC = "loom-1.0-spec.md"
PLAN = "loom-1.1-plan.md"
LEDGER = "evidence/plan/obligations.tsv"
CONVERSIONS = "evidence/conversions.tsv"
CORPUS = "evidence/plan/m8-corpus"
EVIDENCE = "evidence/plan/m8-corpus.txt"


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

    The closure is two-sided (F-M7-7's repair, inherited from birth):
    every committed cell must hold its expected value, and *no other cell
    may exist* — an unexpected or duplicate (kind, key) row is refused, so
    the model is closed at exactly the cells this checker pins and a
    silently added row reddens the mirror instead of passing unrendered
    (render_dump covers the pinned kinds only, so an unpinned row would
    also fall outside the DumpM8.lean round trip).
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

    cell("slot", "key", "signature",
         "the key of a filled slot is the signature and never the fill (2.7, D-21)")
    cell("slot", "two-fills", "one-key-defect",
         "two fills of one slot are two declarations of one signature and not two keys, so two fills is a defect and not a dialect choice (2.7, D-21)")
    cell("slot", "resolution", "level-B",
         "a slot is resolved at level B, where a use is checked against the signature and the body is absent (2.7, D-13)")
    cell("slot", "binding", "level-E",
         "the fill is bound at level E, which is D plus link and the one level whose content is a fill (2.7, D-13)")
    cell("slot", "unfilled", "link-time-error-names-slot",
         "a slot that is declared and never filled is a link-time error that names the slot, and not a type error at any level below E (2.7, D-3, D-13)")
    cell("slot", "filler", "stage-0-only",
         "a filler may depend on stage-0 values and on no stage-1 value (2.7, D-13, the 2.5 downward dependence read at the fill)")
    cell("slot", "cache-key", "fill-change-own-key",
         "a fill change changes the fill's cache key and never the key of a use (2.7, D-21, D-14)")
    cell("init", "runs", "once-before-main",
         "an initializer runs once, before main (6.15, D-50)")
    cell("init", "emit", "refused",
         "an initializer may not declare emit, because emission is a stage-0 effect and the start step is stage 1 (6.15, D-50, D-20)")
    cell("init", "epoch", "process",
         "an initializer is a def the destination's start step names, and its epoch is process (6.15, D-50, D-13)")
    cell("init", "failure", "aborts-names-initializer",
         "a failing initializer aborts start before main and the abort names the initializer (6.15, D-50)")
    cell("gates", "closure", "g0-g7",
         "the gate identifiers are closed at g0..g7 (8.1, D-13)")
    cell("gates", "count", "eight",
         "the eight trust gates g0..g7 are closed; each is a decidable check with a named refusal (8.1, OBS-042)")
    cell("gates", "ninth", "none",
         "a ninth gate does not exist (8.1, D-15)")
    cell("gates", "fields", "four-fields",
         "each of the eight trust gates states what it verifies, at which lattice level of 1.2 it verifies it, what it refuses, and what its refusal message names (8.1, D-13)")
    cell("gates", "decidable", "named-refusal-check",
         "each gate is a decidable check with a named refusal, and the refusal message names its object (8.1, OBS-042)")
    cell("gates", "send-sync", "not-a-gate",
         "Send(T) and Sync(T) are ordinary dictionaries and not trust gates, and no gate is added for them (6.15, D-50, D-15)")
    cell("gates", "levels", "g0-A g1-E g2-A g3-B g4-A g5-C g6-C g7-E",
         "each gate verifies at its named lattice level of 1.2 (8.1's level column, re-derived against the spec's own table, F-M8-8)")
    cell("caps", "bijection", "list-equals-cap-sections",
         "every capability in section 8 appears exactly once in the list, and the list is the set of cap sections (8.2, D-41)")
    cell("caps", "gate", "exactly-one",
         "every capability a Loom program reaches is reached through exactly one trust gate (8, D-41, D-42, D-43)")
    cell("caps", "two-totals", "two-rules-never-one",
         "the two totals — the set of cap sections and the set of borrowings — are checked by two rules and never by one (8.2, D-13, D-53)")
    cell("caps", "count", "eight",
         "the capabilities list holds eight rows, one per cap section 8.3..8.10, one per gate g0..g7 (8.2)")
    cell("conversions", "registry", "shell-paths-registered",
         "every capability path a shell cell names appears in the registry evidence/conversions.tsv (8.11, D-13)")
    cell("conversions", "count", "nine",
         "the named-conversion registry carries one row per conversion and owner, nine rows (8.11, OBS-044)")
    cell("conversions", "limit", "registered-not-correct",
         "the rule checks a conversion is registered and owned, and it does not check that the conversion is correct (8.11, D-13)")
    cell("boundary", "slot-fill-office", "gates-file-level-E",
         "OBS-015's ledger artifact is loomcore/Gates.lean: the slot-fill row lives in the gates office because the fill binds at level E, the level whose content is a fill (1.2, 2.7, F-M8-4)")
    cell("boundary", "init-office", "ledger-names-Init-lean",
         "OBS-040's ledger artifact is loomcore/Init.lean, a file the 1.1 plan's own layer list never names (F-M8-1's record, pinned on both sides)")
    cell("boundary", "bijections-owner", "M1-rows-stay",
         "the caps/conversions bijection rows OBS-043 and OBS-044 are M1's V1 rows, and M8's exit clause re-derives their subject without moving them (F-M8-3's record)")
    expected_keys = set(EXPECTED_CELLS)
    for kind, key in sorted(seen):
        if (kind, key) not in expected_keys:
            f.append(
                "model: unexpected cell (%s, %s) — the model is closed at the committed cells "
                "and an unpinned row also falls outside the DumpM8.lean round trip (F-M7-7, inherited)"
                % (kind, key)
            )
    return f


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
    """Agreement of the model with the spec's own sentences of 2.7, 6.15,
    8.1, 8.2 and 8.11."""
    f = []
    sec27 = _flat(_section(spec_text, "2.7"))
    sec615 = _flat(_section(spec_text, "6.15"))
    sec8 = _flat(_section(spec_text, "8"))
    sec81 = _flat(_section(spec_text, "8.1"))
    sec82 = _flat(_section(spec_text, "8.2"))
    sec811 = _flat(_section(spec_text, "8.11"))
    for num, sec, needle in (
        ("2.7", sec27, "A slot is a forward reference a declaration reserves and another declaration fills"),
        ("2.7", sec27, "The key of a filled slot is the signature and never the fill"),
        ("2.7", sec27, "Two fills of one slot are two declarations of one signature and not two keys, so two fills is a defect and not a dialect choice"),
        ("2.7", sec27, "A slot is resolved at level B, where a use is checked against the signature and the body is absent"),
        ("2.7", sec27, "The fill is bound at level E, which is D plus link and the one level whose content is a fill"),
        ("2.7", sec27, "A slot that is declared and never filled is a link-time error that names the slot, and it is not a type error at any level below E"),
        ("2.7", sec27, "A filled slot is filled exactly once, and the fill's signature is the slot's signature"),
        ("2.7", sec27, "A filler may depend on stage-0 values and on no stage-1 value"),
        ("2.7", sec27, "A fill change changes the fill's cache key and never the key of a use"),
        ("6.15", sec615, "Send(T) and Sync(T) are classes, and each is checked at level B"),
        ("6.15", sec615, "the two classes are ordinary dictionaries and not trust gates: the crossing is checked by the type checker, and no gate is added for it"),
        ("6.15", sec615, "An initializer runs once, before main, and may not emit"),
        ("6.15", sec615, "An initializer is a def the destination's start step names, its epoch is process"),
        ("6.15", sec615, "A failing initializer aborts start before main and the abort names the initializer"),
        ("6.15", sec615, "an initializer may not declare emit, because emission is a stage-0 effect and the start step is stage 1"),
        ("8", sec8, "Every capability a Loom program reaches is reached through exactly one trust gate"),
        ("8", sec8, "A capability naming a gate outside g0…g7 is a defect and not a dialect choice"),
        ("8.1", sec81, "Each of the eight trust gates states what it verifies, at which lattice level of §1.2 it verifies it, what it refuses, and what its refusal message names"),
        ("8.1", sec81, "The gate identifiers are closed at g0…g7"),
        ("8.1", sec81, "A ninth gate does not exist"),
        ("8.2", sec82, "Every capability in this section appears exactly once in this list, and the list is the set of cap sections"),
        ("8.2", sec82, "A capability in the list with no cap section is a defect, and a cap section with no list row is the same defect"),
        ("8.2", sec82, "the list below is the set of cap sections, and the registry is the set of borrowings"),
        ("8.2", sec82, "The two totals are checked by two rules and never by one"),
        ("8.11", sec811, "The named-conversion registry is the committed file evidence/conversions.tsv, and it carries one row per conversion and owner"),
        ("8.11", sec811, "Every capability path a shell cell names appears in that registry"),
        ("8.11", sec811, "A shell cell naming a path the registry does not carry is a touchpoint reached without a named conversion, and that is a violation of the closure claim of §5"),
        ("8.11", sec811, "it checks a conversion is registered and owned, and it does not check that the conversion is correct"),
    ):
        if needle not in sec:
            f.append("spec %s: %r is not found" % (num, needle))
    return f


def bijection_findings(root, rows):
    """The mechanical re-derivation of the two bijections the M8 exit cell
    names, performed by the mirror today (the Lean re-derivation is the
    green side, MG-012/013/014; this is the red-side observability arm):
    the caps list against the cap sections and the gates, and the shell
    capability paths against the committed registry."""
    f = []
    root = Path(root)
    spec = (root / SPEC).read_text(encoding="utf-8") if (root / SPEC).exists() else ""
    caps = re.findall(r"^\|\s*(\d+)\s*\|([^|]+)\|\s*`g(\d)`\s*\|", spec, re.M)
    cap_sections = re.findall(r"^### 8\.(\d+) `cap \d+", spec, re.M)
    if len(caps) != 8:
        f.append("caps: the capabilities list holds %d rows, expected 8 (8.2's bijection)" % len(caps))
    if sorted(int(s) for s in cap_sections) != list(range(3, 11)):
        f.append("caps: the cap sections are 8.3..8.10, found %r" % cap_sections)
    if len(caps) == 8 and [int(c[2]) for c in caps] != list(range(8)):
        f.append("caps: the list's gates are not g0..g7 in order")
    conv = (root / CONVERSIONS).read_text(encoding="utf-8") if (root / CONVERSIONS).exists() else ""
    conv_rows = [l for l in conv.splitlines()[1:] if l.strip()]
    if len(conv_rows) != 9:
        f.append("conversions: the registry carries %d rows, expected 9 (OBS-044)" % len(conv_rows))
    if _dict(rows, "conversions").get("count") == "nine" and len(conv_rows) != 9:
        f.append("conversions: the model's count cell and the registry disagree")
    # F-M8-8's repair: the per-gate lattice level column of 8.1's table is
    # re-derived against the spec's own rows, two-sided — a silent edit of a
    # gate's level (the probe that exposed the weakness changed g3's level
    # B to C with the mirror green) reddens the mirror's bijection office.
    gate_levels = re.findall(r"^\|\s*`g(\d)`\s*\|[^\n]*?\|\s*level `([A-E])`\s*\|", spec, re.M)
    spec_map = {("g%s" % g): lv for g, lv in gate_levels}
    if sorted(spec_map) != ["g%d" % n for n in range(8)]:
        f.append("gates: the 8.1 table does not carry eight gate rows with a level cell (F-M8-8)")
    model_map = dict(
        (tok.split("-", 1) for tok in _dict(rows, "gates").get("levels", "").split() if "-" in tok)
    )
    if spec_map != model_map:
        f.append(
            "gates: the level column %r and the model's levels cell %r disagree (F-M8-8's pin)"
            % (spec_map, model_map)
        )
    # F-M8-10's repair: the conversions re-derivation is two-sided on the
    # shell cells themselves — every capability path a shell cell names
    # must be carried by the registry (8.11's closure claim, the syntax
    # loomlint's own conversions rule parses), and the probe that renamed
    # a registry path away from the spec's shell cells with the whole M8
    # gate green reddens the mirror now.
    shell_caps = []
    for line in spec.splitlines():
        if not line.startswith("|"):
            continue
        for cell in line.split("|"):
            m = re.match(r"^(?:comp|bin|proc) shell\(owner=[^,]+, cap=([^)]+)\)$", cell.strip())
            if m:
                shell_caps.append(m.group(1))
    registry_paths = {r.split("\t")[0] for r in conv_rows}
    unregistered = sorted(set(shell_caps) - registry_paths)
    if unregistered:
        f.append(
            "conversions: shell capability paths %r are not carried by the registry "
            "(8.11's closure, F-M8-10's pin)" % unregistered
        )
    # F-M8-11's repair: the 8.2 list's name column is pinned against the
    # cap sections' own titles — a capability name drifted from its section
    # (the probe renamed row 5 'addresses' to 'addressez' with the mirror
    # green) reddens the bijection office now.
    section_titles = {
        int(num): _clean(title)
        for num, _cap, title in re.findall(
            r"^### 8\.(\d+) `cap (\d+)`: (.+)$", spec, re.M
        )
        for _ in [None]
    }
    list_names = {int(num): _clean(name) for num, name, _g in caps}
    if sorted(section_titles) != list(range(3, 11)) or sorted(list_names) != list(range(1, 9)):
        f.append("caps: the list rows or the cap sections are not numbered 1..8 (F-M8-11)")
    for num, name in sorted(list_names.items()):
        title = section_titles.get(num + 2)
        if title is None or title != name:
            f.append(
                "caps: the list's row %d is %r but cap %d's section title is %r (F-M8-11's pin)"
                % (num, name, num, title)
            )
    return f


def _plan_pins(root):
    """The 1.1 plan's own M8 sentences, read from the ratified plan's
    words: the layer-8 sentence (whose artifact list names no Init.lean —
    F-M8-1's record, pinned on both sides) and the M8 exit cell (whose
    bijection clause names the subject of OBS-043/044, M1's own rows —
    F-M8-3's record)."""
    f = []
    root = Path(root)
    plan = root / PLAN
    if not plan.exists():
        return ["plan: the 1.1 plan is missing"]
    plan_text = plan.read_text(encoding="utf-8")
    flat = _clean(plan_text)
    if ("the eight trust gates as decidable checks each with a proven-refusal red case "
            "(OBS-042, 015, 040)") not in flat:
        f.append("plan: the layer-8 sentence is not found (the gates/slot/init office pin)")
    if "caps/conversions bijections re-derived mechanically" not in flat:
        f.append("plan: the M8 exit cell's bijection clause is not found (F-M8-3's record)")
    m8_cell = None
    for line in plan_text.splitlines():
        if re.match(r"^\|\s*`M8`\s*\|", line):
            m8_cell = line
    if m8_cell is None:
        f.append("plan: the milestone table has no M8 row (the exit-cell pin)")
    else:
        cell = _clean(m8_cell)
        if "eight decidable checks, each with a committed refusal" not in cell:
            f.append("plan: the M8 exit cell does not name the eight decidable checks with their committed refusals")
        if "caps/conversions bijections re-derived mechanically" not in cell:
            f.append("plan: the M8 exit cell does not name the bijection re-derivation (F-M8-3's pin)")
    return f


def ledger_findings(root):
    """The M8 artifact pin: the ledger's three M8 rows point at exactly
    Gates.lean and Init.lean (OBS-015 and OBS-042 share the gates office,
    OBS-040's Init.lean is F-M8-1's record), the §6.15 split is pinned
    (OBS-039 stays M6's row, F-M8-2), and the bijection rows stay M1's
    (OBS-043/044 at V1, F-M8-3). A drifted ledger reddens the mirror."""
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
        "OBS-015": ("M8", "loomcore/Gates.lean"),
        "OBS-040": ("M8", "loomcore/Init.lean"),
        "OBS-042": ("M8", "loomcore/Gates.lean"),
    }
    for oid, (milestone, artifact) in expected.items():
        row = rows.get(oid)
        if row is None:
            f.append("ledger: %s has no row (the M8 artifact pin)" % oid)
        elif row[5] != milestone or row[6] != artifact:
            f.append(
                "ledger: %s is (%s, %s), expected (%s, %s) (the M8 artifact pin%s)"
                % (oid, row[5], row[6], milestone, artifact,
                   "; F-M8-1's pin: OBS-040's artifact is a file the 1.1 plan's layer list never names"
                   if oid == "OBS-040" else
                   "; F-M8-4's pin: OBS-015's subject is 2.7 slot fill, and its office is the gates file because the fill binds at level E"
                   if oid == "OBS-015" else "")
            )
    # F-M8-2's arm: the §6.15 cross-milestone section is pinned on both
    # sides — OBS-039 stays M6's row in SendSync.lean, OBS-040 is M8's row
    # in Init.lean, and Send/Sync is not a ninth gate.
    row = rows.get("OBS-039")
    if row is None:
        f.append("ledger: OBS-039 has no row (F-M8-2's pin: the 6.15 cross-milestone section)")
    elif row[5] != "M6" or row[6] != "loomcore/SendSync.lean":
        f.append(
            "ledger: OBS-039 is (%s, %s), expected (M6, loomcore/SendSync.lean) "
            "(F-M8-2's pin: 6.15's first paragraph is M6's subject and its second is M8's)"
            % (row[5], row[6])
        )
    # F-M8-3's arm: the bijection rows stay M1's, at V1, in loomlint's
    # rules — M8's exit clause re-derives their subject and moves nothing.
    for oid, rule in (("OBS-043", "tools/loomlint.py rule caps"),
                      ("OBS-044", "tools/loomlint.py rule conversions")):
        row = rows.get(oid)
        if row is None:
            f.append("ledger: %s has no row (F-M8-3's pin: the M1 bijection rows)" % oid)
        elif row[4] != "V1" or row[5] != "M1" or row[6] != rule:
            f.append(
                "ledger: %s is (%s, %s, %s), expected (V1, M1, %s) "
                "(F-M8-3's pin: the bijection rows are M1's, and M8's exit re-derives their subject)"
                % (oid, row[4], row[5], row[6], rule)
            )
    return f


def render_dump(rows):
    d = {kind: dict(_by_kind(rows, kind)) for kind in
         ("slot", "init", "gates", "caps", "conversions", "boundary")}
    lines = [
        "slot: key %s two-fills %s resolution %s binding %s unfilled %s filler %s cache-key %s"
        % (d["slot"].get("key", ""), d["slot"].get("two-fills", ""), d["slot"].get("resolution", ""),
           d["slot"].get("binding", ""), d["slot"].get("unfilled", ""), d["slot"].get("filler", ""),
           d["slot"].get("cache-key", "")),
        "init: runs %s emit %s epoch %s failure %s"
        % (d["init"].get("runs", ""), d["init"].get("emit", ""), d["init"].get("epoch", ""),
           d["init"].get("failure", "")),
        "gates: closure %s count %s ninth %s fields %s decidable %s send-sync %s levels %s"
        % (d["gates"].get("closure", ""), d["gates"].get("count", ""), d["gates"].get("ninth", ""),
           d["gates"].get("fields", ""), d["gates"].get("decidable", ""), d["gates"].get("send-sync", ""),
           d["gates"].get("levels", "")),
        "caps: bijection %s gate %s two-totals %s count %s"
        % (d["caps"].get("bijection", ""), d["caps"].get("gate", ""), d["caps"].get("two-totals", ""),
           d["caps"].get("count", "")),
        "conversions: registry %s count %s limit %s"
        % (d["conversions"].get("registry", ""), d["conversions"].get("count", ""),
           d["conversions"].get("limit", "")),
        "boundary: slot-fill-office %s init-office %s bijections-owner %s"
        % (d["boundary"].get("slot-fill-office", ""), d["boundary"].get("init-office", ""),
           d["boundary"].get("bijections-owner", "")),
    ]
    return "\n".join(lines) + "\n"


def run_gate(root, model_rel=MODEL):
    root = Path(root)
    text = (root / model_rel).read_text(encoding="utf-8")
    rows = load_model(text)
    findings = check_model(rows)
    spec = (root / SPEC).read_text(encoding="utf-8") if (root / SPEC).exists() else ""
    findings += verify_against_spec(spec, rows)
    findings += bijection_findings(root, rows)
    findings += ledger_findings(root)
    findings += _plan_pins(root)
    return findings


CORPUS_EXPECTATIONS = {
    "obs-015-two-fills.tsv": ("signature-is-key", "slot: two-fills is"),
    "obs-040-emitting-initializer.tsv": ("initializer-no-emit", "init: emit is"),
    "obs-042-ninth-gate.tsv": ("gates-closed-at-eight", "gates: ninth is"),
}


def run_corpus(root=PROJECT):
    """Refuse every committed corpus mutant; returns (lines, ok)."""
    root = Path(root)
    lines = ["loom-m8-corpus: one committed falsifier input per discharged OBS row", ""]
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
    ap = argparse.ArgumentParser(description="the M8 mirror checker")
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
    print("m8model: %d findings" % len(findings))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
