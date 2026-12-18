#!/usr/bin/env python3
"""m9plan_mutations: one committed red observation per m9planlint rule.

Each mutation copies the gated set (the whole loom-1.0 tree) into a
temporary root, applies exactly one text change, and the named rule must
read FAIL there — and, per the F-M3-5 discipline this set inherits, exactly
that rule: the mutated root regenerates its manifest the way the discipline
demands whenever a pinned file changes, so a spread into m9_witness's live
hash check cannot mask a mutation's locality. A rule that cannot be observed
red is not a gate.
"""
import hashlib
import shutil
from pathlib import Path

from m9plan_determinism import MANIFEST_FILES

ROOT = Path(__file__).resolve().parent.parent

M9PLAN, GOALS, MUT9, MODEL = "m9plan", "goals", "mut9", "model"
DOCS = {
    M9PLAN: "loom-1.1-M9-plan.md",
    GOALS: "evidence/plan/m9-microgoals.tsv",
    MUT9: "tools/m9plan_mutations.py",
    MODEL: "evidence/plan/m9-model.tsv",
}

MUTATIONS = [
    (
        "m9_anchors",
        "repoint the M9 plan's first OBS-007 cite to the nonexistent OBS-099",
        M9PLAN,
        lambda t: t.replace("OBS-007", "OBS-099", 1),
    ),
    (
        "m9_goals",
        "point MG-002's test at the nonexistent tests/nonexistent.py",
        GOALS,
        lambda t: t.replace(
            "tests/test_m9plan.py::M9RegisterState::test_mg_002_state_matches_the_live_predicate",
            "tests/nonexistent.py::M9RegisterState::test_mg_002_state_matches_the_live_predicate",
            1,
        ),
    ),
    (
        "m9_ordering",
        "repoint MG-005's corpus red at the nonexistent obs-020-nonexistent.tsv",
        GOALS,
        lambda t: t.replace(
            "corpus:evidence/plan/m9-corpus/obs-020-trust-gate-g8.tsv goal-red:MG-005",
            "corpus:evidence/plan/m9-corpus/obs-020-nonexistent.tsv goal-red:MG-005",
            1,
        ),
    ),
    (
        "m9_scope",
        "corrupt MG-001's discharge to OBS-037, which is outside M9's five",
        GOALS,
        lambda t: t.replace("OBS-007\ttests", "OBS-037\ttests", 1),
    ),
    (
        "m9_witness",
        "flip MG-015's state to red while its live predicate is green",
        GOALS,
        lambda t: t.replace("tools/m9model.py\tgreen", "tools/m9model.py\tred", 1),
    ),
    (
        "m9_mutations",
        "rename the committed m9_scope mutation so no mutation names it",
        MUT9,
        lambda t: t.replace('(\n        "m9_scope",', '(\n        "m9_scope_unused",', 1),
    ),
]


def regen_manifest(root: Path):
    """Regenerate the m9 manifest of a mutated root: the witness verifies
    every pinned hash live (the F-M3-6 discipline this set inherits), so a
    mutation of a pinned document must rehearse the manifest regeneration
    the real transition performs, or the stale hash would redden m9_witness
    and mask the mutation's own locality."""
    manifest = "".join(
        "%s  %s\n"
        % (hashlib.sha256((root / rel).read_bytes()).hexdigest(), rel)
        for rel in MANIFEST_FILES
        if (root / rel).exists()
    )
    (root / "evidence/plan/m9-manifest.txt").write_text(manifest, encoding="utf-8")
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
