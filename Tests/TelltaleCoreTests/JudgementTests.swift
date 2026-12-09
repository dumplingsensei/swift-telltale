import Foundation
import Testing

@testable import TelltaleCore

private func key(_ line: Int, _ after: String = "x", path: String = "Sources/Lib/Lib.swift") -> MutantKey {
  MutantKey(path: path, line: line, column: 3, mutationOperator: "Op", before: "y", after: after)
}

private func result(
  _ key: MutantKey, _ outcome: String, activated: Bool? = true, endedBy: String? = "exited", exitStatus: Int? = 0,
  log: String? = "log"
) -> ToolResult {
  ToolResult(key: key, outcome: outcome, activated: activated, endedBy: endedBy, exitStatus: exitStatus, log: log)
}

private let baseline = TestLog.parse(TestLogTests.baseline)
private let whole = TestLog.parse(TestLogTests.survivor)

@Suite struct JudgeTests {
  private func judge(_ result: ToolResult, log: TestLog? = whole, someMutantRan: Bool = true) -> Judgement {
    Judge.judge(result, log: log, baseline: baseline, someMutantRan: someMutantRan, timeoutSeconds: 20)
  }

  @Test func aFailedTestOrACrashWithTheCodeRunIsKilled() {
    #expect(judge(result(key(1), "failed", endedBy: "stoppedAtFailedTest", exitStatus: nil)).verdict == .killed)
    #expect(judge(result(key(1), "runtimeError", endedBy: "stoppedAtCrash", exitStatus: nil)).verdict == .killed)
  }

  @Test func aFailedTestWithoutTheCodeRunIsNotDeterminable() {
    for activated in [false, nil] as [Bool?] {
      let judgement = judge(result(key(1), "failed", activated: activated, exitStatus: 1))
      #expect(judgement.verdict == .notDeterminable)
      #expect(judgement.reason == .failedButNotRecordedAsRun)
    }
  }

  @Test func passingWithTheCodeRunAndTheBaselinesTestsIsSurvived() {
    #expect(judge(result(key(1), "passed")) == Judgement(.survived))
  }

  @Test func passingIsNotSurvivedUnlessTheRunIsShownWhole() {
    let short = TestLog.parse(TestLogTests.survivor.replacingOccurrences(of: "Executed 2 tests", with: "Executed 1 test"))
    let failing = TestLog.parse(
      TestLogTests.survivor.replacingOccurrences(of: "'LibTests' passed at", with: "'LibTests' failed at"))
    let cases: [Judgement] = [
      judge(result(key(1), "passed"), log: short),
      judge(result(key(1), "passed"), log: nil),
      judge(result(key(1), "passed"), log: failing),
      judge(result(key(1), "passed", endedBy: "stoppedAtFailedTest")),
      judge(result(key(1), "passed", exitStatus: 1)),
      judge(result(key(1), "passed", exitStatus: nil)),
    ]
    for judgement in cases {
      #expect(judgement.verdict == .notDeterminable)
      #expect(judgement.reason == .testRunNotTheBaselines)
    }
  }

  @Test func passingWithoutTheCodeRunIsNotReachedOnlyIfTheRecordWorks() {
    #expect(judge(result(key(1), "passed", activated: false)) == Judgement(.notReached))
    let unproven = judge(result(key(1), "passed", activated: false), someMutantRan: false)
    #expect(unproven.verdict == .notDeterminable)
    #expect(unproven.reason == .recordOfRunningNotShownToWork)
    #expect(judge(result(key(1), "passed", activated: nil)).reason == .unexpectedResult)
  }

  @Test func aNotReachedMutantStillNeedsAWholeRun() {
    #expect(judge(result(key(1), "passed", activated: false), log: nil).reason == .testRunNotTheBaselines)
  }

  @Test func everythingElseIsNotDeterminable() {
    let timeout = judge(result(key(1), "timeout", endedBy: "timedOut", exitStatus: nil))
    #expect(timeout.reason == .timedOut)
    #expect(timeout.detail == "its test run was stopped at the time limit of 20 s")
    #expect(judge(result(key(1), "buildError", activated: nil, endedBy: "couldNotRun")).reason == .buildError)
    #expect(judge(result(key(1), "somethingNew")).reason == .unexpectedResult)
    var rerun = result(key(1), "failed")
    rerun.isRerun = true
    #expect(judge(rerun).reason == .unexpectedResult)
  }
}

@Suite struct ComposeTests {
  private func judgements(
    listed: [MutantKey], tested: [MutantKey]? = nil, results: [ToolResult], blamed: [MutantKey: String] = [:]
  ) -> [MutantKey: Judgement] {
    Compose.judgements(
      listed: listed, tested: tested ?? listed, results: results, log: { _ in whole }, baseline: baseline,
      blamed: blamed, timeoutSeconds: 20)
  }

  @Test func everyListedMutantGetsOneJudgement() {
    let all = [key(1), key(2), key(3), key(4), key(5), key(6)]
    let found = judgements(
      listed: all, tested: [key(1), key(2), key(3), key(4)],
      results: [
        result(key(1), "failed", exitStatus: 1), result(key(2), "passed"),
        result(key(4), "passed"), result(key(4), "passed"),
      ], blamed: [key(5): "no '<=' for Rank"])
    #expect(found.count == 6)
    #expect(found[key(1)]?.verdict == .killed)
    #expect(found[key(2)]?.verdict == .survived)
    #expect(found[key(3)]?.reason == .noResult)
    #expect(found[key(4)]?.reason == .moreThanOneResult)
    #expect(found[key(5)] == .unknown(.doesNotCompile, "the build failed at its code: no '<=' for Rank"))
    #expect(found[key(6)]?.reason == .leftOutWithItsLine)
  }

