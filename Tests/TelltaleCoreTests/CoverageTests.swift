import Foundation
import Testing

@testable import TelltaleCore

private func key(_ line: Int, path: String = "Sources/Lib/Lib.swift") -> MutantKey {
  MutantKey(path: path, line: line, column: 3, mutationOperator: "Op", before: "y", after: "x")
}

@Suite struct CoverageTests {
  /// What `swift test --enable-code-coverage` wrote for this file, where a test calls each function with 0:
  ///
  ///     1  public func plainEarly(_ value: Int) -> Int {
  ///     2    if value == 0 { return 42 }
  ///     3    return value + 1
  ///     4  }
  ///     5
  ///     6  public func unreached(_ x: Int) -> Int {
  ///     7    x + 1
  ///     8  }
  static let export = """
    {"type":"llvm.coverage.json.export","version":"3.0.1","data":[{"files":[
    {"filename":"/b/P/Sources/Lib/Lib.swift","segments":[
    [1,45,1,true,true,false],[2,6,1,true,true,false],[2,16,1,true,false,false],[2,17,1,true,true,false],
    [2,30,0,true,true,false],[3,19,1,true,false,false],[4,2,0,false,false,false],
    [6,40,0,true,true,false],[8,2,0,false,false,false]]},
    {"filename":"/b/P/Tests/T.swift","segments":[[1,1,3,true,true,false]]}]}]}
    """

  static let source = [
    "public func plainEarly(_ value: Int) -> Int {", "  if value == 0 { return 42 }", "  return value + 1", "}", "",
    "public func unreached(_ x: Int) -> Int {", "  x + 1", "}",
  ]

  @Test func saysWhetherCodeOnALineRan() throws {
    let coverage = try Coverage(exportJSON: Data(Self.export.utf8))
    let file = "/b/P/Sources/Lib/Lib.swift"
    let ran = (1...8).map { coverage.lineRan($0, inFile: file, text: Self.source[$0 - 1]) }
    // Line 3, below the return every call takes, did not run, though the function did. The count that
    // comes back at its end, column 19, is past its last character and covers no code.
    // Lines 1 and 6 start with a signature, which has no count. Line 1's brace ran, so the line ran.
    // Line 6's brace did not, and that is not enough to say none of the line did.
    #expect(ran == [true, true, false, true, nil, nil, false, false])
    #expect(coverage.lineRan(1, inFile: "/b/P/Sources/Lib/Other.swift", text: "x") == nil)
  }

  /// One file, with the segments given.
  private func coverage(_ segments: [[Any]]) throws -> Coverage {
    try Coverage(
      exportJSON: JSONSerialization.data(withJSONObject: [
        "type": "llvm.coverage.json.export", "data": [["files": [["filename": "/f.swift", "segments": segments]]]],
      ]))
  }

  @Test func aLineThatStartsInARegionThatDidNotRunAndGoesOnWithCodeThatDidRan() throws {
    // public func suffix(_ left: Bool, _ n: Int) -> Int {
    //   _ = left && (
    //     seed() == 0
    //   ); return n + 45
    // }
    // The right side of `&&` never ran. Line 4 starts inside it and goes on with code that ran.
    let data = try coverage([[1, 51, 1, true, true, false], [2, 15, 0, true, true, false], [4, 4, 1, true, false, false], [5, 2, 0, false, false, false]])
    #expect(data.lineRan(3, inFile: "/f.swift", text: "    seed() == 0") == false)
    #expect(data.lineRan(4, inFile: "/f.swift", text: "  ); return n + 45") == true)
  }

