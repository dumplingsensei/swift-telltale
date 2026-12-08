#!/usr/bin/env python3
"""Phase 1, step 2, added after review: the outcomes swift-collections did not show.

The two swift-collections PRs of the trial produced no mutant whose code did
not run, none that timed out, none that failed to compile, and no Swift
Testing test. This script makes a small package built to produce each of
those, runs SwiftMutator on it, and compares every mutant's class with what
the source says it has to be.

The expectations below were written before the tool tested anything in the
package. The tool's list of mutants, which it makes without building or
testing, was read first, so that each expectation is keyed to a mutant the
tool really makes: 15 mutants, 15 expectations. A mutant the expectations do
not cover would be listed as such, not fitted in afterwards.

    fixture.py            make the package, run the tool, write fixture-run.json

The package is written under .work/trial/fixture/. Throwaway code.
"""

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import trial

WORK = trial.TRIAL / "fixture"
PROJECT = WORK / "Fixture"
OUT = trial.HERE / "fixture-run.json"

MANIFEST = """// swift-tools-version:6.0
import PackageDescription
let package = Package(
  name: "Fixture",
  targets: [
    .target(name: "Lib"),
    .testTarget(name: "LibTests", dependencies: ["Lib"]),
    .testTarget(name: "LibSwiftTests", dependencies: ["Lib"]),
  ]
)
"""
LIB = """public struct Rank {
  public var value: Int
  public init(_ value: Int) { self.value = value }
  public static func < (a: Rank, b: Rank) -> Bool {
    a.value < b.value
  }
}

@_alwaysEmitIntoClient
public func lower(_ a: Rank, _ b: Rank) -> Rank {
  a < b ? a : b
}

public func countUp(to n: Int) -> Int {
  var i = 0
  while i < n {
    i = i + 1
  }
  return i
}

public func unreached(_ x: Int) -> Int {
  x + 1
}

@_alwaysEmitIntoClient
public func total(_ a: Int, _ b: Int) -> Int {
  a + b
}
"""
XCTESTS = """import XCTest
import Lib
final class LibTests: XCTestCase {
  func testLower() {
    XCTAssertEqual(lower(Rank(1), Rank(2)).value, 1)
    XCTAssertEqual(lower(Rank(2), Rank(1)).value, 1)
  }
  func testCountUp() { XCTAssertEqual(countUp(to: 3), 3) }
}
"""
SWIFT_TESTS = """import Testing
import Lib
@Test func totals() { #expect(total(2, 3) == 5) }
"""
CONFIG = """executable: /usr/bin/swift
arguments:
- test
- -j
- "4"
"""

KILLED = "killed"
SURVIVED = "survived, its code ran"
NOT_RUN = "its code did not run"
TIMED_OUT = "timed out"
NO_COMPILE = "not tested, build error"
# (source line, text before, text after) -> the class the source dictates, and why.
EXPECTED = {
    # Rank has `<` and nothing else, so any other comparison of two Ranks does not compile.
    ("a < b ? a : b", "<", "<="): (NO_COMPILE, "Rank has no <="),
    ("a < b ? a : b", "<", "!="): (NO_COMPILE, "Rank has no !="),
    ("a < b ? a : b", "a < b ? a : b", "a < b ? b :  a"): (KILLED, "returns the higher rank"),
    ("a < b ? a : b", "a < b", "false"): (KILLED, "always the second; lower(1, 2) is then 2"),
    # Inside Rank's own `<`, on Ints.
    ("a.value < b.value", "<", "<="): (SURVIVED, "differs only for equal ranks, which no test compares"),
    ("a.value < b.value", "<", "!="): (KILLED, "2 != 1 is true, so lower(2, 1) is 2"),
    ("a.value < b.value", "a.value < b.value", "false"): (KILLED, "always the second"),
    ("while i < n {", "<", "<="): (KILLED, "counts one too far"),
    ("while i < n {", "<", "!="): (SURVIVED, "the same loop for n >= 0, which is all the tests use"),
    ("while i < n {", "i < n", "false"): (KILLED, "returns 0"),
    ("i = i + 1", "+", "-"): (TIMED_OUT, "i moves away from n"),
    ("return i", "i", "0"): (KILLED, "returns 0, not 3"),
    ("x + 1", "+", "-"): (NOT_RUN, "no test calls unreached"),
    ("x + 1", "x + 1", "0"): (NOT_RUN, "no test calls unreached"),
    ("a + b", "a + b", "0"): (KILLED, "0 is not 5; the only test of total is a Swift Testing test"),
}


def git(*args):
    subprocess.run(["git", "-c", "user.name=fixture", "-c", "user.email=fixture@example.invalid", *args],
                   cwd=PROJECT, check=True, capture_output=True)


def make():
    shutil.rmtree(WORK, ignore_errors=True)
    for folder in ("Sources/Lib", "Tests/LibTests", "Tests/LibSwiftTests"):
        (PROJECT / folder).mkdir(parents=True)
    (PROJECT / "Package.swift").write_text(MANIFEST)
    (PROJECT / ".gitignore").write_text(".build/\n")
    (PROJECT / "Sources/Lib/Lib.swift").write_text("// Nothing yet.\n")
    (PROJECT / "Tests/LibTests/LibTests.swift").write_text("import XCTest\n")
    (PROJECT / "Tests/LibSwiftTests/LibSwiftTests.swift").write_text("import Testing\n")
    (WORK / "conf.yml").write_text(CONFIG)
    git("init", "-q")
    git("add", "-A")
    git("commit", "-q", "-m", "base")
    (PROJECT / "Sources/Lib/Lib.swift").write_text(LIB)
    (PROJECT / "Tests/LibTests/LibTests.swift").write_text(XCTESTS)
    (PROJECT / "Tests/LibSwiftTests/LibSwiftTests.swift").write_text(SWIFT_TESTS)
    git("add", "-A")
    git("commit", "-q", "-m", "change")


