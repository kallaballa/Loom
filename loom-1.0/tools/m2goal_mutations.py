#!/usr/bin/env python3
"""m2goal_mutations: one committed falsifier per green micro-goal.

A goal that turns green must gain a falsifier here: a corruption of the
goal's own artifact that reddens exactly that goal's predicate (run by
tools/m2plan_falsify.py). Red-before-green holds evergreen: a green row
without a committed falsifier is a refused plan. MG-011 (the mirror tier)
was delivered green with the plan; M2's implementation added the other
thirteen when it turned the register green.

Each entry is (id, goal, description, document, transform), where id is
the register's mutation-goal locator and goal is the register row it
falsifies.
"""
from m2plan_mutations import (
    MODEL,
    LAKEFILE,
    LATTICE,
    DUMP,
    RED,
    LOOM,
    MANIFEST10,
)

GOAL_MUTATIONS = [
    (
        "m2-mg-011-model-count",
        "MG-011",
        "corrupt the committed model's vocab cluster count to 7 (a closure "
        "violation the canonical rendering does not print, so the falsifier "
        "reddens the mirror tier and nothing else)",
        MODEL,
        lambda t: t.replace("vocab\tcluster count\t6", "vocab\tcluster count\t7", 1),
    ),
    (
        "m2-mg-001-scaffold",
        "MG-001",
        "corrupt the pinned scaffold's lakefile so lake build cannot parse it",
        LAKEFILE,
        lambda t: t.replace('defaultTargets = ["Loom"]', 'defaultTargets = ["Loom"', 1),
    ),
    (
        "m2-mg-002-levelof",
        "MG-002",
        "rename Lattice.lean's levelOf so OBS-001's totality is no longer stated",
        LATTICE,
        lambda t: t.replace("def levelOf", "def level_of", 1),
    ),
    (
        "m2-mg-003-truth-cells",
        "MG-003",
        "corrupt the dump's truth-cell rendering so the ten cells do not match the model",
        DUMP,
        lambda t: t.replace('"truth: " ++ levelName l', '"truth:  " ++ levelName l', 1),
    ),
    (
        "m2-mg-004-stage-uniformity",
        "MG-004",
        "rename theorem stage_uniformity so Theorem 1.1 is no longer stated",
        LATTICE,
        lambda t: t.replace(
            "theorem stage_uniformity", "theorem stage_uniformity_renamed", 1
        ),
    ),
    (
        "m2-mg-005-refclasses",
        "MG-005",
        "corrupt the dump's refcount-class line so it does not match the model",
        DUMP,
        lambda t: t.replace('"refclasses: " ++', '"refclasses:  " ++', 1),
    ),
    (
        "m2-mg-006-epochs",
        "MG-006",
        "corrupt the dump's epoch line so the four epochs do not match the model",
        DUMP,
        lambda t: t.replace('"epochs: " ++', '"epochs:  " ++', 1),
    ),
    (
        "m2-mg-007-closure",
        "MG-007",
        "rename theorem closure_by_construction so Theorem 1.2 is no longer stated",
        LATTICE,
        lambda t: t.replace(
            "theorem closure_by_construction", "theorem closure_by_construction_renamed", 1
        ),
    ),
    (
        "m2-mg-008-tier-grid",
        "MG-008",
        "corrupt the dump's tier lines so the nine rungs do not match the model",
        DUMP,
        lambda t: t.replace('"tier: " ++', '"tier:  " ++', 1),
    ),
    (
        "m2-mg-009-atom-reflex",
        "MG-009",
        "corrupt the dump's atom-reflex line so the six words do not match the model",
        DUMP,
        lambda t: t.replace('"vocab: atom-reflex "', '"vocab: atom-reflex  "', 1),
    ),
    (
        "m2-mg-010-image-epoch",
        "MG-010",
        "corrupt the dump's image line so it no longer places image at binary",
        DUMP,
        lambda t: t.replace('"vocab: image "', '"vocab: image  "', 1),
    ),
    (
        "m2-mg-012-red-cases",
        "MG-012",
        "drop the committed red case obs-003 from Red.lean",
        RED,
        lambda t: t.replace("red_case_obs_003", "red_case_003", 1),
    ),
    (
        "m2-mg-013-unregistered-axiom",
        "MG-013",
        "add an unregistered axiom to loomcore/Loom.lean",
        LOOM,
        lambda t: t + "\naxiom loom_evil_interface : Nat\n",
    ),
    (
        "m2-mg-014-exit-audit",
        "MG-014",
        "corrupt the 1.0 manifest the exit audit verifies so it cannot verify",
        MANIFEST10,
        lambda t: t.replace(
            "  loom-1.0-spec.md\n", "  loom-1.0-spec-missing.md\n", 1
        ),
    ),
]
