import Foundation
import Testing

@testable import TelltaleCore

private func key(_ line: Int, _ after: String = "x", path: String = "Sources/Lib/Lib.swift") -> MutantKey {
  MutantKey(path: path, line: line, column: 3, mutationOperator: "Op", before: "y", after: after)
}

/// A result line. Its log is named after one of `logs`, with the mutant added so that no two results share a name.
private func result(
  _ key: MutantKey, _ outcome: String, activated: Bool? = true, endedBy: String? = "exited", exitStatus: Int? = 0,
  log: String? = "whole"
) -> ToolResult {
  ToolResult(
    key: key, outcome: outcome, activated: activated, endedBy: endedBy, exitStatus: exitStatus,
    log: log.map { "\($0)#\(key.line)-\(key.after)" })
}

private func log(named name: String) -> TestLog? { logs[String(name.prefix { $0 != "#" })] }

private let baseline = TestLogTests.baseline
/// Logs of a mutant's test run, by the name a result gives.
private let logs: [String: TestLog] = [
  "whole": TestLog.parse(TestLogTests.run()),
  "failed": TestLog.parse(TestLogTests.run(lower: "failed", pickStarts: false)),
  "crashed": TestLog.parse(TestLogTests.run(pickFinishes: false)),
  "stoppedEarly": TestLog.parse(TestLogTests.run(pickStarts: false)),
]

@Suite struct JudgeTests {
  private func judge(_ result: ToolResult, someMutantRan: Bool = true) -> Judgement {
    Judge.judge(
      result, log: result.log.flatMap(log(named:)), baseline: baseline, someMutantRan: someMutantRan,
      timeoutSeconds: 20)
  }

  @Test func aBaselineTestThatFailedOrWasCutShortWithTheCodeRunIsKilled() {
    #expect(judge(result(key(1), "failed", endedBy: "stoppedAtFailedTest", exitStatus: nil, log: "failed")) == Judgement(.killed))
    #expect(judge(result(key(1), "runtimeError", endedBy: "stoppedAtCrash", exitStatus: nil, log: "crashed")) == Judgement(.killed))
    // Which of its two labels the tool gives does not matter.
    #expect(judge(result(key(1), "failed", exitStatus: 1, log: "crashed")).verdict == .killed)
    #expect(judge(result(key(1), "runtimeError", exitStatus: 1, log: "failed")).verdict == .killed)
  }

  @Test func aFailedRunWithNoBaselineTestToShowForItIsNotDeterminable() {
    // A test command that ends with an error, and every test passing or none named.
    for log in ["whole", "stoppedEarly", nil] as [String?] {
      let judgement = judge(result(key(1), "runtimeError", exitStatus: 1, log: log))
      #expect(judgement.verdict == .notDeterminable)
      #expect(judgement.reason == .noBaselineTestFailed)
    }
  }

  @Test func aFailureOfATestTheBaselineDoesNotHoldIsNotAKill() {
    let other = TestLog.parse(TestLogTests.run(lower: "failed").replacingOccurrences(of: "testLower", with: "testNew"))
    let judgement = Judge.judge(
      result(key(1), "failed", exitStatus: 1), log: other, baseline: baseline, someMutantRan: true, timeoutSeconds: 20)
    #expect(judgement.reason == .noBaselineTestFailed)
  }

  @Test func aFailedRunThatEndedInAWayThatDoesNotFitIsNotAKill() {
    // The process died in a baseline test, but the tool says the run hit the time limit, or ended well.
    #expect(judge(result(key(1), "runtimeError", endedBy: "timedOut", exitStatus: nil, log: "crashed")).reason == .unexpectedResult)
    #expect(judge(result(key(1), "failed", endedBy: "exited", exitStatus: 0, log: "failed")).reason == .unexpectedResult)
    #expect(judge(result(key(1), "failed", endedBy: nil, exitStatus: 1, log: "failed")).reason == .unexpectedResult)
    // Ended by itself, with no status given.
    #expect(judge(result(key(1), "runtimeError", endedBy: "exited", exitStatus: nil, log: "crashed")).reason == .unexpectedResult)
  }

  @Test func aNameThatAlsoStandsForATestThatDidNotPassIsNoEvidence() {
    // Two Swift Testing tests of one name in two suites: one passed in the baseline and one was skipped.
    let twoOfAName = TestLog.parse(
      """
      Test same() passed after 0.001 seconds.
      Test same() skipped.
      Test run with 2 tests in 2 suites passed after 0.001 seconds.
      """)
    let oneFailed = TestLog.parse(
      """
      Test same() failed after 0.001 seconds with 1 issue.
      Test run with 1 test in 2 suites failed after 0.001 seconds with 1 issue.
      """)
    let judgement = Judge.judge(
      result(key(1), "failed", exitStatus: 1), log: oneFailed, baseline: twoOfAName, someMutantRan: true,
      timeoutSeconds: 20)
    #expect(judgement.reason == .noBaselineTestFailed)
  }

