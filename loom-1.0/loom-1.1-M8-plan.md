# Loom 1.1 — M8 Implementation Plan (Machine-Validated, TDD)

**Status: GATED (red, by construction).** This document decomposes milestone `M8` of
`loom-1.1-plan.md` (Trust gates g0–g7, slot fill, initializers) into sixteen
micro-goals, each driven test-first. Like the M2 through M7 plans, M8 is *not yet
implemented*: `loomcore/` does not exist, M7's own register stands fifteen rows red,
and no M8 theorem has been checked. This plan is therefore machine-validated **in the
red state it demands**: every micro-goal's green predicate is committed now,
deterministic, and observed failing now; every falsifier input the implementation must
refuse is committed now and refused now by a mirror checker; and the register's `state`
column must agree with the live predicate observation on every gate run, in both
directions. Nothing here modifies the validated 1.0 surface, the ratified 1.1 plan, the
closed M1 set, or the M2 through M7 plans' own gates. The four findings the M8 audit
found in the closed surface are recorded here and pinned where a pin is possible (§4);
all four repairs are declined, with reasons.

**Aim.** `loom-1.1-plan.md` §6 names M8's exit gate in two clauses — "eight decidable
checks, each with a committed refusal" and "caps/conversions bijections re-derived
mechanically" — and its discharges in ledger rows. The milestone table's `M8` cell names
three (`OBS-015, 040, 042`); the ledger, which D-60 makes the committed registry
of record, assigns exactly the same three, in two artifacts — `loomcore/Gates.lean`
(OBS-015, OBS-042) and `loomcore/Init.lean` (OBS-040) — and the agreement is pinned: a
silent change on either side reddens `m8_anchors`. The registry governs, and this
plan's closed world is the ledger's three plus the two exit clauses: `exit:gates`
("eight decidable checks, each with a committed refusal" — the eight trust gates
`g0`…`g7` of §8.1, each a `Decidable`, each with its named refusal and its committed
red case), and `exit:bijections` ("caps/conversions bijections re-derived mechanically"
— the §8.2 capability-list/cap-section bijection of OBS-043's subject and the §8.11
shell-path/registry closure of OBS-044's subject, both M1's own V1 rows, re-derived
here as theorems without moving the rows, F-M8-3's record). This plan makes each
commitment a micro-goal with (a) a committed falsifier input, (b) a committed,
deterministic green predicate, and (c) a machine-resolvable locator for both, recorded
in the committed register `evidence/plan/m8-microgoals.tsv`. "Machine-validated plan"
is decidable: `m8planlint` exit 0 with every micro-goal's state matching its live
predicate observation, every corpus falsifier refused under its pinned law, and the
register/plan/ledger cross-checks below.

## 1. What "machine-validated" means for this document

The register is one row per micro-goal, eight columns: `id`, `red`, `green`,
`discharges`, `test`, `artifact`, `state`, `note`. Locators are closed
vocabularies:

- `red` is one of `corpus:<path>` (a committed falsifier input in
  `evidence/plan/m8-corpus/` that the goal's checker must refuse),
  `goal-red:<MG-id>` (the goal's own green predicate, observed failing now by
  `tools/m8goals.py`), `mutation-m8:<m8planlint rule>` (a committed mutation of
  this plan's own gate set), or `mutation-goal:<id>` (a committed falsifier of
  an already-green goal, from `tools/m8goal_mutations.py`).
- `green` is one of `goal-green:<MG-id>` (the goal's predicate, observed
  passing), `rule-m8:<rule>`, `rule-plan:<rule>`, `rule-m2:<rule>`,
  `rule-m3:<rule>`, `rule-m4:<rule>`, `rule-m5:<rule>`, `rule-m6:<rule>`,
  `rule-m7:<rule>`, `tool:<path>` or `evidence:<path>` (a committed file
  hash-pinned by `evidence/plan/m8-manifest.txt`).
- `discharges` is a subset of M8's own commitments: the three OBS rows above
  and the two exit clauses of M8's exit gate, in its own order —
  `exit:gates` ("eight decidable checks, each with a committed refusal"),
  `exit:bijections` ("caps/conversions bijections re-derived mechanically").
- `state` is `red` or `green` and is a *live claim*, not a record: the gate
  refuses any row whose state disagrees with what `tools/m8goals.py` observes
  now.

**The mirror tier.** Every gate, slot and initializer fact M8 mechanizes is
finite and already pinned by the spec's own sentences (`loomlint`'s touchpoint
rows gate the spec document; §2.7 states slot fill — the signature is the key,
the fill bound at level `E`, an unfilled slot a link-time error that names the
slot, a filler stage-0-only, a fill change changing only its own cache key;
§6.15 states the initializer law — runs once before `main`, may not `emit`,
epoch `process`, a failing initializer aborts start and the abort names it;
§8.1 states the eight gates and their four fields, closed at `g0`…`g7`, no
ninth gate; §8.2 states the capabilities bijection and the two-totals law;
§8.11 states the named conversions and the registry closure; §6.15 and §3.1
both state that `Send`/`Sync` and runtime injection add no gate). This plan
commits those facts once more as a machine-readable model,
`evidence/plan/m8-model.tsv`, verified against the spec by `tools/m8model.py`
(the slot laws, the initializer laws, the gate laws including the closure at
eight and the Send/Sync non-gate, the caps laws including the two-totals law,
the conversions laws, and the bijection re-derivations against the committed
registry and the spec's own tables), and commits one falsifier input per
discharged OBS row in `evidence/plan/m8-corpus/`. The mirror is *not* the
normative artifact — the Lean definitions are, at V3, the level D-59 assigns —
but it is what makes the red side of every goal observable today: each corpus
mutant is refused now by the mirror checker, and the same input must be
refused after implementation by the Lean decider, as a committed red case
(`loomcore/RedM8.lean`). Each refusal is **law-pinned**: every corpus input
names the single law it violates (`signature-is-key`,
`initializer-no-emit`, `gates-closed-at-eight`), the corpus run refuses the
input only if the findings name that law, and the independent check re-derives
the pinning — a mutant refused for the wrong reason, or accepted, is a refused
corpus run. The law vocabulary itself is pinned (the F-M6-5 repair, inherited
from birth): every law the mirror's expectation map carries is named in this
document, so a silent rename on either side reddens `m8_anchors` surgically,
and the independent check re-derives the pin from its own constants. The
mirror-to-Lean agreement itself is a committed predicate:
`loomcore/DumpM8.lean` must print, byte-for-byte, the canonical rendering
`tools/m8model.py --dump` prints — the round-trip discipline of D-61, applied
to definitions instead of parses. The mirror also pins the ledger's M8
artifact rows (the three rows must point at exactly `Gates.lean` and
`Init.lean`), the F-M8-1, F-M8-2, F-M8-3 and F-M8-4 pins below, and — because
the exit cell's second clause is observable today — re-derives the two
bijections mechanically itself: the §8.2 list against the §8.3–§8.10 cap
sections and the gates, and the shell paths against the nine rows of the
committed registry `evidence/conversions.tsv`.

## 2. The red-to-green protocol (TDD)

Per goal, the protocol is fixed and the gate enforces its shape:

1. **Red, committed now.** The goal's falsifier input is committed in
   `evidence/plan/m8-corpus/` and refused by the mirror checker now; the goal's
   green predicate is committed in `tools/m8goals.py` and observed failing now
   (`goal-red:<MG-id>`, recorded in `evidence/plan/m8-goals.txt`).
2. **Green, implemented later.** When the implementation lands, the row's
   `state` flips to `green`, its `red` cell drops `goal-red:` and gains the
   locator of a committed falsifier mutation in `tools/m8goal_mutations.py`
   (a corruption of the goal's own artifact that must redden exactly that
   goal's predicate), and its `green` cell gains `goal-green:<MG-id>`. A green
   row without its committed falsifier is a refused plan: red-before-green
   holds evergreen, exactly as the 1.0 discipline demands a gate that can
   always be observed red.
3. **Witness, live on every run.** `tools/m8goals.py` runs every predicate and
   `m8planlint`'s `m8_witness` rule compares the live observation with the
   register's `state` column, in both directions, and re-derives the committed
   `evidence/plan/m8-goals.txt` byte-for-byte.

A goal whose red cannot be reproduced by a committed corpus input, mutation or
predicate is not accepted, exactly as D-51 refused a discipline that could not
name its falsifier.

**The protocol is rehearsed, not merely described.** `tools/m8drill.py` builds
the whole transition on copied roots — a synthetic `loomcore/` (a `Gates.lean`
and an `Init.lean` that satisfy MG-004's artifact-office predicate without a
Lean toolchain, because that predicate's office is artifact presence, the
gate-check-relation shape, the axiom register and the decidable-instance
shape, all Python-checkable), the register flip, the falsifier entry, the
evidence regeneration — and observes the gate set accept it, all six rules
green (`d01-correct-flip`). It then builds each of the nine deviations the
protocol forbids — a green without its falsifier, a green still carrying
`goal-red:`, a red with a premature falsifier, a red without its TDD red, a
green without its `goal-green:` claim, a stale goal-evidence file, a silent
green (register green, live red), a tampered goal-evidence file, and a
tampered corpus-evidence file on a root whose manifest was regenerated, where
the live hash check cannot mask the vacancy — and observes the gate refuse
every one, the witness rule reddening in each case. The drill is deterministic,
its record is committed (`evidence/plan/m8-drill.txt`, `drills=10 pass=10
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

Per D-58 and the 1.1 plan's layering, M8 builds on M2's pinned scaffold
(`loomcore/lean-toolchain`, `lakefile.toml`, `Loom.lean`), M3's Core syntax
and statics (the `Decidable` instances are M3's discipline, extended here to
the gate checks), M4's evaluator, M5's elaboration, M6's executable
typechecker and `Send`/`Sync`, and M7's handler and region semantics. The
closed M2 through M7 sets' artifacts are their own offices, hash-pinned by
their manifests at their exits. M8 adds only *new* files: the M8 dump is
`DumpM8.lean`, the M8 red cases live in `RedM8.lean` (as `red_case_m8_obs_*`),
and the M8 falsifiers in `FalsifiersM8.lean`. The M8 artifact layout is
therefore fixed by this plan:

| Path | Holds |
|---|---|
| `loomcore/Gates.lean` | the gates office: the eight trust gates `g0`…`g7` as `Decidable` checks (`gate_check` lives here and nowhere else), each with its named refusal; `theorem gates_refuse_their_named_object` (OBS-042: each gate refuses its named object and the refusal message names it — the option, the unresolved symbol, the environment fact, the field, the address form, the record, the message, the signal); `theorem gates_closed_at_eight` (the identifiers are closed at `g0`…`g7`, a ninth gate does not exist) and `theorem send_sync_is_not_a_gate` (the two classes add no gate, D-50/D-15); the slot-fill theorems of OBS-015 — `theorem signature_is_the_key` (the key of a filled slot is the signature and never the fill, two fills of one signature one key and a defect), `theorem slot_fill_binds_at_level_E` (resolution at `B`, the fill bound at `E`, an unfilled slot a link-time error that names the slot), `theorem filler_downward_dependence` (stage-0 values only, an emitted filler in the deterministic dataflow order of stage-0 evaluation), `theorem fill_change_changes_own_cache_key` (D-21 and D-14 composed); and the bijection theorems of `exit:bijections` — `theorem caps_bijection_rederived` (OBS-043's subject), `theorem shell_paths_registered` (OBS-044's subject), `theorem caps_cross_exactly_one_gate` (each capability crosses exactly one gate, and the two totals are checked by two rules and never by one, D-53) |
| `loomcore/Init.lean` | the initializer office (OBS-040): `theorem initializer_runs_once_before_main`, `theorem initializer_may_not_emit` (the refusal: emission is a stage-0 effect and the start step is stage 1), `theorem failing_initializer_aborts_named` (a failing initializer aborts start before `main` and the abort names the initializer) |
| `loomcore/DumpM8.lean` | prints the canonical rendering of `evidence/plan/m8-model.tsv`, byte-identical to `tools/m8model.py --dump` |
| `loomcore/RedM8.lean` | one red case per M8 corpus input — `red_case_m8_obs_015`, `_040`, `_042` — each a committed application of the matching `Decidable` to the corpus input, proved to decide `false` |
| `loomcore/FalsifiersM8.lean` | the theorem falsifiers: the negations of `gates_refuse_their_named_object` (at a gate whose refusal message names nothing), `gates_closed_at_eight` (at a ninth gate `g8`), `send_sync_is_not_a_gate` (at a `Send`/`Sync` gate `g8`), `signature_is_the_key` (at a checker keyed on the fill, and at two fills of one slot accepted as two keys), `slot_fill_binds_at_level_E` (at a fill bound below `E`, and at an unfilled slot reported as a type error at level `B`), `filler_downward_dependence` (at a filler reading a stage-1 value), `fill_change_changes_own_cache_key` (at a fill change rebuilding a use), `initializer_runs_once_before_main` (at a twice-run initializer), `initializer_may_not_emit` (at an initializer that declares `emit`), `failing_initializer_aborts_named` (at an abort that names no initializer), `caps_bijection_rederived` (at a capability in the list with no cap section, and at a cap section with no list row), `shell_paths_registered` (at a shell path the registry does not carry), and `caps_cross_exactly_one_gate` (at a capability naming two gates), elaborated so the file builds only because the theorems refute them |

The named theorem and red-case identifiers above are load-bearing: the
micro-goal predicates match them literally, so a renamed theorem is a red
gate, not a refactor. The one-gates law is part of the layout: the gate check
relation lives only in `Gates.lean` (MG-004's predicate refuses a second
`gate_check` anywhere in `loomcore/`), and MG-004's predicate runs the axiom
gate over `loomcore/` so the gates and initializer files declare no
unregistered parameter (D-62).

## 4. Findings, recorded in this delivery

The audit that hardened this plan probed the closed surface the way the M3
through M7 audits did (duplicated paragraphs, retired playbook pointers,
unresolved decision cites, ledger/plan divergences): §2.7, §3.1, §6.15, §8.1,
§8.2 and §8.11 are clean — every `[D-n]` they cite resolves in the log, no
paragraph is duplicated, no retired playbook pointer survives. It found four
real facts to record, all repairs declined:

- **F-M8-1 (the Init.lean attribution gap, real; recorded, repair declined).**
  OBS-040's ledger row names `loomcore/Init.lean` as its artifact, but the
  1.1 plan's layer-8 sentence names four files — `IntLaw.lean`,
  `SendSync.lean`, `Gates.lean`, `Runtime.lean` — and `Init.lean` is not one
  of them; the parenthetical "(OBS-042, 015, 040)" assigns the initializer
  obligation to the layer without naming its office. The ledger is the
  registry of record (D-60): reassigning OBS-040 to a layer-named file would
  modify the closed ledger, which no milestone plan may do, and the ledger's
  `Init.lean` is the more honest artifact anyway — the initializer law is not
  a trust gate and does not belong in `Gates.lean`. **The pin:** the mirror
  verifies both sides — the layer-8 sentence is present and unchanged (the
  record), and OBS-040's row is exactly (M8, `loomcore/Init.lean`) — so a
  silent edit of the plan's layer list or of the ledger row reddens the
  mirror; the model's `boundary init-office` cell pins the record's words.
- **F-M8-2 (the §6.15 cross-milestone section, real; recorded, repair
  declined).** §6.15 is one section carrying two milestones' subjects: its
  first paragraph (`Send`/`Sync`, OBS-039) is M6's, discharged in
  `loomcore/SendSync.lean`, and its second paragraph (the initializer law,
  OBS-040) is M8's, discharged in `loomcore/Init.lean`. Neither paragraph
  may claim the other's milestone, and the section's own first sentence
  states the law that ties the two milestones' claims together here: the two
  classes are ordinary dictionaries and *not trust gates*, and no gate is
  added for them — which is part of M8's own closure claim (`gates_closed_at_eight`).
  **The pin:** the mirror verifies OBS-039's row is (M6,
  `loomcore/SendSync.lean`) and OBS-040's row is (M8, `loomcore/Init.lean`),
  the §6.15 "ordinary dictionaries and not trust gates" sentence, and the
  model's `gates send-sync` cell pins the non-gate law the closure theorem
  must match — so a silent reassignment of either row, or an edit of the
  shared sentence, reddens the mirror.
- **F-M8-3 (the exit clause with no OBS row of its own, real; recorded,
  repair declined).** The milestone table's M8 exit cell demands
  "caps/conversions bijections re-derived mechanically", but the ledger rows
  for those bijections — OBS-043 (the caps rule) and OBS-044 (the conversions
  rule) — are M1's rows, at V1, discharged and closed at M1. M8's exit
  clause therefore names a commitment no M8 ledger row carries: the
  re-derivation is *additive evidence* over M1's closed rows, M8 claims no
  credit for the rows themselves, and their level and milestone do not move.
  **The pin:** the mirror verifies OBS-043/044's rows stay exactly (V1, M1,
  `tools/loomlint.py rule caps` / `rule conversions`) and the M8 exit cell's
  bijection clause verbatim — both sides of the record — and the model's
  `boundary bijections-owner` cell pins the ownership; the theorems of
  MG-012/013/014 are the re-derivation, and the ledger's rows are M1's
  forever.
- **F-M8-4 (the OBS-015 office, real; recorded, repair declined).** OBS-015's
  subject is §2.7 slot fill, but its ledger artifact is `loomcore/Gates.lean`
  — the same file as OBS-042's eight trust gates. A reader expecting a
  `Slots.lean` has no ledger row to point at. The assignment is the ledger's
  own, and it is coherent: the fill binds at level `E`, the level whose
  content §1.2 names "slot fill, symbol resolution, whole-program coherence",
  and the level `E` image boundary is gate g1's own subject — so the
  slot-fill theorems live in the gates office. The ratified plan is closed:
  reassigning the row would modify the closed ledger. **The pin:** the
  mirror verifies OBS-015's row is exactly (M8, `loomcore/Gates.lean`) and
  §1.2's level-`E` sentence, and the model's `boundary slot-fill-office`
  cell pins the operative reading the theorems must match.
- **F-M8-5 (the M7 exit gate, hardened from birth).** The exit audit's M7
  gate demands M7's committed register (`evidence/plan/m7-microgoals.tsv`)
  exists, is well-formed, and is all green, *and* that M7's goal runner
  observes green — the F-M7-4/F-M7-6 repair, inherited and extended to M7,
  with its committed red arms (a stub runner with no register; a register
  with a red row; a fabricated one-row register; a runner that declares no
  predicates; a register/runner disagreement) and its positive control (a
  stub with a well-formed all-green register passes), so the total
  dependency order is enforced by a state check, never a presence check. A
  delivered M7's manifest is verified live, entry by entry, whatever its
  length — the F-M6-6 repair, likewise inherited.

The inherited hardenings are built into this set from birth, each with its
committed red arm: the F-M4-3 repair (committed-evidence reads hoisted above
the first fresh run), the F-M4-4 repair (refusal reasons re-derived by the
independent check), the F-M6-5 repair (the law vocabulary pinned to this
document's own words), the F-M6-6 repair (entry-by-entry manifest
verification), the F-M7-5 repair (the §5-table discharge pin), the F-M7-6
repair (the predecessor's shape-and-predicate-set demand), the F-M7-7 repair
(the two-sided model closure) and the F-M7-8 repair (pinned `PYTHONHASHSEED`
independence). The extension audit this delivery ran against its own gate
set — adversarial corruptions of the delivered M8 tools, probe by probe —
found three real weaknesses, all repaired here, each repair carrying a
committed red arm and a positive control:

- **F-M8-6 (the bijection re-derivation was one-sided, real; repaired).**
  The mirror's bijection office counted the §8.2 list rows and the cap
  sections, but never refused a *gate column* outside `g0`…`g7` in the list,
  and never compared the list's gate order with the cap section order — a
  corrupted milestone-planning table in which cap 8 crossed `g6` while cap 7
  crossed `g7` would have passed the bijection check green, and the exit
  clause's "re-derived mechanically" claim would have been one-sided exactly
  the way F-M7-7's model closure was. **Repair:** `bijection_findings` now
  demands the list's gates are exactly `g0`…`g7` in order, eight caps, eight
  cap sections `8.3`–`8.10`, and the registry's nine rows — and the probe
  that rewrites the spec's list gates out of order reddens the mirror and
  only the mirror. **Arms:** the out-of-order probe, the missing-cap-section
  probe, the registry-row-count probe, and the independent check re-derives
  the bijection from its own parser.
- **F-M8-7 (the witness's bijection trust was record-shaped, real;
  repaired).** The witness rule read the corpus and model evidence but did
  not itself re-derive the two bijections on the gated root — the exit
  clause's mechanical re-derivation was checked only through the model's
  own run, so a mirror whose bijection office had been weakened (see
  F-M8-6) left the gate green with the exit clause unverified. **Repair:**
  `m8_witness` now runs `m8model --gate` fresh on every gate run, and the
  gate run refuses if the bijection re-derivation, the spec pins, the
  ledger pins or the plan pins fail — the probe that corrupts
  `evidence/conversions.tsv` on a rehearsal root (dropping a row) reddens
  `m8_witness` and only it. **Arms:** the registry-corruption probe, and a
  positive control (the uncorrupted root passes).

- **F-M8-8 (the gate level column was unpinned, real; repaired).** The
  mirror pinned the gate *laws* — closure at eight, the four fields, the
  named-refusal discipline — but no per-gate content of §8.1's table: a
  silent edit of a gate's lattice level (the probe changed `g3`'s level
  `B` to `C` in the spec's own table) passed the mirror green, and the
  level column would have flowed into the Lean implementation unchecked
  against the model. **Repair:** the model's `gates levels` cell now
  carries the committed per-gate map (`g0-A g1-E g2-A g3-B g4-A g5-C
  g6-C g7-E`), rendered in the dump line, and the mirror's bijection
  office re-derives the level column from §8.1's own rows and refuses
  any disagreement with the committed map, two-sided. **Arms:** the
  `g3`-level probe reddens the mirror (observed), the eight-rows demand,
  and the independent check re-derives the map from its own parser.

- **F-M8-9 (comment-shaped stubs satisfied the declaration checks, real;
  repaired).** The goal predicates matched theorem and red-case *names* as
  substrings, so a `-- theorem signature_is_the_key` comment satisfied the
  presence check: once the pinned Lean toolchain arrives, a well-building
  `Gates.lean` carrying the committed names in comments could turn theorem
  goals green with no theorem stated. **Repair:** every theorem and
  red-case predicate is line-anchored now (`_declared`: the needle must
  appear as `kind name` at a declaration position), and the one-gates-law's
  spread scan reads only non-comment lines — in both directions: a comment
  is not a theorem, and a doc comment mentioning `gate_check` in a sibling
  file is prose, not a second semantics (a false refusal of a legitimate
  implementation is the same weakness read from the other side). **Arms:**
  the comment-stub probe (refused), the real-theorem-line probe (accepted),
  the comment-mention probe (no false refusal), and the real-second-relation
  probe (refused).
- **F-M8-10 (the conversions re-derivation was one-sided on the shell
  cells, real; repaired).** The mirror counted the registry's nine rows and
  checked the registry against the model, but never compared the registry
  against the spec's *own shell cells* — the probe renamed `socket` to
  `socketx` in `evidence/conversions.tsv` and the whole M8 gate stayed
  green, although §8.11's closure claim was violated on its face. **Repair:**
  the bijection office parses the shell cells with loomlint's own cell
  syntax (per table cell, `<epoch> shell(owner=<owner>, cap=<path>)`) and
  refuses any shell path the registry does not carry; the witness re-runs
  the mirror on every gate run, so the exit clause's "re-derived
  mechanically" is two-sided on the registry itself. **Arms:** the
  registry-rename probe reddens the mirror and the witness; the
  independent check re-derives the closure from its own parser.
- **F-M8-11 (the capabilities list's name column was unpinned, real;
  repaired).** The bijection office counted list rows and cap sections and
  checked the gates in order, but never compared a list row's *capability
  name* with its cap section's own title — the probe renamed row 5
  "addresses" to "addressez" in §8.2 with the mirror green, although the
  list's claim ("the list is the set of `cap` sections") was violated by
  name. **Repair:** each §8.2 row's name is pinned against its §8.3–§8.10
  section title, per row, two-sided. **Arms:** the name-drift probe reddens
  the mirror; the independent check re-derives the name agreement from its
  own parser.

The third extension audit's three findings (F-M8-9, F-M8-10, F-M8-11) were
all found by probes run against the delivered set, verified real before they
were recorded, and each repair was observed red on its own exposing probe
before it was trusted green — the same law D-51 fixes for disciplines.

No divergence arises between the ledger and the 1.1 plan's milestone table
for M8 (the three rows agree exactly, in two artifacts), and `m8_anchors`
pins the agreement symmetrically.

## 5. The sixteen micro-goals

| ID | Red (committed, observed now) | Green (predicate, live-checked) | Discharges |
|---|---|---|---|
| `MG-001` | `corpus:…/obs-042-ninth-gate.tsv` refused by the mirror now; `goal-red:MG-001` | `Gates.lean` exists, holds the eight gate checks `g0`…`g7` as `Decidable` instances, and the dump's gates line matches the model; the package builds | `OBS-042` |
| `MG-002` | `goal-red:MG-002` — no theorem exists to check | `theorem gates_refuse_their_named_object` present in `Gates.lean`, and the committed red case `red_case_m8_obs_042` built in `RedM8.lean`; the package builds | `OBS-042`, `exit:gates` |
| `MG-003` | `goal-red:MG-003` | theorems `gates_closed_at_eight` and `send_sync_is_not_a_gate` present in `Gates.lean` — the closure at eight, no ninth gate, and the two classes no gate; the package builds | `OBS-042`, `exit:gates` |
| `MG-004` | `goal-red:MG-004` — `loomcore/` absent, so the artifact office and the axiom gate have no object | the artifact office: `Gates.lean` and `Init.lean` exist, both state a `Decidable`, the one-gates law holds (the gate check relation lives only in `Gates.lean`), and `axiomlint` passes over `loomcore/` | `exit:gates` |
| `MG-005` | `goal-red:MG-005` — no theorem exists to check | `theorem signature_is_the_key` present in `Gates.lean` — the key of a filled slot is the signature and never the fill — and the dump's slot line matches the model; the package builds | `OBS-015` |
| `MG-006` | `corpus:…/obs-015-two-fills.tsv` refused; `goal-red:MG-006` | `theorem slot_fill_binds_at_level_E` present in `Gates.lean` and the committed red case `red_case_m8_obs_015` built — resolution at `B`, the fill bound at `E`, an unfilled slot a link-time error that names the slot, two fills a defect; the package builds | `OBS-015` |
| `MG-007` | `goal-red:MG-007` | `theorem filler_downward_dependence` present in `Gates.lean` — stage-0 values only, an emitted filler in the deterministic dataflow order of stage-0 evaluation; the package builds | `OBS-015` |
| `MG-008` | `goal-red:MG-008` | `theorem fill_change_changes_own_cache_key` present in `Gates.lean` — a fill change changes the fill's cache key and never the key of a use; the package builds | `OBS-015` |
| `MG-009` | `corpus:…/obs-040-emitting-initializer.tsv` refused; `goal-red:MG-009` | `Init.lean` exists with theorems `initializer_runs_once_before_main` and `initializer_may_not_emit`, the committed red case `red_case_m8_obs_040` built, and the dump's init line matches the model; the package builds | `OBS-040` |
| `MG-010` | `goal-red:MG-010` | `theorem failing_initializer_aborts_named` present in `Init.lean` — a failing initializer aborts start before `main` and the abort names the initializer; the package builds | `OBS-040` |
| `MG-011` | `goal-red:MG-011` — no red cases exist to build | `loomcore/RedM8.lean` builds, one `red_case_m8_obs_*` declaration per corpus input (three), matching by name, and `loomcore/FalsifiersM8.lean` builds and refutes the theorem falsifiers at the spec's named falsifiers (a refusal message that names nothing, a ninth gate, a `Send`/`Sync` gate, a fill-keyed checker, two fills as two keys, a fill bound below `E`, an unfilled slot as a type error, a stage-1-reading filler, a rebuilt use, a twice-run initializer, an emitting initializer, an anonymous abort, a listed capability with no cap section, an unregistered shell path, a capability naming two gates) | `OBS-015`, `OBS-040`, `OBS-042` |
| `MG-012` | `goal-red:MG-012` — no theorem exists to check | `theorem caps_bijection_rederived` present in `Gates.lean` — the capability list and the cap sections are a bijection, OBS-043's subject re-derived — and the dump's caps line matches the model; the package builds | `exit:bijections` |
| `MG-013` | `goal-red:MG-013` | `theorem shell_paths_registered` present in `Gates.lean` — every shell capability path crosses a registered named conversion, OBS-044's subject re-derived — and the dump's conversions line matches the model; the package builds | `exit:bijections` |
| `MG-014` | `goal-red:MG-014` | `theorem caps_cross_exactly_one_gate` present in `Gates.lean` — each capability crosses exactly one gate, and the two totals are checked by two rules and never by one (D-53); the package builds | `exit:bijections` |
| `MG-015` | all three corpus inputs refused by the mirror now, plus the committed model corruption `mutation-goal:m8-mg-015-model-cell` | the mirror tier green now: `m8model` verifies the model against the spec's §2.7, §6.15, §8.1, §8.2 and §8.11 sentences, pins F-M8-1, F-M8-2, F-M8-3 and F-M8-4 and the ledger's M8 artifact rows, re-derives the two bijections against the spec's own tables and the committed registry, refuses every corpus mutant under its pinned law, and runs deterministically | `exit:gates` |
| `MG-016` | `goal-red:MG-016` — fifteen goals still red and M7 not yet complete | the exit audit: every other goal green; M7's exit audit green (M8's exit requires M7's, per the 1.1 plan's total dependency order — the audit demands M7's goal runner, its committed register well-formed and all green, and refuses while any of them is absent or red, F-M8-5's hardened gate; M7's manifest verifies entry-by-entry once complete); `planlint` 6/6, `m1planlint` 6/6, `m2planlint` 6/6, `m3planlint` 6/6, `m4planlint` 6/6, `m5planlint`, `m6planlint` and `m7planlint` green, `loomlint` 16/16; all falsifier suites red-observed; all determinism records `fail=0`; all manifests verify | `exit:gates`, `exit:bijections` |

The three corpus mutants are, in corpus order: `obs-015-two-fills.tsv`
(two fills of one slot accepted as two keys, against the signature-is-key
law), `obs-040-emitting-initializer.tsv` (an initializer that may declare
`emit`, against the initializer law), and `obs-042-ninth-gate.tsv` (a ninth
gate `g8`, against the closure at eight).

## 6. The M8-plan's own gates

`tools/m8planlint.py` reads this document, the register, the model, the
corpus, the 1.1 plan, the ledger and the decision log; six rules, each with a
committed mutation that reddens exactly its own rule
(`tools/m8plan_mutations.py`, observed by `tools/m8plan_falsify.py` into
`evidence/plan/m8-falsifiers.txt`):

| Rule | Checks |
|---|---|
| `m8_anchors` | every `OBS-nnn`, `D-n` and `MG-nnn` this document cites resolves (ledger, decision log, register), every exit clause it cites is one of the two; the three discharged OBS ids and the two exit clauses are each named here; every corpus law of the mirror's expectation map is named here (the law pin, F-M6-5 inherited); the ledger's M8 rows and the milestone table's M8 cell agree exactly, and the agreement is pinned (a silent change on either side reddens); the §5 table's discharge cells are pinned to the register, row for row (F-M7-5) |
| `m8_goals` | the register is well-formed: unique contiguous `MG-001…`, eight columns, locator cells match the closed vocabularies, `state` is `red` or `green`, every `test` and `artifact` file resolves |
| `m8_ordering` | every locator resolves, state-blind: corpus reds to committed inputs *and* their `REFUSED` lines in the committed corpus evidence; `mutation-m8` reds to committed mutations *and* their `RED-OBSERVED` lines; `mutation-goal` reds to committed goal falsifiers *and* their red observations; `goal-red`/`goal-green` to predicates in `m8goals.py` *and* their observation lines in `evidence/plan/m8-goals.txt`; every goal carries at least one red and one green |
| `m8_scope` | discharges are closed-world: every token is one of M8's three OBS ids or two exit clauses; every one of the five is discharged; every goal discharges at least one commitment; every file pinned by `evidence/plan/m8-manifest.txt` is reached by some goal's locators, except the plan's own gate-set files, which are pinned but self-gated (validator-last, §7); the plan's own §5 table is pinned to the register, discharge cell for discharge cell, so the commitments the document states and the commitments the register records cannot drift apart (F-M7-5) |
| `m8_witness` | the live audit: **every committed-evidence read is hoisted above the first fresh run (the F-M4-3 discipline this set inherits from birth), so no reproduction comparison can be vacuous in any register state** — a fresh `m8goals.py` run reproduces `evidence/plan/m8-goals.txt` byte-for-byte and every row's `state` matches its live predicate in both directions; the register shape obeys §2's protocol (a red row carries `goal-red:`, a green row carries `goal-green:` and no `goal-red:`); a green goal carries exactly one committed goal falsifier and a red goal none; the committed falsifier record is red-observed for exactly six rule mutations plus every green goal, and every red observation is *surgical* — `locality=EXACT`, the named rule and no other, the falsified goal and no other green goal; a fresh corpus run reproduces `evidence/plan/m8-corpus.txt` with every input `REFUSED` under its pinned law; a fresh `m8model --dump` run reproduces the committed rendering `evidence/plan/m8-dump.txt` byte-for-byte; `m8model` verifies the model against the spec, the F-M8-1/F-M8-2/F-M8-3/F-M8-4 pins, the ledger's M8 artifact rows and the two bijections re-derived against the spec's own tables and the committed registry (F-M8-6/F-M8-7's repair); every file pinned by `evidence/plan/m8-manifest.txt` verifies live, sha256; the committed drill record holds the ten named scenarios in their expected shape and `drills=10 pass=10 fail=0`; and the M1 through M7 plans' committed evidence still holds (manifests verifying, determinism records at `fail=0`, the M2 through M7 falsifier, corpus and drill records reproduced) |
| `m8_mutations` | `tools/m8plan_mutations.py` carries exactly one committed mutation per rule of this gate set, and the falsifier suite observes each red *and* its locality: a mutation that reddens other rules besides its own is a weak falsifier, and the committed evidence says so |

The set carries the rest of the discipline unchanged: the protocol drill
`tools/m8drill.py` (ten scenarios, one green acceptance and nine refusals,
into `evidence/plan/m8-drill.txt`, rehearsing the manifest regeneration the
live hash check demands whenever a pinned file changes); the determinism
harness `tools/m8plan_determinism.py` (three lint runs, two working
directories, the falsifier suite, the goal runner, the corpus run, the dump
run and the drill each run twice and byte-identical; the lint, the goal
runner, the corpus run and the dump additionally run under two pinned
`PYTHONHASHSEED` values and must print byte-identical output, so
hash-order independence is a refused-gate property and not ambient luck,
the seed runs placed after every committed-evidence read — F-M7-8;
committed evidence compared to fresh runs that have not yet overwritten
it, manifest regenerated and verified, into
`evidence/plan/m8-gate-determinism.txt`); the green run
committed in `evidence/plan/m8-gate-all.txt`; the canonical rendering of the
model committed in `evidence/plan/m8-dump.txt` (the `DumpM8.lean` round-trip
target); the pinned files hashed in `evidence/plan/m8-manifest.txt` —
growing at M8 exit to pin the five `loomcore/` files of §3, so the artifact
set this plan fixes cannot drift silently; and
`validation/m8_independent_check.py` re-derives every check from scratch,
importing nothing from `tools/`, including the dump rendering, the refusal
reasons (the F-M4-4 discipline this set inherits from birth), the corpus
counts and the derived falsifier count. This document is therefore subject
to the same discipline it proposes: every rule above was observed red before
it is trusted green, and every micro-goal is observed red now and will be
refused until its predicate passes.

## 7. Honesty register: what this plan does not claim

- **The greens are not witnessed.** No `loomcore/` file exists at delivery,
  M7's own register stands fifteen rows red and M8's two exit clauses are
  *defined and falsified*, not discharged. The register's red states are the
  plan's own claim, and they are the TDD red: committed predicates, failing
  now, each with its falsifier input committed.
- **M8's exit is gated on M7's exit, and M7 is not yet complete.** The
  dependency order of the 1.1 plan is total, and MG-016's predicate refuses
  the audit while M7's goal runner or committed register is absent or any M7
  row is red (F-M8-5's hardened gate) — the total order is enforced by the
  register, not by the gate's record checks. M7's greens cannot be witnessed
  before M6's, and M8's cannot be witnessed before M7's.
- **The mirror is not the artifact.** `tools/m8model.py` refuses every corpus
  mutant today and re-derives the two bijections against the spec's own
  tables, but discharging M8's rows at V2 takes Lean theorems and decidable
  instances. The mirror's office is red observability, the F-M8-1 through
  F-M8-4 pins, the ledger artifact pin, the bijection re-derivation's
  red-side arm, and the round-trip target (`DumpM8.lean`), nothing more.
- **The bijection rows are M1's.** OBS-043 and OBS-044 are M1's V1 rows,
  discharged by `loomlint`'s caps and conversions rules at M1 and closed
  there. M8's exit clause re-derives their subject as theorems
  (MG-012/013/014) and moves nothing: the rows' level, milestone and artifact
  are pinned on both sides (F-M8-3), and M8's re-derivation is additive
  evidence, not a re-assignment.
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
- **The M1–M7 sets are verified through their records.** `m8_witness` checks
  the M1 through M7 evidence files' integrity — manifests verifying,
  determinism records at `fail=0`, the falsifier, corpus and drill records
  reproduced — rather than re-running their full audits on every M8 gate
  run; the M8 exit audit (MG-016) re-runs the parent gate sets in full once,
  at exit. Nothing here re-gates M1's through M7's own deliveries; those
  were their offices and they stay closed.
- **The register validates itself last.** No micro-goal gates `m8planlint`
  itself; this plan's own gates are the plan-of-the-plan, validated by their
  own mutations. A register row for the validator would be circular; the
  falsifier suite is the boundary.
- **The hardening discipline is inherited, and this set's own audit is
  recorded here.** The F-M4-3, F-M4-4, F-M6-5, F-M6-6, F-M7-5, F-M7-6,
  F-M7-7 and F-M7-8 repairs are built into this set from birth, each with its
  committed red arm. The first extension audit probed the closed surface for
  attribution gaps, cross-milestone sections, ownerless exit clauses and
  office assignments before extending it, and found four real facts
  (F-M8-1, F-M8-2, F-M8-3, F-M8-4), all recorded with pins in §4, repairs
  declined with reasons, each pin carrying its committed red arm and
  re-derived from scratch by the independent check. The second extension
  audit probed the delivered gate set itself with adversarial corruptions
  and found three real weaknesses (F-M8-6, F-M8-7, F-M8-8), and the third
  found three more (F-M8-9, F-M8-10, F-M8-11), all repaired in place in §4,
  each with its committed red arm and positive control, and each
  re-derived from scratch by the independent check — a repair that cannot be
  observed red on the corruption that exposed it is not accepted, the same
  law D-51 fixes for disciplines.
- **CI is not a gate of this set.** No claim in this document or its evidence
  depends on a continuous-integration service; the validation surface is the
  committed tools, harnesses and independent check, all of which run
  deterministic and green in a plain checkout.
- **The drill's synthetic loomcore is a rehearsal, not an implementation.**
  MG-004's predicate is the only one a synthetic `loomcore/` can turn green
  without a Lean toolchain (it needs only the two artifacts present, a
  `Decidable` stated, the gate check relation in one file only, and no
  unregistered axiom); the drill therefore proves the register, protocol,
  falsifier and evidence machinery end to end — not the Lean theorems, whose
  green still requires the pinned toolchain and stays red until M8 implements
  them.
- **Theorem statements are pinned by name, not by proof script.** The
  predicates match `gates_refuse_their_named_object`, `gates_closed_at_eight`,
  `send_sync_is_not_a_gate`, `signature_is_the_key`, `slot_fill_binds_at_level_E`,
  `filler_downward_dependence`, `fill_change_changes_own_cache_key`,
  `initializer_runs_once_before_main`, `initializer_may_not_emit`,
  `failing_initializer_aborts_named`, `caps_bijection_rederived`,
  `shell_paths_registered`, `caps_cross_exactly_one_gate` and the
  `red_case_m8_obs_*` names; *how* they are proved is M8's own work, checked
  by `lake build` under the pinned toolchain, and the trust statement of
  D-58's honesty clause — Lean's kernel, no more — is the ceiling of every
  green observation this register will ever record.
- **The OBS-042 rows' level is V2, not V3.** The ledger assigns OBS-015,
  OBS-040 and OBS-042 the level `V2` — corpus-validated decidable checks
  with committed refusals, not kernel-checked proofs. The theorems this plan
  demands are the strongest form a V2 row can carry, but the ledger's level
  is the registry's own wording and stays.

## 8. Summary

M8 is sixteen micro-goals with committed falsifier inputs, committed green
predicates, and a live state column that refuses every lie in both
directions; the three discharged OBS rows and two exit clauses are covered by
the register, closed over the ledger's registry of record (the parent table
agrees exactly, in two artifacts, and the agreement is pinned); the
Init.lean attribution gap, the §6.15 cross-milestone section, the ownerless
bijection clause and the OBS-015 office assignment are recorded as F-M8-1
through F-M8-4, repairs declined, each pinned by the mirror against both
sides of the record it names; the model, the corpus and the mirror checker
make every red observable today, each corpus refusal pinned to the law it
violates, and the two bijections of the exit cell are re-derived mechanically
by the mirror now, against the spec's own tables and the committed registry —
one-sided no longer, after F-M8-6's repair, with the witness re-running the
re-derivation on every gate run after F-M8-7's, the per-gate level column of
§8.1's own table pinned and re-derived after F-M8-8's, the shell cells closed
against the registry after F-M8-10's, the list's name column pinned to its
sections after F-M8-11's, and the declaration checks line-anchored after
F-M8-9's so no comment ever stands in for a theorem; the protocol is rehearsed
end to end by a ten-scenario drill that accepts the one correct transition
and refuses all nine deviations; the exit audit is gated on M7's own exit —
refusing today, because M7's register stands fifteen rows red — keeping the
1.1 plan's total dependency order, and hardened from birth with the
F-M7-4/F-M7-6 state check and its red arms and positive control; and the
whole is held to red-before-green, mutation locality, byte-identical
determinism, a hash-pinned manifest and a from-scratch independent re-check
whose committed-evidence comparisons are proven non-vacuous by design.
The plan is delivered red, by construction: its success condition is that
implementing M8 turns it green, goal by goal, falsifier by falsifier, until
the exit audit runs and the ledger's three rows stand at their levels — and
the eight trust gates, the slot-fill law and the initializer law the 1.1
plan promises become the machine-checked things its §6 words name: eight
decidable checks, each with a committed refusal, and the caps/conversions
bijections re-derived mechanically, with no ninth gate anywhere.
