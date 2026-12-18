/- Loom 1.1 M2 — the trust lattice of spec sections 1.2–1.8, mechanized.

The normative artifact of OBS-001 (levels closed, `levelOf` total), OBS-003
(Theorem 1.1, `stage_uniformity`), OBS-004 (refcount classes), OBS-005
(epochs), OBS-006 (Theorem 1.2, `closure_by_construction`) and OBS-050
(the `D`/`U` dichotomy and the monotone execution-tier grid).

Every closed set below is an inductive type, so a sixth level, a fourth
refcount class, a fifth epoch, a tenth tier or a stage `G2` is not merely
refused — it is unrepresentable. -/
namespace Loom.Lattice

/-- The two stages of spec 1.1. `G2` (JIT) has no constructor: it does
not exist and is unrepresentable (D-13). -/
inductive Stage : Type where
  | G0
  | G1
deriving DecidableEq, Repr

/-- The five compilation levels of spec 1.2. The type itself is the
closed set: a sixth level is unrepresentable. -/
inductive Level : Type where
  | A | B | C | D | E
deriving DecidableEq, Repr

/-- The three refcount classes of spec 1.4. -/
inductive Refclass : Type where
  | all | M_own | M_deps
deriving DecidableEq, Repr

/-- The four epochs of spec 1.5. -/
inductive Epoch : Type where
  | compilation | binary | process | execution
deriving DecidableEq, Repr

/-- The closed three-word verification-strength set of spec 1.8. -/
inductive Strength : Type where
  | strong | checked | trustedHost
deriving DecidableEq, Repr

/-- The `D`/`U` dichotomy of spec 1.7: global levels versus user levels. -/
inductive Family : Type where
  | D | U
deriving DecidableEq, Repr

/-- The nine rungs of the execution-tier grid of spec 1.8. -/
inductive Tier : Type where
  | T0 | T1 | T2 | T3 | T4 | T5 | T6 | T7 | T8
deriving DecidableEq, Repr

/-- The trust gates of spec section 8 the tiers cross, g0–g7. -/
inductive Gate : Type where
  | g0 | g1 | g2 | g3 | g4 | g5 | g6 | g7
deriving DecidableEq, Repr

/-! ## The universes of the closed sets, with their closure theorems -/

def stages : List Stage := [Stage.G0, Stage.G1]
def levels : List Level := [Level.A, Level.B, Level.C, Level.D, Level.E]
def refclasses : List Refclass := [Refclass.all, Refclass.M_own, Refclass.M_deps]
def epochs : List Epoch := [Epoch.compilation, Epoch.binary, Epoch.process, Epoch.execution]
def strengths : List Strength := [Strength.strong, Strength.checked, Strength.trustedHost]
def families : List Family := [Family.D, Family.U]
def tiers : List Tier := [Tier.T0, Tier.T1, Tier.T2, Tier.T3, Tier.T4, Tier.T5, Tier.T6, Tier.T7, Tier.T8]

theorem stages_closed : ∀ s : Stage, s ∈ stages := by
  intro s; cases s <;> simp [stages]

theorem levels_closed : ∀ l : Level, l ∈ levels := by
  intro l; cases l <;> simp [levels]

theorem refclasses_closed : ∀ c : Refclass, c ∈ refclasses := by
  intro c; cases c <;> simp [refclasses]

theorem epochs_closed : ∀ e : Epoch, e ∈ epochs := by
  intro e; cases e <;> simp [epochs]

theorem strengths_closed : ∀ s : Strength, s ∈ strengths := by
  intro s; cases s <;> simp [strengths]

theorem families_closed : ∀ f : Family, f ∈ families := by
  intro f; cases f <;> simp [families]

theorem tiers_closed : ∀ t : Tier, t ∈ tiers := by
  intro t; cases t <;> simp [tiers]

/-! ## OBS-001: `levelOf` is total and lands in the closed five -/

