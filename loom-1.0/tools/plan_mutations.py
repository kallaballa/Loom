#!/usr/bin/env python3
"""plan_mutations: one committed red observation per planlint rule.

Each mutation copies the gated set into a temporary root, applies exactly
one text change, and the named rule must read FAIL there. A rule that
cannot be observed red is not a gate.
"""
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

PLAN, LEDGER = "plan", "ledger"
_TARGET = {
    PLAN: "loom-1.1-plan.md",
    LEDGER: "evidence/plan/obligations.tsv",
}
_FILES = (
    "loom-1.1-plan.md",
    "evidence/plan/obligations.tsv",
    "loom-1.0-decisions.md",
    "loom-1.0-spec.md",
)

MUTATIONS = [
    (
        "plan_obligations",
        "corrupt OBS-001's level to V4",
        LEDGER,
        lambda t: t.replace(
            "OBS-001\t1.2\tthe five levels A..E are closed and every declaration's level is one of them\tcheck\tV3\tM2",
            "OBS-001\t1.2\tthe five levels A..E are closed and every declaration's level is one of them\tcheck\tV4\tM2",
            1,
        ),
    ),
    (
        "plan_coverage",
        "unregister the DECLINED row OBS-008 from the honesty register",
        PLAN,
        lambda t: t.replace(
            "- **OBS-008, Theorem 2.1's evergreen character.**",
            "- **OBS-007, Theorem 2.1's evergreen character.**",
            1,
        ),
    ),
    (
        "plan_anchors",
        "repoint the plan's D-58 cite to the nonexistent D-99",
        PLAN,
        lambda t: t.replace(
            "## 3. The substrate: Lean 4 (D-58, ratified)",
            "## 3. The substrate: Lean 4 (D-99, ratified)",
            1,
        ),
    ),
    (
        "plan_milestones",
        "delete the M9 row from the milestone table",
        PLAN,
        lambda t: "\n".join(
            line
            for line in t.splitlines()
            if not line.startswith("| `M9` |")
        )
        + "\n",
    ),
    (
        "plan_pointers",
        "repoint OBS-002 from 1.3 to the nonexistent heading 1.99",
        LEDGER,
        lambda t: t.replace("OBS-002\t1.3\t", "OBS-002\t1.99\t", 1),
    ),
    (
        "plan_levels",
        "move OBS-010's V3 artifact to tools/totality.py",
        LEDGER,
        lambda t: t.replace(
            "OBS-010\t2.4\tevery call chain the D-51 discipline admits terminates\ttheorem\tV3\tM4\tloomcore/Totality.lean",
            "OBS-010\t2.4\tevery call chain the D-51 discipline admits terminates\ttheorem\tV3\tM4\ttools/totality.py",
            1,
        ),
    ),
]


def build_mutated_root(dst: Path, doc: str, transform):
    if dst.exists():
        shutil.rmtree(dst)
    dst.mkdir(parents=True)
    for name in _FILES:
        src = ROOT / name
        (dst / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(src, dst / name)
    target = dst / _TARGET[doc]
    target.write_text(transform(target.read_text(encoding="utf-8")), encoding="utf-8")
    return dst
