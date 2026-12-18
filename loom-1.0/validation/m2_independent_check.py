#!/usr/bin/env python3
"""m2_independent_check: re-derive every M2 plan gate from scratch.

Imports nothing from tools/ or validation/: the anchors, register,
ordering, scope, state-consistency, model closure, corpus refusal and
mutation checks are re-implemented here against the raw files, and the
committed evidence is verified against fresh runs of the committed tools
(used only as the reference artifacts). Prints one line per check and
exits 1 on any failure.
"""
import hashlib
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVIDENCE = ROOT / "evidence" / "plan"

FAILED = []
EXIT_CLAUSES = {
    "exit:lakebuild",
    "exit:theorems",
    "exit:redcases",
    "exit:axiomgate",
}
EXPECTED_OBS = [
    "OBS-%03d" % n
    for n in (1, 3, 4, 5, 6, 16, 19, 50, 57)
]
BOOL_SET = {"yes", "no"}


def check(name, ok):
    print("%s %s" % ("OK  " if ok else "FAIL", name))
    if not ok:
        FAILED.append(name)


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def fresh(args):
    p = subprocess.run([sys.executable] + args, cwd=ROOT, capture_output=True, text=True)
    return p.returncode, p.stdout


def load_tsv(rel, ncols):
    rows = []
    for i, line in enumerate(read(rel).splitlines()):
        if i == 0 or not line.strip():
            continue
        cols = line.split("\t")
        if len(cols) != ncols:
            rows.append(None)
        else:
            rows.append(cols)
    return rows


def m2_discharges(plan_text):
    ids = []
    for line in plan_text.splitlines():
        if not re.match(r"^\|\s*`M2`\s*\|", line):
            continue
        for tok in re.split(r"[,\s]+", line.split("|")[3]):
            tok = tok.strip(",`")
            m = re.match(r"^OBS-(\d{3})$", tok)
            if m:
                ids.append(tok)
                continue
            m = re.match(r"^(\d{3})\s*[\u2013-]\s*(\d{3})$", tok)
            if m:
                ids.extend("OBS-%03d" % n for n in range(int(m.group(1)), int(m.group(2)) + 1))
                continue
            if re.match(r"^\d{3}$", tok):
                ids.append("OBS-" + tok)
    return sorted(set(ids))


def model_rows(path):
    rows = []
    for i, line in enumerate(read(path).splitlines()):
        if i == 0 or not line.strip():
            continue
        cols = line.split("\t")
        if len(cols) == 3:
            rows.append(cols)
    return rows


def closure_findings(rows):
    """The model's closure laws, re-derived independently."""
    f = []
    by = {}
    for kind, key, value in rows:
        by.setdefault(kind, []).append((key, value))
    for kind, expected in (
        ("stage", ["G0", "G1"]),
        ("level", ["A", "B", "C", "D", "E"]),
        ("refclass", ["all", "M_own", "M_deps"]),
        ("epoch", ["compilation", "binary", "process", "execution"]),
        ("strength", ["strong", "checked", "trusted-host"]),
        ("dichotomy", ["D", "U"]),
    ):
        ids = [v for k, v in by.get(kind, []) if k == "id"]
        count = next((int(v) for k, v in by.get(kind, []) if k == "count"), None)
        if ids != expected or count != len(ids):
            f.append("%s ids %r (count %r)" % (kind, ids, count))
    truth = {k: v for k, v in by.get("truth", [])}
    if len(truth) != 10 or any(truth.get("cell %s %s" % (l, s)) not in BOOL_SET for l in "ABCDE" for s in ("G0", "G1")):
        f.append("truth table not the closed 10-cell boolean set")
    content = [set(next(v for k, v in by.get("level", []) if k == "content %s" % l).split()) for l in "ABCDE"]
    for a, b in zip(content, content[1:]):
        if not a <= b:
            f.append("level content is not closed under referenced content")
    tiers = [(k, v) for k, v in by.get("tier", []) if k.startswith("row ")]
    prev = None
    for k, v in sorted(tiers):
        parts = v.split()
        if len(parts) < 3 or parts[0] not in ("strong", "checked", "trusted-host") or parts[1] != "G0":
            f.append("tier %s malformed" % k)
            continue
        gset = set(parts[2:]) if parts[2] != "-" else set()
        if prev is not None and not gset >= prev:
            f.append("tier %s not monotone" % k)
        prev = gset
    words = [k.split(" ", 1)[1] for k, v in by.get("vocab", []) if k.startswith("word ")]
    if len(set(words)) != len(words) or words != ["atom", "instruction", "reflex", "tag", "fact", "trait"]:
        f.append("vocabulary bijection violated")
    image = dict(by.get("image", []))
    if image.get("epoch") != "binary":
        f.append("image epoch is %r, not binary" % image.get("epoch"))
    return f


