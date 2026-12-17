#!/usr/bin/env python3
"""m1planlint: the gate set for the Loom 1.1 M1 implementation plan.

Six rules over the M1 plan document, the micro-goal register, the 1.1 plan,
the obligation ledger and the decision log, each with a committed red
observation (tools/m1plan_mutations.py, observed by tools/m1plan_falsify.py
into evidence/plan/m1-falsifiers.txt). Deterministic: findings are sorted,
no clock, no randomness; two runs produce byte-identical output.

Rules (alphabetical):
  m1_anchors     every OBS-n, D-n, MG-n and exit:word the M1 plan cites
                  resolves; the eight discharged OBS ids and the five exit
                  clauses are each named in the document.
  m1_goals       the micro-goal register is well-formed: unique contiguous
                  MG-001.., seven columns, closed locator vocabularies,
                  existing test and artifact files.
  m1_ordering    every red and green locator resolves: mutation reds to
                  committed mutation entries AND their RED-OBSERVED lines in
                  the committed falsifier evidence; test reds to existing
                  methods; rule greens to real rules; every goal carries at
                  least one red and one green.
  m1_scope       discharges are closed-world (M1's eight OBS ids and five
                  exit clauses), every commitment is discharged, and every
                  file pinned by the plan manifest is reached by some goal.
  m1_witness     the live red/green audit: the plan gate set green and its
                  committed evidence reproduced; the manifest verified; the
                  independent check passing; loomlint 16/16 and the 1.0
                  falsifier 19/19; and the per-OBS audit of the eight
                  discharged rows.
  m1_mutations   tools/m1plan_mutations.py carries exactly one committed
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

M1PLAN = "loom-1.1-M1-plan.md"
GOALS = "evidence/plan/m1-microgoals.tsv"
PLAN = "loom-1.1-plan.md"
LEDGER = "evidence/plan/obligations.tsv"
DECISIONS = "loom-1.0-decisions.md"

MG_RE = re.compile(r"^MG-\d{3}$")
OBS_RE = re.compile(r"^OBS-\d{3}$")
EXIT_CLAUSES = {
    "exit:planlint",
    "exit:mutations",
    "exit:determinism",
    "exit:manifest",
    "exit:independent",
}
RED_RE = re.compile(r"^(?:mutation-plan|mutation-1\.0):[a-z0-9_]+$")
RED_TEST_RE = re.compile(r"^(?:test:)?\S+::\w+::\w+$")
GREEN_RE = re.compile(r"^(?:rule-plan|rule-m1):[a-z0-9_]+$")
GREEN_PATH_RE = re.compile(r"^(?:tool|evidence):\S+$")
DISCHARGE_RE = re.compile(r"^(?:OBS-\d{3}|exit:[a-z]+)$")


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
        self.m1plan = self._read(M1PLAN)
        self.goals_text = self._read(GOALS)
        self.plan = self._read(PLAN)
        self.ledger_text = self._read(LEDGER)
        self.decisions = self._read(DECISIONS)
        self._rows = None
        self._ledger_ids = None
        self._m1_obs = None
        self._plan_manifest = None
        self._planlint = None
        self._loomlint = None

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
    def m1_obs(self):
        """The OBS ids the 1.1 plan's M1 row discharges, expanded from the
        milestone table's shorthand ('OBS-002, 022, ...')."""
        if self._m1_obs is None:
            ids = []
            if self.plan:
                for line in self.plan.splitlines():
                    if not re.match(r"^\|\s*`M1`\s*\|", line):
                        continue
                    cell = line.split("|")[3]
                    for tok in re.split(r"[,\s]+", cell):
                        m = re.match(r"^OBS-(\d{3})[,\s]*$", tok)
                        if m:
                            ids.append("OBS-" + m.group(1))
                        elif re.match(r"^\d{3}$", tok):
                            ids.append("OBS-" + tok)
            self._m1_obs = sorted(set(ids))
        return self._m1_obs

    @property
    def plan_manifest(self):
        """(relpath -> verified?) for every entry of the plan manifest."""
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
    def loomlint(self):
        if self._loomlint is None:
            self._loomlint = load_module(self.root, "tools/loomlint.py")
        return self._loomlint