  @Test func twoMutantsOfOnePlaceAreToldApartByTheirText() {
    let found = judgements(
      listed: [key(1, "true"), key(1, "false")],
      results: [result(key(1, "true"), "passed"), result(key(1, "false"), "failed", exitStatus: 1)])
    #expect(found[key(1, "true")]?.verdict == .survived)
    #expect(found[key(1, "false")]?.verdict == .killed)
  }

  @Test func notReachedNeedsSomeMutantOfTheRunRecordedAsRun() {
    let alone = judgements(listed: [key(1)], results: [result(key(1), "passed", activated: false)])
    #expect(alone[key(1)]?.reason == .recordOfRunningNotShownToWork)
    let withAnother = judgements(
      listed: [key(1), key(2)],
      results: [result(key(1), "passed", activated: false), result(key(2), "failed", exitStatus: 1)])
    #expect(withAnother[key(1)]?.verdict == .notReached)
  }

  @Test func baselinesAreComparedTestByTest() {
    #expect(Compose.difference(ownBaseline: baseline, toolBaseline: baseline) == nil)
    let renamed = TestLog.parse(TestLogTests.baseline.replacingOccurrences(of: "testLower", with: "testOther"))
    #expect(Compose.difference(ownBaseline: baseline, toolBaseline: renamed) != nil)
    let failing = TestLog.parse(
      TestLogTests.baseline.replacingOccurrences(of: "testLower]' passed", with: "testLower]' failed"))
    #expect(Compose.difference(ownBaseline: baseline, toolBaseline: failing) != nil)
    #expect(Compose.difference(ownBaseline: baseline, toolBaseline: TestLog()) != nil)
    #expect(Compose.difference(ownBaseline: baseline, toolBaseline: whole) != nil)  // counts, but no names
  }

  @Test func countsCarryTheirDenominators() throws {
    let source = [
      "func f(_ a: Int) -> Int {",  // 1
      "  // a comment",  // 2
      "",  // 3
      "  let b = a + 1",  // 4: two mutants
      "  let c = b",  // 5: none
      "  let d = c",  // 6: none
      "  return d > 0 ? d : 0",  // 7: one mutant
      "}",  // 8: none
      "let unchanged = 1 < 2",  // 9: a mutant on a line that did not change
    ].joined(separator: "\n")
    let found: [MutantKey: Judgement] = [
      key(4, "a - 1"): Judgement(.killed),
      key(4, "0"): Judgement(.survived),
      key(7): .unknown(.timedOut, "stopped"),
      key(9): Judgement(.notReached),
    ]
    var report = MutantsReport(status: .judged, commit: "c", mergeBase: "b", testArguments: [])
    Compose.fill(
      &report,
      changed: ["Sources/Lib/Lib.swift": Array(1...8), "Tests/T.swift": [1, 2, 3], "Package.swift": [4]],
      kind: { $0.hasPrefix("Sources/") ? .source : $0.hasPrefix("Tests/") ? .test : .other },
      source: { $0 == "Sources/Lib/Lib.swift" ? source : nil }, judgements: found)

    #expect(report.counts.lines.changedInSourceFiles == 8)
    #expect(report.counts.lines.blankOrComment == 2)
    #expect(report.counts.lines.withMutants == 2)
    #expect(report.counts.lines.withoutMutants == 4)
    #expect(report.counts.lines.changedInTestFiles == 3)
    #expect(report.counts.lines.changedInOtherSwiftFiles == 1)
    #expect(report.counts.mutants.total == 4)
    #expect(report.counts.mutants.killed == 1)
    #expect(report.counts.mutants.survived == 1)
    #expect(report.counts.mutants.notReached == 1)
    #expect(report.counts.mutants.notDeterminable == 1)
    #expect(report.counts.mutants.onLinesNotCounted == 1)

    #expect(report.files.map(\.path) == ["Sources/Lib/Lib.swift"])
    let file = try #require(report.files.first)
    #expect(file.linesWithoutMutants == [[1, 1], [5, 6], [8, 8]])
    #expect(file.lines.map(\.line) == [4, 7, 9])
    #expect(file.lines.map(\.countedAsChanged) == [true, true, false])
    #expect(file.lines[0].text == "let b = a + 1")
    #expect(file.lines[0].mutants.map(\.after) == ["0", "a - 1"])
  }

  @Test func theReportHoldsItsReasonsAndReadsBackTheSame() throws {
    var report = MutantsReport(status: .judged, commit: "c", mergeBase: "b", testArguments: ["--filter", "X"])
    Compose.fill(
      &report, changed: ["S.swift": [1]], kind: { _ in .source }, source: { _ in "a < b" },
      judgements: [key(1, path: "S.swift"): .unknown(.timedOut, "stopped at the limit")])
    let data = try report.json()
    #expect(try JSONDecoder().decode(MutantsReport.self, from: data) == report)
    let text = String(decoding: data, as: UTF8.self)
    #expect(text.contains(#""reason" : "timedOut""#))
    #expect(text.contains(#""verdict" : "notDeterminable""#))
    #expect(report.summary().contains("not determinable  1"))
  }
}