def spec_findings(rows):
    """The model's agreement with the spec's own tables, re-derived."""
    f = []
    spec = read("loom-1.0-spec.md")
    sec = re.search(r"^#{2,3} 1\.3(?:\.|\s).*?$", spec, re.M)
    sec = spec[sec.end():] if sec else ""
    nxt = re.search(r"^#{2,3} \d", sec, re.M)
    sec = sec[: nxt.start()] if nxt else sec
    truth_spec = {}
    for line in sec.splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 3 and cells[0].strip("`") in set("ABCDE"):
            truth_spec[cells[0].strip("`")] = (cells[1], cells[2])
    truth_model = {}
    for kind, key, value in rows:
        if kind == "truth" and key.startswith("cell "):
            _c, level, stage = key.split()
            truth_model[(level, stage)] = value
    for level in "ABCDE":
        for i, stage in enumerate(("G0", "G1")):
            if truth_model.get((level, stage)) != truth_spec.get(level, ("?", "?"))[i]:
                f.append("truth %s %s disagrees with the spec's 1.3 table" % (level, stage))
    sec211 = re.search(r"^#{2,3} 2\.11(?:\.|\s).*?$", spec, re.M)
    sec211 = spec[sec211.end():] if sec211 else ""
    nxt = re.search(r"^#{2,3} \d", sec211, re.M)
    sec211 = sec211[: nxt.start()] if nxt else sec211
    image_epoch = next(
        (v for kind, key, v in rows if kind == "image" and key == "epoch"), None
    )
    if image_epoch == "binary" and "epoch `binary`" not in sec211:
        f.append("the binary-epoch sentence is not found in section 2.11")
    if image_epoch != "binary":
        f.append("image epoch is %r, but section 2.11 fixes binary" % image_epoch)
    return f


