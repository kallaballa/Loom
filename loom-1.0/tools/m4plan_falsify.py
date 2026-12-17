#!/usr/bin/env python3
"""m4plan_falsify: observe every m4planlint rule and every green goal RED,
and observe each observation's locality.

Rule mutations: one committed mutation per gate rule. On each mutated copy
the named rule must read FAIL (RED-OBSERVED), and no rule other than the
named one — except m4_witness, excluded from spread attribution by design —
may read FAIL: a mutation that reddens other rules too is a weak falsifier,
and the committed evidence says so (locality=EXACT vs locality=SPREAD).
m4_witness is excluded because it is holistic on purpose: it compares the
register, the committed evidence and the manifest hashes as one tree, so
on a rehearsal root whose register is mid-transition it reddens through no
fault of the mutation. Its own falsifier (the state-flip mutation, whose
locality is still observed over the five other rules) and the committed
tamper arms witness it instead.

Goal falsifiers: one committed corruption per green micro-goal. On the
mutated copy the goal's predicate must read RED, and every *other* green
goal of the register must stay green — a corruption that breaks the whole
tree reddens everything and proves nothing.

Writes evidence/plan/m4-falsifiers.txt. Exits 1 if anything fails to
redden or violates locality (a gate never observed red is not a gate; a
green goal without a reproducible, surgical red is a silent green).
"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import m4planlint as ML  # noqa: E402
from m4plan_mutations import MUTATIONS, build_mutated_root  # noqa: E402
from m4goal_mutations import GOAL_MUTATIONS  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
EVIDENCE = ROOT / "evidence" / "plan"


def run_suite(rule_mutations, goal_mutations):
    lines = [
        "loom-m4plan-falsify: one committed mutation per m4planlint rule, one falsifier per green goal",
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
            failed = [r for r in failed if r != "m4_witness" or rule == "m4_witness"]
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
            import m4goals

            ok, _detail = m4goals.PREDICATES[gid](root)
            if not ok:
                states = m4goals.register_states(root)
                spread = []
                for other, state in sorted(states.items()):
                    if state == "green" and other != gid:
                        still_green, _d = m4goals.PREDICATES[other](root)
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
    (EVIDENCE / "m4-falsifiers.txt").write_text(out, encoding="utf-8")
    return rc


if __name__ == "__main__":
    sys.exit(main())
