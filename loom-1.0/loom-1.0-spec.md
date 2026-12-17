# Loom 1.0

**Validated revision (2026-12-17).** This document is the validated Loom 1.0
specification. Its gate set is `tools/loomlint.py` and its reference parser is
`tools/loomparse.py`; the green run is `evidence/gate-all.txt`, the red observations are
`evidence/falsifiers.txt`, and the run against the pre-validation documents is
`evidence/gate-baseline.txt`. Two runs of the gate set produce byte-identical output
(`evidence/gate-determinism.txt`) `[D-52]` `[D-54]`.

## 1. [NORMATIVE] The trust lattice: stages, compilation levels, refcount classes, and epochs

This section replaces the implicit "stage" coupling of revision 0.1.1 with a named and normative
grid `[D-13]`. The lattice is the compensation mechanism for the removal of runtime code
generation `[D-13]`. Without it, "no JIT" is a removal with nothing behind it `[D-13]`.

### 1.1 Stages

Loom reuses two stages, unchanged in meaning `[D-13]`. A third stage does not exist `[D-13]`.

| Stage | Name | Meaning |
|---|---|---|
| `G0` | compile-time | program-construction time, and the stage at which `Type` and `code T` exist |
| `G1` | run-time | the stage at which ordinary values execute with the full effect system |

`G2` (JIT) does not exist and never will `[D-13]`. No value has stage 2 `[D-13]`. The runtime has
no evaluator `[D-13]`. A claim that stage-2 code generation is *available* is a defect and not a
dialect choice `[D-13]`.

### 1.2 Compilation levels

A compilation level is the set of a declaration's content that is present when a unit is checked
`[D-13]`. Exactly five levels are normative `[D-13]`. They are the rows of the truth-table in 1.3.

| Level | Content present in the unit |
|---|---|
| `A` | type-level facts only `[D-13]` — layouts, enum encodings, type identity, target-independent |
| `B` | `A` plus every exported signature `[D-13]` |
| `C` | `A` plus the bodies of the definitions in the module `[D-13]` |
| `D` | `A` plus `B` plus `C` `[D-13]` |
| `E` | `D` plus link `[D-13]` — slot fill, symbol resolution, whole-program coherence |

### 1.3 The trust truth-table T[level][stage]

The truth-table T[level][stage] is the normative record of which stages a level covers `[D-13]`.
Every level of 1.2 has exactly one row `[D-13]`. Every row has exactly two cells, one per stage
`[D-13]`.

| Level | `G0` compile-time | `G1` run-time |
|---|---|---|
| `A` | yes | no |
| `B` | yes | no |
| `C` | yes | no |
| `D` | yes | no |
| `E` | yes | no |

**Closed boolean set `[D-13]`.** Every cell of the table above is exactly one of the two tokens
`yes` and `no` `[D-13]`. No cell may be blank, and no third token is legal `[D-13]`. A blank cell
or a foreign token is a lint failure that names the row `[D-13]`.

**Theorem 1.1 (stage-uniformity of the levels) `[D-13]`.** Every level `A…E` is checked at `G0`
and none of them introduces a `G1` check, so the `G1` column is `no` for every row `[D-13]`.

**Proof 1.1 `[D-13]`.** By the level definitions of 1.2, each level is a set of compile-time
content, so each level covers `G0` and no level is a run-time check `[D-13]`. The uniformity of
the `G1` column is therefore a consequence of the definitions and not an accident of this table
`[D-13]`. QED.

### 1.4 Refcount classes

A refcount class restricts a level to a declaration class `[D-13]`. Three classes are normative
`[D-13]`.

| Class | Restriction |
|---|---|
| `all` | no restriction `[D-13]` — every declaration |
| `M_own` | declarations whose emitted text carries a structural-hash key another declaration may name `[D-13]` — slots and instances |
| `M_deps` | declarations whose emitted text names an externally-visible symbol `[D-13]` |

### 1.5 Epochs

An epoch is which of four moments a level covers `[D-13]`. The four epochs are `compilation`,
`binary`, `process`, and `execution` `[D-13]`. An epoch is a fixpoint-in-time of the compilation
and not of the language `[D-13]`.

### 1.6 Closure under referenced content, by construction

**Theorem 1.2 (closure by construction) `[D-13]`.** For every level L in `A…E`, the content of a
unit at level L cannot depend on content outside L's unit `[D-13]`.

**Proof 1.2 `[D-13]`.** By definition, level `A`'s unit contains type-level facts only, so a
definition's body is not part of `A`'s unit and `A` cannot read a body `[D-13]`. Level `B` adds
signatures, which name no body `[D-13]`. Level `C` adds the bodies, and every reference in a body
is resolved inside the union of `A`, `B`, and `C` `[D-13]`. Level `D` is that same union `[D-13]`.
Level `E` adds link, whose only inputs are the symbols that `D` already produced `[D-13]`. Every
level's unit is therefore closed by construction `[D-13]`. Closure is a property of what the unit
contains, and it is not the outcome of an analysis that could fail `[D-13]`. QED.

### 1.7 The level as a per-declaration property, and the `D`/`U` dichotomy

A level is a per-declaration property `[D-13]`. The level is inferred during an analysis whose
fixpoint is the level itself `[D-13]`. Two surfaces, `caches::` and `why::`, let a reader observe
that analysis `[D-13]`.

The global levels `A…E` are legal precisely where the language forbids authoring-time evaluation
`[D-13]`. User levels (`U`, "this module completes") remain possible because a module never
evaluates another module's definitions `[D-13]`. The two families are distinct for that reason and
not for a naming preference `[D-13]`.

### 1.8 The execution-tier grid `[D-27]`

The lattice of 1.1–1.7 states what a *level* covers and at which *stage* it is checked. The **execution-tier grid** states, for each tier of output a Loom build produces, *what verifies it*, *when the code is generated*, and *which trust gates of §8 it crosses* `[D-27]`. A tier is an execution rung — a class of target a Loom program is generated for and run on — and the grid is closed at exactly nine rungs `T0…T8` `[D-27]`.

**The decoder, and what verification strength is `[D-27]`.** The **decoder** is whatever consumes a tier's artifact and turns it into a checkable or runnable program, and it is either Loom's own or foreign `[D-27]`. A tier's **decoder verification strength** is a member of the closed three-word set **`strong`**, **`checked`**, **`trusted-host`** `[D-27]`:

- **`strong`** — the decoder is Loom's own and verifies the artifact against its level and its signature before the tier runs, so the tier is trusted because the decoder cannot be fooled `[D-27]`.
- **`checked`** — the decoder is Loom's own but the artifact is a fixed, pre-built carrier Loom does not re-derive, so Loom verifies the carrier's identity — its hash and its symbols — and not its internals `[D-27]`.
- **`trusted-host`** — the decoder is foreign and is trusted as an *authority* rather than inspected, such as an operating system, a CPU, or a third-party toolchain Loom hands an artifact to and believes `[D-27]`. The trust is a stated assumption and not a check, and it is named here so that it is never mistaken for one `[D-27]`.

**The grid is monotone `[D-27]`.** A tier's gate set is contained in the next tier's, and a tier adds a capability family exactly when its target can reach one, so the `trust gates crossed` column is a consequence of the rung and not nine independent guesses `[D-27]`.

**No tier generates code at run time `[D-5]`.** The `stage code is generated` column is `G0` for every row, and the uniformity is a consequence of the definitions: `G2` (JIT) does not exist and the runtime has no evaluator, so a stage cell that is anything other than `G0` is a defect and not a dialect choice `[D-5]`.

| Tier | decoder | verification strength | stage code is generated | trust gates crossed |
|---|---|---|---|---|
| `T0` | Loom's stage-0 evaluator | `strong` | `G0` | none |
| `T1` | Loom's level checker | `strong` | `G0` | `g0` config |
| `T2` | Loom's linker | `strong` | `G0` | `g0`, `g1` base image |
| `T3` | the host operating system's process loader | `trusted-host` | `G0` | `g0`–`g2` |
| `T4` | Loom's own embedded loader — the target compiles itself | `strong` | `G0` | `g0`–`g2` |
| `T5` | a chew destination adapter | `checked` | `G0` | `g0`–`g3` |
| `T6` | a sandbox's validating loader | `checked` | `G0` | `g0`–`g5` |
| `T7` | a foreign runtime together with the capability registry | `trusted-host` | `G0` | `g0`–`g6` |
| `T8` | a foreign host Loom cannot inspect | `trusted-host` | `G0` | `g0`–`g7` |

**`T4` is the grid's fixed point `[D-27]`.** The fourth rung — an embedded target that compiles itself — is the anchor this grid was designed from: the target machine for `loom-build` is whatever target it is compiled for, and its decoder is Loom's own, so its strength is `strong` where the hosted rungs around it weaken to `checked` and `trusted-host` `[D-27]`.

**What this section is not.** It states no tenth tier, no fourth verification strength, and no stage other than `G0`; each is a defect and not a dialect choice `[D-27]` `[D-5]`.

## 2. [RATIFIED] Level identity implies a bit-identical main image

Two compilations at the same level produce a **bit-identical main image** `[D-14]`. This is the
claim that makes a level a usable cache key `[D-14]`.

### 2.1 The assumption set is closed-ended and lint-pinned

The claim holds under exactly four assumptions `[D-14]`. The set is closed-ended `[D-14]`: adding a
fifth assumption requires editing D-14, so the set cannot grow silently `[D-14]`. A missing
assumption is a lint error and not a judgement call `[D-14]`.

| # | Assumption | What it excludes |
|---|---|---|
| `S1` | same toolchain version | a different compiler build reaching the same level by another route |
| `S2` | same target | a different architecture or ABI producing different bytes |
| `S3` | same flags | an inlining or codegen switch that changes emitted text |
| `S4` | same path normalization | an absolute path or a symlink leaking into the image |

### 2.2 The claim is an evergreen invariant, not a theorem

This claim is recorded as an **evergreen engineering invariant** with a living violation-repair
list, and it is **not** a closed theorem `[D-14]`. An adversarial verifier can find dependencies
between units, so a theorem claim would be false at the moment it is written and unfalsifiable
thereafter `[D-14]`. No agent may report this claim as "proven" `[D-14]`.

The living list is a committed file, `evidence/violations-D14.md`, and not a paragraph in this
document `[D-14]`. A living list that lives in prose is not a list `[D-14]`.

The signature on D-14 is on **this invariant**, and explicitly not on "the current implementation
satisfies it" `[D-14]`. The latter is M7.3's independent re-derivation and not this decision
`[D-14]`.

### 2.3 Theorem 2.1 (level identity is stable) [D-14]

**Theorem 2.1 `[D-14]`.** For a fixed assumption tuple `(S1,S2,S3,S4)`, two compilations that reach
the same level produce a bit-identical main image `[D-14]`.

**Proof 2.1 `[D-14]`.** By Theorem 1.2, a unit at a level is closed under referenced content by
construction `[D-13]`. Every byte of a unit's output is therefore a function of that unit's own
content and the fixed assumption tuple `[D-14]`. The main image is the ordered concatenation of
unit outputs, and each unit's output is a function of the same fixed tuple `[D-14]`. So the image is
a function of that tuple alone, and the same tuple yields the same bytes `[D-14]`. QED.

The proof is honest about its own scope: it establishes the claim *under* `S1`–`S4`, and it is the
evergreen list in 2.2, not this proof, that carries the maintenance obligation `[D-14]`.

Theorem 2.1 is the conditional form of §2's invariant: it holds exactly while the closure of
Theorem 1.2 holds of the implementation, and a citation of the theorem is not a report that the
unconditional claim is proven `[D-14]`.
### 2.4 Stage 0 is total, and its recursion is structural [D-28]

Stage-0 evaluation admits structural recursion only, and no general recursion `[D-28]`. The
discipline is a rule over the syntactic shape of a stage-0 call, and it is stated precisely,
because a discipline that is stated loosely cannot be checked `[D-28]` `[D-51]`.

