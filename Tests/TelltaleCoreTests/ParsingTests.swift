import Foundation
import Testing

@testable import TelltaleCore

@Suite struct DiffTests {
  @Test func readsAddedLinesAndSkipsDeletions() throws {
    let diff = """
      diff --git a/Sources/Lib/A.swift b/Sources/Lib/A.swift
      index 2d65f99..8b66fbe 100644
      --- a/Sources/Lib/A.swift
      +++ b/Sources/Lib/A.swift
      @@ -3 +3 @@ struct A {
      -  let a = 1
      +  let a = 2
      @@ -10,0 +11,3 @@ struct A {
      +  one
      +  two
      +  three
      @@ -20,2 +22,0 @@ struct A {
      -  gone
      -  gone too
      """
    #expect(try Diff.changedSwiftLines(inUnifiedDiff: diff) == ["Sources/Lib/A.swift": [3, 11, 12, 13]])
  }

  @Test func readsAPathWithASpaceAndLeavesOutADeletedFile() throws {
    let diff = """
      diff --git a/Tests/T/Counted Tests.swift b/Tests/T/Counted Tests.swift
      --- a/Tests/T/Counted Tests.swift\t
      +++ b/Tests/T/Counted Tests.swift\t
      @@ -0,0 +1,2 @@
      +import XCTest
      +final class T: XCTestCase {}
      diff --git a/Old.swift b/Old.swift
      deleted file mode 100644
      --- a/Old.swift
      +++ /dev/null
      @@ -1,2 +0,0 @@
      -one
      -two
      """
    #expect(try Diff.changedSwiftLines(inUnifiedDiff: diff) == ["Tests/T/Counted Tests.swift": [1, 2]])
  }

  @Test func anAddedLineThatLooksLikeAHeaderIsContent() throws {
    // The added line's text is "++ b/Other.swift", so the diff shows "+++ b/Other.swift".
    let diff = """
      --- a/A.swift
      +++ b/A.swift
      @@ -1,0 +2,2 @@
      +++ b/Other.swift
      +@@ -1 +1 @@
      @@ -8,0 +11 @@
      +last
      """
    #expect(try Diff.changedSwiftLines(inUnifiedDiff: diff) == ["A.swift": [2, 3, 11]])
  }

  @Test func aFileWithCarriageReturnsDoesNotHideTheNextFile() throws {
    let diff =
      "--- a/A.swift\n+++ b/A.swift\n@@ -1 +1,2 @@\n-one\r\n+one\r\n+two\r\n"
      + "--- a/B.swift\n+++ b/B.swift\n@@ -0,0 +1 @@\n+b\n"
    #expect(try Diff.changedSwiftLines(inUnifiedDiff: diff) == ["A.swift": [1, 2], "B.swift": [1]])
  }

  @Test func aDiffWhoseHunksDoNotHoldWhatTheySayIsRefused() throws {
    let file = "--- a/A.swift\n+++ b/A.swift\n"
    for hunk in [
      "@@ -1 +1,2 @@\n-a\n+b\n",  // cut off
      "@@ -1 +1,2 @@\n-a\n+b",
      "@@ -1 +1 @@",
      "@@ -1 +1 @@\n",
      "@@ -1,2 +1 @@\n-a\n+b\n+c\n-d\n",  // more on one side, and less on the other
      "@@ -1 +1,2 @@\n-a\n-c\n+b\n+d\n@@ -8 +9 @@\n-c\n+d\n",  // more on one side, and then a hunk that is right
      "@@ -1 +1 @@\n-a\n+b\n+c\n",  // more than it says
      "@@ -1 +1 @@\n-a\n+b\n-c\n",
      "@@ -1 +1 @@\n-a\n+b\n c\n",
      "@@ -1 +1,2 @@\n-a\n+b\n@@ -8 +9 @@\n-c\n+d\n",  // another hunk where a line is to be
      "@@ -1 +1 @@\n-a\nb\n+b\n",
      "@@ 1 @@\n+b\n",
    ] {
      #expect(throws: Diff.Unreadable.self, "\(hunk)") { try Diff.changedSwiftLines(inUnifiedDiff: file + hunk) }
    }
    // A file with no line feed at its end, and an empty line of context that has lost its space.
    let without = "\n\\ No newline at end of file"
    #expect(try Diff.changedSwiftLines(inUnifiedDiff: file + "@@ -1 +1 @@\n-a" + without + "\n+b" + without + "\n") == ["A.swift": [1]])
    #expect(try Diff.changedSwiftLines(inUnifiedDiff: file + "@@ -1,2 +1,2 @@\n\n-a\n+b\n") == ["A.swift": [2]])
    #expect(try Diff.changedSwiftLines(inUnifiedDiff: "") == [:])
  }
}

@Suite struct DiffScopeTests {
  @Test func aHunkWithContextLinesGivesOnlyTheAddedLines() throws {
    // What `GIT_DIFF_OPTS=--unified=1` would make of a change to line 2 of three.
    let diff = "--- a/A.swift\n+++ b/A.swift\n@@ -1,3 +1,3 @@\n one\n-two\n+2\n three\n@@ -9,0 +10 @@\n+ten\n"
    #expect(try Diff.changedSwiftLines(inUnifiedDiff: diff) == ["A.swift": [2, 10]])
  }

