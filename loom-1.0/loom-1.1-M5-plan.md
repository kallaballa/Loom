# Loom 1.1 — M5 Implementation Plan (Machine-Validated, TDD)

**Status: GATED (red, by construction).** This document decomposes milestone `M5` of
`loom-1.1-plan.md` (Elaboration: surface → Core, hygiene, row order) into twelve micro-goals,
each driven test-first. Like the M2, M3 and M4 plans, M5 is *not yet implemented*:
`loomcore/` does not exist, M4's own register stands eleven rows red and one green
(the mirror tier), and no M5 theorem has been checked. This plan is therefore
machine-validated **in the red state it demands**: every micro-goal's green predicate
is committed now, deterministic, and observed failing now; every falsifier input the
implementation must refuse is committed now and refused now by a mirror checker; and
the register's `state` column must agree with the live predicate observation on every
gate run, in both directions. Nothing here modifies the validated 1.0 surface, the
ratified 1.1 plan, the closed M1 set, or the M2, M3 or M4 plans' own gates. The three
findings the M5 audit found in the closed surface are recorded here and pinned where
a pin is possible (§4); all three repairs are declined, with reasons.

**Aim.** `loom-1.1-plan.md` §6 names M5's exit gate in three clauses —
"hygiene theorem", "pretty-print round-trip corpus", "elaboration preserves typing" —
and its discharges in ledger rows. The milestone table's `M5` cell names five
(`OBS-025, 028, 031, 036, 053`); the ledger, which D-60 makes the committed registry
of record, assigns exactly the same five — and `m5_anchors` pins the agreement
symmetrically, so a silent change on either side reddens the gate. The registry
governs, and this plan's closed world is the ledger's five: `OBS-025` (§6.2, the
special members are the closed set the section names, `V2`), `OBS-028` (§6.7, hygiene
is total: elaboration never captures an unbound name, `V3`), `OBS-031` (§6.10, effect
rows are not canonicalised: source order is preserved, `V3`), `OBS-036` (§6.13, the
layout modifier set and precedence are closed and disjoint, `V3`) and `OBS-053`
(§6.6, the cross-document authorization for M1.5 holds: pointer consistency, `V2`),
plus the three exit clauses `exit:hygiene` (hygiene theorem),
`exit:roundtrip` (pretty-print round-trip corpus) and `exit:typingpreserved`
(elaboration preserves typing). This plan makes each commitment a micro-goal with
(a) a committed falsifier input, (b) a committed, deterministic green predicate,
and (c) a machine-resolvable locator for both, recorded in the committed register
`evidence/plan/m5-microgoals.tsv`. "Machine-validated plan" is decidable:
`m5planlint` exit 0 with every micro-goal's state matching its live predicate
observation, every corpus falsifier refused under its pinned law, the round-trip
corpus's committed shape verified, and the register/plan/ledger cross-checks below.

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
  `rule-m3:<rule>`, `rule-m4:<rule>`, `tool:<path>` or `evidence:<path>`
  (a committed file hash-pinned by `evidence/plan/m5-manifest.txt`).