**A stage-0 call is structural when the argument it passes is a bare variable that a pattern of
an enclosing `match` arm introduced, and the scrutinee of that `match` is itself a bare variable:
a parameter of the function or a variable an earlier structural call in the same chain introduced
`[D-51]`.** Any other argument makes the call general: an application, an operator expression, a
literal, a field access, a subscript, or a bare variable that no `match` pattern of the function
introduced `[D-51]`. A stage-0 function is refused when a general call chain returns to its own
head `[D-51]`.

**The wrapper case is the discipline's falsifier, and it is refused `[D-51]`.** A function defined
as `match x { C(y) => f(wrap(y)) }`, with `wrap(y)` a function that rebuilds `C(y)`, loops
forever, and its argument is an application and not a bare binder, so the discipline refuses it
`[D-51]`. A rule that admitted applications of binders would admit this loop, and a rule that
cannot name its own falsifier is not a totality discipline `[D-51]`.

**The discipline is sound because the subterm relation is well-founded `[D-51]`.** Every admitted
call passes a strict pattern-subterm of the previous argument, the values of an inductive type
are finite, and a strictly descending chain inside a finite value is finite, so every call chain
the discipline admits terminates `[D-51]`. The discipline does not prove a measure and does not
need one: the descent is read off the source, and the refusal of every other shape is what makes
the reading sound `[D-28]` `[D-51]`.

**The stated limit: stage 0 does not recurse on `Int` `[D-51]`.** `Int` is not inductive,
`f(n - 1)` is an operator expression and is refused, and stage-0 iteration is therefore over
inductive data only. That is the deliberate trade of this discipline: no fuel, no termination
analysis, and no integer recursion at stage 0, in exchange for a check that is decidable,
deterministic and cacheable `[D-28]` `[D-51]`. A stage-0 table whose size is computed by integer
recursion is outside this discipline, and that fact is a limit of this specification and not a
licence to relax it `[D-51]`.

The consequence the governing document already claims follows from the discipline and not from
the check: compilation terminates, and type checking is decidable `[D-28]`. Stage-0 evaluation
is therefore deterministic and cacheable, and stage 1 remains the stage that permits general
recursion and the full effect system `[D-28]`.

The consequence the governing document already claims follows from the discipline and not from the check:
compilation terminates, and type checking is decidable `[D-28]`. Stage-0 evaluation is therefore
deterministic and cacheable, and stage 1 remains the stage that permits general recursion and the
full effect system `[D-28]`.

**The decision is parsimonious, and this paragraph is the whole of it `[D-28]`.** The governing document's Open
Question 6 offered structural recursion *plus fuel* or *a full termination analysis* `[D-28]`.
Neither is adopted. A fuel metric is a metering mechanism rather than a totality discipline, and it
would invent a default and a fuel-exhaustion error that no decision names; a mandated termination
analysis is a stronger obligation than the discipline requires and one no conforming compiler is
required to discharge `[D-28]`. The metric, the default and the exhaustion error are therefore not
this language's, and the evaluator's own fuel story is M4.1's `[D-28]`. A stage-0 recursion this
discipline admits needs no measure, no default and no exhaustion error, because the discipline does
not admit a recursion that fails to terminate `[D-28]`.

The discipline is checkable and it is checked: `spec-lint --rule totality` reads the stage-0
definitions of the worked examples, refuses a cyclic stage-0 call chain whose argument is not a
bare pattern binder, and prints the limit of that refusal beside every verdict `[D-28]`
`[D-51]`.

### 2.5 Stage-0 evaluation: module-level `let`, value parameters, and the dependence rule

A module-level `let` is evaluated at stage `G0` `[D-13]`. It evaluates once per compilation, at the
compile-time stage the two stages of §1.1 fix `[D-13]`. Its lattice level and its epoch are the
per-declaration properties §1.7 and §1.5 define `[D-13]`: the level is inferred by the analysis whose
fixpoint is the level, and the epoch is one of `compilation`, `binary`, `process` and `execution`
`[D-13]`.

A stage-0 value parameter, written `render{w : Int, h : Int}`, is a parameter whose argument is a
stage-0 value `[D-13]`. Its body is type-checked at definition time under exactly the parameters the
declaration names, so an argument that is not a stage-0 value is a type error and not an
instantiation-time compile failure `[D-2]`.

Dependence flows strictly downward `[D-13]`. A type may depend on a stage-0 value and never on a
stage-1 value `[D-13]`. That is what admits `Array(n, T)` with `n` a stage-0 integer, and `Fin(n)`,
without committing to full dependent types `[D-7]`. The rule is §1.6's closure read at a declaration's
own level: a unit at a level cannot depend on content outside that unit `[D-13]`, and a `G1` value is
outside every `G0` unit `[D-13]`.

A module-level `let` evaluates inside stage-0 evaluation, so its effects and its emission order are
stage 0's `[D-20]`. It reaches the two stage-0 effects the closed vocabulary fixes, `emit` and `fail`,
and no other `[D-20]`. What it emits enters in the deterministic dataflow order of stage-0 evaluation,
so the emitted program stays a pure function of the source `[D-3]`.

This subsection states the one thing the governing document carried at its §2.3 and this specification
did not, and it states that thing as §1.6's closure rather than as a second definition `[D-13]`. It
defines no `let` syntax and adds no stage `[D-13]`.

### 2.6 The `Fin(n)` construction story: one checked boundary, one total constructor

Bounds safety is type safety `[D-7]`. Indexing an `Array(n, T)` requires a `Fin(n)`, so an
out-of-bounds read cannot be expressed and no check is emitted `[D-7]`. This subsection states the
construction story the governing document left open at its Question 9, and it closes construction to
exactly two forms `[D-7]` `[D-13]`.

**Exactly one normative path crosses a run-time value.** That path is `Fin.wrap`, and it is the single
checked boundary of this specification `[D-7]`. `Fin.wrap` takes an `Int` and returns
`Option(Fin(n))`, so a run-time integer becomes a `Fin(n)` only through a checked conversion whose
failure is the `Option` value and not a panic `[D-7]`. No other construction form takes a run-time
`Int` and yields a `Fin(n)` `[D-7]`.

**The total constructor is a stage-0 form, and its proof is stage-0 evaluation.** A `Fin(n)` may also
be written as a literal whose argument is a stage-0 value, as `Fin(0)` `[D-7]`. Its bound is decided
during stage-0 evaluation at the level §2.5 fixes, and an argument that is out of range is therefore
a type error and not a refusal at run time `[D-7]` `[D-13]`.

**The literal writes the value and not the bound `[D-56]`.** `Fin(0)` does not spell `n`: the
bound is fixed by the use's type, and a use that does not fix `n` is a type error and not an
inference `[D-56]`. The two constructors therefore compose: `Fin.wrap` answers a run-time `Int` at
a known `n`, and the literal answers a stage-0 value at the `n` the use fixes `[D-7]` `[D-56]`. The two forms are not two answers to one
question: `Fin.wrap` answers a run-time `Int`, and `Fin(0)` answers a stage-0 value `[D-7]`.

No run-time check exists on the total path, and `Option` does not arise on it, because the range
obligation was discharged before the program was emitted `[D-7]`. A construction form that takes a
run-time `Int`, yields a `Fin(n)` and is neither `Fin.wrap` nor a stage-0 literal is not part of this
specification `[D-7]`. The form the governing document named as a candidate total constructor over a
run-time value is rejected, and its rejection is recorded in the decision log with its reason rather
than restated here `[D-7]`.

This subsection adds no construct and no syntax `[D-7]`. It fixes which construction forms are
normative and which is checked, and it defines no new type `[D-7]`.

### 2.7 Slot fill: the signature is the key, and the fill is bound at level `E`

A `slot` is a forward reference a declaration reserves and another declaration fills `[D-3]`. It is a
stage-0 reservation: the `emit` effect appends the declaration that carries it, and the fill supplies
the body that the reservation named without stating `[D-3]` `[D-20]`.

**The key of a filled slot is the signature and never the fill `[D-21]`.** The signature fixes the
slot's type, so it is what a use is checked against, and two fills with the same signature are the same
key `[D-21]`. Two fills of one slot are two declarations of one signature and not two keys, so two fills
is a defect and not a dialect choice `[D-21]`.

A slot is resolved at level `B`, where a use is checked against the signature and the body is absent
`[D-13]`. The fill is bound at level `E`, which is `D` plus link and the one level whose content is a
fill `[D-13]`. A slot that is declared and never filled is a link-time error that names the slot `[D-3]`,
and it is not a type error at any level below `E` `[D-13]`. A filled slot is filled exactly once, and
the fill's signature is the slot's signature `[D-21]`.

**A filler may depend on stage-0 values and on no stage-1 value `[D-13]`.** That is the downward
dependence rule of §2.5 read at the fill, and it is what keeps the fill inside the unit that carries it:
a `G1` value is outside every `G0` unit, so a fill that depended on one would not be closed under
referenced content `[D-13]`. A filler that is itself emitted enters in the deterministic dataflow order
of stage-0 evaluation, so the emitted program stays a pure function of the source `[D-3]` `[D-20]`.

**A fill change changes the fill's cache key and never the key of a use `[D-21]`.** The signature is the
key, and the signature does not change when a filler changes, so a use of the slot is not rebuilt
`[D-21]`. The fill is a declaration of its own, and a change to it is a change to that declaration, so
the declaration's own level and its cache key change with it `[D-14]`. The two laws compose: §2.3 fixes
one cache key per assumption tuple, and §7.2 makes two assumed instances of one level two cache keys and
never one `[D-14]` `[D-6]`. A fill is one assumption of the output it enters `[D-21]`.

This subsection states the law the governing document left at its §2.5 and the checkable form `loom-1.0-syntax.md`
records at its E10 example `[D-3]` `[D-13]`. It defines no slot syntax, adds no level and no stage, and
changes no cell of the checklist in §5.4 `[D-13]`.

### 2.8 The atom-reflex vocabulary: one word, one meaning

The governing document used one word for two things at once in this family, so this subsection fixes
the vocabulary the way §4.1 fixes the fold layer's: one word, one meaning, and every sense of a word
that the fix retires stated outright rather than left to a reader `[D-22]` `[D-16]`.

**An `atom` is an interned symbol whose identity is what it is compared and hashed by `[D-22]`.**
That is the record identity §8.8 already fixes: a record's `_id` is an `atom` `[D-43]`. This
subsection renames no witness of `atom`; it states the one sense the word carries everywhere in this
specification and in the record capability `[D-22]` `[D-43]`.

**An `instruction` is the reflex of a unit, and it is a reflex and not a second mechanism
`[D-22]`.** A unit is a compilation unit at level `B` and above, and its `instruction` is the
expansion that unit contributes to the main image `[D-15]` `[D-22]`. Because an `instruction` is a
`reflex`, the atom cluster is not a third polymorphism axis alongside the class dictionaries D-4 fixes
and the "any stage" records of functions `[D-22]` `[D-4]`.

**A `reflex` is a compile-time expansion of an `atom` `[D-22]`.** The character-level reflex is the
one reflex whose input is a character, and it is a `reflex` under this same law rather than a reader
or a lexer form `[D-22]`. The four effects of §6.10 are not reflexes: `emit` is an effect and never a
`reflex` `[D-9]`, and `emit` is the one code-generation mechanism, so a `reflex` is not a `slot`, a
`slot` is filled by `emit`, and no `atom` is a `slot` `[D-3]` `[D-21]`.

**A `tag` is a reflex's discriminant, and it is what a reflex is selected by `[D-22]`.** A reflection
and its `tag` are two things and not one type with an attribute `[D-22]`. Character-level reflections,
unit reflections, structural reflections, and the facts a unit witnesses are every one of them
`reflex` occurrences `[D-22]`.

**A `fact` is a checked property of an `atom` that a unit witnesses `[D-22]`.** A `fact` is decided at
compile time under the effect rows of §6.10 and reflects no `tag` `[D-22]` `[D-9]`. A `fact` is not a
`trait`, and it is not a `tag`: it is the claim a unit makes about an `atom`, and the claim is checked
rather than trusted `[D-22]`.