/-- The kinds of reference a declaration's content consists of (spec 1.2). -/
inductive RefKind : Type where
  | typeFacts
  | exportedSignature
  | definitionBody
  | linkUnit
deriving DecidableEq, Repr

/-- A declaration: its largest reference kind fixes its level (spec 1.2),
its refcount class is the restriction of spec 1.4 (an emitted structural-
hash key another declaration may name makes it `M_own`; naming an
externally-visible symbol makes it `M_deps`), and its epoch is one of the
four moments of spec 1.5. -/
structure Decl : Type where
  kind : RefKind
  namesStructuralHashKey : Bool
  namesExternalSymbol : Bool
  epoch : Epoch
deriving Repr

/-- The level of a reference kind: type-level facts are `A`, an exported
signature adds `B`, a definition body adds `C`, and link adds `E`
(spec 1.2's content sets). -/
def levelOfKind : RefKind → Level
  | .typeFacts => .A
  | .exportedSignature => .B
  | .definitionBody => .C
  | .linkUnit => .E

/-- OBS-001: every declaration's level is one of the closed five. The
function is total by exhaustive case analysis, and its codomain is the
closed type, so no declaration can fall outside the lattice. -/
def levelOf : Decl → Level := fun d => levelOfKind d.kind

theorem levelOf_closed (d : Decl) : levelOf d ∈ levels := by
  cases d with
  | mk k _ _ _ => cases k <;> simp [levels, levelOf, levelOfKind]

/-- OBS-001's decidable checker over names: a string is a legal level
name iff it names one of the closed five. -/
def levelName : Level → String
  | .A => "A" | .B => "B" | .C => "C" | .D => "D" | .E => "E"

def levelNames : List String := levels.map levelName

def levelLegal (s : String) : Prop := s ∈ levelNames

instance decLevelLegal (s : String) : Decidable (levelLegal s) :=
  List.instDecidableMemOfLawfulBEq s levelNames

/-! ## OBS-004: the refcount classes are closed and disjoint -/

/-- The refcount class of a declaration (spec 1.4): `M_own` if its emitted
text carries a structural-hash key another declaration may name, `M_deps`
if it names an externally-visible symbol, `all` otherwise. -/
def refclassOf : Decl → Refclass
  | ⟨_, true, _, _⟩ => .M_own
  | ⟨_, false, true, _⟩ => .M_deps
  | ⟨_, false, false, _⟩ => .all

theorem refclassOf_closed (d : Decl) : refclassOf d ∈ refclasses := by
  cases d <;> rename_i k h1 h2 e <;> cases h1 <;> cases h2 <;> simp [refclasses, refclassOf]

theorem refclassOf_disjoint (d : Decl) :
    refclassOf d = .all ∨ refclassOf d = .M_own ∨ refclassOf d = .M_deps := by
  cases d <;> rename_i k h1 h2 e <;> cases h1 <;> cases h2 <;> simp [refclassOf]

/-- OBS-004's decidable checker over names: a string is a legal refcount
class name iff it names one of the closed three. -/
def refclassName : Refclass → String
  | .all => "all" | .M_own => "M_own" | .M_deps => "M_deps"

def refclassNames : List String := refclasses.map refclassName

def refclassLegal (s : String) : Prop := s ∈ refclassNames

instance decRefclassLegal (s : String) : Decidable (refclassLegal s) :=
  List.instDecidableMemOfLawfulBEq s refclassNames

/-! ## OBS-005: the epochs are closed -/

/-- OBS-005: every declaration's epoch is one of the closed four — the
type is the closed set, and every declaration carries its epoch. -/
theorem epochOf_closed (d : Decl) : d.epoch ∈ epochs := by
  cases d <;> rename_i _ _ _ e <;> cases e <;> simp [epochs]

/-- OBS-005's decidable checker over names. -/
def epochName : Epoch → String
  | .compilation => "compilation" | .binary => "binary"
  | .process => "process" | .execution => "execution"

def epochNames : List String := epochs.map epochName

def epochLegal (s : String) : Prop := s ∈ epochNames

instance decEpochLegal (s : String) : Decidable (epochLegal s) :=
  List.instDecidableMemOfLawfulBEq s epochNames

/-! ## OBS-006 / spec 1.2: the content sets of the levels -/

/-- The content items a unit can contain (spec 1.2): type-level facts,
exported signatures, definition bodies, and link. -/
inductive ContentItem : Type where
  | types | signatures | bodies | link
deriving DecidableEq, Repr

def contentName : ContentItem → String
  | .types => "types" | .signatures => "signatures"
  | .bodies => "bodies" | .link => "link"

/-- The content set of each level (spec 1.2): each level is the set of a
declaration's content that is present when a unit is checked. -/
def contentOf : Level → List ContentItem
  | .A => [.types]
  | .B => [.types, .signatures]
  | .C => [.types, .signatures, .bodies]
  | .D => [.types, .signatures, .bodies]
  | .E => [.types, .signatures, .bodies, .link]

/-- The content chain is closed under referenced content: each level's
content set contains the previous level's (the model's `level-closed`
law, spec 1.2). -/
theorem content_chain_closed : ∀ l : Level,
    match l with
    | .A => True
    | .B => contentOf .A ⊆ contentOf .B
    | .C => contentOf .B ⊆ contentOf .C
    | .D => contentOf .C ⊆ contentOf .D
    | .E => contentOf .D ⊆ contentOf .E := by
  intro l
  cases l with
  | A => trivial
  | B => first
    | simp [contentOf]
    | intro x hx; cases hx <;> simp [contentOf]
  | C => first
    | simp [contentOf]
    | intro x hx; cases hx <;> simp [contentOf]
  | D => first
    | simp [contentOf]
    | intro x hx; cases hx <;> simp [contentOf]
  | E => first
    | simp [contentOf]
    | intro x hx; cases hx <;> simp [contentOf]

