#!/usr/bin/env python3
"""m3plan_mutations: one committed red observation per m3planlint rule.

Each mutation copies the gated set (the whole loom-1.0 tree) into a
temporary root, applies exactly one text change, and the named rule must
read FAIL there — and, per F-M3-5, exactly that rule: the mutated root
regenerates its manifest the way the discipline demands whenever a pinned
file changes, so a spread into m3_witness's live hash check cannot mask a
mutation's locality. A rule that cannot be observed red is not a gate.
"""
import hashlib
import shutil
from pathlib import Path

from m3plan_determinism import MANIFEST_FILES

ROOT = Path(__file__).resolve().parent.parent

M3PLAN, GOALS, MUT3, MODEL = "m3plan", "goals", "mut3", "model"
SYNTAX, EFFECTS, STATICS = "syntax", "effects", "statics"
RUNTIME, DUMPM3, REDM3 = "runtime", "dumpm3", "redm3"
LOOM, MANIFEST10 = "loom", "manifest10"
DOCS = {
    M3PLAN: "loom-1.1-M3-plan.md",
    GOALS: "evidence/plan/m3-microgoals.tsv",
    MUT3: "tools/m3plan_mutations.py",
    MODEL: "evidence/plan/m3-model.tsv",
    SYNTAX: "loomcore/Syntax.lean",
    EFFECTS: "loomcore/Effects.lean",
    STATICS: "loomcore/Statics.lean",
    RUNTIME: "loomcore/Runtime.lean",
    DUMPM3: "loomcore/DumpM3.lean",
    REDM3: "loomcore/RedM3.lean",
    LOOM: "loomcore/Loom.lean",
    MANIFEST10: "evidence/manifest.txt",
}

MUTATIONS = [
    (
        "m3_anchors",
        "repoint the M3 plan's first OBS-012 cite to the nonexistent OBS-099",
        M3PLAN,
        lambda t: t.replace("OBS-012", "OBS-099", 1),
    ),
    (
        "m3_goals",
        "point MG-002's test at the nonexistent tests/nonexistent.py",
        GOALS,
        lambda t: t.replace(
            "tests/test_m3plan.py::M3RegisterState::test_mg_002_state_matches_the_live_predicate",
            "tests/nonexistent.py::M3RegisterState::test_mg_002_state_matches_the_live_predicate",
            1,
        ),
    ),
    (
        "m3_ordering",
        "repoint MG-003's corpus red at the nonexistent obs-013-nonexistent.tsv",
        GOALS,
        lambda t: t.replace(
            "corpus:evidence/plan/m3-corpus/obs-013-let-alloc-row.tsv corpus:evidence/plan/m3-corpus/obs-027-io-stage0-row.tsv",
            "corpus:evidence/plan/m3-corpus/obs-013-nonexistent.tsv corpus:evidence/plan/m3-corpus/obs-027-io-stage0-row.tsv",
            1,
        ),
    ),
    (
        "m3_scope",
        "corrupt MG-003's discharge to OBS-055, which is outside M3's eleven",
        GOALS,
        lambda t: t.replace("OBS-013 OBS-027\ttests", "OBS-055\ttests", 1),
    ),
    (
        "m3_witness",
        "flip MG-014's state to red while its live predicate is green",
        GOALS,
        lambda t: t.replace("tools/m3model.py\tgreen", "tools/m3model.py\tred", 1),
    ),
    (
        "m3_mutations",
        "rename the committed m3_scope mutation so no mutation names it",
        MUT3,
        lambda t: t.replace('(\n        "m3_scope",', '(\n        "m3_scope_unused",', 1),
    ),
]


def regen_manifest(root: Path):
    """Regenerate the m3 manifest of a mutated root: the witness verifies
    every pinned hash live (F-M3-6), so a mutation of a pinned document
    must rehearse the manifest regeneration the real transition performs,
    or the stale hash would redden m3_witness and mask the mutation's own
    locality."""
    manifest = "".join(
        "%s  %s\n"
        % (hashlib.sha256((root / rel).read_bytes()).hexdigest(), rel)
        for rel in MANIFEST_FILES
        if (root / rel).exists()
    )
    (root / "evidence/plan/m3-manifest.txt").write_text(manifest, encoding="utf-8")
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
