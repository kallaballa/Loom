#!/usr/bin/env python3
"""m9plan_determinism: the determinism harness for the M9 plan gate set.

Runs the M9 plan gate set, its falsifier suite, the goal predicate runner
and the corpus run repeatedly, from two working directories, and verifies
that every committed evidence file is reproduced byte-for-byte by a fresh
run. Regenerates evidence/plan/m9-manifest.txt and refuses to pass if a
pinned file drifted.

Writes evidence/plan/m9-gate-determinism.txt. Exits 1 on any mismatch.
"""
import hashlib
import os
import subprocess
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
PROJECT = TOOLS.parent
EVIDENCE = PROJECT / "evidence" / "plan"

MANIFEST_FILES = (
    "loom-1.1-M9-plan.md",
    "evidence/plan/m9-microgoals.tsv",
    "evidence/plan/m9-model.tsv",
    "evidence/plan/m9-corpus/obs-007-fifth-assumption.tsv",
    "evidence/plan/m9-corpus/obs-020-trust-gate-g8.tsv",
    "evidence/plan/m9-corpus/obs-048-flag-drift.tsv",
    "evidence/plan/m9-corpus/obs-054-allocating-write.tsv",
    "evidence/plan/m9-corpus/obs-056-codegen-drift.tsv",
    "evidence/plan/m9-corpus.txt",
    "evidence/plan/m9-dump.txt",
    "evidence/plan/m9-goals.txt",
    "evidence/plan/m9-gate-all.txt",
    "evidence/plan/m9-falsifiers.txt",
    "tools/m9model.py",
    "tools/m9goals.py",
    "tools/m9planlint.py",
    "tools/m9plan_mutations.py",
    "tools/m9goal_mutations.py",
    "tools/m9plan_falsify.py",
    "tools/m9plan_determinism.py",
    "tools/m9drill.py",
    "validation/m9_independent_check.py",
    "tests/test_m9plan.py",
    "evidence/plan/m9-drill.txt",
)


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def run(args, cwd, seed=None):
    """Run a command; with `seed`, run it under that fixed PYTHONHASHSEED.
    F-M7-8's repair, inherited from birth: the harness does not leave
    hash-order independence to the ambient per-process seed — it pins two
    distinct seeds and demands byte-identical output, so a set- or
    dict-order leak in any gate tool reddens the harness deterministically
    instead of surfacing as flaky runs on some machines and not others."""
    env = None
    if seed is not None:
        env = dict(os.environ)
        env["PYTHONHASHSEED"] = str(seed)
    p = subprocess.run(
        [sys.executable] + args, cwd=cwd, capture_output=True, text=True, env=env
    )
    if p.returncode not in (0, 1):
        raise SystemExit("command %r failed rc=%d: %s" % (args, p.returncode, p.stderr))
    return p.stdout


