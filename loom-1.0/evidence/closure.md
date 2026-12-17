# Loom 1.0 — Question Closure Registry

The deferred questions of the source document's open-question list, each with the release
gate D-44 requires [D-44] [D-57]. A question that is deferred rather than decided appears
here; an absent implementation is not a defect, and an unstated absence is [D-44]. The
adjudicated questions are closed in the specification itself (§10); this file carries only
the deferrals.

| # | question (source document §10) | release gate | falsifier |
|---|---|---|---|
| 1 | string and char story (owned vs borrowed, Unicode scalar vs byte) | release gate: one string story is stated normatively with its capability path `[D-44]` | falsifier: two string stories turn the gate red `[D-44]` |
| 2 | module system (cyclic imports allowed or rejected; visibility beyond `pub`) | release gate: one module-resolution law is stated, and cyclic imports are either rejected or justified by a decision `[D-44]` | falsifier: an unstated cyclic-import policy turns the gate red `[D-44]` |
| 4 | FFI primacy (the draft's clean-break goal against the C ABI surface) | release gate: D-34's ledger line lands with M4.3 `[D-34]` | falsifier: M4.3 landing without the ledger line turns the gate red `[D-34]` |
| 7 | error message design (the debugger-in-the-compiler workflow) | release gate: the error-message requirement is stated normatively `[D-44]` | falsifier: an unstated error-message requirement turns the gate red `[D-44]` |
| 8 | standard library shape (minimal core vs ecosystem) | release gate: the minimal core is enumerated `[D-44]` | falsifier: an unenumerated core turns the gate red `[D-44]` |