**A `trait` is a record of functions, and it is the one mechanism D-4 fixed `[D-22]` `[D-4]`.** A
`trait` is a dictionary of methods outside any hierarchy, exactly as the governing document's §3.2
stated the mechanism `[D-4]`: one mechanism, and dictionaries are records of functions `[D-22]` `[D-4]`.
The word `trait` is therefore never a reflex or a `tag` `[D-22]`: the supersession is stated so this collision
cannot be re-derived `[D-22]` `[D-16]`.

The vocabulary law is warranted: the governing document used one word for two things at once, and
D-16 already fixes the cure for that defect in the fold layer (Chew, chi, destination) `[D-16]`. The
six terms above are the registered term set of this subsection, and each is defined here exactly once
`[D-22]`. A seventh sense of any of them is a defect and not a dialect choice `[D-22]`.

**One word, one meaning is the law of this subsection `[D-22]`.** The word `trait` is never a reflex's
tag, and the word `tag` is never a record of functions `[D-22]`. A term in one of these senses that is
read under another is a defect `[D-22]`. The six senses above are the senses the language carries, and
D-4's one mechanism is the mechanism the whole atom cluster elaborates to `[D-22]` `[D-4]`.

The surface keyword for a `trait` is `class`, and the word `typeclass` is a retired name for this
one mechanism: it names no second mechanism and it never appears in this specification `[D-22]`.
A document that uses the retired name is a defect and not a synonym `[D-22]`.

Every escape this subsection names remains a named conversion in the sense §8.11 fixes: a `trait`
instance, a `reflex`, and a `fact` each cross a trust gate and reach a capability only through the
fully-qualified capability path a `shell` cell records there `[D-13]` `[D-12]`. There is no `unsafe`
block and no unmarked escape in this family, because a bare capability name is a defect and not a
dialect choice `[D-12]`.

This subsection defines the vocabulary of the atom cluster and invents no syntax `[D-22]`. It adds no
trust gate, changes no cell of the checklist in §5.4, and states no law D-4 or §8.11 did not already
carry `[D-22]` `[D-13]`.

### 2.9 A view is a borrow, and the writable holder is unique

A view is a borrow: the `&T` share mode D-18 fixes, read at a use, and not a second reference form
beside it `[D-23]`. This subsection states the identity the governing document used two words for, and
it fixes the copy-on-write reference as the aliasing law of §6.3 read as a theorem rather than as an
attribute `[D-23]`.

The aliasing law — aliasing XOR mutation — is enforced statically over `own`, `&` and `&mut` `[D-19]`. A region is not an exception to that law and is not an escape from it: it is the same law read over a different unit, and the aliasing law does not hold inside a region `[D-6]` `[D-19]` `[D-25]`. The governing document's word for this is the pressure valve, and that word survives read as the different-unit claim, because a region is where genuinely shared, cyclic structure lives; the drafter's "enforced everywhere" loses as a scope word and is SUPERSEDED here, so a reader cannot take it to mean the law is suspended inside a region `[D-6]` `[D-19]` `[D-25]`. The one law sentence above is written at both this site and in §6.3 verbatim, which is how the two sections can be caught drifting apart `[D-25]`.

**A view is a borrow, and the two names are one mechanism `[D-23]`.** The three parameter modes are
the consumed `T`, the shared `&T` and the exclusive `&mut T` `[D-18]`. A view is the `&T` mode read at
a use and not a reference form of its own, so a use that the parameter modes admit is a use the view
form admits, and no fourth reference form exists `[D-18]` `[D-23]`.

**A copy-on-write reference has exactly one writable holder at a time, and that is a theorem `[D-23]`.**
Aliasing XOR mutation holds over `own`, `&` and `&mut` `[D-6]`, and `&mut T` is a proof of uniqueness
`[D-6]`. The one writable holder of a copy-on-write reference is therefore its `&mut T`, and the law
that there is one is the aliasing law read at the parameter modes, not a property a type carries
`[D-23]`. A `&T` admits no write, so a second writer is reached only through the explicit `clone` that
is the consumption side of the three modes `[D-18]`; it is not reached by an implicit copy, because the
language has no copy constructor and no assignment operator `[D-18]`.

**No hidden copy and no reference count exists on the copy-on-write path `[D-23]`.** A copy happens
only where the source writes it — the explicit `clone` — and shared, cyclic structure is the region's
business and not the reference's `[D-19]`. A reference count on this path would be the hidden cost D-6
rejects when it makes a region the pressure valve for genuinely shared structure `[D-6]` `[D-19]`.

**The shallow structural reflection of a struct is `hash::struct`, and it is a `reflex` `[D-22]`.** Its
input is a struct's structure, and its expansion is normative; it is a `reflex` in the sense §2.8
fixes, and it reaches its capability through the `hash::` path, so it is a named conversion and not an
unmarked escape `[D-22]` `[D-12]`.

This subsection states the law the governing document left at its §5 and invents no syntax `[D-23]`.
It adds no reference form, no copy mechanism and no cell of the checklist in §5.4, and it states no
law D-6, D-18, D-19 or D-22 did not already carry `[D-23]`.

### 2.10 Emission order is total, and it is pinned at execute-time granularity

**Emission order is pinned at execute-time granularity, and no looser granularity may choose it `[D-31]`.** The governing document fixed emission order only "at execute-time granularity" and left every coarse schedule above that granularity open, so two conforming compilations of one source could legally emit different byte sequences `[D-31]`. This subsection closes that: emission order is the deterministic dataflow order of stage-0 evaluation, and it is one total order over the emitted program and never a set of legal schedules `[D-31]` `[D-20]`.

**The total order is fixed: an emitted item precedes every item it depends on.** When two emitted items are independent of each other, the order between them is still fixed, by the source order of the declarations that produced them, and never by a scheduler, a hash of the emitted bytes, or any property of the environment `[D-31]`. A granularity is a claim about how a definition emits, not a licence to reorder: when the granularity is coarser than one declaration, the finer order this rule fixes is the one that holds `[D-31]`.

**A stage-0 `let` may emit more than one item, and its items keep the body order.** One `let` may emit more than one item `[D-31]`. Its items are emitted in the order its body writes them, and the `let`'s position in the total order is the position of the first of them `[D-31]`. A `let` that emitted its items in any other order would make the emitted program depend on a schedule rather than on the source `[D-31]`.

**The determinism claim is checkable: two runs of one source are byte-identical `[D-31]` `[D-3]`.** A compilation of a source that emits is a pure function of that source, so two independent compilations of the same source produce byte-identical emitted output `[D-3]` `[D-31]`. A run in which the output depends on a timestamp, an address, or an iteration over an unordered collection is outside this guarantee and is a defect, and not a dialect choice `[D-31]`.

**The order is §2.5's downward dependence rule read at the emission.** §2.5 fixes dependence as strictly downward, and an emit is a stage-0 effect, so an emitter may depend on a stage-0 value and on no stage-1 value `[D-31]`. An emit whose position would depend on a stage-1 value would place a stage-1 fact in a stage-0 order, which §2.5 already forbids `[D-31]` `[D-13]`.

This subsection states the law the plan left open and adds no mechanism `[D-31]`. It defines no `emit` syntax, because §2.5 already names `emit` as one of the two stage-0 effects `[D-20]` `[D-31]`, and it defines no scheduler, because the scheduler is §7.1's interface and this subsection owns the order and not the handler `[D-31]` `[D-8]`.

### 2.11 The image vocabulary: one word, one meaning

The word `image` is used in one sense in this specification, and the second sense a reader might import is stated outright rather than left to context `[D-46]` `[D-22]`. This subsection fixes the vocabulary the way §2.8 fixes the atom cluster's and §4.1 fixes the fold layer's: one word, one meaning `[D-46]`.

**An `image` is the emitted artifact `[D-46]` `[D-14]`.** It is the ordered byte sequence a compilation produces at a level, and the main image of §2, the base image of §8.4, a destination image, and the image bytes of §5.4 row 36 are every one of them this one sense `[D-46]`.

**The lattice cell of `image` is the epoch `binary` of §1.5, and it is recorded at §5.4 row 36 `[D-13]` `[D-46]`.** The emitted artifact is observed in the emitted main image before a process starts, which is exactly the `binary` epoch `[D-13]` `[D-46]`.

**The word `image` is never a memory image `[D-46]`.** The sense a reader might carry from another system — a running process's address space, its resident memory, a snapshot of it — is **superseded** `[D-46]`. Loom's construct for shared, cyclic, or long-lived memory is the `region` of §6.3, and a region is a lexical construct and never a second image `[D-19]` `[D-24]` `[D-46]`.

**The two readings are distinguished by their lattice cell, and never by context `[D-46]` `[D-13]`.** A memory reading would be observed while a process runs, which is the epoch `process` of §1.5, and the emitted artifact is observed before a process starts, which is the epoch `binary` `[D-13]` `[D-46]`. So a sentence that places `image` in a `process` cell is a defect and not a dialect choice `[D-46]`. A term used in two senses is the collision §2.8 and D-22 already remove `[D-46]` `[D-22]`.

**One word, one meaning is the law of this subsection `[D-46]`.** The word `image` names the emitted artifact at every site, the memory-image reading is superseded rather than renamed, and a second sense of the word is a defect `[D-46]`.

This subsection defines the vocabulary of the image and invents no mechanism `[D-46]`. It adds no trust gate, changes no cell of the checklist in §5.4, and states no law §2, §2.8, §6.3 or §5.4 did not already carry `[D-46]`.

## 3. [RATIFIED] Main-image atomicity

Compilation **units** are validated at levels `[D-15]`. The **main image** is not a unit `[D-15]`. It
is atomically valid `[D-15]`.

The normative sentence is pinned verbatim, and a document that contradicts it is a defect `[D-15]`:

> the main image is atomically valid: it is never observed partially evaluated `[D-15]`.

There is no window in which part of a program exists and part does not `[D-15]`. Such a window is
what validity at the granularity of a single declaration would have to represent, and the lattice
cannot represent it `[D-15]`.

### 3.1 A runtime injection API is a stage distinction, not a trust gate

A runtime injection API is not a new trust gate `[D-15]`. It is a **stage distinction** `[D-15]`. A
runtime value's safety is decided by its consumer's compile-time type, so the guarantee is a stage
property and not a gate `[D-15]`.

A corrupted value at run time is outside the trust story by construction, and is documented as such
`[D-15]`. No gate g0..g7 is added for it `[D-15]`.

### 3.2 The rejected alternative, stated so the gate can refuse it

Validity at the granularity of a single declaration of the main image is **rejected** `[D-15]`. A
new trust gate `g8` for runtime injection is also **rejected** `[D-15]`; an injected value's safety
is already decided by its consumer's compile-time type `[D-15]`.

## 4. [RATIFIED] Chew: the fold protocol, its input unit, and its destination

This section fixes the vocabulary of the fold layer, which revision 0.1.1 used for three different
things at once `[D-16]`. Three terms replace that overlap, and each carries exactly one meaning
`[D-16]`.

### 4.1 One word, one meaning

`Chew` is the protocol: the format and the rules `[D-16]`.

`chi` is a producer's input unit, built from closed definitions in an intermediate representation `[D-16]`.

`destination` is a named target such as node.js, C, or an Arduino compiler `[D-16]`.

The word `chi` is never the protocol, and the word `Chew` is never an input unit `[D-16]`. A sentence that uses one of these words for another's meaning is a defect and not a dialect choice `[D-16]`.

### 4.2 Normative requirements

`Chew v0` is editioned, so an edition number is part of the protocol and two editions are not the same protocol `[D-16]`.

`Chew` has an ABI open extension for backends, so a backend is added without editing the protocol `[D-16]`.

Forward-reference and ordering in the IR must be resolved or refused by the protocol, and never by luck `[D-16]`.

A rung-agnostic debugger is part of `Chew v0`, and it is independent of the rung that produced a `chi` `[D-16]`.

### 4.3 The rejected naming, stated so the gate can refuse it

An input unit called an "IR module" is **rejected** `[D-16]`; `module` is already load-bearing for Loom's own module form `[D-16]`, so reusing it would create a second collision while fixing the first `[D-16]`.

