#!/usr/bin/env python3
"""build_syntax: derive the validated loom-1.0-syntax.md from the pristine upload.

Deterministic: exact-match edits asserted to occur exactly once, plus one
fence-bounded replacement of the EBNF. Byte-identical across runs.
Grammar v2 and the E10 repair are recorded in D-52 and D-55.
"""
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "loom-1.0-src" / "loom-1.0-syntax.orig.md"
DST = Path(__file__).resolve().parent.parent / "loom-1.0-syntax.md"

NEW_EBNF = """module        := item*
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
"""

EDITS = []


def edit(eid, old, new, count=1):
    EDITS.append((eid, old, new, count))


edit(
    "S01-title",
    "# Loom 1.0 — Surface Syntax Sketch (Draft 0)",
    "# Loom 1.0 — Surface Syntax and Dialect D0",
)

edit(
    "S02-dialect-typeclass",
    "operators are typeclass\nmethods (so `+` elaborates to `Add.add`, one meaning per operator per type);",
    "operators are `class`\nmethods (so `+` elaborates to `Add.add`, one meaning per operator per type);",
)

edit(
    "S03-grammar-intro",
    "Every production below is exercised by at least one example in §examples, and every token those\nexamples use is either a production name or an entry on the keyword list in §keywords.\n`--check grammar` reads a `Keywords` list and a `name := …` production out of any fence, so these\nthree sections are the whole surface vocabulary of this document: nothing in an example can be\ninvented outside them without the gate naming it.",
    "Every production below is exercised by at least one example in §examples, and every token those\n"
    "examples use is either a production name or an entry on the keyword list in §keywords.\n"
    "The gate is a parse, not a vocabulary check: `--check grammar` parses every `loom` fence in the\n"
    "document set, this file and `loom-1.0-spec.md` §11, against the EBNF below, and refuses a fence\n"
    "that does not parse, naming the line `[D-52]`. The token-vocabulary check this section carried\n"
    "before D-52 is superseded: it read green while the EBNF could not parse this document's own\n"
    "examples `[D-52]`.\n\n"
    "Two disambiguation rules are part of the grammar. The effect row binds to the nearest arrow, so\n"
    "`-> Int -> Int ! e` is a def returning the function type `Int -> Int ! e`, and a def whose return\n"
    "type is a function type and whose own row is non-empty parenthesizes the function type:\n"
    "`-> (Int -> Int) ! e` (D-52). A lowercase identifier in type position is a type variable and a\n"
    "Capitalized one is a type constructor, so `&r T` (a region reference) and `&T` (a shared borrow)\n"
    "are never ambiguous (D-52).",
)

edit(
    "S04-keywords-line",
    "Keywords: `async cancel class code def dyn else emit enum errdefer fail for handle if in instance layout let match net own par pub region relaxed return scope slot spawn struct use var with yield`",
    "Keywords: `async cancel class code def dyn else emit enum errdefer fail for handle if in instance io layout let match native net own par pub region relaxed return scope slot spawn struct use var with yield`",
)

edit(
    "S05-keywords-paragraph",
    "All 34 entries above are exercised — each appears as a token in at least one `loom`-fenced example\nbelow — and that count is now a GATE, not a claim (M3.10).",
    "All 36 entries above are exercised — each appears as a token in at least one `loom`-fenced example\n"
    "in the document set, the fourteen below and the twenty-seven in `loom-1.0-spec.md` §11 — and that\n"
    "count is now a GATE, not a claim (M3.10). The two entries this revision adds, `io` and `native`,\n"
    "are the row effects the specification's §11.2 examples already used while they were pinned by\n"
    "no line, which was the same defect class as a listed keyword no example exercises `[D-47]`\n"
    "`[D-52]`.",
)

edit(
    "S06-e10-make-adder",
    "def make_adder(n : Int) -> Int ! emit {",
    "def make_adder{n : Int}() -> Int ! emit {",
)

edit(
    "S07-e10-note-repair",
    "`slot table_of : Array(4, Int)` is **RESOLVED (M2.5)**: the slot's key is its signature, the fill is\n`slot table_of : Array(4, Int)` is `provisional (M2.5)`: M2.5 owns what the KEY of a filled slot is,\nbound at level `E`, and a fill change changes the fill's cache key and never the key of a use — `loom-1.0-spec.md` §2.7 states the law and D-21 records it. `reject`\nwhat a filler may depend on, and what happens to incremental caches when a filler changes. `reject`\nis the one example whose signature carries a stage-0 `Type` parameter, so it is the example that\nmakes `--check tensions` T1 reach a verdict instead of skipping: it fails inside its declared row\nand therefore does not fire.",
    "`slot table_of : Array(4, Int)` is **RESOLVED (M2.5)**: the slot's key is its signature, the fill is\n"
    "bound at level `E`, and a fill change changes the fill's cache key and never the key of a use —\n"
    "`loom-1.0-spec.md` §2.7 states the law and D-21 records it. `make_adder` takes the stage-0 value\n"
    "parameter `{n : Int}`, so the emitted `add_n` closes over a stage-0 value and §2.5's downward\n"
    "dependence holds (D-55). `reject` is the one example whose signature carries a stage-0 `Type`\n"
    "parameter, so it is the example that makes `--check tensions` T1 reach a verdict instead of\n"
    "skipping: it fails inside its declared row and therefore does not fire.",
)

