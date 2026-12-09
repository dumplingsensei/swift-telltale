import Foundation
import Testing

@testable import TelltaleCore

@Suite struct DiffTests {
  @Test func readsAddedLinesAndSkipsDeletions() {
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
    #expect(Diff.changedLines(inUnifiedDiff: diff) == ["Sources/Lib/A.swift": [3, 11, 12, 13]])
  }

  @Test func readsAPathWithASpaceAndLeavesOutADeletedFile() {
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
    #expect(Diff.changedLines(inUnifiedDiff: diff) == ["Tests/T/Counted Tests.swift": [1, 2]])
  }

  @Test func anAddedLineThatLooksLikeAHeaderIsContent() {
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
    #expect(Diff.changedLines(inUnifiedDiff: diff) == ["A.swift": [2, 3, 11]])
  }
}

@Suite struct TestLogTests {
  static let baseline = """
    Building for debugging...
    Build complete! (6.07 sec)
    Test Suite 'All tests' started at 2026-12-09 12:01:47.618.
    Test Suite 'LibTests.xctest' started at 2026-12-09 12:01:47.619.
    Test Suite 'LibTests' started at 2026-12-09 12:01:47.619.
    Test Case '-[LibTests.LibTests testCountUp]' started.
    Test Case '-[LibTests.LibTests testCountUp]' passed (0.001 seconds).
    Test Case '-[LibTests.LibTests testLower]' started.
    Test Case '-[LibTests.LibTests testLower]' passed (0.000 seconds).
    Test Suite 'LibTests' passed at 2026-12-09 12:01:47.620.
    \t Executed 2 tests, with 0 failures (0 unexpected) in 0.001 (0.002) seconds
    Test Suite 'LibTests.xctest' passed at 2026-12-09 12:01:47.620.
    \t Executed 2 tests, with 0 failures (0 unexpected) in 0.001 (0.002) seconds
    Test Suite 'All tests' passed at 2026-12-09 12:01:47.620.
    \t Executed 2 tests, with 0 failures (0 unexpected) in 0.001 (0.002) seconds
    \u{1B}[0;36m􀟈\u{1B}[0;0m  Test run started.
    􀟈  Test totals() started.
    􁁛  Test totals() passed after 0.001 seconds.
    􁁛  Test run with 1 test in 0 suites passed after 0.001 seconds.
    """

  /// A mutant's log as SwiftMutator keeps it: suite counts, and no line per test.
  static let survivor = """
    Mutant:    Sources/Lib/Lib.swift:33:3
    Outcome:   mutant survived
    ────────────────────────────────────────
    􁁛 Test run with 1 test in 0 suites passed after 0.001 seconds.
    Test Suite 'All tests' started at 2026-12-09 12:02:12.830.
    Test Suite 'LibTests' started at 2026-12-09 12:02:12.830.
    Test Suite 'LibTests' passed at 2026-12-09 12:02:12.831.
    \t Executed 2 tests, with 0 failures (0 unexpected) in 0.001 (0.001) seconds
    Test Suite 'All tests' passed at 2026-12-09 12:02:12.831.
    \t Executed 2 tests, with 0 failures (0 unexpected) in 0.001 (0.002) seconds
    """

  @Test func readsBothTestLibrariesFromABaseline() {
    let log = TestLog.parse(Self.baseline)
    #expect(
      log.cases == [
        .init(name: "-[LibTests.LibTests testCountUp]", outcome: .passed),
        .init(name: "-[LibTests.LibTests testLower]", outcome: .passed),
        .init(name: "totals()", outcome: .passed),
      ])
    #expect(log.classes == ["LibTests": .init(executed: 2)])
    #expect(log.swiftTestingTests == 1)
    #expect(log.executed == 3)
    #expect(log.countsMatchCases)
    #expect(!log.anyFailure)
  }

  @Test func aSurvivorsLogHasTheBaselinesCounts() {
    let log = TestLog.parse(Self.survivor)
    #expect(log.cases.isEmpty)
    #expect(log.hasCounts(of: TestLog.parse(Self.baseline)))
  }

  @Test func aRunThatLostATestDoesNotHaveTheBaselinesCounts() {
    let short = Self.survivor.replacingOccurrences(of: "Executed 2 tests", with: "Executed 1 test")
    #expect(!TestLog.parse(short).hasCounts(of: TestLog.parse(Self.baseline)))
    let noSwiftTesting = Self.survivor.replacingOccurrences(of: "with 1 test in", with: "with 0 tests in")
    #expect(!TestLog.parse(noSwiftTesting).hasCounts(of: TestLog.parse(Self.baseline)))
  }

  @Test func readsFailuresAndSkips() {
    let log = TestLog.parse(
      """
      Test Case '-[M.C a]' failed (0.045 seconds).
      Test Case '-[M.C b]' skipped (0.001 seconds).
      Test Suite 'C' failed at 2026-12-09 03:55:44.514.
      \t Executed 2 tests, with 1 test skipped and 1 failure (0 unexpected) in 6.321 (6.324) seconds
      􀢄  Test broken() failed after 0.001 seconds with 1 issue.
      􀙟  Test later() skipped.
      􀢄  Test run with 2 tests in 0 suites failed after 0.001 seconds with 1 issue.
      """)
    #expect(log.classes == ["C": .init(executed: 2, skipped: 1, failures: 1, suitesFailed: 1)])
    #expect(log.cases.map(\.outcome) == [.failed, .skipped, .failed, .skipped])
    #expect(log.swiftTestingRunsFailed == 1)
    #expect(log.anyFailure)
  }

  @Test func aBaselineWhoseCountsAndNamesDisagreeIsSeen() {
    let cut = Self.baseline.replacingOccurrences(
      of: "Test Case '-[LibTests.LibTests testLower]' passed (0.000 seconds).\n", with: "")
    #expect(!TestLog.parse(cut).countsMatchCases)
  }
}

