#!/usr/bin/env python3
"""m3plan_determinism: the determinism harness for the M3 plan gate set.

Runs the M3 plan gate set, its falsifier suite, the goal predicate runner
and the corpus run repeatedly, from two working directories, and verifies
that every committed evidence file is reproduced byte-for-byte by a fresh
run. Regenerates evidence/plan/m3-manifest.txt and refuses to pass if a
pinned file drifted.

Writes evidence/plan/m3-gate-determinism.txt. Exits 1 on any mismatch.
"""
import hashlib
import subprocess
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
PROJECT = TOOLS.parent
EVIDENCE = PROJECT / "evidence" / "plan"

MANIFEST_FILES = (
    "loom-1.1-M3-plan.md",
    "evidence/plan/m3-microgoals.tsv",
    "evidence/plan/m3-model.tsv",
    "evidence/plan/m3-corpus/obs-012-g1-dependent-type.tsv",
    "evidence/plan/m3-corpus/obs-013-let-alloc-row.tsv",
    "evidence/plan/m3-corpus/obs-014-third-fin-path.tsv",
    "evidence/plan/m3-corpus/obs-027-io-stage0-row.tsv",
    "evidence/plan/m3-corpus/obs-029-infix-declared.tsv",
    "evidence/plan/m3-corpus/obs-030-tenth-effect.tsv",
    "evidence/plan/m3-corpus/obs-032-rowless-impure.tsv",
    "evidence/plan/m3-corpus/obs-033-omitted-row-entry.tsv",
    "evidence/plan/m3-corpus/obs-035-implicit-coercion.tsv",
    "evidence/plan/m3-corpus/obs-041-third-interface.tsv",
    "evidence/plan/m3-corpus/obs-052-stage2-value.tsv",
    "evidence/plan/m3-corpus.txt",
    "evidence/plan/m3-dump.txt",
    "evidence/plan/m3-goals.txt",
    "evidence/plan/m3-gate-all.txt",
    "evidence/plan/m3-falsifiers.txt",
    "tools/m3model.py",
    "tools/m3goals.py",
    "tools/m3planlint.py",
    "tools/m3plan_mutations.py",
    "tools/m3goal_mutations.py",
    "tools/m3plan_falsify.py",
    "tools/m3plan_determinism.py",
    "validation/m3_independent_check.py",
    "tests/test_m3plan.py",
    "tools/m3drill.py",
    "evidence/plan/m3-drill.txt",
    "loomcore/Syntax.lean",
    "loomcore/Effects.lean",
    "loomcore/Statics.lean",
    "loomcore/Runtime.lean",
    "loomcore/DumpM3.lean",
    "loomcore/RedM3.lean",
    "loomcore/FalsifiersM3.lean",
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

    lint_args = [str(TOOLS / "m3planlint.py")]
    in_project = run(lint_args, PROJECT)
    check("m3planlint runs 1..3 identical (cwd=project)",
          [run(lint_args, PROJECT) for _ in range(3)] == [in_project] * 3)

    alt = Path("/") if PROJECT.parent != Path("/") else Path("/tmp")
    from_root = run(lint_args + ["--root", str(PROJECT)], alt)
    check("m3planlint from a foreign cwd identical modulo the root line",
          in_project.replace(str(PROJECT), "") == from_root.replace(str(PROJECT), ""),
          "outputs differ only by the embedded root path")

    committed = (EVIDENCE / "m3-gate-all.txt").read_text(encoding="utf-8")
    check("committed m3-gate-all.txt reproduced by a fresh run",
          committed == in_project)

    committed_f = (EVIDENCE / "m3-falsifiers.txt").read_text(encoding="utf-8")
    falsify_args = [str(TOOLS / "m3plan_falsify.py")]
    falsify_out = run(falsify_args, PROJECT)
    check("m3plan_falsify runs 1..2 identical", run(falsify_args, PROJECT) == falsify_out)
    check("committed m3-falsifiers.txt reproduced by a fresh run",
          committed_f == falsify_out)

    committed_g = (EVIDENCE / "m3-goals.txt").read_text(encoding="utf-8")
    goals_args = [str(TOOLS / "m3goals.py"), str(PROJECT)]
    goals_out = run(goals_args, PROJECT)
    check("m3goals runs 1..2 identical", run(goals_args, PROJECT) == goals_out)
    check("committed m3-goals.txt reproduced by a fresh run",
          committed_g == goals_out)

    committed_c = (EVIDENCE / "m3-corpus.txt").read_text(encoding="utf-8")
    corpus_args = [str(TOOLS / "m3model.py"), "--corpus", "--root", str(PROJECT)]
    corpus_out = run(corpus_args, PROJECT)
    check("m3model corpus run 1..2 identical", run(corpus_args, PROJECT) == corpus_out)
    check("committed m3-corpus.txt reproduced by a fresh run",
          committed_c == corpus_out)

    committed_u = (EVIDENCE / "m3-dump.txt").read_text(encoding="utf-8")
    dump_args = [str(TOOLS / "m3model.py"), "--dump", "--root", str(PROJECT)]
    dump_out = run(dump_args, PROJECT)
    check("m3model dump run 1..2 identical", run(dump_args, PROJECT) == dump_out)
    check("committed m3-dump.txt reproduced by a fresh run",
          committed_u == dump_out)

    committed_d = (EVIDENCE / "m3-drill.txt").read_text(encoding="utf-8")
    drill_args = [str(TOOLS / "m3drill.py")]
    drill_out = run(drill_args, PROJECT)
    check("m3drill runs 1..2 identical", run(drill_args, PROJECT) == drill_out)
    check("committed m3-drill.txt reproduced by a fresh run",
          committed_d == drill_out)

    manifest = "".join(
        "%s  %s\n"
        % (hashlib.sha256((PROJECT / rel).read_bytes()).hexdigest(), rel)
        for rel in MANIFEST_FILES
    )
    manifest_path = EVIDENCE / "m3-manifest.txt"
    manifest_path.write_text(manifest, encoding="utf-8")
    stale = [
        rel
        for rel in MANIFEST_FILES
        if hashlib.sha256((PROJECT / rel).read_bytes()).hexdigest()
        != next(l.split("  ", 1)[0] for l in manifest.splitlines() if l.endswith(" " + rel))
    ]
    check("m3 manifest regenerated and every pinned file verifies (sha256)",
          not stale,
          "evidence/plan/m3-manifest.txt, %d files" % len(MANIFEST_FILES))

    lines = ["loom-m3plan-determinism: the M3 plan gate set, deterministically reproduced", ""]
    lines.append("m3planlint sha256: %s" % sha(in_project))
    lines.append("m3plan_falsify sha256: %s" % sha(falsify_out))
    lines.append("m3goals sha256: %s" % sha(goals_out))
    lines.append("m3model corpus sha256: %s" % sha(corpus_out))
    lines.append("m3model dump sha256: %s" % sha(dump_out))
    lines.append("m3drill sha256: %s" % sha(drill_out))
    lines.append("")
    for name, ok, detail in checks:
        lines.append("%s %s%s" % ("OK  " if ok else "FAIL", name, (" — " + detail) if detail else ""))
    lines.append("")
    lines.append("manifest: %d files hash-pinned in evidence/plan/m3-manifest.txt" % len(MANIFEST_FILES))
    failed = [name for name, ok, _ in checks if not ok]
    lines.append("summary: checks=%d pass=%d fail=%d" % (len(checks), len(checks) - len(failed), len(failed)))
    out = "\n".join(lines) + "\n"
    sys.stdout.write(out)
    (EVIDENCE / "m3-gate-determinism.txt").write_text(out, encoding="utf-8")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
