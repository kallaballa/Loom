# Loom 1.0 — Surface Syntax and Dialect D0

**Status:** NORMATIVE — D-0 is `CLOSED` in `loom-1.0-decisions.md`, ratified by the
owner on 2026-12-12 (session s838d8a5291c0) as "I sign all 13." The dialect below is
therefore the ratified surface, including the five rows that were D-0 proposals. A
green `--rule dialect` is still only evidence about THIS file: it proves one form per
construct, never that the forms are the ones Loom means to have (D-17).
**Derived from:** `loom-language-specification-draft-0-1-1.md` §7 and its §9 items.
Every row of the dialect table either quotes a commitment the draft already made or
was a D-0 proposal; the five proposals were ratified with D-0 on 2026-12-12, and the
third column keeps that provenance rather than flattening it.

## §dialect — the surface dialect D0

Draft §1 Goal 1 is "one way to do each thing". A dialect that offers two forms for
one construct makes every worked example ambiguous, so this section fixes exactly
one form per construct; `--rule dialect` refuses a second.

The commitments the draft already made, restated here so the gate can read them:
braces for blocks; newline-separated items; no semicolons; no indentation
sensitivity; Capitalized types enforced by the compiler; operators are `class`
methods (so `+` elaborates to `Add.add`, one meaning per operator per type);
effects shown only when present; `match` exhaustive and non-overlapping; no null
(`Option(T)` is the nullable type). D-0's statement in the decision log lists the
same commitments; this section is their checkable form.

### The closed set of constructs

Constructs: if/else, for, match, patterns, let/var, statements-vs-expressions, module form, pub, generics/parameters, string interpolation, closures, errdefer, `!` suffix, comments

That line is the CLOSED SET, and `--rule dialect` reads it as one. The gate does
not infer the set from whichever rows exist: a rule that enumerates rows can only
count what an author wrote down, so dropping a construct would make the gate
greener. A construct on the line with no row is MISSING; a row whose construct is
not on the line is OUT OF SCOPE.

### One row per construct

Column 2 states the ONE form and may not present an alternative: the gate treats
`or`, `either`, `alternatively` and a `|` alternation inside that cell as a second
form. That vocabulary is the tool's assumption and the gate prints it.

| Construct | The one form | Committed by |
|---|---|---|
| `if/else` | `if cond { … } else { … }` — **statement-only**; `if` is never an expression; a value comes from `match` | draft §7 |
| `for` | `for x in iterable { … }` — the one iteration form; `for` is a statement and the handler of the `yield` effect | draft §4.2 |
| `match` | `match scrutinee { Pattern => expr … }` — one arm spelling, `=>`; exhaustive; non-overlapping; an expression | draft §3.3 |
| `patterns` | variant patterns `Variant(f1, f2)` — the variant is a QUALIFIED case path (`Shape.Circle(r)`); also a binding `name`, the wildcard `_`, a literal like `42`, and one rest pattern `rest` | D-0 (ratified proposal); M3.9 (the qualified case path) |
| `let/var` | `let name = expr` binds immutably, `var name = expr` binds mutably; those two are the whole binding syntax, with no `:=` | D-0 (ratified proposal) |
| `statements-vs-expressions` | a block is statements then one final expression; `let`, `var`, `if`, `for` and `errdefer` are statements; `match` is an expression | draft §7 |
| `module form` | one file is one module and `module Name { … }` is a nested module; items are newline-separated, with no semicolon and no indentation sensitivity | draft §7 |
| `pub` | one visibility keyword, `pub`, prefixes an item; there is no `private` and no `protected`; finer granularity is Open Question 2 | draft §9 item 2 |
| `generics/parameters` | type parameters as `<T>` after the item name, and stage-0 value parameters as `{w : Int}` after the name | draft §2.3, Open Question 10 |
| `string interpolation` | `"…{expr}…"` inside a string literal, with no `${` prefix and no `$` marker | D-0 (ratified proposal) |
| `closures` | `(x) => expr` — the one anonymous-function form; a named `def` is a declaration and not a second closure form | D-0 (ratified proposal) |
| `errdefer` | `errdefer { … }` runs on the failing path only and stands as a statement; it is the only cleanup statement — there is no unconditional cleanup form | draft §4.2, §4.3; M3.9 (the cleanup-form cluster; the draft does not spell the keyword) |
| `!` suffix | `-> T ! e1, e2` — the effect row arrives as a `!` suffix on the return type and appears only when present | draft §4.1 |
| `comments` | `#` to end of line is a comment and `##` at line start is a doc comment; there is no block-comment form | D-0 (ratified proposal); M3.9 (the comment-form cluster) |
# ---------------------------------------------------------------------------
### 14 rows, 9 derived and 5 proposed — all 14 ratified, and the accounting stays

