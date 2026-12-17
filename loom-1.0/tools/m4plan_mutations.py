#!/usr/bin/env python3
"""m4plan_mutations: one committed red observation per m4planlint rule.

Each mutation copies the gated set (the whole loom-1.0 tree) into a
temporary root, applies exactly one text change, and the named rule must
read FAIL there — and, per the F-M3-5 discipline this set inherits, exactly
that rule: the mutated root regenerates its manifest the way the discipline
demands whenever a pinned file changes, so a spread into m4_witness's live
hash check cannot mask a mutation's locality. A rule that cannot be observed
red is not a gate.
"""
import hashlib
import shutil
from pathlib import Path

from m4plan_determinism import MANIFEST_FILES

ROOT = Path(__file__).resolve().parent.parent

M4PLAN, GOALS, MUT4, MODEL = "m4plan", "goals", "mut4", "model"
DOCS = {
    M4PLAN: "loom-1.1-M4-plan.md",
    GOALS: "evidence/plan/m4-microgoals.tsv",
    MUT4: "tools/m4plan_mutations.py",
    MODEL: "evidence/plan/m4-model.tsv",
}

MUTATIONS = [
    (
        "m4_anchors",
        "repoint the M4 plan's first OBS-009 cite to the nonexistent OBS-099",
        M4PLAN,
        lambda t: t.replace("OBS-009", "OBS-099", 1),
    ),
    (
        "m4_goals",
        "point MG-002's test at the nonexistent tests/nonexistent.py",
        GOALS,
        lambda t: t.replace(
            "tests/test_m4plan.py::M4RegisterState::test_mg_002_state_matches_the_live_predicate",
            "tests/nonexistent.py::M4RegisterState::test_mg_002_state_matches_the_live_predicate",
            1,
        ),
    ),
    (
        "m4_ordering",
        "repoint MG-001's corpus red at the nonexistent obs-009-nonexistent.tsv",
        GOALS,
        lambda t: t.replace(
            "corpus:evidence/plan/m4-corpus/obs-009-application-argument.tsv goal-red:MG-001",
            "corpus:evidence/plan/m4-corpus/obs-009-nonexistent.tsv goal-red:MG-001",
            1,
        ),
    ),
    (
        "m4_scope",
        "corrupt MG-001's discharge to OBS-055, which is outside M4's five",
        GOALS,
        lambda t: t.replace("OBS-009\ttests", "OBS-055\ttests", 1),
    ),
    (
        "m4_witness",
        "flip MG-011's state to red while its live predicate is green",
        GOALS,
        lambda t: t.replace("tools/m4model.py\tgreen", "tools/m4model.py\tred", 1),
    ),
    (
        "m4_mutations",
        "rename the committed m4_scope mutation so no mutation names it",
        MUT4,
        lambda t: t.replace('(\n        "m4_scope",', '(\n        "m4_scope_unused",', 1),
    ),
]


def regen_manifest(root: Path):
    """Regenerate the m4 manifest of a mutated root: the witness verifies
    every pinned hash live (the F-M3-6 discipline this set inherits), so a
    mutation of a pinned document must rehearse the manifest regeneration
    the real transition performs, or the stale hash would redden m4_witness
    and mask the mutation's own locality."""
    manifest = "".join(
        "%s  %s\n"
        % (hashlib.sha256((root / rel).read_bytes()).hexdigest(), rel)
        for rel in MANIFEST_FILES
        if (root / rel).exists()
    )
    (root / "evidence/plan/m4-manifest.txt").write_text(manifest, encoding="utf-8")
    return root


def build_mutated_root(dst: Path, doc: str, transform):
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(
        ROOT, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc")
    )
    target = dst / DOCS[doc]
    target.write_text(transform(target.read_text(encoding="utf-8")), encoding="utf-8")
    return regen_manifest(dst)
