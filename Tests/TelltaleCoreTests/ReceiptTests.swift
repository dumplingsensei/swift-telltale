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
    // Read again it is the same but for the names of the files kept and the lines not counted, which are fail-before.json's
    // and mutants.json's to give.
    var read = try JSONDecoder().decode(Receipt.self, from: receipt.json())
    #expect(read.withoutTheChange?.testsKept == [] && receipt.withoutTheChange?.testsKept == ["Tests/LibTests/LibTests.swift"])
    read.withoutTheChange?.testsKept = ["Tests/LibTests/LibTests.swift"]
    read.withEachLineChanged?.inTestFiles = try #require(receipt.withEachLineChanged?.inTestFiles)
    #expect(read == receipt)
    #expect(!String(decoding: try receipt.json(), as: UTF8.self).contains("LibTests.swift"))
    #expect(try receipt.json() == Receipt(mutants: Self.mutants("885"), failBefore: Self.failBefore("885")).json())
    let markdown = receipt.markdown()
    #expect(markdown.contains("**Tests fail without the change.** With the change, 129 of 129 tests pass. Without it, of those 129 by name:"))
    #expect(markdown.contains("- 2 fail:\n  - `-[BitCollectionsTests.BitSetCountedTests test_isEqual]`\n  - `NewTests.Sums/totals()`\n"))
    #expect(markdown.contains("- 3 are in no report of the tests, which shows nothing either way"))
    #expect(!markdown.contains("cut short"))
  }

  @Test func aKeptFileThatIsNoTargetsIsNamed() throws {
    // Tests only: no file of no target is spoken of.
    let plain = try Receipt(mutants: nil, failBefore: Self.failBefore("885"))
    #expect(plain.withoutTheChange?.filesKeptOfNoTarget == [])
    #expect(
      plain.markdown().contains(
        "Files of the change undone for this: 1 of 2. That file was undone as a whole, so this is not of each line. The other is a test, and was kept."))
    #expect(plain.markdown().hasPrefix("# Receipt for "))
    // A file of no target is kept too, and the reader is told which and why.
    var report = try Self.failBefore("885")
    report.filesKept += ["Fixtures/expected.txt", "README.md", "Docs/a.md", "Docs/b.md"].map { .init(path: $0, why: "noTarget") }
    let receipt = try Receipt(mutants: nil, failBefore: report)
    #expect(receipt.withoutTheChange?.filesKept == 1)
    #expect(receipt.withoutTheChange?.filesKeptOfNoTarget == ["Docs/a.md", "Docs/b.md", "Fixtures/expected.txt", "README.md"])
    let markdown = receipt.markdown().replacingOccurrences(of: "\n", with: " ")
    #expect(
      markdown.contains(
        "Files of the change undone for this: 1 of 6. That file was undone as a whole, so this is not of each line. Kept: 1 of 6 as tests, and "
          + "4 of 6 as no target's:"))
    #expect(markdown.contains("`Docs/a.md` `Docs/b.md` and 2 more of these 4. A file that is no target's is not undone, since what it is for"))
    // Of a result that is not determinable too, where nothing is said of what was undone.
    var unknown = try Self.failBefore("tests-only")
    unknown.filesKept = [.init(path: "Fixtures/expected.txt", why: "noTarget")]
    let said = try Receipt(mutants: nil, failBefore: unknown).markdown().replacingOccurrences(of: "\n", with: " ")
    #expect(said.contains("1 of the files of the change is no target's: `Fixtures/expected.txt`. A file that is no target's is not undone"))
    #expect(!(try Receipt(mutants: nil, failBefore: Self.failBefore("tests-only")).markdown().contains("no target's")))
    // Many such files with long names take that paragraph to four lines, and no more, however many they are.
    for count in [100, 1000] {
      var many = try Self.failBefore("885")
      many.filesKept += (0..<count).map { .init(path: "Documentation/Guides/A long name of a file of no target, number \($0).md", why: "noTarget") }
      let paragraphs = try Receipt(mutants: nil, failBefore: many).markdown().components(separatedBy: "\n\n")
      #expect(try #require(paragraphs.first { $0.hasPrefix("Files of the change") }).components(separatedBy: "\n").count == 4)
      #expect(paragraphs.count == plain.markdown().components(separatedBy: "\n\n").count)
    }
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
    #expect(receipt.markdown().contains("**No small change to a changed line was judged.** `the build with the switches in it failed"))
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
    judgedNothing.reason = "the unchanged project does not build: " + Array(repeating: "error", count: 10).joined(separator: " ")
    #expect(judgedNothing.reason!.count == 97)
    let markdown = try Receipt(mutants: judgedNothing, failBefore: nil).markdown()
    #expect(markdown.split(separator: "\n").contains { $0 == "**No small change to a changed line was judged.** `\(judgedNothing.reason!)`" })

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
    // The sentence is all there is of that check, once and first, and no heading stands with nothing under it.
    #expect(
      markdown.replacingOccurrences(of: "\n", with: " ").hasPrefix(
        "# Receipt for `6dad01a6f`, against `40ea5405e`  No line was added or changed in a Swift file of a library, executable or macro target, so "
          + "there was no line to try a small change on, and this check says nothing of the change. Not counted: lines that were only "
          + "removed, files that are not Swift, and 4 changed lines in test files.  "))
    #expect(times("No line was added or changed", in: markdown) == 1 && !markdown.contains("## With a small change"))
    // One sentence, as the step's expectations have it: one full stop, at its end.
    #expect(Receipt.noSourceLine.filter { $0 == "." }.count == 1 && Receipt.noSourceLine.hasSuffix("."))
    #expect(!markdown.contains("0 of 0") && !markdown.contains("|"))
    #expect(markdown.contains("**Not determinable.** `the change touches no file but tests and manifests"))
    // The lines not counted are in mutants.json, and not in the receipt that a machine reads.
    var written = receipt
    written.withEachLineChanged?.inTestFiles = 0
    #expect(try JSONDecoder().decode(Receipt.self, from: receipt.json()) == written)
    #expect(receipt.githubAnnotations().isEmpty)

    // A check that judged nothing, of a change with no source line, says why first and then the same.
    mutants.status = .nothingJudged
    mutants.reason = "the unchanged project does not build or its tests do not pass (swift test ended with status 1)"
    let refused = try Receipt(mutants: mutants, failBefore: nil).markdown()
    #expect(refused.contains("**No small change to a changed line was judged.** `the unchanged project does not build"))
    #expect(refused.contains("No line was added or changed in a Swift file of a library, executable or macro target") && !refused.contains("|"))

    // With one line in a source file, the lines are divided, whatever the line is. With no small change listed for it
    // there is no table.
    mutants.status = .judged
    mutants.reason = nil
    mutants.counts.lines.changedInSourceFiles = 1
    mutants.counts.lines.blankOrComment = 1
    let counted = try Receipt(mutants: mutants, failBefore: nil).markdown()
    #expect(counted.contains("\n1 changed line is in Swift files of library, executable and macro targets: 1 of 1 is blank or starts with `//`;"))
    #expect(!counted.contains("No line was added or changed") && !counted.contains("|") && !counted.contains("None of"))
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

  /// The lengths of the runs of backticks in a text, counted as Markdown counts them, one Unicode scalar each.
  private func runs(_ text: String) -> [Int] {
    var (lengths, run) = ([Int](), 0)
    for scalar in text.unicodeScalars {
      if scalar == "`" { run += 1; continue }
      if run > 0 { lengths.append(run) }
      run = 0
    }
    return run > 0 ? lengths + [run] : lengths
  }

  @Test(arguments: [1, 7, 8, 9, 40, 1000]) func aLongRunOfBackticksIsShortenedSoThatItsFenceStaysShort(_ length: Int) throws {
    let run = String(repeating: "`", count: length)
    let shown = String(repeating: "`", count: min(length, 8)) + (length > 8 ? "…" : "")
    let fence = String(repeating: "`", count: min(length, 8) + 1)
    #expect(Receipt.code("a \(run) b") == "\(fence)a \(shown) b\(fence)")
    // At an end of the text too, with a combining mark behind it, and where the text is cut after it or in it.
    let words = Array(repeating: "word", count: 40).joined(separator: " ")
    for text in [run, run + " a", "a " + run, "a \(run)\u{301} b", "a \(run) \(words)", words.prefix(85) + run + words, run + "x" + run] {
      for limit in [20, 60, 90, 140] {
        let span = Receipt.code(text, atMost: limit)
        #expect(runs(span).max()! <= 9 && spansEnd(span) && runs(span).first == runs(span).last)
        // The span is one, whole: no run inside it is as long as its fence.
        #expect(runs(span).dropFirst().dropLast().allSatisfy { $0 < runs(span)[0] && $0 <= 8 })
      }
      // In a reason that is cut into several spans, a change, and a line that is broken between them.
      let reason = [words, text, words].joined(separator: " ")
      for line in [Receipt.quoted(reason), Receipt.reasonLine("**Not determinable.** ", reason), Receipt.change(text + "a", text + "b")] {
        #expect(runs(line).max()! <= 9 && spansEnd(line))
        #expect(Receipt.wrapped(line).allSatisfy(spansEnd))
      }
    }
    // What stands behind a long run is not lost to it.
    #expect(Receipt.quoted("a \(run) and its end").contains("and its end"))
    #expect(Receipt.change(run + "a", run + "b").contains("a") && Receipt.change(run + "a", run + "b").contains("b"))

    // Every kind of recorded text the receipt shows.
    var mutants = try Self.mutants("fixture")
    mutants.testArguments = ["--filter", run]
    for file in mutants.files.indices {
      mutants.files[file].path = "Sources/\(run).swift"
      for line in mutants.files[file].lines.indices {
        mutants.files[file].lines[line].text = "a \(run)"
        for mutant in mutants.files[file].lines[line].mutants.indices {
          mutants.files[file].lines[line].mutants[mutant].before = run + "a"
          mutants.files[file].lines[line].mutants[mutant].after = run + "b"
          mutants.files[file].lines[line].mutants[mutant].detail = "\(words) \(run) \(line)"
        }
      }
    }
    var failBefore = try Self.failBefore("fixture")
    failBefore.testArguments = mutants.testArguments
    failBefore.tests.failWithoutIt = [run]
    failBefore.filesKept = [("\(run)A.swift", "test"), ("\(run)B.swift", "manifest"), ("\(run)C.md", "noTarget")].map { .init(path: $0, why: $1) }
    for result in [FailBeforeReport.Result.testsNotice, .notDeterminable] {
      (failBefore.result, failBefore.reason) = (result, result == .notDeterminable ? "\(run) \(words)" : nil)
      let markdown = try Receipt(mutants: mutants, failBefore: failBefore).markdown()
      #expect(runs(markdown).max() == min(length, 8) + 1 && markdown.lines.allSatisfy(spansEnd))
    }
  }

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
    #expect(markdown.contains("**No small change to a changed line was judged.** `\(reason)`"))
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
        "\n\n**None of the 4 small changes listed gave an answer:** they are not determinable, on 3 of the 3 changed lines counted in Swift source files.\n\n"))
    // It is said once: below are the lines, and what is known of each change.
    #expect(markdown.contains("4 in all.\n\n**Not determinable on 3 of 3 lines:**"))
    #expect(!markdown.contains("4 of 4"))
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
    #expect(markdown.contains("4 in all.\n\n" + tables.joined(separator: "\n") + "\n\n**Not determinable on 2 of 3 lines"))
    #expect(markdown.lines.filter { $0.hasPrefix("|") } == tables.filter { !$0.isEmpty })
    #expect(!markdown.contains("None of"))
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
    #expect(unpointed.contains("**No small change to a changed line was judged.** `\(given)`"))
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
    // Files left to undo or to sort, with something undone, whatever the result. An empty list is none.
    for result in [FailBeforeReport.Result.testsNotice, .notDeterminable] {
      for list in [\FailBeforeReport.filesToUndo, \.filesNotSorted] {
        odd = try Self.failBefore("885")
        (odd.result, odd.reason) = (result, "no")
        #expect(try Receipt(mutants: nil, failBefore: odd).withoutTheChange?.filesUndone == 1)
        odd[keyPath: list] = []
        #expect(try Receipt(mutants: nil, failBefore: odd).withoutTheChange?.filesUndone == 1)
        odd[keyPath: list] = ["Sources/Lib/Other.swift"]
        #expect(throws: Receipt.Mismatch.self) { try Receipt(mutants: nil, failBefore: odd) }
        // Nor with nothing undone, but where the result is not determinable.
        (odd.filesPutBack, odd.filesRemoved) = ([], [])
        if result == .notDeterminable {
          #expect(try Receipt(mutants: nil, failBefore: odd).withoutTheChange?.filesUndone == 0)
        } else {
          #expect(throws: Receipt.Mismatch.self) { try Receipt(mutants: nil, failBefore: odd) }
        }
      }
    }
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

