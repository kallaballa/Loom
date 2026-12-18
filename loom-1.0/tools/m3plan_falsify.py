#!/usr/bin/env python3
"""m3plan_falsify: observe every m3planlint rule and every green goal RED,
and observe each observation's locality.

Rule mutations: one committed mutation per gate rule. On each mutated copy
the named rule must read FAIL (RED-OBSERVED), and no rule other than the
named one — except m3_witness, excluded from spread attribution by design —
may read FAIL: a mutation that reddens other rules too is a weak falsifier,
and the committed evidence says so (locality=EXACT vs locality=SPREAD).
m3_witness is excluded because it is holistic on purpose: it compares the
register, the committed evidence and the manifest hashes as one tree, so
on a rehearsal root whose register is mid-transition it reddens through no
fault of the mutation. Its own falsifier (the state-flip mutation, whose
locality is still observed over the five other rules) and the committed
tamper arms witness it instead.

Goal falsifiers: one committed corruption per green micro-goal. On the
mutated copy the goal's predicate must read RED, and every *other* green
goal of the register must stay green — a corruption that breaks the whole
tree reddens everything and proves nothing. The exit audit (MG-016) is
excluded from spread attribution: it aggregates every other goal by
construction, so any goal falsifier reddens it through no fault of the
corruption — its office is to redden when a goal reddens, and its own
falsifier (which corrupts the 1.0 manifest the audit verifies) witnesses
it instead.

While the suite runs it marks the process tree with LOOM_M3_NESTED_AUDIT:
the exit audit's fresh re-run of the falsifier suites (itself included)
would otherwise nest this suite inside its own locality observations,
each level re-copying the whole tree, and the audit's own office — to
re-run the parent sets once, at exit — is already discharged by the
witness's record checks. Under the marker the audit verifies the five
committed falsifier records instead; the discipline's own pattern for
parent-set verification (M3 plan, honesty register: "verified through
their records ... rather than re-running their full audits on every
gate run").

Writes evidence/plan/m3-falsifiers.txt. Exits 1 if anything fails to
redden or violates locality (a gate never observed red is not a gate; a
green goal without a reproducible, surgical red is a silent green).
"""
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import m3planlint as ML  # noqa: E402
from m3plan_mutations import MUTATIONS, build_mutated_root  # noqa: E402
from m3goal_mutations import GOAL_MUTATIONS  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
EVIDENCE = ROOT / "evidence" / "plan"


def run_suite(rule_mutations, goal_mutations):
    _nested = os.environ.get("LOOM_M3_NESTED_AUDIT")
    os.environ["LOOM_M3_NESTED_AUDIT"] = "1"
    try:
        return _run_suite(rule_mutations, goal_mutations)
    finally:
        if _nested is None:
            del os.environ["LOOM_M3_NESTED_AUDIT"]
        else:
            os.environ["LOOM_M3_NESTED_AUDIT"] = _nested


def _run_suite(rule_mutations, goal_mutations):
    lines = [
        "loom-m3plan-falsify: one committed mutation per m3planlint rule, one falsifier per green goal",
        "",
    ]
    observed = 0
    not_observed = []
    locality_exact = 0
    locality_violations = []
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        for i, (rule, desc, doc, transform) in enumerate(rule_mutations):
            root = build_mutated_root(tmp / ("r%d" % i), doc, transform)
            results = ML.run_rules(root)
            by_rule = {r["rule"]: r["verdict"] for r in results}
            verdict = by_rule.get(rule, "absent")
            failed = sorted(r for r, v in by_rule.items() if v == "fail")
            if verdict != "fail":
                not_observed.append((rule, desc))
                lines.append(
                    "rule=%s mutation=\"%s\" NOT-OBSERVED verdict=%s (the mutation did not redden the rule)"
                    % (rule, desc, verdict.upper())
                )
                continue
            observed += 1
            failed = [r for r in failed if r != "m3_witness" or rule == "m3_witness"]
            if failed == [rule]:
                locality_exact += 1
                lines.append(
                    "rule=%s mutation=\"%s\" RED-OBSERVED verdict=FAIL locality=EXACT" % (rule, desc)
                )
            else:
                locality_violations.append((rule, failed))
                lines.append(
                    "rule=%s mutation=\"%s\" RED-OBSERVED verdict=FAIL locality=SPREAD(also=%s)"
                    % (rule, desc, ",".join(failed))
                )
        for i, (_mid, gid, desc, doc, transform) in enumerate(goal_mutations):
            root = build_mutated_root(tmp / ("g%d" % i), doc, transform)
            import m3goals

            ok, _detail = m3goals.PREDICATES[gid](root)
            if not ok:
                states = m3goals.register_states(root)
                spread = []
                for other, state in sorted(states.items()):
                    # MG-016 is the exit audit: it aggregates every other
                    # goal, so any goal falsifier reddens it by construction.
                    if other == "MG-016":
                        continue
                    if state == "green" and other != gid:
                        still_green, _d = m3goals.PREDICATES[other](root)
                        if not still_green:
                            spread.append(other)
                observed += 1
                if not spread:
                    locality_exact += 1
                    lines.append(
                        "goal=%s mutation=\"%s\" RED-OBSERVED verdict=FAIL locality=EXACT" % (gid, desc)
                    )
                else:
                    locality_violations.append((gid, spread))
                    lines.append(
                        "goal=%s mutation=\"%s\" RED-OBSERVED verdict=FAIL locality=SPREAD(also=%s)"
                        % (gid, desc, ",".join(spread))
                    )
            else:
                not_observed.append((gid, desc))
                lines.append(
                    "goal=%s mutation=\"%s\" NOT-OBSERVED verdict=PASS (the corruption did not redden the goal)"
                    % (gid, desc)
                )
    total = len(rule_mutations) + len(goal_mutations)
    lines.append("")
    lines.append(
        "summary: mutations=%d red_observed=%d not_observed=%d locality_exact=%d locality_violations=%d"
        % (total, observed, len(not_observed), locality_exact, len(locality_violations))
    )
    return "\n".join(lines) + "\n", (1 if (not_observed or locality_violations) else 0)


def main():
    out, rc = run_suite(MUTATIONS, GOAL_MUTATIONS)
    sys.stdout.write(out)
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / "m3-falsifiers.txt").write_text(out, encoding="utf-8")
    return rc


if __name__ == "__main__":
    sys.exit(main())
