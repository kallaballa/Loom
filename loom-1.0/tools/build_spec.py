#!/usr/bin/env python3
"""build_spec: derive the validated loom-1.0-spec.md from the pristine upload.

Deterministic: every edit is an exact-match replacement asserted to occur
exactly once. Running this script twice produces byte-identical output.
Each repair is recorded in loom-1.0-decisions.md (D-47..D-56).
"""
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "loom-1.0-src" / "loom-1.0-spec.orig.md"
DST = Path(__file__).resolve().parent.parent / "loom-1.0-spec.md"

EDITS = []


def edit(eid, old, new, count=1):
    EDITS.append((eid, old, new, count))


# --- §1 carries a status marker (D-54); must run before the header block ----
edit(
    "E01-section1-marker",
    "## 1. The trust lattice: stages, compilation levels, refcount classes, and epochs",
    "## 1. [NORMATIVE] The trust lattice: stages, compilation levels, refcount classes, and epochs",
)

# --- validation header block after the title -------------------------------
edit(
    "E02-validation-header",
    "# Loom 1.0\n\n## 1. [NORMATIVE] The trust lattice",
    "# Loom 1.0\n\n**Validated revision (2026-12-17).** This document is the validated Loom 1.0\n"
    "specification. Its gate set is `tools/loomlint.py` and its reference parser is\n"
    "`tools/loomparse.py`; the green run is `evidence/gate-all.txt`, the red observations are\n"
    "`evidence/falsifiers.txt`, and the run against the pre-validation documents is\n"
    "`evidence/gate-baseline.txt`. Two runs of the gate set produce byte-identical output\n"
    "(`evidence/gate-determinism.txt`) `[D-52]` `[D-54]`.\n\n"
    "## 1. [NORMATIVE] The trust lattice",
)

# --- stray duplicated line in §2.9 (views) ---------------------------------
edit(
    "E03-stray-attribute-line",
    "attribute `[D-23]`.\n\nattribute `[D-23]`.\n\nThe aliasing law",
    "attribute `[D-23]`.\n\nThe aliasing law",
)

# --- renumber: emission order 2.9 -> 2.10, image vocabulary 2.10 -> 2.11 ---
edit(
    "E04-renumber-emission",
    "### 2.9 Emission order is total, and it is pinned at execute-time granularity\n",
    "### 2.10 Emission order is total, and it is pinned at execute-time granularity\n",
)
edit(
    "E05-renumber-image",
    "### 2.10 The image vocabulary: one word, one meaning",
    "### 2.11 The image vocabulary: one word, one meaning",
)

# --- §2.3: the conditional-form sentence (D-14) ------------------------------
edit(
    "E06-theorem-conditional",
    "The proof is honest about its own scope: it establishes the claim *under* `S1`–`S4`, and it is the\nevergreen list in 2.2, not this proof, that carries the maintenance obligation `[D-14]`.",
    "The proof is honest about its own scope: it establishes the claim *under* `S1`–`S4`, and it is the\nevergreen list in 2.2, not this proof, that carries the maintenance obligation `[D-14]`.\n\n"
    "Theorem 2.1 is the conditional form of §2's invariant: it holds exactly while the closure of\n"
    "Theorem 1.2 holds of the implementation, and a citation of the theorem is not a report that the\n"
    "unconditional claim is proven `[D-14]`.",
)