/// The receipt's words, each form whole, so that a sentence added, left out or moved is seen.
@Suite struct ReceiptFormsTests {
  typealias Mutant = MutantsReport.Mutant

  static let caught = mutant(.killed)
  static let survived = mutant(.survived)
  static let notReached = mutant(.notReached)
  static let timedOut = "its test run was stopped at the time limit of 20 s"

  static func mutant(_ verdict: Verdict, _ detail: String? = nil) -> Mutant {
    Mutant(
      column: 5, mutationOperator: "op", before: "<", after: "<=", verdict: verdict,
      reason: verdict == .notDeterminable ? .runNotUsable : nil, detail: detail, blockEntered: verdict != .notReached,
      ranInBaseline: verdict == .survived)
  }

  /// An output of the check that changes lines: the mutants of each line that has any, how many lines have none, and
  /// how many are in test files and in other Swift files, which are not counted among them.
  static func report(
    _ lines: [[Mutant]] = [], blank: Int = 0, other: Int = 0, inTests: Int = 0, elsewhere: Int = 0, judged: Bool = true,
    reason: String? = nil, built: Bool = true
  ) -> MutantsReport {
    var report = MutantsReport(status: judged ? .judged : .nothingJudged, commit: "c", mergeBase: "b", testArguments: [])
    report.reason = reason
    if built { report.baseline = .init(tests: 8, skipped: 0) }
    let all = lines.joined()
    func count(_ verdict: Verdict) -> Int { all.filter { $0.verdict == verdict }.count }
    report.counts.lines = .init(
      changedInSourceFiles: lines.count + blank + other, blankOrComment: blank, withMutants: lines.count, withoutMutants: other,
      changedInTestFiles: inTests, changedInOtherSwiftFiles: elsewhere)
    report.counts.mutants = .init(
      total: all.count, killed: count(.killed), survived: count(.survived), notReached: count(.notReached),
      notDeterminable: count(.notDeterminable))
    report.files = [
      .init(
        path: "Sources/Lib/Lib.swift", changedLines: lines.count + blank + other,
        lines: lines.enumerated().map { .init(line: $0.offset + 1, text: "a < b", mutants: $0.element) }, linesWithoutMutants: [])
    ]
    return report
  }

  static let noticing: FailBeforeReport = {
    var report = FailBeforeReport(result: .testsNotice, commit: "c", mergeBase: "b", testArguments: [])
    report.filesPutBack = ["Sources/Lib/Lib.swift", "Sources/Lib/Other.swift"]
    report.filesKept = [.init(path: "Tests/LibTests/LibTests.swift", why: "test"), .init(path: "Package.swift", why: "manifest")]
    report.tests = .init(withTheChange: 8, passedWithTheChange: 8, failWithoutIt: ["LibTests/half()"], notReportedWithoutIt: 0)
    return report
  }()

  static let noticed = """
    **Tests fail without the change.** With the change, 8 of 8 tests pass. Without it, of those 8 by name:

    - 1 fails:
      - `LibTests/half()`
    - 0 are in no report of the tests, which shows nothing either way

    Files of the change undone for this: 2 of 4. They were undone together, so this is of the change as a whole, and not of each file or line. The others
    were kept: the manifest `Package.swift`, and a test. A manifest is not undone, so what changed in it was not tried.
    """

  /// What ends what is said of the files of the check without the change where it gave no answer and small changes are listed.
  static let byNeither = " Lines only removed and files that are not Swift are not judged here, and not counted below."

  /// A whole receipt: what comes first, what fail-before says, and what is under the other check's heading, if it is there.
  static func whole(_ lead: String, _ failBefore: String, _ part: String?) -> String {
    "# Receipt for `c`, against `b`\n\n\(lead)\n\nNo test arguments were given.\n\n## Without the change\n\n\(failBefore)\n"
      + (part.map { "\n## With a small change on each changed line\n\n\($0)\n" } ?? "")
  }

  struct Form: Sendable, CustomTestStringConvertible {
    var testDescription: String
    /// Nil for a check that was not run.
    var report: MutantsReport?
    var lead: String
    var part: String?
    /// Whether some small change was judged. If none was, nothing of the check's part may read as if a test had passed.
    var judgedSome = false
  }

  static let tablesOfNoughtForUnnoticed = """
    | Of those 2 of 3 lines | Lines |
    |---|---|
    | a test caught every change listed for the line | 2 of 2 |
    | no test noticed some change on the line | 0 of 2 |
    | neither, and some change is not determinable | 0 of 2 |

    | Of the changes listed, 3 in all | Changes |
    |---|---|
    | a test caught it | 3 of 3 |
    | no test noticed it | 0 of 3 |
    | not determinable | 0 of 3 |
    """

