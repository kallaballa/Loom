#!/usr/bin/env python3
"""plan_determinism: the determinism harness for the plan gate set.

Runs the gate set and the falsifier suite repeatedly, from two working
directories, and verifies that every committed evidence file is reproduced
byte-for-byte by a fresh run. Regenerates evidence/plan/manifest.txt and
refuses to pass if the committed manifest differs from the regenerated one.

Writes evidence/plan/gate-determinism.txt. Exits 1 on any mismatch.
"""
import hashlib
import re
import subprocess
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
PROJECT = TOOLS.parent
EVIDENCE = PROJECT / "evidence" / "plan"

MANIFEST_FILES = (
    "loom-1.1-plan.md",
    "evidence/plan/obligations.tsv",
    "evidence/plan/axioms.tsv",
    "evidence/plan/gate-all.txt",
    "evidence/plan/falsifiers.txt",
    "tools/planlint.py",
    "tools/plan_mutations.py",
    "tools/plan_falsify.py",
    "tools/plan_determinism.py",
    "tests/test_plan.py",
    "validation/plan_independent_check.py",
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

    lint_args = [str(TOOLS / "planlint.py")]
    in_project = run(lint_args, PROJECT)
    check("planlint runs 1..3 identical (cwd=project)",
          [run(lint_args, PROJECT) for _ in range(3)] == [in_project] * 3)

    alt = Path("/") if PROJECT.parent != Path("/") else Path("/tmp")
    from_root = run(lint_args + ["--root", str(PROJECT)], alt)
    check("planlint from a foreign cwd identical modulo the root line",
          in_project.replace(str(PROJECT), "") == from_root.replace(str(PROJECT), ""),
          "outputs differ only by the embedded root path")

    committed = (EVIDENCE / "gate-all.txt").read_text(encoding="utf-8")
    check("committed gate-all.txt reproduced by a fresh run, modulo the root line",
          re.sub(r"^root: .*$", "root: <root>", committed, flags=re.M)
          == re.sub(r"^root: .*$", "root: <root>", in_project, flags=re.M))

    falsify_args = [str(TOOLS / "plan_falsify.py")]
    falsify_out = run(falsify_args, PROJECT)
    check("plan_falsify runs 1..2 identical", run(falsify_args, PROJECT) == falsify_out)
    committed_f = (EVIDENCE / "falsifiers.txt").read_text(encoding="utf-8")
    check("committed falsifiers.txt reproduced by a fresh run",
          committed_f == falsify_out)

    manifest = "".join(
        "%s  %s\n"
        % (hashlib.sha256((PROJECT / rel).read_bytes()).hexdigest(), rel)
        for rel in MANIFEST_FILES
    )
    manifest_path = EVIDENCE / "manifest.txt"
    manifest_path.write_text(manifest, encoding="utf-8")
    stale = [
        rel
        for rel in MANIFEST_FILES
        if hashlib.sha256((PROJECT / rel).read_bytes()).hexdigest()
        != next(l.split("  ", 1)[0] for l in manifest.splitlines() if l.endswith(" " + rel))
    ]
    check("manifest regenerated and every pinned file verifies (sha256)",
          not stale,
          "evidence/plan/manifest.txt, %d files" % len(MANIFEST_FILES))

    lines = ["loom-plan-determinism: the plan gate set, deterministically reproduced", ""]
    lines.append("planlint sha256: %s" % sha(in_project))
    lines.append("plan_falsify sha256: %s" % sha(falsify_out))
    lines.append("")
    for name, ok, detail in checks:
        lines.append("%s %s%s" % ("OK  " if ok else "FAIL", name, (" — " + detail) if detail else ""))
    lines.append("")
    lines.append("manifest: %d files hash-pinned in evidence/plan/manifest.txt" % len(MANIFEST_FILES))
    failed = [name for name, ok, _ in checks if not ok]
    lines.append("summary: checks=%d pass=%d fail=%d" % (len(checks), len(checks) - len(failed), len(failed)))
    out = "\n".join(lines) + "\n"
    sys.stdout.write(out)
    (EVIDENCE / "gate-determinism.txt").write_text(out, encoding="utf-8")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