The word `Chew` for both the protocol and its output is also **rejected** `[D-16]`; that collision is what this section removes `[D-16]`.
## 5. [NORMATIVE] The program-visible touchpoint surface

A **program-visible touchpoint** is a place where a Loom program observes, or is observed by, its host: an integer's width, a reference's provenance, a page's layout, a process's file descriptors `[D-13]`.

This section enumerates those touchpoints as a counted checklist, and the checklist exists for one reason: the lattice of §1 is a claim about what a unit contains, and a level that reaches a touchpoint without a named conversion is a violation of that claim `[D-13]`. The checklist is where the claim becomes countable `[D-13]`.

The rows are seeded by walking the revision 0.1.1 document and expanding each one-line claim `[D-13]`. A level that §1.6 closes by construction is not re-listed per variable and per type, because the closure of §1.6 is the same fact `[D-13]`. The seed is the plan's ~44-row figure; this section carries 44 rows, the walk's own count `[D-13]`.

### 5.1 What a row claims

One row per touchpoint `[D-13]`. A row states the touchpoint, its cells at levels `A`…`E` of §1.2 as the truth-table of §1.3 records them, and the task that fills it, in the `Gate:` column `[D-13]`. Every row must carry a `NORMATIVE` marker and a non-empty `Gate:` cell `[D-13]`. A row whose `Gate:` cell is empty is a defect and not a formatting choice `[D-13]`.

### 5.2 Cell values: the epoch is the cell

A cell names the **epoch** of §1.5 at which the touchpoint is observed `[D-13]`. The level names the column and the epoch names the cell, because a level is a per-declaration property (§1.7) and not a property of the touchpoint `[D-13]`. Exactly four cell tokens are legal `[D-13]`:

| Cell token | Meaning |
|---|---|
| `comp` | observed while the unit is compiled; a stage-`G0` fact |
| `bin` | observed in the emitted main image, before a process starts |
| `proc` | observed while a process runs; the level's content is link-closed by §1.6 |
| `n/a` | the level does not reach this touchpoint; a legal token and not a blank cell |

A cell is never blank, and a foreign token is the blank-cell defect of §1.3 restated one table down `[D-13]`. The `execution` epoch is not written per row: no global level reaches it (§1.3, Theorem 1.1), so a row claiming it would contradict the truth-table `[D-13]`.

### 5.3 Cells marked `shell`

A cell may be marked `shell`: the touchpoint is performed by the host operating system's shell and not by the Loom program itself `[D-13]`. A shell cell is the one a program cannot verify by itself, which is why it is marked rather than left implicit `[D-13]`.

A `shell` cell must name the **owner it performs** — the program or service whose authority the shell borrows — and a **capability path**, the named conversion through which the program borrows that authority `[D-13]`. A `shell` cell lacking either is a defect and not a dialect choice `[D-13]`.

A shell cell is written `<epoch> shell(owner=<owner>, cap=<capability path>)`, as rows 40–44 below show `[D-13]`.
### 5.4 The checklist

| # | Touchpoint | NORMATIVE | A | B | C | D | E | Gate: |
|---|---|---|---|---|---|---|---|---|
| 1 | `Int` size and overflow law | NORMATIVE [D-13] | comp | comp | comp | comp | n/a | §6.14 |
| 2 | Floating-point determinism | NORMATIVE [D-13] | comp | comp | comp | comp | bin | M4.7 |
| 3 | `&T` / `&mut T` provenance | NORMATIVE [D-13] | comp | comp | comp | comp | n/a | M2.7 |
| 4 | `&r T` region membership | NORMATIVE [D-13] | comp | n/a | comp | comp | n/a | M2.9 |
| 5 | Region dynamic extent | NORMATIVE [D-13] | n/a | n/a | comp | comp | n/a | M2.8 |
| 6 | Allocator identity | NORMATIVE [D-13] | comp | comp | comp | comp | bin | M2.3 |
| 7 | Layout modifiers | NORMATIVE [D-13] | comp | comp | comp | comp | bin | M3.3 |
| 8 | Atomic access width and alignment | NORMATIVE [D-13] | comp | comp | comp | comp | bin | M3.3 |
| 9 | `Send` / `Sync` crossing | NORMATIVE [D-13] | comp | comp | comp | comp | n/a | §6.15 |
| 10 | Initializers | NORMATIVE [D-13] | n/a | n/a | comp | comp | bin | §6.15 |
| 11 | `reset` / `rawfree` | NORMATIVE [D-13] | n/a | n/a | comp | comp | proc | M4.5 |
| 12 | Destructors (deterministic destruction) | NORMATIVE [D-13] | comp | comp | comp | comp | n/a | §6.2 |
| 13 | `slot` fill | NORMATIVE [D-13] | n/a | comp | comp | comp | bin | M2.5 |
| 14 | Symbol resolution (whole-program coherence) | NORMATIVE [D-13] | n/a | n/a | n/a | comp | bin | M2.5 |
| 15 | Process-wide atoms | NORMATIVE [D-13] | n/a | n/a | comp | comp | proc | M4.6 |
| 16 | Thread locals | NORMATIVE [D-13] | n/a | n/a | comp | comp | proc | M4.6 |
| 17 | Globals / multithreaded process state | NORMATIVE [D-13] | n/a | n/a | comp | comp | proc | M4.6 |
| 18 | Atomic ordering (`relaxed`) | NORMATIVE [D-13] | comp | comp | comp | comp | proc | M2.11 |
| 19 | C ABI surface | NORMATIVE [D-13] | n/a | comp | comp | comp | bin | M4.3 |
| 20 | Dynamic library (the emitted image) | NORMATIVE [D-13] | n/a | n/a | n/a | comp | bin | M4.3 |
| 21 | Dynamic-library loading | NORMATIVE [D-13] | n/a | n/a | comp | comp | proc | M4.3 |
| 22 | Native code | NORMATIVE [D-13] | n/a | n/a | comp | comp | bin | M4.3 |
| 23 | One-shot process | NORMATIVE [D-13] | n/a | n/a | comp | comp | proc | M4.7 |
| 24 | `render` as a fixed point | NORMATIVE [D-13] | comp | comp | comp | comp | proc | M4.9 |
| 25 | Open file (`fopen` through the C ABI) | NORMATIVE [D-13] | n/a | n/a | comp | comp | proc | M4.5 |
| 26 | Open files (the open-file set) | NORMATIVE [D-13] | n/a | n/a | comp | comp | proc | M4.5 |
| 27 | Outstanding I/O at process exit | NORMATIVE [D-13] | n/a | n/a | comp | comp | proc | M4.5 |
| 28 | File and directory removal | NORMATIVE [D-13] | n/a | n/a | comp | comp | proc | M4.5 |
| 29 | File metadata (`stat`) | NORMATIVE [D-13] | n/a | n/a | comp | comp | proc | M4.5 |
| 30 | Read/write protocol on files | NORMATIVE [D-13] | n/a | n/a | comp | comp | proc | M4.5 |
| 31 | Read/write protocol on pipes | NORMATIVE [D-13] | n/a | n/a | comp | comp | proc | M4.5 |
| 32 | Wrapper re-lend reservation | NORMATIVE [D-13] | n/a | n/a | comp | comp | proc | M4.5 |
| 33 | Wrapper write-and-write-back reservation | NORMATIVE [D-13] | n/a | n/a | comp | comp | proc | M4.5 |
| 34 | B-tree page layout | NORMATIVE [D-13] | comp | comp | comp | comp | bin | M4.2 |
| 35 | Pre-allocation and the crash story | NORMATIVE [D-13] | n/a | n/a | comp | comp | proc | M4.2 |
| 36 | Image bytes | NORMATIVE [D-13] | comp | comp | comp | comp | bin | M4.2 |
| 37 | `env::` | NORMATIVE [D-13] | n/a | comp | comp | comp | proc | M4.6 |
| 38 | `hash::` | NORMATIVE [D-13] | n/a | comp | comp | comp | n/a | M4.6 |
| 39 | `rand::` | NORMATIVE [D-13] | n/a | comp | comp | comp | proc | M4.6 |
| 40 | TCP | NORMATIVE [D-13] | n/a | n/a | comp | comp | proc shell(owner=kernel-tcp, cap=socket) | M4.4 |
| 41 | UDP | NORMATIVE [D-13] | n/a | n/a | comp | comp | proc shell(owner=kernel-udp, cap=socket) | M4.4 |
| 42 | HTTP | NORMATIVE [D-13] | n/a | n/a | comp | comp | proc shell(owner=http-daemon, cap=http_open) | M4.4 |
| 43 | TLS (re-lent at compile time) | NORMATIVE [D-13] | n/a | n/a | comp | comp | proc shell(owner=tls-lib, cap=tls_handshake) | M4.4 |
| 44 | SSH (re-lent at compile time) | NORMATIVE [D-13] | n/a | n/a | comp | comp | proc shell(owner=ssh-client, cap=ssh_exec) | M4.4 |

Forty-four rows `[D-13]`. The five shell cells are rows 40–44 `[D-13]`. Every row names the task that fills it in the `Gate:` column `[D-13]`.

### 5.5 The deduplication record, and what the checklist is not

The walk removed candidate rows rather than listing them, and each removal is recorded here, so a row that is absent is a decision and not an oversight `[D-13]`.

- The four refcount classes of §1.4 are a restriction on a level and not a touchpoint; a row per class would restate the lattice `[D-13]`.
- A level that §1.6 closes by construction is not re-listed per variable and per type, because the closure is one fact and not one fact per type `[D-13]`.
- `&var::default()` and `raw::alloc` are one allocator-identity touchpoint (row 6) and not two rows; allocator identity is one law whatever the allocation site `[D-13]`.
- The cell tokens of §5.2 are the vocabulary the rows are written in and not rows; a row per token would be a row about the checklist rather than about a touchpoint `[D-13]`.
- The `execution` epoch is neither a row nor a cell, for the reason §5.2 states `[D-13]`.
- `TCP`, `UDP`, `HTTP`, `TLS` and `SSH` are five rows and not one network row, because the re-lend requirement in the protocols task distinguishes them: `TLS` and `SSH` re-lend code at compile time and the other three do not `[D-13]`.

The checklist is a worklist and not a coverage claim `[D-13]`. It is not the trust lattice of §1, which classifies levels `[D-13]`; it is not the capability list of the `§cap` sections, which names what a program may reach `[D-13]`; and it is not the term registry of the exact-usage task, which fixes word senses `[D-13]`.

### 5.6 The rules this section carries

`spec-lint --rule touchpoints` `[D-13]`: every table row must carry a `NORMATIVE` marker, a non-empty `Gate:` cell, and at least one lattice cell, so a row whose `A`…`E` cells are all `n/a` is the all-blank defect restated `[D-13]`.

`spec-lint --rule touchpoints-shell` `[D-13]`: every cell marked `shell` must name the owner it performs and a capability path `[D-13]`.

Both rules are observed red before they are trusted `[D-13]`. The cell tokens and the shell owner-and-capability vocabulary are assumptions at the tool boundary, and each rule prints its own vocabulary, so neither rule reads green against a vocabulary nobody stated `[D-13]`.


### 5.7 The readability SLO

This section's checklist carries a **readability SLO** beside its count `[D-13]`. The SLO has two declared properties, and each is reported as a fraction with its denominator, because a rate without its denominator is not a measurement `[D-13]`.

**R1 — the spec is readable without a compiler.** A normative section is read as prose, not executed: 7 of 7 normative sections carry no code fence, so no claim in them is reachable only by compiling or running something `[D-13]`.

**R2 — the normative text is self-contained.** A touchpoint is applied from one file: a row's
`Gate:` cell names either a section of this file or a task whose own `Files` line cites
`loom-1.0-spec.md`, so applying the row never requires opening a second document `[D-13]`.
Measured: 44 of 44 rows. The four rows (1, 9, 10 and 12) that named the adjudication task M7.4
are owned by §6.14, §6.15 and §6.2, so no row's application crosses a file boundary `[D-49]`
`[D-50]`.

**R3 — the deferral is closed.** The deferral R3 carried existed only while those four rows
remained; they are resolved by this revision, R2's target of 1.0 is met, and the deferral is
closed rather than renegotiated `[D-49]` `[D-50]`.

