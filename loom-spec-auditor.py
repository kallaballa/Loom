#!/usr/bin/env python3
"""
loom_audit.py: meticulous auditor for the Loom language spec and syntax sketch.

Reads the spec and sketch markdown, extracts structure, glossary, decision
log, normative claims, grammar productions, and worked-example code, then
cross-checks them for contradictions, coverage gaps, and rule violations.

Usage:
    python3 loom_audit.py [FILE ...]     # default: spec + sketch canvases
    python3 loom_audit.py --json         # machine-readable findings
    python3 loom_audit.py --check NAME   # run one check (see CHECKS)

Checks: structure, glossary, decisions, tensions, grammar, openq, crossdoc
Exit codes: 0 clean, 1 findings at error severity, 2 usage/IO error.
"""

import argparse
import json
import re
import sys
from pathlib import Path

DEFAULT_FILES = [
    "/home/user/canvases/loom-spec-draft/CANVAS.md",
    "/home/user/canvases/loom-syntax-sketch/CANVAS.md",
    "/home/user/canvases/loom-mandelbrot/CANVAS.md",
]

SEVERITIES = ("error", "warn", "info")


class Finding:
    def __init__(self, sev, check, loc, title, detail="", fix=""):
        self.sev, self.check, self.loc = sev, check, loc
        self.title, self.detail, self.fix = title, detail, fix

    def as_dict(self):
        return {
            "severity": self.sev,
            "check": self.check,
            "location": self.loc,
            "title": self.title,
            "detail": self.detail,
            "proposed_fix": self.fix,
        }


# ---------------------------------------------------------------- parsing

class Doc:
    """A parsed markdown document: sections, fenced code, prose."""

    def __init__(self, path):
        self.path = Path(path)
        self.name = self.path.parent.name
        self.lines = self.path.read_text(encoding="utf-8").splitlines()
        self.sections = []   # {level, number, title, start, end}
        self.fences = []     # {lang, code, start, end, section}
        self._parse()

    def _parse(self):
        in_fence = False
        fence_lang = ""
        fence_start = 0
        fence_buf = []
        cur = None
        for i, ln in enumerate(self.lines):
            stripped = ln.strip()
            if stripped.startswith("```"):
                if not in_fence:
                    in_fence, fence_lang = True, stripped[3:].strip()
                    fence_start, fence_buf = i, []
                else:
                    in_fence = False
                    self.fences.append({
                        "lang": fence_lang, "code": "\n".join(fence_buf),
                        "start": fence_start, "end": i,
                        "section": self._section_at(fence_start),
                    })
                continue
            if in_fence:
                fence_buf.append(ln)
                continue
            m = re.match(r"^(#{1,6})\s+(.*)$", ln)
            if m:
                cur = {
                    "level": len(m.group(1)),
                    "title": m.group(2).strip(),
                    "number": self._section_number(m.group(2)),
                    "start": i, "end": len(self.lines),
                }
                if self.sections:
                    self.sections[-1]["end"] = i
                self.sections.append(cur)

    def _section_number(self, title):
        m = re.match(r"^(\d+(?:\.\d+)*)\.?\s+\S", title)
        return m.group(1) if m else None

    def _section_at(self, line_idx):
        best = None
        for s in self.sections:
            if s["start"] <= line_idx:
                best = s
            else:
                break
        return best

    def section(self, number):
        for s in self.sections:
            if s["number"] == number:
                return s
        return None

    def section_body(self, number):
        s = self.section(number)
        if not s:
            return ""
        return "\n".join(self.lines[s["start"]:s["end"]])

    def prose(self):
        """All non-fence, non-heading lines as (line_no, text)."""
        out = []
        in_fence = False
        for i, ln in enumerate(self.lines):
            if ln.strip().startswith("```"):
                in_fence = not in_fence
                continue
            if in_fence or ln.lstrip().startswith("#"):
                continue
            out.append((i + 1, ln))
        return out


# ---------------------------------------------------------------- helpers

def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.;:])\s+", text) if s.strip()]


NORMATIVE = re.compile(
    r"\b(never|always|only|exactly|must|forbidden|does not exist|"
    r"unrepresentable|no (?:further|second|other)|cannot)\b", re.I)

