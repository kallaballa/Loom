# Loom Language Specification, Draft 0.1.1

Working title Loom. A staged, effect-typed, ownership-based language for systems-critical and general-purpose programming. This draft consolidates every decision from the design sessions; prose semantics, no formal calculus yet.

Revision 0.1.1: all 16 audit resolutions applied (stage-0 effect vocabulary unified on `emit`/`fail`, region example corrected, `fn` type-former deleted, no-unsafe promoted to decision 12, runtime defined as two interfaces); re-audit clean, 0 findings.

## 1. Goals and non-goals

**Goals**

1. One way to do each thing. A feature ships only if no existing composition covers it; when a new feature overlaps an old one, the old one is removed first.
2. Systems performance without C heritage: value semantics by default, deterministic destruction, layout control, no hidden allocation or indirection.
3. Metaprogramming that *is* programming: the compile-time language is the language, total, debuggable, with errors that point at real code.
4. Data races, bounds violations, null dereferences, and use-after-free are ill-typed, not UB.
5. Deterministic, reproducible builds: the compiler is a pure function from source to program.

**Non-goals**

- No runtime code generation. Stage 2 (JIT) is permanently out; `code` values exist only at stage 0 and the runtime has no evaluator.
- No exceptions, no preprocessor, no inheritance, no subtyping, no GC, no header files.
- No C++ interop. Clean break. FFI is an open question, not a design input.

## 2. The staged core

### 2.1 Stages

Every value has a stage. Stage 0 is program-construction time, stage 1 is run time. There are no further stages.

- `Type` and `code T` exist only at stage 0.
- Ordinary types (`Int`, `List(T)`, `Array(n, T)`) exist at all stages.
- A function's stage is inferred from its parameters: any function consuming a stage-0-only type is a stage-0 function. No separate syntax, no `template` keyword.

### 2.2 Stage 0 is total

Stage-0 evaluation admits structural recursion only, no general recursion, and exactly two effects: `emit` and `fail`. Consequences:

- Compilation terminates; type checking is decidable.
- Stage-0 evaluation is deterministic and cacheable (monomorphization is memoization of a pure function).
- Metaprogramming failures are ordinary errors in ordinary functions, with ordinary locations and stack traces. A stage-0 program can be stepped through in a debugger.

Stage 1 permits general recursion and the full effect system.

### 2.3 Dependence rule

Types may depend on stage-0 values, never stage-1 values. Dependence flows strictly downward. This gives `Array(n, T)` with `n` a stage-0 integer and `Fin(n)` without committing to full dependent types.

### 2.4 Open code

Code fragments are first-class stage-0 values. `code T` is closed code producing a `T`. Open fragments carry their environment in their type: the type of `x + 1` is `code {x : Int}. Int`.

- Quotation records free variables into the environment row.
- Splicing `$$e` checks that the ambient context supplies the fragment's environment.
- A fragment's body is type-checked at definition time under exactly its declared parameters and environment. Instantiation-time compile failures are unrepresentable.
- Cross-stage persistence: stage-0 values inside a quotation must be liftable (types, numbers, strings) or they join the environment row. No implicit captures.
- Hygiene is total, with no escape hatch. Unhygienic use cases are subsumed by declaring wanted ambient bindings in the environment row: anaphora with a receipt.

### 2.5 Emission

`emit` is a stage-0 effect appending a closed declaration to the current module. It is the only code-generation mechanism: no macro language, no attributes-with-codegen, no plugin API. A compiler plugin is a stage-0 function with the `emit` effect.

- Emission order is the deterministic dataflow order of stage-0 evaluation, so the emitted program is a pure function of the source.
- Forward references to emitted declarations go through `slot`, a signature-checked reservation. An unfilled slot is a link-time error naming the slot. Filling a slot type-mismatches the signature: compile error at the emit site.

## 3. Types

### 3.1 Nominal data, structural functions

- `struct` and `enum` are nominal. Layout is part of the type: `layout(packed, align: 8)`; two layouts are two types.
- Records of functions (classes, dictionaries, handlers, vtables) are structural. A vtable is a value.
- No inheritance, no subtyping, no variance. Three polymorphism axes, one per phase:
  - stage 0: typeclass dictionaries, resolved by implicit search;
  - stage 1: existentials, `dyn C` packs a value with its dictionary;
  - any stage: records of functions passed explicitly.