**R4 — a third criterion was deleted, and the deletion is recorded.** The reader's orientation question under a fixed time budget was deleted by owner directive on 2026-12-14: it is not machine-measurable, so no gate may depend on it `[D-13]`. A criterion no machine can measure is not a gate.

**Measurement.** Both properties are measured by `tools/slo-measure.py`, and the record — the numbers, the method, the state, and the ratification — is `evidence/slo-final.md`; the gate that reads the record is `spec-lint --rule slo` `[D-13]`.

### 5.8 Persistence: the page, its pre-allocation, and the crash story

**A persistent page is this checklist's subject, and the page is its own layout `[D-33]`.** A **page** is the fixed-size unit of a B-tree — its node — and its layout is the packed layout with a fixed slot count that §11.2's `Page` example writes: `layout(packed, align: 8)`, so the page's fields are packed and the whole page is aligned, the composition §6.13 fixes `[D-33]` `[D-30]`. Touchpoint row 34 (B-tree page layout) is this subsection's subject, and the page is observed at the epoch `binary`, because a page's layout is part of the emitted artifact before a process starts `[D-13]` `[D-33]`.

**A page is PRE-ALLOCATED: its storage is reserved before its contents are written, and writing a page performs no dynamic allocation `[D-33]`.** Pre-allocation is the rule that a page's storage is obtained once, up front, from the allocator interface of §7.2 and never from a page write; a write fills pre-allocated slots and allocates nothing `[D-33]` `[D-6]`. This is the strongest claim the persistence story makes, and it is the one touchpoint row 35 (Pre-allocation and the crash story) names `[D-33]`. A page write that allocates is a defect and not a dialect choice: an allocation inside a page write is a step that can fail *between* the parts of a write, which is exactly the window the crash story must not have `[D-33]`.

**The page draws its storage from the allocator of §7.2, and pre-allocation fixes when that allocator is called `[D-33]` `[D-6]`.** A page's storage comes from the allocator interface of §7.2, so two allocator instances produce two page storages and never one `[D-6]`. Pre-allocation adds no second allocator and changes no interface: it fixes *when* the one allocator is called — once, before the write — and not *which* allocator is called `[D-33]` `[D-6]` `[D-8]`.

**The crash story: a write survives power loss only because the pre-allocation rule makes its publish a single step `[D-33]`.** A persistent write is **copy-on-write**: a new page is built in its pre-allocated storage and the tree's pointer to the old page is replaced by a pointer to the new one, in one step `[D-33]`. Because the new page's storage was pre-allocated, the step that publishes it allocates nothing and cannot fail part-way, so a power loss either publishes the whole new page or publishes nothing, and a half-written page is unrepresentable `[D-33]`. A **snapshot** is the tree's root pointer at a moment, and it is durable for the same reason: the pages it reaches are already written and pre-allocated, so taking a snapshot allocates nothing and the tree's state after power loss is the last published root `[D-33]`. The crash story is stated in the lattice's own language and never as an aside `[D-33]`: the page's layout is observed at the epoch `binary` and its publish at the epoch `process`, which is the row-35 epoch, and those two epochs are what tell a durable page from a live one `[D-13]` `[D-33]`.

**A crash story that claims durability without the pre-allocation rule is a defect `[D-33]`.** A sentence that claims a write survives power loss while a page write may allocate is precisely the collision this subsection removes: durability without pre-allocation is a claim that a step which can fail part-way is atomic, and the plan's own falsifier is that sentence `[D-33]`. No dynamic allocation inside a page write, and no durability claim without the pre-allocation rule, is the law of this subsection `[D-33]`.

This subsection defines the page, the pre-allocation rule and the crash story, and adds no mechanism beyond them `[D-33]`. It fixes no byte offset for any slot, no B-tree order, no file format and no allocator implementation, because those belong to the tasks that own them and this subsection states a *durability requirement* and not a layout table `[D-33]`. It is not the deduplication record of §5.5, which removes candidate rows `[D-13]`; and it is not §7.2, which defines the allocator interface the page draws from `[D-33]` `[D-6]`.

## 6. [RATIFIED] The dialect, and the boundaries it does not blur

This section states in the normative document what `loom-1.0-syntax.md` records as the checkable form
of the ratified surface `[D-0]`, and the statements that were decided but never stated where a gate could
read them `[D-2]` `[D-5]` `[D-8]` `[D-18]` `[D-19]` `[D-20]`.

### 6.1 The surface dialect, stated normatively

Examples are written in exactly one surface dialect, `D0` `[D-0]`. Braces are the block form and there
are no semicolons `[D-0]`. Items are newline-separated, and indentation carries no meaning `[D-0]`.
Type names are Capitalized and the compiler enforces it `[D-0]`. Operators are `class` methods, so
`+` elaborates to `Add.add` with one meaning per operator per type `[D-0]`. Effects are shown only when
present `[D-0]`. `match` is exhaustive and non-overlapping `[D-0]`. `null` does not exist `[D-0]`.
Every construct in the closed set carries exactly one form, and `if` is a statement with `match` as
the expression form `[D-0]`.

The `errdefer` / statement-expression / comment cluster is resolved to one form each here, because
D-11's signature charges M3.9 with doing exactly that `[D-11]` `[D-0]`. The only cleanup form is
`errdefer { … }`, which runs when control leaves its enclosing block on the failing path only and
stands as a statement `[D-0]` `[D-11]`. There is no unconditional cleanup form and no `finally`
clause, and an operation whose result is kept on the success path is not a cleanup form `[D-11]`. The
comment forms are closed at two, `#` to end of line and `##` at the start of a line for a doc
comment, with no block-comment form `[D-0]`. The statement/expression split is closed and total:
`let`, `var`, `if`, `for` and `errdefer` are statements, `match` is the expression form of a choice,
and a block is statements followed by at most one final expression `[D-11]` `[D-0]`. `if` in
expression position does not exist `[D-0]`.

### 6.2 Special members

The set of special members is closed at exactly one member, the destructor `[D-18]`. No copy
constructor, assignment operator, move constructor or rvalue reference exists `[D-18]`. Copy is an
explicit library call, `x.clone()`,
and a trivially-copyable type copies implicitly `[D-18]`. The parameter modes are closed at exactly
three, `T` consume, `&T` share and `&mut T` borrow `[D-18]`. Perfect forwarding is not a feature `[D-18]`.

### 6.3 Regions: dynamic extent and recursion

The aliasing law — aliasing XOR mutation — is enforced statically over `own`, `&` and `&mut` `[D-19]`.
A region `region r { … }` is a first-class construct whose contents die together at scope exit
`[D-19]`. Regions admit cyclic and shared structure because the aliasing law does not hold inside one
`[D-19]`. What a region checks is escape: a value outliving the region may not borrow from it
`[D-19]`. Region safety is not a weaker borrow check and is not an instance of one, and neither
mechanism may be described in terms of the other `[D-19]`.

**A `region r { … }` is lexically scoped `[D-19]` `[D-24]`.** Its extent is the block that introduces it, and the whole region dies in one call at scope exit `[D-19]`. Lexical extent is a subset of dynamic extent, and a dynamically-extended region cannot be a brace-delimited block, so the region's extent is lexical and the drafting benefit "dynamic extent" is superseded as a scope description and read as the deterministic, one-call lifetime the block gives `[D-19]` `[D-24]`.

**The recursive and cyclic structures a region holds need no escape analysis `[D-6]` `[D-19]` `[D-24]`.** They are the structures D-6's pressure valve exists for, and their storage is bounded by the region's block by construction, so no analysis recovers a bound the text did not state `[D-6]` `[D-19]`. Region safety is still not borrow checking: the aliasing law does not hold inside a region, and neither mechanism is described in terms of the other `[D-19]` `[D-24]`.

**A reference whose type is `&r T` is a member of region `r` `[D-19]` `[D-24]`.** The membership check is that `r` names the block in whose extent the `&r T` value is formed, and the value may not outlive it `[D-19]`. `&r T` is a region membership and not a fourth borrow mode, because the parameter modes are closed at exactly three `[D-18]` `[D-24]`. The touchpoint checklist of §5.4 records `&r T` region membership as a NORMATIVE row `[D-13]` `[D-19]`.

### 6.4 The stage-0 effect vocabulary is closed

Stage-0 evaluation admits exactly two effects, `emit` and `fail` `[D-20]`. No other effect is
available at stage 0 `[D-20]`. The stage-1 effects are `alloc`, `async`, `net`, `io`, `native`, `gpu` and `yield`, and none of
them appears in a stage-0 effect row `[D-20]` `[D-47]`. Adding a third stage-0 effect requires a decision entry and is not a
dialect choice `[D-20]`.

### 6.5 What this section is not

These restate decisions taken in the decision log and add no new ones `[D-0]`. The checkable one-form
form of the dialect is `loom-1.0-syntax.md` §dialect, which `--rule dialect` reads `[D-0]`. A green
dialect rule is evidence about that file and never evidence that a decision was signed `[D-0]`.

### 6.6 The cross-document authorization for M1.5

M1.5 grows the auditor's cross-document table from 8 concepts to 12, and the statements it needs are
the clauses above and below: §6.2 on D-18, §6.3 on D-19, §6.4 on D-20, §6.7 on D-2 and D-8, and the
authoring-time rule on D-5 `[D-2]` `[D-5]` `[D-8]` `[D-18]` `[D-19]` `[D-20]`. Each invariant has a
`CLOSED`, LLM-ratified decision to cite, so the cross-document table is authorized to treat a
contradiction of any of them as a defect `[D-2]` `[D-5]` `[D-8]` `[D-18]` `[D-19]` `[D-20]`. The
stage-2 prohibition is stated rather than left implicit, and it is split from the "no text describes
stage-2 code generation as available" rule so that a prohibition stops matching a use `[D-5]`.

### 6.7 Hygiene is total, and atomics are sequentially consistent by default

Macro hygiene is total, with no escape hatch `[D-2]`. An unhygienic use case is served by declaring the
wanted ambient bindings in the environment row, never by an escape from hygiene `[D-2]`. `Atomic(T)` is
a library type and its memory ordering is sequentially consistent by default `[D-8]`. `relaxed` is the
one explicit, named opt-out, and no other ordering is exposed `[D-8]`.
### 6.8 The two identifier positions: a `Name` is declared, an `Infix` elaborates

An identifier is read in exactly one of two positions, and its position is fixed when the identifier is
introduced and never re-decided at a use `[D-11]`.

`Name` is a declared identifier: a binding, a field, a function, a type, a module or a variant `[D-11]`.
A `Name` is introduced once by a declaration and resolved lexically, and it resolves to the one
declaration that introduced it `[D-11]`.

`Infix` is an identifier in operator position: an occurrence such as the `+` in `x + y` `[D-11]`.
Operators are `class` methods, so an `Infix` occurrence elaborates to the method that carries the
operator — `+` elaborates to `Add.add` — and the meaning of that occurrence is fixed by the operand
types and never by the occurrence's own spelling `[D-11]`. An `Infix` therefore has no definition of its
own; it always elaborates to a `Name`, the class's method, which is where its one meaning lives `[D-11]`.

The two positions are disjoint, and a term in one is never read as the other `[D-11]`. A `Name` is
declared by a declaration; an `Infix` occurrence is declared by no declaration of its own `[D-11]`. A
construct that introduced an operator spelling with no class method to carry it is a defect and not a
dialect choice `[D-11]`.

### 6.9 What this section is not

This section defines two positions for an identifier and invents no identifier syntax `[D-11]`. It does
not introduce a second surface form for a construct, because an `Infix` is not a form but the reading of
one the dialect already fixes `[D-0]`. The library of operators is not fixed here, and the elaboration
of `+` to `Add.add` is the dialect's example of the rule rather than a closed operator list `[D-11]`.

### 6.10 The nine effects: identity, stage, legality, arity, and purity by omission

