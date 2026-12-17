#!/usr/bin/env python3
"""m2model: the mirror checker of the M2 plan.

Three offices, all deterministic (sorted findings, no clock, no randomness):

1. --gate    verify the committed model (evidence/plan/m2-model.tsv) is
             internally closed AND agrees with the spec's own tables
             (loom-1.0-spec.md sections 1.2-1.8, 2.8, 2.11).
2. --dump    print the canonical rendering of the model; loomcore/Dump.lean
             must print this byte-for-byte (the mirror-to-Lean round trip).
3. --corpus  refuse every committed corpus mutant in
             evidence/plan/m2-corpus/ (a mutant is a corrupted model that
             must FAIL the same checks) and run axiomlint's fixture
             selftest; writes evidence/plan/m2-corpus.txt and exits 1 if
             any mutant is accepted.

The mirror is not the normative artifact (the Lean definitions are, at the
levels D-59 assigns); its office is red observability, today, plus the
round-trip target the Lean dump must match.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
MODEL = "evidence/plan/m2-model.tsv"
SPEC = "loom-1.0-spec.md"
CORPUS = "evidence/plan/m2-corpus"
EVIDENCE = "evidence/plan/m2-corpus.txt"

RANGE_RE = re.compile(r"`?g(\d)`?\s*[\u2013-]\s*`?g(\d)`?")
GATES_RE = re.compile(r"g\d+")
HEADING_RE = re.compile(r"^#{2,3} (\d+(?:\.\d+)?)(?:\.|\s)", re.M)
BOOL_SET = {"yes", "no"}
SPEC_SECTIONS = ("1.2", "1.3", "1.4", "1.5", "1.8", "2.8", "2.11")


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


def _count(rows, kind):
    for k, v in _by_kind(rows, kind):
        if k == "count":
            return int(v)
    return None


def check_model(rows):
    """Internal closure of the model. Empty list means the model is closed."""
    f = []

    def closed(kind, expected):
        count = _count(rows, kind)
        ids = [v for k, v in _by_kind(rows, kind) if k == "id"]
        if count != len(ids):
            f.append("%s: count is %r but %d ids are present" % (kind, count, len(ids)))
        if ids != expected:
            f.append("%s: ids are %r, expected %r" % (kind, ids, expected))

    closed("stage", ["G0", "G1"])
    closed("level", ["A", "B", "C", "D", "E"])
    closed("refclass", ["all", "M_own", "M_deps"])
    closed("epoch", ["compilation", "binary", "process", "execution"])
    closed("strength", ["strong", "checked", "trusted-host"])
    closed("dichotomy", ["D", "U"])

    truth = {k: v for k, v in _by_kind(rows, "truth")}
    for level in "ABCDE":
        for stage in ("G0", "G1"):
            cell = truth.get("cell %s %s" % (level, stage))
            if cell is None:
                f.append("truth: cell %s %s is missing" % (level, stage))
            elif cell not in BOOL_SET:
                f.append("truth: cell %s %s is %r, outside the closed boolean set" % (level, stage, cell))
    if len(truth) != 10:
        f.append("truth: %d cells, expected 10" % len(truth))

    content = {k: set(v.split()) for k, v in _by_kind(rows, "level") if k.startswith("content ")}
    chain = []
    for level in "ABCDE":
        if "content %s" % level not in content:
            f.append("level: content of %s is missing" % level)
            chain = []
            break
        chain.append(content["content %s" % level])
    for a, b in zip(chain, chain[1:]):
        if not a <= b:
            f.append("level: content %s -> %s is not closed under referenced content" % (
                "ABCDE"[chain.index(a)], "ABCDE"[chain.index(a) + 1]))

    tiers = sorted((k, v) for k, v in _by_kind(rows, "tier") if k.startswith("row "))
    if [k for k, _v in tiers] != ["row T%d" % n for n in range(9)]:
        f.append("tier: rows are %r, expected T0..T8" % [k for k, _v in tiers])
    prev = None
    for k, v in tiers:
        parts = v.split()
        if len(parts) < 3:
            f.append("tier %s: expected 'strength stage gates', found %r" % (k, v))
            continue
        strength, stage, gates = parts[0], parts[1], " ".join(parts[2:])
        if strength not in ("strong", "checked", "trusted-host"):
            f.append("tier %s: strength %r outside the closed set" % (k, strength))
        if stage != "G0":
            f.append("tier %s: stage %r is not G0" % (k, stage))
        gset = gates.split() if gates != "-" else []
        bad = [g for g in gset if not re.match(r"^g\d$", g) or not (0 <= int(g[1:]) <= 7)]
        if bad:
            f.append("tier %s: gates %r outside g0..g7" % (k, bad))
        if prev is not None and not set(gset) >= prev:
            f.append("tier %s: gate set %s is not a superset of the previous rung's %s"
                     % (k, sorted(set(gset)), sorted(prev)))
        prev = set(gset)

    words = [(k.split(" ", 1)[1], v) for k, v in _by_kind(rows, "vocab") if k.startswith("word ")]
    cluster = None
    for k, v in _by_kind(rows, "vocab"):
        if k == "cluster count":
            cluster = int(v)
    if cluster != len(words):
        f.append("vocab: cluster count is %r but %d words are present" % (cluster, len(words)))
    names = [w for w, _m in words]
    if len(set(names)) != len(names):
        f.append("vocab: a word carries more than one meaning (bijection violated)")
    if names != ["atom", "instruction", "reflex", "tag", "fact", "trait"]:
        f.append("vocab: the registered term set is %r, expected the six of section 2.8" % names)
    for k, _v in _by_kind(rows, "vocab"):
        if k == "retired" and _v != "typeclass":
            f.append("vocab: retired name is %r, expected typeclass" % _v)

    image = dict(_by_kind(rows, "image"))
    if image.get("epoch") not in ("compilation", "binary", "process", "execution"):
        f.append("image: epoch %r is not one of the four" % image.get("epoch"))
    if image.get("epoch") != "binary":
        f.append("image: epoch is %r, expected binary (the emitted artifact before a process starts)"
                 % image.get("epoch"))
    return f


def _section(text, number):
    m = re.search(r"^#{2,3} %s(?:\.|\s).*?$" % re.escape(number), text, re.M)
    if not m:
        return None
    rest = text[m.end():]
    nxt = re.search(r"^#{2,3} \d", rest, re.M)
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


def _expand_gates(cell):
    def sub(m):
        return " ".join("g%d" % i for i in range(int(m.group(1)), int(m.group(2)) + 1))
    return RANGE_RE.sub(sub, cell.replace("`", ""))


def verify_against_spec(spec_text, rows):
    """Agreement of the model with the spec's own tables. Empty list = agrees."""
    f = []
    levels = [r[0].strip("`") for r in _table_rows(_section(spec_text, "1.2") or "")
              if len(r) >= 2 and r[0].strip("`") in set("ABCDE")]
    if levels != [k for k in _ids_or(rows, "level")]:
        f.append("spec 1.2: level rows %r do not match the model" % levels)

    truth_spec = {}
    for r in _table_rows(_section(spec_text, "1.3") or ""):
        if len(r) == 3 and r[0].strip("`") in set("ABCDE"):
            truth_spec[r[0].strip("`")] = (r[1], r[2])
    truth_model = {}
    for k, v in _by_kind(rows, "truth"):
        if k.startswith("cell "):
            _c, level, stage = k.split()
            truth_model[(level, stage)] = v
    for level in "ABCDE":
        for i, stage in enumerate(("G0", "G1")):
            cell = truth_model.get((level, stage))
            spec_cell = truth_spec.get(level, ("?", "?"))[i]
            if cell != spec_cell:
                f.append("spec 1.3: %s %s is %r in the spec, %r in the model"
                         % (level, stage, spec_cell, cell))

    ref = [r[0].strip("`") for r in _table_rows(_section(spec_text, "1.4") or "")
           if len(r) >= 2 and r[0].strip("`") in ("all", "M_own", "M_deps")]
    if ref != _ids_or(rows, "refclass"):
        f.append("spec 1.4: refcount classes %r do not match the model" % ref)

    sec15 = _section(spec_text, "1.5") or ""
    for epoch in ("compilation", "binary", "process", "execution"):
        if not re.search(r"\b%s\b" % epoch, sec15):
            f.append("spec 1.5: epoch %r is not named in the section" % epoch)

    tier_spec = {}
    for r in _table_rows(_section(spec_text, "1.8") or ""):
        if len(r) == 5 and re.match(r"^T\d$", r[0].strip("`")):
            tier_spec[r[0].strip("`")] = r
    tier_model = {k.split()[1]: v for k, v in _by_kind(rows, "tier") if k.startswith("row ")}
    for n in range(9):
        tid = "T%d" % n
        if tid not in tier_spec:
            f.append("spec 1.8: %s has no row in the tier grid" % tid)
            continue
        r = tier_spec[tid]
        tparts = tier_model.get(tid, "? ? ?").split()
        strength, stage, gates = tparts[0], tparts[1], " ".join(tparts[2:])
        if r[2].strip("`") != strength:
            f.append("spec 1.8 %s: strength is %r in the spec, %r in the model"
                     % (tid, r[2].strip("`"), strength))
        if r[3].strip("`") != stage:
            f.append("spec 1.8 %s: stage is %r in the spec, %r in the model"
                     % (tid, r[3].strip("`"), stage))
        gset = set(GATES_RE.findall(_expand_gates(r[4])))
        if gset != (set(gates.split()) if gates != "-" else set()):
            f.append("spec 1.8 %s: gate set is %s in the spec, %s in the model"
                     % (tid, sorted(gset), sorted(gates.split())))

    sec28 = _section(spec_text, "2.8") or ""
    words = {k.split(" ", 1)[1] for k, _v in _by_kind(rows, "vocab") if k.startswith("word ")}
    for m in re.finditer(r"\*\*An? `(\w+)` is", sec28):
        if m.group(1) not in words:
            f.append("spec 2.8: registered term %r is not a word of the model" % m.group(1))
    if "the word `typeclass` is a retired name" not in sec28:
        f.append("spec 2.8: the retired-name sentence is not found")
    for w in sorted(words):
        if not re.search(r"\*\*An? `%s` is" % w, sec28):
            f.append("spec 2.8: word %r of the model has no definition sentence in the section" % w)

    sec211 = _section(spec_text, "2.11") or ""
    if "**An `image` is the emitted artifact" not in sec211:
        f.append("spec 2.11: the image sense sentence is not found")
    if "epoch `binary`" not in sec211:
        f.append("spec 2.11: the binary-epoch sentence is not found")
    if "never a memory image" not in sec211:
        f.append("spec 2.11: the superseded memory-image sentence is not found")
    return f


