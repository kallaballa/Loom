#!/usr/bin/env python3
"""loomparse: the reference parser for the Loom 1.0 surface dialect D0.

Implements the EBNF of loom-1.0-syntax.md Sgrammar (grammar v2, decision D-52).
Deterministic by construction: a pure function of the input text. No clock, no
randomness, no environment reads, no dict-order dependence in any output.

The keyword set below is the single machine copy of the Keywords line of
loom-1.0-syntax.md Skeywords; tools/loomlint.py cross-checks the two so they
cannot drift apart.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

KEYWORDS = frozenset(
    """async cancel class code def dyn else emit enum errdefer fail for handle
    if in instance io layout let match native net own par pub region relaxed
    return scope slot spawn struct use var with yield""".split()
)

# Keywords that may head an effect row entry or a handler arm.
EFFECT_HEAD_KEYWORDS = frozenset(
    {"emit", "fail", "alloc", "async", "net", "io", "native", "yield"}
)
PATTERN_HEAD_KEYWORDS = frozenset({"fail", "yield"})

STAGE0_EFFECTS = frozenset({"emit", "fail"})


@dataclass
class Token:
    kind: str  # IDENT TYPE_IDENT KEYWORD INT FLOAT STRING OP ELISION EOF
    value: str
    line: int
    col: int


class ParseError(Exception):
    def __init__(self, msg: str, line: int, col: int):
        super().__init__("line %d, col %d: %s" % (line, col, msg))
        self.line = line
        self.col = col
        self.msg = msg


_MASTER = re.compile(
    r"""(?P<ws>[ \t\r\n]+)
  | (?P<comment>\#[^\n]*)
  | (?P<float>[0-9]+\.[0-9]+)
  | (?P<int>[0-9]+)
  | (?P<string>"[^"]*")
  | (?P<elision>\.\.\.)
  | (?P<op>=>|->|<=|>=|==|[{}()\[\],:.<>!&=+\-*/])
  | (?P<type_ident>[A-Z][A-Za-z0-9_]*)
  | (?P<ident>[a-z_][a-z0-9_]*)
""",
    re.VERBOSE,
)


def tokenize(text: str, first_line: int = 1):
    """Tokenize D0 source. `first_line` is the line of text[0] in its file."""
    tokens: list[Token] = []
    pos = 0
    line = first_line
    col = 1
    while pos < len(text):
        m = _MASTER.match(text, pos)
        if m is None:
            raise ParseError("unexpected character %r" % text[pos], line, col)
        kind = m.lastgroup
        value = m.group(0)
        if kind not in ("ws", "comment"):
            if kind == "ident":
                if value in KEYWORDS:
                    kind = "KEYWORD"
                else:
                    kind = "IDENT"
            elif kind == "type_ident":
                kind = "TYPE_IDENT"
            elif kind == "float":
                kind = "FLOAT"
            elif kind == "int":
                kind = "INT"
            elif kind == "string":
                kind = "STRING"
            elif kind == "elision":
                kind = "ELISION"
            elif kind == "op":
                kind = "OP"
            tokens.append(Token(kind, value, line, col))
        newlines = value.count("\n")
        if newlines:
            line += newlines
            col = len(value) - value.rfind("\n")
        else:
            col += len(value)
        pos = m.end()
    tokens.append(Token("EOF", "", line, col))
    return tokens


# --------------------------------------------------------------------------
# AST: plain tuples. ('kind', ...)
#   def:      ('def', name, type_params, value_params, params, ret, row, body)
#             params: [(name, type)], row: [effect_name], body: list of items
#             or None for a signature-only def.
#   exprs:    ('name', n) ('call', n, args) ('method', recv, n, args)
#             ('field', recv, n) ('index', recv, e) ('bin', op, l, r)
#             ('cmp', op, l, r) ('ctor', n, args) ('construct', n, inits)
#             ('typepath', n, args) ('typeval', n) ('code', block)
#             ('parfold', coll, init, fn) ('relaxed',) literals
#   stmts:    ('let'/'var', n, e) ('assign', l, r) ('ret', e)
#             ('if', cond, then, else) ('for', pat, it, body)
#             ('match', scrutinee, arms) ('emit', item) ('handle', head, targ, arms)
#             ('scope', n, body) ('region', n, body) ('errdefer', body)
#             ('spawn', call) ('parfor', pat, it, body) ('parfold_stmt', c, i, f)
#             ('fail', e) ('yield', e) ('exprstmt', e)
#   patterns: ('pwild',) ('plit', v) ('pbind', n) ('pcase', head, second, args)
# --------------------------------------------------------------------------


class Parser:
    def __init__(self, tokens):
        self.toks = tokens
        self.i = 0
        self.elisions = 0

    # -- token helpers -----------------------------------------------------
    def peek(self, k=0):
        j = min(self.i + k, len(self.toks) - 1)
        return self.toks[j]

    def at(self, value):
        return self.peek().value == value

    def at_kind(self, kind):
        return self.peek().kind == kind

    def advance(self):
        t = self.toks[self.i]
        if t.kind != "EOF":
            self.i += 1
        return t

    def expect(self, value):
        t = self.peek()
        if t.value != value:
            raise ParseError("expected %r, found %r" % (value, t.value or "EOF"), t.line, t.col)
        return self.advance()

    def expect_kind(self, kind, what):
        t = self.peek()
        if t.kind != kind:
            raise ParseError("expected %s, found %r" % (what, t.value or "EOF"), t.line, t.col)
        return self.advance()

    # -- module ------------------------------------------------------------
    def parse_module(self):
        items = []
        while not self.at_kind("EOF"):
            items.append(self.parse_item())
        return items

    def parse_item(self):
        t = self.peek()
        if t.kind == "KEYWORD":
            if t.value == "pub":
                self.advance()
                inner = self.parse_item()
                return ("pub", inner)
            if t.value == "use":
                return self.parse_use()
            if t.value == "def":
                return self.parse_def()
            if t.value == "struct":
                return self.parse_struct()
            if t.value == "enum":
                return self.parse_enum()
            if t.value == "class":
                return self.parse_class()
            if t.value == "instance":
                return self.parse_instance()
            if t.value == "slot":
                return self.parse_slot()
        raise ParseError("expected an item, found %r" % (t.value or "EOF"), t.line, t.col)

    def parse_use(self):
        self.expect("use")
        segs = [self._path_seg()]
        while self.at("."):
            self.advance()
            segs.append(self._path_seg())
        return ("use", segs)

    def _path_seg(self):
        t = self.peek()
        if t.kind in ("IDENT", "TYPE_IDENT", "KEYWORD"):
            self.advance()
            return t.value
        raise ParseError("expected a path segment", t.line, t.col)

    # -- declarations --------------------------------------------------------
    def parse_def(self):
        self.expect("def")
        name = self.expect_kind("IDENT", "a def name").value
        tps = self.parse_type_params() if self.at("<") else []
        vps = self.parse_value_params() if self.at("{") else []
        params = self.parse_param_list()
        ret = None
        if self.at("->"):
            self.advance()
            ret = self.parse_type()
        row = self.parse_effect_row() if self.at("!") else []
        body = None
        if self.at("{"):
            body = self.parse_block()
        return ("def", name, tps, vps, params, ret, row, body)

    def parse_type_params(self):
        self.expect("<")
        names = [self.expect_kind("IDENT", "a type parameter").value]
        while self.at(","):
            self.advance()
            names.append(self.expect_kind("IDENT", "a type parameter").value)
        self.expect(">")
        return names

    def parse_value_params(self):
        self.expect("{")
        vps = []
        if not self.at("}"):
            vps.append(self._vparam())
            while self.at(","):
                self.advance()
                vps.append(self._vparam())
        self.expect("}")
        return vps

    def _vparam(self):
        n = self.expect_kind("IDENT", "a value parameter").value
        self.expect(":")
        return (n, self.parse_type())

    def parse_param_list(self):
        self.expect("(")
        params = []
        if not self.at(")"):
            params.append(self._param())
            while self.at(","):
                self.advance()
                params.append(self._param())
        self.expect(")")
        return params

    def _param(self):
        n = self.expect_kind("IDENT", "a parameter").value
        self.expect(":")
        return (n, self.parse_type())

    def parse_effect_row(self):
        self.expect("!")
        effects = [self._effect()]
        while self.at(","):
            # Disambiguation (grammar v2, D-52): inside a parameter list, a
            # comma followed by `ident :` is the next parameter and never a
            # second effect, so the row of a function type ends there
            # (`f : Int -> Int ! e, x : Int` has a one-effect row).
            if self.peek(1).kind in ("IDENT", "KEYWORD") and self.peek(2).value == ":":
                break
            self.advance()
            effects.append(self._effect())
        return effects

    def _effect(self):
        t = self.peek()
        if t.kind == "IDENT" or (t.kind == "KEYWORD" and t.value in EFFECT_HEAD_KEYWORDS):
            self.advance()
            name = t.value
            if self.at("("):
                self.advance()
                targ = self.parse_type()
                self.expect(")")
                return (name, targ)
            return (name, None)
        raise ParseError("expected an effect name, found %r" % (t.value or "EOF"), t.line, t.col)

    def parse_struct(self):
        self.expect("struct")
        name = self.expect_kind("TYPE_IDENT", "a Capitalized struct name").value
        layout = self.parse_layout_attr() if self.at("layout") else None
        self.expect("{")
        fields = []
        if not self.at("}"):
            fields.append(self._field())
            while self.at(","):
                self.advance()
                fields.append(self._field())
        self.expect("}")
        return ("struct", name, layout, fields)

    def _field(self):
        n = self.expect_kind("IDENT", "a field name").value
        self.expect(":")
        return (n, self.parse_type())

    def parse_layout_attr(self):
        self.expect("layout")
        self.expect("(")
        kind = self.expect_kind("IDENT", "a layout kind").value
        kvs = []
        while self.at(","):
            self.advance()
            k = self.expect_kind("IDENT", "a layout argument").value
            self.expect(":")
            v = self.expect_kind("INT", "an integer").value
            kvs.append((k, v))
        self.expect(")")
        return ("layout", kind, kvs)

    def parse_enum(self):
        self.expect("enum")
        name = self.expect_kind("TYPE_IDENT", "a Capitalized enum name").value
        self.expect("{")
        cases = []
        while not self.at("}"):
            t = self.peek()
            if t.kind not in ("IDENT", "TYPE_IDENT"):
                raise ParseError("expected a case name, found %r" % (t.value or "EOF"), t.line, t.col)
            self.advance()
            cname = t.value
            args = []
            if self.at("("):
                self.advance()
                args.append(self.parse_type())
                while self.at(","):
                    self.advance()
                    args.append(self.parse_type())
                self.expect(")")
            cases.append((cname, args))
        self.expect("}")
        return ("enum", name, cases)

    def parse_class(self):
        self.expect("class")
        name = self.expect_kind("TYPE_IDENT", "a Capitalized class name").value
        self.expect("(")
        vars_ = [self.expect_kind("IDENT", "a class parameter").value]
        while self.at(","):
            self.advance()
            vars_.append(self.expect_kind("IDENT", "a class parameter").value)
        self.expect(")")
        self.expect("{")
        defs = []
        while self.at("def"):
            defs.append(self.parse_def())
        self.expect("}")
        return ("class", name, vars_, defs)

    def parse_instance(self):
        self.expect("instance")
        name = self.expect_kind("TYPE_IDENT", "a Capitalized instance name").value
        self.expect("(")
        args = [self.parse_type()]
        while self.at(","):
            self.advance()
            args.append(self.parse_type())
        self.expect(")")
        self.expect("{")
        defs = []
        while self.at("def"):
            defs.append(self.parse_def())
        self.expect("}")
        return ("instance", name, args, defs)

    def parse_slot(self):
        self.expect("slot")
        name = self.expect_kind("IDENT", "a slot name").value
        self.expect(":")
        return ("slot", name, self.parse_type())

    # -- types ---------------------------------------------------------------
    def parse_type(self):
        t = self.parse_atom_type()
        if self.at("->"):
            self.advance()
            rhs = self.parse_type()
            row = self.parse_effect_row() if self.at("!") else []
            return ("func", t, rhs, row)
        return t

    def parse_atom_type(self):
        t = self.peek()
        if t.kind == "KEYWORD":
            if t.value == "own":
                self.advance()
                return ("own", self.parse_type())
            if t.value == "code":
                self.advance()
                vps = self.parse_value_params() if self.at("{") else []
                self.expect(".")
                return ("code", vps, self.parse_type())
            if t.value == "dyn":
                self.advance()
                name = self.expect_kind("TYPE_IDENT", "a type name").value
                self.expect("(")
                args = [self.parse_type()]
                while self.at(","):
                    self.advance()
                    args.append(self.parse_type())
                self.expect(")")
                return ("dyn", name, args)
            if t.value == "mut":
                raise ParseError("'mut' without '&'", t.line, t.col)
        if t.value == "&":
            self.advance()
            if self.at("mut"):
                self.advance()
                return ("borrow", "mut", self.parse_type())
            if self.at_kind("IDENT"):
                rname = self.advance().value
                return ("region", rname, self.parse_type())
            return ("borrow", "shared", self.parse_type())
        if t.value == "[":
            self.advance()
            inner = self.parse_type()
            self.expect("]")
            return ("array", inner)
        if t.value == "(":
            self.advance()
            if self.at(")"):
                self.advance()
                return ("unit",)
            inner = self.parse_type()
            self.expect(")")
            return inner
        if t.kind == "TYPE_IDENT":
            self.advance()
            if self.at("("):
                self.advance()
                args = [self._type_arg()]
                while self.at(","):
                    self.advance()
                    args.append(self._type_arg())
                self.expect(")")
                return ("applied", t.value, args)
            return ("applied", t.value, [])
        if t.kind == "IDENT":
            self.advance()
            return ("tvar", t.value)
        raise ParseError("expected a type, found %r" % (t.value or "EOF"), t.line, t.col)

    def _type_arg(self):
        """A type argument: a type, or a stage-0 integer value (Array(n, T))."""
        t = self.peek()
        if t.kind == "INT":
            self.advance()
            return ("intarg", t.value)
        return self.parse_type()

    # -- statements -----------------------------------------------------------
    def parse_block(self):
        self.expect("{")
        items = []
        while not self.at("}"):
            if self.at_kind("ELISION"):
                self.advance()
                self.elisions += 1
                items.append(("elision",))
                continue
            t = self.peek()
            # declarations are legal inside a block (a stage-0 body may
            # reserve a slot; E10 is the worked case)
            if t.kind == "KEYWORD" and t.value in (
                "use", "def", "struct", "enum", "class", "instance", "slot"
            ):
                items.append(self.parse_item())
                continue
            items.append(self.parse_stmt())
        self.expect("}")
        return items

    def parse_stmt(self):
        t = self.peek()
        if t.kind == "KEYWORD":
            v = t.value
            if v == "let" or v == "var":
                self.advance()
                n = self.expect_kind("IDENT", "a name").value
                self.expect("=")
                return (v, n, self.parse_expr())
            if v == "return":
                self.advance()
                return ("ret", self.parse_expr())
            if v == "if":
                return self.parse_if()
            if v == "for":
                return self.parse_for()
            if v == "match":
                return self.parse_match()
            if v == "emit":
                self.advance()
                return ("emit", self.parse_item())
            if v == "handle":
                return self.parse_handle()
            if v == "scope" or v == "region":
                self.advance()
                n = self.expect_kind("IDENT", "a name").value
                return (v, n, self.parse_block())
            if v == "errdefer":
                self.advance()
                return ("errdefer", self.parse_block())
            if v == "spawn":
                self.advance()
                e = self.parse_expr()
                if e[0] not in ("call", "method"):
                    raise ParseError("spawn takes a call", t.line, t.col)
                return ("spawn", e)
            if v == "par":
                return self.parse_par()
            if v == "fail" or v == "yield":
                self.advance()
                self.expect("(")
                e = self.parse_expr()
                self.expect(")")
                return (v, e)
        # expression statement or assignment
        e = self.parse_expr()
        if self.at("="):
            self.advance()
            return ("assign", e, self.parse_expr())
        return ("exprstmt", e)

    def parse_if(self):
        self.expect("if")
        cond = self.parse_expr()
        then = self.parse_block()
        els = None
        if self.at("else"):
            self.advance()
            els = self.parse_block()
        return ("if", cond, then, els)

    def parse_for(self):
        self.expect("for")
        pat = self.parse_pattern()
        self.expect("in")
        it = self.parse_expr()
        body = self.parse_block()
        return ("for", pat, it, body)

    def parse_par(self):
        self.expect("par")
        if self.at("for"):
            return ("parfor",) + self.parse_for()[1:]
        if self.at("fold"):
            self.advance()
            self.expect("(")
            coll = self.parse_expr()
            self.expect(",")
            init = self.parse_expr()
            self.expect(",")
            fn = self.expect_kind("IDENT", "a function name").value
            self.expect(")")
            return ("parfold_stmt", coll, init, fn)
        t = self.peek()
        raise ParseError("expected 'for' or 'fold' after 'par'", t.line, t.col)

    def parse_match(self):
        self.expect("match")
        scrut = self.parse_expr()
        self.expect("{")
        arms = []
        while not self.at("}"):
            pat = self.parse_pattern()
            self.expect("=>")
            arms.append((pat, self.parse_expr()))
        self.expect("}")
        return ("match", scrut, arms)

    def parse_handle(self):
        self.expect("handle")
        head = self._effect()
        self.expect("with")
        self.expect("{")
        arms = []
        while not self.at("}"):
            pat = self.parse_pattern()
            self.expect("=>")
            arms.append((pat, self.parse_expr()))
        self.expect("}")
        return ("handle", head, arms)

    # -- patterns --------------------------------------------------------------
    def parse_pattern(self):
        t = self.peek()
        if t.kind in ("INT", "FLOAT", "STRING"):
            self.advance()
            return ("plit", t.value)
        if t.kind == "KEYWORD" and t.value in ("true", "false"):
            self.advance()
            return ("plit", t.value)
        if t.kind == "IDENT" or t.kind == "TYPE_IDENT" or (
            t.kind == "KEYWORD" and t.value in PATTERN_HEAD_KEYWORDS
        ):
            if t.kind == "IDENT" and t.value == "_":
                self.advance()
                return ("pwild",)
            self.advance()
            head = t.value
            second = None
            if self.at("."):
                self.advance()
                s = self.peek()
                if s.kind not in ("IDENT", "TYPE_IDENT"):
                    raise ParseError("expected a case name after '.'", s.line, s.col)
                self.advance()
                second = s.value
            args = None
            if self.at("("):
                self.advance()
                args = []
                if not self.at(")"):
                    args.append(self.parse_pattern())
                    while self.at(","):
                        self.advance()
                        args.append(self.parse_pattern())
                self.expect(")")
            if second is None and args is None and t.kind == "IDENT":
                return ("pbind", head)
            return ("pcase", head, second, args)
        raise ParseError("expected a pattern, found %r" % (t.value or "EOF"), t.line, t.col)

    # -- expressions -------------------------------------------------------------
    def parse_expr(self):
        return self.parse_compare()

    def parse_compare(self):
        l = self.parse_sum()
        if self.peek().value in ("<", ">", "<=", ">=", "=="):
            op = self.advance().value
            r = self.parse_sum()
            return ("cmp", op, l, r)
        return l

    def parse_sum(self):
        l = self.parse_product()
        while self.peek().value in ("+", "-"):
            op = self.advance().value
            r = self.parse_product()
            l = ("bin", op, l, r)
        return l

    def parse_product(self):
        l = self.parse_postfix()
        while self.peek().value in ("*", "/"):
            op = self.advance().value
            r = self.parse_postfix()
            l = ("bin", op, l, r)
        return l

    def parse_postfix(self):
        node = self.parse_primary()
        while True:
            if self.at("."):
                self.advance()
                n = self._member_name()
                if self.at("("):
                    args = self.parse_args()
                    node = ("method", node, n, args)
                else:
                    node = ("field", node, n)
            elif self.at("["):
                self.advance()
                e = self.parse_expr()
                self.expect("]")
                node = ("index", node, e)
            else:
                return node

    def _member_name(self):
        t = self.peek()
        if t.kind in ("IDENT", "TYPE_IDENT", "KEYWORD"):
            self.advance()
            return t.value
        raise ParseError("expected a member name, found %r" % (t.value or "EOF"), t.line, t.col)

    def parse_args(self):
        self.expect("(")
        args = []
        if not self.at(")"):
            args.append(self.parse_expr())
            while self.at(","):
                self.advance()
                args.append(self.parse_expr())
        self.expect(")")
        return args

    def parse_primary(self):
        t = self.peek()
        if t.kind in ("INT", "FLOAT", "STRING"):
            self.advance()
            return ("lit", t.value)
        if t.kind == "KEYWORD":
            if t.value in ("true", "false"):
                self.advance()
                return ("lit", t.value)
            if t.value == "relaxed":
                self.advance()
                return ("relaxed",)
            if t.value == "code":
                self.advance()
                return ("code", self.parse_block())
            if t.value == "par":
                self.advance()
                self.expect("fold")
                self.expect("(")
                coll = self.parse_expr()
                self.expect(",")
                init = self.parse_expr()
                self.expect(",")
                fn = self.expect_kind("IDENT", "a function name").value
                self.expect(")")
                return ("parfold", coll, init, fn)
            raise ParseError(
                "keyword %r is not an expression (if is a statement; the value form of a choice is match)"
                % t.value,
                t.line,
                t.col,
            )
        if t.value == "(":
            # closure (x) => expr  vs  (expr)
            if (
                self.peek(1).kind == "IDENT"
                and self.peek(2).value == ")"
                and self.peek(3).value == "=>"
            ):
                self.advance()
                n = self.advance().value
                self.expect(")")
                self.expect("=>")
                return ("closure", n, self.parse_expr())
            self.advance()
            e = self.parse_expr()
            self.expect(")")
            return e
        if t.kind == "TYPE_IDENT":
            self.advance()
            name = t.value
            if self.at("."):
                self.advance()
                seg = self._member_name()
                args = self.parse_args() if self.at("(") else []
                return ("typepath", "%s.%s" % (name, seg), args)
            if self.at("("):
                return ("ctor", name, self.parse_args())
            if self.at("{"):
                self.advance()
                inits = []
                if not self.at("}"):
                    inits.append(self._field_init())
                    while self.at(","):
                        self.advance()
                        inits.append(self._field_init())
                self.expect("}")
                return ("construct", name, inits)
            return ("typeval", name)
        if t.kind == "IDENT":
            self.advance()
            if self.at("("):
                return ("call", t.value, self.parse_args())
            return ("name", t.value)
        raise ParseError("expected an expression, found %r" % (t.value or "EOF"), t.line, t.col)

    def _field_init(self):
        n = self.expect_kind("IDENT", "a field name").value
        self.expect(":")
        return (n, self.parse_expr())


def parse_loom(text: str, first_line: int = 1):
    """Parse one loom fence. Returns (items, elisions). Raises ParseError."""
    p = Parser(tokenize(text, first_line))
    items = p.parse_module()
    return items, p.elisions


# --------------------------------------------------------------------------
# fence extraction and EBNF validation
# --------------------------------------------------------------------------

_FENCE_RE = re.compile(r"^```([a-z]+)[ \t]*\n(.*?)^```", re.S | re.M)


def extract_fences(md_text: str, lang: str):
    """Return [(fence_index, start_line, body)] for ```lang fences, in order."""
    out = []
    for idx, m in enumerate(_FENCE_RE.finditer(md_text)):
        if m.group(1) != lang:
            continue
        start_line = md_text.count("\n", 0, m.start()) + 1
        out.append((len(out), start_line, m.group(2)))
    return out


_PROD_RE = re.compile(r"^([a-z_][a-z0-9_]*)\s*:=", re.M)
_NAME_RE = re.compile(r"[a-z_][a-z0-9_]*")


def parse_ebnf(ebnf_text: str):
    """Return (productions, undefined_references).

    productions: dict name -> rhs text (continuation lines merged).
    undefined_references: sorted names referenced but not defined.
    """
    prods = {}
    for m in _PROD_RE.finditer(ebnf_text):
        name = m.group(1)
        if name in prods:
            raise ValueError("duplicate EBNF production: " + name)
        # rhs: from after ':=' to the next production start (or EOF)
        rest = ebnf_text[m.end():]
        nxt = _PROD_RE.search(rest)
        rhs = rest[: nxt.start()] if nxt else rest
        prods[name] = rhs
    if not prods:
        raise ValueError("no EBNF productions found")
    undefined = set()
    for name, rhs in prods.items():
        stripped = re.sub(r'"[^"]*"', "", rhs)
        stripped = re.sub(r"\[[^\]]*\]", "", stripped)  # char classes
        for ref in _NAME_RE.findall(stripped):
            if ref not in prods:
                undefined.add(ref)
    return prods, sorted(undefined)


# --------------------------------------------------------------------------
# stage-0 totality discipline (D-51)
# --------------------------------------------------------------------------


def _walk(node, fn):
    """Visit every tuple node in a nested tuple/list/dict tree."""
    fn(node)
    if isinstance(node, tuple):
        for child in node:
            _walk(child, fn)
    elif isinstance(node, list):
        for child in node:
            _walk(child, fn)


def _collect_defs(items):
    defs = []
    for it in items:
        if it[0] == "def":
            defs.append(it)
    return defs


def _def_names(items):
    return {d[1] for d in _collect_defs(items)}


def _match_nodes(body):
    out = []

    def visit(n):
        if isinstance(n, tuple) and n and n[0] == "match":
            out.append(n)

    _walk(body, visit)
    return out


def _root_name(expr):
    if isinstance(expr, tuple) and expr and expr[0] == "name":
        return expr[1]
    return None


def _pattern_binders(pat):
    """Names bound by a pattern."""
    if pat[0] == "pbind":
        return [pat[1]]
    if pat[0] == "pcase" and pat[3]:
        out = []
        for sub in pat[3]:
            out.extend(_pattern_binders(sub))
        return out
    return []


def _call_edges(body, targets):
    """[(callee, args)] for direct calls to names in targets."""
    edges = []

    def visit(n):
        if isinstance(n, tuple) and n and n[0] == "call" and n[1] in targets:
            edges.append((n[1], n[2]))

    _walk(body, visit)
    return edges


def check_totality(items):
    """Check the stage-0 totality discipline over one fence's definitions.

    Returns a list of refusal strings (empty = conforms).
    """
    defs = _collect_defs(items)
    if not defs:
        return []
    stage0 = [
        d for d in defs
        if all(e[0] in STAGE0_EFFECTS for e in (d[6] or []))
    ]
    if not stage0:
        return []
    names = {d[1] for d in stage0}
    refusals = []
    # call graph among stage-0 defs
    graph = {}
    for d in stage0:
        if d[7] is None:
            graph[d[1]] = []
            continue
        graph[d[1]] = _call_edges(d[7], names)
    # reachability
    def reaches(a, b, seen=None):
        if seen is None:
            seen = set()
        if a in seen:
            return False
        seen.add(a)
        for callee, _ in graph.get(a, []):
            if callee == b or reaches(callee, b, seen):
                return True
        return False

    for d in stage0:
        fname, body = d[1], d[7]
        if body is None:
            continue
        params = {p[0] for p in d[4]} | {v[0] for v in d[3]}
        qualified = set(params)  # valid scrutinee roots
        binders = set()  # variables a match pattern introduced (valid arguments)
        matches = _match_nodes(body)
        changed = True
        while changed:
            changed = False
            for m in matches:
                if _root_name(m[1]) in qualified:
                    for pat, _ in m[2]:
                        for b in _pattern_binders(pat):
                            if b not in qualified:
                                qualified.add(b)
                                binders.add(b)
                                changed = True
        for callee, args in graph[fname]:
            if not (callee == fname or reaches(callee, fname)):
                continue  # not on a cycle: the discipline polices cycles only
            for arg in args:
                ok = isinstance(arg, tuple) and arg[0] == "name" and arg[1] in binders
                if not ok:
                    refusals.append(
                        "stage-0 function %r: the recursive call to %r passes an argument "
                        "that is not a bare pattern-bound variable (D-51)" % (fname, callee)
                    )
    return refusals


def fence_defs_with_rows(items):
    """[(name, row_effect_names)] for every def, used by the effects rule."""
    out = []
    for d in _collect_defs(items):
        out.append((d[1], [e[0] for e in (d[6] or [])], d[2]))
    return out


def gate_report(root="."):
    """The committed generator of evidence/gate-parse.txt (D-57)."""
    from pathlib import Path

    out = ["loom-parse: the reference parser over every loom fence of the document set", ""]
    total = parsed = failed = 0
    for doc in ("loom-1.0-spec.md", "loom-1.0-syntax.md"):
        text = (Path(root) / doc).read_text(encoding="utf-8")
        for idx, line, body in extract_fences(text, "loom"):
            total += 1
            try:
                items, elisions = parse_loom(body, line)
            except ParseError as e:
                failed += 1
                out.append(
                    "FAIL  %-24s fence %2d (line %d): %s" % (doc, idx + 1, line, e.msg)
                )
                continue
            parsed += 1
            out.append(
                "PASS  %-24s fence %2d (line %d)  items=%d elisions=%d"
                % (doc, idx + 1, line, len(items), elisions)
            )
    out += ["", "summary: fences=%d parsed=%d failed=%d" % (total, parsed, failed)]
    out.append("exit %d" % (0 if failed == 0 else 1))
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    import argparse
    import sys as _sys

    _ap = argparse.ArgumentParser(
        description="the reference parser for the Loom 1.0 surface dialect D0"
    )
    _ap.add_argument(
        "--gate",
        action="store_true",
        help="parse every loom fence of the document set and print the gate report",
    )
    _ap.add_argument(
        "--root",
        default=".",
        help="directory holding loom-1.0-spec.md and loom-1.0-syntax.md (default: cwd)",
    )
    _args = _ap.parse_args()
    if _args.gate:
        _report = gate_report(_args.root)
        _sys.stdout.write(_report)
        _sys.exit(0 if "failed=0" in _report else 1)
    _ap.print_help()