# --- §2.4: the totality discipline made precise (D-51) -----------------------
edit(
    "E07-totality-discipline",
    "Stage-0 evaluation admits structural recursion only, and no general recursion `[D-28]`. A stage-0\ncall is structural when an argument it passes drops through a binder a `match` arm introduced, and\nit is general otherwise `[D-28]`. A stage-0 function is refused when a general call chain returns to\nits own head with an unchanged argument `[D-28]`. The discipline is checkable and it is checked:\n`spec-lint --rule totality` reads the stage-0 examples in `loom-1.0-syntax.md`, refuses a stage-0\ncall chain that returns to its own head with an argument that has not dropped, and prints the limit\nof that refusal beside every verdict `[D-28]`.",
    "Stage-0 evaluation admits structural recursion only, and no general recursion `[D-28]`. The\n"
    "discipline is a rule over the syntactic shape of a stage-0 call, and it is stated precisely,\n"
    "because a discipline that is stated loosely cannot be checked `[D-28]` `[D-51]`.\n\n"
    "**A stage-0 call is structural when the argument it passes is a bare variable that a pattern of\n"
    "an enclosing `match` arm introduced, and the scrutinee of that `match` is itself a bare variable:\n"
    "a parameter of the function or a variable an earlier structural call in the same chain introduced\n"
    "`[D-51]`.** Any other argument makes the call general: an application, an operator expression, a\n"
    "literal, a field access, a subscript, or a bare variable that no `match` pattern of the function\n"
    "introduced `[D-51]`. A stage-0 function is refused when a general call chain returns to its own\n"
    "head `[D-51]`.\n\n"
    "**The wrapper case is the discipline's falsifier, and it is refused `[D-51]`.** A function defined\n"
    "as `match x { C(y) => f(wrap(y)) }`, with `wrap(y)` a function that rebuilds `C(y)`, loops\n"
    "forever, and its argument is an application and not a bare binder, so the discipline refuses it\n"
    "`[D-51]`. A rule that admitted applications of binders would admit this loop, and a rule that\n"
    "cannot name its own falsifier is not a totality discipline `[D-51]`.\n\n"
    "**The discipline is sound because the subterm relation is well-founded `[D-51]`.** Every admitted\n"
    "call passes a strict pattern-subterm of the previous argument, the values of an inductive type\n"
    "are finite, and a strictly descending chain inside a finite value is finite, so every call chain\n"
    "the discipline admits terminates `[D-51]`. The discipline does not prove a measure and does not\n"
    "need one: the descent is read off the source, and the refusal of every other shape is what makes\n"
    "the reading sound `[D-28]` `[D-51]`.\n\n"
    "**The stated limit: stage 0 does not recurse on `Int` `[D-51]`.** `Int` is not inductive,\n"
    "`f(n - 1)` is an operator expression and is refused, and stage-0 iteration is therefore over\n"
    "inductive data only. That is the deliberate trade of this discipline: no fuel, no termination\n"
    "analysis, and no integer recursion at stage 0, in exchange for a check that is decidable,\n"
    "deterministic and cacheable `[D-28]` `[D-51]`. A stage-0 table whose size is computed by integer\n"
    "recursion is outside this discipline, and that fact is a limit of this specification and not a\n"
    "licence to relax it `[D-51]`.\n\n"
    "The consequence the governing document already claims follows from the discipline and not from\n"
    "the check: compilation terminates, and type checking is decidable `[D-28]`. Stage-0 evaluation\n"
    "is therefore deterministic and cacheable, and stage 1 remains the stage that permits general\n"
    "recursion and the full effect system `[D-28]`.",
)

edit(
    "E08-totality-check",
    "**Limit, stated rather than hidden `[D-28]`.** The rule refuses the repeat-without-progress shape;\nit does not prove a termination measure `[D-28]`. What carries the argument is the `match` binder's\nown decrease, read off the source, and not a number the language supplies `[D-28]`.",
    "The discipline is checkable and it is checked: `spec-lint --rule totality` reads the stage-0\n"
    "definitions of the worked examples, refuses a cyclic stage-0 call chain whose argument is not a\n"
    "bare pattern binder, and prints the limit of that refusal beside every verdict `[D-28]`\n"
    "`[D-51]`.",
)

# --- §2.6: the Fin literal's bound (D-56) -----------------------------------
edit(
    "E09-fin-literal-bound",
    "Its bound is decided\nduring stage-0 evaluation at the level §2.5 fixes, and an argument that is out of range is therefore\na type error and not a refusal at run time `[D-7]` `[D-13]`.",
    "Its bound is decided\nduring stage-0 evaluation at the level §2.5 fixes, and an argument that is out of range is therefore\na type error and not a refusal at run time `[D-7]` `[D-13]`.\n\n"
    "**The literal writes the value and not the bound `[D-56]`.** `Fin(0)` does not spell `n`: the\n"
    "bound is fixed by the use's type, and a use that does not fix `n` is a type error and not an\n"
    "inference `[D-56]`. The two constructors therefore compose: `Fin.wrap` answers a run-time `Int` at\n"
    "a known `n`, and the literal answers a stage-0 value at the `n` the use fixes `[D-7]` `[D-56]`.",
)