### 3.2 Instances

One mechanism: dictionaries are records of functions, always. The class layer is implicit resolution over that mechanism.

- Global uniqueness: one instance of a class per type, program-wide. Orphan instances are forbidden. Two competing implicit dictionaries do not exist.
- Explicit dictionary passing is always legal and is what implicit resolution elaborates into.
- Emitted instances are checked for coherence at the `emit` site.

### 3.3 Variants and matching

`enum` declares a variant with positional fields. `match` is exhaustive and non-overlapping; overlap is an error in the fragment, not a resolution order to memorize. `Option(T)` is a variant; null does not exist. `Result(T, E)` is the stored form of the `fail` effect.

### 3.4 Inference

Bidirectional, local. Annotations required at definition boundaries; inference within. No whole-program inference, no `auto` in signatures, no CTAD, no dangling `decltype`.

### 3.5 Purity

A function with no effect row is pure, and the checker enforces it. Effects are listed only when present; absence of a row is a machine-checked purity claim. Memoization (including monomorphization) is legal exactly where the row is empty.

## 4. Effects

### 4.1 Rows

Every function's signature carries an effect row, shown only when non-empty: `-> T ! alloc, fail(E)`. Rows are polymorphic, so higher-order functions pass their callbacks' effects through truthfully.

### 4.2 Handlers

Handlers are first-class records of continuations. `handle e with { ... }` installs one. One construct absorbs five C++ subsystems:

- exceptions: `fail(E)` plus a handler, typed in the signature, no invisible control flow, no exception-safety tiers;
- async: the scheduler is the handler of the `async` effect; no function coloring, one library works in both worlds;
- cancellation: cancelling a scope is a handler that unwinds its children;
- generators and iteration: `yield` is an effect; `for` is a handler; the iterator category hierarchy is a desugaring;
- compiler plugins: `emit` at stage 0 is the same concept.

### 4.3 Errors

`fail` propagates automatically up the row until a handler catches it. No `?` chains, no try/catch mid-logic. Handlers can resume the continuation with a recovery value.

## 5. Memory and values

### 5.1 Three ways to hold data, plus regions

1. **Value**: the default. Structs, arrays, tuples are values: assignable, comparable, no decay.
2. **`own T`**: unique ownership, moved, deterministic destruction (RAII).
3. **`&T` / `&mut T`**: borrows. Non-null, no arithmetic, provenance tracked. Nullable is `Option(&T)`, a different type.
4. **`&r T`**: region reference, first-class `region r { ... }` construct. Shared, cyclic graphs allocate freely inside `r`; the whole region dies in one call at scope exit. No refcounting, no `Rc<RefCell>` gymnastics. Values escaping a region may not borrow from it; checked.

### 5.2 Aliasing law

Aliasing XOR mutation is enforced everywhere. `&mut` is a proof of uniqueness. Regions are the pressure valve for genuinely shared structure: a different mechanism, not an exception. Lifetimes are inferred aggressively; annotations only at API boundaries.

### 5.3 Special members

One special member exists: the destructor. No copy constructors, no assignment operators, no rvalue references, no value-category overloading. Copy is an explicit library call (`x.clone()`); trivially-copyable types copy implicitly; everything else moves. Exactly three parameter modes: `T` (consume), `&T` (share), `&mut T` (borrow). Perfect forwarding is not a topic.

### 5.4 Initialization and layout

One initializer: `Foo{a: 1, b: 2}`, designated fields. Layout is part of the type, not an attribute. Allocators are stage-0 parameters with a global default; no placement new.

### 5.5 Bounds

Indexing an `Array(n, T)` requires a `Fin(n)`, so it cannot be out of bounds and emits no check. The single checked boundary is `Fin.wrap : Int -> Option(Fin(n))`. Slices `&[T]` carry length; bounds checks are the default, and the escape is a visible, typed conversion. Loom defines no unsafe construct: every escape from a safety default (`Fin.wrap`, `dyn`, `relaxed`) is a named conversion in the source, never an unmarked block.

## 6. Concurrency

### 6.1 Races are ill-typed