  @Test func aFailedTestWithoutTheCodeRunIsNotDeterminable() {
    for activated in [false, nil] as [Bool?] {
      let judgement = judge(result(key(1), "failed", activated: activated, exitStatus: 1, log: "failed"))
      #expect(judgement.verdict == .notDeterminable)
      #expect(judgement.reason == .failedButNotRecordedAsRun)
    }
  }

  @Test func passingWithTheCodeRunAndTheBaselinesTestsIsSurvived() {
    #expect(judge(result(key(1), "passed")) == Judgement(.survived))
  }

  @Test func passingIsNotSurvivedUnlessTheRunIsShownWhole() {
    let cases: [Judgement] = [
      judge(result(key(1), "passed", log: "stoppedEarly")),
      judge(result(key(1), "passed", log: "failed")),
      judge(result(key(1), "passed", log: "crashed")),
      judge(result(key(1), "passed", log: nil)),
      judge(result(key(1), "passed", endedBy: "stoppedAtFailedTest")),
      judge(result(key(1), "passed", exitStatus: 1)),
      judge(result(key(1), "passed", exitStatus: nil)),
    ]
    for judgement in cases {
      #expect(judgement.verdict == .notDeterminable)
      #expect(judgement.reason == .testRunNotTheBaselines)
    }
  }

  @Test func passingWithAnotherTestInPlaceOfOneIsNotSurvived() {
    let substituted = TestLog.parse(TestLogTests.run().replacingOccurrences(of: "testCountUp", with: "testSubstitute"))
    let judgement = Judge.judge(
      result(key(1), "passed"), log: substituted, baseline: baseline, someMutantRan: true, timeoutSeconds: 20)
    #expect(judgement.reason == .testRunNotTheBaselines)
  }

  @Test func passingWithoutTheCodeRunIsNotReachedOnlyIfTheRecordWorks() {
    #expect(judge(result(key(1), "passed", activated: false)) == Judgement(.notReached))
    let unproven = judge(result(key(1), "passed", activated: false), someMutantRan: false)
    #expect(unproven.verdict == .notDeterminable)
    #expect(unproven.reason == .recordOfRunningNotShownToWork)
    #expect(judge(result(key(1), "passed", activated: nil)).reason == .unexpectedResult)
  }

  @Test func aNotReachedMutantStillNeedsAWholeRun() {
    #expect(judge(result(key(1), "passed", activated: false, log: "stoppedEarly")).reason == .testRunNotTheBaselines)
  }

  @Test func everythingElseIsNotDeterminable() {
    let timeout = judge(result(key(1), "timeout", endedBy: "timedOut", exitStatus: nil, log: "crashed"))
    #expect(timeout.reason == .timedOut)
    #expect(timeout.detail == "its test run was stopped at the time limit of 20 s")
    #expect(judge(result(key(1), "buildError", activated: nil, endedBy: "couldNotRun")).reason == .buildError)
    #expect(judge(result(key(1), "somethingNew")).reason == .unexpectedResult)
    var rerun = result(key(1), "failed", log: "failed")
    rerun.isRerun = true
    #expect(judge(rerun).reason == .unexpectedResult)
  }
}

@Suite struct ComposeTests {
  private func judgements(
    listed: [MutantKey], tested: [MutantKey]? = nil, results: [ToolResult], blamed: [MutantKey: String] = [:],
    sharedSwitch: Set<MutantKey> = [], switchIDs: [MutantKey: String] = [:]
  ) -> [MutantKey: Judgement] {
    Compose.judgements(
      listed: listed, tested: tested ?? listed, results: results, log: { $0.log.flatMap(log(named:)) },
      baseline: baseline,
      blamed: blamed, sharedSwitch: sharedSwitch, switchIDs: switchIDs, timeoutSeconds: 20)
  }
  private func killed(_ key: MutantKey) -> ToolResult { result(key, "failed", exitStatus: 1, log: "failed") }

