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
  /// A fail-before result of the commit, merge base and test arguments that the mutants output of that name has.
  static func failBefore(_ name: String) throws -> FailBeforeReport {
    if name == "tests-only" {
      return FailBeforeReport(
        result: .notDeterminable, reason: "the change touches no file but tests and manifests, so there is nothing to undo",
        commit: "6dad01a6f", mergeBase: "40ea5405e", testArguments: [])
    }
    let mutants = try mutants(name)
    var report = FailBeforeReport(
      result: .testsNotice, commit: mutants.commit, mergeBase: mutants.mergeBase, testArguments: mutants.testArguments)
    report.filesPutBack = ["Sources/Lib/Lib.swift"]
    report.filesKept = [.init(path: "Tests/LibTests/LibTests.swift", why: "test")]
    report.tests = .init(
      withTheChange: 129, passedWithTheChange: 129,
      failWithoutIt: ["-[BitCollectionsTests.BitSetCountedTests test_isEqual]", "NewTests.Sums/totals()"], notReportedWithoutIt: 3)
    return report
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
    #expect(check.proven == [.init(path: "Sources/Lib/Lib.swift", line: 19), .init(path: "Sources/Lib/Lib.swift", line: 28)])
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
    let markdown = receipt.markdown()
    #expect(markdown.contains("**Tests fail without the change.** With the change, 129 of 129 tests pass. Without it, of those 129 by name:"))
    #expect(markdown.contains("- 2 fail:\n  - `-[BitCollectionsTests.BitSetCountedTests test_isEqual]`\n  - `NewTests.Sums/totals()`\n"))
    #expect(markdown.contains("- 3 are in no report of the tests, which shows nothing either way"))
    #expect(!markdown.contains("cut short"))
  }

  @Test func aKeptFileThatIsNoTargetsIsNamed() throws {
    // Tests and manifests only: the summary is as it was.
    let plain = try Receipt(mutants: nil, failBefore: Self.failBefore("885"))
    #expect(plain.withoutTheChange?.filesKeptOfNoTarget == [])
    #expect(plain.markdown().contains("Files of the change undone for this: 1 of 2. The others are tests and manifests, and were kept."))
    // A file of no target is kept too, and the reader is told which and why.
    var report = try Self.failBefore("885")
    report.filesKept += ["Fixtures/expected.txt", "README.md", "Docs/a.md", "Docs/b.md"].map { .init(path: $0, why: "noTarget") }
    let receipt = try Receipt(mutants: nil, failBefore: report)
    #expect(receipt.withoutTheChange?.filesKept == 1)
    #expect(receipt.withoutTheChange?.filesKeptOfNoTarget == ["Docs/a.md", "Docs/b.md", "Fixtures/expected.txt", "README.md"])
    let markdown = receipt.markdown().replacingOccurrences(of: "\n", with: " ")
    #expect(markdown.contains("Files of the change undone for this: 1 of 6. Kept: 1 of them as tests or manifests, and 4 as no target's:"))
    #expect(markdown.contains("`Docs/a.md` `Docs/b.md` and 2 more of these 4. A file that is no target's is not undone, since what it is for"))
    // Of a result that is not determinable too, where nothing is said of what was undone.
    var unknown = try Self.failBefore("tests-only")
    unknown.filesKept = [.init(path: "Fixtures/expected.txt", why: "noTarget")]
    let said = try Receipt(mutants: nil, failBefore: unknown).markdown().replacingOccurrences(of: "\n", with: " ")
    #expect(said.contains("1 of the files of the change is no target's: `Fixtures/expected.txt`. A file that is no target's is not undone"))
    #expect(!(try Receipt(mutants: nil, failBefore: Self.failBefore("tests-only")).markdown().contains("no target's")))
    // A hundred such files with long names add two lines to a summary, and no more.
    var many = try Self.failBefore("885")
    many.filesKept += (0..<100).map { .init(path: "Documentation/Guides/A long name of a file of no target, number \($0).md", why: "noTarget") }
    let long = try Receipt(mutants: nil, failBefore: many).markdown().split(separator: "\n", omittingEmptySubsequences: false).count
    #expect(long - plain.markdown().split(separator: "\n", omittingEmptySubsequences: false).count <= 2)
  }

  @Test func aLineNoTestNoticedIsACommandForTheRunner() throws {
    let receipt = try Receipt(mutants: Self.mutants("885"), failBefore: nil)
    let commands = receipt.githubAnnotations()
    let lines = try #require(receipt.withEachLineChanged?.unnoticed)
    #expect(commands.count == 8 && lines.count == 8)
    #expect(commands.allSatisfy { $0.hasPrefix("::warning file=Sources/") && !$0.contains("\n") })
    #expect(commands[0].contains(",line=\(lines[0].line),title=No test noticed a change to this line::With a small change to this line, no test fails."))
    // More than the runner shows: so many, and a notice of the rest.
    #expect(receipt.githubAnnotations(limit: 3).count == 4)
    #expect(receipt.githubAnnotations(limit: 3).last?.hasPrefix("::notice title=More lines no test noticed::5 of the 8 lines") == true)
    #expect(receipt.githubAnnotations(limit: 3).last?.hasSuffix("receipt.json has all of them.") == true)
    #expect(receipt.githubAnnotations(limit: -1).count == 1)
    // A change that is not determinable, listed before the one no test noticed: the warning names the
    // one it is for, and counts the other.
    var mixed = receipt
    var unknown = lines[0].changes[0]
    (unknown.verdict, unknown.before) = (.notDeterminable, "NOT THIS")
    mixed.withEachLineChanged?.unnoticed[0].changes = [unknown, unknown, unknown] + lines[0].changes
    let first = try #require(mixed.githubAnnotations().first)
    #expect(first.contains("'\(lines[0].changes[0].before)' to") && !first.contains("NOT THIS"))
    #expect(first.contains("3 of the \(lines[0].changes.count + 3) changes listed for this line are not determinable"))
    // A receipt with no such line, and one of the other check alone, give none.
    #expect(try Receipt(mutants: nil, failBefore: Self.failBefore("885")).githubAnnotations().isEmpty)
  }

  @Test func textOfTheProjectCannotEndACommandOrStartAnother() throws {
    var receipt = try Receipt(mutants: Self.mutants("885"), failBefore: nil)
    receipt.withEachLineChanged?.unnoticed[0].path = "Sources/a,b: 100%.swift"
    receipt.withEachLineChanged?.unnoticed[0].changes[0].before = "x\n::error::made up\r% done"
    let command = try #require(receipt.githubAnnotations().first)
    #expect(command.hasPrefix("::warning file=Sources/a%2Cb%3A 100%25.swift,line="))
    #expect(!command.contains("\n") && !command.contains("\r"))
    #expect(command.contains("'x%0A::error::made up%0D%25 done' to"))
    #expect(Receipt.escaped("50%", property: true) == "50%25" && Receipt.escaped("a:b,c") == "a:b,c")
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
    #expect(receipt.markdown().contains("**Nothing was judged.** `the build with the switches in it failed"))
    let other = try Receipt(mutants: nil, failBefore: Self.failBefore("tests-only"))
    #expect(other.markdown().contains("**Not determinable.** `the change touches no file but tests and manifests"))
    #expect(other.markdown().contains("## With a small change on each changed line\n\nNot run."))
  }

  @Test func aReasonThatFitsOnItsLineIsOneCodeSpan() throws {
    // Only through what a receipt has had since before reasons were kept whole, so that this builds and fails without that.
    func summary(_ reason: String) throws -> [String] {
      let check = FailBeforeReport(result: .notDeterminable, reason: reason, commit: "c", mergeBase: "b", testArguments: [])
      return try Receipt(mutants: nil, failBefore: check).markdown().split(separator: "\n").map(String.init)
    }
    // The reason a change with nothing to undo is given, of 107 characters: before, two spans.
    let nothingToUndo =
      "the change touches no file but tests, manifests and files that are no target's, so there is nothing to undo"
    #expect(try summary(nothingToUndo).contains("**Not determinable.** `\(nothingToUndo)`"))

    // The longest that fits: "**Not determinable.** " is 22 characters, and the span's two backticks make 150.
    let words = Array(repeating: "words", count: 21).joined(separator: " ")
    let fits = words + "s"
    #expect(fits.count == 126)
    #expect(try summary(fits).contains { $0 == "**Not determinable.** `\(fits)`" && $0.count == 150 })
    // One more, and it is cut at a space into spans, as before, and the line is broken between them.
    let longer = fits + "s"
    let cut = try summary(longer)
    let start = try #require(cut.firstIndex { $0.hasPrefix("**Not determinable.** `") })
    #expect(cut[start].hasSuffix("`") && cut[start + 1].hasPrefix("`") && cut[start].count <= 150)
    #expect("\(cut[start])\(cut[start + 1])".replacingOccurrences(of: "``", with: " ") == "**Not determinable.** `\(longer)`")

    // A long one is cut, and no line of the summary is longer than 150 characters.
    let long = Array(repeating: "word", count: 70).joined(separator: " ")
    let lines = try summary(long)
    #expect(lines.allSatisfy { $0.count <= 150 })
    #expect(lines.joined(separator: " ").contains("` `"))

    // The same for the check that changes lines, where it judged nothing.
    var judgedNothing = MutantsReport(status: .nothingJudged, commit: "c", mergeBase: "b", testArguments: [])
    judgedNothing.reason = "the unchanged project does not build: " + Array(repeating: "error", count: 12).joined(separator: " ")
    #expect(judgedNothing.reason!.count == 109)
    let markdown = try Receipt(mutants: judgedNothing, failBefore: nil).markdown()
    #expect(markdown.split(separator: "\n").contains { $0 == "**Nothing was judged.** `\(judgedNothing.reason!)`" })

    // Its spaces are kept as when it is cut: a line break is a space, and spaces in a row, at the start or at the end are not kept.
    #expect(try summary(" with the change,  the project\ndoes not build ").contains("**Not determinable.** `with the change, the project does not build`"))
  }

  @Test func aBacktickWithACombiningMarkIsStillABacktickToMarkdown() throws {
    // To Swift, a backtick with a combining mark after it is one character, which is not "`". To Markdown it is a
    // backtick, and a fence of one would end at it, leaving what follows to be read as Markdown.
    let text = "a `\u{301} *marked* `\u{301} b"
    #expect(Receipt.code(text) == "``" + text + "``")
    #expect(Receipt.code("`\u{301}x") == "`` `\u{301}x ``")
    let check = FailBeforeReport(result: .notDeterminable, reason: text, commit: "c", mergeBase: "b", testArguments: [])
    #expect(try Receipt(mutants: nil, failBefore: check).markdown().contains("**Not determinable.** ``" + text + "``"))
  }

  @Test func aChangeWithNoSourceLineIsOneSentenceAndNoTable() throws {
    // What the check writes for such a change: judged, with nothing built and lines counted in other kinds of file.
    var mutants = MutantsReport(status: .judged, commit: "6dad01a6f", mergeBase: "40ea5405e", testArguments: [])
    mutants.counts.lines.changedInTestFiles = 4
    let receipt = try Receipt(mutants: mutants, failBefore: Self.failBefore("tests-only"))
    #expect(receipt.withEachLineChanged?.judged == true)
    #expect(receipt.withEachLineChanged?.lines == .init())
    let markdown = receipt.markdown()
    // The sentence is all there is of that check, on however many lines it is put.
    #expect(
      markdown.replacingOccurrences(of: "\n", with: " ").hasSuffix(
        "## With a small change on each changed line  No line was added or changed in a source file, so there was no line to try a "
          + "small change on, and this check, which looks at source lines only, says nothing of the other files of the change. "))
    // One sentence, as the step's expectations have it: one full stop, at its end.
    #expect(Receipt.noSourceLine.filter { $0 == "." }.count == 1 && Receipt.noSourceLine.hasSuffix("."))
    #expect(!markdown.contains("0 of 0") && !markdown.contains("|"))
    #expect(markdown.contains("**Not determinable.** `the change touches no file but tests and manifests"))
    #expect(try JSONDecoder().decode(Receipt.self, from: receipt.json()) == receipt)
    #expect(receipt.githubAnnotations().isEmpty)

    // A check that judged nothing, of a change with no source line, says why first and then the same.
    mutants.status = .nothingJudged
    mutants.reason = "the unchanged project does not build or its tests do not pass (swift test ended with status 1)"
    let refused = try Receipt(mutants: mutants, failBefore: nil).markdown()
    #expect(refused.contains("**Nothing was judged.** `the unchanged project does not build"))
    #expect(refused.contains("No line was added or changed in a source file") && !refused.contains("|"))

    // With one line in a source file, the list is there, whatever the line is. With no small change listed for it there
    // is no table, since the list has said "0 in all".
    mutants.status = .judged
    mutants.reason = nil
    mutants.counts.lines.changedInSourceFiles = 1
    mutants.counts.lines.blankOrComment = 1
    let counted = try Receipt(mutants: mutants, failBefore: nil).markdown()
    #expect(counted.contains("1 lines were added or changed in source files:"))
    #expect(
      counted.hasSuffix(
        "- for 0 of 1 small changes were listed, 0 in all, to see whether a test fails.\n\n"
          + "So nothing was built for this check and no test was run.\n"))
    #expect(!counted.contains("No line was added or changed") && !counted.contains("|") && !counted.contains("None of them"))
  }

  /// A report of one file and of a judged run, whose lines have the changes given: for each, the reason it is not
  /// determinable, or nil for one a test caught.
  private func report(_ lines: [[String?]]) throws -> MutantsReport {
    var report = try Self.mutants("885")
    let template = report.files[0].lines[0]
    report.files.removeLast(report.files.count - 1)
    report.files[0].lines = lines.enumerated().map { index, details in
      var line = template
      line.line = index + 1
      line.mutants = details.map { detail in
        var mutant = template.mutants[0]
        (mutant.verdict, mutant.reason, mutant.detail) = detail == nil ? (.killed, nil, nil) : (.notDeterminable, .runNotUsable, detail)
        return mutant
      }
      return line
    }
    let all = lines.joined()
    let unknown = all.filter { $0 != nil }.count
    report.counts.mutants = .init(
      total: all.count, killed: all.count - unknown, survived: 0, notReached: 0, notDeterminable: unknown, testedButNotReported: 0)
    report.counts.lines = .init(
      changedInSourceFiles: lines.count, blankOrComment: 0, withMutants: lines.count, withoutMutants: 0, changedInTestFiles: 0,
      changedInOtherSwiftFiles: 0)
    return report
  }

  /// How many times a text is in another.
  private func times(_ text: String, in markdown: String) -> Int { markdown.components(separatedBy: text).count - 1 }

  @Test func aReasonEveryChangeListedHasIsGivenOnceWithTheHeading() throws {
    let reason = "its test run was stopped at the time limit of 20 s"
    let markdown = try Receipt(mutants: report([[reason, reason], [reason], [nil]]), failBefore: nil).markdown()
    #expect(markdown.contains("\n**Not determinable on 2 of 3 lines, each change for one reason:** `\(reason)`\n\n- `"))
    #expect(times(reason, in: markdown) == 1)
    #expect(!markdown.contains("not determinable: "))
    // Each change is its own line, with nothing after it.
    #expect(markdown.lines.filter { $0.hasPrefix("  - ") }.allSatisfy { $0.hasSuffix("`") && !$0.contains("`: ") })
    #expect(markdown.lines.filter { $0.hasPrefix("  - ") }.count == 3)
  }

  @Test func aReasonEveryChangeListedHasThatIsTheReasonForNothingJudgedIsPointedTo() throws {
    let reason = "the build with the switches in it failed again at a line that was already left out"
    var judgedNothing = try report([[reason, reason], [reason]])
    (judgedNothing.status, judgedNothing.reason) = (.nothingJudged, reason)
    let markdown = try Receipt(mutants: judgedNothing, failBefore: nil).markdown()
    #expect(markdown.contains("**Nothing was judged.** `\(reason)`"))
    #expect(markdown.contains("\n**Not determinable on 2 of 2 lines, each change for the reason above:**\n\n- `"))
    #expect(times(reason, in: markdown) == 1)
    // Another reason for nothing judged: the changes' own is quoted with the heading.
    judgedNothing.reason = "the build with the switches in it failed"
    let other = try Receipt(mutants: judgedNothing, failBefore: nil).markdown()
    #expect(other.contains("**Not determinable on 2 of 2 lines, each change for one reason:** `\(reason)`"))
    #expect(!other.contains("the reason above") && times(reason, in: other) == 1)
    // A run that judged has no reason above, whatever the changes' reason is.
    let judged = try Receipt(mutants: report([[reason, reason], [nil]]), failBefore: nil).markdown()
    #expect(judged.contains("each change for one reason:** `\(reason)`") && !judged.contains("the reason above"))
  }

  @Test func oneChangeListedKeepsItsReasonOnItsOwnLine() throws {
    let reason = "its test run was stopped at the time limit of 20 s"
    let markdown = try Receipt(mutants: report([[reason, nil], [nil]]), failBefore: nil).markdown()
    #expect(markdown.contains("\n**Not determinable on 1 of 2 lines:**\n"))
    #expect(markdown.contains(": not determinable: `\(reason)`"))
    #expect(!markdown.contains("each change for"))
  }

  @Test func twoReasonsAmongTheChangesListedAreEachGivenWithTheirChange() throws {
    let (one, other) = ("its test run was stopped at the time limit of 20 s", "the build failed at its code")
    let markdown = try Receipt(mutants: report([[one, one], [other], [nil]]), failBefore: nil).markdown()
    #expect(markdown.contains("\n**Not determinable on 2 of 3 lines:**\n"))
    #expect(times(": not determinable: `\(one)`", in: markdown) == 2 && times(": not determinable: `\(other)`", in: markdown) == 1)
    #expect(!markdown.contains("each change for"))
    // A second reason on a line the list leaves out for length counts as much as one that is shown.
    let long = try Receipt(mutants: report(Array(repeating: [one], count: Receipt.shown) + [[other], [nil]]), failBefore: nil).markdown()
    #expect(long.contains("- and 1 more of these 21 lines, in `receipt.json`"))
    #expect(!long.contains("each change for") && times(": not determinable: `\(one)`", in: long) == Receipt.shown)
    #expect(!long.contains(other))
  }

  @Test func everyChangeNotDeterminableInARunThatJudgedIsOneSentenceAndNoTable() throws {
    let (one, other) = ("its test run was stopped at the time limit of 20 s", "the build failed at its code")
    let receipt = try Receipt(mutants: report([[one, other], [one], [other]]), failBefore: nil)
    #expect(receipt.withEachLineChanged?.judged == true)
    let markdown = receipt.markdown()
    #expect(
      markdown.contains(
        "- for 3 of 3 small changes were listed, 4 in all, to see whether a test fails.\n\n"
          + "None of them gave an answer: 4 of 4 changes are not determinable, on 3 of 3 lines.\n\n**Not determinable on 3 of 3 lines:**"))
    #expect(!markdown.contains("|"))
  }

  @Test func someChangesNotDeterminableAndSomeNotGiveBothTables() throws {
    let reason = "its test run was stopped at the time limit of 20 s"
    let markdown = try Receipt(mutants: report([[reason, nil], [reason], [nil]]), failBefore: nil).markdown()
    // Every row of both tables, each with its count, and no other: a row left out or added fails this.
    let tables = [
      "| Of those 3 of 3 lines | Lines |",
      "|---|---|",
      "| a test caught every change listed for the line | 1 of 3 |",
      "| no test noticed some change on the line | 0 of 3 |",
      "| neither, and some change is not determinable | 2 of 3 |",
      "",
      "| Of the changes listed, 4 in all | Changes |",
      "|---|---|",
      "| a test caught it | 2 of 4 |",
      "| no test noticed it | 0 of 4 |",
      "| not determinable | 2 of 4 |",
    ]
    #expect(markdown.contains("to see whether a test fails.\n\n" + tables.joined(separator: "\n") + "\n\n**Not determinable on 2 of 3 lines"))
    #expect(markdown.lines.filter { $0.hasPrefix("|") } == tables.filter { !$0.isEmpty })
    #expect(!markdown.contains("None of them"))
  }

  @Test func aSharedReasonTooLongForOneLineIsStillGivenOnceAndWhole() throws {
    // Whole as every reason line of the receipt gives a reason whole: one too long for a line, and under both of the
    // receipt's caps, of 400 characters in all and 140 in one word, past which a reason is cut and marked.
    let reason = Array(repeating: "a reason that goes on", count: 12).joined(separator: " ") + " to its end"
    #expect(reason.count > Receipt.lineWidth && reason.count <= 400)
    #expect(reason.split(separator: " ").allSatisfy { $0.count <= 140 })
    let markdown = try Receipt(mutants: report([[reason, reason], [reason], [nil]]), failBefore: nil).markdown()
    #expect(markdown.lines.allSatisfy { $0.count <= Receipt.lineWidth })
    // Put back on one line and in one span, the heading and the reason are there once, with all of the reason.
    let joined = markdown.replacingOccurrences(of: "\n", with: " ").replacingOccurrences(of: "` `", with: " ")
    #expect(joined.contains("**Not determinable on 2 of 3 lines, each change for one reason:** `\(reason)`"))
    #expect(times("to its end", in: markdown) == 1 && times("a reason that goes on", in: joined) == 12)
    #expect(!markdown.contains("not determinable: "))
  }

  @Test func aSharedReasonPastTheReceiptsCapsIsGivenOnceCutAndMarked() throws {
    // Past 400 characters a reason is cut, as every reason line of the receipt cuts one, and the cut is marked.
    // `receipt.json` has all of it.
    let long = (1...80).map { "word\($0)" }.joined(separator: " ")
    #expect(long.count > 400)
    let lead = "**Not determinable on 1 of 2 lines, each change for one reason:** "
    let lines = try Receipt(mutants: report([[long, long], [nil]]), failBefore: nil).markdown().lines
    let start = try #require(lines.firstIndex { $0.hasPrefix(lead.dropLast()) })
    let end = try #require(lines[start...].firstIndex(of: ""))
    let heading = lines[start..<end].joined(separator: " ")
    #expect(heading.hasSuffix("…`"))
    #expect(heading.replacingOccurrences(of: "` `", with: " ") == lead + "`" + long.prefix(399) + "…`")
    let markdown = lines.joined(separator: "\n")
    #expect(times("word1 ", in: markdown) == 1 && !markdown.contains("word80") && !markdown.contains("not determinable: "))

    // A word of more than 140 characters is cut, as in every reason line, and marked, and the rest of the reason is
    // given after it.
    let reason = "a reason with " + String(repeating: "y", count: 200) + " and then its end"
    #expect(reason.count <= 400)
    let cut = try Receipt(mutants: report([[reason, reason], [nil]]), failBefore: nil).markdown()
    #expect(times("`" + String(repeating: "y", count: 139) + "…`", in: cut) == 1 && !cut.contains(String(repeating: "y", count: 140)))
    #expect(times("a reason with", in: cut) == 1 && times("and then its end", in: cut) == 1 && !cut.contains("not determinable: "))
    #expect(cut.lines.allSatisfy { $0.count <= Receipt.lineWidth })
  }

  @Test func onlyARecordedReasonIsGivenOnceOrPointedTo() throws {
    let reason = "its test run was stopped at the time limit of 20 s"
    // No change has a reason recorded: the list is as before step 8, each change saying so on its own line.
    var none = try report([[reason, reason], [reason], [nil]])
    for (line, index) in [(0, 0), (0, 1), (1, 0)] { none.files[0].lines[line].mutants[index].detail = nil }
    let unsaid = try Receipt(mutants: none, failBefore: nil).markdown()
    #expect(unsaid.contains("\n**Not determinable on 2 of 3 lines:**\n"))
    #expect(times(": not determinable: `no reason recorded`", in: unsaid) == 3 && !unsaid.contains("each change for"))

    // One change with none among others with one reason.
    var one = try report([[reason, reason], [reason], [nil]])
    one.files[0].lines[1].mutants[0].detail = nil
    let some = try Receipt(mutants: one, failBefore: nil).markdown()
    #expect(some.contains("\n**Not determinable on 2 of 3 lines:**\n") && !some.contains("each change for"))
    #expect(times(": not determinable: `\(reason)`", in: some) == 2 && times(": not determinable: `no reason recorded`", in: some) == 1)

    // None, and the words the receipt gives for none recorded as a reason: two things, not one reason.
    var words = try report([["no reason recorded", "no reason recorded"], [nil]])
    words.files[0].lines[0].mutants[1].detail = nil
    let two = try Receipt(mutants: words, failBefore: nil).markdown()
    #expect(two.contains("\n**Not determinable on 1 of 2 lines:**\n") && !two.contains("each change for"))
    #expect(times(": not determinable: `no reason recorded`", in: two) == 2)

    // Nothing judged with no reason recorded for it, and changes whose recorded reason is the words the receipt gives
    // for that: there is no reason above to point to, and theirs is quoted.
    let given = "no reason was recorded"
    var judgedNothing = try report([[given, given], [given]])
    (judgedNothing.status, judgedNothing.reason) = (.nothingJudged, nil)
    let unpointed = try Receipt(mutants: judgedNothing, failBefore: nil).markdown()
    #expect(unpointed.contains("**Nothing was judged.** `\(given)`"))
    #expect(unpointed.contains("\n**Not determinable on 2 of 2 lines, each change for one reason:** `\(given)`\n"))
    #expect(!unpointed.contains("the reason above"))
  }

  /// Whether every code span a line opens it also ends, with backticks counted as Markdown counts them, one Unicode
  /// scalar each: a span left open is not one, and what follows its backticks is read as Markdown.
  private func spansEnd(_ line: String) -> Bool {
    var (fence, run) = (0, 0)
    func ended() {
      if run > 0 { fence = fence == 0 ? run : fence == run ? 0 : fence }
      run = 0
    }
    for scalar in line.unicodeScalars {
      if scalar == "`" { run += 1 } else { ended() }
    }
    ended()
    return fence == 0
  }

  @Test func aBacktickWithACombiningMarkNeverLetsALineBreakInsideACodeSpan() throws {
    // To Swift the backtick that opens the span and the combining mark the reason starts with are one character, which
    // is not "`". Counted by character, the span would open at its closing backtick, and the line would be broken at a
    // space inside it, with "#" at the start of the next.
    let reason = "\u{301}" + String(repeating: "x", count: 83) + " # heading with words that go on and on past the end of a line of the receipt"
    let lead = "**Not determinable on 1 of 2 lines, each change for one reason:** "
    #expect((lead + Receipt.quoted(reason)).count > Receipt.lineWidth)
    let own = ["## Without the change", "## With a small change on each changed line"]
    func outsideASpan(_ rows: [String]) -> [String] {
      rows.filter { $0.drop { $0 == " " }.hasPrefix("#") && !$0.hasPrefix("# Receipt for ") && !own.contains($0) }
    }

    let markdown = try Receipt(mutants: report([[reason, reason], [nil]]), failBefore: nil).markdown()
    #expect(outsideASpan(markdown.lines).isEmpty)
    #expect(markdown.lines.allSatisfy(spansEnd))
    #expect(times("heading with", in: markdown) == 1)

    let line = Receipt.reasonLine(lead, reason)
    let rows = Receipt.wrapped(line)
    #expect(rows.count > 1 && rows[0] == lead.dropLast())
    #expect(outsideASpan(rows).isEmpty && rows.allSatisfy(spansEnd))
    #expect(rows.joined(separator: " ") == line)
  }

  /// The fixture's report with one of its mutants replaced, and its counts made to agree.
  private func fixture(line: Int, mutant index: Int, _ edit: (inout MutantsReport.Mutant) -> Void) throws -> MutantsReport {
    var report = try Self.mutants("fixture")
    let at = try #require(report.files[0].lines.firstIndex { $0.line == line })
    let before = report.files[0].lines[at].mutants[index].verdict
    edit(&report.files[0].lines[at].mutants[index])
    let after = report.files[0].lines[at].mutants[index].verdict
    func count(_ verdict: Verdict, _ by: Int) {
      switch verdict {
      case .killed: report.counts.mutants.killed += by
      case .survived: report.counts.mutants.survived += by
      case .notReached: report.counts.mutants.notReached += by
      case .notDeterminable: report.counts.mutants.notDeterminable += by
      }
    }
    count(before, -1)
    count(after, 1)
    return report
  }

  @Test func aChangeThatIsNotDeterminableOnALineWithASurvivorIsStillListed() throws {
    // Line 5 has a survivor and two changes a test caught. One of the two is made a timeout.
    let report = try fixture(line: 5, mutant: 1) {
      $0.verdict = .notDeterminable
      $0.reason = .timedOut
      $0.detail = "its test run was stopped at the time limit of 20 s"
    }
    let receipt = try Receipt(mutants: report, failBefore: nil)
    let line = try #require(receipt.withEachLineChanged?.unnoticed.first { $0.line == 5 })
    #expect(Set(line.changes.map(\.verdict)) == [.survived, .notDeterminable])
    #expect(receipt.withEachLineChanged?.lines.unnoticed == 4)
    // The three files agree on how many changes are not determinable.
    let listed = (receipt.withEachLineChanged!.unnoticed + receipt.withEachLineChanged!.notDeterminable).flatMap(\.changes)
    #expect(listed.filter { $0.verdict == .notDeterminable }.count == receipt.withEachLineChanged?.mutants.notDeterminable)
    let sarif = try JSONSerialization.jsonObject(with: receipt.sarif()) as? [String: Any]
    let results = ((sarif?["runs"] as? [[String: Any]])?.first?["results"] as? [[String: Any]]) ?? []
    #expect(results.filter { $0["level"] as? String == "note" }.count == 6)
    #expect(receipt.markdown().contains("not determinable: `its test run was stopped at the time limit of 20 s`"))
  }

  @Test func anOutputThisVersionDoesNotReadOrThatDisagreesWithItselfIsRefused() throws {
    var other = try Self.mutants("fixture")
    other.schema = "telltale.mutants/99"
    #expect(throws: Receipt.Mismatch.self) { try Receipt(mutants: other, failBefore: nil) }
    var failBefore = try Self.failBefore("885")
    failBefore.schema = "something/else"
    #expect(throws: Receipt.Mismatch.self) { try Receipt(mutants: nil, failBefore: failBefore) }
    // A result and counts that the check never writes together.
    var odd = try Self.failBefore("885")
    odd.tests.passedWithTheChange = 130
    #expect(throws: Receipt.Mismatch.self) { try Receipt(mutants: nil, failBefore: odd) }
    odd = try Self.failBefore("885")
    odd.result = .noTestNotices
    #expect(throws: Receipt.Mismatch.self) { try Receipt(mutants: nil, failBefore: odd) }
    odd = try Self.failBefore("885")
    odd.tests.failWithoutIt = []
    #expect(throws: Receipt.Mismatch.self) { try Receipt(mutants: nil, failBefore: odd) }
    odd = try Self.failBefore("885")
    odd.tests.notReportedWithoutIt = 128
    #expect(throws: Receipt.Mismatch.self) { try Receipt(mutants: nil, failBefore: odd) }
    // More witnesses and tests in no report than tests that passed, whatever the result.
    odd = try Self.failBefore("tests-only")
    odd.tests = .init(withTheChange: 1, passedWithTheChange: 1, failWithoutIt: ["a", "b"], notReportedWithoutIt: 1)
    #expect(throws: Receipt.Mismatch.self) { try Receipt(mutants: nil, failBefore: odd) }
    // Errors of a build with a result that is not of a build that failed, and a result with nothing undone for it.
    odd = try Self.failBefore("885")
    odd.buildErrors = ["there was no build"]
    #expect(throws: Receipt.Mismatch.self) { try Receipt(mutants: nil, failBefore: odd) }
    odd = try Self.failBefore("885")
    odd.filesPutBack = []
    #expect(throws: Receipt.Mismatch.self) { try Receipt(mutants: nil, failBefore: odd) }
    var huge = try Self.mutants("fixture")
    huge.counts.lines.blankOrComment = .max
    #expect(throws: Receipt.Mismatch.self) { try Receipt(mutants: huge, failBefore: nil) }
    // A count too large to add to is refused as any other is.
    odd = try Self.failBefore("885")
    odd.tests.notReportedWithoutIt = .max
    #expect(throws: Receipt.Mismatch.self) { try Receipt(mutants: nil, failBefore: odd) }
    // A build that failed, with tests still counted as reported.
    odd = try Self.failBefore("885")
    (odd.result, odd.buildErrors) = (.doesNotBuildWithoutIt, ["Lib.swift:1: wrong"])
    odd.tests = .init(withTheChange: 2, passedWithTheChange: 2, failWithoutIt: [], notReportedWithoutIt: 0)
    #expect(throws: Receipt.Mismatch.self) { try Receipt(mutants: nil, failBefore: odd) }
    odd.tests.notReportedWithoutIt = 2
    #expect(try Receipt(mutants: nil, failBefore: odd).withoutTheChange?.result == .doesNotBuildWithoutIt)
    // A witness named twice, and one with no name.
    for names in [["a", "a"], [""]] {
      odd = try Self.failBefore("885")
      odd.tests.failWithoutIt = names
      #expect(throws: Receipt.Mismatch.self) { try Receipt(mutants: nil, failBefore: odd) }
    }
    odd = try Self.failBefore("tests-only")
    odd.reason = nil
    #expect(throws: Receipt.Mismatch.self) { try Receipt(mutants: nil, failBefore: odd) }
    #expect(try Receipt(mutants: nil, failBefore: Self.failBefore("885")).schema == "telltale.receipt/2")
    // The schema before this one undid files that are no target's.
    failBefore.schema = "telltale.failBefore/1"
    #expect(throws: Receipt.Mismatch.self) { try Receipt(mutants: nil, failBefore: failBefore) }
    // The schema before this one read the console, and is not read any more.
    failBefore.schema = "telltale.failBefore/0"
    #expect(throws: Receipt.Mismatch.self) { try Receipt(mutants: nil, failBefore: failBefore) }
    let old = Data(#"{"schema":"telltale.failBefore/0","result":"noTestNotices","commit":"c","mergeBase":"b","testArguments":[],"filesPutBack":[],"filesRemoved":[],"filesKept":[],"buildErrors":[],"tests":{"withTheChange":1,"passedWithTheChange":1,"failWithoutIt":[],"cutShortWithoutIt":[],"notRunWithoutIt":0}}"#.utf8)
    #expect(throws: (any Error).self) { try JSONDecoder().decode(FailBeforeReport.self, from: old) }
    // A verdict changed and the counts left as they were.
    var disagrees = try Self.mutants("fixture")
    disagrees.files[0].lines[0].mutants[0].verdict = .killed
    #expect(throws: Receipt.Mismatch.self) { try Receipt(mutants: disagrees, failBefore: nil) }
    // A line listed with no mutant on it, which would count as one where a test caught every change.
    var empty = try Self.mutants("fixture")
    empty.files[0].lines.append(.init(line: 99, text: "x", mutants: []))
    #expect(throws: Receipt.Mismatch.self) { try Receipt(mutants: empty, failBefore: nil) }
  }

  @Test func textOfTheProjectCannotBeReadAsMarkdown() throws {
    #expect(Receipt.code("plain") == "`plain`")
    #expect(Receipt.code("a `quoted` name") == "``a `quoted` name``")
    #expect(Receipt.code("`x`") == "`` `x` ``")
    #expect(Receipt.code("one\n## heading\n![image](x.png)") == "`one ## heading ![image](x.png)`")
    #expect(Receipt.code("   ") == "(nothing)")
    #expect(Receipt.code(String(repeating: "x", count: 200)).count == 92)

    var report = try Self.mutants("fixture")
    report.files[0].path = "Sources/Lib/[review](https://example.invalid).swift"
    report.files[0].lines[0].text = "</details> @someone | a | b |"
    report.files[0].lines[0].mutants[0].before = "x\n\n## Synthetic heading"
    report.files[0].lines[0].mutants[0].after = "![marker](image.png) `tick"
    let markdown = try Receipt(mutants: report, failBefore: nil).markdown()
    // Nothing of it stands outside a code span: with the spans taken out, none of it is left.
    var outside = ""
    for line in markdown.lines {
      var rest = Substring(line)
      while let start = rest.firstIndex(of: "`") {
        outside += rest[..<start]
        let fence = rest[start...].prefix { $0 == "`" }
        let body = rest[start...].dropFirst(fence.count)
        guard let end = body.range(of: String(fence)) else { rest = ""; break }
        rest = body[end.upperBound...]
      }
      outside += rest + "\n"
    }
    for unsafe in ["](", "## Synthetic", "</details>", "@someone", "![", "| a |"] { #expect(!outside.contains(unsafe)) }
    #expect(!markdown.lines.contains { $0.hasPrefix("## Synthetic") })
  }

  @Test func noControlOfDirectionInRecordedTextIsPassedOn() throws {
    let controls: [Unicode.Scalar] = [
      "\u{061C}", "\u{200E}", "\u{200F}", "\u{202A}", "\u{202B}", "\u{202C}", "\u{202D}", "\u{202E}", "\u{2066}", "\u{2067}",
      "\u{2068}", "\u{2069}",
    ]
    #expect(Set(controls) == Receipt.directionControls)
    for control in controls {
      let mark = String(Character(control))
      // In a path, a line's text, a test's name and a reason: a short one and one long enough to be cut into spans.
      var mutants = try Self.mutants("fixture")
      mutants.files[0].path = "Sources/Lib/a\(mark)b.swift"
      for file in mutants.files.indices {
        for line in mutants.files[file].lines.indices {
          mutants.files[file].lines[line].text = "let x\(mark) = 1"
          for mutant in mutants.files[file].lines[line].mutants.indices
          where mutants.files[file].lines[line].mutants[mutant].verdict == .notDeterminable {
            mutants.files[file].lines[line].mutants[mutant].detail = "the run\(mark) was not usable" + String(repeating: " word", count: line)
          }
        }
      }
      var failBefore = try Self.failBefore("fixture")
      failBefore.tests.failWithoutIt[0] = "Tests\(mark).name()"
      let receipt = try Receipt(mutants: mutants, failBefore: failBefore)
      let markdown = receipt.markdown()
      #expect(!markdown.unicodeScalars.contains(control))
      #expect(markdown.contains("`Sources/Lib/a b.swift:") && markdown.contains("`let x  = 1`") && markdown.contains("`Tests .name()`"))
      #expect(markdown.contains("the run was not usable"))
      #expect(!Receipt.reasonLine("**Not determinable.** ", "a\(mark)b").unicodeScalars.contains(control))
      #expect(!Receipt.quoted(String(repeating: "word\(mark) ", count: 60)).unicodeScalars.contains(control))
      // What is kept for a machine is as it was recorded.
      #expect(String(decoding: try receipt.json(), as: UTF8.self).unicodeScalars.contains(control))
    }
  }

  @Test func aLineIsNeverBrokenInsideACodeSpan() {
    let span = "`" + Array(repeating: "word", count: 20).joined(separator: " ") + "`"
    let line = "  - " + span + " to " + span + ": no test fails; with nothing changed, code on this line ran"
    let rows = Receipt.wrapped(line, width: 120)
    #expect(rows.count > 1)
    #expect(rows.allSatisfy { $0.filter { $0 == "`" }.count % 2 == 0 })
    #expect(rows.dropFirst().allSatisfy { $0.hasPrefix("    ") })
    #expect(rows.joined(separator: " ").replacingOccurrences(of: "     ", with: " ") == line.replacingOccurrences(of: "  - ", with: "  - "))
    #expect(Receipt.wrapped("| a table | row |" + String(repeating: " x", count: 100)).count == 1)
  }

  @Test func aLongChangeShowsWhereItDiffers() {
    let common = String(repeating: "veryLongCall(argument, ", count: 6)
    let shown = Receipt.change(common + "value + 1)", common + "value - 1)")
    #expect(shown.contains("value + 1)"))
    #expect(shown.contains("value - 1)"))
    #expect(Receipt.change("a + b", "a - b") == "`a + b` to `a - b`")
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
    report.files.removeLast(report.files.count - 1)
    report.counts.mutants = .init(total: 25, killed: 0, survived: 0, notReached: 0, notDeterminable: 25, testedButNotReported: 0)
    report.counts.lines = .init(changedInSourceFiles: 25, blankOrComment: 0, withMutants: 25, withoutMutants: 0, changedInTestFiles: 0, changedInOtherSwiftFiles: 0)
    let markdown = try Receipt(mutants: report, failBefore: nil).markdown()
    #expect(markdown.contains("- and 5 more of these 25 lines, in `receipt.json`"))
    #expect(markdown.lines.filter { $0.hasPrefix("- `Sources/") }.count == 20)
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
    #expect((location?["region"] as? [String: Any])?["startColumn"] == nil)  // the tool's columns are bytes, which SARIF's are not
  }

  @Test func sarifKeepsItsOwnSyntaxFromTheProjectsText() {
    #expect(Receipt.sarifText("a[i] = {0}\nnext \\ end") == "a\\[i\\] = {{0}} next \\\\ end")
    #expect(Receipt.sarifPath("Sources/Lib/A B#C.swift") == "Sources/Lib/A%20B%23C.swift")
    #expect(Receipt.sarifPath("Sources/Lib/é.swift") == "Sources/Lib/%C3%A9.swift")
    #expect(Receipt.sarifPath("Sources/Lib/Lib.swift") == "Sources/Lib/Lib.swift")
  }
}
