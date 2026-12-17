# Loom 1.0 — Validated Specification

The validated Loom 1.0 specification, produced from the four uploaded project documents
(the 0.1.1-era spec, the syntax companion, the plan and the playbook) by applying every
repair the review found, and by building a gate set that can actually observe the
difference. Every gate below has been observed red before it is trusted green.

## Layout

| Path | What |
|---|---|
| `loom-1.0-spec.md` | The validated normative specification. |
| `loom-1.1-plan.md` | The RATIFIED machine-validated implementation plan (Lean 4 substrate, obligation ledger, milestones M1–M9; D-58…D-65 ratified by the owner 2026-12-17, D-64 amended to the LLVM IR target with LLVM in the trust base at V2). |
| `evidence/plan/obligations.tsv` | The obligation ledger: every normative claim's validation level (V1/V2/V3/DECLINED), milestone and artifact (57 rows). |
| `evidence/plan/axioms.tsv` | The axiom register: the two §7 runtime interfaces and the pinned LLVM/clang toolchain as registered parameters (D-62, D-64). |
| `tools/planlint.py`, `tools/plan_mutations.py`, `tools/plan_falsify.py`, `tools/plan_determinism.py` | The plan's own gate set: 6 rules, one committed mutation per rule (each reddening exactly its own rule), a determinism harness that reproduces every evidence file from two working directories, and a sha256 manifest. |
| `validation/plan_independent_check.py` | The plan's independent re-check: every gate re-derived from scratch, importing nothing from `tools/`. |
| `tests/test_plan.py` | 12 tests: green arms, red arms, mutation locality, id contiguity, exit codes, determinism, manifest, independent check (38 total with the 1.0 suite). |
| `loom-1.0-syntax.md` | The validated surface-syntax companion (grammar v2, 36 keywords, 14 examples). |
| `loom-1.0-decisions.md` | The decision log, D-0 to D-56. Every `[D-n]` anchor resolves here. |
| `evidence/conversions.tsv` | The named-conversions registry (§8.11's committed file). |
| `evidence/closure.md` | The deferred-question registry (§10's committed file, D-57). |
| `tools/loomparse.py` | The reference parser for dialect D0 (grammar v2, D-52). |
| `tools/loomlint.py` | The gate set: 16 rules, each with a committed red observation. |
| `tools/build_spec.py`, `tools/build_syntax.py` | Deterministic builds: exact-match edits applied to the pristine uploads, byte-identical across runs. |
| `tools/mutations.py`, `tools/falsify.py` | One committed mutation per rule; `falsify.py` writes `evidence/falsifiers.txt`. |
| `tests/test_loom.py` | 26 tests: green arms, red arms, parser refusals, totality fixtures, determinism. |
| `evidence/` | Raw gate output: `gate-all.txt`, `gate-baseline.txt`, `gate-parse.txt`, `gate-determinism.txt`, `gate-tests.txt`, `falsifiers.txt`, `manifest.txt`. |
| `baseline/`, `loom-1.0-src/` | The pristine pre-validation documents, kept so every claim is re-derivable. |

## Run it

```sh
python3 tools/loomlint.py                 # 16 rules over the validated set (exit 0)
python3 tools/loomlint.py --root baseline --decisions loom-1.0-decisions.md   # the pre-validation docs read red (exit 1)
python3 tools/falsify.py                  # 19 committed mutations, all observed red (exit 0)
python3 tools/loomparse.py --gate         # 41/41 loom fences parse; prints evidence/gate-parse.txt's report (exit 0)
python3 -m unittest discover -s tests    # 26 tests (exit 0)
python3 tools/build_spec.py && python3 tools/build_syntax.py   # rebuild, byte-identical
```

## Results

- **16/16 rules green** on the validated set; **41/41 loom fences parse** (A3's >= 40 met);
  **19/19 committed mutations red**; **38/38 tests pass** (26 core + 12 plan); three lint runs, two grammar-gate
  runs and both rebuilds are **byte-identical** (`evidence/gate-determinism.txt`); the plan's own
  gate set is 6/6 green with 6/6 mutations red and a from-scratch independent check PASS
  (`evidence/plan/`).
- The same gate set reads the **pre-validation documents red on exactly 7 rules**
  (`evidence/gate-baseline.txt`): conversions, effects, grammar, keywords, oneword,
  sections, status. Each is a defect class the review found, including one the review
  missed: the original EBNF defines the production `field` twice.

## What was repaired, and where it is recorded

| Review finding | Repair | Decision |
|---|---|---|
| Two sections numbered 2.9; stray duplicated line; empty 6.11 | Renumbered (emission order is 2.10, image vocabulary 2.11); stray line removed; 6.11 filled | D-54 |
| §1 carried no status marker; legend covered only §2–§8 | §1 carries [NORMATIVE]; legend covers §1–§8 | D-54 |
| §6.10's four-effect closure contradicted by §6.4 and the examples | The vocabulary closes at nine effects; stage-0 subset unchanged | D-47 |
| The EBNF could not parse the documents' own examples; the gate was a vocabulary check | Grammar v2 parses all 41 fences; the gate is a parse; handler arms, par fold, code literal, layout postfix and relaxed-argument spellings fixed | D-52 |
| E10's mangled note; `make_adder` captured a stage-1 value | E10 rewritten; `make_adder{n : Int}` is a stage-0 value parameter | D-55 |
| The stage-0 totality rule was too vague to be sound (`f(wrap(y))`) | The D-51 discipline: bare pattern binders only; the wrapper case is the named falsifier; no integer recursion at stage 0 | D-51 |
| Touchpoint rows 1, 9, 10, 12 gated on a pending task | §6.14 (the Int law, overflow as `fail(Overflow)`, the wrapping escape) and §6.15 (Send/Sync, initializers); R2 is 44/44 and R3's deferral is closed | D-49, D-50 |
| Shell caps (socket, http_open, tls_handshake, ssh_exec) had no registry | `evidence/conversions.tsv`; shell paths are named conversions, not capabilities | D-53 |
| RATIFIED sections depended on UNRATIFIED §7 | §7 is [RATIFIED] as a unit | D-48 |
| `typeclass`/`class`/`trait`/`dictionary` for one mechanism | `class` is the surface keyword; `typeclass` is retired and lint-banned | D-22 |
| `Fin(0)`'s bound was unstated | The bound is fixed by the use's type (D-56) | D-56 |
| The conversions rule counted the registry header; `def_body` carried a dangling alternative; `gate-parse`/`gate-tests` had no committed generator; §10's closure claim outran the ledger; D-1–D-12 were unreconciled | Header skipped (9 registered conversions); the alternative closed; `loomparse.py --gate` committed; §10 restated and `evidence/closure.md` committed; the draft §9 reconciliation recorded | D-57 |

## Notes for the plan and playbook

The plan and playbook were orientation inputs and are not part of the validated surface,
but two of their pointer families are stale against this revision and are recorded in
D-54 for a mechanical update: playbook decision numbers `m2-1 -> D-9`, `m2-3 -> D-6`,
`m2-4 -> D-7`, `m2-11 -> D-8` (the playbook's D-18/D-19/D-20/D-27 collide with the
spec's own anchors), and section pointers to §2.9 (emission order) now resolve to §2.10,
to §2.10 (image vocabulary) to §2.11.

Entries D-1 to D-12 of the decision log are reconstructed from the clauses the 1.0
documents restated; the reconciliation with the supplied 0.1.1 draft is recorded in D-57.

## Honesty notes

- The grammar gate parses with the reference parser `loomparse.py`; the EBNF text and the
  parser are kept in agreement by the grammar rule's structure checks (all referenced
  productions defined, the seven declaration productions present) and by the parse of
  every example. The parser is the operative artifact.
- `--rule presence`-style content checking is out of scope here: a green gate set is a
  statement about the form of these documents, not a proof that the language design is
  correct. The totality discipline's soundness argument (§2.4) is a mathematical argument
  read off the D-51 rule, not a mechanized proof.