  @Test func everyListedMutantGetsOneJudgement() {
    let all = [key(1), key(2), key(3), key(4), key(5), key(6), key(7)]
    let found = judgements(
      listed: all, tested: [key(1), key(2), key(3), key(4), key(7)],
      results: [killed(key(1)), result(key(2), "passed"), result(key(4), "passed"), result(key(4), "passed"), killed(key(7))],
      blamed: [key(5): "no '<=' for Rank"], sharedSwitch: [key(7)])
    #expect(found.count == 7)
    #expect(found[key(1)]?.verdict == .killed)
    #expect(found[key(2)]?.verdict == .survived)
    #expect(found[key(3)]?.reason == .noResult)
    #expect(found[key(4)]?.reason == .moreThanOneResult)
    #expect(found[key(5)] == .unknown(.doesNotCompile, "the build failed at its code: no '<=' for Rank"))
    #expect(found[key(6)]?.reason == .leftOutWithItsLine)
    #expect(found[key(7)]?.reason == .sharesItsSwitch)
  }

  @Test func aResultThatDoesNotFitThePlanIsNotUsed() {
    var other = killed(key(1))
    other.switchID = "another"
    let mismatch = judgements(listed: [key(1)], results: [other], switchIDs: [key(1): "planned"])
    #expect(mismatch[key(1)]?.reason == .unexpectedResult)
    other.switchID = nil
    #expect(judgements(listed: [key(1)], results: [other], switchIDs: [key(1): "planned"])[key(1)]?.reason == .unexpectedResult)
    other.switchID = "planned"
    #expect(judgements(listed: [key(1)], results: [other], switchIDs: [key(1): "planned"])[key(1)]?.verdict == .killed)

    // Two results that name one log cannot both be judged from it.
    var first = killed(key(1))
    var second = result(key(2), "passed")
    first.log = "failed#shared"
    second.log = "failed#shared"
    let shared = judgements(listed: [key(1), key(2)], results: [first, second])
    #expect(shared[key(1)]?.reason == .unexpectedResult)
    #expect(shared[key(2)]?.reason == .unexpectedResult)
  }

  @Test func twoMutantsOfOnePlaceAreToldApartByTheirText() {
    let found = judgements(
      listed: [key(1, "true"), key(1, "false")],
      results: [result(key(1, "true"), "passed"), killed(key(1, "false"))])
    #expect(found[key(1, "true")]?.verdict == .survived)
    #expect(found[key(1, "false")]?.verdict == .killed)
  }

  @Test func notReachedNeedsAMutantOfTheRunThatIsItselfJudgedAndRecordedAsRun() {
    let unreached = result(key(1), "passed", activated: false)
    #expect(judgements(listed: [key(1)], results: [unreached])[key(1)]?.reason == .recordOfRunningNotShownToWork)
    #expect(judgements(listed: [key(1), key(2)], results: [unreached, killed(key(2))])[key(1)]?.verdict == .notReached)

    // A result that is itself not usable does not show the record works.
    var rerun = killed(key(2))
    rerun.isRerun = true
    let witnesses: [[ToolResult]] = [
      [rerun],  // not asked for
      [killed(key(2)), killed(key(2))],  // two results
      [result(key(2), "passed", log: "stoppedEarly")],  // a run that is not whole
      [result(key(2), "runtimeError", exitStatus: 1, log: "whole")],  // a failure with nothing to show for it
      [result(key(2), "timeout", endedBy: "timedOut", exitStatus: nil)],
    ]
    for witness in witnesses {
      let found = judgements(listed: [key(1), key(2)], results: [unreached] + witness)
      #expect(found[key(1)]?.reason == .recordOfRunningNotShownToWork)
    }
    let shared = judgements(listed: [key(1), key(2)], results: [unreached, killed(key(2))], sharedSwitch: [key(2)])
    #expect(shared[key(1)]?.reason == .recordOfRunningNotShownToWork)
  }

