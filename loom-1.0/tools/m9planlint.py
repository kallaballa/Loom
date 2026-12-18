#!/usr/bin/env python3
"""m9planlint: the gate set for the Loom 1.1 M9 implementation plan.

Six rules over the M9 plan document, the micro-goal register, the model,
the corpus, the 1.1 plan, the obligation ledger and the decision log,
each with a committed red observation (tools/m9plan_mutations.py, observed
by tools/m9plan_falsify.py into evidence/plan/m9-falsifiers.txt).
Deterministic: findings are sorted, no clock, no randomness; two runs
produce byte-identical output.

Rules (alphabetical):
  m9_anchors     every OBS-n, D-n, MG-n and exit:word the M9 plan cites
                 resolves; the five discharged OBS ids (the ledger's
                 registry of record, D-60) and the three exit clauses are
                 each named in the document; the milestone table's M9 cell
                 and the ledger agree exactly; every corpus law of the
                 mirror's expectation map is named in the document (the
                 law pin, F-M6-5 inherited).
  m9_goals       the micro-goal register is well-formed: unique contiguous
                 MG-001.., eight columns, closed locator vocabularies,
                 a valid state token, existing test files.
  m9_ordering    every red and green locator resolves, state-blind:
                 corpus reds to committed inputs and their REFUSED lines;
                 mutation reds to committed mutations and their
                 RED-OBSERVED lines; goal-red/goal-green to predicates and
                 their observation lines; every goal carries at least one
                 red and one green.
  m9_scope       discharges are closed-world (M9's five OBS ids and three
                 exit clauses), every commitment is discharged, every goal
                 discharges one, every pinned file that is not the
                 validator's own is reached by some goal's locators, and
                 the plan's own 5-table is pinned to the register, row
                 for row and cell for cell (F-M7-5's discharge pin,
                 inherited).
  m9_witness     the live audit: a fresh m9goals run reproduces the
                 committed goal evidence and every state matches its live
                 predicate in both directions; the register obeys the
                 red-to-green protocol; green goals carry exactly one
                 committed falsifier and red goals none; the committed
                 falsifier evidence is red-observed for exactly six rule
                 mutations plus every green goal, each observation surgical
                 (locality=EXACT); a fresh corpus run refuses all five
                 inputs under their pinned laws; a fresh dump run
                 reproduces the committed rendering of the model; the
                 mirror verifies the model against the spec, the plan pins
                 and the ledger's M9 artifact rows; every file pinned by
                 the m9 manifest verifies live (sha256); every
                 committed-evidence read is hoisted above the first fresh
                 run (the F-M4-3 discipline inherited from birth); the
                 committed drill record holds the ten named scenarios in
                 their expected shape; and the M1 through M7 plans'
                 committed evidence still holds.
  m9_mutations   tools/m9plan_mutations.py carries exactly one committed
                 mutation per rule of this gate set.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
PROJECT = TOOLS.parent

M9PLAN = "loom-1.1-M9-plan.md"
GOALS = "evidence/plan/m9-microgoals.tsv"
PLAN = "loom-1.1-plan.md"
LEDGER = "evidence/plan/obligations.tsv"
DECISIONS = "loom-1.0-decisions.md"

MG_RE = re.compile(r"^MG-\d{3}$")
EXIT_CLAUSES = {
    "exit:threebuilds",
    "exit:atomicity",
    "exit:assumptions",
}
RED_RE = re.compile(
    r"^(?:mutation-m9|mutation-goal):[a-z0-9_-]+$"
    r"|^corpus:\S+\.tsv$"
    r"|^goal-red:MG-\d{3}$"
)
GREEN_RE = re.compile(
    r"^(?:rule-m9|rule-plan|rule-m2|rule-m3|rule-m4|rule-m5|rule-m6|rule-m7):[a-z0-9_]+$"
    r"|^goal-green:MG-\d{3}$"
    r"|(?:tool|evidence):\S+$"
)
DISCHARGE_RE = re.compile(r"^(?:OBS-\d{3}|exit:[a-z0-9-]+)$")
STATE_RE = re.compile(r"^(?:red|green)$")

VALIDATOR_SET = {
    "tools/m9planlint.py",
    "tools/m9drill.py",
    "tools/m9plan_mutations.py",
    "tools/m9plan_falsify.py",
    "tools/m9plan_determinism.py",
    "validation/m9_independent_check.py",
    "evidence/plan/m9-gate-all.txt",
    "evidence/plan/m9-falsifiers.txt",
    "evidence/plan/m9-drill.txt",
}

DRILL_SCENARIOS = [
    ("d01-correct-flip", "PASS"),
    ("d02-green-without-falsifier", "RED-EXPECTED"),
    ("d03-green-keeping-goal-red", "RED-EXPECTED"),
    ("d04-red-with-premature-falsifier", "RED-EXPECTED"),
    ("d05-red-without-goal-red", "RED-EXPECTED"),
    ("d06-green-without-goal-green", "RED-EXPECTED"),
    ("d07-stale-goal-evidence", "RED-EXPECTED"),
    ("d08-silent-green", "RED-EXPECTED"),
    ("d09-tampered-goal-evidence", "RED-EXPECTED"),
    ("d10-tampered-corpus-evidence", "RED-EXPECTED"),
]


class Finding:
    __slots__ = ("location", "detail")

    def __init__(self, location, detail):
        self.location = location
        self.detail = detail

    def line(self):
        return "    %s  %s" % (self.location, self.detail)


def load_module(root, rel):
    path = Path(root) / rel
    if not path.exists():
        return None
    spec = importlib.util.spec_from_file_location(rel.replace("/", "_"), path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Ctx:
    def __init__(self, root):
        self.root = Path(root)
        self.m9plan = self._read(M9PLAN)
        self.goals_text = self._read(GOALS)
        self.plan = self._read(PLAN)
        self.ledger_text = self._read(LEDGER)
        self.decisions = self._read(DECISIONS)
        self._rows = None
        self._ledger_ids = None
        self._ledger_m9 = None
        self._table_m9 = None
        self._m9_manifest = None
        self._plan_manifest = None
        self._planlint = None
        self._m2planlint = None
        self._m3planlint = None
        self._m4planlint = None
        self._m5planlint = None
        self._m6planlint = None
        self._m7planlint = None
        self._m9goals = None

    def _read(self, rel):
        p = self.root / rel
        return p.read_text(encoding="utf-8") if p.exists() else None

    def exists(self, rel):
        return (self.root / rel).exists()

    @property
    def rows(self):
        if self._rows is None:
            self._rows = []
            if self.goals_text:
                for i, line in enumerate(self.goals_text.splitlines()):
                    if i == 0 or not line.strip():
                        continue
                    self._rows.append((i + 1, line.split("\t")))
        return self._rows

    @property
    def ledger_ids(self):
        if self._ledger_ids is None:
            ids = set()
            if self.ledger_text:
                for line in self.ledger_text.splitlines()[1:]:
                    if line.strip():
                        ids.add(line.split("\t")[0])
            self._ledger_ids = ids
        return self._ledger_ids

    @property
    def ledger_m9(self):
        """M9's discharges, from the registry of record (D-60): the ledger
        rows whose milestone column is M9."""
        if self._ledger_m9 is None:
            ids = []
            if self.ledger_text:
                for line in self.ledger_text.splitlines()[1:]:
                    if line.strip():
                        cols = line.split("\t")
                        if len(cols) == 7 and cols[5] == "M9":
                            ids.append(cols[0])
            self._ledger_m9 = sorted(ids)
        return self._ledger_m9

    @property
    def table_m9(self):
        """The ids the 1.1 plan's milestone table names in its M9 row,
        expanded from the cell's shorthand, including en-dash ranges."""
        if self._table_m9 is None:
            ids = []
            if self.plan:
                for line in self.plan.splitlines():
                    if not re.match(r"^\|\s*`M9`\s*\|", line):
                        continue
                    cell = line.split("|")[3]
                    for tok in re.split(r"[,\s]+", cell):
                        tok = tok.strip(",`")
                        m = re.match(r"^OBS-(\d{3})$", tok)
                        if m:
                            ids.append(tok)
                            continue
                        m = re.match(r"^OBS-(\d{3})\s*[\u2013-]\s*(\d{3})$", tok)
                        if m:
                            ids.extend("OBS-%03d" % n for n in range(int(m.group(1)), int(m.group(2)) + 1))
                            continue
                        m = re.match(r"^(\d{3})\s*[\u2013-]\s*(\d{3})$", tok)
                        if m:
                            ids.extend("OBS-%03d" % n for n in range(int(m.group(1)), int(m.group(2)) + 1))
                            continue
                        m = re.match(r"^\d{3}$", tok)
                        if m:
                            ids.append("OBS-" + tok)
            self._table_m9 = sorted(set(ids))
        return self._table_m9

    @property
    def m9_manifest(self):
        """(relpath -> verified?) for every entry of the m9 manifest."""
        if self._m9_manifest is None:
            entries = []
            text = self._read("evidence/plan/m9-manifest.txt")
            if text:
                for line in text.splitlines():
                    if "  " in line:
                        digest, rel = line.split("  ", 1)
                        p = self.root / rel
                        ok = p.exists() and hashlib.sha256(p.read_bytes()).hexdigest() == digest
                        entries.append((rel, ok))
            self._m9_manifest = entries
        return self._m9_manifest

    @property
    def plan_manifest(self):
        """(relpath -> verified?) for every entry of the parent plan manifest.
        Green evidence integrity is checked against the parent set only, as
        the M2 through M7 gate sets did: this plan's own documents are gate
        inputs, and their integrity is the determinism harness's and the
        independent check's office."""
        if self._plan_manifest is None:
            entries = []
            text = self._read("evidence/plan/manifest.txt")
            if text:
                for line in text.splitlines():
                    if "  " in line:
                        digest, rel = line.split("  ", 1)
                        p = self.root / rel
                        ok = p.exists() and hashlib.sha256(p.read_bytes()).hexdigest() == digest
                        entries.append((rel, ok))
            self._plan_manifest = entries
        return self._plan_manifest

    @property
    def planlint(self):
        if self._planlint is None:
            self._planlint = load_module(self.root, "tools/planlint.py")
        return self._planlint

    @property
    def m2planlint(self):
        if self._m2planlint is None:
            self._m2planlint = load_module(self.root, "tools/m2planlint.py")
        return self._m2planlint

    @property
    def m3planlint(self):
        if self._m3planlint is None:
            self._m3planlint = load_module(self.root, "tools/m3planlint.py")
        return self._m3planlint

    @property
    def m4planlint(self):
        if self._m4planlint is None:
            self._m4planlint = load_module(self.root, "tools/m4planlint.py")
        return self._m4planlint

    @property
    def m5planlint(self):
        if self._m5planlint is None:
            self._m5planlint = load_module(self.root, "tools/m5planlint.py")
        return self._m5planlint

    @property
    def m6planlint(self):
        if self._m6planlint is None:
            self._m6planlint = load_module(self.root, "tools/m6planlint.py")
        return self._m6planlint

    @property
    def m7planlint(self):
        if self._m7planlint is None:
            self._m7planlint = load_module(self.root, "tools/m7planlint.py")
        return self._m7planlint

    @property
    def m9goals(self):
        if self._m9goals is None:
            self._m9goals = load_module(self.root, "tools/m9goals.py")
        return self._m9goals