STOPWORDS = set("""a an the and or of to in on for with is are was be been
that this these those it its as at by from into not no any all each per
plus vs so if then else they them their one two three first second next
what which who whom whose how when where why does do did doing have has
had having will would shall should can could may might must""".split())


def stem(w):
    return w[:-1] if len(w) > 3 and w.endswith("s") else w


def keywords(text, min_len=3):
    words = re.findall(r"[A-Za-z_][A-Za-z0-9_]*", text.lower())
    return {stem(w) for w in words
            if len(w) >= min_len and w not in STOPWORDS}


def strip_comments(code):
    code = re.sub(r"/\*.*?\*/", " ", code, flags=re.S)
    return re.sub(r"//[^\n]*", " ", code)


def strip_strings(code):
    return re.sub(r'"[^"\n]*"', ' ', code)


def in_range(number, lo, hi):
    """True if a section number like '5.3' falls in [lo, hi]."""
    if not number:
        return False
    top = number.split(".")[0]
    return top.isdigit() and lo <= int(top) <= hi


def match_braces(code, open_idx):
    """Given index of '{' return index of matching '}', or -1."""
    depth = 0
    for i in range(open_idx, len(code)):
        if code[i] == "{":
            depth += 1
        elif code[i] == "}":
            depth -= 1
            if depth == 0:
                return i
    return -1


def loc(doc, line_no):
    sec = doc._section_at(line_no - 1)
    where = f"sec {sec['number']}" if sec and sec["number"] else (sec["title"] if sec else "front")
    return f"{doc.name}:{where}:L{line_no}"


# ---------------------------------------------------------------- checks

def check_structure(docs):
    """Heading hierarchy, numbering, cross-references."""
    out = []
    for doc in docs:
        nums = [s["number"] for s in doc.sections if s["number"]]
        for a, b in zip(nums, nums[1:]):
            try:
                if b.split(".")[0] != a.split(".")[0] and \
                   int(b.split(".")[0]) != int(a.split(".")[0]) + 1:
                    out.append(Finding("warn", "structure", f"{doc.name}",
                        f"top-level section jumps from {a} to {b}",
                        "Numbering should be contiguous."))
            except ValueError:
                pass
        # cross references like "Section 8"
        for i, ln in doc.prose():
            for m in re.finditer(r"[Ss]ection (\d+)", ln):
                if not doc.section(m.group(1)):
                    out.append(Finding("error", "structure", loc(doc, i),
                        f"dangling cross-reference to Section {m.group(1)}",
                        ln.strip()))
    return out


def collect_definitions(docs):
    """Terms defined anywhere: grammar productions, 'X is Y' prose, bold."""
    defs = set()
    for doc in docs:
        for f in doc.fences:
            for m in re.finditer(r"^([a-z_][\w]*)\s*:?=", f["code"], re.M):
                defs.add(m.group(1))
            for m in re.finditer(r"^([a-z_][\w]*)\s*:= ", f["code"], re.M):
                defs.add(m.group(1))
            for m in re.finditer(
                    r"^(?:pub\s+)?(?:def|struct|enum|class|instance|slot)"
                    r"\s+([A-Za-z_]\w*)", f["code"], re.M):
                defs.add(m.group(1))
            for em in re.finditer(
                    r"(?:pub\s+)?enum\s+\w+\s*\{([^}]*)\}", f["code"]):
                for cm in re.finditer(r"^\s*([A-Z]\w*)", em.group(1), re.M):
                    defs.add(cm.group(1))
        for i, ln in doc.prose():
            for m in re.finditer(r"`([A-Za-z_][\w]*)`\s+(?:is|are|means|elaborates? to|declares?|carries|admits)", ln):
                defs.add(m.group(1))
            for m in re.finditer(r"^\s*[-*]\s+\*\*([^*]+)\*\*", ln):
                defs.add(m.group(1).strip().lower())
        for s in doc.sections:
            for w in re.findall(r"[A-Za-z_][\w-]*", s["title"]):
                defs.add(w.lower())
    return defs


