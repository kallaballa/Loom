#!/usr/bin/env python3
"""m3model: the mirror checker of the M3 plan.

Three offices, all deterministic (sorted findings, no clock, no randomness):

1. --gate    verify the committed model (evidence/plan/m3-model.tsv) is
             internally closed AND agrees with the spec's own tables and
             sentences (loom-1.0-spec.md sections 1.1, 2.5, 2.6, 6.4,
             6.8, 6.10, 6.12, 7.1-7.5) AND agrees with the ledger's
             OBS-035 claim (the F-M3-1 repair, pinned evergreen).
2. --dump    print the canonical rendering of the model; loomcore/DumpM3.lean
             must print this byte-for-byte (the mirror-to-Lean round trip).
3. --corpus  refuse every committed corpus mutant in
             evidence/plan/m3-corpus/ (a mutant is a corrupted model that
             must FAIL the same checks, under its pinned law) and write
             evidence/plan/m3-corpus.txt; exits 1 if any mutant is
             accepted or refused under the wrong law.

The mirror is not the normative artifact (the Lean definitions are, at
V3, the level D-59 assigns); its office is red observability, today,
plus the round-trip target the Lean dump must match.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
MODEL = "evidence/plan/m3-model.tsv"
SPEC = "loom-1.0-spec.md"
LEDGER = "evidence/plan/obligations.tsv"
CORPUS = "evidence/plan/m3-corpus"
EVIDENCE = "evidence/plan/m3-corpus.txt"

NINE = ["emit", "fail", "alloc", "async", "net", "io", "native", "gpu", "yield"]
LEGAL = {"stage-0-function", "run-time-function", "row-declaring-function"}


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

    def closed(kind, expected):
        count = _dict(rows, kind).get("count")
        ids = _dict(rows, kind).get("id")
        ids = ids.split() if ids else []
        if count is None or int(count) != len(ids):
            f.append("%s: count is %r but %d ids are present" % (kind, count, len(ids)))
        if ids != expected:
            f.append("%s: ids are %r, expected %r" % (kind, ids, expected))

    closed("effect", NINE)
    closed("stage0", ["emit", "fail"])
    closed("runtime", ["scheduler", "allocator"])

    effects = {}
    for k, v in _by_kind(rows, "effect"):
        if k in ("count", "id") or k in NINE:
            if k in NINE:
                effects[k] = v
    for name in NINE:
        if name not in effects:
            f.append("effect: %s has no stage/arity/legality/row row" % name)
            continue
        parts = effects[name].split()
        try:
            i_stage = parts.index("stage")
            i_arity = parts.index("arity")
            i_legal = parts.index("legal")
            i_row = parts.index("row")
        except ValueError:
            f.append("effect %s: the row is malformed (%r)" % (name, effects[name]))
            continue
        stages = parts[i_stage + 1:i_arity]
        arity = parts[i_arity + 1:i_legal]
        legal = parts[i_legal + 1:i_row]
        row = parts[i_row + 1:]
        if not stages or any(s not in ("G0", "G1") for s in stages):
            f.append("effect %s: stage set %r is outside {G0, G1}" % (name, stages))
        if arity != ["0"] and arity != ["1"]:
            f.append("effect %s: arity %r is neither 0 nor 1" % (name, arity))
        if " ".join(legal) not in LEGAL:
            f.append("effect %s: legality %r is outside the closed set" % (name, " ".join(legal)))
        if not row:
            f.append("effect %s: the row form is missing" % name)

    stage0 = (_dict(rows, "stage0").get("id") or "").split()
    for name in stage0:
        if name not in effects:
            f.append("stage0: id %r is not an effect" % name)
            continue
        stages = effects[name].split()
        if "G0" not in stages[stages.index("stage") + 1:stages.index("arity")]:
            f.append("stage0: id %r is not a G0 effect of its own row" % name)
    let = (_dict(rows, "let").get("stage0-effects") or "").split()
    if let != ["emit", "fail"]:
        f.append("let: stage-0 effects are %r, expected ['emit', 'fail'] (a module-level let reaches exactly emit and fail)" % let)
    for name in let:
        if name not in stage0:
            f.append("let: stage-0 effect %r is not in the stage-0 vocabulary" % name)

    dep = _dict(rows, "dependence").get("rule")
    if dep != "type-on-G0-only":
        f.append(
            "dependence: the rule is %r, expected 'type-on-G0-only' (a type may depend on a stage-0 value and never on a stage-1 value)"
            % dep
        )

    fin = _dict(rows, "fin")
    if fin.get("checked-boundary") != "Fin.wrap":
        f.append(
            "fin: the checked boundary is %r, expected exactly Fin.wrap (the single checked path from a run-time Int)"
            % fin.get("checked-boundary")
        )
    if fin.get("literal") != "stage-0":
        f.append("fin: the literal is %r, expected a stage-0 total constructor" % fin.get("literal"))
    if fin.get("bound") != "fixed-by-use-type":
        f.append(
            "fin: the bound is %r, expected fixed-by-use-type (the literal writes the value and not the bound)"
            % fin.get("bound")
        )

    ident = _dict(rows, "ident")
    if ident.get("count") not in (None, "2"):
        f.append("ident: count is %r, expected 2" % ident.get("count"))
    if ident.get("Name") != "declared":
        f.append("ident: Name is %r, expected declared" % ident.get("Name"))
    if ident.get("Infix") != "elaborates":
        f.append("ident: Infix is %r, expected elaborates" % ident.get("Infix"))
    if ident.get("disjoint") != "yes":
        f.append("ident: disjoint is %r, expected yes (a term in one position is never read as the other)" % ident.get("disjoint"))
    if ident.get("Infix-declaration") != "none":
        f.append(
            "ident: an Infix is %r, expected none (an Infix occurrence is declared by no declaration of its own)"
            % ident.get("Infix-declaration")
        )

    purity = _dict(rows, "purity")
    if purity.get("no-row") != "pure":
        f.append("purity: no-row is %r, expected pure (a function with no effect row is pure)" % purity.get("no-row"))
    if purity.get("enforcement") != "checked":
        f.append("purity: enforcement is %r, expected checked (the checker enforces the absence)" % purity.get("enforcement"))
    if purity.get("omitted-effect") != "refused":
        f.append(
            "purity: omitted-effect is %r, expected refused (an effect performed and omitted from the row is refused)"
            % purity.get("omitted-effect")
        )

    runtime = _dict(rows, "runtime")
    for iface in ("scheduler", "allocator"):
        if runtime.get(iface) != "param 1 returns 1 row no":
            f.append(
                "runtime: %s is %r, expected 'param 1 returns 1 row no' (one type parameter, one value, no effect row)"
                % (iface, runtime.get(iface))
            )
    if runtime.get("stage0") != "no":
        f.append("runtime: stage0 is %r, expected no (neither interface may be used inside a stage-0 row)" % runtime.get("stage0"))

    conv = _dict(rows, "conv")
    if conv.get("free") != "to_result":
        f.append("conv: the free direction is %r, expected to_result (the direction that adds information)" % conv.get("free"))
    if conv.get("named") != "ok":
        f.append("conv: the named direction is %r, expected ok (the lossy narrowing is a named conversion)" % conv.get("named"))
    if conv.get("implicit-coercion") != "none":
        f.append(
            "conv: implicit-coercion is %r, expected none (every lossy direction is a named conversion and never an implicit coercion)"
            % conv.get("implicit-coercion")
        )
    if conv.get("free") == conv.get("named"):
        f.append("conv: the free and named directions coincide")

    if _dict(rows, "g2").get("exists") != "no":
        f.append("g2: exists is %r, expected no (G2 does not exist and never will)" % _dict(rows, "g2").get("exists"))
    if _dict(rows, "stage2").get("value") != "no":
        f.append("stage2: value is %r, expected no (no value has stage 2)" % _dict(rows, "stage2").get("value"))

    core = _dict(rows, "core")
    if core.get("syntax") != "staged-families":
        f.append("core: syntax is %r, expected staged-families" % core.get("syntax"))
    if core.get("row") != "ordered List Effect":
        f.append("core: row is %r, expected 'ordered List Effect' (the row is a sequence, never a set)" % core.get("row"))
    return f


def _section(text, number):
    m = re.search(r"^#{2,3} %s(?:\.|\s).*?$" % re.escape(number), text, re.M)
    if not m:
        return None
    rest = text[m.end():]
    # a top-level section (no dot) runs to the next top-level heading;
    # a subsection runs to the next heading of any level
    stop = re.compile(r"^## \d" if "." not in number else r"^#{2,3} \d", re.M)
    nxt = stop.search(rest)
    return rest[: nxt.start()] if nxt else rest


def _table_rows(section_text):
    rows = []
    for line in section_text.splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if all(re.match(r"^:?-+:?$", c) for c in cells):
            continue
        if any(c for c in cells):
            rows.append(cells)
    return rows


def _clean(cell):
    return " ".join(
        re.sub(r"\s*\[D-\d+\]", "", cell.replace("`", "")).split()
    )


def _flat(section_text):
    """Flatten a section for sentence search: join wrapped lines, strip the
    [D-n] ratification refs and the backticks, collapse whitespace."""
    return _clean(section_text.replace("`", ""))


def _norm_stage(cell):
    return _clean(cell).replace(" and ", " ").split()


def _norm_arity(cell):
    c = _clean(cell)
    if c == "nullary":
        return "0"
    if c.startswith("one argument"):
        return "1"
    return c


def _norm_legal(cell):
    c = _clean(cell)
    return {
        "a stage-0 function only": "stage-0-function",
        "a run-time function only": "run-time-function",
        "a function that declares the row": "row-declaring-function",
    }.get(c, c)


def _effect_cells(value):
    parts = value.split()
    out = {}
    try:
        out["stage"] = parts[parts.index("stage") + 1:parts.index("arity")]
        out["arity"] = parts[parts.index("arity") + 1:parts.index("legal")]
        out["legal"] = " ".join(parts[parts.index("legal") + 1:parts.index("row")])
        out["row"] = " ".join(parts[parts.index("row") + 1:])
    except ValueError:
        return None
    return out


def verify_against_spec(spec_text, rows):
    """Agreement of the model with the spec's own tables and sentences."""
    f = []

    table = {}
    order = []
    for r in _table_rows(_section(spec_text, "6.10") or ""):
        if len(r) == 6 and _clean(r[0]) in NINE:
            name = _clean(r[0])
            order.append(name)
            table[name] = (
                _norm_stage(r[2]),
                _norm_arity(r[3]),
                _norm_legal(r[4]),
                _clean(r[5]),
            )
    ids = (_dict(rows, "effect").get("id") or "").split()
    if ids != order:
        f.append("spec 6.10: the model's effect order %r is not the table's %r" % (ids, order))
    for name in order:
        if name not in table:
            continue
        cells = _effect_cells(_dict(rows, "effect").get(name, ""))
        if cells is None:
            f.append("spec 6.10: effect %s of the model is malformed" % name)
            continue
        stage, arity, legal, row = table[name]
        if cells["stage"] != stage:
            f.append("spec 6.10: %s stage is %r in the spec, %r in the model" % (name, stage, cells["stage"]))
        if cells["arity"] != [arity]:
            f.append("spec 6.10: %s arity is %r in the spec, %r in the model" % (name, arity, cells["arity"]))
        if cells["legal"] != legal:
            f.append("spec 6.10: %s legality is %r in the spec, %r in the model" % (name, legal, cells["legal"]))
        if cells["row"] != row:
            f.append("spec 6.10: %s row form is %r in the spec, %r in the model" % (name, row, cells["row"]))

    sec64 = _flat(_section(spec_text, "6.4") or "")
    if "exactly two effects, emit and fail" not in sec64:
        f.append("spec 6.4: the exactly-two sentence is not found")
    sec25 = _flat(_section(spec_text, "2.5") or "")
    if "A type may depend on a stage-0 value and never on a stage-1 value" not in sec25:
        f.append("spec 2.5: the downward-dependence sentence is not found")
    if "reaches the two stage-0 effects the closed vocabulary fixes, emit and fail, and no other" not in sec25:
        f.append("spec 2.5: the stage-0-effects sentence is not found")
    sec26 = _flat(_section(spec_text, "2.6") or "")
    if "it is the single checked boundary" not in sec26:
        f.append("spec 2.6: the single-checked-boundary sentence is not found")
    if "written as a literal whose argument is a stage-0 value" not in sec26:
        f.append("spec 2.6: the stage-0-literal sentence is not found")
    if "the bound is fixed by the use's type" not in sec26:
        f.append("spec 2.6: the bound-by-use sentence is not found")
    sec68 = _flat(_section(spec_text, "6.8") or "")
    if "Name is a declared identifier" not in sec68:
        f.append("spec 6.8: the Name sentence is not found")
    if "Infix is an identifier in operator position" not in sec68:
        f.append("spec 6.8: the Infix sentence is not found")
    if "The two positions are disjoint" not in sec68:
        f.append("spec 6.8: the disjointness sentence is not found")
    if "declared by no declaration of its own" not in sec68:
        f.append("spec 6.8: the Infix-has-no-declaration sentence is not found")
    sec612 = _flat(_section(spec_text, "6.12") or "")
    if "to_result(e) and it is **free**" not in sec612:
        f.append("spec 6.12: the to_result-is-free sentence is not found")
    if "written ok()" not in sec612:
        f.append("spec 6.12: the ok() sentence is not found")
    if "never an implicit coercion" not in sec612:
        f.append("spec 6.12: the no-implicit-coercion sentence is not found")

    spec7 = _flat(_section(spec_text, "7") or "")
    if "exactly two interfaces, a scheduler and an allocator, and no third" not in spec7:
        f.append("spec 7: the exactly-two-interfaces sentence is not found")
    if "parameterized by exactly one type parameter and returns exactly one value" not in spec7:
        f.append("spec 7: the one-parameter sentence is not found")
    if "Neither interface takes an effect row" not in spec7:
        f.append("spec 7: the no-effect-row sentence is not found")
    sec72 = _flat(_section(spec_text, "7.2") or "")
    if "must not appear in a stage-0 effect row" not in sec72:
        f.append("spec 7.2: the not-in-a-stage-0-row sentence is not found")

    sec11 = _flat(_section(spec_text, "1.1") or "")
    if "G2 (JIT) does not exist" not in sec11:
        f.append("spec 1.1: the G2-does-not-exist sentence is not found")
    if "No value has stage 2" not in sec11:
        f.append("spec 1.1: the no-stage-2-value sentence is not found")
    return f


