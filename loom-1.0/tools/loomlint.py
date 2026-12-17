#!/usr/bin/env python3
"""loomlint: the validated gate set for the Loom 1.0 document pair.

Sixteen rules, each of which has a committed red observation (tools/mutations.py,
tests/test_loom.py, evidence/falsifiers.txt). Deterministic: findings are
sorted, no clock, no randomness; two runs produce byte-identical output.

Rules (alphabetical):
  anchors      every [D-n] in the spec and the syntax file resolves to a
               decision entry.
  atomicity    the pinned main-image sentence appears verbatim.
  caps         the 8.2 capability list and the cap sections are a bijection.
  conversions  every shell capability path is registered in conversions.tsv.
  decisions    every entry has Status, Rationale and Rejected.
  effects      every effect used in a loom fence row is in the 6.10 closed set.
  grammar      the EBNF is well-formed and every loom fence PARSES.
  keywords     the Keywords line is sorted, unique, matches the reference
               parser, and every entry is exercised.
  lattice      the 1.2 level table and the 1.3 truth-table are complete and
               closed.
  naming       the title is pinned and no placeholder survives.
  oneword      the retired word `typeclass` appears nowhere.
  sections     section numbers are unique and no section is empty.
  status       sections 1-8 each carry exactly one legend marker.
  tiers        the 1.8 grid has nine complete rows, G0 everywhere, and is
               monotone.
  totality     the stage-0 totality discipline (D-51) holds in every fence.
  touchpoints  the 5.4 checklist: 44 rows, NORMATIVE, non-empty Gate, closed
               cell tokens, shell cells with owner and cap.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import loomparse as LP  # noqa: E402

TOOLS = Path(__file__).resolve().parent
PROJECT = TOOLS.parent

LEGEND_MARKERS = [
    "NORMATIVE",
    "RATIFIED",
    "UNRATIFIED",
    "DELIBERATELY DEFERRED",
    "SUPERSEDED BY D-n",
]

GATE_RE = re.compile(r"^g\d+$")
CELL_TOKENS = {"comp", "bin", "proc", "n/a"}
_RANGE_RE = re.compile(r"`?g(\d)`?\s*[–-]\s*`?g(\d)`?")


def _expand_gate_ranges(cell):
    """'g0–g2' -> 'g0, g1, g2' so set extraction sees the whole range."""

    def sub(m):
        a, b = int(m.group(1)), int(m.group(2))
        return " ".join("g%d" % i for i in range(a, b + 1))

    return _RANGE_RE.sub(sub, cell)
SHELL_RE = re.compile(
    r"^(comp|bin|proc) shell\(owner=([^,]+), cap=([^)]+)\)$"
)
GATES_SET_RE = re.compile(r"g\d+")


class Finding:
    __slots__ = ("location", "detail")

    def __init__(self, location, detail):
        self.location = location
        self.detail = detail

    def line(self):
        return "    %s  %s" % (self.location, self.detail)


class Ctx:
    """Everything a rule may read. Loading is deterministic and cached."""

    def __init__(self, root, decisions=None, conversions=None):
        self.root = Path(root)
        self.spec_path = self.root / "loom-1.0-spec.md"
        self.syntax_path = self.root / "loom-1.0-syntax.md"
        self.decisions_path = Path(decisions) if decisions else self.root / "loom-1.0-decisions.md"
        self.conversions_path = (
            Path(conversions) if conversions else self.root / "evidence" / "conversions.tsv"
        )
        self.spec = self.spec_path.read_text(encoding="utf-8") if self.spec_path.exists() else None
        self.syntax = (
            self.syntax_path.read_text(encoding="utf-8") if self.syntax_path.exists() else None
        )
        self.decisions = (
            self.decisions_path.read_text(encoding="utf-8")
            if self.decisions_path.exists()
            else None
        )
        self.conversions_text = (
            self.conversions_path.read_text(encoding="utf-8")
            if self.conversions_path.exists()
            else None
        )
        self._fences = None
        self._parsed = None

    @property
    def fences(self):
        """[(doc, index, start_line, body)] for every loom fence, in order."""
        if self._fences is None:
            out = []
            for doc, text in (("loom-1.0-spec.md", self.spec), ("loom-1.0-syntax.md", self.syntax)):
                if text is None:
                    continue
                for idx, line, body in LP.extract_fences(text, "loom"):
                    out.append((doc, idx, line, body))
            self._fences = out
        return self._fences

    @property
    def parsed(self):
        """[(doc, index, start_line, items_or_None, error_or_None, elisions)]."""
        if self._parsed is None:
            out = []
            for doc, idx, line, body in self.fences:
                try:
                    items, elisions = LP.parse_loom(body, line)
                    out.append((doc, idx, line, items, None, elisions))
                except LP.ParseError as e:
                    out.append((doc, idx, line, None, e, 0))
            self._parsed = out
        return self._parsed

    def section(self, heading_prefix):
        """Body of the first section whose heading starts with heading_prefix."""
        if self.spec is None:
            return None
        lines = self.spec.split("\n")
        start = None
        for i, ln in enumerate(lines):
            if ln.startswith(heading_prefix):
                start = i
                break
        if start is None:
            return None
        level = len(heading_prefix.split()[0])  # '##' or '###'
        out = []
        for ln in lines[start + 1:]:
            if ln.startswith("#") and len(ln) - len(ln.lstrip("#")) <= level:
                break
            out.append(ln)
        return "\n".join(out)


def table_rows(text):
    """Markdown table rows as cell lists; header and separator skipped."""
    rows = []
    for ln in (text or "").split("\n"):
        s = ln.strip()
        if not s.startswith("|"):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if all(set(c) <= set("-: ") for c in cells):
            continue
        rows.append(cells)
    return rows


# --------------------------------------------------------------------------
# rules
# --------------------------------------------------------------------------


def rule_naming(ctx):
    f = []
    if ctx.spec is None:
        return "skip", "spec not found", f
    first = ctx.spec.split("\n", 1)[0].strip()
    if first != "# Loom 1.0":
        f.append(Finding("loom-1.0-spec.md:1", "title is %r, expected '# Loom 1.0'" % first))
    for doc, text in (("spec", ctx.spec), ("syntax", ctx.syntax)):
        if text is None:
            continue
        for m in re.finditer(r"\b(working title|TODO|TBD)\b", text):
            ln = text.count("\n", 0, m.start()) + 1
            f.append(Finding("loom-1.0-%s.md:%d" % (doc, ln), "placeholder %r" % m.group(0)))
    verdict = "fail" if f else "pass"
    return verdict, "title pinned; %d placeholder hit(s)" % len(f), f


def rule_status(ctx):
    f = []
    if ctx.spec is None:
        return "skip", "spec not found", f
    for n in range(1, 9):
        pat = re.compile(r"^## %d\. \[([A-Z ]+)\]" % n, re.M)
        ms = pat.findall(ctx.spec)
        if len(ms) == 0:
            f.append(Finding("loom-1.0-spec.md §%d" % n, "no status marker on the section heading"))
        elif len(ms) > 1:
            f.append(Finding("loom-1.0-spec.md §%d" % n, "%d markers on one section" % len(ms)))
        elif ms[0] not in LEGEND_MARKERS:
            f.append(
                Finding("loom-1.0-spec.md §%d" % n, "marker %r outside the legend" % ms[0])
            )
    verdict = "fail" if f else "pass"
    return verdict, "sections 1-8 marked against the five-marker legend", f


def rule_sections(ctx):
    f = []
    for doc, text in (("spec", ctx.spec), ("syntax", ctx.syntax)):
        if text is None:
            continue
        lines = text.split("\n")
        heads = []  # (level, title, line_index)
        for i, ln in enumerate(lines):
            m = re.match(r"^(#{1,6}) (\S.*)$", ln)
            if m and re.search(r"[A-Za-z0-9§]", m.group(2)):
                heads.append((len(m.group(1)), m.group(2), i))
        # duplicate section numbers (numbered headings at level >= 2)
        seen = {}
        for lvl, title, i in heads:
            if lvl < 2:
                continue
            m = re.match(r"^(\d+(?:\.\d+)?)\b", title)
            if not m:
                continue
            num = m.group(1)
            if num in seen:
                f.append(
                    Finding(
                        "%s:%d" % (doc, i + 1),
                        "duplicate section number %r (first at line %d)" % (num, seen[num] + 1),
                    )
                )
            else:
                seen[num] = i
        # empty section: a heading followed only by blanks before a heading at
        # the same or shallower level (a deeper heading is a container, and a
        # document title followed by its first section is not empty)
        for lvl, title, i in heads:
            k = i + 1
            while k < len(lines) and lines[k].strip() == "":
                k += 1
            if k >= len(lines):
                continue
            m2 = re.match(r"^(#{1,6}) ", lines[k])
            if m2 and len(m2.group(1)) <= lvl and lvl >= 2:
                f.append(Finding("%s:%d" % (doc, i + 1), "section %r is empty" % title))
    verdict = "fail" if f else "pass"
    return verdict, "section numbers unique; no empty section", f


def rule_anchors(ctx):
    f = []
    if ctx.decisions is None:
        return "skip", "decisions log not found", f
    entries = set(int(m.group(1)) for m in re.finditer(r"^## D-(\d+):", ctx.decisions, re.M))
    cited = {}
    for doc, text in (("spec", ctx.spec), ("syntax", ctx.syntax)):
        if text is None:
            continue
        for m in re.finditer(r"[\[(]D-(\d+)[\])]", text):
            n = int(m.group(1))
            cited.setdefault(n, []).append(doc)
    for n in sorted(cited):
        if n not in entries:
            f.append(
                Finding(
                    "loom-1.0-spec.md / loom-1.0-syntax.md",
                    "anchor [D-%d] cited %d time(s) and resolves to no entry" % (n, len(cited[n])),
                )
            )
    orphans = sorted(entries - set(cited))
    verdict = "fail" if f else "pass"
    detail = "%d anchors resolve; %d uncited entr(ies): %s" % (
        len(cited) - len(f),
        len(orphans),
        ",".join("D-%d" % n for n in orphans) or "none",
    )
    return verdict, detail, f


def rule_decisions(ctx):
    f = []
    if ctx.decisions is None:
        return "skip", "decisions log not found", f
    blocks = re.split(r"^## D-(\d+): ", ctx.decisions, flags=re.M)
    # blocks: [pre, id, body, id, body, ...]
    if len(blocks) < 3:
        return "fail", "no decision entries found", [Finding("loom-1.0-decisions.md", "no entries")]
    ids = []
    closed = 0
    for i in range(1, len(blocks), 2):
        did = blocks[i]
        body = blocks[i + 1]
        ids.append(int(did))
        m = re.search(r"Status:\s*(\w+)", body)
        if m and m.group(1) == "CLOSED":
            closed += 1
        for field in ("Status:", "Rationale:", "Rejected:"):
            if field not in body:
                f.append(Finding("D-%s" % did, "missing %s" % field))
        m = re.search(r"Status:\s*(\w+)", body)
        if m and m.group(1) not in ("CLOSED", "OPEN"):
            f.append(Finding("D-%s" % did, "status %r is neither CLOSED nor OPEN" % m.group(1)))
    dupes = sorted({i for i in ids if ids.count(i) > 1})
    for d in dupes:
        f.append(Finding("D-%d" % d, "duplicate entry"))
    verdict = "fail" if f else "pass"
    return verdict, "%d entries, %d CLOSED, %d OPEN" % (len(ids), closed, len(ids) - closed - len(dupes)), f


def rule_lattice(ctx):
    f = []
    if ctx.spec is None:
        return "skip", "spec not found", f
    levels = table_rows(ctx.section("### 1.2"))
    level_cells = [r[0].strip("`") for r in levels if len(r) >= 2 and r[0].strip("`") in set("ABCDE")]
    if level_cells != ["A", "B", "C", "D", "E"]:
        f.append(Finding("§1.2", "level rows are %r, expected A..E" % level_cells))
    truth = table_rows(ctx.section("### 1.3"))
    trows = [r for r in truth if len(r) == 3 and r[0].strip("`") in set("ABCDE")]
    if len(trows) != 5:
        f.append(Finding("§1.3", "%d truth-table rows, expected 5" % len(trows)))
    for r in trows:
        for cell in (r[1], r[2]):
            if cell not in ("yes", "no"):
                f.append(
                    Finding("§1.3 row %s" % r[0].strip("`"), "cell %r outside the closed boolean set" % cell)
                )
    verdict = "fail" if f else "pass"
    return verdict, "5 levels; truth-table cells closed", f


def rule_tiers(ctx):
    f = []
    if ctx.spec is None:
        return "skip", "spec not found", f
    rows = table_rows(ctx.section("### 1.8"))
    tiers = {}
    for r in rows:
        if len(r) != 5:
            continue
        tid = r[0].strip("`")
        m = re.match(r"^T(\d)$", tid)
        if not m:
            continue
        tiers[int(m.group(1))] = r
    if sorted(tiers) != list(range(9)):
        f.append(Finding("§1.8", "tier rows are %s, expected T0..T8" % sorted(tiers)))
    prev = None
    for n in sorted(tiers):
        r = tiers[n]
        decoder, strength, stage, gates = r[1], r[2].strip("`"), r[3].strip("`"), r[4]
        if not decoder:
            f.append(Finding("§1.8 T%d" % n, "empty decoder cell"))
        if strength not in ("strong", "checked", "trusted-host"):
            f.append(Finding("§1.8 T%d" % n, "strength %r outside the closed set" % strength))
        if stage != "G0":
            f.append(Finding("§1.8 T%d" % n, "stage cell is %r, expected 'G0'" % stage))
        gset = set(GATES_SET_RE.findall(_expand_gate_ranges(gates)))
        bad = [g for g in gset if not GATE_RE.match(g) or not (0 <= int(g[1:]) <= 7)]
        for g in bad:
            f.append(Finding("§1.8 T%d" % n, "gate %r outside g0..g7" % g))
        if prev is not None and not gset >= prev:
            f.append(Finding("§1.8 T%d" % n, "gate set %s not a superset of T%d's %s" % (sorted(gset), n - 1, sorted(prev))))
        prev = gset
    verdict = "fail" if f else "pass"
    return verdict, "9 rungs, G0 everywhere, monotone gate sets", f


def rule_touchpoints(ctx):
    f = []
    if ctx.spec is None:
        return "skip", "spec not found", f
    rows = [r for r in table_rows(ctx.section("### 5.4")) if re.match(r"^\d+$", r[0])]
    if len(rows) != 44:
        f.append(Finding("§5.4", "%d rows, expected 44" % len(rows)))
    shell_caps = []
    for r in rows:
        if len(r) != 9:
            continue
        num, name, norm, cells, gate = r[0], r[1], r[2], r[3:8], r[8]
        loc = "§5.4 row %s" % num
        if "NORMATIVE" not in norm:
            f.append(Finding(loc, "no NORMATIVE marker"))
        if not gate:
            f.append(Finding(loc, "empty Gate cell"))
        elif not re.match(r"^(§\d+(\.\d+)?|M\d+\.\d+)$", gate):
            f.append(Finding(loc, "Gate %r names neither a section nor a task" % gate))
        non_na = 0
        for cell in cells:
            if cell in CELL_TOKENS:
                if cell != "n/a":
                    non_na += 1
            elif SHELL_RE.match(cell):
                non_na += 1
                shell_caps.append((loc, SHELL_RE.match(cell).group(3)))
            else:
                f.append(Finding(loc, "cell %r is neither a token nor a shell cell" % cell))
        if non_na == 0:
            f.append(Finding(loc, "every lattice cell is n/a (the all-blank defect)"))
    ctx._shell_caps = shell_caps
    verdict = "fail" if f else "pass"
    return verdict, "44 rows, closed tokens, shell cells with owner and cap", f


def rule_conversions(ctx):
    f = []
    if ctx.conversions_text is None:
        return "fail", "registry evidence/conversions.tsv not found", [
            Finding("evidence/conversions.tsv", "the registry is absent")
        ]
    lines = [
        ln
        for ln in ctx.conversions_text.split("\n")
        if ln.strip() and not ln.startswith("#") and not ln.startswith("conversion\t")
    ]
    reg = {}
    for ln in lines:
        parts = ln.split("\t")
        if len(parts) < 3:
            f.append(Finding("evidence/conversions.tsv", "row %r has no conversion/owner/crosses" % ln[:40]))
            continue
        reg[parts[0].strip()] = parts[1].strip()
    for loc, cap in getattr(ctx, "_shell_caps", []):
        if cap not in reg:
            f.append(Finding(loc, "shell capability path %r is not in the registry" % cap))
    for esc in ("Fin.wrap", "relaxed", "dyn", "Int.add_wrapping"):
        if esc not in reg:
            f.append(Finding("evidence/conversions.tsv", "safety escape %r is not registered" % esc))
    verdict = "fail" if f else "pass"
    return verdict, "%d registered conversions; every shell cap and safety escape present" % len(reg), f


def rule_caps(ctx):
    f = []
    if ctx.spec is None:
        return "skip", "spec not found", f
    rows = table_rows(ctx.section("### 8.2"))
    listed = []
    for r in rows:
        if len(r) == 3 and re.match(r"^\d+$", r[0]):
            listed.append((int(r[0]), r[1]))
    sections = []
    for m in re.finditer(r"^### 8\.\d+ `cap (\d+)`: (.+)$", ctx.spec, re.M):
        sections.append((int(m.group(1)), m.group(2).strip()))
    lnums = [n for n, _ in listed]
    snums = [n for n, _ in sections]
    for n in lnums:
        if n not in snums:
            f.append(Finding("§8.2 cap %d" % n, "listed with no cap section"))
    for n in snums:
        if n not in lnums:
            f.append(Finding("§cap %d" % n, "a cap section absent from the list"))
    if len(set(lnums)) != len(lnums):
        f.append(Finding("§8.2", "duplicate list row"))
    verdict = "fail" if f else "pass"
    return verdict, "capability list and cap sections are a bijection (%d)" % len(listed), f


def rule_effects(ctx):
    f = []
    if ctx.spec is None:
        return "skip", "spec not found", f
    rows = table_rows(ctx.section("### 6.10"))
    closed = []
    for r in rows:
        if len(r) >= 6:
            name = r[0].strip("`")
            if re.match(r"^[a-z]+$", name):
                closed.append(name)
    if len(closed) != 9:
        f.append(Finding("§6.10", "effect table carries %d effects, expected 9 (%s)" % (len(closed), closed)))
    used = {}
    for doc, idx, line, items, err, _ in ctx.parsed:
        if items is None:
            continue
        for name, row, tps in LP.fence_defs_with_rows(items):
            for e in row:
                if e in closed or e in tps:
                    continue
                used.setdefault(e, []).append("%s fence %d" % (doc, idx + 1))
    for e in sorted(used):
        f.append(
            Finding(
                used[e][0],
                "effect %r used in a row and absent from the closed set of §6.10" % e,
            )
        )
    verdict = "fail" if f else "pass"
    return verdict, "closed set of %d; every row effect in it" % len(closed), f


def rule_grammar(ctx):
    f = []
    if ctx.syntax is None:
        return "skip", "syntax file not found", f
    ebnf = LP.extract_fences(ctx.syntax, "ebnf")
    if not ebnf:
        return "fail", "no ebnf fence", [Finding("loom-1.0-syntax.md", "the EBNF fence is absent")]
    prods = {}
    undefined = []
    try:
        prods, undefined = LP.parse_ebnf(ebnf[0][2])
    except ValueError as e:
        f.append(Finding("loom-1.0-syntax.md §grammar", "malformed EBNF: %s" % e))
    for name in undefined:
        f.append(Finding("loom-1.0-syntax.md §grammar", "production %r referenced and never defined" % name))
    for p in ("def", "struct", "enum", "class", "instance", "slot", "use"):
        if p not in prods:
            f.append(Finding("loom-1.0-syntax.md §grammar", "declaration production %r missing" % p))
    ok = 0
    for doc, idx, line, items, err, elisions in ctx.parsed:
        if err is not None:
            f.append(Finding("%s fence %d (line %d)" % (doc, idx + 1, err.line), "parse error: %s" % err.msg))
        else:
            ok += 1
    verdict = "fail" if f else "pass"
    return (
        verdict,
        "%d productions; %d/%d loom fences parse; elisions accepted" % (len(prods), ok, len(ctx.parsed)),
        f,
    )


def rule_keywords(ctx):
    f = []
    if ctx.syntax is None:
        return "skip", "syntax file not found", f
    m = re.search(r"^Keywords: `([^`]*)`$", ctx.syntax, re.M)
    if not m:
        return "fail", "no Keywords line", [Finding("loom-1.0-syntax.md", "the Keywords line is absent")]
    words = m.group(1).split()
    if words != sorted(words):
        f.append(Finding("loom-1.0-syntax.md §keywords", "the Keywords line is not sorted"))
    if len(set(words)) != len(words):
        f.append(Finding("loom-1.0-syntax.md §keywords", "a keyword is listed twice"))
    if set(words) != set(LP.KEYWORDS):
        missing = sorted(set(LP.KEYWORDS) - set(words))
        extra = sorted(set(words) - set(LP.KEYWORDS))
        f.append(
            Finding(
                "loom-1.0-syntax.md §keywords",
                "the line and the reference parser disagree (missing: %s; extra: %s)"
                % (",".join(missing) or "none", ",".join(extra) or "none"),
            )
        )
    tokens = set()
    for doc, idx, line, body in ctx.fences:
        try:
            for t in LP.tokenize(body, line):
                tokens.add(t.value)
        except LP.ParseError:
            pass
    for w in words:
        if w not in tokens:
            f.append(Finding("loom-1.0-syntax.md §keywords", "keyword %r is exercised by no loom fence" % w))
    verdict = "fail" if f else "pass"
    return verdict, "%d keywords, sorted, unique, all exercised" % len(words), f


def rule_oneword(ctx):
    f = []
    for doc, text in (("spec", ctx.spec), ("syntax", ctx.syntax)):
        if text is None:
            continue
        for m in re.finditer(r"\btypeclass\b", text):
            ln = text.count("\n", 0, m.start()) + 1
            ctx_window = text[max(0, m.start() - 60): m.end() + 60]
            if "retired name" in ctx_window:
                continue  # the retirement sentence names the word it bans (D-22)
            f.append(
                Finding("loom-1.0-%s.md:%d" % (doc, ln), "the retired word 'typeclass' (D-22)")
            )
    verdict = "fail" if f else "pass"
    return verdict, "the retired name appears only in its own retirement sentence", f


def rule_atomicity(ctx):
    f = []
    if ctx.spec is None:
        return "skip", "spec not found", f
    pinned = "the main image is atomically valid: it is never observed partially evaluated"
    if pinned not in ctx.spec:
        f.append(Finding("loom-1.0-spec.md §3", "the pinned atomicity sentence is absent or altered"))
    verdict = "fail" if f else "pass"
    return verdict, "the pinned sentence appears verbatim", f


def rule_totality(ctx):
    f = []
    for doc, idx, line, items, err, _ in ctx.parsed:
        if items is None:
            continue
        for refusal in LP.check_totality(items):
            f.append(Finding("%s fence %d" % (doc, idx + 1), refusal))
    verdict = "fail" if f else "pass"
    return verdict, "every stage-0 definition conforms to the D-51 discipline", f


RULES = {
    "anchors": rule_anchors,
    "atomicity": rule_atomicity,
    "caps": rule_caps,
    "conversions": rule_conversions,
    "decisions": rule_decisions,
    "effects": rule_effects,
    "grammar": rule_grammar,
    "keywords": rule_keywords,
    "lattice": rule_lattice,
    "naming": rule_naming,
    "oneword": rule_oneword,
    "sections": rule_sections,
    "status": rule_status,
    "tiers": rule_tiers,
    "totality": rule_totality,
    "touchpoints": rule_touchpoints,
}


def run_rules(root, decisions=None, conversions=None, rules=None):
    """Returns a deterministic, ordered list of result dicts."""
    ctx = Ctx(root, decisions=decisions, conversions=conversions)
    # touchpoints collects the shell capability paths that conversions reads,
    # so it must run first; alphabetical order would leave that check vacuous
    order = [r for r in sorted(RULES) if r != "conversions"]
    order.insert(order.index("touchpoints") + 1, "conversions")
    results = []
    for name in order:
        verdict, detail, findings = RULES[name](ctx)
        findings = sorted(findings, key=lambda x: (x.location, x.detail))
        results.append(
            {
                "rule": name,
                "verdict": verdict,
                "detail": detail,
                "findings": [{"location": x.location, "detail": x.detail} for x in findings],
            }
        )
    return results


def render_text(results, root):
    lines = ["loom-lint 1.0 (validated gate set)", "root: %s" % root]
    p = f_ = s = 0
    for r in results:
        lines.append(
            "rule=%s verdict=%s detail=\"%s\"" % (r["rule"], r["verdict"].upper(), r["detail"])
        )
        for fd in r["findings"]:
            lines.append("    %s  %s" % (fd["location"], fd["detail"]))
        if r["verdict"] == "pass":
            p += 1
        elif r["verdict"] == "fail":
            f_ += 1
        else:
            s += 1
    lines.append("summary: rules=%d pass=%d fail=%d skip=%d" % (len(results), p, f_, s))
    lines.append("exit %d" % (1 if f_ else 0))
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="the validated Loom 1.0 gate set")
    ap.add_argument("--root", default=str(PROJECT))
    ap.add_argument("--decisions", default=None)
    ap.add_argument("--conversions", default=None)
    ap.add_argument("--rule", action="append", default=None, help="run only these rules")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    names = args.rule if args.rule else None
    if names:
        for n in names:
            if n not in RULES:
                print("unknown rule: %s (rules: %s)" % (n, ", ".join(sorted(RULES))))
                return 2
    results = run_rules(args.root, args.decisions, args.conversions, names)
    # note: run_rules runs all rules; filter for output when --rule given
    if names:
        results = [r for r in results if r["rule"] in set(names)]
    if args.json:
        print(json.dumps({"root": args.root, "rules": results}, indent=1, sort_keys=False))
    else:
        sys.stdout.write(render_text(results, args.root))
    fails = sum(1 for r in results if r["verdict"] == "fail")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