- `discharges` is a subset of M5's own commitments: the five OBS rows above
  and the three exit clauses of M5's exit gate, in its own order —
  `exit:hygiene` ("hygiene theorem"), `exit:roundtrip` ("pretty-print
  round-trip corpus"), `exit:typingpreserved` ("elaboration preserves typing").
- `state` is `red` or `green` and is a *live claim*, not a record: the gate
  refuses any row whose state disagrees with what `tools/m5goals.py` observes
  now.

**The mirror tier.** Every elaboration fact M5 mechanizes is finite and already
pinned by the spec's own sentences (§6.2 closes the special members at the
destructor alone, D-18; §6.6 authorizes the cross-document table, D-2, D-5,
D-8, D-18, D-19, D-20; §6.7 makes hygiene total, D-2; §6.10 fixes the row's
single surface form and its source order, D-9; §6.13 closes the layout
modifiers, D-30; §6.8 fixes the two identifier positions whose Infix side
elaborates to a `Name`, D-11). This plan commits those facts once more as a
machine-readable model, `evidence/plan/m5-model.tsv`, verified against the
spec by `tools/m5model.py` (the special-member closure and its three parameter
modes, hygiene's totality and its environment-row answer, the row's refused
canonicalisation and source order and single `!`-suffix surface form, the
layout modifier closure, canonical order, vector-alone law, packed/align
composition, the atomic refusal and align's raise-only direction, the
authorization table and its five clause pointers and six CLOSED decisions,
the elaboration artifact and its infix and typing-preservation claims, and
the round-trip property and its eight-input corpus), and commits one
falsifier input per discharged OBS row in `evidence/plan/m5-corpus/`. The
mirror is *not* the normative artifact — the Lean definitions are, at `V3`,
the level D-59 assigns — but it is what makes the red side of every goal
observable today: each corpus mutant is refused now by the mirror checker,
and the same input must be refused after implementation by the Lean decider,
as a committed red case (`loomcore/RedM5.lean`). Each refusal is
**law-pinned**: every corpus input names the single elaboration law it
violates (`special-members-closed`, `hygiene-total`, `row-source-order`,
`layout-modifiers-closed`, `authorization-closed`), the corpus run refuses
the input only if the findings name that law, and the independent check
re-derives the pinning — a mutant refused for the wrong reason, or accepted,
is a refused corpus run. The mirror-to-Lean agreement itself is a committed
predicate: `loomcore/DumpM5.lean` must print, byte-for-byte, the canonical
rendering `tools/m5model.py --dump` prints — the round-trip discipline of
D-61, applied to definitions instead of parses. The mirror also verifies the
committed *green* corpus of the round-trip clause: `evidence/plan/m5-roundtrip/`
holds eight surface inputs whose shape the mirror checks today (the `!`
suffix is the one row form, layout modifiers are closed, ordered and
vector-alone, no second binding form, no second special member), recorded in
`evidence/plan/m5-roundtrip.txt`; the same eight inputs are the corpus the
Lean round-trip harness (`loomcore/RoundTripM5.lean`) must run green at
implementation time. The mirror also pins the three findings of §4: F-M5-1
(the ratified plan's layering bullet still assigns OBS-036's closure to
`Elaborate.lean` while the ledger assigns `loomcore/Layout.lean` — recorded,
not repaired, the registry governs), F-M5-2 (§6.6's retired playbook pointer
`M1.5` is still present, the stale family D-54 and F-M4-2 recorded) and
F-M5-3 (§6.10's "of the four effects" residue is still present, and the
model holds the vocabulary at nine).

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
`Elaborate.lean` and a `Layout.lean` that satisfy MG-008's artifact-office
predicate without a Lean toolchain, because that predicate's office is
artifact presence, the axiom register and the one-artifact law, all
Python-checkable), the register flip, the falsifier entry, the evidence
regeneration — and observes the gate set accept it, all six rules green
(`d01-correct-flip`). It then builds each of the nine deviations the protocol
forbids — a green without its falsifier, a green still carrying `goal-red:`,
a red with a premature falsifier, a red without its TDD red, a green without
its `goal-green:` claim, a stale goal-evidence file, a silent green (register
green, live red), a tampered goal-evidence file, and a tampered corpus-evidence
file on a root whose manifest was regenerated, where the live hash check
cannot mask the vacancy — and observes the gate refuse every one, the witness
rule reddening in each case. The drill is deterministic, its record is
committed (`evidence/plan/m5-drill.txt`, `drills=10 pass=10 fail=0`), the
determinism harness re-runs it byte-identically, and the independent check
re-derives its expectations from scratch. The tampered-evidence drill is also
the standing non-vacuity witness for every "committed evidence reproduced"
check in the set (the F-M4-3 discipline, inherited): those comparisons read
the committed file *before* the fresh run that would overwrite it, and the
drill proves a tampered file reddens the witness — `d09` for the goal evidence
and `d10` for the corpus evidence.

## 3. The substrate, pinned before it exists

Per D-58 and D-60 and the 1.1 plan's layering, M5 builds on M2's pinned
scaffold (`loomcore/lean-toolchain`, `lakefile.toml`, `Loom.lean`), M3's Core
syntax and statics (`Syntax.lean`, `Effects.lean`, `Statics.lean`) and M4's
closed set, and adds only *new* files: the closed sets' artifacts are their
own offices, hash-pinned by their manifests at their exits, and M5 does not
modify them. The M5 dump is therefore `DumpM5.lean`, the M5 red cases live in
`RedM5.lean` (as `red_case_m5_obs_*`), the M5 falsifiers in
`FalsifiersM5.lean`, and the round-trip harness in `RoundTripM5.lean`. The M5
artifact layout is therefore fixed by this plan:

| Path | Holds |
|---|---|
| `loomcore/Elaborate.lean` | the surface AST (the parser's output) and `elaborate`, the map surface → Core; the special-member check as a `Decidable` (`special_members`, OBS-025); `theorem hygiene_total` (elaboration never captures an unbound name, OBS-028); `theorem row_order_preserved` (the effect row crosses elaboration in the source order of the body, OBS-031); `authorization_consistent` (the §6.6 pointer table as a `Decidable`, OBS-053); `pretty_core` (the Core pretty-printer); `theorem elaboration_preserves_typing` (a surface program that type-checks under `Statics` elaborates to a Core program that type-checks at the same type, the M5 exit clause) |
| `loomcore/Layout.lean` | the layout modifier set, canonical order, vector-alone law and packed/align composition as a `Decidable` check (OBS-036 — the ledger's registry-of-record artifact for this row, per D-60 and F-M5-1) |
| `loomcore/DumpM5.lean` | prints the canonical rendering of `evidence/plan/m5-model.tsv`, byte-identical to `tools/m5model.py --dump` |
| `loomcore/RedM5.lean` | one red case per M5 corpus input — `red_case_m5_obs_025`, `_028`, `_031`, `_036`, `_053` — each a committed application of the matching `Decidable` to the corpus input, proved to decide `false` |
| `loomcore/FalsifiersM5.lean` | the theorem falsifiers: the negations of `hygiene_total`, `row_order_preserved`, `elaboration_preserves_typing` and the round-trip identity, instantiated at the spec's own named falsifiers (an ambient binder of the same spelling capturing a pattern binder, the case D-2's no-escape-hatch refuses; a canonicalising checker that sorts the row, the surface form §6.10 calls a defect; an `Infix` occurrence with no class method to carry it, the construct §6.8 calls a defect; a pretty-printer that renames a pattern binder, breaking the round-trip identity), elaborated so the file builds only because the theorems refute them |
| `loomcore/RoundTripM5.lean` | runs the round-trip property over the committed eight-input corpus (`elaborate` ∘ `pretty_core` ∘ `elaborate` = id, the D-61 discipline applied to elaboration) and prints `roundtrip: inputs=8 ok=8 failures=0` |

The named theorem, check and red-case identifiers above are load-bearing: the
micro-goal predicates match them literally, so a renamed theorem is a red gate,
not a refactor. The one-artifact law is part of the layout, inherited from
D-63's shape: there is no second elaborator beside `Elaborate.lean`, no second
pretty-printer beside `pretty_core`, and MG-008's predicate runs the axiom gate
over `loomcore/` so the elaboration declares no unregistered parameter.

## 4. Findings, recorded in this delivery

The audit that hardened this plan found three real residues in the closed
surface, all recorded here, all repairs declined:

- **F-M5-1 (1.1 plan vs ledger, real; recorded, repair declined).** The
  ratified 1.1 plan's §4 layering bullet assigns `Elaborate.lean` the "layout
  modifier closure (OBS-036)", while the ledger — the registry of record
  D-60 ratifies — assigns OBS-036's artifact to `loomcore/Layout.lean`. The
  registry governs: this plan's MG-004 builds the layout check in
  `Layout.lean`, exactly where the ledger says, and `Elaborate.lean` keeps the
  four rows the ledger gives it. Repairing the ratified plan's bullet would
  modify a ratified document, which no milestone plan may do; the repair is a
  new decision entry and the owner's. **The pin:** the mirror verifies the
  bullet's text is still present in the 1.1 plan (its presence is the record,
  not its truth) and that the ledger's OBS-036 row stays `loomcore/Layout.lean`
  — a silent edit of either side reddens the mirror and with it MG-011 and
  the witness.
- **F-M5-2 (spec, real; recorded, repair declined).** §6.6 anchors the
  cross-document authorization on the retired playbook milestone `M1.5` — the
  same stale numbering family D-54 recorded for the playbook's decision
  numbers and F-M4-2 recorded for its `M4.1` pointer. In the ratified 1.1 plan
  no `M1.5` exists; the parser's corpus validation is the §5 pipeline's, at
  `V2` (OBS-047), and OBS-053's own ledger row sits at `M5`. The validated spec
  is closed, so the repair is a new decision entry, not a silent edit.
  **The pin:** the mirror verifies `M1.5` is still present in §6.6 (presence
  is the record, not its truth) and that OBS-053's ledger row stays at `M5` —
  a silent repair reddens the mirror.
