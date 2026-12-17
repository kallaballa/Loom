#!/usr/bin/env python3
"""m5drill: the red-to-green protocol, rehearsed end to end.

The M5 plan's central mechanism — the register's live state column, the
protocol a goal must obey to turn green, and the gate's refusal of every
deviation — is not exercised by the committed mutations alone: they only
tamper one cell at a time. This drill builds, on copied roots and a
synthetic loomcore/ (an Elaborate.lean and a Layout.lean that satisfy
MG-006's artifact-office predicate without a Lean toolchain, because that
predicate's office is artifact presence, the axiom register and the
F-M5-1 artifact pin, all Python-checkable), the full transition M5's
implementation will actually perform, and observes the gate accept it —
then builds each protocol deviation and observes the gate refuse it.

ten drills: d01 proves a correctly executed flip is accepted green by
all six rules; d02..d09 prove the gate refuses a green without its
falsifier, a green still carrying goal-red, a red with a premature
falsifier, a red without its TDD red, a green without its goal-green
claim, a stale goal-evidence file, a silent green (register green, live
red), and a tampered goal-evidence file; d10 proves the gate refuses a
tampered corpus-evidence file on a root whose manifest was regenerated,
where the live hash check cannot mask the vacancy; d11 proves the gate
refuses a manifest with one entry removed, the standing witness of the
manifest-set re-derivation (F-M5-4's arm): the witness re-derives the
manifest's file set against the pinned closure, so a shrunk pin can no
longer pass silently under the harness's regeneration.

Writes evidence/plan/m5-drill.txt. Exits 1 if any drill disagrees with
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
GOALS = "evidence/plan/m5-microgoals.tsv"
MUT5 = "tools/m5plan_mutations.py"
GMUT = "tools/m5goal_mutations.py"

FALSIFIER_ENTRY = '''    (
        "m5-mg-006-unregistered-axiom",
        "MG-006",
        "add an unregistered axiom to the synthetic loomcore/Elaborate.lean",
        "loomcore",
        lambda t: t + "\\naxiom loom_evil_interface : Nat\\n",
    ),
'''
DOCS_KEY = '    "loomcore": "loomcore/Elaborate.lean",\n'


def run(root, args):
    p = subprocess.run(
        [sys.executable] + args, cwd=str(root), capture_output=True, text=True, timeout=600
    )
    return p.returncode, p.stdout


def copy_root(dst):
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(PROJECT, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    return dst


def make_loomcore(root):
    lc = root / "loomcore"
    lc.mkdir()
    (lc / "Loom.lean").write_text(
        "def loom_seed : Nat := 0\n", encoding="utf-8"
    )
    (lc / "Elaborate.lean").write_text(
        "def loomElaborateDecidable : Nat := 0\n", encoding="utf-8"
    )
    (lc / "Layout.lean").write_text(
        "def loomLayoutDecidable : Nat := 0\n", encoding="utf-8"
    )
    return root


def flip_register(root, keep_goal_red=False, drop_goal_green=False):
    """The full protocol flip: the state turns green, the TDD red
    (goal-red:) is replaced by the goal's committed falsifier locator
    (mutation-goal:), exactly as the register's delivered-green rows carry
    theirs, and the goal-green claim lands in the green cell."""
    path = root / GOALS
    lines = path.read_text(encoding="utf-8").splitlines()
    out = []
    for line in lines:
        cols = line.split("\t")
        if len(cols) == 8 and cols[0] == "MG-006":
            red = [x for x in cols[1].split() if keep_goal_red or x != "goal-red:MG-006"]
            if not keep_goal_red:
                red.append("mutation-goal:m5-mg-006-unregistered-axiom")
            green = [x for x in cols[2].split() if not drop_goal_green or x != "goal-green:MG-006"]
            cols[1] = " ".join(red)
            cols[2] = " ".join(green)
            cols[6] = "green"
            out.append("\t".join(cols))
        else:
            out.append(line)
    path.write_text("\n".join(out) + "\n", encoding="utf-8")
    return root


def unflip_register(root, drop_goal_red=False):
    """Leave MG-006 red, optionally stripping its goal-red locator."""
    path = root / GOALS
    lines = path.read_text(encoding="utf-8").splitlines()
    out = []
    for line in lines:
        cols = line.split("\t")
        if len(cols) == 8 and cols[0] == "MG-006" and drop_goal_red:
            cols[1] = " ".join(x for x in cols[1].split() if x != "goal-red:MG-006")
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
    path = root / MUT5
    path.write_text(
        path.read_text(encoding="utf-8").replace(
            "DOCS = {\n", "DOCS = {\n" + DOCS_KEY, 1
        ),
        encoding="utf-8",
    )
    return root


def regen(root, falsify=False, goals=False, corpus=False):
    """The order is load-bearing: the goal evidence regenerates before the
    falsifier suite runs, because m5_ordering reads the committed goal
    evidence against the flipped register, and a mid-transition root whose
    goal evidence is stale would redden the suite's locality observation
    through no fault of any mutation."""
    if corpus:
        run(root, ["tools/m5model.py", "--corpus", "--root", str(root)])
    if goals:
        run(root, ["tools/m5goals.py", str(root)])
    if falsify:
        # The suite runs twice: the first run commits the flipped goal's
        # RED-OBSERVED line, which the second run's mutated sub-roots must
        # read (m5_ordering is state-blind and demands it), exactly as the
        # real transition regenerates the record before the gate reads it.
        run(root, ["tools/m5plan_falsify.py"])
        run(root, ["tools/m5plan_falsify.py"])
    _regen_manifest(root)
    return root


def _regen_manifest(root):
    """Regenerate the m5 manifest on a rehearsal root: the witness verifies
    every pinned hash live, so the drill must rehearse the manifest
    regeneration the real transition performs whenever a pinned file
    changes (the determinism harness's office on the gated set)."""
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "m5det_%s" % abs(hash(str(root))), root / "tools/m5plan_determinism.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    import hashlib

    manifest = "".join(
        "%s  %s\n"
        % (hashlib.sha256((root / rel).read_bytes()).hexdigest(), rel)
        for rel in mod.MANIFEST_FILES
        if (root / rel).exists()
    )
    (root / "evidence/plan/m5-manifest.txt").write_text(manifest, encoding="utf-8")
    return root


def lint_verdicts(root):
    sys.path.insert(0, str(root / "tools"))
    for mod in [m for m in list(sys.modules) if m.startswith("m5")]:
        del sys.modules[mod]
    import m5planlint

    results = m5planlint.run_rules(root)
    return sorted(r["rule"] for r in results if r["verdict"] == "fail")


def tamper_corpus_evidence(root):
    path = root / "evidence" / "plan" / "m5-corpus.txt"
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace("law=", "lex=", 1), encoding="utf-8")
    return root


