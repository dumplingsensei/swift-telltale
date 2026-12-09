import Foundation
import Testing

@testable import TelltaleCore

/// Receipts made from outputs of the two checks that are in this repository.
@Suite struct ReceiptTests {
  static let root = URL(fileURLWithPath: #filePath).deletingLastPathComponent().deletingLastPathComponent().deletingLastPathComponent()

  static func mutants(_ name: String) throws -> MutantsReport {
    try JSONDecoder().decode(
      MutantsReport.self, from: Data(contentsOf: root.appendingPathComponent("experiments/phase1-step4/outputs/\(name).json")))
  }
  static func failBefore(_ name: String) throws -> FailBeforeReport {
    try JSONDecoder().decode(
      FailBeforeReport.self, from: Data(contentsOf: root.appendingPathComponent("experiments/phase1-step5/outputs/\(name).json")))
  }

  @Test func aLineIsAsItsWorstChange() throws {
    let receipt = try Receipt(mutants: Self.mutants("fixture"), failBefore: nil)
    let check = try #require(receipt.withEachLineChanged)
    #expect(check.lines == .init(changed: 33, blankOrComment: 5, withoutMutants: 20, withMutants: 8, proven: 2, unnoticed: 4, notDeterminable: 2))
    #expect(check.unnoticed.map(\.line) == [5, 16, 23, 32])
    #expect(check.notDeterminable.map(\.line) == [11, 17])
    // A line with a survivor lists the survivor, not the changes a test caught.
    #expect(check.unnoticed[0].changes.map(\.verdict) == [.survived])
    #expect(check.unnoticed[2].changes.map(\.verdict) == [.notReached, .notReached])
    #expect(receipt.withoutTheChange == nil)
    #expect(receipt.markdown().contains("## Without the change\n\nNot run."))
  }

  @Test func theTwoChecksOfOneCommitGoTogether() throws {
    let receipt = try Receipt(mutants: Self.mutants("885"), failBefore: Self.failBefore("885"))
    #expect(receipt.withoutTheChange?.result == .testsNotice)
    #expect(receipt.withEachLineChanged?.lines.unnoticed == 8)
    #expect(receipt.withEachLineChanged?.lines.proven == 2)
    #expect(try JSONDecoder().decode(Receipt.self, from: receipt.json()) == receipt)
    #expect(try receipt.json() == Receipt(mutants: Self.mutants("885"), failBefore: Self.failBefore("885")).json())
  }

  @Test func outputsOfTwoCommitsOrTwoSetsOfArgumentsAreRefused() throws {
    #expect(throws: Receipt.Mismatch.self) { try Receipt(mutants: Self.mutants("885"), failBefore: Self.failBefore("888")) }
    var other = try Self.failBefore("885")
    other.testArguments = ["--filter", "Other"]
    #expect(throws: Receipt.Mismatch.self) { try Receipt(mutants: Self.mutants("885"), failBefore: other) }
    other = try Self.failBefore("885")
    other.mergeBase = "0000"
    #expect(throws: Receipt.Mismatch.self) { try Receipt(mutants: Self.mutants("885"), failBefore: other) }
    #expect(throws: Receipt.Mismatch.self) { try Receipt(mutants: nil, failBefore: nil) }
  }

  @Test func aCheckThatJudgedNothingSaysSoFirst() throws {
    let receipt = try Receipt(mutants: Self.mutants("unblamable"), failBefore: nil)
    #expect(receipt.withEachLineChanged?.judged == false)
    #expect(receipt.withEachLineChanged?.lines.proven == 0)
    #expect(receipt.withEachLineChanged?.lines.unnoticed == 0)
    #expect(receipt.withEachLineChanged?.lines.notDeterminable == 1)
    #expect(receipt.markdown().contains("**Nothing was judged.** the build with the switches in it failed"))
    let other = try Receipt(mutants: nil, failBefore: Self.failBefore("tests-only"))
    #expect(other.markdown().contains("**Not determinable.** the change touches no file but tests and manifests"))
    #expect(other.markdown().contains("## With each changed line changed\n\nNot run."))
  }

  @Test func aLongLineIsBrokenAndALongListCutShort() throws {
    var report = try Self.mutants("885")
    let line = report.files[0].lines[0]
    report.files[0].lines = (1...25).map { number in
      var copy = line
      copy.line = number
      copy.mutants = [copy.mutants[0]]
      copy.mutants[0].verdict = .notDeterminable
      copy.mutants[0].detail = String(repeating: "a reason that goes on ", count: 12)
      return copy
    }
    let markdown = try Receipt(mutants: report, failBefore: nil).markdown()
    #expect(markdown.contains("- and 5 more lines, in `receipt.json`"))
    #expect(markdown.lines.allSatisfy { $0.count <= 160 })
  }

  @Test func sarifHasAResultForEachChangeNoTestNoticedAndNoneForOneCaught() throws {
    let sarif = try JSONSerialization.jsonObject(
      with: Receipt(mutants: Self.mutants("fixture"), failBefore: nil).sarif()) as? [String: Any]
    #expect(sarif?["version"] as? String == "2.1.0")
    let run = try #require((sarif?["runs"] as? [[String: Any]])?.first)
    let results = try #require(run["results"] as? [[String: Any]])
    // 3 survived and 2 not reached are warnings; 5 not determinable are notes; the 7 killed have none.
    #expect(results.filter { $0["level"] as? String == "warning" }.count == 5)
    #expect(results.filter { $0["level"] as? String == "note" }.count == 5)
    #expect(Set(results.compactMap { $0["ruleId"] as? String }) == ["survived", "notReached", "notDeterminable"])
    let location = ((results[0]["locations"] as? [[String: Any]])?.first?["physicalLocation"] as? [String: Any])
    #expect((location?["artifactLocation"] as? [String: Any])?["uri"] as? String == "Sources/Lib/Lib.swift")
    #expect((location?["region"] as? [String: Any])?["startLine"] as? Int == 5)
  }
}