D-0 is `CLOSED` as of 2026-12-12, so the forms below are ratified rather than proposed.
A green `--rule dialect` still proves only that THIS FILE is internally
one-form-per-construct. It says nothing about whether the forms are the ones Loom means
to have, and it must never be quoted as if it did.

| Derivation | Count | Rows |
|---|---|---|
| quotes a draft commitment | **9** | if/else, for, match, statements-vs-expressions, module form, pub, generics/parameters, errdefer, `!` suffix |
| marked `D-0 (proposal)` — ratified with D-0 on 2026-12-12 | **5** | patterns, let/var, string interpolation, closures, comments |

The five proposals existed because the draft does not answer them, and a dialect with
a hole is not a pin. D-0's ratification on 2026-12-12 named and accepted all five, so
the hole is closed. They were gated identically all along — the arm is about who
decides, not about how strictly they are checked:

* a proposal is still ONE form, checked by the same closed-set, one-form,
  no-collision and if-decided checks as a derivation;
* a proposal is never marked as derived, and the column says
  `D-0 (ratified proposal)` in the document itself, so the distinction survives being
  copied into another file;
* **the gate does NOT check the derived/proposal split.** It cannot: both arms
  are one line of prose in a cell, and a rule that pattern-matched that column
  would be checking a label rather than a form. So the accounting above is
  PRINTED and unenforced, which is stated here rather than implied. If the split
  must be enforced, that is a new check on D-0's ratified text, not a silent
  addition to this one.

Signing D-0 means signing the five proposals or replacing them; that was the largest
part of the decision, and the owner signed them on 2026-12-12. Replacing any of them
now requires a new entry, because D-0 is `CLOSED`.

### The `if` decision, stated rather than implied

`if` is a **statement**, exactly as column 2 of its row says. `if` in expression
position does not exist; the expression form of a choice is `match`. This is the
one construct whose decision the plan requires to be explicit, because
"statements vs expressions" is where a language family splits and an implicit
answer is an unmade decision.

### What this dialect deliberately does NOT decide

- the type restrictions on each assignment right-hand side, which belongs to the
  statement/expression cluster rather than to D-0;
- module-cycle policy and visibility granularity beyond `pub` (Open Question 2);
- string and char ownership (Open Question 1) beyond the interpolation spelling.

Each is a row that must be added here, with its own D-0 outcome, before it becomes
a form an example may use. Until then, an example that needs one is evidence that
this pin is incomplete rather than licence to invent a form.
## §grammar — the EBNF the worked examples are checked against

Every production below is exercised by at least one example in §examples, and every token those
examples use is either a production name or an entry on the keyword list in §keywords.
The gate is a parse, not a vocabulary check: `--check grammar` parses every `loom` fence in the
document set, this file and `loom-1.0-spec.md` §11, against the EBNF below, and refuses a fence
that does not parse, naming the line `[D-52]`. The token-vocabulary check this section carried
before D-52 is superseded: it read green while the EBNF could not parse this document's own
examples `[D-52]`.

Two disambiguation rules are part of the grammar. The effect row binds to the nearest arrow, so
`-> Int -> Int ! e` is a def returning the function type `Int -> Int ! e`, and a def whose return
type is a function type and whose own row is non-empty parenthesizes the function type:
`-> (Int -> Int) ! e` (D-52). A lowercase identifier in type position is a type variable and a
Capitalized one is a type constructor, so `&r T` (a region reference) and `&T` (a shared borrow)
are never ambiguous (D-52).