# --- §2.8: retire the word `typeclass` (D-22) --------------------------------
edit(
    "E10-trait-keyword-note",
    "The six senses above are the senses the language carries, and\nD-4's one mechanism is the mechanism the whole atom cluster elaborates to `[D-22]` `[D-4]`.",
    "The six senses above are the senses the language carries, and\nD-4's one mechanism is the mechanism the whole atom cluster elaborates to `[D-22]` `[D-4]`.\n\n"
    "The surface keyword for a `trait` is `class`, and the word `typeclass` is a retired name for this\n"
    "one mechanism: it names no second mechanism and it never appears in this specification `[D-22]`.\n"
    "A document that uses the retired name is a defect and not a synonym `[D-22]`.",
)

# --- §5.4: rows 1, 9, 10, 12 get real owners (D-49, D-50) ---------------------
edit(
    "E11-row1-gate",
    "| 1 | `Int` size and overflow law | NORMATIVE [D-13] | comp | comp | comp | comp | n/a | M7.4 |",
    "| 1 | `Int` size and overflow law | NORMATIVE [D-13] | comp | comp | comp | comp | n/a | §6.14 |",
)
edit(
    "E12-row9-gate",
    "| 9 | `Send` / `Sync` crossing | NORMATIVE [D-13] | comp | comp | comp | comp | n/a | M7.4 |",
    "| 9 | `Send` / `Sync` crossing | NORMATIVE [D-13] | comp | comp | comp | comp | n/a | §6.15 |",
)
edit(
    "E13-row10-gate",
    "| 10 | Initializers | NORMATIVE [D-13] | n/a | n/a | comp | comp | bin | M7.4 |",
    "| 10 | Initializers | NORMATIVE [D-13] | n/a | n/a | comp | comp | bin | §6.15 |",
)
edit(
    "E14-row12-gate",
    "| 12 | Destructors (deterministic destruction) | NORMATIVE [D-13] | comp | comp | comp | comp | n/a | M7.4 |",
    "| 12 | Destructors (deterministic destruction) | NORMATIVE [D-13] | comp | comp | comp | comp | n/a | §6.2 |",
)

# --- §5.7: R2 measured 44/44, R3 deferral closed ------------------------------
edit(
    "E15-r2-44of44",
    "**R2 — the normative text is self-contained.** A touchpoint is applied from one file: the task its `Gate:` cell names must cite `loom-1.0-spec.md` in that task's own `Files` line, so applying the row never requires opening a second document `[D-13]`. Measured: 40 of 44 rows. Four rows (1, 9, 10 and 12) name M7.4, the adjudication task, whose `Files` line cites the decision log rather than this file; they are recorded as the open gap, and their adjudication belongs to M7.4 `[D-13]`.",
    "**R2 — the normative text is self-contained.** A touchpoint is applied from one file: a row's\n"
    "`Gate:` cell names either a section of this file or a task whose own `Files` line cites\n"
    "`loom-1.0-spec.md`, so applying the row never requires opening a second document `[D-13]`.\n"
    "Measured: 44 of 44 rows. The four rows (1, 9, 10 and 12) that named the adjudication task M7.4\n"
    "are owned by §6.14, §6.15 and §6.2, so no row's application crosses a file boundary `[D-49]`\n"
    "`[D-50]`.",
)
edit(
    "E16-r3-closed",
    "**R3 — the SLO is an objective and not a theorem.** Cross-file application is *allowed* at a navigation cost, so R2's target of 1.0 is **deferred** while those four rows remain, and is not claimed `[D-13]`.",
    "**R3 — the deferral is closed.** The deferral R3 carried existed only while those four rows\n"
    "remained; they are resolved by this revision, R2's target of 1.0 is met, and the deferral is\n"
    "closed rather than renegotiated `[D-49]` `[D-50]`.",
)

# --- §6.1 and §6.8: `typeclass` -> `class` (D-22) -----------------------------
edit(
    "E17-typeclass-replace",
    "typeclass methods",
    "`class` methods",
    count=2,
)

# --- §6.4: the stage-1 list is seven effects (D-47) -----------------------------
edit(
    "E18-stage1-list",
    "`alloc`, `async`, `net` and `gpu` are stage-1 effects and never appear\nin a stage-0 effect row `[D-20]`.",
    "The stage-1 effects are `alloc`, `async`, `net`, `io`, `native`, `gpu` and `yield`, and none of\n"
    "them appears in a stage-0 effect row `[D-20]` `[D-47]`.",
)

