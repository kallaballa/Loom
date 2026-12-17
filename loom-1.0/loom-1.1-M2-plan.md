# Loom 1.1 — M2 Implementation Plan (Machine-Validated, TDD)

**Status: GATED (red, by construction).** This document decomposes milestone `M2` of
`loom-1.1-plan.md` (`Lattice.lean` + `Vocabulary.lean`: the trust lattice
mechanized; the axiom register gated) into fourteen micro-goals, each driven
test-first. Unlike the M1 plan, which audited a delivered set, M2 is *not yet
implemented*: `loomcore/` does not exist, `lake` has never built it, and no
theorem has been checked. This plan is therefore machine-validated **in the red
state it demands**: every micro-goal's green predicate is committed now,
deterministic, and observed failing now; every falsifier input the
implementation must refuse is committed now and refused now by a mirror
checker; and the register's `state` column must agree with the live predicate
observation on every gate run, in both directions. A row that claims green
while its predicate fails is a refused plan; a row that stays red while its
predicate passes is a silent green and is refused the same way. Nothing here
modifies the validated 1.0 surface, the ratified 1.1 plan, or the closed M1
set; it prepares `M2` and audits its own preparation.

**Aim.** `loom-1.1-plan.md` §6 names M2's exit gate in four clauses and its
discharges in nine ledger rows: OBS-001, 003, 004, 005, 006, 016, 019, 050 and
057. This plan makes each commitment a micro-goal with (a) a committed falsifier
input, (b) a committed, deterministic green predicate, and (c) a
machine-resolvable locator for both, recorded in the committed register
`evidence/plan/m2-microgoals.tsv`. "Machine-validated plan" is decidable:
`m2planlint` exit 0 with every micro-goal's state matching its live predicate
observation, every corpus falsifier refused, and the register/plan/ledger
cross-checks below.

## 1. What "machine-validated" means for this document

The register is one row per micro-goal, eight columns: `id`, `red`, `green`,
`discharges`, `test`, `artifact`, `state`, `note`. Locators are closed
vocabularies:

- `red` is one of `corpus:<path>` (a committed falsifier input in
  `evidence/plan/m2-corpus/` that the goal's checker must refuse), `goal-red:<MG-id>`
  (the goal's own green predicate, observed failing now by `tools/m2goals.py`),
  `mutation-m2:<m2planlint rule>` (a committed mutation of this plan's own gate
  set), or `mutation-goal:<id>` (a committed falsifier of an already-green
  goal, from `tools/m2goal_mutations.py`).
- `green` is one of `goal-green:<MG-id>` (the goal's predicate, observed
  passing), `rule-m2:<rule>`, `rule-plan:<rule>`, `tool:<path>` or
  `evidence:<path>` (a committed file hash-pinned by
  `evidence/plan/m2-manifest.txt`).
- `discharges` is a subset of M2's own commitments: the nine OBS rows and the
  four exit clauses of M2's exit gate, in its own order — `exit:lakebuild`
  ("`lake build` clean"), `exit:theorems` ("Theorems 1.1 and the closure theorem
  stated and proved"), `exit:redcases` ("red cases for each `Decidable`"),
  `exit:axiomgate` ("the axiom-register gate refuses an unregistered axiom").
- `state` is `red` or `green` and is a *live claim*, not a record: the gate
  refuses any row whose state disagrees with what `tools/m2goals.py` observes
  now.

**The mirror tier.** Every lattice and vocabulary fact M2 mechanizes is finite
and already pinned by the 1.0 gates (`loomlint`'s lattice, tiers, effects and
keyword rules gate the spec's own tables). This plan commits those facts once
more as a machine-readable model, `evidence/plan/m2-model.tsv`, verified
against the spec's tables by `tools/m2model.py` (stages, levels, truth-table,
refcount classes, epochs, strengths, dichotomy, tier grid with its monotone
gate sets, the six atom-reflex words, the image sense), and commits one
falsifier input per discharged OBS row in `evidence/plan/m2-corpus/`. The
mirror is *not* the normative artifact — the Lean definitions are, at the
levels D-59 assigns (V3 for the lattice rows, V2 for the vocabulary rows) —
but it is what makes the red side of every goal observable today: each corpus
mutant is refused now by the mirror checker, and the same input must be refused
after implementation by the Lean decider, as a committed red case
(`loomcore/Red.lean`). Each refusal is **law-pinned**: every corpus input names
the single lattice or vocabulary law it violates (`level-closed`,
`stage-uniformity`, `refcount-closed`, `epoch-closed`,
`closure-by-construction`, `vocab-bijection`, `image-binary-epoch`,
`tier-monotone`, `axiom-registered`), the corpus run refuses the input only if
the findings name that law, and the independent check re-derives the pinning —
a mutant refused for the wrong reason, or accepted, is a refused corpus run. The mirror-to-Lean agreement itself is a committed
predicate: `loomcore/Dump.lean` must print, byte-for-byte, the canonical
rendering `tools/m2model.py --dump` prints — the round-trip discipline of
D-61, applied to definitions instead of parses.

## 2. The red-to-green protocol (TDD)

Per goal, the protocol is fixed and the gate enforces its shape:

1. **Red, committed now.** The goal's falsifier input is committed in
   `evidence/plan/m2-corpus/` and refused by the mirror checker now; the goal's
   green predicate is committed in `tools/m2goals.py` and observed failing now
   (`goal-red:<MG-id>`, recorded in `evidence/plan/m2-goals.txt`).
2. **Green, implemented later.** When the implementation lands, the row's
   `state` flips to `green`, its `red` cell drops `goal-red:` and gains a
   committed falsifier mutation in `tools/m2goal_mutations.py` (a corruption of
   the goal's own artifact that must redden exactly that goal's predicate), and
   its `green` cell gains `goal-green:<MG-id>`. A green row without its
   committed falsifier is a refused plan: red-before-green holds evergreen,
   exactly as the 1.0 discipline demands a gate that can always be observed
   red.
3. **Witness, live on every run.** `tools/m2goals.py` runs every predicate and
   `m2planlint`'s `m2_witness` rule compares the live observation with the
   register's `state` column, in both directions, and re-derives the committed
   `evidence/plan/m2-goals.txt` byte-for-byte.

A goal whose red cannot be reproduced by a committed corpus input, mutation or
predicate is not accepted, exactly as D-51 refused a discipline that could not
name its falsifier.

**The protocol is rehearsed, not merely described.** `tools/m2drill.py` builds
the whole transition on copied roots — a synthetic `loomcore/` (a Lean file
with no axioms, which is enough to turn MG-013's predicate green without a
Lean toolchain), the register flip, the falsifier entry, the evidence
regeneration — and observes the gate set accept it, all six rules green
(`d01-correct-flip`). It then builds each of the eight deviations the protocol
forbids — a green without its falsifier, a green still carrying `goal-red:`, a
red with a premature falsifier, a red without its TDD red, a green without its
`goal-green:` claim, a stale goal-evidence file, a silent green (register
green, live red), and a tampered goal-evidence file — and observes the gate
refuse every one, the witness rule reddening in each case. The drill is
deterministic, its record is committed (`evidence/plan/m2-drill.txt`,
`drills=9 pass=9 fail=0`), the determinism harness re-runs it byte-identically,
and the independent check re-derives its expectations from scratch. The
tampered-evidence drill is also the standing non-vacuity witness for every
"committed evidence reproduced" check in the set: those comparisons read the
committed file *before* the fresh run that would overwrite it, and the drill
proves a tampered file reddens the witness.

## 3. The substrate, pinned before it exists

Per D-58 and the 1.1 plan's risk table, the toolchain is pinned before any
theorem is written: `loomcore/lean-toolchain` (Lean 4; the initial pin is
`leanprover/lean4:v4.12.0`, amendable only by a new decision entry),
`loomcore/lakefile.toml` (no `mathlib` dependency in M2 — the lattice and the
vocabulary need none; adding it later is a `lakefile` edit the manifest will
hash), and `loomcore/Loom.lean` as the package root. The M2 artifact layout is
therefore fixed by this plan:

| Path | Holds |
|---|---|
| `loomcore/Lattice.lean` | `Stage` (exactly `G0`, `G1`; `G2` unrepresentable), `Level` (exactly `A`…`E`), `levelOf : Decl → Level` total (OBS-001), the truth-table `T` as a `Decidable` predicate over the closed boolean set, `Refclass` (exactly `all`, `M_own`, `M_deps`), `Epoch` (exactly the four), the `D`/`U` dichotomy, `Tier` (exactly `T0`…`T8`), the three-word strength set, the tier gate sets with `tier_monotone`, `stage_uniformity` (Theorem 1.1, OBS-003), and `closure_by_construction` (Theorem 1.2, OBS-006) |
| `loomcore/Vocabulary.lean` | the six atom-reflex words with their one-meaning bijection (OBS-016), the `image` sense at epoch `binary` (OBS-019), the retired name `typeclass`, and the non-member `emit` |
| `loomcore/Dump.lean` | prints the canonical rendering of `evidence/plan/m2-model.tsv`, byte-identical to `tools/m2model.py --dump` |
| `loomcore/Red.lean` | one red case per model corpus input — `red_case_obs_001`, `_003`, `_004`, `_005`, `_006`, `_016`, `_019`, `_050` — each a committed application of the matching `Decidable` to the corpus input, proved to decide `false`; the OBS-057 input is refused by `axiomlint`, not by a decider |
| `loomcore/Falsifiers.lean` | the theorem falsifiers: the negation of `stage_uniformity` and of `closure_by_construction`, instantiated at the spec's own named falsifiers (a level with a `G1` check; a level-`A` read of a body), elaborated so the file builds only because the theorems refute them |

The named theorem and red-case identifiers above are load-bearing: the
micro-goal predicates match them literally, so a renamed theorem is a red
gate, not a refactor.

## 4. The fourteen micro-goals

| ID | Red (committed, observed now) | Green (predicate, live-checked) | Discharges |
|---|---|---|---|
| `MG-001` | `goal-red:MG-001` — `loomcore/` absent, so the pinned scaffold cannot build | the scaffold exists (`lean-toolchain`, `lakefile.toml`, `Loom.lean`) and `lake build` exits 0 in `loomcore/` | `exit:lakebuild` |
| `MG-002` | `corpus:…/obs-001-sixth-level.tsv` refused by the mirror now; `goal-red:MG-002` | `Lattice.lean` builds; the dump's `stages:` and `levels:` lines match the model; `levelOf` total | OBS-001 |
| `MG-003` | `corpus:…/obs-003-g1-yes.tsv` refused; `goal-red:MG-003` | the dump's ten `truth:` cells match the model; every cell of `T` is backed by a `Decidable` instance | OBS-001, `exit:redcases` |
| `MG-004` | `corpus:…/obs-003-g1-yes.tsv` refused; `goal-red:MG-004` | `theorem stage_uniformity` present in `Lattice.lean`, the package builds, and `Falsifiers.lean` refutes the negation at the named falsifier | OBS-003, `exit:theorems` |
| `MG-005` | `corpus:…/obs-004-fourth-refclass.tsv` refused; `goal-red:MG-005` | the dump's `refclasses:` line matches the model; the class set is closed under its `Decidable` | OBS-004, `exit:redcases` |
| `MG-006` | `corpus:…/obs-005-fifth-epoch.tsv` refused; `goal-red:MG-006` | the dump's `epochs:` line matches the model; the epoch set is closed | OBS-005, `exit:redcases` |
| `MG-007` | `corpus:…/obs-006-a-reads-body.tsv` refused; `goal-red:MG-007` | `theorem closure_by_construction` present and built; `Falsifiers.lean` refutes the level-`A` body read | OBS-006, `exit:theorems` |
| `MG-008` | `corpus:…/obs-050-nonmonotone-tier.tsv` refused; `goal-red:MG-008` | the dump's nine `tier:` lines match the model and the gate sets are monotone, re-derived from the dump itself | OBS-050, `exit:redcases` |
| `MG-009` | `corpus:…/obs-016-trait-two-meanings.tsv` refused; `goal-red:MG-009` | `Vocabulary.lean` builds; the dump's atom-reflex line matches the model's six words and the bijection is one-to-one | OBS-016, `exit:redcases` |
| `MG-010` | `corpus:…/obs-019-image-process-cell.tsv` refused; `goal-red:MG-010` | the dump's image line places `image` at epoch `binary` and the process-epoch reading is refused | OBS-019, `exit:redcases` |
| `MG-011` | `corpus:…/obs-001-sixth-level.tsv` … one refusal per corpus input, plus the committed model corruption `mutation-goal:MG-011` | the mirror tier green now: `m2model` verifies the model against the spec's tables, refuses every corpus mutant, and runs deterministically | `exit:redcases` |
| `MG-012` | `goal-red:MG-012` — no red cases exist to build | `loomcore/Red.lean` builds, and one `red_case_obs_*` declaration exists per corpus input, matching by name | `exit:redcases` |
| `MG-013` | `corpus:…/obs-057-unregistered-axiom.lean` refused by `axiomlint` now; `goal-red:MG-013` — `loomcore/` absent, so the gate has no object | `tools/axiomlint.py` passes over `loomcore/` (every `axiom`/`opaque` registered in `evidence/plan/axioms.tsv` with a resolving spec pointer, per D-62) and refuses the committed fixture | OBS-057, `exit:axiomgate` |
| `MG-014` | `goal-red:MG-014` — thirteen goals still red | the exit audit: every other goal green, `planlint` 6/6, `m1planlint` 6/6, `loomlint` 16/16, all three falsifier suites red-observed, all determinism records `fail=0`, all manifests verify | all four exit clauses |

The eight model mutants of `MG-011`'s red cell are, in corpus order:
`obs-001-sixth-level.tsv`, `obs-003-g1-yes.tsv`, `obs-004-fourth-refclass.tsv`,
`obs-005-fifth-epoch.tsv`, `obs-006-a-reads-body.tsv`,
`obs-016-trait-two-meanings.tsv`, `obs-019-image-process-cell.tsv`,
`obs-050-nonmonotone-tier.tsv`; the ninth corpus input,
`obs-057-unregistered-axiom.lean`, is refused by `tools/axiomlint.py` (its
committed `--selftest`), which is delivered with this plan because it needs no
Lean — only a scanner and the register D-62 already fixes.

## 5. The M2-plan's own gates

`tools/m2planlint.py` reads this document, the register, the model, the corpus,
the 1.1 plan, the ledger and the decision log; six rules, each with a
committed mutation that reddens exactly its own rule
(`tools/m2plan_mutations.py`, observed by `tools/m2plan_falsify.py` into
`evidence/plan/m2-falsifiers.txt`):

| Rule | Checks |
|---|---|
| `m2_anchors` | every `OBS-nnn`, `D-n` and `MG-nnn` this document cites resolves (ledger, decision log, register), and every exit clause it cites is one of the four; the nine discharged OBS ids and the four exit clauses are each named here |
| `m2_goals` | the register is well-formed: unique contiguous `MG-001…`, eight columns, locator cells match the closed vocabularies, `state` is `red` or `green`, every `test` and `artifact` file resolves |
| `m2_ordering` | every locator resolves, state-blind: corpus reds to committed inputs *and* their `REFUSED` lines in the committed corpus evidence; `mutation-m2` reds to committed mutations *and* their `RED-OBSERVED` lines; `mutation-goal` reds to committed goal falsifiers *and* their red observations; `goal-red`/`goal-green` to predicates in `m2goals.py` *and* their observation lines in `evidence/plan/m2-goals.txt`; every goal carries at least one red and one green |
| `m2_scope` | discharges are closed-world: every token is one of M2's nine OBS ids or four exit clauses; every one of the thirteen is discharged; every goal discharges at least one commitment; every file pinned by `evidence/plan/m2-manifest.txt` is reached by some goal's locators, except the plan's own gate-set files, which are pinned but self-gated (validator-last, §6) |
| `m2_witness` | the live audit: a fresh `m2goals.py` run reproduces `evidence/plan/m2-goals.txt` byte-for-byte (committed read before the fresh run, so the comparison cannot be vacuous) and every row's `state` matches its live predicate in both directions; the register shape obeys §2's protocol (a red row carries `goal-red:`, a green row carries `goal-green:` and no `goal-red:`); a green goal carries exactly one committed goal falsifier and a red goal none; the committed falsifier record is red-observed for exactly six rule mutations plus every green goal; a fresh corpus run reproduces `evidence/plan/m2-corpus.txt` with every input `REFUSED` under its pinned law; `m2model` verifies the model against the spec; the committed drill record holds `drills=9 pass=9 fail=0`; and the M1 plan's committed evidence still holds (`fail=0` records, manifests verifying) |
| `m2_mutations` | `tools/m2plan_mutations.py` carries exactly one committed mutation per rule of this gate set, and the falsifier suite observes each red |

The set carries the rest of the discipline unchanged: the protocol drill
`tools/m2drill.py` (nine scenarios, one green acceptance and eight refusals,
into `evidence/plan/m2-drill.txt`); the determinism harness
`tools/m2plan_determinism.py` (three lint runs, two working directories, the
falsifier suite, the goal runner, the corpus run and the drill each run twice
and byte-identical, committed evidence compared to fresh runs that have not
yet overwritten it, manifest regenerated and verified, into
`evidence/plan/m2-gate-determinism.txt`); the green run committed in
`evidence/plan/m2-gate-all.txt`; the pinned files hashed in
`evidence/plan/m2-manifest.txt` — growing at M2 exit to pin
`loomcore/lean-toolchain`, `lakefile.toml`, `Lattice.lean`, `Vocabulary.lean`,
`Dump.lean`, `Red.lean` and `Falsifiers.lean`, so the toolchain drift the 1.1
plan's risk table names cannot happen silently; and
`validation/m2_independent_check.py` re-derives every check from scratch,
importing nothing from `tools/`. This document is therefore subject to the
same discipline it proposes: every rule above was observed red before it is
trusted green, and every micro-goal is observed red now and will be refused
until its predicate passes.

## 6. Honesty register: what this plan does not claim

- **The greens are not witnessed.** No `loomcore/` file exists at delivery;
  M2's four exit clauses are *defined and falsified*, not discharged. The
  register's red states are the plan's own claim, and they are the TDD red:
  committed predicates, failing now, each with its falsifier input committed.
- **The mirror is not the artifact.** `tools/m2model.py` refuses every corpus
  mutant today, but discharging OBS-001…050 at level V3 takes Lean theorems,
  and OBS-016/019 at level V2 take the Lean checker over its corpus. The
  mirror's office is red observability and the round-trip target
  (`Dump.lean`), nothing more.
- **Green witnessing is environment-bound.** `goal-green:` observations require
  the pinned Lean toolchain on the observing machine. In a Lean-less
  environment the true live state of every Lean goal is red, and the gate
  reports exactly that; a green register row in a Lean-less environment is a
  refused plan, not a passed one.
- **The axiom gate is vacuously green today.** `loomcore/` is empty, so
  `axiomlint` passes over nothing; what is witnessed now is its refusal of the
  committed unregistered-axiom fixture, its register-pointer resolution, and
  its CLI contract. The gate's object appears with `loomcore/` itself.
- **The M1 set is verified through its records.** `m2_witness` checks the M1
  evidence files' integrity — manifests verifying, determinism records at
  `fail=0`, falsifier evidence reproduced — rather than re-running
  `m1planlint`'s full audit on every M2 gate run; the M2 exit audit (MG-014)
  re-runs the M1 gate set in full once, at exit. Nothing here re-gates M1's
  own delivery; that was M1's office and it stays closed.
- **The register validates itself last.** As with M1, no micro-goal gates
  `m2planlint` itself; this plan's own gates are the plan-of-the-plan,
  validated by their own mutations. A register row for the validator would be
  circular; the falsifier suite is the boundary.
- **Findings of the extension audit, repaired in this delivery.** The audit
  that hardened this set found two real defects in the first delivery of the
  M2 plan's own gates, both repaired here and both witnessed by committed
  drill scenarios:
  - **F-M2-1 (vacuous comparisons, real).** `m2_witness`, the determinism
    harness and the independent check compared committed evidence with a
    fresh run's output *after* the fresh run had already overwritten the
    committed file (`m2goals`, `m2model --corpus` and `m2plan_falsify` all
    write their evidence) — the "committed evidence reproduced" checks were
    byte-trivially true and could never redden. **Repair:** every comparison
    reads the committed file before the fresh run; the drill's
    `d09-tampered-goal-evidence` is the standing red witness that a tampered
    evidence file reddens the witness.
  - **F-M2-2 (hardcoded count, real).** `m2_witness` demanded exactly
    "7/7" red-observed falsifiers, which is true only while a single goal is
    green; a legitimate M2-in-progress tree (two goals green, eight
    committed falsifiers) would have been refused. **Repair:** the expected
    count is derived — six rule mutations plus the register's green rows —
    and the drill's `d01-correct-flip` witnesses a two-green tree accepted.
  - **F-M2-3 (tautological manifest check, real).** The M2 determinism
    harness had the same shape the M1 audit found there: it regenerated the
    m2 manifest from the files and verified the files against the manifest it
    had just written — always true — overwriting the committed manifest and
    silently re-pinning tampered files. **Repair:** the committed manifest is
    verified against the files first and the regeneration must be
    byte-identical to the committed one; a drifted pinned file reddens the
    harness, witnessed by the `M2RedArms` drift arm.
  - The M1 set's corresponding findings (F-M1-4, F-M1-5 — the read-after-run
    committed-evidence comparisons and the tautological manifest check in
    `m1plan_determinism.py`) were recorded here as "repair declined" when
    this document was first delivered; the owner then commissioned the M1
    hardening pass explicitly, and they are repaired there, with committed
    red arms (`M1NonVacuity`), in the M1 plan's own findings register.
- **CI is not a gate of this set.** No claim in this document or its evidence
  depends on a continuous-integration service; the validation surface is the
  committed tools, harnesses and independent check, all of which run
  deterministic and green in a plain checkout. When a CI runner becomes
  available it may run the same set, but its absence reddens nothing.
- **The drill's synthetic loomcore is a rehearsal, not an implementation.**
  MG-013's predicate is the only one a synthetic `loomcore/` can turn green
  without a Lean toolchain (it needs only a directory with no unregistered
  axioms); the drill therefore proves the register, protocol, falsifier and
  evidence machinery end to end — not the Lean theorems, whose green still
  requires the pinned toolchain and stays red until M2 implements it.
- **Theorem statements are pinned by name, not by proof script.** The
  predicates match `stage_uniformity`, `closure_by_construction` and the
  `red_case_obs_*` names; *how* they are proved is M2's own work, checked by
  `lake build` under the pinned toolchain, and the trust statement of D-58's
  honesty clause — Lean's kernel, no more — is the ceiling of every green
  observation this register will ever record.

## 7. Summary

M2 is fourteen micro-goals with committed falsifier inputs, committed green
predicates, and a live state column that refuses every lie in both
directions; the nine discharged OBS rows and four exit clauses are covered by
the register; the model, the corpus and the mirror checker make every red
observable today, each corpus refusal pinned to the law it violates; the
protocol is rehearsed end to end by a nine-scenario drill that accepts the
one correct transition and refuses all eight deviations; and the whole is
held to red-before-green, mutation locality, byte-identical determinism, a
hash-pinned manifest and a from-scratch independent re-check whose
committed-evidence comparisons are proven non-vacuous. The plan is delivered
red, by construction: its success condition is that implementing M2 turns it
green, goal by goal, falsifier by falsifier, until the exit audit runs and the
ledger's nine rows stand at their levels.