- **F-M5-3 (spec, real; recorded, repair declined).** §6.10's row-form
  paragraph still says "§6.10 states it of the four effects" — a stale
  restatement of the superseded four-effect closure, in the very section
  whose own rule makes a sentence that restates that closure a defect. The
  nine-effect closure is D-47's and M3's OBS-030 discharges it; the sentence
  is the residue, and the vocabulary stands at nine. **The pin:** the mirror
  verifies the sentence is still present in §6.10 (presence is the record, not
  its truth) and that the model's consequence row holds the vocabulary at
  `nine` — a silent repair, or a model that admits the stale four, reddens
  the mirror.

No divergence arises between the ledger and the 1.1 plan's milestone table for
M5 (the five rows agree exactly), and `m5_anchors` pins the agreement
symmetrically, as the M4 plan did.

## 5. The twelve micro-goals

| ID | Red (committed, observed now) | Green (predicate, live-checked) | Discharges |
|---|---|---|---|
| `MG-001` | `corpus:…/obs-025-copy-constructor.tsv` refused by the mirror now; `goal-red:MG-001` | `Elaborate.lean` exists, states the special-member check (`special_members`) with a `Decidable`, and the dump's `special-members:` line matches the model; the package builds | `OBS-025` |
| `MG-002` | `corpus:…/obs-028-escape-hatch.tsv` refused; `goal-red:MG-002` | `theorem hygiene_total` present in `Elaborate.lean`, the package builds, and `FalsifiersM5.lean` refutes the negation at the named falsifier (an ambient capture by same spelling) | `OBS-028`, `exit:hygiene` |
| `MG-003` | `corpus:…/obs-031-row-canonicalised.tsv` refused; `goal-red:MG-003` | `theorem row_order_preserved` present, the committed red case `red_case_m5_obs_031` built in `RedM5.lean` | `OBS-031` |
| `MG-004` | `corpus:…/obs-036-fourth-modifier.tsv` refused; `goal-red:MG-004` | `Layout.lean` exists, states the modifier check with a `Decidable`, the dump's `layout:` line matches the model, and the package builds | `OBS-036` |
| `MG-005` | `corpus:…/obs-053-open-authorisation.tsv` refused; `goal-red:MG-005` | `authorization_consistent` present in `Elaborate.lean` as a `Decidable` over the §6.6 pointer table, the dump's `authorization:` line matches the model | `OBS-053` |
| `MG-006` | `goal-red:MG-006` — no pretty-printer exists to round-trip | `pretty_core` present in `Elaborate.lean`, `RoundTripM5.lean` builds and runs the committed eight-input corpus green (`roundtrip: inputs=8 ok=8 failures=0`) | `exit:roundtrip` |
| `MG-007` | `goal-red:MG-007` | `theorem elaboration_preserves_typing` present in `Elaborate.lean`; the package builds | `exit:typingpreserved` |
| `MG-008` | `goal-red:MG-008` — `loomcore/` absent, so the artifact office and the axiom gate have no object | `Elaborate.lean` and `Layout.lean` exist, both state their checks with a `Decidable`, `axiomlint` passes over `loomcore/`, and the one-artifact law holds (exactly one `elaborate`, exactly one `pretty_core`) | `OBS-036` |
| `MG-009` | `goal-red:MG-009` — no red cases exist to build | `loomcore/RedM5.lean` builds, and one `red_case_m5_obs_*` declaration exists per corpus input (five), matching by name | `OBS-028`, `exit:hygiene` |
| `MG-010` | `goal-red:MG-010` | `loomcore/FalsifiersM5.lean` builds and refutes the four theorem falsifiers at the spec's named falsifiers | `exit:hygiene`, `exit:roundtrip`, `exit:typingpreserved` |
| `MG-011` | all five corpus inputs refused by the mirror now, plus the committed model corruption `mutation-goal:m5-mg-011-model-cell` | the mirror tier green now: `m5model` verifies the model against the spec's 6.2, 6.6, 6.7, 6.10 and 6.13 sentences, pins F-M5-1, F-M5-2 and F-M5-3 and the D-60 registry-of-record artifact rows, refuses every corpus mutant under its pinned law, verifies the round-trip corpus's shape, and runs deterministically | `OBS-053` |
| `MG-012` | `goal-red:MG-012` — eleven goals still red and M4 incomplete | the exit audit: every other goal green; M4's exit audit green (M5's exit requires M4's); `planlint` 6/6, `m1planlint` 6/6, `m2planlint` 6/6, `m3planlint` 6/6, `m4planlint` 6/6, `loomlint` 16/16; all falsifier suites red-observed; all determinism records `fail=0`; all manifests verify | all three exit clauses |