def tool(command, flags, log):
    cmd = [str(trial.TOOL), command, "--since", "HEAD^", "--changed-lines", "--skip-coverage", "--skip-update-check",
           "-c", str(WORK / "conf.yml"), *flags]
    code, secs, timed_out = trial.rb.phase0.logged(cmd, PROJECT, WORK / log, 1800)
    return code, secs, timed_out, trial.plain(WORK / log)


def expected_class(source, m):
    line = source[m["line"] - 1].strip()
    rule = EXPECTED.get((line, m["snapshot"]["before"], m["snapshot"]["after"]))
    return (line, *rule) if rule else (line, None, "no expectation was written for this mutant")


def reduce(cls):
    """The tool's class as far as the expectations go: killed is killed, however it was labelled."""
    if cls.startswith("killed") and cls.endswith("its code ran"):
        return KILLED
    if cls.startswith("timed out"):
        return TIMED_OUT
    if cls.startswith("not tested, build error"):
        return NO_COMPILE
    return cls


def main():
    make()
    code, _, _, text = tool("mutate-without-running", [], "plan.out")
    if code:
        sys.exit("the tool could not list the mutants; see plan.out")
    plan = [m for f in json.loads((PROJECT / "muter-mappings.json").read_text())["mappings"] for m in f["mappings"]]
    (PROJECT / "muter-mappings.json").rename(WORK / "plan.json")
    code, secs, timed_out, text = tool("run", ["--workers", "1", "--keep-all-logs"], "run.out")
    found = re.search(r"^Results file: (.+)/results\.jsonl$", text, re.M)
    rec = {"exit_status": code, "timed_out": timed_out, "wall_s": secs, "planned": len(plan),
           "what_the_tool_said_about_the_build": [line.strip() for line in text.splitlines()
                                                  if line.strip().startswith(("🔁", "⚠"))]}
    if not found:
        rec["result"] = "the run left no results file"
        OUT.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n")
        sys.exit(rec["result"])
    logs = Path(found.group(1))
    lines = [json.loads(line) for line in (logs / "results.jsonl").read_text().splitlines()]
    header = lines[0]
    source = LIB.split("\n")
    mutants = sorted((m for m in lines if m["kind"] == "mutant" and "rerun" not in m),
                     key=lambda m: (m["line"], m["column"], m["mutationOperatorId"]))
    reruns = [m for m in lines if m["kind"] == "mutant" and "rerun" in m]
    identity = lambda path, line, column, op, snap: (path, line, column, op, snap["before"], snap["after"])
    planned = sorted(identity(m["filePath"], m["position"]["line"], m["position"]["column"], m["mutationOperatorId"],
                              m["snapshot"]) for m in plan)
    got = sorted(identity(m["path"], m["line"], m["column"], m["mutationOperatorId"], m["snapshot"]) for m in mutants)
    baseline = trial.plain(logs / "baseline run.log")
    rec.update({
        "baseline_s": round(header["baselineSeconds"], 1), "timeout_s": round(header["timeoutSeconds"], 1),
        "failed_builds_before_the_baseline": len(list(logs.glob("failed build *.log"))),
        "baseline_xctest_cases_started": len(set(re.findall(r"Test Case '(.+?)' started", baseline))),
        "baseline_swift_testing_tests_passed": len(set(re.findall(r"Test (\S+\(\)) passed", baseline))),
        "kinds_of_line_in_the_results_file": sorted({line["kind"] for line in lines}),
        "lines_marked_as_a_rerun": len(reruns),
        "every_planned_mutant_has_one_result": planned == got and len(set(got)) == len(got),
        "mutants": [],
    })
    for m in mutants:
        line, want, why = expected_class(source, m)
        cls = trial.classify(m)
        rec["mutants"].append({
            "line": m["line"], "source": line, "operator": m["mutationOperatorId"],
            "before": m["snapshot"]["before"], "after": m["snapshot"]["after"],
            "outcome": m["outcome"], "activated": m.get("activated"), "ended_by": m["endedBy"],
            "left_out_with_others": m.get("leftOutWithOthers"), "duration_s": round(m["durationSeconds"], 1),
            # The file has one bucket for "does not compile" and "could not be run". The log says which.
            "log_says_it_does_not_compile": ("taken out of the build, as it doesn't compile" in trial.plain(logs / m["log"])
                                             if m["outcome"] == "buildError" and m.get("log") else None),
            "class": cls, "expected": want, "because": why,
            "agrees": None if want is None else reduce(cls) == want})
    judged = [m for m in rec["mutants"] if m["agrees"] is not None]
    rec["agree"] = f"{sum(m['agrees'] for m in judged)} of {len(judged)} with an expectation, of {len(mutants)} mutants"
    OUT.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n")
    for m in rec["mutants"]:
        print(f"{m['line']:>3} {m['source']:<22} {m['before']} -> {m['after']} | {m['class']} | "
              f"expected {m['expected']} | {m['agrees']}")
    print(json.dumps({k: v for k, v in rec.items() if k != "mutants"}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
