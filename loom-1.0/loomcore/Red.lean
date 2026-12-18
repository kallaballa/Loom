/- Loom 1.1 M2 — one committed red case per corpus input
(`evidence/plan/m2-corpus/`): each is an application of the matching
`Decidable` checker to the corpus input, proved to decide `false`.

The OBS-057 input (`obs-057-unregistered-axiom.lean`) is refused by the
D-62 axiom register (`tools/axiomlint.py`), not by a decider, so it has
no red case here. -/
import Lattice
import Vocabulary

open Loom.Lattice Loom.Vocabulary

/-- `obs-001-sixth-level.tsv`: a sixth level `F`. The level checker
refuses it: `F` names no level of the closed five. -/
theorem red_case_obs_001 : ¬ levelLegal "F" := by decide

/-- `obs-003-g1-yes.tsv`: the truth-table cell `E G1` corrupted to
`yes`. Theorem 1.1's decidable cell refuses it: level `E` does not
cover `G1`. -/
theorem red_case_obs_003 : ¬ covers Level.E Stage.G1 := by decide

/-- `obs-004-fourth-refclass.tsv`: a fourth refcount class `M_str`.
The class checker refuses it. -/
theorem red_case_obs_004 : ¬ refclassLegal "M_str" := by decide

/-- `obs-005-fifth-epoch.tsv`: a fifth epoch `link`. The epoch checker
refuses it: `link` is a content item of level `E`, not an epoch. -/
theorem red_case_obs_005 : ¬ epochLegal "link" := by decide

/-- `obs-006-a-reads-body.tsv`: level `A`'s content corrupted to
include bodies. Theorem 1.2 refuses it: an `A` unit reads no body. -/
theorem red_case_obs_006 : ¬ (ContentItem.bodies ∈ contentOf Level.A) := by decide

/-- `obs-016-trait-two-meanings.tsv`: `trait` registered a second time
with a second meaning. The bijection checker refuses the registry. -/
theorem red_case_obs_016 :
    ¬ registryCarriesBijection
      [.atom, .instruction, .reflex, .tag, .fact, .trait, .trait] := by decide

/-- `obs-019-image-process-cell.tsv`: the `image` sense placed at epoch
`process`. The image is the emitted artifact at epoch `binary`; the
process-epoch reading decides `false`. -/
theorem red_case_obs_019 : ¬ (imageEpoch = Epoch.process) := by decide

/-- `obs-050-nonmonotone-tier.tsv`: tier `T4` degraded to the gates
`g0 g1`, no longer a superset of `T3`'s `g0 g1 g2`. The monotonicity
checker refuses the nonmonotone grid. -/
theorem red_case_obs_050 : ¬ tierMonotoneAt Tier.T3 [Gate.g0, Gate.g1] := by decide
