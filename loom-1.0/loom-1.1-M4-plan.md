# Loom 1.1 — M4 Implementation Plan (Machine-Validated, TDD)

**Status: GATED (red, by construction).** This document decomposes milestone `M4` of
`loom-1.1-plan.md` (Totality: the D-51 discipline mechanized) into twelve micro-goals,
each driven test-first. Like the M2 and M3 plans, M4 is *not yet implemented*:
`loomcore/` does not exist, M3's own register stands sixteen rows red, and no M4
theorem has been checked. This plan is therefore machine-validated **in the red
state it demands**: every micro-goal's green predicate is committed now,
deterministic, and observed failing now; every falsifier input the implementation
must refuse is committed now and refused now by a mirror checker; and the register's
`state` column must agree with the live predicate observation on every gate run,
in both directions. Nothing here modifies the validated 1.0 surface, the ratified
1.1 plan, the closed M1 set, the M2 plan's own gates or the M3 plan's own gates.
The two findings the M4 audit found in the closed surface are recorded here and
pinned where a pin is possible (§4); both repairs are declined, with reasons.

**Aim.** `loom-1.1-plan.md` §6 names M4's exit gate in three clauses —
"termination soundness proved", "the wrapper falsifier a committed red theorem",
"evaluator determinism proved" — and its discharges in ledger rows. The milestone
table's `M4` cell names five (`OBS-009–011, 018, 045`); the ledger, which D-60
makes the committed registry of record, assigns exactly the same five — the
divergence that forced M3's F-M3-2 pin does not arise here, and this plan pins
its absence: a silent change on either side reddens `m4_anchors`. The registry
governs, and this plan's closed world is the ledger's five: `OBS-009`, `OBS-010`,
`OBS-011`, `OBS-018` and `OBS-045`, plus the three exit clauses `exit:termination`
(termination soundness proved), `exit:wrapperfalsifier` (the wrapper falsifier a
committed red theorem) and `exit:determinism` (evaluator determinism proved).
This plan makes each commitment a micro-goal with (a) a committed falsifier
input, (b) a committed, deterministic green predicate, and (c) a
machine-resolvable locator for both, recorded in the committed register
`evidence/plan/m4-microgoals.tsv`. "Machine-validated plan" is decidable:
`m4planlint` exit 0 with every micro-goal's state matching its live predicate
observation, every corpus falsifier refused under its pinned law, and the
register/plan/ledger cross-checks below.

## 1. What "machine-validated" means for this document

The register is one row per micro-goal, eight columns: `id`, `red`, `green`,
`discharges`, `test`, `artifact`, `state`, `note`. Locators are closed
vocabularies:

- `red` is one of `corpus:<path>` (a committed falsifier input in
  `evidence/plan/m4-corpus/` that the goal's checker must refuse),
  `goal-red:<MG-id>` (the goal's own green predicate, observed failing now by
  `tools/m4goals.py`), `mutation-m4:<m4planlint rule>` (a committed mutation of
  this plan's own gate set), or `mutation-goal:<id>` (a committed falsifier of
  an already-green goal, from `tools/m4goal_mutations.py`).
- `green` is one of `goal-green:<MG-id>` (the goal's predicate, observed
  passing), `rule-m4:<rule>`, `rule-plan:<rule>`, `rule-m2:<rule>`,
  `rule-m3:<rule>`, `tool:<path>` or `evidence:<path>` (a committed file
  hash-pinned by `evidence/plan/m4-manifest.txt`).
- `discharges` is a subset of M4's own commitments: the five OBS rows above
  and the three exit clauses of M4's exit gate, in its own order —
  `exit:termination` ("termination soundness proved"), `exit:wrapperfalsifier`
  ("the wrapper falsifier a committed red theorem"), `exit:determinism`
  ("evaluator determinism proved").
- `state` is `red` or `green` and is a *live claim*, not a record: the gate
  refuses any row whose state disagrees with what `tools/m4goals.py` observes
  now.

**The mirror tier.** Every totality and evaluator fact M4 mechanizes is finite
and already pinned by the spec's own sentences (`loomlint`'s totality fixtures
gate the spec document; §2.4 states the D-51 discipline, its falsifier, its
soundness argument and its stated limit; §2.10 states the emission law; D-63
fixes the evaluator's artifact). This plan commits those facts once more as a
machine-readable model, `evidence/plan/m4-model.tsv`, verified against the spec
by `tools/m4model.py` (the discipline's argument and scrutinee rules, the
general-chain refusal, the wrapper case and verdict, the pattern-subterm
soundness relation, the `Int` limit, the refusal of fuel and of a termination
analysis, the D-63 artifact, the evaluator's structural recursion and its
termination and determinism claims, the dataflow emission order and its
pure-function claim, and D-28's two consequences), and commits one falsifier
input per discharged OBS row in `evidence/plan/m4-corpus/`. The mirror is
*not* the normative artifact — the Lean definitions are, at V3, the level
D-59 assigns — but it is what makes the red side of every goal observable
today: each corpus mutant is refused now by the mirror checker, and the same
input must be refused after implementation by the Lean decider, as a
committed red case (`loomcore/RedM4.lean`). Each refusal is **law-pinned**:
every corpus input names the single totality or evaluator law it violates
(`discipline-structural-only`, `pattern-subterm-wellfounded`,
`wrapper-falsifier-refused`, `emission-order-deterministic`,
`stage0-eval-terminates`), the corpus run refuses the input only if the
findings name that law, and the independent check re-derives the pinning — a
mutant refused for the wrong reason, or accepted, is a refused corpus run.
The mirror-to-Lean agreement itself is a committed predicate:
`loomcore/DumpM4.lean` must print, byte-for-byte, the canonical rendering
`tools/m4model.py --dump` prints — the round-trip discipline of D-61, applied
to definitions instead of parses. The mirror also pins the two audit findings
of §4: it verifies the §2.4 consequence paragraph is duplicated exactly twice
(F-M4-1, recorded, not repaired) and that the retired playbook pointer `M4.1`
is still present (F-M4-2, recorded, not repaired), and it pins the D-63
one-artifact law against the ledger: the five M4 rows must point at exactly
`loomcore/Totality.lean` and `loomcore/Evaluator.lean`, and the D-63 entry
must name `loomcore/Evaluator.lean` — a drifted ledger reddens the mirror.

## 2. The red-to-green protocol (TDD)

Per goal, the protocol is fixed and the gate enforces its shape:

1. **Red, committed now.** The goal's falsifier input is committed in
   `evidence/plan/m4-corpus/` and refused by the mirror checker now; the goal's
   green predicate is committed in `tools/m4goals.py` and observed failing now
   (`goal-red:<MG-id>`, recorded in `evidence/plan/m4-goals.txt`).
2. **Green, implemented later.** When the implementation lands, the row's
   `state` flips to `green`, its `red` cell drops `goal-red:` and gains the
   locator of a committed falsifier mutation in `tools/m4goal_mutations.py`
   (a corruption of the goal's own artifact that must redden exactly that
   goal's predicate), and its `green` cell gains `goal-green:<MG-id>`. A green
   row without its committed falsifier is a refused plan: red-before-green
   holds evergreen, exactly as the 1.0 discipline demands a gate that can
   always be observed red.
3. **Witness, live on every run.** `tools/m4goals.py` runs every predicate and
   `m4planlint`'s `m4_witness` rule compares the live observation with the
   register's `state` column, in both directions, and re-derives the committed
   `evidence/plan/m4-goals.txt` byte-for-byte.

A goal whose red cannot be reproduced by a committed corpus input, mutation or
predicate is not accepted, exactly as D-51 refused a discipline that could not
name its falsifier.

**The protocol is rehearsed, not merely described.** `tools/m4drill.py` builds
the whole transition on copied roots — a synthetic `loomcore/` (a
`Totality.lean` and an `Evaluator.lean` that satisfy MG-004's artifact-office
predicate without a Lean toolchain, because that predicate's office is artifact
presence, the axiom register and the one-artifact law, all Python-checkable),
the register flip, the falsifier entry, the evidence regeneration — and
observes the gate set accept it, all six rules green (`d01-correct-flip`). It
then builds each of the nine deviations the protocol forbids — a green without
its falsifier, a green still carrying `goal-red:`, a red with a premature
falsifier, a red without its TDD red, a green without its `goal-green:` claim, a
stale goal-evidence file, a silent green (register green, live red), a tampered
goal-evidence file, and a tampered corpus-evidence file on a root whose manifest
was regenerated, where the live hash check cannot mask the vacancy — and
observes the gate refuse every one, the witness rule reddening in each case.
The drill is deterministic, its record is
committed (`evidence/plan/m4-drill.txt`, `drills=10 pass=10 fail=0`), the
determinism harness re-runs it byte-identically, and the independent check
re-derives its expectations from scratch. The tampered-evidence drill is also
the standing non-vacuity witness for every "committed evidence reproduced"
check in the set: those comparisons read the committed file *before* the fresh
run that would overwrite it, and the drill proves a tampered file reddens the
witness — `d09` for the goal evidence and `d10` for the corpus evidence, the
latter on a root whose manifest was regenerated so the live hash check cannot
mask the vacancy (F-M4-3's arm, §7).

## 3. The substrate, pinned before it exists

Per D-58 and D-63 and the 1.1 plan's layering, M4 builds on M2's pinned
scaffold (`loomcore/lean-toolchain`, `lakefile.toml`, `Loom.lean`) and M3's
Core syntax and statics, and adds only *new* files: the closed M2 set's
artifacts are M2's own office, the closed M3 set's artifacts (`Syntax.lean`,
`Effects.lean`, `Statics.lean`, `Runtime.lean`, `DumpM3.lean`, `RedM3.lean`,
`FalsifiersM3.lean`) are M3's own office, both will be hash-pinned by their
manifests at their exits, and M4 does not modify them. The M4 dump is
therefore `DumpM4.lean`, the M4 red cases live in `RedM4.lean` (as
`red_case_m4_obs_*`), and the M4 falsifiers in `FalsifiersM4.lean`. The M4
artifact layout is therefore fixed by this plan:

| Path | Holds |
|---|---|
| `loomcore/Totality.lean` | the D-51 discipline as a decidable check over stage-0 call chains (every rule backed by a `Decidable` instance, OBS-009); `theorem termination_soundness` (every chain the discipline admits terminates, via the pattern-subterm measure into finite inductive values, OBS-010); `theorem wrapper_falsifier_refused` (the committed falsifier `f(wrap(y))` proved refused, OBS-011) |
| `loomcore/Evaluator.lean` | the stage-0 evaluator as Lean structural recursion over `Syntax` (`stage0_eval`, the D-63 artifact — one artifact, both the normative definition and the executed code); `theorem stage0_eval_terminates` (OBS-045); `theorem emission_order_deterministic` (OBS-018); `theorem evaluator_deterministic` |
| `loomcore/DumpM4.lean` | prints the canonical rendering of `evidence/plan/m4-model.tsv`, byte-identical to `tools/m4model.py --dump` |
| `loomcore/RedM4.lean` | one red case per M4 corpus input — `red_case_m4_obs_009`, `_010`, `_011`, `_018`, `_045` — each a committed application of the matching `Decidable` to the corpus input, proved to decide `false` |
| `loomcore/FalsifiersM4.lean` | the theorem falsifiers: the negations of `termination_soundness`, `stage0_eval_terminates`, `emission_order_deterministic` and `evaluator_deterministic`, instantiated at the spec's own named falsifiers (the wrapper loop; a fuel-metered descent, which D-28 already rejected; a scheduler-chosen emission order, which §2.10 refuses; a timestamped emit, which §2.10 names a defect), elaborated so the file builds only because the theorems refute them |

The named theorem and red-case identifiers above are load-bearing: the
micro-goal predicates match them literally, so a renamed theorem is a red
gate, not a refactor. D-63's one-artifact law is part of the layout: there is
no second evaluator beside `Evaluator.lean`, and MG-004's predicate runs the
axiom gate over `loomcore/` so the discipline and the evaluator declare no
unregistered parameter.

## 4. Findings, recorded in this delivery

The audit that hardened this plan found two real defects in the closed
surface, both recorded here, both repairs declined:

- **F-M4-1 (spec, real; recorded, repair declined).** §2.4 carries the
  consequence paragraph — "The consequence the governing document already
  claims follows from the discipline and not from the check: compilation
  terminates, and type checking is decidable" — **twice**, once as one
  paragraph and once as a differently wrapped copy. The duplication is
  cosmetic (the two copies say the same thing) and the 1.0 set is validated
  and closed: repairing it would modify the validated surface, which no
  milestone plan may do. **The pin:** the mirror verifies the paragraph is
  duplicated exactly twice — a silent repair (one copy) or a third copy both
  redden `m4model --gate` and with it MG-011 and the witness; when the owner
  repairs the spec, the repair is a new decision entry and the mirror's pin
  moves with it.
- **F-M4-2 (spec, real; recorded, repair declined).** §2.4's parsimony
  paragraph says "the evaluator's own fuel story is `M4.1`'s" — a pointer
  into the retired playbook's milestone numbering, the same stale family
  D-54 recorded for the playbook's decision numbers. In the ratified 1.1
  plan the evaluator is M4's, and the fuel story is *empty*: D-28 rejected
  a fuel metric, D-51 rejected it again, and the discipline admits no
  recursion that needs one. **The pin:** the mirror verifies the retired
  pointer is still present (its presence is the record, not its truth) and
  that the model's `limit fuel` is `none` — a spec edit that silently
  re-anchors the fuel story, or a model that admits fuel, reddens the
  mirror.

No divergence arises between the ledger and the 1.1 plan's milestone table
for M4 (the five rows agree exactly), and `m4_anchors` pins the agreement
symmetrically, where M3's F-M3-2 pinned a divergence.

## 5. The twelve micro-goals

| ID | Red (committed, observed now) | Green (predicate, live-checked) | Discharges |
|---|---|---|---|
| `MG-001` | `corpus:…/obs-009-application-argument.tsv` refused by the mirror now; `goal-red:MG-001` | `Totality.lean` exists, states the discipline with a `Decidable` instance, and the dump's `discipline:` line matches the model; the package builds | `OBS-009` |
| `MG-002` | `corpus:…/obs-010-integer-measure.tsv` refused; `goal-red:MG-002` | `theorem termination_soundness` present in `Totality.lean`, the package builds, and `FalsifiersM4.lean` refutes the negation at the named falsifier | `OBS-010`, `exit:termination` |
| `MG-003` | `corpus:…/obs-011-wrapper-admitted.tsv` refused; `goal-red:MG-003` | `theorem wrapper_falsifier_refused` present, the committed red case `red_case_m4_obs_011` built in `RedM4.lean` | `OBS-011`, `exit:wrapperfalsifier` |
| `MG-004` | `goal-red:MG-004` — `loomcore/` absent, so the artifact office and the axiom gate have no object | `Totality.lean` and `Evaluator.lean` exist, the discipline is stated with a `Decidable`, `axiomlint` passes over `loomcore/`, and the D-63 one-artifact law holds (no second evaluator) | `OBS-009` |
| `MG-005` | `corpus:…/obs-045-fuel-metering.tsv` refused; `goal-red:MG-005` | `Evaluator.lean` implements `stage0_eval` as structural recursion over `Syntax`, the dump's `evaluator:` line matches the model, and the package builds | `OBS-045` |
| `MG-006` | `goal-red:MG-006` — the evaluator does not exist to terminate | `theorem stage0_eval_terminates` present in `Evaluator.lean`; the package builds | `OBS-045`, `exit:termination` |
| `MG-007` | `corpus:…/obs-018-scheduler-order.tsv` refused; `goal-red:MG-007` | `theorem emission_order_deterministic` present; the dump's `emission:` line matches the model | `OBS-018`, `exit:determinism` |
| `MG-008` | `goal-red:MG-008` | `theorem evaluator_deterministic` present; the package builds | `exit:determinism` |
| `MG-009` | `goal-red:MG-009` — no red cases exist to build | `loomcore/RedM4.lean` builds, and one `red_case_m4_obs_*` declaration exists per corpus input (five), matching by name | `OBS-011`, `exit:wrapperfalsifier` |
| `MG-010` | `goal-red:MG-010` | `loomcore/FalsifiersM4.lean` builds and refutes the four theorem falsifiers at the spec's named falsifiers | `exit:termination`, `exit:determinism` |
| `MG-011` | all five corpus inputs refused by the mirror now, plus the committed model corruption `mutation-goal:m4-mg-011-model-cell` | the mirror tier green now: `m4model` verifies the model against the spec's §2.4 and §2.10 sentences, pins F-M4-1 and F-M4-2 and the D-63 artifact rows, refuses every corpus mutant under its pinned law, and runs deterministically | `exit:wrapperfalsifier` |
| `MG-012` | `goal-red:MG-012` — eleven goals still red and M3 incomplete | the exit audit: every other goal green; M3's exit audit green (M4's exit requires M3's); `planlint` 6/6, `m1planlint` 6/6, `m2planlint` 6/6, `m3planlint` 6/6, `loomlint` 16/16; all six falsifier suites red-observed; all determinism records `fail=0`; all manifests verify | all three exit clauses |

The five model mutants are, in corpus order: `obs-009-application-argument.tsv`
(the discipline admits an application argument), `obs-010-integer-measure.tsv`
(soundness by an integer measure instead of the pattern-subterm relation),
`obs-011-wrapper-admitted.tsv` (the wrapper falsifier admitted),
`obs-018-scheduler-order.tsv` (a scheduler chooses the emission order) and
`obs-045-fuel-metering.tsv` (evaluation terminates only under fuel).

## 6. The M4-plan's own gates

`tools/m4planlint.py` reads this document, the register, the model, the
corpus, the 1.1 plan, the ledger and the decision log; six rules, each with a
committed mutation that reddens exactly its own rule
(`tools/m4plan_mutations.py`, observed by `tools/m4plan_falsify.py` into
`evidence/plan/m4-falsifiers.txt`):

| Rule | Checks |
|---|---|
| `m4_anchors` | every `OBS-nnn`, `D-n` and `MG-nnn` this document cites resolves (ledger, decision log, register), every exit clause it cites is one of the three; the five discharged OBS ids and the three exit clauses are each named here; the ledger's M4 rows and the milestone table's M4 cell agree exactly, and the agreement is pinned (a silent change on either side reddens) |
| `m4_goals` | the register is well-formed: unique contiguous `MG-001…`, eight columns, locator cells match the closed vocabularies, `state` is `red` or `green`, every `test` and `artifact` file resolves |
| `m4_ordering` | every locator resolves, state-blind: corpus reds to committed inputs *and* their `REFUSED` lines in the committed corpus evidence; `mutation-m4` reds to committed mutations *and* their `RED-OBSERVED` lines; `mutation-goal` reds to committed goal falsifiers *and* their red observations; `goal-red`/`goal-green` to predicates in `m4goals.py` *and* their observation lines in `evidence/plan/m4-goals.txt`; every goal carries at least one red and one green |
| `m4_scope` | discharges are closed-world: every token is one of M4's five OBS ids or three exit clauses; every one of the eight is discharged; every goal discharges at least one commitment; every file pinned by `evidence/plan/m4-manifest.txt` is reached by some goal's locators, except the plan's own gate-set files, which are pinned but self-gated (validator-last, §7) |
| `m4_witness` | the live audit: **every committed-evidence read is hoisted above the first fresh run (F-M4-3), so no reproduction comparison can be vacuous in any register state** — a fresh `m4goals.py` run reproduces `evidence/plan/m4-goals.txt` byte-for-byte and every row's `state` matches its live predicate in both directions; the register shape obeys §2's protocol (a red row carries `goal-red:`, a green row carries `goal-green:` and no `goal-red:`); a green goal carries exactly one committed goal falsifier and a red goal none; the committed falsifier record is red-observed for exactly six rule mutations plus every green goal, and every red observation is *surgical* — `locality=EXACT`, the named rule and no other, the falsified goal and no other green goal; a fresh corpus run reproduces `evidence/plan/m4-corpus.txt` with every input `REFUSED` under its pinned law; a fresh `m4model --dump` run reproduces the committed rendering `evidence/plan/m4-dump.txt` byte-for-byte; `m4model` verifies the model against the spec, the F-M4-1/F-M4-2 pins and the ledger's M4 artifact rows; every file pinned by `evidence/plan/m4-manifest.txt` verifies live, sha256; the committed drill record holds the ten named scenarios in their expected shape and `drills=10 pass=10 fail=0`; and the M1, M2 and M3 plans' committed evidence still holds (manifests verifying, determinism records at `fail=0`, the M2 and M3 falsifier and drill records reproduced, the M3 corpus record at 11/11) |
| `m4_mutations` | `tools/m4plan_mutations.py` carries exactly one committed mutation per rule of this gate set, and the falsifier suite observes each red *and* its locality: a mutation that reddens other rules besides its own is a weak falsifier, and the committed evidence says so |

The set carries the rest of the discipline unchanged: the protocol drill
`tools/m4drill.py` (ten scenarios, one green acceptance and nine refusals,
into `evidence/plan/m4-drill.txt`, rehearsing the manifest regeneration the
live hash check demands whenever a pinned file changes); the determinism
harness `tools/m4plan_determinism.py` (three lint runs, two working
directories, the falsifier suite, the goal runner, the corpus run, the dump
run and the drill each run twice and byte-identical, committed evidence
compared to fresh runs that have not yet overwritten it, manifest regenerated
and verified, into `evidence/plan/m4-gate-determinism.txt`); the green run
committed in `evidence/plan/m4-gate-all.txt`; the canonical rendering of the
model committed in `evidence/plan/m4-dump.txt` (the `DumpM4.lean` round-trip
target); the pinned files hashed in `evidence/plan/m4-manifest.txt` — growing
at M4 exit to pin the five `loomcore/` files of §3, so the artifact set this
plan fixes cannot drift silently; and `validation/m4_independent_check.py`
re-derives every check from scratch, importing nothing from `tools/`,
including the dump rendering and the derived falsifier count. This document
is therefore subject to the same discipline it proposes: every rule above was
observed red before it is trusted green, and every micro-goal is observed red
now and will be refused until its predicate passes.

## 7. Honesty register: what this plan does not claim

- **The greens are not witnessed.** No `loomcore/` file exists at delivery and
  M3's own register stands sixteen rows red; M4's three exit clauses are
  *defined and falsified*, not discharged. The register's red states are the
  plan's own claim, and they are the TDD red: committed predicates, failing
  now, each with its falsifier input committed.
- **M4's exit is gated on M3's exit.** The dependency order of the 1.1 plan is
  total, and MG-012's predicate runs M3's goal register and refuses the audit
  while any M3 row is red. M4's greens cannot be witnessed before M3's are.
- **The mirror is not the artifact.** `tools/m4model.py` refuses every corpus
  mutant today, but discharging M4's rows at V3 takes Lean theorems and
  decidable instances. The mirror's office is red observability, the F-M4-1
  and F-M4-2 pins, the D-63 ledger pin, and the round-trip target
  (`DumpM4.lean`), nothing more.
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
- **The M1, M2 and M3 sets are verified through their records.** `m4_witness`
  checks the M1, M2 and M3 evidence files' integrity — manifests verifying,
  determinism records at `fail=0`, the falsifier, corpus and drill records
  reproduced — rather than re-running their full audits on every M4 gate run;
  the M4 exit audit (MG-012) re-runs the parent gate sets in full once, at
  exit. Nothing here re-gates M1's, M2's or M3's own deliveries; those were
  their offices and they stay closed.
- **The register validates itself last.** No micro-goal gates `m4planlint`
  itself; this plan's own gates are the plan-of-the-plan, validated by their
  own mutations. A register row for the validator would be circular; the
  falsifier suite is the boundary.
- **Findings of the hardening audit, repaired in this delivery.** The
  extension audit the discipline demands probed the delivered set's own
  gate machinery with adversarial corruptions before extending it; it
  found one real defect and one weakness, both repaired here and each
  repair carrying a committed red arm:
  - **F-M4-3 (vacuous committed read, real, latent).** The witness read
    the committed falsifier evidence *after* the fresh `m4goals` run.
    Today that is harmless — MG-012 fails fast, nothing rewrites the file
    — but at M4 completion the exit-audit stack inside MG-012 runs the
    falsifier suite, which rewrites `evidence/plan/m4-falsifiers.txt`, and
    the comparison would compare fresh bytes against fresh bytes from
    exactly that day on: a vacuity that switches on precisely when it
    matters. The audit also *disproved* the same suspicion for the corpus
    evidence: `m4model.run_corpus` writes nothing (only `--corpus` does),
    so the corpus comparison was already non-vacuous, and the probe
    proved it — a tampered corpus file on a root with a regenerated
    manifest reddens the witness with `not reproduced`. **Repair:** every
    committed-evidence read in `m4_witness` (goals, corpus, falsifiers,
    dump, drill) is hoisted above the first fresh run, restoring the §6
    claim for every comparison in every register state. **Arms:** the
    committed test that tampers the corpus evidence on a
    regenerated-manifest root and demands the `not reproduced` finding,
    and the `d10` drill scenario, the standing non-vacuity witness of the
    corpus reproduction check.
  - **F-M4-4 (unre-derived refusal reason, hardening).** The independent
    check verified each corpus input is refused and that its refusal line
    carries the pinned law's *label*, but never re-derived the refusal's
    *reason*: that the finding the pinned law names is present in the
    from-scratch closure re-derivation. A mutant refused under the wrong
    law was caught by the mirror (`UNPINNED`, a refused corpus run —
    probed, proven), but the independent check would have agreed with an
    evidence file edited to match any law. **Repair:** the independent
    check now re-derives the reason for all five inputs, from its own
    constants, and refuses a mismatch.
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
  stays red until M4 implements them.
- **Theorem statements are pinned by name, not by proof script.** The
  predicates match `termination_soundness`, `wrapper_falsifier_refused`,
  `stage0_eval_terminates`, `emission_order_deterministic`,
  `evaluator_deterministic`, `stage0_eval` and the `red_case_m4_obs_*` names;
  *how* they are proved is M4's own work, checked by `lake build` under the
  pinned toolchain, and the trust statement of D-58's honesty clause — Lean's
  kernel, no more — is the ceiling of every green observation this register
  will ever record.
- **D-28's typechecking consequence is M3's row, recorded here only.** The
  model carries `typechecking-decidable yes` as a *consequence* of the
  discipline; the theorem that discharges it is M3's
  `typechecking_decidable`, and M4 claims no credit for it.

## 8. Summary

M4 is twelve micro-goals with committed falsifier inputs, committed green
predicates, and a live state column that refuses every lie in both
directions; the five discharged OBS rows and three exit clauses are covered
by the register, closed over the ledger's registry of record (the parent
table agrees exactly, and the agreement is pinned, where M3's was a pinned
divergence); the duplicated §2.4 consequence paragraph and the retired
`M4.1` pointer are recorded as F-M4-1 and F-M4-2, repairs declined, both
pinned by the mirror; the model, the corpus and the mirror checker make every
red observable today, each corpus refusal pinned to the law it violates; the
protocol is rehearsed end to end by a ten-scenario drill that accepts the
one correct transition and refuses all nine deviations; the exit audit is
gated on M3's own exit, keeping the 1.1 plan's total dependency order; and
the whole is held to red-before-green, mutation locality, byte-identical
determinism, a hash-pinned manifest and a from-scratch independent re-check
whose committed-evidence comparisons are proven non-vacuous — the hardening
audit's two findings (F-M4-3, F-M4-4) repaired with committed red arms, and
the drill grown to ten scenarios to hold the repair evergreen. The plan is
delivered red, by construction: its success condition is that implementing
M4 turns it green, goal by goal, falsifier by falsifier, until the exit
audit runs and the ledger's five rows stand at their levels — and the §2.4
soundness argument the honesty notes flag as prose becomes the
machine-checked theorem it always claimed to be.
