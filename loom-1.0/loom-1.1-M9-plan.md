# Loom 1.1 — M9 Implementation Plan (Machine-Validated, TDD)

**Status: GATED (red, by construction).** This document decomposes milestone `M9` of
`loom-1.1-plan.md` (Backend + runtime harnesses: LLVM IR emission, image determinism,
atomicity, persistence, assumptions pinned) into sixteen micro-goals, each driven
test-first. Like the M2 through M7 plans, M9 is *not yet implemented*: the backend's
committed harnesses do not exist, `loomcore/Assumptions.lean` does not exist, M8's own
plan and register do not exist (F-M9-1's record), and no M9 harness has observed
anything. This plan is therefore machine-validated **in the red state it demands**:
every micro-goal's green predicate is committed now, deterministic, and observed
failing now; every falsifier input the implementation must refuse is committed now and
refused now by a mirror checker; and the register's `state` column must agree with the
live predicate observation on every gate run, in both directions. Nothing here modifies
the validated 1.0 surface, the ratified 1.1 plan, the closed M1 set, or the M2 through
M7 plans' own gates. The findings the M9 audit found in the closed surface are recorded
in §4 with pins where a pin is possible; the repairs are declined, with reasons, except
where this plan's own gate set is hardened from birth.

**Aim.** `loom-1.1-plan.md` §6 names M9's exit gate in three clauses — "three
independent builds bit-identical, covering LLVM's codegen output", "atomicity red test
observed" and "assumption set (incl. the pinned LLVM/clang toolchain) a committed,
lint-pinned file" — and its discharges in ledger rows. The milestone table's `M9` cell
names five (`OBS-007, 020, 048, 054, 056`); the ledger, which D-60 makes the committed
registry of record, assigns exactly the same five, in five artifacts —
`loomcore/Assumptions.lean` (OBS-007), `tests/image_atomicity.py` (OBS-020),
`tests/image_determinism.py` (OBS-048), `tests/persistence.py` (OBS-054) and
`tests/llvm_codegen_determinism.py` (OBS-056) — all at level `V2`, the level D-59
assigns to an executable checker plus a committed corpus, and the agreement is pinned:
a silent change on either side reddens `m9_anchors`. The registry governs, and this
plan's closed world is the ledger's five plus the three exit clauses:
`exit:threebuilds` (three independent builds bit-identical, covering LLVM's codegen
output), `exit:atomicity` (the atomicity red test observed) and `exit:assumptions` (the
assumption set, including the pinned LLVM/clang toolchain, a committed, lint-pinned
file). This plan makes each commitment a micro-goal with (a) a committed falsifier
input, (b) a committed, deterministic green predicate, and (c) a machine-resolvable
locator for both, recorded in the committed register `evidence/plan/m9-microgoals.tsv`.
"Machine-validated plan" is decidable: `m9planlint` exit 0 with every micro-goal's state
matching its live predicate observation, every corpus falsifier refused under its
pinned law, and the register/plan/ledger cross-checks below.

## 1. What "machine-validated" means for this document

The register is one row per micro-goal, eight columns: `id`, `red`, `green`,
`discharges`, `test`, `artifact`, `state`, `note`. Locators are closed
vocabularies:

- `red` is one of `corpus:<path>` (a committed falsifier input in
  `evidence/plan/m9-corpus/` that the goal's checker must refuse),
  `goal-red:<MG-id>` (the goal's own green predicate, observed failing now by
  `tools/m9goals.py`), `mutation-m9:<m9planlint rule>` (a committed mutation of
  this plan's own gate set), or `mutation-goal:<id>` (a committed falsifier of
  an already-green goal, from `tools/m9goal_mutations.py`).
- `green` is one of `goal-green:<MG-id>` (the goal's predicate, observed
  passing), `rule-m9:<rule>`, `rule-plan:<rule>`, `rule-m2:<rule>`,
  `rule-m3:<rule>`, `rule-m4:<rule>`, `rule-m5:<rule>`, `rule-m6:<rule>`,
  `rule-m7:<rule>`, `tool:<path>` or `evidence:<path>` (a committed file
  hash-pinned by `evidence/plan/m9-manifest.txt`).
- `discharges` is a subset of M9's own commitments: the five OBS rows above
  and the three exit clauses of M9's exit gate, in its own order —
  `exit:threebuilds` ("three independent builds bit-identical, covering
  LLVM's codegen output"), `exit:atomicity` ("atomicity red test observed"),
  `exit:assumptions` ("assumption set (incl. the pinned LLVM/clang toolchain)
  a committed, lint-pinned file").
- `state` is `red` or `green` and is a *live claim*, not a record: the gate
  refuses any row whose state disagrees with what `tools/m9goals.py` observes
  now.

**The mirror tier.** Every assumption, image, atomicity, injection, page, crash and
runtime fact M9's harnesses discharge is finite and already pinned by the spec's own
sentences (`loomlint`'s touchpoint rows gate the spec document; §2.1 states the
assumption set — exactly four assumptions, closed-ended, a fifth requiring an edit of
D-14, a missing one a lint error; §2 states the bit-identical image, §2.2 its evergreen
character and §2.3 Theorem 2.1's conditional form; §3 states the atomic image and §3.1
and §3.2 the injection stage distinction with `g8` rejected; §5.8 states the page, its
pre-allocation and the crash story — a page write that allocates is a defect, the
publish is one step, a half-written page unrepresentable, and no durability claim
without the pre-allocation rule; §7 states the two runtime interfaces, neither of them
the language). This plan commits those facts once more as a machine-readable model,
`evidence/plan/m9-model.tsv`, verified against the spec by `tools/m9model.py` (the
assumption, image, atomicity, injection, builds, LLVM, page, crash and runtime cells,
and the three findings' pins), and commits one falsifier input per discharged OBS row
in `evidence/plan/m9-corpus/`. The mirror is *not* the normative artifact — the
committed harnesses and the Lean definitions are, at V2, the level D-59 assigns — but
it is what makes the red side of every goal observable today: each corpus mutant is
refused now by the mirror checker, and the same input must be refused after
implementation by the owning harness's red arm (or, for OBS-007, by the Lean red case
`loomcore/RedM9.lean`). Each refusal is **law-pinned**: every corpus input names the
single law it violates (`assumption-set-closed-ended`,
`injected-values-are-stage-distinctions`, `same-tuple-same-bytes`,
`page-write-allocates-nothing`, `llvm-codegen-tuple-deterministic`), the corpus run
refuses the input only if the findings name that law, and the independent check
re-derives the pinning — a mutant refused for the wrong reason, or accepted, is a
refused corpus run. The law vocabulary itself is pinned (the F-M6-5 repair, inherited
from birth): every law the mirror's expectation map carries is named in this document,
so a silent rename on either side reddens `m9_anchors` surgically, and the independent
check re-derives the pin from its own constants. The mirror also pins the ledger's M9
artifact rows (the five rows must point at exactly `Assumptions.lean` and the four
committed harnesses), the OBS-008 declined boundary (F-M9-3's record, both sides of
the wording), the axiom register's toolchain row, the 1.1 plan's backend sentences,
and the M8 and M9 exit cells (F-M9-1's pin, both sides of the milestone table).

## 2. The red-to-green protocol (TDD)

Per goal, the protocol is fixed and the gate enforces its shape:

1. **Red, committed now.** The goal's falsifier input is committed in
   `evidence/plan/m9-corpus/` and refused by the mirror checker now; the goal's
   green predicate is committed in `tools/m9goals.py` and observed failing now
   (`goal-red:<MG-id>`, recorded in `evidence/plan/m9-goals.txt`).
2. **Green, implemented later.** When the implementation lands, the row's
   `state` flips to `green`, its `red` cell drops `goal-red:` and gains the
   locator of a committed falsifier mutation in `tools/m9goal_mutations.py`
   (a corruption of the goal's own artifact that must redden exactly that
   goal's predicate), and its `green` cell gains `goal-green:<MG-id>`. A green
   row without its committed falsifier is a refused plan: red-before-green
   holds evergreen, exactly as the 1.0 discipline demands a gate that can
   always be observed red.
3. **Witness, live on every run.** `tools/m9goals.py` runs every predicate and
   `m9planlint`'s `m9_witness` rule compares the live observation with the
   register's `state` column, in both directions, and re-derives the committed
   `evidence/plan/m9-goals.txt` byte-for-byte.

A goal whose red cannot be reproduced by a committed corpus input, mutation or
predicate is not accepted, exactly as D-51 refused a discipline that could not
name its falsifier.

**The protocol is rehearsed, not merely described.** `tools/m9drill.py` builds
the whole transition on copied roots — a synthetic `loomcore/` (an
`Assumptions.lean` that satisfies MG-003's office predicate without a Lean
toolchain, because that predicate's office is artifact presence, the four
assumption names, the toolchain parameter and the axiom register, all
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
committed (`evidence/plan/m9-drill.txt`, `drills=10 pass=10 fail=0`), the
determinism harness re-runs it byte-identically, and the independent check
re-derives its expectations from scratch. The tampered-evidence drill is also
the standing non-vacuity witness for every "committed evidence reproduced"
check in the set: those comparisons read the committed file *before* the
fresh run that would overwrite it, and the drill proves a tampered file
reddens the witness — `d09` for the goal evidence and `d10` for the corpus
evidence, the latter on a root whose manifest was regenerated so the live hash
check cannot mask the vacancy (the F-M4-3 discipline this set inherits from
birth).

**The harness red arms carry their own positive control (F-M9-4's repair, from
birth).** A harness goal's predicate is not satisfied by a red arm that
merely prints the pinned law's words: `tools/m9goals.py` runs each harness's
`--red` arm twice — once refusing the committed corpus input under its pinned
law, in the structured shape the corpus evidence carries, and once against
the committed model as the benign control, which the arm must accept. A stub
that refuses everything, or echoes the law without reading its input, reddens
the predicate and cannot turn a harness goal green; the committed red arm of
that repair is in `tests/test_m9plan.py`.

## 3. The substrate, pinned before it exists

Per D-58, D-64 and the 1.1 plan's layering, M9 builds on M2's pinned scaffold
(`loomcore/lean-toolchain`, `lakefile.toml`, `Loom.lean`) and the closed M2
through M7 sets' artifacts, and it adds the pipeline the 1.1 plan's §5 names:
the backend is *extracted, not verified*, targeting LLVM IR, with the pinned
LLVM/clang toolchain as a registered assumption and LLVM in the trust base at
V2, never leaking past level E into the emitted image (g1's boundary); a
verified backend stays a separate milestone gated on the ledger. The closed M2
through M7 sets' artifacts are their own offices, hash-pinned by their manifests
at their exits. M9 adds only new files. The M9 dump is `DumpM9.lean`, the M9 red
cases live in `RedM9.lean` (as `red_case_m9_obs_*`), and the M9 falsifiers in
`FalsifiersM9.lean`. The M9 artifact layout is therefore fixed by this plan:

| Path | Holds |
|---|---|
| `loomcore/Assumptions.lean` | the assumption office: the four assumptions `S1`..`S4` (same toolchain version, same target, same flags, same path normalization) as a closed set, a `Decidable` closure check, and `assumption_set_closed` — the check that refuses a fifth assumption, because adding one requires editing D-14; the pinned LLVM/clang toolchain parameter `loom_pinned_llvm_toolchain`, registered in `evidence/plan/axioms.tsv` per D-62 and D-64 |
| `tests/image_atomicity.py` | the atomicity harness (OBS-020): the committed red test that an injected value is a stage distinction whose safety is decided by its consumer's compile-time type, that no `g8` exists, and that the main image is never observed partially evaluated; its `--red` arm refuses the `g8` corpus input under the law `injected-values-are-stage-distinctions` and accepts the committed model as the benign control |
| `tests/image_determinism.py` | the image determinism harness (OBS-048): three independent builds of the same source at the same level and target, compared byte-for-byte (sha256) under the fixed assumption tuple; its `--red` arm refuses the flag-drift corpus input under the law `same-tuple-same-bytes` and accepts the benign control |
| `tests/llvm_codegen_determinism.py` | the codegen determinism harness (OBS-056): the same three-build discipline over the pinned LLVM/clang toolchain's codegen output; its `--red` arm refuses the codegen-drift corpus input under the law `llvm-codegen-tuple-deterministic` and accepts the benign control |
| `tests/persistence.py` | the persistence harness (OBS-054): the page's pre-allocation (a page write performs no dynamic allocation), the copy-on-write publish in one step, the crash story (a half-written page unrepresentable, and no durability claim without the pre-allocation rule), drawing its storage from the registered allocator interface `runtime_allocator_interface` of `evidence/plan/axioms.tsv`; its `--red` arm refuses the allocating-write corpus input under the law `page-write-allocates-nothing` and accepts the benign control |
| `loomcore/RedM9.lean` | one red case per M9 corpus input — `red_case_m9_obs_007`, `_020`, `_048`, `_054`, `_056` — each a committed application of the matching `Decidable` to the corpus input, proved to decide `false` |
| `loomcore/FalsifiersM9.lean` | the falsifiers: a fifth assumption grown silently, an injected value read past its consumer's type, a `g8` added, a build whose tuple drifts, a codegen output excluded from the harness, a page write that allocates, a durability claim without pre-allocation — elaborated so the file builds only because the committed definitions refute them |
| `loomcore/DumpM9.lean` | prints the canonical rendering of `evidence/plan/m9-model.tsv`, byte-identical to `tools/m9model.py --dump` |

The named identifiers above are load-bearing: the micro-goal predicates match
them literally, so a renamed check or harness constant is a red gate, not a
refactor. The m9 manifest grows at M9 exit to pin `loomcore/Assumptions.lean`,
the four harnesses, `RedM9.lean`, `FalsifiersM9.lean` and `DumpM9.lean`, so the
artifact set this plan fixes cannot drift silently — the drill rehearses the
manifest regeneration the transition performs whenever a pinned file changes,
and MG-004's predicate refuses a manifest that does not pin the assumption
file. `axiomlint` runs over `loomcore/` in MG-003's predicate, so the
assumption office declares no unregistered parameter (D-62): the pinned
toolchain and the two §7 interfaces are the register's committed three rows,
and a fourth is a red gate.

## 4. Findings, recorded in this delivery

The audit that hardened this plan probed the closed surface the way the M3
through M7 audits did (duplicated paragraphs, retired playbook pointers,
unresolved decision cites, ledger/plan divergences): §2.1, §2.2, §2.3, §3,
§3.1, §3.2, §5.8 and §7 are clean — every `[D-n]` they cite resolves in the
log, no paragraph is duplicated, no retired playbook pointer survives. It
found three real facts to record, all repairs declined, plus the hardening
inherited from birth, one repair made from birth and one residue repaired in
this delivery:

- **F-M9-1 (the predecessor plan is absent, real; recorded, repair declined).**
  The 1.1 plan's dependency order is total — M2 → M3 → M4 → M5 → M6 → M7 → M8
  → M9, with M1 the root — and M9's exit therefore requires M8's. No
  `loom-1.1-M8-plan.md` exists at this delivery: M8's register, its goal
  runner and its exit audit are all absent, and writing them is another plan's
  office, not this one's. **The pin and the gate:** the mirror verifies the
  total-order sentence and the M8 exit cell (eight decidable checks with
  committed refusals, discharging OBS-015, 040, 042) on both sides, so a
  silent edit of either reddens it; MG-016's predicate refuses while M8's
  committed register is absent, malformed or red, with the F-M7-4/F-M7-6
  hardened shape-and-predicate-set demand (unique, MG-shaped, contiguous ids,
  all green, exactly the ids M8's own goal runner declares) — the total order
  is enforced by a state check, never a presence check, and it refuses today,
  exactly as M7's exit audit refused while M6's register stood red. The gate's
  file names follow the set's convention (`evidence/plan/m8-microgoals.tsv`,
  `tools/m8goals.py`); when M8's own plan fixes different names, moving the
  gate's demand is a revision of this plan, not a silent pass.
- **F-M9-2 (OBS-007's level/artifact shape, real; recorded, repair declined).**
  OBS-007 is a `V2` row whose artifact lives in `loomcore/`, where the 1.1
  plan's `plan_levels` rule permits V2 artifacts (tests/ or loomcore/); the
  other four M9 rows are harnesses under `tests/`. The assumption set is
  therefore an executable Lean file checked by the axiom gate and the harness
  tier together, and the ledger is the registry of record (D-60): reassigning
  OBS-007 to a `tests/` harness would modify the closed ledger, which no
  milestone plan may do. **The pin:** the mirror verifies OBS-007's row is
  (V2, M9, `loomcore/Assumptions.lean`) and each harness row is (V2, M9, its
  `tests/` file), so a silent reassignment of any of the five reddens it, and
  the witness's ledger audit refuses a V2 artifact outside both permitted
  roots.
- **F-M9-3 (the OBS-008 wording, real; recorded, repair declined).** The
  ledger's OBS-008 claim reads "Theorem 2.1: level identity is stable under
  reordering", while §2.3's own theorem heading reads "Theorem 2.1 (level
  identity is stable)" — the ledger's wording adds "under reordering", which
  the spec's heading does not carry — and §2.2 says of the same claim that it
  is an evergreen invariant and no agent may report it as proven. The ledger
  is closed: its claim cell is the registry's own wording and stays. OBS-048,
  the harness row that discharges the invariant by evidence, is what D-59's
  V2 vocabulary demands; it is never a proof, and this plan nowhere reports
  the claim proven. **The pin:** the mirror verifies the ledger's OBS-008
  claim verbatim and §2.2's not-proven sentence and §2.3's conditional
  sentence both — both sides of the record, so a silent edit of either
  reddens it — and the model's `image status evergreen-invariant` and
  `image theorem conditional-on-closure` cells pin the operative reading the
  harnesses must match.
- **F-M9-4 (the harness-stub shape, real; repaired from birth).** The first
  shape this plan's own predicates took for the harness goals — a red arm
  whose output merely contained the pinned law's words and the input's name —
  admitted a stub that refuses everything: a harness that prints the law and
  exits 1, without reading its input, turned MG-006, MG-010 and MG-014 green
  on no evidence, the same weakness F-M7-6 found in the exit gate's
  predecessor check. **Repair:** `tools/m9goals.py` runs each harness red arm
  twice — the refusal of the committed input, in the structured shape
  `corpus=<input> REFUSED verdict=FAIL law=<law>`, and the benign control
  against the committed model, which must be accepted — so a stub must
  genuinely distinguish the mutant from the model to turn a harness goal
  green. **Arms:** the committed stub test in `tests/test_m9plan.py` (a stub
  that refuses everything stays red), and the independent check re-derives
  the two-run discipline from its own constants.
- **F-M9-5 (the sibling-count residue, real; repaired in this delivery).**
  The audit found the closed tree red, not green: the M2 implementation's
  transition grew `evidence/plan/m2-manifest.txt` from 28 to 35 entries,
  and the M5, M6 and M7 witnesses still pinned the old count — so
  `m5planlint`, `m6planlint` and `m7planlint` read red on exactly that
  stale-count finding, on any machine, and no gate that verifies its
  predecessors could pass on the true tree. (The M3 and M4 witnesses had
  already been moved to the grown count; `m2planlint`'s and `m3planlint`'s
  red on this delivery's machine is the environment boundary §7 records,
  not residue.) A count pin is transition state, not evidence — the very
  failure mode the F-M6-6 repair named. **Repair, performed here:** the
  three stale counts in the closed witnesses are updated to the grown
  manifest's true count (35), and the three manifests that pin the edited
  witness tools are regenerated — after which `m5planlint`, `m6planlint`
  and `m7planlint` read green again and every sibling manifest verifies
  entry-by-entry. **The hardening:** this plan's witness verifies every
  sibling manifest entry-by-entry and never by hardcoded count (the
  F-M6-6 discipline, applied to every sibling check, so no future
  implementation's manifest growth can redden this gate the way M2's
  reddened the M5..M7 witnesses); the exit audit (MG-016) does the same.
  **Arms:** the entry-by-entry check is live on every gate run, the
  independent check re-derives it from its own parser, and the repair's
  residue is recorded here, in full, because a witness that cannot pass
  on the true tree proves nothing.

The inherited repairs are built in from birth, each with its committed red arm:
the F-M4-3 repair (committed-evidence reads hoisted above the first fresh run,
witnessed by the drill's tampered-evidence scenarios), the F-M4-4 repair
(refusal reasons re-derived by the independent check, law-pinned), the F-M6-3
repair (the exit gate's state check on the predecessor's register, extended to
M8 as F-M9-1's gate), the F-M6-5 repair (the law vocabulary pinned to this
document's own words), the F-M6-6 repair (entry-by-entry manifest verification,
whatever a sibling set's manifest length), the F-M7-5 repair (the §5-table
discharge pin, cell for cell), the F-M7-6 repair (the predecessor's
shape-and-predicate-set demand), the F-M7-7 repair (the two-sided model closure:
an unexpected or duplicated cell reddens the mirror) and the F-M7-8 repair
(pinned `PYTHONHASHSEED` independence for the lint, the goal runner, the corpus
run and the dump, the seed runs placed after every committed-evidence read).

No divergence arises between the ledger and the 1.1 plan's milestone table for
M9 (the five rows agree exactly, in five artifacts), and `m9_anchors` pins the
agreement symmetrically.

## 5. The sixteen micro-goals

| ID | Red (committed, observed now) | Green (predicate, live-checked) | Discharges |
|---|---|---|---|
| `MG-001` | `corpus:…/obs-007-fifth-assumption.tsv` refused by the mirror now; `goal-red:MG-001` | `Assumptions.lean` exists, names the four assumptions `S1`..`S4` with a `Decidable` closure check, and the dump's assumption line matches the model; the package builds | `OBS-007` |
| `MG-002` | `goal-red:MG-002` — no check exists to state | `assumption_set_closed` present in `Assumptions.lean` and the committed red case `red_case_m9_obs_007` built in `RedM9.lean`; the package builds | `OBS-007` |
| `MG-003` | `goal-red:MG-003` — `loomcore/Assumptions.lean` is absent, so the office and the axiom gate have no object | the office and the axiom gate: `Assumptions.lean` names the four assumptions and the pinned toolchain parameter, `axioms.tsv` carries the toolchain row, and `axiomlint` passes over `loomcore/` | `OBS-007`, `exit:assumptions` |
| `MG-004` | `goal-red:MG-004` — the assumption file is absent, so the pin has no object | the committed, lint-pinned file: `Assumptions.lean` exists, the m9 manifest pins it and the model, and every pinned hash verifies live | `exit:assumptions` |
| `MG-005` | `corpus:…/obs-020-trust-gate-g8.tsv` refused; `goal-red:MG-005` | `tests/image_atomicity.py` exists, holds the committed red test (an injected value is a stage distinction, no `g8`), and the dump's atomic and injection lines match the model | `OBS-020` |
| `MG-006` | `goal-red:MG-006` | the atomicity red test observed: the harness's `--red` arm refuses the committed `g8` input under its pinned law and accepts the benign control | `OBS-020`, `exit:atomicity` |
| `MG-007` | `corpus:…/obs-048-flag-drift.tsv` refused; `goal-red:MG-007` | `tests/image_determinism.py` exists, compares three independent builds byte-for-byte under the same assumption tuple, refuses the flag-drift input under its pinned law, and the dump's image and builds lines match the model | `OBS-048` |
| `MG-008` | `corpus:…/obs-056-codegen-drift.tsv` refused; `goal-red:MG-008` | `tests/llvm_codegen_determinism.py` exists, runs the same three-build discipline covering LLVM's codegen output, refuses the codegen-drift input under its pinned law, and the dump's llvm line matches the model | `OBS-056`, `exit:threebuilds` |
| `MG-009` | `corpus:…/obs-054-allocating-write.tsv` refused; `goal-red:MG-009` | `tests/persistence.py` exists, holds the pre-allocation red test and the copy-on-write publish, and the dump's page and crash lines match the model | `OBS-054` |
| `MG-010` | `goal-red:MG-010` | the crash-story red observed: the harness refuses the allocating-write input under its pinned law, accepts the benign control, and refuses the durability-without-pre-allocation falsifier | `OBS-054` |
| `MG-011` | `goal-red:MG-011` — no harness exists to pin | the harness suite shape: each of the four harnesses pins its law, its committed input and the pinned LLVM/clang toolchain parameter | `exit:atomicity`, `exit:threebuilds` |
| `MG-012` | `goal-red:MG-012` — no red cases exist to build | `loomcore/RedM9.lean` builds, one `red_case_m9_obs_*` declaration per corpus input (five), matching by name, and `loomcore/FalsifiersM9.lean` builds and refutes the falsifiers | `OBS-007`, `OBS-020`, `OBS-048`, `OBS-054`, `OBS-056` |
| `MG-013` | `goal-red:MG-013` | the runtime parameters: the persistence harness draws its storage from the registered allocator interface, the axiom register carries the toolchain and the two interfaces, and the dump's runtime line matches the model | `exit:assumptions` |
| `MG-014` | all five corpus inputs refused by the mirror now, plus `goal-red:MG-014` | the harness red corpus: every corpus input refused by its owning harness's red arm, the fifth by the Lean red case, each refusal law-pinned with its benign control | `OBS-007`, `OBS-020`, `OBS-048`, `OBS-054`, `OBS-056` |
| `MG-015` | all five corpus inputs refused by the mirror now, plus the committed model corruption `mutation-goal:m9-mg-015-model-cell` | the mirror tier green now: `m9model` verifies the model against the spec's §2, §2.1, §2.2, §2.3, §3, §3.1, §3.2, §5.8 and §7 sentences, pins F-M9-1, F-M9-2 and F-M9-3 and the ledger's M9 artifact rows, refuses every corpus mutant under its pinned law and every cell outside the committed set, and runs deterministically | `exit:assumptions`, `exit:atomicity`, `exit:threebuilds` |
| `MG-016` | `goal-red:MG-016` — fifteen goals still red and M8 not yet complete | the exit audit: every other goal green; M8's exit audit green (M9's exit requires M8's, per the 1.1 plan's total dependency order — the audit demands M8's goal runner, its committed register well-formed and all green, and refuses while any of them is absent or red, F-M9-1's hardened gate); `planlint` 6/6, `m1planlint` 6/6, `m2planlint` 6/6, `m3planlint` 6/6, `m4planlint` 6/6, `m5planlint`, `m6planlint` and `m7planlint` green, `loomlint` 16/16; all falsifier suites red-observed; all determinism records `fail=0`; all manifests verify | `exit:assumptions`, `exit:atomicity`, `exit:threebuilds` |

The five corpus mutants are, in corpus order: `obs-007-fifth-assumption.tsv`
(a fifth assumption grown silently, against the closed-ended set),
`obs-020-trust-gate-g8.tsv` (an injected value read as a new trust gate,
where its safety is a stage distinction decided by its consumer's
compile-time type), `obs-048-flag-drift.tsv` (a build whose flags may vary
while the image claim holds), `obs-054-allocating-write.tsv` (a page write
that allocates, against the pre-allocation rule) and
`obs-056-codegen-drift.tsv` (a codegen output excluded from the
determinism harness's scope).

## 6. The M9-plan's own gates

`tools/m9planlint.py` reads this document, the register, the model, the
corpus, the 1.1 plan, the ledger and the decision log; six rules, each with a
committed mutation that reddens exactly its own rule
(`tools/m9plan_mutations.py`, observed by `tools/m9plan_falsify.py` into
`evidence/plan/m9-falsifiers.txt`):

| Rule | Checks |
|---|---|
| `m9_anchors` | every `OBS-nnn`, `D-n` and `MG-nnn` this document cites resolves (ledger, decision log, register), every exit clause it cites is one of the three; the five discharged OBS ids and the three exit clauses are each named here; every corpus law of the mirror's expectation map is named here (the law pin, F-M6-5 inherited); the ledger's M9 rows and the milestone table's M9 cell agree exactly, and the agreement is pinned (a silent change on either side reddens); the §5 table's discharge cells are pinned to the register, row for row (F-M7-5) |
| `m9_goals` | the register is well-formed: unique contiguous `MG-001…`, eight columns, locator cells match the closed vocabularies, `state` is `red` or `green`, every `test` and `artifact` file resolves |
| `m9_ordering` | every locator resolves, state-blind: corpus reds to committed inputs *and* their `REFUSED` lines in the committed corpus evidence; `mutation-m9` reds to committed mutations *and* their `RED-OBSERVED` lines; `mutation-goal` reds to committed goal falsifiers *and* their red observations; `goal-red`/`goal-green` to predicates in `m9goals.py` *and* their observation lines in `evidence/plan/m9-goals.txt`; every goal carries at least one red and one green |
| `m9_scope` | discharges are closed-world: every token is one of M9's five OBS ids or three exit clauses; every one of the eight is discharged; every goal discharges at least one commitment; every file pinned by `evidence/plan/m9-manifest.txt` is reached by some goal's locators, except the plan's own gate-set files, which are pinned but self-gated (validator-last, §7); the plan's own §5 table is pinned to the register, discharge cell for discharge cell, so the commitments the document states and the commitments the register records cannot drift apart (F-M7-5) |
| `m9_witness` | the live audit: **every committed-evidence read is hoisted above the first fresh run (the F-M4-3 discipline this set inherits from birth), so no reproduction comparison can be vacuous in any register state** — a fresh `m9goals.py` run reproduces `evidence/plan/m9-goals.txt` byte-for-byte and every row's `state` matches its live predicate in both directions; the register shape obeys §2's protocol (a red row carries `goal-red:`, a green row carries `goal-green:` and no `goal-red:`); a green goal carries exactly one committed goal falsifier and a red goal none; the committed falsifier record is red-observed for exactly six rule mutations plus every green goal, and every red observation is *surgical* — `locality=EXACT`, the named rule and no other, the falsified goal and no other green goal; a fresh corpus run reproduces `evidence/plan/m9-corpus.txt` with every input `REFUSED` under its pinned law; a fresh `m9model --dump` run reproduces the committed rendering `evidence/plan/m9-dump.txt` byte-for-byte; `m9model` verifies the model against the spec, the F-M9-1/F-M9-2/F-M9-3 pins and the ledger's M9 artifact rows; every file pinned by `evidence/plan/m9-manifest.txt` verifies live, sha256; the committed drill record holds the ten named scenarios in their expected shape and `drills=10 pass=10 fail=0`; and the M1 through M7 plans' committed evidence still holds (manifests verifying, determinism records at `fail=0`, the M2 through M7 falsifier, corpus and drill records reproduced) |
| `m9_mutations` | `tools/m9plan_mutations.py` carries exactly one committed mutation per rule of this gate set, and the falsifier suite observes each red *and* its locality: a mutation that reddens other rules besides its own is a weak falsifier, and the committed evidence says so |

The set carries the rest of the discipline unchanged: the protocol drill
`tools/m9drill.py` (ten scenarios, one green acceptance and nine refusals,
into `evidence/plan/m9-drill.txt`, rehearsing the manifest regeneration the
live hash check demands whenever a pinned file changes); the determinism
harness `tools/m9plan_determinism.py` (three lint runs, two working
directories, the falsifier suite, the goal runner, the corpus run, the dump
run and the drill each run twice and byte-identical; the lint, the goal
runner, the corpus run and the dump additionally run under two pinned
`PYTHONHASHSEED` values and must print byte-identical output, so
hash-order independence is a refused-gate property and not ambient luck,
the seed runs placed after every committed-evidence read — F-M7-8;
committed evidence compared to fresh runs that have not yet overwritten
it, manifest regenerated and verified, into
`evidence/plan/m9-gate-determinism.txt`); the green run
committed in `evidence/plan/m9-gate-all.txt`; the canonical rendering of the
model committed in `evidence/plan/m9-dump.txt` (the `DumpM9.lean` round-trip
target); the pinned files hashed in `evidence/plan/m9-manifest.txt` —
growing at M9 exit to pin the `loomcore/` files and the four harnesses of
§3, so the artifact set this plan fixes cannot drift silently; and
`validation/m9_independent_check.py` re-derives every check from scratch,
importing nothing from `tools/`, including the dump rendering, the refusal
reasons (the F-M4-4 discipline this set inherits from birth), the corpus
counts and the derived falsifier count. This document is therefore subject
to the same discipline it proposes: every rule above was observed red before
it is trusted green, and every micro-goal is observed red now and will be
refused until its predicate passes.

## 7. Honesty register: what this plan does not claim

- **The greens are not witnessed.** No harness exists at delivery, the
  assumption office does not exist, M8's own plan and register do not exist,
  and M9's three exit clauses are *defined and falsified*, not discharged.
  The register's red states are the plan's own claim, and they are the TDD
  red: committed predicates, failing now, each with its falsifier input
  committed.
- **M9's exit is gated on M8's exit, and M8's plan does not exist.** The
  dependency order of the 1.1 plan is total, and MG-016's predicate refuses
  the audit while M8's goal runner or committed register is absent or any M8
  row is red (F-M9-1's gate, the F-M7-4/F-M7-6 state check extended to M8) —
  the total order is enforced by the register, not by the gate's record
  checks. M8's greens cannot be witnessed before M7's implementation, and
  M9's cannot be witnessed before M8's.
- **OBS-048 is discharged by evidence, never by proof.** §2.2 says it itself:
  the bit-identical-image claim is an evergreen invariant, no agent may
  report it proven, and OBS-008 is the ledger's DECLINED row that records
  that boundary. The three-build harness is V2 evidence, the strongest
  discharge D-59's vocabulary offers this claim, and Theorem 2.1's
  conditional form is quoted, not proved, by this plan.
- **The backend is extracted, not verified.** D-64 places the pinned
  LLVM/clang toolchain in the trust base at V2 and forbids it to leak past
  level E into the emitted image (g1's boundary); a verified backend is a
  separate milestone gated on the ledger, and nothing here promises it. The
  harnesses test the toolchain's observable output, not its correctness.
- **The mirror is not the artifact.** `tools/m9model.py` refuses every corpus
  mutant today, but discharging M9's rows at V2 takes the committed harnesses
  and their red arms. The mirror's office is red observability, the F-M9-1,
  F-M9-2 and F-M9-3 pins, the ledger artifact pin, and the round-trip target
  (`DumpM9.lean`), nothing more.
- **Green witnessing is environment-bound.** The Lean goals (MG-001, MG-002,
  MG-003's file, MG-012, MG-014's fifth arm) require the pinned Lean toolchain
  on the observing machine, and the harness goals require the pinned
  LLVM/clang toolchain at implementation time. In a Lean-less environment the
  true live state of every Lean goal is red, and the gate reports exactly
  that; a green register row in a Lean-less environment is a refused plan,
  not a passed one.
- **The axiom gate's M9 office is vacuously partial today.** `loomcore/`
  holds M2's delivered scaffold and no `Assumptions.lean`; what is witnessed
  now is the register's rows, the office shape in MG-003's predicate, and
  the drill's synthetic `loomcore` refusal arm. The gate's M9 object appears
  with the assumption office itself.
- **The M1–M7 sets are verified through their records.** `m9_witness` checks
  the M1 through M7 evidence files' integrity — manifests verifying,
  determinism records at `fail=0`, the falsifier, corpus and drill records
  reproduced — rather than re-running their full audits on every M9 gate
  run; the M9 exit audit (MG-016) re-runs the parent gate sets in full once,
  at exit. Nothing here re-gates M1's through M7's own deliveries; those
  were their offices and they stay closed.
- **The register validates itself last.** No micro-goal gates `m9planlint`
  itself; this plan's own gates are the plan-of-the-plan, validated by their
  own mutations. A register row for the validator would be circular; the
  falsifier suite is the boundary.
- **The hardening discipline is inherited, and this set's own audit is
  recorded here.** The F-M4-3, F-M4-4, F-M6-3, F-M6-5, F-M6-6, F-M7-5,
  F-M7-6, F-M7-7 and F-M7-8 repairs are built into this set from birth, each
  with its committed red arm. The extension audit probed the closed surface
  (the ledger's M9 rows, the OBS-008 boundary, the milestone table's M8 and
  M9 cells, the axiom register, the backend paragraph) and found three real
  facts (F-M9-1, F-M9-2, F-M9-3), all recorded with pins in §4, repairs
  declined with reasons, each pin carrying its committed red arm and
  re-derived from scratch by the independent check. It also probed this
  plan's own first gate shape and found one real weakness (F-M9-4, the
  harness stub that refuses everything), repaired from birth with its
  committed red arm and positive control — a repair that cannot be observed
  red on the corruption that exposed it is not accepted, the same law D-51
  fixes for disciplines. And it found the closed tree itself carrying the
  M2 implementation's unregenerated residue (F-M9-5), repaired in this
  delivery with the transition's own rehearsed steps, because a gate set
  that verifies its predecessors must pass on the true tree or say exactly
  why it cannot.
- **CI is not a gate of this set.** No claim in this document or its evidence
  depends on a continuous-integration service; the validation surface is the
  committed tools, harnesses and independent check, all of which run
  deterministic and green in a plain checkout.
- **The drill's synthetic loomcore is a rehearsal, not an implementation.**
  MG-003's predicate is the only one a synthetic `loomcore/` can turn green
  without a Lean toolchain (it needs only the assumption file present, the
  four names, the toolchain parameter and no unregistered axiom); the drill
  therefore proves the register, protocol, falsifier and evidence machinery
  end to end — not the Lean definitions or the harnesses, whose green still
  requires the pinned toolchains and stays red until M9 implements them.
- **The exit cells govern, the paragraph describes.** Where the 1.1 plan's
  prose and its milestone table's M9 cell would diverge in emphasis, the
  ledger and the exit cell govern the closed world, and the mirror pins both
  sides of each record it names — the same law F-M7-1 fixed for M7's
  attribution split.
- **The M2 and M3 sets' committed evidence is machine-bound, and it is not
  recommitment material here.** M2's register is all green and its goal
  evidence was committed on a machine with the pinned Lean toolchain; M3's
  committed goal evidence was last regenerated on that same machine, and one
  of its detail strings records a lake-present observation. On a Lean-less
  machine a fresh run of either set's goal runner observes different red
  details ("lake build failed"), so `m2planlint` reads red on exactly its
  two boundary findings, `m3planlint` reads red on exactly its one
  goal-evidence boundary finding, and running their gates rewrites their
  goal evidence with the machine's own observations. This plan's witness verifies the
  M1..M7 sets through their committed records and never by running their
  goal runners; the independent check runs every parent gate and demands
  green — `m2planlint` and `m3planlint` on a copy of the tree, so the run
  that cannot reproduce their evidence also cannot dirty it — and for
  those two accepts red *only* on that recorded boundary — anything else
  is a real defect. This delivery does
  not recommit M2's or M3's goal evidence; the committed bytes from the
  closed transitions stay.
- **The scheduler is nobody's harness here.** The persistence harness draws
  its storage from the registered allocator interface; the scheduler is
  registered as a parameter (D-62) and exercised by the runtime suite at
  implementation time, not modeled by this plan. OBS-054's row is the
  persistence story, and §7's two interfaces are parameters, never
  constructs of the language.

## 8. Summary

M9 is sixteen micro-goals with committed falsifier inputs, committed green
predicates, and a live state column that refuses every lie in both
directions; the five discharged OBS rows and three exit clauses are covered
by the register, closed over the ledger's registry of record (the parent
table agrees exactly, in five artifacts, and the agreement is pinned); the
absent M8 predecessor, the OBS-007 level/artifact shape and the OBS-008
wording are recorded as F-M9-1, F-M9-2 and F-M9-3, repairs declined, each
pinned by the mirror against both sides of the record it names; the
harness-stub weakness the audit found in this plan's own first shape is
repaired from birth with its committed red arm and positive control
(F-M9-4); the M2 implementation's stale sibling counts — the hardcoded
`m2-manifest` pins that reddened the M5..M7 witnesses on the closed tree —
are repaired here with the transition's own rehearsed steps, and this
plan's witness verifies every sibling manifest entry-by-entry, never by
hardcoded count, so no future implementation's growth can redden it the
same way (F-M9-5); the model, the corpus and the mirror checker make every red
observable today, each corpus refusal pinned to the law it violates; the
protocol is rehearsed end to end by a ten-scenario drill that accepts the
one correct transition and refuses all nine deviations; the exit audit is
gated on M8's own exit — refusing today, because M8's plan and register do
not exist — keeping the 1.1 plan's total dependency order, and hardened
from birth with the F-M7-4/F-M7-6 state check and its red arms and positive
control; and the whole is held to red-before-green, mutation locality,
byte-identical determinism, a hash-pinned manifest and a from-scratch
independent re-check whose committed-evidence comparisons are proven
non-vacuous by design, inheriting the F-M4-3, F-M4-4, F-M6-5, F-M6-6,
F-M7-5, F-M7-6, F-M7-7 and F-M7-8 repairs with their committed red arms.
The plan is delivered red, by construction: its success condition is that
implementing M9 turns it green, goal by goal, falsifier by falsifier, until
the exit audit runs and the ledger's five rows stand at their levels — and
the pipeline the 1.1 plan promises becomes the machine-validated thing its
§5 words name: an extracted LLVM IR backend under a pinned toolchain, three
bit-identical independent builds covering its codegen, an atomic image
whose injected values are a stage distinction, a persistence story whose
writes allocate nothing, and an assumption set that cannot grow silently.
