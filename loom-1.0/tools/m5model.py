#!/usr/bin/env python3
"""m5model: the mirror checker of the M5 plan.

Three offices, all deterministic (sorted findings, no clock, no randomness):

1. --gate      verify the committed model (evidence/plan/m5-model.tsv) is
               internally closed AND agrees with the spec's own sentences
               (loom-1.0-spec.md sections 6.2, 6.6, 6.7, 6.10 and 6.13 —
               the special-member closure of D-18, the cross-document
               authorization of OBS-053, hygiene's totality of D-2, the
               row-order law of D-9 and the layout modifier closure of
               D-30) AND agrees with the ledger's M5 artifact rows (the
               D-60 registry-of-record pin) and the decision log's CLOSED
               entries for D-2, D-5, D-8, D-18, D-19 and D-20.
2. --dump      print the canonical rendering of the model; loomcore/DumpM5.lean
               must print this byte-for-byte (the mirror-to-Lean round trip).
3. --corpus    refuse every committed corpus mutant in
               evidence/plan/m5-corpus/ (a mutant is a corrupted model that
               must FAIL the same checks, under its pinned law) and write
               evidence/plan/m5-corpus.txt; exits 1 if any mutant is
               accepted or refused under the wrong law.
4. --roundtrip verify the committed round-trip corpus
               (evidence/plan/m5-roundtrip/, eight green surface inputs)
               against the shape laws the M5 sections pin — the ! suffix
               is the one row form, layout modifiers are closed, ordered
               and vector-alone — and write evidence/plan/m5-roundtrip.txt.

The mirror is not the normative artifact (the Lean definitions are, at
V3, the level D-59 assigns); its office is red observability, today, plus
the round-trip target the Lean dump must match. It also pins the three
findings the M5 audit recorded: F-M5-1 (the ratified 1.1 plan's layering
bullet assigns OBS-036's closure to Elaborate.lean while the ledger's
registry of record assigns loomcore/Layout.lean — presence recorded,
repair declined, the registry governs), F-M5-2 (spec 6.6 still anchors on
the retired playbook milestone 'M1.5', the stale family D-54 and F-M4-2
recorded — presence recorded, repair declined) and F-M5-3 (spec 6.10's
row-form paragraph still says 'of the four effects', a stale restatement
of the superseded four-effect closure — presence recorded, repair
declined, and the model's consequence row holds the vocabulary at nine).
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
DECISIONS = "loom-1.0-decisions.md"
CORPUS = "evidence/plan/m5-corpus"
ROUNDTRIP = "evidence/plan/m5-roundtrip"
EVIDENCE = "evidence/plan/m5-corpus.txt"
ROUNDTRIP_EVIDENCE = "evidence/plan/m5-roundtrip.txt"

ROUNDTRIP_INPUTS = 8
LAYOUT_RE = re.compile(r"layout\(([^)]*)\)")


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

    cell("special-members", "set", "destructor-only",
         "the set of special members is closed at exactly one member, the destructor (D-18)")
    cell("special-members", "parameter-modes", "consume-share-borrow",
         "the parameter modes are closed at exactly three: T consume, &T share and &mut T borrow (D-18)")
    cell("special-members", "copy", "explicit-clone-call",
         "copy is an explicit library call x.clone(), never an implicit member (D-18)")
    cell("special-members", "forwarding", "none",
         "perfect forwarding is not a feature (D-18)")
    cell("hygiene", "total", "yes",
         "macro hygiene is total, with no escape hatch (D-2)")
    cell("hygiene", "escape-hatch", "none",
         "no escape from hygiene exists; OBS-028's claim is that elaboration never captures an unbound name")
    cell("hygiene", "unhygienic-use", "declare-in-environment-row",
         "an unhygienic use case is served by declaring the wanted ambient bindings in the environment row (D-2)")
    cell("effects-row", "canonicalisation", "refused",
         "a checker may not canonicalise the row (D-9, OBS-031)")
    cell("effects-row", "order", "source-order-of-body",
         "the order of the effects in a row is the source order of the function's body (D-9)")
    cell("effects-row", "surface-form", "single-bang-suffix",
         "the row arrives as a ! suffix on the return type and has a single surface form (D-9)")
    cell("layout", "modifiers", "vector-packed-align",
         "the modifier set is closed at exactly three: vector, packed and align (D-30)")
    cell("layout", "order", "vector-packed-align",
         "the canonical order is fixed: vector first, then packed, then align (D-30)")
    cell("layout", "vector-combines-with", "none",
         "vector combines with nothing; it may appear only as the sole modifier (D-30)")
    cell("layout", "packed-align", "compose",
         "packed acts on the field layout and align on the type, so the two compose (D-30)")
    cell("layout", "packed-on-atomic", "refused",
         "packed may not be applied to a type whose fields are atomic (D-30)")
    cell("layout", "align-direction", "raise-only",
         "align raises the type's alignment to an explicit integer and never lowers it (D-30)")
    cell("authorization", "table", "grows-8-to-12",
         "M1.5 grows the auditor's cross-document table from 8 concepts to 12 (OBS-053)")
    cell("authorization", "pointers", "6.2-6.3-6.4-6.7-authoring",
         "the statements the authorization needs: 6.2 on D-18, 6.3 on D-19, 6.4 on D-20, 6.7 on D-2 and D-8, and the authoring-time rule on D-5")
    cell("authorization", "decisions", "D-2-D-5-D-8-D-18-D-19-D-20",
         "each invariant has a CLOSED, LLM-ratified decision to cite (OBS-053)")
    cell("authorization", "status", "all-CLOSED",
         "a contradiction of any of them is a defect, and every cited decision is CLOSED (OBS-053)")
    cell("elaboration", "artifact", "loomcore/Elaborate.lean",
         "elaboration is loomcore/Elaborate.lean's office: surface AST to Core, the D-60 registry of record")
    cell("elaboration", "surface-to-core", "yes",
         "elaboration maps the surface AST to Core, the elaborated fragment of the 6 dialect")
    cell("elaboration", "infix-elaborates-to", "name",
         "an Infix occurrence elaborates to the class method that carries the operator: + to Add.add (D-11)")
    cell("elaboration", "preserves-typing", "yes",
         "if the surface program type-checks, the elaborated Core program type-checks at the same type")
    cell("roundtrip", "property", "elaborate-pretty-elaborate-id",
         "the round-trip property over the committed corpus: elaborate, pretty-print, re-elaborate is the identity (the D-61 discipline, applied to elaboration)")
    cell("roundtrip", "inputs", "8",
         "the committed round-trip corpus holds eight green surface inputs")
    cell("consequence", "effect-vocabulary", "nine",
         "the effect vocabulary is closed at nine (D-47, M3's OBS-030 discharges it; recorded here as the consequence that makes the four-effects residue of F-M5-3 stale)")
    cell("consequence", "purity-by-omission-machine-checked", "yes",
         "the absence of a row is a machine-checked purity claim (M3's OBS-032/033 discharge it; M5 claims no credit)")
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
    6.7, 6.10 and 6.13, plus the 1.8 pointer target of the D-5
    authoring-time rule, plus the F-M5-1/F-M5-2/F-M5-3 pins."""
    f = []
    sec62 = _flat(_section(spec_text, "6.2"))
    sec66 = _flat(_section(spec_text, "6.6"))
    sec67 = _flat(_section(spec_text, "6.7"))
    sec610 = _flat(_section(spec_text, "6.10"))
    sec613 = _flat(_section(spec_text, "6.13"))
    sec18 = _flat(_section(spec_text, "1.8"))
    for num, sec, needle in (
        ("6.2", sec62, "The set of special members is closed at exactly one member, the destructor"),
        ("6.2", sec62, "No copy constructor, assignment operator, move constructor or rvalue reference exists"),
        ("6.2", sec62, "The parameter modes are closed at exactly three, T consume, &T share and &mut T borrow"),
        ("6.2", sec62, "Copy is an explicit library call, x.clone()"),
        ("6.2", sec62, "Perfect forwarding is not a feature"),
        ("6.6", sec66, "M1.5 grows the auditor's cross-document table from 8 concepts to 12"),
        ("6.6", sec66, "the clauses above and below: §6.2 on D-18, §6.3 on D-19, §6.4 on D-20, §6.7 on D-2 and D-8, and the authoring-time rule on D-5"),
        ("6.6", sec66, "treat a contradiction of any of them as a defect"),
        ("6.7", sec67, "Macro hygiene is total, with no escape hatch"),
        ("6.7", sec67, "An unhygienic use case is served by declaring the wanted ambient bindings in the environment row, never by an escape from hygiene"),
        ("6.10", sec610, "The order of the effects in a row is the source order of the function's body"),
        ("6.10", sec610, "a checker may not canonicalise the row"),
        ("6.10", sec610, "A row is written -> T ! e1, e2 — the ! and the effect names follow the return type — and the dialect allows no prefix form"),
        ("6.10", sec610, "A function with no effect row is pure, and the checker enforces it"),
        ("6.13", sec613, "The modifier set is closed at exactly three, and the three are vector, packed and align"),
        ("6.13", sec613, "A declaration's modifier list writes the three names in one fixed order — vector first, then packed, then align"),
        ("6.13", sec613, "vector combines with nothing"),
        ("6.13", sec613, "layout(vector, packed) and layout(vector, align: n) are defects"),
        ("6.13", sec613, "packed may not be applied to a type whose fields are atomic"),
        ("6.13", sec613, "it never lowers an alignment"),
        ("6.13", sec613, "There is no attribute syntax on a declaration"),
        ("1.8", sec18, "No tier generates code at run time"),
    ):
        if needle not in sec:
            f.append("spec %s: %r is not found" % (num, needle))
    # F-M5-3's pin: the stale 'of the four effects' residue is recorded, not repaired.
    if "of the four effects" not in sec610:
        f.append(
            "spec 6.10: the stale four-effects residue is not found "
            "(F-M5-3 recorded the residue; the mirror pins its presence, not its truth)"
        )
    # F-M5-2's pin: the retired playbook milestone 'M1.5' is recorded, not repaired.
    if "M1.5" not in sec66:
        f.append(
            "spec 6.6: the retired playbook pointer 'M1.5' is not found "
            "(F-M5-2 recorded the stale pointer; the mirror pins its presence, not its truth)"
        )
    return f