The five model mutants are, in corpus order: `obs-025-copy-constructor.tsv`
(the special-member set admits a copy constructor), `obs-028-escape-hatch.tsv`
(hygiene gains an ambient-capture escape hatch), `obs-031-row-canonicalised.tsv`
(the checker canonicalises the row into a sorted set), `obs-036-fourth-modifier.tsv`
(the modifier set gains a fourth, `annotate` — the attribute form §6.13 refuses)
and `obs-053-open-authorisation.tsv` (one cited authorization decision is OPEN).
The eight round-trip corpus inputs are, in committed order:
`rt-01-pure-function.loom` (no row, the purity-by-omission claim),
`rt-02-row-source-order.loom` (`! net, fail(Bad)` in the body's order),
`rt-03-row-single-effect.loom` (a one-element row),
`rt-04-destructor.loom` (the one special member),
`rt-05-layout-packed-align.loom` (`layout(packed, align: 8)`, the composition),
`rt-06-layout-vector.loom` (`layout(vector)`, alone),
`rt-07-infix-elaborates.loom` (`+`, elaborating to `Add.add`) and
`rt-08-match-structural.loom` (pattern binders hygiene protects).

## 6. The M5-plan's own gates

`tools/m5planlint.py` reads this document, the register, the model, the
corpus, the round-trip corpus, the 1.1 plan, the ledger and the decision log;
six rules, each with a committed mutation that reddens exactly its own rule
(`tools/m5plan_mutations.py`, observed by `tools/m5plan_falsify.py` into
`evidence/plan/m5-falsifiers.txt`):

| Rule | Checks |
|---|---|
| `m5_anchors` | every `OBS-nnn`, `D-n` and `MG-nnn` this document cites resolves (ledger, decision log, register), every exit clause it cites is one of the three; the five discharged OBS ids and the three exit clauses are each named here; the ledger's M5 rows and the milestone table's M5 cell agree exactly, and the agreement is pinned (a silent change on either side reddens) |
| `m5_goals` | the register is well-formed: unique contiguous `MG-001…`, eight columns, locator cells match the closed vocabularies, `state` is `red` or `green`, every `test` and `artifact` file resolves |
| `m5_ordering` | every locator resolves, state-blind: corpus reds to committed inputs *and* their `REFUSED` lines in the committed corpus evidence; `mutation-m5` reds to committed mutations *and* their `RED-OBSERVED` lines; `mutation-goal` reds to committed goal falsifiers *and* their red observations; `goal-red`/`goal-green` to predicates in `m5goals.py` *and* their observation lines in `evidence/plan/m5-goals.txt`; every goal carries at least one red and one green |
| `m5_scope` | discharges are closed-world: every token is one of M5's five OBS ids or three exit clauses; every one of the eight is discharged; every goal discharges at least one commitment; every file pinned by `evidence/plan/m5-manifest.txt` is reached by some goal's locators, except the plan's own gate-set files, which are pinned but self-gated (validator-last) |
| `m5_witness` | the live audit: **every committed-evidence read is hoisted above the first fresh run (the F-M4-3 discipline, inherited), so no reproduction comparison can be vacuous in any register state** — a fresh `m5goals.py` run reproduces `evidence/plan/m5-goals.txt` byte-for-byte and every row's `state` matches its live predicate in both directions; the register shape obeys §2's protocol (a red row carries `goal-red:`, a green row carries `goal-green:` and no `goal-red:`); a green goal carries exactly one committed goal falsifier and a red goal none; the committed falsifier record is red-observed for exactly six rule mutations plus every green goal, and every red observation is *surgical* — `locality=EXACT`, the named rule and no other, the falsified goal and no other green goal; a fresh corpus run reproduces `evidence/plan/m5-corpus.txt` with every input `REFUSED` under its pinned law; a fresh round-trip shape run reproduces `evidence/plan/m5-roundtrip.txt` with all eight inputs verified; a fresh `m5model --dump` run reproduces the committed rendering `evidence/plan/m5-dump.txt` byte-for-byte; `m5model` verifies the model against the spec, the F-M5-1/F-M5-2/F-M5-3 pins and the ledger's M5 artifact rows; every file pinned by `evidence/plan/m5-manifest.txt` verifies live, sha256; the committed drill record holds the ten named scenarios in their expected shape and `drills=10 pass=10 fail=0`; and the M1, M2, M3 and M4 plans' committed evidence still holds (manifests verifying, determinism records at `fail=0`, the falsifier, corpus and drill records reproduced, the M4 corpus record at 5/5) |
| `m5_mutations` | `tools/m5plan_mutations.py` carries exactly one committed mutation per rule of this gate set, and the falsifier suite observes each red *and* its locality: a mutation that reddens other rules besides its own is a weak falsifier, and the committed evidence says so |

The set carries the rest of the discipline unchanged: the protocol drill
`tools/m5drill.py` (ten scenarios, one green acceptance and nine refusals,
into `evidence/plan/m5-drill.txt`, rehearsing the manifest regeneration the
live hash check demands whenever a pinned file changes); the determinism
harness `tools/m5plan_determinism.py` (three lint runs, two working
directories, the falsifier suite, the goal runner, the corpus run, the
round-trip shape run, the dump run and the drill each run twice and
byte-identical, committed evidence compared to fresh runs that have not yet
overwritten it, manifest regenerated and verified, into
`evidence/plan/m5-gate-determinism.txt`); the green run committed in
`evidence/plan/m5-gate-all.txt`; the canonical rendering of the model
committed in `evidence/plan/m5-dump.txt` (the `DumpM5.lean` round-trip
target); the pinned files hashed in `evidence/plan/m5-manifest.txt` — growing
at M5 exit to pin the six `loomcore/` files of §3, so the artifact set this
plan fixes cannot drift silently; and `validation/m5_independent_check.py`
re-derives every check from scratch, importing nothing from `tools/`,
including the dump rendering, the round-trip corpus's shape laws, the
derived falsifier count and the six authorization decisions' CLOSED status.
This document is therefore subject to the same discipline it proposes: every
rule above was observed red before it is trusted green, and every micro-goal
is observed red now and will be refused until its predicate passes.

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
  mutant and verifies the round-trip corpus's *shape* today, but discharging
  M5's rows at their recorded levels takes Lean theorems, decidable instances
  and the executable round-trip harness. The mirror's office is red
  observability, the F-M5-1/F-M5-2/F-M5-3 pins, the D-60 ledger pin, and the
  round-trip target (`DumpM5.lean`), nothing more.
- **The round-trip clause is V2 corpus evidence, not a theorem.** Exactly as
  D-61 declined to proof-verify the parser and made round-trip the property,
  M5's round-trip clause is the identity over a *committed corpus* (eight
  inputs), executed by `RoundTripM5.lean` — not a general theorem about all
  surface programs. A general round-trip theorem is not promised, and the
  ledger does not carry one.