  @Test func aLineWithCodeThatHasNoCountGetsNoAnswer() throws {
    // }; public let liveGlobal = seed() + 48     after a function no test calls.
    // The function's region ends at the brace. What follows on the line has no count, and it ran.
    let data = try coverage([[1, 39, 0, true, true, false], [3, 2, 0, false, false, false]])
    #expect(data.lineRan(3, inFile: "/f.swift", text: "}; public let liveGlobal = seed() + 48") == nil)
    #expect(data.lineRan(3, inFile: "/f.swift", text: "}") == false)  // the brace alone is all of the line
    #expect(data.lineRan(3, inFile: "/f.swift", text: "}  ") == false)
    #expect(data.lineRan(4, inFile: "/f.swift", text: "let other = 1") == nil)
    #expect(data.lineRan(9, inFile: "/f.swift", text: "") == nil)
  }

  @Test func aLineOfWhichOnePartRanRan() throws {
    // return flag ? left() : right()     with flag always true: the last arm has a count of 0.
    let data = try coverage([[1, 30, 2, true, true, false], [2, 17, 2, true, true, false], [2, 26, 0, true, true, false], [2, 33, 2, true, false, false], [3, 2, 0, false, false, false]])
    #expect(data.lineRan(2, inFile: "/f.swift", text: "  return flag ? left() : right()") == true)
  }

  @Test func findsAFileByItsPlaceInTheFolderThatWasBuilt() throws {
    let coverage = try Coverage(exportJSON: Data(Self.export.utf8))
    #expect(coverage.name(of: "Sources/Lib/Lib.swift", builtIn: URL(fileURLWithPath: "/b/P")) == "/b/P/Sources/Lib/Lib.swift")
    #expect(coverage.name(of: "Sources/Lib/Lib.swift", builtIn: URL(fileURLWithPath: "/b/Q")) == nil)
  }

  @Test func refusesWhatIsNotACoverageExport() {
    #expect(throws: (any Error).self) { try Coverage(exportJSON: Data("{}".utf8)) }
    #expect(throws: (any Error).self) { try Coverage(exportJSON: Data("not json".utf8)) }
    // A truth value where a count belongs.
    let wrongKind = Self.export.replacingOccurrences(of: "[1,45,1,true,true,false]", with: "[1,45,true,true,true,false]")
    #expect(throws: Coverage.Unreadable.self) { try Coverage(exportJSON: Data(wrongKind.utf8)) }
    let fraction = Self.export.replacingOccurrences(of: "[1,45,1,true,true,false]", with: "[1,45,1.5,true,true,false]")
    #expect(throws: Coverage.Unreadable.self) { try Coverage(exportJSON: Data(fraction.utf8)) }
    let noFiles = #"{"type":"llvm.coverage.json.export","data":[{}]}"#
    #expect(throws: Coverage.Unreadable.self) { try Coverage(exportJSON: Data(noFiles.utf8)) }
  }
}

@Suite struct CoverageCheckTests {
  private func check(_ judgements: [MutantKey: Judgement], _ ran: [MutantKey: Bool])
    -> (ran: [MutantKey: Bool], notUsed: [String: String])
  {
    CoverageCheck.ranInBaseline(judgements: judgements) { ran[$0] }
  }

  @Test func aSurvivorWhoseLineDidNotRunIsNotReached() {
    let judgements: [MutantKey: Judgement] = [
      key(2): Judgement(.killed), key(3): Judgement(.survived), key(4): Judgement(.survived),
      key(7): Judgement(.notReached), key(9): Judgement(.survived),
    ]
    let checked = check(judgements, [key(2): true, key(3): false, key(4): true, key(7): false])
    #expect(checked.notUsed.isEmpty)
    #expect(checked.ran == [key(2): true, key(3): false, key(4): true, key(7): false])  // nothing for line 9

    let applied = CoverageCheck.applying(checked.ran, to: judgements)
    #expect(applied[key(2)] == Judgement(.killed))
    #expect(applied[key(3)]?.verdict == .notReached)
    #expect(applied[key(4)] == Judgement(.survived))
    #expect(applied[key(7)] == Judgement(.notReached))
    #expect(applied[key(9)] == Judgement(.survived))  // no coverage for its line: as the tool has it
  }