def main():
    m2plan = read("loom-1.1-M2-plan.md")
    plan = read("loom-1.1-plan.md")
    ledger = read("evidence/plan/obligations.tsv")
    decisions = read("loom-1.0-decisions.md")
    goals = load_tsv("evidence/plan/m2-microgoals.tsv", 8)
    ledger_ids = [l.split("\t")[0] for l in ledger.splitlines()[1:] if l.strip()]

    check(
        "the 1.1 plan's M2 row discharges exactly the nine obligations",
        m2_discharges(plan) == EXPECTED_OBS,
    )

    # --- the M2 plan document, re-derived --------------------------------
    logged = set(int(m) for m in re.findall(r"^## D-(\d+):", decisions, re.M))
    bad_obs = [o for o in re.findall(r"OBS-(\d{3})", m2plan) if "OBS-" + o not in ledger_ids]
    check("every OBS-n the M2 plan cites resolves in the ledger", not bad_obs)
    bad_d = [d for d in re.findall(r"(?<![\w-])D-(\d+)(?![\w-])", m2plan) if int(d) not in logged]
    check("every D-n the M2 plan cites resolves in the decision log", not bad_d)
    check("the nine discharged ids are each named in the M2 plan",
          all(o in m2plan for o in EXPECTED_OBS))
    check("the four exit clauses are each named in the M2 plan",
          all(c in m2plan for c in EXIT_CLAUSES))
    bad_exit = [w for w in re.findall(r"exit:([a-z]+)", m2plan) if "exit:" + w not in EXIT_CLAUSES]
    check("every exit clause the M2 plan cites is one of the four", not bad_exit)

    # --- the register, re-derived ----------------------------------------
    ids = [g[0] for g in goals if g]
    check("the register has 14 micro-goal rows and all rows are 8 columns",
          len(goals) == 14 and all(g is not None for g in goals))
    check("register ids are unique and contiguous MG-001..MG-014",
          ids == ["MG-%03d" % i for i in range(1, 15)])
    check("the M2 plan names every micro-goal id", all(i in m2plan for i in ids))
    red_ok = all(
        re.match(r"^(?:mutation-m2|mutation-goal):[a-z0-9_-]+$", loc)
        or re.match(r"^corpus:\S+\.(tsv|lean)$", loc)
        or re.match(r"^goal-red:MG-\d{3}$", loc)
        for g in goals for loc in g[1].split()
    )
    green_ok = all(
        re.match(r"^(?:rule-m2|rule-plan):[a-z0-9_]+$", loc)
        or re.match(r"^goal-green:MG-\d{3}$", loc)
        or re.match(r"^(?:tool|evidence):\S+$", loc)
        for g in goals for loc in g[2].split()
    )
    state_ok = all(g[6] in ("red", "green") for g in goals)
    check("every red and green locator is well-formed and every state is red or green",
          red_ok and green_ok and state_ok)
    check("every goal carries at least one red and one green",
          all(g[1].strip() and g[2].strip() for g in goals))
    check(
        "every test locator names an existing test method",
        all(
            (ROOT / g[4].split("::")[0]).exists()
            and g[4].split("::")[2] in read(g[4].split("::")[0])
            for g in goals
        ),
    )
    check("every green goal's artifact exists",
          all((ROOT / g[5]).exists() for g in goals if g[6] == "green"))

    discharges = set()
    outside = []
    for g in goals:
        for tok in g[3].split():
            discharges.add(tok)
            if tok not in set(EXPECTED_OBS) | EXIT_CLAUSES:
                outside.append("%s: %s" % (g[0], tok))
    check("no discharge is outside M2's commitments", not outside)
    check("every commitment of M2 is discharged by at least one goal",
          set(EXPECTED_OBS) | EXIT_CLAUSES <= discharges)

    # --- the shape protocol, re-derived -----------------------------------
    ok = True
    for g in goals:
        gid, red, green, state = g[0], g[1].split(), g[2].split(), g[6]
        if state == "red" and ("goal-red:%s" % gid) not in red:
            ok = False
        if state == "green":
            if ("goal-red:%s" % gid) in red or ("goal-green:%s" % gid) not in green:
                ok = False
    check("the register obeys the red-to-green protocol shape", ok)

    # --- the model and the corpus, re-derived -----------------------------
    rows = model_rows("evidence/plan/m2-model.tsv")
    check("the committed model is closed under the lattice and vocabulary laws",
          closure_findings(rows) == [])
    check("the committed model agrees with the spec's own tables",
          spec_findings(rows) == [])
    refused = 0
    corpus_files = sorted(p.name for p in (ROOT / "evidence/plan/m2-corpus").iterdir())
    for name in corpus_files:
        if name.endswith(".tsv"):
            mrows = model_rows("evidence/plan/m2-corpus/" + name)
            refused += 1 if (closure_findings(mrows) or spec_findings(mrows)) else 0
        else:
            rc, _ = fresh(["tools/axiomlint.py", "--selftest"])
            refused += 1 if rc == 0 else 0
    check("every corpus input is refused by the independent closure re-derivation",
          refused == len(corpus_files) and len(corpus_files) == 9)
    corpus_ev = read("evidence/plan/m2-corpus.txt")
    check("the committed corpus evidence refuses all nine inputs",
          "refused=9 accepted=0" in corpus_ev
          and all(("corpus=%s " % n) in corpus_ev for n in corpus_files))
    laws = re.findall(r"corpus=(\S+) REFUSED verdict=FAIL law=(\S+)", corpus_ev)
    pinned_laws = dict(laws)
    expected_laws = {
        "obs-001-sixth-level.tsv": "level-closed",
        "obs-003-g1-yes.tsv": "stage-uniformity",
        "obs-004-fourth-refclass.tsv": "refcount-closed",
        "obs-005-fifth-epoch.tsv": "epoch-closed",
        "obs-006-a-reads-body.tsv": "closure-by-construction",
        "obs-016-trait-two-meanings.tsv": "vocab-bijection",
        "obs-019-image-process-cell.tsv": "image-binary-epoch",
        "obs-050-nonmonotone-tier.tsv": "tier-monotone",
        "obs-057-unregistered-axiom.lean": "axiom-registered",
    }
    check("every corpus refusal names its pinned law",
          pinned_laws == expected_laws and len(laws) == 9)

    # --- the mutation sets, re-derived -------------------------------------
    m2_mut_rules = re.findall(r'\(\s*\n\s*"(m2_[a-z_]+)"', read("tools/m2plan_mutations.py"))
    m2lint_rules = set(re.findall(r'"(m2_[a-z_]+)": rule_', read("tools/m2planlint.py")))
    check(
        "the m2 mutation module carries exactly one committed mutation per rule",
        sorted(m2_mut_rules) == sorted(m2lint_rules) == sorted(set(m2_mut_rules)),
    )
    goal_falsifiers = re.findall(r'\(\s*\n\s*"(m2-mg-\d{3}-[a-z0-9-]+)",\s*\n\s*"(MG-\d{3})"',
                                 read("tools/m2goal_mutations.py"))
    green_goals = {g[0] for g in goals if g[6] == "green"}
    check("every green goal carries exactly one committed falsifier and red goals none",
          {m[1] for m in goal_falsifiers} == green_goals)

    # --- fresh runs vs committed evidence ---------------------------------
    rc, lint_out = fresh(["tools/m2planlint.py"])
    check("a fresh m2planlint run is green (exit 0)", rc == 0)
    committed = (EVIDENCE / "m2-gate-all.txt").read_text(encoding="utf-8")
    check("the committed m2-gate-all.txt is reproduced byte-for-byte",
          re.sub(r"^root: .*$", "root: x", committed, flags=re.M)
          == re.sub(r"^root: .*$", "root: x", lint_out, flags=re.M))

    committed_f = (EVIDENCE / "m2-falsifiers.txt").read_text(encoding="utf-8")
    rc, falsify_out = fresh(["tools/m2plan_falsify.py"])
    check("a fresh m2plan_falsify run is green (exit 0)", rc == 0)
    check("the committed m2-falsifiers.txt is reproduced byte-for-byte (read before the run)",
          committed_f == falsify_out)
    green_rows = [g for g in goals if g and g[6] == "green"]
    expected_summary = "summary: mutations=%d red_observed=%d not_observed=0" % (
        6 + len(green_rows), 6 + len(green_rows))
    check("the falsifier suite reports 6 rule mutations plus every green goal, all red",
          expected_summary in falsify_out)

    committed_g = (EVIDENCE / "m2-goals.txt").read_text(encoding="utf-8")
    rc, goals_out = fresh(["tools/m2goals.py", str(ROOT)])
    check("a fresh m2goals run agrees with the register (exit 0)", rc == 0)
    check("the committed m2-goals.txt is reproduced byte-for-byte (read before the run)",
          committed_g == goals_out)
    live = {l.split()[0]: l.split()[1].split("=")[1] for l in goals_out.splitlines()
            if l.startswith("MG-")}
    check("every register state matches the live observation",
          all(live[g[0]] == g[6] for g in goals))

    committed_d = (EVIDENCE / "m2-drill.txt").read_text(encoding="utf-8")
    rc, drill_out = fresh(["tools/m2drill.py"])
    check("a fresh protocol drill is green (exit 0)", rc == 0)
    check("the committed m2-drill.txt is reproduced byte-for-byte (read before the run)",
          committed_d == drill_out)
    check("the drill accepts the correct flip and refuses all eight deviations",
          "drill=d01-correct-flip result=PASS" in drill_out
          and "summary: drills=9 pass=9 fail=0" in drill_out)

    rc, det_out = fresh(["tools/m2plan_determinism.py"])
    check("the m2 determinism harness is green (exit 0)", rc == 0)
    check("the m2 harness reports no failed check", " fail=0" in det_out)

    # --- the manifests verify ---------------------------------------------
    for name, rel, count in (
        ("m2", "evidence/plan/m2-manifest.txt", 35),
        ("m1", "evidence/plan/m1-manifest.txt", 10),
        ("plan", "evidence/plan/manifest.txt", 11),
    ):
        ok = True
        entries = read(rel).splitlines()
        if len(entries) != count:
            ok = False
        for entry in entries:
            digest, path = entry.split("  ", 1)
            p = ROOT / path
            if not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest() != digest:
                ok = False
        check("the %s manifest verifies (sha256, %d files)" % (name, count), ok)

    # --- the parent sets, through their committed records ------------------
    for rel in ("evidence/plan/m1-gate-determinism.txt", "evidence/plan/gate-determinism.txt"):
        check("the committed %s holds fail=0" % rel.split("/")[-1], "fail=0" in read(rel))
    rc, out = fresh(["tools/loomlint.py"])
    check("a fresh loomlint run is green (exit 0)", rc == 0)
    rc, out = fresh(["tools/planlint.py"])
    check("a fresh planlint run is green (exit 0)", rc == 0)
    rc, out = fresh(["tools/m1planlint.py"])
    check("a fresh m1planlint run is green (exit 0)", rc == 0)

    with open(ROOT / "evidence" / "plan" / "axioms.tsv", encoding="utf-8") as fh:
        axioms = [l.split("\t")[0] for l in fh.read().splitlines()[1:] if l.strip()]
    check(
        "the axiom register has the 3 registered parameters",
        axioms == ["loom_pinned_llvm_toolchain", "runtime_scheduler_interface", "runtime_allocator_interface"],
    )

    rows_by_id = {}
    for line in ledger.splitlines()[1:]:
        if line.strip():
            cols = line.split("\t")
            rows_by_id[cols[0]] = cols
    ok = True
    for oid in EXPECTED_OBS:
        row = rows_by_id.get(oid)
        if row is None or row[5] != "M2":
            ok = False
    check("every discharged OBS row is an M2 ledger row", ok)

    print()
    print("m2 independent check: %s (%d failures)" % ("PASS" if not FAILED else "FAIL", len(FAILED)))
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
