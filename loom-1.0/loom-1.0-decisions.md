# Loom 1.0 — Decision Log

Every entry carries a Status, a Decision, a Rationale, and at least one Rejected alternative.
Entries D-1 to D-12 are the source document's twelve decisions, restated from the clauses the
specification carries (the source draft is the authority where wording differs). Entries D-13 to
D-46 are the specification's own. Entries D-47 to D-57 are the validated revision's (2026-12-17). Entries D-58 to D-65
are the machine-validated implementation plan's (ratified by the owner on 2026-12-17).
An entry marked OPEN records a charge a pending task owns; it states no obligation yet.

## D-0: the surface dialect D0
Status: CLOSED (ratified 2026-12-12, "I sign all 13")
Decision: one surface form per construct; the 14-row dialect table of `loom-1.0-syntax.md` §dialect is normative, including the five ratified proposals (patterns, let/var, string interpolation, closures, comments).
Rationale: "one way to do each thing" (draft §1 Goal 1); a dialect with two forms for one construct makes every worked example ambiguous.
Rejected: two spellings per construct; indentation-sensitive blocks.

## D-1: the standing goals
Status: CLOSED
Decision: the draft's §1 goals (one way to do each thing; remove the old before adding the new; determinism of the emitted program; readability without a compiler) are the aims every later decision cites.
Rationale: a decision log without its goal set is a list of answers with no questions.
Rejected: a goal list that grows silently after ratification.

## D-2: total hygiene
Status: CLOSED
Decision: macro hygiene is total, with no escape hatch; an unhygienic need is served by declaring the wanted ambient bindings in the environment row.
Rationale: an escape from hygiene is an unmarked capture and cannot be checked.
Rejected: an escape hatch for unhygienic macros.

## D-3: emission is a pure function of the source
Status: CLOSED
Decision: `emit` is the one code-generation mechanism; the emitted program is a pure function of the source; forward references go through `slot`, a signature-checked reservation.
Rationale: determinism of the emitted program (draft §1 Goal 5) requires exactly one generation mechanism and one total order over its output.
Rejected: a scheduler-chosen emission order; a second generation mechanism.

## D-4: one dictionary mechanism
Status: CLOSED
Decision: dictionaries are records of functions; explicit passing is always legal and is what implicit resolution elaborates into; no hierarchy.
Rationale: two polymorphism mechanisms would give two meanings to every generic use.
Rejected: a second polymorphism axis; a trait hierarchy.

## D-5: no stage 2
Status: CLOSED
Decision: G2 (JIT) does not exist and never will; the runtime has no evaluator; the prohibition is stated and is split from the rule that no text describes stage-2 code generation as available.
Rationale: the split keeps a prohibition from matching a use, the conflation measured on the draft.
Rejected: a JIT tier; an authoring-time evaluator.

## D-6: regions are the pressure valve
Status: CLOSED
Decision: genuinely shared, cyclic structure lives in regions; `&mut T` is a proof of uniqueness; the allocator is a stage-0 parameter with a global default.
Rationale: refcounting on the shared path is the hidden cost the design rejects; the pressure valve is where shared structure is legal by construction.
Rejected: reference counting on the copy-on-write path; escape analysis to recover bounds the text did not state.

## D-7: Fin bounds
Status: CLOSED
Decision: indexing an `Array(n, T)` requires a `Fin(n)`; `Fin.wrap` is the one checked run-time boundary; the stage-0 literal is the total constructor; `Fin.saturating` is rejected.
Rationale: two run-time answers to "produce a `Fin(n)` from an `Int`" is one question with two keys.
Rejected: `Fin.saturating` (a second run-time construction form).

## D-8: SC atomics and the scheduler as handler
Status: CLOSED
Decision: `Atomic(T)` is sequentially consistent by default with `relaxed` the one named opt-out; the scheduler is the handler of `async`; `spawn` occurs only inside `scope`.
Rationale: one default and one name is a memory model a program can state; blocking versus yielding is a handler's decision and never a signature's.
Rejected: exposing acquire/release orderings; a blocking decision in a function signature.

