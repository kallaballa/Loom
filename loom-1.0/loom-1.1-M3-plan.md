# Loom 1.1 — M3 Implementation Plan (Machine-Validated, TDD)

**Status: GATED (red, by construction).** This document decomposes milestone `M3` of
`loom-1.1-plan.md` (Core syntax, statics, effects: the typing relation, its
decidability, and the stage laws) into sixteen micro-goals, each driven
test-first. Like the M2 plan, M3 is *not yet implemented*: `loomcore/` does not
exist, M2's own register stands thirteen rows red, and no M3 theorem has been
checked. This plan is therefore machine-validated **in the red state it
demands**: every micro-goal's green predicate is committed now, deterministic,
and observed failing now; every falsifier input the implementation must refuse
is committed now and refused now by a mirror checker; and the register's
`state` column must agree with the live predicate observation on every gate
run, in both directions. Nothing here modifies the validated 1.0 surface, the
ratified 1.1 plan, the closed M1 set or the M2 plan's own gates, with one
recorded exception: the ledger's `OBS-035` claim text, which is M3's own row to
discharge and which inverted the spec's law, is repaired here (F-M3-1, §5), with
the manifest cascade M1's own F-M1-1 repair established and the repair itself
pinned evergreen by the mirror.

**Aim.** `loom-1.1-plan.md` §6 names M3's exit gate in three clauses —
"type-checking decidability theorem", "stage-0 closure theorem", "refusal
proofs committed" — and its discharges in ledger rows. The milestone table's
`M3` cell names ten (`OBS-012–014, 027, 029, 030, 032, 035, 041, 052`); the
ledger, which D-60 makes the committed registry of record, assigns an eleventh,
`OBS-033` (an effect performed and omitted from the row is refused), whose
artifact `loomcore/Effects.lean` and milestone `M3` the ledger already fix.
The registry governs, and this plan's closed world is the ledger's eleven:
`OBS-012`, `OBS-013`, `OBS-014`, `OBS-027`, `OBS-029`, `OBS-030`, `OBS-032`,
`OBS-033`, `OBS-035`, `OBS-041` and `OBS-052`. This plan makes each commitment
a micro-goal with (a) a committed falsifier input, (b) a committed,
deterministic green predicate, and (c) a machine-resolvable locator for both,
recorded in the committed register `evidence/plan/m3-microgoals.tsv`.
"Machine-validated plan" is decidable: `m3planlint` exit 0 with every
micro-goal's state matching its live predicate observation, every corpus
falsifier refused under its pinned law, and the register/plan/ledger
cross-checks below.

## 1. What "machine-validated" means for this document

The register is one row per micro-goal, eight columns: `id`, `red`, `green`,
`discharges`, `test`, `artifact`, `state`, `note`. Locators are closed
vocabularies:

- `red` is one of `corpus:<path>` (a committed falsifier input in
  `evidence/plan/m3-corpus/` that the goal's checker must refuse),
  `goal-red:<MG-id>` (the goal's own green predicate, observed failing now by
  `tools/m3goals.py`), `mutation-m3:<m3planlint rule>` (a committed mutation of
  this plan's own gate set), or `mutation-goal:<id>` (a committed falsifier of
  an already-green goal, from `tools/m3goal_mutations.py`).
- `green` is one of `goal-green:<MG-id>` (the goal's predicate, observed
  passing), `rule-m3:<rule>`, `rule-plan:<rule>`, `rule-m2:<rule>`,
  `tool:<path>` or `evidence:<path>` (a committed file hash-pinned by
  `evidence/plan/m3-manifest.txt`).
- `discharges` is a subset of M3's own commitments: the eleven OBS rows above
  and the three exit clauses of M3's exit gate, in its own order —
  `exit:decidability` ("type-checking decidability theorem"),
  `exit:stage0closure` ("stage-0 closure theorem"), `exit:refusals` ("refusal
  proofs committed").
- `state` is `red` or `green` and is a *live claim*, not a record: the gate
  refuses any row whose state disagrees with what `tools/m3goals.py` observes
  now.

**The mirror tier.** Every statics and effects fact M3 mechanizes is finite and
already pinned by the spec's own tables and sentences (`loomlint`'s effects
and lattice rules gate the spec document; §6.10's table fixes the nine effects
with their stages, arities, legality and row forms). This plan commits those
facts once more as a machine-readable model, `evidence/plan/m3-model.tsv`,
verified against the spec by `tools/m3model.py` (the nine-effect table of
§6.10, the stage-0 closure of §6.4 and §2.5, the downward-dependence rule of
§2.5, `Fin.wrap` as the single checked boundary of §2.6, the two identifier
positions of §6.8, the interconversion directions of §6.12, the two runtime
interfaces of §7 with their shape, and `G2`'s non-existence of §1.1), and
commits one falsifier input per discharged OBS row in `evidence/plan/m3-corpus/`.
The mirror is *not* the normative artifact — the Lean definitions are, at V3,
the level D-59 assigns — but it is what makes the red side of every goal
observable today: each corpus mutant is refused now by the mirror checker, and
the same input must be refused after implementation by the Lean decider, as a
committed red case (`loomcore/RedM3.lean`). Each refusal is **law-pinned**:
every corpus input names the single statics or effects law it violates
(`downward-dependence`, `stage0-closed`, `fin-checked-boundary`,
`identifier-positions`, `effects-closed-nine`, `row-empty-pure`,
`row-omission-refused`, `interconversion-direction`, `interfaces-parameters`,
`g2-unrepresentable`), the corpus run refuses the input only if the findings
name that law, and the independent check re-derives the pinning — a mutant
refused for the wrong reason, or accepted, is a refused corpus run. The
mirror-to-Lean agreement itself is a committed predicate:
`loomcore/DumpM3.lean` must print, byte-for-byte, the canonical rendering
`tools/m3model.py --dump` prints — the round-trip discipline of D-61, applied to
definitions instead of parses. The mirror also pins the F-M3-1 repair:
`m3model` refuses a ledger whose `OBS-035` claim names the to-Option direction
as free, so the repair cannot silently revert.

## 2. The red-to-green protocol (TDD)

Per goal, the protocol is fixed and the gate enforces its shape:

1. **Red, committed now.** The goal's falsifier input is committed in
   `evidence/plan/m3-corpus/` and refused by the mirror checker now; the goal's
   green predicate is committed in `tools/m3goals.py` and observed failing now
   (`goal-red:<MG-id>`, recorded in `evidence/plan/m3-goals.txt`).
2. **Green, implemented later.** When the implementation lands, the row's
   `state` flips to `green`, its `red` cell drops `goal-red:` and gains a
   committed falsifier mutation in `tools/m3goal_mutations.py` (a corruption of
   the goal's own artifact that must redden exactly that goal's predicate), and
   its `green` cell gains `goal-green:<MG-id>`. A green row without its
   committed falsifier is a refused plan: red-before-green holds evergreen,
   exactly as the 1.0 discipline demands a gate that can always be observed
   red.
3. **Witness, live on every run.** `tools/m3goals.py` runs every predicate and
   `m3planlint`'s `m3_witness` rule compares the live observation with the
   register's `state` column, in both directions, and re-derives the committed
   `evidence/plan/m3-goals.txt` byte-for-byte.

A goal whose red cannot be reproduced by a committed corpus input, mutation or
predicate is not accepted, exactly as D-51 refused a discipline that could not
name its falsifier.

**The protocol is rehearsed, not merely described.** `tools/m3drill.py` builds
the whole transition on copied roots — a synthetic `loomcore/` (a `Runtime.lean`
declaring the two registered interface parameters, which is enough to turn
MG-012's predicate green without a Lean toolchain, because its office is the
axiom register and the interface shape, both Python-checkable), the register
flip, the falsifier entry, the evidence regeneration — and observes the gate
set accept it, all six rules green (`d01-correct-flip`). It then builds each of
the eight deviations the protocol forbids — a green without its falsifier, a
green still carrying `goal-red:`, a red with a premature falsifier, a red
without its TDD red, a green without its `goal-green:` claim, a stale
goal-evidence file, a silent green (register green, live red), and a tampered
goal-evidence file — and observes the gate refuse every one, the witness rule
reddening in each case. The drill is deterministic, its record is committed
(`evidence/plan/m3-drill.txt`, `drills=9 pass=9 fail=0`), the determinism
harness re-runs it byte-identically, and the independent check re-derives its
expectations from scratch. The tampered-evidence drill is also the standing
non-vacuity witness for every "committed evidence reproduced" check in the set:
those comparisons read the committed file *before* the fresh run that would
overwrite it, and the drill proves a tampered file reddens the witness.

## 3. The substrate, pinned before it exists

Per D-58 and the 1.1 plan's layering, M3 builds on M2's pinned scaffold
(`loomcore/lean-toolchain`, `lakefile.toml`, `Loom.lean`) and adds only *new*
files: the closed M2 set's artifacts (`Lattice.lean`, `Vocabulary.lean`,
`Dump.lean`, `Red.lean`, `Falsifiers.lean`) are M2's own office, will be
hash-pinned by the M2 manifest at M2's exit, and M3 does not modify them. The
M3 dump is therefore `DumpM3.lean` (M2's `Dump.lean` stdout is pinned
byte-exactly by the M2 predicates and must not move), the M3 red cases live in
`RedM3.lean` (as `red_case_m3_obs_*`, so no declaration collides with M2's
`red_case_obs_*`), and the M3 falsifiers in `FalsifiersM3.lean`. The M3
artifact layout is therefore fixed by this plan:

| Path | Holds |
|---|---|
| `loomcore/Syntax.lean` | Core syntax as inductive families parameterized by stage (M2's `Stage`, exactly `G0`/`G1`); effect rows as an ordered `List Effect`, never a set — D-9's non-canonicalisation law made structural |
| `loomcore/Effects.lean` | the nine effects as a closed enum (D-47) with the stage, arity, legality and row form of §6.10's table, each cell backed by a `Decidable`; the stage-0 subset closed at `emit` and `fail` (OBS-013, OBS-027, OBS-030); `theorem row_empty_is_pure` (OBS-032); `theorem row_omission_refused` (OBS-033) |
| `loomcore/Statics.lean` | the typing relation as an inductive `Ty`/`Ck` pair with `theorem typechecking_decidable` (every rule backed by a `Decidable` instance, so checking always terminates — §2.4's claimed consequence, mechanized); `theorem stage0_closure` (the stage-0 closure theorem); `theorem downward_dependence` (OBS-012); `theorem fin_checked_boundary` (OBS-014); `theorem name_infix_disjoint` (OBS-029); `theorem to_result_free` (OBS-035); `theorem g2_unrepresentable` (OBS-052) |
| `loomcore/Runtime.lean` | §7's two interfaces as explicit parameters, registered per D-62 (`runtime_scheduler_interface`, `runtime_allocator_interface` — both rows already in `evidence/plan/axioms.tsv`), each parameterized by exactly one type parameter and returning exactly one value, no effect row, never inside a stage-0 row (OBS-041) |
| `loomcore/DumpM3.lean` | prints the canonical rendering of `evidence/plan/m3-model.tsv`, byte-identical to `tools/m3model.py --dump` |
| `loomcore/RedM3.lean` | one red case per M3 corpus input — `red_case_m3_obs_012`, `_013`, `_014`, `_027`, `_029`, `_030`, `_032`, `_033`, `_035`, `_041`, `_052` — each a committed application of the matching `Decidable` to the corpus input, proved to decide `false` |
| `loomcore/FalsifiersM3.lean` | the theorem falsifiers: the negations of `stage0_closure`, `downward_dependence`, `fin_checked_boundary`, `name_infix_disjoint`, `row_empty_is_pure`, `row_omission_refused`, `to_result_free` and `g2_unrepresentable`, instantiated at the spec's own named falsifiers (a stage-0 row carrying a stage-1 effect; a type depending on a `G1` value; a second checked boundary; an operator spelling with no class method; a no-row function performing an effect; a performed effect omitted from the row; an implicit `Result`-to-`Option` coercion; a construct admitting a stage-2 value), elaborated so the file builds only because the theorems refute them |

The named theorem and red-case identifiers above are load-bearing: the
micro-goal predicates match them literally, so a renamed theorem is a red
gate, not a refactor.

## 4. Findings, repaired and recorded in this delivery

The audit that hardened this plan found one real defect in the committed set,
repaired here, and two divergences recorded rather than repaired:

- **F-M3-1 (ledger, real; repaired).** The ledger's `OBS-035` claim read
  "Option(T)/Result(T,E) interconversion: the to-Option direction is free",
  which inverts §6.12's law: the free direction is the one that ADDS
  information, `to_result(e)` (Option to Result); the to-Option direction,
  `ok()`, discards the error and is a NAMED conversion, never free. A
  milestone whose own discharge row states the opposite of the spec's law
  cannot be honestly discharged. **Repair:** the claim text now reads "the
  to-Result direction is free"; `evidence/plan/manifest.txt` is regenerated
  (the ledger's hash moved), exactly the cascade M1's F-M1-1 repair
  established; `planlint`, `m1planlint` and `m2planlint` re-verify green on
  the repaired set. The repair is pinned evergreen: `tools/m3model.py` refuses
  a ledger whose `OBS-035` claim names the to-Option direction as free, so a
  silent revert reddens MG-014, the corpus run and the witness.
- **F-M3-2 (parent plan, recorded; repair declined).** The 1.1 plan §6's
  milestone table assigns `M3` ten discharges and omits `OBS-033`, which the
  ledger assigns to `M3` (artifact `loomcore/Effects.lean`, the same file as
  its sibling `OBS-032`). Nothing gates the converse of `plan_milestones`'s
  discharge check, so no committed evidence is false; the ledger is D-60's
  registry of record and governs, and this plan's closed world is the
  ledger's eleven rows, with `m3_anchors` pinning the divergence to exactly
  `{OBS-033}` so a silent change on either side reddens. Editing the
  ratified 1.1 plan's own table is out of this plan's scope, exactly as the
  M2 plan declined to repair the closed M1 set.
- **F-M3-3 (M2 tooling, recorded; repair declined).** `tools/m2goals.py`'s
  `_dump` runs `lake env lean loomcore/Dump.lean` with the working directory
  already set to `loomcore/`, so the path resolves to
  `<root>/loomcore/loomcore/Dump.lean`, which cannot exist: the M2 dump
  round trip cannot go green as written. The defect is unobserved today
  because `loomcore/` is absent and every dump predicate is red for that
  reason; it is in the closed M2 set's own office, it will redden M2's own
  exit audit (MG-002…MG-010 can never pass together), and repairing it is
  declined here exactly as the M2 plan declined the M1 determinism defect.
  This plan's own runner avoids the shape: `tools/m3goals.py` runs
  `lake env lean DumpM3.lean` from `loomcore/`.

## 5. The sixteen micro-goals

| ID | Red (committed, observed now) | Green (predicate, live-checked) | Discharges |
|---|---|---|---|
| `MG-001` | `goal-red:MG-001` — `loomcore/` absent, so the staged core syntax cannot build | `Syntax.lean` exists, parameterizes its families by the stage and fixes the effect row as an ordered `List Effect`; the package builds | `exit:decidability` |
| `MG-002` | `corpus:…/obs-030-tenth-effect.tsv` refused by the mirror now; `goal-red:MG-002` | `Effects.lean` builds; the dump's `effects:` line matches the closed nine; every cell backed by a `Decidable` | `OBS-030` |
| `MG-003` | `corpus:…/obs-013-let-alloc-row.tsv` and `corpus:…/obs-027-io-stage0-row.tsv` refused; `goal-red:MG-003` | the dump's `stage0:` and `let:` lines match the model; the stage-0 subset is closed under a `Decidable` | `OBS-013`, `OBS-027` |
| `MG-004` | `corpus:…/obs-013-let-alloc-row.tsv` refused; `goal-red:MG-004` | `theorem stage0_closure` present in `Statics.lean`, the package builds, and `FalsifiersM3.lean` refutes the negation at the named falsifier | `OBS-013`, `OBS-027`, `exit:stage0closure` |
| `MG-005` | `goal-red:MG-005` — the typing relation does not exist to decide | `theorem typechecking_decidable` present in `Statics.lean`; every rule of the `Ty`/`Ck` pair backed by a `Decidable` instance; the package builds | `exit:decidability` |
| `MG-006` | `corpus:…/obs-012-g1-dependent-type.tsv` refused; `goal-red:MG-006` | `theorem downward_dependence` present and built; `FalsifiersM3.lean` refutes the type-on-`G1` falsifier | `OBS-012` |
| `MG-007` | `corpus:…/obs-014-third-fin-path.tsv` refused; `goal-red:MG-007` | `theorem fin_checked_boundary` present; the dump's `fin:` line matches the model (`Fin.wrap` the single checked boundary, the literal stage-0, the bound fixed by the use's type) | `OBS-014` |
| `MG-008` | `corpus:…/obs-029-infix-declared.tsv` refused; `goal-red:MG-008` | `theorem name_infix_disjoint` present; the dump's `ident:` line matches the model (a `Name` declared, an `Infix` elaborating, no declaration of its own) | `OBS-029` |
| `MG-009` | `corpus:…/obs-032-rowless-impure.tsv` refused; `goal-red:MG-009` | `theorem row_empty_is_pure` present; the dump's `purity:` line matches the model | `OBS-032` |
| `MG-010` | `corpus:…/obs-033-omitted-row-entry.tsv` refused; `goal-red:MG-010` | `theorem row_omission_refused` present and the committed red case `red_case_m3_obs_033` built in `RedM3.lean` | `OBS-033`, `exit:refusals` |
| `MG-011` | `corpus:…/obs-035-implicit-coercion.tsv` refused; `goal-red:MG-011` | `theorem to_result_free` present; the dump's `conv:` line matches the model (`to_result` free, `ok` named, no implicit coercion) | `OBS-035` |
| `MG-012` | `corpus:…/obs-041-third-interface.tsv` refused; `goal-red:MG-012` — `loomcore/` absent, so the axiom gate has no object | `Runtime.lean` declares the two interface parameters `runtime_scheduler_interface` and `runtime_allocator_interface`, both registered in `evidence/plan/axioms.tsv` per D-62; `axiomlint` passes over `loomcore/` | `OBS-041` |
| `MG-013` | `corpus:…/obs-052-stage2-value.tsv` refused; `goal-red:MG-013` | `theorem g2_unrepresentable` present; the dump's `g2:`/`stage2:` lines match the model; `FalsifiersM3.lean` refutes the stage-2-value falsifier | `OBS-052`, `exit:refusals` |
| `MG-014` | all eleven corpus inputs refused by the mirror now, plus the committed model corruption `mutation-goal:m3-mg-014-model-cell` | the mirror tier green now: `m3model` verifies the model against the spec's tables and sentences, pins the F-M3-1 repair, refuses every corpus mutant under its pinned law, and runs deterministically | `exit:refusals` |
| `MG-015` | `goal-red:MG-015` — no red cases exist to build | `loomcore/RedM3.lean` builds, and one `red_case_m3_obs_*` declaration exists per corpus input, matching by name | `exit:refusals` |
| `MG-016` | `goal-red:MG-016` — fifteen goals still red and M2 incomplete | the exit audit: every other goal green; M2's exit audit green (M3's exit requires M2's); `planlint` 6/6, `m1planlint` 6/6, `m2planlint` 6/6, `loomlint` 16/16; all five falsifier suites red-observed; all determinism records `fail=0`; all manifests verify | all three exit clauses |

The eleven model mutants are, in corpus order: `obs-012-g1-dependent-type.tsv`,
`obs-013-let-alloc-row.tsv`, `obs-014-third-fin-path.tsv`,
`obs-027-io-stage0-row.tsv`, `obs-029-infix-declared.tsv`,
`obs-030-tenth-effect.tsv`, `obs-032-rowless-impure.tsv`,
`obs-033-omitted-row-entry.tsv`, `obs-035-implicit-coercion.tsv`,
`obs-041-third-interface.tsv`, `obs-052-stage2-value.tsv`.

## 6. The M3-plan's own gates

`tools/m3planlint.py` reads this document, the register, the model, the corpus,
the 1.1 plan, the ledger and the decision log; six rules, each with a committed
mutation that reddens exactly its own rule (`tools/m3plan_mutations.py`,
observed by `tools/m3plan_falsify.py` into `evidence/plan/m3-falsifiers.txt`):

| Rule | Checks |
|---|---|
| `m3_anchors` | every `OBS-nnn`, `D-n` and `MG-nnn` this document cites resolves (ledger, decision log, register), every exit clause it cites is one of the three; the eleven discharged OBS ids and the three exit clauses are each named here; the ledger-vs-table divergence is exactly `{OBS-033}`, pinned |
| `m3_goals` | the register is well-formed: unique contiguous `MG-001…`, eight columns, locator cells match the closed vocabularies, `state` is `red` or `green`, every `test` and `artifact` file resolves |
| `m3_ordering` | every locator resolves, state-blind: corpus reds to committed inputs *and* their `REFUSED` lines in the committed corpus evidence; `mutation-m3` reds to committed mutations *and* their `RED-OBSERVED` lines; `mutation-goal` reds to committed goal falsifiers *and* their red observations; `goal-red`/`goal-green` to predicates in `m3goals.py` *and* their observation lines in `evidence/plan/m3-goals.txt`; every goal carries at least one red and one green |
| `m3_scope` | discharges are closed-world: every token is one of M3's eleven OBS ids or three exit clauses; every one of the fourteen is discharged; every goal discharges at least one commitment; every file pinned by `evidence/plan/m3-manifest.txt` is reached by some goal's locators, except the plan's own gate-set files, which are pinned but self-gated (validator-last, §7) |
| `m3_witness` | the live audit: a fresh `m3goals.py` run reproduces `evidence/plan/m3-goals.txt` byte-for-byte (committed read before the fresh run, so the comparison cannot be vacuous) and every row's `state` matches its live predicate in both directions; the register shape obeys §2's protocol (a red row carries `goal-red:`, a green row carries `goal-green:` and no `goal-red:`); a green goal carries exactly one committed goal falsifier and a red goal none; the committed falsifier record is red-observed for exactly six rule mutations plus every green goal, and every red observation is *surgical* — `locality=EXACT`, the named rule and no other, the falsified goal and no other green goal; a fresh corpus run reproduces `evidence/plan/m3-corpus.txt` with every input `REFUSED` under its pinned law; a fresh `m3model --dump` run reproduces the committed rendering `evidence/plan/m3-dump.txt` byte-for-byte (F-M3-7); `m3model` verifies the model against the spec and the ledger's `OBS-035` claim; every file pinned by `evidence/plan/m3-manifest.txt` verifies live, sha256 (F-M3-6); the committed drill record holds the nine named scenarios in their expected shape and `drills=9 pass=9 fail=0`; and the M1 and M2 plans' committed evidence still holds (manifests verifying, determinism records at `fail=0`, the M2 falsifier and drill records reproduced) |
| `m3_mutations` | `tools/m3plan_mutations.py` carries exactly one committed mutation per rule of this gate set, and the falsifier suite observes each red *and* its locality (F-M3-5): a mutation that reddens other rules besides its own is a weak falsifier, and the committed evidence says so |

The set carries the rest of the discipline unchanged: the protocol drill
`tools/m3drill.py` (nine scenarios, one green acceptance and eight refusals,
into `evidence/plan/m3-drill.txt`, rehearsing the manifest regeneration the
live hash check of F-M3-6 demands whenever a pinned file changes); the
determinism harness `tools/m3plan_determinism.py` (three lint runs, two
working directories, the falsifier suite, the goal runner, the corpus run,
the dump run and the drill each run twice and byte-identical, committed
evidence compared to fresh runs that have not yet overwritten it, manifest
regenerated and verified, into `evidence/plan/m3-gate-determinism.txt`);
the green run committed in `evidence/plan/m3-gate-all.txt`; the canonical
rendering of the model committed in `evidence/plan/m3-dump.txt` (the
`DumpM3.lean` round-trip target, F-M3-7); the pinned files hashed in
`evidence/plan/m3-manifest.txt` — growing at M3 exit to pin the seven
`loomcore/` files of §3, so the artifact set this plan fixes cannot drift
silently; and `validation/m3_independent_check.py` re-derives every check
from scratch, importing nothing from `tools/`, including the dump rendering
and the derived falsifier count. This document is therefore
subject to the same discipline it proposes: every rule above was observed red
before it is trusted green, and every micro-goal is observed red now and will
be refused until its predicate passes.

## 7. Honesty register: what this plan does not claim

- **The greens are not witnessed.** No `loomcore/` file exists at delivery and
  M2's own register stands thirteen rows red; M3's three exit clauses are
  *defined and falsified*, not discharged. The register's red states are the
  plan's own claim, and they are the TDD red: committed predicates, failing
  now, each with its falsifier input committed.
- **M3's exit is gated on M2's exit.** The dependency order of the 1.1 plan is
  total, and MG-016's predicate runs M2's goal register and refuses the audit
  while any M2 row is red. M3's greens cannot be witnessed before M2's are.
- **The mirror is not the artifact.** `tools/m3model.py` refuses every corpus
  mutant today, but discharging M3's rows at V3 takes Lean theorems and
  decidable instances. The mirror's office is red observability, the
  F-M3-1 pin, and the round-trip target (`DumpM3.lean`), nothing more.
- **Green witnessing is environment-bound.** `goal-green:` observations
  require the pinned Lean toolchain on the observing machine. In a Lean-less
  environment the true live state of every Lean goal is red, and the gate
  reports exactly that; a green register row in a Lean-less environment is a
  refused plan, not a passed one.
- **The axiom gate is vacuously green today.** `loomcore/` is empty, so
  `axiomlint` passes over nothing; what is witnessed now is the register's
  two rows, the interface shape in the mirror, and MG-012's refusal shape.
  The gate's object appears with `loomcore/` itself.
- **The M1 and M2 sets are verified through their records.** `m3_witness`
  checks the M1 and M2 evidence files' integrity — manifests verifying,
  determinism records at `fail=0`, the falsifier and drill records reproduced
  — rather than re-running their full audits on every M3 gate run; the M3 exit
  audit (MG-016) re-runs the parent gate sets in full once, at exit. Nothing
  here re-gates M1's or M2's own deliveries; those were their offices and
  they stay closed.
- **The register validates itself last.** No micro-goal gates `m3planlint`
  itself; this plan's own gates are the plan-of-the-plan, validated by their
  own mutations. A register row for the validator would be circular; the
  falsifier suite is the boundary.
- **Findings of the hardening audit, repaired in this delivery.** The
  extension audit the discipline demands found one real defect and three
  weaknesses in the first delivery of this plan's own gates; all four are
  repaired here and each repair carries a committed red arm:
  - **F-M3-4 (hardcoded count, real).** The falsifier count was hardcoded
    as `mutations=7` in the test suite and the independent check — the
    F-M2-2 defect class: a legitimate M3-in-progress tree (a second goal
    turned green, eight committed falsifiers) would have been refused.
    **Repair:** the expected count is derived — six rule mutations plus
    the register's green rows — everywhere it is checked.
  - **F-M3-5 (unobserved locality, hardening).** The falsifier suite
    observed each mutation red but never its *locality*: a mutation that
    reddened every rule would have passed as a falsifier of its own.
    **Repair:** the suite now runs all six rules per rule mutation and
    every other green goal per goal falsifier (they must stay green); the
    committed evidence carries `locality=EXACT` per observation, the
    witness requires it, and the independent check re-derives it. One
    rule is excluded from spread attribution, said plainly:
    `m3_witness` is holistic on purpose — it compares the register, the
    committed evidence and the manifest hashes as one tree, so on a
    rehearsal root whose register is mid-transition it reddens through
    no fault of the mutation; its own falsifier (the state-flip
    mutation, whose locality is observed over the five other rules) and
    the committed tamper arms witness it instead. The hardening also
    found two real consequences of the new live hash check, both
    repaired: the mutation builder now regenerates the manifest of every
    mutated root (a mutation of a pinned document must rehearse the
    regeneration the discipline demands, or the stale hash would mask
    the mutation's own locality), and the drill's regeneration order is
    now goal evidence before falsifier suite, because `m3_ordering` reads
    the committed goal evidence against the flipped register.
  - **F-M3-6 (out-of-gate manifest, hardening).** The lint trusted its own
    manifest only through the determinism harness and the independent
    check; a tampered pinned file did not redden the gate itself.
    **Repair:** `m3_witness` verifies every pinned hash live, sha256, on
    every gate run, and the drill rehearses the manifest regeneration so
    the protocol rehearsal stays consistent with the live check. The
    standing red arm is the committed test that tampers a pinned file.
  - **F-M3-7 (unpinned round-trip target, hardening).** The `DumpM3.lean`
    round-trip target — the canonical rendering of the model — was
    computed live but committed nowhere, so a silent change to the
    rendering would have moved the target without reddening anything.
    **Repair:** `evidence/plan/m3-dump.txt` is committed, reproduced
    byte-for-byte by a fresh `m3model --dump` on every gate run, pinned
    by the manifest, reached by MG-014's locators, re-derived
    independently from the model's rows, and its tamper is a committed
    red arm.
- **CI is not a gate of this set.** No claim in this document or its evidence
  depends on a continuous-integration service; the validation surface is the
  committed tools, harnesses and independent check, all of which run
  deterministic and green in a plain checkout.
- **The drill's synthetic loomcore is a rehearsal, not an implementation.**
  MG-012's predicate is the only one a synthetic `loomcore/` can turn green
  without a Lean toolchain (it needs only a `Runtime.lean` declaring the two
  registered parameters); the drill therefore proves the register, protocol,
  falsifier and evidence machinery end to end — not the Lean theorems, whose
  green still requires the pinned toolchain and stays red until M3 implements
  them.
- **Theorem statements are pinned by name, not by proof script.** The
  predicates match `stage0_closure`, `typechecking_decidable`,
  `downward_dependence`, `fin_checked_boundary`, `name_infix_disjoint`,
  `row_empty_is_pure`, `row_omission_refused`, `to_result_free`,
  `g2_unrepresentable` and the `red_case_m3_obs_*` names; *how* they are
  proved is M3's own work, checked by `lake build` under the pinned
  toolchain, and the trust statement of D-58's honesty clause — Lean's
  kernel, no more — is the ceiling of every green observation this register
  will ever record.

## 8. Summary

M3 is sixteen micro-goals with committed falsifier inputs, committed green
predicates, and a live state column that refuses every lie in both
directions; the eleven discharged OBS rows and three exit clauses are covered
by the register, closed over the ledger's registry of record (the parent
table's ten-row cell recorded as the F-M3-2 divergence, pinned, repair
declined); the inverted `OBS-035` claim is repaired (F-M3-1) and the repair is
pinned by the mirror; the model, the corpus and the mirror checker make every
red observable today, each corpus refusal pinned to the law it violates; the
protocol is rehearsed end to end by a nine-scenario drill that accepts the one
correct transition and refuses all eight deviations; the exit audit is gated
on M2's own exit, keeping the 1.1 plan's total dependency order; and the whole
is held to red-before-green, mutation locality, byte-identical determinism, a
hash-pinned manifest and a from-scratch independent re-check whose
committed-evidence comparisons are proven non-vacuous. The plan is delivered
red, by construction: its success condition is that implementing M3 turns it
green, goal by goal, falsifier by falsifier, until the exit audit runs and
the ledger's eleven rows stand at their levels.
