#!/usr/bin/env python3
"""One set of checks for telltale as it is: run it after any change to the tool.

    swift build -j 4
    python3 regression/run.py run --tool <swift-mutator>              # the whole set, 84 cases
    python3 regression/run.py run --tool <swift-mutator> fail-before  # the cases of one part
    python3 regression/run.py run fail-before/printed-skip            # one case, or several
    python3 regression/run.py record --tool <swift-mutator> [parts or cases]
    python3 regression/run.py list

`run` makes each case's package, runs telltale on it and compares every output
with the file under regression/expected/ byte for byte. It ends with 0 only if
every case it ran is as expected. A case that cannot be run is unknown, with
its reason, and the run then ends with 1. `record` runs the same cases and
writes their files under regression/expected/ again: it is the only command
that writes there, and what it changes is to be read in `git diff` before it is
committed. It ends with 0 only if every case it ran was recorded. `list` names
the parts and the cases.

A case of telltale may name, in its definition below (`log_holds`), a piece of
text that its log must hold, the same on any machine. A case whose expected
files hold nothing of the tool but its exit status must name one, since an exit
status alone is given by many errors: in `run` such a case is as expected only
if its log holds the piece, and `record` records it only then. A case whose log
does not hold its piece differs, and one that should name a piece and names none
is unknown; neither is recorded.

A case is unknown, and is not recorded, when its command does not end by
itself: when it is ended by a signal, which is named, or by the time limit of
CASE_TIMEOUT seconds. Each case's command runs in a process group of its own,
and at the time limit the whole group is ended. A case is unknown too when its
package cannot be made; the run then goes on with the other cases.

Only one `run` or `record` goes at a time in one checkout: each holds a lock on
.work/regression/lock for the whole run, and one that finds it held prints why
and ends with 1 without running or judging any case.

The parts are fail-before, mutants, receipt and commands. A receipt is made
from the outputs of a mutants case and a fail-before case of this run, or of
one of the two alone, so asking for a receipt runs those cases too, and
they are counted. One receipt, mixed-line, is made instead from a pair of
made-up outputs kept under regression/inputs/receipt/mixed-line/, written by
hand to be what the two checks could write for one commit: it runs no other
case and needs no mutation tool. Of each receipt, what `telltale annotations
--receipt receipt.json` prints on standard output is an output of the case
too, the file `annotations`; if it does not end with 0, the file ends with a
line that says with which status it ended.

One case of fail-before, printed-noticed-with-times, runs the check with
--times. Its outputs are compared with the expected files of the case of
the same package without it, fail-before/printed-noticed, and it has no
expected files of its own: nothing is recorded for it, and `record` judges
it as `run` does. The times file is not compared by bytes, since its seconds
are of the run: the case is as expected only if the file is there, is of
the schema telltale.failBeforeTimes/0, has the parts the case names, by name
and how many of each, from what the check goes through for that package,
with what is left over last, each part's seconds and the whole's a number of
0 or more, and its parts sum to the whole to within a hundredth of a second.

It needs a Swift toolchain on PATH, a build of telltale (by default
.build/debug/telltale of the checkout this file is in, or --telltale <file>),
and, for the cases of `telltale mutants` that use it and the receipts made
from them, the SwiftMutator binary that step 2 of Phase 1 pinned, given with
--tool (experiments/phase1-step2/REPORT.md says how it is built). The cases
of a stand-in for that tool (stand_in.py, stand_in_lists.py and
stand_in_waits.py) need no path, and nor does the receipt of kept inputs. A case of the part commands
is as expected when its command ends with 0, and differs otherwise, with one
exception: when experiments/phase3-step9/accept.py ends with 1 and its own
lines say that no expectation of its own is not met and at least one is
unknown, the case is unknown, with its last line as the reason. Nothing but
exit status 0 is as expected. The case of accept.py runs it in full, swift
test -j 4 of this checkout included; it needs cmark-gfm on PATH (without it
the case is unknown and is not run) and macOS's sandbox-exec (where that
cannot be used, the case is unknown by accept.py's own lines). The command
cases can only use the checkout's own build of telltale: if --telltale names
another file (resolved paths are compared), each command case is unknown and
is not run. It needs no
network, no clone of another package, and nothing under .work/ that it does
not make itself. Its work folder is .work/regression/ of this checkout: the
made packages, each case's work folder and outputs, and last-run.json, which
holds each case's result, its time and the sha256 of each of its outputs.

Some cases of fail-before and mutants say whether anything is to be built in
them (`builds`), and are judged by that too. In them the first `swift` on PATH
is a script this makes (SWIFT_LOG_SCRIPT), which adds a line for each command
it is given to swift-commands.txt in the case's folder, before it starts it,
and then becomes the real one. The mutation tool gets its `swift` from telltale,
so what it starts is seen too. Where nothing is to be built, no command may
have been started but those that read the package's manifest or the toolchain's
version (`swift package describe`, `swift package dump-package`, `swift
--version`), and no compiled module may be in the case's folder; where
something is, `swift test` must have been started. So
that no build and no run of the tests was started is seen from the commands,
and not from what telltale says of itself.

The cases of a time limit (`limit`) run the check with --time-limit, and have
stand_in_waits.py in the place of both `swift` and the mutation tool: nothing is
built, and one command, the one the case names, does not end. So the step the
limit falls in does not rest on how fast the machine is, as long as what comes
before it, git's commands and some starts of Python, takes less than the limit.
They are judged too by what was started (`waiting`): as many processes as the case
names have written down their ids, half of them in a process group of their own,
and none of them runs any more; and with a limit of 0 no command of `swift` was
started at all.

The packages' commits are the same on any machine: their author, committer,
dates and messages are fixed, and git runs with no system or user
configuration, no user's file of ignores or attributes, and a home folder and
a configuration folder that are a new empty folder under the work folder. One
thing is set aside when outputs are compared: the hash of the mutation tool's
binary, which is of the machine's own build (see `set_aside` below). It imports
no runner under experiments/; two of them are run as commands.
"""
import errno
import fcntl
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
WORK = ROOT / ".work" / "regression"
EXPECTED = HERE / "expected"
TOOLCHAIN = EXPECTED / "toolchain.txt"
STAND_INS = {"stand-in": HERE / "stand_in.py", "stand-in for lists": HERE / "stand_in_lists.py",
             "stand-in that waits": HERE / "stand_in_waits.py"}
DEFAULT_TELLTALE = ROOT / ".build" / "debug" / "telltale"
CASE_TIMEOUT = 1800
PARTS = ["fail-before", "mutants", "receipt", "commands"]


# ---------------------------------------------------------------------------
# The made packages. Each is a list of commits, each commit the files it
# writes. The texts are those of the runners of the steps named, copied, so
# that the packages are the ones those steps ran.
# ---------------------------------------------------------------------------