  @Test func baselinesAreComparedTestByTest() {
    #expect(Compose.difference(ownBaseline: baseline, toolBaseline: baseline) == nil)
    let renamed = TestLog.parse(TestLogTests.run().replacingOccurrences(of: "testLower", with: "testOther"))
    #expect(renamed.cases.count == baseline.cases.count)
    #expect(Compose.difference(ownBaseline: baseline, toolBaseline: renamed)?.contains("testLower") == true
      || Compose.difference(ownBaseline: baseline, toolBaseline: renamed)?.contains("testOther") == true)
    #expect(Compose.difference(ownBaseline: baseline, toolBaseline: TestLog.parse(TestLogTests.run(lower: "failed"))) != nil)
    #expect(Compose.difference(ownBaseline: baseline, toolBaseline: TestLog()) != nil)
    #expect(Compose.difference(ownBaseline: baseline, toolBaseline: TestLog.parse(TestLogTests.run(pickFinishes: false))) != nil)
    let claimsMore = TestLog.parse(TestLogTests.run().replacingOccurrences(of: "with 1 test in", with: "with 2 tests in"))
    #expect(Compose.difference(ownBaseline: baseline, toolBaseline: claimsMore) != nil)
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
    ].joined(separator: "\r\n")
    let found: [MutantKey: Judgement] = [
      key(4, "a - 1"): Judgement(.killed),
      key(4, "0"): Judgement(.survived),
      key(7): .unknown(.timedOut, "stopped"),
    ]
    var report = MutantsReport(status: .judged, commit: "c", mergeBase: "b", testArguments: [])
    report.counts.mutants.testedButNotReported = 2
    Compose.fill(
      &report,
      changed: [
        "Sources/Lib/Lib.swift": Array(1...8), "Sources/Lib/Gone.swift": [1, 2], "Tests/T.swift": [1, 2, 3],
        "Package.swift": [4],
      ],
      kind: { $0.hasPrefix("Sources/") ? .source : $0.hasPrefix("Tests/") ? .test : .other },
      source: { $0 == "Sources/Lib/Lib.swift" ? source : nil }, judgements: found)

    #expect(report.counts.lines.changedInSourceFiles == 10)
    #expect(report.counts.lines.blankOrComment == 2)
    #expect(report.counts.lines.withMutants == 2)
    #expect(report.counts.lines.withoutMutants == 6)  // 4 here, and 2 in the file whose text could not be read
    #expect(report.counts.lines.changedInTestFiles == 3)
    #expect(report.counts.lines.changedInOtherSwiftFiles == 1)
    #expect(report.counts.mutants.total == 3)
    #expect(report.counts.mutants.killed == 1)
    #expect(report.counts.mutants.survived == 1)
    #expect(report.counts.mutants.notReached == 0)
    #expect(report.counts.mutants.notDeterminable == 1)
    #expect(report.counts.mutants.testedButNotReported == 2)

    #expect(report.files.map(\.path) == ["Sources/Lib/Gone.swift", "Sources/Lib/Lib.swift"])
    let file = try #require(report.files.last)
    #expect(file.linesWithoutMutants == [[1, 1], [5, 6], [8, 8]])
    #expect(file.lines.map(\.line) == [4, 7])
    #expect(file.lines[0].text == "let b = a + 1")
    #expect(file.lines[0].mutants.map(\.after) == ["0", "a - 1"])
  }

  /// The report of a change to the last line of a file, and to one line of a test file and of a file whose text cannot be read.
  private func report(ofLastLineOf source: String) -> MutantsReport {
    var report = MutantsReport(status: .judged, commit: "c", mergeBase: "b", testArguments: [])
    let paths = ["Sources/Lib/Gone.swift", "Sources/Lib/Lib.swift", "Tests/T.swift", "Package.swift"]
    Compose.fill(
      &report, changed: Dictionary(uniqueKeysWithValues: paths.map { ($0, [source.lines.count]) }),
      kind: { $0.hasPrefix("Sources/") ? .source : $0.hasPrefix("Tests/") ? .test : .other },
      source: { $0 == "Sources/Lib/Gone.swift" ? nil : source }, judgements: [:])
    return report
  }

  @Test(arguments: [
    ("// muter:disable", [1]), ("//muter:disable because it is generated", [1]), ("/// muter:disable", [1]),
    ("/* muter:disable */", [1]), ("/** muter:disable */", [1]), ("// muter:disable-next-line", [1]),
    ("// muter:disable-declaration", [1]), ("/*\n\n  muter:disable\n*/", [3]), ("/**\r\n\tmuter:disable-declaration */", [2]),
    ("let a = b  // muter:disable", [1]), ("// muter:disable\n// muter:enable\n/// muter:disable-next-line", [1, 3]),
    // A mark that joins the slash or the space before the word, or its last letter, which then is another character.
    ("//\u{301}muter:disable", [1]), ("// \u{301}muter:disable", [1]), ("/*\u{301} muter:disable */", [1]), ("// muter:disable\u{301}", [1]),
    // What only names it is found too: the rule is on the text.
    ("// see muter:disable", [1]), ("let word = \"muter:disable\"", [1]),
  ]) func aLineThatHoldsMuterDisableIsGiven(_ text: String, _ lines: [Int]) throws {
    // It is far above the one line that changed.
    let report = report(ofLastLineOf: text + String(repeating: "\n", count: 200) + "let c = d")
    // The file whose text cannot be read has none, and the test file and the manifest, whose lines are not counted, are no files here.
    #expect(report.files.map(\.path) == ["Sources/Lib/Gone.swift", "Sources/Lib/Lib.swift"])
    #expect(report.files.map(\.muterDisable) == [nil, lines])
    #expect(try JSONDecoder().decode(MutantsReport.self, from: report.json()) == report)
    #expect(String(decoding: try report.json(), as: UTF8.self).components(separatedBy: "\"muterDisable\"").count == 2)
  }

  @Test func aFileWithoutMuterDisableHasNoSuchLines() throws {
    let report = report(ofLastLineOf: "// muter:enable\n// muter: disable\n// Muter:Disable\n// muter:\n// disable\nlet c = d")
    #expect(report.files.map(\.muterDisable) == [nil, nil])
    #expect(!String(decoding: try report.json(), as: UTF8.self).contains("muterDisable") && !report.summary().contains("muter:disable"))
  }

  @Test func theSummarySaysWhereMuterDisableIs() {
    let does = " A comment that starts with it tells the mutation tool to list no mutant for some of the code in its file.\n"
    var report = report(ofLastLineOf: "// muter:disable\nlet c = d")
    #expect(report.summary().contains("\nMutants may be missing: muter:disable is at Sources/Lib/Lib.swift:1." + does))
    report.files[0].muterDisable = [2, 4, 6, 8]
    #expect(
      report.summary().contains(
        "\nMutants may be missing: muter:disable is at Sources/Lib/Gone.swift:2 Sources/Lib/Gone.swift:4 Sources/Lib/Gone.swift:6 "
          + "and 2 more of these 5." + does))
    // Where nothing was judged and nothing is listed, and where no line is code, none is said to be missing.
    report.files[0].muterDisable = nil
    let plain = "\nmuter:disable is at Sources/Lib/Lib.swift:1." + does
    var refused = report
    (refused.status, refused.reason) = (.nothingJudged, "the time was up")
    #expect(refused.summary().contains(plain))
    (report.counts.lines.blankOrComment, report.counts.lines.withoutMutants) = (2, 0)
    #expect(report.summary().contains(plain))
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

  @Test func theSummarySaysWhenNoSourceLineChanged() {
    // Written out, and not taken from the code: a test that read the sentence from where the code keeps
    // it would pass whatever the sentence said.
    let sentence = "No line was added or changed in a Swift file of a library, executable or macro target, so nothing was built, no test was "
      + "run and no line was tried."

    // What `telltale mutants` gives for a change to a test file only: judged, with no run of the unchanged
    // project and no line in a source file.
    var testsOnly = MutantsReport(status: .judged, commit: "c", mergeBase: "b", testArguments: [])
    testsOnly.counts.lines.changedInTestFiles = 3
    let summary = testsOnly.summary()
    #expect(summary.contains(sentence))
    #expect(summary.contains("Lines added or changed in Swift files of library, executable and macro targets: 0"))
    #expect(summary.contains("not counted: 3 in test files, 0 in other Swift files"))

    // A run of the unchanged project: something was built, whatever the count of lines.
    var built = testsOnly
    built.baseline = .init(tests: 4, skipped: 0)
    #expect(!built.summary().contains(sentence))

    // A line in a source file.
    var sourceLine = testsOnly
    sourceLine.counts.lines.changedInSourceFiles = 1
    #expect(!sourceLine.summary().contains(sentence))

    // Nothing judged: its reason is said, and not this.
    var nothingJudged = testsOnly
    nothingJudged.status = .nothingJudged
    nothingJudged.reason = "the unchanged project does not build"
    #expect(!nothingJudged.summary().contains(sentence))
    #expect(nothingJudged.summary().contains("No mutant was judged: the unchanged project does not build."))
  }

  @Test func theReportIsScrubbedWhereItQuotesTheMachine() {
    var report = MutantsReport(status: .nothingJudged, commit: "c", mergeBase: "b", testArguments: ["-Xswiftc", "-I/w/inc"])
    report.reason = "no mutant could be blamed: /w/attempt-1/P_plan.noindex/S.swift is odd"
    report.attempts = [.init(linesLeftOut: [], ended: "failed", detail: "see /p/x")]
    Compose.fill(
      &report, changed: ["S.swift": [1]], kind: { _ in .source }, source: { _ in "a < b" },
      judgements: [key(1, path: "S.swift"): .unknown(.doesNotCompile, "error in /w/attempt-1/S.swift")])
    report.scrub(with: Scrubber(work: URL(fileURLWithPath: "/w"), project: URL(fileURLWithPath: "/p")))
    let text = String(decoding: (try? report.json()) ?? Data(), as: UTF8.self)
    #expect(!text.contains("/w/"))
    #expect(!text.contains("/p/"))
    #expect(text.contains("<work>/attempt-1/S.swift"))
    #expect(text.contains("-I<work>/inc"))
  }
}

