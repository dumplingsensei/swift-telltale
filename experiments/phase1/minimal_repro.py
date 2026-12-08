#!/usr/bin/env python3
"""Phase 1, step 1c: the stale build in the smallest package that shows it.

Makes a two-target package (a library and its tests), builds it, changes one
function body or default argument in the library so that the test must fail,
builds again on top and runs the test. If the test still passes, the test
module is stale. Repeats for several kinds of declaration and both build
systems.

Each test run is read from its output and its exit status together: every
summary line has to report exactly one test, that test has to be the one this
script wrote, and a failure has to be the expected assertion with exit status
1. Anything else is "unexpected". A case only gets a verdict when its two
controls (touch the test file and rebuild; delete the build folder and
rebuild) both fail in the expected way.

    minimal_repro.py           run every case and write minimal-repro.json

The packages are written under .work/phase1/repro/. Throwaway code.
"""

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[1] / ".work" / "phase1" / "repro"
OUT = HERE / "minimal-repro.json"
JOBS = os.environ.get("TELLTALE_JOBS", "4")

MANIFEST = """// swift-tools-version:6.0
import PackageDescription
let package = Package(
  name: "Repro",
  targets: [.target(name: "Lib"), .testTarget(name: "LibTests", dependencies: ["Lib"])]
)
"""
TEST = """import XCTest
import Lib
final class LibTests: XCTestCase {
  func testAnswer() { XCTAssertEqual(answer(), 1) }
}
"""
# kind -> (library source before the edit, text to replace, replacement)
KINDS = {
    "plain public function": ("public func answer() -> Int { 1 }\n", "{ 1 }", "{ 2 }"),
    "@inlinable": ("@inlinable public func answer() -> Int { 1 }\n", "{ 1 }", "{ 2 }"),
    "@_alwaysEmitIntoClient": ("@_alwaysEmitIntoClient public func answer() -> Int { 1 }\n", "{ 1 }", "{ 2 }"),
    "@_transparent": ("@_transparent public func answer() -> Int { 1 }\n", "{ 1 }", "{ 2 }"),
    "default argument": ("public func answer(_ x: Int = 1) -> Int { x }\n", "= 1", "= 2"),
}
BUILD_SYSTEMS = {"swiftbuild": [], "native": ["--build-system", "native"]}
PASSES, FAILS = "passes", "fails: 2 is not 1"
THE_TEST = "-[LibTests.LibTests testAnswer]"
TIMEOUT = 600


def swift(args, cwd):
    try:
        done = subprocess.run(["swift", *args], cwd=cwd, capture_output=True, text=True, timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        return None, ""
    return done.returncode, done.stdout + done.stderr


def run_test(root, flags):
    """One of PASSES, FAILS, or a description of something else."""
    code, text = swift(["test", "--skip-build", *flags], root)
    if code is None:
        return "unexpected: timed out"
    summaries = set(re.findall(r"Executed (\d+) tests?, with (\d+) failures?", text))
    started = re.findall(r"Test Case '(.+?)' started", text)
    if started != [THE_TEST] or len(summaries) != 1 or next(iter(summaries))[0] != "1":
        return "unexpected: did not execute exactly the one test"
    failures = next(iter(summaries))[1]
    if code == 0 and failures == "0" and f"Test Case '{THE_TEST}' passed" in text:
        return PASSES
    if (code == 1 and failures == "1" and f"Test Case '{THE_TEST}' failed" in text
            and 'XCTAssertEqual failed: ("2") is not equal to ("1")' in text):
        return FAILS
    return "unexpected: failed some other way"


def case(kind, build_system):
    before, old, new = KINDS[kind]
    flags = BUILD_SYSTEMS[build_system]
    root = WORK / f"{kind.strip('@_ ').replace(' ', '-')}-{build_system}"
    shutil.rmtree(root, ignore_errors=True)
    (root / "Sources" / "Lib").mkdir(parents=True)
    (root / "Tests" / "LibTests").mkdir(parents=True)
    (root / "Package.swift").write_text(MANIFEST)
    (root / "Sources" / "Lib" / "Lib.swift").write_text(before)
    (root / "Tests" / "LibTests" / "LibTests.swift").write_text(TEST)

    built = lambda: swift(["build", "--build-tests", "-j", JOBS, *flags], root)[0] == 0
    rec = {"kind": kind, "build_system": build_system, "result": "invalid"}
    rec["before_the_edit"] = run_test(root, flags) if built() else "build failed"
    if rec["before_the_edit"] != PASSES:
        return rec
    (root / "Sources" / "Lib" / "Lib.swift").write_text(before.replace(old, new))
    rec["after_incremental_rebuild"] = run_test(root, flags) if built() else "build failed"
    os.utime(root / "Tests" / "LibTests" / "LibTests.swift")
    rec["after_touching_test_file"] = run_test(root, flags) if built() else "build failed"
    shutil.rmtree(root / ".build")
    rec["after_clean_build"] = run_test(root, flags) if built() else "build failed"
    if rec["after_touching_test_file"] == FAILS and rec["after_clean_build"] == FAILS:
        rec["result"] = {FAILS: "correct", PASSES: "STALE"}.get(rec["after_incremental_rebuild"], "invalid")
    return rec


def main():
    results = []
    for kind in KINDS:
        for build_system in BUILD_SYSTEMS:
            results.append(case(kind, build_system))
            print(json.dumps(results[-1]), flush=True)
    OUT.write_text(json.dumps(results, indent=1) + "\n")
    print("\n| declaration edited | swiftbuild, incremental | native, incremental | "
          "after touching the test file | after a clean build |\n|---|---|---|---|---|")
    for kind in KINDS:
        rows = [r for r in results if r["kind"] == kind]
        row = {r["build_system"]: r["result"] for r in rows}
        word = lambda key: "fails as it should" if all(r.get(key) == FAILS for r in rows) else "CHECK"
        print(f"| {kind} | {row['swiftbuild']} | {row['native']} | "
              f"{word('after_touching_test_file')} | {word('after_clean_build')} |")


if __name__ == "__main__":
    main()
