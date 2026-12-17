#!/usr/bin/env python3
"""mutations: one committed red observation per lint rule (the A14 discipline).

Each mutation copies the validated tree to a temporary root, applies exactly
one text change, and the named rule must read FAIL there. A rule that cannot
be observed red is a wall, not a rung.
"""
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

SPEC, SYNTAX, DECISIONS = "spec", "syntax", "decisions"
_TARGET = {
    SPEC: "loom-1.0-spec.md",
    SYNTAX: "loom-1.0-syntax.md",
    DECISIONS: "loom-1.0-decisions.md",
}

WRAP_RECURSION_FENCE = """
```loom
def count(xs : List) -> Int ! emit {
    match xs {
        List.Cons(head, tail) => count(wrap(tail))
        List.Nil => 0
    }
}
```
"""

MUTATIONS = [
    (
        "naming",
        "insert a TODO placeholder after the spec title",
        SPEC,
        lambda t: t.replace("# Loom 1.0\n", "# Loom 1.0\n\nTODO: finish this section\n", 1),
    ),
    (
        "status",
        "strip the [NORMATIVE] marker from section 5",
        SPEC,
        lambda t: t.replace(
            "## 5. [NORMATIVE] The program-visible touchpoint surface",
            "## 5. The program-visible touchpoint surface",
            1,
        ),
    ),
    (
        "sections",
        "renumber 6.15 to 6.14, duplicating 6.14",
        SPEC,
        lambda t: t.replace(
            "### 6.15 `Send`, `Sync`, and the initializer law",
            "### 6.14 `Send`, `Sync`, and the initializer law",
            1,
        ),
    ),
    (
        "sections",
        "empty the body of 6.11",
        SPEC,
        lambda t: t.replace(
            "### 6.11 What this section is not\n\n"
            "This section restates D-9's definitions and the closure D-47 records, and it adds no mechanism\n"
            "`[D-9]` `[D-47]`. The table of §6.10 is the one place an effect is defined, and an effect that\n"
            "appears in a row and is absent from the table is a defect and not a dialect choice `[D-47]`. The\n"
            "stage-0 subset is fixed at `emit` and `fail`, the stage-1 list is the remaining seven, and the\n"
            "split is §6.4's stage law read once, here `[D-20]` `[D-47]`. A tenth effect requires a decision\n"
            "entry and is not a dialect choice `[D-47]`.\n\n"
            "### 6.12",
            "### 6.11 What this section is not\n\n### 6.12",
            1,
        ),
    ),
    (
        "anchors",
        "repoint one [D-13] anchor at the nonexistent D-99",
        SPEC,
        lambda t: t.replace("[D-13]", "[D-99]", 1),
    ),
    (
        "decisions",
        "delete the Rejected line of D-13",
        DECISIONS,
        lambda t: t.replace("Rejected: a hidden stage coupling; a third stage.\n", "", 1),
    ),
    (
        "lattice",
        "blank one truth-table cell of row A",
        SPEC,
        lambda t: t.replace("| `A` | yes | no |", "| `A` | yes |  |", 1),
    ),
    (
        "tiers",
        "set the T3 stage cell to 'run time'",
        SPEC,
        lambda t: t.replace(
            "| `T3` | the host operating system's process loader | `trusted-host` | `G0` |",
            "| `T3` | the host operating system's process loader | `trusted-host` | run time |",
            1,
        ),
    ),
    (
        "tiers",
        "shrink the T5 gate set below T4's (break monotonicity)",
        SPEC,
        lambda t: t.replace("`g0`–`g3`", "`g0`", 1),
    ),
    (
        "touchpoints",
        "empty the Gate cell of row 5",
        SPEC,
        lambda t: t.replace(
            "| 5 | Region dynamic extent | NORMATIVE [D-13] | n/a | n/a | comp | comp | n/a | M2.8 |",
            "| 5 | Region dynamic extent | NORMATIVE [D-13] | n/a | n/a | comp | comp | n/a |  |",
            1,
        ),
    ),
    (
        "touchpoints",
        "blank one lattice cell of row 1",
        SPEC,
        lambda t: t.replace(
            "| 1 | `Int` size and overflow law | NORMATIVE [D-13] | comp | comp | comp | comp | n/a | §6.14 |",
            "| 1 | `Int` size and overflow law | NORMATIVE [D-13] | comp | comp | comp |  | n/a | §6.14 |",
            1,
        ),
    ),
    (
        "conversions",
        "point a shell cell at the unregistered cap 'teleport'",
        SPEC,
        lambda t: t.replace("cap=socket", "cap=teleport", 1),
    ),
    (
        "caps",
        "rename the cap 6 section to cap 9",
        SPEC,
        lambda t: t.replace("### 8.8 `cap 6`: records", "### 8.8 `cap 9`: records", 1),
    ),
    (
        "effects",
        "use the unregistered effect 'teleport' in a row",
        SYNTAX,
        lambda t: t.replace("Array(4, UInt8) ! net", "Array(4, UInt8) ! teleport", 1),
    ),
    (
        "grammar",
        "break fence 2's def signature (drop the return arrow)",
        SYNTAX,
        lambda t: t.replace("def area(s : Shape) -> Int {", "def area(s : Shape Int {", 1),
    ),
    (
        "keywords",
        "remove 'io' from the Keywords line",
        SYNTAX,
        lambda t: t.replace("instance io layout", "instance layout", 1),
    ),
    (
        "oneword",
        "reintroduce the retired word outside its retirement sentence",
        SPEC,
        lambda t: t.replace("Operators are `class` methods", "Operators are typeclass methods", 1),
    ),
    (
        "atomicity",
        "alter the pinned atomicity sentence",
        SPEC,
        lambda t: t.replace(
            "it is never observed partially evaluated",
            "it is never observed partially checked",
            1,
        ),
    ),
    (
        "totality",
        "append a stage-0 wrap-recursion fence (the D-51 falsifier)",
        SYNTAX,
        lambda t: t + WRAP_RECURSION_FENCE,
    ),
]


def build_mutated_root(dst: Path, doc: str, transform):
    """Copy the validated tree into dst and apply one mutation."""
    if dst.exists():
        shutil.rmtree(dst)
    dst.mkdir(parents=True)
    for name in ("loom-1.0-spec.md", "loom-1.0-syntax.md", "loom-1.0-decisions.md"):
        shutil.copy(ROOT / name, dst / name)
    shutil.copytree(ROOT / "evidence", dst / "evidence")
    target = dst / _TARGET[doc]
    target.write_text(transform(target.read_text(encoding="utf-8")), encoding="utf-8")
    return dst
