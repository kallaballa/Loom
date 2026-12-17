#!/usr/bin/env python3
"""m3goal_mutations: one committed falsifier per green micro-goal.

A goal that turns green must gain a falsifier here: a corruption of the
goal's own artifact that reddens exactly that goal's predicate (run by
tools/m3plan_falsify.py). Red-before-green holds evergreen: a green row
without a committed falsifier is a refused plan. At delivery only MG-014
(the mirror tier, delivered with this plan) is green, so it carries the
first entry; M3's implementation adds one entry per goal it turns green.

Each entry is (id, goal, description, document, transform), where id is
the register's mutation-goal locator and goal is the register row it
falsifies.
"""
from m3plan_mutations import MODEL

GOAL_MUTATIONS = [
    (
        "m3-mg-014-model-cell",
        "MG-014",
        "corrupt the committed model's interconversion direction to an implicit result-to-option coercion",
        MODEL,
        lambda t: t.replace("conv\timplicit-coercion\tnone", "conv\timplicit-coercion\tresult-to-option", 1),
    ),
]
