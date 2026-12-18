#!/usr/bin/env python3
"""m9goal_mutations: one committed falsifier per green micro-goal.

A goal that turns green must gain a falsifier here: a corruption of the
goal's own artifact that reddens exactly that goal's predicate (run by
tools/m9plan_falsify.py). Red-before-green holds evergreen: a green row
without a committed falsifier is a refused plan. At delivery only MG-015
(the mirror tier, delivered with this plan) is green, so it carries the
first entry; M9's implementation adds one entry per goal it turns green.

Each entry is (id, goal, description, document, transform), where id is
the register's mutation-goal locator and goal is the register row it
falsifies.
"""
from m9plan_mutations import MODEL

GOAL_MUTATIONS = [
    (
        "m9-mg-015-model-cell",
        "MG-015",
        "corrupt the committed model's injection gate cell to an added g8",
        MODEL,
        lambda t: t.replace("injection\tgate\tnone-g8-rejected", "injection\tgate\tg8-added", 1),
    ),
]
