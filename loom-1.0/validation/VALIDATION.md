# Loom 1.0 — Machine Validation Report

Independent re-validation of the validated Loom 1.0 specification, executed against the
delivered set (`loom-1.0/`) on the pristine uploads. Every committed gate, evidence file,
determinism claim and repair claim was re-run or re-derived; the cross-checks were
re-implemented from scratch (`validation/independent_check.py`), not by reusing
`tools/loomlint.py` rule logic. `tools/loomparse.py` is used only as the reference
parser, which the set itself declares the operative artifact.

## Verdict

**PASS with 5 findings** — 3 minor tool/evidence defects, 2 claim gaps. Nothing
undermines the core validation. **All five findings are repaired in this revision,
per decision D-57** (see Resolution below); the verdict on the repaired set is a
clean PASS, re-verified by 31/31 independent checks.

## Reproduced exactly

- `python3 tools/loomlint.py` — **16/16 rules green**, exit 0; byte-matches
  `evidence/gate-all.txt` modulo the embedded root-path line.
- `python3 tools/loomlint.py --root baseline ...` — red on **exactly the 7 claimed
  rules** (effects, grammar, keywords, oneword, sections, status, conversions),
  exit 1; matches `evidence/gate-baseline.txt`.
- `python3 tools/falsify.py` — **19/19 committed mutations RED-observed**;
  matches `evidence/falsifiers.txt`.
- `python3 -m unittest discover -s tests` — **26/26 tests pass**.
- `build_spec.py` / `build_syntax.py` — rebuilds **byte-identical** (29 + 16 edits);
  `sha256sum -c evidence/manifest.txt` — all 10 files OK.
- Determinism — 3 lint runs sha256 `e0cc924b…`, identical to each other and to the
  committed hash in `evidence/gate-determinism.txt`.
- Grammar gate — **41/41 loom fences parse**; reconstructed runner output matches
  `evidence/gate-parse.txt` modulo 0- vs 1-based fence numbering (see F3).

## Independently re-derived

- 36 keywords: sorted, unique, equal to the parser's copy, all exercised in fences.
- §6.10 table is exactly the nine effects; every fence row effect is in it (row
  variables such as `! e` are legal per §6.10's row polymorphism).
- EBNF: 92 productions, no duplicates, all nonterminal references defined, the 7
  declaration productions present; the baseline defines `field` twice (the claimed
  defect — confirmed), the validated grammar once.
- Decision log: 57 entries D-0–D-56; all 47 cited anchors resolve; 49 CLOSED /
  8 OPEN; every entry carries a Rejected alternative.
- Unique subsection numbering; §1–§8 markers valid against the five-marker legend.
- Touchpoint table: 44 rows; every shell cap registered; exactly 4 safety escapes.
- E10's `make_adder{n : Int}` stage-0 value-parameter repair present; 14 examples;
  §7 [RATIFIED]; `typeclass` retired (one occurrence, its retirement sentence).
- `conversions.tsv`'s `spec 2.9` pointer is correct — the renumbering moved only
  2.10/2.11; §2.9 (views/borrows) kept its number and hosts `hash::struct`.

## Findings

- **F1 (tool, minor).** `rule_conversions` (tools/loomlint.py:414) does not skip the
  TSV header, so it counts `conversion→owner` as a pseudo-conversion: it reports
  "10 registered conversions" when 9 are registered, and a shell cell
  `cap=conversion` would pass the registry check. The gate's substantive checks
  (shell caps, safety escapes) are unaffected.
- **F2 (spec, minor but real).** `loom-1.0-syntax.md:159` — `def_body := "{" block "}" |`
  ends in a dangling alternation with no second alternative. No committed tool
  detects it (`parse_ebnf` does not flag a trailing `|`).
- **F3 (evidence hygiene).** `evidence/gate-tests.txt` is 0 bytes although the README
  lists it as raw gate output; `evidence/gate-parse.txt` has no committed generator
  (`loomparse.py` ships no CLI). The parse report was reconstructed and matches, so
  the data is genuine, but the reproduction path is not committed.
- **F4 (unsupported claim).** Spec §10 asserts all ten draft open questions are
  "adjudicated" and deferred ones appear in `evidence/closure.md` — but `closure.md`
  is absent from the delivery, and draft open questions 1 (string/char), 2 (module
  system / cyclic imports), 7 (error-message UX) and 8 (stdlib shape) have no
  adjudicating decision entries or spec sections. The honesty notes disclaim
  presence-checking, but §10's own closure claim is falsifiable and unsupported for
  these four.
- **F5 (reconciliation gaps, low).** D-1–D-12 do not map word-for-word onto the 0.1.1
  draft's §9 log: validated D-1 restates the draft's §1 goals, while draft decision 1
  (Domain: clean break, no interop) has no restated entry (its FFI conflict is only
  partially ledgered in D-34, OPEN); validated D-11 (identifier positions) does not
  restate draft decision 11 (surface syntax — that content lives in D-0's dialect
  table instead). The log's header honestly flags these as restatements with the
  draft as authority, so this is a documented caveat rather than a hidden defect.

## Reproduction

```sh
cd loom-1.0
python3 tools/loomlint.py                 # 16/16 green
python3 tools/loomlint.py --root baseline --decisions loom-1.0-decisions.md  # 7 red
python3 tools/falsify.py                  # 19/19 red
python3 -m unittest discover -s tests    # 26/26 pass
python3 tools/build_spec.py && python3 tools/build_syntax.py  # byte-identical
python3 validation/independent_check.py   # re-derived cross-checks (this report)
```

Raw re-run outputs live in `validation/rerun/`.

## Resolution (D-57)

All five findings are repaired, recorded as decision D-57, and re-verified:

- **F1** — `rule_conversions` now skips the registry header; the gate reports
  "9 registered conversions", and `cap=conversion` no longer passes.
- **F2** — `build_syntax.py`'s grammar v2 emits `def_body := "{" block "}"` with the
  dangling alternative removed; rebuild is byte-identical, 92 productions unchanged.
- **F3** — `loomparse.py --gate` is the committed generator of
  `evidence/gate-parse.txt` (its output matches the file byte-for-byte), and
  `evidence/gate-tests.txt` carries the committed suite summary. The grammar-gate
  hashes in `evidence/gate-determinism.txt` now equal the committed file's own hash
  (the previous committed grammar sha did not match the committed file).
- **F4** — spec §10 (built via the new committed edit E29 in `build_spec.py`) states
  that five of the ten draft open questions are adjudicated and five are deferred;
  `evidence/closure.md` is committed with the five deferrals and their D-44-style
  release gates.
- **F5** — decision D-57 records the reconciliation with the 0.1.1 draft's §9 log
  (D-1 carries the draft's §1 goals with the draft's §9.1 domain decision carried by
  D-34's charge and the C ABI rows; D-11 carries the operator law with the draft's
  §9.11 surface syntax carried by D-0's dialect table), and the README's
  reconciliation note is updated.

After the repairs: lint 16/16 green with corrected counts (48 anchors, 58 entries /
50 CLOSED / 8 OPEN, 9 registered conversions); baseline still red on exactly the
7 defect-class rules; 19/19 mutations red; 26/26 tests pass; both builds
byte-identical; three lint runs and two grammar-gate runs byte-identical
(`evidence/gate-determinism.txt`); `sha256sum -c evidence/manifest.txt` all OK.