def _ids_or(rows, kind):
    return [v for k, v in _by_kind(rows, kind) if k == "id"]


def render_dump(rows):
    lines = []
    lines.append("stages: %s" % " ".join(_ids_or(rows, "stage")))
    lines.append("levels: %s" % " ".join(_ids_or(rows, "level")))
    for level in "ABCDE":
        for stage in ("G0", "G1"):
            v = dict(_by_kind(rows, "truth"))["cell %s %s" % (level, stage)]
            lines.append("truth: %s %s %s" % (level, stage, v))
    lines.append("refclasses: %s" % " ".join(_ids_or(rows, "refclass")))
    lines.append("epochs: %s" % " ".join(_ids_or(rows, "epoch")))
    lines.append("strengths: %s" % " ".join(_ids_or(rows, "strength")))
    lines.append("dichotomy: %s" % " ".join(_ids_or(rows, "dichotomy")))
    for level in "ABCDE":
        v = dict(_by_kind(rows, "level"))["content %s" % level]
        lines.append("content: %s %s" % (level, v))
    for n in range(9):
        lines.append("tier: T%d %s" % (n, dict(_by_kind(rows, "tier"))["row T%d" % n]))
    lines.append("vocab: atom-reflex %s" % " ".join(
        k.split(" ", 1)[1] for k, _v in _by_kind(rows, "vocab") if k.startswith("word ")))
    lines.append("vocab: image %s" % dict(_by_kind(rows, "image"))["epoch"])
    return "\n".join(lines) + "\n"