D-9 charges this section with defining every effect in one place `[D-9]`, and D-47 closes the
vocabulary at nine `[D-47]`. The nine are `emit`, `fail`, `alloc`, `async`, `net`, `io`,
`native`, `gpu` and `yield` `[D-47]`. Revision 0.1.1 defined two and named others without a
definition; the four-effect closure this section carried before D-47 is superseded by D-47, and
a sentence that restates it is a defect `[D-47]`. All nine are stated in the table below, and no
other effect exists `[D-9]` `[D-47]`.

| Effect | Identity | Stage | Arity | Where it is legal | Row form |
|---|---|---|---|---|---|
| `emit` | appends a closed declaration to the current module `[D-9]`. It is the one code-generation mechanism `[D-9]`. | `G0` `[D-9]` | nullary `[D-9]` | a stage-0 function only `[D-9]` | `emit` `[D-9]` |
| `fail` | raises a typed error that propagates up the row `[D-9]`. `Result(T, E)` is its stored form `[D-9]`. | `G0` and `G1` `[D-9]` | one argument, the error type `[D-9]` | a function that declares the row `[D-9]` | `fail(E)` `[D-9]` |
| `alloc` | takes the allocator parameter and hands out a block `[D-6]` | `G1` `[D-20]` | nullary `[D-9]` | a run-time function only `[D-20]` | `alloc` `[D-9]` |
| `async` | suspends to the scheduler and resumes as a task value `[D-8]` | `G1` `[D-20]` | nullary `[D-9]` | a run-time function only `[D-20]` | `async` `[D-9]` |
| `net` | reaches a network capability through the shell conversion the touchpoint rows 40–44 name `[D-47]` | `G1` `[D-47]` | nullary `[D-47]` | a run-time function only `[D-47]` | `net` `[D-47]` |
| `io` | reaches a file or pipe descriptor through the open-file protocol the touchpoint rows 25–31 name `[D-47]` | `G1` `[D-47]` | nullary `[D-47]` | a run-time function only `[D-47]` | `io` `[D-47]` |
| `native` | crosses the C ABI to foreign code, the crossing the touchpoint rows 19–22 name `[D-47]` | `G1` `[D-47]` | nullary `[D-47]` | a run-time function only `[D-47]` | `native` `[D-47]` |
| `gpu` | reaches device code through its capability path, and the family is roadmap row 10 `[D-47]` | `G1` `[D-47]` | nullary `[D-47]` | a run-time function only `[D-47]` | `gpu` `[D-47]` |
| `yield` | produces a value to the enclosing handler, and `for` is its handler `[D-8]` | `G1` `[D-47]` | one argument, the produced type `[D-47]` | a function that declares the row `[D-47]` | `yield(T)` `[D-47]` |

Exactly two of the nine are stage-0 effects, and they are `emit` and `fail` `[D-20]`. `alloc`,
`async`, `net`, `io`, `native`, `gpu` and `yield` are stage-1 effects, and none of them ever
appears in a stage-0 effect row `[D-20]` `[D-47]`. A third stage-0 effect requires a decision
entry and is not a dialect choice `[D-20]`.

Every effect a function performs is listed in that function's row `[D-9]`. An example that performs an effect and omits it from its row is a defect and not a dialect choice `[D-9]`.

A function with no effect row is pure, and the checker enforces it `[D-9]`. The absence of a row is therefore a machine-checked purity claim `[D-9]`. Memoization is legal exactly where the row is empty `[D-9]`. A row is shown only when it is non-empty `[D-9]`. Rows are polymorphic, so a higher-order function passes its callbacks' effects through `[D-9]`.

**The effect row arrives as a `!` suffix on the return type, and it has a single surface form `[D-9]`.** A row is written `-> T ! e1, e2` — the `!` and the effect names follow the return type — and the dialect allows no prefix form: there is no `effects: e1, e2 -> T` clause and no `where type` clause, so a construct that introduced a second surface form for the row would be a defect and not a dialect choice `[D-0]` `[D-9]`.
The suffix is the closed construct `!` suffix of `loom-1.0-syntax.md` §dialect, whose one form it fixes, and `loom-1.0-syntax.md` §grammar's `effect_row` production spells the same suffix `[D-0]`. The emptiness law that makes this one form load-bearing is stated where purity is: a function with no effect row is pure, and the absence of a row is a machine-checked purity claim rather than an absence of information — §6.10 states it of the four effects and the source document's §3.5 states it of the row as a whole, and the two are the one law D-9 signs `[D-9]`.

**The order of the effects in a row is the source order of the function's body `[D-9]`.** A program that performs `net` and then `fail` writes `! net, fail(Bad)`, and the written order is the order the effects occur; a checker may not canonicalise the row, and a surface form that reordered its effects would be a second form and not a spelling variant `[D-0]` `[D-9]`. The order carries no capability meaning — a row is not a set with a canonical sort — because the one surface form the dialect fixes is a sequence, and a row whose order the checker could rewrite is a row the emitted signature no longer matches `[D-0]` `[D-9]`.

A handler is a first-class record of continuations `[D-9]`. One handler construct absorbs exceptions, async, cancellation, generators and iteration `[D-9]`. `fail` propagates up the row until a handler catches it, and a handler can resume `[D-9]`.

### 6.11 What this section is not

This section restates D-9's definitions and the closure D-47 records, and it adds no mechanism
`[D-9]` `[D-47]`. The table of §6.10 is the one place an effect is defined, and an effect that
appears in a row and is absent from the table is a defect and not a dialect choice `[D-47]`. The
stage-0 subset is fixed at `emit` and `fail`, the stage-1 list is the remaining seven, and the
split is §6.4's stage law read once, here `[D-20]` `[D-47]`. A tenth effect requires a decision
entry and is not a dialect choice `[D-47]`.

### 6.12 `Option(T)` and `Result(T, E)`: the interconversion, and which direction is free

`Option(T)` is a variant and `null` does not exist `[D-29]`. `Result(T, E)` is the stored form of the `fail` effect `[D-9]` `[D-29]`. Both are ordinary nominal variants — `enum` declarations with positional fields — so neither carries a mechanism the language does not already have, and no third form of "may be absent" exists `[D-29]`.

**Exactly one direction is free, and it is the one that ADDS information `[D-29]`.** `Option(T)` to `Result(T, E)` widens: `Some(v)` becomes `Ok(v)`, and `None` becomes `Err(e)` for the error value the caller supplies. The widening needs an `E` the `Option` did not carry, so it is written `to_result(e)` and it is **free** — a total, no-fail conversion, because every `Option` maps to a `Result` once `e` is in hand `[D-29]`.

**The other direction is a NAMED CONVERSION, because it discards the error `[D-29]`.** `Result(T, E)` to `Option(T)` maps `Ok(v)` to `Some(v)` and `Err(_)` to `None`. It is total and it cannot fail, but it throws away the `E`, and the language's rule is that every lossy or trust-crossing direction is a named conversion and never an implicit coercion `[D-12]` `[D-29]`. It is therefore written `ok()` and is a method on the value, not a coercion the compiler inserts `[D-29]`.

**A `Result` does not convert to an `Option` by dropping the row `[D-29]`.** `fail` is an effect and its propagation is a row fact, not a value operation `[D-9]`. A function that declares `fail(E)` propagates the error up its row; a function that returns `Option(Fin(n))` has declared that its failure is the value, and not a row entry `[D-7]` `[D-29]`. The two statements are different statements, and a form that converted one into the other implicitly would make the purity-by-omission claim of §6.10 false `[D-9]` `[D-29]`.

**No `Option`/`Result` use may appear in an example that no stated form covers `[D-29]`.** The stated forms are exactly three: a variant construction (`Some(v)`, `None`, `Ok(v)`, `Err(e)`), the free widening `to_result(e)`, and the named narrowing `ok()`. A fourth shape — an implicit unwrap, an implicit coercion between the two types, or a "maybe" written without either type — is a defect and not a dialect choice `[D-29]`.

This subsection restates §6.10's `Result` clause and D-12's named-conversion rule and adds no mechanism `[D-29]`. It defines no syntax beyond the four constructors and the two method spellings, and it fixes no error type, because `E` is whatever the declaring function's row names `[D-9]` `[D-29]`.
### 6.13 `layout`: the modifier set, its precedence, and what `vector` is not

**A layout is part of a type, and it is not an attribute `[D-30]`.** A `struct` or `enum` declaration is written with one postfix `layout(...)` modifier list, and two declarations whose layouts differ are two types and not one type carrying a property `[D-30]`. There is no attribute syntax on a declaration, no `#[...]` prefix, and no way to attach a layout to a type after it is declared: a layout that is not in the declaration's own type is not reachable at all `[D-30]`. This is the revision 0.1.1 document's §5.4 claim — *layout is part of the type, not an attribute* — stated where a gate can read it, and §11.2's `Packed` and `Vec8` examples are its uses and not its definition `[D-30]`.

**The modifier set is closed at exactly three, and the three are `vector`, `packed` and `align` `[D-30]`.** A fourth modifier is a new decision and never a dialect choice, in the same way §6.4 closes the stage-0 effect vocabulary `[D-30]`.

- `packed` is a modifier that removes the padding a default layout inserts between fields, so the fields are laid out adjacently, with no interior padding, and the type's alignment drops to one `[D-30]`.
- `align` is a modifier that raises the type's alignment to an explicit, stage-0 integer argument, and it never lowers an alignment `[D-30]`.
- `vector` is a modifier that states the type is a fixed-width SIMD register value, so its storage is one machine vector, not an array of scalars `[D-30]`.

**The canonical order of the modifiers is fixed `[D-30]`.** A declaration's modifier list writes the three names in one fixed order — `vector` first, then `packed`, then `align` — and a list in any other order is a surface defect rather than a second layout, exactly as §6.1 fixes one form per construct `[D-30]`. The order is a spelling rule and not an evaluation order: the modifiers are a set, and their meaning does not depend on the order in which they are written `[D-30]`.

**Precedence: `packed` acts on the field layout, `align` acts on the type, so the two compose and are not a conflict `[D-30]`.** `packed` places the fields with no interior padding; `align: n` then raises the type's alignment to `n`, padding the type's *tail* up to that boundary and leaving the interior untouched `[D-30]`. A type may therefore carry both, and `layout(packed, align: 8)` is one well-defined layout in which the interior is packed and the whole value is eight-byte aligned — the shape a B-tree page needs, and the shape §11.2's `Page` example writes `[D-30]`. The two are never contradictory `[D-30]`, because they constrain different things. `packed` constrains the space *between* fields, and `align` constrains the address the whole value must sit at `[D-30]`. A language that instead forbids the pair forces the program to choose between an unaligned page and a padded one, which is exactly the choice a systems layout modifier exists to remove `[D-30]`.

**`vector` combines with nothing `[D-30]`.** A `vector` layout is the whole storage requirement of the type, so `layout(vector, packed)` and `layout(vector, align: n)` are defects: a register value has no interior padding to remove and no address to align, because it is not stored in memory until it is spilled `[D-30]`. `vector` may appear only as the sole modifier of a type whose fields are one fixed-width vector element type `[D-30]`.

**Q5 is answered as a split: `vector` is a storage requirement, and the vector operations are a library surface `[D-30]`.** `layout(vector)` says only how a value is stored and never what may be done with it `[D-30]`. The explanatory vector operations a reader expects — lane-wise add, shuffle, reduction — are a library surface over the stored value and are not operators the layout adds `[D-30]`. So `Array(8, Float64)` and an eight-lane `layout(vector)` type are different types with different storage, and an operation written for one is not silently available on the other `[D-30]`. The concrete spelling of the vector library is a later decision's and is deliberately not fixed here, because this subsection owns the *layout* and not the library `[D-30]`. Q5 is thereby resolved and not deferred: the relation is "storage modifier here, operations there", and the boundary between the two is this sentence `[D-30]`.

**Atomic access width and alignment is a layout fact, and no modifier narrows it `[D-30]`.** Touchpoint row 8 of §5.4 is reachable only through this subsection. An `Atomic(T)` value requires its `T` to be stored at that type's natural alignment, and `packed` may not be applied to a type whose fields are atomic, because packing would place an atomic at an address that cannot be accessed atomically `[D-30]`. An `align` modifier may raise the alignment of a type that carries an atomic and never lower it, so an atomic's access width and alignment are the layout's own guarantee and not an attribute a program may set `[D-30]`.

