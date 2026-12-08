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
tool really makes. A mutant the expectations do not cover is listed as such,
not fitted in afterwards.

An expectation is a class and the witness that has to be there for it: for a
mutant that does not compile, the tool's log has to say so; for a kill, the
log has to show the failed assertion; for `pick`, both a failed assertion
and a process ended by a signal. Agreement needs the class and the witness.
No tally is given unless the run finished as one whole session with exactly
one result for every listed mutant.

The package is tested twice: with the tool's default settings, and with
`--no-stop-at-first-failure`, which is how the wrapper will run it.

    fixture.py            make the package, run the tool twice, write fixture-run.json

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
    .testTarget(name: "LibCrashTests", dependencies: ["Lib"]),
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

public func pick(_ n: Int) -> Int {
  n - 1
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
  func testPick() { XCTAssertEqual(pick(1), 0) }
}
"""
# A second XCTest target, so one mutant can fail an assertion in one bundle and crash another.
CRASH_TESTS = """import XCTest
import Lib
final class LibCrashTests: XCTestCase {
  func testPickAsIndex() { XCTAssertEqual([10][pick(1)], 10) }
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
NO_COMPILE = "does not compile"
BOTH = "killed, by a failed assertion and by a crash"
# (source line, text before, text after) -> what the source dictates, and why.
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
    ("n - 1", "-", "+"): (BOTH, "pick(1) is 2: testPick's assertion fails, and [10][2] in the other bundle traps"),
    ("n - 1", "n - 1", "0"): (SURVIVED, "pick(1) is 0 either way, and no test calls it with anything else"),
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
    (PROJECT / "Tests/LibCrashTests").mkdir(parents=True)
    (PROJECT / "Tests/LibCrashTests/LibCrashTests.swift").write_text("import XCTest\n")
    (WORK / "conf.yml").write_text(CONFIG)
    git("init", "-q")
    git("add", "-A")
    git("commit", "-q", "-m", "base")
    (PROJECT / "Sources/Lib/Lib.swift").write_text(LIB)
    (PROJECT / "Tests/LibTests/LibTests.swift").write_text(XCTESTS)
    (PROJECT / "Tests/LibSwiftTests/LibSwiftTests.swift").write_text(SWIFT_TESTS)
    (PROJECT / "Tests/LibCrashTests/LibCrashTests.swift").write_text(CRASH_TESTS)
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


ASSERTION = re.compile(r"error: -\\[.+\\] : |recorded an issue")
SIGNAL = re.compile(r"exited with unexpected signal|Fatal error")


def judge(want, m, log):
    """Does this result line, with its log, show what the source dictates? Returns (agrees, what was seen)."""
    cls = trial.classify(m)
    seen = {"a_failed_assertion": bool(ASSERTION.search(log)), "a_crash": bool(SIGNAL.search(log)),
            "says_it_does_not_compile": "taken out of the build, as it doesn't compile" in log}
    if want == KILLED:  # nothing in these tests can crash, so the kill has to be a failed assertion
        ok = cls == "killed, labelled a failed test, its code ran" and seen["a_failed_assertion"] and not seen["a_crash"]
    elif want == BOTH:  # whichever label the tool gives; the point is to see which
        ok = cls.startswith("killed, labelled") and cls.endswith("its code ran")
    elif want == SURVIVED:
        ok = cls == SURVIVED and not seen["a_failed_assertion"] and not seen["a_crash"]
    elif want == NOT_RUN:
        ok = cls == NOT_RUN
    elif want == TIMED_OUT:
        ok = cls.startswith("timed out")
    elif want == NO_COMPILE:  # the file has one bucket for build errors; the log has to say which
        ok = cls == "not tested, build error" and seen["says_it_does_not_compile"]
    else:
        ok = None
    return ok, cls, seen


def one_run(name, flags, plan):
    code, secs, timed_out, text = tool("run", ["--workers", "1", "--keep-all-logs", *flags], f"run-{name}.out")
    found = re.search(r"^Results file: (.+)/results\.jsonl$", text, re.M)
    rec = {"flags": flags, "exit_status": code, "timed_out": timed_out, "wall_s": secs, "listed": len(plan),
           "what_the_tool_said_about_the_build": [line.strip() for line in text.splitlines()
                                                  if line.strip().startswith(("🔁", "⚠"))]}
    if code or timed_out or not found:
        rec["agree"] = "no tally: the run did not finish with a results file"
        return rec
    logs = Path(found.group(1))
    lines = [json.loads(line) for line in (logs / "results.jsonl").read_text().splitlines()]
    kinds = [line["kind"] for line in lines]
    mutants = sorted((m for m in lines if m["kind"] == "mutant"),
                     key=lambda m: (m["line"], m["column"], m["mutationOperatorId"]))
    identity = lambda path, line, column, op, snap: (path, line, column, op, snap["before"], snap["after"])
    listed = sorted(identity(m["filePath"], m["position"]["line"], m["position"]["column"], m["mutationOperatorId"],
                             m["snapshot"]) for m in plan)
    got = sorted(identity(m["path"], m["line"], m["column"], m["mutationOperatorId"], m["snapshot"]) for m in mutants)
    whole = (kinds[0] == "header" and kinds[-1] == "end" and kinds.count("header") == 1 and kinds.count("end") == 1
             and set(kinds) == {"header", "mutant", "end"} and lines[-1]["reason"] == "finished"
             and lines[-1]["recorded"] == len(mutants) and listed == got and len(set(got)) == len(got)
             and not any("rerun" in m or "reusedFrom" in m for m in mutants)
             and all(m.get("log") and (logs / m["log"]).exists() for m in mutants))
    header, source = lines[0], LIB.split("\n")
    baseline = trial.plain(logs / "baseline run.log")
    rec.update({
        "baseline_s": round(header["baselineSeconds"], 1), "timeout_s": round(header["timeoutSeconds"], 1),
        "stops_at_first_failure": header["stopsAtFirstFailure"],
        "failed_builds_before_the_baseline": len(list(logs.glob("failed build *.log"))),
        "baseline_xctest_cases_started": len(set(re.findall(r"Test Case '(.+?)' started", baseline))),
        "baseline_swift_testing_tests_passed": len(set(re.findall(r"Test (\S+\(\)) passed", baseline))),
        "one_whole_session_with_one_result_per_listed_mutant": whole, "mutants": [],
    })
    for m in mutants:
        line, want, why = expected_class(source, m)
        ok, cls, seen = judge(want, m, trial.plain(logs / m["log"])) if m.get("log") and (logs / m["log"]).exists() \
            else (None, trial.classify(m), None)
        rec["mutants"].append({
            "line": m["line"], "source": line, "operator": m["mutationOperatorId"],
            "before": m["snapshot"]["before"], "after": m["snapshot"]["after"],
            "outcome": m["outcome"], "activated": m.get("activated"), "ended_by": m["endedBy"],
            "exit_status": m.get("exitStatus"), "left_out_with_others": m.get("leftOutWithOthers"),
            "duration_s": round(m["durationSeconds"], 1), "class": cls, "log_shows": seen,
            "expected": want, "because": why, "agrees": ok})
    judged = [m for m in rec["mutants"] if m["agrees"] is not None]
    rec["agree"] = (f"{sum(m['agrees'] for m in judged)} of {len(judged)} with an expectation, of {len(mutants)} mutants"
                    if whole else "no tally: not one whole session with one result per listed mutant")
    return rec


def main():
    make()
    code, _, _, text = tool("mutate-without-running", [], "plan.out")
    if code:
        sys.exit("the tool could not list the mutants; see plan.out")
    plan = [m for f in json.loads((PROJECT / "muter-mappings.json").read_text())["mappings"] for m in f["mappings"]]
    (PROJECT / "muter-mappings.json").rename(WORK / "plan.json")
    source = LIB.split("\n")
    uncovered = [m for m in plan if (source[m["position"]["line"] - 1].strip(), m["snapshot"]["before"],
                                     m["snapshot"]["after"]) not in EXPECTED]
    out = {"listed": len(plan), "expectations": len(EXPECTED), "listed_mutants_without_an_expectation": len(uncovered)}
    if "--list" in sys.argv:
        for m in plan:
            key = (source[m["position"]["line"] - 1].strip(), m["snapshot"]["before"], m["snapshot"]["after"])
            print(m["position"]["line"], m["mutationOperatorId"], key, "->", EXPECTED.get(key, "NO EXPECTATION"))
        print(out)
        return
    for name, flags in (("default settings", []), ("with --no-stop-at-first-failure", ["--no-stop-at-first-failure"])):
        out[name] = one_run(name.split()[-1].strip("-"), flags, plan)
        for m in out[name].get("mutants", []):
            print(f"{m['line']:>3} {m['source']:<20} {m['before']} -> {m['after']} | {m['class']} | "
                  f"expected {m['expected']} | {m['agrees']}")
        print(name, "|", out[name]["agree"], "|", out[name]["what_the_tool_said_about_the_build"][:2], flush=True)
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
