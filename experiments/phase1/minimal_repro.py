#!/usr/bin/env python3
"""Phase 1, step 1c: the stale build in the smallest package that shows it.

Makes a two-target package (a library and its tests), builds it, changes one
function body or default argument in the library so that the test must fail,
builds again on top and runs the test. If the test still passes, the test
module is stale. Repeats for several kinds of declaration and both build
systems.

    minimal_repro.py           run every case and write minimal-repro.json

The packages are written under .work/phase1/repro/. Throwaway code.
"""

import json
import os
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


def swift(args, cwd):
    return subprocess.run(["swift", *args], cwd=cwd, capture_output=True, text=True).returncode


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

    build = ["build", "--build-tests", "-j", JOBS, *flags]
    test = ["test", "--skip-build", *flags]
    rec = {"kind": kind, "build_system": build_system}
    if swift(build, root) != 0 or swift(test, root) != 0:
        rec["result"] = "setup failed"
        return rec
    (root / "Sources" / "Lib" / "Lib.swift").write_text(before.replace(old, new))
    if swift(build, root) != 0:
        rec["result"] = "rebuild failed"
        return rec
    rec["test_fails_after_incremental_rebuild"] = swift(test, root) != 0
    os.utime(root / "Tests" / "LibTests" / "LibTests.swift")
    rec["test_fails_after_touching_test_file"] = swift(build, root) == 0 and swift(test, root) != 0
    shutil.rmtree(root / ".build")
    rec["test_fails_after_clean_build"] = swift(build, root) == 0 and swift(test, root) != 0
    rec["result"] = "correct" if rec["test_fails_after_incremental_rebuild"] else "STALE"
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
        word = lambda key: "correct" if all(r.get(key) for r in rows) else "STALE"
        print(f"| {kind} | {row['swiftbuild']} | {row['native']} | "
              f"{word('test_fails_after_touching_test_file')} | {word('test_fails_after_clean_build')} |")


if __name__ == "__main__":
    main()
