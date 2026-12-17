#!/usr/bin/env python3
"""m5model: the mirror checker of the M5 plan.

Three offices, all deterministic (sorted findings, no clock, no randomness):

1. --gate    verify the committed model (evidence/plan/m5-model.tsv) is
             internally closed AND agrees with the spec's own sentences
             (loom-1.0-spec.md sections 6.2, 6.6, 6.7, 6.10 and 6.13 —
             the special-members closure of D-18, the cross-document
             authorization of D-2/D-5/D-8, the total hygiene of D-2, the
             row-order law of D-9, the layout closure of D-30) AND agrees
             with the ledger's M5 artifact rows (the F-M5-1 pin, recorded
             and pinned on both sides: the ledger assigns OBS-036 to
             loomcore/Layout.lean while the ratified 1.1 plan's layering
             names it under Elaborate.lean — the ledger governs, per
             D-60, and a silent change on either side reddens the mirror)
             and the decision log's D-61 entry (the round-trip law the
             M5 exit clause inherits).
2. --dump    print the canonical rendering of the model; loomcore/DumpM5.lean
             must print this byte-for-byte (the mirror-to-Lean round trip).
3. --corpus  refuse every committed corpus mutant in
             evidence/plan/m5-corpus/ (a mutant is a corrupted model that
             must FAIL the same checks, under its pinned law) and write
             evidence/plan/m5-corpus.txt; exits 1 if any mutant is
             accepted or refused under the wrong law.

The mirror is not the normative artifact (the Lean definitions are, at
V3, the level D-59 assigns); its office is red observability, today,
plus the round-trip target the Lean dump must match. It also pins the
two findings the M5 audit recorded (F-M5-1, F-M5-2): the OBS-036
artifact divergence between the ledger and the 1.1 plan's layering is
pinned symmetrically, and the retired playbook milestone "M1.5" of
spec 6.6 is pinned present — the ratified plan has no M1.5 row, and a
silent repair or a re-anchoring both redden the mirror.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
MODEL = "evidence/plan/m5-model.tsv"
SPEC = "loom-1.0-spec.md"
LEDGER = "evidence/plan/obligations.tsv"
DECISIONS = "loom-1.0-decisions.md"
PLAN = "loom-1.1-plan.md"
CORPUS = "evidence/plan/m5-corpus"
EVIDENCE = "evidence/plan/m5-corpus.txt"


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


SCHEMA = {
    ("elaboration", "artifact"),
    ("elaboration", "surface-to-core"),
    ("elaboration", "deterministic"),
    ("special", "set"),
    ("special", "copy"),
    ("special", "parameter-modes"),
    ("special", "perfect-forwarding"),
    ("hygiene", "total"),
    ("hygiene", "escape-hatch"),
    ("hygiene", "ambient-bindings"),
    ("hygiene", "atomics-default"),
    ("hygiene", "relaxed-optout"),
    ("row", "canonicalisation"),
    ("row", "order"),
    ("row", "surface-form"),
    ("layout", "artifact"),
    ("layout", "modifiers"),
    ("layout", "order"),
    ("layout", "packed-align-compose"),
    ("layout", "vector-combines"),
    ("crossdoc", "concepts"),
    ("crossdoc", "pointers"),
    ("crossdoc", "pointer-consistency"),
    ("crossdoc", "contradiction"),
    ("roundtrip", "property"),
    ("roundtrip", "corpus"),
    ("typing", "preserved"),
    ("typing", "checker"),
}


def closed_world_findings(rows):
    """F-M5-3's repair: the model is closed under addition, not just
    corruption. A row whose (kind, key) is not in the schema, and any
    duplicate cell, is a finding — a corpus mutant that *prepends* a
    contradicting row (so the original last-wins in the dict) can no
    longer evade the mirror, and neither can unknown-kind junk."""
    f = []
    seen = set()
    for kind, key, _value in rows:
        if (kind, key) not in SCHEMA:
            f.append("model: unknown cell %s %s is not in the closed schema" % (kind, key))
        elif (kind, key) in seen:
            f.append("model: duplicate cell %s %s (last-wins would mask the first)" % (kind, key))
        seen.add((kind, key))
    return f


def check_model(rows):
    """Internal closure of the model. Empty list means the model is closed."""
    f = closed_world_findings(rows)

    def cell(kind, key, expected, detail):
        v = _dict(rows, kind).get(key)
        if v != expected:
            f.append("%s: %s is %r, expected %r (%s)" % (kind, key, v, expected, detail))
        return v

    cell("elaboration", "artifact", "loomcore/Elaborate.lean",
         "elaboration is loomcore/Elaborate.lean's office (the 1.1 plan's layer 6)")
    cell("elaboration", "surface-to-core", "yes",
         "elaboration maps the parser's surface AST to Core, and nothing else")
    cell("elaboration", "deterministic", "yes",
         "elaboration is a deterministic function of its input")
    cell("special", "set", "destructor-only",
         "the special members are closed at exactly one member, the destructor (D-18)")
    cell("special", "copy", "explicit-clone-call",
         "copy is an explicit library call, x.clone(), and never a member")
    cell("special", "parameter-modes", "consume-share-borrow",
         "the parameter modes are closed at exactly three: T consume, &T share and &mut T borrow")
    cell("special", "perfect-forwarding", "none",
         "perfect forwarding is not a feature (D-18)")
    cell("hygiene", "total", "yes",
         "macro hygiene is total (D-2)")
    cell("hygiene", "escape-hatch", "none",
         "there is no escape hatch, and an unhygienic need is served by declaring ambient bindings")
    cell("hygiene", "ambient-bindings", "environment-row",
         "the wanted ambient bindings are declared in the environment row, never reached by an escape")
    cell("hygiene", "atomics-default", "sequential-consistency",
         "Atomic(T) is a library type and its memory ordering is sequentially consistent by default (D-8)")
    cell("hygiene", "relaxed-optout", "named-single",
         "relaxed is the one explicit, named opt-out, and no other ordering is exposed (D-8)")
    cell("row", "canonicalisation", "none",
         "a checker may not canonicalise the row (D-9)")
    cell("row", "order", "source-order",
         "the order of the effects in a row is the source order of the function's body (D-9)")
    cell("row", "surface-form", "single-bang-suffix",
         "the effect row arrives as a ! suffix on the return type, and it has a single surface form")
    cell("layout", "artifact", "loomcore/Layout.lean",
         "the layout modifier closure is loomcore/Layout.lean's office (the ledger's registry of record, D-60)")
    cell("layout", "modifiers", "vector-packed-align",
         "the modifier set is closed at exactly three: vector, packed and align (D-30)")
    cell("layout", "order", "vector-packed-align",
         "the canonical order of the modifiers is vector first, then packed, then align (D-30)")
    cell("layout", "packed-align-compose", "yes",
         "packed acts on the field layout and align acts on the type, so the two compose and are not a conflict")
    cell("layout", "vector-combines", "nothing",
         "vector combines with nothing: layout(vector, packed) and layout(vector, align: n) are defects")
    cell("crossdoc", "concepts", "12",
         "the cross-document table grows from 8 concepts to 12 (spec 6.6)")
    cell("crossdoc", "pointers", "D-2,D-5,D-8,D-18,D-19,D-20",
         "the pointers spec 6.6 names are its five clauses' decisions, each CLOSED in the log")
    cell("crossdoc", "pointer-consistency", "yes",
         "every pointer the cross-document table cites resolves to the clause and decision that authorizes it")
    cell("crossdoc", "contradiction", "defect",
         "a contradiction of any authorized invariant is a defect, not a dialect choice")
    cell("roundtrip", "property", "elaborate-render-elaborate-id",
         "the round-trip property: elaborate, then render, then elaborate again, is the identity on Core")
    cell("roundtrip", "corpus", "green-and-red",
         "the round-trip ships with a committed corpus of green inputs and committed red breakers")
    cell("typing", "preserved", "yes",
         "elaboration preserves typing: a well-typed surface program elaborates to a well-typed Core program")
    cell("typing", "checker", "statics-decidables",
         "the elaboration-preserves-typing theorem is stated against Statics' decidability instances (M3's office)")
    return f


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
        re.sub(r"\s*\[D-\d+\]", "", text.replace("`", "")).split()
    )


def _flat(section_text):
    return _clean(section_text or "")


def verify_against_spec(spec_text, rows):
    """Agreement of the model with the spec's own sentences of 6.2, 6.6,
    6.7, 6.10 and 6.13."""
    f = []
    sec62 = _flat(_section(spec_text, "6.2"))
    sec66 = _flat(_section(spec_text, "6.6"))
    sec67 = _flat(_section(spec_text, "6.7"))
    sec610 = _flat(_section(spec_text, "6.10"))
    sec613 = _flat(_section(spec_text, "6.13"))
    for num, sec, needle in (
        ("6.2", sec62, "The set of special members is closed at exactly one member, the destructor"),
        ("6.2", sec62, "No copy constructor, assignment operator, move constructor or rvalue reference exists"),
        ("6.2", sec62, "Copy is an explicit library call, x.clone(),"),
        ("6.2", sec62, "The parameter modes are closed at exactly three, T consume, &T share and &mut T borrow"),
        ("6.2", sec62, "Perfect forwarding is not a feature"),
        ("6.6", sec66, "M1.5 grows the auditor's cross-document table from 8 concepts to 12"),
        ("6.6", sec66, "Each invariant has a CLOSED, LLM-ratified decision to cite, so the cross-document table is authorized to treat a contradiction of any of them as a defect"),
        ("6.7", sec67, "Macro hygiene is total, with no escape hatch"),
        ("6.7", sec67, "An unhygienic use case is served by declaring the wanted ambient bindings in the environment row, never by an escape from hygiene"),
        ("6.7", sec67, "Atomic(T) is a library type and its memory ordering is sequentially consistent by default"),
        ("6.7", sec67, "relaxed is the one explicit, named opt-out, and no other ordering is exposed"),
        ("6.10", sec610, "The order of the effects in a row is the source order of the function's body"),
        ("6.10", sec610, "a checker may not canonicalise the row"),
        ("6.10", sec610, "A program that performs net and then fail writes ! net, fail(Bad)"),
        ("6.10", sec610, "The effect row arrives as a ! suffix on the return type, and it has a single surface form"),
        ("6.13", sec613, "A layout is part of a type, and it is not an attribute"),
        ("6.13", sec613, "The modifier set is closed at exactly three, and the three are vector, packed and align"),
        ("6.13", sec613, "vector first, then packed, then align"),
        ("6.13", sec613, "packed places the fields with no interior padding; align: n then raises the type's alignment to n"),
        ("6.13", sec613, "vector combines with nothing"),
        ("6.13", sec613, "layout(vector, packed) and layout(vector, align: n) are defects"),
    ):
        if needle not in sec:
            f.append("spec %s: %r is not found" % (num, needle))
    if "M1.5" not in sec66:
        f.append(
            "spec 6.6: the retired playbook milestone 'M1.5' is not found "
            "(F-M5-2 recorded the stale pointer; the mirror pins its presence, not its truth)"
        )
    return f


def ledger_findings(root):
    """The F-M5-1 artifact pin, symmetric: the ledger's five M5 rows point
    at exactly Elaborate.lean (four) and Layout.lean (OBS-036), the
    ratified 1.1 plan's layering names the layout modifier closure under
    Elaborate.lean (the recorded divergence, not repaired), the ratified
    plan has no M1.5 milestone row (F-M5-2's other side), and the D-61
    entry names round-trip. A silent change on either side reddens the
    mirror."""
    f = []
    root = Path(root)
    path = root / LEDGER
    if not path.exists():
        return ["ledger: the obligation ledger is missing"]
    artifacts = {}
    for line in path.read_text(encoding="utf-8").splitlines()[1:]:
        cols = line.split("\t")
        if len(cols) == 7 and cols[5] == "M5":
            artifacts[cols[0]] = cols[6]
    expected = {
        "OBS-025": "loomcore/Elaborate.lean",
        "OBS-028": "loomcore/Elaborate.lean",
        "OBS-031": "loomcore/Elaborate.lean",
        "OBS-036": "loomcore/Layout.lean",
        "OBS-053": "loomcore/Elaborate.lean",
    }
    if artifacts != expected:
        f.append(
            "ledger: the M5 artifact rows are %r, expected %r (the F-M5-1 pin: the ledger is the registry of record, D-60)"
            % (artifacts, expected)
        )
    plan = root / PLAN
    if plan.exists():
        plan_text = plan.read_text(encoding="utf-8")
        if not re.search(r"the\s+layout\s+modifier\s+closure\s+\(OBS-036\)", plan_text):
            f.append(
                "plan: the 1.1 plan's layering no longer names the layout modifier closure (OBS-036) under Elaborate.lean "
                "(F-M5-1 recorded the divergence; a silent repair on either side reddens the mirror)"
            )
        if re.search(r"^\|\s*`M1\.5`\s*\|", plan_text, re.M):
            f.append("plan: the ratified plan carries an M1.5 milestone row (F-M5-2's pin refuses it)")
    else:
        f.append("plan: the ratified 1.1 plan is missing")
    decisions = root / DECISIONS
    if decisions.exists():
        text = decisions.read_text(encoding="utf-8")
        m = re.search(r"^## D-61:.*?(?=^## D-62:)", text, re.M | re.S)
        if m is None or "round-trip" not in m.group(0):
            f.append("decisions: the D-61 entry does not name round-trip (the round-trip law M5 inherits)")
    return f


def render_dump(rows):
    d = {kind: dict(_by_kind(rows, kind)) for kind in
         ("elaboration", "special", "hygiene", "row", "layout", "crossdoc", "roundtrip", "typing")}
    lines = [
        "elaboration: artifact %s surface-to-core %s deterministic %s"
        % (d["elaboration"].get("artifact", ""), d["elaboration"].get("surface-to-core", ""),
           d["elaboration"].get("deterministic", "")),
        "special: set %s copy %s modes %s forwarding %s"
        % (d["special"].get("set", ""), d["special"].get("copy", ""),
           d["special"].get("parameter-modes", ""), d["special"].get("perfect-forwarding", "")),
        "hygiene: total %s escape-hatch %s ambient %s atomics %s relaxed %s"
        % (d["hygiene"].get("total", ""), d["hygiene"].get("escape-hatch", ""),
           d["hygiene"].get("ambient-bindings", ""), d["hygiene"].get("atomics-default", ""),
           d["hygiene"].get("relaxed-optout", "")),
        "row: canonicalisation %s order %s form %s"
        % (d["row"].get("canonicalisation", ""), d["row"].get("order", ""),
           d["row"].get("surface-form", "")),
        "layout: artifact %s modifiers %s order %s compose %s vector-combines %s"
        % (d["layout"].get("artifact", ""), d["layout"].get("modifiers", ""),
           d["layout"].get("order", ""), d["layout"].get("packed-align-compose", ""),
           d["layout"].get("vector-combines", "")),
        "crossdoc: concepts %s pointers %s consistency %s contradiction %s"
        % (d["crossdoc"].get("concepts", ""), d["crossdoc"].get("pointers", ""),
           d["crossdoc"].get("pointer-consistency", ""), d["crossdoc"].get("contradiction", "")),
        "roundtrip: property %s corpus %s"
        % (d["roundtrip"].get("property", ""), d["roundtrip"].get("corpus", "")),
        "typing: preserved %s checker %s"
        % (d["typing"].get("preserved", ""), d["typing"].get("checker", "")),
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
    return findings


CORPUS_EXPECTATIONS = {
    "obs-025-copy-constructor.tsv": ("special-members-closed", "special: set is"),
    "obs-028-hygiene-escape.tsv": ("hygiene-total", "hygiene: escape-hatch is"),
    "obs-031-row-canonicalised.tsv": ("row-order-source", "row: canonicalisation is"),
    "obs-036-fourth-modifier.tsv": ("layout-modifiers-closed", "layout: modifiers is"),
    "obs-053-pointer-drift.tsv": ("crossdoc-pointer-consistent", "crossdoc: pointer-consistency is"),
}


def run_corpus(root=PROJECT):
    """Refuse every committed corpus mutant; returns (lines, ok)."""
    root = Path(root)
    lines = ["loom-m5-corpus: one committed falsifier input per discharged OBS row", ""]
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
    ap = argparse.ArgumentParser(description="the M5 mirror checker")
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
    print("m5model: %d findings" % len(findings))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