def ledger_findings(root):
    """The D-60 registry-of-record pin (F-M5-1's ledger side): the ledger's
    five M5 rows point at exactly Elaborate.lean and Layout.lean, OBS-036's
    artifact is loomcore/Layout.lean, and the six authorization decisions are
    CLOSED in the log. A drifted ledger reddens the mirror."""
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
            "ledger: the M5 artifact rows are %r, expected %r (the D-60 registry-of-record pin)"
            % (artifacts, expected)
        )
    decisions = root / DECISIONS
    if decisions.exists():
        text = decisions.read_text(encoding="utf-8")
        for d in ("2", "5", "8", "18", "19", "20"):
            m = re.search(
                r"^## D-%s:.*?(?=^## D-\d+:|\Z)" % d, text, re.M | re.S
            )
            if m is None or "Status: CLOSED" not in m.group(0):
                f.append(
                    "decisions: the D-%s entry is missing or not CLOSED (the OBS-053 authorization pin)"
                    % d
                )
    return f


def plan_findings(root):
    """F-M5-1's plan side: the ratified 1.1 plan's layering bullet still
    assigns 'the layout modifier closure (OBS-036)' to Elaborate.lean while
    the ledger assigns OBS-036 to loomcore/Layout.lean. The registry governs
    (D-60); the divergence is recorded here, the repair declined, and the
    mirror pins the bullet's presence so a silent edit of either side
    reddens."""
    f = []
    root = Path(root)
    plan = root / PLAN
    if not plan.exists():
        return ["plan: the 1.1 plan is missing"]
    text = plan.read_text(encoding="utf-8")
    if "layout modifier closure (OBS-036)" not in text:
        f.append(
            "plan: the layering bullet that assigns the layout modifier closure to Elaborate.lean "
            "is not found (F-M5-1 recorded the divergence; the mirror pins its presence, not its truth)"
        )
    return f