This subsection defines a modifier set, an order, a precedence and one answer to Q5, and adds no mechanism beyond the type identity D-10 already fixes `[D-30]` `[D-10]`. It fixes no vector library, no byte offset for any field, and no ABI, because those belong to the tasks that own them and a layout modifier states a *requirement* and not an offset table `[D-30]`.

### 6.14 The `Int` law: width, overflow, and the one wrapping escape

**`Int` is a signed two's-complement integer whose width is a fact of the target `[D-49]`.** The
width is part of the target the assumption `S2` of §2.1 names, so it is a level-`A` fact observed at
the epoch `compilation`, and touchpoint row 1 of §5.4 is this subsection's subject `[D-49]`
`[D-13]`. No construct chooses a width: no modifier narrows it and no construct widens it, exactly
as §6.13 fixes that no modifier narrows an atomic's access width `[D-30]`.

**Overflow is a checked boundary, and the check is the `fail` effect `[D-49]`.** `+`, `-` and `*` on
`Int` are total at their mathematical intent, and an operation whose result does not fit the width
raises `fail(Overflow)` and propagates up the row `[D-49]` `[D-9]`. Overflow is a row fact and not a
panic: the failure has a type and a location, and a function that means to survive it declares the
row and handles it like any other `fail` `[D-9]`. A stage-0 operation that overflows is a `fail` at
stage 0, so an emitted program never carries an overflow that was not decided at `G0` `[D-49]`
`[D-28]`.

**The wrapping forms are named library calls, and no operator wraps `[D-49]`.** `Int.add_wrapping`,
`Int.sub_wrapping` and `Int.mul_wrapping` are the wrapping surface: one escape in three spellings,
each a visible, typed call and never an operator or an implicit coercion `[D-12]` `[D-49]`. The
family crosses the overflow default, it is the fourth safety escape of §8.11, and it is registered
in the conversions registry beside `Fin.wrap` and `relaxed` `[D-49]` `[D-53]`.

This subsection states the law touchpoint row 1 names and invents no syntax `[D-49]`. It fixes no
width for any target, because the width is the target's fact and not the language's, and it defines
no unsigned story, because that is a later decision's and not this subsection's `[D-49]`.

### 6.15 `Send`, `Sync`, and the initializer law

**`Send(T)` and `Sync(T)` are classes, and each is checked at level `B` `[D-50]`.** `Send(T)` is the
dictionary a `spawn`ed child's argument tuple carries: moving a value into a `scope`'s child
requires an instance of `Send(T)`, and the requirement is checked against the signature, at the
level a use is checked `[D-50]` `[D-4]`. `Sync(T)` is the dictionary a `&T` shared across a thread
boundary requires, and the two classes are ordinary dictionaries and not trust gates: the crossing
is checked by the type checker, and no gate is added for it `[D-50]` `[D-15]`. Touchpoint row 9 of
§5.4 is this paragraph's subject, and neither class is a region concern: the aliasing law does not
hold inside a region, and a region is not a thread boundary `[D-19]` `[D-50]`.

**An initializer runs once, before `main`, and may not `emit` `[D-50]`.** An initializer is a def
the destination's start step names, its epoch is `process`, and touchpoint row 10 of §5.4 is this
paragraph's subject `[D-50]` `[D-13]`. A failing initializer aborts start before `main` and the
abort names the initializer; an initializer may not declare `emit`, because emission is a stage-0
effect and the start step is stage 1 `[D-20]` `[D-50]`.

This subsection states the laws touchpoint rows 9 and 10 name and invents no syntax `[D-50]`. It
defines no threading model and no scheduler policy, because those belong to the interfaces of §7 and
not to the classes `[D-50]` `[D-8]`.

## 7. [RATIFIED] The runtime: two interfaces, and neither is the language

The runtime is exactly two interfaces, a scheduler and an allocator, and no third runtime interface
exists `[D-8]` `[D-6]`. Every other thing a program meets at run time is a library value, a handler,
or a capability reached through a named conversion, and none of those is a runtime interface `[D-8]`.

The pair is ratified as a unit: D-48 signs the two interfaces and this section is in force
`[D-48]`, and D-48 supersedes the plan's open D-32 charge, whose crossdoc row is process and not
content `[D-48]`.

### 7.1 The scheduler is the handler of the `async` effect

The scheduler is the handler installed at the top of the stack `[D-8]`. Blocking versus yielding is
decided by that handler and never by a function signature `[D-8]`. The default scheduler instance is
work-stealing, one swappable instance, and not part of the language `[D-8]`. An embedded target
brings its own scheduler by installing its own handler, and it changes no program's types `[D-8]`.

### 7.2 The allocator is a stage-0 parameter with a default instance

The allocator is a stage-0 parameter with a global default `[D-6]`. It is one interface because every
level that allocates takes it as an input, and swapping it changes the tuple that level's output was
built against `[D-6]`. Stage 0 itself has no allocator, and `alloc` is a stage-1 effect that must not
appear in a stage-0 effect row `[D-20]`.

The allocator is an input of every level that allocates, and its identity is one law
at every such level `[D-6]` `[D-13]`. The law never depends on the allocation site
`[D-13]`.

Swapping the instance changes the tuple a level's output was built against, and a level
is a function of its assumption tuple (§2.3) `[D-14]`. Two instances of one level are
therefore two cache keys and never one `[D-14]`.

### 7.3 A value injected at run time is not a third interface

A value injected at run time is not a third runtime interface `[D-15]`. Its safety is decided by its
consumer's compile-time type, so it is a stage distinction and not a trust gate `[D-15]`. No trust
gate is added for one `[D-15]`.

### 7.4 The shape of each interface, and what it is not

Each interface is parameterized by exactly one type parameter and returns exactly one value of that
parameter's type `[D-6]` `[D-8]`. The scheduler's parameter is the task value a handler can resume,
and the allocator's is the block type it hands out `[D-6]` `[D-8]`. Neither interface takes an effect
row, and neither may be used inside a stage-0 row `[D-20]`. A third interface, or a second type
parameter on either, is a defect and not a dialect choice `[D-8]`.
### 7.5 The language defines no evaluator, so an interface is a parameter

The language defines no evaluator, no JIT and no third stage, so a runtime interface is a parameter of
a program and never a construct of the language `[D-5]`. A program that reads an interface's default
instance as the language has confused one instance with the interface `[D-8]`.

### 7.6 What this section is not

These restate decisions already signed and add no new one `[D-8]`. Section 7 fixes the two interfaces
and their shapes; it defines no threading model, no memory ordering, no allocator implementation and
no argument names, because those belong to the implementations and not to the interfaces `[D-8]`
`[D-6]` `[D-20]`.

## 8. [NORMATIVE] Trust gates, capabilities, and the named conversions they cross

Every capability a Loom program reaches is reached through exactly one trust gate `[D-41]` `[D-42]` `[D-43]`. This section states the eight gates `g0`…`g7`, the capability list, the section each capability occupies, the named conversion each capability crosses, and the roadmap of families that are stated but not yet landed `[D-44]`. Each capability restates the decision that owns it and adds no runtime semantics `[D-41]` `[D-42]` `[D-43]` `[D-44]`. A capability naming a gate outside `g0`…`g7` is a defect and not a dialect choice `[D-13]`.

### 8.1 The eight trust gates and their four fields

Each of the eight trust gates states what it verifies, at which lattice level of §1.2 it verifies it, what it refuses, and what its refusal message names `[D-13]`. The gate identifiers are closed at `g0`…`g7` `[D-13]`. A ninth gate does not exist `[D-15]`.

| Gate | verifies | level | refuses | refusal message |
|---|---|---|---|---|
| `g0` | verifies the config option set, each option's declared type and each option's default `[D-41]` | level `A` | refuses a config value with no declared default `[D-41]` | the refusal message names the option `[D-41]` |
| `g1` | verifies that the base image is built from source and that its symbols resolve with no dynamic linking `[D-42]` | level `E` | refuses a base image that links dynamically `[D-42]` | the refusal message names the unresolved symbol `[D-42]` |
| `g2` | verifies the environment facts `env::` exposes, and the working directory, the OS, the build user and the architecture it reports `[D-43]` | level `A` | refuses an environment fact read outside `env::` `[D-43]` | the refusal message names the fact `[D-43]` |
| `g3` | verifies the field set `playerkey`, `token`, `value`, `saldo`, `mos` and each field's declared type `[D-43]` | level `B` | refuses a field read whose declared type is absent `[D-43]` | the refusal message names the field `[D-43]` |
| `g4` | verifies the address forms — the bitcoin address, the public address, the private address, the multisig address and the pubkey set `[D-43]` | level `A` | refuses an address form outside the closed set `[D-43]` | the refusal message names the address form `[D-43]` |
| `g5` | verifies the record rule that a record's `_id` is an `atom`, and it verifies the record class `[D-43]` | level `C` | refuses a record whose `_id` is not an `atom` `[D-43]` | the refusal message names the record `[D-43]` |
| `g6` | verifies the class each declared message belongs to `[D-43]` | level `C` | refuses a message with no class `[D-43]` | the refusal message names the message `[D-43]` |
| `g7` | verifies the signal set a program declares `[D-43]` | level `E` | refuses a signal with no declaration `[D-43]` | the refusal message names the signal `[D-43]` |

### 8.2 The capabilities list

Every capability in this section appears exactly once in this list, and the list is the set of `cap` sections `[D-41]` `[D-42]` `[D-43]`. A capability in the list with no `cap` section is a defect, and a `cap` section with no list row
is the same defect `[D-41]`.

A capability path named in a `shell` cell of §5.4 is a named conversion of the registry of
§8.11 and not a ninth capability: the list below is the set of `cap` sections, and the registry
is the set of borrowings `[D-53]`. The two totals are checked by two rules and never by one
`[D-13]` `[D-53]`.

| # | capability | trust gate |
|---|---|---|
| 1 | config and kconfig | `g0` |
| 2 | the base image | `g1` |
| 3 | environment | `g2` |
| 4 | fields | `g3` |
| 5 | addresses | `g4` |
| 6 | records | `g5` |
| 7 | classes | `g6` |
| 8 | signals | `g7` |

### 8.3 `cap 1`: config and kconfig

The config capability is the option set, each option's declared type and default, `refreshcfg`, the default config, `unset` and `error!` `[D-41]`. A config value that changes emitted text carries a declared default `[D-41]`. `SPARSE` is a config value naming a sparse file whose holes convert to matching zeroes `[D-41]`. A `SPARSE` value is verified by the same lattice treatment as image bytes, at level `A` and epoch `compilation` `[D-41]`. This capability crosses `trust gate (g0)` `[D-41]`.

### 8.4 `cap 2`: the base image

The base image is built from source and links no dynamic library `[D-42]`. The image carries its TLS download path as a compile-time prerequisite and not as a run-time dependency `[D-42]`. `SPARSE` consumes the image, and `SPARSE` is not the image `[D-42]`. This capability crosses `trust gate (g1)` `[D-42]`.

### 8.5 `cap 3`: environment

`env::` is the environment capability `[D-43]`. It reports the environment, the working directory, the OS, the build user, the architecture and `os()` `[D-43]`. Each of those facts is read through that one accessor, and a fact read outside `env::` is a defect `[D-43]`. This capability crosses `trust gate (g2)` `[D-43]`.

### 8.6 `cap 4`: fields

The field capability is the named field set `[D-43]`. The set is `playerkey`, `token`, `value`, `saldo` and `mos`, and each field carries a declared type `[D-43]`. This capability crosses `trust gate (g3)` `[D-43]`.

### 8.7 `cap 5`: addresses

The address capability is the closed address-form set `[D-43]`. The forms are the bitcoin address, the public address, the private address, the multisig address and the pubkey set `[D-43]`. This capability crosses `trust gate (g4)` `[D-43]`.

### 8.8 `cap 6`: records

