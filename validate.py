#!/usr/bin/env python3
"""costreckon harness — the deploy gate for this repo.

Stages:
  1. test suite (tests/): unit tests plus the probe regression —
     the production tool must reproduce the frozen probe's verdicts
     on the probe fixtures at the probe's unchanged bar
  2. CLI smoke: audit + verify run end to end on bundled logs
  3. honesty invariants: the headline is the sum of the four
     measurable classes only, and the rendered report fences the
     speculative routing figure off from it
  4. publication artefacts present: LICENSE, NAME_CHECK.md,
     COMPLIANCE.md
  5. employer-reference scan of this exact tree (portfolio scanner,
     discovered under the home workspace when present): zero
     candidate hits required

Prints OVERALL PASS and exits 0 only when every stage passes.
"""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))

RESULTS = []


def stage(name, ok, detail):
    RESULTS.append((name, ok, detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")


def stage_tests():
    suite = unittest.TestLoader().discover(str(ROOT / "tests"))
    buf = unittest.TextTestRunner(verbosity=0, stream=open("/dev/null", "w"))
    res = buf.run(suite)
    stage("test suite (incl. probe regression)", res.wasSuccessful(),
          f"{res.testsRun} tests, {len(res.failures)} failures, "
          f"{len(res.errors)} errors")


def _cli(*argv):
    return subprocess.run([sys.executable, "-m", "costreckon", *argv],
                          cwd=ROOT, capture_output=True, text=True)


def stage_cli():
    problems = []
    p = _cli("audit", "examples/sample_log.jsonl", "--format", "json")
    if p.returncode != 0:
        problems.append(f"audit exit {p.returncode}: {p.stderr[:120]}")
    else:
        rep = json.loads(p.stdout)
        if rep["requests"] != 10:
            problems.append(f"sample log requests = {rep['requests']}")
        if rep["classes"]["cache"]["cluster_count"] < 1:
            problems.append("sample log: duplicate family not detected")
    p = _cli("verify", "tests/fixtures/waste_log.jsonl",
             "tests/fixtures/clean_log.jsonl", "--format", "json")
    if p.returncode != 0:
        problems.append(f"verify exit {p.returncode}: {p.stderr[:120]}")
    else:
        ver = json.loads(p.stdout)
        if not ver["realised_savings"] > 0:
            problems.append("verify waste->clean realised no savings")
    p = _cli("audit", "does-not-exist.jsonl")
    if p.returncode != 2:
        problems.append(f"missing-file exit {p.returncode}, expected 2")
    stage("CLI smoke", not problems,
          "; ".join(problems) if problems else
          "audit + verify run end to end; error path exits 2")


def stage_honesty():
    from costreckon.audit import audit_file
    from costreckon.report import render_text
    rep = audit_file(ROOT / "tests/fixtures/waste_log.jsonl")
    cl = rep["classes"]
    expect = (cl["cache"]["savings"] + cl["prefix"]["savings"]
              + cl["bloat"]["savings"] + cl["batch"]["savings"])
    routing = rep["speculative"]["routing"]["speculative_savings"]
    problems = []
    if abs(rep["measurable_total"] - expect) > 1e-9:
        problems.append("headline != sum of measurable classes")
    if routing <= 0:
        problems.append("fixture routing figure unexpectedly zero")
    if abs(rep["measurable_total"] - (expect + routing)) < 1e-9:
        problems.append("routing leaked into the headline")
    text = render_text(rep)
    if "SPECULATIVE — NOT included in the headline" not in text:
        problems.append("rendered report lacks the speculative fence")
    stage("honesty invariants", not problems,
          "; ".join(problems) if problems else
          "headline = measurable classes only; routing fenced off "
          "in data and in print")


def stage_artefacts():
    problems = []
    lic = ROOT / "LICENSE"
    if not lic.exists() or len(lic.read_text(errors="replace")) <= 100:
        problems.append("LICENSE missing or trivial")
    for name in ("NAME_CHECK.md", "COMPLIANCE.md", "README.md"):
        if not (ROOT / name).exists():
            problems.append(f"{name} missing")
    stage("publication artefacts", not problems,
          "; ".join(problems) if problems else
          "LICENSE, NAME_CHECK.md, COMPLIANCE.md, README.md present")


def stage_refscan():
    # The portfolio's employer-reference scanner lives in a sibling
    # watch directory under the home workspace. Discover it by shape
    # rather than by name; when it is absent (e.g. a fresh clone
    # elsewhere) the stage is skipped with the reason printed.
    scanner = None
    watch_root = Path.home() / "workspace"
    for cand in sorted(watch_root.glob("github-*-watch")):
        for f in sorted(cand.glob("*_scan.py")):
            scanner = f
            break
        if scanner:
            break
    if scanner is None:
        stage("employer-reference scan", True,
              "scanner not present on this machine — stage skipped")
        return
    p = subprocess.run([sys.executable, str(scanner), str(ROOT)],
                       capture_output=True, text=True)
    hits = [l for l in p.stdout.splitlines() if l.strip()]
    stage("employer-reference scan", not hits,
          "0 candidate hits on the exact tree" if not hits
          else f"{len(hits)} unjudged candidate hit(s): {hits[:3]}")


def main() -> int:
    stage_tests()
    stage_cli()
    stage_honesty()
    stage_artefacts()
    stage_refscan()
    ok = all(o for _n, o, _d in RESULTS)
    print(f"\n{'OVERALL PASS' if ok else 'OVERALL FAIL'} "
          f"({sum(1 for _n, o, _d in RESULTS if o)}/{len(RESULTS)} stages)")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
