#!/usr/bin/env python3
"""m5model: the mirror checker of the M5 plan.

Three offices, all deterministic (sorted findings, no clock, no randomness):

1. --gate    verify the committed model (evidence/plan/m5-model.tsv) is
             internally closed AND agrees with the spec's own sentences
             (loom-1.0-spec.md sections 6.2, 6.6, 6.7, 6.10 and 6.13: the
             special-member closure, the M1.5 authorization, total hygiene,
             the row-order law, the layout modifier closure) AND agrees
             with the ledger's M5 artifact rows and the 1.1 plan's own
             layering and exit-gate sentences (the one-artifact pin: the
             elaborator is Elaborate.lean's office and the layout closure
             is Layout.lean's, never two implementations of either, and
             the round trip is D-61's property).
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
two findings the M5 audit recorded (F-M5-1, F-M5-2): the stale "four
effects" count of the emptiness-law sentence is read once (its presence
is the record, not its truth; D-47 closed the vocabulary at nine), and
the missing blank line between 6.7's last paragraph and 6.8's heading is
pinned (a silent repair reddens the mirror, exactly as a third copy
would redden F-M4-1's).
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
MODEL = "evidence/plan/m5-model.tsv"
SPEC = "loom-1.0-spec.md"
PLAN = "loom-1.1-plan.md"
LEDGER = "evidence/plan/obligations.tsv"
CORPUS = "evidence/plan/m5-corpus"
EVIDENCE = "evidence/plan/m5-corpus.txt"

SPECIAL_CHECK = "destructor-only"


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
    """Internal closure of the model. Empty list means the model is closed."""
    f = []

    def cell(kind, key, expected, detail):
        v = _dict(rows, kind).get(key)
        if v != expected:
            f.append("%s: %s is %r, expected %r (%s)" % (kind, key, v, expected, detail))
        return v

    cell("special", "members", SPECIAL_CHECK,
         "the set of special members is closed at exactly one member, the destructor")
    cell("special", "modes", "consume,share,borrow",
         "the parameter modes are closed at exactly three: consume, share and borrow")
    cell("special", "forwarding", "refused",
         "perfect forwarding is not a feature")
    cell("hygiene", "escape", "none",
         "macro hygiene is total, with no escape hatch")
    cell("hygiene", "capture", "unbound-name-refused",
         "elaboration never captures an unbound name; a capture is refused")
    cell("hygiene", "ambient", "environment-row",
         "an unhygienic use case is served by declaring the wanted ambient bindings in the environment row")
    cell("hygiene", "atomic-ordering", "sc-with-relaxed-opt-out",
         "atomics are sequentially consistent by default and relaxed is the one named opt-out")
    cell("rows", "canonicalisation", "none",
         "a checker may not canonicalise the row: source order is semantic")
    cell("rows", "order", "source-order-preserved",
         "the order of the effects in a row is the source order of the function's body, preserved across elaboration")
    cell("rows", "polymorphism", "pass-through",
         "rows are polymorphic, so a higher-order function passes its callbacks' effects through")
    cell("layout", "modifiers", "vector,packed,align",
         "the layout modifier set is closed at exactly three")
    cell("layout", "order", "vector-packed-align",
         "the canonical order of the modifiers is vector first, then packed, then align")
    cell("layout", "composition", "packed-align-compose",
         "packed acts on the field layout, align acts on the type, so the two compose and are not a conflict")
    cell("layout", "vector", "combines-with-nothing",
         "a vector layout is the whole storage requirement, so it combines with nothing")
    cell("layout", "atomic-packed", "refused",
         "packed may not be applied to a type whose fields are atomic")
    cell("m15", "concepts", "8-to-12",
         "M1.5 grows the auditor's cross-document table from 8 concepts to 12")
    cell("m15", "authorization", "closed",
         "each invariant has a CLOSED, LLM-ratified decision to cite, so the table is authorized to treat a contradiction as a defect")
    cell("m15", "invariants", "closed-ratified",
         "the authorization covers exactly the closed, ratified invariants it names")
    cell("elaborate", "artifact", "loomcore/Elaborate.lean",
         "the elaborator is loomcore/Elaborate.lean, the one normative artifact")
    cell("elaborate", "function", "elaborate_core",
         "elaboration is the function elaborate_core, from the surface AST to Core")
    cell("elaborate", "deterministic", "yes",
         "elaboration is deterministic: the same surface AST yields the same Core term")
    cell("elaborate", "preserves-typing", "yes",
         "a surface program the statics admits elaborates to a Core program the statics admits")
    cell("roundtrip", "property", "parse-pretty-parse-id",
         "the round-trip property is parse composed with pretty-print composed with parse, the identity")
    cell("roundtrip", "corpus", "committed",
         "the round trip is checked over a committed corpus of green and red inputs")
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
    6.7, 6.10 and 6.13, plus the two findings' pins."""
    f = []
    sec62 = _flat(_section(spec_text, "6.2"))
    sec66 = _flat(_section(spec_text, "6.6"))
    sec67 = _flat(_section(spec_text, "6.7"))
    sec610 = _flat(_section(spec_text, "6.10"))
    sec613 = _flat(_section(spec_text, "6.13"))
    for num, sec, needle in (
        ("6.2", sec62, "The set of special members is closed at exactly one member, the destructor"),
        ("6.2", sec62, "No copy constructor, assignment operator, move constructor or rvalue reference exists"),
        ("6.2", sec62, "The parameter modes are closed at exactly three, T consume, &T share and &mut T borrow"),
        ("6.2", sec62, "Perfect forwarding is not a feature"),
        ("6.6", sec66, "M1.5 grows the auditor's cross-document table from 8 concepts to 12"),
        ("6.6", sec66, "Each invariant has a CLOSED, LLM-ratified decision to cite, so the cross-document table is authorized to treat a contradiction of any of them as a defect"),
        ("6.7", sec67, "Macro hygiene is total, with no escape hatch"),
        ("6.7", sec67, "An unhygienic use case is served by declaring the wanted ambient bindings in the environment row, never by an escape from hygiene"),
        ("6.7", sec67, "relaxed is the one explicit, named opt-out, and no other ordering is exposed"),
        ("6.10", sec610, "The order of the effects in a row is the source order of the function's body"),
        ("6.10", sec610, "a checker may not canonicalise the row"),
        ("6.10", sec610, "The order carries no capability meaning"),
        ("6.10", sec610, "Rows are polymorphic, so a higher-order function passes its callbacks' effects through"),
        ("6.10", sec610, "A function with no effect row is pure, and the checker enforces it"),
        ("6.13", sec613, "The modifier set is closed at exactly three, and the three are vector, packed and align"),
        ("6.13", sec613, "A fourth modifier is a new decision and never a dialect choice"),
        ("6.13", sec613, "vector first, then packed, then align"),
        ("6.13", sec613, "packed acts on the field layout, align acts on the type, so the two compose and are not a conflict"),
        ("6.13", sec613, "vector combines with nothing"),
        ("6.13", sec613, "packed may not be applied to a type whose fields are atomic"),
    ):
        if needle not in sec:
            f.append("spec %s: %r is not found" % (num, needle))
    if sec610.count("6.10 states it of the four effects") != 1:
        f.append(
            "spec 6.10: the stale 'four effects' count of the emptiness-law sentence is not "
            "present exactly once (F-M5-1 recorded the stale count; the mirror pins its "
            "presence, not its truth; D-47 closed the vocabulary at nine)"
        )
    if "exposed `[D-8]`.\n### 6.8" not in spec_text:
        f.append(
            "spec 6.7: the missing blank line between 6.7's last paragraph and 6.8's heading "
            "is not found (F-M5-2 recorded the cosmetic defect; a silent repair reddens the mirror)"
        )
    return f