def run_gate(root, model_rel=MODEL):
    root = Path(root)
    text = (root / model_rel).read_text(encoding="utf-8")
    rows = load_model(text)
    findings = check_model(rows)
    spec = (root / SPEC).read_text(encoding="utf-8") if (root / SPEC).exists() else ""
    findings += verify_against_spec(spec, rows)
    return findings


CORPUS_EXPECTATIONS = {
    "obs-001-sixth-level.tsv": ("level-closed", "level: ids are"),
    "obs-003-g1-yes.tsv": ("stage-uniformity", "spec 1.3: E G1 is 'no' in the spec, 'yes' in the model"),
    "obs-004-fourth-refclass.tsv": ("refcount-closed", "refclass: ids are"),
    "obs-005-fifth-epoch.tsv": ("epoch-closed", "epoch: ids are"),
    "obs-006-a-reads-body.tsv": ("closure-by-construction", "level: content A -> B is not closed"),
    "obs-016-trait-two-meanings.tsv": ("vocab-bijection", "vocab: a word carries more than one meaning"),
    "obs-019-image-process-cell.tsv": ("image-binary-epoch", "image: epoch is 'process', expected binary"),
    "obs-050-nonmonotone-tier.tsv": ("tier-monotone", "tier row T4: gate set"),
}

def run_corpus(root=PROJECT):
    """Refuse every committed corpus mutant; returns (lines, ok)."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import axiomlint

    root = Path(root)
    lines = ["loom-m2-corpus: one committed falsifier input per discharged OBS row", ""]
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
    ok, verdict = axiomlint.selftest()
    if ok:
        refused += 1
        lines.append("corpus=obs-057-unregistered-axiom.lean REFUSED verdict=FAIL law=axiom-registered")
    else:
        accepted.append("obs-057-unregistered-axiom.lean")
        lines.append("corpus=obs-057-unregistered-axiom.lean ACCEPTED verdict=PASS (verdict=%s)" % verdict)
    lines.append("")
    lines.append("summary: inputs=%d refused=%d accepted=%d" % (len(corpus) + 1, refused, len(accepted)))
    return lines, (not accepted)


def main(argv=None):
    ap = argparse.ArgumentParser(description="the M2 mirror checker")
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
    print("m2model: %d findings" % len(findings))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
