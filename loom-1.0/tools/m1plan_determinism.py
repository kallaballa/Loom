#!/usr/bin/env python3
"""m1plan_determinism: the determinism harness for the M1 plan gate set.

Runs the M1 plan gate set and its falsifier suite repeatedly, from two
working directories, and verifies that every committed evidence file is
reproduced byte-for-byte by a fresh run. Regenerates
evidence/plan/m1-manifest.txt and refuses to pass if a pinned file drifted.

Writes evidence/plan/m1-gate-determinism.txt. Exits 1 on any mismatch.
"""
import hashlib
import subprocess
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
PROJECT = TOOLS.parent
EVIDENCE = PROJECT / "evidence" / "plan"

MANIFEST_FILES = (
    "loom-1.1-M1-plan.md",
    "evidence/plan/m1-microgoals.tsv",
    "evidence/plan/m1-gate-all.txt",
    "evidence/plan/m1-falsifiers.txt",
    "tools/m1planlint.py",
    "tools/m1plan_mutations.py",
    "tools/m1plan_falsify.py",
    "tools/m1plan_determinism.py",
    "validation/m1_independent_check.py",
    "tests/test_m1plan.py",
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
    manifest_path = EVIDENCE / "m1-manifest.txt"

    def check(name, ok, detail=""):
        checks.append((name, ok, detail))

    lint_args = [str(TOOLS / "m1planlint.py")]
    in_project = run(lint_args, PROJECT)
    check("m1planlint runs 1..3 identical (cwd=project)",
          [run(lint_args, PROJECT) for _ in range(3)] == [in_project] * 3)

    alt = Path("/") if PROJECT.parent != Path("/") else Path("/tmp")
    from_root = run(lint_args + ["--root", str(PROJECT)], alt)
    check("m1planlint from a foreign cwd identical modulo the root line",
          in_project.replace(str(PROJECT), "") == from_root.replace(str(PROJECT), ""),
          "outputs differ only by the embedded root path")

    committed = (EVIDENCE / "m1-gate-all.txt").read_text(encoding="utf-8")
    check("committed m1-gate-all.txt reproduced by a fresh run",
          committed == in_project)

    committed_f = (EVIDENCE / "m1-falsifiers.txt").read_text(encoding="utf-8")
    falsify_args = [str(TOOLS / "m1plan_falsify.py")]
    falsify_out = run(falsify_args, PROJECT)
    check("m1plan_falsify runs 1..2 identical", run(falsify_args, PROJECT) == falsify_out)
    check("committed m1-falsifiers.txt reproduced by a fresh run (read before the run)",
          committed_f == falsify_out)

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
    check("the committed m1 manifest verifies against the files (sha256)",
          committed_ok,
          "evidence/plan/m1-manifest.txt, %d files" % len(MANIFEST_FILES))

    manifest = "".join(
        "%s  %s\n"
        % (hashlib.sha256((PROJECT / rel).read_bytes()).hexdigest(), rel)
        for rel in MANIFEST_FILES
    )
    check("the regenerated m1 manifest is byte-identical to the committed one (no drift)",
          manifest == committed_manifest)
    manifest_path.write_text(manifest, encoding="utf-8")

    lines = ["loom-m1plan-determinism: the M1 plan gate set, deterministically reproduced", ""]
    lines.append("m1planlint sha256: %s" % sha(in_project))
    lines.append("m1plan_falsify sha256: %s" % sha(falsify_out))
    lines.append("")
    for name, ok, detail in checks:
        lines.append("%s %s%s" % ("OK  " if ok else "FAIL", name, (" — " + detail) if detail else ""))
    lines.append("")
    lines.append("manifest: %d files hash-pinned in evidence/plan/m1-manifest.txt" % len(MANIFEST_FILES))
    failed = [name for name, ok, _ in checks if not ok]
    lines.append("summary: checks=%d pass=%d fail=%d" % (len(checks), len(checks) - len(failed), len(failed)))
    out = "\n".join(lines) + "\n"
    sys.stdout.write(out)
    (EVIDENCE / "m1-gate-determinism.txt").write_text(out, encoding="utf-8")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