Two conventions, stated so neither is mistaken for the language:

* `...` marks ELIDED code. It is not a Loom production. It stands where an example's body is
  irrelevant to the construct that example exists to show, and no invariant in M1.3 reads it.
* Seven production names — `def`, `struct`, `enum`, `class`, `instance`, `slot`, `use` — are also
  keywords. That is deliberate, and it is the auditor's shape rather than a second pin: `--check
  grammar` carries a declaration-production rule that names exactly those seven, so a grammar that
  renamed those seven would hide seven declarations from the one rule that counts them. Every other token is pinned by the keyword list ALONE. `region` is the worked case:
  its production is called `region_block`, so removing `region` from the `Keywords` line is a real
  test and not one the grammar silently absorbs.

```ebnf
module        := item*
item          := use | def | struct | enum | class | instance | slot | pub_item
pub_item      := "pub" item
use           := "use" path
path          := path_seg ("." path_seg)*
path_seg      := ident | type_ident

def           := "def" ident type_params? value_params? param_list
                 return_type? effect_row? def_body
type_params   := "<" ident ("," ident)* ">"
value_params  := "{" (vparam ("," vparam)*)? "}"
vparam        := ident ":" type
param_list    := "(" (param ("," param)*)? ")"
param         := ident ":" type
return_type   := "->" type
effect_row    := "!" effect ("," effect)*
effect        := effect_head ("(" type ")")?
effect_head   := ident | "emit" | "fail" | "alloc" | "async" | "net" | "io"
               | "native" | "yield"
def_body      := "{" block "}" |

type          := atom_type | func_type
atom_type     := code_type | dyn_type | own_type | borrow_type | region_ref
               | array_type | unit_type | paren_type | applied_type | type_var
func_type     := atom_type "->" type effect_row?
code_type     := "code" value_params "." type
dyn_type      := "dyn" type_ident "(" type_list ")"
own_type      := "own" type
borrow_type   := "&" "mut"? type
region_ref    := "&" ident type
array_type    := "[" type "]"
unit_type     := "(" ")"
paren_type    := "(" type ")"
applied_type  := type_ident ("(" type_list ")")?
type_var      := ident
type_list     := type ("," type)*

struct        := "struct" type_ident layout_attr? "{" (field ("," field)*)? "}"
field         := ident ":" type
layout_attr   := "layout" "(" ident ("," ident ":" int)* ")"
enum          := "enum" type_ident "{" case* "}"
case          := ident ("(" type_list ")")?
class         := "class" type_ident "(" ident ("," ident)* ")" "{" def* "}"
instance      := "instance" type_ident "(" type_list ")" "{" def* "}"
slot          := "slot" ident ":" type

block         := block_item*
block_item    := stmt | elision
elision       := "..."
stmt          := let | var | assign | ret | if_stmt | for_stmt
               | match_expr | emit_call | handle_stmt | scope_stmt
               | region_block | errdefer_stmt | spawn_call | par_stmt
               | fail_call | yield_call | expr_stmt
let           := "let" ident "=" expr
var           := "var" ident "=" expr
assign        := expr "=" expr
ret           := "return" expr
if_stmt       := "if" expr "{" block "}" ("else" "{" block "}")?
for_stmt      := "for" pattern "in" expr "{" block "}"
match_expr    := "match" expr "{" arm+ "}"
arm           := pattern "=>" expr
emit_call     := "emit" item
handle_stmt   := "handle" effect_head ("(" type ")")? "with" "{" handler_arm+ "}"
handler_arm   := pattern "=>" expr
scope_stmt    := "scope" ident "{" block "}"
spawn_call    := "spawn" call
par_stmt      := "par" par_body
par_body      := for_stmt | "fold" "(" expr "," expr "," ident ")"
region_block  := "region" ident "{" block "}"
errdefer_stmt := "errdefer" "{" block "}"
fail_call     := "fail" "(" expr ")"
yield_call    := "yield" "(" expr ")"
expr_stmt     := call | method_call

