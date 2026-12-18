/- Loom 1.1 M3 — the nine effects of spec section 6.10, mechanized.

The normative artifact of OBS-030 (the closed nine, D-47), OBS-013 and
OBS-027 (the stage-0 subset, closed at `emit` and `fail`), OBS-032 (a
function with no effect row is pure, and the checker enforces the
absence) and OBS-033 (an effect performed and omitted from the row is
refused). The type is the closed set: a tenth effect is not merely
refused — it is unrepresentable. -/

import Lattice

namespace Loom.Effects

open Loom.Lattice

/-! ## OBS-030: the closed nine -/

/-- The nine effects of spec 6.10 (D-47). `emit` appends a closed
declaration, `fail` raises a typed error up the row, `alloc` takes the
allocator parameter, `async` suspends to the scheduler, `net`, `io`,
`native` and `gpu` reach their capability paths, and `yield` produces a
value to the enclosing handler. -/
inductive Effect : Type where
  | emit | fail | alloc | async | net | io | native | gpu | yield
deriving DecidableEq, Repr

/-- The registered nine, in the table's order. -/
def effects : List Effect :=
  [Effect.emit, Effect.fail, Effect.alloc, Effect.async, Effect.net,
   Effect.io, Effect.native, Effect.gpu, Effect.yield]

def effectName : Effect → String
  | .emit => "emit"
  | .fail => "fail"
  | .alloc => "alloc"
  | .async => "async"
  | .net => "net"
  | .io => "io"
  | .native => "native"
  | .gpu => "gpu"
  | .yield => "yield"

def effectNames : List String := effects.map effectName

theorem effects_closed : ∀ e : Effect, e ∈ effects := by
  intro e; cases e <;> simp [effects]

/-- OBS-030's decidable checker over names: a string is an effect name
iff it names one of the closed nine. -/
def effectLegal (s : String) : Prop := s ∈ effectNames

instance decEffectLegal (s : String) : Decidable (effectLegal s) :=
  List.instDecidableMemOfLawfulBEq s effectNames

/-- The stage cell of each effect (spec 6.10): `emit` is stage 0,
`fail` is stage 0 and stage 1, the other seven are stage 1. -/
def stagesOf : Effect → List Stage
  | .emit => [Stage.G0]
  | .fail => [Stage.G0, Stage.G1]
  | _ => [Stage.G1]

/-- The arity cell of each effect (spec 6.10): `fail` takes the error
type, `yield` takes the produced type, the other seven are nullary. -/
def arityOf : Effect → Nat
  | .fail => 1
  | .yield => 1
  | _ => 0

/-- The legality cell of each effect (spec 6.10): where the effect is
legal — a stage-0 function only, a run-time function only, or a
function that declares the row. -/
inductive Legality : Type where
  | stage0Function | runTimeFunction | rowDeclaringFunction
deriving DecidableEq, Repr

def legalityOf : Effect → Legality
  | .emit => .stage0Function
  | .fail => .rowDeclaringFunction
  | .yield => .rowDeclaringFunction
  | _ => .runTimeFunction

def legalityName : Legality → String
  | .stage0Function => "stage-0-function"
  | .runTimeFunction => "run-time-function"
  | .rowDeclaringFunction => "row-declaring-function"

/-- The row form of each effect (spec 6.10): the two carried forms and
the seven nullary spellings. -/
def rowForm : Effect → String
  | .fail => "fail(E)"
  | .yield => "yield(T)"
  | e => effectName e

/-- Every cell of the table is backed by a Decidable instance over its
closed vocabulary: the stage names, the arities and the legalities are
each a closed set the checker decides membership in. -/
def stageNames : List String := ["G0", "G1"]

def stageCellLegal (s : String) : Prop := s ∈ stageNames

instance decStageCellLegal (s : String) : Decidable (stageCellLegal s) :=
  List.instDecidableMemOfLawfulBEq s stageNames

def arityStrings : List String := ["0", "1"]

def arityCellLegal (s : String) : Prop := s ∈ arityStrings

instance decArityCellLegal (s : String) : Decidable (arityCellLegal s) :=
  List.instDecidableMemOfLawfulBEq s arityStrings

def legalityStrings : List String :=
  ["stage-0-function", "run-time-function", "row-declaring-function"]

