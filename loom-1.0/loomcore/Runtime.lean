/- Loom 1.1 M3 — the two runtime interfaces of spec section 7, as
explicit parameters.

The runtime is exactly two interfaces, a scheduler and an allocator,
and no third runtime interface exists (D-48). Each is parameterized by
exactly one type parameter and returns exactly one value of that
parameter's type; neither takes an effect row, and neither may be used
inside a stage-0 effect row (D-20). The language defines no evaluator
(D-5), so an interface is a parameter of a program and never a
construct of the language: both are registered in the axiom register
per D-62 (`evidence/plan/axioms.tsv`), to be satisfied by an
implementation and never modeled in Lean beyond their shape. -/

import Lattice
import Effects

namespace Loom.Runtime

open Loom.Lattice Loom.Effects

/-- The scheduler interface of section 7.1: the handler installed at
the top of the stack, the handler of the `async` effect. Its one type
parameter is the task value a handler can resume, and it returns
exactly one value of that type. -/
axiom runtime_scheduler_interface : (Task : Type) → Task → Task

/-- The allocator interface of section 7.2: a stage-0 parameter with a
global default. Its one type parameter is the block type it hands
out, and it returns exactly one value of that type. -/
axiom runtime_allocator_interface : (Block : Type) → Block → Block

/-- The registered interfaces, exactly two and no third (spec 7,
D-48). -/
def runtimeInterfaceNames : List String := ["scheduler", "allocator"]

theorem runtime_interfaces_are_two (s : String)
    (h : s ∈ runtimeInterfaceNames) : s = "scheduler" ∨ s = "allocator" := by
  rcases List.mem_cons.1 h with rfl | h'
  · exact Or.inl rfl
  · exact Or.inr (List.mem_singleton.1 h')

/-- OBS-041's decidable checker: a list of interface names is the
registered pair iff it is exactly the two. A third interface is
refused by this checker. -/
def runtimeIdsCheck : List String → Bool
  | ["scheduler", "allocator"] => true
  | _ => false

def runtimeIdsLegal (names : List String) : Prop :=
  runtimeIdsCheck names = true

instance decRuntimeIdsLegal (names : List String) :
    Decidable (runtimeIdsLegal names) := instDecidableEqBool _ _

/-- Neither interface takes an effect row, and neither appears in a
stage-0 effect row: the runtime interfaces are not effects at all, and
the stage-0 subset is closed at `emit` and `fail` (D-20). -/
theorem runtime_never_in_stage0_row (e : Effect)
    (h : isStage0 e = true) :
    effectName e ≠ "scheduler" ∧ effectName e ≠ "allocator" := by
  cases e <;> simp [isStage0, effectName] at h ⊢

end Loom.Runtime
