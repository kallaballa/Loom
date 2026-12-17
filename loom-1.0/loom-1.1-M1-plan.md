# Loom 1.1 — M1 Implementation Plan (Machine-Validated, TDD)

**Status: GATED.** This document decomposes milestone `M1` of `loom-1.1-plan.md`
(the obligation ledger, the `planlint` gate set, their falsifier suite,
determinism harness, manifest and independent re-check) into thirteen
micro-goals, each driven test-first, and is itself machine-validated by a
parallel gate set (`tools/m1planlint.py`, six rules) in the same discipline the
1.1 plan's §10 sets for itself: red before green, one committed mutation per
rule each reddening exactly its own rule, byte-identical determinism, a
hash-pinned manifest, and a from-scratch independent re-check. Nothing here
modifies the validated 1.0 surface or the ratified 1.1 plan; it executes `M1`
and audits it.

**Aim.** `loom-1.1-plan.md` §6 names M1's exit gate in five clauses and its
discharges in eight ledger rows. This plan makes each of those thirteen
commitments a micro-goal with (a) a committed red observation that exists
independently of the goal's artifact, (b) a green artifact that is live-checked
now, and (c) a machine-resolvable locator for both, recorded in the committed
register `evidence/plan/m1-microgoals.tsv`. "Machine-validated plan" is
therefore decidable: `m1planlint` exit 0 with every micro-goal's red observed
and its green witnessed, plus the register/plan/ledger cross-checks below.

## 1. What "machine-validated" means for this document

The register (`evidence/plan/m1-microgoals.tsv`) is the committed registry of
M1's implementation, one row per micro-goal, seven columns: `id`, `red`,
`green`, `discharges`, `test`, `artifact`, `note`. Locators are closed-vocabulary:

- `red` is one of `mutation-plan:<planlint rule>` (resolves to exactly one
  committed entry of `tools/plan_mutations.py`), `mutation-1.0:<loomlint rule>`
  (`tools/mutations.py`), or `test:<file>::<class>::<method>` (a committed test
  method whose red state the goal defines).
- `green` is one of `rule-plan:<rule>` (a `planlint` rule), `rule-m1:<rule>` (an
  `m1planlint` rule), `tool:<path>`, or `evidence:<path>` (a committed evidence
  file, hash-pinned by its manifest). A cell may carry several locators.
- `discharges` is a subset of M1's own commitments: the eight OBS rows M1
  discharges (`loom-1.1-plan.md` §6, M1 row) and the five exit clauses
  `exit:planlint`, `exit:mutations`, `exit:determinism`, `exit:manifest`,
  `exit:independent` — one per clause of M1's exit gate, in its own order:
  "planlint 6/6 green" (`exit:planlint`), "6 committed mutations red, each
  reddening exactly its own rule" (`exit:mutations`), "determinism
  byte-identical" (`exit:determinism`), "manifest verified" (`exit:manifest`),
  "independent re-check clean" (`exit:independent`).

A micro-goal is discharged when its red is committed evidence and its green is
witnessed live. The audit is not a claim about history: it witnesses that each
red state is reproducible now and each green check passes now.

## 2. The thirteen micro-goals

