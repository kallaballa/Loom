# Loom 1.1 — M5 Implementation Plan (Machine-Validated, TDD)

**Status: GATED (red, by construction).** This document decomposes milestone `M5` of
`loom-1.1-plan.md` (Elaboration: surface → Core, hygiene, row order) into twelve micro-goals,
each driven test-first. Like the M2, M3 and M4 plans, M5 is *not yet implemented*:
`loomcore/` does not exist, M4's own register stands twelve rows red, and no M5 theorem
has been checked. This plan is therefore machine-validated **in the red
state it demands**: every micro-goal's green predicate is committed now,
deterministic, and observed failing now; every falsifier input the implementation
must refuse is committed now and refused now by a mirror checker; and the register's
`state` column must agree with the live predicate observation on every gate run,
in both directions. Nothing here modifies the validated 1.0 surface, the ratified
1.1 plan, the closed M1 set, the M2, M3 or M4 plans' own gates. The two findings
the M5 audit found in the closed surface are recorded here and pinned where a pin
is possible (§4); both repairs are declined, with reasons.

**Aim.** `loom-1.1-plan.md` §6 names M5's exit gate in three clauses —
"hygiene theorem", "pretty-print round-trip corpus", "elaboration preserves typing" —
and its discharges in ledger rows. The milestone table's `M5` cell names five
(`OBS-025, 028, 031, 036, 053`); the ledger, which D-60 makes the committed
registry of record, assigns exactly the same five — the divergence that forced
M3's F-M3-2 pin does not arise here either, and this plan pins its absence: a
silent change on either side reddens `m5_anchors`. The registry governs, and this
plan's closed world is the ledger's five: `OBS-025` (special members, the closed
set §6.2 names, V2), `OBS-028` (hygiene is total, V3), `OBS-031` (effect rows are
not canonicalised, V3), `OBS-036` (the layout modifier set, V3) and `OBS-053` (the
cross-document authorization for M1.5, V2), plus the three exit clauses
`exit:hygiene` (the hygiene theorem), `exit:roundtrip` (the pretty-print
round-trip corpus) and `exit:preservetyping` (elaboration preserves typing).
This plan makes each commitment a micro-goal with (a) a committed falsifier
input, (b) a committed, deterministic green predicate, and (c) a
machine-resolvable locator for both, recorded in the committed register
`evidence/plan/m5-microgoals.tsv`. "Machine-validated plan" is decidable:
`m5planlint` exit 0 with every micro-goal's state matching its live predicate
observation, every corpus falsifier refused under its pinned law, and the
register/plan/ledger cross-checks below.

## 1. What "machine-validated" means for this document

The register is one row per micro-goal, eight columns: `id`, `red`, `green`,
`discharges`, `test`, `artifact`, `state`, `note`. Locators are closed
vocabularies:

- `red` is one of `corpus:<path>` (a committed falsifier input in
  `evidence/plan/m5-corpus/` that the goal's checker must refuse),
  `goal-red:<MG-id>` (the goal's own green predicate, observed failing now by
  `tools/m5goals.py`), `mutation-m5:<m5planlint rule>` (a committed mutation of
  this plan's own gate set), or `mutation-goal:<id>` (a committed falsifier of
  an already-green goal, from `tools/m5goal_mutations.py`).
- `green` is one of `goal-green:<MG-id>` (the goal's predicate, observed
  passing), `rule-m5:<rule>`, `rule-plan:<rule>`, `rule-m2:<rule>`,
  `rule-m3:<rule>`, `rule-m4:<rule>`, `tool:<path>` or `evidence:<path>` (a
  committed file hash-pinned by `evidence/plan/m5-manifest.txt`).
- `discharges` is a subset of M5's own commitments: the five OBS rows above
  and the three exit clauses of M5's exit gate, in its own order —
  `exit:hygiene` ("hygiene theorem"), `exit:roundtrip` ("pretty-print
  round-trip corpus"), `exit:preservetyping` ("elaboration preserves typing").
- `state` is `red` or `green` and is a *live claim*, not a record: the gate
  refuses any row whose state disagrees with what `tools/m5goals.py` observes
  now.

**The mirror tier.** Every elaboration fact M5 mechanizes is finite and already
pinned by the spec's own sentences (`loomlint`'s fixtures gate the spec
document; §6.2 states the special-member closure; §6.6 states the M1.5
authorization; §6.7 states total hygiene and the atomic ordering; §6.10 states
the row-order law and the purity-by-omission claim; §6.13 states the layout
modifier set, its order, its precedence and its limits; D-61 fixes the
round-trip property; the 1.1 plan's layer 6 fixes `Elaborate.lean` as the
surface-to-Core artifact). This plan commits those facts once more as a
machine-readable model, `evidence/plan/m5-model.tsv`, verified against the spec
by `tools/m5model.py` (the special-member set and modes, the hygiene escape and
ambient rule, the atomic ordering, the row canonicalisation refusal and
source-order law, the layout modifier closure, order, composition and the
vector and atomic limits, the M1.5 concept growth and authorization, the
elaboration artifact and function, its determinism and typing-preservation
claims, and D-61's round-trip property), and commits one falsifier input per
discharged OBS row in `evidence/plan/m5-corpus/`. The mirror is *not* the
normative artifact — the Lean definitions are, at V3, the level D-59 assigns —
but it is what makes the red side of every goal observable today: each corpus
mutant is refused now by the mirror checker, and the same input must be refused
after implementation by the Lean decider, as a committed red case
(`loomcore/RedM5.lean`). Each refusal is **law-pinned**: every corpus input
names the single elaboration law it violates (`special-members-closed`,
`hygiene-total`, `row-order-source`, `layout-modifiers-closed`,
`m15-authorization-closed`), the corpus run refuses the input only if the
findings name that law, and the independent check re-derives the pinning — a
mutant refused for the wrong reason, or accepted, is a refused corpus run.
The mirror-to-Lean agreement itself is a committed predicate:
`loomcore/DumpM5.lean` must print, byte-for-byte, the canonical rendering
`tools/m5model.py --dump` prints — the round-trip discipline of D-61, applied
to definitions instead of parses. The mirror also pins the two audit findings
of §4: it verifies the stale "four effects" count of §6.10's emptiness-law
sentence is present exactly once (F-M5-1, recorded, not repaired) and that the
missing blank line between §6.7's last paragraph and §6.8's heading is still
missing (F-M5-2, recorded, not repaired), and it pins the one-artifact law
against the ledger: the five M5 rows must point at exactly
`loomcore/Elaborate.lean` and `loomcore/Layout.lean`, the 1.1 plan's layering
must still name `Elaborate.lean` as the surface-to-Core artifact, its M5 exit
gate must still name the three clauses, and D-61's round-trip sentence must
still be its own — a drifted ledger or plan reddens the mirror.

## 2. The red-to-green protocol (TDD)

Per goal, the protocol is fixed and the gate enforces its shape:

1. **Red, committed now.** The goal's falsifier input is committed in
   `evidence/plan/m5-corpus/` and refused by the mirror checker now; the goal's
   green predicate is committed in `tools/m5goals.py` and observed failing now
   (`goal-red:<MG-id>`, recorded in `evidence/plan/m5-goals.txt`).
2. **Green, implemented later.** When the implementation lands, the row's
   `state` flips to `green`, its `red` cell drops `goal-red:` and gains the
   locator of a committed falsifier mutation in `tools/m5goal_mutations.py`
   (a corruption of the goal's own artifact that must redden exactly that
   goal's predicate), and its `green` cell gains `goal-green:<MG-id>`. A green
   row without its committed falsifier is a refused plan: red-before-green
   holds evergreen, exactly as the 1.0 discipline demands a gate that can
   always be observed red.
3. **Witness, live on every run.** `tools/m5goals.py` runs every predicate and
   `m5planlint`'s `m5_witness` rule compares the live observation with the
   register's `state` column, in both directions, and re-derives the committed
   `evidence/plan/m5-goals.txt` byte-for-byte.

A goal whose red cannot be reproduced by a committed corpus input, mutation or
predicate is not accepted, exactly as D-51 refused a discipline that could not
name its falsifier.

**The protocol is rehearsed, not merely described.** `tools/m5drill.py` builds
the whole transition on copied roots — a synthetic `loomcore/` (an
`Elaborate.lean` and a `Layout.lean` that satisfy MG-004's artifact-office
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
The drill is deterministic, its record is committed
(`evidence/plan/m5-drill.txt`, `drills=10 pass=10 fail=0`), the determinism
harness re-runs it byte-identically, and the independent check re-derives its
expectations from scratch. The tampered-evidence drill is also the standing
non-vacuity witness for every "committed evidence reproduced" check in the set:
those comparisons read the committed file *before* the fresh run that would
overwrite it, and the drill proves a tampered file reddens the witness — `d09`
for the goal evidence and `d10` for the corpus evidence, the latter on a root
whose manifest was regenerated so the live hash check cannot mask the vacancy
(F-M4-3's arm, inherited).

## 3. The substrate, pinned before it exists

Per D-58, D-61 and D-63 and the 1.1 plan's layering, M5 builds on M2's pinned
scaffold (`loomcore/lean-toolchain`, `lakefile.toml`, `Loom.lean`), M3's Core
syntax and statics and M4's totality and evaluator, and adds only *new* files:
the closed M2, M3 and M4 sets' artifacts are their own offices, hash-pinned by
their manifests at their exits, and M5 does not modify them. The M5 dump is
therefore `DumpM5.lean`, the M5 red cases live in `RedM5.lean` (as
`red_case_m5_obs_*`), and the M5 falsifiers in `FalsifiersM5.lean`. The M5
artifact layout is therefore fixed by this plan:

| Path | Holds |
|---|---|
| `loomcore/Elaborate.lean` | the surface AST to Core elaboration as the function `elaborate_core`, with the special-member closure as a `Decidable` instance (OBS-025); `theorem hygiene_total` (elaboration never captures an unbound name, OBS-028); `theorem row_order_preserved` (the source order of an effect row survives elaboration, never canonicalised, OBS-031); `theorem pretty_roundtrip` (D-61's property on the elaboration side); `theorem elaboration_preserves_typing`; `theorem elaboration_deterministic` |
| `loomcore/Layout.lean` | the layout modifier set, its canonical order and its precedence as a `Decidable` check (OBS-036): closed at exactly `vector`, `packed`, `align`; `packed` and `align` compose; `vector` combines with nothing; `packed` is refused on atomic fields |
| `loomcore/DumpM5.lean` | prints the canonical rendering of `evidence/plan/m5-model.tsv`, byte-identical to `tools/m5model.py --dump` |
| `loomcore/RedM5.lean` | one red case per M5 corpus input — `red_case_m5_obs_025`, `_028`, `_031`, `_036`, `_053` — each a committed application of the matching `Decidable` to the corpus input, proved to decide `false` |
| `loomcore/FalsifiersM5.lean` | the theorem falsifiers: the negations of `hygiene_total`, `row_order_preserved`, `pretty_roundtrip`, `elaboration_preserves_typing` and `elaboration_deterministic`, instantiated at the spec's own named falsifiers (an unhygienic capture through a macro binding, which §6.7 refuses; a checker that sorts the row, which §6.10 refuses; a printer that reorders, which D-61's property refutes; an elaboration that loses the row's order, which §6.10 names a defect; an elaboration that admits a capture the statics refuses), elaborated so the file builds only because the theorems refute them |

The named theorem and red-case identifiers above are load-bearing: the
micro-goal predicates match them literally, so a renamed theorem is a red
gate, not a refactor. The one-artifact law (the D-63 family, applied to
elaboration) is part of the layout: there is no second elaborator beside
`Elaborate.lean`, and MG-004's predicate runs the axiom gate over `loomcore/`
so the elaborator and the layout closure declare no unregistered parameter.

## 4. Findings, recorded in this delivery

The audit that hardened this plan found two real defects in the closed
surface, both recorded here, both repairs declined:

- **F-M5-1 (spec, real; recorded, repair declined).** §6.10's emptiness-law
  sentence says the law is stated where purity is and that "§6.10 states it
  of the four effects" — a stale count: the same section's D-47 paragraph
  says the four-effect closure "is superseded by D-47" (the vocabulary is
  nine) and that a sentence restating the four-effect closure is a defect,
  and this sentence still carries the old count. The defect is cosmetic (the
  sentence's office is to point at where the law lives, and the law itself
  is stated correctly one paragraph earlier) and the 1.0 set is validated
  and closed: repairing it would modify the validated surface, which no
  milestone plan may do. **The pin:** the mirror verifies the stale count is
  present exactly once — a silent repair (no copy) or a second copy both
  redden `m5model --gate` and with it MG-011 and the witness; when the owner
  repairs the spec, the repair is a new decision entry and the mirror's pin
  moves with it. The stale family is F-M4-2's and D-54's.
- **F-M5-2 (spec, real; recorded, repair declined).** §6.7's last paragraph
  ends and §6.8's heading follows on the very next line, with no blank line
  between them — a formatting defect the section boundary carries. It is
  cosmetic (no reader or gate of the validated set reads it) and the 1.0 set
  is validated and closed: repairing it would modify the validated surface.
  **The pin:** the mirror verifies the blank line is still missing — a
  silent repair reddens `m5model --gate`; when the owner repairs the spec,
  the repair is a new decision entry and the mirror's pin moves with it.

No divergence arises between the ledger and the 1.1 plan's milestone table
for M5 (the five rows agree exactly), and `m5_anchors` pins the agreement
symmetrically, as M4's did.

## 5. The twelve micro-goals

| ID | Red (committed, observed now) | Green (predicate, live-checked) | Discharges |
|---|---|---|---|
| `MG-001` | `corpus:…/obs-025-copy-constructor.tsv` refused by the mirror now; `goal-red:MG-001` | `Elaborate.lean` exists, states the special-member closure with a `Decidable` instance, and the dump's `special:` line matches the model; the package builds | `OBS-025` |
| `MG-002` | `corpus:…/obs-028-hygiene-escape.tsv` refused; `goal-red:MG-002` | `theorem hygiene_total` present in `Elaborate.lean`, the package builds, and `FalsifiersM5.lean` refutes the negation at the named falsifier | `OBS-028`, `exit:hygiene` |
| `MG-003` | `corpus:…/obs-031-row-canonicalisation.tsv` refused; `goal-red:MG-003` | `theorem row_order_preserved` present, the committed red case `red_case_m5_obs_031` built in `RedM5.lean` | `OBS-031` |
| `MG-004` | `goal-red:MG-004` — `loomcore/` absent, so the artifact office and the axiom gate have no object | `Elaborate.lean` and `Layout.lean` exist, both closures are stated with a `Decidable`, `axiomlint` passes over `loomcore/`, and the one-artifact law holds (no second elaborator) | `OBS-025` |
| `MG-005` | `corpus:…/obs-036-fourth-modifier.tsv` refused; `goal-red:MG-005` | `Layout.lean` implements the modifier closure as a `Decidable`, the dump's `layout:` line matches the model, and the package builds | `OBS-036` |
| `MG-006` | `goal-red:MG-006` | `theorem pretty_roundtrip` present in `Elaborate.lean`; the package builds | `exit:roundtrip` |
| `MG-007` | `goal-red:MG-007` | `theorem elaboration_preserves_typing` present; the package builds | `exit:preservetyping` |
| `MG-008` | `goal-red:MG-008` | `theorem elaboration_deterministic` present; the package builds | `exit:roundtrip` |
| `MG-009` | `goal-red:MG-009` — no red cases exist to build | `loomcore/RedM5.lean` builds, and one `red_case_m5_obs_*` declaration exists per corpus input (five), matching by name | `OBS-053`, `exit:hygiene` |
| `MG-010` | `goal-red:MG-010` | `loomcore/FalsifiersM5.lean` builds and refutes the five theorem falsifiers at the spec's named falsifiers | `exit:hygiene`, `exit:roundtrip`, `exit:preservetyping` |
| `MG-011` | all five corpus inputs refused by the mirror now, plus the committed model corruption `mutation-goal:m5-mg-011-model-cell` | the mirror tier green now: `m5model` verifies the model against the spec's §6.2, §6.6, §6.7, §6.10 and §6.13 sentences, pins F-M5-1 and F-M5-2 and the ledger artifact rows, refuses every corpus mutant under its pinned law, and runs deterministically | `OBS-053` |
| `MG-012` | `goal-red:MG-012` — eleven goals still red and M4 incomplete | the exit audit: every other goal green; M4's exit audit green (M5's exit requires M4's); `planlint` 6/6, `m1planlint` 6/6, `m2planlint` 6/6, `m3planlint` 6/6, `m4planlint` 6/6, `loomlint` 16/16; all seven falsifier suites red-observed; all determinism records `fail=0`; all manifests verify | all three exit clauses |

The five model mutants are, in corpus order: `obs-025-copy-constructor.tsv`
(the special-member set admits a copy constructor), `obs-028-hygiene-escape.tsv`
(hygiene admits an escape that captures an ambient binding),
`obs-031-row-canonicalisation.tsv` (the checker sorts the effect row into a
canonical order), `obs-036-fourth-modifier.tsv` (the layout modifier set admits
a fourth modifier) and `obs-053-unauthorised-invariant.tsv` (the M1.5
authorization treats a contradiction of an unratified concept as a defect).

## 6. The M5-plan's own gates

`tools/m5planlint.py` reads this document, the register, the model, the
corpus, the 1.1 plan, the ledger and the decision log; six rules, each with a
committed mutation that reddens exactly its own rule
(`tools/m5plan_mutations.py`, observed by `tools/m5plan_falsify.py` into
`evidence/plan/m5-falsifiers.txt`):

| Rule | Checks |
|---|---|
| `m5_anchors` | every `OBS-nnn`, `D-n` and `MG-nnn` this document cites resolves (ledger, decision log, register), every exit clause it cites is one of the three; the five discharged OBS ids and the three exit clauses are each named here; the ledger's M5 rows and the milestone table's M5 cell agree exactly, and the agreement is pinned (a silent change on either side reddens) |
| `m5_goals` | the register is well-formed: unique contiguous `MG-001…`, eight columns, locator cells match the closed vocabularies, `state` is `red` or `green`, every `test` and `artifact` file resolves |
| `m5_ordering` | every locator resolves, state-blind: corpus reds to committed inputs *and* their `REFUSED` lines in the committed corpus evidence; `mutation-m5` reds to committed mutations *and* their `RED-OBSERVED` lines; `mutation-goal` reds to committed goal falsifiers *and* their red observations; `goal-red`/`goal-green` to predicates in `m5goals.py` *and* their observation lines in `evidence/plan/m5-goals.txt`; every goal carries at least one red and one green |
| `m5_scope` | discharges are closed-world: every token is one of M5's five OBS ids or three exit clauses; every one of the eight is discharged; every goal discharges at least one commitment; every file pinned by `evidence/plan/m5-manifest.txt` is reached by some goal's locators, except the plan's own gate-set files, which are pinned but self-gated (validator-last, §7) |
| `m5_witness` | the live audit: **every committed-evidence read is hoisted above the first fresh run (the F-M4-3 discipline, inherited), so no reproduction comparison can be vacuous in any register state** — a fresh `m5goals.py` run reproduces `evidence/plan/m5-goals.txt` byte-for-byte and every row's `state` matches its live predicate in both directions; the register shape obeys §2's protocol (a red row carries `goal-red:`, a green row carries `goal-green:` and no `goal-red:`); a green goal carries exactly one committed goal falsifier and a red goal none; the committed falsifier record is red-observed for exactly six rule mutations plus every green goal, and every red observation is *surgical* — `locality=EXACT`, the named rule and no other, the falsified goal and no other green goal; a fresh corpus run reproduces `evidence/plan/m5-corpus.txt` with every input `REFUSED` under its pinned law; a fresh `m5model --dump` run reproduces the committed rendering `evidence/plan/m5-dump.txt` byte-for-byte; `m5model` verifies the model against the spec, the F-M5-1/F-M5-2 pins and the ledger's M5 artifact rows; every file pinned by `evidence/plan/m5-manifest.txt` verifies live, sha256; the committed drill record holds the ten named scenarios in their expected shape and `drills=10 pass=10 fail=0`; and the M1, M2, M3 and M4 plans' committed evidence still holds (manifests verifying, determinism records at `fail=0`, the M2, M3 and M4 falsifier and drill records reproduced, the M4 corpus record at 5/5) |
| `m5_mutations` | `tools/m5plan_mutations.py` carries exactly one committed mutation per rule of this gate set, and the falsifier suite observes each red *and* its locality: a mutation that reddens other rules besides its own is a weak falsifier, and the committed evidence says so |

The set carries the rest of the discipline unchanged: the protocol drill
`tools/m5drill.py` (ten scenarios, one green acceptance and nine refusals,
into `evidence/plan/m5-drill.txt`, rehearsing the manifest regeneration the
live hash check demands whenever a pinned file changes); the determinism
harness `tools/m5plan_determinism.py` (three lint runs, two working
directories, the falsifier suite, the goal runner, the corpus run, the dump
run and the drill each run twice and byte-identical, committed evidence
compared to fresh runs that have not yet overwritten it, manifest regenerated
and verified, into `evidence/plan/m5-gate-determinism.txt`); the green run
committed in `evidence/plan/m5-gate-all.txt`; the canonical rendering of the
model committed in `evidence/plan/m5-dump.txt` (the `DumpM5.lean` round-trip
target); the pinned files hashed in `evidence/plan/m5-manifest.txt` — growing
at M5 exit to pin the five `loomcore/` files of §3, so the artifact set this
plan fixes cannot drift silently; and `validation/m5_independent_check.py`
re-derives every check from scratch, importing nothing from `tools/`,
including the dump rendering, the re-derived refusal reasons and the derived
falsifier count. This document is therefore subject to the same discipline it
proposes: every rule above was observed red before it is trusted green, and
every micro-goal is observed red now and will be refused until its predicate
passes.

## 7. Honesty register: what this plan does not claim

- **The greens are not witnessed.** No `loomcore/` file exists at delivery
  and M4's own register stands twelve rows red; M5's three exit clauses are
  *defined and falsified*, not discharged. The register's red states are the
  plan's own claim, and they are the TDD red: committed predicates, failing
  now, each with its falsifier input committed.
- **M5's exit is gated on M4's exit.** The dependency order of the 1.1 plan is
  total, and MG-012's predicate runs M4's goal register and refuses the audit
  while any M4 row is red. M5's greens cannot be witnessed before M4's are.
- **The mirror is not the artifact.** `tools/m5model.py` refuses every corpus
  mutant today, but discharging M5's rows at V3 takes Lean theorems and
  decidable instances. The mirror's office is red observability, the F-M5-1
  and F-M5-2 pins, the ledger artifact pin, and the round-trip target
  (`DumpM5.lean`), nothing more.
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
- **The M1, M2, M3 and M4 sets are verified through their records.**
  `m5_witness` checks the M1–M4 evidence files' integrity — manifests
  verifying, determinism records at `fail=0`, the falsifier, corpus and drill
  records reproduced — rather than re-running their full audits on every M5
  gate run; the M5 exit audit (MG-012) re-runs the parent gate sets in full
  once, at exit. Nothing here re-gates M1's, M2's, M3's or M4's own
  deliveries; those were their offices and they stay closed.
- **The register validates itself last.** No micro-goal gates `m5planlint`
  itself; this plan's own gates are the plan-of-the-plan, validated by their
  own mutations. A register row for the validator would be circular; the
  falsifier suite is the boundary.
- **The hardening audit's inherited repairs.** The extension audit probed
  this delivered set's own gate machinery with the same adversarial
  corruptions that found F-M4-3 (the vacuous committed read) and F-M4-4 (the
  unre-derived refusal reason) in the M4 set; both repairs are inherited by
  construction here — every committed-evidence read in `m5_witness` is
  hoisted above the first fresh run, and the independent check re-derives
  the refusal reason for all five inputs from its own constants — and the
  committed red arms carry them evergreen: the corpus-tamper test and the
  `d10` drill scenario for F-M4-3, the from-scratch reason check for F-M4-4.
  No new defect of either family was found in this delivery; the audit
  found the two §4 findings instead, both in the closed spec surface, both
  repairs declined, both pinned.
- **CI is not a gate of this set.** No claim in this document or its evidence
  depends on a continuous-integration service; the validation surface is the
  committed tools, harnesses and independent check, all of which run
  deterministic and green in a plain checkout.
- **The drill's synthetic loomcore is a rehearsal, not an implementation.**
  MG-004's predicate is the only one a synthetic `loomcore/` can turn green
  without a Lean toolchain (it needs only the two artifacts present, a
  `Decidable` stated in each, and no unregistered axiom); the drill therefore
  proves the register, protocol, falsifier and evidence machinery end to end —
  not the Lean theorems, whose green still requires the pinned toolchain and
  stays red until M5 implements them.
- **Theorem statements are pinned by name, not by proof script.** The
  predicates match `hygiene_total`, `row_order_preserved`, `pretty_roundtrip`,
  `elaboration_preserves_typing`, `elaboration_deterministic`, `elaborate_core`
  and the `red_case_m5_obs_*` names; *how* they are proved is M5's own work,
  checked by `lake build` under the pinned toolchain, and the trust statement
  of D-58's honesty clause — Lean's kernel, no more — is the ceiling of every
  green observation this register will ever record.
- **The parser's own round trip is D-61's M1 row, not M5's.** D-61's property
  (parse ∘ pretty-print ∘ parse = id) is discharged by the parser's corpus
  gate; M5's `exit:roundtrip` clause claims the elaboration side — the
  pretty-printer over Core terms and its round-trip corpus, the clause the
  milestone table names. The ledger's parser row is not re-claimed here.
- **OBS-053 is an authorization, not a theorem.** The cross-document
  authorization for M1.5 (§6.6) is a V2 closure claim: the mirror verifies
  the authorization's own sentences and refuses the mutant that opens it;
  its Lean-side office is the red case `red_case_m5_obs_053`, and no proof
  obligation about the audited concepts themselves is created here.

## 8. Summary

M5 is twelve micro-goals with committed falsifier inputs, committed green
predicates, and a live state column that refuses every lie in both
directions; the five discharged OBS rows and three exit clauses are covered
by the register, closed over the ledger's registry of record (the parent
table agrees exactly, and the agreement is pinned); the stale "four effects"
count and the missing §6.7/§6.8 blank line are recorded as F-M5-1 and F-M5-2,
repairs declined, both pinned by the mirror; the model, the corpus and the
mirror checker make every red observable today, each corpus refusal pinned to
the law it violates; the protocol is rehearsed end to end by a ten-scenario
drill that accepts the one correct transition and refuses all nine
deviations; the exit audit is gated on M4's own exit, keeping the 1.1 plan's
total dependency order; and the whole is held to red-before-green, mutation
locality, byte-identical determinism, a hash-pinned manifest and a
from-scratch independent re-check whose committed-evidence comparisons are
proven non-vacuous and whose refusal reasons are re-derived — the M4 set's
hardening repairs (F-M4-3, F-M4-4) inherited with committed red arms, and the
drill held at ten scenarios to keep them evergreen. The plan is delivered
red, by construction: its success condition is that implementing M5 turns it
green, goal by goal, falsifier by falsifier, until the exit audit runs and
the ledger's five rows stand at their levels — and the surface AST's walk to
Core is a machine-checked function whose hygiene, row order and typing the
spec's own sections already claimed for it.
