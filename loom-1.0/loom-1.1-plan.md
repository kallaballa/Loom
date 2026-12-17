# Loom 1.1 — Machine-Validated Implementation Plan

**Status: RATIFIED (2026-12-17).** Every decision this plan carried as PROPOSED is
now CLOSED in the decision log: D-58…D-65 were ratified by the owner on
2026-12-17, with D-64 amended in ratification to target LLVM IR and to place
LLVM in the trust base at V2. Nothing in this plan modifies the validated 1.0
surface; it extends the validated set with a ratified plan for the next one.

**Aim.** The validated Loom 1.0 set is *document-validated*: 16 lint rules, a
reference parser, 19 committed mutations and 26 tests all agree, and the honesty
notes say precisely what that is worth — a green gate set is a statement about the
*form* of the documents, not a proof that the language is correct, and the §2.4
totality argument is prose, not a mechanized proof. This plan takes the set from
document-validated to **fully machine-validated**: a compiler whose every
normative claim is either (a) discharged by a machine-checked proof, (b) enforced
by an executable check with a committed red observation, or (c) explicitly
declined in a committed register with a recorded reason. The definition is
decidable, because the mapping from spec claim to validation status is itself a
committed, gated registry (`evidence/plan/obligations.tsv`, D-60).

## 1. What "fully machine-validated" means here

Four validation levels, one per claim, recorded in the obligation ledger:

| Level | Name | Discharged by |
|---|---|---|
| `V1` | gate-validated | a deterministic committed check with a committed red observation (the loomlint discipline, extended) |
| `V2` | corpus-validated | an executable checker plus a committed corpus of green and red inputs, mutations, and a determinism run |
| `V3` | proof-validated | a machine-checked proof in Lean 4 (`loomcore/`), checked by `lake build`, with the theorem statement in the ledger |
| `DECLINED` | not mechanized | a row in §9's honesty register with a reason; the ledger gate refuses any other use of the word |

**The exit condition for the whole program is itself a gate:** `planlint` reads the
ledger and refuses (i) any normative obligation absent from it, (ii) any row whose
level is not one of the four, (iii) any `DECLINED` row without a matching honesty
entry, (iv) any section §1–§8 with no obligation and no decline. "Fully
machine-validated" is therefore not a vibe; it is `planlint` exit 0 with every
non-declined row green at its recorded level.

## 2. Current position (the honest inventory)

What the validated set already holds, and at what level:

- `V1` today: 16 lint rules, the parse gate (41/41 fences), the conversions and
  caps bijections, the keyword set, the touchpoint checklist, closure of the ten
  draft open questions.
- `V1.5` (executable, but no committed red corpus of *language* inputs):
  `loomparse.py` — a reference parser, red arms only in the test suite.
- Not validated at all, named by the honesty notes: the §2.4 totality discipline's
  soundness, any typing relation, any operational semantics, any property of the
  effect system beyond vocabulary closure, the trust lattice beyond table shape,
  the §8 gates beyond their table shape, and everything about an implementation.

The obligation ledger assigns one of the four levels to each of these, and every
section of the spec has at least one row (gate-enforced, §10 of this plan).

## 3. The substrate: Lean 4 (D-58, ratified)

**Decision.** The formal substrate is **Lean 4**, in a `loomcore/` package built
with `lake`, with `mathlib` as a dependency where the standard well-foundedness
and induction machinery helps.

- **Rationale.** The §2.4 discipline's soundness is an argument over the subterm
  relation of inductive values — Lean's structural recursion and `WellFounded`
  machinery state it directly. Dependent `Fin(n)` and `Array(n, T)` map onto
  Lean's own dependent types without encoding. The trust lattice is a small
  algebraic structure with decidable checks (`Decidable` instances) whose
  totality the type checker enforces. The evaluator, typechecker and gate checks
  are all *executable* Lean, so one artifact is both the normative definition and
  the reference implementation, and `#eval`/extraction closes the gap between
  definition and checking.
- **Rejected: Coq** — best-in-class verified-compiler precedent, but its
  dependent-pattern-matching ergonomics and Ltac proof style fit a
  match-heavy inductive core less directly than Lean's `match` and definitional
  unfolding; two-language friction (Coq spec, OCaml extraction) splits the
  normative artifact in two.