| ID | Red (committed, observed first) | Green (artifact, live-checked) | Discharges |
|---|---|---|---|
| `MG-001` | `plan_obligations` FAIL on the committed mutation (OBS-001's level corrupted to `V4`) | the 57-row obligation ledger `evidence/plan/obligations.tsv`; `plan_obligations` PASS | OBS-002, OBS-022, OBS-023, OBS-024, OBS-043, OBS-044, OBS-047, OBS-051 |
| `MG-002` | `plan_pointers` FAIL (OBS-002 repointed to the nonexistent heading 1.99) | `plan_pointers` PASS | `exit:planlint` |
| `MG-003` | `plan_anchors` FAIL (the D-58 cite repointed at a nonexistent decision entry) | `plan_anchors` PASS | `exit:planlint` |
| `MG-004` | `plan_milestones` FAIL (the M9 row deleted) | `plan_milestones` PASS | `exit:planlint` |
| `MG-005` | `plan_coverage` FAIL (the DECLINED row OBS-008 unregistered) | `plan_coverage` PASS | `exit:planlint` |
| `MG-006` | `plan_levels` FAIL (OBS-010's V3 artifact moved to `tools/`) | `plan_levels` PASS; 6/6 recorded in `evidence/plan/gate-all.txt` | `exit:planlint` |
| `MG-007` | the CLI red arm: an unknown `--rule` must exit 2 | the `planlint` CLI contract (`--root`, `--rule`, `--json`; exit 0/1/2) | `exit:planlint` |
| `MG-008` | a mutation that fails to redden its rule must refuse the suite (exit 1) | `tools/plan_falsify.py`: 6/6 RED-OBSERVED in `evidence/plan/falsifiers.txt` | `exit:mutations` |
| `MG-009` | a tampered committed gate record must redden the harness | `tools/plan_determinism.py`: three runs, two cwds, byte-identical | `exit:determinism` |
| `MG-010` | a tampered pinned file must redden the witness | `evidence/plan/manifest.txt`: every committed file verifies | `exit:manifest` |
| `MG-011` | an unregistered axiom row must redden the re-check | D-62's axiom register `evidence/plan/axioms.tsv`: three parameters, resolving spec pointers | `exit:independent` |
| `MG-012` | a corrupt ledger must redden the re-check | `validation/plan_independent_check.py`: every plan gate re-derived from scratch | `exit:independent` |
| `MG-013` | the historical dangling `dialect` pointer must redden the witness | the live red/green audit of all eight discharged OBS gates (`m1_witness`) | OBS-002, OBS-022, OBS-023, OBS-024, OBS-043, OBS-044, OBS-047, OBS-051 |

TDD protocol, per goal: the red state is committed first — a mutation of the
gated inputs (goals 1–6, reusing the plan's own committed falsifiers), a red
test arm (goals 7–13, committed in `tests/test_plan.py` and
`tests/test_m1plan.py`) — then the green artifact lands, then the green check
runs and is recorded. A goal whose red cannot be reproduced by a committed
mutation or test is not accepted, exactly as D-51 refused a discipline that
could not name its falsifier.

## 3. Findings, repaired in this delivery

The audit the plan demanded found two defects in the delivered M1 set. Both are
repaired here and both repairs are committed as red observations — the
falsifier of `m1_witness` *is* the first defect:

- **F-M1-1 (ledger, real).** `OBS-024`'s artifact read `tools/loomlint.py rule
  dialect`; `loomlint` has no `dialect` rule (its sixteen are anchors,
  atomicity, caps, conversions, decisions, effects, grammar, keywords, lattice,
  naming, oneword, sections, status, tiers, totality, touchpoints). §6.1's
  one-form-per-construct claim is witnessed by the grammar gates: the EBNF
  gives each construct exactly one production and the fence-signature check
  (`rule grammar`, red: "break fence 2's def signature") enforces it.
  **Repair:** the artifact is `tools/loomlint.py rule grammar`; the historical
  dangling pointer is committed as the `m1_witness` mutation (MG-013's red).
  Cascade: `evidence/plan/manifest.txt` is regenerated (the ledger's hash
  moved); no other plan evidence changes.
- **F-M1-2 (witness gap, real).** `OBS-051`'s artifact `evidence/closure.md`
  cites `[D-44]` `[D-57]`, but `loomlint`'s anchors rule scans only the spec and
  syntax documents — the closure registry's anchors were ungated. **Repair:**
  `m1_witness` resolves every `[D-n]` of `closure.md` in the decision log as
  part of the per-OBS audit.
- **F-M1-3 (tooling, real).** `tools/plan_determinism.py` and
  `validation/plan_independent_check.py` compared the committed
  `gate-all.txt` byte-for-byte including its embedded absolute root path, so
  the comparison held only in the canonical checkout and failed in any copied
  or relocated root — the opposite of what a reproduction check claims, and
  against the 1.0 report's own convention ("modulo the embedded root-path
  line"). **Repair:** both comparisons normalize the `root:` line, as the
  determinism harness's foreign-cwd check already did. Cascade:
  `evidence/plan/gate-determinism.txt` (one check line reworded) and
  `evidence/plan/manifest.txt` are regenerated.

Recorded, repair declined: `evidence/closure.md` is committed but not hash-pinned
by the 1.0 manifest (which pins the ten source/tool files, not evidence docs).
Extending the 1.0 set's own manifest is out of this plan's scope; the live
witness re-derives the check each run, which is the stronger property.

### 3.1 Findings of the hardening pass (second delivery)

A second audit, run by the same discipline this document proposes, found two
defects in the M1 set's own instruments. Both are repaired here and both
repairs carry committed red arms in `tests/test_m1plan.py` (`M1NonVacuity`):

- **F-M1-4 (self-healing committed-evidence reads, real).** `m1_witness`
  read `evidence/plan/falsifiers.txt` *after* a fresh `plan_falsify` run had
  overwritten it, and `evidence/falsifiers.txt` *after* a fresh `falsify`
  run had overwritten it; `m1plan_determinism` and
  `validation/m1_independent_check.py` read the committed `m1-falsifiers.txt`
  the same way. Every "committed evidence is reproduced" comparison was
  byte-trivially true, and a tampered committed record was silently healed
  by the audit meant to catch it. **Repair:** every committed record is read
  before any fresh run that can overwrite it; the four `M1NonVacuity` arms
  tamper each record and observe the red — the plan falsifier record, the
  1.0 falsifier record (whose tampering must redden the per-OBS audit, not
  merely the suite summary), the m1 falsifier record, and the drift case
  below.
- **F-M1-5 (tautological manifest check, real).** `m1plan_determinism`
  regenerated the m1 manifest from the very files it then verified against
  it — always true — and wrote the regenerated manifest over the committed
  one, so a tampered or drifted pinned file would have been silently
  re-pinned. **Repair:** the harness now verifies the *committed* manifest
  against the files first, then requires the regeneration to be
  byte-identical to the committed one; a drifted pinned file reddens the
  harness, and the recorded green run can only be produced after the
  manifest is deliberately re-pinned.
- Recorded, repair declined: `validation/plan_independent_check.py` carries
  the same read-after-run shape for its `falsifiers.txt` comparison — the
  plan set's own office, held to the same finding-register discipline
  rather than edited from here.

## 4. The M1-plan's own gates

`tools/m1planlint.py` reads this document, the register, the plan, the ledger
and the decision log; six rules, each with a committed mutation that reddens
exactly its own rule (`tools/m1plan_mutations.py`, observed by
`tools/m1plan_falsify.py` into `evidence/plan/m1-falsifiers.txt`):

| Rule | Checks |
|---|---|
| `m1_anchors` | every `OBS-nnn`, `D-n` and `MG-nnn` this document cites resolves (ledger, decision log, register), every exit clause it cites is one of the five, and the eight discharged OBS ids and five exit clauses are each named here |
| `m1_goals` | the register is well-formed: unique contiguous `MG-001…`, seven columns, locator cells match the closed vocabularies, every `test` and `artifact` file exists |
| `m1_ordering` | every locator resolves: `mutation-plan`/`mutation-1.0` reds resolve to committed mutation entries *and* to their `RED-OBSERVED` lines in the committed falsifier evidence; `test` reds name existing methods; `rule-plan`/`rule-m1` greens name real rules; every goal carries at least one red and one green |
| `m1_scope` | discharges are closed-world: every token is one of M1's eight OBS ids or five exit clauses; every one of the thirteen is discharged by at least one goal; every file pinned by `evidence/plan/manifest.txt` is reached by some goal's locators |
| `m1_witness` | the live red/green audit: `planlint` green and its committed `gate-all.txt` reproduced; the plan falsifier 6/6 red and reproduced; the committed determinism record `fail=0`; the plan manifest verifies; the plan independent check passes; `loomlint` 16/16 and the 1.0 falsifier 19/19; and the per-OBS audit — each discharged row's artifact resolves, its gate is green fresh, its named `loomlint` rule has a committed red, the parse gate reproduces `gate-parse.txt`, and `closure.md`'s anchors resolve |
| `m1_mutations` | `tools/m1plan_mutations.py` carries exactly one committed mutation per rule of this gate set, and the falsifier suite observes each red |

The set carries the rest of the discipline unchanged: the determinism harness
`tools/m1plan_determinism.py` (three runs, two working directories, committed
evidence read before the fresh runs that overwrite it and compared
byte-for-byte, the committed manifest verified against the files and the
regeneration required byte-identical, into
`evidence/plan/m1-gate-determinism.txt`); the green run committed in
`evidence/plan/m1-gate-all.txt`; ten files hash-pinned in
`evidence/plan/m1-manifest.txt`; and `validation/m1_independent_check.py`
re-derives every check from scratch, importing nothing from `tools/`. This
document is therefore subject to the same discipline it executes: every rule
above was observed red before it is trusted green.

## 5. Honesty register: what this plan does not claim

- **The audit is not history.** `m1_witness` proves that each red state is
  reproducible and each green check passes *now*; it cannot prove the M1 set
  was authored in that order. The committed mutations and red test arms are
  the strongest reproducible form of the claim.
- **Per-OBS red observability is claimed only where it is mechanical.** For the
  six discharged rows whose artifact names a `loomlint` rule, the committed
  red is the falsifier line naming that rule. For `OBS-047` the witness is the
  parse gate's live green plus the committed `gate-parse.txt`; its red at the
  set level is the grammar fence falsifier. For `OBS-051` this plan adds the
  anchor-resolution check (F-M1-2); no earlier per-row red is invented for it.
- **The exit clauses are witnessed, not proven.** "Determinism byte-identical"
  is a property of runs, evergreen by OBS-048's own reasoning; the harness
  witnesses it three times per run, it does not prove it.
- **The gate set validates itself last.** The register does not contain a
  micro-goal for `m1planlint` itself; the M1-plan's own gates are the plan-of-
  the-plan, validated by their own mutations exactly as `loom-1.1-plan.md` §10
  gated its own delivery. A register row for the validator would be circular;
  the falsifier suite is the boundary.
- **Lean's kernel, `mathlib`, and the V3 rows are untouched by M1**; nothing in
  this document narrows the trust statement of D-58's honesty clause.

## 6. Summary

M1 is thirteen micro-goals, each with a committed red and a live green; the
eight discharged OBS rows and the five exit clauses are covered bijectively by
the register; the register, this document, the plan and the ledger cross-check
each other under `m1planlint`; and the whole is held to red-before-green,
mutation locality, byte-identical determinism, a hash-pinned manifest and a
from-scratch independent re-check. The audit found two defects and repaired
them; the repairs are committed as falsifiers, not as prose.
