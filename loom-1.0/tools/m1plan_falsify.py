#!/usr/bin/env python3
"""m1plan_falsify: observe every m1planlint rule RED on a committed mutation.

Writes evidence/plan/m1-falsifiers.txt. Exits 1 if any mutation fails to
turn its rule red (a gate never observed red is not a gate). The suite is
also callable with an injected mutation (run_suite) so its own refusal
behavior is testable — a mutation that fails to redden must refuse it.
"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import m1planlint as ML  # noqa: E402
from m1plan_mutations import MUTATIONS, build_mutated_root  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
EVIDENCE = ROOT / "evidence" / "plan"


def run_suite(mutations):
    lines = ["loom-m1plan-falsify: one committed mutation per m1planlint rule", ""]
    observed = 0
    not_observed = []
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        for i, (rule, desc, doc, transform) in enumerate(mutations):
            root = build_mutated_root(tmp / ("m%d" % i), doc, transform)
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
    lines.append("")
    lines.append(
        "summary: mutations=%d red_observed=%d not_observed=%d"
        % (len(mutations), observed, len(not_observed))
    )
    return "\n".join(lines) + "\n", (1 if not_observed else 0)


def main():
    out, rc = run_suite(MUTATIONS)
    sys.stdout.write(out)
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / "m1-falsifiers.txt").write_text(out, encoding="utf-8")
    return rc


if __name__ == "__main__":
    sys.exit(main())
