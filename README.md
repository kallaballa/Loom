# Loom

> A language with a **machine-validated specification** — on its way to a **fully machine-validated compiler**.

**Status:** Loom 1.0 specification validated (16/16 gates green) · Loom 1.1 implementation plan ratified (D-58…D-65, 2026-12-17) · M2 (`loomcore/`, Lean 4) is the next milestone.

---

## What Loom is

Loom is a two-stage language design (`G0` compile-time, `G1` run-time — **no JIT, ever**), built
around a small set of interlocking disciplines:

- **A trust lattice** — five compilation levels (`A`–`E`), four epochs, refcount classes and an
  execution-tier grid, stated as normative tables (`loom-1.0-spec.md` §1).
- **No runtime code generation** — the lattice is the compensation mechanism for the removal of JIT.
- **A closed effect vocabulary** — exactly nine effects (`emit, fail, alloc, async, net, io,
  native, gpu, yield`), two of them stage-0; a function with no effect row is pure, and the checker
  enforces it (§6.10).
- **Structural recursion at stage 0, and nothing else** — the D-51 discipline: totality by
  construction, with the language's own falsifier (`f(wrap(y))`) named and refused (§2.4).
- **One way to do each thing** — one surface form per construct (dialect D0), one keyword per
  concept, `class` for the one mechanism, retired words lint-banned.
- **Two runtime interfaces, and neither is the language** — scheduler and allocator are parameters,
  not semantics (§7).
- **Eight trust gates** (`g0`–`g7`) — every capability is reached through exactly one gate, every
  shell path is a registered named conversion (§8).

The design philosophy: every normative claim is either **machine-checked**, **machine-refuted when
false**, or **explicitly declined with a written reason**. Never prose.

## Repository layout

```
loom-language-specification-draft-0-1-1.md   The 0.1.1 draft — the origin document
loom-1.0/
├── loom-1.0-spec.md                         The validated normative specification
├── loom-1.0-syntax.md                       Surface syntax companion (grammar v2, 36 keywords)
├── loom-1.0-decisions.md                    Decision log D-0…D-65 (66 entries, 58 CLOSED)
├── loom-1.1-plan.md                         The RATIFIED machine-validated implementation plan
├── README.md                                The 1.0 set's own README (layout, results, repairs)
├── baseline/                                The pristine pre-validation documents
├── loom-1.0-src/                            The pristine pre-validation uploads
├── tools/
│   ├── loomparse.py                         Reference parser (grammar v2, dialect D0)
│   ├── loomlint.py                          The 16-rule gate set over the 1.0 documents
│   ├── build_spec.py / build_syntax.py      Deterministic builds (byte-identical rebuilds)
│   ├── mutations.py / falsify.py            19 committed mutations, all observed red
│   ├── planlint.py                          The 6-rule gate set over the plan + ledger
│   ├── plan_mutations.py / plan_falsify.py   6 committed mutations, each reddens exactly its rule
│   └── plan_determinism.py                  Determinism harness + sha256 manifest generator
├── validation/
│   ├── VALIDATION.md                        The independent machine-validation report (PASS)
│   ├── independent_check.py                 From-scratch re-check of the 1.0 set
│   └── plan_independent_check.py            From-scratch re-check of the plan (26 checks)
├── evidence/                                Raw gate output, both manifests, conversions registry
│   ├── conversions.tsv                      The named-conversions registry (§8.11)
│   ├── closure.md                           The deferred-question registry (§10)
│   ├── manifest.txt                         sha256 manifest of the 1.0 set
│   └── plan/
│       ├── obligations.tsv                  The obligation ledger — 57 normative claims,
│       │                                    each with level, milestone and artifact
│       ├── axioms.tsv                       Registered parameters: the two §7 interfaces,
│       │                                    the pinned LLVM/clang toolchain (D-62/D-64)
│       ├── manifest.txt                     sha256 manifest of the plan set (11 files)
│       └── gate-all.txt, falsifiers.txt, gate-determinism.txt
└── tests/                                   38 tests (26 core + 12 plan)
```

## Run the validation yourself

Python 3 only, no dependencies:

```sh
cd loom-1.0

# The 1.0 validated set
python3 tools/loomlint.py                       # 16/16 rules green (exit 0)
python3 tools/loomlint.py --root baseline --decisions loom-1.0-decisions.md
                                               # the pre-validation docs read RED on exactly 7 rules (exit 1)
python3 tools/loomparse.py --gate               # 41/41 loom fences parse
python3 tools/falsify.py                        # 19/19 committed mutations observed red
python3 tools/build_spec.py && python3 tools/build_syntax.py   # rebuilds byte-identical
sha256sum -c evidence/manifest.txt             # all pinned files OK
python3 validation/independent_check.py        # from-scratch re-check: PASS

# The ratified 1.1 plan
python3 tools/planlint.py                       # 6/6 rules green (exit 0)
python3 tools/plan_falsify.py                   # 6/6 committed mutations observed red
python3 tools/plan_determinism.py              # byte-for-byte evidence reproduction + manifest
python3 validation/plan_independent_check.py   # 26 from-scratch checks: PASS

# Everything
python3 -m unittest discover -s tests          # 38/38 tests pass
```