- **Green witnessing is environment-bound.** `goal-green:` observations
  require the pinned Lean toolchain on the observing machine. In a Lean-less
  environment the true live state of every Lean goal is red, and the gate
  reports exactly that; a green register row in a Lean-less environment is a
  refused plan, not a passed one.
- **The axiom gate is vacuously green today.** `loomcore/` is empty, so
  `axiomlint` passes over nothing; what is witnessed now is the register's
  rows, the artifact-office shape in MG-008's predicate, and the drill's
  synthetic `loomcore/` refusal arm. The gate's object appears with
  `loomcore/` itself.
- **The M1, M2, M3 and M4 sets are verified through their records.**
  `m5_witness` checks the parent evidence files' integrity — manifests
  verifying, determinism records at `fail=0`, the falsifier, corpus and drill
  records reproduced — rather than re-running their full audits on every M5
  gate run; the M5 exit audit (MG-012) re-runs the parent gate sets in full
  once, at exit. Nothing here re-gates M1's, M2's, M3's or M4's own
  deliveries; those were their offices and they stay closed.
- **The register validates itself last.** No micro-goal gates `m5planlint`
  itself; this plan's own gates are the plan-of-the-plan, validated by their
  own mutations. A register row for the validator would be circular; the
  falsifier suite is the boundary.
