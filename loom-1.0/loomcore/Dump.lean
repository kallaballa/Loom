/- Loom 1.1 M2 — the canonical rendering of the committed mirror model
(`evidence/plan/m2-model.tsv`). This file prints the rendering from the
Lean definitions themselves; `tools/m2model.py --dump` prints it from
the committed model, and the two outputs must agree byte-for-byte (the
round-trip discipline of D-61, applied to definitions). Not part of the
built library: it is the round-trip oracle, run by
`lake env lean Dump.lean`. -/
import Lattice
import Vocabulary

open Loom.Lattice Loom.Vocabulary

def stageName' : Stage → String
  | .G0 => "G0" | .G1 => "G1"

def familyName' : Family → String
  | .D => "D" | .U => "U"

def tierName' : Tier → String
  | .T0 => "T0" | .T1 => "T1" | .T2 => "T2" | .T3 => "T3" | .T4 => "T4"
  | .T5 => "T5" | .T6 => "T6" | .T7 => "T7" | .T8 => "T8"

def gateName' : Gate → String
  | .g0 => "g0" | .g1 => "g1" | .g2 => "g2" | .g3 => "g3" | .g4 => "g4"
  | .g5 => "g5" | .g6 => "g6" | .g7 => "g7"

def joined : List String → String := String.intercalate " "

def yesNo : Bool → String
  | true => "yes" | false => "no"

def dumpLines : List String :=
  ["stages: " ++ joined (stages.map stageName'),
   "levels: " ++ joined (levels.map levelName)] ++
  levels.bind (fun l =>
    stages.map (fun s =>
      "truth: " ++ levelName l ++ " " ++ stageName' s ++ " " ++ yesNo (T l s))) ++
  ["refclasses: " ++ joined (refclasses.map refclassName),
   "epochs: " ++ joined (epochs.map epochName),
   "strengths: " ++ joined (strengths.map (fun s =>
     match s with
     | .strong => "strong" | .checked => "checked" | .trustedHost => "trusted-host")),
   "dichotomy: " ++ joined (families.map familyName')] ++
  levels.map (fun l => "content: " ++ levelName l ++ " " ++ joined ((contentOf l).map contentName)) ++
  tiers.map (fun t =>
    "tier: " ++ tierName' t ++ " " ++
    (match strengthOf t with
     | .strong => "strong" | .checked => "checked" | .trustedHost => "trusted-host") ++ " " ++
    stageName' (stageOfTier t) ++ " " ++
    (match gatesOf t with
     | [] => "-"
     | gs => joined (gs.map gateName'))) ++
  ["vocab: atom-reflex " ++ joined (atomReflexWords.map wordName),
   "vocab: image " ++ epochName imageEpoch]

def dumpText : String := String.intercalate "\n" dumpLines ++ "\n"

#eval IO.print dumpText
