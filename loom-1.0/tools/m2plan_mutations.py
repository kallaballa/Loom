#!/usr/bin/env python3
"""m2plan_mutations: one committed red observation per m2planlint rule.

Each mutation copies the gated set (the whole loom-1.0 tree) into a
temporary root, applies exactly one text change, and the named rule must
read FAIL there. A rule that cannot be observed red is not a gate.
"""
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

M2PLAN, GOALS, MUT2, MODEL = "m2plan", "goals", "mut2", "model"
LAKEFILE, LATTICE, DUMP, RED, LOOM, MANIFEST10 = (
    "lakefile", "lattice", "dump", "red", "loom", "manifest10",
)
DOCS = {
    M2PLAN: "loom-1.1-M2-plan.md",
    GOALS: "evidence/plan/m2-microgoals.tsv",
    MUT2: "tools/m2plan_mutations.py",
    MODEL: "evidence/plan/m2-model.tsv",
    LAKEFILE: "loomcore/lakefile.toml",
    LATTICE: "loomcore/Lattice.lean",
    DUMP: "loomcore/Dump.lean",
    RED: "loomcore/Red.lean",
    LOOM: "loomcore/Loom.lean",
    MANIFEST10: "evidence/manifest.txt",
}

MUTATIONS = [
    (
        "m2_anchors",
        "repoint the M2 plan's first OBS-003 cite to the nonexistent OBS-099",
        M2PLAN,
        lambda t: t.replace("OBS-003", "OBS-099", 1),
    ),
    (
        "m2_goals",
        "point MG-005's test at the nonexistent tests/nonexistent.py",
        GOALS,
        lambda t: t.replace(
            "tests/test_m2plan.py::M2RegisterState::test_mg_005_state_matches_the_live_predicate",
            "tests/nonexistent.py::M2RegisterState::test_mg_005_state_matches_the_live_predicate",
            1,
        ),
    ),
    (
        "m2_ordering",
        "repoint MG-002's corpus red at the nonexistent obs-001-nonexistent.tsv",
        GOALS,
        lambda t: t.replace(
            "corpus:evidence/plan/m2-corpus/obs-001-sixth-level.tsv",
            "corpus:evidence/plan/m2-corpus/obs-001-nonexistent.tsv",
            1,
        ),
    ),
    (
        "m2_scope",
        "corrupt MG-006's discharge to OBS-055, which is outside M2's nine",
        GOALS,
        lambda t: t.replace("OBS-005 exit:redcases", "OBS-055 exit:redcases", 1),
    ),
    (
        "m2_witness",
        "flip MG-011's state to red while its live predicate is green",
        GOALS,
        lambda t: t.replace("tools/m2model.py\tgreen", "tools/m2model.py\tred", 1),
    ),
    (
        "m2_mutations",
        "rename the committed m2_scope mutation so no mutation names it",
        MUT2,
        lambda t: t.replace('(\n        "m2_scope",', '(\n        "m2_scope_unused",', 1),
    ),
]


def build_mutated_root(dst: Path, doc: str, transform):
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(
        ROOT, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".lake")
    )
    target = dst / DOCS[doc]
    target.write_text(transform(target.read_text(encoding="utf-8")), encoding="utf-8")
    return dst
