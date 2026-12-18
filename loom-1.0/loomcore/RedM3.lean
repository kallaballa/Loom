/- Loom 1.1 M3 — one committed red case per corpus input
(`evidence/plan/m3-corpus/`): each is an application of the matching
`Decidable` checker to the corpus input, proved to decide `false`.

The OBS-041 input is also doubled here by the runtime-ids checker of
`Runtime.lean`; the OBS-057-shaped input of the M2 set has no M3
counterpart, because the axiom register is OBS-057's office. -/

import Effects
import Statics
import Runtime

open Loom.Effects Loom.Statics Loom.Runtime

/-- `obs-012-g1-dependent-type.tsv`: the dependence rule corrupted to
allow a type on a `G1` value. The rule checker refuses it: the closed
vocabulary of the rule is `type-on-G0-only`. -/
theorem red_case_m3_obs_012 : ¬ dependenceRuleLegal "type-on-G1-allowed" := by decide

/-- `obs-013-let-alloc-row.tsv`: a module-level `let` whose stage-0
row reaches `alloc`. The let-row checker refuses it: a module-level
let reaches exactly `emit` and `fail` and no other. -/
theorem red_case_m3_obs_013 : ¬ letRowLegal ["emit", "fail", "alloc"] := by decide

/-- `obs-014-third-fin-path.tsv`: a second checked boundary
`Fin.wrap unsafe_cast`. The boundary checker refuses it: the single
checked boundary is `Fin.wrap` and the vocabulary holds one name. -/
theorem red_case_m3_obs_014 : ¬ checkedBoundaryLegal "Fin.wrap unsafe_cast" := by decide

/-- `obs-027-io-stage0-row.tsv`: the stage-0 subset corrupted to
include `io`. The stage-0 checker refuses it: `io` is a stage-1
effect and the subset is closed at `emit` and `fail`. -/
theorem red_case_m3_obs_027 : ¬ stage0NameLegal "io" := by decide

/-- `obs-029-infix-declared.tsv`: an `Infix` declared by a declaration
of its own. The identifier-position checker refuses it: the
vocabulary of an Infix's own declaration is `none`. -/
theorem red_case_m3_obs_029 : ¬ infixDeclarationLegal "declared-by-own-declaration" := by
  decide

/-- `obs-030-tenth-effect.tsv`: a tenth effect `promote`. The effect
checker refuses it: the closed vocabulary is the nine, and a tenth
name decides `false`. -/
theorem red_case_m3_obs_030 : ¬ effectLegal "promote" := by decide

/-- `obs-032-rowless-impure.tsv`: a function with no effect row
allowed to be impure. The purity checker refuses it: the closed
vocabulary of the no-row claim is `pure`. -/
theorem red_case_m3_obs_032 : ¬ purityClaimLegal "impure-allowed" := by decide

/-- `obs-033-omitted-row-entry.tsv`: an effect performed and omitted
from the row, permitted. The policy checker refuses it: the closed
vocabulary of the omission policy is `refused`. -/
theorem red_case_m3_obs_033 : ¬ omissionPolicyLegal "permitted" := by decide

/-- `obs-035-implicit-coercion.tsv`: an implicit `Result`-to-`Option`
coercion. The interconversion checker refuses it: the vocabulary of
the implicit-coercion cell is `none` — every lossy direction is the
named `ok()`. -/
theorem red_case_m3_obs_035 : ¬ implicitCoercionLegal "result-to-option" := by decide

/-- `obs-041-third-interface.tsv`: a third runtime interface
`debugger`. The interface checker refuses it: the runtime is exactly
two interfaces, a scheduler and an allocator, and no third. -/
theorem red_case_m3_obs_041 :
    ¬ runtimeIdsLegal ["scheduler", "allocator", "debugger"] := by decide

/-- `obs-052-stage2-value.tsv`: a value of stage 2. The stage-value
checker refuses it: `G2` does not exist and no value has stage 2, so
the closed vocabulary of the cell is `no`. -/
theorem red_case_m3_obs_052 : ¬ stage2ValueLegal "yes" := by decide

/-- The red cases above cover the ten string-cell inputs; the row
falsifiers of the same corpus are decided by the same checkers over
effect lists. The stage-0 row carrying a stage-1 effect and the row
that omits a performed effect are refused by the checkers of
`Effects.lean` directly. -/
theorem red_case_m3_rows :
    ¬ letRowLegal ["alloc"] ∧
      ¬ omissionRefused [Effect.emit] [Effect.emit, Effect.fail] := by
  constructor <;> decide