def ledger_findings(root):
    """The F-M3-1 pin: the ledger's OBS-035 claim must name the free
    direction as the spec fixes it. A reverted repair reddens the mirror."""
    f = []
    path = Path(root) / LEDGER
    if not path.exists():
        return ["ledger: the obligation ledger is missing"]
    for line in path.read_text(encoding="utf-8").splitlines()[1:]:
        cols = line.split("\t")
        if len(cols) == 7 and cols[0] == "OBS-035":
            if "to-Result direction is free" not in cols[2]:
                f.append(
                    "ledger: OBS-035's claim does not name the to-Result direction as free (the F-M3-1 repair is reverted)"
                )
            return f
    f.append("ledger: OBS-035 has no row")
    return f


def render_dump(rows):
    d = {kind: dict(_by_kind(rows, kind)) for kind in
         ("effect", "stage0", "let", "dependence", "fin", "ident", "purity", "runtime", "conv", "g2", "stage2", "core")}
    lines = ["effects: %s" % d["effect"].get("id", "")]
    for name in NINE:
        lines.append("effect: %s %s" % (name, d["effect"].get(name, "")))
    lines.append("stage0: %s" % d["stage0"].get("id", ""))
    lines.append("let: %s" % d["let"].get("stage0-effects", ""))
    lines.append("dependence: %s" % d["dependence"].get("rule", ""))
    lines.append(
        "fin: boundary %s literal %s bound %s"
        % (d["fin"].get("checked-boundary", ""), d["fin"].get("literal", ""), d["fin"].get("bound", ""))
    )
    lines.append(
        "ident: Name %s Infix %s disjoint %s declaration %s"
        % (d["ident"].get("Name", ""), d["ident"].get("Infix", ""), d["ident"].get("disjoint", ""), d["ident"].get("Infix-declaration", ""))
    )
    lines.append(
        "purity: no-row %s enforcement %s omitted %s"
        % (d["purity"].get("no-row", ""), d["purity"].get("enforcement", ""), d["purity"].get("omitted-effect", ""))
    )
    lines.append(
        "runtime: %s %s %s stage0 %s"
        % (
            d["runtime"].get("id", "").split()[0] if d["runtime"].get("id") else "",
            d["runtime"].get("id", "").split()[-1] if d["runtime"].get("id") else "",
            d["runtime"].get("scheduler", ""),
            d["runtime"].get("stage0", ""),
        )
    )
    lines.append(
        "conv: free %s named %s implicit %s"
        % (d["conv"].get("free", ""), d["conv"].get("named", ""), d["conv"].get("implicit-coercion", ""))
    )
    lines.append("g2: %s" % d["g2"].get("exists", ""))
    lines.append("stage2: %s" % d["stage2"].get("value", ""))
    lines.append("core: %s row %s" % (d["core"].get("syntax", ""), d["core"].get("row", "")))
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
    "obs-012-g1-dependent-type.tsv": ("downward-dependence", "dependence: the rule is"),
    "obs-013-let-alloc-row.tsv": ("stage0-closed", "let: stage-0 effects are"),
    "obs-014-third-fin-path.tsv": ("fin-checked-boundary", "fin: the checked boundary is"),
    "obs-027-io-stage0-row.tsv": ("stage0-closed", "stage0: ids are"),
    "obs-029-infix-declared.tsv": ("identifier-positions", "ident: an Infix is"),
    "obs-030-tenth-effect.tsv": ("effects-closed-nine", "effect: ids are"),
    "obs-032-rowless-impure.tsv": ("row-empty-pure", "purity: no-row is"),
    "obs-033-omitted-row-entry.tsv": ("row-omission-refused", "purity: omitted-effect is"),
    "obs-035-implicit-coercion.tsv": ("interconversion-direction", "conv: implicit-coercion is"),
    "obs-041-third-interface.tsv": ("interfaces-parameters", "runtime: ids are"),
    "obs-052-stage2-value.tsv": ("g2-unrepresentable", "stage2: value is"),
}


def run_corpus(root=PROJECT):
    """Refuse every committed corpus mutant; returns (lines, ok)."""
    root = Path(root)
    lines = ["loom-m3-corpus: one committed falsifier input per discharged OBS row", ""]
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
    ap = argparse.ArgumentParser(description="the M3 mirror checker")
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
    print("m3model: %d findings" % len(findings))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