@Suite struct OfferInGitTests {
  /// A repository with one commit, in a folder of its own.
  private func repository(_ files: [String: String], allowingEmpty: Bool = false) throws -> Git {
    let folder = FileManager.default.temporaryDirectory.appendingPathComponent("telltale-test-\(UUID().uuidString)")
    try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
    let git = Git(directory: folder)
    _ = try git.text("init", "--quiet")
    for (path, text) in files { try Data(text.utf8).write(to: folder.appendingPathComponent(path)) }
    _ = try git.text("add", "--all")
    _ = try git.raw(["commit", "--quiet", "--no-gpg-sign", "-m", "one"] + (allowingEmpty ? ["--allow-empty"] : []))
    return git
  }

  @Test func offeredLinesAreWhatGitShowsAndTheCommitIsStillTheCommit() throws {
    //            1      2    3      4    5      6
    let text = "x()\r\n}\r\n  y\r\n}\r\nx()\r\nz"
    let git = try repository(["A.swift": text, "B.swift": "b\n", "notes.txt": "}\r\n"])
    defer { try? FileManager.default.removeItem(at: git.directory) }
    let head = try git.commit("HEAD")
    let described = try git.text("describe", "--always")
    let file = try #require(try git.file("A.swift", at: head))
    #expect(file.bytes == Data(text.utf8))
    #expect(file.mode == "100644")

    let offered = ["A.swift": Offer.lines(in: file.bytes, changed: [2, 6], leftOut: []), "B.swift": Set<Int>()]
    #expect(offered["A.swift"] == [2, 4, 6])
    let base = try git.offer(lines: offered)

    #expect(try git.changedSwiftLines(since: base) == ["A.swift": [2, 4, 6]])
    #expect(try git.changedSwiftLines(from: base, to: "HEAD") == ["A.swift": [2, 4, 6]])
    #expect(try git.mergeBase(base, "HEAD") == base)
    // The commit under test keeps its name and its tree, and nothing in the folder was written.
    #expect(try git.commit("HEAD") == head)
    #expect(try git.text("describe", "--always") == described)
    #expect(try String(contentsOf: git.directory.appendingPathComponent("A.swift"), encoding: .utf8) == text)
    #expect(try git.uncommitted().isEmpty)
  }