/-! ## OBS-003: the truth-table and Theorem 1.1 -/

/-- The truth-table `T[level][stage]` (spec 1.3) as a total boolean
function over the closed boolean set: every level is a set of
compile-time content, so every level covers `G0` and none introduces a
`G1` check. -/
def T : Level → Stage → Bool
  | _, .G0 => true
  | _, .G1 => false

/-- The `yes` reading of a cell: the level covers the stage. -/
def covers (l : Level) (s : Stage) : Prop := T l s = true

/-- Every cell of `T` is backed by a Decidable instance over the closed
boolean set (spec 1.3's closed-boolean law; OBS-002's mechanization). -/
instance decCovers (l : Level) (s : Stage) : Decidable (covers l s) :=
  instDecidableEqBool (T l s) true

instance decNotCovers (l : Level) (s : Stage) : Decidable (¬ covers l s) :=
  match decCovers l s with
  | isTrue h => isFalse (fun nh => nh h)
  | isFalse nh => isTrue nh

/-- **Theorem 1.1 (stage-uniformity of the levels).** Every level `A…E`
is checked at `G0` and none of them introduces a `G1` check, so the
`G1` column is `no` for every row (spec 1.3). -/
theorem stage_uniformity : ∀ l : Level, ¬ covers l Stage.G1 := by
  intro l; cases l <;> decide

/-! ## OBS-006: Theorem 1.2, closure by construction -/

/-- A unit checked at level `l`. Closure is a property of what the unit
contains: the `closed` field is part of the construction, not the
outcome of an analysis that could fail (spec 1.6). -/
structure UnitAt (l : Level) : Type where
  deps : List ContentItem
  closed : ∀ c ∈ deps, c ∈ contentOf l

/-- **Theorem 1.2 (closure by construction).** For every level L in
`A…E`, the content of a unit at level L cannot depend on content outside
L's unit (spec 1.6). -/
theorem closure_by_construction (l : Level) (u : UnitAt l) (c : ContentItem)
    (h : c ∈ u.deps) : c ∈ contentOf l :=
  u.closed c h