@Suite struct ToolFilesTests {
  static let mutantLine = """
    {"activated":true,"column":33,"endedBy":"exited","exitStatus":0,"kind":"mutant","line":925,\
    "log":"a.log","mutationOperatorId":"RelationalOperatorReplacement","outcome":"passed",\
    "path":"Sources/B/C.swift","snapshot":{"after":"true","before":"self.count == c"}}
    """

  @Test func readsAFinishedRun() {
    let text = """
      {"kind":"header","usingTestPlan":true,"timeoutSeconds":20,\
      "provenance":{"host":"a-machine","swiftMutator":{"version":"0.1.0","executableSHA256":"6fa6"}}}
      \(Self.mutantLine)
      {"kind":"end","reason":"finished","recorded":1}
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
          outcome: "passed", activated: true, endedBy: "exited", exitStatus: 0, log: "a.log")
      ])
  }

  @Test func readsARunStoppedAtItsBuild() {
    let results = ToolResults(
      jsonLines: #"{"detail":"baselineTestFailed","kind":"stopped","reason":"failed","step":"baseline"}"#)
    #expect(results.shape == .stoppedBeforeMutants(step: "baseline", detail: "baselineTestFailed"))
  }

  @Test func refusesAnythingThatIsNotOneWholeSession() {
    let header = #"{"kind":"header","usingTestPlan":true}"#
    let end = #"{"kind":"end","reason":"finished","recorded":1}"#
    func shape(_ lines: String...) -> ToolResults.Shape { ToolResults(jsonLines: lines.joined(separator: "\n")).shape }
    func isUnusable(_ shape: ToolResults.Shape) -> Bool {
      if case .unusable = shape { return true } else { return false }
    }
    #expect(isUnusable(shape(header, Self.mutantLine)))  // no end
    #expect(isUnusable(shape(header, end)))  // the end counts a mutant that is not there
    #expect(isUnusable(shape(header, Self.mutantLine, end, header, Self.mutantLine, end)))  // two sessions
    #expect(isUnusable(shape(header, Self.mutantLine, #"{"kind":"end","reason":"stopped","recorded":1}"#)))
    #expect(isUnusable(shape(header, "not json", end)))
    #expect(isUnusable(shape(header, #"{"kind":"mutant","outcome":"passed"}"#, end)))  // a mutant with no place
    #expect(isUnusable(shape("")))
  }

  @Test func readsAPlan() throws {
    let plan = try ToolPlan(
      json: Data(
        """
        {"mutatedProject":"../Fixture_plan.noindex","mappings":[{"filePath":"Sources/Lib/Lib.swift","mappings":[
        {"filePath":"Sources/Lib/Lib.swift","id":"Lib_ba90_SwapTernary_11_16_356","mutationOperatorId":"SwapTernary",
        "position":{"column":16,"line":11,"utf8Offset":356},
        "snapshot":{"after":"a < b ? b :  a","before":"a < b ? a : b","description":"swapped"}}]}]}
        """.utf8))
    #expect(plan.mutatedProject == "../Fixture_plan.noindex")
    #expect(plan.mutants.map(\.id) == ["Lib_ba90_SwapTernary_11_16_356"])
    #expect(
      plan.mutants.map(\.key) == [
        MutantKey(
          path: "Sources/Lib/Lib.swift", line: 11, column: 16, mutationOperator: "SwapTernary",
          before: "a < b ? a : b", after: "a < b ? b :  a")
      ])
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
  }

  @Test func blamesNothingAboveTheFirstSwitchOrOutsideTheFile() {
    #expect(Blame.switchID(above: 1, inRewritten: Self.rewritten) == nil)
    #expect(Blame.switchID(above: 2, inRewritten: Self.rewritten) == nil)  // the error is on the switch's own line
    #expect(Blame.switchID(above: 99, inRewritten: Self.rewritten) == nil)
  }
}

@Suite struct ExclusionsTests {
  @Test func addsADirectiveAboveEachLineLeftOut() {
    var exclusions = Exclusions()
    exclusions.leaveOut(path: "A.swift", line: 2)
    exclusions.leaveOut(path: "A.swift", line: 3)
    let again = exclusions.leaveOut(path: "A.swift", line: 3)
    #expect(!again)
    let source = "one\n  two\n\tthree\nfour\n"
    #expect(
      exclusions.applied(to: source, path: "A.swift")
        == "one\n  // muter:disable-next-line\n  two\n\t// muter:disable-next-line\n\tthree\nfour\n")
    #expect(exclusions.applied(to: source, path: "B.swift") == source)
  }

  @Test func mapsTheClonesLinesBackToTheFilesOwn() {
    var exclusions = Exclusions()
    exclusions.leaveOut(path: "A.swift", line: 2)
    exclusions.leaveOut(path: "A.swift", line: 3)
    // Clone: 1 one, 2 comment, 3 two, 4 comment, 5 three, 6 four.
    let own = (1...6).map { exclusions.ownLine(ofCloneLine: $0, path: "A.swift") }
    #expect(own == [1, nil, 2, nil, 3, 4])
    #expect(exclusions.ownLine(ofCloneLine: 5, path: "B.swift") == 5)
  }
}
