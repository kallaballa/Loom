# Loom 1.1 — M7 Implementation Plan (Machine-Validated, TDD)

**Status: GATED (red, by construction).** This document decomposes milestone `M7` of
`loom-1.1-plan.md` (Handlers and regions: operational semantics + soundness) into sixteen
micro-goals, each driven test-first. Like the M2 through M6 plans, M7 is *not yet
implemented*: `loomcore/` does not exist, M6's own register stands eleven rows red,
and no M7 theorem has been checked. This plan is therefore machine-validated **in the
red state it demands**: every micro-goal's green predicate is committed now,
deterministic, and observed failing now; every falsifier input the implementation must
refuse is committed now and refused now by a mirror checker; and the register's `state`
column must agree with the live predicate observation on every gate run, in both
directions. Nothing here modifies the validated 1.0 surface, the ratified 1.1 plan, the
closed M1 set, or the M2 through M6 plans' own gates. The three findings the M7 audit
found in the closed surface are recorded here and pinned where a pin is possible (§4);
all three repairs are declined, with reasons.

**Aim.** `loom-1.1-plan.md` §6 names M7's exit gate in three clauses — "progress/preservation
for Core", "handler laws" and "the soundness theorems of M3 extended to the full effect
set" — and its discharges in ledger rows. The milestone table's `M7` cell names six
(`OBS-017, 021, 026, 034, 046, 055`); the ledger, which D-60 makes the committed registry
of record, assigns exactly the same six, in three artifacts — `loomcore/Handlers.lean`
(OBS-021, OBS-034, OBS-055), `loomcore/Regions.lean` (OBS-017, OBS-026) and
`loomcore/Effects.lean` (OBS-046, which is M3's own closed-office file: the co-tenancy
F-M7-2 records) — and the agreement is pinned: a silent change on either side reddens
`m7_anchors`. The registry governs, and this plan's closed world is the ledger's six
plus the three exit clauses: `exit:progress` (progress/preservation for Core, stated per
stage — `G0` totality by OBS-045 termination, `G1` progress/preservation modulo effect
handler dispatch), `exit:handlerlaws` (the handler laws: `fail` propagation and
resumption, `yield`/`for` correspondence, the one-construct story D-9 fixes), and
`exit:full-effects` (the soundness theorems of M3 — a program whose row is empty
performs no effect, and a performed effect appears in the row — extended from the
stage-0 pair to the full nine effects D-47 closes). This plan makes each commitment a
micro-goal with (a) a committed falsifier input, (b) a committed, deterministic green
predicate, and (c) a machine-resolvable locator for both, recorded in the committed
register `evidence/plan/m7-microgoals.tsv`. "Machine-validated plan" is decidable:
`m7planlint` exit 0 with every micro-goal's state matching its live predicate
observation, every corpus falsifier refused under its pinned law, and the
register/plan/ledger cross-checks below.

## 1. What "machine-validated" means for this document

The register is one row per micro-goal, eight columns: `id`, `red`, `green`,
`discharges`, `test`, `artifact`, `state`, `note`. Locators are closed
vocabularies:

- `red` is one of `corpus:<path>` (a committed falsifier input in
  `evidence/plan/m7-corpus/` that the goal's checker must refuse),
  `goal-red:<MG-id>` (the goal's own green predicate, observed failing now by
  `tools/m7goals.py`), `mutation-m7:<m7planlint rule>` (a committed mutation of
  this plan's own gate set), or `mutation-goal:<id>` (a committed falsifier of
  an already-green goal, from `tools/m7goal_mutations.py`).
- `green` is one of `goal-green:<MG-id>` (the goal's predicate, observed
  passing), `rule-m7:<rule>`, `rule-plan:<rule>`, `rule-m2:<rule>`,
  `rule-m3:<rule>`, `rule-m4:<rule>`, `rule-m5:<rule>`, `rule-m6:<rule>`,
  `tool:<path>` or `evidence:<path>` (a committed file hash-pinned by
  `evidence/plan/m7-manifest.txt`).
- `discharges` is a subset of M7's own commitments: the six OBS rows above
  and the three exit clauses of M7's exit gate, in its own order —
  `exit:progress` ("progress/preservation for Core"), `exit:handlerlaws`
  ("handler laws"), `exit:full-effects` ("the soundness theorems of M3
  extended to the full effect set").
- `state` is `red` or `green` and is a *live claim*, not a record: the gate
  refuses any row whose state disagrees with what `tools/m7goals.py` observes
  now.

**The mirror tier.** Every handler, region, Chew and row fact M7 mechanizes is
finite and already pinned by the spec's own sentences (`loomlint`'s touchpoint
rows gate the spec document; §2.9 states the view/borrow law — a view is the
`&T` share mode read at a use, not a second reference form, and a copy-on-write
reference has exactly one writable holder at a time, `&mut T` the proof of
uniqueness; §4.1 and §4.2 state the Chew protocol — `Chew` the protocol, `chi`
the input unit, `destination` the named target, and the four normative
requirements R1..R4: editioning, the open ABI extension, ordering resolved or
refused by the protocol, and the rung-agnostic debugger; §6.3 states regions —
lexical extent, one-call death at scope exit, the aliasing law suspended
inside, escape checked, recursion admitted without analysis; §6.10 states the
nine effects, the handler as a first-class record of continuations, the one
handler construct, `fail` propagation and resumption, `yield`/`for`, row order,
row polymorphism and purity by omission; §6.11 closes the vocabulary at nine).
This plan commits those facts once more as a machine-readable model,
`evidence/plan/m7-model.tsv`, verified against the spec by `tools/m7model.py`
(the view/borrow and unique-holder laws, the region laws including the
supersession sentence F-M7-3 pins, the handler laws, the Chew laws, the row
laws, the per-stage progress laws, and the three §4 findings), and commits one
falsifier input per discharged OBS row in `evidence/plan/m7-corpus/`. The
mirror is *not* the normative artifact — the Lean definitions are, at V3, the
level D-59 assigns — but it is what makes the red side of every goal observable
today: each corpus mutant is refused now by the mirror checker, and the same
input must be refused after implementation by the Lean decider, as a committed
red case (`loomcore/RedM7.lean`). Each refusal is **law-pinned**: every corpus
input names the single law it violates (`alias-xor-mutation`,
`chew-one-word-one-meaning`, `region-escape-checked`,
`fail-propagates-and-resumes`, `row-passthrough-not-unification`,
`chew-requirements-checked`), the corpus run refuses the input only if the
findings name that law, and the independent check re-derives the pinning — a
mutant refused for the wrong reason, or accepted, is a refused corpus run.
The law vocabulary itself is pinned (the F-M6-5 repair, inherited from birth):
every law the mirror's expectation map carries is named in this document, so a
silent rename on either side reddens `m7_anchors` surgically, and the
independent check re-derives the pin from its own constants. The
mirror-to-Lean agreement itself is a committed predicate:
`loomcore/DumpM7.lean` must print, byte-for-byte, the canonical rendering
`tools/m7model.py --dump` prints — the round-trip discipline of D-61, applied
to definitions instead of parses. The mirror also pins the ledger's M7
artifact rows (the six rows must point at exactly `Handlers.lean`,
`Regions.lean` and `Effects.lean`, with OBS-032/033's M3 rows staying in that
same file — F-M7-2's arm) and the exit-cell attribution (F-M7-1's arm, both
sides of the milestone table).

## 2. The red-to-green protocol (TDD)

Per goal, the protocol is fixed and the gate enforces its shape:

1. **Red, committed now.** The goal's falsifier input is committed in
   `evidence/plan/m7-corpus/` and refused by the mirror checker now; the goal's
   green predicate is committed in `tools/m7goals.py` and observed failing now
   (`goal-red:<MG-id>`, recorded in `evidence/plan/m7-goals.txt`).
2. **Green, implemented later.** When the implementation lands, the row's
   `state` flips to `green`, its `red` cell drops `goal-red:` and gains the
   locator of a committed falsifier mutation in `tools/m7goal_mutations.py`
   (a corruption of the goal's own artifact that must redden exactly that
   goal's predicate), and its `green` cell gains `goal-green:<MG-id>`. A green
   row without its committed falsifier is a refused plan: red-before-green
   holds evergreen, exactly as the 1.0 discipline demands a gate that can
   always be observed red.
3. **Witness, live on every run.** `tools/m7goals.py` runs every predicate and
   `m7planlint`'s `m7_witness` rule compares the live observation with the
   register's `state` column, in both directions, and re-derives the committed
   `evidence/plan/m7-goals.txt` byte-for-byte.

A goal whose red cannot be reproduced by a committed corpus input, mutation or
predicate is not accepted, exactly as D-51 refused a discipline that could not
name its falsifier.

**The protocol is rehearsed, not merely described.** `tools/m7drill.py` builds
the whole transition on copied roots — a synthetic `loomcore/` (a
`Handlers.lean`, a `Regions.lean` and a `Soundness.lean` that satisfy MG-004's
artifact-office predicate without a Lean toolchain, because that predicate's
office is artifact presence, the step-relation shape, the axiom register and
the decidable-instance shape, all Python-checkable), the register flip, the
falsifier entry, the evidence regeneration — and observes the gate set accept
it, all six rules green (`d01-correct-flip`). It then builds each of the nine
deviations the protocol forbids — a green without its falsifier, a green still
carrying `goal-red:`, a red with a premature falsifier, a red without its TDD
red, a green without its `goal-green:` claim, a stale goal-evidence file, a
silent green (register green, live red), a tampered goal-evidence file, and a
tampered corpus-evidence file on a root whose manifest was regenerated, where
the live hash check cannot mask the vacancy — and observes the gate refuse
every one, the witness rule reddening in each case. The drill is deterministic,
its record is committed (`evidence/plan/m7-drill.txt`, `drills=10 pass=10
fail=0`), the determinism harness re-runs it byte-identically, and the
independent check re-derives its expectations from scratch. The
tampered-evidence drill is also the standing non-vacuity witness for every
"committed evidence reproduced" check in the set: those comparisons read the
committed file *before* the fresh run that would overwrite it, and the drill
proves a tampered file reddens the witness — `d09` for the goal evidence and
`d10` for the corpus evidence, the latter on a root whose manifest was
regenerated so the live hash check cannot mask the vacancy (the F-M4-3
discipline this set inherits from birth).

## 3. The substrate, pinned before it exists

Per D-58 and the 1.1 plan's layering, M7 builds on M2's pinned scaffold
(`loomcore/lean-toolchain`, `lakefile.toml`, `Loom.lean`), M3's Core syntax,
effects and statics (the typing relation and its decidability instances are
M3's `Statics.lean`; the nine-effect closure and the two purity laws are M3's
`Effects.lean`), M4's evaluator and termination (OBS-045's soundness is the
`G0` progress clause's engine), M5's elaboration (surface → Core) and M6's
executable typechecker. The closed M2 through M6 sets' artifacts are their own
offices, hash-pinned by their manifests at their exits — with the one
co-tenancy F-M7-2 records: OBS-046's ledger row assigns M7 work in M3's own
`Effects.lean`, so M7's addition there is *additive* (new declarations only;
M3's `row_empty_is_pure` and `row_omission_refused` stay, and MG-008's green
predicate refuses their absence), and the M3 manifest entries that pin the
shared file are regenerated by the transition's manifest step exactly as the
drill rehearses. M7 adds only *new* files otherwise. The M7 dump is
`DumpM7.lean`, the M7 red cases live in `RedM7.lean` (as `red_case_m7_obs_*`),
and the M7 falsifiers in `FalsifiersM7.lean`. The M7 artifact layout is
therefore fixed by this plan:

| Path | Holds |
|---|---|
| `loomcore/Handlers.lean` | the operational semantics: the handler as a first-class record of continuations, the small-step relation `step_rel` over Core (M3's syntax, M5's elaboration product), handler dispatch as a `Decidable`; `theorem fail_propagates_and_resumes` (OBS-034); `theorem for_is_yield_handler` (`yield`/`for` correspondence); `theorem chew_protocol_correspondence` (OBS-021: one unit, one destination, handler correspondence); `theorem chew_requirements_checked` (OBS-055: each §4.2 requirement R1..R4 carries a machine check) |
| `loomcore/Regions.lean` | the aliasing law — aliasing XOR mutation — as a `Decidable` over `own`, `&` and `&mut`; `theorem unique_writable_holder` (OBS-017: a view is a borrow, one writable holder at a time, `&mut T` the proof of uniqueness); `theorem region_escape_refused` (OBS-026: the operational account — lexical extent, one-call death at scope exit, escape checked, recursion admitted) |
| `loomcore/Effects.lean` | M3's closed office, F-M7-2's co-tenant: M7 adds `theorem row_passthrough` additively (OBS-046: the callback's row passes through, at the spec's own strength — no general row unification, no canonicalisation, D-9's source-order law intact); M3's `row_empty_is_pure` and `row_omission_refused` are unchanged and their absence is a refused goal |
| `loomcore/Soundness.lean` | the soundness theorems of the M7 exit: `theorem progress_core_g0` (`G0` totality: no stuck states, by OBS-045 termination); `theorem progress_g1_modulo_dispatch` and `theorem preservation_core` (`G1` progress and preservation modulo effect handler dispatch); `theorem empty_row_no_effect_full` and `theorem performed_effect_in_row_full` (M3's soundness theorems extended to the full nine-effect set) |
| `loomcore/DumpM7.lean` | prints the canonical rendering of `evidence/plan/m7-model.tsv`, byte-identical to `tools/m7model.py --dump` |
| `loomcore/RedM7.lean` | one red case per M7 corpus input — `red_case_m7_obs_017`, `_021`, `_026`, `_034`, `_046`, `_055` — each a committed application of the matching `Decidable` to the corpus input, proved to decide `false` |
| `loomcore/FalsifiersM7.lean` | the theorem falsifiers: the negations of `fail_propagates_and_resumes` (at a swallowed `fail` no handler catches), `for_is_yield_handler` (at a `yield` no handler receives), `progress_core_g0` and `progress_g1_modulo_dispatch`/`preservation_core` (at a stuck state and a dispatch that loses typing), `empty_row_no_effect_full` and `performed_effect_in_row_full` (at an effect performed under an empty row and an effect omitted from a full row), `row_passthrough` (at a checker that unifies or reorders the callback's row), `unique_writable_holder` (at a second writer), `region_escape_refused` (at a value that outlives the region borrowing from it), `chew_protocol_correspondence` (at a word collision: `Chew` the input unit), and `chew_requirements_checked` (at a requirement carried without a machine check), elaborated so the file builds only because the theorems refute them |

The named theorem and red-case identifiers above are load-bearing: the
micro-goal predicates match them literally, so a renamed theorem is a red
gate, not a refactor. The one-semantics law is part of the layout: the step
relation lives only in `Handlers.lean` (MG-004's predicate refuses a second
`step_rel` anywhere in `loomcore/`), and MG-004's predicate runs the axiom
gate over `loomcore/` so the semantics, the regions and the soundness files
declare no unregistered parameter (D-62).

## 4. Findings, recorded in this delivery

The audit that hardened this plan probed the closed surface the way the M3
through M6 audits did (duplicated paragraphs, retired playbook pointers,
unresolved decision cites, ledger/plan divergences): §2.9, §4.1, §4.2, §6.3,
§6.10 and §6.11 are clean — every `[D-n]` they cite resolves in the log, no
paragraph is duplicated, no retired playbook pointer survives. It found three
real facts to record, all repairs declined, plus one hardening inherited from
birth:

- **F-M7-1 (parent-plan attribution split, real; recorded, repair declined).**
  The 1.1 plan's §4 "Type soundness" paragraph names progress and preservation
  "the central theorem of M3 … under the handler semantics, stated per
  stage", while the milestone table's M3 exit cell carries only the
  type-checking decidability theorem, the stage-0 closure theorem and the
  refusal proofs, and the M7 exit cell is the one that carries
  "progress/preservation for Core; handler laws". The handler semantics are
  M7's own subject (the 1.1 plan's layer 7), so the paragraph's attribution
  cannot be literal: the theorems are M7's, and they extend M3's decidability.
  The ratified plan is closed: editing the paragraph is out of scope, and the
  milestone table's exit cells already govern the exit-clause closed world.
  **The pin:** the mirror verifies both sides — the type-soundness
  paragraph's attribution sentence is present and unchanged (the record), the
  M7 exit cell names "progress/preservation for Core" and "handler laws", and
  the M3 exit cell names decidability and the stage-0 closure and carries no
  progress clause — so a silent edit of either cell, or of the paragraph,
  reddens the mirror.
- **F-M7-2 (the Effects.lean co-tenancy, real; recorded, repair declined).**
  OBS-046's ledger row — M7's row — names `loomcore/Effects.lean` as its
  artifact, the same file the 1.1 plan's layer 3 assigns to M3 (OBS-032,
  OBS-033) and the M3 plan already fixes as its closed office. The ledger is
  the registry of record (D-60): reassigning OBS-046 to a new file would
  modify the closed ledger, which no milestone plan may do, and splitting
  `Effects.lean` would fork the effect vocabulary the 1.1 plan's layering
  keeps whole. **The pin and the rule:** M7's addition to `Effects.lean` is
  additive — new declarations only — and MG-008's green predicate refuses the
  register if M3's committed theorem names (`row_empty_is_pure`,
  `row_omission_refused`) are absent from the file; the mirror verifies
  OBS-046's row is (M7, `loomcore/Effects.lean`) and OBS-032/033's rows stay
  (M3, `loomcore/Effects.lean`), so a silent reassignment of any of the three
  reddens it; and the M3 manifest entries that pin the shared file are
  regenerated by the transition's manifest step, which the drill rehearses.
  When the owner moves a row, the move is a new decision entry and the
  mirror's pin moves with it.
- **F-M7-3 (the OBS-026 wording, real; recorded, repair declined).** The
  ledger's OBS-026 claim reads "regions have dynamic extent and admit
  recursion (operational account)", while §6.3's own supersession sentence
  reads the drafting benefit "dynamic extent" *as* the deterministic, one-call
  lexical lifetime the block gives ("the region's extent is lexical and the
  drafting benefit 'dynamic extent' is superseded as a scope description",
  D-19, D-24). The ledger is closed: its claim cell is the registry's own
  wording and stays. The operational account M7 mechanizes is the superseded
  reading's: lexical extent, one-call death, escape checked, recursion
  admitted. **The pin:** the mirror verifies the ledger's OBS-026 claim
  verbatim and §6.3's supersession sentence both — both sides of the record,
  so a silent edit of either reddens it — and the model's `region extent
  lexical` cell pins the operative reading the theorems must match.
- **F-M7-4 (the M6 exit gate, hardened from birth).** The exit audit's M6
  gate demands M6's committed register (`evidence/plan/m6-microgoals.tsv`)
  exists, is well-formed, and is all green, *and* that M6's goal runner
  observes green — the F-M6-3 repair, inherited and extended to M6, with its
  committed red arms (a stub runner with no register; a register with a red
  row) and its positive control (a stub with a well-formed all-green register
  passes), so the total dependency order is enforced by a state check, never
  a presence check. A delivered M6's manifest is verified live, entry by
  entry, whatever its length — the F-M6-6 repair, likewise inherited.

The second extension audit — run before this revision landed, probing the
delivered gate set itself with adversarial corruptions — found four more
weaknesses, all real, all repaired here, each repair carrying a committed
red arm and a positive control:

- **F-M7-5 (plan/register drift, real; repaired).** The plan's own §5
  micro-goal table and the committed register could drift apart with the
  gate green: `m7_anchors` resolved MG ids, but nothing compared the
  commitments the document states with the commitments the register
  records — a discharge edited on either side passed unnoticed. **Repair:**
  `m7_scope` now pins the §5 table to the register, row for row and
  cell for cell — the commitments the document states must be the
  commitments the register records, which is scope's own office; the
  probe that edited MG-002's discharge cell in the document reddens
  exactly `m7_scope`, and so does the probe that edits it in the
  register. **Arms:** both drift probes, and the independent
  check re-derives the pin from its own parser.
- **F-M7-6 (stub predecessor shape, real; repaired).** The exit audit's
  M6 gate (F-M7-4) accepted any well-formed all-green register — a
  fabricated one-row register with a non-MG id passed it, and a stub
  runner declaring no predicates at all passed it, so the total
  dependency order was still enforced by a shape check weaker than the
  one it claimed. **Repair:** the gate demands M6's register ids are
  unique, MG-shaped, contiguous from `MG-001`, and *exactly the ids M6's
  own goal runner declares* (`m6goals.PREDICATES`) — a runner that
  declares no predicates, or a register that names goals the runner
  cannot observe, refuses the gate. **Arms:** the fabricated one-row
  register, the predicate-less runner, the register/runner disagreement,
  and a positive control (a well-formed stub whose PREDICATES match its
  register passes), so the refusals are not vacuous.
- **F-M7-7 (one-sided model closure, real; repaired).** The mirror's
  closure checked that every committed cell held its expected value, but
  never refused a cell *outside* the committed set — a model with an
  extra, unpinned row passed green, and because `render_dump` covers the
  pinned kinds only, the extra row also fell outside the `DumpM7.lean`
  round trip. **Repair:** the closure is two-sided — an unexpected or
  duplicated `(kind, key)` row reddens the mirror; the probe that added
  an `evil law` row to the committed model was accepted before the repair
  and is refused after it. **Arms:** the extra-row and duplicate-row
  probes, and the independent check re-derives the two-sided closure
  from its own cell set.
- **F-M7-8 (hash-seed luck, real; repaired).** The determinism harness
  ran every command in a fresh process and compared bytes, but the
  processes inherited ambient per-run `PYTHONHASHSEED` values —
  hash-order independence was an observation, not a refused-gate
  property, and a set- or dict-order leak in a tool would have surfaced
  as flaky runs on some machines and not others, never as a red gate.
  **Repair:** the harness now pins two distinct `PYTHONHASHSEED` values
  (`0` and `1`) and demands the lint, the goal runner, the corpus run and
  the dump print byte-identical output under both and under the ambient
  seed, with the seed runs placed after every committed-evidence read so
  the F-M4-3 non-vacuity discipline holds. **Arms:** the harness's own
  committed checks, a test-suite re-derivation under both seeds, and the
  independent check's from-scratch run of the same comparison.

No divergence arises between the ledger and the 1.1 plan's milestone table
for M7 (the six rows agree exactly, in three artifacts), and `m7_anchors`
pins the agreement symmetrically, where M3's F-M3-2 pinned a divergence.

## 5. The sixteen micro-goals

| ID | Red (committed, observed now) | Green (predicate, live-checked) | Discharges |
|---|---|---|---|
| `MG-001` | `corpus:…/obs-034-row-drop.tsv` refused by the mirror now; `goal-red:MG-001` | `Handlers.lean` exists, holds the step relation and the handler as a record of continuations, dispatch a `Decidable`, and the dump's handler and fail lines match the model; the package builds | `OBS-034` |
| `MG-002` | `goal-red:MG-002` — no theorem exists to check | `theorem fail_propagates_and_resumes` present in `Handlers.lean`, and the committed red case `red_case_m7_obs_034` built in `RedM7.lean`; the package builds | `OBS-034`, `exit:handlerlaws` |
| `MG-003` | `goal-red:MG-003` | `theorem for_is_yield_handler` present in `Handlers.lean` and the dump's yield line matches the model; the package builds | `exit:handlerlaws` |
| `MG-004` | `goal-red:MG-004` — `loomcore/` absent, so the artifact office and the axiom gate have no object | the artifact office: `Handlers.lean`, `Regions.lean` and `Soundness.lean` exist, `Handlers.lean` and `Regions.lean` state a `Decidable`, the one-semantics law holds (the step relation lives only in `Handlers.lean`), and `axiomlint` passes over `loomcore/` | `exit:progress` |
| `MG-005` | `goal-red:MG-005` — no theorem exists to check | `theorem progress_core_g0` present in `Soundness.lean`: stage-0 Core has no stuck states, by OBS-045 termination; the package builds | `exit:progress` |
| `MG-006` | `goal-red:MG-006` | theorems `progress_g1_modulo_dispatch` and `preservation_core` present in `Soundness.lean` and the dump's progress line matches the model; the package builds | `exit:progress` |
| `MG-007` | `goal-red:MG-007` | theorems `empty_row_no_effect_full` and `performed_effect_in_row_full` present in `Soundness.lean`: M3's soundness theorems extended to the full nine-effect set; the package builds | `exit:full-effects` |
| `MG-008` | `corpus:…/obs-046-row-unification.tsv` refused; `goal-red:MG-008` | `theorem row_passthrough` present in `Effects.lean` — M3's co-tenant file, additive, with M3's `row_empty_is_pure` and `row_omission_refused` still present (F-M7-2's arm) — the committed red case `red_case_m7_obs_046` built, and the dump's row line matches the model; the package builds | `OBS-046` |
| `MG-009` | `corpus:…/obs-017-second-writer.tsv` refused; `goal-red:MG-009` | `Regions.lean` exists, states the aliasing law with a `Decidable`, and the dump's region, view and holder lines match the model; the package builds | `OBS-017` |
| `MG-010` | `goal-red:MG-010` | `theorem unique_writable_holder` present in `Regions.lean` and the committed red case `red_case_m7_obs_017` built in `RedM7.lean`; the package builds | `OBS-017` |
| `MG-011` | `corpus:…/obs-026-region-escape.tsv` refused; `goal-red:MG-011` | `theorem region_escape_refused` present in `Regions.lean` and the committed red case `red_case_m7_obs_026` built; the package builds | `OBS-026` |
| `MG-012` | `corpus:…/obs-021-chew-collision.tsv` refused; `goal-red:MG-012` | `theorem chew_protocol_correspondence` present in `Handlers.lean` and the committed red case `red_case_m7_obs_021` built; the package builds | `OBS-021` |
| `MG-013` | `corpus:…/obs-055-unchecked-requirement.tsv` refused; `goal-red:MG-013` | `theorem chew_requirements_checked` present in `Handlers.lean`, the committed red case `red_case_m7_obs_055` built, and the dump's chew line matches the model; the package builds | `OBS-055` |
| `MG-014` | `goal-red:MG-014` — no red cases exist to build | `loomcore/RedM7.lean` builds, one `red_case_m7_obs_*` declaration per corpus input (six), matching by name, and `loomcore/FalsifiersM7.lean` builds and refutes the twelve theorem falsifiers at the spec's named falsifiers (a swallowed `fail`, an unhandled `yield`, a stuck state, a dispatch that loses typing, an effect under an empty row, an effect omitted from a full row, a unified row, a second writer, a region escape, a Chew word collision, an unchecked requirement) | `OBS-017`, `OBS-021`, `OBS-026`, `OBS-034`, `OBS-046`, `OBS-055` |
| `MG-015` | all six corpus inputs refused by the mirror now, plus the committed model corruption `mutation-goal:m7-mg-015-model-cell` | the mirror tier green now: `m7model` verifies the model against the spec's §2.9, §4.1, §4.2, §6.3, §6.10 and §6.11 sentences, pins F-M7-1, F-M7-2 and F-M7-3 and the ledger's M7 artifact rows, refuses every corpus mutant under its pinned law, and runs deterministically | `exit:handlerlaws` |
| `MG-016` | `goal-red:MG-016` — fifteen goals still red and M6 not yet complete | the exit audit: every other goal green; M6's exit audit green (M7's exit requires M6's, per the 1.1 plan's total dependency order — the audit demands M6's goal runner, its committed register well-formed and all green, and refuses while any of them is absent or red, F-M7-4's hardened gate; M6's manifest verifies entry-by-entry once complete); `planlint` 6/6, `m1planlint` 6/6, `m2planlint` 6/6, `m3planlint` 6/6, `m4planlint` 6/6, `m5planlint` and `m6planlint` green, `loomlint` 16/16; all falsifier suites red-observed; all determinism records `fail=0`; all manifests verify | `exit:progress`, `exit:handlerlaws`, `exit:full-effects` |

The six corpus mutants are, in corpus order: `obs-017-second-writer.tsv`
(a second writer reached by an implicit copy, against aliasing XOR mutation),
`obs-021-chew-collision.tsv` (the word `Chew` for both the protocol and its
output), `obs-026-region-escape.tsv` (a value outliving the region borrows
from it), `obs-034-row-drop.tsv` (a `fail` swallowed at the call site, no
handler, no resumption), `obs-046-row-unification.tsv` (a checker that
unifies the callback's row, past pass-through) and
`obs-055-unchecked-requirement.tsv` (a Chew requirement carried without a
machine check).

## 6. The M7-plan's own gates

`tools/m7planlint.py` reads this document, the register, the model, the
corpus, the 1.1 plan, the ledger and the decision log; six rules, each with a
committed mutation that reddens exactly its own rule
(`tools/m7plan_mutations.py`, observed by `tools/m7plan_falsify.py` into
`evidence/plan/m7-falsifiers.txt`):

| Rule | Checks |
|---|---|
| `m7_anchors` | every `OBS-nnn`, `D-n` and `MG-nnn` this document cites resolves (ledger, decision log, register), every exit clause it cites is one of the three; the six discharged OBS ids and the three exit clauses are each named here; every corpus law of the mirror's expectation map is named here (the law pin, F-M6-5 inherited); the ledger's M7 rows and the milestone table's M7 cell agree exactly, and the agreement is pinned (a silent change on either side reddens); the §5 table's discharge cells are pinned to the register, row for row (F-M7-5) |
| `m7_goals` | the register is well-formed: unique contiguous `MG-001…`, eight columns, locator cells match the closed vocabularies, `state` is `red` or `green`, every `test` and `artifact` file resolves |
| `m7_ordering` | every locator resolves, state-blind: corpus reds to committed inputs *and* their `REFUSED` lines in the committed corpus evidence; `mutation-m7` reds to committed mutations *and* their `RED-OBSERVED` lines; `mutation-goal` reds to committed goal falsifiers *and* their red observations; `goal-red`/`goal-green` to predicates in `m7goals.py` *and* their observation lines in `evidence/plan/m7-goals.txt`; every goal carries at least one red and one green |
| `m7_scope` | discharges are closed-world: every token is one of M7's six OBS ids or three exit clauses; every one of the nine is discharged; every goal discharges at least one commitment; every file pinned by `evidence/plan/m7-manifest.txt` is reached by some goal's locators, except the plan's own gate-set files, which are pinned but self-gated (validator-last, §7); the plan's own §5 table is pinned to the register, discharge cell for discharge cell, so the commitments the document states and the commitments the register records cannot drift apart (F-M7-5) |
| `m7_witness` | the live audit: **every committed-evidence read is hoisted above the first fresh run (the F-M4-3 discipline this set inherits from birth), so no reproduction comparison can be vacuous in any register state** — a fresh `m7goals.py` run reproduces `evidence/plan/m7-goals.txt` byte-for-byte and every row's `state` matches its live predicate in both directions; the register shape obeys §2's protocol (a red row carries `goal-red:`, a green row carries `goal-green:` and no `goal-red:`); a green goal carries exactly one committed goal falsifier and a red goal none; the committed falsifier record is red-observed for exactly six rule mutations plus every green goal, and every red observation is *surgical* — `locality=EXACT`, the named rule and no other, the falsified goal and no other green goal; a fresh corpus run reproduces `evidence/plan/m7-corpus.txt` with every input `REFUSED` under its pinned law; a fresh `m7model --dump` run reproduces the committed rendering `evidence/plan/m7-dump.txt` byte-for-byte; `m7model` verifies the model against the spec, the F-M7-1/F-M7-2/F-M7-3 pins and the ledger's M7 artifact rows; every file pinned by `evidence/plan/m7-manifest.txt` verifies live, sha256; the committed drill record holds the ten named scenarios in their expected shape and `drills=10 pass=10 fail=0`; and the M1 through M6 plans' committed evidence still holds (manifests verifying, determinism records at `fail=0`, the M2 through M6 falsifier, corpus and drill records reproduced) |
| `m7_mutations` | `tools/m7plan_mutations.py` carries exactly one committed mutation per rule of this gate set, and the falsifier suite observes each red *and* its locality: a mutation that reddens other rules besides its own is a weak falsifier, and the committed evidence says so |

The set carries the rest of the discipline unchanged: the protocol drill
`tools/m7drill.py` (ten scenarios, one green acceptance and nine refusals,
into `evidence/plan/m7-drill.txt`, rehearsing the manifest regeneration the
live hash check demands whenever a pinned file changes); the determinism
harness `tools/m7plan_determinism.py` (three lint runs, two working
directories, the falsifier suite, the goal runner, the corpus run, the dump
run and the drill each run twice and byte-identical; the lint, the goal
runner, the corpus run and the dump additionally run under two pinned
`PYTHONHASHSEED` values and must print byte-identical output, so
hash-order independence is a refused-gate property and not ambient luck,
the seed runs placed after every committed-evidence read — F-M7-8;
committed evidence compared to fresh runs that have not yet overwritten
it, manifest regenerated and verified, into
`evidence/plan/m7-gate-determinism.txt`); the green run
committed in `evidence/plan/m7-gate-all.txt`; the canonical rendering of the
model committed in `evidence/plan/m7-dump.txt` (the `DumpM7.lean` round-trip
target); the pinned files hashed in `evidence/plan/m7-manifest.txt` —
growing at M7 exit to pin the seven `loomcore/` files of §3, so the artifact
set this plan fixes cannot drift silently; and
`validation/m7_independent_check.py` re-derives every check from scratch,
importing nothing from `tools/`, including the dump rendering, the refusal
reasons (the F-M4-4 discipline this set inherits from birth), the corpus
counts and the derived falsifier count. This document is therefore subject
to the same discipline it proposes: every rule above was observed red before
it is trusted green, and every micro-goal is observed red now and will be
refused until its predicate passes.

## 7. Honesty register: what this plan does not claim

- **The greens are not witnessed.** No `loomcore/` file exists at delivery,
  M6's own register stands eleven rows red and M7's two exit clauses are
  *defined and falsified*, not discharged. The register's red states are the
  plan's own claim, and they are the TDD red: committed predicates, failing
  now, each with its falsifier input committed.
- **M7's exit is gated on M6's exit, and M6 is not yet complete.** The
  dependency order of the 1.1 plan is total, and MG-016's predicate refuses
  the audit while M6's goal runner or committed register is absent or any M6
  row is red (F-M7-4's hardened gate) — the total order is enforced by the
  register, not by the gate's record checks. M6's greens cannot be witnessed
  before M5's, and M7's cannot be witnessed before M6's.
- **The mirror is not the artifact.** `tools/m7model.py` refuses every corpus
  mutant today, but discharging M7's rows at V3 takes Lean theorems and
  decidable instances. The mirror's office is red observability, the F-M7-1,
  F-M7-2 and F-M7-3 pins, the ledger artifact pin, and the round-trip target
  (`DumpM7.lean`), nothing more.
- **Green witnessing is environment-bound.** `goal-green:` observations
  require the pinned Lean toolchain on the observing machine. In a Lean-less
  environment the true live state of every Lean goal is red, and the gate
  reports exactly that; a green register row in a Lean-less environment is a
  refused plan, not a passed one.
- **The axiom gate is vacuously green today.** `loomcore/` is empty, so
  `axiomlint` passes over nothing; what is witnessed now is the register's
  rows, the artifact-office shape in MG-004's predicate, and the drill's
  synthetic `loomcore/` refusal arm. The gate's object appears with
  `loomcore/` itself.
- **The M1–M6 sets are verified through their records.** `m7_witness` checks
  the M1 through M6 evidence files' integrity — manifests verifying,
  determinism records at `fail=0`, the falsifier, corpus and drill records
  reproduced — rather than re-running their full audits on every M7 gate
  run; the M7 exit audit (MG-016) re-runs the parent gate sets in full once,
  at exit. Nothing here re-gates M1's through M6's own deliveries; those
  were their offices and they stay closed.
- **The register validates itself last.** No micro-goal gates `m7planlint`
  itself; this plan's own gates are the plan-of-the-plan, validated by their
  own mutations. A register row for the validator would be circular; the
  falsifier suite is the boundary.
- **The hardening discipline is inherited, and this set's own audit is
  recorded here.** The F-M4-3 repair (committed-evidence reads hoisted above
  the first fresh run), the F-M4-4 repair (refusal reasons re-derived by the
  independent check), the F-M6-3 repair (the exit gate's state check on the
  predecessor's register, extended here to M6 as F-M7-4), the F-M6-5 repair
  (the law vocabulary pinned to this document's own words) and the F-M6-6
  repair (entry-by-entry manifest verification) are built into this set from
  birth, each with its committed red arm. The first extension audit probed
  the closed surface for attribution splits, co-tenancies and superseded
  wordings before extending it and found three real facts (F-M7-1, F-M7-2,
  F-M7-3), all recorded with pins in §4, repairs declined with reasons,
  each pin carrying its committed red arm and re-derived from scratch by
  the independent check. The second extension audit probed the delivered
  gate set itself with adversarial corruptions and found four real
  weaknesses (F-M7-5, F-M7-6, F-M7-7, F-M7-8), all repaired in place in
  §4, each with its committed red arm and positive control, and each
  re-derived from scratch by the independent check — a repair that cannot
  be observed red on the corruption that exposed it is not accepted, the
  same law D-51 fixes for disciplines.
- **CI is not a gate of this set.** No claim in this document or its evidence
  depends on a continuous-integration service; the validation surface is the
  committed tools, harnesses and independent check, all of which run
  deterministic and green in a plain checkout.
- **The drill's synthetic loomcore is a rehearsal, not an implementation.**
  MG-004's predicate is the only one a synthetic `loomcore/` can turn green
  without a Lean toolchain (it needs only the three artifacts present, a
  `Decidable` stated, the step relation in one file only, and no unregistered
  axiom); the drill therefore proves the register, protocol, falsifier and
  evidence machinery end to end — not the Lean theorems, whose green still
  requires the pinned toolchain and stays red until M7 implements them.
- **Theorem statements are pinned by name, not by proof script.** The
  predicates match `fail_propagates_and_resumes`, `for_is_yield_handler`,
  `progress_core_g0`, `progress_g1_modulo_dispatch`, `preservation_core`,
  `empty_row_no_effect_full`, `performed_effect_in_row_full`,
  `row_passthrough`, `unique_writable_holder`, `region_escape_refused`,
  `chew_protocol_correspondence`, `chew_requirements_checked` and the
  `red_case_m7_obs_*` names; *how* they are proved is M7's own work, checked
  by `lake build` under the pinned toolchain, and the trust statement of
  D-58's honesty clause — Lean's kernel, no more — is the ceiling of every
  green observation this register will ever record.
- **The M3 rows are M3's, recorded here only.** The purity laws OBS-032 and
  OBS-033 are M3's discharged rows; M7 extends their theorems to the full
  effect set (MG-007) and adds one theorem to their file (MG-008, F-M7-2),
  and claims no credit for the rows themselves. The `G0` progress clause
  leans on OBS-045's termination, which is M4's row, executed here.
- **A limited region model is not pre-refused.** The 1.1 plan's risk table
  allows a §6.3-limited region model if the ledger row records the
  limitation; the model's `region-model` cell pins that allowance, and a
  limitation recorded at implementation time is a ledger note, not a gate
  failure — but an unrecorded one is, because the mirror pins the allowance's
  words to the ratified plan.

## 8. Summary

M7 is sixteen micro-goals with committed falsifier inputs, committed green
predicates, and a live state column that refuses every lie in both
directions; the six discharged OBS rows and three exit clauses are covered by
the register, closed over the ledger's registry of record (the parent table
agrees exactly, in three artifacts, and the agreement is pinned, where M3's
was a pinned divergence); the parent plan's progress/preservation
attribution, the `Effects.lean` co-tenancy and the OBS-026 wording are
recorded as F-M7-1, F-M7-2 and F-M7-3, repairs declined, each pinned by the
mirror against both sides of the record it names; the model, the corpus and
the mirror checker make every red observable today, each corpus refusal
pinned to the law it violates; the protocol is rehearsed end to end by a
ten-scenario drill that accepts the one correct transition and refuses all
nine deviations; the exit audit is gated on M6's own exit — refusing today,
because M6's register stands eleven rows red — keeping the 1.1 plan's total
dependency order, and hardened from birth with the F-M6-3 state check and
its red arms and positive control; and the whole is held to
red-before-green, mutation locality, byte-identical determinism, a
hash-pinned manifest and a from-scratch independent re-check whose
committed-evidence comparisons are proven non-vacuous by design, inheriting
the F-M4-3, F-M4-4, F-M6-5 and F-M6-6 repairs with their committed red arms,
and hardened by the second extension audit's four repairs — the §5-table
discharge pin (F-M7-5), the predecessor's shape-and-predicate-set demand
(F-M7-6), the two-sided model closure (F-M7-7) and the pinned hash-seed
independence (F-M7-8) — each observed red on its own corruption before it
is trusted green. The plan is delivered red, by construction: its success condition is that
implementing M7 turns it green, goal by goal, falsifier by falsifier, until
the exit audit runs and the ledger's six rows stand at their levels — and
the operational semantics the 1.1 plan promises become the machine-checked
thing its §4 words name: handlers free, D-9's one-construct story, regions
second, and progress and preservation for Core under the handler semantics,
stated per stage, proved.
