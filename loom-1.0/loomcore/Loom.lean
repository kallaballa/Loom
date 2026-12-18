/- Loom 1.1 M2: the trust lattice and the vocabulary, mechanized.

The normative artifact of OBS-001, 003, 004, 005, 006, 016, 019 and 050
is this package: `Lattice.lean` carries the lattice of spec sections
1.2-1.8, `Vocabulary.lean` carries the registries of sections 2.8 and
2.11, `Red.lean` holds one committed red case per corpus input, and
`Falsifiers.lean` elaborates the negations of the two theorems at the
spec's own named falsifiers. `Dump.lean` prints the canonical rendering
the committed mirror model must reproduce byte-for-byte. -/
import Lattice
import Vocabulary
import Red
import Falsifiers
