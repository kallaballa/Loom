# Loom 1.1 — M5 Implementation Plan (Machine-Validated, TDD)

**Status: GATED (red, by construction).** This document decomposes milestone `M5` of
`loom-1.1-plan.md` (Elaboration: surface → Core, hygiene, row order) into twelve micro-goals,
each driven test-first. Like the M2, M3 and M4 plans, M5 is *not yet implemented*:
`loomcore/` does not exist, M4's own register stands eleven rows red, and no M5 theorem
has been checked. This plan is therefore machine-validated **in the red state it demands**:
every micro-goal's green predicate is committed now, deterministic, and observed failing
now; every falsifier input the implementation must refuse is committed now and refused
now by a mirror checker; and the register's `state` column must agree with the live
predicate observation on every gate run, in both directions. Nothing here modifies the
validated 1.0 surface, the ratified 1.1 plan, the closed M1 set, or the M2, M3 and M4
plans' own gates. The two findings the M5 audit found in the closed surface are recorded
here and pinned where a pin is possible (§4); both repairs are declined, with reasons.

**Aim.** `loom-1.1-plan.md` §6 names M5's exit gate in three clauses —
"hygiene theorem", "pretty-print round-trip corpus", "elaboration preserves typing" —
and its discharges in ledger rows. The milestone table's `M5` cell names five
(`OBS-025, 028, 031, 036, 053`); the ledger, which D-60 makes the committed registry of
record, assigns exactly the same five — the divergence that forced M3's F-M3-2 pin does
not arise here, and this plan pins its absence: a silent change on either side reddens
`m5_anchors`. The registry governs, and this plan's closed world is the ledger's five:
`OBS-025`, `OBS-028`, `OBS-031`, `OBS-036` and `OBS-053`, plus the three exit clauses
`exit:hygiene` ("hygiene theorem"), `exit:roundtrip` ("pretty-print round-trip corpus")
and `exit:typingpreserved` ("elaboration preserves typing"). This plan makes each
commitment a micro-goal with (a) a committed falsifier input, (b) a committed,
deterministic green predicate, and (c) a machine-resolvable locator for both, recorded
in the committed register `evidence/plan/m5-microgoals.tsv`. "Machine-validated plan" is
decidable: `m5planlint` exit 0 with every micro-goal's state matching its live predicate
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
  round-trip corpus") and `exit:typingpreserved` ("elaboration preserves
  typing").
- `state` is `red` or `green` and is a *live claim*, not a record: the gate
  refuses any row whose state disagrees with what `tools/m5goals.py` observes
  now.