A data race requires a shared mutable reference across threads; the aliasing law makes that state unrepresentable. `Send` and `Sync` are auto-derived permissions (inferred from structure at stage 0): `own T` is Send if `T` is; regions never are; `&T` crosses tasks only if `T` is Sync. Crossing with the wrong reference does not type-check. There is no data-race UB because there are no data races.

### 6.2 Ownership of execution

`spawn` only occurs inside `scope s { ... }`; children are joined or cancelled at scope exit. Detached threads do not exist. Every running task has an owner, always. Cancellation is a handler; "cancelled but still running" is unrepresentable.

### 6.3 Async and schedulers

Async is the `async` effect. Blocking vs yielding is decided by the handler at the top of the stack, not by function signatures. The runtime is two interfaces, a scheduler and an allocator; the default scheduler instance is work-stealing and swappable at stage 0: the handler is the scheduler, so an embedded target brings its own executor.

### 6.4 Parallelism and atomics

- `par for` / `par fold`: deterministic data parallelism, same input gives the same reduction tree.
- `Atomic(T)` is a library type. Memory model: sequentially consistent by default; `relaxed` is an explicit, named opt-out. No six-ordering roulette.

## 7. Surface syntax

Braces for blocks, newline-separated items, no semicolons, Capitalized types enforced by the compiler, operators as typeclass methods (`+` elaborates to `Add.add`, one meaning per operator per type), effects shown only when present. Full sketch, worked example, and grammar in the companion document "Loom: Surface Syntax Sketch v0.1".

## 8. Compilation model

- The compiler is an interpreter for stage 0; the linker is its output.
- Elaboration of a stage-0 function per distinct argument tuple is memoization of a pure function; the escape from code bloat is an explicit `dyn`.
- Incremental builds cache stage-0 evaluation results keyed by inputs; identical sources produce identical emitted declarations and binaries.
- The runtime is two interfaces, a scheduler and an allocator, both stage-0 swappable. The default work-stealing scheduler is one swappable instance, not part of the language. No evaluator, no JIT, ever.

## 9. Decision log

1. Domain: systems-critical and general-purpose. Clean break, no interop.
2. Open code with visible environment rows (template-style power, definition-time checking). Fully hygienic, no escape.
3. Emission is the only generation mechanism; signature-checked slots for forward references.
4. Instances: global uniqueness, no orphans; explicit passing always available.
5. Stage 2 (JIT) permanently out.
6. Memory: value default, `own`/`&`/`&mut`, first-class regions; aliasing XOR mutation everywhere; null does not exist, `Option(T)` is the nullable type; exactly three parameter modes (`T`, `&T`, `&mut T`).
7. Arrays are values indexed by `Fin(n)`; bounds safety is type safety.
8. Concurrency: races ill-typed, structured scopes only, async as effect, SC default atomics, built-in swappable runtime; cancellation is handler-based, a cancelled task never outlives its scope.
9. Effects: rows, handlers, errors-as-effects; purity by omission, checker-enforced.
10. Types: nominal data, structural function records, no inheritance or subtyping.
11. Syntax: braces, no semicolons, Capitalized types, operators as coherent typeclass methods.
12. No unsafe construct: every escape from a safety default is a visible, typed conversion (`Fin.wrap`, `dyn`, `relaxed`).

## 10. Open questions

1. String and char story (owned vs borrowed, Unicode scalar vs byte).
2. Module system: cyclic imports allowed or rejected; visibility granularity beyond `pub`.
3. Numeric literal policy and integer overflow discipline (panic, wrap, or typed).
4. FFI: none is designed, but a systems language eventually has to call something. Deferred deliberately.
5. SIMD and vector types: how `Array(n, T)` with `layout(vector)` relates to explicit vector ops.
6. Formal status of stage-0 totality checking (structural recursion plus fuel, or a full termination analysis).
7. Error message design: the debugger-in-the-compiler workflow needs a concrete UX.
8. Standard library shape: what is minimal core vs ecosystem.
9. Fin construction: `Fin.wrap` is the single checked boundary; the Mandelbrot example needed `Fin.saturating`, a total constructor for values provably in range. Ratify or replace it.
10. Module-level `let` as stage-0 evaluation and stage-0 value parameters (`render{w : Int, h : Int}`) are exercised by the Mandelbrot example and need normative text in sections 2 and 8.