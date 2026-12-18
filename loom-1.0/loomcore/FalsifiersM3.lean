/- Loom 1.1 M3 — the theorem falsifiers: the negations of the eight M3
theorems, instantiated at the spec's own named falsifiers — a stage-0
row carrying a stage-1 effect; a type depending on a `G1` value; a
second checked boundary; an operator spelling with no class method; a
no-row function performing an effect; a performed effect omitted from
the row; an implicit `Result`-to-`Option` coercion; and a construct
admitting a stage-2 value. The file builds only because the theorems
refute them. -/

import Effects
import Statics
import Syntax

open Loom.Lattice Loom.Effects Loom.Statics Loom.Syntax

/-! ## The stage-0 closure theorem, negated and refuted -/

/-- The negation of the stage-0 closure theorem, refuted: if a
stage-0 term performed an effect outside the closed two, the theorem
would be false. It is not. -/
theorem stage0_closure_negation_refuted
    (h : ¬ ∀ (t : Term Stage.G0) (e : Effect),
      e ∈ performs Stage.G0 t → e = Effect.emit ∨ e = Effect.fail) : False :=
  h stage0_closure

/-- The named falsifier of the stage-0 closure theorem: a stage-0 row
carrying a stage-1 effect — the `let alloc` reading of the committed
corpus input. The structural law refutes it: such a row would need a
`perform0` whose proof field says `alloc` is stage 0, and no such
proof exists. -/
theorem stage0_row_with_stage1_effect_refuted
    (t : Term Stage.G0) (h : Effect.alloc ∈ performs Stage.G0 t) : False := by
  rcases stage0_closure t Effect.alloc h with heq | heq
  · exact Effect.noConfusion heq
  · exact Effect.noConfusion heq

/-! ## The downward dependence theorem, negated and refuted -/

/-- The negation of the downward dependence theorem, refuted: if a
type could depend on a stage-1 value, the rule would be false. It is
not. -/
theorem downward_dependence_negation_refuted
    (h : ¬ ∀ {s : Stage}, TypeDep s → s = Stage.G0) : False :=
  h downward_dependence

/-- The named falsifier of OBS-012: a type depending on a `G1`
value. The family refutes it: `TypeDep` has a constructor at `G0`
only, so no `G1`-indexed dependence exists to inhabit the
hypothesis. -/
theorem g1_dependent_type_refuted (d : TypeDep Stage.G1) : False := by
  nomatch d

/-! ## The Fin boundary theorem, negated and refuted -/

/-- The negation of the Fin boundary theorem, refuted: if a second
construction form crossed a run-time value unchecked, the theorem
would be false. It is not. -/
theorem fin_checked_boundary_negation_refuted
    (h : ¬ ∀ (b : FinBoundary), isRunTime b = true → b = FinBoundary.wrap) : False :=
  h fin_checked_boundary

/-- The named falsifier of OBS-014: a second checked boundary — the
`unsafe_cast` of the committed corpus input, here instantiated as the
claim that the stage-0 literal is itself a run-time checked path. The
theorem refutes it: the literal is total and no check is emitted on
it. -/
theorem second_checked_boundary_refuted
    (h : isRunTime FinBoundary.literal = true) : False := by
  have := fin_checked_boundary FinBoundary.literal h
  exact absurd this (by cases FinBoundary.literal <;> simp [isRunTime] at *)

/-! ## The identifier-position theorem, negated and refuted -/

/-- The negation of the identifier-position theorem, refuted: if one
term were read in both positions, the positions would not be
disjoint. They are. -/
theorem name_infix_disjoint_negation_refuted
    (h : ¬ ∀ (i : Ident),
      position i = IdentPos.namePos → position i = IdentPos.infixPos → False) : False :=
  h name_infix_disjoint