**The mirror tier.** Every elaboration fact M5 mechanizes is finite and already
pinned by the spec's own sentences (`loomlint`'s dialect and effect rules gate the spec
document; §6.2 states the special-members closure of D-18; §6.6 states the
cross-document authorization of D-2, D-5 and D-8; §6.7 states the total hygiene of D-2
and the atomic orderings of D-8; §6.10 states the row-order law of D-9; §6.13 states the
layout modifier closure of D-30; and D-61 fixes round-trip as the property the parser's
discipline carries, which elaboration inherits). This plan commits those facts once more
as a machine-readable model, `evidence/plan/m5-model.tsv`, verified against the spec by
`tools/m5model.py` (the special members' closure, the hygiene totality and its refused
escape hatch, the row's non-canonicalisation and source order, the layout modifier
closure, order and disjoint precedence, the cross-document table's twelve concepts, six
pointer decisions and pointer consistency, the round-trip property, and the typing
preservation claim — and, since the hardening audit of this delivery, the model's own
*closed world*: a row whose cell the schema does not name, and any duplicate cell, are
findings, so a corpus mutant cannot evade the mirror by *addition*), and commits one
falsifier input per discharged OBS row in
`evidence/plan/m5-corpus/`. The mirror is *not* the normative artifact — the Lean
definitions are, at V3, the level D-59 assigns — but it is what makes the red side of
every goal observable today: each corpus mutant is refused now by the mirror checker, and
the same input must be refused after implementation by the Lean decider, as a committed
red case (`loomcore/RedM5.lean`). Each refusal is **law-pinned**: every corpus input
names the single elaboration law it violates (`special-members-closed`,
`hygiene-total`, `row-order-source`, `layout-modifiers-closed`,
`crossdoc-pointer-consistent`), the corpus run refuses the input only if the findings
name that law, and the independent check re-derives the pinning — a mutant refused for
the wrong reason, or accepted, is a refused corpus run. The mirror-to-Lean agreement
itself is a committed predicate: `loomcore/DumpM5.lean` must print, byte-for-byte, the
canonical rendering `tools/m5model.py --dump` prints — the round-trip discipline of
D-61, applied to definitions instead of parses. The mirror also pins the two audit
findings of §4: it verifies the ledger's M5 artifact rows point at exactly
`loomcore/Elaborate.lean` and `loomcore/Layout.lean` while the ratified 1.1 plan's
layering still names the layout modifier closure under `Elaborate.lean` (F-M5-1,
recorded, not repaired — the ledger governs, per D-60, and a silent change on either
side reddens the mirror), and it pins the retired playbook milestone `M1.5` of spec §6.6
against the ratified plan's milestone table (F-M5-2, recorded, not repaired: the
pointer's presence is the record, and the ratified plan names no `M1.5` row).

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
`Elaborate.lean` and a `Layout.lean` that satisfy MG-006's artifact-office
predicate without a Lean toolchain, because that predicate's office is artifact
presence, the axiom register and the F-M5-1 artifact pin, all Python-checkable),
the register flip, the falsifier entry, the evidence regeneration — and
observes the gate set accept it, all six rules green (`d01-correct-flip`). It
then builds each of the ten deviations the protocol and the hardening audit
forbid — a green without its falsifier, a green still carrying `goal-red:`, a
red with a premature falsifier, a red without its TDD red, a green without its
`goal-green:` claim, a stale goal-evidence file, a silent green (register
green, live red), a tampered goal-evidence file, a tampered corpus-evidence
file on a root whose manifest was regenerated, where the live hash check
cannot mask the vacancy, and a manifest with one entry removed on a correctly
flipped root, where the set re-derivation of the hardening audit must refuse
the shrunk pin (`d11-shrunk-manifest`) — and observes the gate refuse every
one, the witness rule reddening in each case. The drill is deterministic,
its record is committed (`evidence/plan/m5-drill.txt`,
`drills=11 pass=11 fail=0`), the determinism harness re-runs it
byte-identically, and the independent check re-derives its expectations from
scratch. The tampered-evidence drills are also the standing non-vacuity
witness for every "committed evidence reproduced" check in the set (F-M4-3's
arm, inherited): those comparisons read the committed file *before* the
fresh run that would overwrite it, and the drill proves a tampered file
reddens the witness — `d09` for the goal evidence and `d10` for the corpus
evidence, the latter on a root whose manifest was regenerated so the live
hash check cannot mask the vacancy.

## 3. The substrate, pinned before it exists

Per D-58 and D-61 and the 1.1 plan's layering, M5 builds on M2's pinned
scaffold (`loomcore/lean-toolchain`, `lakefile.toml`, `Loom.lean`), M3's Core
syntax and statics, and M4's totality and evaluator, and adds only *new*
files: the closed M2 set's artifacts are M2's own office, the closed M3 set's
artifacts (`Syntax.lean`, `Effects.lean`, `Statics.lean`, `Runtime.lean`,
`DumpM3.lean`, `RedM3.lean`, `FalsifiersM3.lean`) are M3's own office, the
closed M4 set's artifacts (`Totality.lean`, `Evaluator.lean`, `DumpM4.lean`,
`RedM4.lean`, `FalsifiersM4.lean`) are M4's own office, all will be hash-pinned
by their manifests at their exits, and M5 does not modify them. The M5 dump is
therefore `DumpM5.lean`, the M5 red cases live in `RedM5.lean` (as
`red_case_m5_obs_*`), and the M5 falsifiers in `FalsifiersM5.lean`. The M5
artifact layout is therefore fixed by this plan:

| Path | Holds |
|---|---|
| `loomcore/Elaborate.lean` | `elaborate`, the elaboration from the parser's surface AST to Core as a deterministic function; the special-members closure as a `Decidable` check (OBS-025); `theorem hygiene_total` (elaboration never captures an unbound name, OBS-028); `theorem row_order_preserved` (the effect row elaborates in source order, never canonicalised, OBS-031); `cross_document_ok`, the §6.6 pointer consistency as a `Decidable` (OBS-053); `render`, the pretty-printer; `theorem roundtrip_id` (elaborate, render, elaborate is the identity); `theorem elaboration_preserves_typing` (a well-typed surface program elaborates to a well-typed Core program, stated against `Statics`' decidability instances) |
| `loomcore/Layout.lean` | the layout modifier closure as a `Decidable` check: exactly `vector`, `packed`, `align`, one fixed order, `packed` and `align` composing on different things, `vector` combining with nothing (OBS-036 — the ledger's artifact, per D-60; see F-M5-1) |
| `loomcore/DumpM5.lean` | prints the canonical rendering of `evidence/plan/m5-model.tsv`, byte-identical to `tools/m5model.py --dump` |
| `loomcore/RedM5.lean` | one red case per M5 corpus input — `red_case_m5_obs_025`, `_028`, `_031`, `_036`, `_053` — each a committed application of the matching `Decidable` to the corpus input, proved to decide `false` |
| `loomcore/FalsifiersM5.lean` | the theorem falsifiers: the negations of `hygiene_total`, `row_order_preserved`, `roundtrip_id` and `elaboration_preserves_typing`, instantiated at the spec's own named falsifiers (a macro that captures an unbound name through an escape hatch §6.7 already refused; an elaborator that alphabetises the row §6.10 already refuses; a pretty-printer that loses a name; an elaboration that invents a type the source never had), elaborated so the file builds only because the theorems refute them |

The named theorem and red-case identifiers above are load-bearing: the
micro-goal predicates match them literally, so a renamed theorem is a red
gate, not a refactor. The one-artifact law is part of the layout, in the
D-63 family: there is no second elaborator beside `Elaborate.lean` and no
second layout checker beside `Layout.lean`, and MG-006's predicate runs the
axiom gate over `loomcore/` so the elaboration declares no unregistered
parameter.

## 4. Findings, recorded in this delivery

The audit that hardened this plan found two real defects in the closed
surface, both recorded here, both repairs declined:

- **F-M5-1 (1.1 plan vs ledger, real; recorded, repair declined).** The
  ratified 1.1 plan's §4 layering lists the layout modifier closure (OBS-036)
  under `loomcore/Elaborate.lean` — "the hygiene theorem (OBS-028), row-order
  preservation across elaboration (OBS-031), the layout modifier closure
  (OBS-036), special members (OBS-025)" — while the obligation ledger, the
  registry of record under D-60, assigns OBS-036's artifact to
  `loomcore/Layout.lean`. The ledger governs: M5's closed world takes
  `Layout.lean` as OBS-036's artifact, exactly as the ledger rows say, and the
  ratified plan is closed — repairing its layering bullet would modify the
  ratified surface, which no milestone plan may do. **The pin:** the mirror
  verifies both sides hold *as recorded* — the ledger's five M5 rows point at
  exactly `Elaborate.lean` (four) and `Layout.lean` (OBS-036), and the 1.1
  plan's bullet still names the layout modifier closure under `Elaborate.lean`
  — so a silent change on either side reddens `m5model --gate` and with it
  MG-011 and the witness; when the owner repairs the layering, the repair is a
  new decision entry and the mirror's pin moves with it.
- **F-M5-2 (spec, real; recorded, repair declined).** §6.6 is titled "The
  cross-document authorization for `M1.5`" — a pointer into the retired
  playbook's milestone numbering, the same stale family F-M4-2 recorded for
  the spec's `M4.1` pointer. In the ratified 1.1 plan there is no `M1.5`
  milestone: the table runs M1 through M9, and the cross-document authorization
  OBS-053 discharges is M5's. **The pin:** the mirror verifies the retired
  pointer is still present in §6.6 (its presence is the record, not its truth)
  and that the ratified plan's milestone table names no `M1.5` row — a spec
  edit that silently re-anchors the authorization, or a plan that grows an
  `M1.5` row, reddens the mirror.

No divergence arises between the ledger and the 1.1 plan's milestone table
for M5 (the five rows agree exactly), and `m5_anchors` pins the agreement
symmetrically, where M3's F-M3-2 pinned a divergence.

## 5. The twelve micro-goals

| ID | Red (committed, observed now) | Green (predicate, live-checked) | Discharges |
|---|---|---|---|
| `MG-001` | `corpus:…/obs-025-copy-constructor.tsv` refused by the mirror now; `goal-red:MG-001` | `Elaborate.lean` exists, defines `elaborate` and states the special-members closure with a `Decidable`, the dump's `elaboration:` line matches the model, and the package builds | `OBS-025` |
| `MG-002` | `corpus:…/obs-028-hygiene-escape.tsv` refused; `goal-red:MG-002` | `theorem hygiene_total` present in `Elaborate.lean`, the package builds, and `FalsifiersM5.lean` refutes the negation at the named falsifier | `OBS-028`, `exit:hygiene` |
| `MG-003` | `corpus:…/obs-031-row-canonicalised.tsv` refused; `goal-red:MG-003` | `theorem row_order_preserved` present, the dump's `row:` line matches the model | `OBS-031` |
| `MG-004` | `corpus:…/obs-053-pointer-drift.tsv` refused; `goal-red:MG-004` | `cross_document_ok` stated with a `Decidable` in `Elaborate.lean`, the dump's `crossdoc:` line matches the model | `OBS-053` |
| `MG-005` | `corpus:…/obs-036-fourth-modifier.tsv` refused; `goal-red:MG-005` | `Layout.lean` exists, states the modifier closure with a `Decidable`, the dump's `layout:` line matches the model, and the package builds | `OBS-036` |
| `MG-006` | `goal-red:MG-006` — `loomcore/` absent, so the artifact office and the axiom gate have no object | `Elaborate.lean` and `Layout.lean` exist, both state a `Decidable`, `axiomlint` passes over `loomcore/`, and the F-M5-1 artifact pin holds (the ledger's M5 rows name exactly `Elaborate.lean` and `Layout.lean`) | `OBS-053` |
| `MG-007` | `goal-red:MG-007` — no red cases exist to build | `loomcore/RedM5.lean` builds, and one `red_case_m5_obs_*` declaration exists per corpus input (five), matching by name | `OBS-028`, `exit:hygiene` |
| `MG-008` | `goal-red:MG-008` | `loomcore/FalsifiersM5.lean` builds and refutes the four theorem falsifiers at the spec's named falsifiers | `exit:hygiene`, `exit:typingpreserved` |
| `MG-009` | `goal-red:MG-009` — no pretty-printer exists to round-trip | `render` and `theorem roundtrip_id` present in `Elaborate.lean`: elaborate, render, elaborate is the identity over the committed round-trip corpus (D-61's discipline, applied to elaboration), and the package builds | `exit:roundtrip` |
| `MG-010` | `goal-red:MG-010` | `theorem elaboration_preserves_typing` present, stated against `Statics`' decidability instances; the package builds | `exit:typingpreserved` |
| `MG-011` | all five corpus inputs refused by the mirror now, plus the committed model corruption `mutation-goal:m5-mg-011-model-cell` | the mirror tier green now: `m5model` verifies the model against the spec's 6.2, 6.6, 6.7, 6.10 and 6.13 sentences, pins F-M5-1 and F-M5-2 and the ledger's M5 artifact rows, refuses every corpus mutant under its pinned law, and runs deterministically | `exit:roundtrip` |
| `MG-012` | `goal-red:MG-012` — eleven goals still red and M4 incomplete | the exit audit: every other goal green; M4's exit audit green (M5's exit requires M4's); `planlint` 6/6, `m1planlint` 6/6, `m2planlint` 6/6, `m3planlint` 6/6, `m4planlint` 6/6, `loomlint` 16/16; all six falsifier suites red-observed; all determinism records `fail=0`; all manifests verify | all three exit clauses |

The five model mutants are, in corpus order: `obs-025-copy-constructor.tsv`
(a copy constructor joins the special members), `obs-028-hygiene-escape.tsv`
(an escape hatch joins hygiene), `obs-031-row-canonicalised.tsv` (the row is
alphabetised instead of kept in source order), `obs-036-fourth-modifier.tsv`
(a fourth modifier joins the closed set) and `obs-053-pointer-drift.tsv` (the
cross-document pointers stop being consistent).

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
| `m5_witness` | the live audit: **every committed-evidence read is hoisted above the first fresh run (the F-M4-3 discipline, inherited)**, so no reproduction comparison can be vacuous in any register state — a fresh `m5goals.py` run reproduces `evidence/plan/m5-goals.txt` byte-for-byte and every row's `state` matches its live predicate in both directions; the register shape obeys §2's protocol (a red row carries `goal-red:`, a green row carries `goal-green:` and no `goal-red:`); a green goal carries exactly one committed goal falsifier and a red goal none; the committed falsifier record is red-observed for exactly six rule mutations plus every green goal, and every red observation is *surgical* — `locality=EXACT`, the named rule and no other, the falsified goal and no other green goal; a fresh corpus run reproduces `evidence/plan/m5-corpus.txt` with every input `REFUSED` under its pinned law; a fresh `m5model --dump` run reproduces the committed rendering `evidence/plan/m5-dump.txt` byte-for-byte; `m5model` verifies the model against the spec, the F-M5-1/F-M5-2 pins and the ledger's M5 artifact rows; every file pinned by `evidence/plan/m5-manifest.txt` verifies live, sha256; **the manifest's file set is re-derived against the pinned closure `tools/m5plan_determinism.py` carries, so a shrunk or grown manifest is a refused witness (F-M5-4)**; **every file a register locator names is pinned by some committed manifest of the set, so a green claim cannot cite silently-drifting unpinned evidence (F-M5-5)**; the committed drill record holds the eleven named scenarios in their committed order and `drills=11 pass=11 fail=0`; and the M1, M2, M3 and M4 plans' committed evidence still holds (manifests verifying, determinism records at `fail=0`, the M2, M3 and M4 falsifier, corpus and drill records reproduced) |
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
including the dump rendering and the derived falsifier count. This document
is therefore subject to the same discipline it proposes: every rule above was
observed red before it is trusted green, and every micro-goal is observed red
now and will be refused until its predicate passes.

## 7. Honesty register: what this plan does not claim

- **The greens are not witnessed.** No `loomcore/` file exists at delivery and
  M4's own register stands eleven rows red; M5's three exit clauses are
  *defined and falsified*, not discharged. The register's red states are the
  plan's own claim, and they are the TDD red: committed predicates, failing
  now, each with its falsifier input committed.
- **M5's exit is gated on M4's exit.** The dependency order of the 1.1 plan is
  total, and MG-012's predicate runs M4's goal register and refuses the audit
  while any M4 row is red. M5's greens cannot be witnessed before M4's are.
- **The mirror is not the artifact.** `tools/m5model.py` refuses every corpus
  mutant today, but discharging M5's V3 rows takes Lean theorems and decidable
  instances. The mirror's office is red observability, the F-M5-1 and F-M5-2
  pins, the ledger artifact pin, and the round-trip target
  (`DumpM5.lean`), nothing more.
- **Green witnessing is environment-bound.** `goal-green:` observations require
  the pinned Lean toolchain on the observing machine. In a Lean-less
  environment the true live state of every Lean goal is red, and the gate
  reports exactly that; a green register row in a Lean-less environment is a
  refused plan, not a passed one.
- **The axiom gate is vacuously green today.** `loomcore/` is empty, so
  `axiomlint` passes over nothing; what is witnessed now is the register's
  rows, the artifact-office shape in MG-006's predicate, and the drill's
  synthetic `loomcore/` refusal arm. The gate's object appears with
  `loomcore/` itself.
- **The M1, M2, M3 and M4 sets are verified through their records.** `m5_witness`
  checks the M1, M2, M3 and M4 evidence files' integrity — manifests verifying,
  determinism records at `fail=0`, the falsifier, corpus and drill records
  reproduced — rather than re-running their full audits on every M5 gate run;
  the M5 exit audit (MG-012) re-runs the parent gate sets in full once, at
  exit. Nothing here re-gates M1's, M2's, M3's or M4's own deliveries; those were
  their offices and they stay closed.
- **The register validates itself last.** No micro-goal gates `m5planlint`
  itself; this plan's own gates are the plan-of-the-plan, validated by their
  own mutations. A register row for the validator would be circular; the
  falsifier suite is the boundary.
- **Findings of the hardening audit, repaired in this delivery.** The
  extension audit the discipline demands probed the delivered set's own gate
  machinery with adversarial corruptions before extending it; it found two
  real defects and one one-directional check, all three repaired here and
  each repair carrying a committed red arm:
  - **F-M5-3 (corpus evasion by addition, real, latent).** The mirror's
    model check verified only the expected cells: a corpus mutant that
    *prepended* a contradicting row was silently accepted (the original cell
    last-wins in the lookup, and the probed corruption passed the mirror
    green), and unknown-kind junk rows were accepted with it — the corpus
    mechanism could be evaded by addition rather than corruption. **Repair:**
    the model is closed-world — a row whose `(kind, key)` the schema does not
    name, and any duplicate cell, are findings. **Arms:** the committed tests
    that prepend a contradicting row, append an unknown kind and duplicate a
    cell, each demanding the mirror's refusal. *Cross-set note:* the M4
    mirror (`tools/m4model.py`) carries the same weakness; its repair belongs
    to M4's own closed office and is declined here, recorded for the owner.
  - **F-M5-4 (manifest shrinkage silently repaired, not observed red,
    real, latent).** The witness verified every *present* manifest entry's
    hash but re-derived nothing about the manifest's *file set*: removing an
    entry left the gate green on a shrunk manifest (probed green), and the
    determinism harness silently regenerated the manifest instead of
    reddening — a pin could vanish between runs with no observation. **Repair:**
    the witness re-derives the manifest's set against the closure
    `tools/m5plan_determinism.py` carries (`MANIFEST_FILES`), refusing both
    omissions and additions. **Arms:** the committed tests that remove and
    that add a manifest entry, each demanding the witness's refusal, and the
    `d11-shrunk-manifest` drill scenario — the drill grown to eleven
    scenarios to hold the repair evergreen.
  - **F-M5-5 (locator closure, one-directional check, hardening).** `m5_scope`
    verified that every pinned file is reached by some locator, but nothing
    verified the reverse: a register row could cite any existing file, and no
    rule required the citation to be pinned — cited evidence could drift
    silently outside every manifest (probed green). **Repair:** the witness
    holds locator closure: every file a register locator names — corpus
    inputs, `evidence:`/`tool:` paths, the `test:` files and the tool files
    the `rule-*`/`goal-*`/`mutation-*` locators map to — must be pinned by
    some committed manifest of the set (the m5 manifest, the parent plan
    manifests, or the 1.0 evidence manifest); the artifact column is exempt,
    because red rows name future `loomcore/` files the manifest pins at M5
    exit. **Arms:** the committed test that cites an unpinned file and demands
    the witness's refusal, and the committed positive test that every locator
    of the delivered register is pinned.
- **The OBS-036 artifact divergence is recorded, not healed.** F-M5-1 is a
  fact about two closed documents; this plan takes the ledger's side (D-60)
  and refuses to guess whether the owner will repair the ratified plan's
  layering bullet or the ledger row. The mirror pins both sides exactly as
  they stand, so whichever moves, the gate reddens until the pin is moved
  with it.
- **CI is not a gate of this set.** No claim in this document or its evidence
  depends on a continuous-integration service; the validation surface is the
  committed tools, harnesses and independent check, all of which run
  deterministic and green in a plain checkout.
- **The drill's synthetic loomcore is a rehearsal, not an implementation.**
  MG-006's predicate is the only one a synthetic `loomcore/` can turn green
  without a Lean toolchain (it needs only the two artifacts present, a
  `Decidable` stated, no unregistered axiom, and the F-M5-1 pin); the drill
  therefore proves the register, protocol, falsifier and evidence machinery
  end to end — not the Lean theorems, whose green still requires the pinned
  toolchain and stays red until M5 implements them.
- **Theorem statements are pinned by name, not by proof script.** The
  predicates match `hygiene_total`, `row_order_preserved`, `roundtrip_id`,
  `elaboration_preserves_typing`, `elaborate`, `render`, `cross_document_ok`
  and the `red_case_m5_obs_*` names; *how* they are proved is M5's own work,
  checked by `lake build` under the pinned toolchain, and the trust statement
  of D-58's honesty clause — Lean's kernel, no more — is the ceiling of every
  green observation this register will ever record.
- **The typing-preservation theorem leans on M3's statics.** The theorem is
  stated against `Statics`' decidability instances, M3's artifact and M3's
  office; M5 claims no credit for the typing relation itself, only for its
  preservation across elaboration.
- **The round-trip corpus is named, not yet populated.** The committed corpus
  of round-trip inputs the exit clause demands is M5's own implementation
  work (the parser's 41-fence corpus is the D-61 source it will grow from);
  what is committed today is the property (`roundtrip_id`), the falsifiers
  that break it, and the mirror's byte-identity target.

## 8. Summary

M5 is twelve micro-goals with committed falsifier inputs, committed green
predicates, and a live state column that refuses every lie in both
directions; the five discharged OBS rows and three exit clauses are covered
by the register, closed over the ledger's registry of record (the parent
table agrees exactly, and the agreement is pinned, where M3's was a pinned
divergence); the OBS-036 artifact divergence between the ledger and the
ratified plan's layering is recorded as F-M5-1 and the retired `M1.5`
pointer of §6.6 as F-M5-2, repairs declined, both pinned by the mirror; the
model, the corpus and the mirror checker make every red observable today,
each corpus refusal pinned to the law it violates; the protocol is rehearsed
end to end by a ten-scenario drill that accepts the one correct transition
and refuses all nine deviations; the exit audit is gated on M4's own exit,
keeping the 1.1 plan's total dependency order; and the whole is held to
red-before-green, mutation locality, byte-identical determinism, a
hash-pinned manifest and a from-scratch independent re-check whose
committed-evidence comparisons are proven non-vacuous; and the hardening
audit's three findings (F-M5-3, F-M5-4, F-M5-5) repaired with committed red
arms, the mirror's model closed under addition, the manifest's file set
re-derived on every run, locator closure held over the whole register, and
the drill grown to eleven scenarios to hold the repairs evergreen. The plan
is delivered
red, by construction: its success condition is that implementing M5 turns it
green, goal by goal, falsifier by falsifier, until the exit audit runs and
the ledger's five rows stand at their levels — and the surface-to-Core map
the 1.1 plan names as its sixth layer becomes the deterministic, hygienic,
order-preserving elaboration the spec's §6 clauses already claim it to be.
