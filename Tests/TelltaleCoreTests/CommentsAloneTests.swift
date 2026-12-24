import Foundation
import Testing

@testable import TelltaleCore

/// The rule on two versions of one file, by their bytes.
@Suite struct CommentsAloneTests {
  static func holds(_ before: String, _ after: String) -> Bool {
    CommentsAlone.holds(before: Array(before.utf8), after: Array(after.utf8))
  }
  static let code = "public func twice(_ value: Int) -> Int {\n  value * 2\n}\n"

  @Test func aChangeOfCommentsOrBlankLinesAloneIsOne() {
    let code = Self.code
    #expect(Self.holds(code, "// Twice its argument.\n" + code))
    #expect(Self.holds("// Twice its argument.\n" + code, code))
    #expect(Self.holds("/// Twice.\n" + code, "/// Twice its argument.\n///\n" + code))
    // Blank lines alone, with white space in them or not, and a comment behind spaces and tabs.
    #expect(Self.holds(code, code.replacingOccurrences(of: "{\n", with: "{\n\n  \t\n")))
    #expect(Self.holds(code, code.replacingOccurrences(of: "{\n", with: "{\n \t // The sum.\n")))
    // A comment moved past code: the lines of code are the same, in the same order.
    #expect(Self.holds("// Twice.\n" + code, code + "// Twice.\n"))
    // A comment that ends the file with no line end, and a file of comments that was emptied.
    #expect(Self.holds(code, code + "// The end."))
    #expect(Self.holds(code, code + "  "))
    #expect(Self.holds("// Nothing yet.\n\n", ""))
    // Code in a comment is a comment.
    #expect(Self.holds("// let a = 1\n" + code, "// let a = 2\n" + code))
    // Two versions that are the same: no line of them differs.
    #expect(Self.holds(code, code))
    #expect(Self.holds("", ""))
  }

  @Test func aChangeOfCodeIsNone() {
    let code = Self.code
    #expect(!Self.holds(code, code.replacingOccurrences(of: "* 2", with: "* 3")))
    // A comment added where code was taken away: only the side that was taken away shows it.
    #expect(!Self.holds(code + "let left = 1\n", code + "// let left = 1\n"))
    #expect(!Self.holds(code + "// let left = 1\n", code + "let left = 1\n"))
    // Code taken away with nothing in its place, and a file of code that was emptied.
    #expect(!Self.holds(code + "let left = 1\n", code))
    #expect(!Self.holds(code, ""))
    // Two lines of code that changed places, and a line that is there once more.
    #expect(!Self.holds("a()\nb()\n", "b()\na()\n"))
    #expect(!Self.holds("a()\n", "a()\na()\n"))
    // A comment behind code is on a line of code, and so is white space at its end or start.
    #expect(!Self.holds("a()\n", "a() // Once.\n"))
    #expect(!Self.holds("a()\n", "a() \n"))
    #expect(!Self.holds("a()\n", "  a()\n"))
    // One slash begins no comment, and a line that begins with a character that is not seen is not blank.
    #expect(!Self.holds("a()\n", "a()\n/ b\n"))
    #expect(!Self.holds("a()\n", "a()\n\u{000C}\n"))
    #expect(!Self.holds("a()\n", "a()\n\u{00A0}\n"))
    // The end of the last line of code is a part of it, as git shows it.
    #expect(!Self.holds("a()", "a()\n"))
    #expect(!Self.holds("a()", "a()\n// Once.\n"))
  }

  @Test func aCarriageReturnBeforeALineFeedEndsALine() {
    let code = Self.code.replacingOccurrences(of: "\n", with: "\r\n")
    #expect(Self.holds(code, "// Twice.\r\n" + code))
    #expect(Self.holds(code, code.replacingOccurrences(of: "{\r\n", with: "{\r\n\r\n  \r\n")))
    #expect(!Self.holds(code, code.replacingOccurrences(of: "* 2", with: "* 3")))
    // Comments and blank lines may change their line ends, and lines of code may not.
    #expect(Self.holds("// One.\n\n" + code, "// One.\r\n\r\n" + code))
    #expect(!Self.holds(Self.code, code))
  }

  @Test func aCarriageReturnByItselfIsAMark() {
    // To the compiler the first ends the comment, and what follows it on what is one line here is code.
    let hidden = Self.code + "// One.\rlet hidden = 1\n"
    #expect(!Self.holds(Self.code, hidden))
    #expect(!Self.holds(hidden, Self.code))
    #expect(!Self.holds(hidden, hidden + "// Two.\n"))
    #expect(!Self.holds(Self.code, Self.code + "// One.\r"))
    #expect(!Self.holds(Self.code, Self.code + "\r\r\n"))
  }