  @Test func onlyASurvivorIsChanged() {
    let unknown = Judgement.unknown(.timedOut, "stopped")
    let applied = CoverageCheck.applying(
      [key(1): false, key(2): false, key(3): true],
      to: [key(1): Judgement(.killed), key(2): unknown, key(3): Judgement(.notReached)])
    #expect(applied == [key(1): Judgement(.killed), key(2): unknown, key(3): Judgement(.notReached)])
  }

  @Test func aFileWhoseCoverageContradictsAKillIsNotUsed() {
    let other = key(5, path: "Sources/Lib/Other.swift")
    let judgements: [MutantKey: Judgement] = [
      key(2): Judgement(.killed), key(3): Judgement(.survived), other: Judgement(.survived),
    ]
    // A test killed the mutant on line 2, so line 2 ran; coverage says it did not.
    let checked = check(judgements, [key(2): false, key(3): false, other: false])
    #expect(checked.notUsed.keys.sorted() == ["Sources/Lib/Lib.swift"])
    #expect(checked.ran == [other: false])
    let applied = CoverageCheck.applying(checked.ran, to: judgements)
    #expect(applied[key(3)] == Judgement(.survived))  // stays as the tool has it
    #expect(applied[other]?.verdict == .notReached)  // the other file's coverage holds up
  }

  @Test func aKilledMutantWithNoAnswerForItsLineSaysNothingAgainstTheFile() {
    let judgements: [MutantKey: Judgement] = [key(2): Judgement(.killed), key(3): Judgement(.survived)]
    let checked = check(judgements, [key(3): false])
    #expect(checked.notUsed.isEmpty)
    #expect(checked.ran == [key(3): false])
  }

  @Test func aBlockNotEnteredOnALineThatRanIsNoContradiction() {
    // `if n == 0 { return false }` with n never 0: the condition runs, the block is not entered.
    let judgements: [MutantKey: Judgement] = [key(7): Judgement(.notReached), key(3): Judgement(.survived)]
    let checked = check(judgements, [key(7): true, key(3): false])
    #expect(checked.notUsed.isEmpty)
    #expect(checked.ran == [key(7): true, key(3): false])
    let applied = CoverageCheck.applying(checked.ran, to: judgements)
    #expect(applied[key(7)] == Judgement(.notReached))
    #expect(applied[key(3)]?.verdict == .notReached)
  }

  @Test func withNoCoverageNothingChanges() {
    let judgements: [MutantKey: Judgement] = [key(2): Judgement(.killed), key(3): Judgement(.survived)]
    let checked = check(judgements, [:])
    #expect(checked.ran.isEmpty)
    #expect(checked.notUsed.isEmpty)
    #expect(CoverageCheck.applying(checked.ran, to: judgements) == judgements)
  }

  @Test func theReportCarriesWhatCoverageSaidOfEachMutant() throws {
    var report = MutantsReport(status: .judged, commit: "c", mergeBase: "b", testArguments: [])
    report.coverage = .init(read: true, whyNot: nil, filesNotUsed: [.init(path: "Sources/X.swift", why: "it disagreed")])
    Compose.fill(
      &report, changed: ["Sources/Lib/Lib.swift": [2, 3, 4]], kind: { _ in .source }, source: { _ in "a\nb\nc\nd" },
      judgements: [key(2): Judgement(.survived), key(3): Judgement(.notReached), key(4): Judgement(.survived)],
      ranInBaseline: [key(2): true])
    let lines = try #require(report.files.first).lines
    #expect(lines.map { $0.mutants[0].ranInBaseline } == [true, nil, nil])
    #expect(try JSONDecoder().decode(MutantsReport.self, from: report.json()) == report)
    #expect(report.summary().contains("Coverage of Sources/X.swift was not used: it disagreed."))
    // One survivor is on a line that ran. Of the other nothing is known, and the summary says so.
    #expect(report.summary().contains("For 1 of them nothing says a test ran the changed line"))
  }
}