def rule_m9_anchors(ctx):
    f = []
    if ctx.m9plan is None:
        return "fail", "the M9 plan document is missing", [Finding(M9PLAN, "missing")]
    if ctx.decisions is None:
        f.append(Finding(DECISIONS, "the decision log is missing"))
    logged = set()
    if ctx.decisions:
        logged = {int(m.group(1)) for m in re.finditer(r"^## D-(\d+):", ctx.decisions, re.M)}
    doc = ctx.m9plan
    for m in re.finditer(r"OBS-(\d{3})", doc):
        oid = "OBS-" + m.group(1)
        if oid not in ctx.ledger_ids:
            f.append(Finding(M9PLAN, "anchor %s resolves to no ledger row" % oid))
    for m in re.finditer(r"(?<![\w-])D-(\d+)(?![\w-])", doc):
        if int(m.group(1)) not in logged:
            f.append(Finding(M9PLAN, "anchor D-%s resolves to no decision entry" % m.group(1)))
    goal_ids = {cols[0] for _lineno, cols in ctx.rows if cols and MG_RE.match(cols[0])}
    for m in re.finditer(r"MG-(\d{3})", doc):
        gid = "MG-" + m.group(1)
        if gid not in goal_ids:
            f.append(Finding(M9PLAN, "anchor %s resolves to no register row" % gid))
    for m in re.finditer(r"exit:([a-z0-9-]+)", doc):
        if "exit:" + m.group(1) not in EXIT_CLAUSES:
            f.append(Finding(M9PLAN, "exit clause 'exit:%s' is not one of the three" % m.group(1)))
    for oid in ctx.ledger_m9:
        if oid not in doc:
            f.append(Finding(M9PLAN, "discharged id %s is not named in the document" % oid))
    for clause in sorted(EXIT_CLAUSES):
        if clause not in doc:
            f.append(Finding(M9PLAN, "exit clause %s is not named in the document" % clause))
    for gid in sorted(goal_ids):
        if gid not in doc:
            f.append(Finding(M9PLAN, "micro-goal %s is not named in the document" % gid))
    # The law pin (F-M6-5's repair, inherited): the corpus law vocabulary
    # is pinned between the mirror's expectation map and this document's own
    # words — a law the mirror expects that the plan does not name (or a
    # silent rename on either side) reddens this rule surgically.
    m9model = load_module(ctx.root, "tools/m9model.py")
    if m9model is None:
        f.append(Finding("tools/m9model.py", "the mirror checker is missing (the corpus-law pin has no object)"))
    else:
        for law in sorted(set(v[0] for v in m9model.CORPUS_EXPECTATIONS.values())):
            if law not in doc:
                f.append(
                    Finding(
                        M9PLAN,
                        "corpus law %r is not named in the document (the mirror/plan law pin)" % law,
                    )
                )
    divergence = sorted(set(ctx.ledger_m9) ^ set(ctx.table_m9))
    if divergence:
        f.append(
            Finding(
                PLAN,
                "the ledger's M9 rows and the milestone table diverge by %r, expected no divergence"
                % divergence,
            )
        )
    verdict = "fail" if f else "pass"
    return (
        verdict,
        "%d obligations, %d micro-goals, 3 exit clauses; all anchors resolve; the divergence pinned empty; %d corpus laws pinned to the mirror"
        % (len(ctx.ledger_m9), len(goal_ids), len(set(v[0] for v in m9model.CORPUS_EXPECTATIONS.values())) if m9model else 0),
        f,
    )