  static let forms: [Form] = [
    Form(
      testDescription: "some unnoticed, and some not determinable",
      report: report([[survived, caught], [notReached, mutant(.notDeterminable, timedOut)], [mutant(.notDeterminable, timedOut)]], blank: 1, other: 2),
      lead: """
        **No test noticed 2 of the 5 small changes listed, on 2 of the 6 changed lines counted in Swift source files:**

        - `Sources/Lib/Lib.swift:1` `a < b`
          - `<` to `<=`: no test fails; with nothing changed, code on this line ran
        - `Sources/Lib/Lib.swift:2` `a < b`
          - `<` to `<=`: no test enters the block this is in
          - `<` to `<=`: not determinable: `its test run was stopped at the time limit of 20 s`

        A change no test noticed is not proof of a missing test. Some changes cannot alter what the code does. 2 of the 5 are not determinable.
        """,
      part: """
        6 changed lines are in Swift files of library, executable and macro targets: 1 of 6 is blank or starts with `//`; 2 of 6 are other lines with no small
        change listed, which says nothing about their tests; 3 of 6 have small changes listed, 5 in all.

        | Of those 3 of 6 lines | Lines |
        |---|---|
        | a test caught every change listed for the line | 0 of 3 |
        | no test noticed some change on the line | 2 of 3 |
        | neither, and some change is not determinable | 1 of 3 |

        | Of the changes listed, 5 in all | Changes |
        |---|---|
        | a test caught it | 1 of 5 |
        | no test noticed it | 2 of 5 |
        | not determinable | 2 of 5 |

        **Not determinable on 1 of 3 lines:**

        - `Sources/Lib/Lib.swift:3` `a < b`
          - `<` to `<=`: not determinable: `its test run was stopped at the time limit of 20 s`
        """, judgedSome: true),
    Form(
      testDescription: "each caught, and one line with none listed",
      report: report([[caught, caught], [caught]], other: 1),
      lead: "**A test caught 3 of the 3 small changes listed for 2 of the 3 changed lines counted in Swift source files.** Nothing is said of the other line.",
      part: """
        3 changed lines are in Swift files of library, executable and macro targets: 0 of 3 are blank or start with `//`; 1 of 3 is another line with no small
        change listed, which says nothing about its tests; 2 of 3 have small changes listed, 3 in all.

        \(tablesOfNoughtForUnnoticed)
        """, judgedSome: true),
    Form(
      testDescription: "some caught, one not determinable, and no other line",
      report: report([[caught], [mutant(.notDeterminable, timedOut)]]),
      lead: "**A test caught 1 of the 2 small changes listed for 2 of the 2 changed lines counted in Swift source files.** 1 of the 2 is not determinable.",
      part: """
        2 changed lines are in Swift files of library, executable and macro targets: 0 of 2 are blank or start with `//`; 0 of 2 are other lines with no small
        change listed; 2 of 2 have small changes listed, 2 in all.

        | Of those 2 of 2 lines | Lines |
        |---|---|
        | a test caught every change listed for the line | 1 of 2 |
        | no test noticed some change on the line | 0 of 2 |
        | neither, and some change is not determinable | 1 of 2 |

        | Of the changes listed, 2 in all | Changes |
        |---|---|
        | a test caught it | 1 of 2 |
        | no test noticed it | 0 of 2 |
        | not determinable | 1 of 2 |

        **Not determinable on 1 of 2 lines:**

        - `Sources/Lib/Lib.swift:2` `a < b`
          - `<` to `<=`: not determinable: `its test run was stopped at the time limit of 20 s`
        """, judgedSome: true),
    Form(
      testDescription: "listed, and none determinable",
      report: report([[mutant(.notDeterminable, timedOut)], [mutant(.notDeterminable, timedOut)]], other: 1),
      lead: "**None of the 2 small changes listed gave an answer:** they are not determinable, on 2 of the 3 changed lines counted in Swift source files.",
      part: """
        3 changed lines are in Swift files of library, executable and macro targets: 0 of 3 are blank or start with `//`; 1 of 3 is another line with no small
        change listed, which says nothing about its tests; 2 of 3 have small changes listed, 2 in all.

        **Not determinable on 2 of 2 lines, each change for one reason:** `its test run was stopped at the time limit of 20 s`

        - `Sources/Lib/Lib.swift:1` `a < b`
          - `<` to `<=`
        - `Sources/Lib/Lib.swift:2` `a < b`
          - `<` to `<=`
        """),
    Form(
      testDescription: "none listed for lines of code, after a build",
      report: report(blank: 1, other: 2),
      lead: """
        **No small change was listed on any of the 3 changed lines counted in Swift source files, so nothing is said here of whether a test would notice
        one.** Not counted: lines that were only removed, and files that are not Swift.
        """,
      part: """
        3 changed lines are in Swift files of library, executable and macro targets: 1 of 3 is blank or starts with `//`; 2 of 3 are other lines with no small
        change listed, which says nothing about their tests; 0 of 3 have a small change listed.
        """),
    Form(
      testDescription: "none listed for lines of code, with no build",
      report: report(blank: 1, other: 2, built: false),
      lead: """
        **No small change was listed on any of the 3 changed lines counted in Swift source files, so nothing is said here of whether a test would notice
        one.** Not counted: lines that were only removed, and files that are not Swift.
        """,
      part: """
        3 changed lines are in Swift files of library, executable and macro targets: 1 of 3 is blank or starts with `//`; 2 of 3 are other lines with no small
        change listed, which says nothing about their tests; 0 of 3 have a small change listed. Nothing was built for this check and no test was run.
        """),
    Form(
      testDescription: "none listed for comments alone, after a build",
      report: report(blank: 3),
      lead: """
        **Each of the 3 changed lines counted in Swift source files is blank or starts with `//`, so no small change was listed, and nothing is said here of
        whether a test would notice one.** Not counted: lines that were only removed, and files that are not Swift.
        """,
      part: """
        3 changed lines are in Swift files of library, executable and macro targets: 3 of 3 are blank or start with `//`; 0 of 3 are other lines with no small
        change listed; 0 of 3 have a small change listed.
        """),
    Form(
      testDescription: "none listed for comments alone, with no build",
      report: report(blank: 3, built: false),
      lead: """
        **Each of the 3 changed lines counted in Swift source files is blank or starts with `//`, so no small change was listed, and nothing is said here of
        whether a test would notice one.** Not counted: lines that were only removed, and files that are not Swift.
        """,
      part: """
        3 changed lines are in Swift files of library, executable and macro targets: 3 of 3 are blank or start with `//`; 0 of 3 are other lines with no small
        change listed; 0 of 3 have a small change listed. Nothing was built for this check and no test was run.
        """),
    Form(
      testDescription: "no line in a Swift source file",
      report: report(built: false),
      lead: """
        No line was added or changed in a Swift file of a library, executable or macro target, so there was no line to try a small change on, and this check
        says nothing of the change. Not counted: lines that were only removed, and files that are not Swift.
        """,
      part: nil),
    Form(
      testDescription: "nothing judged, and nothing listed",
      report: report(blank: 1, other: 2, judged: false, reason: "the list of the mutation tool could not be read", built: false),
      lead: """
        **No small change to a changed line was judged.** `the list of the mutation tool could not be read`

        Not counted: lines that were only removed, and files that are not Swift.
        """,
      part: """
        3 changed lines are in Swift files of library, executable and macro targets: 1 of 3 is blank or starts with `//`; 2 of 3 are other lines, for which no
        small change is given, since nothing was judged.
        """),
    Form(
      testDescription: "nothing judged, with changes listed",
      report: report(
        [[mutant(.notDeterminable, "the build failed"), mutant(.notDeterminable, "the build failed")], [mutant(.notDeterminable, "the build failed")]],
        other: 1, judged: false, reason: "the build failed"),
      lead: "**No small change to a changed line was judged.** `the build failed`",
      part: """
        3 changed lines are in Swift files of library, executable and macro targets: 0 of 3 are blank or start with `//`; 1 of 3 is another line with no small
        change listed, which says nothing about its tests; 2 of 3 have small changes listed, 3 in all.

        None of them gave an answer: 3 of 3 changes are not determinable, on 2 of 2 lines.

        **Not determinable on 2 of 2 lines, each change for the reason above:**

        - `Sources/Lib/Lib.swift:1` `a < b`
          - `<` to `<=`
          - `<` to `<=`
        - `Sources/Lib/Lib.swift:2` `a < b`
          - `<` to `<=`
        """),
    Form(
      testDescription: "nothing judged, with one change listed, for the reason above",
      report: report([[mutant(.notDeterminable, "the time was up")]], judged: false, reason: "the time was up"),
      lead: "**No small change to a changed line was judged.** `the time was up`",
      part: """
        1 changed line is in Swift files of library, executable and macro targets: 0 of 1 are blank or start with `//`; 0 of 1 are other lines with no small
        change listed; 1 of 1 has a small change listed.

        It gave no answer: 1 of 1 change is not determinable, on 1 of 1 line.

        **Not determinable on 1 of 1 line, for the reason above:**

        - `Sources/Lib/Lib.swift:1` `a < b`
          - `<` to `<=`
        """),
    Form(
      testDescription: "nothing judged, with one change listed, for a reason of its own",
      report: report([[mutant(.notDeterminable, "the build failed at its code")]], judged: false, reason: "the build failed"),
      lead: "**No small change to a changed line was judged.** `the build failed`",
      part: """
        1 changed line is in Swift files of library, executable and macro targets: 0 of 1 are blank or start with `//`; 0 of 1 are other lines with no small
        change listed; 1 of 1 has a small change listed.

        It gave no answer: 1 of 1 change is not determinable, on 1 of 1 line.

        **Not determinable on 1 of 1 line:**

        - `Sources/Lib/Lib.swift:1` `a < b`
          - `<` to `<=`: not determinable: `the build failed at its code`
        """),
    Form(
      testDescription: "nothing judged, and no line in a Swift source file",
      report: report(judged: false, reason: "the build failed", built: false),
      lead: """
        **No small change to a changed line was judged.** `the build failed`

        No line was added or changed in a Swift file of a library, executable or macro target, so there was no line to try a small change on, and this check
        says nothing of the change. Not counted: lines that were only removed, and files that are not Swift.
        """,
      part: nil),
    Form(
      testDescription: "one line of a comment, and lines that are not counted",
      report: report(blank: 1, inTests: 3, elsewhere: 2, built: false),
      lead: """
        **The 1 changed line counted in Swift source files is blank or starts with `//`, so no small change was listed, and nothing is said here of whether a
        test would notice one.** Not counted: lines that were only removed, files that are not Swift, 3 changed lines in test files, and 2 in other Swift
        files, such as a manifest, a plugin's file or one of no target.
        """,
      part: """
        1 changed line is in Swift files of library, executable and macro targets: 1 of 1 is blank or starts with `//`; 0 of 1 are other lines with no small
        change listed; 0 of 1 have a small change listed. Nothing was built for this check and no test was run.
        """),
    Form(
      testDescription: "no line that is counted, and lines that are not",
      report: report(elsewhere: 2, built: false),
      lead: """
        No line was added or changed in a Swift file of a library, executable or macro target, so there was no line to try a small change on, and this check
        says nothing of the change. Not counted: lines that were only removed, files that are not Swift, and 2 changed lines in other Swift files, such as a
        manifest, a plugin's file or one of no target.
        """,
      part: nil),
    Form(
      testDescription: "changes listed, and lines that are not counted",
      report: report([[caught]], inTests: 1, elsewhere: 1),
      lead: "**A test caught the 1 small change listed for the 1 changed line counted in Swift source files.**",
      part: """
        1 changed line is in Swift files of library, executable and macro targets: 0 of 1 are blank or start with `//`; 0 of 1 are other lines with no small
        change listed; 1 of 1 has a small change listed. Not counted: 1 line in test files, and 1 in other Swift files, such as a manifest, a plugin's file or
        one of no target.

        | Of those 1 of 1 lines | Lines |
        |---|---|
        | a test caught every change listed for the line | 1 of 1 |
        | no test noticed some change on the line | 0 of 1 |
        | neither, and some change is not determinable | 0 of 1 |

        | Of the changes listed, 1 in all | Changes |
        |---|---|
        | a test caught it | 1 of 1 |
        | no test noticed it | 0 of 1 |
        | not determinable | 0 of 1 |
        """, judgedSome: true),
    Form(
      testDescription: "nothing judged, nothing listed, and lines that are not counted",
      report: report(other: 2, inTests: 1, judged: false, reason: "the build failed"),
      lead: """
        **No small change to a changed line was judged.** `the build failed`

        Not counted: lines that were only removed, files that are not Swift, and 1 changed line in test files.
        """,
      part: """
        2 changed lines are in Swift files of library, executable and macro targets: 0 of 2 are blank or start with `//`; 2 of 2 are other lines, for which no
        small change is given, since nothing was judged.
        """),
    Form(
      testDescription: "nothing judged, one change listed, and lines that are not counted",
      report: report([[mutant(.notDeterminable, "the build failed")]], elsewhere: 1, judged: false, reason: "the build failed"),
      lead: "**No small change to a changed line was judged.** `the build failed`",
      part: """
        1 changed line is in Swift files of library, executable and macro targets: 0 of 1 are blank or start with `//`; 0 of 1 are other lines with no small
        change listed; 1 of 1 has a small change listed. Not counted: 1 line in other Swift files, such as a manifest, a plugin's file or one of no target.

        It gave no answer: 1 of 1 change is not determinable, on 1 of 1 line.

        **Not determinable on 1 of 1 line, for the reason above:**

        - `Sources/Lib/Lib.swift:1` `a < b`
          - `<` to `<=`
        """),
    Form(
      testDescription: "nothing judged, no line that is counted, and lines that are not",
      report: report(inTests: 2, judged: false, reason: "the build failed"),
      lead: """
        **No small change to a changed line was judged.** `the build failed`

        No line was added or changed in a Swift file of a library, executable or macro target, so there was no line to try a small change on, and this check
        says nothing of the change. Not counted: lines that were only removed, files that are not Swift, and 2 changed lines in test files.
        """,
      part: nil),
    Form(
      testDescription: "not run", report: nil,
      lead: "**Whether a test would notice a small change to a changed line was not looked at:** that check was not run.", part: "Not run."),
  ]