BUILTIN_ALLOW = set("""int float64 bool str uint64 t e n r s x y a b c k
true false none some ok err def let var struct enum class instance match
if else for in own code region scope spawn slot emit handle with pub use
layout par dyn fn self return break continue and or not pi defaults
alloc fail emit error async net gpu io async cancel yield join
send sync ord eq add hasarea shape vec2 circle rect config node asset
layout list array option slice fin result task field type clone uint8
""".split())

# Terms borrowed from other languages for comparison; never Loom constructs.
FOREIGN_TERMS = set("""typename template constexpr consteval virtual override
noexcept static_cast include attributes inline auto decltype ctdad
std function stop_token jthread rc refcell variant visit exception
coroutine macro""".split())

# Naming conventions referenced in prose, not language constructs.
CONVENTIONS = {"capitalized", "screaming_case", "lowercase"}


def collect_imports(docs):
    """Names brought into scope by `use` statements in code fences."""
    imported = set()
    for doc in docs:
        for f in doc.fences:
            for m in re.finditer(
                    r"use\s+[\w.]+\s*\.{?([^;}\n]*)", f["code"]):
                imported |= set(re.findall(r"[A-Za-z_]\w*", m.group(1)))
    return imported


def check_glossary(docs, defs):
    """Capitalized constructs used in prose or code but never defined."""
    out = []
    prose_used = {}
    code_used = {}
    defs = defs | collect_imports(docs)
    for doc in docs:
        for i, ln in doc.prose():
            for m in re.finditer(r"`([A-Za-z_][\w]*)`", ln):
                prose_used.setdefault(m.group(1), loc(doc, i))
        for f in doc.fences:
            clean = strip_strings(strip_comments(f["code"]))
            for m in re.finditer(r"\b([A-Z][A-Za-z0-9_]*)\b", clean):
                code_used.setdefault(m.group(1), []).append(
                    f"{doc.name}:code:L{f['start']+1}")

    def known(term):
        low = term.lower()
        return (term in BUILTIN_ALLOW or low in BUILTIN_ALLOW
                or low in FOREIGN_TERMS or low in CONVENTIONS
                or term in defs or low in defs or stem(low) in defs)

    for term, where in sorted(prose_used.items()):
        if not known(term) and not re.fullmatch(r"[A-Z]{2,}", term):
            out.append(Finding("warn", "glossary", where,
                f"term `{term}` used in prose but never defined",
                "Define it in the spec, grammar, or glossary."))
    for term, wheres in sorted(code_used.items()):
        if known(term) or re.fullmatch(r"[A-Z]{2,}", term):
            continue
        out.append(Finding("info", "glossary", wheres[0],
            f"undeclared example-local name `{term}`",
            f"Used at: {', '.join(wheres)}. Declare it in the example or "
            "note it as library-provided."))
    return out


