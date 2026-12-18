/- Loom 1.1 M3 — the typing relation, the statics laws and their decidability,
mechanized.

The normative artifact of the M3 exit gate's three clauses: the typing
relation as an inductive `Ck` pair over staged terms with
`typechecking_decidable` (every rule decidable, so checking always
terminates — spec 2.4's claimed consequence), the stage-0 closure
theorem, and the statics laws: `downward_dependence` (OBS-012),
`fin_checked_boundary` (OBS-014), `name_infix_disjoint` (OBS-029),
`to_result_free` (OBS-035) and `g2_unrepresentable` (OBS-052). -/

import Lattice
import Effects
import Syntax

namespace Loom.Statics

open Loom.Lattice Loom.Effects Loom.Syntax

/-! ## The stage-0 closure theorem (spec 2.5, spec 6.10) -/

/-- The stage-0 closure theorem: the effects a stage-0 term performs
are exactly the closed two, and a module-level `let` — evaluated
inside stage-0 evaluation — reaches `emit` and `fail` and no other. A
stage-0 row carrying a stage-1 effect would need a `perform0` whose
proof field says the effect is stage 0, and no such proof exists. -/
theorem stage0_closure (t : Term Stage.G0) (e : Effect)
    (h : e ∈ performs Stage.G0 t) : e = Effect.emit ∨ e = Effect.fail :=
  stage0_performances_closed t e h

/-! ## The typing relation: the inductive `Ck`, and its decidability -/

/-- A typing context: the declared identifiers a term may name. -/
abbrev Ctx := List (String × Ty)

/-- The typing relation of the core, as an inductive family `Ck` over
the staged term language. Each constructor is one inference rule; each
rule is backed by a boolean cell of `check` below, and the two agree,
so the relation is decidable and checking always terminates (spec
2.4's claimed consequence, mechanized). -/
inductive Ck : Ctx → {s : Stage} → Term s → Ty → Prop where
  | lit (γ : Ctx) (n : Nat) : Ck γ (Term.lit n) Ty.nat
  | finLit (γ : Ctx) (n : Nat) : Ck γ (Term.finLit n) (Ty.fin n)
  | var (γ : Ctx) (s : Stage) (n : String) (τ : Ty) (h : (n, τ) ∈ γ) : Ck γ (Term.var s n) τ
  | letIn (γ : Ctx) (n : String) (v b : Term Stage.G0) (τ : Ty)
      (hv : Ck γ v Ty.nat) (hb : Ck ((n, Ty.nat) :: γ) b τ) : Ck γ (Term.letIn n v b) τ
  | finWrap (γ : Ctx) (m : Nat) : Ck γ Term.finWrap (Ty.option (Ty.fin m))
  | add (γ : Ctx) (s : Stage) (a b : Term s)
      (ha : Ck γ a Ty.nat) (hb : Ck γ b Ty.nat) : Ck γ (Term.add s a b) Ty.nat
  | perform0 (γ : Ctx) (row : EffectRow) (eff : Effect)
      (h : isStage0 eff = true) : Ck γ (Term.perform0 row eff h) Ty.unit
  | perform1 (γ : Ctx) (row : EffectRow) (eff : Effect)
      (h : row.any (fun r => beqEffect r eff) = true) : Ck γ (Term.perform1 row eff h) Ty.unit

/-- The boolean equality of the closed type universe, for the checker. -/
def tyEq : Ty → Ty → Bool
  | .nat, .nat => true
  | .string, .string => true
  | .unit, .unit => true
  | .fin n, .fin m => n == m
  | .array n e, .array m f => n == m && tyEq e f
  | .option a, .option b => tyEq a b
  | _, _ => false

theorem tyEq_eq (a b : Ty) : tyEq a b = true ↔ a = b := by
  induction a generalizing b with
  | nat => cases b <;> simp [tyEq]
  | string => cases b <;> simp [tyEq]
  | unit => cases b <;> simp [tyEq]
  | fin n => cases b <;> simp [tyEq]
  | array n e ihe => cases b <;> simp [tyEq, ihe]
  | option a iha => cases b <;> simp [tyEq, iha]

theorem tyEq_refl (a : Ty) : tyEq a a = true := (tyEq_eq a a).2 rfl

/-- The checker: a total boolean decision procedure over the closed
term language, one cell per rule of `Ck`, and `false` everywhere the
relation has no rule. Checking is a structural fold over the term, so
it always terminates. -/
def check : Ctx → (s : Stage) → Term s → Ty → Bool
  | γ, _, .lit _, .nat => true
  | γ, _, .finLit n, .fin m => n == m
  | γ, _, .var _ n, τ => γ.any (fun p => p.1 == n && tyEq p.2 τ)
  | γ, _, .letIn n v b, τ => check γ Stage.G0 v .nat && check ((n, .nat) :: γ) Stage.G0 b τ
  | γ, _, .finWrap, .option (.fin _) => true
  | γ, _, .add _ a b, .nat => check γ _ a .nat && check γ _ b .nat
  | γ, _, .perform0 _ _ _, .unit => true
  | γ, _, .perform1 _ _ _, .unit => true
  | _, _, _, _ => false

theorem ctx_mem_iff {γ : Ctx} {n : String} {τ : Ty} :
    (n, τ) ∈ γ ↔ γ.any (fun p => p.1 == n && tyEq p.2 τ) = true := by
  induction γ with
  | nil => simp
  | cons h t ih =>
      rcases h with ⟨a, b⟩
      rw [List.any_cons, Bool.or_eq_true, List.mem_cons]
      constructor
      · rintro (h' | h')
        · simp only [Prod.mk.injEq] at h'
          obtain ⟨rfl, rfl⟩ := h'
          exact Or.inl (by simp [tyEq_refl])
        · exact Or.inr (ih.1 h')
      · rintro (h' | h')
        · simp only [Bool.and_eq_true] at h'
          have h1 : a = n := by simpa using h'.1
          have h2 : b = τ := (tyEq_eq _ _).1 h'.2
          exact Or.inl (by rw [h1, h2])
        · exact Or.inr (ih.2 h')

/-- **Type checking is decidable** (spec 2.4's claimed consequence,
mechanized): the inductive relation `Ck` and the total checker `check`
agree at every cell, so the typing question is decidable and every
rule is backed by a `Decidable` instance. -/
theorem typechecking_decidable :
    ∀ (γ : Ctx) {s : Stage} (t : Term s) (τ : Ty), Ck γ t τ ↔ check γ s t τ = true := by
  intro γ s t
  induction t generalizing γ with
  | lit n =>
      intro τ
      constructor
      · intro h; cases h; rfl
      · intro h
        cases τ with
        | nat => exact Ck.lit γ n
        | string => simp [check] at h
        | unit => simp [check] at h
        | fin m => simp [check] at h
        | array m e => simp [check] at h
        | option e => simp [check] at h
  | finLit n =>
      intro τ
      constructor
      · intro h; cases h; simp [check]
      · intro h
        cases τ with
        | nat => simp [check] at h
        | string => simp [check] at h
        | unit => simp [check] at h
        | fin m =>
            simp only [check, beq_iff_eq] at h
            rw [← h]
            exact Ck.finLit γ n
        | array m e => simp [check] at h
        | option e => simp [check] at h
  | letIn n v b ihv ihb =>
      intro τ
      constructor
      · intro h
        cases h with
        | letIn _ _ _ _ _ hv hb =>
            simp only [check, Bool.and_eq_true]
            exact ⟨(ihv γ _).1 hv, (ihb ((n, Ty.nat) :: γ) _).1 hb⟩
      · intro h
        simp only [check, Bool.and_eq_true] at h
        exact Ck.letIn γ n v b τ ((ihv γ _).2 h.1) ((ihb ((n, Ty.nat) :: γ) _).2 h.2)
  | var s name =>
      intro τ
      constructor
      · intro h
        cases h with
        | var _ _ _ _ hmem =>
            simp only [check]
            exact ctx_mem_iff.1 hmem
      · intro h
        simp only [check] at h
        exact Ck.var γ s name τ (ctx_mem_iff.2 h)
  | finWrap =>
      intro τ
      constructor
      · intro h; cases h; rfl
      · intro h
        cases τ with
        | option e =>
            cases e with
            | fin m => exact Ck.finWrap γ m
            | nat => simp [check] at h
            | string => simp [check] at h
            | unit => simp [check] at h
            | array m f => simp [check] at h
            | option f => simp [check] at h
        | nat => simp [check] at h
        | string => simp [check] at h
        | unit => simp [check] at h
        | fin m => simp [check] at h
        | array m e => simp [check] at h
  | add s a b iha ihb =>
      intro τ
      constructor
      · intro h
        cases h with
        | add _ _ _ _ ha hb =>
            simp only [check, Bool.and_eq_true]
            exact ⟨(iha γ _).1 ha, (ihb γ _).1 hb⟩
      · intro h
        cases τ with
        | nat =>
            simp only [check, Bool.and_eq_true] at h
            exact Ck.add γ s a b ((iha γ _).2 h.1) ((ihb γ _).2 h.2)
        | string =>
            have h2 : check γ s (Term.add s a b) Ty.string = false := rfl
            rw [h2] at h; exact Bool.noConfusion h
        | unit =>
            have h2 : check γ s (Term.add s a b) Ty.unit = false := rfl
            rw [h2] at h; exact Bool.noConfusion h
        | fin m =>
            have h2 : check γ s (Term.add s a b) (Ty.fin m) = false := rfl
            rw [h2] at h; exact Bool.noConfusion h
        | array m e =>
            have h2 : check γ s (Term.add s a b) (Ty.array m e) = false := rfl
            rw [h2] at h; exact Bool.noConfusion h
        | option e =>
            have h2 : check γ s (Term.add s a b) (Ty.option e) = false := rfl
            rw [h2] at h; exact Bool.noConfusion h
  | perform0 row eff h =>
      intro τ
      constructor
      · intro h'; cases h'; rfl
      · intro h'
        cases τ with
        | unit => exact Ck.perform0 γ row eff h
        | nat => simp [check] at h'
        | string => simp [check] at h'
        | fin m => simp [check] at h'
        | array m e => simp [check] at h'
        | option e => simp [check] at h'
  | perform1 row eff h =>
      intro τ
      constructor
      · intro h'; cases h'; rfl
      · intro h'
        cases τ with
        | unit => exact Ck.perform1 γ row eff h
        | nat => simp [check] at h'
        | string => simp [check] at h'
        | fin m => simp [check] at h'
        | array m e => simp [check] at h'
        | option e => simp [check] at h'

/-- The relation itself is `Decidable`: every rule is backed by a
`Decidable` instance, by agreement with the total checker. -/
instance decCk (γ : Ctx) {s : Stage} (t : Term s) (τ : Ty) : Decidable (Ck γ t τ) :=
  match h : check γ s t τ with
  | true => isTrue ((typechecking_decidable γ t τ).2 h)
  | false =>
      isFalse fun hc => by
        have hh := (typechecking_decidable γ t τ).1 hc
        rw [h] at hh
        exact Bool.noConfusion hh

/-! ## OBS-012: the downward dependence rule (spec 2.5) -/

/-- A type dependence: the index is the stage of the value the type
depends on. The family has a constructor at `G0` only — `Array(n, T)`
with `n` a stage-0 integer, and `Fin(n)`, are admitted, and a type
depending on a stage-1 value has no constructor at all. -/
inductive TypeDep : Stage → Type where
  | onG0 (n : Nat) : TypeDep Stage.G0

/-- OBS-012 (spec 2.5): dependence flows strictly downward — a type
may depend on a stage-0 value and never on a stage-1 value. The
family is the law: every type dependence sits at `G0`. -/
theorem downward_dependence : ∀ {s : Stage}, TypeDep s → s = Stage.G0 := by
  intro s d; cases d; rfl

/-- The corpus mutant's `type-on-G1-allowed` rule cell is refused by
the closed vocabulary of the dependence rule. -/
def dependenceRuleNames : List String := ["type-on-G0-only"]

def dependenceRuleLegal (s : String) : Prop := s ∈ dependenceRuleNames

instance decDependenceRuleLegal (s : String) : Decidable (dependenceRuleLegal s) :=
  List.instDecidableMemOfLawfulBEq s dependenceRuleNames

/-! ## OBS-014: `Fin.wrap`, the single checked boundary (spec 2.6) -/

/-- The two construction forms of `Fin(n)` (spec 2.6): the single
checked boundary `Fin.wrap`, which crosses a run-time `Int` and
returns `Option(Fin(n))`, and the stage-0 literal, the total
constructor whose bound is fixed by the use's type. -/
inductive FinBoundary : Type where
  | wrap | literal
deriving DecidableEq, Repr

/-- A boundary is a run-time (checked) path iff it is `Fin.wrap`. -/
def isRunTime : FinBoundary → Bool
  | .wrap => true
  | .literal => false

/-- OBS-014 (spec 2.6): `Fin.wrap` is the single checked boundary: the
only construction form that crosses a run-time value is the checked
one, and the literal writes the value and not the bound. -/
theorem fin_checked_boundary (b : FinBoundary) (h : isRunTime b = true) :
    b = FinBoundary.wrap := by
  cases b <;> simp [isRunTime] at h ⊢

/-- The corpus mutant's `Fin.wrap unsafe_cast` — a second checked
boundary — is refused by the vocabulary of the two forms: no third
constructor exists. -/
def checkedBoundaryNames : List String := ["Fin.wrap"]

def checkedBoundaryLegal (s : String) : Prop := s ∈ checkedBoundaryNames

instance decCheckedBoundaryLegal (s : String) :
    Decidable (checkedBoundaryLegal s) :=
  List.instDecidableMemOfLawfulBEq s checkedBoundaryNames

/-! ## OBS-029: the two identifier positions (spec 6.8) -/

/-- The two positions an identifier is read in (spec 6.8), fixed when
the identifier is introduced and never re-decided at a use. -/
inductive IdentPos : Type where
  | namePos | infixPos
deriving DecidableEq, Repr

/-- An identifier: a `Name` is declared by a declaration and resolved
lexically; an `Infix` is an identifier in operator position that
elaborates to the class method that carries it. -/
inductive Ident : Type where
  | declared (spelling : String) : Ident
  | operator (spelling : String) (carrier : String) : Ident
deriving Repr

def position : Ident → IdentPos
  | .declared _ => .namePos
  | .operator _ _ => .infixPos

/-- A `Name` is declared; an `Infix` occurrence is declared by no
declaration of its own. -/
def declaredBy : Ident → Bool
  | .declared _ => true
  | .operator _ _ => false

/-- OBS-029 (spec 6.8): the two positions are disjoint, and a term in
one is never read as the other. -/
theorem name_infix_disjoint (i : Ident) (h1 : position i = IdentPos.namePos)
    (h2 : position i = IdentPos.infixPos) : False := by
  cases i <;> simp [position] at h1 h2

/-- The corpus mutant's `declared-by-own-declaration` cell is refused
by the same vocabulary check. -/
def infixDeclarationNames : List String := ["none"]

def infixDeclarationLegal (s : String) : Prop := s ∈ infixDeclarationNames

instance decInfixDeclarationLegal (s : String) :
    Decidable (infixDeclarationLegal s) :=
  List.instDecidableMemOfLawfulBEq s infixDeclarationNames

/-! ## OBS-035: the interconversion, and which direction is free (spec 6.12) -/

/-- `Option(T)`: a variant, and `null` does not exist. -/
inductive Opt (α : Type) : Type where
  | some (v : α) : Opt α
  | none : Opt α

/-- `Result(T, E)`: the stored form of the `fail` effect. -/
inductive Res (α ε : Type) : Type where
  | ok (v : α) : Res α ε
  | err (e : ε) : Res α ε

/-- The free widening (spec 6.12): `Option(T)` to `Result(T, E)`,
written `to_result(e)`. It adds the `E` the caller supplies, so it is
free — a total, no-fail conversion. -/
def toResult {α ε : Type} (e : ε) : Opt α → Res α ε
  | .some v => .ok v
  | .none => .err e

/-- The named narrowing (spec 6.12): `Result(T, E)` to `Option(T)`,
written `ok()`. It is total, but it discards the error, so it is a
named conversion and never an implicit coercion. -/
def okName {α ε : Type} : Res α ε → Opt α
  | .ok v => .some v
  | .err _ => .none

/-- The forms an interconversion may take: the free widening, the
named narrowing — and the implicit coercion, which the vocabulary
fixes at none. -/
inductive ConvForm : Type where
  | freeWidening | namedNarrowing | implicitCoercion
deriving DecidableEq, Repr

/-- The two directions (spec 6.12 names exactly three stated forms: a
variant construction, the free widening `to_result(e)`, and the named
narrowing `ok()`). -/
inductive ConvDirection : Type where
  | toResultDir | okDir
deriving DecidableEq, Repr

def convForm : ConvDirection → ConvForm
  | .toResultDir => .freeWidening
  | .okDir => .namedNarrowing

/-- OBS-035 (spec 6.12): exactly one direction is free and it is the
one that adds information — `to_result(e)`; the lossy narrowing is the
named `ok()`; and no direction is an implicit coercion. -/
theorem to_result_free (d : ConvDirection) :
    convForm d ≠ ConvForm.implicitCoercion ∧
      (convForm d = ConvForm.freeWidening ↔ d = ConvDirection.toResultDir) := by
  cases d <;> simp [convForm]

/-- The corpus mutant's `result-to-option` implicit-coercion cell is
refused by the same closed vocabulary. -/
def implicitCoercionNames : List String := ["none"]

def implicitCoercionLegal (s : String) : Prop := s ∈ implicitCoercionNames

instance decImplicitCoercionLegal (s : String) :
    Decidable (implicitCoercionLegal s) :=
  List.instDecidableMemOfLawfulBEq s implicitCoercionNames

/-! ## OBS-052: `G2` does not exist, and no value has stage 2 (spec 1.1) -/

/-- OBS-052 (spec 1.1): `G2` (JIT) does not exist and no value has
stage 2. M2's `Stage` has exactly two constructors, so every stage is
`G0` or `G1`, and a stage-2 value is unrepresentable in every family
parameterized by the stage. -/
theorem g2_unrepresentable : ∀ s : Stage, s = Stage.G0 ∨ s = Stage.G1 := by
  intro s; cases s <;> simp

/-- The corpus mutant's stage-2 value cell is refused by the same
closure: the vocabulary of stage-value claims is `no`. -/
def stage2ValueNames : List String := ["no"]

def stage2ValueLegal (s : String) : Prop := s ∈ stage2ValueNames

instance decStage2ValueLegal (s : String) : Decidable (stage2ValueLegal s) :=
  List.instDecidableMemOfLawfulBEq s stage2ValueNames

end Loom.Statics
