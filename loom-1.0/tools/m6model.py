#!/usr/bin/env python3
"""m6model: the mirror checker of the M6 plan.

Three offices, all deterministic (sorted findings, no clock, no randomness):

1. --gate    verify the committed model (evidence/plan/m6-model.tsv) is
             internally closed AND agrees with the spec's own sentences
             (loom-1.0-spec.md sections 6.14 and 6.15, the Int law and the
             Send/Sync classes; section 8.1's closed gate set; section
             8.11's four safety escapes) AND agrees with the 1.1 plan's
             typechecker bullet and M6 exit cell, the ledger's M6 artifact
             rows and OBS-040's M8 row (the F-M6-1 pin), and the exit
             cell's mutation-corpus verdict (the F-M6-2 pin), AND pins the
             checker's corpus numbers against the 1.0 set's own committed
             evidence (41 fences parsed, 19 mutations red-observed).
2. --dump    print the canonical rendering of the model; loomcore/DumpM6.lean
             must print this byte-for-byte (the mirror-to-Lean round trip).
3. --corpus  refuse every committed corpus mutant in
             evidence/plan/m6-corpus/ (a mutant is a corrupted model that
             must FAIL the same checks, under its pinned law) and write
             evidence/plan/m6-corpus.txt; exits 1 if any mutant is
             accepted or refused under the wrong law. The corpus is a
             closed set (F-M6-7): exactly the three committed names, each
             a single-cell deviation of the committed model — a deleted
             input, a smuggled fourth file and a multi-cell mutant are
             all refused corpus runs.

The mirror is not the normative artifact (the Lean definitions are, at
V3, the level D-59 assigns); its office is red observability, today,
plus the round-trip target the Lean dump must match. It also pins the
two findings the M6 audit recorded (F-M6-1, F-M6-2): the 6.15 milestone
split (Send/Sync is M6's row, the initializer law M8's) and the parent
plan's mutation-corpus ambiguity (the M6 exit cell disambiguates red).
The hardening audit extended the no-gate law's pin (F-M6-4): the gate
table must hold exactly g0..g7, so a ninth gate under any name or a
silently deleted gate reddens the mirror.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
MODEL = "evidence/plan/m6-model.tsv"
SPEC = "loom-1.0-spec.md"
PLAN = "loom-1.1-plan.md"
LEDGER = "evidence/plan/obligations.tsv"
CORPUS = "evidence/plan/m6-corpus"
EVIDENCE = "evidence/plan/m6-corpus.txt"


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

    cell("int", "width", "target-fact",
         "Int is a signed two's-complement integer whose width is a fact of the target, never the language's")
    cell("int", "width-choice", "none",
         "no construct chooses a width: no modifier narrows it and no construct widens it")
    cell("int", "overflow", "fail-Overflow",
         "overflow is a checked boundary, and the check is the fail effect: the operation raises fail(Overflow) and propagates up the row")
    cell("int", "overflow-kind", "row-fact-not-panic",
         "overflow is a row fact and not a panic: the failure has a type and a location")
    cell("int", "stage0-overflow", "decided-at-G0",
         "a stage-0 operation that overflows is a fail at stage 0, so an emitted program never carries an undecided overflow")
    cell("int", "unsigned-story", "none",
         "the subsection defines no unsigned story, because that is a later decision's")
    cell("wrapping", "operators", "none",
         "the wrapping forms are named library calls, and no operator wraps")
    cell("wrapping", "surface", "add_wrapping-sub_wrapping-mul_wrapping",
         "Int.add_wrapping, Int.sub_wrapping and Int.mul_wrapping are the wrapping surface: one escape in three spellings")
    cell("wrapping", "spelling", "visible-typed-call",
         "each wrapping form is a visible, typed call and never an operator or an implicit coercion")
    cell("wrapping", "registration", "conversions-registry",
         "the wrapping family is the fourth safety escape of 8.11 and is registered in the conversions registry beside Fin.wrap and relaxed")
    cell("sendsync", "kind", "ordinary-classes",
         "Send(T) and Sync(T) are classes, ordinary dictionaries and not trust gates")
    cell("sendsync", "level", "B",
         "each class is checked at level B")
    cell("sendsync", "check", "typechecker-against-signature",
         "the requirement is checked against the signature, at the level a use is checked, by the type checker")
    cell("sendsync", "gate", "none",
         "no gate is added for the crossing")
    cell("sendsync", "region", "not-a-thread-boundary",
         "neither class is a region concern: the aliasing law does not hold inside a region, and a region is not a thread boundary")
    cell("checker", "artifact", "Statics-executed",
         "the typechecker is Statics.lean's decidability instances, executed: one artifact, extraction a build step, never a fork")
    cell("checker", "deterministic", "yes",
         "the checker is the executed Lean definitions, so it is as deterministic as they are")
    cell("checker", "fence-corpus", "green",
         "the checker runs on the 41-fence corpus green (the M6 exit cell's first clause, F-M6-2's disambiguation)")
    cell("checker", "mutation-corpus", "red",
         "the checker refuses the mutation corpus (the M6 exit cell's first clause, F-M6-2's disambiguation)")
    cell("checker", "refusal-corpus", "red",
         "the checker refuses the refusal corpus from Totality.lean and Effects.lean (the 1.1 plan's typechecker bullet)")
    cell("boundary", "initializers", "M8",
         "the initializer law of 6.15's second paragraph is OBS-040's subject, M8's row (F-M6-1); M6 claims no credit for it")
    cell("boundary", "safety-escapes", "four",
         "the safety escapes are closed at exactly four, with the wrapping family as the fourth (8.11)")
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
        re.sub(r"\s*\[D-\d+\]", "", text.replace("`", "").replace("**", "")).split()
    )


def _flat(section_text):
    return _clean(section_text or "")


def verify_against_spec(spec_text, rows):
    """Agreement of the model with the spec's own sentences of 6.14, 6.15,
    8.1 and 8.11."""
    f = []
    sec614 = _flat(_section(spec_text, "6.14"))
    sec615 = _flat(_section(spec_text, "6.15"))
    sec81 = _flat(_section(spec_text, "8.1"))
    sec811 = _flat(_section(spec_text, "8.11"))
    for num, sec, needle in (
        ("6.14", sec614, "Int is a signed two's-complement integer whose width is a fact of the target"),
        ("6.14", sec614, "The width is part of the target the assumption S2 of \u00a72.1 names, so it is a level-A fact observed at the epoch compilation"),
        ("6.14", sec614, "No construct chooses a width: no modifier narrows it and no construct widens it"),
        ("6.14", sec614, "Overflow is a checked boundary, and the check is the fail effect"),
        ("6.14", sec614, "+, - and * on Int are total at their mathematical intent, and an operation whose result does not fit the width raises fail(Overflow) and propagates up the row"),
        ("6.14", sec614, "Overflow is a row fact and not a panic: the failure has a type and a location"),
        ("6.14", sec614, "A stage-0 operation that overflows is a fail at stage 0, so an emitted program never carries an overflow that was not decided at G0"),
        ("6.14", sec614, "The wrapping forms are named library calls, and no operator wraps"),
        ("6.14", sec614, "Int.add_wrapping, Int.sub_wrapping and Int.mul_wrapping are the wrapping surface: one escape in three spellings, each a visible, typed call and never an operator or an implicit coercion"),
        ("6.14", sec614, "it is the fourth safety escape of \u00a78.11, and it is registered in the conversions registry beside Fin.wrap and relaxed"),
        ("6.14", sec614, "It fixes no width for any target, because the width is the target's fact and not the language's, and it defines no unsigned story"),
        ("6.15", sec615, "Send(T) and Sync(T) are classes, and each is checked at level B"),
        ("6.15", sec615, "moving a value into a scope's child requires an instance of Send(T), and the requirement is checked against the signature, at the level a use is checked"),
        ("6.15", sec615, "the two classes are ordinary dictionaries and not trust gates: the crossing is checked by the type checker, and no gate is added for it"),
        ("6.15", sec615, "neither class is a region concern: the aliasing law does not hold inside a region, and a region is not a thread boundary"),
        ("8.1", sec81, "The gate identifiers are closed at g0…g7. A ninth gate does not exist"),
        ("8.11", sec811, "The safety escapes are the named conversions that release a safety default, and the set is closed at exactly four"),
        ("8.11", sec811, "The wrapping family of \u00a76.14, Int.add_wrapping and its two siblings, one escape in three spellings, crosses the overflow default"),
    ):
        if needle not in sec:
            f.append("spec %s: %r is not found" % (num, needle))
    # the no-gate law, pinned against 8.1's own table twice over: no gate
    # row is the Send/Sync crossing (which 6.15 refuses: no gate is added
    # for it), and the table's identifiers are exactly g0..g7 — the closed
    # set the no-ninth-gate law leans on. A ninth gate under any name, or
    # a silently deleted gate, reddens the mirror (F-M6-4's arm).
    table = _section(spec_text, "8.1") or ""
    gate_ids = []
    for line in table.splitlines():
        if not line.startswith("| `g"):
            continue
        if "Send" in line or "Sync" in line:
            f.append("spec 8.1: the gate table names the Send/Sync crossing, which 6.15 refuses (no gate is added for it)")
        m = re.match(r"^\|\s*`(g\d)`\s*\|", line)
        if m:
            gate_ids.append(m.group(1))
    if sorted(gate_ids) != ["g%d" % n for n in range(8)]:
        f.append(
            "spec 8.1: the gate table's identifiers are %r, expected exactly g0..g7 "
            "(the closed set the no-ninth-gate law leans on)"
            % (sorted(gate_ids),)
        )
    return f


def _plan_corpus_pins(root):
    """F-M6-2's pin and the checker's corpus numbers, read from the 1.1
    plan's own words and the 1.0 set's own committed evidence."""
    f = []
    root = Path(root)
    plan = root / PLAN
    if not plan.exists():
        return ["plan: the 1.1 plan is missing"]
    plan_text = plan.read_text(encoding="utf-8")
    flat = _clean(plan_text)
    if "Its corpus is the 41 fences plus a mutation corpus and the refusal corpus from Totality.lean and Effects.lean" not in flat:
        f.append("plan: the typechecker bullet's corpus sentence is not found (the checker corpus pin)")
    if "there is one artifact: the checker is the Lean definitions executed (D-63's point); extraction is a build step, never a fork" not in flat:
        f.append("plan: the one-artifact sentence is not found (the checker artifact pin)")
    m6_cell = None
    for line in plan_text.splitlines():
        if re.match(r"^\|\s*`M6`\s*\|", line):
            m6_cell = line
    if m6_cell is None:
        f.append("plan: the milestone table has no M6 row (the exit-cell pin)")
    else:
        cell = _clean(m6_cell)
        if "the mutation corpus red" not in cell:
            f.append("plan: the M6 exit cell does not say 'the mutation corpus red' (F-M6-2's disambiguation)")
        if "overflow theorem with parameterized width" not in cell:
            f.append("plan: the M6 exit cell does not name the parameterized-width overflow theorem")
    gate_parse = root / "evidence" / "gate-parse.txt"
    if not gate_parse.exists() or "summary: fences=41 parsed=41 failed=0" not in gate_parse.read_text(encoding="utf-8"):
        f.append("evidence: the 41-fence parse record is missing or drifted (the fence-corpus count pin)")
    falsifiers = root / "evidence" / "falsifiers.txt"
    if not falsifiers.exists() or "mutations=19 red_observed=19" not in falsifiers.read_text(encoding="utf-8"):
        f.append("evidence: the 19-mutation falsifier record is missing or drifted (the mutation-corpus count pin)")
    return f


def ledger_findings(root):
    """The M6 artifact pin: the ledger's three M6 rows point at exactly
    IntLaw.lean and SendSync.lean, and OBS-040's initializer row stays M8's
    (F-M6-1's arm). A drifted ledger reddens the mirror."""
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
        "OBS-037": ("M6", "loomcore/IntLaw.lean"),
        "OBS-038": ("M6", "loomcore/IntLaw.lean"),
        "OBS-039": ("M6", "loomcore/SendSync.lean"),
    }
    for oid, (milestone, artifact) in expected.items():
        row = rows.get(oid)
        if row is None:
            f.append("ledger: %s has no row (the M6 artifact pin)" % oid)
        elif row[5] != milestone or row[6] != artifact:
            f.append(
                "ledger: %s is (%s, %s), expected (%s, %s) (the M6 artifact pin)"
                % (oid, row[5], row[6], milestone, artifact)
            )
    init = rows.get("OBS-040")
    if init is None:
        f.append("ledger: OBS-040 has no row (F-M6-1's pin: the initializer law)")
    elif init[5] != "M8" or init[6] != "loomcore/Init.lean":
        f.append(
            "ledger: OBS-040 is (%s, %s), expected (M8, loomcore/Init.lean) "
            "(F-M6-1's pin: the initializer law of 6.15's second paragraph is M8's row)"
            % (init[5], init[6])
        )
    return f