# --- §6.10: the nine-effect closure (D-47) --------------------------------------
edit(
    "E19-effects-heading",
    "### 6.10 The four effects: identity, stage, legality, arity, and purity by omission",
    "### 6.10 The nine effects: identity, stage, legality, arity, and purity by omission",
)
edit(
    "E19b-effects-intro",
    "D-9 is signed and charges M2.1 with defining all four effects in one place `[D-9]`. The four are `emit`, `fail`, `alloc` and `async` `[D-9]`. Revision 0.1.1 defines two of them and names the other two without a definition `[D-9]`. All four are stated in the table below, and no other effect exists `[D-9]`.",
    "D-9 charges this section with defining every effect in one place `[D-9]`, and D-47 closes the\n"
    "vocabulary at nine `[D-47]`. The nine are `emit`, `fail`, `alloc`, `async`, `net`, `io`,\n"
    "`native`, `gpu` and `yield` `[D-47]`. Revision 0.1.1 defined two and named others without a\n"
    "definition; the four-effect closure this section carried before D-47 is superseded by D-47, and\n"
    "a sentence that restates it is a defect `[D-47]`. All nine are stated in the table below, and no\n"
    "other effect exists `[D-9]` `[D-47]`.",
)
edit(
    "E20-effects-table-extend",
    "| `async` | suspends to the scheduler and resumes as a task value `[D-8]` | `G1` `[D-20]` | nullary `[D-9]` | a run-time function only `[D-20]` | `async` `[D-9]` |",
    "| `async` | suspends to the scheduler and resumes as a task value `[D-8]` | `G1` `[D-20]` | nullary `[D-9]` | a run-time function only `[D-20]` | `async` `[D-9]` |\n"
    "| `net` | reaches a network capability through the shell conversion the touchpoint rows 40–44 name `[D-47]` | `G1` `[D-47]` | nullary `[D-47]` | a run-time function only `[D-47]` | `net` `[D-47]` |\n"
    "| `io` | reaches a file or pipe descriptor through the open-file protocol the touchpoint rows 25–31 name `[D-47]` | `G1` `[D-47]` | nullary `[D-47]` | a run-time function only `[D-47]` | `io` `[D-47]` |\n"
    "| `native` | crosses the C ABI to foreign code, the crossing the touchpoint rows 19–22 name `[D-47]` | `G1` `[D-47]` | nullary `[D-47]` | a run-time function only `[D-47]` | `native` `[D-47]` |\n"
    "| `gpu` | reaches device code through its capability path, and the family is roadmap row 10 `[D-47]` | `G1` `[D-47]` | nullary `[D-47]` | a run-time function only `[D-47]` | `gpu` `[D-47]` |\n"
    "| `yield` | produces a value to the enclosing handler, and `for` is its handler `[D-8]` | `G1` `[D-47]` | one argument, the produced type `[D-47]` | a function that declares the row `[D-47]` | `yield(T)` `[D-47]` |",
)
edit(
    "E21-stage0-pair",
    "Exactly two of the four are stage-0 effects, and they are `emit` and `fail` `[D-20]`. `alloc` and `async` are stage-1 effects, and neither ever appears in a stage-0 effect row `[D-20]`. A third stage-0 effect requires a decision entry and is not a dialect choice `[D-20]`.",
    "Exactly two of the nine are stage-0 effects, and they are `emit` and `fail` `[D-20]`. `alloc`,\n"
    "`async`, `net`, `io`, `native`, `gpu` and `yield` are stage-1 effects, and none of them ever\n"
    "appears in a stage-0 effect row `[D-20]` `[D-47]`. A third stage-0 effect requires a decision\n"
    "entry and is not a dialect choice `[D-20]`.",
)

# --- §6.11: fill the empty section ----------------------------------------------
edit(
    "E22-fill-611",
    "### 6.11 What this section is not\n\n### 6.12",
    "### 6.11 What this section is not\n\n"
    "This section restates D-9's definitions and the closure D-47 records, and it adds no mechanism\n"
    "`[D-9]` `[D-47]`. The table of §6.10 is the one place an effect is defined, and an effect that\n"
    "appears in a row and is absent from the table is a defect and not a dialect choice `[D-47]`. The\n"
    "stage-0 subset is fixed at `emit` and `fail`, the stage-1 list is the remaining seven, and the\n"
    "split is §6.4's stage law read once, here `[D-20]` `[D-47]`. A tenth effect requires a decision\n"
    "entry and is not a dialect choice `[D-47]`.\n\n"
    "### 6.12",
)

