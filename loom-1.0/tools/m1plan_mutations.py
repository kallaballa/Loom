#!/usr/bin/env python3
"""m1plan_mutations: one committed red observation per m1planlint rule.

Each mutation copies the gated set (the whole loom-1.0 tree) into a
temporary root, applies exactly one text change, and the named rule must
read FAIL there. A rule that cannot be observed red is not a gate. The
witness mutation is the historical F-M1-1 defect itself: the ledger's
dangling `dialect` pointer, reintroduced.
"""
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

M1PLAN, GOALS, LEDGER, MUTATIONS, AXIOMS = "m1plan", "goals", "ledger", "mutations", "axioms"
DOCS = {
    M1PLAN: "loom-1.1-M1-plan.md",
    GOALS: "evidence/plan/m1-microgoals.tsv",
    LEDGER: "evidence/plan/obligations.tsv",
    MUTATIONS: "tools/m1plan_mutations.py",
    AXIOMS: "evidence/plan/axioms.tsv",
}

MUTATIONS = [
    (
        "m1_anchors",
        "repoint the M1 plan's OBS-024 cite to the nonexistent OBS-099",
        M1PLAN,
        lambda t: t.replace("`OBS-024`", "`OBS-099`", 1),
    ),
    (
        "m1_goals",
        "point MG-007's artifact at the nonexistent tools/nonexistent.py",
        GOALS,
        lambda t: t.replace(
            "test_exit_2_on_an_unknown_rule\ttools/planlint.py\tthe CLI contract",
            "test_exit_2_on_an_unknown_rule\ttools/nonexistent.py\tthe CLI contract",
            1,
        ),
    ),
    (
        "m1_ordering",
        "repoint MG-002's red at the nonexistent planlint rule plan_nonexistent",
        GOALS,
        lambda t: t.replace(
            "mutation-plan:plan_pointers", "mutation-plan:plan_nonexistent", 1
        ),
    ),
    (
        "m1_scope",
        "move MG-005's artifact to README.md so loom-1.1-plan.md is reached by no goal",
        GOALS,
        lambda t: t.replace(
            "\tloom-1.1-plan.md\tsection coverage",
            "\tREADME.md\tsection coverage",
            1,
        ),
    ),
    (
        "m1_witness",
        "reintroduce the historical dangling OBS-024 artifact 'rule dialect' (F-M1-1)",
        LEDGER,
        lambda t: t.replace(
            "tools/loomlint.py rule grammar", "tools/loomlint.py rule dialect", 1
        ),
    ),
    (
        "m1_mutations",
        "rename the committed m1_scope mutation so no mutation names it",
        MUTATIONS,
        lambda t: t.replace('(\n        "m1_scope",', '(\n        "m1_scope_unused",', 1),
    ),
]


def build_mutated_root(dst: Path, doc: str, transform):
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(
        ROOT, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc")
    )
    target = dst / DOCS[doc]
    target.write_text(transform(target.read_text(encoding="utf-8")), encoding="utf-8")
    return dst