def _plan_mg_table_discharges(doc):
    """The discharge sets of the plan's own micro-goal table (5), one per
    MG row: the commitments the document states must be the commitments
    the register records (F-M7-5's pin, inherited)."""
    rows = {}
    for line in doc.splitlines():
        m = re.match(r"^\|\s*`(MG-\d{3})`\s*\|", line)
        if not m:
            continue
        gid = m.group(1)
        cells = [c for c in line.split("|")[1:-1]]
        if len(cells) < 4:
            continue
        toks = set(re.findall(r"OBS-\d{3}|exit:[a-z0-9-]+", cells[3].replace("`", "")))
        rows[gid] = toks
    return rows


def rule_m9_goals(ctx):
    f = []
    if ctx.goals_text is None:
        return "fail", "the micro-goal register is missing", [Finding(GOALS, "missing")]
    for lineno, cols in ctx.rows:
        loc = "%s:%d" % (GOALS, lineno)
        if len(cols) != 8:
            f.append(Finding(loc, "expected 8 tab-separated columns, found %d" % len(cols)))
            continue
        gid, red, green, discharges, test, artifact, state, _note = cols
        if not MG_RE.match(gid):
            f.append(Finding(loc, "id '%s' is not MG-nnn" % gid))
        for loc_ in red.split():
            if not RED_RE.match(loc_):
                f.append(Finding(loc, "red locator '%s' matches no vocabulary" % loc_))
        for loc_ in green.split():
            if not GREEN_RE.match(loc_):
                f.append(Finding(loc, "green locator '%s' matches no vocabulary" % loc_))
        for tok in discharges.split():
            if not DISCHARGE_RE.match(tok):
                f.append(Finding(loc, "discharge token '%s' is malformed" % tok))
        if not STATE_RE.match(state):
            f.append(Finding(loc, "state '%s' is neither red nor green" % state))
        m = re.match(r"^(?:test:)?(\S+)::(\w+)::(\w+)$", test)
        if not m:
            f.append(Finding(loc, "test locator '%s' is malformed" % test))
        else:
            path = ctx.root / m.group(1)
            if not path.exists():
                f.append(Finding(loc, "test file %s does not exist" % m.group(1)))
            elif m.group(3) not in path.read_text(encoding="utf-8"):
                f.append(Finding(loc, "test method %s does not exist" % m.group(3)))
        if artifact.startswith("/") or ".." in artifact or not artifact:
            f.append(Finding(loc, "artifact '%s' is not a repository-relative path" % artifact))
    nums = sorted(int(cols[0][3:]) for _lineno, cols in ctx.rows if cols and MG_RE.match(cols[0]))
    if nums != list(range(1, len(nums) + 1)):
        f.append(
            Finding(
                GOALS,
                "ids are not contiguous MG-001..MG-%03d (found %d rows)" % (len(nums), len(nums)),
            )
        )
    verdict = "fail" if f else "pass"
    return verdict, "%d micro-goal rows well-formed, ids contiguous" % len(ctx.rows), f