def render_dump(rows):
    d = {kind: dict(_by_kind(rows, kind)) for kind in
         ("int", "wrapping", "sendsync", "checker", "boundary")}
    lines = [
        "int: width %s width-choice %s overflow %s overflow-kind %s stage0-overflow %s unsigned-story %s"
        % (d["int"].get("width", ""), d["int"].get("width-choice", ""),
           d["int"].get("overflow", ""), d["int"].get("overflow-kind", ""),
           d["int"].get("stage0-overflow", ""), d["int"].get("unsigned-story", "")),
        "wrapping: operators %s surface %s spelling %s registration %s"
        % (d["wrapping"].get("operators", ""), d["wrapping"].get("surface", ""),
           d["wrapping"].get("spelling", ""), d["wrapping"].get("registration", "")),
        "sendsync: kind %s level %s check %s gate %s region %s"
        % (d["sendsync"].get("kind", ""), d["sendsync"].get("level", ""),
           d["sendsync"].get("check", ""), d["sendsync"].get("gate", ""),
           d["sendsync"].get("region", "")),
        "checker: artifact %s deterministic %s fence-corpus %s mutation-corpus %s refusal-corpus %s"
        % (d["checker"].get("artifact", ""), d["checker"].get("deterministic", ""),
           d["checker"].get("fence-corpus", ""), d["checker"].get("mutation-corpus", ""),
           d["checker"].get("refusal-corpus", "")),
        "boundary: initializers %s safety-escapes %s"
        % (d["boundary"].get("initializers", ""), d["boundary"].get("safety-escapes", "")),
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
    findings += _plan_corpus_pins(root)
    return findings


CORPUS_EXPECTATIONS = {
    "obs-037-overflow-panic.tsv": ("int-overflow-checked", "int: overflow is"),
    "obs-038-wrapping-operator.tsv": ("no-operator-wraps", "wrapping: operators is"),
    "obs-039-gate-crossing.tsv": ("sendsync-class-not-gate", "sendsync: gate is"),
}


def _cell_diff_count(model_rows, mutant_rows):
    """The number of cells in which the mutant deviates from the model
    (changed, missing or extra). The corpus family is pinned at one: a
    mutant is a single-cell corruption of the committed model (F-M6-7)."""
    a = {(k, key): v for k, key, v in model_rows}
    b = {(k, key): v for k, key, v in mutant_rows}
    diff = 0
    for key in sorted(set(a) | set(b)):
        if a.get(key) != b.get(key):
            diff += 1
    return diff


def run_corpus(root=PROJECT):
    """Refuse every committed corpus mutant; returns (lines, ok).

    The corpus is a closed set (F-M6-7): exactly the three committed
    names, each a single-cell deviation of the committed model. A deleted
    input, a smuggled fourth file — however correctly refused — and a
    multi-cell mutant under a committed name are all refused corpus runs:
    the run is green only on the corpus it was committed."""
    root = Path(root)
    lines = ["loom-m6-corpus: one committed falsifier input per discharged OBS row", ""]
    refused = 0
    accepted = []
    malformed = []
    corpus = sorted((root / CORPUS).glob("*.tsv"))
    present = [p.name for p in corpus]
    expected = sorted(CORPUS_EXPECTATIONS)
    committed_rows = load_model((root / MODEL).read_text(encoding="utf-8"))
    if present != expected:
        lines.append(
            "corpus-set REFUSED verdict=FAIL expected=%s found=%s"
            % (",".join(expected), ",".join(present) if present else "none")
        )
    for path in corpus:
        try:
            rows = load_model(path.read_text(encoding="utf-8"))
            findings = check_model(rows)
            spec = (root / SPEC).read_text(encoding="utf-8") if (root / SPEC).exists() else ""
            findings += verify_against_spec(spec, rows)
        except ValueError as e:
            findings = [str(e)]
        law, expected_reason = CORPUS_EXPECTATIONS.get(path.name, (None, None))
        cells = _cell_diff_count(committed_rows, rows)
        if cells != 1:
            malformed.append(path.name)
            lines.append(
                "corpus=%s REFUSED verdict=FAIL law=%s MALFORMED (%d cells differ from the committed model; the family is pinned at one)"
                % (path.name, law or "?", cells)
            )
            continue
        if findings and expected_reason is not None and expected_reason not in "\n".join(findings):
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
    return lines, (not accepted and not malformed and present == expected)


def main(argv=None):
    ap = argparse.ArgumentParser(description="the M6 mirror checker")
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
    print("m6model: %d findings" % len(findings))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