## D-9: the effect row
Status: CLOSED (amended by D-47)
Decision: every effect is defined in one place; the row is a suffix `-> T ! e1, e2`; the row's order is the source order of the body; a function with no row is pure and the checker enforces it; a handler is a first-class record of continuations.
Rationale: purity by omission is machine-checkable only if the row is one closed surface form; the order is the body's own and a canonicalised row would not match the emitted signature.
Rejected: a prefix `effects:` clause; a canonicalised row order.

## D-10: type identity
Status: CLOSED
Decision: a type's identity is its declaration; layout is part of the type and not an attribute.
Rationale: two layouts of one shape are two types, so a layout cannot be attached after declaration.
Rejected: attribute syntax on declarations.

## D-11: two identifier positions
Status: CLOSED
Decision: `Name` is a declared identifier resolved lexically; `Infix` is an operator-position occurrence that elaborates to a class method and has no definition of its own.
Rationale: an operator spelling with its own definition would be a second declaration mechanism.
Rejected: operator spellings that carry definitions.

## D-12: no unsafe construct
Status: CLOSED
Decision: Loom defines no unsafe construct; every escape from a safety default is a named conversion, visible and typed in the source.
Rationale: an unmarked escape is invisible to the checker and to the reader.
Rejected: an unsafe block; an implicit coercion across a safety default.

## D-13: the trust lattice
Status: CLOSED (ratified 2026-12-12)
Decision: stages G0/G1; compilation levels A to E with a normative truth-table T[level][stage]; refcount classes `all`, `M_own`, `M_deps`; epochs `compilation`, `binary`, `process`, `execution`; the level is a per-declaration property inferred by an analysis whose fixpoint is the level; `caches::` and `why::` observe it.
Rationale: the removal of runtime code generation needs a named compensation mechanism; a hidden stage coupling is a defect a gate cannot read.
Rejected: a hidden stage coupling; a third stage.

## D-14: bit-identical main image
Status: CLOSED (ratified 2026-12-12, with its three conditions)
Decision: two compilations at the same level produce a bit-identical main image under the closed assumption set S1 to S4; the claim is an evergreen engineering invariant with a living violation-repair list, and no agent may report it proven.
Rationale: an adversarial verifier can find dependencies between units, so a closed theorem claim would be false when written and unfalsifiable after.
Rejected: a closed theorem claim.

## D-15: main-image atomicity
Status: CLOSED (ratified 2026-12-12; amended under D-17)
Decision: units are validated at levels; the main image is atomically valid and is never observed partially evaluated; a runtime injection API is a stage distinction and not a trust gate; a ninth gate `g8` is rejected.
Rationale: a runtime value's safety is decided by its consumer's compile-time type; a gate for it would double-count a stage fact.
Rejected: per-declaration validity of the main image; a `g8` gate.

## D-16: the Chew vocabulary
Status: CLOSED (ratified 2026-12-12)
Decision: `Chew` is the protocol; `chi` is a producer's input unit; `destination` is a named target; Chew v0 is editioned, has an ABI open extension, resolves or refuses forward references itself, and carries a rung-agnostic debugger.
Rationale: one word with two meanings is the defect class this log exists to remove.
Rejected: an input unit called an "IR module"; `Chew` for both the protocol and its output.

## D-17: a gate proves consistency, never correctness
Status: CLOSED
Decision: a green gate is evidence about the document it ran on and never evidence that a decision was signed; the M0.4 pinned sentence was amended because a tautology no document could fail is not a gate.
Rationale: quoting a green gate as a ratification is the conflation of consistency with correctness.
Rejected: a verbatim pin that cannot fail.

## D-18: exactly one special member
Status: CLOSED
Decision: the destructor is the only special member; copy is an explicit library call `x.clone()`; the parameter modes are closed at three (`T`, `&T`, `&mut T`); perfect forwarding is not a feature.
Rationale: a copy constructor and an assignment operator are hidden control flow.
Rejected: copy constructors; assignment operators; a fourth parameter mode.

## D-19: regions and the aliasing law
Status: CLOSED
Decision: aliasing XOR mutation is enforced statically over `own`, `&` and `&mut`; the law does not hold inside a region; region safety is not borrow checking and neither mechanism is described in terms of the other.
Rationale: "enforced everywhere" as a scope word would make the region's contents illegal.
Rejected: the "enforced everywhere" scope reading.

