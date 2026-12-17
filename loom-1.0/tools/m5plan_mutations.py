#!/usr/bin/env python3
"""m5plan_mutations: one committed red observation per m5planlint rule.

Each mutation copies the gated set (the whole loom-1.0 tree) into a
temporary root, applies exactly one text change, and the named rule must
read FAIL there — and, per the F-M3-5 discipline this set inherits, exactly
that rule: the mutated root regenerates its manifest the way the discipline
demands whenever a pinned file changes, so a spread into m5_witness's live
hash check cannot mask a mutation's locality. A rule that cannot be observed
red is not a gate.
"""
import hashlib
import shutil
from pathlib import Path

from m5plan_determinism import MANIFEST_FILES

ROOT = Path(__file__).resolve().parent.parent

M5PLAN, GOALS, MUT5, MODEL = "m5plan", "goals", "mut5", "model"
DOCS = {
    M5PLAN: "loom-1.1-M5-plan.md",
    GOALS: "evidence/plan/m5-microgoals.tsv",
    MUT5: "tools/m5plan_mutations.py",
    MODEL: "evidence/plan/m5-model.tsv",
}

MUTATIONS = [
    (
        "m5_anchors",
        "repoint the M5 plan's first OBS-025 cite to the nonexistent OBS-099",
        M5PLAN,
        lambda t: t.replace("OBS-025", "OBS-099", 1),
    ),
    (
        "m5_goals",
        "point MG-002's test at the nonexistent tests/nonexistent.py",
        GOALS,
        lambda t: t.replace(
            "tests/test_m5plan.py::M5RegisterState::test_mg_002_state_matches_the_live_predicate",
            "tests/nonexistent.py::M5RegisterState::test_mg_002_state_matches_the_live_predicate",
            1,
        ),
    ),
    (
        "m5_ordering",
        "repoint MG-001's corpus red at the nonexistent obs-025-nonexistent.tsv",
        GOALS,
        lambda t: t.replace(
            "corpus:evidence/plan/m5-corpus/obs-025-copy-constructor.tsv goal-red:MG-001",
            "corpus:evidence/plan/m5-corpus/obs-025-nonexistent.tsv goal-red:MG-001",
            1,
        ),
    ),
    (
        "m5_scope",
        "corrupt MG-001's discharge to OBS-055, which is outside M5's five",
        GOALS,
        lambda t: t.replace("OBS-025\ttests", "OBS-055\ttests", 1),
    ),
    (
        "m5_witness",
        "flip MG-011's state to red while its live predicate is green",
        GOALS,
        lambda t: t.replace("tools/m5model.py\tgreen", "tools/m5model.py\tred", 1),
    ),
    (
        "m5_mutations",
        "rename the committed m5_scope mutation so no mutation names it",
        MUT5,
        lambda t: t.replace('(\n        "m5_scope",', '(\n        "m5_scope_unused",', 1),
    ),
]


def regen_manifest(root: Path):
    """Regenerate the m5 manifest of a mutated root: the witness verifies
    every pinned hash live (the F-M3-6 discipline this set inherits), so a
    mutation of a pinned document must rehearse the manifest regeneration
    the real transition performs, or the stale hash would redden m5_witness
    and mask the mutation's own locality."""
    manifest = "".join(
        "%s  %s\n"
        % (hashlib.sha256((root / rel).read_bytes()).hexdigest(), rel)
        for rel in MANIFEST_FILES
        if (root / rel).exists()
    )
    (root / "evidence/plan/m5-manifest.txt").write_text(manifest, encoding="utf-8")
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