## The validation discipline

This repository does not trust green gates that have never been seen red:

- **Red before green** — every rule ships with a committed mutation that turns it red, and for the
  plan gates a locality proof: each mutation reddens *exactly its own rule*.
- **Determinism** — gates, falsifiers and builds are pure functions of their inputs; the harness
  re-runs them from multiple working directories and reproduces every committed evidence file
  byte-for-byte.
- **Manifests** — two `sha256sum -c` manifests pin the validated sets.
- **Independent re-check** — every check is re-derived from scratch by a checker that imports
  nothing from `tools/`.
- **Honesty notes** — what the gates cannot say is written down, not left out.

## The 1.1 plan in one table

Ratified 2026-12-17 (D-58…D-65). Every normative claim gets a ledger row; every row gets a level;
every level gets a gate:

| Level | Discharged by | Examples |
|---|---|---|
| `V1` gate | committed deterministic check + committed red observation | the 16 lint rules, the parse gate |
| `V2` corpus | executable checker + committed green/red corpora + determinism | the parser round-trip, the LLVM codegen harness |
| `V3` proof | machine-checked theorem in Lean 4 (`loomcore/`) | the §2.4 totality theorem, type soundness |
| `DECLINED` | the honesty register, with a written reason | the §2 evergreen image claim (V2 harness), the readability SLO |

Milestones: **M1** ledger + gates *(done — this repository)* · **M2** trust lattice in Lean ·
**M3** static semantics, typing decidability · **M4** the D-51 totality theorem and its falsifier ·
**M5** elaboration, hygiene, row-order preservation · **M6** executable typechecker, the `Int` law,
`Send`/`Sync` · **M7** effect handlers and regions, soundness · **M8** the eight trust gates ·
**M9** LLVM IR emission, image determinism, runtime harnesses.

Key ratified decisions: **D-58** Lean 4 substrate · **D-59** the closed four-level vocabulary ·
**D-60** the obligation ledger as registry of record · **D-61** corpus-validated parser ·
**D-62** registered-axiom runtime parameters · **D-63** `Evaluator.lean` as the normative stage-0
evaluator · **D-64** extracted backend targeting **LLVM IR**, LLVM in the trust base at V2 ·
**D-65** the plan gates itself, permanently.

## Current results

| Check | Result |
|---|---|
| 1.0 lint rules | 16/16 green |
| Pre-validation documents | RED on exactly the 7 claimed defect-class rules |
| Grammar gate | 41/41 fences parse |
| 1.0 committed mutations | 19/19 red |
| Plan gate rules | 6/6 green |
| Plan committed mutations | 6/6 red, each exactly its own rule |
| Tests | 38/38 pass |
| Rebuilds | byte-identical |
| Determinism harness | 6/6 checks, byte-for-byte evidence reproduction |
| Independent re-checks | 1.0: PASS · plan: PASS (26 checks) |
| Manifests | both `sha256sum -c` clean |
| Obligation ledger | 57 rows, every spec section §1–§8 covered, ids contiguous |

## Honesty

- A green gate set is a statement about the *form* of these documents, not a proof that the language
  design is correct; the ledger is the boundary of that claim, and `planlint` refuses any normative
  claim outside it.
- `V3` rows will be machine-checked relative to Lean 4's kernel and `mathlib` — stated, not
  disclaimed away.
- §2's bit-identical-image claim is, by §2.2's own statement, an evergreen invariant maintained by
  evidence (the determinism harness), never a theorem.
- The readability SLO stays prose; a machine-checked readability theorem is not a thing.

## Reading order

1. [`loom-1.0/README.md`](loom-1.0/README.md) — what was repaired, and where it is recorded
2. [`loom-1.0/loom-1.0-spec.md`](loom-1.0/loom-1.0-spec.md) — the language
3. [`loom-1.0/loom-1.1-plan.md`](loom-1.0/loom-1.1-plan.md) — how it gets fully machine-validated
4. [`loom-1.0/loom-1.0-decisions.md`](loom-1.0/loom-1.0-decisions.md) — why it looks like this
5. [`loom-1.0/validation/VALIDATION.md`](loom-1.0/validation/VALIDATION.md) — the audit trail