def shrink_manifest(root):
    """F-M5-4's standing arm: remove one entry from the regenerated
    manifest of a correctly flipped root — the witness must re-derive the
    manifest's file set and refuse the shrunk pin."""
    path = root / "evidence" / "plan" / "m5-manifest.txt"
    lines = path.read_text(encoding="utf-8").splitlines()
    path.write_text(
        "\n".join(l for l in lines if not l.endswith(" tools/m5drill.py")) + "\n",
        encoding="utf-8",
    )
    return root


def tamper_goal_evidence(root):
    path = root / "evidence/plan/m5-goals.txt"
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
            add_goal_falsifier(flip_register(make_loomcore(r))),
            falsify=True, goals=True, corpus=True,
        ),
    ),
    (
        "d02-green-without-falsifier",
        "the flip without its committed goal falsifier",
        "refuse",
        lambda r: regen(
            flip_register(make_loomcore(r)), falsify=True, goals=True, corpus=True
        ),
    ),
    (
        "d03-green-keeping-goal-red",
        "the flip leaving the goal-red locator in the red cell",
        "refuse",
        lambda r: regen(
            add_goal_falsifier(flip_register(make_loomcore(r), keep_goal_red=True)),
            falsify=True, goals=True, corpus=True,
        ),
    ),
    (
        "d04-red-with-premature-falsifier",
        "a red row that already carries a goal falsifier",
        "refuse",
        lambda r: regen(
            add_goal_falsifier(make_loomcore(r)), falsify=True, goals=True, corpus=True
        ),
    ),
    (
        "d05-red-without-goal-red",
        "a red row stripped of its goal-red locator",
        "refuse",
        lambda r: regen(
            unflip_register(r, drop_goal_red=True), goals=True
        ),
    ),
    (
        "d06-green-without-goal-green",
        "the flip dropping the goal-green claim from the green cell",
        "refuse",
        lambda r: regen(
            add_goal_falsifier(
                flip_register(make_loomcore(r), drop_goal_green=True)
            ),
            falsify=True, goals=True, corpus=True,
        ),
    ),
    (
        "d07-stale-goal-evidence",
        "the flip with the goal evidence not regenerated",
        "refuse",
        lambda r: regen(
            add_goal_falsifier(flip_register(make_loomcore(r))),
            falsify=True, corpus=True,
        ),
    ),
    (
        "d08-silent-green",
        "the register flipped green with no loomcore to back it",
        "refuse",
        lambda r: regen(
            add_goal_falsifier(flip_register(r)), falsify=True, goals=True
        ),
    ),
    (
        "d09-tampered-goal-evidence",
        "a correct flip with the committed goal evidence tampered after regeneration",
        "refuse",
        lambda r: tamper_goal_evidence(
            regen(
                add_goal_falsifier(flip_register(make_loomcore(r))),
                falsify=True, goals=True, corpus=True,
            )
        ),
    ),
    (
        "d10-tampered-corpus-evidence",
        "a correct flip with the committed corpus evidence tampered after regeneration",
        "refuse",
        lambda r: tamper_corpus_evidence(
            regen(
                add_goal_falsifier(flip_register(make_loomcore(r))),
                falsify=True, goals=True, corpus=True,
            )
        ),
    ),
    (
        "d11-shrunk-manifest",
        "a correct flip with one entry removed from the regenerated manifest",
        "refuse",
        lambda r: shrink_manifest(
            regen(
                add_goal_falsifier(flip_register(make_loomcore(r))),
                falsify=True, goals=True, corpus=True,
            )
        ),
    ),
]


def main():
    lines = [
        "loom-m5-drill: the red-to-green protocol, rehearsed end to end on a synthetic loomcore",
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
                ok = "m5_witness" in reds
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
    (EVIDENCE / "m5-drill.txt").write_text(out, encoding="utf-8")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
