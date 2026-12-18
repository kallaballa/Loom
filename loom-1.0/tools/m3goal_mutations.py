#!/usr/bin/env python3
"""m3goal_mutations: one committed falsifier per green micro-goal.

A goal that turns green must gain a falsifier here: a corruption of the
goal's own artifact that reddens exactly that goal's predicate (run by
tools/m3plan_falsify.py). Red-before-green holds evergreen: a green row
without a committed falsifier is a refused plan. MG-014 (the mirror
tier) was delivered green with the plan; M3's implementation added the
other fifteen when it turned the register green.

Each entry is (id, goal, description, document, transform), where id is
the register's mutation-goal locator and goal is the register row it
falsifies. Every corruption is surgical: it must redden its own goal
and leave every other green goal green, so no falsifier breaks the
`lake build` or rewrites a rendering another goal checks.
"""
from m3plan_mutations import (
    MODEL,
    SYNTAX,
    EFFECTS,
    STATICS,
    RUNTIME,
    DUMPM3,
    REDM3,
    MANIFEST10,
)

GOAL_MUTATIONS = [
    (
        "m3-mg-001-list-effect-row",
        "MG-001",
        "double-space Syntax.lean's List Effect so the ordered-row law is no longer stated",
        SYNTAX,
        lambda t: t.replace("List Effect", "List  Effect"),
    ),
    (
        "m3-mg-002-effects-line",
        "MG-002",
        "corrupt the dump's effects line so the closed nine do not match the model",
        DUMPM3,
        lambda t: t.replace('"effects: " ++ joined effectNames', '"effects:  " ++ joined effectNames', 1),
    ),
    (
        "m3-mg-003-stage0-line",
        "MG-003",
        "corrupt the dump's stage0 line so the stage-0 subset does not match the model",
        DUMPM3,
        lambda t: t.replace('"stage0: " ++ joined stage0EffectNames', '"stage0:  " ++ joined stage0EffectNames', 1),
    ),
    (
        "m3-mg-004-stage0-closure",
        "MG-004",
        "double-space Statics.lean's stage0_closure statement so the theorem is no longer stated",
        STATICS,
        lambda t: t.replace(
            "theorem stage0_closure", "theorem  stage0_closure", 1
        ),
    ),
    (
        "m3-mg-005-typechecking",
        "MG-005",
        "double-space Statics.lean's typechecking_decidable statement so the theorem is no longer stated",
        STATICS,
        lambda t: t.replace(
            "theorem typechecking_decidable", "theorem  typechecking_decidable", 1
        ),
    ),
    (
        "m3-mg-006-downward",
        "MG-006",
        "double-space Statics.lean's downward_dependence statement so the theorem is no longer stated",
        STATICS,
        lambda t: t.replace(
            "theorem downward_dependence", "theorem  downward_dependence", 1
        ),
    ),
    (
        "m3-mg-007-fin-boundary",
        "MG-007",
        "corrupt the dump's fin line so the checked boundary does not match the model",
        DUMPM3,
        lambda t: t.replace(
            '"fin: boundary " ++ joined checkedBoundaryNames',
            '"fin: boundary  " ++ joined checkedBoundaryNames', 1),
    ),
    (
        "m3-mg-008-name-infix",
        "MG-008",
        "corrupt the dump's ident line so the identifier positions do not match the model",
        DUMPM3,
        lambda t: t.replace(
            '"ident: Name declared Infix elaborates disjoint yes declaration none"',
            '"ident: Name declared Infix elaborates disjoint yes declaration  none"', 1),
    ),
    (
        "m3-mg-009-row-empty-pure",
        "MG-009",
        "corrupt the dump's purity line so the purity claim does not match the model",
        DUMPM3,
        lambda t: t.replace(
            '"purity: no-row pure enforcement checked omitted refused"',
            '"purity: no-row pure enforcement checked omitted  refused"', 1),
    ),
    (
        "m3-mg-010-row-omission",
        "MG-010",
        "double-space Effects.lean's row_omission_refused statement so the theorem is no longer stated",
        EFFECTS,
        lambda t: t.replace(
            "theorem row_omission_refused", "theorem  row_omission_refused", 1
        ),
    ),
    (
        "m3-mg-011-conv-line",
        "MG-011",
        "corrupt the dump's conv line so the interconversion does not match the model",
        DUMPM3,
        lambda t: t.replace(
            '"conv: free to_result named ok implicit none"',
            '"conv: free  to_result named ok implicit none"', 1),
    ),
    (
        "m3-mg-012-unregistered-axiom",
        "MG-012",
        "add an unregistered axiom to loomcore/Runtime.lean so the axiom gate refuses it",
        RUNTIME,
        lambda t: t + "\naxiom loom_evil_interface : Nat\n",
    ),
    (
        "m3-mg-013-stage2-line",
        "MG-013",
        "corrupt the dump's stage2 line so the G2 claim does not match the model",
        DUMPM3,
        lambda t: t.replace('"stage2: no"', '"stage2:  no"', 1),
    ),
    (
        "m3-mg-014-model-cell",
        "MG-014",
        "corrupt the committed model's interconversion direction to an implicit result-to-option coercion",
        MODEL,
        lambda t: t.replace("conv\timplicit-coercion\tnone", "conv\timplicit-coercion\tresult-to-option", 1),
    ),
    (
        "m3-mg-015-red-case",
        "MG-015",
        "drop the committed red case obs-012 from RedM3.lean",
        REDM3,
        lambda t: t.replace("red_case_m3_obs_012", "red_case_m3_obs_12", 1),
    ),
    (
        "m3-mg-016-exit-audit",
        "MG-016",
        "corrupt the 1.0 manifest the exit audit verifies so it cannot verify",
        MANIFEST10,
        lambda t: t.replace(
            "  loom-1.0-spec.md\n", "  loom-1.0-spec-missing.md\n", 1
        ),
    ),
]