def _lines(ctx, rel):
    text = ctx._read(rel)
    return text.splitlines() if text else []


def rule_m9_ordering(ctx):
    f = []
    plan_mut = load_module(ctx.root, "tools/m9plan_mutations.py")
    goal_mut = load_module(ctx.root, "tools/m9goal_mutations.py")
    falsifiers = _lines(ctx, "evidence/plan/m9-falsifiers.txt")
    corpus_ev = _lines(ctx, "evidence/plan/m9-corpus.txt")
    goals_ev = _lines(ctx, "evidence/plan/m9-goals.txt")
    if plan_mut is None:
        f.append(Finding("tools/m9plan_mutations.py", "the m9 mutation module is missing"))
    if goal_mut is None:
        f.append(Finding("tools/m9goal_mutations.py", "the goal falsifier module is missing"))
    mut_rules = [m[0] for m in (plan_mut.MUTATIONS if plan_mut else [])]
    goal_ids = [m[1] for m in (goal_mut.GOAL_MUTATIONS if goal_mut else [])]
    if plan_mut and len(set(mut_rules)) != len(mut_rules):
        f.append(Finding("tools/m9plan_mutations.py", "the m9 mutation module carries duplicate rules"))
    for lineno, cols in ctx.rows:
        if len(cols) != 8:
            continue
        loc = "%s:%d" % (GOALS, lineno)
        gid, red, green = cols[0], cols[1], cols[2]
        if not red.strip():
            f.append(Finding(loc, "%s carries no red observation" % gid))
        if not green.strip():
            f.append(Finding(loc, "%s carries no green witness" % gid))
        for loc_ in red.split():
            if loc_.startswith("corpus:"):
                rel = loc_[len("corpus:"):]
                name = rel.rsplit("/", 1)[-1]
                if not ctx.exists(rel):
                    f.append(Finding(loc, "%s: corpus input %s does not exist" % (gid, rel)))
                elif not any(
                    l.startswith("corpus=%s " % name) and "REFUSED" in l for l in corpus_ev
                ):
                    f.append(
                        Finding(
                            loc,
                            "%s: corpus input %s has no REFUSED line in the committed corpus evidence"
                            % (gid, name),
                        )
                    )
            elif loc_.startswith("mutation-m9:"):
                rule = loc_.split(":")[1]
                if rule not in mut_rules:
                    f.append(Finding(loc, "%s: red %s names no committed mutation" % (gid, loc_)))
                elif not any(
                    ("rule=%s " % rule) in l and "RED-OBSERVED" in l for l in falsifiers
                ):
                    f.append(
                        Finding(
                            loc,
                            "%s: red %s has no RED-OBSERVED line in the committed falsifier evidence" % (gid, loc_),
                        )
                    )
            elif loc_.startswith("mutation-goal:"):
                mid = loc_.split(":")[1]
                mg = re.match(r"^m9-mg-(\d+)-", mid)
                gid_ref = "MG-%03d" % int(mg.group(1)) if mg else None
                if not any(m[0] == mid for m in (goal_mut.GOAL_MUTATIONS if goal_mut else [])):
                    f.append(Finding(loc, "%s: goal falsifier %s is not committed" % (gid, mid)))
                elif gid_ref is None or not any(
                    ("goal=%s " % gid_ref) in l and "RED-OBSERVED" in l for l in falsifiers
                ):
                    f.append(
                        Finding(
                            loc,
                            "%s: goal falsifier %s has no RED-OBSERVED line in the committed falsifier evidence" % (gid, loc_),
                        )
                    )
            elif loc_.startswith("goal-red:"):
                gid_ref = loc_.split(":")[1]
                if ctx.m9goals is None or gid_ref not in ctx.m9goals.PREDICATES:
                    f.append(Finding(loc, "%s: red %s names no predicate of tools/m9goals.py" % (gid, loc_)))
                elif not any(
                    l.startswith("%s state=" % gid_ref) and "RED-OBSERVED" in l for l in goals_ev
                ):
                    f.append(
                        Finding(
                            loc,
                            "%s: red %s has no RED-OBSERVED line in the committed goal evidence" % (gid, loc_),
                        )
                    )
        for loc_ in green.split():
            if loc_.startswith("goal-green:"):
                gid_ref = loc_.split(":")[1]
                if ctx.m9goals is None or gid_ref not in ctx.m9goals.PREDICATES:
                    f.append(Finding(loc, "%s: green %s names no predicate of tools/m9goals.py" % (gid, loc_)))
                elif cols[6] == "green" and not any(
                    l.startswith("%s state=" % gid_ref) and "GREEN-OBSERVED" in l for l in goals_ev
                ):
                    f.append(
                        Finding(
                            loc,
                            "%s: green %s has no GREEN-OBSERVED line in the committed goal evidence" % (gid, loc_),
                        )
                    )
            elif loc_.startswith("rule-m9:"):
                if loc_.split(":")[1] not in RULES:
                    f.append(Finding(loc, "%s: green %s names no m9planlint rule" % (gid, loc_)))
            elif loc_.startswith("rule-plan:"):
                if ctx.planlint is None or loc_.split(":")[1] not in ctx.planlint.RULES:
                    f.append(Finding(loc, "%s: green %s names no planlint rule" % (gid, loc_)))
            elif loc_.startswith("rule-m2:"):
                if ctx.m2planlint is None or loc_.split(":")[1] not in ctx.m2planlint.RULES:
                    f.append(Finding(loc, "%s: green %s names no m2planlint rule" % (gid, loc_)))
            elif loc_.startswith("rule-m3:"):
                if ctx.m3planlint is None or loc_.split(":")[1] not in ctx.m3planlint.RULES:
                    f.append(Finding(loc, "%s: green %s names no m3planlint rule" % (gid, loc_)))
            elif loc_.startswith("rule-m4:"):
                if ctx.m4planlint is None or loc_.split(":")[1] not in ctx.m4planlint.RULES:
                    f.append(Finding(loc, "%s: green %s names no m4planlint rule" % (gid, loc_)))
            elif loc_.startswith("rule-m5:"):
                if ctx.m5planlint is None or loc_.split(":")[1] not in ctx.m5planlint.RULES:
                    f.append(Finding(loc, "%s: green %s names no m5planlint rule" % (gid, loc_)))
            elif loc_.startswith("rule-m6:"):
                if ctx.m6planlint is None or loc_.split(":")[1] not in ctx.m6planlint.RULES:
                    f.append(Finding(loc, "%s: green %s names no m6planlint rule" % (gid, loc_)))
            elif loc_.startswith("rule-m7:"):
                if ctx.m7planlint is None or loc_.split(":")[1] not in ctx.m7planlint.RULES:
                    f.append(Finding(loc, "%s: green %s names no m7planlint rule" % (gid, loc_)))
            elif loc_.startswith(("tool:", "evidence:")):
                rel = loc_.split(":", 1)[1]
                if not ctx.exists(rel):
                    f.append(Finding(loc, "%s: green path %s does not exist" % (gid, rel)))
                else:
                    pinned = {rel_: ok for rel_, ok in ctx.plan_manifest}
                    if rel in pinned and not pinned[rel]:
                        f.append(
                            Finding(
                                loc,
                                "%s: green evidence %s is pinned but does not verify" % (gid, rel),
                            )
                        )
    verdict = "fail" if f else "pass"
    return verdict, "every red and green locator resolves; reds are committed evidence", f


