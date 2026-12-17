#!/usr/bin/env python3
"""planlint: the gate set for the Loom 1.1 machine-validation plan.

Four rules over the plan document, the decision log and the obligation
ledger, each with a committed red observation (tools/plan_mutations.py,
evidence/plan/falsifiers.txt). Deterministic: findings are sorted, no
clock, no randomness; two runs produce byte-identical output.

Rules (alphabetical):
  plan_anchors      every D-n the plan cites resolves in the decision log
                   or in the plan's own proposed table, which is exactly
                   D-58..D-65, contiguous, PROPOSED.
  plan_coverage     every spec section 1-8 has a ledger row; every DECLINED
                   row is named in the plan's honesty register; every
                   non-declined row sits in M1..M9.
  plan_milestones   the milestone table is M1..M9, complete, and every
                   discharge it names exists in the ledger.
  plan_obligations  the ledger is well-formed: unique ids, valid spec
                   pointers, kinds, levels, milestones and artifacts.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
PROJECT = TOOLS.parent

PLAN = "loom-1.1-plan.md"
LEDGER = "evidence/plan/obligations.tsv"
DECISIONS = "loom-1.0-decisions.md"
SPEC = "loom-1.0-spec.md"

SPEC_PTR_RE = re.compile(r"^(?:grammar v2|\d+(?:\.\d+)?(?:-\d+(?:\.\d+)?)?)$")
ID_RE = re.compile(r"^OBS-\d{3}$")
D_RE = re.compile(r"D-(\d+)")
KINDS = {"theorem", "check", "refusal", "invariant", "param"}
LEVELS = {"V1", "V2", "V3", "DECLINED"}


class Finding:
    __slots__ = ("location", "detail")

    def __init__(self, location, detail):
        self.location = location
        self.detail = detail

    def line(self):
        return "    %s  %s" % (self.location, self.detail)


class Ctx:
    def __init__(self, root):
        self.root = Path(root)
        self.plan = self._read(PLAN)
        self.ledger_text = self._read(LEDGER)
        self.decisions = self._read(DECISIONS)
        self.spec = self._read(SPEC)
        self._rows = None
        self._spec_sections = None

    def _read(self, rel):
        p = self.root / rel
        return p.read_text(encoding="utf-8") if p.exists() else None

    @property
    def rows(self):
        if self._rows is None:
            self._rows = []
            if self.ledger_text:
                for i, line in enumerate(self.ledger_text.splitlines()):
                    if i == 0 or not line.strip():
                        continue
                    self._rows.append((i + 1, line.split("\t")))
        return self._rows

    @property
    def spec_sections(self):
        if self._spec_sections is None:
            secs = set()
            if self.spec:
                for m in re.finditer(r"^## (\d+)\.", self.spec, re.M):
                    secs.add(m.group(1))
            self._spec_sections = secs
        return self._spec_sections


def rule_plan_obligations(ctx):
    f = []
    seen = set()
    if ctx.ledger_text is None:
        f.append(Finding(LEDGER, "the obligation ledger is missing"))
    for lineno, cols in ctx.rows:
        loc = "%s:%d" % (LEDGER, lineno)
        if len(cols) != 7:
            f.append(Finding(loc, "expected 7 tab-separated columns, found %d" % len(cols)))
            continue
        oid, spec, _claim, kind, level, milestone, artifact = cols
        if not ID_RE.match(oid):
            f.append(Finding(loc, "id '%s' is not OBS-nnn" % oid))
        elif oid in seen:
            f.append(Finding(loc, "duplicate id %s" % oid))
        seen.add(oid)
        if not SPEC_PTR_RE.match(spec):
            f.append(Finding(loc, "spec pointer '%s' is malformed" % spec))
        elif spec[0].isdigit():
            head = spec.split("-")[0].split(".")[0]
            if head not in ctx.spec_sections and head not in ("9", "10"):
                f.append(Finding(loc, "spec pointer '%s' names no section" % spec))
        if kind not in KINDS:
            f.append(Finding(loc, "kind '%s' is not one of %s" % (kind, sorted(KINDS))))
        if level not in LEVELS:
            f.append(Finding(loc, "level '%s' is not one of %s" % (level, sorted(LEVELS))))
        if level == "DECLINED":
            if milestone != "M0":
                f.append(Finding(loc, "DECLINED row sits in %s, not M0" % milestone))
        elif milestone not in ("M1", "M2", "M3", "M4", "M5", "M6", "M7", "M8", "M9"):
            f.append(Finding(loc, "milestone '%s' is not M1..M9" % milestone))
        if not artifact.strip():
            f.append(Finding(loc, "artifact is empty"))
    verdict = "fail" if f else "pass"
    return verdict, "%d obligation rows well-formed" % len(ctx.rows), f


def rule_plan_coverage(ctx):
    f = []
    covered = set()
    for _lineno, cols in ctx.rows:
        if len(cols) != 7:
            continue
        oid, spec, _claim, _kind, level, _milestone, _artifact = cols
        if spec[0].isdigit():
            covered.add(spec.split("-")[0].split(".")[0])
        if level == "DECLINED" and ctx.plan:
            if oid not in ctx.plan:
                f.append(
                    Finding(
                        PLAN,
                        "DECLINED row %s is not named in the honesty register" % oid,
                    )
                )
    for sec in [str(i) for i in range(1, 9)]:
        if sec in ctx.spec_sections and sec not in covered:
            f.append(Finding(LEDGER, "spec section %s has no obligation row" % sec))
    verdict = "fail" if f else "pass"
    return (
        verdict,
        "sections %s covered; %d DECLINED rows registered"
        % (",".join(sorted(covered)), sum(1 for r in ctx.rows if len(r[1]) == 7 and r[1][4] == "DECLINED")),
        f,
    )


def rule_plan_anchors(ctx):
    f = []
    if ctx.decisions:
        logged = {int(m.group(1)) for m in re.finditer(r"^## D-(\d+):", ctx.decisions, re.M)}
    else:
        logged = set()
        f.append(Finding(DECISIONS, "the decision log is missing"))
    proposed = {int(m.group(1)) for m in D_RE.finditer(ctx.plan or "") if 58 <= int(m.group(1)) <= 65}
    if ctx.plan:
        rows = re.findall(r"^\|\s*`D-(\d+)`\s*\|", ctx.plan, re.M)
        prow = [int(r) for r in rows]
        if prow != list(range(58, 66)):
            f.append(
                Finding(
                    PLAN,
                    "the proposed table is not exactly D-58..D-65, contiguous (found %s)" % prow,
                )
            )
        for line in ctx.plan.splitlines():
            if "PROPOSED" not in line and "| `D-" in line:
                f.append(Finding(PLAN, "proposed row is not marked PROPOSED: %s" % line.strip()))
        for m in re.finditer(r"D-(\d+)", ctx.plan):
            n = int(m.group(1))
            if n not in logged and n not in proposed:
                f.append(Finding(PLAN, "anchor D-%d resolves neither to the log nor to the proposed table" % n))
    else:
        f.append(Finding(PLAN, "the plan document is missing"))
    verdict = "fail" if f else "pass"
    return verdict, "%d logged, %d proposed (D-58..D-65), all anchors resolve" % (len(logged), len(proposed)), f


def rule_plan_milestones(ctx):
    f = []
    ids = []
    if ctx.plan:
        for line in ctx.plan.splitlines():
            m = re.match(r"^\|\s*`(M\d)`\s*\|", line)
            if m:
                ids.append(m.group(1))
                cells = [c.strip() for c in line.strip().strip("|").split("|")]
                if len(cells) < 4 or not all(cells):
                    f.append(Finding(PLAN, "milestone row %s is incomplete" % m.group(1)))
                for obs in D_RE_SPLIT(cells[2]) if len(cells) > 2 else []:
                    if not any(r[1][0] == obs for r in ctx.rows if len(r[1]) == 7):
                        f.append(Finding(PLAN, "milestone %s discharges %s, which is not in the ledger" % (m.group(1), obs)))
    if ids != ["M%d" % i for i in range(1, 10)]:
        f.append(Finding(PLAN, "the milestone table is not exactly M1..M9 (found %s)" % ids))
    ledger_ms = {r[1][5] for r in ctx.rows if len(r[1]) == 7}
    for ms in sorted(ledger_ms):
        if ms != "M0" and ms not in ids:
            f.append(Finding(LEDGER, "ledger milestone %s has no table row" % ms))
    verdict = "fail" if f else "pass"
    return verdict, "%d milestones, all discharges resolve" % len(ids), f


def D_RE_SPLIT(text):
    out = []
    for tok in re.split(r"[,\s]+", text):
        if not tok.startswith("OBS-"):
            continue
        m = re.match(r"^OBS-(\d+)[\u2013-](\d+)$", tok)
        if m:
            out.extend("OBS-%03d" % n for n in range(int(m.group(1)), int(m.group(2)) + 1))
        else:
            out.append(tok.strip())
    return out


RULES = {
    "plan_anchors": rule_plan_anchors,
    "plan_coverage": rule_plan_coverage,
    "plan_milestones": rule_plan_milestones,
    "plan_obligations": rule_plan_obligations,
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
    lines = ["loomlint-plan: the Loom 1.1 plan gate set", "root: %s" % root, ""]
    for r in results:
        mark = "PASS" if r["verdict"] == "pass" else "FAIL"
        lines.append("[%s] %-16s %s" % (mark, r["rule"], r["detail"]))
        for x in r["findings"]:
            lines.append(x["location"] and ("    %s  %s" % (x["location"], x["detail"])) or ("    %s" % x["detail"]))
    fails = sum(1 for r in results if r["verdict"] == "fail")
    lines.append("")
    lines.append("summary: rules=%d pass=%d fail=%d" % (len(results), len(results) - fails, fails))
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="the Loom 1.1 plan gate set")
    ap.add_argument("--root", default=str(PROJECT))
    ap.add_argument("--rule", action="append", default=None)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    results = run_rules(args.root, set(args.rule) if args.rule else None)
    if args.json:
        print(json.dumps({"root": args.root, "rules": results}, indent=1))
    else:
        sys.stdout.write(render_text(results, args.root))
    return 1 if any(r["verdict"] == "fail" for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