  @Test func offeringALineWithoutTheLinesThatReadTheSameIsRefused() throws {
    // Line 1 alone: git pairs the `}` that stays with either, so what it shows need not be what was offered.
    let git = try repository(["A.swift": "}\n}\n"])
    defer { try? FileManager.default.removeItem(at: git.directory) }
    #expect(throws: CommandFailure.self) { try git.offer(lines: ["A.swift": [1]]) }
  }

  @Test func aSymbolicLinkIsNotAFileToOfferAndItsTargetIsNotWritten() throws {
    let outside = FileManager.default.temporaryDirectory.appendingPathComponent("telltale-test-\(UUID().uuidString).swift")
    try Data("one\ntwo\n".utf8).write(to: outside)
    let git = try repository(["A.swift": "a\n"])
    defer {
      try? FileManager.default.removeItem(at: git.directory)
      try? FileManager.default.removeItem(at: outside)
    }
    try FileManager.default.createSymbolicLink(
      at: git.directory.appendingPathComponent("Link.swift"), withDestinationURL: outside)
    _ = try git.text("add", "--all")
    _ = try git.text("commit", "--quiet", "--no-gpg-sign", "-m", "a link")

    #expect(try git.file("Link.swift", at: "HEAD") == nil)
    #expect(try git.file("Missing.swift", at: "HEAD") == nil)
    #expect(throws: CommandFailure.self) { try git.offer(lines: ["Link.swift": [2]]) }
    #expect(try String(contentsOf: outside, encoding: .utf8) == "one\ntwo\n")
  }

  @Test func aFileWhoseLineEndingsGitConvertsIsRefusedAndNotMisread() throws {
    // Stored with CRLF, then told to be text: git compares the file in the folder as LF, so every line differs.
    let git = try repository(["A.swift": "a\r\nb\r\nc\r\n"])
    defer { try? FileManager.default.removeItem(at: git.directory) }
    try Data("*.swift text\n".utf8).write(to: git.directory.appendingPathComponent(".gitattributes"))
    _ = try git.text("add", ".gitattributes")
    _ = try git.text("commit", "--quiet", "--no-gpg-sign", "-m", "attributes")
    #expect(throws: CommandFailure.self) { try git.offer(lines: ["A.swift": [2]]) }
  }