- **Rejected: K framework** — gives an executable semantics and derived tooling
  fast, but reachability-logic proofs are weaker automation for the totality and
  type-soundness theorems this program needs, and the trust lattice is a static
  discipline K models awkwardly.
- **Rejected: Isabelle/HOL** — strong logic, but the programming-language
  tradition (inductive definitions with executable decisions) is a better fit in
  Lean, and Isabelle's functional extraction path is narrower.

**What Lean does not buy, said now (D-58's own honesty clause).** A Lean-checked
theorem is machine-checked relative to Lean's kernel and `mathlib`'s definitions;
that is the ceiling of this plan and it is stated, not hidden. The §2
bit-identical-image claim is an *evergreen invariant* of §2.2's own statement —
it is discharged by a determinism harness (V2, OBS-048), never by proof.

## 4. The shape of the mechanization (`loomcore/`)

One Lean package, layered so each layer depends only on the ones above it:

1. **`Lattice.lean`** — stages (`G0`, `G1` as a two-constructor type; `G2`
   unrepresentable), levels `A…E`, epochs, refcount classes, the truth-table as a
   `Decidable` predicate, the tier grid with its monotonicity theorem, and the
   §1.6 closure theorem. Discharges OBS-001…006, 050, 052.
2. **`Syntax.lean`** — Core syntax as inductive families, parameterized by stage.
   Core is the §6 dialect's elaborated fragment: functions, `match`, patterns,
   handlers, effect rows as an ordered list (a `List Effect`, never a set — D-9's
   non-canonicalisation law makes the order semantic, OBS-031).
3. **`Effects.lean`** — the nine effects as a closed enum plus the two laws that
   make the row load-bearing: source-order preservation, and checked purity (no
   row ⇒ no effect, OBS-032/033).
4. **`Statics.lean`** — the typing relation as an inductive `Ty`/`Ck` pair, the
   downward-dependence theorem (OBS-012), the stage-0 effect closure (OBS-013,
   027), identifier positions (OBS-029), `Fin(n)`'s checked boundary (OBS-014),
   the Option/Result interconversion direction (OBS-035), and the G2 refusal
   (OBS-052). The key theorem: **decidability of type checking** — every rule is
   backed by a `Decidable` instance, so checking always terminates (this is
   §2.4's claimed consequence, mechanized).
5. **`Totality.lean` + `Evaluator.lean`** — the D-51 discipline as a decidable
   check on stage-0 call chains, the **termination soundness theorem** (every
   admitted chain terminates, via the pattern-subterm measure into inductive
   values, OBS-010, 045), the committed falsifier `f(wrap(y))` as a *proof that
   the discipline refuses it* (OBS-011), and the stage-0 evaluator as a Lean
   structural recursion over `Syntax`, with its determinism theorem (OBS-018).
   This milestone mechanizes the two honesty notes the README names.
6. **`Elaborate.lean`** — surface AST (the parser's output) to Core; the hygiene
   theorem (OBS-028), row-order preservation across elaboration (OBS-031), the
   layout modifier closure (OBS-036), special members (OBS-025).
7. **`Handlers.lean` + `Regions.lean`** — operational semantics of effect
   handlers (`fail` propagation, resumption, `yield`/`for`, OBS-034, 046, 021,
   055) and regions/borrows (OBS-017, 026). This is the largest proof milestone
   and is deliberately sequenced after the core soundness theorems.
8. **`IntLaw.lean`, `SendSync.lean`, `Gates.lean`, `Runtime.lean`** — the `Int`
   width as a parameter with `fail(Overflow)` as the checked boundary (OBS-037,
   038), `Send`/`Sync` as ordinary class checks at level `B` (OBS-039), the eight
   trust gates as decidable checks each with a proven-refusal red case
   (OBS-042, 015, 040), and §7's two interfaces as **explicit parameters with a
   committed axiom register** (OBS-041): every Lean `axiom` or `opaque` in
   `loomcore/` appears in `evidence/plan/axioms.tsv` with its spec pointer, and
   a gate refuses any axiom not registered — the spec's own "interfaces, not
   implementations" discipline, mechanized.

**Type soundness.** The central theorem of M3 is progress and preservation for
Core under the handler semantics, stated per stage: `G0` totality (no stuck
states, by OBS-045 termination) and `G1` progress/preservation modulo effect
handler dispatch. The effect system's soundness theorem: a program whose row is
empty performs no effect (OBS-032's converse), and a performed effect appears in
the row (OBS-033). These two are what make the absence of a row a *machine-checked
purity claim*, which is §6.10's own wording of the law.

## 5. The pipeline around the core

- **Parsing (V2, D-61).** Full parser *verification* is declined: a
  correctness proof for grammar v2 is a multi-quarter detour with no
  trust payoff beyond what round-trip and corpus checks give at Loom's stage.
  Instead: a generated parser (from the same EBNF text `loomlint`'s grammar rule
  already checks structurally), a committed corpus of green inputs (all 41
  fences plus the mutation corpus) and red inputs (the 19 mutations plus a
  generated negative corpus), and a **round-trip property** (parse ∘ pretty-print
  ∘ parse = id) run over the corpus. The obligation OBS-047 records this at V2
  for the new parser; the ledger entry, not silence, is the honesty mechanism.
- **Elaboration and the typechecker (V3/V2).** The typechecker *is*
  `Statics.lean`'s decidability instances, executed; extraction or `lake exe`
  gives the checking binary. Its corpus is the 41 fences plus a mutation corpus
  and the refusal corpus from `Totality.lean` and `Effects.lean`.
- **Backend (V2 now, V3 candidate later, D-64).** The first backend is
  *extracted, not verified*: code generation targeting **LLVM IR**, with the
  pinned LLVM/clang toolchain as a registered assumption and LLVM in the trust
  base at V2 — corpus-validated at the largest scale in the industry — never
  leaking past level E into the emitted image (g1's boundary). The
  image-determinism harness (three independent builds of the same source at the
  same level and target must be bit-identical, OBS-048) now also covers LLVM's
  codegen output (OBS-056), plus the atomicity runtime test (OBS-020). A verified backend (CompCert-style translation
  validation or a verified IR pass chain) is a separate milestone gated on the
  ledger showing no V3 obligation left below it — the plan refuses to promise
  it before the core theorems land, because a promise the ledger cannot gate
  is exactly the kind of claim §10 of the spec retired.
- **Runtime (parameterized).** The scheduler and allocator are *not* mechanized;
  they are `axioms.tsv` rows with §7 pointers, and the runtime test suite
  (persistence, OBS-054) is V2 harness evidence against the reference runtime.

## 6. Milestones

Each milestone exits green only when its gates are green **and** every rule it
adds has a committed red observation **and** a determinism run is byte-identical
**and** the ledger rows it discharges move to their level. The discipline of the
1.0 set (red before green, mutations, manifest, independent check) carries over
unchanged; `planlint` is its instrument here.

| ID | Milestone | Discharges | Exit gate |
|---|---|---|---|
| `M1` | Obligation ledger + `planlint` + this plan, gated (this delivery) | OBS-002, 022, 023, 024, 043, 044, 047, 051 | `planlint` 6/6 green; 6 committed mutations red, each reddening exactly its own rule; determinism byte-identical; manifest verified; independent re-check clean |
| `M2` | `Lattice.lean` + `Vocabulary.lean`: the trust lattice mechanized; the axiom register gated | OBS-001, 003–006, 016, 019, 050, 057 | `lake build` clean; Theorems 1.1 and the closure theorem stated and proved; red cases for each `Decidable`; the axiom-register gate refuses an unregistered axiom |
| `M3` | Core syntax, statics, effects: typing relation + decidability + the stage laws | OBS-012–014, 027, 029, 030, 032, 035, 041, 052 | type-checking decidability theorem; stage-0 closure theorem; refusal proofs committed |
| `M4` | Totality: D-51 mechanized | OBS-009–011, 018, 045 | termination soundness proved; the wrapper falsifier a committed red theorem; evaluator determinism proved |
| `M5` | Elaboration: surface → Core, hygiene, row order | OBS-025, 028, 031, 036, 053 | hygiene theorem; pretty-print round-trip corpus; elaboration preserves typing |
| `M6` | Executable typechecker + `Int` law + `Send`/`Sync` | OBS-037–039 | checker runs on the 41-fence corpus green and the mutation corpus red; `Int` overflow theorem with parameterized width |
| `M7` | Handlers and regions: operational semantics + soundness | OBS-017, 021, 026, 034, 046, 055 | progress/preservation for Core; handler laws; the soundness theorems of M3 extended to the full effect set |
| `M8` | Trust gates g0–g7, slot fill, initializers | OBS-015, 040, 042 | eight decidable checks, each with a committed refusal; caps/conversions bijections re-derived mechanically |
| `M9` | Backend + runtime harnesses: LLVM IR emission, image determinism, atomicity, persistence, assumptions pinned | OBS-007, 020, 048, 054, 056 | three independent builds bit-identical, covering LLVM's codegen output; atomicity red test observed; assumption set (incl. the pinned LLVM/clang toolchain) a committed, lint-pinned file |

Dependency order is total: M2 → M3 → M4 → M5 → M6 → M7 → M8 → M9, with M1 the
root. M7 may start its semantics definitions alongside M5 but its soundness
theorems require M4 and M5.

## 7. Falsification discipline (carried over, tightened)

- Every `V1`/`V2` gate ships with one committed mutation that turns it red
  (`tools/plan_mutations.py`, `evidence/plan/falsifiers.txt`), and every `V3`
  theorem ships with its falsifier stated as a *counterexample check*: the
  negation of the theorem, applied to the spec's own named falsifier, must
  reduce to a definitional failure. A theorem that cannot name its falsifier is
  not accepted, exactly as D-51 refused a discipline that could not.
- Determinism: `planlint` and every extracted checker run three times; the
  outputs hash identically into `evidence/plan/gate-determinism.txt`.
- Manifest: `sha256sum -c` over every committed evidence file and the ledger.
- Independent check: `validation/independent_check.py` gains a re-implementation
  of the ledger gate from scratch, run in the next validation pass.

## 8. The ratified decisions (CLOSED in the log since 2026-12-17)

| ID | Decision | Status |
|---|---|---|
| `D-58` | the mechanization substrate is Lean 4, in `loomcore/`, mathlib allowed | RATIFIED |
| `D-59` | validation levels `V1`/`V2`/`V3`/`DECLINED` are the only statuses a claim may carry | RATIFIED |
| `D-60` | the obligation ledger `evidence/plan/obligations.tsv` is the committed registry of every normative claim's status; `planlint` gates it | RATIFIED |
| `D-61` | the parser is corpus-validated (V2), not proof-verified; round-trip is the property | RATIFIED |
| `D-62` | the runtime interfaces are explicit parameters; every Lean axiom is registered in `evidence/plan/axioms.tsv` (OBS-057) | RATIFIED |
| `D-63` | the stage-0 evaluator of `loomcore/Evaluator.lean` is the normative evaluator the spec's D-28 consequence claims | RATIFIED |
| `D-64` | the first backend is extracted, targeting LLVM IR; LLVM sits in the trust base at V2; verified-backend work is gated on the ledger | RATIFIED |
| `D-65` | this plan's own gate set (`planlint`, 6 rules, mutations, determinism harness, manifest, independent re-check) carries the 1.0 discipline forward | RATIFIED |

These are recorded in `loom-1.0-decisions.md` as CLOSED entries D-58…D-65 with
Rationale and Rejected fields, ratified by the owner on 2026-12-17. D-64 was
amended in ratification: the target is LLVM IR (the owner's choice, over
C-via-clang and direct assembly), and LLVM's validating test-suite earns it a
place in the trust base at V2, the corpus tier — the level the D-59 vocabulary
assigns to evidence of correctness at the largest scale short of proof.

## 9. Honesty register: what will not be mechanized

- **OBS-008, Theorem 2.1's evergreen character.** §2.2 says it itself: the claim
  is an invariant maintained by evidence, not a theorem. Discharged at V2
  (OBS-048's determinism harness); a proof would be a proof about a build
  system, not about Loom.
- **OBS-049, the readability SLO.** A machine-checked readability theorem is not
  a thing; the SLO stays prose with its metric harness, recorded here so the
  ledger gate does not silently pass over §5.7.
- **The 0.1.1 draft's runtime-instance details** (scheduler policy, allocator
  strategy, TLS download mechanics): §7's own "interfaces, not implementations"
  boundary, mechanized as D-62's parameter register rather than modeled.
- **Mathlib and the Lean kernel.** The trust base of every V3 row; stated, not
  disclaimed away (D-58's honesty clause).
- **The spec's own prose quality** — `--rule presence` content checking stays
  out of scope, as the README's honesty notes already say; the ledger's coverage
  rule is the boundary: every section has a claim-level row, not a
  sentence-level one.

## 10. The plan's own gates (this delivery, M1)

`tools/planlint.py` reads this document, the decision log and the ledger; six
rules, each with a committed mutation that reddens exactly its own rule:

| Rule | Checks |
|---|---|
| `plan_anchors` | every `[D-n]` in this document resolves in the decision log; the eight ratified ids are D-58…D-65, contiguous, marked RATIFIED — a row silently de-ratified is a refused gate |
| `plan_coverage` | every spec section §1–§8 has at least one ledger row; every `DECLINED` row appears in §9 above; every non-declined row's milestone is M1…M9 |
| `plan_levels` | each row's artifact matches its level: `V3` artifacts live in `loomcore/` and end `.lean`; `V1` in `tools/` or `evidence/`; `V2` in `tests/` or `loomcore/`; `DECLINED` rows point at the honesty register |
| `plan_milestones` | the milestone table has nine rows M1…M9, each with discharges and an exit gate; every milestone named in the ledger exists in the table |
| `plan_obligations` | the ledger is well-formed: unique, contiguous ids OBS-001…; valid spec pointers, kinds, levels, milestones and artifacts |
| `plan_pointers` | every numeric spec pointer names a real heading of the spec, and both endpoints of a range do, in the same section |

Red observations: one committed mutation per rule (`tools/plan_mutations.py`),
all observed red, in `evidence/plan/falsifiers.txt`; the determinism harness
`tools/plan_determinism.py` runs the gate set and the falsifier suite three
times, from two working directories, and verifies the committed evidence
byte-for-byte (`evidence/plan/gate-determinism.txt`); the green run is in
`evidence/plan/gate-all.txt`; every committed file is hash-pinned in
`evidence/plan/manifest.txt`, and `validation/plan_independent_check.py`
re-derives every check from scratch, importing nothing from `tools/`. This
document is therefore subject to the same discipline it proposes: every gate
above was observed red before it is trusted green.

## 11. Risks, and what the plan does about them

| Risk | Mitigation |
|---|---|
| Handler/region soundness (M7) is the research-grade item; regions + borrows + effects interact | M7 is sequenced last of the proof milestones; its semantics can be split: handlers first (free, D-9's one-construct story), regions second (OBS-017/026); a §6.3-limited region model is acceptable if the ledger row records the limitation |
| Row polymorphism (OBS-046) can drag the type system toward full row typing | the theorem is stated at the spec's own strength: pass-through of the callback's row, not general row unification; anything stronger needs a new decision entry |
| Lean/`mathlib` version drift breaks `loomcore/` builds | pin the toolchain (`lean-toolchain` and `lakefile` committed); the manifest hashes the toolchain file; CI builds it |
| The extracted checker and the Lean spec diverge (two artifacts) | there is one artifact: the checker is the Lean definitions executed (D-63's point); extraction is a build step, never a fork |
| Scope creep via the ledger: every new spec sentence demands a row | the ledger's unit is the *claim*, not the sentence; the coverage rule is section-level, and the DECISION to add an obligation is the owner's, by a new decision entry |
| The plan's own gates rot as `loomcore/` lands | each milestone's exit includes moving its ledger rows to their new level and re-running `planlint`; a green M-exit with a stale ledger is a refused exit |

## 12. Summary

The strategy is one sentence with three parts: **every normative claim of Loom
1.0 gets a ledger row; every row gets a level; every level gets a gate.** The
spec's existing discipline — red before green, mutations, determinism,
manifests, independent re-checks — is not replaced but extended from documents
to definitions and proofs, and the §2.4 argument the honesty notes flag as
prose becomes, at M4, the machine-checked theorem it always claimed to be.