def legalityCellLegal (s : String) : Prop := s ∈ legalityStrings

instance decLegalityCellLegal (s : String) : Decidable (legalityCellLegal s) :=
  List.instDecidableMemOfLawfulBEq s legalityStrings

/-- The four cells of one effect's table row, as the model records
them: stage set, arity, legality, row form. -/
def tableCells (e : Effect) : List String :=
  (stagesOf e).map (fun s => match s with
    | Stage.G0 => "G0" | Stage.G1 => "G1")
  ++ [toString (arityOf e), legalityName (legalityOf e), rowForm e]

/-- The table itself, one row per effect, closed over the nine. -/
def tableRows : List (List String) := effects.map tableCells

/-- A row of effect cells is a row of the table iff it is one of the
nine — a tenth effect's row is refused by this very checker. -/
def effectRowLegal (cells : List String) : Prop := cells ∈ tableRows

instance decEffectRowLegal (cells : List String) : Decidable (effectRowLegal cells) :=
  List.instDecidableMemOfLawfulBEq cells tableRows

/-! ## OBS-013 and OBS-027: the stage-0 subset is closed at emit and fail -/

/-- Exactly two of the nine are stage-0 effects, and they are `emit`
and `fail` (spec 6.10, D-20). -/
def stage0Effects : List Effect := [Effect.emit, Effect.fail]

def stage0EffectNames : List String := ["emit", "fail"]

theorem stage0_effects_closed : ∀ e ∈ stage0Effects, e ∈ effects := by
  intro e h
  rcases List.mem_cons.1 h with rfl | h'
  · simp [effects]
  · rcases List.mem_singleton.1 h' with rfl
    simp [effects]

/-- The stage-0 cell checker (OBS-027): a string names a stage-0
effect iff it names one of the closed two. A third stage-0 effect is
refused here, by this checker. -/
def stage0NameLegal (s : String) : Prop := s ∈ stage0EffectNames

instance decStage0NameLegal (s : String) : Decidable (stage0NameLegal s) :=
  List.instDecidableMemOfLawfulBEq s stage0EffectNames

/-- `isStage0` decides the stage-0 subset: `emit` and `fail`, and no
other effect. -/
def isStage0 : Effect → Bool
  | .emit => true
  | .fail => true
  | _ => false

theorem isStage0_iff (e : Effect) :
    isStage0 e = true ↔ e = Effect.emit ∨ e = Effect.fail := by
  cases e <;> simp [isStage0]

/-- OBS-013's checker: a module-level `let` evaluates inside stage-0
evaluation, so its effects are the stage-0 two and no other (spec 2.5,
D-20). The row it may reach is exactly `emit, fail`. -/
def letRow : List String := ["emit", "fail"]

def letRowCheck : List String → Bool
  | ["emit", "fail"] => true
  | _ => false

def letRowLegal (row : List String) : Prop := letRowCheck row = true

instance decLetRowLegal (row : List String) : Decidable (letRowLegal row) :=
  instDecidableEqBool _ _

/-! ## OBS-032 and OBS-033: purity by omission, and the refused omission -/

