#!/usr/bin/env python3
"""m4model: the mirror checker of the M4 plan.

Three offices, all deterministic (sorted findings, no clock, no randomness):

1. --gate    verify the committed model (evidence/plan/m4-model.tsv) is
             internally closed AND agrees with the spec's own sentences
             (loom-1.0-spec.md sections 2.4 and 2.10, the D-51 discipline,
             the D-28 parsimony, the D-31 emission law) AND agrees with the
             ledger's M4 artifact rows and the decision log's D-63 entry
             (the one-artifact pin: the discipline is Totality.lean's
             office and the evaluator is Evaluator.lean's, never two
             implementations of either).
2. --dump    print the canonical rendering of the model; loomcore/DumpM4.lean
             must print this byte-for-byte (the mirror-to-Lean round trip).
3. --corpus  refuse every committed corpus mutant in
             evidence/plan/m4-corpus/ (a mutant is a corrupted model that
             must FAIL the same checks, under its pinned law) and write
             evidence/plan/m4-corpus.txt; exits 1 if any mutant is
             accepted or refused under the wrong law.

The mirror is not the normative artifact (the Lean definitions are, at
V3, the level D-59 assigns); its office is red observability, today,
plus the round-trip target the Lean dump must match. It also pins the
two findings the M4 audit recorded (F-M4-1, F-M4-2): the duplicated
2.4 consequence paragraph is read once (the sentence must be present,
duplication recorded, not repaired) and the retired playbook pointer
"M4.1" is refused as the fuel story's owner — fuel is none, per D-28
and D-51, and the evaluator owns no fuel story at all.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
MODEL = "evidence/plan/m4-model.tsv"
SPEC = "loom-1.0-spec.md"
LEDGER = "evidence/plan/obligations.tsv"
DECISIONS = "loom-1.0-decisions.md"
CORPUS = "evidence/plan/m4-corpus"
EVIDENCE = "evidence/plan/m4-corpus.txt"

DISCIPLINE_CHECK = "decidable-deterministic-cacheable"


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

    cell("discipline", "argument", "bare-pattern-binder",
         "a structural call's argument is a bare variable a pattern of an enclosing match arm introduced")
    cell("discipline", "scrutinee", "parameter-or-earlier-structural-binder",
         "the scrutinee is a parameter of the function or a variable an earlier structural call introduced")
    cell("discipline", "general-chain", "returns-to-head-refused",
         "a stage-0 function is refused when a general call chain returns to its own head")
    cell("discipline", "check", DISCIPLINE_CHECK,
         "the check is decidable, deterministic and cacheable, with no measure")
    cell("wrapper", "case", "f(wrap(y))",
         "the wrapper case is the discipline's named falsifier")
    cell("wrapper", "verdict", "refused",
         "the wrapper case is refused, and its argument is an application and not a bare binder")
    cell("soundness", "relation", "pattern-subterm",
         "every admitted call passes a strict pattern-subterm of the previous argument")
    cell("soundness", "wellfounded", "yes",
         "the subterm relation on finite inductive values is well-founded, so descent terminates")
    cell("limit", "Int", "not-inductive",
         "Int is not inductive and stage 0 does not recurse on it")
    cell("limit", "integer-recursion", "refused",
         "f(n - 1) is an operator expression and is refused")
    cell("limit", "fuel", "none",
         "no fuel: D-28 rejected a fuel metric, and the discipline admits no recursion that needs one")
    cell("limit", "termination-analysis", "none",
         "no mandated termination analysis: D-28 rejected it as a stronger obligation than the discipline requires")
    cell("evaluator", "artifact", "loomcore/Evaluator.lean",
         "the stage-0 evaluator is loomcore/Evaluator.lean, the one normative artifact (D-63)")
    cell("evaluator", "recursion", "structural-over-syntax",
         "the evaluator is structural recursion over Core syntax, terminating by construction")
    cell("evaluator", "terminates", "yes",
         "stage-0 evaluation terminates for all inputs given the discipline")
    cell("evaluator", "deterministic", "yes",
         "stage-0 evaluation is deterministic: the same tuple yields the same bytes")
    cell("emission", "order", "dataflow-source-order",
         "emission order is the deterministic dataflow order of stage-0 evaluation, one total order")
    cell("emission", "pure-function-of-source", "yes",
         "a compilation of a source that emits is a pure function of that source")
    cell("consequence", "compilation-terminates", "yes",
         "D-28's consequence: compilation terminates, and it is definitional once the discipline is mechanized")
    cell("consequence", "typechecking-decidable", "yes",
         "D-28's consequence: type checking is decidable (discharged by M3's theorem, recorded here as the discipline's consequence)")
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
    """Agreement of the model with the spec's own sentences of 2.4 and 2.10."""
    f = []
    sec24 = _flat(_section(spec_text, "2.4"))
    sec210 = _flat(_section(spec_text, "2.10"))
    for num, sec, needle in (
        ("2.4", sec24, "A stage-0 call is structural when the argument it passes is a bare variable that a pattern of an enclosing match arm introduced, and the scrutinee of that match is itself a bare variable"),
        ("2.4", sec24, "A stage-0 function is refused when a general call chain returns to its own head"),
        ("2.4", sec24, "The wrapper case is the discipline's falsifier, and it is refused"),
        ("2.4", sec24, "The discipline is sound because the subterm relation is well-founded"),
        ("2.4", sec24, "Every admitted call passes a strict pattern-subterm of the previous argument"),
        ("2.4", sec24, "The stated limit: stage 0 does not recurse on Int"),
        ("2.4", sec24, "Int is not inductive"),
        ("2.4", sec24, "f(n - 1) is an operator expression and is refused"),
        ("2.4", sec24, "no fuel, no termination analysis, and no integer recursion at stage 0"),
        ("2.4", sec24, "in exchange for a check that is decidable, deterministic and cacheable"),
        ("2.4", sec24, "compilation terminates, and type checking is decidable"),
        ("2.4", sec24, "Stage-0 evaluation is therefore deterministic and cacheable"),
        ("2.10", sec210, "emission order is the deterministic dataflow order of stage-0 evaluation, and it is one total order over the emitted program and never a set of legal schedules"),
        ("2.10", sec210, "A compilation of a source that emits is a pure function of that source"),
        ("2.10", sec210, "two independent compilations of the same source produce byte-identical emitted output"),
        ("2.10", sec210, "an emitter may depend on a stage-0 value and on no stage-1 value"),
    ):
        if needle not in sec:
            f.append("spec %s: %r is not found" % (num, needle))
    if sec24.count("The consequence the governing document already claims follows from the discipline and not from the check") != 2:
        f.append(
            "spec 2.4: the duplicated consequence paragraph is not duplicated exactly twice "
            "(F-M4-1 recorded the duplication; a silent repair or a third copy both redden the mirror)"
        )
    if "M4.1" not in sec24:
        f.append(
            "spec 2.4: the retired playbook pointer 'M4.1' is not found "
            "(F-M4-2 recorded the stale pointer; the mirror pins its presence, not its truth)"
        )
    return f