  @Test func offersEvenWhereTheUsersSettingsTurnReplacementsOff() throws {
    let git = try repository(["A.swift": "a\nb\n"])
    defer { try? FileManager.default.removeItem(at: git.directory) }
    _ = try git.text("config", "core.useReplaceRefs", "false")
    #expect(try git.replacements().isEmpty)
    try git.followReplacements()
    let base = try git.offer(lines: ["A.swift": [2]])
    #expect(try git.replacements().count == 1)
    // A plain git call in the folder, as the tool makes them, sees the base under the commit.
    let plain = try Shell.capture(git.executable, ["merge-base", base, "HEAD"], in: git.directory)
    #expect(plain.trimmingCharacters(in: .whitespacesAndNewlines) == base)
  }

  @Test func knowsWhatACommitTracks() throws {
    let git = try repository(["A.swift": "a\n", "muter-mappings.json": "{}"])
    defer { try? FileManager.default.removeItem(at: git.directory) }
    #expect(try git.tracks("muter-mappings.json", at: "HEAD"))
    #expect(try !git.tracks(".build", at: "HEAD"))
  }

  /// Names git reads in another way where a pattern may stand, or writes in quotes, each with the file that such a
  /// reading would find in its place.
  static let oddNames = [
    (":/A.swift", "A.swift"), (":(top)A.swift", "A.swift"), (":!A.swift", "A.swift"), (":(top)Sources/A.swift", "Sources/A.swift"),
    ("*.swift", "A.swift"), ("[a].swift", "a.swift"), ("one\nline.swift", "one"), ("quote\".swift", "quote.swift"), ("é→.swift", "é.swift"),
  ]

  /// Two commits: one of the files given, and one of the same with those of `change` written over them.
  private func change(_ files: [String: String], _ change: [String: String]) throws -> Git {
    let git = try repository([:], allowingEmpty: true)
    for files in [files, change] {
      for (path, text) in files {
        let file = URL(fileURLWithPath: git.directory.path + "/" + path)
        try FileManager.default.createDirectory(at: file.deletingLastPathComponent(), withIntermediateDirectories: true)
        try Data(text.utf8).write(to: file)
      }
      _ = try git.text("add", "--all")
      _ = try git.text("commit", "--quiet", "--no-gpg-sign", "-m", "files")
    }
    return git
  }

  @Test(arguments: oddNames) func aPathIsReadAsThePathItIsAndNotAsAPattern(_ odd: String, _ other: String) throws {
    let git = try change([odd: "odd\n", other: "other\n"], [odd: "odd, changed\n"])
    defer { try? FileManager.default.removeItem(at: git.directory) }
    let folder = String(odd.prefix { $0 != "/" })
    #expect(try git.file(odd, at: "HEAD")?.bytes == Data("odd, changed\n".utf8) && git.file(odd, at: "HEAD^")?.bytes == Data("odd\n".utf8))
    #expect(try git.file(other, at: "HEAD")?.bytes == Data("other\n".utf8))
    #expect(try git.tracks(odd, at: "HEAD") && git.tracks(folder, at: "HEAD"))
    #expect(try git.entry(odd, at: "HEAD")?.object == git.file(odd, at: "HEAD")?.object)
    #expect(try git.entry(odd, at: "HEAD")?.object != git.entry(other, at: "HEAD")?.object)
    #expect(try git.changedPaths(from: "HEAD^", to: "HEAD").map(\.path) == [odd])
    // Undone, it is what it was, and nothing else is another.
    let undone = try git.commit(of: "HEAD", withPaths: [odd], asAt: "HEAD^")
    #expect(try git.pathsDiffering(from: "HEAD", to: undone) == [odd] && git.pathsDiffering(from: "HEAD^", to: undone).isEmpty)

    // Where a commit holds the other file alone, it holds nothing at the odd name.
    let alone = try change([other: "other\n"], ["notes.txt": "a\n"])
    defer { try? FileManager.default.removeItem(at: alone.directory) }
    #expect(try alone.file(odd, at: "HEAD") == nil && alone.entry(odd, at: "HEAD") == nil && !alone.tracks(odd, at: "HEAD"))
  }

