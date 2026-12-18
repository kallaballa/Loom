/- Loom 1.1 M3 — the canonical rendering of the committed mirror model
(`evidence/plan/m3-model.tsv`). This file prints the rendering from
the M3 definitions themselves; `tools/m3model.py --dump` prints it
from the committed model, and the two outputs must agree
byte-for-byte (the round-trip discipline of D-61, applied to
definitions). Not part of the built library: it is the round-trip
oracle, run by `lake env lean DumpM3.lean`. -/

import Lattice
import Effects
import Syntax
import Statics
import Runtime

open Loom.Lattice Loom.Effects Loom.Syntax Loom.Statics Loom.Runtime

def stageName' : Stage → String
  | .G0 => "G0" | .G1 => "G1"

def joined : List String → String := String.intercalate " "

def dumpLines : List String :=
  ["effects: " ++ joined effectNames] ++
  effects.map (fun e =>
    "effect: " ++ effectName e ++ " " ++
    "stage " ++ joined ((stagesOf e).map stageName') ++ " " ++
    "arity " ++ toString (arityOf e) ++ " " ++
    "legal " ++ legalityName (legalityOf e) ++ " " ++
    "row " ++ rowForm e) ++
  ["stage0: " ++ joined stage0EffectNames,
   "let: " ++ joined Loom.Effects.letRow,
   "dependence: " ++ joined dependenceRuleNames,
   "fin: boundary " ++ joined checkedBoundaryNames ++ " literal stage-0" ++
     " bound fixed-by-use-type",
   "ident: Name declared Infix elaborates disjoint yes declaration none",
   "purity: no-row pure enforcement checked omitted refused",
   "runtime: " ++ joined runtimeInterfaceNames ++ " param 1 returns 1 row no" ++
     " stage0 no",
   "conv: free to_result named ok implicit none",
   "g2: no",
   "stage2: no",
   "core: staged-families row ordered List Effect"]

def dumpText : String := String.intercalate "\n" dumpLines ++ "\n"

#eval IO.print dumpText
