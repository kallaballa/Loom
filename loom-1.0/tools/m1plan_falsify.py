#!/usr/bin/env python3
"""m1plan_falsify: observe every m1planlint rule RED on a committed mutation.

Writes evidence/plan/m1-falsifiers.txt. Exits 1 unless every mutation is
observed red AND reddens exactly its own rule (locality) AND actually
changes its target (non-vacuity) — a gate never observed red is not a
gate, a mutation that reddens its neighbors is not a falsifier, and a
mutation that changes nothing is not a mutation. The suite is also
callable with an injected mutation (run_suite) so its own refusal
behavior is testable.
"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import m1planlint as ML  # noqa: E402
from m1plan_mutations import DOCS, MUTATIONS, build_mutated_root  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
EVIDENCE = ROOT / "evidence" / "plan"


def run_suite(mutations):
    lines = ["loom-m1plan-falsify: one committed mutation per m1planlint rule", ""]
    observed = 0
    locality_ok = 0
    vacuous = 0
    refused = []
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        for i, (rule, desc, doc, transform) in enumerate(mutations):
            target = ROOT / DOCS[doc]
            changed = transform(target.read_text(encoding="utf-8"))
            if changed == target.read_text(encoding="utf-8"):
                vacuous += 1
                refused.append((rule, desc))
                lines.append(
                    "rule=%s mutation=\"%s\" VACUOUS verdict=SKIP (the mutation changes nothing)"
                    % (rule, desc)
                )
                continue
            root = build_mutated_root(tmp / ("m%d" % i), doc, transform)
            results = ML.run_rules(root, {rule})
            verdict = results[0]["verdict"] if results else "absent"
            if verdict != "fail":
                refused.append((rule, desc))
                lines.append(
                    "rule=%s mutation=\"%s\" NOT-OBSERVED verdict=%s (the mutation did not redden the rule)"
                    % (rule, desc, verdict.upper())
                )
                continue
            full = ML.run_rules(root)
            failed = sorted(r["rule"] for r in full if r["verdict"] == "fail")
            if failed != [rule]:
                refused.append((rule, desc))
                lines.append(
                    "rule=%s mutation=\"%s\" RED-OBSERVED verdict=FAIL locality=FAIL (reddened: %s)"
                    % (rule, desc, ",".join(failed))
                )
                continue
            observed += 1
            locality_ok += 1
            lines.append(
                "rule=%s mutation=\"%s\" RED-OBSERVED verdict=FAIL locality=OK vacuous=no"
                % (rule, desc)
            )
    lines.append("")
    lines.append(
        "summary: mutations=%d red_observed=%d locality_ok=%d vacuous=%d refused=%d"
        % (len(mutations), observed, locality_ok, vacuous, len(refused))
    )
    return "\n".join(lines) + "\n", (1 if refused else 0)


def main():
    out, rc = run_suite(MUTATIONS)
    sys.stdout.write(out)
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / "m1-falsifiers.txt").write_text(out, encoding="utf-8")
    return rc


if __name__ == "__main__":
    sys.exit(main())