def rule_m1_anchors(ctx):
    f = []
    if ctx.m1plan is None:
        return "fail", "the M1 plan document is missing", [Finding(M1PLAN, "missing")]
    if ctx.decisions is None:
        f.append(Finding(DECISIONS, "the decision log is missing"))
    logged = set()
    if ctx.decisions:
        logged = {int(m.group(1)) for m in re.finditer(r"^## D-(\d+):", ctx.decisions, re.M)}
    doc = ctx.m1plan
    for m in re.finditer(r"OBS-(\d{3})", doc):
        oid = "OBS-" + m.group(1)
        if oid not in ctx.ledger_ids:
            f.append(Finding(M1PLAN, "anchor %s resolves to no ledger row" % oid))
    for m in re.finditer(r"(?<![\w-])D-(\d+)(?![\w-])", doc):
        if int(m.group(1)) not in logged:
            f.append(Finding(M1PLAN, "anchor D-%s resolves to no decision entry" % m.group(1)))
    goal_ids = {cols[0] for _lineno, cols in ctx.rows if cols and MG_RE.match(cols[0])}
    for m in re.finditer(r"MG-(\d{3})", doc):
        gid = "MG-" + m.group(1)
        if gid not in goal_ids:
            f.append(Finding(M1PLAN, "anchor %s resolves to no register row" % gid))
    for m in re.finditer(r"exit:([a-z]+)", doc):
        if "exit:" + m.group(1) not in EXIT_CLAUSES:
            f.append(Finding(M1PLAN, "exit clause 'exit:%s' is not one of the five" % m.group(1)))
    for oid in ctx.m1_obs:
        if oid not in doc:
            f.append(Finding(M1PLAN, "discharged id %s is not named in the document" % oid))
    for clause in sorted(EXIT_CLAUSES):
        if clause not in doc:
            f.append(Finding(M1PLAN, "exit clause %s is not named in the document" % clause))
    for gid in sorted(goal_ids):
        if gid not in doc:
            f.append(Finding(M1PLAN, "micro-goal %s is not named in the document" % gid))
    verdict = "fail" if f else "pass"
    return (
        verdict,
        "%d obligations, %d micro-goals, 5 exit clauses; all anchors resolve"
        % (len(ctx.m1_obs), len(goal_ids)),
        f,
    )


def rule_m1_goals(ctx):
    f = []
    if ctx.goals_text is None:
        return "fail", "the micro-goal register is missing", [Finding(GOALS, "missing")]
    for lineno, cols in ctx.rows:
        loc = "%s:%d" % (GOALS, lineno)
        if len(cols) != 7:
            f.append(Finding(loc, "expected 7 tab-separated columns, found %d" % len(cols)))
            continue
        gid, red, green, discharges, test, artifact, _note = cols
        if not MG_RE.match(gid):
            f.append(Finding(loc, "id '%s' is not MG-nnn" % gid))
        for loc_ in red.split():
            if not (RED_RE.match(loc_) or RED_TEST_RE.match(loc_)):
                f.append(Finding(loc, "red locator '%s' matches no vocabulary" % loc_))
        for loc_ in green.split():
            if not (GREEN_RE.match(loc_) or GREEN_PATH_RE.match(loc_)):
                f.append(Finding(loc, "green locator '%s' matches no vocabulary" % loc_))
        for tok in discharges.split():
            if not DISCHARGE_RE.match(tok):
                f.append(Finding(loc, "discharge token '%s' is malformed" % tok))
        m = re.match(r"^(?:test:)?(\S+)::(\w+)::(\w+)$", test)
        if not m:
            f.append(Finding(loc, "test locator '%s' is malformed" % test))
        else:
            path = ctx.root / m.group(1)
            if not path.exists():
                f.append(Finding(loc, "test file %s does not exist" % m.group(1)))
            elif m.group(3) not in path.read_text(encoding="utf-8"):
                f.append(Finding(loc, "test method %s does not exist" % m.group(3)))
        if not (ctx.root / artifact).exists():
            f.append(Finding(loc, "artifact %s does not exist" % artifact))
    nums = sorted(int(cols[0][3:]) for _lineno, cols in ctx.rows if cols and MG_RE.match(cols[0]))
    if nums != list(range(1, len(nums) + 1)):
        f.append(
            Finding(
                GOALS,
                "ids are not contiguous MG-001..MG-%03d (found %d rows)" % (len(nums), len(nums)),
            )
        )

    doc_rows = {}
    if ctx.m1plan:
        for line in ctx.m1plan.splitlines():
            m = re.match(r"^\|\s*`(MG-\d{3})`\s*\|", line)
            if m:
                cells = [c.strip() for c in line.strip().strip("|").split("|")]
                if len(cells) >= 4:
                    doc_rows[m.group(1)] = [
                        tok.strip("`") for tok in re.split(r"[,\s]+", cells[3]) if tok.strip("`")
                    ]
    for lineno, cols in ctx.rows:
        if len(cols) != 7:
            continue
        gid = cols[0]
        loc = "%s:%d" % (GOALS, lineno)
        if gid not in doc_rows:
            f.append(Finding(M1PLAN, "micro-goal %s has no row in the document's table" % gid))
        elif set(doc_rows[gid]) != set(cols[3].split()):
            f.append(
                Finding(
                    loc,
                    "%s's discharges differ between the document's table and the register" % gid,
                )
            )
    verdict = "fail" if f else "pass"
    return (
        verdict,
        "%d micro-goal rows well-formed, ids contiguous; document and register agree"
        % len(ctx.rows),
        f,
    )