  @Test(arguments: forms) func eachFormIsTheseWordsAndNoOthers(_ form: Form) throws {
    #expect(try Receipt(mutants: form.report, failBefore: Self.noticing).markdown() == Self.whole(form.lead, Self.noticed, form.part))
    // A receipt needs the output of one check at least.
    if let report = form.report {
      let notRun = "Not run." + (report.counts.mutants.total > 0 ? Self.byNeither : "")
      #expect(try Receipt(mutants: report, failBefore: nil).markdown() == Self.whole(form.lead, notRun, form.part))
    }
  }

  /// A report whose file holds `muter:disable` on the lines given.
  private func report(_ report: MutantsReport, withMuterDisableOn lines: [Int], in path: String = "Sources/Lib/Lib.swift") -> MutantsReport {
    var report = report
    (report.files[0].muterDisable, report.files[0].path) = (lines, path)
    return report
  }

  /// The forms in which no small change could be missing from the list.
  static let nothingMissing = [
    "none listed for comments alone, after a build", "none listed for comments alone, with no build", "nothing judged, and nothing listed",
    "one line of a comment, and lines that are not counted", "nothing judged, nothing listed, and lines that are not counted",
  ]

  @Test(arguments: forms.filter { ($0.report?.counts.lines.changedInSourceFiles ?? 0) > 0 })
  func whereMuterDisableIsStandsAtTheEndOfEachForm(_ form: Form) throws {
    let said =
      Self.nothingMissing.contains(form.testDescription)
      ? """
        `muter:disable` is at `Sources/Lib/Lib.swift:3`. A comment that starts with it tells the mutation tool to list no small change for some of the code in
        its file.
        """
      : """
        **Small changes may be missing:** `muter:disable` is at `Sources/Lib/Lib.swift:3`. A comment that starts with it tells the mutation tool to list no
        small change for some of the code in its file.
        """
    let receipt = try Receipt(mutants: report(#require(form.report), withMuterDisableOn: [3]), failBefore: Self.noticing)
    #expect(receipt.markdown() == Self.whole(form.lead + "\n\n" + said, Self.noticed, form.part))
    // Nothing else in the receipt is another for it, and without such a line it has no such key.
    var without = receipt
    without.withEachLineChanged?.muterDisable = nil
    let plain = try Receipt(mutants: form.report, failBefore: Self.noticing)
    #expect(try receipt.withEachLineChanged?.muterDisable == [.init(path: "Sources/Lib/Lib.swift", line: 3)] && without.json() == plain.json())
    #expect(try !String(decoding: plain.json(), as: UTF8.self).contains("muterDisable") && receipt.sarif() == plain.sarif())
    let read = try JSONDecoder().decode(Receipt.self, from: receipt.json())
    #expect(read.withEachLineChanged?.muterDisable == receipt.withEachLineChanged?.muterDisable)
    // An empty list is none.
    #expect(try Receipt(mutants: report(#require(form.report), withMuterDisableOn: []), failBefore: Self.noticing) == plain)
  }

  @Test func ofManyPlacesOfMuterDisableThreeAreShown() throws {
    func said(_ report: MutantsReport) throws -> String {
      let markdown = try Receipt(mutants: report, failBefore: nil).markdown().replacingOccurrences(of: "\n", with: " ")
      let after = try #require(markdown.components(separatedBy: "**Small changes may be missing:** ").dropFirst().first)
      return try #require(after.components(separatedBy: " A comment that starts").first)
    }
    let one = Self.report([[Self.caught]], other: 1)
    #expect(try said(report(one, withMuterDisableOn: [3, 5, 90], in: "A.swift")) == "`muter:disable` is at `A.swift:3` `A.swift:5` `A.swift:90`.")
    #expect(
      try said(report(one, withMuterDisableOn: [3, 5, 90, 91], in: "A.swift"))
        == "`muter:disable` is at `A.swift:3` `A.swift:5` `A.swift:90` and 1 more of these 4.")
    // In the order of the files, and then of their lines, over all the files.
    var two = report(one, withMuterDisableOn: [7, 8], in: "A.swift")
    two.files.append(.init(path: "B.swift", changedLines: 0, lines: [], linesWithoutMutants: [], muterDisable: [1, 2, 3]))
    #expect(try said(two) == "`muter:disable` is at `A.swift:7` `A.swift:8` `B.swift:1` and 2 more of these 5.")
    let places = try #require(try Receipt(mutants: two, failBefore: nil).withEachLineChanged?.muterDisable)
    #expect(places.map(\.path) == ["A.swift", "A.swift", "B.swift", "B.swift", "B.swift"] && places.map(\.line) == [7, 8, 1, 2, 3])
  }

  @Test func ofAPlaceThatIsTooLongThePathAloneIsCut() throws {
    let long = "Sources/" + String(repeating: "x", count: 150) + "/Lib.swift"
    let cut = String(long.prefix(117)) + "…"
    // Two places in one file are told apart, by `muter:disable` and in both lists of small changes.
    let unknown = Self.mutant(.notDeterminable, "no")
    let listed = report(Self.report([[Self.survived], [Self.survived], [unknown], [unknown]]), withMuterDisableOn: [3, 5], in: long)
    let markdown = try Receipt(mutants: listed, failBefore: nil).markdown()
    #expect(markdown.replacingOccurrences(of: "\n", with: " ").contains("`muter:disable` is at `\(cut):3` `\(cut):5`. A comment"))
    #expect(listed.files[0].lines.count == 4)
    for line in listed.files[0].lines { #expect(markdown.contains("\n- `\(cut):\(line.line)`")) }

    // With as many characters as there may be nothing is cut, and with one more the path is.
    let whole = String(repeating: "x", count: 117)
    #expect(Receipt.place(whole, 42, atMost: 120) == "`\(whole):42`" && Receipt.place(whole, 42, atMost: 120) == Receipt.code(whole + ":42", atMost: 120))
    #expect(Receipt.place(whole + "x", 42, atMost: 120) == "`" + whole.dropLast() + "…:42`")

    // Backticks, which `code` shortens and fences, and characters of more than one scalar, of which none is split. What
    // is measured is what is shown: line ends and long runs of backticks can bring a path within the limit.
    #expect(Receipt.place(String(repeating: "a`", count: 80), 7, atMost: 120) == "``" + String(repeating: "a`", count: 58) + "a…:7``")
    #expect(
      Receipt.place(String(repeating: "`", count: 50) + String(repeating: "x", count: 150), 7, atMost: 120)
        == "````````` ````````…" + String(repeating: "x", count: 108) + "…:7 `````````")
    #expect(Receipt.place(String(repeating: "`", count: 150) + "\r\nx", 7, atMost: 120) == "````````` ````````… x:7 `````````")
    for character in ["e\u{301}", "\u{1F468}\u{200D}\u{1F469}\u{200D}\u{1F467}", "\u{1F1F8}\u{1F1EA}"] {
      #expect(Receipt.place(String(repeating: character, count: 150), 7, atMost: 120) == "`" + String(repeating: character, count: 117) + "…:7`")
    }
  }

  @Test func aLineOfMuterDisableThatIsNoLineIsRefused() throws {
    for wrong in [0, -1, .min] {
      #expect(throws: Receipt.Mismatch.self) {
        try Receipt(mutants: report(Self.report(other: 1), withMuterDisableOn: [3, wrong]), failBefore: nil)
      }
    }
  }