- **Findings of the hardening audit, recorded in §4.** The extension audit
  the discipline demands probed the closed surfaces M5 touches — the ratified
  plan's layering bullet against the ledger (F-M5-1), §6.6's retired
  milestone anchor (F-M5-2) and §6.10's four-effects residue (F-M5-3) — and
  found three real residues; all three repairs are declined (they would
  modify ratified or validated surfaces), all three are pinned evergreen by
  the mirror, each with a committed red arm in the test suite. The audit
  probed this set's own machinery with the same adversarial corruptions the
  M4 audit used (tampered evidence, regenerated manifests, unpinned refusals)
  and found no new defect: the F-M4-3 hoisted-read discipline and the F-M4-4
  re-derived-reason discipline are inherited by construction, with the `d10`
  drill arm and the independent check's reason re-derivation as their
  standing witnesses.
- **CI is not a gate of this set.** No claim in this document or its evidence
  depends on a continuous-integration service; the validation surface is the
  committed tools, harnesses and independent check, all of which run
  deterministic and green in a plain checkout.
- **The drill's synthetic loomcore is a rehearsal, not an implementation.**
  MG-008's predicate is the only one a synthetic `loomcore/` can turn green
  without a Lean toolchain (it needs only the two artifacts present, a
  `Decidable` stated, no unregistered axiom and the one-artifact law); the
  drill therefore proves the register, protocol, falsifier and evidence
  machinery end to end — not the Lean theorems, whose green still requires
  the pinned toolchain and stays red until M5 implements them.
- **Theorem statements are pinned by name, not by proof script.** The
  predicates match `hygiene_total`, `row_order_preserved`,
  `elaboration_preserves_typing`, `special_members`,
  `authorization_consistent`, `elaborate`, `pretty_core` and the
  `red_case_m5_obs_*` names; *how* they are proved is M5's own work, checked
  by `lake build` under the pinned toolchain, and the trust statement of
  D-58's honesty clause — Lean's kernel, no more — is the ceiling of every
  green observation this register will ever record.
- **The Infix law is D-11's, recorded here as the elaboration's example
  clause.** The model carries `infix-elaborates-to name` because §6.8 fixes
  what an `Infix` occurrence elaborates to (`Add.add`); the two-positions
  theorem is M3's OBS-029, and M5 claims no credit for it. Likewise the
  nine-effect closure is M3's OBS-030 and the purity-by-omission machine
  check is M3's OBS-032/033; the model records both as consequences only.

## 8. Summary

M5 is twelve micro-goals with committed falsifier inputs, committed green
predicates, and a live state column that refuses every lie in both
directions; the five discharged OBS rows and three exit clauses are covered
by the register, closed over the ledger's registry of record (the parent
table agrees exactly, and the agreement is pinned); the ratified plan's
layering divergence on OBS-036's artifact, §6.6's retired `M1.5` anchor and
§6.10's four-effects residue are recorded as F-M5-1, F-M5-2 and F-M5-3,
repairs declined, all three pinned by the mirror; the model, the corpus, the
round-trip corpus and the mirror checker make every red observable today,
each corpus refusal pinned to the law it violates, and the round-trip
clause's eight green inputs committed and shape-verified now; the protocol is
rehearsed end to end by a ten-scenario drill that accepts the one correct
transition and refuses all nine deviations; the exit audit is gated on M4's
own exit, keeping the 1.1 plan's total dependency order; and the whole is
held to red-before-green, mutation locality, byte-identical determinism, a
hash-pinned manifest and a from-scratch independent re-check whose
committed-evidence comparisons are proven non-vacuous. The plan is delivered
red, by construction: its success condition is that implementing M5 turns it
green, goal by goal, falsifier by falsifier, until the exit audit runs and
the ledger's five rows stand at their levels — and hygiene's totality, the
row's source order and typing preservation across elaboration become the
machine-checked theorems the spec's own sentences have always claimed.
