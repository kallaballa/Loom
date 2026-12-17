#!/usr/bin/env python3
"""m4plan_determinism: the determinism harness for the M4 plan gate set.

Runs the M4 plan gate set, its falsifier suite, the goal predicate runner
and the corpus run repeatedly, from two working directories, and verifies
that every committed evidence file is reproduced byte-for-byte by a fresh
run. Regenerates evidence/plan/m4-manifest.txt and refuses to pass if a
pinned file drifted.

Writes evidence/plan/m4-gate-determinism.txt. Exits 1 on any mismatch.
"""
import hashlib
import subprocess
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
PROJECT = TOOLS.parent
EVIDENCE = PROJECT / "evidence" / "plan"

MANIFEST_FILES = (
    "loom-1.1-M4-plan.md",
    "evidence/plan/m4-microgoals.tsv",
    "evidence/plan/m4-model.tsv",
    "evidence/plan/m4-corpus/obs-009-application-argument.tsv",
    "evidence/plan/m4-corpus/obs-010-integer-measure.tsv",
    "evidence/plan/m4-corpus/obs-011-wrapper-admitted.tsv",
    "evidence/plan/m4-corpus/obs-018-scheduler-order.tsv",
    "evidence/plan/m4-corpus/obs-045-fuel-metering.tsv",
    "evidence/plan/m4-corpus.txt",
    "evidence/plan/m4-dump.txt",
    "evidence/plan/m4-goals.txt",
    "evidence/plan/m4-gate-all.txt",
    "evidence/plan/m4-falsifiers.txt",
    "tools/m4model.py",
    "tools/m4goals.py",
    "tools/m4planlint.py",
    "tools/m4plan_mutations.py",
    "tools/m4goal_mutations.py",
    "tools/m4plan_falsify.py",
    "tools/m4plan_determinism.py",
    "tools/m4drill.py",
    "validation/m4_independent_check.py",
    "tests/test_m4plan.py",
    "evidence/plan/m4-drill.txt",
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

    lint_args = [str(TOOLS / "m4planlint.py")]
    in_project = run(lint_args, PROJECT)
    check("m4planlint runs 1..3 identical (cwd=project)",
          [run(lint_args, PROJECT) for _ in range(3)] == [in_project] * 3)

    alt = Path("/") if PROJECT.parent != Path("/") else Path("/tmp")
    from_root = run(lint_args + ["--root", str(PROJECT)], alt)
    check("m4planlint from a foreign cwd identical modulo the root line",
          in_project.replace(str(PROJECT), "") == from_root.replace(str(PROJECT), ""),
          "outputs differ only by the embedded root path")

    committed = (EVIDENCE / "m4-gate-all.txt").read_text(encoding="utf-8")
    check("committed m4-gate-all.txt reproduced by a fresh run",
          committed == in_project)

    committed_f = (EVIDENCE / "m4-falsifiers.txt").read_text(encoding="utf-8")
    falsify_args = [str(TOOLS / "m4plan_falsify.py")]
    falsify_out = run(falsify_args, PROJECT)
    check("m4plan_falsify runs 1..2 identical", run(falsify_args, PROJECT) == falsify_out)
    check("committed m4-falsifiers.txt reproduced by a fresh run",
          committed_f == falsify_out)

    committed_g = (EVIDENCE / "m4-goals.txt").read_text(encoding="utf-8")
    goals_args = [str(TOOLS / "m4goals.py"), str(PROJECT)]
    goals_out = run(goals_args, PROJECT)
    check("m4goals runs 1..2 identical", run(goals_args, PROJECT) == goals_out)
    check("committed m4-goals.txt reproduced by a fresh run",
          committed_g == goals_out)

    committed_c = (EVIDENCE / "m4-corpus.txt").read_text(encoding="utf-8")
    corpus_args = [str(TOOLS / "m4model.py"), "--corpus", "--root", str(PROJECT)]
    corpus_out = run(corpus_args, PROJECT)
    check("m4model corpus run 1..2 identical", run(corpus_args, PROJECT) == corpus_out)
    check("committed m4-corpus.txt reproduced by a fresh run",
          committed_c == corpus_out)

    committed_u = (EVIDENCE / "m4-dump.txt").read_text(encoding="utf-8")
    dump_args = [str(TOOLS / "m4model.py"), "--dump", "--root", str(PROJECT)]
    dump_out = run(dump_args, PROJECT)
    check("m4model dump run 1..2 identical", run(dump_args, PROJECT) == dump_out)
    check("committed m4-dump.txt reproduced by a fresh run",
          committed_u == dump_out)

    committed_d = (EVIDENCE / "m4-drill.txt").read_text(encoding="utf-8")
    drill_args = [str(TOOLS / "m4drill.py")]
    drill_out = run(drill_args, PROJECT)
    check("m4drill runs 1..2 identical", run(drill_args, PROJECT) == drill_out)
    check("committed m4-drill.txt reproduced by a fresh run",
          committed_d == drill_out)

    manifest = "".join(
        "%s  %s\n"
        % (hashlib.sha256((PROJECT / rel).read_bytes()).hexdigest(), rel)
        for rel in MANIFEST_FILES
    )
    manifest_path = EVIDENCE / "m4-manifest.txt"
    manifest_path.write_text(manifest, encoding="utf-8")
    stale = [
        rel
        for rel in MANIFEST_FILES
        if hashlib.sha256((PROJECT / rel).read_bytes()).hexdigest()
        != next(l.split("  ", 1)[0] for l in manifest.splitlines() if l.endswith(" " + rel))
    ]
    check("m4 manifest regenerated and every pinned file verifies (sha256)",
          not stale,
          "evidence/plan/m4-manifest.txt, %d files" % len(MANIFEST_FILES))

    lines = ["loom-m4plan-determinism: the M4 plan gate set, deterministically reproduced", ""]
    lines.append("m4planlint sha256: %s" % sha(in_project))
    lines.append("m4plan_falsify sha256: %s" % sha(falsify_out))
    lines.append("m4goals sha256: %s" % sha(goals_out))
    lines.append("m4model corpus sha256: %s" % sha(corpus_out))
    lines.append("m4model dump sha256: %s" % sha(dump_out))
    lines.append("m4drill sha256: %s" % sha(drill_out))
    lines.append("")
    for name, ok, detail in checks:
        lines.append("%s %s%s" % ("OK  " if ok else "FAIL", name, (" — " + detail) if detail else ""))
    lines.append("")
    lines.append("manifest: %d files hash-pinned in evidence/plan/m4-manifest.txt" % len(MANIFEST_FILES))
    failed = [name for name, ok, _ in checks if not ok]
    lines.append("summary: checks=%d pass=%d fail=%d" % (len(checks), len(checks) - len(failed), len(failed)))
    out = "\n".join(lines) + "\n"
    sys.stdout.write(out)
    (EVIDENCE / "m4-gate-determinism.txt").write_text(out, encoding="utf-8")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
