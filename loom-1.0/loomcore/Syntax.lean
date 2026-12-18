/- Loom 1.1 M3 — the staged core syntax of the dialect, mechanized.

Core syntax is a family of inductive types parameterized by the stage
(M2's `Stage`, exactly `G0` and `G1`), and an effect row is an ordered
sequence of effects, never a set: D-9's non-canonicalisation law made
structural. A stage-0 term can perform no effect outside the closed
two, because the `perform0` constructor carries the proof; a stage-1
term's row is declared, ordered and kept as written. -/

import Lattice
import Effects

namespace Loom.Syntax

open Loom.Lattice Loom.Effects

/-- The effect row: an ordered sequence of effects, never a set. Two
rows that list the same effects in different orders are two rows
(D-9). -/
abbrev EffectRow := List Effect

/-- The types a core term may carry. -/
inductive Ty : Type where
  | nat : Ty
  | string : Ty
  | unit : Ty
  | fin (n : Nat) : Ty
  | array (n : Nat) (elem : Ty) : Ty
  | option (elem : Ty) : Ty
deriving DecidableEq, Repr

def tyName : Ty → String
  | .nat => "Nat"
  | .string => "String"
  | .unit => "Unit"
  | .fin _ => "Fin"
  | .array _ _ => "Array"
  | .option _ => "Option"

/-- The core term language, parameterized by the stage. The family
itself carries the stage discipline: a stage-0 literal, the stage-0
`Fin(n)` constructor, the module-level `let` and a stage-0 effect
performance all live at `G0`; `Fin.wrap`, the single checked boundary,
lives at `G1`; the other positions exist at both stages with their
stage fixed by the family index. -/
inductive Term : Stage → Type where
  | lit (n : Nat) : Term Stage.G0
  | finLit (n : Nat) : Term Stage.G0
  | letIn (name : String) (val : Term Stage.G0) (body : Term Stage.G0) : Term Stage.G0
  | var (s : Stage) (name : String) : Term s
  | finWrap : Term Stage.G1
  | add (s : Stage) (a b : Term s) : Term s
  | perform0 (row : EffectRow) (eff : Effect) (h : Loom.Effects.isStage0 eff = true) : Term Stage.G0
  | perform1 (row : EffectRow) (eff : Effect) (h : row.any (fun r => Loom.Effects.beqEffect r eff) = true) : Term Stage.G1

/-- The effects a term performs, in row order. -/
def performs : (s : Stage) → Term s → List Effect
  | .G0, .lit _ => []
  | .G0, .finLit _ => []
  | .G0, .letIn _ v b => performs .G0 v ++ performs .G0 b
  | s, .var _ _ => []
  | .G1, .finWrap => []
  | s, .add _ a b => performs s a ++ performs s b
  | .G0, .perform0 _ e _ => [e]
  | .G1, .perform1 _ e _ => [e]

/-- The row a term declares, in order. -/
def rowOf : (s : Stage) → Term s → EffectRow
  | .G0, .perform0 row _ _ => row
  | .G1, .perform1 row _ _ => row
  | .G0, .letIn _ v b => rowOf .G0 v ++ rowOf .G0 b
  | s, .add _ a b => rowOf s a ++ rowOf s b
  | _, _ => []

/-- The stage-0 closure, by the family: every effect a stage-0 term
performs is one of the closed two. A stage-0 row that carries a
stage-1 effect would need a `perform0` whose proof field says the
effect is stage 0, and no such proof exists for `alloc`, `async`,
`net`, `io`, `native`, `gpu` or `yield`. -/
theorem stage0_performances_general : ∀ {s : Stage} (t : Term s) (e : Effect),
    e ∈ performs s t → s = Stage.G0 → e = Effect.emit ∨ e = Effect.fail := by
  intro s t
  induction t with
  | lit n => intro e h _; exact absurd h (by simp [performs])
  | finLit n => intro e h _; exact absurd h (by simp [performs])
  | letIn name v b ihv ihb =>
      intro e h hs
      simp only [performs] at h
      rcases List.mem_append.1 h with h' | h'
      · exact ihv e h' hs
      · exact ihb e h' hs
  | var s name => intro e h _; exact absurd h (by simp [performs])
  | finWrap => intro e h hs; exact Stage.noConfusion hs
  | add s a b iha ihb =>
      intro e h hs
      simp only [performs] at h
      rcases List.mem_append.1 h with h' | h'
      · exact iha e h' hs
      · exact ihb e h' hs
  | perform0 row eff h' =>
      intro e h _
      cases eff with
      | emit => exact Or.inl (List.mem_singleton.1 h)
      | fail => exact Or.inr (List.mem_singleton.1 h)
      | alloc => simp [isStage0] at h'
      | async => simp [isStage0] at h'
      | net => simp [isStage0] at h'
      | io => simp [isStage0] at h'
      | native => simp [isStage0] at h'
      | gpu => simp [isStage0] at h'
      | yield => simp [isStage0] at h'
  | perform1 row eff h' => intro e h hs; exact Stage.noConfusion hs

/-- The stage-0 closure at `G0`: the effects a stage-0 term performs
are `emit` and `fail`, and no other. -/
theorem stage0_performances_closed (t : Term Stage.G0) (e : Effect)
    (h : e ∈ performs Stage.G0 t) : e = Effect.emit ∨ e = Effect.fail :=
  stage0_performances_general t e h rfl

end Loom.Syntax