def rule_m9_scope(ctx):
    f = []
    allowed = set(ctx.ledger_m9) | EXIT_CLAUSES
    discharged = set()
    for lineno, cols in ctx.rows:
        if len(cols) != 8:
            continue
        loc = "%s:%d" % (GOALS, lineno)
        toks = cols[3].split()
        if not toks:
            f.append(Finding(loc, "%s discharges nothing" % cols[0]))
        for tok in toks:
            if tok not in allowed:
                f.append(Finding(loc, "discharge '%s' is outside M9's commitments" % tok))
            discharged.add(tok)
    for tok in sorted(allowed):
        if tok not in discharged:
            f.append(Finding(GOALS, "commitment %s is discharged by no micro-goal" % tok))
    # F-M7-5's repair, inherited: the plan's own 5-table is pinned to the
    # register, cell for cell.
    if ctx.m9plan is None:
        f.append(Finding(M9PLAN, "the M9 plan document is missing (the 5-table discharge pin has no object)"))
    else:
        table_rows = _plan_mg_table_discharges(ctx.m9plan)
        register_discharges = {
            cols[0]: set(cols[3].split())
            for _lineno, cols in ctx.rows
            if len(cols) == 8 and MG_RE.match(cols[0])
        }
        for gid in sorted(set(table_rows) - set(register_discharges)):
            f.append(Finding(M9PLAN, "the 5-table names %s, which is no register row" % gid))
        for gid in sorted(set(register_discharges) - set(table_rows)):
            f.append(Finding(M9PLAN, "register row %s has no 5-table row (the discharge pin)" % gid))
        for gid in sorted(set(register_discharges) & set(table_rows)):
            if table_rows[gid] != register_discharges[gid]:
                f.append(
                    Finding(
                        M9PLAN,
                        "%s's 5-table discharges %r and its register discharges %r disagree (the discharge pin)"
                        % (gid, sorted(table_rows[gid]), sorted(register_discharges[gid])),
                    )
                )

    def locator_path(loc_):
        if loc_.startswith(("tool:", "evidence:")):
            return loc_.split(":", 1)[1]
        if loc_.startswith("corpus:"):
            return loc_[len("corpus:"):]
        if loc_.startswith("test:"):
            loc_ = loc_[len("test:"):]
        if "::" in loc_:
            return loc_.split("::")[0]
        if loc_.startswith("mutation-goal:"):
            return "tools/m9goal_mutations.py"
        if loc_.startswith(("goal-red:", "goal-green:")):
            return "tools/m9goals.py"
        if loc_.startswith("rule-m9:"):
            return "tools/m9planlint.py"
        return None

    reached = set()
    for cols in [c for _l, c in ctx.rows if len(c) == 8]:
        for cell in (cols[1], cols[2]):
            for loc_ in cell.split():
                rel = locator_path(loc_)
                if rel:
                    reached.add(rel)
        reached.add(cols[4].split("::")[0] if "::" in cols[4] else cols[4])
        reached.add(cols[5])
    for rel, _ok in ctx.m9_manifest:
        if rel in VALIDATOR_SET:
            continue
        if rel not in reached:
            f.append(Finding(GOALS, "pinned artifact %s is reached by no micro-goal locator" % rel))
    verdict = "fail" if f else "pass"
    return (
        verdict,
        "%d commitments discharged, %d pinned files reached"
        % (len(allowed), len(ctx.m9_manifest)),
        f,
    )