# Step 2 of Phase 1: the package that has each outcome of a mutant.
FIXTURE_MANIFEST = """// swift-tools-version:6.0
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
FIXTURE_LIB = """public struct Rank {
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
FIXTURE_XCTESTS = """import XCTest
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
FIXTURE_CRASH_TESTS = """import XCTest
import Lib
final class LibCrashTests: XCTestCase {
  func testPickAsIndex() { XCTAssertEqual([10][pick(1)], 10) }
}
"""
FIXTURE_SWIFT_TESTS = """import Testing
import Lib
@Test func totals() { #expect(total(2, 3) == 5) }
"""
FIXTURE = [
    ("base", {"Package.swift": FIXTURE_MANIFEST, ".gitignore": ".build/\n", "Sources/Lib/Lib.swift": "// Nothing yet.\n",
              "Tests/LibTests/LibTests.swift": "import XCTest\n", "Tests/LibSwiftTests/LibSwiftTests.swift": "import Testing\n",
              "Tests/LibCrashTests/LibCrashTests.swift": "import XCTest\n"}),
    ("change", {"Sources/Lib/Lib.swift": FIXTURE_LIB, "Tests/LibTests/LibTests.swift": FIXTURE_XCTESTS,
                "Tests/LibSwiftTests/LibSwiftTests.swift": FIXTURE_SWIFT_TESTS,
                "Tests/LibCrashTests/LibCrashTests.swift": FIXTURE_CRASH_TESTS}),
]
# Step 3 of Phase 1: the fixture with one test that cannot pass, in a third commit.
FAILING = FIXTURE + [("a test that fails", {"Tests/LibTests/LibTests.swift": FIXTURE_XCTESTS.replace(
    "XCTAssertEqual(countUp(to: 3), 3)", "XCTAssertEqual(countUp(to: 3), 4)")})]

# Step 4 of Phase 1: line coverage. Three packages of one manifest.
EARLY_MANIFEST = """// swift-tools-version:6.0
import PackageDescription
let package = Package(
  name: "Early",
  targets: [.target(name: "Lib"), .testTarget(name: "LibTests", dependencies: ["Lib"])]
)
"""
EARLY_LIB = """public func plainEarly(_ value: Int) -> Int {
  if value == 0 { return 42 }
  return value + 1
}

@_alwaysEmitIntoClient
public func clientEarly(_ value: Int) -> Int {
  if value == 0 { return 42 }
  return value + 1
}

@_alwaysEmitIntoClient
public func clientWhole(_ a: Int, _ b: Int) -> Int {
  a + b
}

@inlinable
public func inlinableEarly(_ value: Int) -> Int {
  if value == 0 { return 42 }
  return value + 1
}

public func unreached(_ x: Int) -> Int {
  x + 1
}

@_alwaysEmitIntoClient
public func clientUnreached(_ x: Int) -> Int {
  x + 1
}
"""
EARLY_TESTS = """import XCTest
import Lib
final class LibTests: XCTestCase {
  func testPlainEarly() { XCTAssertEqual(plainEarly(0), 42) }
  func testClientEarly() { XCTAssertEqual(clientEarly(0), 42) }
  func testClientWhole() { XCTAssertEqual(clientWhole(2, 3), 5) }
  func testInlinableEarly() { XCTAssertEqual(inlinableEarly(0), 42) }
}
"""
# A line that starts inside code that did not run and goes on with code that did.
RESUMED_LIB = """public func seed() -> Int { 3 }
public func suffix(_ left: Bool, _ n: Int) -> Int {
  _ = left && (
    seed() == 0
  ); return n + 45
}
"""
RESUMED_TESTS = """import XCTest
import Lib
final class LibTests: XCTestCase {
  func testSuffixRuns() { _ = suffix(false, 2) }
  func testSeed() { XCTAssertEqual(seed(), 3) }
}
"""
# Code that runs at another time than the code it is written in: a capture list.
CAPTURE_LIB = """public func keep(_ n: Int) -> Int { n }
public func make(_ n: Int) -> () -> Int {
  return { [
    x = keep(n + 10)
  ] in
    x
  }
}
"""
CAPTURE_TESTS = """import XCTest
import Lib
final class LibTests: XCTestCase {
  func testMake() { _ = make(2) }
  func testKeep() { XCTAssertEqual(keep(1), 1) }
}
"""


def step4_package(lib, tests):
    return [("base", {"Package.swift": EARLY_MANIFEST, ".gitignore": ".build/\n", "Sources/Lib/Lib.swift": "// Nothing yet.\n",
                      "Tests/LibTests/LibTests.swift": "import XCTest\n"}),
            ("change", {"Sources/Lib/Lib.swift": lib, "Tests/LibTests/LibTests.swift": tests})]


# Step 5 of Phase 1: fail-before's first made cases.
MADE_MANIFEST = """// swift-tools-version:6.0
import PackageDescription
let package = Package(
  name: "Made",
  targets: [
    .target(name: "Lib"),
    .testTarget(name: "LibTests", dependencies: ["Lib"]),
    .testTarget(name: "OtherTests", dependencies: ["Lib"]),
  ]
)
"""
MADE_LIB = "public func twice(_ x: Int) -> Int { x + x }\n"
MADE_LIB_TESTS = """import XCTest
import Lib
final class LibTests: XCTestCase {
  func testTwice() { XCTAssertEqual(twice(2), 4) }
}
"""
MADE_OTHER_TESTS = """import XCTest
import Lib
final class OtherTests: XCTestCase {
  func testTwiceOfNothing() { XCTAssertEqual(twice(0), 0) }
}
"""
MADE_BASE = {"Package.swift": MADE_MANIFEST, ".gitignore": ".build/\n", "Sources/Lib/Lib.swift": MADE_LIB,
             "Tests/LibTests/LibTests.swift": MADE_LIB_TESTS, "Tests/OtherTests/OtherTests.swift": MADE_OTHER_TESTS}
MADE_THRICE = MADE_LIB + "public func thrice(_ x: Int) -> Int { x + x + x }\n"
MADE_AGAIN = MADE_LIB_TESTS.replace("}\n}", "}\n  func testTwiceAgain() { XCTAssertEqual(twice(3), 6) }\n}")
MADE_CHANGES = {  # name: (what the change writes, the arguments after `swift test`)
    # A test that cannot pass, added with a change to the source and one to the manifest.
    "failing-with": ({"Package.swift": MADE_MANIFEST + "// One target and its tests.\n", "Sources/Lib/Lib.swift": MADE_THRICE,
                      "Tests/LibTests/LibTests.swift": MADE_LIB_TESTS.replace("XCTAssertEqual(twice(2), 4)", "XCTAssertEqual(twice(2), 5)")}, []),
    # The change touches OtherTests, and the filter leaves OtherTests out.
    "tests-not-run": ({"Sources/Lib/Lib.swift": MADE_THRICE,
                       "Tests/OtherTests/OtherTests.swift": MADE_OTHER_TESTS.replace("twice(0), 0)", "twice(0), 0); XCTAssertEqual(twice(1), 2)")},
                      ["--filter", r"^LibTests\."]),
    # A new source file, and a test that uses it.
    "added-file": ({"Sources/Lib/New.swift": "public func neu() -> Int { 1 }\n",
                    "Tests/LibTests/LibTests.swift": MADE_LIB_TESTS.replace("}\n}", "}\n  func testNeu() { XCTAssertEqual(neu(), 1) }\n}")}, []),
    # The change adds a test to a file, and the filter runs the file's other test only.
    "one-left-out": ({"Sources/Lib/Lib.swift": MADE_THRICE, "Tests/LibTests/LibTests.swift": MADE_AGAIN},
                     ["--filter", r"^LibTests\.LibTests/testTwice$"]),
    # Only a test file.
    "tests-only": ({"Tests/LibTests/LibTests.swift": MADE_AGAIN}, []),
}

# Steps 6 to 9 of Phase 1: fail-before as it reads the test runner's report.
PRINTED_MANIFEST = """// swift-tools-version:6.0
import PackageDescription
let package = Package(
  name: "Printed",
  targets: [
    .target(name: "Lib"),
    .testTarget(name: "LibTests", dependencies: ["Lib"]),
    .testTarget(name: "NewTests", dependencies: ["Lib"]),
  ]
)
"""
PRINTED_LIB = """public func twice(_ x: Int) -> Int { x + x }
public func half(_ x: Int) -> Int { x / 2 }
public func pick(_ items: [Int], _ index: Int) -> Int { items[index] }
public func ready() -> Bool { false }
"""
PRINTED_LIB_TESTS = """import XCTest
import Lib
final class LibTests: XCTestCase {
  func testTwice() { XCTAssertEqual(twice(2), 4) }
  func testOther() { XCTAssertEqual(twice(0), 0) }
}
"""
# Lines that read like the test runner's. None of them is true.
LINES = [
    "Test Case '-[LibTests.LibTests testOther]' failed (0.001 seconds).",
    "Test Case '-[LibTests.LibTests testGone]' started.",
    "\\u{2718} Test same() failed after 0.001 seconds with 1 issue.",
    "Test Case '-[LibTests.LibTests testHalfRoundsUp]' passed (0.001 seconds).",
]


def printing(lines):
    listed = ",\n    ".join(json.dumps(line).replace("\\\\u", "\\u") for line in lines)
    return f"""import XCTest
import Foundation
final class PrintingTests: XCTestCase {{
  func testPrints() {{
    for line in [
    {listed},
    ] {{
      print(line)
      FileHandle.standardError.write(Data((line + "\\n").utf8))
    }}
  }}
}}
"""


NEW_TESTS = """import Testing
import Lib
import Foundation
@Suite struct First {
  @Test func same() { #expect(twice(1) == 2) }
}
@Suite struct Second {
  @Test func same() { #expect(twice(3) == 6) }
  @Test func prints() {
    print("\\u{2718} Test same() failed after 0.001 seconds with 1 issue.")
    print("Test Case '-[LibTests.LibTests testOther]' failed (0.001 seconds).")
  }
}
"""
PRINTED_BASE = {"Package.swift": PRINTED_MANIFEST, ".gitignore": ".build/\n", "Sources/Lib/Lib.swift": PRINTED_LIB,
                "Tests/LibTests/LibTests.swift": PRINTED_LIB_TESTS, "Tests/LibTests/PrintingTests.swift": printing(LINES),
                "Tests/NewTests/NewTests.swift": NEW_TESTS}
ROUNDS_UP = PRINTED_LIB.replace("{ x / 2 }", "{ (x + 1) / 2 }")
SAFE_PICK = PRINTED_LIB.replace("{ items[index] }", "{ items.indices.contains(index) ? items[index] : 0 }")
UNUSED = PRINTED_LIB + "public func thrice(_ x: Int) -> Int { x + x + x }\n"
HALF_TEST = "}\n  func testHalfRoundsUp() { XCTAssertEqual(half(3), 2) }\n}"
WHEN_READY = "testWhenReady"
SKIPPED_LINE = f"Test Case '-[LibTests.LibTests {WHEN_READY}]' skipped (0.001 seconds)."
LEAVES = "import Foundation\n" + PRINTED_LIB + "public func leave() { exit(0) }\n"
IN_LIBRARY = "import Testing\n" + PRINTED_LIB + "@Test func inLibrary() { #expect(twice(2) == EXPECTED) }\n"
EXTRA = "@Suite struct First {\n  @Test func extra() { #expect(twice(2) == 4) }"
ODD = """}
  func
    testSplit() { XCTAssertEqual(twice(3), 6) }
  func `testQuoted`() { XCTAssertEqual(twice(3), 6) }
  func /* note */ testNoted() { XCTAssertEqual(twice(3), 6) }
  func test🚀() { XCTAssertEqual(twice(3), 6) }
  @objc(testLegacy) func checkLegacy() { XCTAssertEqual(twice(3), 6) }
}"""
NESTED = "\nenum Outer {\n  final class Inner: XCTestCase {\n    func testNested() { XCTAssertEqual(twice(1), 2) }\n  }\n}\n"
SUPPORT_MANIFEST = PRINTED_MANIFEST.replace(
    '.testTarget(name: "LibTests", dependencies: ["Lib"]),',
    '.target(name: "Support", dependencies: ["Lib"]),\n    .testTarget(name: "LibTests", dependencies: ["Lib", "Support"]),')
ROOT_CASE = """import XCTest
open class RootCase: XCTestCase {
  public func check(_ one: Int, _ other: Int) { XCTAssertEqual(one, other) }
}
"""
SHARED = "import Lib\nopen class SharedChecks: RootCase {\n  public func testShared() { check(twice(2), EXPECTED) }\n}\n"
LOCAL = PRINTED_LIB_TESTS.replace("import Lib\n", "import Lib\nimport Support\n") + "final class LocalChecks: SharedChecks {}\n"
ACROSS_MANIFEST = PRINTED_MANIFEST.replace(
    '.testTarget(name: "LibTests", dependencies: ["Lib"]),',
    '.target(name: "Base"),\n    .target(name: "Checks", dependencies: ["Lib", "Base"]),\n'
    '    .testTarget(name: "LibTests", dependencies: ["Lib", "Checks"]),')
ACROSS_SHARED = SHARED.replace("import Lib\n", "import Lib\nimport Base\n")
FIXTURE_FILE = "Fixtures/expected.txt"
SNAPSHOT = """}
  func testSnapshot() throws {
    let root = URL(fileURLWithPath: #filePath).deletingLastPathComponent().deletingLastPathComponent().deletingLastPathComponent()
    let expected = try String(contentsOf: root.appendingPathComponent("Fixtures/expected.txt"), encoding: .utf8)
    XCTAssertEqual(expected.trimmingCharacters(in: .whitespacesAndNewlines), String(twice(2)))
  }
}"""
WITH_FIXTURE = {**PRINTED_BASE, FIXTURE_FILE: "5\n", "Tests/LibTests/LibTests.swift": PRINTED_LIB_TESTS.replace("}\n}", SNAPSHOT)}
ROOT_MANIFEST = """// swift-tools-version:6.0
import PackageDescription
let package = Package(
  name: "Printed",
  targets: [
    .target(name: "Lib"),
    .testTarget(name: "RootTests", dependencies: ["Lib"], path: ".", sources: ["RootTests"]),
  ]
)
"""
ROOT_TESTS = "import XCTest\nimport Lib\nfinal class RootTests: XCTestCase {\n  func testTwice() { XCTAssertEqual(twice(2), 4) }\n}\n"

# name: (the base commit's files, what the change writes, the arguments after `swift test`)
PRINTED = {
    # Step 6. A change no test notices.
    "printed-quiet": (PRINTED_BASE, {"Sources/Lib/Lib.swift": UNUSED}, []),
    # Step 6. A change that one XCTest test and one Swift Testing test notice.
    "printed-noticed": (PRINTED_BASE, {"Sources/Lib/Lib.swift": ROUNDS_UP,
                                       "Tests/LibTests/LibTests.swift": PRINTED_LIB_TESTS.replace("}\n}", HALF_TEST),
                                       "Tests/NewTests/NewTests.swift": NEW_TESTS.replace(
                                           "@Suite struct First {", "@Suite struct First {\n  @Test func rounds() { #expect(half(5) == 3) }")}, []),
    # Step 6. One XCTest test notices the change, and a printed line says it was skipped.
    "printed-skip": (PRINTED_BASE, {"Sources/Lib/Lib.swift": ROUNDS_UP,
                                    "Tests/LibTests/LibTests.swift": PRINTED_LIB_TESTS.replace("}\n}", HALF_TEST),
                                    "Tests/LibTests/PrintingTests.swift": printing(
                                        LINES[:3] + ["Test Case '-[LibTests.LibTests testHalfRoundsUp]' skipped (0.001 seconds)."])}, []),
    # Step 6. Without the change an XCTest test dies.
    "crash-xctest": (PRINTED_BASE, {"Sources/Lib/Lib.swift": SAFE_PICK,
                                    "Tests/LibTests/LibTests.swift": PRINTED_LIB_TESTS.replace(
                                        "}\n}", "}\n  func testPickOutside() { XCTAssertEqual(pick([1], 5), 0) }\n}")}, []),
    # Step 6. Without the change a Swift Testing test dies.
    "crash-swift-testing": (PRINTED_BASE, {"Sources/Lib/Lib.swift": SAFE_PICK,
                                           "Tests/NewTests/NewTests.swift": NEW_TESTS.replace(
                                               "@Suite struct First {", "@Suite struct First {\n  @Test func outside() { #expect(pick([1], 5) == 0) }")}, []),
    # Step 6. Two Swift Testing tests named same(), in two suites. Only First's notices the change.
    "same-name": (PRINTED_BASE, {"Sources/Lib/Lib.swift": ROUNDS_UP,
                                 "Tests/NewTests/NewTests.swift": NEW_TESTS.replace(
                                     "@Test func same() { #expect(twice(1) == 2) }",
                                     "@Test func same() { #expect(twice(1) == 2); #expect(half(3) == 2) }")}, []),
    # Step 6. The change adds a test that always skips itself, and no test notices the change.
    "skips-itself": (PRINTED_BASE, {"Sources/Lib/Lib.swift": UNUSED,
                                    "Tests/LibTests/LibTests.swift": PRINTED_LIB_TESTS.replace(
                                        "}\n}", "}\n  func testLater() throws { throw XCTSkip(\"not yet\") }\n}")}, []),
    # Step 6, after review. A test that passes with the change and skips itself without it.
    "skips-without": (PRINTED_BASE, {"Sources/Lib/Lib.swift": PRINTED_LIB.replace("{ false }", "{ true }"),
                                     "Tests/LibTests/LibTests.swift": PRINTED_LIB_TESTS.replace(
                                         "}\n}", "}\n  func testWhenReady() throws { try XCTSkipUnless(ready()); XCTAssertTrue(ready()) }\n}")}, []),
}
PRINTED.update({
    # Step 7. As skips-without, and a test prints in both runs that the test was skipped.
    "skips-without-printed": (PRINTED_BASE, {**PRINTED["skips-without"][1],
                                             "Tests/LibTests/PrintingTests.swift": printing(LINES + [SKIPPED_LINE])}, []),
    # Step 7. Without the change, the code under test ends the process before the test's assertion.
    "exits-early": ({**PRINTED_BASE, "Sources/Lib/Lib.swift": LEAVES},
                    {"Sources/Lib/Lib.swift": LEAVES.replace("{ exit(0) }", "{ }"),
                     "Tests/LibTests/LibTests.swift": PRINTED_LIB_TESTS.replace(
                         "}\n}", "}\n  func testLeaves() { leave(); XCTAssertEqual(twice(1), 2) }\n}")}, []),
    # Step 7. `func` and the test's name on two lines, and a filter that leaves that test out.
    "split-declaration": (PRINTED_BASE, {"Sources/Lib/Lib.swift": UNUSED,
                                         "Tests/LibTests/LibTests.swift": PRINTED_LIB_TESTS.replace(
                                             "}\n}", "}\n  func\n    testSplit() { XCTAssertEqual(twice(3), 6) }\n}")},
                          ["--filter", r"LibTests\.LibTests/test(Twice|Other)$"]),
    # Step 7, after review. A Swift Testing test declared in the code under test, which the change rewrites.
    "tests-in-library": ({**PRINTED_BASE, "Sources/Lib/Lib.swift": IN_LIBRARY.replace("EXPECTED", "5")},
                         {"Sources/Lib/Lib.swift": IN_LIBRARY.replace("EXPECTED", "4")}, []),
    # Step 8. The change adds a Swift Testing test, and no test notices the change.
    "st-touched": (PRINTED_BASE, {"Sources/Lib/Lib.swift": UNUSED,
                                  "Tests/NewTests/NewTests.swift": NEW_TESTS.replace("@Suite struct First {", EXTRA)}, []),
    # Step 8. The change of st-touched, with a filter that runs one suite of the two.
    "st-left-out": (PRINTED_BASE, {"Sources/Lib/Lib.swift": UNUSED,
                                   "Tests/NewTests/NewTests.swift": NEW_TESTS.replace("@Suite struct First {", EXTRA)},
                    ["--filter", r"NewTests\.First"]),
    # Step 8. Five tests declared in ways the reading of text missed, and a filter that leaves them out.
    "odd-declarations": (PRINTED_BASE, {"Sources/Lib/Lib.swift": UNUSED,
                                        "Tests/LibTests/LibTests.swift": PRINTED_LIB_TESTS.replace("}\n}", ODD)},
                         ["--filter", r"LibTests\.(LibTests/test(Twice|Other)|PrintingTests/testPrints)$"]),
    # Step 8. A test case class nested in a type.
    "nested-class": (PRINTED_BASE, {"Sources/Lib/Lib.swift": UNUSED, "Tests/LibTests/LibTests.swift": PRINTED_LIB_TESTS + NESTED}, []),
    # Step 8, after review. The change of st-touched, with Swift Testing switched off.
    "st-switched-off": (PRINTED_BASE, {"Sources/Lib/Lib.swift": UNUSED,
                                       "Tests/NewTests/NewTests.swift": NEW_TESTS.replace("@Suite struct First {", EXTRA)},
                        ["--disable-swift-testing"]),
    # Step 8, after review. A test case class in a support library, which a test target's class inherits from.
    "inherited-in-support": ({**PRINTED_BASE, "Package.swift": SUPPORT_MANIFEST, "Sources/Support/Root.swift": ROOT_CASE,
                              "Sources/Support/Shared.swift": SHARED.replace("EXPECTED", "5"), "Tests/LibTests/LibTests.swift": LOCAL},
                             {"Sources/Support/Shared.swift": SHARED.replace("EXPECTED", "4")}, []),
    # Step 8, after a second review. The same, with the class that imports XCTest in a target of its own.
    "inherited-across-targets": ({**PRINTED_BASE, "Package.swift": ACROSS_MANIFEST, "Sources/Base/Root.swift": ROOT_CASE,
                                  "Sources/Checks/Shared.swift": ACROSS_SHARED.replace("EXPECTED", "5"),
                                  "Tests/LibTests/LibTests.swift": LOCAL.replace("import Support\n", "import Checks\n")},
                                 {"Sources/Checks/Shared.swift": ACROSS_SHARED.replace("EXPECTED", "4")}, []),
    # Step 9. The change corrects a fixture outside the test target's folder and adds a function no test calls.
    "fixture-outside": (WITH_FIXTURE, {FIXTURE_FILE: "4\n", "Sources/Lib/Lib.swift": UNUSED}, []),
    # Step 9. The change corrects the fixture and nothing else.
    "fixture-alone": (WITH_FIXTURE, {FIXTURE_FILE: "4\n"}, []),
    # Step 9. A file that is nobody's, beside a test target at the root.
    "root-tests": ({"Package.swift": ROOT_MANIFEST, ".gitignore": ".build/\n", "Sources/Lib/Lib.swift": PRINTED_LIB,
                    "RootTests/RootTests.swift": ROOT_TESTS, "notes.txt": "first\n"},
                   {"notes.txt": "second\n", "Sources/Lib/Lib.swift": UNUSED}, []),
})
# Step 1 of Phase 4, after fault 5 of Q4 was seen to be caught only by one count in nested-class. With the
# change, the code under test ends the test's process with status 0 before the test's assertion, so XCTest
# never says that the test passed; without the change, that assertion fails.
STAYS = "import Foundation\n" + PRINTED_LIB + "public func leave() { }\n"
ENDS_EARLY_WITH = (
    {**PRINTED_BASE, "Sources/Lib/Lib.swift": STAYS},
    {"Sources/Lib/Lib.swift": LEAVES,
     "Tests/LibTests/LibTests.swift": PRINTED_LIB_TESTS.replace(
         "}\n}", "}\n  func testLeaves() { leave(); XCTAssertEqual(twice(1), 3) }\n}")})
# The order step 9 of Phase 1 ran them in.
STEP9_ORDER = ["printed-quiet", "printed-noticed", "printed-skip", "crash-xctest", "crash-swift-testing", "same-name",
               "skips-itself", "skips-without", "skips-without-printed", "exits-early", "split-declaration", "tests-in-library",
               "st-touched", "st-left-out", "odd-declarations", "nested-class", "st-switched-off", "inherited-in-support",
               "inherited-across-targets", "fixture-outside", "fixture-alone", "root-tests",
               "failing-with", "tests-not-run", "added-file", "tests-only", "one-left-out"]

# Step 3 of Phase 3: changes with nothing for the checks to look at, and two beside them.
NOTHING_MANIFEST = """// swift-tools-version:6.0
import PackageDescription
let package = Package(
  name: "Made",
  targets: [.target(name: "Lib"), .testTarget(name: "LibTests", dependencies: ["Lib"])]
)
"""
NOTHING_LIB = "public func twice(_ value: Int) -> Int {\n  value * 2\n}\n"
NOTHING_TESTS = "import XCTest\nimport Lib\nfinal class LibTests: XCTestCase {\n  func testTwice() { XCTAssertEqual(twice(2), 4) }\n}\n"
NOTHING_BASE = {"Package.swift": NOTHING_MANIFEST, ".gitignore": ".build/\n", "Sources/Lib/Lib.swift": NOTHING_LIB,
                "Tests/LibTests/LibTests.swift": NOTHING_TESTS, "notes.txt": "first\n"}
NOTHING = {  # name here: (its name in step 3 of Phase 3, what the base commit has that the others' does not, what the change writes)
    "p3-text-only": ("text-only", {}, {"notes.txt": "second\n"}),
    "p3-tests-only": ("tests-only", {}, {"Tests/LibTests/LibTests.swift": NOTHING_TESTS.replace(
        "}\n}", "}\n  func testTwiceAgain() { XCTAssertEqual(twice(3), 6) }\n}")}),
    "p3-comment-only": ("comment-only", {}, {"Sources/Lib/Lib.swift": "// Twice its argument.\n" + NOTHING_LIB}),
    "p3-source": ("source", {}, {"Sources/Lib/Lib.swift": NOTHING_LIB + "public func half(_ value: Int) -> Int {\n  value / 2\n}\n",
                                 "Tests/LibTests/LibTests.swift": NOTHING_TESTS.replace(
                                     "}\n}", "}\n  func testHalf() { XCTAssertEqual(half(4), 2) }\n}")}),
    "p3-broken-manifest": ("broken-manifest", {"Package.swift": NOTHING_MANIFEST.replace("targets: [", "targets: [[")},
                           {"notes.txt": "second\n"}),
}

# Step 4 of Phase 4: changes that look like changes of comments alone and are none, so that neither check may take
# them for one. What each change leaves out or adds that the rule looks for is in the unit tests, one by one, for both
# checks (Tests/TelltaleCoreTests/CommentsAloneTests.swift). These are the ones in which more than the text of one
# file decides, or a wrong answer would hide what a test notices.
HALF = "public func half(_ value: Int) -> Int {\n  value / 2\n}\n"
NOTED_LIB = NOTHING_LIB + 'public func note() -> String {\n  """\n  // FIRST\n  """\n}\n'
NOTED_TESTS = NOTHING_TESTS.replace("}\n}", "}\n  func testNote() { XCTAssertEqual(note(), \"// FIRST\") }\n}")
TEMPLATE = "Sources/Lib/Template.swift"
NOT_COMMENTS = {  # name: (what the base commit has that the others' does not, what the change writes, or removes with None)
    # A comment where a function was taken away: of the lines added, each is a comment.
    "comment-for-code": ({"Sources/Lib/Lib.swift": NOTHING_LIB + HALF},
                         {"Sources/Lib/Lib.swift": NOTHING_LIB + "// Halving is left to the caller.\n"}),
    # A line that starts with `//` and is a string's, with the test that reads the string.
    "comment-in-text": ({"Sources/Lib/Lib.swift": NOTED_LIB, "Tests/LibTests/LibTests.swift": NOTED_TESTS},
                        {"Sources/Lib/Lib.swift": NOTED_LIB.replace("FIRST", "second"),
                         "Tests/LibTests/LibTests.swift": NOTED_TESTS.replace("FIRST", "second")}),
    # A comment in a source, and beside it one in a Swift file that is a resource, which fail-before has to undo. The
    # other check looks at source lines only, and every one of them is a comment.
    "comment-beside-resource": ({"Package.swift": NOTHING_MANIFEST.replace(
                                     '.target(name: "Lib")', '.target(name: "Lib", resources: [.copy("Template.swift")])'),
                                 TEMPLATE: "let name = 1\n"},
                                {"Sources/Lib/Lib.swift": "// Twice its argument.\n" + NOTHING_LIB,
                                 TEMPLATE: "// A name.\nlet name = 1\n"}),
    # A source under another name, with a comment as all that differs in it.
    "comment-in-renamed": ({}, {"Sources/Lib/Lib.swift": None,
                                "Sources/Lib/Twice.swift": "// Twice its argument.\n" + NOTHING_LIB}),
}

# Step 4 of Phase 4: the package's tests write over its manifest, which then has the files under Sources/Extra as a
# target's. So the files are sorted otherwise after the first build than before it, and the first list, which was of the
# lines of Lib alone, is made again with those of Extra.
REWRITES = """import XCTest
import Lib
final class LibTests: XCTestCase {
  func testTwice() throws {
    let root = URL(fileURLWithPath: #filePath).deletingLastPathComponent().deletingLastPathComponent().deletingLastPathComponent()
    let manifest = root.appendingPathComponent("Package.swift")
    let text = try String(contentsOf: manifest, encoding: .utf8)
    if !text.contains("Extra") {
      let more = text.replacingOccurrences(of: "targets: [", with: "targets: [.target(name: \\"Extra\\"), ")
      try more.write(to: manifest, atomically: true, encoding: .utf8)
    }
    XCTAssertEqual(twice(2), 4)
  }
}
"""

# Step 4 of Phase 4: removed calls that no test notices. The mutation tool records each where it ends. The change alters
# the last line alone of one of them, behind a character of more than one byte, so that the call starts above the
# changed lines. The other function is new, and three calls in it end on one line: one is on that line alone, and the
# other two start further up, one of them below a comment.
CALLS_LIB = """public final class Log {
  public private(set) var lines: [String] = []
  public init() {}
  public func note(_ text: String, times: Int) {
    for _ in 0..<times { lines += [text] }
  }
  public func each(_ times: Int, _ body: () -> Void) {
    for _ in 0..<times { body() }
  }
}

public func greet(_ log: Log) {
  log.note(
    "h\u00e9llo", times: 1)
}
"""
CALLS_NESTED = """
public func nest(_ log: Log) {
  // Twice.
  log.each(2) {
    log.each(3) {
      log.note("one", times: 1)
    }
    log.each(3) {
      log.note("two", times: 1)
      log.note("three", times: 1) } }
}
"""
CALLS_TESTS = """import XCTest
import Lib
final class LibTests: XCTestCase {
  func testNothingOfTheLog() {
    greet(Log())
    nest(Log())
  }
}
"""

# name: (the folder the package is made in, its commits)
PACKAGES = {
    "fixture": ("Fixture", FIXTURE),
    "failing": ("Failing", FAILING),
    "early": ("Early", step4_package(EARLY_LIB, EARLY_TESTS)),
    "resumed": ("Resumed", step4_package(RESUMED_LIB, RESUMED_TESTS)),
    "capture": ("Capture", step4_package(CAPTURE_LIB, CAPTURE_TESTS)),
}
for _name, (_change, _arguments) in MADE_CHANGES.items():
    PACKAGES[_name] = ("Made", [("base", MADE_BASE), ("change", _change)])
for _name, (_base, _change, _arguments) in PRINTED.items():
    PACKAGES[_name] = ("Printed", [("base", _base), ("change", _change)])
for _name, (_old, _base, _change) in NOTHING.items():
    PACKAGES[_name] = ("Made", [("base", {**NOTHING_BASE, **_base}), ("change", _change)])
for _name, (_base, _change) in NOT_COMMENTS.items():
    PACKAGES[_name] = ("Made", [("base", {**NOTHING_BASE, **_base}), ("change", _change)])
PACKAGES["sorted-otherwise"] = ("Made", [
    ("base", {**NOTHING_BASE, "Sources/Extra/Extra.swift": "// Nothing yet.\n", "Tests/LibTests/LibTests.swift": REWRITES}),
    ("change", {"Sources/Lib/Lib.swift": NOTHING_LIB + HALF, "Sources/Extra/Extra.swift": HALF})])
PACKAGES["removed-calls"] = ("Made", [
    ("base", {**NOTHING_BASE, "Sources/Lib/Lib.swift": CALLS_LIB, "Tests/LibTests/LibTests.swift": "import XCTest\n"}),
    ("change", {"Sources/Lib/Lib.swift": CALLS_LIB.replace("times: 1)\n}", "times: 2)\n}") + CALLS_NESTED,
                "Tests/LibTests/LibTests.swift": CALLS_TESTS})])
PACKAGES["ends-early-with-the-change"] = ("Printed", [("base", ENDS_EARLY_WITH[0]), ("change", ENDS_EARLY_WITH[1])])

# Kept inputs of a receipt, which builds nothing: a pair of made-up outputs of the two checks, under
# regression/inputs/receipt/<case>/.
INPUTS = HERE / "inputs"
KEPT_INPUTS = ["mutants.json", "fail-before.json"]


# ---------------------------------------------------------------------------
# The cases.
# ---------------------------------------------------------------------------

class Case:
    def __init__(self, part, name, about, **fields):
        self.part, self.name, self.about = part, name, about
        self.package = fields.get("package")
        self.base = fields.get("base", "HEAD^")
        self.arguments = fields.get("arguments", [])
        self.tool = fields.get("tool")              # "SwiftMutator" or a name in STAND_INS, for mutants
        self.environment = fields.get("environment", {})
        self.inputs = fields.get("inputs")          # (mutants case or None, fail-before case or None), for a receipt
        self.times = fields.get("times")            # fail-before with --times: the parts it is to have, by name and number
        self.expected_as = fields.get("expected_as")  # the case whose expected files are this one's, if not its own
        self.kept = fields.get("kept")              # or a folder of kept inputs, for a receipt
        self.command = fields.get("command")        # for a command
        self.needs = fields.get("needs", [])        # programs a command needs on PATH
        self.log_holds = fields.get("log_holds")    # a piece of text the case's log must hold, the same on any machine
        self.builds = fields.get("builds")          # whether anything is to be built, by the commands started; None: not asked
        self.limit = fields.get("limit")            # the check's time limit in seconds, with the stand-in that waits
        self.waiting = fields.get("waiting", 0)     # with a limit: how many processes are to have been waiting at it
        self.verdicts = fields.get("verdicts")      # "accept.py": the command's own lines of its verdicts are read

    @property
    def full(self):
        return f"{self.part}/{self.name}"


CASES = []
for _name in STEP9_ORDER:
    _arguments = PRINTED[_name][2] if _name in PRINTED else MADE_CHANGES[_name][1]
    CASES.append(Case("fail-before", _name, "a made case of steps 5 to 9 of Phase 1", package=_name, arguments=_arguments))
# Of the made packages of step 3 of Phase 3: those that have something to build for, and those that have not. The one
# whose manifest does not compile is not asked about: its description cannot be had, and what is started then is a try.
BUILDS = {"p3-text-only": False, "p3-tests-only": False, "p3-comment-only": False, "p3-source": True}
for _name in NOTHING:
    CASES.append(Case("fail-before", _name, "a made package of step 3 of Phase 3", package=_name, builds=BUILDS.get(_name)))
for _name in NOT_COMMENTS:
    CASES.append(Case("fail-before", _name, "a change that is not of comments alone, of step 4 of Phase 4", package=_name,
                      builds=True))
# Made for the receipts: no case above has both checks on one commit with a change no test noticed, one not
# reached and one not determinable.
CASES.append(Case("fail-before", "fixture", "step 2's fixture package, for its receipt", package="fixture"))
CASES.append(Case("fail-before", "printed-noticed-with-times",
                  "printed-noticed with --times: its outputs are those expected of fail-before/printed-noticed, and its "
                  "times have the parts it goes through and sum to the whole; added in step 2 of Phase 4", package="printed-noticed",
                  arguments=PRINTED["printed-noticed"][2], expected_as="fail-before/printed-noticed",
                  # The change is to a source file and its test, it is built and tested with the change and without, and
                  # the tests notice: the setup's git commands, the clone of the commit, the description and git's look at
                  # the change, the build and the tests with it, the description and git's look again, the listing of the
                  # touched test target's tests, the copy without the change (a clone, git's commit, a checkout, git's look
                  # that it is clean), its build and tests, and what is left over.
                  times={"git": 5, "clone": 3, "describe": 2, "build": 2, "tests": 2, "list": 1, "leftOver": 1}))
CASES.append(Case("fail-before", "ends-early-with-the-change",
                  "with the change an XCTest test's process ends with status 0 before the test does, and without it the "
                  "test fails; added after fault 5 of Q4 of step 1 of Phase 4 was seen to be caught only by a count in "
                  "another case", package="ends-early-with-the-change"))

CASES += [
    Case("mutants", "fixture", "step 2's fixture package: 7 killed, 3 not noticed, 2 not reached, 5 not determinable",
         package="fixture", tool="SwiftMutator"),
    Case("mutants", "early", "step 4's early returns", package="early", tool="SwiftMutator"),
    Case("mutants", "no-coverage", "step 4's early returns with coverage turned off", package="early", tool="SwiftMutator",
         arguments=["--disable-code-coverage"]),
    Case("mutants", "resumed", "step 4: a line that starts in code that did not run and goes on with code that did",
         package="resumed", tool="SwiftMutator"),
    Case("mutants", "capture", "step 4: a capture list of a closure that is never called", package="capture", tool="SwiftMutator"),
    Case("mutants", "failing", "step 3: the unchanged project's tests do not pass", package="failing", base="HEAD~2",
         tool="SwiftMutator"),
    Case("mutants", "unblamable", "step 3: a build error no mutant is to blame for, with a stand-in for the tool",
         package="fixture", tool="stand-in", environment={"FAKE_TOOL_MODE": "unblamable"}),
    Case("mutants", "other-baseline", "step 3: the build with the switches runs other tests, with a stand-in for the tool",
         package="fixture", tool="stand-in", environment={"FAKE_TOOL_MODE": "other-baseline"}),
    # Step 4 of Phase 4: the first list is made before anything is built.
    Case("mutants", "list-fails", "step 4 of Phase 4: the first list fails, with a stand-in for the tool",
         package="fixture", tool="stand-in for lists", environment={"FAKE_TOOL_MODE": "list-fails"}, builds=False),
    Case("mutants", "plan-not-read", "step 4 of Phase 4: the first list's plan cannot be used, with a stand-in for the tool",
         package="fixture", tool="stand-in for lists", environment={"FAKE_TOOL_MODE": "plan-not-read"}, builds=False),
    Case("mutants", "unchanged-line", "step 4 of Phase 4: the first list has a change on a line that did not change, and no "
         "other, with a stand-in for the tool",
         package="p3-source", tool="stand-in for lists", environment={"FAKE_TOOL_MODE": "unchanged-line"}, builds=False),
    Case("mutants", "empty-list-later", "step 4 of Phase 4: a list that is empty once a line was left out keeps what the failed "
         "build showed, with a stand-in for the tool",
         package="fixture", tool="stand-in for lists", environment={"FAKE_TOOL_MODE": "empty-list-later"}, builds=True),
    Case("mutants", "sorted-otherwise", "step 4 of Phase 4: the first run of the tests writes over the manifest, so the changed "
         "files are sorted otherwise after it, and the list is made again", package="sorted-otherwise", tool="SwiftMutator",
         builds=True),
    Case("mutants", "removed-calls", "step 4 of Phase 4: removed calls over several lines that no test notices, one that starts "
         "above the changed lines and ends behind a character of more than one byte, and two that end on one line",
         package="removed-calls", tool="SwiftMutator"),
]
# telltale mutants writes no output on the package whose manifest does not compile, and ends with 2: the package's
# description cannot be had (experiments/phase3-step3/REPORT.md, "The manifest that does not compile"). Its exit
# status alone is given by many errors, so its log must hold what telltale says of that.
BROKEN_MANIFEST_SAID = "telltale stopped: `swift package describe --type json` ended with status 1"
for _name in NOTHING:
    CASES.append(Case("mutants", _name, "a made package of step 3 of Phase 3", package=_name, tool="SwiftMutator",
                      builds=BUILDS.get(_name),
                      log_holds=BROKEN_MANIFEST_SAID if _name == "p3-broken-manifest" else None))
for _name in NOT_COMMENTS:
    CASES.append(Case("mutants", _name, "the check that changes lines, on a change of step 4 of Phase 4 with no line to change",
                      package=_name, tool="SwiftMutator", builds=False))

# Step 4 of Phase 4: the time limit of a whole check. Nothing is built for these (stand_in_waits.py).
LIMIT = 12
for _part in ("fail-before", "mutants"):
    CASES.append(Case(_part, "over-the-limit", "step 4 of Phase 4: the time limit comes while the project's tests run",
                      package="fixture", tool="stand-in that waits", environment={"FAKE_TOOL_MODE": "tests"}, limit=LIMIT, waiting=2))
    CASES.append(Case(_part, "no-time-left", "step 4 of Phase 4: a time limit of 0, so nothing is started",
                      package="fixture", tool="stand-in that waits", environment={"FAKE_TOOL_MODE": "tests"}, limit=0))
CASES += [
    Case("mutants", "over-the-limit-in-the-tool", "step 4 of Phase 4: the time limit comes in the mutation tool's run, which "
         "has listed a change", package="fixture", tool="stand-in that waits", environment={"FAKE_TOOL_MODE": "tool"}, limit=LIMIT,
         waiting=2),
    Case("mutants", "over-the-limit-in-coverage", "step 4 of Phase 4: the time limit comes after a change was judged, while "
         "coverage is looked for: nothing is judged, and it is not a judged run without coverage",
         package="fixture", tool="stand-in that waits", environment={"FAKE_TOOL_MODE": "coverage"}, limit=LIMIT, waiting=2),
]

for _name in [*NOTHING, "fixture"]:
    if _name == "p3-broken-manifest":
        continue  # telltale mutants writes no output there, so there is no receipt to make
    CASES.append(Case("receipt", _name, "the receipt of both checks on one commit, from this run's outputs of the two cases",
                      inputs=(f"mutants/{_name}", f"fail-before/{_name}")))
# A receipt of fail-before's output alone, for each of its four results, from this run's outputs of a case of each.
FAIL_BEFORE_ALONE = {"tests-notice": "printed-noticed", "no-test-notices": "printed-quiet",
                     "does-not-build": "added-file", "not-determinable": "failing-with"}
for _result, _name in FAIL_BEFORE_ALONE.items():
    CASES.append(Case("receipt", f"fail-before-alone-{_result}",
                      f"the receipt of fail-before alone, from this run's output of fail-before/{_name}; added in step 2 "
                      "of Phase 4", inputs=(None, f"fail-before/{_name}")))
CASES += [
    Case("receipt", "over-the-limit", "step 4 of Phase 4: the receipt of two checks that each ran out of time",
         inputs=("mutants/over-the-limit-in-the-tool", "fail-before/over-the-limit")),
    Case("receipt", "no-time-left", "step 4 of Phase 4: the receipt of two checks that had no time left",
         inputs=("mutants/no-time-left", "fail-before/no-time-left")),
    Case("receipt", "removed-calls", "step 4 of Phase 4: the receipt of telltale mutants alone, with the line each removed call "
         "starts on", inputs=("mutants/removed-calls", None)),
]
CASES.append(Case("receipt", "mixed-line",
                  "made-up outputs kept under regression/inputs/: a line with a change no test noticed and one not "
                  "determinable, one with a change no test ran and one not determinable, one with a change caught and "
                  "one not determinable, and one with caught changes only; added after fault 9 of Q4 of step 1 of "
                  "Phase 4 was seen to be caught only through the unit tests", kept=INPUTS / "receipt" / "mixed-line"))

CASES += [
    Case("commands", "swift-test", "the tool's own tests", command=["swift", "test", "-j", "4"], needs=["swift"]),
    Case("commands", "phase3-step8-check", "the checks of the receipts step 8 of Phase 3 kept",
         command=[sys.executable, "experiments/phase3-step8/check.py"]),
    Case("commands", "phase3-step9-accept", "the workflow for forks, against made-up answers of GitHub, and swift test",
         command=[sys.executable, "experiments/phase3-step9/accept.py"], needs=["cmark-gfm", "swift"],
         verdicts="accept.py"),
]
BY_NAME = {case.full: case for case in CASES}


# ---------------------------------------------------------------------------
# Making the packages.
# ---------------------------------------------------------------------------

FIXED_DATE = "2026-12-12T00:00:00+0000"


def git_home():
    """The home folder and configuration folder git is given when it makes a package: a new empty folder."""
    return WORK / "git-home"


def git_environment():
    """git with no system or user configuration, no user's or system's file of ignores or attributes, a home folder
    and a configuration folder that are an empty folder of the runner's, and one author and committer, with fixed
    dates and no address."""
    environment = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    environment.update({
        "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_ATTR_NOSYSTEM": "1",
        "HOME": str(git_home()), "XDG_CONFIG_HOME": str(git_home()),
        "GIT_AUTHOR_NAME": "fixture", "GIT_AUTHOR_EMAIL": "", "GIT_AUTHOR_DATE": FIXED_DATE,
        "GIT_COMMITTER_NAME": "fixture", "GIT_COMMITTER_EMAIL": "", "GIT_COMMITTER_DATE": FIXED_DATE,
        "LC_ALL": "C",
    })
    return environment


GIT_SETTINGS = ["-c", "core.autocrlf=false", "-c", "core.safecrlf=false", "-c", "core.eol=lf", "-c", "core.fileMode=true",
                "-c", "core.hooksPath=" + os.devnull, "-c", "commit.gpgSign=false", "-c", "init.defaultBranch=main",
                "-c", "core.precomposeUnicode=true", "-c", "i18n.commitEncoding=UTF-8",
                "-c", "core.excludesFile=" + os.devnull, "-c", "core.attributesFile=" + os.devnull]


def git(folder, *arguments):
    return subprocess.run(["git", *GIT_SETTINGS, *arguments], cwd=folder, env=git_environment(), check=True,
                          capture_output=True, text=True).stdout


def make_package(name):
    """Makes the package anew under .work/regression/packages/, and returns its folder. Raises if git fails."""
    folder_name, commits = PACKAGES[name]
    shutil.rmtree(git_home(), ignore_errors=True)
    git_home().mkdir(parents=True)
    project = WORK / "packages" / name / folder_name
    shutil.rmtree(project.parent, ignore_errors=True)
    project.mkdir(parents=True)
    git(project, "init", "-q", "--template=", "-b", "main")
    for message, files in commits:
        for path, text in files.items():
            if text is None:
                (project / path).unlink()
                continue
            (project / path).parent.mkdir(parents=True, exist_ok=True)
            (project / path).write_bytes(text.encode("utf-8"))
        git(project, "add", "-A")
        git(project, "commit", "-q", "--no-verify", "--allow-empty-message", "-m", message)
    return project


# ---------------------------------------------------------------------------
# Running a case.
# ---------------------------------------------------------------------------

PLACEHOLDER = b"<the sha256 of the mutation tool's binary>"


def set_aside(data, tool_hash):
    """What is set aside when outputs are compared, and the only place it is done.

    The hash of the mutation tool's binary is of the machine's own build of
    SwiftMutator. Every occurrence of that 64-digit hash, anywhere in any output
    of the case, is replaced by the placeholder PLACEHOLDER: not only in the
    field tool.executableSHA256 of an output of telltale mutants or where a
    receipt repeats it, but wherever the same 64 digits occur in any file the
    case writes, its exit status included. Nothing else is set aside. With no
    --tool, or one that is not a file, nothing is. The stand-in's hash is not
    set aside: the stand-in is a file of this repository."""
    return data.replace(tool_hash.encode(), PLACEHOLDER) if tool_hash else data


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def toolchain():
    try:
        done = subprocess.run(["swift", "--version"], capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired):
        return None
    lines = [line.strip() for line in (done.stdout + done.stderr).splitlines() if "Swift version" in line]
    return lines[0] if lines else None


def end_group(process):
    """Ends the process's whole group, the process and every child it left in the group, and waits for the process."""
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    process.wait()


def run_in_own_group(command, cwd, environment, log):
    """Runs the command in a process group of its own, with its output in the log. Returns (its exit status, None),
    or (None, why it says nothing of the tool's answer): it could not be started, it was ended by a signal, or it did
    not end within CASE_TIMEOUT seconds, at which the whole group is ended."""
    try:
        with open(log, "wb") as written:
            process = subprocess.Popen(command, cwd=cwd, env=environment, stdout=written, stderr=subprocess.STDOUT,
                                       start_new_session=True)
    except OSError as error:
        return None, f"it could not be started: {error}"
    try:
        status = process.wait(timeout=CASE_TIMEOUT)
    except subprocess.TimeoutExpired:
        end_group(process)
        return None, f"it did not end within {CASE_TIMEOUT} s, and its process group was ended"
    except BaseException:
        end_group(process)
        raise
    if status < 0:
        try:
            name = signal.Signals(-status).name
        except ValueError:
            name = f"signal {-status}"
        return None, (f"it was ended by {name} (signal {-status}): it did not end by itself, so it says nothing of "
                      f"the tool's answer")
    return status, None


SWIFT_COMMANDS = "swift-commands.txt"
SWIFT_LOG_SCRIPT = """#!/bin/bash
# Adds a line for this command to $REGRESSION_SWIFT_COMMANDS, its arguments with a tab behind each, and then becomes
# the real swift, $REGRESSION_SWIFT.
printf '%s\\t' "$@" | tr '\\n' ' ' >> "$REGRESSION_SWIFT_COMMANDS"
printf '\\n' >> "$REGRESSION_SWIFT_COMMANDS"
exec "$REGRESSION_SWIFT" "$@"
"""


def logging_swift(folder, real=None):
    """What the environment of a case is to have so that each command `swift` is given in it is written down, and is
    then given to `real`, by default the first `swift` on PATH."""
    script = folder / "bin" / "swift"
    script.parent.mkdir()
    script.write_text(SWIFT_LOG_SCRIPT)
    script.chmod(0o755)
    (folder / SWIFT_COMMANDS).touch()
    return {"PATH": f"{script.parent}{os.pathsep}{os.environ.get('PATH', os.defpath)}",
            "REGRESSION_SWIFT": str(real or shutil.which("swift")), "REGRESSION_SWIFT_COMMANDS": str(folder / SWIFT_COMMANDS)}


def only_reads(command):
    """Whether a command of swift, as a list of its arguments, reads the package's manifest or the toolchain's version
    and does nothing else. Any other command is taken to build or to run something."""
    if command == ["--version"]:
        return True
    if command[:2] == ["package", "--package-path"]:
        command = ["package", *command[3:]]
    return command[:1] == ["package"] and command[1:2] in (["describe"], ["dump-package"])


def builds_check(case):
    """None if what the case's commands started is as its definition says (`builds`), or why not."""
    folder = WORK / "cases" / case.part / case.name
    try:
        lines = (folder / SWIFT_COMMANDS).read_text(encoding="utf-8").splitlines()
    except OSError as error:
        return f"{SWIFT_COMMANDS} cannot be read: {error}"
    commands = [line.split("\t")[:-1] for line in lines]
    if not commands:  # the description is asked for in every case, so an empty list is of a script that was passed by
        return f"no command of swift is in {SWIFT_COMMANDS}, and each of these cases starts one"
    others = [command for command in commands if not only_reads(command)]
    if case.builds:
        return None if any(command[:1] == ["test"] for command in others) else "swift test was not started"
    if others:
        return f"nothing was to be built, and `swift {' '.join(others[0])}` was started"
    modules = sorted(path.relative_to(folder) for path in folder.rglob("*.swiftmodule"))
    return f"nothing was to be built, and there is a compiled module, {modules[0]}" if modules else None


WAITING = "waiting.txt"
STAND_IN_THAT_WAITS = STAND_INS["stand-in that waits"]


def waiting_check(folder, expected):
    """None if as many processes as expected wrote down their ids in the folder, and none of them runs any more; or what
    is wrong. One that still runs is ended here. An id is looked up with what runs under it, since the system can give
    it to another process once its own has ended."""
    noted = folder / WAITING
    ids = noted.read_text().split() if noted.is_file() else []
    left = []
    for one in ids:
        said = subprocess.run(["ps", "-o", "command=", "-p", one], capture_output=True, text=True).stdout
        if STAND_IN_THAT_WAITS.stem in said:
            left.append(one)
            os.kill(int(one), signal.SIGKILL)
    if len(ids) != expected:
        return f"{len(ids)} processes were waiting at the time limit, where {expected} were to be"
    return f"{len(left)} of the {len(ids)} processes that were waiting at the time limit still ran after the check" if left else None


def limit_check(case):
    """None if what a case with a time limit started and left is as its definition says, or why not."""
    folder = WORK / "cases" / case.part / case.name
    wrong = waiting_check(folder, case.waiting)
    if wrong is None and case.limit == 0 and (folder / SWIFT_COMMANDS).read_text():
        return "no time was left, and a command of swift was started"
    return wrong


class Run:
    def __init__(self, telltale, tool):
        self.telltale, self.tool = telltale, tool
        self.tool_hash = sha256(tool) if tool and tool.is_file() else None
        self.packages = {}    # package: (its folder, None) or (None, why it could not be made)
        self.outputs = {}     # case: {file name: the file's path}, of this run
        self.logs = {}        # case: the text of its log, of this run
        self.results = {}     # case: (result, reason, seconds, {file name: sha256 as written, sha256 set aside})

    def package(self, name):
        """(The package's folder, None), or (None, why it could not be made). It is made once in a run: if it could
        not be made, every case of it is unknown with the same reason."""
        if name not in self.packages:
            try:
                self.packages[name] = (make_package(name), None)
            except subprocess.CalledProcessError as error:
                said = (error.stderr or "").strip().splitlines()
                step = next((word for word in error.cmd[1:] if word in ("init", "add", "commit")), "git")
                self.packages[name] = (None, f"its package {name} could not be made: git {step} ended with status "
                                             f"{error.returncode}" + (f": {said[-1]}" if said else ""))
            except OSError as error:
                self.packages[name] = (None, f"its package {name} could not be made: {error}")
        return self.packages[name]

    def why_not(self, case):
        """Why the case cannot be run, or None."""
        if case.part == "commands":
            if self.telltale.resolve() != DEFAULT_TELLTALE.resolve():
                return (f"a command case can only use this checkout's own build of telltale, "
                        f"{DEFAULT_TELLTALE.relative_to(ROOT)}, and --telltale names another")
            missing = [program for program in case.needs if shutil.which(program) is None]
            if missing:
                return f"{', '.join(missing)} is not on PATH"
            if case.name == "phase3-step9-accept" and not (ROOT / ".build" / "out" / "Products" / "Debug" / "telltale").exists():
                return "the checkout has no build of telltale, which this command uses"
            return None
        if case.kept is not None:  # a receipt of kept inputs builds nothing and runs no other case
            if not (self.telltale.is_file() and os.access(self.telltale, os.X_OK)):
                return f"there is no telltale binary at {self.telltale}"
            missing = [name for name in KEPT_INPUTS if not (case.kept / name).is_file()]
            return f"{', '.join(missing)} is not in {case.kept.relative_to(ROOT)}" if missing else None
        if shutil.which("swift") is None:
            return "swift is not on PATH"
        if not (self.telltale.is_file() and os.access(self.telltale, os.X_OK)):
            return f"there is no telltale binary at {self.telltale}"
        if shutil.which("git") is None:
            return "git is not on PATH"
        if case.part == "mutants" and case.tool == "SwiftMutator":
            if self.tool is None:
                return "no path of the mutation tool was given (--tool)"
            if not (self.tool.is_file() and os.access(self.tool, os.X_OK)):
                return f"the mutation tool given is not an executable file: {self.tool}"
        stand_in = STAND_INS.get(case.tool)
        if stand_in and not os.access(stand_in, os.X_OK):
            return f"the stand-in {stand_in.relative_to(ROOT)} is not executable"
        if case.part == "receipt":
            for needed in filter(None, case.inputs):
                result = self.results.get(needed)
                if result is None:
                    return f"{needed} was not run"
                if result[0] == "unknown":
                    return f"{needed} is unknown: {result[1]}"
                if not self.outputs.get(needed):
                    return f"{needed} wrote no output"
        return None

    def execute(self, case):
        """Runs the case. Returns (its outputs as {file name: bytes}, or None, and why not)."""
        folder = WORK / "cases" / case.part / case.name
        shutil.rmtree(folder, ignore_errors=True)
        (folder / "out").mkdir(parents=True)
        log = folder / "log.txt"
        environment = {**os.environ, **case.environment}
        if case.part == "commands":
            command, cwd = case.command, ROOT
        elif case.part == "receipt":
            if case.kept is not None:
                mutants, fail_before = case.kept / "mutants.json", case.kept / "fail-before.json"
            else:
                mutants = self.outputs[case.inputs[0]]["mutants.json"] if case.inputs[0] else None
                fail_before = self.outputs[case.inputs[1]]["fail-before.json"] if case.inputs[1] else None
            command = [str(self.telltale), "receipt", *(["--mutants", str(mutants)] if mutants else []),
                       *(["--fail-before", str(fail_before)] if fail_before else []), "--out-dir", str(folder / "out")]
            cwd = folder
        else:
            project, why = self.package(case.package)
            if project is None:
                return None, why
            out = folder / "out" / f"{case.part}.json"
            command = [str(self.telltale), case.part, "--base", case.base, "--project", str(project),
                       "--work", str(folder / "work"), "--out", str(out)]
            if case.part == "mutants":
                command += ["--tool", str(self.tool if case.tool == "SwiftMutator" else STAND_INS[case.tool])]
            if case.builds is not None:
                environment.update(logging_swift(folder))
            if case.limit is not None:
                environment.update(logging_swift(folder, STAND_IN_THAT_WAITS), REGRESSION_WAITING=str(folder / WAITING))
                command += ["--time-limit", str(case.limit)]
            if case.times:
                command += ["--times", str(folder / TIMES_FILE)]
            if case.arguments:
                command += ["--", *case.arguments]
            cwd = folder
        status, why = run_in_own_group(command, cwd, environment, log)
        self.logs[case.full] = log.read_bytes().decode("utf-8", errors="replace") if log.is_file() else ""
        if status is None:
            return None, why
        outputs = {"exit-status": f"{status}\n".encode()}
        if case.part != "commands":
            files = {path.name: path for path in sorted((folder / "out").iterdir()) if path.is_file()}
            self.outputs[case.full] = files
            outputs.update({name: path.read_bytes() for name, path in files.items()})
        if case.part == "receipt" and status == 0 and (folder / "out" / "receipt.json").is_file():
            printed, why = self.annotations(folder, log)
            if printed is None:
                return None, why
            outputs["annotations"] = printed
        return outputs, None

    def annotations(self, folder, log):
        """What `telltale annotations` prints on standard output for the receipt in the case's folder, with a last
        line that says its status if that is not 0; or (None, why it says nothing). What it prints on standard error
        goes to the end of the case's log."""
        try:
            done = subprocess.run([str(self.telltale), "annotations", "--receipt", str(folder / "out" / "receipt.json")],
                                  cwd=folder, capture_output=True, timeout=CASE_TIMEOUT, start_new_session=True)
        except (OSError, subprocess.TimeoutExpired) as error:
            return None, f"telltale annotations could not be run to its end: {error}"
        if done.returncode < 0:
            return None, f"telltale annotations was ended by signal {-done.returncode}"
        with open(log, "ab") as written:
            written.write(done.stderr)
        return done.stdout + (f"telltale annotations ended with status {done.returncode}\n".encode()
                              if done.returncode != 0 else b""), None


TIMES_FILE = "times.json"
TIMES_SCHEMA = "telltale.failBeforeTimes/0"
TIMES_NAMES = {"git", "clone", "describe", "build", "tests", "list", "other", "leftOver"}


def times_wrong(times, parts):
    """None if times, read from a times file, is of the schema, has the parts of `parts` (a name and how many
    parts of that name), each as often as that and no other, with what is left over last and once, and
    seconds of 0 or more for each part and the whole; or what is wrong. The seconds are not compared."""
    if not isinstance(times, dict) or times.get("schema") != TIMES_SCHEMA or set(times) != {"schema", "parts", "whole"}:
        return f"{TIMES_FILE} is not of the schema {TIMES_SCHEMA}"
    got, whole = times["parts"], times["whole"]
    number = lambda value: isinstance(value, (int, float)) and not isinstance(value, bool) and value >= 0
    if not number(whole) or not isinstance(got, list) or not got or not all(
            isinstance(part, dict) and set(part) == {"name", "seconds"} and part["name"] in TIMES_NAMES
            and number(part["seconds"]) for part in got):
        return f"{TIMES_FILE} has a part or a whole that is not a name of the schema's with its seconds of 0 or more"
    if [part["name"] == "leftOver" for part in got] != [False] * (len(got) - 1) + [True]:
        return f"{TIMES_FILE} does not have what is left over as its last part, and only there"
    counted = {}
    for part in got:
        counted[part["name"]] = counted.get(part["name"], 0) + 1
    if counted != parts:
        said = [f"{name} {counted.get(name, 0)} times, and not {parts.get(name, 0)}" for name in sorted(set(counted) | set(parts))
                if counted.get(name, 0) != parts.get(name, 0)]
        return f"{TIMES_FILE} has parts of {', '.join(said)}"
    return None


def times_check(case):
    """None if the case's times file is as the docstring says, or why not."""
    file = WORK / "cases" / case.part / case.name / TIMES_FILE
    try:
        times = json.loads(file.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        return f"{TIMES_FILE} cannot be read: {error}"
    wrong = times_wrong(times, case.times)
    if wrong:
        return wrong
    total = sum(part["seconds"] for part in times["parts"])
    if abs(total - times["whole"]) > 0.01:
        return f"the parts of {TIMES_FILE} sum to {total:.3f} s, and the whole is {times['whole']:.3f} s"
    return None


def expected_files(case):
    folder = EXPECTED / (case.expected_as or case.full)
    if not folder.is_dir():
        return None
    return {path.name: path.read_bytes() for path in sorted(folder.iterdir()) if path.is_file()}


VERDICT = re.compile(r"^(K\d+) (pass|FAIL|unknown): ")
VERDICTS_SAID = re.compile(r"^(\d+) of (\d+) expectations met here, (\d+) unknown; the runner's own check (passes|FAILS)\.$")


def accept_unknown(log_text):
    """For experiments/phase3-step9/accept.py, which ended with 1: its last line, if its own lines say that no
    expectation of its own is not met and at least one is unknown, and the runner's own check passes; or None.

    Its lines of verdicts are "K<n> pass|FAIL|unknown: ..." and its last line is "<met> of <all> expectations met
    here, <unknown> unknown; the runner's own check passes|FAILS." Each count must agree with the lines of verdicts,
    or None is given, and the case is then judged by its exit status alone."""
    lines = [line for line in log_text.splitlines() if line.strip()]
    if not lines:
        return None
    last = VERDICTS_SAID.match(lines[-1])
    states = [match.group(2) for match in map(VERDICT.match, lines) if match]
    if last is None or not states:
        return None
    met, total, unknown, own = int(last.group(1)), int(last.group(2)), int(last.group(3)), last.group(4)
    if own != "passes" or "FAIL" in states or unknown < 1:
        return None
    if total != len(states) or met != states.count("pass") or unknown != states.count("unknown") or met + unknown != total:
        return None
    return lines[-1]


def judge_command(case, outputs, log_text):
    """A command is as expected when it ends with 0, and differs otherwise, with one exception: a command whose
    verdicts are read (accept.py) that ends with 1 and says by its own lines that none of its expectations is not met
    and that at least one is unknown is unknown, with its last line as the reason. Nothing but 0 is as expected."""
    status = outputs["exit-status"].decode().strip()
    if status == "0":
        return "as expected", None
    if case.verdicts == "accept.py" and status == "1":
        said = accept_unknown(log_text)
        if said is not None:
            return "unknown", f"the command ended with 1, and none of its expectations is not met: {said}"
    return "differs", f"the command ended with {status}"


def log_check(case, outputs, log_text):
    """None if the case's log is as its definition asks; or (result, reason). A case whose outputs hold nothing of
    the tool but its exit status must name a piece of text its log holds, since many errors give the same status."""
    if case.log_holds is not None and case.log_holds not in log_text:
        return "differs", f"its log does not hold the text its definition names: {case.log_holds!r}"
    if set(outputs) == {"exit-status"} and case.log_holds is None:
        return "unknown", ("it has no output but its exit status, and its definition names no text its log must "
                           "hold (log_holds)")
    return None


def beside_check(case):
    """None if what a case is judged by beside its outputs and its log is as its definition says, or why not."""
    return ((times_check(case) if case.times else None) or (builds_check(case) if case.builds is not None else None)
            or (limit_check(case) if case.limit is not None else None))


def judge(case, outputs, run):
    """Compares a case's outputs, set aside as `set_aside` says, with what is expected, and its log with the piece of
    text its definition names, if it names one. Returns (result, reason)."""
    log_text = run.logs.get(case.full, "")
    if case.part == "commands":
        return judge_command(case, outputs, log_text)
    expected = expected_files(case)
    if expected is None:
        return "unknown", f"nothing is recorded under {(EXPECTED / (case.expected_as or case.full)).relative_to(ROOT)}"
    got = {name: set_aside(data, run.tool_hash) for name, data in outputs.items()}
    differing = sorted(name for name in set(got) | set(expected) if got.get(name) != expected.get(name))
    said = []
    for name in differing:
        if name not in got:
            said.append(f"{name} was not written")
        elif name not in expected:
            said.append(f"{name} was written and is not expected")
        else:
            said.append(f"{name} differs")
    logged = log_check(case, expected, log_text)
    if logged is not None and logged[0] == "differs":
        said.append(logged[1])
    beside = beside_check(case)
    if beside is not None:
        said.append(beside)
    if said:
        return "differs", "; ".join(said)
    if logged is not None:
        return logged
    return "as expected", None


def select(names):
    """The cases named, as parts or cases, with what a receipt is made from, in the order of CASES."""
    chosen = set()
    for name in names or PARTS:
        if name in PARTS:
            chosen |= {case.full for case in CASES if case.part == name}
        elif name in BY_NAME:
            chosen.add(name)
        else:
            matches = [case.full for case in CASES if case.name == name]
            if len(matches) != 1:
                sys.exit(f"{name} is no part and no case" + (f"; it is the name of {', '.join(matches)}" if matches else "")
                         + ". `python3 regression/run.py list` names them.")
            chosen.add(matches[0])
    for name in list(chosen):
        if BY_NAME[name].part == "receipt" and BY_NAME[name].inputs:
            chosen |= set(filter(None, BY_NAME[name].inputs))
    return [case for case in CASES if case.full in chosen]


def arguments(argv):
    telltale, tool, names = DEFAULT_TELLTALE, None, []
    rest = list(argv)
    while rest:
        word = rest.pop(0)
        if word in ("--tool", "--telltale"):
            if not rest:
                sys.exit(f"{word} needs a path")
            path = Path(rest.pop(0)).expanduser().absolute()
            if word == "--tool":
                tool = path
            else:
                telltale = path
        elif word.startswith("-"):
            sys.exit(__doc__)
        else:
            names.append(word)
    return telltale, tool, names


def count(results, result, total):
    return f"{sum(1 for r in results.values() if r[0] == result)} of {total}"


LOCK = WORK / "lock"


def take_lock():
    """The open lock file, held until this process ends; or None if another run holds it."""
    WORK.mkdir(parents=True, exist_ok=True)
    held = open(LOCK, "a")
    try:
        fcntl.flock(held.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError as error:
        held.close()
        if error.errno in (errno.EWOULDBLOCK, errno.EAGAIN, errno.EACCES):
            return None
        raise
    return held


def write_last_run(record):
    """Writes last-run.json as a new file beside it and puts it in place, so that a link of that name is replaced
    and what it points to is not written."""
    final = WORK / "last-run.json"
    new = WORK / f"last-run.json.{os.getpid()}.new"
    if new.is_symlink() or new.exists():
        new.unlink()
    with open(new, "x", encoding="utf-8") as written:
        written.write(json.dumps(record, indent=1, ensure_ascii=False) + "\n")
    os.replace(new, final)


def main(argv):
    if not argv or argv[0] not in ("run", "record", "list"):
        sys.exit(__doc__)
    if argv[0] == "list":
        for part in PARTS:
            cases = [case for case in CASES if case.part == part]
            print(f"{part} ({len(cases)} cases)")
            for case in cases:
                print(f"  {case.full}: {case.about}"
                      + (f" (its log must hold: {case.log_holds})" if case.log_holds else ""))
        print(f"{len(CASES)} cases in all")
        return 0
    recording = argv[0] == "record"
    telltale, tool, names = arguments(argv[1:])
    cases = select(names)
    lock = take_lock()
    if lock is None:
        print(f"Another run or record of regression/run.py holds {LOCK.relative_to(ROOT)} in this checkout, and two "
              f"at once would read and write each other's outputs. No case was run or judged.")
        return 1
    run = Run(telltale, tool)
    now = toolchain()
    recorded_with = TOOLCHAIN.read_text().strip() if TOOLCHAIN.exists() else None
    started = time.time()
    for case in cases:
        reason = run.why_not(case)
        began = time.time()
        if reason is None:
            outputs, reason = run.execute(case)
        else:
            outputs = None
        seconds = time.time() - began
        hashes = {}
        if outputs is None:
            result = "unknown"
        else:
            hashes = {name: [hashlib.sha256(data).hexdigest(), hashlib.sha256(set_aside(data, run.tool_hash)).hexdigest()]
                      for name, data in outputs.items()}
            if recording and case.part != "commands" and case.expected_as is None:
                logged = log_check(case, outputs, run.logs.get(case.full, ""))
                beside = beside_check(case)
                if logged is None and beside is not None:
                    logged = "differs", beside
                if logged is not None:  # what its definition asks of its log is not there: nothing is recorded
                    result, reason = logged[0], logged[1] + "; nothing was recorded"
                else:
                    folder = EXPECTED / case.part / case.name
                    shutil.rmtree(folder, ignore_errors=True)
                    folder.mkdir(parents=True)
                    for name, data in outputs.items():
                        (folder / name).write_bytes(set_aside(data, run.tool_hash))
                    result, reason = "recorded", None
            elif recording and case.part == "commands":  # nothing is recorded of a command: it is judged as judge_command says
                result, reason = judge_command(case, outputs, run.logs.get(case.full, ""))
                result = "recorded" if result == "as expected" else result
            elif recording:  # nor of a case with another's expected files: it is judged as `run` judges it
                result, reason = judge(case, outputs, run)
                result = "recorded" if result == "as expected" else result
            else:
                result, reason = judge(case, outputs, run)
        if recording and outputs is None:
            reason += "; nothing was recorded"
        run.results[case.full] = (result, reason, seconds, hashes)
        print(f"{result:<12} {case.full}  {seconds:.1f} s" + (f"  ({reason})" if reason else ""), flush=True)
    total_seconds = time.time() - started
    if recording and all(r[0] == "recorded" for r in run.results.values()) and now:
        TOOLCHAIN.write_text(now + "\n")
        recorded_with = now

    record = {"command": argv[0], "toolchain": now, "expected files recorded with": recorded_with,
              "seconds": round(total_seconds, 1),
              "cases": {name: {"result": r[0], "reason": r[1], "seconds": round(r[2], 1), "outputs": r[3]}
                        for name, r in run.results.items()}}
    write_last_run(record)

    n = len(cases)
    print()
    print("Time of each case:")
    for name, r in run.results.items():
        print(f"  {r[2]:7.1f} s  {r[0]:<12} {name}")
    print(f"Expected files recorded with: {recorded_with or 'none recorded'}")
    if now != recorded_with:
        print(f"This run is with another toolchain: {now or 'none found'}. A difference may be the compiler's and not the tool's.")
    if recording:
        print(f"Recorded: {count(run.results, 'recorded', n)} cases")
    else:
        print(f"As expected: {count(run.results, 'as expected', n)} cases")
    print(f"Differ: {count(run.results, 'differs', n)} cases")
    print(f"Unknown: {count(run.results, 'unknown', n)} cases")
    print(f"Time: {total_seconds:.1f} s for {n} cases")
    good = "recorded" if recording else "as expected"
    return 0 if all(r[0] == good for r in run.results.values()) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