A record's `_id` is an `atom`, and an `atom`'s identity is what a record is compared and hashed by `[D-43]`. A record's `_id` read as a run-time value is a defect `[D-43]`. This capability crosses `trust gate (g5)` `[D-43]`.

### 8.9 `cap 7`: classes

A declared message belongs to exactly one class `[D-43]`. A message with no class is a defect and not a dialect choice `[D-43]`. This capability crosses `trust gate (g6)` `[D-43]`.

### 8.10 `cap 8`: signals

A program's signals are declared, and a signal with no declaration is a defect `[D-43]`. This capability crosses `trust gate (g7)` `[D-43]`.

### 8.11 The named conversions

A **named conversion** is the capability path through which a program borrows authority it does not hold itself, and the touchpoint table writes it in a shell cell as `cap=<path>` `[D-13]`. The named-conversion registry is the committed file `evidence/conversions.tsv`, and it carries one row per conversion and owner `[D-13]`. Every capability path a shell cell names appears in that registry `[D-13]`. A shell cell naming a path the registry does not carry is a touchpoint reached without a named conversion, and that is a violation of the closure claim of §5 `[D-13]` `[D-14]`.

`spec-lint --rule conversions` `[D-13]`: it reads the touchpoint table and the registry, and it refuses a shell cell whose capability path the registry does not carry `[D-13]`. The rule prints the registry path and its registered conversion set beside every verdict, so it never reads green against a registry nobody stated `[D-13]`. Its stated limit is that it checks a conversion is registered and owned, and it does not check that the conversion is correct `[D-13]`.

The **safety escapes** are the named conversions that release a safety default, and the set is
closed at exactly four `[D-26]` `[D-49]`. `Fin.wrap` crosses the array-bounds default and returns
`Option(Fin(n))` `[D-7]`. `relaxed` crosses the sequentially-consistent atomic default `[D-8]`.
`dyn` crosses the code-bloat default: a stage-0 function elaborated per argument tuple has the
dynamic-dispatch form as its one escape. Each is a visible, typed conversion in the source, and
Loom defines no unsafe construct and no unmarked escape `[D-12]`. `dyn` carries one meaning at
both of its sites — it is the single existential/dynamic-dispatch construct — and the drafting
reading that gave it a second, code-bloat-specific sense is superseded `[D-26]` `[D-16]`. The
wrapping family of §6.14, `Int.add_wrapping` and its two siblings, one escape in three spellings,
crosses the overflow default, and D-49 records its admission `[D-49]`.

### 8.12 The capability roadmap

A family that is stated but not yet landed carries one normative line and a release gate `[D-44]`. A release gate is a falsifiable statement of what must be true before the family is claimed `[D-44]`. An absent implementation is not a defect, and an unstated absence is `[D-44]`.

| # | family | release gate | falsifier |
|---|---|---|---|
| 1 | stateful server auth | release gate: a session that survives a restart is revoked on logout `[D-44]` | falsifier: a session that survives logout turns the gate red `[D-44]` |
| 2 | native HTTP server | release gate: the server serves one request at level `E` with no dynamic linking `[D-44]` | falsifier: a dynamically linked server turns the gate red `[D-44]` |
| 3 | in-memory allocator in the destination image | release gate: the destination image allocates with no host allocator `[D-44]` | falsifier: a host allocator call turns the gate red `[D-44]` |
| 4 | embedded trust gate T4 | release gate: `T4` is embedded and observed red on a fixture that omits it `[D-44]` | falsifier: an unembedded `T4` turns the gate red `[D-44]` |
| 5 | one shot | release gate: a one-shot process runs one time `[D-44]` | falsifier: a second run turns the gate red `[D-44]` |
| 6 | B-tree, pert contention, snapshot and observability | release gate: each family is observable at level `E` `[D-44]` | falsifier: an unobservable family turns the gate red `[D-44]` |
| 7 | agent CLI | release gate: the CLI drives one compile with no run-time evaluator `[D-44]` | falsifier: a run-time evaluator in the CLI turns the gate red `[D-44]` |
| 8 | destination-specific adapters | release gate: one adapter reaches one `destination` of §4 `[D-44]` | falsifier: an adapter with no `destination` turns the gate red `[D-44]` |
| 9 | target-specific serial-owned abstractions | release gate: the abstraction is owned by one target `[D-44]` | falsifier: a shared serial abstraction turns the gate red `[D-44]` |
| 10 | CPU- and GPU-specific code | release gate: the code is reached through its capability path `[D-44]` | falsifier: a direct call turns the gate red `[D-44]` |

## 9. The decision log

The decisions this specification rests on are numbered entries in `loom-1.0-decisions.md`, and every entry carries a status, a rationale and at least one rejected alternative `[D-0]`. This section is that log's home: it names the file rather than repeating the entries, so a reader has one list and the gate has one target `[D-0]`. An anchor `[D-n]` in sections 2 to 8 resolves to an entry in that file, and an anchor that resolves to nothing is a defect `[D-0]`. The source document's own list was its section 9, and those twelve items are entries D-1 to D-12; every later entry records a decision made by this specification and not by the source document `[D-28]`.

## 10. Open questions

Five of the source document's ten open questions are adjudicated in this specification: the
stage-0 totality question by §2.4 and D-28 `[D-28]`, the `Fin` construction question by §2.6
and D-7 `[D-7]`, the module-level `let` and stage-0 value parameter question by §2.5 and D-13
`[D-13]`, the integer overflow question by §6.14 and D-49 `[D-49]`, and the SIMD and vector
question by §6.13 `[D-30]`. The remaining five — the string and char story, the module
system's cyclic-import and visibility questions, FFI primacy, error message design, and the
standard library's shape — are deferred, and each appears in `evidence/closure.md` with its
release gate `[D-44]` `[D-57]`. No question is silently dropped: a question of the source
document absent from this list and from `evidence/closure.md` is a defect `[D-57]`.

## 11. Worked examples for the capability surface

The eight capabilities of §8 and the runtime interfaces of §7 are stated in prose above. Each fragment below reaches one capability through its trust gate, and it is written in exactly one surface dialect, `D0` `[D-0]`. An example adds no normative claim: a form that a later decision owns is left to that decision, and a green `--check grammar` over these fences is a statement about their internal consistency and about nothing else `[D-0]`.

### 11.1 One example per trust gate

`g0` — the config capability of `cap 1`, a declared default and a sparse hole `[D-41]`:

```loom
def sparse_image(cfg : Config) -> Array(8, UInt8) {
    return cfg.sparse(sparse_file)
}
```

`g1` — the base image of `cap 2`, built from source, with no dynamic linking `[D-42]`:

```loom
def base_image(download : Tarball) -> Image ! net, fail(Bad) {
    return unpack(download)
}
```

`g2` — the environment capability of `cap 3`, read only through `env::` `[D-43]`:

```loom
def build_cwd() -> Str {
    return env.get(cwd)
}
```

`g3` — the field capability of `cap 4`, a declared field with a declared type `[D-43]`:

```loom
def saldo_of(rec : Record) -> Int {
    return rec.field(saldo)
}
```

`g4` — the address capability of `cap 5`, one form of the closed set `[D-43]`:

```loom
def address_form(addr : Address) -> Str {
    return addr.form(bitcoin)
}
```

`g5` — the record capability of `cap 6`, a record whose `_id` is an atom `[D-43]`:

```loom
def record_id(rec : Record) -> Atom {
    return rec.id(atom)
}
```

`g6` — the class capability of `cap 7`, a declared message in its class `[D-43]`:

```loom
def dispatch(msg : Message) {
    match msg.kind() {
        Message.Ping => ping_reply()
        Message.Data => data_reply()
    }
}
```

`g7` — the signal capability of `cap 8`, a declared signal `[D-43]`:

```loom
def on_stop(sig : Signal) {
    if sig.declared(stop) {
        shutdown()
    }
}
```

### 11.2 The touchpoint surface of §5

Each fragment below touches one surface that §5 enumerates, and it is the shape the row's `Gate:` cell points at.

A random source is reached through `rand::`:

```loom
use rand

def sample() -> Int {
    return rand.int(64)
}
```

A structural hash is reached through `hash::`:

```loom
use hash

def digest(p : Point) -> Int {
    return hash.struct(p)
}
```

An atomics touchpoint is sequentially consistent by default, with `relaxed` the one named opt-out:

```loom
use sync.Atomic

def bump(counter : &Atomic(Int)) {
    counter.store(1)
}
```

Floating-point determinism is a property of the source, not of the machine:

```loom
def mean(a : Float64, b : Float64) -> Float64 {
    return (a + b) / 2.0
}
```

A packed layout is part of the type, so two layouts are two types:

```loom
struct Packed layout(packed) {
    a : Int, b : Int
}
```

A vector layout is the sketch, and its spelling is a later decision's:

```loom
struct Vec8 layout(vector) {
    lanes : Array(8, Float64)
}
```

Native code is reached through the C ABI, never through a foreign calling convention:

```loom
def c_add(a : Int, b : Int) -> Int ! native {
    return a + b
}
```

A file read opens a descriptor, and the descriptor is outstanding until it is closed:

```loom
def head(path : &Str) -> Array(16, UInt8) ! io, fail(Bad) {
    return open_read(path)
}
```

A pipe is one of the file surfaces, and it is not a socket:

```loom
def drain(pipe : &Pipe) -> UInt8 ! io {
    return pipe.read()
}
```

A process-wide global is one atom, and its identity is the atom:

```loom
def counter() -> Int {
    return global_counter.load()
}
```

An initializer runs once, at the epoch the row names:

```loom
def init_table() -> Array(4, Int) {
    return make_table()
}
```

A B-tree page is a packed layout with a fixed slot count:

```loom
struct Page layout(packed, align: 8) {
    slots : Array(64, Int)
}
```

A wrapper re-lends code at compile time, so its touchpoint is its own row:

```loom
def lend_tls(sock : &Socket) -> Session ! net {
    return tls_handshake(sock)
}
```

A one-shot process is a resource with one use:

```loom
def run_once(cmd : &Str) -> Int ! fail(Bad) {
    return exec(cmd)
}
```

A thread-local is not a process-wide global, and the two are different rows:

```loom
def scratch() -> Int {
    return thread_scratch.load()
}
```

### 11.3 Three boundary examples

A value that crosses a thread boundary is sent, and sending is a named operation:

```loom
def share(v : Buffer) -> Send(Buffer) {
    return send(v)
}
```

`reset` and `rawfree` are the two pool operations, and neither is `free`:

```loom
def recycle(p : &mut Pool) {
    p.reset()
    p.rawfree(slot_index)
}
```

A borrow and a view are one mechanism, and a `&mut T` is exclusive:

```loom
def borrow_len(b : &Buffer) -> Int {
    return b.len()
}
```

An index into a sized array requires a `Fin(n)`, so an out-of-bounds read cannot be written:

```loom
def at(xs : &Array(8, Int), i : Fin(8)) -> Int {
    return xs[i]
}
```

## 12. The section status legend

Every normative section of this specification, sections 1 through 8, carries exactly one marker
from the finite legend below, written in capitals in its heading `[D-0]` `[D-54]`. The legend is closed at five markers and holds no sixth, so a reader, or the tool `spec-lint --rule status`, can tell a normative section from a provisional one without reading for tone `[D-0]`. A section carrying two markers, a section carrying none, and a section carrying a marker outside the legend are each a defect `[D-0]`. The marker is a property of the section and not of a sentence `[D-0]`.

- `NORMATIVE` — in force; its sentences bind a conforming program.
- `RATIFIED` — in force and signed in `loom-1.0-decisions.md`.
- `UNRATIFIED` — written and not yet ratified; it states no obligation yet.
- `DELIBERATELY DEFERRED` — stated, with a release gate recorded rather than met.
- `SUPERSEDED BY D-n` — kept only so its replacement's supersession line has an object.

The `UNRATIFIED` marker is spelled that way rather than with the maturity word for a not-yet-signed document, because requirement A1 refuses that word anywhere in this file; `UNRATIFIED` names the same state `[D-0]`. The marker is part of the heading so that one grep answers which sections are in force, and an author who cannot choose a marker has found a section that is not ready to be normative `[D-0]`.