def _rootless(text):
    return re.sub(r"^root: .*$", "root: <root>", text, flags=re.M)


def _fresh(ctx, args):
    p = subprocess.run(
        [sys.executable] + args, cwd=str(ctx.root), capture_output=True, text=True
    )
    return p.returncode, p.stdout


def _hash_ok(ctx, rel, count):
    text = ctx._read(rel)
    if text is None:
        return False
    lines = [l for l in text.splitlines() if l.strip()]
    if len(lines) != count:
        return False
    for line in lines:
        digest, path = line.split("  ", 1)
        p = ctx.root / path
        if not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest() != digest:
            return False
    return True


def _green_rows(ctx, rel):
    text = ctx._read(rel)
    n = 0
    if text:
        for i, line in enumerate(text.splitlines()):
            if i == 0 or not line.strip():
                continue
            cols = line.split("\t")
            if len(cols) == 8 and cols[6] == "green":
                n += 1
    return n


def rule_m9_witness(ctx):
    f = []

    # The F-M4-3 discipline, inherited from birth: every committed-evidence
    # read happens before the first fresh run, so no reproduction
    # comparison can be vacuous in any register state.
    committed_goals = ctx._read("evidence/plan/m9-goals.txt")
    committed_corpus = ctx._read("evidence/plan/m9-corpus.txt")
    committed_falsifiers = ctx._read("evidence/plan/m9-falsifiers.txt")
    falsifiers = _lines(ctx, "evidence/plan/m9-falsifiers.txt")
    committed_dump = ctx._read("evidence/plan/m9-dump.txt")
    committed_drill = ctx._read("evidence/plan/m9-drill.txt")

    committed = committed_goals
    rc, out = _fresh(ctx, ["tools/m9goals.py", str(ctx.root)])
    if committed is None:
        f.append(Finding("evidence/plan/m9-goals.txt", "the committed goal evidence is missing"))
    elif _rootless(committed) != _rootless(out):
        f.append(
            Finding(
                "evidence/plan/m9-goals.txt",
                "the committed goal evidence is not reproduced by a fresh m9goals run",
            )
        )
    if "state_mismatches=0" not in out:
        f.append(Finding("tools/m9goals.py", "the live observation disagrees with the register's state column"))

    committed = committed_corpus
    rc, out = _fresh(ctx, ["tools/m9model.py", "--corpus", "--root", str(ctx.root)])
    if rc != 0 or "refused=5 accepted=0" not in out:
        f.append(Finding("tools/m9model.py", "the corpus run does not refuse all five inputs (exit %d)" % rc))
    elif committed is not None and committed != out:
        f.append(Finding("evidence/plan/m9-corpus.txt", "the committed corpus evidence is not reproduced"))

    rc, _out = _fresh(ctx, ["tools/m9model.py", "--gate", "--root", str(ctx.root)])
    if rc != 0:
        f.append(Finding("tools/m9model.py", "the mirror checker does not verify the committed model (exit %d)" % rc))

    rc, _out = _fresh(ctx, ["tools/axiomlint.py", "--selftest"])
    if rc != 0:
        f.append(Finding("tools/axiomlint.py", "the axiom gate does not refuse the committed fixture (exit %d)" % rc))

    goal_mut = load_module(ctx.root, "tools/m9goal_mutations.py")
    goal_ids = [m[1] for m in (goal_mut.GOAL_MUTATIONS if goal_mut else [])]
    for lineno, cols in ctx.rows:
        if len(cols) != 8:
            continue
        loc = "%s:%d" % (GOALS, lineno)
        gid, red, green, state = cols[0], cols[1], cols[2], cols[6]
        if state == "red":
            if ("goal-red:%s" % gid) not in red.split():
                f.append(Finding(loc, "%s is red but carries no goal-red locator (the TDD red)" % gid))
            if gid in goal_ids:
                f.append(Finding(loc, "%s is red but already carries a goal falsifier" % gid))
        elif state == "green":
            if ("goal-red:%s" % gid) in red.split():
                f.append(Finding(loc, "%s is green but still carries a goal-red locator" % gid))
            if ("goal-green:%s" % gid) not in green.split():
                f.append(Finding(loc, "%s is green but carries no goal-green locator" % gid))
            if gid not in goal_ids:
                f.append(Finding(loc, "%s is green but carries no committed goal falsifier" % gid))
            elif not any(("goal=%s " % gid) in l and "RED-OBSERVED" in l for l in falsifiers):
                f.append(Finding(loc, "%s's goal falsifier has no RED-OBSERVED line in the committed evidence" % gid))
            if not ctx.exists(cols[5]):
                f.append(Finding(loc, "%s is green but its artifact %s does not exist" % (gid, cols[5])))

    green_rows = [cols for cols in (_c for _l, _c in ctx.rows) if len(cols) == 8 and cols[6] == "green"]
    expected_red = 6 + len(green_rows)
    expected_line = (
        "summary: mutations=%d red_observed=%d not_observed=0 locality_exact=%d locality_violations=0"
        % (expected_red, expected_red, expected_red)
    )
    committed = committed_falsifiers
    if committed is None:
        f.append(Finding("evidence/plan/m9-falsifiers.txt", "the committed falsifier evidence is missing"))
    elif expected_line not in committed:
        f.append(
            Finding(
                "evidence/plan/m9-falsifiers.txt",
                "the committed falsifier evidence is not %d/%d red and surgical (6 rule mutations + %d green goals)"
                % (expected_red, expected_red, len(green_rows)),
            )
        )
    elif committed:
        for line in committed.splitlines():
            if "RED-OBSERVED" in line and "locality=EXACT" not in line:
                f.append(
                    Finding(
                        "evidence/plan/m9-falsifiers.txt",
                        "a red observation is not surgical (locality=EXACT missing): %s"
                        % line.split(" verdict=")[0],
                    )
                )

    committed = committed_dump
    rc, out = _fresh(ctx, ["tools/m9model.py", "--dump", "--root", str(ctx.root)])
    if committed is None:
        f.append(Finding("evidence/plan/m9-dump.txt", "the committed dump rendering is missing"))
    elif rc != 0 or committed != out:
        f.append(
            Finding(
                "evidence/plan/m9-dump.txt",
                "the committed dump rendering is not reproduced by a fresh m9model --dump run",
            )
        )

    for rel, ok in ctx.m9_manifest:
        if not ok:
            f.append(
                Finding(
                    "evidence/plan/m9-manifest.txt",
                    "the pinned file %s does not verify (sha256)" % rel,
                )
            )

    committed = committed_drill
    if committed is None:
        f.append(Finding("evidence/plan/m9-drill.txt", "the committed drill record is missing"))
    else:
        for did, expect in DRILL_SCENARIOS:
            line = next((l for l in committed.splitlines() if l.startswith("drill=%s " % did)), None)
            if line is None:
                f.append(Finding("evidence/plan/m9-drill.txt", "the drill scenario %s has no record line" % did))
            elif expect == "PASS" and "result=PASS red_rules=0" not in line:
                f.append(Finding("evidence/plan/m9-drill.txt", "the %s line does not record a green acceptance" % did))
            elif expect == "RED-EXPECTED" and ("result=RED-EXPECTED" not in line or "m9_witness" not in line):
                f.append(Finding("evidence/plan/m9-drill.txt", "the %s line does not record a witness refusal" % did))
        if "summary: drills=10 pass=10 fail=0" not in committed:
            f.append(Finding("evidence/plan/m9-drill.txt", "the committed drill record is not 10/10"))

    # F-M9-5's repair: the sibling manifests are verified entry-by-entry,
    # never by hardcoded count — the M2 implementation's manifest growth
    # (28 to 35 entries) reddened the M3..M7 witnesses' stale counts on
    # exactly this failure mode, and a count pin is transition state, not
    # evidence (the F-M6-6 discipline, applied to every sibling check).
    for rel in (
        "evidence/plan/m1-manifest.txt",
        "evidence/plan/manifest.txt",
        "evidence/plan/m2-manifest.txt",
        "evidence/plan/m3-manifest.txt",
        "evidence/plan/m4-manifest.txt",
        "evidence/plan/m5-manifest.txt",
        "evidence/plan/m6-manifest.txt",
        "evidence/plan/m7-manifest.txt",
    ):
        text = ctx._read(rel)
        ok = bool(text)
        if text:
            for line in text.splitlines():
                if "  " not in line:
                    continue
                digest, path = line.split("  ", 1)
                p = ctx.root / path
                if not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest() != digest:
                    ok = False
        if not ok:
            f.append(Finding(rel, "the %s does not verify entry-by-entry (sha256)" % rel.rsplit("/", 1)[-1]))
    for rel in (
        "evidence/plan/m1-gate-determinism.txt",
        "evidence/plan/gate-determinism.txt",
        "evidence/plan/m2-gate-determinism.txt",
        "evidence/plan/m3-gate-determinism.txt",
        "evidence/plan/m4-gate-determinism.txt",
        "evidence/plan/m5-gate-determinism.txt",
        "evidence/plan/m6-gate-determinism.txt",
        "evidence/plan/m7-gate-determinism.txt",
    ):
        text = ctx._read(rel)
        if text is None or "fail=0" not in text:
            f.append(Finding(rel, "the committed determinism record is missing or failing"))

    m2_green = _green_rows(ctx, "evidence/plan/m2-microgoals.tsv")
    m2_expected = "summary: mutations=%d red_observed=%d not_observed=0" % (6 + m2_green, 6 + m2_green)
    committed = ctx._read("evidence/plan/m2-falsifiers.txt")
    if committed is None:
        f.append(Finding("evidence/plan/m2-falsifiers.txt", "the committed M2 falsifier evidence is missing"))
    elif m2_expected not in committed:
        f.append(
            Finding(
                "evidence/plan/m2-falsifiers.txt",
                "the committed M2 falsifier evidence is not %d/%d red (6 rule mutations + %d green goals)"
                % (6 + m2_green, 6 + m2_green, m2_green),
            )
        )
    committed = ctx._read("evidence/plan/m2-drill.txt")
    if committed is None or "summary: drills=9 pass=9 fail=0" not in committed:
        f.append(Finding("evidence/plan/m2-drill.txt", "the committed M2 drill record is missing or not 9/9"))
    committed = ctx._read("evidence/plan/m2-corpus.txt")
    if committed is None or "refused=9 accepted=0" not in committed:
        f.append(Finding("evidence/plan/m2-corpus.txt", "the committed M2 corpus record is missing or not 9/9 refused"))

    for mid, corpus_count, drill_count in (
        ("m3", 11, "summary: drills=9 pass=9 fail=0"),
        ("m4", 5, "summary: drills=10 pass=10 fail=0"),
        ("m5", 5, "summary: drills=11 pass=11 fail=0"),
        ("m6", 3, "summary: drills=10 pass=10 fail=0"),
        ("m7", 6, "summary: drills=10 pass=10 fail=0"),
    ):
        green = _green_rows(ctx, "evidence/plan/%s-microgoals.tsv" % mid)
        expected = "summary: mutations=%d red_observed=%d not_observed=0 locality_exact=%d locality_violations=0" % (
            6 + green, 6 + green, 6 + green)
        committed = ctx._read("evidence/plan/%s-falsifiers.txt" % mid)
        if committed is None:
            f.append(Finding("evidence/plan/%s-falsifiers.txt" % mid, "the committed %s falsifier evidence is missing" % mid.upper()))
        elif expected not in committed:
            f.append(
                Finding(
                    "evidence/plan/%s-falsifiers.txt" % mid,
                    "the committed %s falsifier evidence is not %d/%d red and surgical (6 rule mutations + %d green goals)"
                    % (mid.upper(), 6 + green, 6 + green, green),
                )
            )
        committed = ctx._read("evidence/plan/%s-drill.txt" % mid)
        if committed is None or drill_count not in committed:
            f.append(Finding("evidence/plan/%s-drill.txt" % mid, "the committed %s drill record is missing or not %s" % (mid.upper(), drill_count.split()[1])))
        committed = ctx._read("evidence/plan/%s-corpus.txt" % mid)
        if committed is None or ("refused=%d accepted=0" % corpus_count) not in committed:
            f.append(Finding("evidence/plan/%s-corpus.txt" % mid, "the committed %s corpus record is missing or not %d/%d refused" % (mid.upper(), corpus_count, corpus_count)))

    rows = {}
    if ctx.ledger_text:
        for line in ctx.ledger_text.splitlines()[1:]:
            if line.strip():
                cols = line.split("\t")
                rows[cols[0]] = cols
    for oid in ctx.ledger_m9:
        row = rows.get(oid)
        if row is None:
            f.append(Finding(LEDGER, "%s has no ledger row" % oid))
            continue
        level, milestone, artifact = row[4], row[5], row[6]
        if milestone != "M9":
            f.append(Finding(LEDGER, "%s's milestone is %s, not M9" % (oid, milestone)))
        if level == "V2" and not (artifact.startswith("tests/") or artifact.startswith("loomcore/")):
            f.append(Finding(LEDGER, "%s's V2 artifact %s is neither a tests/ harness nor a loomcore/ file (plan_levels)" % (oid, artifact)))
    if not ctx.exists("evidence/plan/axioms.tsv"):
        f.append(Finding("evidence/plan/axioms.tsv", "the axiom register is missing"))

    verdict = "fail" if f else "pass"
    return (
        verdict,
        "%d discharged rows audited; goal evidence, corpus, model and the M1..M7 records verified live"
        % len(ctx.ledger_m9),
        f,
    )


