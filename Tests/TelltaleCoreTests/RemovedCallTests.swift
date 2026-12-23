import Foundation
import Testing

@testable import TelltaleCore

/// Where a removed call starts, from the file and the place it ends at.
@Suite struct RemovedCallTests {
  /// The start of the call that ends where `|` stands in the file, with its text as the mutation tool gives it.
  static func start(_ marked: String, _ before: String) throws -> Int? {
    let bytes = Array(marked.utf8)
    let end = try #require(bytes.firstIndex(of: UInt8(ascii: "|")))
    let file = Array(bytes[..<end] + bytes[(end + 1)...])
    let line = 1 + file[..<end].filter { $0 == UInt8(ascii: "\n") }.count
    let column = 1 + end - (file[..<end].lastIndex(of: UInt8(ascii: "\n")).map { $0 + 1 } ?? 0)
    return RemovedCall.startLine(in: file, endLine: line, endColumn: column, text: Array(before.utf8))
  }

  static let three = "func f() {\n  note(\n    1,\n    2)|\n}\n"

  @Test func aCallOfSeveralLinesStartsWhereItsFirstLineIs() throws {
    #expect(try Self.start(Self.three, "note( 1, 2)") == 2)
    #expect(try Self.start("func f() {\n  note(1)|\n}\n", "note(1)") == 2)
    // In the middle of a line, and at the file's start and end.
    #expect(try Self.start("func f() {\n  if ready { note(\n    1) |}\n}\n", "note( 1)") == 2)
    #expect(try Self.start("note(\n1)|", "note( 1)") == 1)
    // A comment behind the call is of its text, and the end is behind that.
    #expect(try Self.start("a()\nnote(\n  1) // once|\n", "note( 1) // once") == 2)
    // A blank line in the call is not in its text.
    #expect(try Self.start("a()\nnote(\n\n  1)|\n", "note( 1)") == 2)
  }

  @Test func theColumnCountsBytes() throws {
    #expect(try Self.start("func f() {\n  note(\n    \"é 🚀\", \"ü\")|\n}\n", "note( \"é 🚀\", \"ü\")") == 2)
    #expect(try Self.start("let é = \"ü\"\nnote(\"→\",\n  1)|\n", "note(\"→\", 1)") == 2)
    // Counted in characters, the end would be another, where the text is not.
    let file = Array("note(\n  \"éé\")\n".utf8)
    #expect(RemovedCall.startLine(in: file, endLine: 2, endColumn: 10, text: Array("note( \"éé\")".utf8)) == 1)
    #expect(RemovedCall.startLine(in: file, endLine: 2, endColumn: 8, text: Array("note( \"éé\")".utf8)) == nil)
  }

  @Test func lineEndsAndTabsAreWhiteSpace() throws {
    #expect(try Self.start(Self.three.replacingOccurrences(of: "\n", with: "\r\n"), "note( 1, 2)") == 2)
    #expect(try Self.start("func f() {\n\tnote(\t1,\n\t\t2)|\n}\n", "note(\t1, 2)") == 2)
    // A carriage return by itself is a line's end to the tool and not here, so nothing is said below one.
    #expect(try Self.start("// a\r// b\n" + Self.three, "note( 1, 2)") == nil)
    #expect(try Self.start(Self.three + "// a\r// b\n", "note( 1, 2)") == 2)
  }

  @Test func twoCallsThatEndOnOneLineStartOnTheirOwn() throws {
    let file = "func f() {\n  each {\n    a()\n    each {\n      b()\n    }# }@\n}\n"
    let inner = file.replacingOccurrences(of: "#", with: "|").replacingOccurrences(of: "@", with: "")
    let outer = file.replacingOccurrences(of: "#", with: "").replacingOccurrences(of: "@", with: "|")
    #expect(try Self.start(inner, "each { b() }") == 4)
    #expect(try Self.start(outer, "each { a() each { b() } }") == 2)
  }

  @Test func aCommentAboveTheCallIsNotItsStart() throws {
    // As the tool gives it, with the comment in the call's text.
    #expect(try Self.start("f()\n\n// Frees it, and\n// nothing else.\nfree(one)|\n", "// Frees it, and // nothing else. free(one)") == 5)
    #expect(try Self.start("f()\n// Frees it.\n\nfree(\n  one)|\n", "// Frees it. free( one)") == 4)
    #expect(try Self.start("f()\n/* Frees it,\n   free(two) /* or not */\n */\nfree(\n  one)|\n", "/* Frees it, free(two) /* or not */ */ free( one)") == 5)
    #expect(try Self.start("f()\n/* Once. */ free(\n  one)|\n", "/* Once. */ free( one)") == 2)
    #expect(try Self.start("f()\n/* // */ free(\n  one)|\n", "/* // */ free( one)") == 2)
    // A comment inside the call changes nothing.
    #expect(try Self.start("f()\nfree(\n  // the first\n  one)|\n", "free( // the first one)") == 2)
    // Comments alone, and one that does not end: there is no call to say anything of.
    #expect(try Self.start("f()\n// Frees it.|\n", "// Frees it.") == nil)
    #expect(try Self.start("f()\n/* free(one)|\n", "/* free(one)") == nil)
  }