def ledger_findings(root):
    """The one-artifact pin: the ledger's five M5 rows point at exactly
    Elaborate.lean and Layout.lean, and the 1.1 plan's layering names
    Elaborate.lean as the surface-to-Core artifact and its M5 exit gate
    names the three clauses this plan pins. A drifted ledger or plan
    reddens the mirror."""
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
            "ledger: the M5 artifact rows are %r, expected %r (the one-artifact pin)"
            % (artifacts, expected)
        )
    plan = root / PLAN
    if plan.exists():
        flat = " ".join(plan.read_text(encoding="utf-8").split())
        for needle in (
            "**`Elaborate.lean`** — surface AST (the parser's output) to Core",
            "hygiene theorem; pretty-print round-trip corpus; elaboration preserves typing",
            "round-trip property** (parse ∘ pretty-print ∘ parse = id)",
        ):
            if needle not in flat:
                f.append("plan: the 1.1 plan no longer names %r (the layering and exit-gate pin)" % needle)
    return f


def render_dump(rows):
    d = {kind: dict(_by_kind(rows, kind)) for kind in
         ("special", "hygiene", "rows", "layout", "m15", "elaborate", "roundtrip")}
    lines = [
        "special: members %s modes %s forwarding %s"
        % (d["special"].get("members", ""), d["special"].get("modes", ""),
           d["special"].get("forwarding", "")),
        "hygiene: escape %s capture %s ambient %s atomic-ordering %s"
        % (d["hygiene"].get("escape", ""), d["hygiene"].get("capture", ""),
           d["hygiene"].get("ambient", ""), d["hygiene"].get("atomic-ordering", "")),
        "rows: canonicalisation %s order %s polymorphism %s"
        % (d["rows"].get("canonicalisation", ""), d["rows"].get("order", ""),
           d["rows"].get("polymorphism", "")),
        "layout: modifiers %s order %s composition %s vector %s atomic-packed %s"
        % (d["layout"].get("modifiers", ""), d["layout"].get("order", ""),
           d["layout"].get("composition", ""), d["layout"].get("vector", ""),
           d["layout"].get("atomic-packed", "")),
        "m15: concepts %s authorization %s invariants %s"
        % (d["m15"].get("concepts", ""), d["m15"].get("authorization", ""),
           d["m15"].get("invariants", "")),
        "elaborate: artifact %s function %s deterministic %s preserves-typing %s"
        % (d["elaborate"].get("artifact", ""), d["elaborate"].get("function", ""),
           d["elaborate"].get("deterministic", ""), d["elaborate"].get("preserves-typing", "")),
        "roundtrip: property %s corpus %s"
        % (d["roundtrip"].get("property", ""), d["roundtrip"].get("corpus", "")),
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
    "obs-025-copy-constructor.tsv": ("special-members-closed", "special: members is"),
    "obs-028-hygiene-escape.tsv": ("hygiene-total", "hygiene: escape is"),
    "obs-031-row-canonicalisation.tsv": ("row-order-source", "rows: canonicalisation is"),
    "obs-036-fourth-modifier.tsv": ("layout-modifiers-closed", "layout: modifiers is"),
    "obs-053-unauthorised-invariant.tsv": ("m15-authorization-closed", "m15: authorization is"),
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