## D-20: stage-0 admits exactly two effects
Status: CLOSED
Decision: stage-0 evaluation admits exactly `emit` and `fail`; no other effect is available at stage 0.
Rationale: stage 0 is the stage whose output is cached by level, so its effect vocabulary must be closed.
Rejected: a third stage-0 effect without a decision entry.

## D-21: the slot's key is its signature
Status: CLOSED
Decision: a filled slot's key is its signature and never its fill; two fills of one slot are two declarations of one signature; a fill change changes the fill's cache key and never the key of a use.
Rationale: keying by the fill would rebuild every use on every filler edit, which is the cache the lattice exists to keep.
Rejected: keying a slot by its fill.

## D-22: the atom vocabulary
Status: CLOSED
Decision: `atom`, `instruction`, `reflex`, `tag`, `fact`, `trait`: one word, one meaning; a `trait` is never a reflex's tag; the surface keyword for a `trait` is `class`, and `typeclass` is a retired name that never appears.
Rationale: the governing document used one word for two things at once in this family.
Rejected: a seventh sense of any registered term.

## D-23: a view is a borrow
Status: CLOSED
Decision: a view is the `&T` share mode read at a use and not a second reference form; a copy-on-write reference has exactly one writable holder; `hash::struct` is a structural reflex whose expansion is normative.
Rationale: two names for one mechanism is the collision this log removes.
Rejected: a fourth reference form; an implicit copy.

## D-24: regions are lexical
Status: CLOSED
Decision: a region's extent is the block that introduces it; the whole region dies in one call at scope exit; the "dynamic extent" wording is superseded as a scope description.
Rationale: a dynamically-extended region cannot be a brace-delimited block.
Rejected: a dynamically-extended region as a brace block.

## D-25: the one law sentence
Status: CLOSED
Decision: §6.3 and §2.9 quote the same aliasing-law sentence verbatim, so drift between the two sites is catchable by string identity.
Rationale: a paraphrase test cannot detect an inconsistency.
Rejected: paraphrased restatements of the law.

## D-26: the safety escapes
Status: CLOSED (amended by D-49)
Decision: the safety escapes are the named conversions that release a safety default, and the set is closed: `Fin.wrap` (bounds), `relaxed` (atomics), `dyn` (code bloat), and, by D-49, the wrapping family (overflow).
Rationale: an escape set that grows silently is an unmarked escape by another name.
Rejected: an unmarked escape; a second sense of `dyn`.

## D-27: the execution-tier grid
Status: CLOSED
Decision: nine rungs T0 to T8; decoder verification strength is `strong`, `checked` or `trusted-host`; code is generated at `G0` on every rung; T4, the embedded target that compiles itself, is the grid's fixed point.
Rationale: the trust a tier's decoder earns is a property of the rung and not nine independent guesses.
Rejected: a tenth tier; a fourth verification strength; a run-time code-generation cell.

## D-28: stage-0 totality
Status: CLOSED (made precise by D-51)
Decision: stage-0 evaluation admits structural recursion only; no fuel and no mandated termination analysis; compilation terminates and type checking is decidable.
Rationale: a fuel metric would invent a default and an exhaustion error no decision names; a mandated termination analysis is a stronger obligation than the discipline requires.
Rejected: fuel; a full termination analysis.

## D-29: Option and Result
Status: CLOSED
Decision: `Option(T)` to `Result(T, E)` is the free widening `to_result(e)`; `Result(T, E)` to `Option(T)` is the named narrowing `ok()`; no implicit coercion exists between them.
Rationale: the direction that discards information must be named, exactly as D-12 fixes.
Rejected: an implicit unwrap; an implicit coercion.

## D-30: layout modifiers
Status: CLOSED
Decision: the modifier set is closed at `vector`, `packed`, `align` in one canonical order; `packed` composes with `align` and `vector` combines with nothing; Q5 is answered as a split: `vector` is a storage requirement and the vector operations are a library surface.
Rationale: a layout is part of the type and not an attribute, so its modifier set is part of the type's identity.
Rejected: attribute syntax; a fourth modifier.