  @Test(arguments: oddNames) func aChangeOfCodeInAFileOfAnOddNameIsNotOfCommentsAlone(_ odd: String, _ other: String) throws {
    let names = String(decoding: try JSONEncoder().encode([odd, other]), as: UTF8.self)
    let layout = try PackageLayout(
      describeJSON: Data(#"{"path":"/p","targets":[{"name":"Lib","type":"library","path":".","sources":\#(names)}]}"#.utf8))
    // The file that a pattern would find is there in both commits, and did not change.
    for (after, isOne) in [("let a = 2\n", false), ("// One.\nlet a = 1\n", true)] {
      let git = try change([odd: "let a = 1\n", other: "let b = 1\n"], [odd: after])
      defer { try? FileManager.default.removeItem(at: git.directory) }
      #expect(try git.changedCommentsAlone(in: [odd], from: "HEAD^", to: "HEAD", layout: layout) == isOne)
    }
  }

  @Test func aLineOrANameThatStartsWithAMarkIsStillSeen() throws {
    // An accent joins the character before it: the `+` or the `-` of the diff, or the slash of the path.
    let mark = "\u{301}"
    let git = try change(
      ["Lib/A.swift": "one\n\(mark)two\nthree\n", "Lib/B.swift": "b\n", "Lib/\(mark)C.swift": "c\n"],
      ["Lib/A.swift": "one\n\(mark)2\n\(mark)and\nthree\nfour\n", "Lib/B.swift": "b\nb\n", "Lib/\(mark)C.swift": "c\nc\n"])
    defer { try? FileManager.default.removeItem(at: git.directory) }
    #expect(
      try git.changedSwiftLines(from: "HEAD^", to: "HEAD") == ["Lib/A.swift": [2, 3, 5], "Lib/B.swift": [2], "Lib/\(mark)C.swift": [2]])
    // The name at the root, where it joins the slash of `b/`.
    let atRoot = try change(["\(mark)C.swift": "\(mark)c\n", "D.swift": "d\n"], ["\(mark)C.swift": "\(mark)d\n", "D.swift": "e\n"])
    defer { try? FileManager.default.removeItem(at: atRoot.directory) }
    #expect(try atRoot.changedSwiftLines(from: "HEAD^", to: "HEAD") == ["\(mark)C.swift": [1], "D.swift": [1]])
    #expect(Compose.isBlankOrComment("  //\(mark) an accent") && !Compose.isBlankOrComment("\(mark)// no comment"))
  }

  @Test func aReceiptOfALineOnlyRemovedBesideACommentSaysThatSuchLinesAreNotCounted() throws {
    // The guard that is gone and the C file are in no count, and the one line that is counted is a comment.
    let guarded = "func half(_ x: Int) -> Int {\n  guard x > 0 else { return 0 }\n  return x / 2\n}\n"
    let git = try change(
      ["Lib/A.swift": guarded, "CLib/half.c": "int half(int x) { return x / 2; }\n", "Tests/T.swift": "// One.\n"],
      [
        "Lib/A.swift": "// Half of it.\n" + guarded.replacingOccurrences(of: "  guard x > 0 else { return 0 }\n", with: ""),
        "CLib/half.c": "int half(int x) { return x; }\n", "Tests/T.swift": "// Two.\n",
      ])
    defer { try? FileManager.default.removeItem(at: git.directory) }
    var report = MutantsReport(status: .judged, commit: "c", mergeBase: "b", testArguments: [])
    Compose.fill(
      &report, changed: try git.changedSwiftLines(from: "HEAD^", to: "HEAD"), kind: { $0.hasPrefix("Tests/") ? .test : .source },
      source: { path in (try? git.file(path, at: "HEAD")).map { String(decoding: $0.bytes, as: UTF8.self) } }, judgements: [:])
    #expect(report.counts.lines == .init(changedInSourceFiles: 1, blankOrComment: 1, changedInTestFiles: 1))
    #expect(
      try Receipt(mutants: report, failBefore: nil).markdown().replacingOccurrences(of: "\n", with: " ").contains(
        "nothing is said here of whether a test would notice one.** Not counted: lines that were only removed, files that are not Swift, and "
          + "1 changed line in test files.  "))
  }

  @Test func twoNamesThatOnlyLookTheSameAreTwoPaths() throws {
    // One letter with its accent, and a letter and an accent: other bytes, which to Swift are one text. A folder on
    // macOS cannot hold both, and a commit can.
    let git = try repository(["one.txt": "one\n", "two.txt": "two\n"])
    defer { try? FileManager.default.removeItem(at: git.directory) }
    let (composed, apart) = ("\u{E9}.swift", "e\u{301}.swift")
    #expect(composed == apart && Array(composed.utf8) != Array(apart.utf8))
    for (path, text) in [(composed, "one.txt"), (apart, "two.txt")] {
      let object = try #require(try git.entry(text, at: "HEAD")).object
      _ = try git.raw(["-c", "core.precomposeUnicode=false", "update-index", "--add", "--cacheinfo", "100644,\(object),\(path)"])
      _ = try git.text("commit", "--quiet", "--no-gpg-sign", "-m", "a name")
    }
    #expect(try git.file(composed, at: "HEAD")?.bytes == Data("one\n".utf8) && git.file(apart, at: "HEAD")?.bytes == Data("two\n".utf8))
    // Before the second was there, there was nothing at it.
    #expect(try git.file(composed, at: "HEAD^") != nil && git.file(apart, at: "HEAD^") == nil && !git.tracks(apart, at: "HEAD^"))
  }
}
