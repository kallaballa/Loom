#!/usr/bin/env python3
"""m2plan_falsify: observe every m2planlint rule and every green goal RED.

Rule mutations: one committed mutation per gate rule, the named rule must
read FAIL on the mutated copy. Goal falsifiers: one committed corruption
per green micro-goal, that goal's predicate must read RED on the mutated
copy. Writes evidence/plan/m2-falsifiers.txt. Exits 1 if anything fails
to redden (a gate never observed red is not a gate; a green goal without
a reproducible red is a silent green).
"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import m2planlint as ML  # noqa: E402
from m2plan_mutations import MUTATIONS, build_mutated_root  # noqa: E402
from m2goal_mutations import GOAL_MUTATIONS  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
EVIDENCE = ROOT / "evidence" / "plan"


def run_suite(rule_mutations, goal_mutations):
    lines = [
        "loom-m2plan-falsify: one committed mutation per m2planlint rule, one falsifier per green goal",
        "",
    ]
    observed = 0
    not_observed = []
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        for i, (rule, desc, doc, transform) in enumerate(rule_mutations):
            root = build_mutated_root(tmp / ("r%d" % i), doc, transform)
            results = ML.run_rules(root, {rule})
            verdict = results[0]["verdict"] if results else "absent"
            if verdict == "fail":
                observed += 1
                lines.append(
                    "rule=%s mutation=\"%s\" RED-OBSERVED verdict=FAIL" % (rule, desc)
                )
            else:
                not_observed.append((rule, desc))
                lines.append(
                    "rule=%s mutation=\"%s\" NOT-OBSERVED verdict=%s (the mutation did not redden the rule)"
                    % (rule, desc, verdict.upper())
                )
        for i, (_mid, gid, desc, doc, transform) in enumerate(goal_mutations):
            root = build_mutated_root(tmp / ("g%d" % i), doc, transform)
            import m2goals

            ok, _detail = m2goals.PREDICATES[gid](root)
            if not ok:
                observed += 1
                lines.append(
                    "goal=%s mutation=\"%s\" RED-OBSERVED verdict=FAIL" % (gid, desc)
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
        "summary: mutations=%d red_observed=%d not_observed=%d"
        % (total, observed, len(not_observed))
    )
    return "\n".join(lines) + "\n", (1 if not_observed else 0)


def main():
    out, rc = run_suite(MUTATIONS, GOAL_MUTATIONS)
    sys.stdout.write(out)
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / "m2-falsifiers.txt").write_text(out, encoding="utf-8")
    return rc


if __name__ == "__main__":
    sys.exit(main())