def _falsifier_lines(ctx, rel):
    text = ctx._read(rel)
    return text.splitlines() if text else []


def rule_m1_ordering(ctx):
    f = []
    plan_mut = load_module(ctx.root, "tools/plan_mutations.py")
    mut10 = load_module(ctx.root, "tools/mutations.py")
    plan_falsifiers = _falsifier_lines(ctx, "evidence/plan/falsifiers.txt")
    falsifiers10 = _falsifier_lines(ctx, "evidence/falsifiers.txt")
    if plan_mut is None:
        f.append(Finding("tools/plan_mutations.py", "the plan mutation module is missing"))
    if mut10 is None:
        f.append(Finding("tools/mutations.py", "the 1.0 mutation module is missing"))
    plan_rules = set(plan_mut.MUTATIONS) if plan_mut else set()
    plan_mut_rules = {m[0] for m in (plan_mut.MUTATIONS if plan_mut else [])}
    mut10_rules = {m[0] for m in (mut10.MUTATIONS if mut10 else [])}
    if plan_mut and len(plan_rules) != len(plan_mut_rules):
        f.append(
            Finding(
                "tools/plan_mutations.py",
                "the plan mutation module carries duplicate rules",
            )
        )
    for lineno, cols in ctx.rows:
        if len(cols) != 7:
            continue
        loc = "%s:%d" % (GOALS, lineno)
        gid, red, green = cols[0], cols[1], cols[2]
        if not red.strip():
            f.append(Finding(loc, "%s carries no red observation" % gid))
        if not green.strip():
            f.append(Finding(loc, "%s carries no green witness" % gid))
        for loc_ in red.split():
            if RED_RE.match(loc_):
                kind, rule = loc_.split(":")
                module_rules = plan_mut_rules if kind == "mutation-plan" else mut10_rules
                if rule not in module_rules:
                    f.append(
                        Finding(
                            loc,
                            "%s: red %s names no committed mutation" % (gid, loc_),
                        )
                    )
                else:
                    evidence = plan_falsifiers if kind == "mutation-plan" else falsifiers10
                    if not any(
                        ("rule=%s " % rule) in line and "RED-OBSERVED" in line
                        for line in evidence
                    ):
                        f.append(
                            Finding(
                                loc,
                                "%s: red %s has no RED-OBSERVED line in the committed falsifier evidence" % (gid, loc_),
                            )
                        )
            elif RED_TEST_RE.match(loc_):
                path, _cls, method = loc_[len("test:"):].split("::")
                p = ctx.root / path
                if not p.exists() or method not in p.read_text(encoding="utf-8"):
                    f.append(Finding(loc, "%s: red test %s does not exist" % (gid, loc_)))
        for loc_ in green.split():
            if GREEN_RE.match(loc_):
                kind, rule = loc_.split(":")
                if kind == "rule-plan":
                    if ctx.planlint is None or rule not in ctx.planlint.RULES:
                        f.append(Finding(loc, "%s: green %s names no planlint rule" % (gid, loc_)))
                else:
                    if rule not in RULES:
                        f.append(Finding(loc, "%s: green %s names no m1planlint rule" % (gid, loc_)))
            elif GREEN_PATH_RE.match(loc_):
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