  @Test func aTargetAtThePackagesRootIsFoundByGitsPath() throws {
    let layout = try PackageLayout(
      describeJSON: Data(
        #"""
        {"targets":[{"name":"Lib","type":"library","path":".","sources":["Sources/Lib/Top.swift"]},
        {"name":"T","type":"test","path":"Tests/T","sources":["T.swift"]}]}
        """#.utf8))
    #expect(layout.kind(of: "Sources/Lib/Top.swift") == .source)
    #expect(layout.kind(of: "Tests/T/T.swift") == .test)
    #expect(layout.kind(of: "Package.swift") == .other)
  }

  @Test func aFileWhoseNameStartsWithAMarkIsInItsFolder() throws {
    // By characters the mark joins the slash before it, and the path does not start with the folder and a slash.
    let name = "\u{301}a.swift"
    let layout = try PackageLayout(
      describeJSON: Data(
        #"""
        {"path":"/p","targets":[
        {"name":"Lib","type":"library","path":"Sources/Lib","sources":["Lib.swift","Kept/\#(name)"],
        "resources":[{"path":"/p/Sources/Lib/Kept","rule":{"copy":{}}},{"path":"/p/\#(name)","rule":{"copy":{}}}]},
        {"name":"T","type":"test","path":"Tests/T","sources":["T.swift"]}]}
        """#.utf8))
    #expect(layout.ownership(of: "Sources/Lib/\(name)", removed: true) == .notTests)
    #expect(layout.target(of: "Sources/Lib/\(name)")?.name == "Lib")
    #expect(layout.testTarget(of: "Tests/T/\(name)")?.name == "T")
    // A resource, by itself at the package's root and in a folder.
    #expect(layout.ownership(of: name) == .notTests)
    #expect(!layout.isCodeAlone("Sources/Lib/Kept/\(name)") && layout.isCodeAlone("Sources/Lib/Lib.swift"))
    // A folder whose name only starts the same is another, and two spellings of one name are one.
    #expect(layout.ownership(of: "Sources/Lib\u{301}/a.swift") == .noTarget && layout.ownership(of: "Sources/Library/a.swift") == .noTarget)
    #expect(PackageLayout.isInside("Sources/e\u{301}/a.swift", "Sources/\u{E9}") && !PackageLayout.isInside("Sources/Lib", "Sources/Lib"))
  }

  @Test func aFileThatIsNotSwiftIsLeftOut() throws {
    let diff = "--- a/CMakeLists.txt\n+++ b/CMakeLists.txt\n@@ -1,0 +2 @@\n+  A.swift\n--- a/A.swift\n+++ b/A.swift\n@@ -1 +1 @@\n-a\n+b\n"
    #expect(try Diff.changedSwiftLines(inUnifiedDiff: diff) == ["A.swift": [1]])
  }

  @Test func aFileRenamedWithItsTextUnchangedHasNoChangedLines() throws {
    let diff = "diff --git a/Code.txt b/Code.swift\nsimilarity index 100%\nrename from Code.txt\nrename to Code.swift\n"
    #expect(try Diff.changedSwiftLines(inUnifiedDiff: diff) == [:])
  }

  @Test func aNameGitWritesInQuotesIsRefusedAndNotDropped() {
    let diff = "--- \"a/Quote\\\"Name.swift\"\n+++ \"b/Quote\\\"Name.swift\"\n@@ -1 +1 @@\n-a\n+b\n"
    #expect(throws: Diff.Unreadable.self) { try Diff.changedSwiftLines(inUnifiedDiff: diff) }
  }
}

@Suite struct OfferTests {
  private func data(_ text: String) -> Data { Data(text.utf8) }

  @Test func aLineKeepsItsOwnEnding() {
    #expect(Offer.split(data("a\nb\n")) == [data("a\n"), data("b\n")])
    #expect(Offer.split(data("a\r\nb")) == [data("a\r\n"), data("b")])
    #expect(Offer.split(data("")) == [])
    #expect(Offer.without([2], in: data("a\nb\nc")) == data("a\nc"))
    #expect(Offer.without([3], in: data("a\nb\nc")) == data("a\nb\n"))
    #expect(Offer.without([1, 2], in: data("a\r\nb\r\n")) == data(""))
  }

  @Test func offersEveryLineThatReadsAsAChangedLine() {
    //            1     2     3     4     5     6
    let file = "x()\n}\n  y\n}\nx()\nz\n"
    // Line 2 changed. Line 4 reads the same, so git could show either as the changed one: both are offered.
    #expect(Offer.lines(in: data(file), changed: [2], leftOut: []) == [2, 4])
    #expect(Offer.lines(in: data(file), changed: [1, 3], leftOut: []) == [1, 3, 5])
    #expect(Offer.lines(in: data(file), changed: [6], leftOut: []) == [6])
    #expect(Offer.lines(in: data(file), changed: [], leftOut: []) == [])
  }

  @Test func aLineLeftOutTakesTheLinesThatReadTheSameWithIt() {
    let file = "x()\n}\n  y\n}\nx()\nz\n"
    #expect(Offer.lines(in: data(file), changed: [1, 3, 5], leftOut: [1]) == [3])
    #expect(Offer.lines(in: data(file), changed: [1, 3], leftOut: [3]) == [1, 5])
  }

  @Test func theLastLineWithoutAnEndingIsItsOwnText() {
    // "z" at the end has no line feed, so it does not read the same as the "z" before it.
    #expect(Offer.lines(in: data("z\na\nz"), changed: [1], leftOut: []) == [1])
  }
}

@Suite struct TestLogTests {
  /// The tests of a small package: three XCTest cases in two classes and one Swift Testing test.
  static func run(lower: String = "passed", pickStarts: Bool = true, pickFinishes: Bool = true) -> String {
    var lines = [
      "Test Suite 'All tests' started at 2026-12-09 12:01:47.618.",
      "Test Suite 'LibTests.xctest' started at 2026-12-09 12:01:47.619.",
      "Test Suite 'LibTests' started at 2026-12-09 12:01:47.619.",
      "Test Case '-[LibTests.LibTests testCountUp]' started.",
      "Test Case '-[LibTests.LibTests testCountUp]' passed (0.001 seconds).",
      "Test Case '-[LibTests.LibTests testLower]' started.",
      "Test Case '-[LibTests.LibTests testLower]' \(lower) (0.000 seconds).",
      "Test Suite 'LibTests' \(lower) at 2026-12-09 12:01:47.620.",
      "\t Executed 2 tests, with \(lower == "failed" ? 1 : 0) failures (0 unexpected) in 0.001 (0.002) seconds",
      "Test Suite 'LibTests.xctest' \(lower) at 2026-12-09 12:01:47.620.",
      "\t Executed 2 tests, with \(lower == "failed" ? 1 : 0) failures (0 unexpected) in 0.001 (0.002) seconds",
      "Test Suite 'All tests' \(lower) at 2026-12-09 12:01:47.620.",
      "\t Executed 2 tests, with \(lower == "failed" ? 1 : 0) failures (0 unexpected) in 0.001 (0.002) seconds",
      "\u{1B}[0;36m􀟈\u{1B}[0;0m  Test run started.",
      "􀟈  Test totals() started.",
      "􁁛  Test totals() passed after 0.001 seconds.",
      "􁁛  Test run with 1 test in 0 suites passed after 0.001 seconds.",
      "Test Suite 'All tests' started at 2026-12-09 12:01:48.249.",
      "Test Suite 'LibCrashTests.xctest' started at 2026-12-09 12:01:48.249.",
      "Test Suite 'LibCrashTests' started at 2026-12-09 12:01:48.249.",
    ]
    if pickStarts { lines.append("Test Case '-[LibCrashTests.LibCrashTests testPick]' started.") }
    if pickStarts && pickFinishes {
      lines += [
        "Test Case '-[LibCrashTests.LibCrashTests testPick]' passed (0.000 seconds).",
        "Test Suite 'LibCrashTests' passed at 2026-12-09 12:01:48.250.",
        "\t Executed 1 test, with 0 failures (0 unexpected) in 0.000 (0.001) seconds",
        "Test Suite 'LibCrashTests.xctest' passed at 2026-12-09 12:01:48.250.",
        "\t Executed 1 test, with 0 failures (0 unexpected) in 0.000 (0.001) seconds",
        "Test Suite 'All tests' passed at 2026-12-09 12:01:48.250.",
        "\t Executed 1 test, with 0 failures (0 unexpected) in 0.000 (0.002) seconds",
      ]
    } else if pickStarts {
      lines.append("Swift/ContiguousArrayBuffer.swift:690: Fatal error: Index out of range")
    }
    return lines.joined(separator: "\n") + "\n"
  }

  static let baseline = TestLog.parse(run())

  @Test func readsBothTestLibraries() {
    let log = Self.baseline
    #expect(
      log.cases == [
        .init(name: "-[LibCrashTests.LibCrashTests testPick]", outcome: .passed),
        .init(name: "-[LibTests.LibTests testCountUp]", outcome: .passed),
        .init(name: "-[LibTests.LibTests testLower]", outcome: .passed),
        .init(name: "totals()", outcome: .passed),
      ])
    #expect(log.started.count == 4)
    #expect(log.xctestCases == 3)
    #expect(log.swiftTestingCases == 1)
    #expect(log.countsMatchCases)
    #expect(log.unfinished.isEmpty)
    #expect(!log.anyFailure)
    #expect(log.isWholeRun(of: log))
  }

  @Test func readsThroughCarriageReturns() {
    #expect(TestLog.parse(Self.run().replacingOccurrences(of: "\n", with: "\r\n")) == Self.baseline)
  }

  @Test func aRunWithAnotherTestOfTheSameCountIsNotTheSameRun() {
    let other = TestLog.parse(Self.run().replacingOccurrences(of: "testCountUp", with: "testSomethingElse"))
    #expect(other.countsMatchCases)
    #expect(!other.isWholeRun(of: Self.baseline))
  }

  @Test func aLogWithoutALinePerTestIsNotAWholeRun() {
    // What SwiftMutator keeps of a quiet run: the totals, and no line for any test.
    let quiet = Self.run().lines.filter { !$0.contains("Test Case '") && !$0.contains("Test totals()") }
    let log = TestLog.parse(quiet.joined(separator: "\n"))
    #expect(log.cases.isEmpty)
    #expect(!log.countsMatchCases)
    #expect(!log.isWholeRun(of: Self.baseline))
  }

  @Test func aFailureIsSeenAtEveryLevel() {
    let failed = TestLog.parse(Self.run(lower: "failed"))
    #expect(failed.anyFailure)
    #expect(failed.cases.contains(.init(name: "-[LibTests.LibTests testLower]", outcome: .failed)))
    #expect(!failed.isWholeRun(of: Self.baseline))

    // Only the enclosing suite says so.
    let enclosing = TestLog.parse(
      Self.run().replacingOccurrences(
        of: "Test Suite 'All tests' passed at 2026-12-09 12:01:47.620.",
        with: "Test Suite 'All tests' failed at 2026-12-09 12:01:47.620."))
    #expect(enclosing.anyFailure)
    let counted = TestLog.parse(
      Self.run().replacingOccurrences(
        of: "\t Executed 1 test, with 0 failures (0 unexpected) in 0.000 (0.002) seconds",
        with: "\t Executed 1 test, with 1 failure (1 unexpected) in 0.000 (0.002) seconds"))
    #expect(counted.anyFailure)
    let swiftTesting = TestLog.parse(
      Self.run().replacingOccurrences(of: "0 suites passed after", with: "0 suites failed after"))
    #expect(swiftTesting.anyFailure)
  }

  @Test func aTestThatStartedAndNeverFinishedIsSeen() {
    let crashed = TestLog.parse(Self.run(pickFinishes: false))
    #expect(crashed.unfinished == ["-[LibCrashTests.LibCrashTests testPick]"])
    #expect(crashed.cases.count == 3)
    #expect(!crashed.isWholeRun(of: Self.baseline))
  }

  @Test func totalsThatDisagreeWithTheTestsAreSeen() {
    let lostALine = TestLog.parse(
      Self.run().replacingOccurrences(
        of: "Test Case '-[LibTests.LibTests testLower]' passed (0.000 seconds).\n", with: ""))
    #expect(!lostALine.countsMatchCases)
    let claimsTwo = TestLog.parse(Self.run().replacingOccurrences(of: "with 1 test in", with: "with 2 tests in"))
    #expect(!claimsTwo.countsMatchCases)
    // The class counts one test and names one, and the suite around it counts two.
    let enclosingClaimsMore = TestLog.parse(
      Self.run().replacingOccurrences(
        of: "\t Executed 1 test, with 0 failures (0 unexpected) in 0.000 (0.002) seconds",
        with: "\t Executed 2 tests, with 0 failures (0 unexpected) in 0.000 (0.002) seconds"))
    #expect(!enclosingClaimsMore.countsMatchCases)
    #expect(!enclosingClaimsMore.isWholeRun(of: Self.baseline))
  }

  @Test func totalsThatAreWrongInWaysThatCancelOutAreSeen() {
    // Two bundles with one test each. Their outer suites say 0 and 2, which add up to the right number.
    func bundle(_ name: String, outer: Int) -> [String] {
      [
        "Test Suite 'All tests' started at 2026-12-09 12:00:00.000.",
        "Test Suite '\(name)' started at 2026-12-09 12:00:00.000.",
        "Test Case '-[M.\(name) test]' started.",
        "Test Case '-[M.\(name) test]' passed (0.001 seconds).",
        "Test Suite '\(name)' passed at 2026-12-09 12:00:00.001.",
        "\t Executed 1 test, with 0 failures (0 unexpected) in 0.001 (0.001) seconds",
        "Test Suite 'All tests' passed at 2026-12-09 12:00:00.001.",
        "\t Executed \(outer) tests, with 0 failures (0 unexpected) in 0.001 (0.001) seconds",
      ]
    }
    let right = TestLog.parse((bundle("A", outer: 1) + bundle("B", outer: 1)).joined(separator: "\n"))
    #expect(right.countsMatchCases)
    let cancelling = TestLog.parse((bundle("A", outer: 0) + bundle("B", outer: 2)).joined(separator: "\n"))
    #expect(cancelling.cases == right.cases)
    #expect(!cancelling.countsMatchCases)
    #expect(!cancelling.isWholeRun(of: right))
  }

  @Test func aSuiteLeftOpenOrATestOutsideEverySuiteIsSeen() {
    let noTotal = TestLog.parse(
      Self.run().replacingOccurrences(
        of: "Test Suite 'All tests' passed at 2026-12-09 12:01:48.250.\n\t Executed 1 test, with 0 failures (0 unexpected) in 0.000 (0.002) seconds\n",
        with: ""))
    #expect(noTotal.cases == Self.baseline.cases)
    #expect(!noTotal.countsMatchCases)
    #expect(!TestLog.parse("Test Case '-[M.C a]' passed (0.001 seconds).").countsMatchCases)
    #expect(!TestLog.parse("Test alone() passed after 0.001 seconds.").countsMatchCases)
  }

  @Test func aLogIsTiedToItsMutantByItsFirstLines() {
    let key = MutantKey(
      path: "Sources/Lib/Lib.swift", line: 33, column: 3, mutationOperator: "ReplaceReturnValue", before: "n - 1",
      after: "0")
    let log = "Mutant:    Sources/Lib/Lib.swift:33:3\nOperator:  ReplaceReturnValue\nChange:    n - 1 → 0\n────\n" + Self.run()
    #expect(TestLog.isLog(of: key, log))
    var other = key
    other.line = 34
    #expect(!TestLog.isLog(of: other, log))
    other = key
    other.mutationOperator = "ChangeArithmeticOperator"
    #expect(!TestLog.isLog(of: other, log))
    #expect(!TestLog.isLog(of: key, Self.run()))  // the baseline's log names no mutant
  }

  @Test func readsSkipsAndLeavesOutLinesForOneArgument() {
    let log = TestLog.parse(
      """
      Test Suite 'C' started at 2026-12-09 03:55:44.000.
      Test Case '-[M.C b]' skipped (0.001 seconds).
      Test Suite 'C' passed at 2026-12-09 03:55:44.514.
      \t Executed 1 test, with 1 test skipped and 0 failures (0 unexpected) in 6.321 (6.324) seconds
      􀟈  Test run started.
      􀟈  Test each(value:) started.
      􀟈  Test case passing 1 argument value → 1 to each(value:) started.
      􁁛  Test case passing 1 argument value → 1 to each(value:) passed after 0.001 seconds.
      􁁛  Test each(value:) with 2 test cases passed after 0.001 seconds.
      􀙟  Test later() skipped.
      􁁛  Test run with 2 tests in 0 suites passed after 0.001 seconds.
      """)
    #expect(
      log.cases == [
        .init(name: "-[M.C b]", outcome: .skipped),
        .init(name: "each(value:)", outcome: .passed),
        .init(name: "later()", outcome: .skipped),
      ])
    #expect(log.countsMatchCases)
    #expect(log.unfinished.isEmpty)
    #expect(!log.anyFailure)
  }
}

@Suite struct ToolFilesTests {
  static let mutantLine = """
    {"activated":true,"column":33,"endedBy":"exited","exitStatus":0,"kind":"mutant","line":925,"switchID":"C_1_925_33",\
    "log":"a.log","mutationOperatorId":"RelationalOperatorReplacement","outcome":"passed","session":1,\
    "path":"Sources/B/C.swift","snapshot":{"after":"true","before":"self.count == c"}}
    """
  static let header = #"{"kind":"header","session":1,"usingTestPlan":true}"#
  static let end = #"{"kind":"end","session":1,"reason":"finished","recorded":1}"#

  private func shape(_ lines: String...) -> ToolResults.Shape {
    ToolResults(jsonLines: lines.joined(separator: "\n")).shape
  }
  private func isUnusable(_ shape: ToolResults.Shape) -> Bool {
    if case .unusable = shape { return true } else { return false }
  }

  @Test func readsAFinishedRun() {
    let text = """
      {"kind":"header","session":1,"usingTestPlan":true,"timeoutSeconds":20,\
      "provenance":{"host":"a-machine","swiftMutator":{"version":"0.1.0","executableSHA256":"6fa6"}}}
      \(Self.mutantLine)
      \(Self.end)
      """
    let results = ToolResults(jsonLines: text)
    #expect(results.shape == .finished)
    #expect(results.usedTestPlan)
    #expect(results.timeoutSeconds == 20)
    #expect(results.toolVersion == "0.1.0")
    #expect(results.toolSHA256 == "6fa6")
    #expect(
      results.mutants == [
        ToolResult(
          key: MutantKey(
            path: "Sources/B/C.swift", line: 925, column: 33, mutationOperator: "RelationalOperatorReplacement",
            before: "self.count == c", after: "true"),
          outcome: "passed", activated: true, endedBy: "exited", exitStatus: 0, log: "a.log", switchID: "C_1_925_33")
      ])
  }

  @Test func readsARunStoppedAtItsBuild() {
    let results = ToolResults(
      jsonLines: #"{"detail":"baselineTestFailed","kind":"stopped","reason":"failed","step":"baseline"}"#)
    #expect(
      results.shape == .stoppedBeforeMutants(step: "baseline", detail: "baselineTestFailed", reason: "failed"))
  }

  @Test func refusesAnythingThatIsNotOneWholeSession() {
    #expect(shape(Self.header, Self.mutantLine, Self.end) == .finished)
    #expect(isUnusable(shape(Self.header, Self.mutantLine)))  // no end
    #expect(isUnusable(shape(Self.header, Self.end)))  // the end counts a mutant that is not there
    #expect(isUnusable(shape(Self.header, Self.mutantLine, Self.end, Self.header, Self.mutantLine, Self.end)))
    #expect(isUnusable(shape(Self.header, Self.mutantLine, #"{"kind":"end","session":1,"reason":"stopped","recorded":1}"#)))
    #expect(isUnusable(shape(Self.header, "not json", Self.end)))
    #expect(isUnusable(shape(Self.header, #"{"kind":"mutant","session":1,"outcome":"passed"}"#, Self.end)))
    #expect(isUnusable(shape("")))
    // No line names a session.
    #expect(
      isUnusable(
        shape(
          #"{"kind":"header","usingTestPlan":true}"#, Self.mutantLine.replacingOccurrences(of: #""session":1,"#, with: ""),
          #"{"kind":"end","reason":"finished","recorded":1}"#)))
    // A header of one session, a mutant of another and the end of a third.
    #expect(
      isUnusable(
        shape(
          Self.header, Self.mutantLine.replacingOccurrences(of: #""session":1"#, with: #""session":2"#),
          #"{"kind":"end","session":3,"reason":"finished","recorded":1}"#)))
  }

  @Test func aValueOfTheWrongTypeMakesTheLineUnreadable() {
    let numberForTruth = Self.mutantLine.replacingOccurrences(of: #""activated":true"#, with: #""activated":1"#)
    #expect(isUnusable(shape(Self.header, numberForTruth, Self.end)))
    let truthForNumber = Self.mutantLine.replacingOccurrences(of: #""exitStatus":0"#, with: #""exitStatus":false"#)
    #expect(isUnusable(shape(Self.header, truthForNumber, Self.end)))
  }

  @Test func aLogNameThatIsAPathIsNotUsed() {
    let outside = Self.mutantLine.replacingOccurrences(of: #""log":"a.log""#, with: #""log":"../../a.log""#)
    let results = ToolResults(jsonLines: [Self.header, outside, Self.end].joined(separator: "\n"))
    #expect(results.shape == .finished)
    #expect(results.mutants.map(\.log) == [nil])
  }

  @Test func seesARerun() {
    let rerun = Self.mutantLine.replacingOccurrences(of: #""kind":"mutant""#, with: #""kind":"mutant","rerun":{"of":1}"#)
    #expect(ToolResults(jsonLines: [Self.header, rerun, Self.end].joined(separator: "\n")).mutants.map(\.isRerun) == [true])
  }

  static func plan(file: String) -> Data {
    Data(
      """
      {"mutatedProject":"../Fixture_plan.noindex","mappings":[{"filePath":"\(file)","mappings":[
      {"filePath":"\(file)","id":"Lib_ba90_SwapTernary_11_16_356","mutationOperatorId":"SwapTernary",
      "position":{"column":16,"line":11,"utf8Offset":356},
      "snapshot":{"after":"a < b ? b :  a","before":"a < b ? a : b","description":"swapped"}}]}]}
      """.utf8)
  }

  @Test func readsAPlan() throws {
    let plan = try ToolPlan(json: Self.plan(file: "Sources/Lib/Lib.swift"))
    #expect(plan.mutatedProject == "../Fixture_plan.noindex")
    #expect(plan.mutants.map(\.id) == ["Lib_ba90_SwapTernary_11_16_356"])
    #expect(
      plan.mutants.map(\.key) == [
        MutantKey(
          path: "Sources/Lib/Lib.swift", line: 11, column: 16, mutationOperator: "SwapTernary",
          before: "a < b ? a : b", after: "a < b ? b :  a")
      ])
  }

  @Test func refusesAPlanThatNamesAFileOutsideTheProject() {
    #expect(throws: ToolPlan.Unusable.self) { try ToolPlan(json: Self.plan(file: "../Other/Lib.swift")) }
    #expect(throws: ToolPlan.Unusable.self) { try ToolPlan(json: Self.plan(file: "/tmp/Lib.swift")) }
  }
}

@Suite struct BlameTests {
  static let rewritten = """
    public func lower(_ a: Rank, _ b: Rank) -> Rank {
      if __M.environment["Lib_SwapTernary_11_16_356"] != nil, __M.ran {
      a < b ? b :  a
      } else if __M.environment["Lib_RelationalBoundary_11_5_345"] != nil, __M.ran {
      a <= b ? a : b
      } else {
      a < b ? a : b
      }
    }
    """

  @Test func readsAnErrorOnceThroughColourCodes() {
    let log = """
      [46 / 99] Lib
      /w/Fixture_plan.noindex/Sources/Lib/Lib.swift:5:5: \u{1B}[1;31merror: \u{1B}[1;39mreferencing operator \
      function '<=' on 'Comparable' requires that 'Rank' conform to 'Comparable'\u{1B}[0;0m
       5 |   a <= b ? a : b
         |     `- error: referencing operator function '<=' on 'Comparable'
      /w/Fixture_plan.noindex/Sources/Lib/Lib.swift:5:5: error: referencing operator \
      function '<=' on 'Comparable' requires that 'Rank' conform to 'Comparable'
      /w/Fixture_plan.noindex/Sources/Lib/Lib.swift:9:1: warning: something else
      error: Build failed
      """
    #expect(
      Blame.errors(inBuildLog: log) == [
        .init(
          path: "/w/Fixture_plan.noindex/Sources/Lib/Lib.swift", line: 5,
          message: "referencing operator function '<=' on 'Comparable' requires that 'Rank' conform to 'Comparable'")
      ])
  }

  @Test func blamesTheSwitchAboveTheError() {
    #expect(Blame.switchID(above: 5, inRewritten: Self.rewritten) == "Lib_RelationalBoundary_11_5_345")
    #expect(Blame.switchID(above: 3, inRewritten: Self.rewritten) == "Lib_SwapTernary_11_16_356")
    let withCarriageReturns = Self.rewritten.replacingOccurrences(of: "\n", with: "\r\n")
    #expect(Blame.switchID(above: 5, inRewritten: withCarriageReturns) == "Lib_RelationalBoundary_11_5_345")
  }

  @Test func blamesNothingAboveTheFirstSwitchOrOutsideTheFile() {
    #expect(Blame.switchID(above: 1, inRewritten: Self.rewritten) == nil)
    #expect(Blame.switchID(above: 2, inRewritten: Self.rewritten) == nil)  // the error is on the switch's own line
    #expect(Blame.switchID(above: 99, inRewritten: Self.rewritten) == nil)
  }
}

@Suite struct ShellTests {
  private func scratch() -> URL {
    FileManager.default.temporaryDirectory.appendingPathComponent("telltale-test-\(UUID().uuidString)")
  }
  private func alive(_ pid: pid_t) -> Bool { kill(pid, 0) == 0 }

  /// Whether none of the processes is there any more within 10 s. A process that was killed is there until
  /// its parent has taken its status, and on a loaded machine that can take more than a moment; one that
  /// was not killed goes on for the 20 s it sleeps.
  private func allGone(_ pids: [pid_t]) -> Bool {
    let deadline = Date().addingTimeInterval(10)
    while pids.contains(where: alive) {
      guard Date() < deadline else { return false }
      usleep(50_000)
    }
    return true
  }

  @Test func writesOutputAndErrorsToTheLog() throws {
    let log = scratch()
    defer { try? FileManager.default.removeItem(at: log) }
    let result = try Shell.run(
      "/bin/sh", ["-c", "echo out; echo err 1>&2; exit 3"], in: URL(fileURLWithPath: "/"), output: log, timeout: 10)
    #expect(result.status == 3)
    #expect(!result.timedOut)
    #expect(try String(contentsOf: log, encoding: .utf8) == "out\nerr\n")
  }

  @Test func keepsErrorsApartWhenAskedTo() throws {
    let (log, errors) = (scratch(), scratch())
    defer {
      try? FileManager.default.removeItem(at: log)
      try? FileManager.default.removeItem(at: errors)
    }
    _ = try Shell.run(
      "/bin/sh", ["-c", "printf 'Test Case one'; echo ' in the middle' 1>&2; echo ' passed'"],
      in: URL(fileURLWithPath: "/"), output: log, errors: errors, timeout: 10)
    #expect(try String(contentsOf: log, encoding: .utf8) == "Test Case one passed\n")
    #expect(try String(contentsOf: errors, encoding: .utf8) == " in the middle\n")
  }

  @Test func capturesOutputAndThrowsOnFailure() throws {
    #expect(try Shell.capture("/bin/sh", ["-c", "pwd"], in: URL(fileURLWithPath: "/usr")) == "/usr\n")
    #expect(throws: CommandFailure.self) {
      try Shell.capture("/bin/sh", ["-c", "echo no 1>&2; exit 1"], in: URL(fileURLWithPath: "/"))
    }
    #expect(throws: CommandFailure.self) {
      try Shell.capture("/bin/sh", ["-c", "sleep 20"], in: URL(fileURLWithPath: "/"), timeout: 0.2, grace: 0.2)
    }
    #expect(throws: CommandFailure.self) {
      try Shell.capture("/no/such/command", [], in: URL(fileURLWithPath: "/"))
    }
  }

  @Test func doesNotHandOnTheVariablesThatMoveGitOrTheBuild() throws {
    setenv("GIT_DIFF_OPTS", "--unified=1", 1)
    setenv("SWIFTPM_BUILD_DIR", "/elsewhere", 1)
    setenv("TELLTALE_TEST_KEPT", "kept", 1)
    defer {
      unsetenv("GIT_DIFF_OPTS")
      unsetenv("SWIFTPM_BUILD_DIR")
      unsetenv("TELLTALE_TEST_KEPT")
    }
    let said = try Shell.capture(
      "/bin/sh", ["-c", "echo ${GIT_DIFF_OPTS:-none} ${SWIFTPM_BUILD_DIR:-none} $TELLTALE_TEST_KEPT ${GIT_INDEX_FILE:-none}"],
      in: URL(fileURLWithPath: "/"), environment: ["GIT_INDEX_FILE": "given"])
    #expect(said == "none none kept given\n")
  }

  @Test func reportsTheSignalThatEndedACommand() throws {
    let log = scratch()
    defer { try? FileManager.default.removeItem(at: log) }
    let result = try Shell.run(
      "/bin/sh", ["-c", "kill -9 $$"], in: URL(fileURLWithPath: "/"), output: log, timeout: 10)
    #expect(result.status == 128 + 9)
  }

  /// Kills each process whose id a command wrote to the log, one to a line, and the process group it leads, if it
  /// leads one. A test that starts what sleeps calls it in a `defer`, so that nothing it started is left running
  /// when the behaviour under test is broken or an expectation fails.
  private func endProcesses(namedIn log: URL) {
    let text = (try? String(contentsOf: log, encoding: .utf8)) ?? ""
    for pid in text.lines.compactMap({ pid_t($0) }) where pid > 1 {
      kill(-pid, SIGKILL)
      kill(pid, SIGKILL)
    }
  }

  @Test func aCommandThatIgnoresTheRequestToStopIsKilledWithItsChildren() throws {
    let log = scratch()
    defer { try? FileManager.default.removeItem(at: log) }
    defer { endProcesses(namedIn: log) }
    // The shell ignores SIGTERM, and so does the child it starts; the child writes the shell's id, and the shell
    // the child's. The limit of 3 s leaves whole seconds for both to start and write them, also on a loaded
    // machine; without it the command would go on for 60 s.
    let result = try Shell.run(
      "/bin/sh", ["-c", "trap '' TERM; sh -c \"trap '' TERM; echo $$; sleep 60\" & echo $!; wait"],
      in: URL(fileURLWithPath: "/"), output: log, timeout: 3, grace: 1)
    #expect(result.timedOut)
    // Stopped at its limit and killed at the end of its grace, at about 4 s: long before the 60 s it would go on for.
    #expect(result.seconds < 30)
    let pids = try String(contentsOf: log, encoding: .utf8).lines.compactMap { pid_t($0) }
    #expect(pids.count == 2)
    #expect(allGone(pids))
  }

  @Test func aChildLeftBehindDoesNotOutliveTheCommand() throws {
    let log = scratch()
    defer { try? FileManager.default.removeItem(at: log) }
    defer { endProcesses(namedIn: log) }
    let result = try Shell.run(
      "/bin/sh", ["-c", "sleep 20 & echo $!"], in: URL(fileURLWithPath: "/"), output: log, timeout: 10)
    #expect(result.succeeded)
    #expect(result.seconds < 5)
    let pids = try String(contentsOf: log, encoding: .utf8).lines.compactMap { pid_t($0) }
    #expect(pids.count == 1)
    #expect(allGone(pids))
  }
}

@Suite struct OptionsTests {
  @Test func refusesArgumentsThatMoveOrSkipTheBuildOrHideTheTests() {
    #expect(MutantsOptions.refusedArgument(in: ["--traits", "A,B", "--filter", "^X\\."]) == nil)
    #expect(MutantsOptions.refusedArgument(in: ["--scratch-path", "/x"]) == "--scratch-path")
    #expect(MutantsOptions.refusedArgument(in: ["--filter", "X", "--scratch-path=/x"]) == "--scratch-path=/x")
    #expect(MutantsOptions.refusedArgument(in: ["--build-path=/x"]) == "--build-path=/x")
    #expect(MutantsOptions.refusedArgument(in: ["-C", "elsewhere"]) == "-C")
    #expect(MutantsOptions.refusedArgument(in: ["--skip-build"]) == "--skip-build")
    #expect(MutantsOptions.refusedArgument(in: ["--parallel"]) == "--parallel")
    #expect(MutantsOptions.refusedArgument(in: ["-q"]) == "-q")
    #expect(MutantsOptions.refusedArgument(in: ["--verbose"]) == nil)
  }

  @Test func takesThisMachinesFoldersOutOfText() {
    let scrubber = Scrubber(work: URL(fileURLWithPath: "/w/run 1"), project: URL(fileURLWithPath: "/p/Proj"))
    #expect(scrubber("/w/run 1/attempt-1/x.swift: no '<=' in /p/Proj/S.swift") == "<work>/attempt-1/x.swift: no '<=' in <project>/S.swift")
    #expect(scrubber("\(NSHomeDirectory())/Library/x") == "<home>/Library/x")
    #expect(scrubber("a < b") == "a < b")
  }

  @Test func cutsOtherAbsolutePathsOutOfMessagesAndKeepsWhatIsNotOne() {
    let scrubber = Scrubber(work: URL(fileURLWithPath: "/w/run"), project: URL(fileURLWithPath: "/p/Proj"))
    #expect(scrubber.message("error in /opt/sdk/usr/include/x.h: no 'a / b' here") == "error in x.h: no 'a / b' here")
    #expect(scrubber.message("/w/run/attempt-1/S.swift:3: bad") == "<work>/attempt-1/S.swift:3: bad")
    #expect(scrubber.message("Sources/Lib/Lib.swift:11: a/b and x / y") == "Sources/Lib/Lib.swift:11: a/b and x / y")
    // What the user passed is kept but for this machine's own folders.
    #expect(scrubber("^X|/opt/elsewhere/y") == "^X|/opt/elsewhere/y")
  }
}