def render_dump(rows):
    d = {kind: dict(_by_kind(rows, kind)) for kind in
         ("special-members", "hygiene", "effects-row", "layout", "authorization",
          "elaboration", "roundtrip", "consequence")}
    lines = [
        "special-members: set %s parameter-modes %s copy %s forwarding %s"
        % (d["special-members"].get("set", ""), d["special-members"].get("parameter-modes", ""),
           d["special-members"].get("copy", ""), d["special-members"].get("forwarding", "")),
        "hygiene: total %s escape-hatch %s unhygienic-use %s"
        % (d["hygiene"].get("total", ""), d["hygiene"].get("escape-hatch", ""),
           d["hygiene"].get("unhygienic-use", "")),
        "effects-row: canonicalisation %s order %s surface-form %s"
        % (d["effects-row"].get("canonicalisation", ""), d["effects-row"].get("order", ""),
           d["effects-row"].get("surface-form", "")),
        "layout: modifiers %s order %s vector-combines-with %s packed-align %s packed-on-atomic %s align-direction %s"
        % (d["layout"].get("modifiers", ""), d["layout"].get("order", ""),
           d["layout"].get("vector-combines-with", ""), d["layout"].get("packed-align", ""),
           d["layout"].get("packed-on-atomic", ""), d["layout"].get("align-direction", "")),
        "authorization: table %s pointers %s decisions %s status %s"
        % (d["authorization"].get("table", ""), d["authorization"].get("pointers", ""),
           d["authorization"].get("decisions", ""), d["authorization"].get("status", "")),
        "elaboration: artifact %s surface-to-core %s infix-elaborates-to %s preserves-typing %s"
        % (d["elaboration"].get("artifact", ""), d["elaboration"].get("surface-to-core", ""),
           d["elaboration"].get("infix-elaborates-to", ""), d["elaboration"].get("preserves-typing", "")),
        "roundtrip: property %s inputs %s"
        % (d["roundtrip"].get("property", ""), d["roundtrip"].get("inputs", "")),
        "consequence: effect-vocabulary %s purity-by-omission-machine-checked %s"
        % (d["consequence"].get("effect-vocabulary", ""),
           d["consequence"].get("purity-by-omission-machine-checked", "")),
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
    findings += plan_findings(root)
    return findings


CORPUS_EXPECTATIONS = {
    "obs-025-copy-constructor.tsv": ("special-members-closed", "special-members: set is"),
    "obs-028-escape-hatch.tsv": ("hygiene-total", "hygiene: escape-hatch is"),
    "obs-031-row-canonicalised.tsv": ("row-source-order", "effects-row: canonicalisation is"),
    "obs-036-fourth-modifier.tsv": ("layout-modifiers-closed", "layout: modifiers is"),
    "obs-053-open-authorisation.tsv": ("authorization-closed", "authorization: status is"),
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


def _roundtrip_findings(path):
    """The shape laws of the round-trip corpus, one re-derivation per input:
    the ! suffix is the one row form (no prefix clause), layout modifiers
    are closed, ordered and vector-alone, and no second binding form or
    special member appears. Deterministic, regex-level by design: the
    mirror's office is the corpus's committed shape, not elaboration."""
    f = []
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as e:
        return ["%s: unreadable (%s)" % (path.name, e)]
    if not text.strip():
        f.append("%s: the input is empty" % path.name)
    if not text.endswith("\n"):
        f.append("%s: the input does not end with a newline" % path.name)
    if "effects:" in text:
        f.append("%s: a prefix effect clause appears (6.10 refuses a second row form)" % path.name)
    if ":=" in text:
        f.append("%s: a := binding appears (the dialect fixes let/var alone)" % path.name)
    if "copy constructor" in text or "operator=" in text:
        f.append("%s: a second special member appears (6.2 closes the set at the destructor)" % path.name)
    for m in LAYOUT_RE.finditer(text):
        mods = [x.strip() for x in m.group(1).split(",") if x.strip()]
        canonical = ["vector", "packed", "align"]
        ok = True
        if "vector" in m.group(1) and mods != ["vector"]:
            ok = False
        rank = 0
        for mod in mods:
            if mod.startswith("align:"):
                name = "align"
            else:
                name = mod
            if name not in canonical or canonical.index(name) < rank:
                ok = False
            else:
                rank = canonical.index(name) + 1
        if not ok:
            f.append(
                "%s: the layout modifier list %r violates the canonical order or the vector-alone law (6.13)"
                % (path.name, m.group(1))
            )
    return f


def run_roundtrip(root=PROJECT):
    """Verify the committed round-trip corpus's shape; returns (lines, ok)."""
    root = Path(root)
    lines = ["loom-m5-roundtrip: the committed green corpus of the pretty-print round-trip", ""]
    inputs = sorted((root / ROUNDTRIP).glob("*.loom"))
    ok_count = 0
    bad = []
    for path in inputs:
        findings = _roundtrip_findings(path)
        if findings:
            bad.append(path.name)
            lines.append("rt=%s shape=REFUSED finding=%s" % (path.name, findings[0]))
        else:
            ok_count += 1
            lines.append("rt=%s shape=OK" % path.name)
    lines.append("")
    lines.append("summary: inputs=%d ok=%d refused=%d" % (len(inputs), ok_count, len(bad)))
    return lines, (not bad and len(inputs) == ROUNDTRIP_INPUTS)


def main(argv=None):
    ap = argparse.ArgumentParser(description="the M5 mirror checker")
    ap.add_argument("--root", default=str(PROJECT))
    ap.add_argument("--model", default=None, help="check this model file instead of the committed one")
    ap.add_argument("--gate", action="store_true")
    ap.add_argument("--dump", action="store_true")
    ap.add_argument("--corpus", action="store_true")
    ap.add_argument("--roundtrip", action="store_true")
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
    if args.roundtrip:
        lines, ok = run_roundtrip(root)
        out = "\n".join(lines) + "\n"
        sys.stdout.write(out)
        (root / ROUNDTRIP_EVIDENCE).write_text(out, encoding="utf-8")
        return 0 if ok else 1
    findings = run_gate(root, args.model or MODEL)
    for f in sorted(findings):
        print("FAIL %s" % f)
    print("m5model: %d findings" % len(findings))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
