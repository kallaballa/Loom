#!/usr/bin/env python3
"""m2drill: the red-to-green protocol, rehearsed end to end.

The M2 plan's central mechanism — the register's live state column, the
protocol a goal must obey to turn green, and the gate's refusal of every
deviation — is not exercised by the committed mutations alone: they only
tamper one cell at a time. This drill builds, on copied roots and a
synthetic loomcore/ (a Lean file with no axioms, so MG-013's predicate
turns green without a Lean toolchain), the full transition M2's
implementation actually performed, and observes the gate accept it —
then builds each protocol deviation and observes the gate refuse it.

Because M2 is now implemented, the committed tree is green, so each
drill first rewinds its copy to the plan-as-delivered state — loomcore/
removed, the register restored to red (every row but MG-011 carrying its
`goal-red`), the goal-falsifier module restored to the MG-011 entry
alone, the exit manifest restored to its pre-loomcore entry set, and the
goal and falsifier evidence regenerated — and only then performs the
transition or its deviation.

Nine drills: d01 proves a correctly executed flip is accepted green by
all six rules; d02..d09 prove the gate refuses a green without its
falsifier, a green still carrying goal-red, a red with a premature
falsifier, a red without its TDD red, a green without its goal-green
claim, a stale goal-evidence file, a silent green (register green, live
red), and a tampered goal-evidence file (the non-vacuity witness of the
reproduction checks).

Writes evidence/plan/m2-drill.txt. Exits 1 if any drill disagrees with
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
GOALS = "evidence/plan/m2-microgoals.tsv"
MUT2 = "tools/m2plan_mutations.py"
GMUT = "tools/m2goal_mutations.py"

FALSIFIER_ENTRY = '''    (
        "m2-mg-013-unregistered-axiom",
        "MG-013",
        "add an unregistered axiom to the synthetic loomcore/Loom.lean",
        "loomcore",
        lambda t: t + "\\naxiom loom_evil_interface : Nat\\n",
    ),
'''
DOCS_KEY = '    "loomcore": "loomcore/Loom.lean",\n'

GMUT_REWOUND = '''#!/usr/bin/env python3
"""m2goal_mutations: rehearsal copy, rewound to the plan-as-delivered
state: only the mirror tier's goal is green, so only its falsifier is
committed."""
from m2plan_mutations import MODEL

GOAL_MUTATIONS = [
    (
        "m2-mg-011-model-count",
        "MG-011",
        "corrupt the committed model's vocab cluster count to 7",
        MODEL,
        lambda t: t.replace("vocab\\tcluster count\\t6", "vocab\\tcluster count\\t7", 1),
    ),
]
'''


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


def make_loomcore(root):
    lc = root / "loomcore"
    lc.mkdir()
    (lc / "Loom.lean").write_text(
        "def loom_seed : Nat := 0\\n", encoding="utf-8"
    )
    return root


def rewind(root):
    """Restore a copy to the plan-as-delivered state: loomcore/ absent,
    the register red except the mirror tier, the goal-falsifier module
    holding the MG-011 entry alone, the exit manifest holding its
    pre-loomcore entry set, and the evidence regenerated to match."""
    lc = root / "loomcore"
    if lc.exists():
        shutil.rmtree(lc)
    path = root / GOALS
    out = []
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines()):
        cols = line.split("\t")
        if i and len(cols) == 8 and cols[0] != "MG-011" and cols[6] == "green":
            red = [x for x in cols[1].split() if not x.startswith("mutation-goal:")]
            red.append("goal-red:%s" % cols[0])
            cols[1] = " ".join(red)
            green = [
                x for x in cols[2].split() if not x.startswith("evidence:loomcore/")
            ]
            cols[2] = " ".join(green)
            cols[6] = "red"
            line = "\t".join(cols)
        out.append(line)
    path.write_text("\n".join(out) + "\n", encoding="utf-8")
    (root / GMUT).write_text(GMUT_REWOUND, encoding="utf-8")
    manifest = root / "evidence" / "plan" / "m2-manifest.txt"
    kept = [
        l
        for l in manifest.read_text(encoding="utf-8").splitlines()
        if not l.split("  ", 1)[1].startswith("loomcore/")
    ]
    manifest.write_text("\n".join(kept) + "\n", encoding="utf-8")
    run(root, ["tools/m2plan_falsify.py"])
    run(root, ["tools/m2goals.py", str(root)])
    return root


def flip_register(root, keep_goal_red=False, drop_goal_green=False):
    path = root / GOALS
    lines = path.read_text(encoding="utf-8").splitlines()
    out = []
    for line in lines:
        cols = line.split("\t")
        if len(cols) == 8 and cols[0] == "MG-013":
            red = [x for x in cols[1].split() if keep_goal_red or x != "goal-red:MG-013"]
            green = [x for x in cols[2].split() if not drop_goal_green or x != "goal-green:MG-013"]
            cols[1] = " ".join(red)
            cols[2] = " ".join(green)
            cols[6] = "green"
            out.append("\t".join(cols))
        else:
            out.append(line)
    path.write_text("\n".join(out) + "\n", encoding="utf-8")
    return root


def unflip_register(root, drop_goal_red=False):
    """Leave MG-013 red, optionally stripping its goal-red locator."""
    path = root / GOALS
    lines = path.read_text(encoding="utf-8").splitlines()
    out = []
    for line in lines:
        cols = line.split("\t")
        if len(cols) == 8 and cols[0] == "MG-013" and drop_goal_red:
            cols[1] = " ".join(x for x in cols[1].split() if x != "goal-red:MG-013")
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
    path = root / MUT2
    path.write_text(
        path.read_text(encoding="utf-8").replace(
            "DOCS = {\n", "DOCS = {\n" + DOCS_KEY, 1
        ),
        encoding="utf-8",
    )
    return root


def regen(root, falsify=False, goals=False, corpus=False):
    if corpus:
        run(root, ["tools/m2model.py", "--corpus", "--root", str(root)])
    if falsify:
        run(root, ["tools/m2plan_falsify.py"])
    if goals:
        run(root, ["tools/m2goals.py", str(root)])
    return root


def lint_verdicts(root):
    sys.path.insert(0, str(root / "tools"))
    for mod in [m for m in list(sys.modules) if m.startswith("m2")]:
        del sys.modules[mod]
    import m2planlint

    results = m2planlint.run_rules(root)
    return sorted(r["rule"] for r in results if r["verdict"] == "fail")


def tamper_goal_evidence(root):
    path = root / "evidence" / "plan" / "m2-goals.txt"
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
            add_goal_falsifier(rewind(r)), falsify=True, goals=True, corpus=True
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
        "loom-m2-drill: the red-to-green protocol, rehearsed end to end on a synthetic loomcore",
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
                ok = "m2_witness" in reds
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
    (EVIDENCE / "m2-drill.txt").write_text(out, encoding="utf-8")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