def rule_m9_mutations(ctx):
    f = []
    mod = load_module(ctx.root, "tools/m9plan_mutations.py")
    if mod is None:
        return "fail", "the m9 mutation module is missing", [
            Finding("tools/m9plan_mutations.py", "missing")
        ]
    if not ctx.exists("tools/m9plan_falsify.py"):
        f.append(Finding("tools/m9plan_falsify.py", "the m9 falsifier suite is missing"))
    if not ctx.exists("tools/m9goal_mutations.py"):
        f.append(Finding("tools/m9goal_mutations.py", "the goal falsifier module is missing"))
    rules = sorted(RULES)
    mut_rules = sorted(m[0] for m in mod.MUTATIONS)
    if mut_rules != rules:
        f.append(
            Finding(
                "tools/m9plan_mutations.py",
                "the committed mutations (%s) are not exactly one per rule (%s)"
                % (", ".join(mut_rules), ", ".join(rules)),
            )
        )
    for m in mod.MUTATIONS:
        if len(m) != 4 or m[2] not in getattr(mod, "DOCS", {}):
            f.append(
                Finding(
                    "tools/m9plan_mutations.py",
                    "mutation %r is malformed or names an unknown document" % (m[0],),
                )
            )
    verdict = "fail" if f else "pass"
    return verdict, "%d committed mutations, one per rule" % len(mut_rules), f