  @Test func withoutTheWholeTextRightBeforeTheEndThereIsNoStart() throws {
    #expect(try Self.start(Self.three, "note( 1, 3)") == nil)
    #expect(try Self.start(Self.three, "f() { note( 1, 2) more") == nil)
    // One place further on or back, a text longer than the file, and one that starts inside a name.
    #expect(try Self.start("note(\n  1) }|\n", "note( 1)") == nil)
    #expect(try Self.start("note(\n  1|)\n", "note( 1)") == nil)
    #expect(try Self.start("ote(\n  1)|\n", "note( 1)") == nil)
    #expect(try Self.start("denote(\n  1)|\n", "note( 1)") == nil)
    // Nothing but white space, and nothing.
    #expect(try Self.start(Self.three, " \t\r\n") == nil)
    #expect(try Self.start(Self.three, "") == nil)
  }

  @Test func aPlaceTheFileDoesNotHaveGivesNoStart() {
    let file = Array("a(\n1)\n".utf8)
    func start(_ line: Int, _ column: Int, in file: [UInt8]) -> Int? {
      RemovedCall.startLine(in: file, endLine: line, endColumn: column, text: Array("a( 1)".utf8))
    }
    #expect(start(2, 3, in: file) == 1)
    // White space between the call and the end is left out too, a line's end among it.
    #expect(start(3, 1, in: file) == 1)
    for (line, column) in [(2, 4), (2, .max), (3, 2), (4, 1), (.max, 1), (0, 1), (-1, 3), (2, 0), (2, .min), (1, 3)] {
      #expect(start(line, column, in: file) == nil)
    }
    #expect(start(1, 1, in: []) == nil)
  }

  // MARK: In the outputs

  /// A call from line 2 to line 5, whose last two lines changed, one inside it from line 4, and one on line 5 alone.
  static let source = "func f() {\n  each { // é\n    a()\n    each {\n      b(); c() } }\n}\n"

  static func report(_ keys: [(column: Int, mutationOperator: String, before: String)], changed: [Int] = [4, 5]) -> MutantsReport {
    var report = MutantsReport(status: .judged, commit: "c", mergeBase: "b", testArguments: [])
    report.baseline = .init(tests: 1, skipped: 0)
    let found = keys.map {
      (MutantKey(path: "S.swift", line: 5, column: $0.column, mutationOperator: $0.mutationOperator, before: $0.before, after: "removed line"), Judgement(.survived))
    }
    Compose.fill(
      &report, changed: ["S.swift": changed], kind: { _ in .source }, source: { _ in source },
      judgements: Dictionary(uniqueKeysWithValues: found))
    return report
  }
  static let removed = report([
    (16, "RemoveSideEffects", "c()"), (17, "RemoveSideEffects", "each { b(); c() }"),
    (19, "RemoveSideEffects", "each { // é a() each { b(); c() } }"),
  ])

  @Test func onlyARemovedCallThatStartsAboveItsLineHasAStart() throws {
    let line = try #require(Self.removed.files.first?.lines.first)
    #expect(line.line == 5 && line.text == "b(); c() } }" && Self.removed.files[0].lines.count == 1)
    #expect(line.mutants.map(\.startsOn) == [nil, .init(line: 4, text: "each {"), .init(line: 2, text: "each { // é")])
    // The lines counted are as before.
    #expect(Self.removed.counts.lines.changedInSourceFiles == 2 && Self.removed.counts.lines.withMutants == 1)
    let text = String(decoding: try Self.removed.json(), as: UTF8.self)
    #expect(text.components(separatedBy: "\"startsOn\"").count == 3)
    #expect(try JSONDecoder().decode(MutantsReport.self, from: Self.removed.json()) == Self.removed)
    // Another operator with the same text at the same place, and a text that is not there.
    let others = Self.report([(17, "SwapTernary", "each { b(); c() }"), (19, "RemoveSideEffects", "each { d() }")])
    #expect(others.files[0].lines[0].mutants.map(\.startsOn) == [nil, nil])
    #expect(!String(decoding: try others.json(), as: UTF8.self).contains("startsOn"))
  }

  @Test func theSummaryGivesTheLines() {
    let said = Self.removed.summary()
    #expect(said.contains("\n  S.swift:5:16  c() → removed line\n"))
    #expect(said.contains("\n  S.swift:5:17, lines 4 to 5  each { b(); c() } → removed line\n"))
    #expect(said.contains("\n  S.swift:5:19, lines 2 to 5  each { // é a()"))
  }

