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

  @Test func countsALineAsLlvmCovDoes() throws {
    let coverage = try Coverage(exportJSON: Data(Self.export.utf8))
    let file = "/b/P/Sources/Lib/Lib.swift"
    let counts = (1...8).map { coverage.count(line: $0, inFile: file) }
    // The line below the return every call takes did not run, though the function did.
    #expect(counts == [1, 1, 0, 1, nil, 0, 0, 0])
    #expect(coverage.count(line: 1, inFile: "/b/P/Sources/Lib/Other.swift") == nil)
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
  }
}

@Suite struct CoverageCheckTests {
  private let counts: [Int: Int] = [2: 1, 3: 0, 7: 0]

  private func check(_ judgements: [MutantKey: Judgement], _ counts: [MutantKey: Int])
    -> (ran: [MutantKey: Bool], notUsed: [String: String])
  {
    CoverageCheck.ranInBaseline(judgements: judgements) { counts[$0] }
  }

  @Test func aSurvivorWhoseLineDidNotRunIsNotReached() {
    let judgements: [MutantKey: Judgement] = [
      key(2): Judgement(.killed), key(3): Judgement(.survived), key(4): Judgement(.survived),
      key(7): Judgement(.notReached), key(9): Judgement(.survived),
    ]
    let checked = check(judgements, [key(2): 1, key(3): 0, key(4): 5, key(7): 0])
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
    let checked = check(judgements, [key(2): 0, key(3): 0, other: 0])
    #expect(checked.notUsed.keys.sorted() == ["Sources/Lib/Lib.swift"])
    #expect(checked.ran == [other: false])
    let applied = CoverageCheck.applying(checked.ran, to: judgements)
    #expect(applied[key(3)] == Judgement(.survived))  // stays as the tool has it
    #expect(applied[other]?.verdict == .notReached)  // the other file's coverage holds up
  }

  @Test func aFileWhoseCoverageContradictsABlockNotEnteredIsNotUsed() {
    let judgements: [MutantKey: Judgement] = [key(7): Judgement(.notReached), key(3): Judgement(.survived)]
    let checked = check(judgements, [key(7): 2, key(3): 0])
    #expect(checked.notUsed.keys.sorted() == ["Sources/Lib/Lib.swift"])
    #expect(checked.ran.isEmpty)
    #expect(CoverageCheck.applying(checked.ran, to: judgements) == judgements)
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
      &report, changed: ["Sources/Lib/Lib.swift": [2, 3]], kind: { _ in .source }, source: { _ in "a\nb\nc" },
      judgements: [key(2): Judgement(.survived), key(3): Judgement(.notReached)], ranInBaseline: [key(2): true])
    let lines = try #require(report.files.first).lines
    #expect(lines.map { $0.mutants[0].ranInBaseline } == [true, nil])
    #expect(try JSONDecoder().decode(MutantsReport.self, from: report.json()) == report)
    #expect(report.summary().contains("Coverage of Sources/X.swift was not used: it disagreed."))
  }
}