edit(
    "S08-e8-note",
    "`recovered` is `provisional (M2.1)`: the arm pattern for a `fail(Bad)` handler, and whether the\nhandler value is a record literal or a braced arm list, are M2.1's to state. What is fixed here is\nonly that a handler is installed by ONE construct spelled `handle … with`.",
    "`recovered`'s arm spelling is fixed by the grammar's `handler_arm` production: a braced arm list,\n"
    "one arm spelling `=>`, and an arm head that is an effect pattern or a case path (D-52). The\n"
    "handler *semantics* are M2.1's. What is fixed here is only that a handler is installed by ONE\n"
    "construct spelled `handle … with`.",
)

edit(
    "S09-e11-note",
    "The argument order of `par fold` is `provisional (M3.4)`: determinism is the *property* the draft\nfixes, and the *spelling* is a grammar question for the task that owns emission order and the\nexecution grid.",
    "`par fold(coll, init, fn)` is the grammar's one spelling and its argument order is fixed (D-52);\n"
    "determinism is the *property* the draft fixes and M3.4's to verify.",
)

edit(
    "S10-provisional-intro",
    "Fourteen examples produced eleven places where the documents did not yet fix a form. Seven remain recorded\nhere rather than settled, because a form is settled only when the task that owns it lands and states it\nnormatively; the other four, #10 by M3.9, #1 by M2.4, #5 by M2.5 and #11 by M3.5, have RESOLVED and their\nrows below are marked so, which is why the count of OPEN entries is seven. The list is the evidence the\nplan's `Do` tasks for: an example that needs an unfixed form is evidence that a pin is incomplete.",
    "Fourteen examples produced eleven places where the documents did not yet fix a form. Ten are RESOLVED\n"
    "— #10 by M3.9, #1 by M2.4, #5 by M2.5, #11 by M3.5, and #2, #3, #6, #7, #8 and #9 by the grammar\n"
    "v2 of this revision (D-52), which fixes each spelling — and one remains OPEN: #4, the cancellation\n"
    "spelling, whose semantics are M2.1's and M3.6's. A spelling the grammar fixes is settled; a semantics\n"
    "a task owns is not, and the resolved rows below say which is which. The list is the evidence the\n"
    "plan's `Do` tasks for: an example that needs an unfixed form is evidence that a pin is incomplete.",
)

edit(
    "S11-prov-row2",
    "| 2 | the arm-pattern form of a `handle … with` handler | M2.1 |",
    "| 2 | **RESOLVED (spelling, grammar v2)**: the arm form is the braced `handler_arm` list, one arm spelling `=>`, and the arm head is an effect pattern (`fail`, `yield`, `async`) or a case path (D-52). The handler *semantics* remain M2.1's. | M2.1 (semantics) |",
)
edit(
    "S12-prov-row3",
    "| 3 | whether the handler value is a braced arm list or a record literal | M2.1 |",
    "| 3 | **RESOLVED (grammar v2)**: the handler value is a braced arm list; a record-literal handler spelling is not a form (D-52). | M2.1 (resolved) |",
)
edit(
    "S13-prov-row6",
    "| 6 | `par fold` argument order | M3.4 |",
    "| 6 | **RESOLVED (grammar v2)**: `par fold(coll, init, fn)` is the one spelling and its order is fixed (D-52); the determinism property is M3.4's. | M3.4 (property) |",
)
edit(
    "S14-prov-row7",
    "| 7 | `code {env}. T` literal spelling (`code { x + 1 }`) | M2.2, M3.10 |",
    "| 7 | **RESOLVED (grammar v2)**: the code literal is `code { block }`, the production `code_literal` (D-52). | M2.2, M3.10 (resolved) |",
)
edit(
    "S15-prov-row8",
    "| 8 | `layout(...)` as a postfix on the declaration rather than a prefix attribute | M3.3 |",
    "| 8 | **RESOLVED (grammar v2)**: `layout(...)` is a postfix on the declaration, the production `layout_attr` (D-52). | M3.3 (resolved) |",
)
edit(
    "S16-prov-row9",
    "| 9 | the form in which `relaxed` is passed (here a bare argument to the operation) | M2.11 |",
    "| 9 | **RESOLVED (grammar v2)**: `relaxed` is a bare argument atom, the production `relaxed_atom` (D-52). | M2.11 (resolved) |",
)


def main():
    text = SRC.read_text(encoding="utf-8")

    # fence-bounded EBNF replacement
    start = text.index("```ebnf\n")
    end = text.index("\n```", start)
    text = text[: start + len("```ebnf\n")] + NEW_EBNF + text[end:]

    for eid, old, new, count in EDITS:
        n = text.count(old)
        if n != count:
            print("BUILD FAILED at edit %s: expected %d occurrence(s), found %d" % (eid, count, n))
            print("---- anchor start ----")
            print(old[:160])
            print("-----------------------")
            return 1
        text = text.replace(old, new)

    DST.write_text(text, encoding="utf-8")
    print("built %s (%d bytes, %d edits + EBNF fence)" % (DST.name, len(text.encode()), len(EDITS)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