# --- §6.14 and §6.15: the Int law, Send/Sync, initializers (D-49, D-50) ----------
SECTION_614_615 = """### 6.14 The `Int` law: width, overflow, and the one wrapping escape

**`Int` is a signed two's-complement integer whose width is a fact of the target `[D-49]`.** The
width is part of the target the assumption `S2` of §2.1 names, so it is a level-`A` fact observed at
the epoch `compilation`, and touchpoint row 1 of §5.4 is this subsection's subject `[D-49]`
`[D-13]`. No construct chooses a width: no modifier narrows it and no construct widens it, exactly
as §6.13 fixes that no modifier narrows an atomic's access width `[D-30]`.

**Overflow is a checked boundary, and the check is the `fail` effect `[D-49]`.** `+`, `-` and `*` on
`Int` are total at their mathematical intent, and an operation whose result does not fit the width
raises `fail(Overflow)` and propagates up the row `[D-49]` `[D-9]`. Overflow is a row fact and not a
panic: the failure has a type and a location, and a function that means to survive it declares the
row and handles it like any other `fail` `[D-9]`. A stage-0 operation that overflows is a `fail` at
stage 0, so an emitted program never carries an overflow that was not decided at `G0` `[D-49]`
`[D-28]`.

**The wrapping forms are named library calls, and no operator wraps `[D-49]`.** `Int.add_wrapping`,
`Int.sub_wrapping` and `Int.mul_wrapping` are the wrapping surface: one escape in three spellings,
each a visible, typed call and never an operator or an implicit coercion `[D-12]` `[D-49]`. The
family crosses the overflow default, it is the fourth safety escape of §8.11, and it is registered
in the conversions registry beside `Fin.wrap` and `relaxed` `[D-49]` `[D-53]`.

This subsection states the law touchpoint row 1 names and invents no syntax `[D-49]`. It fixes no
width for any target, because the width is the target's fact and not the language's, and it defines
no unsigned story, because that is a later decision's and not this subsection's `[D-49]`.

### 6.15 `Send`, `Sync`, and the initializer law

**`Send(T)` and `Sync(T)` are classes, and each is checked at level `B` `[D-50]`.** `Send(T)` is the
dictionary a `spawn`ed child's argument tuple carries: moving a value into a `scope`'s child
requires an instance of `Send(T)`, and the requirement is checked against the signature, at the
level a use is checked `[D-50]` `[D-4]`. `Sync(T)` is the dictionary a `&T` shared across a thread
boundary requires, and the two classes are ordinary dictionaries and not trust gates: the crossing
is checked by the type checker, and no gate is added for it `[D-50]` `[D-15]`. Touchpoint row 9 of
§5.4 is this paragraph's subject, and neither class is a region concern: the aliasing law does not
hold inside a region, and a region is not a thread boundary `[D-19]` `[D-50]`.

**An initializer runs once, before `main`, and may not `emit` `[D-50]`.** An initializer is a def
the destination's start step names, its epoch is `process`, and touchpoint row 10 of §5.4 is this
paragraph's subject `[D-50]` `[D-13]`. A failing initializer aborts start before `main` and the
abort names the initializer; an initializer may not declare `emit`, because emission is a stage-0
effect and the start step is stage 1 `[D-20]` `[D-50]`.

This subsection states the laws touchpoint rows 9 and 10 name and invents no syntax `[D-50]`. It
defines no threading model and no scheduler policy, because those belong to the interfaces of §7 and
not to the classes `[D-50]` `[D-8]`.

## 7. [RATIFIED] The runtime: two interfaces, and neither is the language"""

edit(
    "E23-sections-614-615",
    "## 7. [UNRATIFIED] The runtime: two interfaces, and neither is the language",
    SECTION_614_615,
)

# --- §7: ratification note (D-48) -------------------------------------------------
edit(
    "E24-runtime-ratified",
    "The runtime is exactly two interfaces, a scheduler and an allocator, and no third runtime interface\nexists `[D-8]` `[D-6]`. Every other thing a program meets at run time is a library value, a handler,\nor a capability reached through a named conversion, and none of those is a runtime interface `[D-8]`.",
    "The runtime is exactly two interfaces, a scheduler and an allocator, and no third runtime interface\nexists `[D-8]` `[D-6]`. Every other thing a program meets at run time is a library value, a handler,\nor a capability reached through a named conversion, and none of those is a runtime interface `[D-8]`.\n\n"
    "The pair is ratified as a unit: D-48 signs the two interfaces and this section is in force\n"
    "`[D-48]`, and D-48 supersedes the plan's open D-32 charge, whose crossdoc row is process and not\n"
    "content `[D-48]`.",
)