def rule_m1_scope(ctx):
    f = []
    allowed = set(ctx.m1_obs) | EXIT_CLAUSES
    discharged = set()
    for lineno, cols in ctx.rows:
        if len(cols) != 7:
            continue
        loc = "%s:%d" % (GOALS, lineno)
        for tok in cols[3].split():
            if tok not in allowed:
                f.append(Finding(loc, "discharge '%s' is outside M1's commitments" % tok))
            discharged.add(tok)
    for tok in sorted(allowed):
        if tok not in discharged:
            f.append(Finding(GOALS, "commitment %s is discharged by no micro-goal" % tok))
    def locator_path(loc_):
        if loc_.startswith(("tool:", "evidence:")):
            return loc_.split(":", 1)[1]
        if loc_.startswith("test:"):
            loc_ = loc_[len("test:"):]
        if "::" in loc_:
            return loc_.split("::")[0]
        if loc_.startswith("mutation-plan:"):
            return "tools/plan_mutations.py"
        if loc_.startswith("mutation-1.0:"):
            return "tools/mutations.py"
        return None

    reached = set()
    for cols in [c for _l, c in ctx.rows if len(c) == 7]:
        for cell in (cols[1], cols[2], cols[4], cols[5]):
            for loc_ in cell.split():
                rel = locator_path(loc_)
                if rel and "/" in rel:
                    reached.add(rel)
        reached.add(cols[5])
    for rel, _ok in ctx.plan_manifest:
        if rel not in reached:
            f.append(Finding(GOALS, "plan artifact %s is reached by no micro-goal locator" % rel))
    verdict = "fail" if f else "pass"
    return (
        verdict,
        "%d commitments discharged, %d manifest files reached"
        % (len(allowed), len(ctx.plan_manifest)),
        f,
    )


def _rootless(text):
    return re.sub(r"^root: .*$", "root: <root>", text, flags=re.M)


def _fresh(ctx, args):
    p = subprocess.run(
        [sys.executable] + args, cwd=str(ctx.root), capture_output=True, text=True
    )
    return p.returncode, p.stdout