## D-31: emission order is total
Status: CLOSED
Decision: emission order is the deterministic dataflow order of stage-0 evaluation, one total order; independent items are ordered by the source order of the declarations that produced them; two runs of one source emit the same bytes.
Rationale: a set of legal schedules is a licence for two conforming compilations to differ.
Rejected: a scheduler-chosen order; ordering by a hash of the emitted bytes.

## D-32: the runtime is two interfaces
Status: CLOSED (superseded by D-48)
Decision: the runtime is a scheduler and an allocator and nothing else; neither is part of the language.
Rationale: "minimal runtime" and "work-stealing runtime" are reconciled by minimal = the two interfaces, work-stealing = one swappable instance.
Rejected: a third runtime interface.

## D-33: persistence, pre-allocation, and the crash story
Status: CLOSED
Decision: a page's storage is pre-allocated before its contents are written and a page write performs no dynamic allocation; the publish is copy-on-write in one step; a snapshot is the tree's root pointer and is durable; no durability claim exists without the pre-allocation rule.
Rationale: an allocation inside a page write is a step that can fail between the parts of a write, which is exactly the window the crash story must not have.
Rejected: durability without pre-allocation.

## D-34: FFI primacy
Status: OPEN (M4.3's charge)
Decision (charge): the C ABI surface, the dynamic library, its loading path, and native code are each a named conversion with a stated trust gate; the draft's §1/§11 priority conflict is superseded with a ledger line when M4.3 lands.
Rationale: a clean break still needs one first-class foreign surface.
Rejected: leaving both the §1 and the §11 sentences normative.

## D-35: protocols re-lend at compile time
Status: OPEN (M4.4's charge)
Decision (charge): TLS and SSH re-lend code at compile time under the stage-2 prohibition; an authoring-time evaluation would be a violation.
Rationale: run-time re-lending would reintroduce the evaluator D-5 removes.
Rejected: run-time re-lending.

## D-36: the filesystem surface
Status: OPEN (M4.5's charge)
Decision (charge): the read/write protocol on files and pipes, the open-file set, outstanding I/O at exit, `reset`/`rawfree`, removal, and the wrapper reservation semantics, each with a touchpoint row.
Rationale: the re-lend and write-and-write-back reservations are hard to reason about and must be stated rather than implied.
Rejected: an unstated reservation semantics.

## D-37: process and environment capabilities
Status: OPEN (M4.6's charge)
Decision (charge): `env::`, `hash::`, `rand::`, process-wide atoms, globals and thread-locals are stage-1 capabilities with a stage identity.
Rationale: a fact read outside `env::` is a touchpoint reached without a named conversion.
Rejected: an environment fact read outside `env::`.

## D-38: the determinism boundary
Status: OPEN (M4.7's charge)
Decision (charge): determinism holds on the near side of a stated boundary (a pure function from source to program) and the boundary itself is the normative content; the far side is not claimed.
Rationale: a property that cannot be verified from the source is not claimed by a spec that owns its boundary.
Rejected: claiming the far side of the boundary.

## D-39: destinations
Status: OPEN (M4.8's charge)
Decision (charge): a destination is a first-class target with an accept/reject rule; node.js, C and an Arduino compiler each get a row.
Rationale: a destination with no accept/reject rule is a name with no contract.
Rejected: a destination with no rule.

## D-40: render as a fixed point
Status: OPEN (M4.9's charge)
Decision (charge): T4 is an embedded target that compiles itself; the target machine for `loom-build` is whatever target it is compiled for; `render{w, h}` is legal because its parameters are stage-0 values.
Rationale: a stage-1 render parameter would violate the downward dependence rule.
Rejected: a stage-1 render parameter.

## D-41: g0, config and kconfig
Status: CLOSED
Decision: the config capability is the option set, each option's declared type and default, `refreshcfg`, the default config, `unset`, `error!`, and `SPARSE`; a config value that changes emitted text carries a declared default.
Rationale: a config value with no declared default is a cache key with a hidden input.
Rejected: a config value with no declared default.

## D-42: g1, the base image
Status: CLOSED
Decision: the base image is built from source and links no dynamic library; its TLS download path is a compile-time prerequisite and not a run-time dependency; `SPARSE` consumes the image and is not the image.
Rationale: a dynamically linked base image is a trust the lattice cannot see.
Rejected: dynamic linking in the base image.

## D-43: g2 to g7
Status: CLOSED
Decision: `env::` reports the environment, the working directory, the OS, the build user and the architecture; the field set is `playerkey`, `token`, `value`, `saldo`, `mos`; the address forms are the bitcoin, public, private and multisig addresses and the pubkey set; a record's `_id` is an `atom`; a declared message belongs to exactly one class; a program's signals are declared.
Rationale: each fact a program reads through a gate is a fact the gate names on refusal.
Rejected: a gate outside `g0` to `g7`.

## D-44: the capability roadmap
Status: CLOSED
Decision: a family that is stated but not yet landed carries one normative line plus a release gate with a falsifier; an absent implementation is not a defect, an unstated absence is.
Rationale: a roadmap row without a falsifier is an aspiration a gate cannot read.
Rejected: an unstated absence.

## D-45: structure (Baugruppe / Baustein)
Status: OPEN (M6.2's charge)
Decision (charge): the structure task's promise set (atomic, complete, reliable, and the maximum 10-second read) is stated structurally with its probe model and cutpoints.
Rationale: a promise that is not structural is a mood.
Rejected: ceremony with no stated fairness constraint.

## D-46: the image vocabulary
Status: CLOSED
Decision: `image` names the emitted artifact at every site; the memory-image reading is superseded and referred to `region`; the two readings are distinguished by their lattice cell (epoch `binary` versus epoch `process`).
Rationale: a term used in two senses is the collision D-22 removes.
Rejected: a second sense of `image`.

## D-47: the effect vocabulary closes at nine
Status: CLOSED (2026-12-17)
Decision: the effect vocabulary is closed at nine: `emit`, `fail`, `alloc`, `async`, `net`, `io`, `native`, `gpu`, `yield`; the stage-0 subset is unchanged at `emit` and `fail`.
Rationale: the four-effect closure of the pre-validation §6.10 was contradicted by §6.4 (which named `net` and `gpu` as effects) and by the ratified examples (which use `net`, `yield`, `io` and `native` in rows); a closed set that the document's own examples contradict is a defect, and the examples and touchpoint rows are load-bearing.
Rejected: keeping the four-effect closure and rewriting the examples (the examples and the touchpoint rows are ratified content; the closure was the defect).

## D-48: the runtime is ratified
Status: CLOSED (2026-12-17)
Decision: §7's two interfaces (the scheduler and the allocator) are ratified as a unit; §7 carries [RATIFIED]; D-48 supersedes D-32's open charge.
Rationale: ratified sections (§2.7, §5.8) cited §7.2 while §7 stated "no obligation yet", so a load-bearing section was outside the status law; the content was signed by its own decisions (D-8, D-6, D-20) and only the marker lagged.
Rejected: leaving §7 UNRATIFIED; a third interface; a runtime evaluator.

## D-49: the Int law
Status: CLOSED (2026-12-17)
Decision: `Int` is a signed two's-complement integer whose width is a fact of the target (level A, epoch compilation); `+`, `-` and `*` on `Int` raise `fail(Overflow)` on overflow; the wrapping forms are the named library calls `Int.add_wrapping`, `Int.sub_wrapping` and `Int.mul_wrapping`, one escape in three spellings; the safety-escape set of D-26 closes at four.
Rationale: touchpoint row 1 was gated on a pending adjudication task, so a 1.0 specification carried no integer overflow law; overflow as `fail(Overflow)` is the one answer consistent with the effect system (failure is a row fact, not a panic), and wrapping as a named call is the one answer consistent with D-12.
Rejected: wrap-on-overflow (an unmarked escape); a panic (failure is a row fact and not a panic); leaving the law to the adjudication task.

## D-50: Send, Sync, and initializers
Status: CLOSED (2026-12-17)
Decision: `Send(T)` and `Sync(T)` are classes checked at level B; an initializer runs once before `main` at the epoch process, may not declare `emit`, and a failing initializer aborts start and is named.
Rationale: touchpoint rows 9 and 10 were gated on a pending adjudication task; the crossing laws are ordinary dictionary checks and need no new gate (D-15's class of rejection).
Rejected: Send/Sync as trust gates; emitting initializers.

## D-51: the stage-0 totality discipline made precise
Status: CLOSED (2026-12-17; amends D-28's wording, D-28's parsimony stands)
Decision: a stage-0 call is structural when its argument is a bare variable a pattern of an enclosing `match` arm introduced, and that match's scrutinee is itself a bare variable of the chain; every other argument (an application, an operator expression, a literal, a field access, a subscript) is general, and a general call chain returning to its own head is refused; the wrapper case `f(wrap(y))` is the falsifier and is refused; stage 0 does not recurse on `Int`.
Rationale: the pre-validation wording ("drops through a binder") did not say whether `f(wrap(y))` counts, and if it counts the discipline is unsound (a wrapper that rebuilds the constructor loops forever); the precise rule is sound because the subterm relation on finite inductive values is well-founded, and its stated limit (no integer recursion at stage 0) is the deliberate trade for decidable, deterministic checking without fuel.
Rejected: admitting applications of binders (unsound: the wrapper case); fuel (D-28 already rejected); a mandated termination analysis (D-28 already rejected).

## D-52: the grammar is a parse
Status: CLOSED (2026-12-17)
Decision: the EBNF is grammar v2 and the gate parses every `loom` fence in the document set against it, refusing a fence that does not parse; the token-vocabulary check is superseded; the handler-arm form, the `par fold` argument order, the code literal, the layout postfix and the `relaxed` bare argument are fixed spellings.
Rationale: the pre-validation EBNF could not parse the documents' own examples (no return type or `->` in `def`, no type parameters, no function types, no struct or variant construction, `spawn`/`par` unreachable from `stmt`, `resume()` unparseable, lowercase-only `ident` against Capitalized types), and the vocabulary check read green the whole time; a gate that cannot parse its own examples is not a grammar gate.
Rejected: the token-vocabulary check (green while the grammar was broken); repairing the examples instead of the grammar.

## D-53: the conversions registry
Status: CLOSED (2026-12-17)
Decision: a capability path named in a `shell` cell of §5.4 is a named conversion of the committed registry `evidence/conversions.tsv` and not a ninth capability; the caps list and the registry are two totals checked by two rules.
Rationale: the pre-validation §5.4 named `socket`, `http_open`, `tls_handshake` and `ssh_exec` while §8.2's closed list carried none of them and no `cap` sections existed, so the spec's own totality rule was violated by its own table; the registry is the mechanism §8.11 already names.
Rejected: a ninth trust gate (D-15's class of rejection); folding the registry into the caps list.

## D-54: section repair
Status: CLOSED (2026-12-17)
Decision: the second §2.9 (emission order) is §2.10 and the image vocabulary is §2.11; §1 carries [NORMATIVE]; the status legend covers sections 1 through 8; the empty §6.11 is filled; the stray duplicated line in §2.9 is removed. Renumbering map for downstream pointers: plan/playbook references to §2.9 (emission order) resolve to §2.10; references to §2.10 (image vocabulary) resolve to §2.11.
Rationale: a duplicate section number and an empty section are defects a reader cannot cite around, and a load-bearing section outside the status law is a section whose force cannot be grepped.
Rejected: leaving §1 unmarked; duplicate section numbers.

## D-55: E10 repaired
Status: CLOSED (2026-12-17)
Decision: `make_adder` takes the stage-0 value parameter `{n : Int}`; the mangled E10 note is replaced with the resolved text.
Rationale: `emit` is legal in a stage-0 function only, so `make_adder(n : Int)` with a paren parameter either made the emission illegal or captured a stage-1 value in a stage-0 emission, violating §2.5's downward dependence; the mangled paragraph interleaved the RESOLVED and provisional texts mid-sentence.
Rejected: the paren parameter (a stage-1 capture in a stage-0 emission).

## D-56: the Fin literal's bound
Status: CLOSED (2026-12-17)
Decision: `Fin(0)` writes the value and not the bound; the bound `n` is fixed by the use's type, and a use that fixes no bound is a type error and not an inference.
Rationale: the pre-validation §2.6 did not say where `Fin(0)`'s `n` comes from, so the total constructor's spelling was ambiguous at exactly the boundary it exists to make total.
Rejected: an inferred bound silently defaulting.

## D-57: the machine-validation findings are repaired
Status: CLOSED (2026-12-17)
Decision: five findings of the independent machine validation are repaired. The conversions rule skips the registry's header row and counts nine registered conversions. Grammar v2's `def_body` production loses its dangling alternative. `loomparse.py --gate` is the committed generator of `evidence/gate-parse.txt`, and `evidence/gate-tests.txt` carries the committed suite's summary. §10 no longer claims all ten draft open questions adjudicated: the five deferred ones (string and char, the module system, FFI primacy, error message design, the standard library's shape) appear in `evidence/closure.md` with release gates. And D-1 to D-12's restatement of the draft's §9 log is reconciled: validated D-1 carries the draft's §1 goals, with the draft's §9.1 domain decision (clean break, no interop) carried by D-34's open charge and the C ABI touchpoint rows 19–22; validated D-11 carries the operator and identifier law, with the draft's §9.11 surface-syntax decision (braces, no semicolons, Capitalized types) carried by D-0's dialect table.
Rationale: a gate that counts its own registry header, a grammar with a dangling alternative, an evidence file nobody generates, a closure claim with no ledger, and an unreconciled provenance note are each a defect of the same class the validation was built to catch.
Rejected: renumbering D-1 to D-12 to match the draft's §9 order (it would break every `[D-n]` anchor in the ratified documents); keeping §10's claim by adjudicating the five deferred questions now (each is a design decision this revision does not make).

## D-58: the mechanization substrate is Lean 4
Status: CLOSED (ratified 2026-12-17)
Decision: the formal substrate of the machine-validated implementation is Lean 4, in a `loomcore/` package built with `lake`, with `mathlib` as an allowed dependency.
Rationale: the D-51 totality discipline's soundness is an argument over the subterm relation of inductive values, and Lean's structural recursion and `WellFounded` machinery state it directly; `Fin(n)` and `Array(n, T)` map onto native dependent types; every check becomes a `Decidable` instance, so "the checker terminates" is a theorem; and one artifact is both the normative definition and the executed code.
Rejected: Coq (best verified-compiler precedent, but it splits the normative artifact into a Coq spec and an extracted OCaml checker); the K framework (executable semantics fast, weaker proof automation for the totality and soundness theorems); Isabelle/HOL (narrower functional extraction path).

## D-59: the closed four-level validation vocabulary
Status: CLOSED (ratified 2026-12-17)
Decision: every normative claim carries exactly one of four statuses: `V1` gate-validated, `V2` corpus-validated, `V3` proof-validated in Lean 4, or `DECLINED` with a written reason in the honesty register. No other status is legal, and the exit condition of the whole program is the ledger showing no non-declined obligation below its level.
Rationale: "fully machine-validated" must be decidable by a gate, not asserted by prose; a closed vocabulary is what makes the exit condition checkable.
Rejected: a fifth level between corpus and proof (every extra level softens the exit condition); statuses that drift level per milestone without re-ratification (silent drift is the defect class the ledger exists to refuse).

## D-60: the obligation ledger is the registry of record
Status: CLOSED (ratified 2026-12-17)
Decision: `evidence/plan/obligations.tsv` is the committed, gated registry of every normative claim's validation status; changing a claim's status is a registry edit the gates observe, and a green milestone with a stale ledger is a refused exit.
Rationale: coverage must be checked, not claimed: a rule that only counts what an author wrote down is the greener-gate trap the 1.0 lint review documented; a registry makes progress diffable and scope changes visible.
Rejected: an advisory ledger without normative force (an ungated registry cannot refuse an omission); a structured JSON/YAML format now (regeneration cost with no trust gain; revisit when `loomcore/` tooling demands it).

## D-61: the parser is corpus-validated, not proof-verified
Status: CLOSED (ratified 2026-12-17)
Decision: the parser is generated from the same EBNF text the grammar rule checks structurally, validated by committed green and red corpora plus the round-trip property (parse, pretty-print, parse = identity) over the corpus, and recorded at `V2` in the ledger (OBS-047).
Rationale: a parser-correctness proof is a multi-quarter detour with low trust payoff — parse errors are loud, not silent; proof effort belongs in the semantics and the theorems.
Rejected: a machine-checked parser-correctness proof (delays M3-M7 for no trust gain at this stage); a third-party parser with its own validation story (loses the one-source-of-truth link between the gated grammar text and the running parser).

## D-62: the runtime interfaces are registered parameters
Status: CLOSED (ratified 2026-12-17)
Decision: the two runtime interfaces of §7 enter `loomcore/` as explicit parameters — `axiom`/`opaque` declarations registered in `evidence/plan/axioms.tsv` with their spec pointers — and a gate refuses any unregistered axiom. The register is checked at M2 (OBS-057).
Rationale: a Lean proof is only as good as its axiom base; an unregistered axiom is an unaudited trust gate, and §7's own "interfaces, not implementations" boundary is mechanized by making every assumption machine-visible.
Rejected: modeling the runtime in full inside Lean (contradicts §7's boundary and years of scope); allowing axioms freely (reintroduces the silent-assumption hole the trust lattice exists to close).

## D-63: the stage-0 evaluator is `loomcore/Evaluator.lean`
Status: CLOSED (ratified 2026-12-17)
Decision: the stage-0 evaluator of `loomcore/Evaluator.lean` is the normative evaluator: written as structural recursion (terminating by construction), with its determinism proved (OBS-018), and simultaneously the normative definition and the executed code.
Rationale: D-28's consequence — compilation terminates, type checking is decidable — stops being prose and becomes a definitional property of the artifact; one artifact retires the two-implementation drift problem.
Rejected: a separate Python/other reference evaluator beside a Lean spec (reintroduces two-artifact drift; the determinism theorem would be about the wrong artifact); proving termination but leaving determinism at V2 (OBS-018's purity claim is central to D-28's cacheability argument and is cheap once the evaluator is a Lean function).

## D-64: the first backend is extracted, targeting LLVM IR; LLVM sits at V2
Status: CLOSED (ratified 2026-12-17)
Decision: M9 emits LLVM IR from the Lean definitions, unverified by proof: the pinned LLVM/clang toolchain is a registered assumption row, LLVM enters the trust base at `V2` — corpus-validated at the largest scale in the industry, per the owner's correction — LLVM never leaks past level `E` into the emitted image (g1's boundary), the image-determinism harness covers LLVM's codegen output (OBS-048, OBS-056), and a verified backend and the Loom self-hosting rewrite remain ledger-gated future milestones.
Rationale: a backend destined to be replaced when the compiler rewrites itself in Loom is exactly where not to spend proof budget; LLVM's superb validating test-suite earns it a place in the trust base at the corpus level, and reproducible pinned toolchains are how bit-identical image claims are maintained in practice.
Rejected: a verified CompCert-style backend in the first cut (years of scope the trust lattice does not demand before the core theorems exist); no backend until after M6 (§2's bit-identical-image claim would then have no harness at all); direct assembly emission (maximally self-contained but forfeits LLVM's optimizer and its validated test-suite).

## D-65: the plan gates itself, permanently
Status: CLOSED (ratified 2026-12-17)
Decision: the plan's own gate set — the six `planlint` rules, one committed red mutation per rule with locality, the determinism harness, the sha256 manifest, and the from-scratch independent check — is the permanent exit law: every future milestone exits green only when its ledger rows move level, its gates have fresh red observations, its evidence is regenerated, and the independent check passes.
Rationale: the rules apply to the rulebook; a plan that trusts prose at the moment its obligations become real is the defect class this discipline refuses.
Rejected: keeping the gates as M1-only scaffolding dropped once `loomcore/` lands (stale-ledger drift would become undetectable); requiring OBS ledger ids in every future Lean docstring (deferred as ceremony until the cross-reference buys tooling something).