  @Test(arguments: [
    "let text = \"\"\"\n// Not a comment.\n\"\"\"\n", "/* One.\nTwo. */\n", "let pattern = #/\n// Not one.\n/#\n", "#line 5\n",
    "let at = #line\n", "let at = #column\n", "#sourceLocation(file: \"a.swift\", line: 5)\n", "let at = #_sourceLocation\n",
  ])
  func aMarkOnEitherSideIsEnough(_ marked: String) {
    // On both sides, with a comment as all that differs.
    #expect(!Self.holds(marked, "// One.\n" + marked))
    #expect(!Self.holds("// One.\n" + marked, marked))
    // On one side alone, in a comment, so that no line of code differs and the mark is all there is against it.
    let commented = marked.split(separator: "\n").map { "// \($0)\n" }.joined()
    #expect(!Self.holds(Self.code, commented + Self.code))
    #expect(!Self.holds(commented + Self.code, Self.code))
  }

  @Test func whatOnlyLooksLikeAMarkIsNone() {
    // Two quotation marks, a hash by itself, a slash and a star apart, and other words behind a hash.
    let code = "let empty = \"\"\nlet file = #fileID\n#if DEBUG\n#endif\nlet share = 1 / 2 * 3\n"
    #expect(Self.holds(code, "// One.\n" + code))
  }
}

/// What the two checks take for a change of comments alone, each apart, in repositories of two commits.
@Suite struct ChangesOfCommentsAloneTests {
  private static let folder = FileManager.default.temporaryDirectory.resolvingSymlinksInPath()

  /// A package with a library, whose folder has a resource of each kind, and a test target.
  private static func layout(at folder: URL, extraSources: String = "") throws -> PackageLayout {
    try PackageLayout(
      describeJSON: Data(
        """
        {"path":"\(folder.path)","targets":[
        {"name":"Lib","type":"library","path":"Sources/Lib","sources":["Lib.swift"\(extraSources)],
         "resources":[{"path":"\(folder.path)/Sources/Lib/words.txt","rule":{"copy":{}}},
          {"path":"\(folder.path)/Sources/Lib/Template.swift","rule":{"copy":{}}},
          {"path":"\(folder.path)/Sources/Lib/Samples","rule":{"copy":{}}}]},
        {"name":"LibTests","type":"test","path":"Tests/LibTests","sources":["LibTests.swift"],"target_dependencies":["Lib"]}]}
        """.utf8))
  }

  /// What each check says of the change from the files of `base` to those of `change`, which is written over
  /// them. A file that is nil in `change` is removed.
  private static func judged(
    _ base: [String: String], _ change: [String: String?], extraSources: String = "",
    between: (Git, URL) throws -> Void = { _, _ in }
  ) throws -> (mutants: Bool, failBefore: Bool) {
    let files = FileManager.default
    let folder = Self.folder.appendingPathComponent("telltale-test-\(UUID().uuidString)")
    try files.createDirectory(at: folder, withIntermediateDirectories: true)
    defer { try? files.removeItem(at: folder) }
    let git = Git(directory: folder)
    func write(_ path: String, _ text: String?) throws {
      let file = folder.appendingPathComponent(path)
      guard let text else { return try files.removeItem(at: file) }
      try files.createDirectory(at: file.deletingLastPathComponent(), withIntermediateDirectories: true)
      try Data(text.utf8).write(to: file)
    }
    _ = try git.text("init", "--quiet")
    for (path, text) in base { try write(path, text) }
    _ = try git.text("add", "--all")
    _ = try git.text("commit", "--quiet", "--no-gpg-sign", "-m", "base")
    let from = try git.commit("HEAD")
    for (path, text) in change { try write(path, text) }
    try between(git, folder)
    _ = try git.text("add", "--all")
    _ = try git.text("commit", "--quiet", "--no-gpg-sign", "-m", "change")
    let to = try git.commit("HEAD")

    let layout = try layout(at: folder, extraSources: extraSources)
    let kinds = try MutantsRun.kinds(of: try git.changedSwiftLines(from: from, to: to).keys, at: to, git: git, layout: layout)
    let plan = try FailBeforeRun.plan(from: from, to: to, git: git, layout: layout, checkout: folder)
    #expect(plan.stop == nil)
    return (
      try MutantsRun.changesCommentsAlone(kinds, from: from, to: to, git: git, layout: layout),
      try git.changedCommentsAlone(in: plan.undo, from: from, to: to, layout: layout)
    )
  }

