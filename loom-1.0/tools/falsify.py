#!/usr/bin/env python3
"""falsify: observe every lint rule RED on a committed mutation (A14).

Writes evidence/falsifiers.txt. Exits 1 if any mutation fails to turn its
rule red (a gate never observed red is not a gate).
"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import loomlint as LL  # noqa: E402
from mutations import MUTATIONS, build_mutated_root  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def main():
    lines = ["loom-falsify: one committed mutation per rule (A14)", ""]
    observed = 0
    not_observed = []
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        for i, (rule, desc, doc, transform) in enumerate(MUTATIONS):
            root = build_mutated_root(tmp / ("m%d" % i), doc, transform)
            results = LL.run_rules(root)
            verdict = next(r["verdict"] for r in results if r["rule"] == rule)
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
        % (len(MUTATIONS), observed, len(not_observed))
    )
    out = "\n".join(lines) + "\n"
    sys.stdout.write(out)
    (ROOT / "evidence" / "falsifiers.txt").write_text(out, encoding="utf-8")
    return 1 if not_observed else 0


if __name__ == "__main__":
    sys.exit(main())