/-- A level-`A` unit cannot read a body: `bodies` is not part of `A`'s
content set, so the read the spec's proof names is refused by the
construction itself. -/
theorem level_A_reads_no_body : ContentItem.bodies ∉ contentOf Level.A := by
  simp [contentOf]

/-! ## OBS-050: the dichotomy and the execution-tier grid -/

/-- The two families of the dichotomy are distinct (spec 1.7): the global
levels `A…E` are legal precisely where the language forbids authoring-time
evaluation, and user levels remain possible for that reason. -/
theorem dichotomy_distinct : Family.D ≠ Family.U := by decide

/-- The decoder verification strength of each tier (spec 1.8). T4 is
the grid's fixed point: the embedded target that compiles itself is
`strong` where the hosted rungs around it weaken. -/
def strengthOf : Tier → Strength
  | .T0 | .T1 | .T2 | .T4 => .strong
  | .T3 | .T7 | .T8 => .trustedHost
  | .T5 | .T6 => .checked

theorem strengthOf_closed (t : Tier) : strengthOf t ∈ strengths := by
  cases t <;> simp [strengths, strengthOf]

/-- No tier generates code at run time (D-5): the stage column is `G0`
for every row. -/
def stageOfTier : Tier → Stage := fun _ => .G0

theorem tier_stage_uniform (t : Tier) : stageOfTier t = Stage.G0 := rfl

/-- The trust gates each tier crosses (spec 1.8). T0 crosses none. -/
def gatesOf : Tier → List Gate
  | .T0 => []
  | .T1 => [.g0]
  | .T2 => [.g0, .g1]
  | .T3 | .T4 => [.g0, .g1, .g2]
  | .T5 => [.g0, .g1, .g2, .g3]
  | .T6 => [.g0, .g1, .g2, .g3, .g4, .g5]
  | .T7 => [.g0, .g1, .g2, .g3, .g4, .g5, .g6]
  | .T8 => [.g0, .g1, .g2, .g3, .g4, .g5, .g6, .g7]

theorem gatesOf_closed (t : Tier) : ∀ g ∈ gatesOf t, g ∈
    [Gate.g0, Gate.g1, Gate.g2, Gate.g3, Gate.g4, Gate.g5, Gate.g6, Gate.g7] := by
  cases t <;> intro g h <;> cases g <;> simp_all [gatesOf]

/-- **The grid is monotone** (spec 1.8): each tier's gate set is
contained in the next tier's. -/
theorem tier_monotone :
    (∀ g, g ∈ gatesOf .T0 → g ∈ gatesOf .T1) ∧
    (∀ g, g ∈ gatesOf .T1 → g ∈ gatesOf .T2) ∧
    (∀ g, g ∈ gatesOf .T2 → g ∈ gatesOf .T3) ∧
    (∀ g, g ∈ gatesOf .T3 → g ∈ gatesOf .T4) ∧
    (∀ g, g ∈ gatesOf .T4 → g ∈ gatesOf .T5) ∧
    (∀ g, g ∈ gatesOf .T5 → g ∈ gatesOf .T6) ∧
    (∀ g, g ∈ gatesOf .T6 → g ∈ gatesOf .T7) ∧
    (∀ g, g ∈ gatesOf .T7 → g ∈ gatesOf .T8) := by
  refine ⟨?_, ?_, ?_, ?_, ?_, ?_, ?_, ?_⟩ <;>
    intro g h <;> cases g <;> simp [gatesOf] at h ⊢

/-- OBS-050's decidable checker: a tier's gate set is contained in a
claimed successor gate set. -/
def tierMonotoneAt (t : Tier) (claimed : List Gate) : Prop :=
  (gatesOf t).all (fun g => claimed.contains g) = true

instance decTierMonotoneAt (t : Tier) (claimed : List Gate) :
    Decidable (tierMonotoneAt t claimed) := instDecidableEqBool _ _

end Loom.Lattice
