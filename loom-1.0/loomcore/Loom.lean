/- Loom 1.1 M2: the trust lattice and the vocabulary, mechanized.

The normative artifact of OBS-001, 003, 004, 005, 006, 016, 019 and 050
is this package: `Lattice.lean` carries the lattice of spec sections
1.2-1.8, `Vocabulary.lean` carries the registries of sections 2.8 and
2.11, `Red.lean` holds one committed red case per corpus input, and
`Falsifiers.lean` elaborates the negations of the two theorems at the
spec's own named falsifiers. `Dump.lean` prints the canonical rendering
the committed mirror model must reproduce byte-for-byte.

The M3 core: `Syntax.lean` carries the staged term families with the
effect row as an ordered list, `Effects.lean` carries the nine effects
of spec 6.10 and the purity-by-omission laws, `Statics.lean` carries
the typing relation with its decidability and the statics laws,
`Runtime.lean` declares the two registered interface parameters of
section 7, `RedM3.lean` holds one committed red case per M3 corpus
input, and `FalsifiersM3.lean` elaborates the negations of the eight
M3 theorems at the spec's own named falsifiers. `DumpM3.lean` prints
the M3 canonical rendering. -/
import Lattice
import Vocabulary
import Red
import Falsifiers
import Syntax
import Effects
import Statics
import Runtime
import RedM3
import FalsifiersM3
