/- Loom 1.1 M2 — the theorem falsifiers: the negations of
`stage_uniformity` and `closure_by_construction`, instantiated at the
spec's own named falsifiers — a level with a `G1` check (spec 1.3's
proof names the `G1` column) and a level-`A` read of a body (spec 1.6's
proof names it). The file builds only because the theorems refute them. -/
import Lattice

open Loom.Lattice

/-- The negation of Theorem 1.1, refuted: if some level introduced a
`G1` check, `stage_uniformity` would be false. It is not. -/
theorem stage_uniformity_negation_refuted (h : ¬ ∀ l : Level, ¬ covers l Stage.G1) : False :=
  h stage_uniformity

/-- The named falsifier of Theorem 1.1: a level with a `G1` check —
the corrupted truth-table cell `E G1 = yes` of the committed corpus
input. The theorem refutes it. -/
theorem level_with_g1_check_refuted (h : covers Level.E Stage.G1) : False :=
  stage_uniformity Level.E h

/-- The negation of Theorem 1.2, refuted: if a unit at some level could
depend on content outside its level's content set, closure by
construction would be false. It is not. -/
theorem closure_by_construction_negation_refuted
    (h : ¬ ∀ (l : Level) (u : UnitAt l) (c : ContentItem), c ∈ u.deps → c ∈ contentOf l) : False :=
  h closure_by_construction

/-- The named falsifier of Theorem 1.2: a level-`A` read of a body —
the corrupted content set `A = types bodies` of the committed corpus
input. The construction refutes it: a unit at `A` reading `bodies` would
need `bodies ∈ contentOf A`, which is false. -/
theorem level_A_body_read_refuted (h : ContentItem.bodies ∈ contentOf Level.A) : False :=
  level_A_reads_no_body h