  private static let lib = "Sources/Lib/Lib.swift"
  private static let code = CommentsAloneTests.code
  private static let base = [
    lib: code, "Sources/Lib/words.txt": "one\n", "Sources/Lib/Template.swift": "let a = 1\n", "Sources/Lib/Samples/One.swift": "let b = 1\n",
    "Tests/LibTests/LibTests.swift": "import XCTest\n", "notes.txt": "first\n",
  ]

  @Test func aCommentInASourceIsOneForBoth() throws {
    let comment = "// Twice its argument.\n" + Self.code
    #expect(try Self.judged(Self.base, [Self.lib: comment]) == (true, true))
    // What neither check looks at does not count: a test, a file that is no target's.
    #expect(
      try Self.judged(Self.base, [Self.lib: comment, "notes.txt": "second\n", "Tests/LibTests/LibTests.swift": "import XCTest\nimport Lib\n"])
        == (true, true))
    // Test code in the file does not change that: nothing is to be built for it.
    #expect(try Self.judged(Self.base.merging([Self.lib: "import Testing\n"]) { $1 }, [Self.lib: "// One.\nimport Testing\n"]) == (true, true))
  }

  @Test func noFileToLookAtIsAnotherCase() throws {
    #expect(try Self.judged(Self.base, ["notes.txt": "second\n"]) == (false, false))
    #expect(try Self.judged(Self.base, ["Tests/LibTests/LibTests.swift": "// One.\nimport XCTest\n"]) == (false, false))
  }

  /// Each text the file has before the change, and after it, which differ in what looks like comments alone or
  /// hide what does not.
  @Test(arguments: [
    // A comment added where code was taken away.
    (code + "let left = 1\n", code + "// Nothing is left.\n"),
    // A line that starts with `//` inside a string of several lines, and inside a block comment.
    ("let text = \"\"\"\n// One.\n\"\"\"\n", "let text = \"\"\"\n// Two.\n\"\"\"\n"),
    ("/*\n// One.\n*/\n" + code, "/*\n// Two. */ let more = 1 /*\n*/\n" + code),
    // A comment above a line's number.
    ("let at = #line\n", "// One.\nlet at = #line\n"),
    // A bare carriage return after a `//`: what follows it is code to the compiler.
    (code, "// One.\rlet more = 1\n" + code),
  ])
  func whatOnlyLooksLikeCommentsIsNoneForEither(_ before: String, _ after: String) throws {
    #expect(try Self.judged(Self.base.merging([Self.lib: before]) { $1 }, [Self.lib: after]) == (false, false))
  }

  @Test func aResourceIsNotLeftOut() throws {
    let comment = "// Twice its argument.\n" + Self.code
    // Beside a comment, a resource changed: fail-before has it to undo. The other check looks at source lines
    // only, and has none that is not a comment.
    #expect(try Self.judged(Self.base, [Self.lib: comment, "Sources/Lib/words.txt": "two\n"]) == (true, false))
    // A Swift file that is a resource, by itself or in a folder: what reads it sees its comments. It is no source
    // to the description, so the other check has no line of a source file.
    #expect(try Self.judged(Self.base, ["Sources/Lib/Template.swift": "// One.\nlet a = 1\n"]) == (false, false))
    #expect(try Self.judged(Self.base, ["Sources/Lib/Samples/One.swift": "// One.\nlet b = 1\n"]) == (false, false))
    // One that is named as both a source and a resource.
    for (path, text) in [("Template.swift", "let a = 1\n"), ("Samples/One.swift", "let b = 1\n")] {
      #expect(try Self.judged(Self.base, ["Sources/Lib/\(path)": "// One.\n" + text], extraSources: ",\"\(path)\"") == (false, false))
    }
  }

  @Test func aFileThatWasNotChangedInPlaceIsNone() throws {
    let comment = "// Twice its argument.\n" + Self.code
    // Renamed, with a comment as all that differs; added; and removed, which leaves the other check no line.
    let new = ",\"New.swift\""
    #expect(try Self.judged(Self.base, [Self.lib: nil, "Sources/Lib/New.swift": comment], extraSources: new) == (false, false))
    #expect(try Self.judged(Self.base, ["Sources/Lib/New.swift": "// Nothing yet.\n"], extraSources: new) == (false, false))
    #expect(try Self.judged(Self.base.merging(["Sources/Lib/New.swift": "// One.\n"]) { $1 }, ["Sources/Lib/New.swift": nil]) == (false, false))
    // One of two files is enough.
    #expect(
      try Self.judged(Self.base, [Self.lib: comment, "Sources/Lib/New.swift": "// Nothing yet.\n"], extraSources: new) == (false, false))
    // A file whose mode changed with it, and one that is a link before the change.
    #expect(
      try Self.judged(Self.base, [Self.lib: comment]) { _, folder in
        try FileManager.default.setAttributes([.posixPermissions: 0o755], ofItemAtPath: folder.appendingPathComponent(Self.lib).path)
      } == (false, false))
  }

  @Test func aFileIsCodeAloneOnlyWhereTheDescriptionSaysSo() throws {
    func layout(_ json: String) throws -> PackageLayout { try PackageLayout(describeJSON: Data(json.utf8)) }
    let plain = try layout(
      #"""
      {"path":"/p","targets":[{"name":"Lib","type":"library","path":"Sources/Lib","sources":["Lib.swift"]},
      {"name":"Tool","type":"executable","path":"Sources/Tool","sources":["main.swift"]},
      {"name":"LibTests","type":"test","path":"Tests/LibTests","sources":["LibTests.swift"]}]}
      """#)
    #expect(plain.isCodeAlone("Sources/Lib/Lib.swift") && plain.isCodeAlone("Sources/Tool/main.swift"))
    #expect(!plain.isCodeAlone("Tests/LibTests/LibTests.swift") && !plain.isCodeAlone("Sources/Lib/Other.swift"))
    // A file two targets name, one of them a test target.
    let shared = try layout(
      #"""
      {"path":"/p","targets":[{"name":"LibTests","type":"test","path":"Shared","sources":["A.swift"]},
      {"name":"Lib","type":"library","path":"Shared","sources":["A.swift","B.swift"]}]}
      """#)
    #expect(!shared.isCodeAlone("Shared/A.swift") && shared.isCodeAlone("Shared/B.swift"))
    // A resource, and no word of where the package is: which file it is cannot be told.
    let unplaced = try layout(
      #"""
      {"targets":[{"name":"Lib","type":"library","path":"Sources/Lib","sources":["Lib.swift"],
      "resources":[{"path":"/p/Sources/Lib/words.txt"}]}]}
      """#)
    #expect(!unplaced.isCodeAlone("Sources/Lib/Lib.swift"))
  }
}

/// What the outputs say where nothing was built.
@Suite struct NothingBuiltTests {
  private static let notTested = "so nothing was built, no test was run and no line was tried."

  private func report(attempts: [String], lines: Int = 1, status: MutantsReport.Status = .judged) -> MutantsReport {
    var report = MutantsReport(status: status, commit: "c", mergeBase: "b", testArguments: [])
    report.attempts = attempts.map { .init(linesLeftOut: [], ended: $0) }
    report.counts.lines.changedInSourceFiles = lines
    report.counts.lines.blankOrComment = lines
    return report
  }

  @Test func theSummarySaysWhyNothingWasBuilt() {
    #expect(
      report(attempts: []).summary().contains(
        "The change alters Swift files of library, executable and macro targets in blank and comment lines alone, " + Self.notTested))
    let nothingListed = report(attempts: ["noMutants"])
    #expect(
      nothingListed.summary().contains(
        "The mutation tool lists no mutant on a line added or changed in a Swift file of a library, executable or macro target, " + Self.notTested))
    var failed = report(attempts: ["failed"], status: .nothingJudged)
    failed.reason = "the tool could not list the mutants"
    #expect(failed.summary().contains("No mutant was judged: the tool could not list the mutants."))
    #expect(failed.summary().contains("The run ended before the unchanged project was built, " + Self.notTested))
  }

  @Test func theSummaryOfAListThatFailedGivesItsReasonOnceAndNotThatTheToolMadeNone() {
    var failed = report(attempts: ["failed"], lines: 5, status: .nothingJudged)
    (failed.reason, failed.attempts[0].detail) = ("the tool could not list the mutants", "the tool could not list the mutants")
    (failed.counts.lines.blankOrComment, failed.counts.lines.withoutMutants) = (2, 3)
    let start = """
      Changed-line mutation at c, against merge base b

      No mutant was judged: the tool could not list the mutants.

      The run ended before the unchanged project was built, so nothing was built, no test was run and no line was tried.
      Lines added or changed in Swift files of library, executable and macro targets: 5
        blank, or starts with //:  2
        code:                      3  (no mutant is given for them, since nothing was judged)



      """
    #expect(failed.summary() == start + "Attempt 1 ended with failed, for the reason above.\n")
    // An attempt that ended with something else has that given.
    failed.attempts[0].detail = "status 7"
    #expect(failed.summary() == start + "Attempt 1 ended with failed: status 7\n")
  }

  @Test func theSummaryOfNoTimeLeftSaysOnceThatNothingWasBuilt() {
    var none = report(attempts: ["timeLimit"], lines: 0, status: .nothingJudged)
    none.linesNotCounted = true
    none.reason = "no time was left for this check, whose time limit was 0 s, so nothing was built and no test was run"
    #expect(
      none.summary() == """
        Changed-line mutation at c, against merge base b

        No mutant was judged: no time was left for this check, whose time limit was 0 s, so nothing was built and no test was run.

        """)
    // A limit that came later, before anything was built, has a reason that does not say so.
    none.reason = "the time was up"
    #expect(
      none.summary() == """
        Changed-line mutation at c, against merge base b

        No mutant was judged: the time was up.

        Nothing was built and no test was run.

        """)
  }

  @Test func theSummaryOfAJudgedRunSaysWhatItsCountsAreOf() {
    var judged = report(attempts: ["ran"], lines: 4)
    judged.baseline = .init(tests: 4, skipped: 0)
    (judged.counts.lines.blankOrComment, judged.counts.lines.withoutMutants) = (1, 3)
    #expect(
      judged.summary().contains(
        """
        Lines added or changed in Swift files of library, executable and macro targets: 4
          blank, or starts with //:  1
          with at least one mutant:  0
          code, but no mutant made:  3  (says nothing about their tests)

        """))
  }

  @Test func theSummaryDoesNotSaySoWhereABaselineRan() {
    // An empty list after a failed build, and a list that failed after the baseline.
    for (attempts, status) in [(["buildFailed", "noMutants"], MutantsReport.Status.judged), (["buildFailed", "failed"], .nothingJudged)] {
      var built = report(attempts: attempts, status: status)
      built.baseline = .init(tests: 4, skipped: 0)
      #expect(!built.nothingWasBuilt && !built.summary().contains("nothing was built"))
    }
    // A baseline that failed leaves no baseline in the output, and no attempt.
    var failing = report(attempts: [], status: .nothingJudged)
    failing.reason = "the unchanged project does not build"
    #expect(!failing.nothingWasBuilt && !failing.summary().contains("nothing was built"))
  }

  @Test func failBeforeSaysSoInItsSummaryAlone() throws {
    var early = FailBeforeReport(
      result: .notDeterminable, reason: FailBeforeRun.commentsAlone, commit: "c", mergeBase: "b", testArguments: [])
    early.filesKept = [.init(path: "notes.txt", why: "noTarget")]
    #expect(early.summary().contains("Tests with the change: 0, of which 0 passed."))
    early.nothingBuilt = true
    #expect(early.summary().contains("\nNothing was built and no test was run.\n"))
    #expect(!early.summary().contains("Tests with the change"))
    #expect(early.summary().contains(
        "\nOf the 1 file(s) of the change none was undone: 0 to be undone, 0 not sorted, 0 kept as tests and manifests, and 1 kept as no target's.\n"))
    #expect(
      early.summary().contains(
        "Not determinable: the change alters the files to undo in blank and comment lines alone, so nothing was built and no test was run."))
    #expect(!String(decoding: try early.json(), as: UTF8.self).contains("nothingBuilt"))
  }

  @Test func theReceiptCanTellThatNoTestWasRun() throws {
    let said = "Nothing was built for this check and no test was run."
    for attempts in [[], ["noMutants"]] {
      let receipt = try Receipt(mutants: report(attempts: attempts), failBefore: nil)
      #expect(receipt.withEachLineChanged?.noTestRun == true)
      #expect(receipt.markdown().replacingOccurrences(of: "\n", with: " ").contains(said))
      #expect(try JSONDecoder().decode(Receipt.self, from: receipt.json()) == receipt)
    }
    // A baseline ran, no source line changed, or nothing was judged: the field is not there, and the receipt is
    // what it was before there was one.
    var built = report(attempts: ["noMutants"])
    built.baseline = .init(tests: 4, skipped: 0)
    for other in [built, report(attempts: [], lines: 0), report(attempts: ["failed"], status: .nothingJudged)] {
      let receipt = try Receipt(mutants: other, failBefore: nil)
      #expect(receipt.withEachLineChanged?.noTestRun == nil)
      #expect(!String(decoding: try receipt.json(), as: UTF8.self).contains("noTestRun"))
      #expect(!receipt.markdown().replacingOccurrences(of: "\n", with: " ").contains(said))
    }
  }
}