expr          := compare
compare       := sum (cmp_op sum)?
cmp_op        := "<" | ">" | "<=" | ">=" | "=="
sum           := product (("+" | "-") product)*
product       := postfix (("*" | "/") postfix)*
postfix       := primary (index | method_call | field_acc)*
index         := "[" expr "]"
call          := primary "(" (expr ("," expr)*)? ")"
method_call   := "." ident "(" (expr ("," expr)*)? ")"
field_acc     := "." ident
primary       := literal | closure | code_literal | par_fold
               | construct | type_path | relaxed_atom | ident
               | "(" expr ")"
literal       := int | float | string | "true" | "false"
closure       := "(" ident ")" "=>" expr
code_literal  := "code" "{" block "}"
par_fold      := "par" "fold" "(" expr "," expr "," ident ")"
construct     := type_ident "{" (field_init ("," field_init)*)? "}"
field_init    := ident ":" expr
type_path     := type_ident ("." ident)? ("(" (expr ("," expr)*)? ")")?
relaxed_atom  := "relaxed"

pattern       := case_path | "_" | literal | ident
case_path     := case_head ("." ident)? ("(" pattern_list ")")?
case_head     := ident | type_ident | "fail" | "yield"
pattern_list  := (pattern ("," pattern)*)?

comment       := "#" .*
int           := [0-9]+
float         := [0-9]+ "." [0-9]+
string        := ["] [^"]* ["]
ident         := [a-z_] [a-z0-9_]*
type_ident    := [A-Z] [A-Za-z0-9_]*

```

## §keywords — the one list the auditor reads

This line is the single place a Loom token is pinned as a word. `--check grammar` reads it, and the
examples in §examples are the evidence that every entry is actually used: a keyword nobody exercises
is a list that was never checked, which is the same defect class as a gate that never ran (A3).

Keywords: `async cancel class code def dyn else emit enum errdefer fail for handle if in instance io layout let match native net own par pub region relaxed return scope slot spawn struct use var with yield`

All 36 entries above are exercised — each appears as a token in at least one `loom`-fenced example
in the document set, the fourteen below and the twenty-seven in `loom-1.0-spec.md` §11 — and that
count is now a GATE, not a claim (M3.10). The two entries this revision adds, `io` and `native`,
are the row effects the specification's §11.2 examples already used while they were pinned by
no line, which was the same defect class as a listed keyword no example exercises `[D-47]`
`[D-52]`. Two gates carry it, and they fail in the
two different ways the defect has: `spec-lint --rule keywords` reads this line as a CLOSED SET and
FAILs when a listed token is exercised by no example, or is listed twice, or is out of sorted order;
`loom-audit --check grammar` reports, at warn severity, a listed keyword no worked example uses. A
keyword such as `relaxed` can no longer vanish from every example and leave the gate green: the
mutation is the register's own M3.10 falsifier, and both gates name it
(`evidence/falsifier-M3.10.txt`). Before this, the count was measured but ungated — the first draft
of this section claimed 34/34 and measured 33/34 on exactly that token, and the gate stayed green.

The list is deliberately not annotated "reserved": Loom has no words held back for a future
feature, because such a word is one every example must avoid and no gate can see. A word enters
this line when a construct uses it. The list is final: it is checked by two gates, not asserted.

The constructs these tokens spell are the 14 rows of §dialect. Two of them are worth naming here
because an example makes the obligation concrete and a prose row does not:

* `fn` is NOT on the list. The draft's revision 0.1.1 deleted the `fn` type former, so Loom spells
  one function-type form — `Int -> Int` — and `--check tensions` T3 refuses a document carrying both.
* The words finally and defer are not on the list either. The one cleanup statement is `errdefer`, whose
  semantics are stated by the dialect row `errdefer` and by `loom-1.0-spec.md` §6.1 (M3.9 resolved the
  cluster there: `errdefer` runs on the failing path only, and there is no unconditional cleanup form).

## §examples — fourteen worked examples

Fourteen `loom`-fenced examples, one per construct the plan's M1.3 `Do` names, plus two that make an
effect-row and an atomics opt-out concrete. Each is small on purpose: an example that shows two
constructs proves neither, and each carries one line naming the invariant or task that owns the
forms it uses.

**What these examples are, and are not.** D-0 is `CLOSED`, so the *dialect* forms here are ratified
and are not proposals. Everything else an example touches that a later task owns is marked
`provisional (M<task>)` and decides nothing: the plan's rule is that a gate proves consistency,
never correctness, and no AI-authored normative claim enters the spec without an LLM `RATIFIED`
mark (inv-2). Where an example needed a form the documents do not yet fix, that is recorded in
§provisional as evidence that a pin is incomplete — never as licence to invent one.

### E1. The entry point, and a module is a file

`pub` prefixes an item and is the whole visibility vocabulary; `#` to end of line is the comment
form and `##` at line start is a doc comment (dialect rows `pub`, `comments`, `module form`).

```loom
use io.println

## module: one file is one module; `main` is the entry point; no semicolons, no indentation meaning.
pub def main() -> Int {
    println("hello, world")
    return 0
}
```

### E2. `struct` / `enum` and an exhaustive `match`

`match` is an expression with one arm spelling, `=>`; exhaustiveness and non-overlap are checked in
the fragment, so there is no resolution order to memorize (dialect row `match`; draft §3.3).

```loom
struct Point { x : Int, y : Int }

enum Shape {
    Circle(Int)
    Rect(Int, Int)
}

def area(s : Shape) -> Int {
    match s {
        Shape.Circle(r) => 3 * r * r
        Shape.Rect(w, h) => w * h
    }
}
```

### E3. `Fin(n)` indexing: the checked boundary and the total constructor

Indexing an `Array(n, T)` requires a `Fin(n)`, so out-of-bounds cannot be expressed and no check is
emitted (D-7, draft §5.5). The two constructors below are NOT two answers to one question — that is
what D-7 rejects with `Fin.saturating`:

* `Fin.wrap` takes a **run-time** `Int` and returns `Option(Fin(n))`. It is the one *checked*
  boundary.
* `Fin(0)` takes a **stage-0** literal, so `0 < 8` is decided at stage 0 and no run-time check
  exists. It is a *total* constructor whose proof is stage-0 evaluation.

The spelling of the total constructor is `RATIFIED (M2.4)`: Q9 is answered, and §2.6 of the specification
is its normative home. `Fin` construction is closed to the two forms above — `Fin.wrap` for a run-time
`Int` and the stage-0 literal `Fin(0)` — and no other construction form exists.

```loom
def at(xs : &Array(8, Int), i : Fin(8)) -> Int {
    return xs[i]
}

def lookup(raw : Int) -> Option(Fin(8)) {
    return Fin.wrap(raw)
}

def first(xs : &Array(8, Int)) -> Int {
    return xs[Fin(0)]
}
```

### E4. A generic function with an explicit dictionary

One mechanism: dictionaries are records of functions, and explicit passing is always legal — it is
what implicit resolution elaborates into (D-4, draft §3.2). `dyn Add(Int)` is the stage-1
existential that packs a value with its dictionary.

```loom
class Add(a) {
    def add(x : a, y : a) -> a
}

instance Add(Int) {
    def add(x : Int, y : Int) -> Int {
        return x + y
    }
}

def sum_pair<a>(d : Add(a), x : a, y : a) -> a {
    return d.add(x, y)
}

def sum_dyn(d : dyn Add(Int), x : Int, y : Int) -> Int {
    return d.add(x, y)
}

def three() -> Int {
    return sum_pair(Add(Int), 1, 2)
}
```

### E5. A row-polymorphic higher-order function

An effect row is a suffix shown only when present, and rows are polymorphic, so a callback's effects
pass through truthfully (dialect row `!` suffix; draft §4.1). `e` is a row variable: `five` calls
`twice` with a PURE function, which instantiates `e` to the empty row — and absence of a row is a
machine-checked purity claim, not a comment (draft §3.5).

```loom
def inc(x : Int) -> Int {
    return x + 1
}

def twice<e>(f : Int -> Int ! e, x : Int) -> Int ! e {
    return f(f(x))
}

def five() -> Int {
    return twice(inc, 3)
}
```

### E6. `own` / `&` / `&mut`, `x.clone()`, and `errdefer`

Exactly one special member, the destructor; copy is an explicit library call `x.clone()`, and the
parameter modes are closed at three (D-18, §6.2). `errdefer` is a statement that runs on the failing
path only (dialect row `errdefer`; `loom-1.0-spec.md` §6.1). `if` is a STATEMENT — the value form of a choice is `match`
(dialect row `if/else`, and the explicit `if` decision below).

```loom
struct Buffer { data : Array(4, Int) }

def copy_in(dst : &mut Buffer, src : &Buffer) {
    dst.data = src.data.clone()
}

def take(b : own Buffer) -> own Buffer {
    return b
}

enum Bad {
    Negative
}

def guarded(x : Int) -> Int ! fail(Bad) {
    var n = x
    errdefer { log_abort() }
    if n < 0 {
        fail(Bad.Negative)
    } else {
        return n
    }
}
```

### E7. A `region` holding a cyclic graph

A `region r { … }` is a first-class construct: the aliasing law does not hold inside one, so cyclic
and shared structure allocate freely, and the whole region dies in one call at scope exit (D-19,
§6.3). What it checks is ESCAPE: a value outliving the region may not borrow from it. Region safety
is not a weaker borrow check, and neither mechanism is described in terms of the other.

```loom
enum Link {
    End
    To(&r Node)
}

struct Node { id : Int, left : Link, right : Link }

def make_graph() -> Int {
    region r {
        let a = r.new(Node{id: 1, left: Link.End, right: Link.End})
        let b = r.new(Node{id: 2, left: Link.To(a), right: Link.To(a)})
        return b.id
    }
}
```

Nothing of the graph is used after the closing brace: `b.id` is read inside the region block, which
is what makes the example legal rather than a borrow escape.

### E8. `handle … with` for `fail`, `yield` and `async`

A handler is a first-class record of continuations, and `handle e with { … }` installs one (dialect
row `for`; draft §4.2). One construct absorbs four of the C++ subsystems the draft lists: `fail`
plus a handler, `async` with the scheduler as handler, cancellation that unwinds a scope's children,
and `yield` with `for` as its handler.

```loom
def recovered() -> Int {
    handle fail(Bad) with {
        Bad.Negative => 0
    }
}

def produce() -> Int ! yield(Int) {
    yield(1)
    yield(2)
    return 0
}

def drained() -> Int {
    handle yield(Int) with {
        yield(x) => x
    }
}

def scheduled() -> Int ! async {
    handle async with {
        resume() => 0
    }
}
```

`recovered`'s arm spelling is fixed by the grammar's `handler_arm` production: a braced arm list,
one arm spelling `=>`, and an arm head that is an effect pattern or a case path (D-52). The
handler *semantics* are M2.1's. What is fixed here is only that a handler is installed by ONE
construct spelled `handle … with`.

### E9. `scope s { spawn … }` and cancellation

`spawn` occurs only inside `scope s { … }`; children are joined or cancelled at scope exit, detached
threads do not exist, and "cancelled but still running" is unrepresentable (D-8, §6.2).

```loom
def fan_out() {
    scope s {
        spawn worker(1)
        spawn worker(2)
        s.cancel()
    }
}
```

`s.cancel()` is `provisional (M2.1, M3.6)`: the draft fixes cancellation as a HANDLER that unwinds a
scope's children, so the operation may well be a handler application rather than a method on the
scope value. The example shows the ownership rule — every task has an owner, always — and leaves the
spelling to the task that owns cancellation semantics.

### E10. `emit`, `slot`, and `code` at the stage-0 boundary

`emit` is the only generation mechanism; emission order is the deterministic dataflow order of
stage-0 evaluation, so the emitted program is a pure function of the source (D-3, draft §2.5).
Forward references go through `slot`, a signature-checked reservation, and the fill happens at level
`E` (link). Stage 0 admits exactly two effects, `emit` and `fail` (D-20, §6.4).

```loom
def make_adder{n : Int}() -> Int ! emit {
    emit def add_n(x : Int) -> Int {
        return x + n
    }
    return 0
}

def reserve_table() -> Int ! emit {
    slot table_of : Array(4, Int)
    return 4
}

def body_of(x : Int) -> code {x : Int}. Int {
    return code { x + 1 }
}

def reject(t : Type) -> Type ! fail(Bad) {
    fail(Bad.Negative)
}
```

`slot table_of : Array(4, Int)` is **RESOLVED (M2.5)**: the slot's key is its signature, the fill is
bound at level `E`, and a fill change changes the fill's cache key and never the key of a use —
`loom-1.0-spec.md` §2.7 states the law and D-21 records it. `make_adder` takes the stage-0 value
parameter `{n : Int}`, so the emitted `add_n` closes over a stage-0 value and §2.5's downward
dependence holds (D-55). `reject` is the one example whose signature carries a stage-0 `Type`
parameter, so it is the example that makes `--check tensions` T1 reach a verdict instead of
skipping: it fails inside its declared row and therefore does not fire.

### E11. `par for` / `par fold`: determinism by reduction tree

Deterministic data parallelism: the same input gives the same reduction tree (draft §6.4, D-8).

```loom
def total(xs : &Array(64, Int)) -> Int {
    return par fold(xs, 0, add_int)
}

def touch_all(xs : &Array(64, Int)) {
    par for x in xs {
        work(x)
    }
}
```

`par fold(coll, init, fn)` is the grammar's one spelling and its argument order is fixed (D-52);
determinism is the *property* the draft fixes and M3.4's to verify.

### E12. `layout(vector)` and the SIMD sketch

Layout is part of the type, so two layouts are two types (draft §3.1). How `layout(vector)` relates
to explicit vector operations is Q5, and this example is deliberately the SKETCH the plan asks for
rather than an answer: `provisional (M3.3, Q5)`.

```loom
struct Vec8 layout(vector) {
    lanes : Array(8, Float64)
}

struct Pair layout(packed, align: 8) {
    a : Int, b : Int
}

def add8(a : &Vec8, b : &Vec8) -> Vec8 ! alloc {
    ...
}
```

`struct Vec8 layout(vector) { … }` is a spelling, not a decision. The invariant being shown is the
one the draft states: a layout is part of the type identity, so `Vec8` and a packed `Vec8` would be
two types and not one type with an attribute.

### E13. `Atomic(T)`: SC by default, `relaxed` the one named opt-out

`Atomic(T)` is a library type, memory ordering is sequentially consistent by default, and `relaxed`
is the single explicit, named opt-out — no other ordering is exposed (D-8, §6.7). The two calls
below differ in exactly one ARGUMENT: the omitted ordering is the sequentially-consistent default,
and `relaxed` is the one name a program may spell. That single difference is the whole
memory-model surface the language offers.

```loom
use sync.Atomic

def publish(counter : &Atomic(Int)) {
    counter.store(1)
}

def publish_relaxed(counter : &Atomic(Int)) {
    counter.store(1, relaxed)
}
```

### E14. A stage-1 effect row that is not `emit` or `fail`

Stage 0 admits exactly two effects (D-20). `net` is a stage-1 effect and can therefore never appear
in a stage-0 row — which is the point of the example: the same `!` suffix grammar carries both, and
the vocabulary, not the grammar, is what distinguishes the stages.

```loom
def fetch(url : &Str) -> Array(4, UInt8) ! net, fail(Bad) {
    ...
}
```

## §provisional — what these examples do not decide

Fourteen examples produced eleven places where the documents did not yet fix a form. Ten are RESOLVED
— #10 by M3.9, #1 by M2.4, #5 by M2.5, #11 by M3.5, and #2, #3, #6, #7, #8 and #9 by the grammar
v2 of this revision (D-52), which fixes each spelling — and one remains OPEN: #4, the cancellation
spelling, whose semantics are M2.1's and M3.6's. A spelling the grammar fixes is settled; a semantics
a task owns is not, and the resolved rows below say which is which. The list is the evidence the
plan's `Do` tasks for: an example that needs an unfixed form is evidence that a pin is incomplete.

| # | What the example needed | Owned by |
|---|---|---|
| 1 | **RESOLVED (M2.4)**: the total `Fin` constructor is the stage-0 literal `Fin(0)`, and `Fin.wrap` is the one checked run-time boundary — §2.6 states both, and the set of construction forms is closed. Q9 is answered. | M2.4 (resolved) |
| 2 | **RESOLVED (spelling, grammar v2)**: the arm form is the braced `handler_arm` list, one arm spelling `=>`, and the arm head is an effect pattern (`fail`, `yield`, `async`) or a case path (D-52). The handler *semantics* remain M2.1's. | M2.1 (semantics) |
| 3 | **RESOLVED (grammar v2)**: the handler value is a braced arm list; a record-literal handler spelling is not a form (D-52). | M2.1 (resolved) |
| 4 | the spelling of cancellation (`s.cancel()` here) — handler or method | M2.1, M3.6 |
| 5 | **RESOLVED (M2.5)**: the reservation form is `slot ident : Type`, and a slot's key is its signature — §2.7 states the key, the filler's dependence and the fill/emit cache-key interaction. | M2.5 (resolved) |
| 6 | **RESOLVED (grammar v2)**: `par fold(coll, init, fn)` is the one spelling and its order is fixed (D-52); the determinism property is M3.4's. | M3.4 (property) |
| 7 | **RESOLVED (grammar v2)**: the code literal is `code { block }`, the production `code_literal` (D-52). | M2.2, M3.10 (resolved) |
| 8 | **RESOLVED (grammar v2)**: `layout(...)` is a postfix on the declaration, the production `layout_attr` (D-52). | M3.3 (resolved) |
| 9 | **RESOLVED (grammar v2)**: `relaxed` is a bare argument atom, the production `relaxed_atom` (D-52). | M2.11 (resolved) |
| 10 | **RESOLVED (M3.9)**: the pattern's variant is spelled as a QUALIFIED case path (`Shape.Circle(r)`); an unqualified `Circle(r)` is not a second pattern form. The `patterns` row and the `case_path` production now both state the one form. | M3.9 (resolved) |
| 11 | **RESOLVED (M3.5)**: the effect row's order is the source order of the function's body (`! net, fail(Bad)`), never canonicalised, and the row is the one `!` suffix form — §6.10 states both and D-9 records them. | M3.5 (resolved) |

Two of these are load-bearing for later gates and are called out so no reader mistakes silence for
agreement:

* **#1 is RESOLVED (M2.4): the distinction it records is the ruling that was made.** D-7 rejects
  keeping `Fin.wrap` AND `Fin.saturating` normatively, because both are *runtime* answers to "produce
  a `Fin(n)` from a `Int`". `Fin(0)` is not a second runtime answer: its argument is a stage-0 value
  and its proof is stage-0 evaluation. §2.6 of the specification now rules exactly that — one checked
  run-time boundary, one stage-0 total constructor, and `Fin.saturating` rejected with its reason in
  the decision log.
* **#10 is RESOLVED (M3.9): `Shape.Circle(r)` stays and is now the fixed form.** The dialect row
  `patterns` names the qualified case path as the one variant-pattern spelling, so an unqualified
  `Circle(r)` is not a second form and the pattern example changes nothing. An unqualified `Circle(r)`
  would be ambiguous across two enums in one module, which is why the qualified path is the one form.

Nothing in this file is evidence that a decision was signed. D-0's signature is in
`loom-1.0-decisions.md`; a green `--rule dialect` and a green `--check grammar` are statements about
this document's internal consistency and about nothing else (D-17).
