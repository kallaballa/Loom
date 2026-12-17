# Loom 1.1 — M6 Implementation Plan (Machine-Validated, TDD)

**Status: GATED (red, by construction).** This document decomposes milestone `M6` of
`loom-1.1-plan.md` (Executable typechecker + `Int` law + `Send`/`Sync`) into twelve
micro-goals, each driven test-first. Like the M2, M3 and M4 plans, M6 is *not yet
implemented*: `loomcore/` does not exist, M4's own register stands eleven rows red,
M5's plan is not yet delivered, and no M6 theorem has been checked. This plan is
therefore machine-validated **in the red state it demands**: every micro-goal's
green predicate is committed now, deterministic, and observed failing now; every
falsifier input the implementation must refuse is committed now and refused now by
a mirror checker; and the register's `state` column must agree with the live
predicate observation on every gate run, in both directions. Nothing here modifies
the validated 1.0 surface, the ratified 1.1 plan, the closed M1 set, or the M2, M3
or M4 plans' own gates. The two findings the M6 audit found in the closed surface
are recorded here and pinned where a pin is possible (§4); both repairs are
declined, with reasons.

**Aim.** `loom-1.1-plan.md` §6 names M6's exit gate in two clauses — "checker runs
on the 41-fence corpus green and the mutation corpus red" and "`Int` overflow
theorem with parameterized width" — and its discharges in ledger rows. The
milestone table's `M6` cell names three (`OBS-037–039`); the ledger, which D-60
makes the committed registry of record, assigns exactly the same three — the
divergence that forced M3's F-M3-2 pin does not arise here, and this plan pins
its absence: a silent change on either side reddens `m6_anchors`. The registry
governs, and this plan's closed world is the ledger's three: `OBS-037`, `OBS-038`
and `OBS-039`, plus the two exit clauses `exit:checker` (the checker runs on the
41-fence corpus green and the mutation corpus red) and `exit:intoverflow` (the
`Int` overflow theorem with parameterized width). This plan makes each
commitment a micro-goal with (a) a committed falsifier input, (b) a committed,
deterministic green predicate, and (c) a machine-resolvable locator for both,
recorded in the committed register `evidence/plan/m6-microgoals.tsv`.
"Machine-validated plan" is decidable: `m6planlint` exit 0 with every
micro-goal's state matching its live predicate observation, every corpus
falsifier refused under its pinned law, and the register/plan/ledger
cross-checks below.

## 1. What "machine-validated" means for this document

The register is one row per micro-goal, eight columns: `id`, `red`, `green`,
`discharges`, `test`, `artifact`, `state`, `note`. Locators are closed
vocabularies:

- `red` is one of `corpus:<path>` (a committed falsifier input in
  `evidence/plan/m6-corpus/` that the goal's checker must refuse),
  `goal-red:<MG-id>` (the goal's own green predicate, observed failing now by
  `tools/m6goals.py`), `mutation-m6:<m6planlint rule>` (a committed mutation of
  this plan's own gate set), or `mutation-goal:<id>` (a committed falsifier of
  an already-green goal, from `tools/m6goal_mutations.py`).
- `green` is one of `goal-green:<MG-id>` (the goal's predicate, observed
  passing), `rule-m6:<rule>`, `rule-plan:<rule>`, `rule-m2:<rule>`,
  `rule-m3:<rule>`, `rule-m4:<rule>`, `tool:<path>` or `evidence:<path>` (a
  committed file hash-pinned by `evidence/plan/m6-manifest.txt`).
- `discharges` is a subset of M6's own commitments: the three OBS rows above
  and the two exit clauses of M6's exit gate, in its own order —
  `exit:checker` ("checker runs on the 41-fence corpus green and the mutation
  corpus red"), `exit:intoverflow` ("`Int` overflow theorem with parameterized
  width").
- `state` is `red` or `green` and is a *live claim*, not a record: the gate
  refuses any row whose state disagrees with what `tools/m6goals.py` observes
  now.

**The mirror tier.** Every `Int`-law, `Send`/`Sync` and checker fact M6
mechanizes is finite and already pinned by the spec's own sentences
(`loomlint`'s touchpoint rows gate the spec document; §6.14 states the `Int`
law — width as the target's fact, overflow as the `fail` effect's checked
boundary, the three wrapping calls as the one escape; §6.15 states the
`Send`/`Sync` classes — ordinary dictionaries checked at level `B` against the
signature, no gate added; §8.1 closes the gate set at `g0`…`g7` with no ninth
gate, and §8.11 closes the safety escapes at exactly four with the wrapping
family as the fourth; the 1.1 plan's §5 fixes the checker's artifact and corpus).
This plan commits those facts once more as a machine-readable model,
`evidence/plan/m6-model.tsv`, verified against the spec by `tools/m6model.py`
(the width law, the overflow law and its stage-0 consequence, the wrapping
surface and its registration, the `Send`/`Sync` class laws, the no-gate law
against §8.1's closed table, the checker's one-artifact law and its three
corpora, and the two §4 findings), and commits one falsifier input per
discharged OBS row in `evidence/plan/m6-corpus/`. The mirror is *not* the
normative artifact — the Lean definitions are, at V3, the level D-59 assigns —
but it is what makes the red side of every goal observable today: each corpus
mutant is refused now by the mirror checker, and the same input must be refused
after implementation by the Lean decider, as a committed red case
(`loomcore/RedM6.lean`). Each refusal is **law-pinned**: every corpus input
names the single law it violates (`int-overflow-checked`, `no-operator-wraps`,
`sendsync-class-not-gate`), the corpus run refuses the input only if the
findings name that law, and the independent check re-derives the pinning — a
mutant refused for the wrong reason, or accepted, is a refused corpus run.
The law vocabulary itself is pinned (F-M6-5): every law the mirror's
expectation map carries is named in this document, so a silent rename on
either side reddens `m6_anchors` surgically, and the independent check
re-derives the pin from its own constants. The corpus is a closed set
(F-M6-7): exactly the three committed names, each a single-cell
deviation of the committed model — a deleted input, a smuggled fourth
file (however correctly refused) and a multi-cell mutant under a
committed name are all refused corpus runs, and the independent check
re-derives both the closed set and the single-cell family from its own
constants. The no-gate law is pinned
against §8.1's own table twice over (F-M6-4): no gate row is the
`Send`/`Sync` crossing, and the table's identifiers are exactly `g0`…`g7`
— the closed set the no-ninth-gate law leans on, so a ninth gate under
any name, or a silently deleted gate, reddens the mirror. The
mirror-to-Lean agreement itself is a committed predicate:
`loomcore/DumpM6.lean` must print, byte-for-byte, the canonical rendering
`tools/m6model.py --dump` prints — the round-trip discipline of D-61, applied
to definitions instead of parses. The mirror also pins the ledger's M6
artifact rows (the three rows must point at exactly `loomcore/IntLaw.lean` and
`loomcore/SendSync.lean`, and OBS-040's initializer row must stay M8's —
F-M6-1's arm) and the exit-cell disambiguation (F-M6-2's arm), and it pins the
checker's corpus numbers against the 1.0 set's own committed evidence: the
41-fence parse record and the 19-mutation falsifier record are read, not
restated, so a drifted parent evidence file reddens the mirror.

## 2. The red-to-green protocol (TDD)

Per goal, the protocol is fixed and the gate enforces its shape:

1. **Red, committed now.** The goal's falsifier input is committed in
   `evidence/plan/m6-corpus/` and refused by the mirror checker now; the goal's
   green predicate is committed in `tools/m6goals.py` and observed failing now
   (`goal-red:<MG-id>`, recorded in `evidence/plan/m6-goals.txt`).
2. **Green, implemented later.** When the implementation lands, the row's
   `state` flips to `green`, its `red` cell drops `goal-red:` and gains the
   locator of a committed falsifier mutation in `tools/m6goal_mutations.py`
   (a corruption of the goal's own artifact that must redden exactly that
   goal's predicate), and its `green` cell gains `goal-green:<MG-id>`. A green
   row without its committed falsifier is a refused plan: red-before-green
   holds evergreen, exactly as the 1.0 discipline demands a gate that can
   always be observed red.
3. **Witness, live on every run.** `tools/m6goals.py` runs every predicate and
   `m6planlint`'s `m6_witness` rule compares the live observation with the
   register's `state` column, in both directions, and re-derives the committed
   `evidence/plan/m6-goals.txt` byte-for-byte.

A goal whose red cannot be reproduced by a committed corpus input, mutation or
predicate is not accepted, exactly as D-51 refused a discipline that could not
name its falsifier.

**The protocol is rehearsed, not merely described.** `tools/m6drill.py` builds
the whole transition on copied roots — a synthetic `loomcore/` (an
`IntLaw.lean` and a `SendSync.lean` that satisfy MG-004's artifact-office
predicate without a Lean toolchain, because that predicate's office is artifact
presence, the axiom register and the decidable-instance shape, all
Python-checkable), the register flip, the falsifier entry, the evidence
regeneration — and observes the gate set accept it, all six rules green
(`d01-correct-flip`). It then builds each of the nine deviations the protocol
forbids — a green without its falsifier, a green still carrying `goal-red:`, a
red with a premature falsifier, a red without its TDD red, a green without its
`goal-green:` claim, a stale goal-evidence file, a silent green (register
green, live red), a tampered goal-evidence file, and a tampered corpus-evidence
file on a root whose manifest was regenerated, where the live hash check
cannot mask the vacancy — and observes the gate refuse every one, the witness
rule reddening in each case. The drill is deterministic, its record is
committed (`evidence/plan/m6-drill.txt`, `drills=10 pass=10 fail=0`), the
determinism harness re-runs it byte-identically, and the independent check
re-derives its expectations from scratch. The tampered-evidence drill is also
the standing non-vacuity witness for every "committed evidence reproduced"
check in the set: those comparisons read the committed file *before* the fresh
run that would overwrite it, and the drill proves a tampered file reddens the
witness — `d09` for the goal evidence and `d10` for the corpus evidence, the
latter on a root whose manifest was regenerated so the live hash check cannot
mask the vacancy (the F-M4-3 discipline this set inherits from birth).

## 3. The substrate, pinned before it exists

Per D-58 and the 1.1 plan's layering, M6 builds on M2's pinned scaffold
(`loomcore/lean-toolchain`, `lakefile.toml`, `Loom.lean`), M3's Core syntax,
effects and statics (the typing relation and its decidability instances are
M3's `Statics.lean`), M4's evaluator and M5's elaboration (surface → Core),
and adds only *new* files: the closed M2, M3, M4 sets' artifacts are their own
offices, hash-pinned by their manifests at their exits, and M6 does not
modify them. The M6 dump is therefore `DumpM6.lean`, the M6 red cases live in
`RedM6.lean` (as `red_case_m6_obs_*`), and the M6 falsifiers in
`FalsifiersM6.lean`. The M6 artifact layout is therefore fixed by this plan:

| Path | Holds |
|---|---|
| `loomcore/IntLaw.lean` | `Int` as a signed two's-complement integer whose width is a *parameter* (a fact of the target, never fixed by the language); the overflow check as a `Decidable` instance — an operation whose result does not fit the width raises `fail(Overflow)` and propagates up the row (OBS-037); `theorem int_overflow_checked` (the checked boundary, proved for every width); `theorem no_operator_wraps` (no operator wraps; the wrapping surface is exactly the three named library calls, OBS-038) |
| `loomcore/SendSync.lean` | `Send(T)` and `Sync(T)` as ordinary classes, each a dictionary requirement checked against the signature at level `B`, as a `Decidable` instance (OBS-039); `theorem sendsync_checked_at_b` (the crossing is checked by the type checker at level `B` against the signature, and no gate is added for it) |
| `loomcore/Typecheck.lean` | the executable typechecker: the driver that runs `Statics.lean`'s decidability instances (M3's) over elaborated Core (M5's elaborator), per the 1.1 plan's §5 one-artifact law — the checker *is* the Lean definitions executed, extraction a build step, never a fork; `theorem fence_corpus_green` (the 41-fence corpus elaborates and typechecks green); `theorem mutation_corpus_refused` (the 19 committed mutations and the refusal corpus of `Totality.lean` and `Effects.lean` are refused) |
| `loomcore/DumpM6.lean` | prints the canonical rendering of `evidence/plan/m6-model.tsv`, byte-identical to `tools/m6model.py --dump` |
| `loomcore/RedM6.lean` | one red case per M6 corpus input — `red_case_m6_obs_037`, `_038`, `_039` — each a committed application of the matching `Decidable` to the corpus input, proved to decide `false` |
| `loomcore/FalsifiersM6.lean` | the theorem falsifiers: the negations of `int_overflow_checked` (instantiated at a hard-coded 64-bit width, which D-49 refuses), `no_operator_wraps` (at a wrapping `+`, an unmarked escape D-12 refuses), `sendsync_checked_at_b` (at a ninth-gate crossing, which D-15 and §8.1 refuse), `fence_corpus_green` (at a fence the checker refuses) and `mutation_corpus_refused` (at a mutant the checker accepts), elaborated so the file builds only because the theorems refute them |

The named theorem and red-case identifiers above are load-bearing: the
micro-goal predicates match them literally, so a renamed theorem is a red
gate, not a refactor. The one-artifact law is part of the layout: there is no
typing logic beside `Statics.lean`'s, and `Typecheck.lean` only drives it;
MG-004's predicate runs the axiom gate over `loomcore/` so the `Int` law, the
classes and the checker declare no unregistered parameter (D-62).

## 4. Findings, recorded in this delivery

The audit that hardened this plan probed the closed surface the way the M3 and
M4 audits did (duplicated paragraphs, retired playbook pointers, unresolved
decision cites): §6.14 and §6.15 are clean — every `[D-n]` they cite resolves
in the log, no paragraph is duplicated, no retired playbook pointer survives.
It found two real facts to record, both repairs declined:

- **F-M6-1 (spec/ledger split, real; recorded, repair declined).** §6.15 is
  one ratified subsection carrying two touchpoint rows and two laws, but the
  ledger splits it across two milestones: `Send`/`Sync` (row 9, OBS-039) is
  M6's, while the initializer law (row 10, OBS-040, `loomcore/Init.lean`) is
  M8's. The split is D-50's and the milestone table's own, and the 1.0 surface
  is validated and closed: merging or moving it would modify the ratified
  ledger or the closed surface, which no milestone plan may do. **The pin:**
  the mirror verifies the heading of §6.15 names the initializer law, that
  OBS-039's row is M6's with a `loomcore/SendSync.lean` artifact, and that
  OBS-040's row is M8's with a `loomcore/Init.lean` artifact — a silent
  reassignment on either side reddens the mirror; when the owner moves a row,
  the move is a new decision entry and the mirror's pin moves with it.
- **F-M6-2 (parent plan ambiguity, real; recorded, repair declined).** The
  1.1 plan's §5 typechecker bullet names "the 41 fences plus a mutation
  corpus and the refusal corpus" without a verdict per corpus, while its
  parsing bullet puts the mutation corpus on the *green* side (the parser
  accepts what the checker refuses — parsing is not validation). The milestone
  table's M6 exit cell disambiguates: "the 41-fence corpus green and the
  mutation corpus red". The ratified plan is closed: editing the bullet is
  out of scope, and the exit cell already governs. **The pin:** the mirror
  verifies the exit cell's words ("the mutation corpus red", "overflow
  theorem with parameterized width") are present, pins the model's
  `checker mutation-corpus` cell to `red` against them, and pins the
  41-fence and 19-mutation counts against the 1.0 set's own committed
  evidence (`evidence/gate-parse.txt`, `evidence/falsifiers.txt`) — a silent
  edit of the cell, the model or the parent evidence reddens the mirror.

No divergence arises between the ledger and the 1.1 plan's milestone table
for M6 (the three rows agree exactly), and `m6_anchors` pins the agreement
symmetrically, where M3's F-M3-2 pinned a divergence.

## 5. The twelve micro-goals

| ID | Red (committed, observed now) | Green (predicate, live-checked) | Discharges |
|---|---|---|---|
| `MG-001` | `corpus:…/obs-037-overflow-panic.tsv` refused by the mirror now; `goal-red:MG-001` | `IntLaw.lean` exists, states the overflow boundary with a `Decidable` instance, and the dump's `int:` line matches the model; the package builds | `OBS-037` |
| `MG-002` | `goal-red:MG-002` — no theorem exists to check | `theorem int_overflow_checked` present in `IntLaw.lean`, parameterized by width, and `FalsifiersM6.lean` refutes the negation at the fixed-width falsifier; the package builds | `OBS-037`, `exit:intoverflow` |
| `MG-003` | `corpus:…/obs-038-wrapping-operator.tsv` refused; `goal-red:MG-003` | `theorem no_operator_wraps` present, the committed red case `red_case_m6_obs_038` built in `RedM6.lean`; the package builds | `OBS-038` |
| `MG-004` | `goal-red:MG-004` — `loomcore/` absent, so the artifact office and the axiom gate have no object | `IntLaw.lean` and `SendSync.lean` exist, both state a `Decidable`, `axiomlint` passes over `loomcore/`, and the one-artifact law holds (the checker is `Statics.lean`'s instances executed, never a second typechecker) | `OBS-037` |
| `MG-005` | `corpus:…/obs-039-gate-crossing.tsv` refused; `goal-red:MG-005` | `SendSync.lean` exists, states the class check with a `Decidable`, and the dump's `sendsync:` line matches the model; the package builds | `OBS-039` |
| `MG-006` | `goal-red:MG-006` | `theorem sendsync_checked_at_b` present; the committed red case `red_case_m6_obs_039` built in `RedM6.lean`; the package builds | `OBS-039` |
| `MG-007` | `goal-red:MG-007` — no driver exists to run the instances | `Typecheck.lean` exists, drives `Statics`' decidability instances, and the dump's `checker:` line matches the model; the package builds | `exit:checker` |
| `MG-008` | `goal-red:MG-008` — the fence corpus has no green witness | `theorem fence_corpus_green` present in `Typecheck.lean`: all 41 fences elaborate and typecheck green; the package builds | `exit:checker` |
| `MG-009` | `goal-red:MG-009` — no red cases exist to build | `loomcore/RedM6.lean` builds, one `red_case_m6_obs_*` declaration per corpus input (three), matching by name; `theorem mutation_corpus_refused` present in `Typecheck.lean` | `OBS-037`, `OBS-038`, `OBS-039`, `exit:checker` |
| `MG-010` | `goal-red:MG-010` | `loomcore/FalsifiersM6.lean` builds and refutes the five theorem falsifiers at the spec's named falsifiers (a hard-coded width, a wrapping operator, a ninth-gate crossing, a refused fence, an accepted mutant) | `exit:intoverflow`, `exit:checker` |
| `MG-011` | all three corpus inputs refused by the mirror now, plus the committed model corruption `mutation-goal:m6-mg-011-model-cell` | the mirror tier green now: `m6model` verifies the model against the spec's §6.14, §6.15, §8.1 and §8.11 sentences, pins F-M6-1 and F-M6-2 and the ledger's M6 artifact rows, refuses every corpus mutant under its pinned law, and runs deterministically | `exit:checker` |
| `MG-012` | `goal-red:MG-012` — eleven goals still red and M5 not yet delivered | the exit audit: every other goal green; M5's exit audit green (M6's exit requires M5's, per the 1.1 plan's total dependency order — the audit demands M5's goal runner, its committed register well-formed and all green, and its manifest verifying entry-by-entry once delivered, and refuses while any of them is absent or red); `planlint` 6/6, `m1planlint` 6/6, `m2planlint` 6/6, `m3planlint` 6/6, `m4planlint` 6/6, `loomlint` 16/16; all falsifier suites red-observed; all determinism records `fail=0`; all manifests verify | `exit:checker`, `exit:intoverflow` |

The three model mutants are, in corpus order: `obs-037-overflow-panic.tsv`
(overflow is a panic that aborts, not a row fact that fails),
`obs-038-wrapping-operator.tsv` (the `+`, `-` and `*` operators wrap) and
`obs-039-gate-crossing.tsv` (the crossing is a ninth trust gate).

## 6. The M6-plan's own gates

`tools/m6planlint.py` reads this document, the register, the model, the
corpus, the 1.1 plan, the ledger and the decision log; six rules, each with a
committed mutation that reddens exactly its own rule
(`tools/m6plan_mutations.py`, observed by `tools/m6plan_falsify.py` into
`evidence/plan/m6-falsifiers.txt`):

| Rule | Checks |
|---|---|
| `m6_anchors` | every `OBS-nnn`, `D-n` and `MG-nnn` this document cites resolves (ledger, decision log, register), every exit clause it cites is one of the two; the three discharged OBS ids and the two exit clauses are each named here; every corpus law of the mirror's expectation map is named here (the law pin, F-M6-5); the ledger's M6 rows and the milestone table's M6 cell agree exactly, and the agreement is pinned (a silent change on either side reddens) |
| `m6_goals` | the register is well-formed: unique contiguous `MG-001…`, eight columns, locator cells match the closed vocabularies, `state` is `red` or `green`, every `test` and `artifact` file resolves |
| `m6_ordering` | every locator resolves, state-blind: corpus reds to committed inputs *and* their `REFUSED` lines in the committed corpus evidence; `mutation-m6` reds to committed mutations *and* their `RED-OBSERVED` lines; `mutation-goal` reds to committed goal falsifiers *and* their red observations; `goal-red`/`goal-green` to predicates in `m6goals.py` *and* their observation lines in `evidence/plan/m6-goals.txt`; every goal carries at least one red and one green; every locator that names an m6-set file — a corpus input, a `tool:` or `evidence:` path — names a file the m6 manifest pins (the locator pin, F-M6-9) |
| `m6_scope` | discharges are closed-world: every token is one of M6's three OBS ids or two exit clauses; every one of the five is discharged; every goal discharges at least one commitment; every file pinned by `evidence/plan/m6-manifest.txt` is reached by some goal's locators, except the plan's own gate-set files, which are pinned but self-gated (validator-last, §7) |
| `m6_witness` | the live audit: **every committed-evidence read is hoisted above the first fresh run (the F-M4-3 discipline this set inherits from birth), so no reproduction comparison can be vacuous in any register state** — a fresh `m6goals.py` run reproduces `evidence/plan/m6-goals.txt` byte-for-byte and every row's `state` matches its live predicate in both directions; the register shape obeys §2's protocol (a red row carries `goal-red:`, a green row carries `goal-green:` and no `goal-red:`); a green goal carries exactly one committed goal falsifier and a red goal none; the committed falsifier record is red-observed for exactly six rule mutations plus every green goal, and every red observation is *surgical* — `locality=EXACT`, the named rule and no other, the falsified goal and no other green goal; a fresh corpus run reproduces `evidence/plan/m6-corpus.txt` with every input `REFUSED` under its pinned law; a fresh `m6model --dump` run reproduces the committed rendering `evidence/plan/m6-dump.txt` byte-for-byte; `m6model` verifies the model against the spec, the F-M6-1/F-M6-2 pins and the ledger's M6 artifact rows; every file pinned by `evidence/plan/m6-manifest.txt` verifies live, sha256, and the manifest's pinned set is exactly the determinism harness's file list, in both directions (the membership pin, F-M6-8); the committed drill record holds the ten named scenarios in their expected shape and `drills=10 pass=10 fail=0`; and the M1, M2, M3 and M4 plans' committed evidence still holds (manifests verifying, determinism records at `fail=0`, the M2, M3 and M4 falsifier, corpus and drill records reproduced) |
| `m6_mutations` | `tools/m6plan_mutations.py` carries exactly one committed mutation per rule of this gate set, and the falsifier suite observes each red *and* its locality: a mutation that reddens other rules besides its own is a weak falsifier, and the committed evidence says so |

The set carries the rest of the discipline unchanged: the protocol drill
`tools/m6drill.py` (ten scenarios, one green acceptance and nine refusals,
into `evidence/plan/m6-drill.txt`, rehearsing the manifest regeneration the
live hash check demands whenever a pinned file changes); the determinism
harness `tools/m6plan_determinism.py` (three lint runs, two working
directories, the falsifier suite, the goal runner, the corpus run, the dump
run and the drill each run twice and byte-identical, committed evidence
compared to fresh runs that have not yet overwritten it, manifest regenerated
and verified, into `evidence/plan/m6-gate-determinism.txt`); the green run
committed in `evidence/plan/m6-gate-all.txt`; the canonical rendering of the
model committed in `evidence/plan/m6-dump.txt` (the `DumpM6.lean` round-trip
target); the pinned files hashed in `evidence/plan/m6-manifest.txt` — growing
at M6 exit to pin the six `loomcore/` files of §3, so the artifact set this
plan fixes cannot drift silently; and `validation/m6_independent_check.py`
re-derives every check from scratch, importing nothing from `tools/`,
including the dump rendering, the refusal reasons (the F-M4-4 discipline this
set inherits from birth), the corpus counts and the derived falsifier count.
This document is therefore subject to the same discipline it proposes: every
rule above was observed red before it is trusted green, and every micro-goal
is observed red now and will be refused until its predicate passes.

## 7. Honesty register: what this plan does not claim

- **The greens are not witnessed.** No `loomcore/` file exists at delivery,
  M4's own register stands eleven rows red and M5's plan is not yet
  delivered; M6's two exit clauses are *defined and falsified*, not
  discharged. The register's red states are the plan's own claim, and they
  are the TDD red: committed predicates, failing now, each with its
  falsifier input committed.
- **M6's exit is gated on M5's exit, and M5's plan does not exist yet.** The
  dependency order of the 1.1 plan is total, and MG-012's predicate refuses
  the audit while M5's goal runner or committed register is absent or any
  M5 row is red (F-M6-3's hardened gate) — the total order is enforced by
  the register, not by the gate's record checks. When M5's plan lands, its
  register becomes an input of this audit exactly as M4's is today; M6's
  greens cannot be witnessed before M5's are.
- **The mirror is not the artifact.** `tools/m6model.py` refuses every corpus
  mutant today, but discharging M6's rows at V3 takes Lean theorems and
  decidable instances. The mirror's office is red observability, the F-M6-1
  and F-M6-2 pins, the ledger artifact pin, the parent-evidence count pins,
  and the round-trip target (`DumpM6.lean`), nothing more.
- **Green witnessing is environment-bound.** `goal-green:` observations require
  the pinned Lean toolchain on the observing machine. In a Lean-less
  environment the true live state of every Lean goal is red, and the gate
  reports exactly that; a green register row in a Lean-less environment is a
  refused plan, not a passed one.
- **The axiom gate is vacuously green today.** `loomcore/` is empty, so
  `axiomlint` passes over nothing; what is witnessed now is the register's
  rows, the artifact-office shape in MG-004's predicate, and the drill's
  synthetic `loomcore/` refusal arm. The gate's object appears with
  `loomcore/` itself.
- **The M1–M4 sets are verified through their records.** `m6_witness` checks
  the M1, M2, M3 and M4 evidence files' integrity — manifests verifying,
  determinism records at `fail=0`, the falsifier, corpus and drill records
  reproduced — rather than re-running their full audits on every M6 gate run;
  the M6 exit audit (MG-012) re-runs the parent gate sets in full once, at
  exit. Nothing here re-gates M1's, M2's, M3's or M4's own deliveries; those
  were their offices and they stay closed.
- **The register validates itself last.** No micro-goal gates `m6planlint`
  itself; this plan's own gates are the plan-of-the-plan, validated by their
  own mutations. A register row for the validator would be circular; the
  falsifier suite is the boundary.
- **The hardening discipline is inherited, and this set's own audit is
  recorded here.** The F-M4-3 repair (committed-evidence reads hoisted
  above the first fresh run) and the F-M4-4 repair (refusal reasons
  re-derived by the independent check) are built into this set from
  birth, each with its committed red arm (`d10` and the unpinned-law
  test). The extension audit this delivery added probed the set's own
  machinery with adversarial corruptions before extending it and found
  four real weaknesses, all repaired here, each repair carrying a
  committed red arm:
  - **F-M6-3 (M5 exit gate presence-only, real).** The exit audit's M5
    gate checked only that M5's goal runner existed and observed green:
    a stub runner — or a delivered M5 whose register was absent or
    carried a red or malformed row — would pass it vacuously, and the
    total dependency order would be enforced by a presence check, not a
    state check. **Repair:** the gate demands M5's committed register
    (`evidence/plan/m5-microgoals.tsv`) exists, is well-formed, and is
    all green, *and* that the runner observes green; the probe that
    planted an all-green stub with no register now refuses the audit.
    **Arms:** the stub-runner tests (no register; a register with a red
    row) and a positive control (a stub with a well-formed all-green
    register passes the gate), so the check cannot rot into a refusal
    that proves nothing.
  - **F-M6-4 (ninth-gate probe gap, hardening).** The mirror's no-gate
    law refused a §8.1 gate-table row naming `Send`/`Sync`, but never
    checked the table's identifiers are exactly `g0`…`g7` — a ninth gate
    under any other name, or a silently deleted gate, left the mirror
    green even though §6.15's "no gate is added" leans on the set being
    closed at eight. **Repair:** the mirror verifies the table holds
    exactly `g0`…`g7`; the probes that planted a `g8` row and deleted
    the `g7` row both redden it now. **Arms:** the ninth-gate and
    deleted-gate tests; the independent check re-derives the closed-set
    check from its own constants.
  - **F-M6-5 (unpinned law vocabulary, hardening).** The three corpus
    law labels lived only in the mirror's expectation map and the
    committed corpus evidence; this document named them in prose but
    nothing refused a silent rename on either side — a law renamed in
    the tool left the plan stale, and a law renamed in the plan left
    the evidence unverifiable by anything surgical. **Repair:**
    `m6_anchors` pins every law of the mirror's expectation map to this
    document's own words; the probe that renamed a law in the plan
    reddens exactly `m6_anchors`. **Arms:** the law-rename test and the
    independent check's from-scratch re-derivation of the pin.
  - **F-M6-6 (dead manifest entry, minor, repaired).** The exit audit's
    manifest loop carried a `None`-count entry for the undelivered M5
    manifest — a silent skip — so a delivered M5 whose manifest drifted
    would never have been checked at exit. **Repair:** a present M5
    manifest is verified live, entry by entry, whatever its length.
    **Arms:** the tampered-M5-manifest test and its positive control.

  A **second** extension audit, run on the hardened set before this
  delivery closed, probed three more surfaces and found three more
  weaknesses, all repaired with committed red arms:
  - **F-M6-7 (unclosed corpus, real).** The corpus run was green on any
    set of inputs it could refuse: a *deleted* committed input left it
    green (`inputs=2 refused=2`), a *smuggled* fourth single-cell mutant
    left it green (`inputs=4 refused=4`), and a multi-cell deviation
    under a committed name was refused without ever flagging that the
    mutant family had drifted — the run refused *corruptions*, not
    *membership*. Only the witness's byte-comparison of the committed
    evidence caught the first two, and nothing caught the third.
    **Repair:** the corpus is a closed set — exactly the three committed
    names, each a single-cell deviation of the committed model; a
    deleted input, a smuggled file and a multi-cell mutant are all
    refused corpus runs. **Arms:** the deleted-input, smuggled-input
    and multi-cell tests, the committed three's positive control (the
    pipeline's corpus reproduction check), and the independent check's
    from-scratch re-derivation of both the closed set and the
    single-cell family.
  - **F-M6-8 (manifest membership blind in the witness, real).** The
    every-run witness verified every pinned hash but never the pinned
    *set*: a file silently dropped from the determinism harness's list
    (with the manifest regenerated) left the witness green, and only
    the exit audit's count check — red until M6 completes — would have
    caught it. **Repair:** the witness pins the manifest's membership
    to the harness's file list live, in both directions: a missing pin
    and a pin the harness does not name both redden it. **Arms:** the
    shrunken-manifest test (drop one file from the harness list,
    regenerate, and exactly the witness reddens) and the independent
    check's from-filesystem re-derivation: every m6-set file on disk is
    a manifest entry.
  - **F-M6-9 (unpinned locators, real).** A green cell could cite an
    m6 file the manifest does not pin: a scratch `evidence/plan/m6-*.md`
    created on disk and cited as green evidence passed every rule, so
    the register's integrity claims could silently step outside the
    manifest's integrity mechanism. **Repair:** `m6_ordering` demands
    every locator that names an m6-set file — a corpus input, a `tool:`
    or `evidence:` path — names a file the m6 manifest pins; parent-set
    files stay exempt, their pinning their own sets' office. **Arms:**
    the unpinned-locator test — the ordering's locator pin reddens, the
    witness's membership pin co-reddens the same smuggled file by design
    (F-M6-8's filesystem derivation), and no other rule fires — and the
    independent check's re-derivation over every register locator.
- **CI is not a gate of this set.** No claim in this document or its evidence
  depends on a continuous-integration service; the validation surface is the
  committed tools, harnesses and independent check, all of which run
  deterministic and green in a plain checkout.
- **The drill's synthetic loomcore is a rehearsal, not an implementation.**
  MG-004's predicate is the only one a synthetic `loomcore/` can turn green
  without a Lean toolchain (it needs only the two artifacts present, a
  `Decidable` stated, and no unregistered axiom); the drill therefore proves
  the register, protocol, falsifier and evidence machinery end to end — not
  the Lean theorems, whose green still requires the pinned toolchain and
  stays red until M6 implements them.
- **Theorem statements are pinned by name, not by proof script.** The
  predicates match `int_overflow_checked`, `no_operator_wraps`,
  `sendsync_checked_at_b`, `fence_corpus_green`, `mutation_corpus_refused`
  and the `red_case_m6_obs_*` names; *how* they are proved is M6's own work,
  checked by `lake build` under the pinned toolchain, and the trust statement
  of D-58's honesty clause — Lean's kernel, no more — is the ceiling of every
  green observation this register will ever record.
- **The initializer law is M8's row, recorded here only.** The model carries
  `boundary initializers M8` (F-M6-1's record): §6.15's second paragraph and
  touchpoint row 10 are OBS-040's subject, and M6 claims no credit for them.
- **The typechecking decidability theorem is M3's row, recorded here only.**
  The checker's termination is M3's `typechecking_decidable` consequence
  executed; M6's `Typecheck.lean` drives it and claims no new theorem for it.

## 8. Summary

M6 is twelve micro-goals with committed falsifier inputs, committed green
predicates, and a live state column that refuses every lie in both
directions; the three discharged OBS rows and two exit clauses are covered by
the register, closed over the ledger's registry of record (the parent table
agrees exactly, and the agreement is pinned, where M3's was a pinned
divergence); the §6.15 milestone split and the parent plan's mutation-corpus
ambiguity are recorded as F-M6-1 and F-M6-2, repairs declined, both pinned by
the mirror against the ledger, the exit cell and the 1.0 set's own committed
evidence; the model, the corpus and the mirror checker make every red
observable today, each corpus refusal pinned to the law it violates; the
protocol is rehearsed end to end by a ten-scenario drill that accepts the one
correct transition and refuses all nine deviations; the exit audit is gated on
M5's own exit — refusing today, because M5's plan is not yet delivered —
keeping the 1.1 plan's total dependency order; and the whole is held to
red-before-green, mutation locality, byte-identical determinism, a
hash-pinned manifest and a from-scratch independent re-check whose
committed-evidence comparisons are proven non-vacuous by design, inheriting
the F-M4-3 and F-M4-4 repairs with their committed red arms; the first
extension audit's four findings (F-M6-3, F-M6-4, F-M6-5, F-M6-6) and the
second audit's three (F-M6-7, F-M6-8, F-M6-9) repaired the same way —
each with a committed red arm and a positive control, and each
re-derived from scratch by the independent check. The
plan is delivered red, by construction: its success condition is that
implementing M6 turns it green, goal by goal, falsifier by falsifier,
until the exit audit runs and the ledger's three rows stand at their
levels — and the checker the 1.1 plan promises becomes the executable
thing its §5 words name: `Statics.lean`'s decidability instances, run
over the corpus, one artifact, never a fork.