RULES = {
    "m9_anchors": rule_m9_anchors,
    "m9_goals": rule_m9_goals,
    "m9_mutations": rule_m9_mutations,
    "m9_ordering": rule_m9_ordering,
    "m9_scope": rule_m9_scope,
    "m9_witness": rule_m9_witness,
}


def run_rules(root, rules=None):
    ctx = Ctx(root)
    results = []
    for name in sorted(RULES):
        if rules and name not in rules:
            continue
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
    lines = ["loomlint-m9plan: the Loom 1.1 M9 plan gate set", "root: %s" % root, ""]
    for r in results:
        mark = "PASS" if r["verdict"] == "pass" else "FAIL"
        lines.append("[%s] %-14s %s" % (mark, r["rule"], r["detail"]))
        for x in r["findings"]:
            lines.append("    %s  %s" % (x["location"], x["detail"]))
    fails = sum(1 for r in results if r["verdict"] == "fail")
    lines.append("")
    lines.append("summary: rules=%d pass=%d fail=%d" % (len(results), len(results) - fails, fails))
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="the Loom 1.1 M9 plan gate set")
    ap.add_argument("--root", default=str(PROJECT))
    ap.add_argument("--rule", action="append", default=None)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    if args.rule:
        for n in args.rule:
            if n not in RULES:
                print("unknown rule: %s (rules: %s)" % (n, ", ".join(sorted(RULES))))
                return 2
    results = run_rules(args.root, set(args.rule) if args.rule else None)
    if args.json:
        print(json.dumps({"root": args.root, "rules": results}, indent=1))
    else:
        sys.stdout.write(render_text(results, args.root))
    return 1 if any(r["verdict"] == "fail" for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