# --- §8.2: shell capability paths are named conversions (D-53) ---------------------
edit(
    "E25-caps-registry-note",
    "A capability in the list with no `cap` section is a defect, and a `cap` section with no list row is the same defect `[D-41]`.",
    "A capability in the list with no `cap` section is a defect, and a `cap` section with no list row\nis the same defect `[D-41]`.\n\n"
    "A capability path named in a `shell` cell of §5.4 is a named conversion of the registry of\n"
    "§8.11 and not a ninth capability: the list below is the set of `cap` sections, and the registry\n"
    "is the set of borrowings `[D-53]`. The two totals are checked by two rules and never by one\n"
    "`[D-13]` `[D-53]`.",
)

# --- §8.11: the safety escapes close at four (D-49) --------------------------------
edit(
    "E26-escapes-four",
    "The **safety escapes** are the named conversions that release a safety default, and the set is\nclosed at exactly three `[D-26]`.",
    "The **safety escapes** are the named conversions that release a safety default, and the set is\n"
    "closed at exactly four `[D-26]` `[D-49]`.",
)
edit(
    "E27-wrapping-escape",
    "`dyn` carries one meaning at\nboth of its sites — it is the single existential/dynamic-dispatch construct — and the drafting\nreading that gave it a second, code-bloat-specific sense is superseded `[D-26]` `[D-16]`.",
    "`dyn` carries one meaning at\nboth of its sites — it is the single existential/dynamic-dispatch construct — and the drafting\nreading that gave it a second, code-bloat-specific sense is superseded `[D-26]` `[D-16]`. The\nwrapping family of §6.14, `Int.add_wrapping` and its two siblings, one escape in three spellings,\ncrosses the overflow default, and D-49 records its admission `[D-49]`.",
)

# --- §12: the legend covers sections 1 through 8 (D-54) ----------------------------
edit(
    "E28-legend-scope",
    "Every normative section of this specification, sections 2 through 8, carries exactly one marker from the finite legend below, written in capitals in its heading `[D-0]`.",
    "Every normative section of this specification, sections 1 through 8, carries exactly one marker\nfrom the finite legend below, written in capitals in its heading `[D-0]` `[D-54]`.",
)


# --- §10: the closure claim restated honestly; deferrals ledgered (D-57) -----------
edit(
    "E29-open-questions-closure",
    "The source document carried ten open questions. Each is now adjudicated: the stage-0 totality question by §2.4 and D-28, the `Fin` construction question by §2.6 and D-7, the module-level `let` and stage-0 value parameter question by §2.5 and D-13, and the remainder by the decisions that succeed them `[D-28]` `[D-7]` `[D-13]`. No open question remains in this specification, and the list is deliberately absent rather than empty, so an omitted item cannot be mistaken for an unresolved one `[D-28]`. A question that is deferred rather than decided appears in `evidence/closure.md` with its release gate `[D-44]`.\n",
    "Five of the source document's ten open questions are adjudicated in this specification: the\n"
    "stage-0 totality question by §2.4 and D-28 `[D-28]`, the `Fin` construction question by §2.6\n"
    "and D-7 `[D-7]`, the module-level `let` and stage-0 value parameter question by §2.5 and D-13\n"
    "`[D-13]`, the integer overflow question by §6.14 and D-49 `[D-49]`, and the SIMD and vector\n"
    "question by §6.13 `[D-30]`. The remaining five — the string and char story, the module\n"
    "system's cyclic-import and visibility questions, FFI primacy, error message design, and the\n"
    "standard library's shape — are deferred, and each appears in `evidence/closure.md` with its\n"
    "release gate `[D-44]` `[D-57]`. No question is silently dropped: a question of the source\n"
    "document absent from this list and from `evidence/closure.md` is a defect `[D-57]`.\n",
)


def main():
    text = SRC.read_text(encoding="utf-8")
    # E01 depends on E02 having been applied first (its anchor includes the
    # new §1 heading), so order the edits accordingly.
    for eid, old, new, count in EDITS:
        n = text.count(old)
        if n != count:
            print("BUILD FAILED at edit %s: expected %d occurrence(s), found %d" % (eid, count, n))
            print("---- anchor start ----")
            print(old[:160])
            print("-----------------------")
            return 1
        text = text.replace(old, new)
    DST.write_text(text, encoding="utf-8")
    print("built %s (%d bytes, %d edits)" % (DST.name, len(text.encode()), len(EDITS)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