def ledger_findings(root):
    """The D-63 one-artifact pin: the ledger's five M4 rows point at exactly
    Totality.lean and Evaluator.lean, and the decision log's D-63 entry
    names Evaluator.lean. A drifted ledger reddens the mirror."""
    f = []
    root = Path(root)
    path = root / LEDGER
    if not path.exists():
        return ["ledger: the obligation ledger is missing"]
    artifacts = {}
    for line in path.read_text(encoding="utf-8").splitlines()[1:]:
        cols = line.split("\t")
        if len(cols) == 7 and cols[5] == "M4":
            artifacts[cols[0]] = cols[6]
    expected = {
        "OBS-009": "loomcore/Totality.lean",
        "OBS-010": "loomcore/Totality.lean",
        "OBS-011": "loomcore/Totality.lean",
        "OBS-018": "loomcore/Evaluator.lean",
        "OBS-045": "loomcore/Evaluator.lean",
    }
    if artifacts != expected:
        f.append(
            "ledger: the M4 artifact rows are %r, expected %r (the D-63 one-artifact pin)"
            % (artifacts, expected)
        )
    decisions = root / DECISIONS
    if decisions.exists():
        text = decisions.read_text(encoding="utf-8")
        m = re.search(r"^## D-63:.*?(?=^## D-64:)", text, re.M | re.S)
        if m is None or "loomcore/Evaluator.lean" not in m.group(0):
            f.append("decisions: the D-63 entry does not name loomcore/Evaluator.lean (the D-63 pin)")
    return f


def render_dump(rows):
    d = {kind: dict(_by_kind(rows, kind)) for kind in
         ("discipline", "wrapper", "soundness", "limit", "evaluator", "emission", "consequence")}
    lines = [
        "discipline: argument %s scrutinee %s general-chain %s check %s"
        % (d["discipline"].get("argument", ""), d["discipline"].get("scrutinee", ""),
           d["discipline"].get("general-chain", ""), d["discipline"].get("check", "")),
        "wrapper: case %s verdict %s" % (d["wrapper"].get("case", ""), d["wrapper"].get("verdict", "")),
        "soundness: relation %s wellfounded %s"
        % (d["soundness"].get("relation", ""), d["soundness"].get("wellfounded", "")),
        "limit: Int %s integer-recursion %s fuel %s analysis %s"
        % (d["limit"].get("Int", ""), d["limit"].get("integer-recursion", ""),
           d["limit"].get("fuel", ""), d["limit"].get("termination-analysis", "")),
        "evaluator: artifact %s recursion %s terminates %s deterministic %s"
        % (d["evaluator"].get("artifact", ""), d["evaluator"].get("recursion", ""),
           d["evaluator"].get("terminates", ""), d["evaluator"].get("deterministic", "")),
        "emission: order %s pure-function-of-source %s"
        % (d["emission"].get("order", ""), d["emission"].get("pure-function-of-source", "")),
        "consequence: compilation-terminates %s typechecking-decidable %s"
        % (d["consequence"].get("compilation-terminates", ""), d["consequence"].get("typechecking-decidable", "")),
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
    "obs-009-application-argument.tsv": ("discipline-structural-only", "discipline: argument is"),
    "obs-010-integer-measure.tsv": ("pattern-subterm-wellfounded", "soundness: relation is"),
    "obs-011-wrapper-admitted.tsv": ("wrapper-falsifier-refused", "wrapper: verdict is"),
    "obs-018-scheduler-order.tsv": ("emission-order-deterministic", "emission: order is"),
    "obs-045-fuel-metering.tsv": ("stage0-eval-terminates", "evaluator: terminates is"),
}


def run_corpus(root=PROJECT):
    """Refuse every committed corpus mutant; returns (lines, ok)."""
    root = Path(root)
    lines = ["loom-m4-corpus: one committed falsifier input per discharged OBS row", ""]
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
    ap = argparse.ArgumentParser(description="the M4 mirror checker")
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
    print("m4model: %d findings" % len(findings))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
