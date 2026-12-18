#!/usr/bin/env python3
"""m2plan_determinism: the determinism harness for the M2 plan gate set.

Runs the M2 plan gate set, its falsifier suite, the goal predicate runner
and the corpus run repeatedly, from two working directories, and verifies
that every committed evidence file is reproduced byte-for-byte by a fresh
run. Regenerates evidence/plan/m2-manifest.txt and refuses to pass if a
pinned file drifted.

Writes evidence/plan/m2-gate-determinism.txt. Exits 1 on any mismatch.
"""
import hashlib
import subprocess
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
PROJECT = TOOLS.parent
EVIDENCE = PROJECT / "evidence" / "plan"

MANIFEST_FILES = (
    "loom-1.1-M2-plan.md",
    "evidence/plan/m2-microgoals.tsv",
    "evidence/plan/m2-model.tsv",
    "evidence/plan/m2-corpus/obs-001-sixth-level.tsv",
    "evidence/plan/m2-corpus/obs-003-g1-yes.tsv",
    "evidence/plan/m2-corpus/obs-004-fourth-refclass.tsv",
    "evidence/plan/m2-corpus/obs-005-fifth-epoch.tsv",
    "evidence/plan/m2-corpus/obs-006-a-reads-body.tsv",
    "evidence/plan/m2-corpus/obs-016-trait-two-meanings.tsv",
    "evidence/plan/m2-corpus/obs-019-image-process-cell.tsv",
    "evidence/plan/m2-corpus/obs-050-nonmonotone-tier.tsv",
    "evidence/plan/m2-corpus/obs-057-unregistered-axiom.lean",
    "evidence/plan/m2-corpus.txt",
    "evidence/plan/m2-goals.txt",
    "evidence/plan/m2-gate-all.txt",
    "evidence/plan/m2-falsifiers.txt",
    "loomcore/lean-toolchain",
    "loomcore/lakefile.toml",
    "loomcore/Lattice.lean",
    "loomcore/Vocabulary.lean",
    "loomcore/Dump.lean",
    "loomcore/Red.lean",
    "loomcore/Falsifiers.lean",
    "tools/m2model.py",
    "tools/axiomlint.py",
    "tools/m2goals.py",
    "tools/m2planlint.py",
    "tools/m2plan_mutations.py",
    "tools/m2goal_mutations.py",
    "tools/m2plan_falsify.py",
    "tools/m2plan_determinism.py",
    "validation/m2_independent_check.py",
    "tests/test_m2plan.py",
    "tools/m2drill.py",
    "evidence/plan/m2-drill.txt",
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

    lint_args = [str(TOOLS / "m2planlint.py")]
    in_project = run(lint_args, PROJECT)
    check("m2planlint runs 1..3 identical (cwd=project)",
          [run(lint_args, PROJECT) for _ in range(3)] == [in_project] * 3)

    alt = Path("/") if PROJECT.parent != Path("/") else Path("/tmp")
    from_root = run(lint_args + ["--root", str(PROJECT)], alt)
    check("m2planlint from a foreign cwd identical modulo the root line",
          in_project.replace(str(PROJECT), "") == from_root.replace(str(PROJECT), ""),
          "outputs differ only by the embedded root path")

    committed = (EVIDENCE / "m2-gate-all.txt").read_text(encoding="utf-8")
    check("committed m2-gate-all.txt reproduced by a fresh run",
          committed == in_project)

    committed_f = (EVIDENCE / "m2-falsifiers.txt").read_text(encoding="utf-8")
    falsify_args = [str(TOOLS / "m2plan_falsify.py")]
    falsify_out = run(falsify_args, PROJECT)
    check("m2plan_falsify runs 1..2 identical", run(falsify_args, PROJECT) == falsify_out)
    check("committed m2-falsifiers.txt reproduced by a fresh run",
          committed_f == falsify_out)

    committed_g = (EVIDENCE / "m2-goals.txt").read_text(encoding="utf-8")
    goals_args = [str(TOOLS / "m2goals.py"), str(PROJECT)]
    goals_out = run(goals_args, PROJECT)
    check("m2goals runs 1..2 identical", run(goals_args, PROJECT) == goals_out)
    check("committed m2-goals.txt reproduced by a fresh run",
          committed_g == goals_out)

    committed_c = (EVIDENCE / "m2-corpus.txt").read_text(encoding="utf-8")
    corpus_args = [str(TOOLS / "m2model.py"), "--corpus", "--root", str(PROJECT)]
    corpus_out = run(corpus_args, PROJECT)
    check("m2model corpus run 1..2 identical", run(corpus_args, PROJECT) == corpus_out)
    check("committed m2-corpus.txt reproduced by a fresh run",
          committed_c == corpus_out)

    committed_d = (EVIDENCE / "m2-drill.txt").read_text(encoding="utf-8")
    drill_args = [str(TOOLS / "m2drill.py")]
    drill_out = run(drill_args, PROJECT)
    check("m2drill runs 1..2 identical", run(drill_args, PROJECT) == drill_out)
    check("committed m2-drill.txt reproduced by a fresh run",
          committed_d == drill_out)

    manifest_path = EVIDENCE / "m2-manifest.txt"
    committed_manifest = manifest_path.read_text(encoding="utf-8")
    committed_ok = True
    for line in committed_manifest.splitlines():
        if "  " not in line:
            committed_ok = False
            continue
        digest, rel = line.split("  ", 1)
        q = PROJECT / rel
        if not q.exists() or hashlib.sha256(q.read_bytes()).hexdigest() != digest:
            committed_ok = False
    check("the committed m2 manifest verifies against the files (sha256)",
          committed_ok,
          "evidence/plan/m2-manifest.txt, %d files" % len(MANIFEST_FILES))

    manifest = "".join(
        "%s  %s\n"
        % (hashlib.sha256((PROJECT / rel).read_bytes()).hexdigest(), rel)
        for rel in MANIFEST_FILES
    )
    check("the regenerated m2 manifest is byte-identical to the committed one (no drift)",
          manifest == committed_manifest)
    manifest_path.write_text(manifest, encoding="utf-8")

    lines = ["loom-m2plan-determinism: the M2 plan gate set, deterministically reproduced", ""]
    lines.append("m2planlint sha256: %s" % sha(in_project))
    lines.append("m2plan_falsify sha256: %s" % sha(falsify_out))
    lines.append("m2goals sha256: %s" % sha(goals_out))
    lines.append("m2model corpus sha256: %s" % sha(corpus_out))
    lines.append("m2drill sha256: %s" % sha(drill_out))
    lines.append("")
    for name, ok, detail in checks:
        lines.append("%s %s%s" % ("OK  " if ok else "FAIL", name, (" — " + detail) if detail else ""))
    lines.append("")
    lines.append("manifest: %d files hash-pinned in evidence/plan/m2-manifest.txt" % len(MANIFEST_FILES))
    failed = [name for name, ok, _ in checks if not ok]
    lines.append("summary: checks=%d pass=%d fail=%d" % (len(checks), len(checks) - len(failed), len(failed)))
    out = "\n".join(lines) + "\n"
    sys.stdout.write(out)
    (EVIDENCE / "m2-gate-determinism.txt").write_text(out, encoding="utf-8")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
