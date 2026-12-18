#!/usr/bin/env python3
"""m7model: the mirror checker of the M7 plan.

Three offices, all deterministic (sorted findings, no clock, no randomness):

1. --gate    verify the committed model (evidence/plan/m7-model.tsv) is
             internally closed AND agrees with the spec's own sentences
             (loom-1.0-spec.md sections 2.9, 4.1, 4.2, 6.3, 6.10 and 6.11:
             the view/borrow law, the Chew protocol, regions, the nine
             effects, handlers and rows) AND agrees with the 1.1 plan's
             layer-7 sentence, its type-soundness sentence, its row-
             polymorphism strength pin, its region-model limitation, and
             the M7 exit cell, AND pins the ledger's M7 artifact rows, the
             Effects.lean co-tenancy (OBS-032/033 stay M3's rows in the
             same file, F-M7-2), the M3/M7 progress attribution (F-M7-1)
             and the OBS-026 wording record (F-M7-3).
2. --dump    print the canonical rendering of the model; loomcore/DumpM7.lean
             must print this byte-for-byte (the mirror-to-Lean round trip).
3. --corpus  refuse every committed corpus mutant in
             evidence/plan/m7-corpus/ (a mutant is a corrupted model that
             must FAIL the same checks, under its pinned law) and write
             evidence/plan/m7-corpus.txt; exits 1 if any mutant is
             accepted or refused under the wrong law.

The mirror is not the normative artifact (the Lean definitions are, at
V3, the level D-59 assigns); its office is red observability, today,
plus the round-trip target the Lean dump must match. It also pins the
three findings the M7 audit recorded (F-M7-1, F-M7-2, F-M7-3): the
parent plan's progress/preservation attribution (its 4-type-soundness
paragraph names "the central theorem of M3" while the milestone table
carries progress/preservation in M7's exit cell, and the exit cell
governs), the Effects.lean co-tenancy (OBS-046's artifact is M3's own
closed-office file, so M7's addition to it is additive and M3's named
theorems stay), and the OBS-026 ledger claim's "dynamic extent" wording,
which 6.3's own supersession sentence reads as the lexical, one-call
lifetime the block gives.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
MODEL = "evidence/plan/m7-model.tsv"
SPEC = "loom-1.0-spec.md"
PLAN = "loom-1.1-plan.md"
LEDGER = "evidence/plan/obligations.tsv"
CORPUS = "evidence/plan/m7-corpus"
EVIDENCE = "evidence/plan/m7-corpus.txt"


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

    The closure is two-sided (F-M7-7's repair): every committed cell must
    hold its expected value, and *no other cell may exist* — an unexpected
    or duplicate (kind, key) row is refused, so the model is closed at
    exactly the cells this checker pins and a silently added row reddens
    the mirror instead of passing unrendered (render_dump covers the
    pinned kinds only, so an unpinned row would also fall outside the
    DumpM7.lean round trip).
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

    cell("handler", "construct", "one",
         "one handler construct absorbs exceptions, async, cancellation, generators and iteration (6.10, D-9)")
    cell("handler", "shape", "record-of-continuations",
         "a handler is a first-class record of continuations (6.10, D-9)")
    cell("fail", "propagation", "up-the-row",
         "fail raises a typed error that propagates up the row (6.10, D-9)")
    cell("fail", "catch", "handler-catches",
         "fail propagates up the row until a handler catches it (6.10, D-9)")
    cell("fail", "resume", "yes",
         "a handler can resume (6.10, D-9)")
    cell("yield", "handler", "for",
         "yield produces a value to the enclosing handler, and for is its handler (6.10, D-47)")
    cell("yield", "direction", "to-enclosing-handler",
         "yield produces a value to the enclosing handler (6.10, D-47)")
    cell("region", "extent", "lexical",
         "a region r { ... } is lexically scoped: its extent is the block that introduces it (6.3, D-19, D-24)")
    cell("region", "death", "one-call-at-scope-exit",
         "the whole region dies in one call at scope exit (6.3, D-19)")
    cell("region", "alias-law", "suspended-inside",
         "the aliasing law does not hold inside a region, and a region is not an exception to it (6.3, D-19)")
    cell("region", "contents", "cyclic-shared-structure",
         "regions admit cyclic and shared structure, the pressure valve's own business (6.3, D-6, D-19)")
    cell("region", "escape", "checked",
         "what a region checks is escape: a value outliving the region may not borrow from it (6.3, D-19)")
    cell("region", "safety", "not-borrow-checking",
         "region safety is not a weaker borrow check and not an instance of one (6.3, D-19, D-24)")
    cell("view", "kind", "borrow",
         "a view is the &T mode read at a use and not a reference form of its own (2.9, D-18, D-23)")
    cell("view", "modes", "own-share-mut",
         "the three parameter modes are the consumed T, the shared &T and the exclusive &mut T (2.9, D-18)")
    cell("holder", "writable", "one-at-a-time",
         "a copy-on-write reference has exactly one writable holder at a time (2.9, D-23)")
    cell("holder", "proof", "mut-is-uniqueness",
         "&mut T is a proof of uniqueness, and the law that there is one writable holder is the aliasing law read at the parameter modes (2.9, D-6, D-23)")
    cell("chew", "protocol", "Chew",
         "Chew is the protocol: the format and the rules (4.1, D-16)")
    cell("chew", "unit", "chi",
         "chi is a producer's input unit, and the word Chew is never an input unit (4.1, D-16)")
    cell("chew", "destination", "named-target",
         "destination is a named target such as node.js, C, or an Arduino compiler (4.1, D-16)")
    cell("chew", "edition", "part-of-protocol",
         "Chew v0 is editioned, so an edition number is part of the protocol (4.2, D-16)")
    cell("chew", "abi", "open-extension",
         "Chew has an ABI open extension for backends, so a backend is added without editing the protocol (4.2, D-16)")
    cell("chew", "ordering", "resolved-or-refused",
         "forward-reference and ordering in the IR must be resolved or refused by the protocol, and never by luck (4.2, D-16)")
    cell("chew", "debugger", "rung-agnostic",
         "a rung-agnostic debugger is part of Chew v0, independent of the rung that produced a chi (4.2, D-16)")
    cell("row", "order", "source-order",
         "the order of the effects in a row is the source order of the function's body (6.10, D-9)")
    cell("row", "canonicalise", "none",
         "a checker may not canonicalise the row, because the one surface form the dialect fixes is a sequence (6.10, D-0, D-9)")
    cell("row", "polymorphism", "passthrough",
         "rows are polymorphic, so a higher-order function passes its callbacks' effects through (6.10, D-9)")
    cell("row", "unification", "none",
         "the theorem is stated at the spec's own strength: pass-through of the callback's row, not general row unification (the 1.1 plan's risk table)")
    cell("row", "purity", "checked-absence",
         "a function with no effect row is pure, and the checker enforces it: the absence of a row is a machine-checked purity claim (6.10, D-9)")
    cell("progress", "g0", "no-stuck-states",
         "G0 totality: no stuck states, by OBS-045 termination (the 1.1 plan's type-soundness paragraph)")
    cell("progress", "g1", "modulo-handler-dispatch",
         "G1 progress/preservation modulo effect handler dispatch (the 1.1 plan's type-soundness paragraph)")
    cell("progress", "stage", "per-stage",
         "progress and preservation for Core under the handler semantics, stated per stage (the 1.1 plan's type-soundness paragraph)")
    cell("boundary", "effects", "nine",
         "the effect vocabulary is closed at nine, so M3's soundness theorems extend to the full effect set over exactly nine effects (6.10, D-47)")
    cell("boundary", "region-model", "6.3-limited-allowed-recorded",
         "a 6.3-limited region model is acceptable if the ledger row records the limitation (the 1.1 plan's risk table)")
    expected_keys = set(EXPECTED_CELLS)
    for kind, key in sorted(seen):
        if (kind, key) not in expected_keys:
            f.append(
                "model: unexpected cell (%s, %s) — the model is closed at the committed cells "
                "and an unpinned row also falls outside the DumpM7.lean round trip (F-M7-7)"
                % (kind, key)
            )
    return f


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
    """Agreement of the model with the spec's own sentences of 2.9, 4.1,
    4.2, 6.3, 6.10 and 6.11."""
    f = []
    sec29 = _flat(_section(spec_text, "2.9"))
    sec41 = _flat(_section(spec_text, "4.1"))
    sec42 = _flat(_section(spec_text, "4.2"))
    sec63 = _flat(_section(spec_text, "6.3"))
    sec610 = _flat(_section(spec_text, "6.10"))
    sec611 = _flat(_section(spec_text, "6.11"))
    for num, sec, needle in (
        ("2.9", sec29, "A view is a borrow: the &T share mode D-18 fixes, read at a use, and not a second reference form beside it"),
        ("2.9", sec29, "A view is a borrow, and the two names are one mechanism"),
        ("2.9", sec29, "Aliasing XOR mutation holds over own, & and &mut, and &mut T is a proof of uniqueness"),
        ("2.9", sec29, "The one writable holder of a copy-on-write reference is therefore its &mut T"),
        ("2.9", sec29, "No hidden copy and no reference count exists on the copy-on-write path"),
        ("2.9", sec29, "A copy happens only where the source writes it \u2014 the explicit clone"),
        ("4.1", sec41, "Chew is the protocol: the format and the rules"),
        ("4.1", sec41, "chi is a producer's input unit, built from closed definitions in an intermediate representation"),
        ("4.1", sec41, "destination is a named target such as node.js, C, or an Arduino compiler"),
        ("4.1", sec41, "The word chi is never the protocol, and the word Chew is never an input unit"),
        ("4.2", sec42, "Chew v0 is editioned, so an edition number is part of the protocol and two editions are not the same protocol"),
        ("4.2", sec42, "Chew has an ABI open extension for backends, so a backend is added without editing the protocol"),
        ("4.2", sec42, "Forward-reference and ordering in the IR must be resolved or refused by the protocol, and never by luck"),
        ("4.2", sec42, "A rung-agnostic debugger is part of Chew v0, and it is independent of the rung that produced a chi"),
        ("6.3", sec63, "The aliasing law \u2014 aliasing XOR mutation \u2014 is enforced statically over own, & and &mut"),
        ("6.3", sec63, "Regions admit cyclic and shared structure because the aliasing law does not hold inside one"),
        ("6.3", sec63, "What a region checks is escape: a value outliving the region may not borrow from it"),
        ("6.3", sec63, "Region safety is not a weaker borrow check and is not an instance of one, and neither mechanism may be described in terms of the other"),
        ("6.3", sec63, "Its extent is the block that introduces it, and the whole region dies in one call at scope exit"),
        ("6.3", sec63, "the region's extent is lexical and the drafting benefit \"dynamic extent\" is superseded as a scope description"),
        ("6.3", sec63, "A reference whose type is &r T is a member of region r"),
        ("6.10", sec610, "The nine are emit, fail, alloc, async, net, io, native, gpu and yield"),
        ("6.10", sec610, "no other effect exists"),
        ("6.10", sec610, "Exactly two of the nine are stage-0 effects, and they are emit and fail"),
        ("6.10", sec610, "A function with no effect row is pure, and the checker enforces it"),
        ("6.10", sec610, "Rows are polymorphic, so a higher-order function passes its callbacks' effects through"),
        ("6.10", sec610, "The order of the effects in a row is the source order of the function's body"),
        ("6.10", sec610, "a checker may not canonicalise the row"),
        ("6.10", sec610, "A handler is a first-class record of continuations"),
        ("6.10", sec610, "One handler construct absorbs exceptions, async, cancellation, generators and iteration"),
        ("6.10", sec610, "fail propagates up the row until a handler catches it, and a handler can resume"),
        ("6.10", sec610, "yield | produces a value to the enclosing handler, and for is its handler"),
        ("6.11", sec611, "A tenth effect requires a decision entry and is not a dialect choice"),
    ):
        if needle not in sec:
            f.append("spec %s: %r is not found" % (num, needle))
    return f


def _plan_pins(root):
    """The 1.1 plan's own M7 sentences and the F-M7-1 pin, read from the
    ratified plan's words: the layer-7 sentence, the type-soundness
    paragraph (whose 'the central theorem of M3' attribution is F-M7-1's
    record), the row-polymorphism strength pin, the region-model
    limitation, and the M7 and M3 exit cells (the exit cells govern the
    exit-clause closed world)."""
    f = []
    root = Path(root)
    plan = root / PLAN
    if not plan.exists():
        return ["plan: the 1.1 plan is missing"]
    plan_text = plan.read_text(encoding="utf-8")
    flat = _clean(plan_text)
    if ("operational semantics of effect handlers (fail propagation, resumption, yield/for, "
            "OBS-034, 046, 021, 055) and regions/borrows (OBS-017, 026)") not in flat:
        f.append("plan: the layer-7 sentence is not found (the handlers/regions office pin)")
    if ("G0 totality (no stuck states, by OBS-045 termination) and G1 progress/preservation "
            "modulo effect handler dispatch") not in flat:
        f.append("plan: the per-stage soundness sentence is not found (the progress pin)")
    if ("The central theorem of M3 is progress and preservation for Core under the handler "
            "semantics, stated per stage") not in flat:
        f.append("plan: the type-soundness paragraph's attribution sentence is not found (F-M7-1's record)")
    if ("a program whose row is empty performs no effect (OBS-032's converse), and a performed "
            "effect appears in the row (OBS-033)") not in flat:
        f.append("plan: the effect-soundness sentence is not found (the full-effects pin)")
    if ("the theorem is stated at the spec's own strength: pass-through of the callback's row, "
            "not general row unification; anything stronger needs a new decision entry") not in flat:
        f.append("plan: the row-polymorphism strength sentence is not found (the passthrough-strength pin)")
    if "a \u00a76.3-limited region model is acceptable if the ledger row records the limitation" not in flat:
        f.append("plan: the region-model limitation sentence is not found (the region-model pin)")
    m7_cell = None
    m3_cell = None
    for line in plan_text.splitlines():
        if re.match(r"^\|\s*`M7`\s*\|", line):
            m7_cell = line
        if re.match(r"^\|\s*`M3`\s*\|", line):
            m3_cell = line
    if m7_cell is None:
        f.append("plan: the milestone table has no M7 row (the exit-cell pin)")
    else:
        cell = _clean(m7_cell)
        if "progress/preservation for Core" not in cell:
            f.append("plan: the M7 exit cell does not name progress/preservation for Core (F-M7-1's pin)")
        if "handler laws" not in cell:
            f.append("plan: the M7 exit cell does not name the handler laws")
        if "the soundness theorems of M3 extended to the full effect set" not in cell:
            f.append("plan: the M7 exit cell does not name the M3 soundness extension to the full effect set")
    # F-M7-1's pin, the other side: M3's exit cell is the registry's own
    # operative attribution (decidability and the stage-0 closure), and it
    # carries no progress/preservation clause — the divergence the finding
    # records, pinned on both sides so a silent edit of either cell reddens.
    if m3_cell is None:
        f.append("plan: the milestone table has no M3 row (F-M7-1's pin, the other side)")
    else:
        cell = _clean(m3_cell)
        if "type-checking decidability theorem" not in cell or "stage-0 closure theorem" not in cell:
            f.append("plan: the M3 exit cell does not name decidability and the stage-0 closure (F-M7-1's pin)")
        if "progress" in cell:
            f.append("plan: the M3 exit cell names progress, which the finding records as M7's clause (F-M7-1's pin)")
    return f


def ledger_findings(root):
    """The M7 artifact pin: the ledger's six M7 rows point at exactly
    Handlers.lean, Regions.lean and Effects.lean (OBS-046's row, whose
    artifact is M3's own closed-office file — the F-M7-2 co-tenancy pin,
    which also verifies OBS-032/033 stay M3's rows in that same file), and
    the OBS-026 claim wording is pinned verbatim (the F-M7-3 record: the
    ledger's 'dynamic extent' phrasing against 6.3's own supersession
    sentence). A drifted ledger reddens the mirror."""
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
        "OBS-017": ("M7", "loomcore/Regions.lean"),
        "OBS-021": ("M7", "loomcore/Handlers.lean"),
        "OBS-026": ("M7", "loomcore/Regions.lean"),
        "OBS-034": ("M7", "loomcore/Handlers.lean"),
        "OBS-046": ("M7", "loomcore/Effects.lean"),
        "OBS-055": ("M7", "loomcore/Handlers.lean"),
    }
    for oid, (milestone, artifact) in expected.items():
        row = rows.get(oid)
        if row is None:
            f.append("ledger: %s has no row (the M7 artifact pin)" % oid)
        elif row[5] != milestone or row[6] != artifact:
            f.append(
                "ledger: %s is (%s, %s), expected (%s, %s) (the M7 artifact pin%s)"
                % (oid, row[5], row[6], milestone, artifact,
                   "; F-M7-2's pin: OBS-046's artifact is M3's own file, and M7's addition to it is additive"
                   if oid == "OBS-046" else "")
            )
    # F-M7-2's arm: the co-tenancy is pinned on both sides — OBS-046 is M7's
    # row in M3's file, and OBS-032/033 stay M3's rows in that same file. A
    # silent reassignment of any of the three reddens the mirror.
    for oid in ("OBS-032", "OBS-033"):
        row = rows.get(oid)
        if row is None:
            f.append("ledger: %s has no row (F-M7-2's pin: the Effects.lean co-tenancy)" % oid)
        elif row[5] != "M3" or row[6] != "loomcore/Effects.lean":
            f.append(
                "ledger: %s is (%s, %s), expected (M3, loomcore/Effects.lean) "
                "(F-M7-2's pin: OBS-046's artifact is M3's own file, and M3's rows stay in it)"
                % (oid, row[5], row[6])
            )
    # F-M7-3's arm: the OBS-026 claim wording is pinned verbatim, and the
    # spec's own supersession sentence is verified by verify_against_spec —
    # both sides of the record, so a silent edit of either reddens.
    row = rows.get("OBS-026")
    if row is None:
        f.append("ledger: OBS-026 has no row (F-M7-3's pin: the wording record)")
    elif row[2] != "regions have dynamic extent and admit recursion (operational account)":
        f.append(
            "ledger: OBS-026's claim is %r, expected the committed wording "
            "'regions have dynamic extent and admit recursion (operational account)' (F-M7-3's pin)"
            % row[2]
        )
    return f


def render_dump(rows):
    d = {kind: dict(_by_kind(rows, kind)) for kind in
         ("handler", "fail", "yield", "region", "view", "holder", "chew", "row", "progress", "boundary")}
    lines = [
        "handler: construct %s shape %s"
        % (d["handler"].get("construct", ""), d["handler"].get("shape", "")),
        "fail: propagation %s catch %s resume %s"
        % (d["fail"].get("propagation", ""), d["fail"].get("catch", ""), d["fail"].get("resume", "")),
        "yield: handler %s direction %s"
        % (d["yield"].get("handler", ""), d["yield"].get("direction", "")),
        "region: extent %s death %s alias-law %s contents %s escape %s safety %s"
        % (d["region"].get("extent", ""), d["region"].get("death", ""), d["region"].get("alias-law", ""),
           d["region"].get("contents", ""), d["region"].get("escape", ""), d["region"].get("safety", "")),
        "view: kind %s modes %s"
        % (d["view"].get("kind", ""), d["view"].get("modes", "")),
        "holder: writable %s proof %s"
        % (d["holder"].get("writable", ""), d["holder"].get("proof", "")),
        "chew: protocol %s unit %s destination %s edition %s abi %s ordering %s debugger %s"
        % (d["chew"].get("protocol", ""), d["chew"].get("unit", ""), d["chew"].get("destination", ""),
           d["chew"].get("edition", ""), d["chew"].get("abi", ""), d["chew"].get("ordering", ""),
           d["chew"].get("debugger", "")),
        "row: order %s canonicalise %s polymorphism %s unification %s purity %s"
        % (d["row"].get("order", ""), d["row"].get("canonicalise", ""), d["row"].get("polymorphism", ""),
           d["row"].get("unification", ""), d["row"].get("purity", "")),
        "progress: g0 %s g1 %s stage %s"
        % (d["progress"].get("g0", ""), d["progress"].get("g1", ""), d["progress"].get("stage", "")),
        "boundary: effects %s region-model %s"
        % (d["boundary"].get("effects", ""), d["boundary"].get("region-model", "")),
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
    "obs-017-second-writer.tsv": ("alias-xor-mutation", "holder: writable is"),
    "obs-021-chew-collision.tsv": ("chew-one-word-one-meaning", "chew: unit is"),
    "obs-026-region-escape.tsv": ("region-escape-checked", "region: escape is"),
    "obs-034-row-drop.tsv": ("fail-propagates-and-resumes", "fail: propagation is"),
    "obs-046-row-unification.tsv": ("row-passthrough-not-unification", "row: unification is"),
    "obs-055-unchecked-requirement.tsv": ("chew-requirements-checked", "chew: debugger is"),
}


def run_corpus(root=PROJECT):
    """Refuse every committed corpus mutant; returns (lines, ok)."""
    root = Path(root)
    lines = ["loom-m7-corpus: one committed falsifier input per discharged OBS row", ""]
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
    ap = argparse.ArgumentParser(description="the M7 mirror checker")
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
    print("m7model: %d findings" % len(findings))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
