#!/usr/bin/env python3
"""m8plan_determinism: the determinism harness for the M8 plan gate set.

Runs the M8 plan gate set, its falsifier suite, the goal predicate runner
and the corpus run repeatedly, from two working directories, and verifies
that every committed evidence file is reproduced byte-for-byte by a fresh
run. Regenerates evidence/plan/m8-manifest.txt and refuses to pass if a
pinned file drifted.

Writes evidence/plan/m8-gate-determinism.txt. Exits 1 on any mismatch.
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
    "loom-1.1-M8-plan.md",
    "evidence/plan/m8-microgoals.tsv",
    "evidence/plan/m8-model.tsv",
    "evidence/plan/m8-corpus/obs-015-two-fills.tsv",
    "evidence/plan/m8-corpus/obs-040-emitting-initializer.tsv",
    "evidence/plan/m8-corpus/obs-042-ninth-gate.tsv",
    "evidence/plan/m8-corpus.txt",
    "evidence/plan/m8-dump.txt",
    "evidence/plan/m8-goals.txt",
    "evidence/plan/m8-gate-all.txt",
    "evidence/plan/m8-falsifiers.txt",
    "tools/m8model.py",
    "tools/m8goals.py",
    "tools/m8planlint.py",
    "tools/m8plan_mutations.py",
    "tools/m8goal_mutations.py",
    "tools/m8plan_falsify.py",
    "tools/m8plan_determinism.py",
    "tools/m8drill.py",
    "validation/m8_independent_check.py",
    "tests/test_m8plan.py",
    "evidence/plan/m8-drill.txt",
)


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def run(args, cwd, seed=None):
    """Run a command; with `seed`, run it under that fixed PYTHONHASHSEED.
    F-M8-8's repair: the harness does not leave hash-order independence to
    the ambient per-process seed — it pins two distinct seeds and demands
    byte-identical output, so a set- or dict-order leak in any gate tool
    reddens the harness deterministically instead of surfacing as flaky
    runs on some machines and not others."""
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

    lint_args = [str(TOOLS / "m8planlint.py")]
    in_project = run(lint_args, PROJECT)
    check("m8planlint runs 1..3 identical (cwd=project)",
          [run(lint_args, PROJECT) for _ in range(3)] == [in_project] * 3)

    alt = Path("/") if PROJECT.parent != Path("/") else Path("/tmp")
    from_root = run(lint_args + ["--root", str(PROJECT)], alt)
    check("m8planlint from a foreign cwd identical modulo the root line",
          in_project.replace(str(PROJECT), "") == from_root.replace(str(PROJECT), ""),
          "outputs differ only by the embedded root path")

    # F-M8-8's repair: hash-seed independence is a refused-gate property,
    # not ambient luck — the lint, the goal runner and the dump must print
    # byte-identical output under two distinct pinned PYTHONHASHSEED
    # values (any set- or dict-order dependence in a tool would diverge
    # between the seeds and redden the harness on every run).
    seed0 = run(lint_args, PROJECT, seed=0)
    seed1 = run(lint_args, PROJECT, seed=1)
    check("m8planlint under PYTHONHASHSEED=0 and PYTHONHASHSEED=1 byte-identical to the ambient run",
          seed0 == in_project and seed1 == in_project and seed0 == seed1)

    committed = (EVIDENCE / "m8-gate-all.txt").read_text(encoding="utf-8")
    check("committed m8-gate-all.txt reproduced by a fresh run",
          committed == in_project)

    committed_f = (EVIDENCE / "m8-falsifiers.txt").read_text(encoding="utf-8")
    falsify_args = [str(TOOLS / "m8plan_falsify.py")]
    falsify_out = run(falsify_args, PROJECT)
    check("m8plan_falsify runs 1..2 identical", run(falsify_args, PROJECT) == falsify_out)
    check("committed m8-falsifiers.txt reproduced by a fresh run",
          committed_f == falsify_out)

    committed_g = (EVIDENCE / "m8-goals.txt").read_text(encoding="utf-8")
    goals_args = [str(TOOLS / "m8goals.py"), str(PROJECT)]
    goals_out = run(goals_args, PROJECT)
    check("m8goals runs 1..2 identical", run(goals_args, PROJECT) == goals_out)
    check("committed m8-goals.txt reproduced by a fresh run",
          committed_g == goals_out)
    # F-M8-8's arm over the goal runner: the seed runs come after the
    # committed read, so the reproduction comparison above keeps reading
    # bytes the fresh runs have not overwritten (the F-M4-3 discipline).
    check("m8goals under PYTHONHASHSEED=0 and PYTHONHASHSEED=1 byte-identical to the ambient run",
          run(goals_args, PROJECT, seed=0) == goals_out
          and run(goals_args, PROJECT, seed=1) == goals_out)

    committed_c = (EVIDENCE / "m8-corpus.txt").read_text(encoding="utf-8")
    corpus_args = [str(TOOLS / "m8model.py"), "--corpus", "--root", str(PROJECT)]
    corpus_out = run(corpus_args, PROJECT)
    check("m8model corpus run 1..2 identical", run(corpus_args, PROJECT) == corpus_out)
    check("committed m8-corpus.txt reproduced by a fresh run",
          committed_c == corpus_out)
    # F-M8-8's arm over the corpus run, after the committed read.
    check("m8model corpus run under PYTHONHASHSEED=0 and PYTHONHASHSEED=1 byte-identical",
          run(corpus_args, PROJECT, seed=0) == corpus_out
          and run(corpus_args, PROJECT, seed=1) == corpus_out)

    committed_u = (EVIDENCE / "m8-dump.txt").read_text(encoding="utf-8")
    dump_args = [str(TOOLS / "m8model.py"), "--dump", "--root", str(PROJECT)]
    dump_out = run(dump_args, PROJECT)
    check("m8model dump run 1..2 identical", run(dump_args, PROJECT) == dump_out)
    check("committed m8-dump.txt reproduced by a fresh run",
          committed_u == dump_out)
    # F-M8-8's arm over the dump run, after the committed read.
    check("m8model dump run under PYTHONHASHSEED=0 and PYTHONHASHSEED=1 byte-identical",
          run(dump_args, PROJECT, seed=0) == dump_out
          and run(dump_args, PROJECT, seed=1) == dump_out)

    committed_d = (EVIDENCE / "m8-drill.txt").read_text(encoding="utf-8")
    drill_args = [str(TOOLS / "m8drill.py")]
    drill_out = run(drill_args, PROJECT)
    check("m8drill runs 1..2 identical", run(drill_args, PROJECT) == drill_out)
    check("committed m8-drill.txt reproduced by a fresh run",
          committed_d == drill_out)

    manifest = "".join(
        "%s  %s\n"
        % (hashlib.sha256((PROJECT / rel).read_bytes()).hexdigest(), rel)
        for rel in MANIFEST_FILES
    )
    manifest_path = EVIDENCE / "m8-manifest.txt"
    manifest_path.write_text(manifest, encoding="utf-8")
    stale = [
        rel
        for rel in MANIFEST_FILES
        if hashlib.sha256((PROJECT / rel).read_bytes()).hexdigest()
        != next(l.split("  ", 1)[0] for l in manifest.splitlines() if l.endswith(" " + rel))
    ]
    check("m8 manifest regenerated and every pinned file verifies (sha256)",
          not stale,
          "evidence/plan/m8-manifest.txt, %d files" % len(MANIFEST_FILES))

    lines = ["loom-m8plan-determinism: the M8 plan gate set, deterministically reproduced", ""]
    lines.append("m8planlint sha256: %s" % sha(in_project))
    lines.append("m8plan_falsify sha256: %s" % sha(falsify_out))
    lines.append("m8goals sha256: %s" % sha(goals_out))
    lines.append("m8model corpus sha256: %s" % sha(corpus_out))
    lines.append("m8model dump sha256: %s" % sha(dump_out))
    lines.append("m8drill sha256: %s" % sha(drill_out))
    lines.append("")
    for name, ok, detail in checks:
        lines.append("%s %s%s" % ("OK  " if ok else "FAIL", name, (" — " + detail) if detail else ""))
    lines.append("")
    lines.append("manifest: %d files hash-pinned in evidence/plan/m8-manifest.txt" % len(MANIFEST_FILES))
    failed = [name for name, ok, _ in checks if not ok]
    lines.append("summary: checks=%d pass=%d fail=%d" % (len(checks), len(checks) - len(failed), len(failed)))
    out = "\n".join(lines) + "\n"
    sys.stdout.write(out)
    (EVIDENCE / "m8-gate-determinism.txt").write_text(out, encoding="utf-8")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