/-- A function of the core: the effects its row declares, the effects
it performs, and the law that every effect it performs is listed in its
row (spec 6.10: every effect a function performs is listed in that
function's row). The `closed` field is part of the construction: a
function whose row omits a performed effect is not merely rejected by
an analysis — it cannot be built. -/
structure Fun : Type where
  row : List Effect
  performs : List Effect
  closed : ∀ e ∈ performs, e ∈ row
deriving Repr

/-- OBS-032 (spec 6.10): a function with no effect row is pure. The
absence of a row is a machine-checked purity claim — the checker
enforces the absence, so a function that performs any effect with no
row is refused, and nothing it performs can survive. -/
theorem row_empty_is_pure (f : Fun) (hrow : f.row = []) : f.performs = [] := by
  cases hp : f.performs with
  | nil => rfl
  | cons e t =>
      have h1 : e ∈ f.performs := by rw [hp]; simp
      have h2 := f.closed e h1
      rw [hrow] at h2
      exact absurd h2 (by simp)

/-- OBS-033 (spec 6.10): an effect performed and omitted from the row
is refused. The refusal is the construction itself: a row that omits a
performed effect proves `e ∈ row` and `e ∉ row` at once, so no such
function exists. -/
theorem row_omission_refused (row performs : List Effect) (e : Effect)
    (h1 : e ∈ performs) (h2 : e ∉ row)
    (c : ∀ x ∈ performs, x ∈ row) : False := h2 (c e h1)

/-- The boolean equality of the closed nine, for the row-honesty
checker below. -/
def beqEffect : Effect → Effect → Bool
  | .emit, .emit => true
  | .fail, .fail => true
  | .alloc, .alloc => true
  | .async, .async => true
  | .net, .net => true
  | .io, .io => true
  | .native, .native => true
  | .gpu, .gpu => true
  | .yield, .yield => true
  | _, _ => false

theorem beqEffect_eq (a b : Effect) : beqEffect a b = true ↔ a = b := by
  cases a <;> cases b <;> simp [beqEffect]

theorem beqEffect_refl (e : Effect) : beqEffect e e = true := by
  cases e <;> rfl

theorem rowMemberOfBool {row : List Effect} {e : Effect}
    (h : row.any (fun r => beqEffect r e) = true) : e ∈ row := by
  rcases List.any_eq_true.1 h with ⟨r, hr, hbeq⟩
  have : r = e := (beqEffect_eq r e).1 hbeq
  exact this ▸ hr

theorem boolMemberOfRow {row : List Effect} {e : Effect}
    (h : e ∈ row) : row.any (fun r => beqEffect r e) = true := by
  induction row with
  | nil => exact absurd h (by simp)
  | cons a t ih =>
      rcases List.mem_cons.1 h with rfl | h'
      · simp only [List.any_cons, beqEffect_refl, Bool.true_or]
      · simp only [List.any_cons, Bool.or_eq_true]
        exact Or.inr (ih h')

/-- The row-honesty checker behind OBS-033: a row is honest iff every
performed effect is listed. Applied to a row that omits a performed
effect it decides `false`. -/
def rowHonest : List Effect → List Effect → Bool
  | _, [] => true
  | row, e :: t => row.any (fun r => beqEffect r e) && rowHonest row t

def omissionRefused (row performs : List Effect) : Prop :=
  rowHonest row performs = true

instance decOmissionRefused (row performs : List Effect) :
    Decidable (omissionRefused row performs) := instDecidableEqBool _ _

/-- The checker and the construction agree: the boolean row-honesty
checker holds exactly when every performed effect is a member of the
row. -/
theorem rowHonest_iff (row performs : List Effect) :
    rowHonest row performs = true ↔ ∀ e ∈ performs, e ∈ row := by
  induction performs with
  | nil => simp [rowHonest]
  | cons e t ih =>
      constructor
      · intro h x hx
        rw [rowHonest, Bool.and_eq_true] at h
        rcases List.mem_cons.1 hx with rfl | hx'
        · exact rowMemberOfBool h.1
        · exact ih.1 h.2 x hx'
      · intro h
        rw [rowHonest, Bool.and_eq_true]
        refine ⟨boolMemberOfRow (h e (List.mem_cons_self e t)), ?_⟩
        exact ih.2 (fun x hx => h x (List.mem_cons.2 (Or.inr hx)))

/-- The purity-by-omission vocabulary (spec 6.10): a function with no
effect row is pure, and the checker enforces the absence. The closed
vocabulary of the claim is `pure`; the corpus mutant's
`impure-allowed` reading is refused here. -/
def purityClaimNames : List String := ["pure"]

def purityClaimLegal (s : String) : Prop := s ∈ purityClaimNames

instance decPurityClaimLegal (s : String) : Decidable (purityClaimLegal s) :=
  List.instDecidableMemOfLawfulBEq s purityClaimNames

/-- The omission policy vocabulary (spec 6.10): an effect performed
and omitted from the row is refused — a defect, not a dialect
choice. The closed vocabulary of the policy is `refused`; the corpus
mutant's `permitted` reading is refused here. -/
def omissionPolicyNames : List String := ["refused"]

def omissionPolicyLegal (s : String) : Prop := s ∈ omissionPolicyNames

instance decOmissionPolicyLegal (s : String) : Decidable (omissionPolicyLegal s) :=
  List.instDecidableMemOfLawfulBEq s omissionPolicyNames

end Loom.Effects