  @Test func aCallThatStartsFurtherUpIsAnItemOfItsOwnInTheReceipt() throws {
    let receipt = try Receipt(mutants: Self.removed, failBefore: nil)
    let said = "no test fails; a test enters the block this is in, and whether code on this line ran is not known"
    // The last item is longer than a line of the receipt, and is broken in two.
    #expect(receipt.markdown().replacingOccurrences(of: "\n    ", with: " ").contains("""
      **No test noticed 3 of the 3 small changes listed, on 1 of the 2 changed lines counted in Swift source files:**

      - `S.swift:5` `b(); c() } }`
        - `c()` to `removed line`: \(said)
      - `S.swift:5`, lines 4 to 5: `each {`
        - `each { b(); c() }` to `removed line`: \(said)
      - `S.swift:5`, lines 2 to 5: `each { // é`
        - `each { // é a() each { b(); c() } }` to `removed line`: \(said)

      A change no test noticed
      """))
    #expect(receipt.withEachLineChanged?.unnoticed.first?.changes.map(\.startsOn?.line) == [nil, 4, 2])
    #expect(try JSONDecoder().decode(Receipt.self, from: receipt.json()) == receipt)
    // With no change that starts on the line itself, there is no item without a start.
    let alone = try Receipt(mutants: Self.report([(17, "RemoveSideEffects", "each { b(); c() }")]), failBefore: nil).markdown()
    #expect(alone.contains("- `S.swift:5`, lines 4 to 5: `each {`\n") && !alone.contains("- `S.swift:5` "))
  }

  /// The report without its starts, as before there were any.
  private func withoutStarts(_ report: MutantsReport) -> MutantsReport {
    var old = report
    for file in old.files.indices {
      for line in old.files[file].lines.indices {
        for mutant in old.files[file].lines[line].mutants.indices { old.files[file].lines[line].mutants[mutant].startsOn = nil }
      }
    }
    return old
  }

  @Test func whatIsShownOnTheDiffStaysAsItWas() throws {
    let (new, old) = (try Receipt(mutants: Self.removed, failBefore: nil), try Receipt(mutants: withoutStarts(Self.removed), failBefore: nil))
    #expect(try new.sarif() == old.sarif())
    #expect(new.githubAnnotations() == old.githubAnnotations())
    #expect(new.withEachLineChanged?.lines == old.withEachLineChanged?.lines)
    // Without a start, the line has the one item it always had, with every change under it.
    #expect(!String(decoding: try old.json(), as: UTF8.self).contains("startsOn"))
    #expect(old.markdown().lines.filter { $0.hasPrefix("- `S.swift:5` `b(); c() } }`") }.count == 1)
    #expect(old.markdown().lines.filter { $0.hasPrefix("  - ") }.count == 3 && !old.markdown().contains(", lines "))
  }

  @Test func theLinesOfAListAreCountedAndNotItsItems() throws {
    var report = Self.removed
    let line = report.files[0].lines[0]
    report.files[0].lines = (11...35).map { number in
      var copy = line
      copy.line = number
      return copy
    }
    report.counts.lines = .init(changedInSourceFiles: 25, withMutants: 25)
    report.counts.mutants = .init(total: 75, survived: 75)
    let markdown = try Receipt(mutants: report, failBefore: nil).markdown()
    #expect(markdown.contains("on 25 of the 25 changed lines counted in Swift source files:**"))
    #expect(markdown.lines.filter { $0.hasPrefix("- `S.swift:") }.count == 60)
    #expect(markdown.contains("- `S.swift:30`, lines 2 to 30: ") && !markdown.contains("S.swift:31"))
    #expect(markdown.contains("- and 5 more of these 25 lines, in `receipt.json`"))
  }

  @Test func aStartThatIsNoLineAboveIsRefused() throws {
    for wrong in [0, -1, .min, 5, 6, .max] {
      // The change is one no test noticed, and then one a test caught, of which the receipt lists nothing.
      var report = Self.removed
      report.files[0].lines[0].mutants[1].startsOn = .init(line: wrong, text: "each {")
      #expect(throws: Receipt.Mismatch.self) { try Receipt(mutants: report, failBefore: nil) }
      report.files[0].lines[0].mutants[1].verdict = .killed
      (report.counts.mutants.survived, report.counts.mutants.killed) = (2, 1)
      #expect(throws: Receipt.Mismatch.self) { try Receipt(mutants: report, failBefore: nil) }
      report.files[0].lines[0].mutants[1].startsOn = .init(line: 1, text: "each {")
      #expect(try Receipt(mutants: report, failBefore: nil).withEachLineChanged?.mutants.killed == 1)
    }
  }

  @Test func theTextOfTheStartIsInACodeSpan() throws {
    var report = Self.removed
    report.files[0].lines[0].mutants[1].startsOn = .init(line: 4, text: "</b> `x` @someone\n## Heading \u{202E}")
    let markdown = try Receipt(mutants: report, failBefore: nil).markdown()
    #expect(markdown.contains("- `S.swift:5`, lines 4 to 5: `` </b> `x` @someone ## Heading   ``\n"))
  }
}