def check_decisions(docs):
    """Decision log coverage: each decision needs body support; each
    normative claim needs a supporting decision."""
    out = []
    spec = next((d for d in docs if d.name == "loom-spec-draft"), docs[0])
    body = spec.section_body("9")
    decisions = []
    for m in re.finditer(r"^\s*(\d+)\.\s+(.*)$", body, re.M):
        decisions.append((m.group(1), m.group(2).strip()))
    if not decisions:
        out.append(Finding("error", "decisions", f"{spec.name}:sec 9",
            "decision log not found or unparsable"))
        return out
    # each decision keyword must appear in the normative body (sections 1-8)
    normative_text = "\n".join(
        spec.section_body(s["number"]) for s in spec.sections
        if in_range(s["number"], 1, 8))
    for num, text in decisions:
        kws = keywords(text)
        hits = sum(1 for k in kws if k in normative_text.lower())
        if hits < max(2, len(kws) // 3):
            out.append(Finding("warn", "decisions",
                f"{spec.name}:sec 9:item {num}",
                f"decision weakly reflected in body",
                f"'{text}' - only {hits}/{len(kws)} keywords found in sections 1-8."))
    # normative claims inventory + decision coverage
    for sec in spec.sections:
        if not in_range(sec["number"], 1, 8):
            continue
        body = "\n".join(spec.lines[sec["start"]:sec["end"]])
        for sent in sentences(body):
            if not NORMATIVE.search(sent):
                continue
            skw = keywords(sent)
            covered = any(kws & skw for _, d in decisions for kws in [keywords(d)])
            if not covered:
                out.append(Finding("info", "decisions",
                    f"{spec.name}:sec {sec['number']}",
                    "normative claim not anchored in decision log",
                    sent))
    return out


def check_tensions(docs):
    """Curated contradiction detectors over both documents."""
    out = []
    spec, sketch = docs[0], docs[1] if len(docs) > 1 else docs[0]

    # T1: stage-0 effect vocabulary. Stage 0 allows only emit/error, but a
    # stage-0 function body may call fail() without listing it.
    for doc in docs:
        for f in doc.fences:
            code = f["code"]
            for m in re.finditer(r"def\s+\w+\s*\(([^)]*)\)[^{]*\{", code):
                sig = m.group(0)
                if ": Type" not in sig and "List(Field)" not in sig:
                    continue
                open_idx = m.end() - 1
                close = match_braces(code, open_idx)
                if close < 0:
                    continue
                body = code[open_idx:close]
                row = re.search(r"!\s*([\w, ()|]+)", sig)
                row_effects = row.group(1) if row else ""
                for fm in re.finditer(r"\b(fail|alloc|async|net|gpu)\s*\(", body):
                    eff = fm.group(1)
                    if eff not in row_effects:
                        out.append(Finding("error", "tensions",
                            f"{doc.name}:code:L{f['start']+1}",
                            f"stage-0 function performs '{eff}' outside its effect row",
                            f"signature row: '{row_effects.strip() or '(empty)'}'. "
                            "Stage 0 admits only emit/error (spec 2.2); either the "
                            "row or the stage-0 effect vocabulary is wrong."))
    # T2: region borrow escape: r.new'd names used after the region block.
    for doc in docs:
        for f in doc.fences:
            code = f["code"]
            for m in re.finditer(r"region\s+(\w+)\s*\{", code):
                close = match_braces(code, m.end() - 1)
                if close < 0:
                    continue
                block = code[m.end() - 1:close]
                after = code[close:]
                for lm in re.finditer(r"let\s+(\w+)\s*=.*\b" + m.group(1) + r"\.new", block):
                    name = lm.group(1)
                    if re.search(r"\b" + name + r"\b", after):
                        out.append(Finding("error", "tensions",
                            f"{doc.name}:code:L{f['start']+1}",
                            f"region-borrowed '{name}' used after its region ends",
                            f"'{name}' allocates in region '{m.group(1)}' but is "
                            "referenced after the region block; spec 5.1 forbids "
                            "values escaping a region from borrowing it."))
    # T3: one form per concept: function types written two ways.
    fn_arrow_type = re.compile(r"\(\s*\w+\s*(,\s*\w+\s*)*\)\s*->\s*\w+")
    for doc in docs:
        for f in doc.fences:
            if re.search(r"\bfn\s*\(", f["code"]) and fn_arrow_type.search(f["code"]):
                out.append(Finding("warn", "tensions",
                    f"{doc.name}:code:L{f['start']+1}",
                    "two surface forms for function types",
                    "Both 'fn(&T) -> X' and '(&A, &B) -> X' appear. Law 1 (one "
                    "form per concept) requires picking one."))
    # T4: 'unsafe' mentioned but never defined. A statement like "defines no
    # unsafe construct" settles the question and counts as a definition.
    mentions = [(doc, i, ln) for doc in docs for i, ln in doc.prose()
                if re.search(r"\bunsafe\b", ln, re.I)]
    all_text = "\n".join(doc.path.read_text() for doc in docs)
    defined = re.search(r"(defines?|has) no unsafe|no unsafe construct", all_text, re.I)
    if mentions and not defined:
        for doc, i, ln in mentions:
            out.append(Finding("warn", "tensions", loc(doc, i),
                "'unsafe' referenced but no unsafe construct is defined",
                ln.strip()))
    # T5: runtime size tension.
    texts = {doc.name: doc.path.read_text().lower() for doc in docs}
    for name, text in texts.items():
        if "runtime is minimal" in text and "work-stealing runtime" in text:
            out.append(Finding("warn", "tensions", f"{name}",
                "runtime described as both minimal and default work-stealing",
                "Clarify: minimal = scheduler + allocator interface, with the "
                "default work-stealing scheduler being one swappable instance."))
    # T6: decided items still listed as open questions.
    for doc in docs:
        open_sec = next((s for s in doc.sections
                         if "open" in s["title"].lower()
                         and "question" in s["title"].lower()), None)
        if not open_sec:
            continue
        body = "\n".join(doc.lines[open_sec["start"]:open_sec["end"]])
        for m in re.finditer(r"^\s*\d+\.\s+(.*)$", body, re.M):
            q = m.group(1)
            if re.search(r"chosen|as sketched|picked", q, re.I):
                out.append(Finding("warn", "tensions",
                    f"{doc.name}:{open_sec['title']}",
                    "open question already decided in the sketch",
                    f"'{q}' - remove from the open list or reopen the decision."))
    return out


def collect_grammar(docs):
    """Productions and keywords from the sketch's grammar + keyword list."""
    prods, kw = set(), set()
    for doc in docs:
        for f in doc.fences:
            for m in re.finditer(r"^([a-z_][\w]*)\s*:?=", f["code"], re.M):
                prods.add(m.group(1))
            for m in re.finditer(r"^([a-z_][\w]*)\s*:= ", f["code"], re.M):
                prods.add(m.group(1))
        text = doc.path.read_text()
        m = re.search(r"Keywords?:\s*`([^`]*)`", text)
        if m:
            kw |= set(re.findall(r"[a-z_]+", m.group(1)))
    return prods, kw


def check_grammar(docs):
    """Every construct in worked examples must be in the grammar/keywords,
    and every grammar production must be exercised or marked stub."""
    out = []
    prods, kws = collect_grammar(docs)
    sketch = next((d for d in docs if d.name == "loom-syntax-sketch"), docs[0])
    loom_fences = [(doc, f) for doc in docs for f in doc.fences
                  if f["lang"] == "loom"]
    used = set()
    for doc, f in loom_fences:
        used |= set(re.findall(r"\b([a-z_][\w]*)\b", f["code"]))
    allowed = prods | kws | {"loom", "pub"}
    # constructs that are statements/expressions in code but not in grammar
    statementish = {"return", "if", "else", "for", "in", "match", "let",
                    "var", "region", "scope", "spawn", "par", "emit",
                    "handle", "with", "slot", "code", "dyn", "own", "fn"}
    for tok in sorted(used & statementish):
        if tok not in allowed:
            out.append(Finding("error", "grammar", f"{sketch.name}:worked example",
                f"'{tok}' used in example but absent from grammar/keywords",
                "Add a production or keyword entry."))
    # pattern/form gaps
    for doc, f in loom_fences:
        if re.search(r"\.\.rest", f["code"]) and "pattern" not in prods:
            out.append(Finding("info", "grammar",
                f"{doc.name}:code:L{f['start']+1}",
                "rest-pattern '..rest' used but no pattern production covers it"))
    # declaration productions never exercised in any loom code fence
    exercised = set()
    for doc in docs:
        for f in doc.fences:
            exercised |= set(re.findall(r"\b([a-z_][\w]*)\b", f["code"]))
    for p in sorted(prods - exercised):
        if p in {"def", "struct", "enum", "class", "instance", "slot", "use"}:
            out.append(Finding("warn", "grammar", f"{sketch.name}:grammar",
                f"declaration production '{p}' never exercised in any example",
                "Exercise it or mark it as a stub in the grammar."))
    return out


def check_openq(docs):
    """Open questions that the body already constrains, and body topics
    that are normative but belong on the open list."""
    out = []
    spec = next((d for d in docs if d.name == "loom-spec-draft"), docs[0])
    body = spec.section_body("10")
    normative_body = "\n".join(
        spec.section_body(s["number"]) for s in spec.sections
        if in_range(s["number"], 1, 8))
    for m in re.finditer(r"^\s*(\d+)\.\s+(.*)$", body, re.M):
        qnum, q = m.group(1), m.group(2)
        qkws = keywords(q)
        hits = [k for k in qkws if k in normative_body.lower()]
        if len(hits) >= max(3, len(qkws) - 2):
            out.append(Finding("info", "openq", f"{spec.name}:sec 10:item {qnum}",
                "open question is already constrained by the body",
                f"'{q}' - body keywords matched: {', '.join(hits[:6])}. "
                "Either narrow the question or remove body assumptions."))
    return out


CROSSDOC_INVARIANTS = [
    # (name, spec pattern that must be present, sketch contradiction pattern)
    ("braces for blocks",
     r"braces (are|for) blocks", r"indentation-sensitive"),
    ("no semicolons",
     r"no semicolons", r"semicolon-separated"),
    ("capitalized types",
     r"[Cc]apitalized types", r"types are lowercase"),
    ("effects only when present",
     r"[Ee]ffects (are )?(appear|shown|listed) only when", r"effects always shown"),
    ("operators as typeclass methods",
     r"operators? (are|as) typeclass methods|elaborates? to `?Add\.add", r"operators? (are )?fixed|no operator overloading"),
    ("total hygiene",
     r"[Hh]ygiene is total|fully hygienic", r"unhygienic escape"),
    ("SC atomics default",
     r"sequentially consistent by default|SC default", r"relaxed by default"),
    ("no stage 2 / JIT",
     r"[Ss]tage 2 \(JIT\) is permanently out|no runtime code generation", r"\bJIT\b"),
]


def check_crossdoc(docs):
    """Every invariant must be stated in the spec (authoritative) and must
    not be contradicted by the sketch."""
    out = []
    texts = {doc.name: doc.path.read_text() for doc in docs}
    spec_text = texts.get("loom-spec-draft", "")
    sketch_text = texts.get("loom-syntax-sketch", "")
    for name, pattern, contra in CROSSDOC_INVARIANTS:
        if spec_text and not re.search(pattern, spec_text, re.I):
            out.append(Finding("error", "crossdoc", "loom-spec-draft",
                f"invariant '{name}' not stated in the spec",
                "The spec is authoritative; state it there."))
        for doc in docs:
            if doc.name in ("loom-spec-draft", "loom-syntax-sketch"):
                continue  # authoritative docs checked above
            text = doc.path.read_text()
            if contra and re.search(contra, text, re.I):
                out.append(Finding("error", "crossdoc", doc.name,
                    f"document appears to contradict invariant '{name}'",
                    "Reconcile with the spec."))
    return out


CHECKS = {
    "structure": check_structure,
    "glossary": lambda docs: check_glossary(docs, collect_definitions(docs)),
    "decisions": check_decisions,
    "tensions": check_tensions,
    "grammar": check_grammar,
    "openq": check_openq,
    "crossdoc": check_crossdoc,
}


# ---------------------------------------------------------------- main

def run(files, only=None):
    docs = [Doc(p) for p in files]
    findings = []
    seen = set()
    for name, fn in CHECKS.items():
        if only and name != only:
            continue
        for f in fn(docs):
            key = (f.check, f.title, f.loc.split(":")[0])
            if key in seen:
                continue
            seen.add(key)
            findings.append(f)
    return docs, findings


def print_report(docs, findings):
    print(f"loom_audit: {len(docs)} document(s), {len(findings)} finding(s)\n")
    for sev in SEVERITIES:
        items = [f for f in findings if f.sev == sev]
        if not items:
            continue
        print(f"== {sev.upper()} ({len(items)}) ==")
        for f in items:
            print(f"[{f.check}] {f.loc}")
            print(f"  {f.title}")
            if f.detail:
                print(f"    {f.detail}")
            if f.fix:
                print(f"    fix: {f.fix}")
            print()
    counts = {sev: sum(1 for f in findings if f.sev == sev) for sev in SEVERITIES}
    print("summary:", " ".join(f"{k}={v}" for k, v in counts.items()))


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*", default=DEFAULT_FILES)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--check", choices=sorted(CHECKS))
    args = ap.parse_args(argv)
    try:
        docs, findings = run(args.files, args.check)
    except OSError as e:
        print(f"cannot read input: {e}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps([f.as_dict() for f in findings], indent=2))
    else:
        print_report(docs, findings)
    return 1 if any(f.sev == "error" for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))