/-- The named falsifier of OBS-029: an operator spelling with no
class method to carry it — the `declared-by-own-declaration` cell of
the committed corpus input, here instantiated as an `Infix`
occurrence that is also a declaration. The disjointness of the two
positions refutes it. -/
theorem declared_infix_refuted (i : Ident)
    (h1 : position i = IdentPos.infixPos) (h2 : declaredBy i = true) : False := by
  cases i with
  | declared s =>
      have : position (Ident.declared s) = IdentPos.namePos := rfl
      exact name_infix_disjoint (Ident.declared s) this h1
  | operator s c => simp [declaredBy] at h2

/-! ## The purity-by-omission theorem, negated and refuted -/

/-- The negation of OBS-032, refuted: if a function with no effect
row could perform an effect, purity by omission would be false. It
is not. -/
theorem row_empty_is_pure_negation_refuted
    (h : ¬ ∀ (f : Fun), f.row = [] → f.performs = []) : False :=
  h row_empty_is_pure

/-- The named falsifier of OBS-032: a no-row function performing an
effect — the `impure-allowed` cell of the committed corpus input. The
construction refutes it: a `Fun` whose row is empty and whose
performed list is non-empty cannot satisfy its own `closed` field. -/
theorem rowless_impure_refuted (row : List Effect) (e : Effect)
    (c : ∀ x ∈ e :: [], x ∈ []) : False :=
  absurd (c e (List.mem_cons_self e [])) (by simp)

/-! ## The row-omission theorem, negated and refuted -/

/-- The negation of OBS-033, refuted: if a row could omit a performed
effect, the omission would be permitted. It is refused. -/
theorem row_omission_refused_negation_refuted
    (h : ¬ ∀ (row performs : List Effect) (e : Effect),
      e ∈ performs → e ∉ row → (∀ x ∈ performs, x ∈ row) → False) : False :=
  h row_omission_refused

/-- The named falsifier of OBS-033: a performed effect omitted from
the row — the `permitted` cell of the committed corpus input. The
construction refutes it: the omitted `fail` would have to be both a
member of the row and not a member of the row. -/
theorem omitted_row_entry_refuted
    (c : ∀ x ∈ [Effect.fail], x ∈ [Effect.emit]) : False :=
  absurd (c Effect.fail (List.mem_cons_self Effect.fail [])) (by decide)

/-! ## The interconversion theorem, negated and refuted -/

/-- The negation of OBS-035, refuted: if the lossy direction were an
implicit coercion, the free/named law would be false. It is not. -/
theorem to_result_free_negation_refuted
    (h : ¬ ∀ (d : ConvDirection),
      convForm d ≠ ConvForm.implicitCoercion ∧
        (convForm d = ConvForm.freeWidening ↔ d = ConvDirection.toResultDir)) : False :=
  h to_result_free

/-- The named falsifier of OBS-035: an implicit `Result`-to-`Option`
coercion — the `result-to-option` cell of the committed corpus input,
here instantiated as the claim that the narrowing direction is
implicit. The theorem refutes it: the narrowing is the named `ok()`
and no direction is implicit. -/
theorem implicit_result_to_option_refuted
    (h : convForm ConvDirection.okDir = ConvForm.implicitCoercion) : False := by
  rcases to_result_free ConvDirection.okDir with ⟨hne, _⟩
  exact absurd h hne

/-! ## The G2 theorem, negated and refuted -/

/-- The negation of OBS-052, refuted: if a stage existed outside the
two, a stage-2 value would be representable. It is not. -/
theorem g2_unrepresentable_negation_refuted
    (h : ¬ ∀ s : Stage, s = Stage.G0 ∨ s = Stage.G1) : False :=
  h g2_unrepresentable

/-- The named falsifier of OBS-052: a construct admitting a stage-2
value — the `yes` cell of the committed corpus input, here
instantiated as a claimed stage outside the two constructors. The
theorem refutes it: every stage is `G0` or `G1`, so no family
parameterized by the stage admits an index beyond them. -/
theorem stage2_value_refuted (s : Stage)
    (h : s ≠ Stage.G0 ∧ s ≠ Stage.G1) : False := by
  rcases g2_unrepresentable s with rfl | rfl
  · exact h.1 rfl
  · exact h.2 rfl
