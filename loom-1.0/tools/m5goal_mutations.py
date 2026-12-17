#!/usr/bin/env python3
"""m5goal_mutations: one committed falsifier per green micro-goal.

A goal that turns green must gain a falsifier here: a corruption of the
goal's own artifact that reddens exactly that goal's predicate (run by
tools/m5plan_falsify.py). Red-before-green holds evergreen: a green row
without a committed falsifier is a refused plan. At delivery only MG-011
(the mirror tier, delivered with this plan) is green, so it carries the
first entry; M5's implementation adds one entry per goal it turns green.

Each entry is (id, goal, description, document, transform), where id is
the register's mutation-goal locator and goal is the register row it
falsifies.
"""
from m5plan_mutations import MODEL

GOAL_MUTATIONS = [
    (
        "m5-mg-011-model-cell",
        "MG-011",
        "corrupt the committed model's hygiene escape-hatch to ambient-capture",
        MODEL,
        lambda t: t.replace("hygiene\tescape-hatch\tnone", "hygiene\tescape-hatch\tambient-capture", 1),
    ),
]