def rule_m1_witness(ctx):
    f = []
    audited = 0

    rc, out = _fresh(ctx, ["tools/planlint.py"])
    if rc != 0:
        f.append(Finding("tools/planlint.py", "a fresh planlint run is not green (exit %d)" % rc))
    committed = ctx._read("evidence/plan/gate-all.txt")
    if committed is None:
        f.append(Finding("evidence/plan/gate-all.txt", "the committed gate record is missing"))
    elif _rootless(committed) != _rootless(out):
        f.append(Finding("evidence/plan/gate-all.txt", "the committed gate record is not reproduced"))

    rc, out = _fresh(ctx, ["tools/plan_falsify.py"])
    if rc != 0 or "mutations=6 red_observed=6" not in out:
        f.append(Finding("tools/plan_falsify.py", "the plan falsifier suite is not 6/6 red (exit %d)" % rc))
    committed = ctx._read("evidence/plan/falsifiers.txt")
    if committed is None or committed != out:
        f.append(Finding("evidence/plan/falsifiers.txt", "the committed falsifier record is not reproduced"))

    det = ctx._read("evidence/plan/gate-determinism.txt")
    if det is None or " fail=0" not in det:
        f.append(Finding("evidence/plan/gate-determinism.txt", "the committed determinism record is missing or failing"))

    manifest = ctx.plan_manifest
    if len(manifest) != 11 or not all(ok for _rel, ok in manifest):
        f.append(
            Finding(
                "evidence/plan/manifest.txt",
                "the plan manifest does not verify (%d entries)" % len(manifest),
            )
        )

    rc, out = _fresh(ctx, ["validation/plan_independent_check.py"])
    if rc != 0 or "independent check: PASS" not in out:
        f.append(
            Finding(
                "validation/plan_independent_check.py",
                "the plan independent check does not pass (exit %d)" % rc,
            )
        )

    rc, _out = _fresh(ctx, ["tools/loomlint.py"])
    if rc != 0:
        f.append(Finding("tools/loomlint.py", "a fresh loomlint run is not green (exit %d)" % rc))
    rc, out = _fresh(ctx, ["tools/falsify.py"])
    if rc != 0 or "mutations=19 red_observed=19" not in out:
        f.append(Finding("tools/falsify.py", "the 1.0 falsifier suite is not 19/19 red (exit %d)" % rc))

    loom_rules = set(ctx.loomlint.RULES) if ctx.loomlint else set()
    falsifiers10 = _falsifier_lines(ctx, "evidence/falsifiers.txt")
    for oid in ctx.m1_obs:
        audited += 1
        row = None
        if ctx.ledger_text:
            for line in ctx.ledger_text.splitlines()[1:]:
                if line.startswith(oid + "\t"):
                    row = line.split("\t")
                    break
        if row is None:
            f.append(Finding(LEDGER, "%s has no ledger row" % oid))
            continue
        artifact = row[6]
        probe = artifact.split(" --gate")[0] if artifact.endswith("--gate") else artifact
        if " rule " in artifact:
            probe = artifact.split(" rule ")[0]
        if not ctx.exists(probe):
            f.append(Finding(LEDGER, "%s's artifact %s does not exist" % (oid, artifact)))
        m = re.match(r"^tools/loomlint\.py rule ([a-z_]+)$", artifact)
        if m:
            if m.group(1) not in loom_rules:
                f.append(
                    Finding(
                        LEDGER,
                        "%s's artifact names loomlint rule '%s', which does not exist" % (oid, m.group(1)),
                    )
                )
            elif not any(
                ("rule=%s " % m.group(1)) in line and "RED-OBSERVED" in line
                for line in falsifiers10
            ):
                f.append(
                    Finding(
                        LEDGER,
                        "%s's gate '%s' has no committed red observation" % (oid, m.group(1)),
                    )
                )
        elif artifact == "tools/loomparse.py --gate":
            rc, out = _fresh(ctx, ["tools/loomparse.py", "--gate"])
            committed = ctx._read("evidence/gate-parse.txt")
            if rc != 0 or committed is None or committed != out:
                f.append(
                    Finding(
                        LEDGER,
                        "%s's parse gate is not green or gate-parse.txt is not reproduced" % oid,
                    )
                )
        elif artifact.startswith("evidence/"):
            text = ctx._read(artifact)
            if text is None:
                f.append(Finding(LEDGER, "%s's evidence artifact is missing" % oid))
            else:
                logged = set()
                if ctx.decisions:
                    logged = {
                        int(mm.group(1))
                        for mm in re.finditer(r"^## D-(\d+):", ctx.decisions, re.M)
                    }
                for mm in re.finditer(r"[\[(]D-(\d+)[\])]", text):
                    if int(mm.group(1)) not in logged:
                        f.append(
                            Finding(
                                artifact,
                                "%s's artifact cites D-%s, which resolves to no entry" % (oid, mm.group(1)),
                            )
                        )
    verdict = "fail" if f else "pass"
    return (
        verdict,
        "%d discharged rows audited; planlint 6/6, manifest %d, loomlint %d rules, falsifiers reproduced"
        % (audited, len(manifest), len(loom_rules)),
        f,
    )


def rule_m1_mutations(ctx):
    f = []
    mod = load_module(ctx.root, "tools/m1plan_mutations.py")
    if mod is None:
        return "fail", "the m1 mutation module is missing", [
            Finding("tools/m1plan_mutations.py", "missing")
        ]
    if not ctx.exists("tools/m1plan_falsify.py"):
        f.append(Finding("tools/m1plan_falsify.py", "the m1 falsifier suite is missing"))
    rules = sorted(RULES)
    mut_rules = sorted(m[0] for m in mod.MUTATIONS)
    if mut_rules != rules:
        f.append(
            Finding(
                "tools/m1plan_mutations.py",
                "the committed mutations (%s) are not exactly one per rule (%s)"
                % (", ".join(mut_rules), ", ".join(rules)),
            )
        )
    for m in mod.MUTATIONS:
        if len(m) != 4 or m[2] not in getattr(mod, "DOCS", {}):
            f.append(
                Finding(
                    "tools/m1plan_mutations.py",
                    "mutation %r is malformed or names an unknown document" % (m[0],),
                )
            )
    verdict = "fail" if f else "pass"
    return verdict, "%d committed mutations, one per rule" % len(mut_rules), f


RULES = {
    "m1_anchors": rule_m1_anchors,
    "m1_goals": rule_m1_goals,
    "m1_mutations": rule_m1_mutations,
    "m1_ordering": rule_m1_ordering,
    "m1_scope": rule_m1_scope,
    "m1_witness": rule_m1_witness,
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
    lines = ["loomlint-m1plan: the Loom 1.1 M1 plan gate set", "root: %s" % root, ""]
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
    ap = argparse.ArgumentParser(description="the Loom 1.1 M1 plan gate set")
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