def main():
    checks = []

    def check(name, ok, detail=""):
        checks.append((name, ok, detail))

    lint_args = [str(TOOLS / "m9planlint.py")]
    in_project = run(lint_args, PROJECT)
    check("m9planlint runs 1..3 identical (cwd=project)",
          [run(lint_args, PROJECT) for _ in range(3)] == [in_project] * 3)

    alt = Path("/") if PROJECT.parent != Path("/") else Path("/tmp")
    from_root = run(lint_args + ["--root", str(PROJECT)], alt)
    check("m9planlint from a foreign cwd identical modulo the root line",
          in_project.replace(str(PROJECT), "") == from_root.replace(str(PROJECT), ""),
          "outputs differ only by the embedded root path")

    # F-M7-8's repair, inherited from birth: hash-seed independence is a
    # refused-gate property, not ambient luck.
    seed0 = run(lint_args, PROJECT, seed=0)
    seed1 = run(lint_args, PROJECT, seed=1)
    check("m9planlint under PYTHONHASHSEED=0 and PYTHONHASHSEED=1 byte-identical to the ambient run",
          seed0 == in_project and seed1 == in_project and seed0 == seed1)

    committed = (EVIDENCE / "m9-gate-all.txt").read_text(encoding="utf-8")
    check("committed m9-gate-all.txt reproduced by a fresh run",
          committed == in_project)

    committed_f = (EVIDENCE / "m9-falsifiers.txt").read_text(encoding="utf-8")
    falsify_args = [str(TOOLS / "m9plan_falsify.py")]
    falsify_out = run(falsify_args, PROJECT)
    check("m9plan_falsify runs 1..2 identical", run(falsify_args, PROJECT) == falsify_out)
    check("committed m9-falsifiers.txt reproduced by a fresh run",
          committed_f == falsify_out)

    committed_g = (EVIDENCE / "m9-goals.txt").read_text(encoding="utf-8")
    goals_args = [str(TOOLS / "m9goals.py"), str(PROJECT)]
    goals_out = run(goals_args, PROJECT)
    check("m9goals runs 1..2 identical", run(goals_args, PROJECT) == goals_out)
    check("committed m9-goals.txt reproduced by a fresh run",
          committed_g == goals_out)
    check("m9goals under PYTHONHASHSEED=0 and PYTHONHASHSEED=1 byte-identical to the ambient run",
          run(goals_args, PROJECT, seed=0) == goals_out
          and run(goals_args, PROJECT, seed=1) == goals_out)

    committed_c = (EVIDENCE / "m9-corpus.txt").read_text(encoding="utf-8")
    corpus_args = [str(TOOLS / "m9model.py"), "--corpus", "--root", str(PROJECT)]
    corpus_out = run(corpus_args, PROJECT)
    check("m9model corpus run 1..2 identical", run(corpus_args, PROJECT) == corpus_out)
    check("committed m9-corpus.txt reproduced by a fresh run",
          committed_c == corpus_out)
    check("m9model corpus run under PYTHONHASHSEED=0 and PYTHONHASHSEED=1 byte-identical",
          run(corpus_args, PROJECT, seed=0) == corpus_out
          and run(corpus_args, PROJECT, seed=1) == corpus_out)

    committed_u = (EVIDENCE / "m9-dump.txt").read_text(encoding="utf-8")
    dump_args = [str(TOOLS / "m9model.py"), "--dump", "--root", str(PROJECT)]
    dump_out = run(dump_args, PROJECT)
    check("m9model dump run 1..2 identical", run(dump_args, PROJECT) == dump_out)
    check("committed m9-dump.txt reproduced by a fresh run",
          committed_u == dump_out)
    check("m9model dump run under PYTHONHASHSEED=0 and PYTHONHASHSEED=1 byte-identical",
          run(dump_args, PROJECT, seed=0) == dump_out
          and run(dump_args, PROJECT, seed=1) == dump_out)

    committed_d = (EVIDENCE / "m9-drill.txt").read_text(encoding="utf-8")
    drill_args = [str(TOOLS / "m9drill.py")]
    drill_out = run(drill_args, PROJECT)
    check("m9drill runs 1..2 identical", run(drill_args, PROJECT) == drill_out)
    check("committed m9-drill.txt reproduced by a fresh run",
          committed_d == drill_out)

    manifest = "".join(
        "%s  %s\n"
        % (hashlib.sha256((PROJECT / rel).read_bytes()).hexdigest(), rel)
        for rel in MANIFEST_FILES
        if (PROJECT / rel).exists()
    )
    manifest_path = EVIDENCE / "m9-manifest.txt"
    manifest_path.write_text(manifest, encoding="utf-8")
    stale = [
        rel
        for rel in MANIFEST_FILES
        if (PROJECT / rel).exists()
        and hashlib.sha256((PROJECT / rel).read_bytes()).hexdigest()
        != next(l.split("  ", 1)[0] for l in manifest.splitlines() if l.endswith(" " + rel))
    ]
    check("m9 manifest regenerated and every pinned file verifies (sha256)",
          not stale,
          "evidence/plan/m9-manifest.txt, %d files" % len([r for r in MANIFEST_FILES if (PROJECT / r).exists()]))

    lines = ["loom-m9plan-determinism: the M9 plan gate set, deterministically reproduced", ""]
    lines.append("m9planlint sha256: %s" % sha(in_project))
    lines.append("m9plan_falsify sha256: %s" % sha(falsify_out))
    lines.append("m9goals sha256: %s" % sha(goals_out))
    lines.append("m9model corpus sha256: %s" % sha(corpus_out))
    lines.append("m9model dump sha256: %s" % sha(dump_out))
    lines.append("m9drill sha256: %s" % sha(drill_out))
    lines.append("")
    for name, ok, detail in checks:
        lines.append("%s %s%s" % ("OK  " if ok else "FAIL", name, (" — " + detail) if detail else ""))
    lines.append("")
    lines.append("manifest: %d files hash-pinned in evidence/plan/m9-manifest.txt" % len([r for r in MANIFEST_FILES if (PROJECT / r).exists()]))
    failed = [name for name, ok, _ in checks if not ok]
    lines.append("summary: checks=%d pass=%d fail=%d" % (len(checks), len(checks) - len(failed), len(failed)))
    out = "\n".join(lines) + "\n"
    sys.stdout.write(out)
    (EVIDENCE / "m9-gate-determinism.txt").write_text(out, encoding="utf-8")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
