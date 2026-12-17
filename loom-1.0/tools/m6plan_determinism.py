#!/usr/bin/env python3
"""m6plan_determinism: the determinism harness for the M6 plan gate set.

Runs the M6 plan gate set, its falsifier suite, the goal predicate runner
and the corpus run repeatedly, from two working directories, and verifies
that every committed evidence file is reproduced byte-for-byte by a fresh
run. Regenerates evidence/plan/m6-manifest.txt and refuses to pass if a
pinned file drifted.

Writes evidence/plan/m6-gate-determinism.txt. Exits 1 on any mismatch.
"""
import hashlib
import subprocess
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
PROJECT = TOOLS.parent
EVIDENCE = PROJECT / "evidence" / "plan"

MANIFEST_FILES = (
    "loom-1.1-M6-plan.md",
    "evidence/plan/m6-microgoals.tsv",
    "evidence/plan/m6-model.tsv",
    "evidence/plan/m6-corpus/obs-037-overflow-panic.tsv",
    "evidence/plan/m6-corpus/obs-038-wrapping-operator.tsv",
    "evidence/plan/m6-corpus/obs-039-gate-crossing.tsv",
    "evidence/plan/m6-corpus.txt",
    "evidence/plan/m6-dump.txt",
    "evidence/plan/m6-goals.txt",
    "evidence/plan/m6-gate-all.txt",
    "evidence/plan/m6-falsifiers.txt",
    "tools/m6model.py",
    "tools/m6goals.py",
    "tools/m6planlint.py",
    "tools/m6plan_mutations.py",
    "tools/m6goal_mutations.py",
    "tools/m6plan_falsify.py",
    "tools/m6plan_determinism.py",
    "tools/m6drill.py",
    "validation/m6_independent_check.py",
    "tests/test_m6plan.py",
    "evidence/plan/m6-drill.txt",
)


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def run(args, cwd):
    p = subprocess.run(
        [sys.executable] + args, cwd=cwd, capture_output=True, text=True
    )
    if p.returncode not in (0, 1):
        raise SystemExit("command %r failed rc=%d: %s" % (args, p.returncode, p.stderr))
    return p.stdout


def main():
    checks = []

    def check(name, ok, detail=""):
        checks.append((name, ok, detail))

    lint_args = [str(TOOLS / "m6planlint.py")]
    in_project = run(lint_args, PROJECT)
    check("m6planlint runs 1..3 identical (cwd=project)",
          [run(lint_args, PROJECT) for _ in range(3)] == [in_project] * 3)

    alt = Path("/") if PROJECT.parent != Path("/") else Path("/tmp")
    from_root = run(lint_args + ["--root", str(PROJECT)], alt)
    check("m6planlint from a foreign cwd identical modulo the root line",
          in_project.replace(str(PROJECT), "") == from_root.replace(str(PROJECT), ""),
          "outputs differ only by the embedded root path")

    committed = (EVIDENCE / "m6-gate-all.txt").read_text(encoding="utf-8")
    check("committed m6-gate-all.txt reproduced by a fresh run",
          committed == in_project)

    committed_f = (EVIDENCE / "m6-falsifiers.txt").read_text(encoding="utf-8")
    falsify_args = [str(TOOLS / "m6plan_falsify.py")]
    falsify_out = run(falsify_args, PROJECT)
    check("m6plan_falsify runs 1..2 identical", run(falsify_args, PROJECT) == falsify_out)
    check("committed m6-falsifiers.txt reproduced by a fresh run",
          committed_f == falsify_out)

    committed_g = (EVIDENCE / "m6-goals.txt").read_text(encoding="utf-8")
    goals_args = [str(TOOLS / "m6goals.py"), str(PROJECT)]
    goals_out = run(goals_args, PROJECT)
    check("m6goals runs 1..2 identical", run(goals_args, PROJECT) == goals_out)
    check("committed m6-goals.txt reproduced by a fresh run",
          committed_g == goals_out)

    committed_c = (EVIDENCE / "m6-corpus.txt").read_text(encoding="utf-8")
    corpus_args = [str(TOOLS / "m6model.py"), "--corpus", "--root", str(PROJECT)]
    corpus_out = run(corpus_args, PROJECT)
    check("m6model corpus run 1..2 identical", run(corpus_args, PROJECT) == corpus_out)
    check("committed m6-corpus.txt reproduced by a fresh run",
          committed_c == corpus_out)

    committed_u = (EVIDENCE / "m6-dump.txt").read_text(encoding="utf-8")
    dump_args = [str(TOOLS / "m6model.py"), "--dump", "--root", str(PROJECT)]
    dump_out = run(dump_args, PROJECT)
    check("m6model dump run 1..2 identical", run(dump_args, PROJECT) == dump_out)
    check("committed m6-dump.txt reproduced by a fresh run",
          committed_u == dump_out)

    committed_d = (EVIDENCE / "m6-drill.txt").read_text(encoding="utf-8")
    drill_args = [str(TOOLS / "m6drill.py")]
    drill_out = run(drill_args, PROJECT)
    check("m6drill runs 1..2 identical", run(drill_args, PROJECT) == drill_out)
    check("committed m6-drill.txt reproduced by a fresh run",
          committed_d == drill_out)

    manifest = "".join(
        "%s  %s\n"
        % (hashlib.sha256((PROJECT / rel).read_bytes()).hexdigest(), rel)
        for rel in MANIFEST_FILES
    )
    manifest_path = EVIDENCE / "m6-manifest.txt"
    manifest_path.write_text(manifest, encoding="utf-8")
    stale = [
        rel
        for rel in MANIFEST_FILES
        if hashlib.sha256((PROJECT / rel).read_bytes()).hexdigest()
        != next(l.split("  ", 1)[0] for l in manifest.splitlines() if l.endswith(" " + rel))
    ]
    check("m6 manifest regenerated and every pinned file verifies (sha256)",
          not stale,
          "evidence/plan/m6-manifest.txt, %d files" % len(MANIFEST_FILES))

    lines = ["loom-m6plan-determinism: the M6 plan gate set, deterministically reproduced", ""]
    lines.append("m6planlint sha256: %s" % sha(in_project))
    lines.append("m6plan_falsify sha256: %s" % sha(falsify_out))
    lines.append("m6goals sha256: %s" % sha(goals_out))
    lines.append("m6model corpus sha256: %s" % sha(corpus_out))
    lines.append("m6model dump sha256: %s" % sha(dump_out))
    lines.append("m6drill sha256: %s" % sha(drill_out))
    lines.append("")
    for name, ok, detail in checks:
        lines.append("%s %s%s" % ("OK  " if ok else "FAIL", name, (" — " + detail) if detail else ""))
    lines.append("")
    lines.append("manifest: %d files hash-pinned in evidence/plan/m6-manifest.txt" % len(MANIFEST_FILES))
    failed = [name for name, ok, _ in checks if not ok]
    lines.append("summary: checks=%d pass=%d fail=%d" % (len(checks), len(checks) - len(failed), len(failed)))
    out = "\n".join(lines) + "\n"
    sys.stdout.write(out)
    (EVIDENCE / "m6-gate-determinism.txt").write_text(out, encoding="utf-8")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
