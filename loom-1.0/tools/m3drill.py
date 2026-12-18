#!/usr/bin/env python3
"""m3drill: the red-to-green protocol, rehearsed end to end.

The M3 plan's central mechanism — the register's live state column, the
protocol a goal must obey to turn green, and the gate's refusal of every
deviation — is not exercised by the committed mutations alone: they only
tamper one cell at a time. This drill builds, on copied roots and a
synthetic loomcore/ (a Runtime.lean declaring the two registered
interface parameters, which turns MG-012's predicate green without a Lean
toolchain, because its office is the axiom register and the interface
shape), the full transition M3's implementation will actually perform,
and observes the gate accept it — then builds each protocol deviation
and observes the gate refuse it.

Nine drills: d01 proves a correctly executed flip is accepted green by
all six rules; d02..d09 prove the gate refuses a green without its
falsifier, a green still carrying goal-red, a red with a premature
falsifier, a red without its TDD red, a green without its goal-green
claim, a stale goal-evidence file, a silent green (register green, live
red), and a tampered goal-evidence file (the non-vacuity witness of the
reproduction checks).

Writes evidence/plan/m3-drill.txt. Exits 1 if any drill disagrees with
its expectation. Deterministic: fixed detail strings, sorted output.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
EVIDENCE = PROJECT / "evidence" / "plan"
GOALS = "evidence/plan/m3-microgoals.tsv"
MUT3 = "tools/m3plan_mutations.py"
GMUT = "tools/m3goal_mutations.py"

GMUT_REWOUND = '''#!/usr/bin/env python3
"""m3goal_mutations: rehearsal copy, rewound to the plan-as-delivered
state: only the mirror tier's goal is green, so only its falsifier is
committed."""
from m3plan_mutations import MODEL

GOAL_MUTATIONS = [
    (
        "m3-mg-014-model-cell",
        "MG-014",
        "corrupt the committed model's interconversion direction to an implicit result-to-option coercion",
        MODEL,
        lambda t: t.replace("conv\timplicit-coercion\tnone", "conv\timplicit-coercion\tresult-to-option", 1),
    ),
]
'''

LAKEFILE_M2 = '''name = "loomcore"
version = "1.1.0"
description = "the mechanized trust lattice and vocabulary of Loom 1.1 (M2)"

# The lattice and the vocabulary of M2 need no mathlib (D-58 allows it;
# the M2 plan pins its absence for this milestone).
defaultTargets = ["Loom"]

[[lean_lib]]
name = "Loom"
globs = ["Loom", "Lattice", "Vocabulary", "Red", "Falsifiers"]
'''

LOOM_M2 = '''/- Loom 1.1 M2: the trust lattice and the vocabulary, mechanized.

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
'''

FALSIFIER_ENTRY = '''    (
        "m3-mg-012-unregistered-axiom",
        "MG-012",
        "add an unregistered axiom to the synthetic loomcore/Runtime.lean",
        "loomcore",
        lambda t: t + "\\naxiom loom_evil_interface : Nat\\n",
    ),
'''
DOCS_KEY = '    "loomcore": "loomcore/Runtime.lean",\n'


def run(root, args):
    p = subprocess.run(
        [sys.executable] + args, cwd=str(root), capture_output=True, text=True, timeout=600
    )
    return p.returncode, p.stdout


def copy_root(dst):
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(
        PROJECT, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".lake")
    )
    return dst


def rewind(root):
    """Restore a copy to the plan-as-delivered state: M3's seven loomcore/
    files removed, the M2 scaffold files restored, the register red
    except the mirror tier, the goal-falsifier module holding the MG-014
    entry alone, both manifests regenerated for the rewound tree, and
    the evidence regenerated to match."""
    lc = root / "loomcore"
    for name in ("Syntax.lean", "Effects.lean", "Statics.lean", "Runtime.lean",
                 "DumpM3.lean", "RedM3.lean", "FalsifiersM3.lean"):
        p = lc / name
        if p.exists():
            p.unlink()
    (lc / "lakefile.toml").write_text(LAKEFILE_M2, encoding="utf-8")
    (lc / "Loom.lean").write_text(LOOM_M2, encoding="utf-8")
    path = root / GOALS
    out = []
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines()):
        cols = line.split("\t")
        if i and len(cols) == 8 and cols[0] != "MG-014" and cols[6] == "green":
            red = [x for x in cols[1].split() if not x.startswith("mutation-goal:")]
            red.append("goal-red:%s" % cols[0])
            cols[1] = " ".join(red)
            green = [
                x for x in cols[2].split() if not x.startswith("evidence:loomcore/")
            ]
            cols[2] = " ".join(green)
            cols[6] = "red"
            line = "\t".join(cols)
        elif i and len(cols) == 8 and cols[0] == "MG-014":
            green = [
                x for x in cols[2].split() if not x.startswith("evidence:loomcore/")
            ]
            cols[2] = " ".join(green)
            line = "\t".join(cols)
        out.append(line)
    path.write_text("\n".join(out) + "\n", encoding="utf-8")
    (root / GMUT).write_text(GMUT_REWOUND, encoding="utf-8")
    _regen_manifest(root, "evidence/plan/m2-manifest.txt", "tools/m2plan_determinism.py")
    _regen_manifest(root, "evidence/plan/m3-manifest.txt", "tools/m3plan_determinism.py")
    run(root, ["tools/m3plan_falsify.py"])
    run(root, ["tools/m3goals.py", str(root)])
    return root


def make_loomcore(root):
    """Overlay the synthetic files on loomcore/: since M2 landed the
    real loomcore/ is present in every rehearsal copy, so the drill
    overwrites the files MG-012's predicate reads instead of creating
    the directory from scratch."""
    lc = root / "loomcore"
    lc.mkdir(exist_ok=True)
    (lc / "Loom.lean").write_text(
        "def loom_seed : Nat := 0\n", encoding="utf-8"
    )
    (lc / "Runtime.lean").write_text(
        "axiom runtime_scheduler_interface : Nat\n"
        "axiom runtime_allocator_interface : Nat\n",
        encoding="utf-8",
    )
    return root


def flip_register(root, keep_goal_red=False, drop_goal_green=False):
    path = root / GOALS
    lines = path.read_text(encoding="utf-8").splitlines()
    out = []
    for line in lines:
        cols = line.split("\t")
        if len(cols) == 8 and cols[0] == "MG-012":
            red = [x for x in cols[1].split() if keep_goal_red or x != "goal-red:MG-012"]
            green = [x for x in cols[2].split() if not drop_goal_green or x != "goal-green:MG-012"]
            cols[1] = " ".join(red)
            cols[2] = " ".join(green)
            cols[6] = "green"
            out.append("\t".join(cols))
        else:
            out.append(line)
    path.write_text("\n".join(out) + "\n", encoding="utf-8")
    return root


def unflip_register(root, drop_goal_red=False):
    """Leave MG-012 red, optionally stripping its goal-red locator."""
    path = root / GOALS
    lines = path.read_text(encoding="utf-8").splitlines()
    out = []
    for line in lines:
        cols = line.split("\t")
        if len(cols) == 8 and cols[0] == "MG-012" and drop_goal_red:
            cols[1] = " ".join(x for x in cols[1].split() if x != "goal-red:MG-012")
            out.append("\t".join(cols))
        else:
            out.append(line)
    path.write_text("\n".join(out) + "\n", encoding="utf-8")
    return root


def add_goal_falsifier(root):
    path = root / GMUT
    path.write_text(
        path.read_text(encoding="utf-8").replace(
            "]\n", FALSIFIER_ENTRY + "]\n", 1
        ),
        encoding="utf-8",
    )
    path = root / MUT3
    path.write_text(
        path.read_text(encoding="utf-8").replace(
            "DOCS = {\n", "DOCS = {\n" + DOCS_KEY, 1
        ),
        encoding="utf-8",
    )
    return root


def regen(root, falsify=False, goals=False, corpus=False):
    """The order is load-bearing: the goal evidence regenerates before the
    falsifier suite runs, because m3_ordering reads the committed goal
    evidence against the flipped register, and a mid-transition root whose
    goal evidence is stale would redden the suite's locality observation
    through no fault of any mutation."""
    if corpus:
        run(root, ["tools/m3model.py", "--corpus", "--root", str(root)])
    if goals:
        run(root, ["tools/m3goals.py", str(root)])
    if falsify:
        run(root, ["tools/m3plan_falsify.py"])
    _regen_manifest(root, "evidence/plan/m3-manifest.txt", "tools/m3plan_determinism.py")
    return root


def _regen_manifest(root, manifest_rel, module_rel):
    """Regenerate a manifest on a rehearsal root from its own generator
    module: the witness verifies every pinned hash live, so the drill
    must rehearse the manifest regeneration the real transition performs
    whenever a pinned file changes (the determinism harness's office on
    the gated set)."""
    import hashlib
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "det_%s" % abs(hash(str(root))), root / module_rel
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    manifest = "".join(
        "%s  %s\n"
        % (hashlib.sha256((root / rel).read_bytes()).hexdigest(), rel)
        for rel in mod.MANIFEST_FILES
        if (root / rel).exists()
    )
    (root / manifest_rel).write_text(manifest, encoding="utf-8")
    return root


def lint_verdicts(root):
    sys.path.insert(0, str(root / "tools"))
    for mod in [m for m in list(sys.modules) if m.startswith("m3")]:
        del sys.modules[mod]
    import m3planlint

    results = m3planlint.run_rules(root)
    return sorted(r["rule"] for r in results if r["verdict"] == "fail")


def tamper_goal_evidence(root):
    path = root / "evidence/plan/m3-goals.txt"
    text = path.read_text(encoding="utf-8")
    path.write_text(
        text.replace("detail=loomcore/", "detail=loomcore_x/", 1), encoding="utf-8"
    )
    return root


DRILLS = [
    (
        "d01-correct-flip",
        "loomcore, protocol flip, falsifier, evidence regenerated",
        "accept",
        lambda r: regen(
            add_goal_falsifier(flip_register(make_loomcore(rewind(r)))),
            falsify=True, goals=True, corpus=True,
        ),
    ),
    (
        "d02-green-without-falsifier",
        "the flip without its committed goal falsifier",
        "refuse",
        lambda r: regen(
            flip_register(make_loomcore(rewind(r))), falsify=True, goals=True, corpus=True
        ),
    ),
    (
        "d03-green-keeping-goal-red",
        "the flip leaving the goal-red locator in the red cell",
        "refuse",
        lambda r: regen(
            add_goal_falsifier(flip_register(make_loomcore(rewind(r)), keep_goal_red=True)),
            falsify=True, goals=True, corpus=True,
        ),
    ),
    (
        "d04-red-with-premature-falsifier",
        "a red row that already carries a goal falsifier",
        "refuse",
        lambda r: regen(
            add_goal_falsifier(make_loomcore(rewind(r))), falsify=True, goals=True, corpus=True
        ),
    ),
    (
        "d05-red-without-goal-red",
        "a red row stripped of its goal-red locator",
        "refuse",
        lambda r: regen(
            unflip_register(rewind(r), drop_goal_red=True), goals=True
        ),
    ),
    (
        "d06-green-without-goal-green",
        "the flip dropping the goal-green claim from the green cell",
        "refuse",
        lambda r: regen(
            add_goal_falsifier(
                flip_register(make_loomcore(rewind(r)), drop_goal_green=True)
            ),
            falsify=True, goals=True, corpus=True,
        ),
    ),
    (
        "d07-stale-goal-evidence",
        "the flip with the goal evidence not regenerated",
        "refuse",
        lambda r: regen(
            add_goal_falsifier(flip_register(make_loomcore(rewind(r)))),
            falsify=True, corpus=True,
        ),
    ),
    (
        "d08-silent-green",
        "the register flipped green with no loomcore to back it",
        "refuse",
        lambda r: regen(
            add_goal_falsifier(flip_register(rewind(r))), falsify=True, goals=True
        ),
    ),
    (
        "d09-tampered-goal-evidence",
        "a correct flip with the committed goal evidence tampered after regeneration",
        "refuse",
        lambda r: tamper_goal_evidence(
            regen(
                add_goal_falsifier(flip_register(make_loomcore(rewind(r)))),
                falsify=True, goals=True, corpus=True,
            )
        ),
    ),
]


def main():
    lines = [
        "loom-m3-drill: the red-to-green protocol, rehearsed end to end on a synthetic loomcore",
        "",
    ]
    passed = 0
    failed = []
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        for i, (did, desc, expect, setup) in enumerate(DRILLS):
            root = copy_root(tmp / did)
            setup(root)
            reds = lint_verdicts(root)
            if expect == "accept":
                ok = reds == []
                detail = "the protocol, correctly executed, is accepted green by all six rules"
            else:
                ok = "m3_witness" in reds
                detail = "the deviation is refused by the gate"
            if ok:
                passed += 1
                lines.append(
                    "drill=%s result=%s red_rules=%s detail=%s"
                    % (did, "PASS" if expect == "accept" else "RED-EXPECTED",
                       (",".join(reds) if reds else "0"), detail)
                )
            else:
                failed.append(did)
                lines.append(
                    "drill=%s result=UNEXPECTED red_rules=%s detail=%s (expected %s)"
                    % (did, ",".join(reds) if reds else "0", desc,
                       "green acceptance" if expect == "accept" else "a witness refusal")
                )
    lines.append("")
    lines.append("summary: drills=%d pass=%d fail=%d" % (len(DRILLS), passed, len(failed)))
    out = "\n".join(lines) + "\n"
    sys.stdout.write(out)
    (EVIDENCE / "m3-drill.txt").write_text(out, encoding="utf-8")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
