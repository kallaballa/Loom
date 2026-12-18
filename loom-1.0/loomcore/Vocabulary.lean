/- Loom 1.1 M2 — the vocabulary registries of spec sections 2.8 and 2.11,
mechanized.

The normative artifact of OBS-016 (the six atom-reflex words, each with
exactly one meaning) and OBS-019 (the `image` sense at epoch `binary`).
A word is its constructor: one word, one meaning, by construction, and
the retired name `typeclass` and the non-member `emit` are refused. -/
import Lattice

open Loom.Lattice

namespace Loom.Vocabulary

/-! ## OBS-016: the atom-reflex vocabulary of spec 2.8 -/

/-- The six registered words, one constructor each (spec 2.8): `atom`,
`instruction`, `reflex`, `tag`, `fact`, `trait`. -/
inductive AtomReflexWord : Type where
  | atom | instruction | reflex | tag | fact | trait
deriving DecidableEq, Repr

/-- The one meaning each registered word carries (spec 2.8): an interned
symbol; the reflex of a unit; a compile-time expansion of an atom; a
reflex's discriminant; a checked property a unit witnesses; a record of
functions (the one mechanism of D-4, whose surface keyword is `class`). -/
inductive Meaning : Type where
  | internedSymbol
  | unitReflex
  | atomExpansion
  | reflexDiscriminant
  | checkedProperty
  | functionRecord
deriving DecidableEq, Repr

def wordName : AtomReflexWord → String
  | .atom => "atom"
  | .instruction => "instruction"
  | .reflex => "reflex"
  | .tag => "tag"
  | .fact => "fact"
  | .trait => "trait"

/-- The bijection word ↔ meaning: each word carries exactly one meaning,
and each meaning is carried by exactly one word (OBS-016). -/
def meaningOf : AtomReflexWord → Meaning
  | .atom => .internedSymbol
  | .instruction => .unitReflex
  | .reflex => .atomExpansion
  | .tag => .reflexDiscriminant
  | .fact => .checkedProperty
  | .trait => .functionRecord

/-- The inverse of the bijection. -/
def wordOfMeaning : Meaning → AtomReflexWord
  | .internedSymbol => .atom
  | .unitReflex => .instruction
  | .atomExpansion => .reflex
  | .reflexDiscriminant => .tag
  | .checkedProperty => .fact
  | .functionRecord => .trait

theorem vocab_bijection :
    (∀ w, wordOfMeaning (meaningOf w) = w) ∧ (∀ m, meaningOf (wordOfMeaning m) = m) := by
  constructor <;> intro x <;> cases x <;> rfl

theorem vocab_one_meaning (w : AtomReflexWord) (m : Meaning) (h1 h2 : meaningOf w = m) :
    h1 = h2 := rfl

/-- The registered word set is closed: every word is one of the six. -/
def atomReflexWords : List AtomReflexWord :=
  [.atom, .instruction, .reflex, .tag, .fact, .trait]

theorem words_closed : ∀ w : AtomReflexWord, w ∈ atomReflexWords := by
  intro w; cases w <;> simp [atomReflexWords]

/-- The retired name of spec 2.8: `typeclass` names nothing registered. -/
def retiredName : String := "typeclass"

theorem retired_is_no_word (w : AtomReflexWord) : wordName w ≠ retiredName := by
  cases w <;> decide

/-- `emit` is an effect and never a reflex (spec 2.8): it is not a
registered word. -/
theorem emit_is_not_a_word (w : AtomReflexWord) : wordName w ≠ "emit" := by
  cases w <;> decide

/-- OBS-016's decidable checker: a registry list carries the bijection
iff no word is registered twice (a second registration is the second
meaning the law refuses). -/
def registryBijection : List AtomReflexWord → Bool
  | [] => true
  | w :: ws => !(ws.contains w) && registryBijection ws

def registryCarriesBijection (ws : List AtomReflexWord) : Prop :=
  registryBijection ws = true

instance decRegistryCarriesBijection (ws : List AtomReflexWord) :
    Decidable (registryCarriesBijection ws) := instDecidableEqBool _ _

/-! ## OBS-019: the image vocabulary of spec 2.11 -/

/-- **An `image` is the emitted artifact** of a build (spec 2.11). The
image exists at epoch `binary` — the emitted artifact before a process
starts — and is never a memory image (the superseded sense). -/
def imageEpoch : Epoch := Epoch.binary
def imageSense : String := "emitted artifact"
def imageSuperseded : String := "memory image"

theorem image_at_binary : imageEpoch = Epoch.binary := rfl

/-- The process-epoch reading of the corpus mutant is refused: the image
is the emitted artifact at epoch `binary`, not a cell a process reads. -/
theorem image_is_not_at_process : imageEpoch ≠ Epoch.process := by decide

theorem image_is_never_a_memory_image : imageSense ≠ imageSuperseded := by decide

end Loom.Vocabulary