  @Test func aPathWithMuterDisableInItStaysInItsCodeSpan() throws {
    func lead(_ path: String) throws -> String {
      let markdown = try Receipt(mutants: report(Self.report(other: 1), withMuterDisableOn: [3], in: path), failBefore: nil).markdown()
      return try #require(markdown.components(separatedBy: "\n\nNo test arguments").first)
    }
    let odd = try lead("</b> @someone `x` ``\n\n## Heading [a](https://example.invalid) **bold** | end |")
    #expect(odd.contains("@someone") && odd.contains("| end |:3"))
    let left = outside(odd).replacingOccurrences(of: "\n", with: " ")
    for piece in ["</b>", "@someone", "](", "Heading", "**bold**", "| end", "span left open"] { #expect(!left.contains(piece)) }
    #expect(left.contains(" is at . A comment that starts with it") && odd.lines.dropFirst().allSatisfy { !$0.hasPrefix("#") })
    // A backtick with a mark that joins it is one to Markdown, and a control of direction is not passed on.
    #expect(try lead("a`\u{301}\u{202E}b.swift").contains(" is at ``a`\u{301} b.swift:3``. A comment"))
    // A long one is cut, and keeps its number.
    #expect(try lead(String(repeating: "x", count: 200)).contains("\n`" + String(repeating: "x", count: 117) + "…:3`. A "))
  }

  /// The whole texts above are what holds the words. This says of them what a reader of the texts is to look for.
  @Test(arguments: forms.filter { !$0.judgedSome }) func whereNothingWasJudgedNothingReadsAsIfATestHadPassed(_ form: Form) {
    let said = (form.lead + "\n" + (form.part ?? "")).replacingOccurrences(of: "\n", with: " ").lowercased()
    for word in ["caught", "covered", "noticed", "pass", "proven", "every change", "all tests", "no test fails"] {
      #expect(!said.contains(word), "\(form.testDescription): \(word)")
    }
    // The one thing said of a test besides is that it is not known, or what the changes listed were to show.
    #expect(!said.contains("|"))
  }

  @Test func aLineThatStartsWithTwoSlashesIsNotCalledAComment() throws {
    // It is counted by its text: inside a string of several lines it is text that a test can read. Here one does, and
    // fails without the change.
    for blank in [1, 3] {
      let markdown = try Receipt(mutants: Self.report(blank: blank, built: false), failBefore: Self.noticing).markdown()
      #expect(markdown.contains("starts with `//`, so no small change was listed, and nothing is said") && markdown.contains("**Tests fail"))
      #expect(!markdown.contains("comment"))
    }
  }

  @Test func thatNothingWasBuiltIsSaidUnderTheCheckItIsOfAlone() throws {
    // The other check ran the tests, and what is said of them stands between the lead and that sentence.
    let markdown = try Receipt(mutants: Self.report(blank: 1, other: 2, built: false), failBefore: Self.noticing).markdown()
      .replacingOccurrences(of: "\n", with: " ")
    let parts = markdown.components(separatedBy: "Nothing was built for this check and no test was run.")
    #expect(parts.count == 2 && !markdown.contains("Nothing was built for this and"))
    let before = try #require(parts.first)
    let ran = try #require(before.range(of: "With the change, 8 of 8 tests pass."))
    #expect(before[ran.upperBound...].contains("## With a small change on each changed line"))
  }

  @Test func aCountOfOneIsInTheSingular() throws {
    func summary(_ report: MutantsReport) throws -> [String] {
      try Receipt(mutants: report, failBefore: nil).markdown().replacingOccurrences(of: "\n\n", with: "\0")
        .replacingOccurrences(of: "\n", with: " ").split(separator: "\0").map(String.init)
    }
    let one = "1 changed line is in Swift files of library, executable and macro targets: 0 of 1 are blank or start with `//`; "
    let listed = one + "0 of 1 are other lines with no small change listed; 1 of 1 has a small change listed."

    let unnoticed = try summary(Self.report([[Self.survived]]))
    #expect(unnoticed[1] == "**No test noticed the 1 small change listed, on the 1 changed line counted in Swift source files:**" && unnoticed.contains(listed))
    #expect(
      try summary(Self.report([[Self.survived, Self.caught]]))[1]
        == "**No test noticed 1 of the 2 small changes listed, on the 1 changed line counted in Swift source files:**")
    let caught = try summary(Self.report([[Self.caught]]))
    #expect(caught[1] == "**A test caught the 1 small change listed for the 1 changed line counted in Swift source files.**" && caught.contains(listed))
    #expect(
      try summary(Self.report([[Self.caught]], other: 2))[1]
        == "**A test caught the 1 small change listed for 1 of the 3 changed lines counted in Swift source files.** Nothing is said of the other 2 lines.")
    let unknown = try summary(Self.report([[Self.mutant(.notDeterminable, Self.timedOut)]], other: 2))
    #expect(unknown[1] == "**The 1 small change listed gave no answer:** it is not determinable, on 1 of the 3 changed lines counted in Swift source files.")
    #expect(unknown.contains("**Not determinable on 1 of 1 line:**"))
    let refused = try summary(Self.report([[Self.mutant(.notDeterminable, "no")]], judged: false, reason: "no"))
    #expect(refused.contains("It gave no answer: 1 of 1 change is not determinable, on 1 of 1 line."))
    #expect(refused.contains("**Not determinable on 1 of 1 line, for the reason above:**"))
    let code = try summary(Self.report(other: 1))
    #expect(
      code[1] == "**No small change was listed on the 1 changed line counted in Swift source files, so nothing is said here of whether a test "
        + "would notice one.** Not counted: lines that were only removed, and files that are not Swift.")
    #expect(code.last == one + "1 of 1 is another line with no small change listed, which says nothing about its tests; 0 of 1 have a small change listed. ")
    let comment = try summary(Self.report(blank: 1))
    #expect(
      comment[1] == "**The 1 changed line counted in Swift source files is blank or starts with `//`, so no small change was listed, and "
        + "nothing is said here of whether a test would notice one.** Not counted: lines that were only removed, and files that are not Swift.")
    #expect(comment.last?.hasPrefix("1 changed line is in Swift files of library, executable and macro targets: 1 of 1 is blank or starts with `//`; ") == true)

    // What is not counted, where changes are listed: the paragraph starts with the changed lines, and these are called lines.
    #expect(try summary(Self.report([[Self.survived]], inTests: 1)).contains(listed + " Not counted: 1 line in test files."))
    #expect(try summary(Self.report([[Self.survived]], inTests: 33)).contains(listed + " Not counted: 33 lines in test files."))
    // Behind the lead it is the whole list, each number where it is not 0, and of changed lines, which nothing beside it says.
    #expect(
      try summary(Self.report(blank: 1, inTests: 1))[1].hasSuffix(
        "would notice one.** Not counted: lines that were only removed, files that are not Swift, and 1 changed line in test files."))
    let inOthers = "in other Swift files, such as a manifest, a plugin's file or one of no target."
    for (tests, others, said) in [
      (0, 0, "and files that are not Swift."), (3, 0, "files that are not Swift, and 3 changed lines in test files."),
      (0, 1, "files that are not Swift, and 1 changed line " + inOthers), (0, 2, "files that are not Swift, and 2 changed lines " + inOthers),
      (1, 1, "files that are not Swift, 1 changed line in test files, and 1 " + inOthers),
      (3, 2, "files that are not Swift, 3 changed lines in test files, and 2 " + inOthers),
    ] {
      // A line of a comment, one of code, no line that is counted, and nothing judged with lines and with none.
      for report in [
        Self.report(blank: 1, inTests: tests, elsewhere: others), Self.report(other: 1, inTests: tests, elsewhere: others),
        Self.report(inTests: tests, elsewhere: others), Self.report(other: 1, inTests: tests, elsewhere: others, judged: false, reason: "no"),
        Self.report(inTests: tests, elsewhere: others, judged: false, reason: "no"),
      ] {
        let markdown = try summary(report)
        let lead = try #require(markdown.firstIndex(of: "No test arguments were given."))
        #expect(markdown[lead - 1].hasSuffix("Not counted: lines that were only removed, " + said))
        #expect(markdown.joined(separator: " ").components(separatedBy: "Not counted").count == 2)
      }
    }
    // Nothing is said of it where the lines were not counted at all.
    var uncounted = Self.report(judged: false, reason: "the time was up", built: false)
    (uncounted.linesNotCounted, uncounted.files) = (true, [])
    #expect(!(try Receipt(mutants: uncounted, failBefore: nil).markdown().contains("ot counted")))

    var elsewhere = Self.report([[Self.caught, Self.caught]])
    elsewhere.counts.mutants.testedButNotReported = 1
    #expect(try summary(elsewhere).last == "1 of the 3 changes tried was on a line that did not change, and is not among the 2 of 3 counted here. ")
    elsewhere.counts.mutants.testedButNotReported = 3
    #expect(try summary(elsewhere).last == "3 of the 5 changes tried were on lines that did not change, and are not among the 2 of 5 counted here. ")
  }

  @Test func whatWasUndoneAndKeptIsSaidOfOneFileAndOfMoreAndOfNone() throws {
    func files(undone: Int, kept: Int, apart: Int = 0, _ edit: (inout FailBeforeReport) -> Void = { _ in }) throws -> String {
      var report = Self.noticing
      report.filesPutBack = (0..<undone).map { "Sources/Lib/\($0).swift" }
      report.filesKept = (0..<kept).map { .init(path: "Tests/\($0).swift", why: "test") } + (0..<apart).map { .init(path: "\($0).md", why: "noTarget") }
      edit(&report)
      let markdown = try Receipt(mutants: nil, failBefore: report).markdown().replacingOccurrences(of: "\n", with: " ")
      let start = try #require(markdown.range(of: "Files of the change"))
      return String(markdown[start.lowerBound...].components(separatedBy: "  ## ")[0])
    }
    let one = " That file was undone as a whole, so this is not of each line."
    let more = " They were undone together, so this is of the change as a whole, and not of each file or line."
    #expect(try files(undone: 1, kept: 0) == "Files of the change undone for this: 1 of 1." + one)
    #expect(try files(undone: 1, kept: 1) == "Files of the change undone for this: 1 of 2." + one + " The other is a test, and was kept.")
    #expect(try files(undone: 2, kept: 2) == "Files of the change undone for this: 2 of 4." + more + " The others are tests, and were kept.")
    // "They" are the files undone, and what was kept is counted of all the files, so that no word stands for both.
    #expect(
      try files(undone: 2, kept: 1, apart: 1).hasPrefix(
        "Files of the change undone for this: 2 of 4." + more + " Kept: 1 of 4 as tests, and 1 of 4 as no target's: `0.md`."))
    #expect(try files(undone: 1, kept: 0, apart: 1).contains(one + " Kept: 1 of 2 as no target's: `0.md`. A file that is no target's is not undone"))
    // A manifest is always named, and it is said that what changed in it was not tried.
    let notTried = " A manifest is not undone, so what changed in it was not tried."
    func kept(_ manifests: [String], tests: Int = 0, apart: Int = 0) throws -> String {
      let said = try files(undone: 1, kept: tests, apart: apart) { $0.filesKept += manifests.map { .init(path: $0, why: "manifest") } }
      #expect(said.contains(one))
      return String(said.components(separatedBy: one).last ?? "")
    }
    #expect(try kept(["Package.swift"]) == " The other was kept: the manifest `Package.swift`." + notTried)
    #expect(try kept(["Package.swift"], tests: 1) == " The others were kept: the manifest `Package.swift`, and a test." + notTried)
    #expect(try kept(["Package.swift"], tests: 2) == " The others were kept: the manifest `Package.swift`, and tests." + notTried)
    #expect(try kept(["Package.resolved", "Package.swift"]) == " The others were kept: the manifests `Package.resolved` `Package.swift`." + notTried)
    let seven = (1...7).map { "Package@swift-\($0).swift" }
    #expect(
      try kept(seven, tests: 3) == " The others were kept: the manifests " + seven.prefix(5).map { "`\($0)`" }.joined(separator: " ")
        + " and 2 more of these 7, and tests." + notTried)
    #expect(try kept([String(repeating: "x", count: 100)]).contains("the manifest `" + String(repeating: "x", count: 59) + "…`."))
    #expect(
      try kept(["Package.swift"], tests: 2, apart: 1).hasPrefix(
        " Kept: 2 of 5 as tests, 1 of 5 as manifests (`Package.swift`), and 1 of 5 as no target's: `0.md`. A file that is no target's"))
    #expect(try kept(["Package.swift"], apart: 1).hasPrefix(" Kept: 1 of 3 as manifests (`Package.swift`), and 1 of 3 as no target's: `0.md`."))
    // Only where a test fails is there something that is said of the change as a whole.
    for result in [FailBeforeReport.Result.noTestNotices, .doesNotBuildWithoutIt] {
      let said = try files(undone: 2, kept: 0) {
        $0.result = result
        $0.tests.failWithoutIt = []
        if result == .doesNotBuildWithoutIt { ($0.buildErrors, $0.tests.notReportedWithoutIt) = (["Lib.swift:1: wrong"], 8) }
      }
      #expect(said.trimmingCharacters(in: .whitespaces) == "Files of the change undone for this: 2 of 2.")
    }
  }

  @Test func whatWasKeptIsNamedWhereNothingCouldBeDetermined() throws {
    func said(manifests: [String] = [], tests: Int = 0, apart: Int = 0) throws -> [String] {
      var report = FailBeforeReport(result: .notDeterminable, reason: "no", commit: "c", mergeBase: "b", testArguments: [])
      report.filesKept =
        manifests.map { .init(path: $0, why: "manifest") } + (0..<tests).map { .init(path: "Tests/\($0).swift", why: "test") }
        + (0..<apart).map { .init(path: "\($0).md", why: "noTarget") }
      let markdown = try Receipt(mutants: nil, failBefore: report).markdown()
      let part = try #require(markdown.components(separatedBy: "## Without the change\n\n").last?.components(separatedBy: "\n\n## ").first)
      return part.components(separatedBy: "\n\n").map { $0.replacingOccurrences(of: "\n", with: " ") }
    }
    let first = "**Not determinable.** `no`"
    #expect(try said() == [first])
    #expect(try said(tests: 1) == [first, "Kept: the test file `Tests/0.swift`. What changed in it is not judged here."])
    #expect(try said(manifests: ["Package.swift"]) == [first, "Kept: the manifest `Package.swift`. What changed in it is not judged here."])
    #expect(
      try said(manifests: ["Package.swift"], tests: 5) == [
        first,
        "Kept: the manifest `Package.swift`, and the test files `Tests/0.swift` `Tests/1.swift` and 3 more of these 5. What changed "
          + "in them is not judged here.",
      ])
    #expect(
      try said(manifests: ["Package.resolved", "Package.swift"], tests: 1) == [
        first,
        "Kept: the manifests `Package.resolved` `Package.swift`, and the test file `Tests/0.swift`. What changed in them is not "
          + "judged here.",
      ])
    // Files that are no target's have a paragraph of their own, after it.
    let both = try said(tests: 2, apart: 1)
    #expect(both.count == 3 && both[1] == "Kept: the test files `Tests/0.swift` `Tests/1.swift`. What changed in them is not judged here.")
    #expect(both.last?.hasPrefix("1 of the files of the change is no target's: `0.md`. ") == true)
    #expect(try said(apart: 1).count == 2)
  }

  /// An output of fail-before that gave no answer, with what was to be undone, what was not sorted and what was kept.
  private func unanswered(
    _ toUndo: [String]? = nil, notSorted: [String]? = nil, manifests: [String] = [], tests: [String] = [], reason: String = "no"
  ) -> FailBeforeReport {
    var report = FailBeforeReport(result: .notDeterminable, reason: reason, commit: "c", mergeBase: "b", testArguments: [])
    (report.filesToUndo, report.filesNotSorted) = (toUndo, notSorted)
    report.filesKept = manifests.map { .init(path: $0, why: "manifest") } + tests.map { .init(path: $0, why: "test") }
    return report
  }

  /// The paragraphs of what is said without the change, each in one line.
  private func withoutTheChange(_ failBefore: FailBeforeReport?, _ mutants: MutantsReport? = nil) throws -> [String] {
    let markdown = try Receipt(mutants: mutants, failBefore: failBefore).markdown()
    let part = try #require(markdown.components(separatedBy: "## Without the change\n\n").last?.components(separatedBy: "\n\n## ").first)
    return part.components(separatedBy: "\n\n").map { $0.trimmingCharacters(in: .newlines).replacingOccurrences(of: "\n", with: " ") }
  }

  @Test func whatWasToBeUndoneIsNamedWhereTheCheckEndedBeforeThat() throws {
    let first = "**Not determinable.** `no`"
    let (before, it, them) = ("Not undone, as the check ended before that: ", " What changed in it is not judged here.", " What changed in them is not judged here.")
    #expect(try withoutTheChange(unanswered(["A.swift"])) == [first, before + "`A.swift`." + it])
    #expect(try withoutTheChange(unanswered(notSorted: ["A.swift"])) == [first, before + "`A.swift`." + it])
    #expect(try withoutTheChange(unanswered(["A.swift"], notSorted: ["B.swift"])) == [first, before + "`A.swift` `B.swift`." + them])
    // One paragraph with the files kept, and what is said last is of all of them.
    #expect(
      try withoutTheChange(unanswered(["A.swift"], manifests: ["Package.swift"])) == [
        first, before + "`A.swift`. Kept: the manifest `Package.swift`." + them,
      ])
    #expect(
      try withoutTheChange(unanswered(["A.swift"], manifests: ["Package.swift"], tests: ["T.swift", "U.swift", "V.swift"])) == [
        first,
        before + "`A.swift`. Kept: the manifest `Package.swift`, and the test files `T.swift` `U.swift` and 1 more of these 3." + them,
      ])
    // Those that are not Swift come first, each kind in the order of the two lists, and five are shown of all.
    #expect(
      try withoutTheChange(unanswered(["B.swift", "b.c"], notSorted: ["A.swift", "Parts", "a.swift.txt"]))[1]
        == before + "`b.c` `Parts` `a.swift.txt` `B.swift` `A.swift`." + them)
    #expect(
      try withoutTheChange(unanswered(["1.swift", "2.swift", "3.swift", "4.swift"], notSorted: ["5.swift", "6.swift", "z.h"]))[1]
        == before + "`z.h` `1.swift` `2.swift` `3.swift` `4.swift` and 2 more of these 7." + them)
    // A file of no target has its own paragraph behind it, and is not of those counted for "them".
    var apart = unanswered(["A.swift"])
    apart.filesKept = [.init(path: "0.md", why: "noTarget")]
    let three = try withoutTheChange(apart)
    #expect(three.count == 3 && three[1] == before + "`A.swift`." + it && three[2].hasPrefix("1 of the files of the change is no target's: `0.md`."))

    // An output of before the two lists, and one with nothing in them, have nothing of it.
    #expect(try withoutTheChange(unanswered()) == [first] && withoutTheChange(unanswered([], notSorted: [])) == [first])
    #expect(try withoutTheChange(unanswered(tests: ["T.swift"])) == [first, "Kept: the test file `T.swift`." + it])
    // Of comments alone the reason has said it.
    #expect(try withoutTheChange(unanswered(["A.swift"], reason: FailBeforeRun.commentsAlone)) == ["**Not determinable.** `\(FailBeforeRun.commentsAlone)`"])

    // The two lists are for the summary, and receipt.json is what it was without them.
    let receipt = try Receipt(mutants: nil, failBefore: unanswered(["A.swift"], notSorted: ["B.swift"]))
    #expect(try receipt.json() == Receipt(mutants: nil, failBefore: unanswered()).json())
    #expect(receipt.withoutTheChange?.filesToUndo == ["A.swift"] && receipt.withoutTheChange?.filesNotSorted == ["B.swift"])
  }

  @Test func aNameOfAFileThatWasToBeUndoneStaysInItsCodeSpan() throws {
    let name = "</b> @someone `x` ``\n\n## Heading [a](https://example.invalid) **b** | end |"
    for report in [unanswered([name]), unanswered(notSorted: [name])] {
      let markdown = try Receipt(mutants: nil, failBefore: report).markdown()
      #expect(markdown.contains("@someone") && !markdown.lines.contains { $0.hasPrefix("## Heading") })
      let left = outside(markdown).replacingOccurrences(of: "\n", with: " ")
      for piece in ["</b>", "@someone", "](", "Heading", "**b**", "| end", "span left open"] { #expect(!left.contains(piece)) }
      #expect(left.contains("Not undone, as the check ended before that: . What changed in it is not judged here."))
    }
    // A backtick with a mark that joins it is one to Markdown, and a control of direction is not passed on. A long one is cut.
    #expect(try withoutTheChange(unanswered(["a`\u{301}\u{202E}b.swift"]))[1].contains(" before that: ``a`\u{301} b.swift``. What"))
    #expect(
      try withoutTheChange(unanswered([String(repeating: "x", count: 100)]))[1].contains(" `" + String(repeating: "x", count: 59) + "…`. What"))
  }

  @Test func aNameWithNothingToShowIsSaidToBeOne() throws {
    let (names, said) = (["  ", "\n", "A.swift"], "(a name that cannot be shown)")
    let left = try withoutTheChange(unanswered(names, manifests: ["Package.swift", " "], tests: ["\r\n", "T.swift"]))
    // Those that are not Swift come first.
    #expect(
      left[1] == "Not undone, as the check ended before that: \(said) \(said) `A.swift`. Kept: the manifests `Package.swift` \(said), and the test files "
        + "\(said) `T.swift`. What changed in them is not judged here.")
    #expect(try withoutTheChange(unanswered(notSorted: names))[1].contains(" before that: \(said) \(said) `A.swift`. What"))
    var apart = unanswered()
    apart.filesKept = [.init(path: " ", why: "noTarget"), .init(path: "a.md", why: "noTarget")]
    #expect(try withoutTheChange(apart)[1].hasPrefix("2 of the files of the change are no target's: \(said) `a.md`. "))
    // A file of that name is in a code span, and other text is what it was.
    #expect(try withoutTheChange(unanswered(["(nothing)"]))[1].contains(" before that: `(nothing)`. What"))
    #expect(Receipt.code(" ") == "(nothing)")
  }

  @Test func whatNeitherCheckLookedAtIsSaidWhereSmallChangesAreListedAndTheOtherGaveNoAnswer() throws {
    let listed = [
      Self.report([[Self.caught]]), Self.report([[Self.survived]]), Self.report([[Self.mutant(.notDeterminable, "no")]]),
      Self.report([[Self.mutant(.notDeterminable, "no")]], judged: false, reason: "no"),
    ]
    let notListed = [
      nil, Self.report(blank: 1), Self.report(other: 1), Self.report(), Self.report(other: 1, judged: false, reason: "no"),
    ]
    var broken = Self.noticing
    (broken.result, broken.buildErrors) = (.doesNotBuildWithoutIt, ["Lib.swift:1: wrong"])
    (broken.tests.failWithoutIt, broken.tests.notReportedWithoutIt, broken.filesKept) = ([], 8, [.init(path: "T.swift", why: "test")])
    var quiet = Self.noticing
    (quiet.result, quiet.tests.failWithoutIt) = (.noTestNotices, [])
    let count = "Files of the change undone for this: 2 of 3."
    for report in listed {
      #expect(try withoutTheChange(nil, report) == ["Not run." + Self.byNeither])
      // It ends the paragraph on the files, also where none is left to undo, and is one of its own where there is none.
      let (first, it) = ("**Not determinable.** `no`", " What changed in it is not judged here.")
      #expect(
        try withoutTheChange(unanswered(["A.swift"]), report)
          == [first, "Not undone, as the check ended before that: `A.swift`." + it + Self.byNeither])
      #expect(try withoutTheChange(unanswered(tests: ["T.swift"]), report) == [first, "Kept: the test file `T.swift`." + it + Self.byNeither])
      #expect(try withoutTheChange(unanswered(), report) == [first, String(Self.byNeither.dropFirst())])
      // The files of no target have their own paragraph behind it.
      var apart = unanswered()
      apart.filesKept = [.init(path: "0.md", why: "noTarget")]
      let three = try withoutTheChange(apart, report)
      #expect(three.count == 3 && three[1] == String(Self.byNeither.dropFirst()) && three[2].hasPrefix("1 of the files of the change is no target's"))
      // Where the tests do not build it ends the paragraph of the count, whatever was kept.
      #expect(try withoutTheChange(broken, report).last == count + " The other is a test, and was kept." + Self.byNeither)
      var brokenApart = broken
      brokenApart.filesKept = apart.filesKept
      #expect(try withoutTheChange(brokenApart, report).last?.hasSuffix(" that part of the change was not tried." + Self.byNeither) == true)
    }
    for report in notListed {
      if report != nil { #expect(try withoutTheChange(nil, report) == ["Not run."]) }
      #expect(try withoutTheChange(unanswered(), report) == ["**Not determinable.** `no`"])
      #expect(try withoutTheChange(unanswered(["A.swift"]), report).last?.hasSuffix("`A.swift`. What changed in it is not judged here.") == true)
      #expect(try withoutTheChange(broken, report).last == count + " The other is a test, and was kept.")
    }
    // Nothing of it where the check gave an answer, or where it is the other that was not run.
    for report in listed + notListed {
      for answer in [Self.noticing, quiet] {
        #expect(try !Receipt(mutants: report, failBefore: answer).markdown().contains("Lines only removed"))
      }
    }
  }

  @Test func aFileOfCAndARemovedLineBesideCaughtChangesDoNotGoUnsaid() throws {
    // A submodule stops fail-before behind a file of C. In `Other.swift` a line was only removed.
    let stopped = unanswered(
      ["Sources/CLib/half.c"], notSorted: ["Sources/Parts", "Sources/Lib/Lib.swift", "Sources/Lib/Other.swift"], manifests: ["Package.swift"],
      reason: "the change touches a submodule, Sources/Parts, which is not supported")
    #expect(
      try Receipt(mutants: Self.report([[Self.caught, Self.caught], [Self.caught]], other: 1), failBefore: stopped).markdown().contains(
        """
        **A test caught 3 of the 3 small changes listed for 2 of the 3 changed lines counted in Swift source files.** Nothing is said of the other line.

        No test arguments were given.

        ## Without the change

        **Not determinable.** `the change touches a submodule, Sources/Parts, which is not supported`

        Not undone, as the check ended before that: `Sources/CLib/half.c` `Sources/Parts` `Sources/Lib/Lib.swift` `Sources/Lib/Other.swift`. Kept: the
        manifest `Package.swift`. What changed in them is not judged here. Lines only removed and files that are not Swift are not judged here, and not
        counted below.

        ## With a small change on each changed line
        """))
  }

  @Test func aChangeOfAManifestATestAndOneCommentNamesWhatWasNotTried() throws {
    var failBefore = FailBeforeReport(
      result: .notDeterminable, reason: FailBeforeRun.commentsAlone, commit: "c", mergeBase: "b", testArguments: [])
    failBefore.filesToUndo = ["Sources/Lib/Lib.swift"]
    failBefore.filesKept = [.init(path: "Package.swift", why: "manifest"), .init(path: "Tests/LibTests/LibTests.swift", why: "test")]
    #expect(
      try Receipt(mutants: Self.report(blank: 1, built: false), failBefore: failBefore).markdown() == """
        # Receipt for `c`, against `b`

        **The 1 changed line counted in Swift source files is blank or starts with `//`, so no small change was listed, and nothing is said here of whether a
        test would notice one.** Not counted: lines that were only removed, and files that are not Swift.

        No test arguments were given.

        ## Without the change

        **Not determinable.** `the change alters the files to undo in blank and comment lines alone, so nothing was built and no test was run`

        Kept: the manifest `Package.swift`, and the test file `Tests/LibTests/LibTests.swift`. What changed in them is not judged here.

        ## With a small change on each changed line

        1 changed line is in Swift files of library, executable and macro targets: 1 of 1 is blank or starts with `//`; 0 of 1 are other lines with no small
        change listed; 0 of 1 have a small change listed. Nothing was built for this check and no test was run.

        """)
  }

  @Test func aChangeOfACTargetBesideACommentDoesNotCountTheCAsAChangedLine() throws {
    var failBefore = Self.noticing
    (failBefore.filesPutBack, failBefore.filesKept) = (["Sources/CLib/half.c", "Sources/Lib/Lib.swift"], [])
    (failBefore.result, failBefore.tests.failWithoutIt) = (.noTestNotices, [])
    #expect(
      try Receipt(mutants: Self.report(blank: 1, built: false), failBefore: failBefore).markdown() == """
        # Receipt for `c`, against `b`

        **The 1 changed line counted in Swift source files is blank or starts with `//`, so no small change was listed, and nothing is said here of whether a
        test would notice one.** Not counted: lines that were only removed, and files that are not Swift.

        No test arguments were given.

        ## Without the change

        **No test fails without the change.** With the change, 8 of 8 tests pass. Without it, every one of them is reported again and none failed.

        Files of the change undone for this: 2 of 2.

        ## With a small change on each changed line

        1 changed line is in Swift files of library, executable and macro targets: 1 of 1 is blank or starts with `//`; 0 of 1 are other lines with no small
        change listed; 0 of 1 have a small change listed. Nothing was built for this check and no test was run.

        """)
  }

  @Test func anOutputThatContradictsItselfIsRefused() throws {
    func isRefused(_ report: MutantsReport) -> Bool {
      do {
        _ = try Receipt(mutants: report, failBefore: nil)
        return false
      } catch { return error is Receipt.Mismatch }
    }
    // A small change listed, or tried on another line, and nothing built.
    #expect(isRefused(Self.report([[Self.survived]], built: false)) && !isRefused(Self.report([[Self.survived]])))
    #expect(isRefused(Self.report([[Self.mutant(.notDeterminable, "no")]], built: false)))
    var elsewhere = Self.report(other: 1, built: false)
    #expect(!isRefused(elsewhere))
    elsewhere.counts.mutants.testedButNotReported = 1
    #expect(isRefused(elsewhere))
    // A result for a small change, and nothing judged.
    for result in [Self.caught, Self.survived, Self.notReached] {
      #expect(isRefused(Self.report([[Self.mutant(.notDeterminable, "no"), result]], judged: false, reason: "no")))
    }
    // A small change tried on another line, and nothing judged.
    for lines in [[], [[Self.mutant(.notDeterminable, "no")]]] {
      var tried = Self.report(lines, other: 1, judged: false, reason: "no")
      #expect(!isRefused(tried))
      tried.counts.mutants.testedButNotReported = 1
      #expect(isRefused(tried))
    }
    // Lines that are not counted, and no number of lines.
    #expect(!isRefused(Self.report(inTests: 1, elsewhere: 1)) && isRefused(Self.report(inTests: -1)) && isRefused(Self.report(elsewhere: -1)))
    // With changes listed and none judged there may be no build: the list was made, and what followed failed.
    #expect(!isRefused(Self.report([[Self.mutant(.notDeterminable, "no")]], judged: false, reason: "no", built: false)))
    // Lines said not to be counted, and a result, a line, a change or a file.
    var uncounted = Self.report(judged: false, reason: "the time was up", built: false)
    (uncounted.linesNotCounted, uncounted.files) = (true, [])
    #expect(!isRefused(uncounted))
    let edits: [(inout MutantsReport) -> Void] = [
      { $0.status = .judged },
      { $0.counts.lines.changedInTestFiles = 1 },
      { ($0.counts.lines.changedInSourceFiles, $0.counts.lines.blankOrComment) = (1, 1) },
      { $0.counts.mutants.testedButNotReported = 1 },
      { $0.files = [.init(path: "A.swift", changedLines: 1, lines: [], linesWithoutMutants: [])] },
    ]
    for edit in edits {
      var wrong = uncounted
      edit(&wrong)
      #expect(isRefused(wrong))
    }
  }

  /// The list that comes first, as it is written.
  private func firstList(_ markdown: String) throws -> String {
    let after = try #require(markdown.components(separatedBy: ":**\n\n").dropFirst().first)
    return try #require(after.components(separatedBy: "\n\nA change no test noticed").first) + "\n"
  }

  /// On which byte the part that follows the first list begins.
  private func next(_ markdown: String) throws -> Int {
    let at = try #require(markdown.range(of: "\n## Without the change\n"))
    return markdown[..<at.lowerBound].utf8.count
  }

  @Test func ofManyChangesOnOneLineFiveAreShownAndThoseNoTestNoticedFirst() throws {
    // Five are all shown, in the order they have.
    let unknown = Self.mutant(.notDeterminable, Self.timedOut)
    let five = try firstList(Receipt(mutants: Self.report([[unknown, Self.survived, unknown, Self.notReached, unknown]]), failBefore: nil).markdown())
    #expect(five.lines.filter { $0.contains("`<` to `<=`: ") }.map { $0.contains("not determinable") } == [true, false, true, false, true])
    #expect(!five.contains("more of these"))
    // Of eight, those no test noticed come first, and the rest is counted.
    let eight = [unknown, unknown, Self.survived, unknown, unknown, Self.notReached, unknown, unknown]
    #expect(
      try firstList(Receipt(mutants: Self.report([eight]), failBefore: nil).markdown()) == """
        - `Sources/Lib/Lib.swift:1` `a < b`
          - `<` to `<=`: no test fails; with nothing changed, code on this line ran
          - `<` to `<=`: no test enters the block this is in
          - `<` to `<=`: not determinable: `its test run was stopped at the time limit of 20 s`
          - `<` to `<=`: not determinable: `its test run was stopped at the time limit of 20 s`
          - `<` to `<=`: not determinable: `its test run was stopped at the time limit of 20 s`
          - and 3 more of these 8 on this line, in `receipt.json`

        """)
    // They are counted over all the items of a line, those of calls that start further up too.
    var further = Self.report([[], Array(repeating: Self.survived, count: 7)])
    further.files[0].lines.removeFirst()
    (further.counts.lines.changedInSourceFiles, further.counts.lines.withMutants) = (1, 1)
    for index in 3..<7 { further.files[0].lines[0].mutants[index].startsOn = .init(line: 1, text: "each {") }
    let items = try firstList(Receipt(mutants: further, failBefore: nil).markdown())
    #expect(items.lines.filter { $0.contains("`<` to `<=`: ") }.count == 5 && items.lines.filter { $0.contains(", lines 1 to 2: ") }.count == 2)
    #expect(items.hasSuffix("  - and 2 more of these 7 on this line, in `receipt.json`\n"))
    // The list of lines that are not determinable is held to the same.
    let below = try Receipt(mutants: Self.report([[Self.caught], Array(repeating: unknown, count: 9)]), failBefore: nil).markdown()
    #expect(below.hasSuffix("  - `<` to `<=`\n  - and 4 more of these 9 on this line, in `receipt.json`\n"))

    let many = try Receipt(mutants: Self.report([Array(repeating: Self.survived, count: 7000)]), failBefore: Self.noticing).markdown()
    #expect(many.contains("\n  - and 6995 more of these 7000 on this line, in `receipt.json`\n"))
    #expect(try next(many) < 40_000)
  }

  @Test func theFirstListLeavesRoomForWhatFollowsItAndCountsWhatItLeavesOut() throws {
    // Texts of characters of several bytes, each with combining marks, on as many lines and changes as a list shows.
    let long = String(repeating: "\u{1F680}\u{301}\u{302} 語\u{301}", count: 60)
    func report(_ lines: Int, _ text: String) -> MutantsReport {
      var report = Self.report(Array(repeating: Array(repeating: Self.survived, count: 5), count: lines))
      for line in 0..<lines {
        report.files[0].lines[line].text = text
        for index in 0..<5 {
          (report.files[0].lines[line].mutants[index].before, report.files[0].lines[line].mutants[index].after) = (text, "\(index)" + text)
        }
      }
      return report
    }
    let twenty = try Receipt(mutants: report(20, long), failBefore: Self.noticing).markdown()
    let list = try firstList(twenty)
    let shown = list.lines.filter { $0.hasPrefix("- `Sources/") }.count
    #expect(shown > 0 && shown < 20 && list.utf8.count <= Receipt.leadBytes)
    #expect(list.hasSuffix("\n- and \(20 - shown) more of these 20 lines, in `receipt.json`\n"))
    // No line in part: each has its five changes. And one line more would not have fitted.
    #expect(list.lines.filter { $0.hasPrefix("  - ") }.count == shown * 5)
    let ofOne = try firstList(Receipt(mutants: report(1, long), failBefore: nil).markdown()).utf8.count
    #expect(list.utf8.count + ofOne + 2 > Receipt.leadBytes)
    #expect(try next(twenty) < 40_000)

    // Not even the first fits: one character can have any number of marks.
    let marks = "a" + String(repeating: "\u{301}", count: 20_000)
    for (count, said) in [(1, "- the 1 line is in `receipt.json`\n"), (4, "- the 4 lines are in `receipt.json`\n")] {
      let none = try Receipt(mutants: report(count, marks), failBefore: Self.noticing).markdown()
      #expect(try firstList(none) == said && next(none) < 40_000)
    }

    // A small list is as it was, line by line, and one of more than twenty says how many more there are.
    let small = try firstList(Receipt(mutants: Self.report(Array(repeating: [Self.survived], count: 21)), failBefore: nil).markdown())
    #expect(
      small == (1...20).map { "- `Sources/Lib/Lib.swift:\($0)` `a < b`\n  - `<` to `<=`: no test fails; with nothing changed, code on this line ran\n" }
        .joined() + "- and 1 more of these 21 lines, in `receipt.json`\n")
  }

  @Test func oneTestIsInTheSingular() throws {
    var report = Self.noticing
    report.tests = .init(withTheChange: 1, passedWithTheChange: 1, failWithoutIt: ["a"], notReportedWithoutIt: 0)
    #expect(try Receipt(mutants: nil, failBefore: report).markdown().contains("With the change, 1 of 1 test passes. Without it, of that 1 by name:"))
    (report.result, report.tests.failWithoutIt) = (.noTestNotices, [])
    #expect(
      try Receipt(mutants: nil, failBefore: report).markdown().contains(
        "With the change, 1 of 1 test passes. Without it, it is reported again and did not fail."))
  }

  /// What of a Markdown line is outside its code spans.
  private func outside(_ markdown: String) -> String {
    var out = ""
    for line in markdown.lines {
      var rest = Substring(line)
      while let start = rest.firstIndex(of: "`") {
        out += rest[..<start]
        let fence = rest[start...].prefix { $0 == "`" }
        let body = rest[start...].dropFirst(fence.count)
        guard let end = body.range(of: String(fence)) else { return out + "a span left open: " + body }
        rest = body[end.upperBound...]
      }
      out += rest + "\n"
    }
    return out
  }

  @Test func textThatIsNotTheReceiptsOwnIsInCodeSpansInTheLead() throws {
    let text = "</b> @someone `x` [a](https://example.invalid)\n## Heading **bold** " + String(repeating: "word ", count: 40) + "| end |"
    // A reason for nothing judged, long enough to be cut and put on several lines.
    let refused = try Receipt(mutants: Self.report(other: 1, judged: false, reason: text), failBefore: nil).markdown()
    // A path, a line, a change and a reason of a line no test noticed.
    var report = Self.report([[Self.survived, Self.mutant(.notDeterminable, text)]])
    report.files[0].path = text
    report.files[0].lines[0].text = text
    (report.files[0].lines[0].mutants[0].before, report.files[0].lines[0].mutants[0].after) = (text, text + "!")
    let unnoticed = try Receipt(mutants: report, failBefore: nil).markdown()
    for markdown in [refused, unnoticed] {
      let lead = try #require(markdown.components(separatedBy: "\n\nNo test arguments").first)
      #expect(lead.contains("@someone") && lead.lines.count > 3)
      let left = outside(lead)
      for piece in ["</b>", "@someone", "](", "## Heading", "**bold**", "word", "| end", "span left open"] { #expect(!left.contains(piece)) }
      #expect(lead.lines.dropFirst().allSatisfy { !$0.hasPrefix("#") })
    }
  }
}
