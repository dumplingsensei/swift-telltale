import Foundation

/// What the two checks found for one commit, put together for a reviewer.
///
/// It gives no verdict on the change: a test passes in it, the change
/// never does, and it has no score. Whether what it shows is enough is a
/// policy's to say.
public struct Receipt: Codable, Sendable, Equatable {
  public struct Mismatch: Error, CustomStringConvertible {
    public let description: String
  }

  /// What undoing the change showed. Absent from a receipt if that check was not run.
  public struct WithoutTheChange: Codable, Sendable, Equatable {
    public var result: FailBeforeReport.Result
    public var reason: String?
    public var tests: FailBeforeReport.Tests
    public var filesUndone: Int
    /// Tests and manifests, which are kept as the change has them. Where the check ended before it had sorted the
    /// change's files, these are the ones it is known to have kept (`FailBeforeReport.filesKept`).
    public var filesKept: Int
    /// Files of the change that are no target's. They are kept too, since what they are for is not known.
    public var filesKeptOfNoTarget: [String]
    public var buildErrors: [String]
    /// The paths of the files counted in `filesKept`, for the summary. They are not written: `fail-before.json` has them,
    /// and a receipt read from its file has none.
    var manifestsKept: [String] = []
    var testsKept: [String] = []
    /// The files that were to be undone and were not, and those that were not sorted (`FailBeforeReport.filesToUndo`
    /// and `filesNotSorted`). For the summary too, and not written either.
    var filesToUndo: [String] = []
    var filesNotSorted: [String] = []

    /// Every field but those four.
    enum CodingKeys: String, CodingKey {
      case result, reason, tests, filesUndone, filesKept, filesKeptOfNoTarget, buildErrors
    }
  }

  /// One change tried on a line, and what came of it.
  public struct Change: Codable, Sendable, Equatable {
    public var column: Int
    public var before: String
    public var after: String
    public var verdict: Verdict
    public var reason: Reason?
    public var detail: String?
    public var blockEntered: Bool?
    public var ranInBaseline: Bool?
    /// Where a removed call starts, if that is on an earlier line than the one it is listed under.
    public var startsOn: MutantsReport.Start?
  }

  public struct Line: Codable, Sendable, Equatable {
    public var path: String
    public var line: Int
    public var text: String
    /// Every change on the line that no test caught: those no test noticed,
    /// and those that are not determinable. A change a test caught is not listed.
    public var changes: [Change]
  }

  public struct Place: Codable, Sendable, Equatable {
    public var path: String
    public var line: Int
  }

  /// How the changed lines of source files divide. Each number is a count
  /// of lines, and `changed` is what they are all out of.
  public struct Lines: Codable, Sendable, Equatable {
    public var changed = 0
    public var blankOrComment = 0
    /// Code for which no change was listed.
    public var withoutMutants = 0
    public var withMutants = 0
    /// Of `withMutants`: a test caught every change listed for the line.
    public var proven = 0
    /// Of `withMutants`: some change on the line survived or was not reached.
    public var unnoticed = 0
    /// Of `withMutants`: none of that, and some change is not determinable.
    public var notDeterminable = 0
  }

  /// What changing each changed line showed. Absent if that check was not run.
  public struct WithEachLineChanged: Codable, Sendable, Equatable {
    /// False if the check judged no mutant. `reason` then says why.
    public var judged: Bool
    public var reason: String?
    public var lines: Lines
    public var mutants: MutantsReport.Counts.Mutants
    /// Whether coverage of the unchanged run was read. If not, a survivor may be a change no test ran.
    public var coverageRead: Bool
    public var proven: [Place]
    public var unnoticed: [Line]
    public var notDeterminable: [Line]
    /// True where the check judged, a line changed in a source file, and nothing was built and no test was
    /// run, since there was no small change to try. Absent otherwise. A change with no line in such a file
    /// is told by `lines.changed`, and a check that judged nothing gives its reason.
    public var noTestRun: Bool?
    /// True where the check ended before it was known which of the changed lines are of source files. Every count
    /// of lines is then 0 for want of an answer. Absent otherwise.
    public var linesNotCounted: Bool?
    /// Where the files whose changed lines are counted hold the text `muter:disable`, with which a comment tells the
    /// mutation tool to list no change for some of the code (`MutantsReport.File.muterDisable`). Absent if none does.
    public var muterDisable: [Place]?
    /// Changed lines that are not among `lines`: those in test files, and those in Swift files that are neither, such
    /// as a manifest, a plugin's file or one of no target. For the summary, and not written: `mutants.json` has them,
    /// and a receipt read from its file has none.
    var inTestFiles = 0
    var inOtherSwiftFiles = 0

    /// Every field but those two.
    enum CodingKeys: String, CodingKey {
      case judged, reason, lines, mutants, coverageRead, proven, unnoticed, notDeterminable, noTestRun, linesNotCounted
      case muterDisable
    }
  }

  /// `/0` had, of the check without the change, the tests cut short and the tests not run.
  public var schema = "telltale.receipt/2"
  public var commit: String
  public var mergeBase: String
  public var testArguments: [String]
  public var withoutTheChange: WithoutTheChange?
  public var withEachLineChanged: WithEachLineChanged?

  /// Puts the two checks' outputs together. They have to be outputs this
  /// version reads, whose own counts add up, of one commit, one merge base
  /// and one set of test arguments.
  public init(mutants: MutantsReport?, failBefore: FailBeforeReport?) throws {
    guard mutants != nil || failBefore != nil else {
      throw Mismatch(description: "a receipt needs the output of at least one check")
    }
    if let mutants, mutants.schema != "telltale.mutants/0" {
      throw Mismatch(description: "the mutants output is of \(mutants.schema), which this version does not read")
    }
    if let failBefore, failBefore.schema != FailBeforeReport.currentSchema {
      throw Mismatch(
        description: "the fail-before output is of \(failBefore.schema), which this version does not read: it reads "
          + "\(FailBeforeReport.currentSchema). Make the output again with this version of telltale fail-before")
    }
    if let failBefore {
      // What the check never writes. A receipt made of it would give counts that do not add up.
      let tests = failBefore.tests
      let fits: Bool
      switch failBefore.result {
      case .testsNotice: fits = !tests.failWithoutIt.isEmpty
      case .noTestNotices: fits = tests.failWithoutIt.isEmpty && tests.notReportedWithoutIt == 0 && tests.passedWithTheChange > 0
      // Nothing was built, so no test that passed is reported.
      case .doesNotBuildWithoutIt:
        fits = tests.failWithoutIt.isEmpty && !failBefore.buildErrors.isEmpty && tests.notReportedWithoutIt == tests.passedWithTheChange
      case .notDeterminable: fits = failBefore.reason?.isEmpty == false
      }
      // Only a build that failed has errors of the build, and each of the three results that are of a run
      // without the change has something that was undone for it.
      let undone = !failBefore.filesPutBack.isEmpty || !failBefore.filesRemoved.isEmpty
      guard failBefore.buildErrors.isEmpty || failBefore.result == .doesNotBuildWithoutIt,
        undone || failBefore.result == .notDeterminable
      else {
        throw Mismatch(description: "the fail-before output's result does not fit what it says was undone or what it says of the build")
      }
      // Once something was undone, every file was sorted and none is left to undo. So it is with each result but "not
      // determinable", by what was asked just now.
      let left = !(failBefore.filesToUndo ?? []).isEmpty || !(failBefore.filesNotSorted ?? []).isEmpty
      guard !undone || !left else {
        throw Mismatch(description: "the fail-before output has files that were undone, and files that were still to be undone or sorted")
      }
      // A witness is a test that passed and is reported, so witnesses and tests in no report are no more
      // than the tests that passed, whatever the result. A witness has a name and is named once.
      guard fits, tests.withTheChange >= 0, tests.notReportedWithoutIt >= 0, tests.passedWithTheChange >= 0,
        tests.passedWithTheChange <= tests.withTheChange,
        tests.notReportedWithoutIt <= tests.passedWithTheChange,
        tests.failWithoutIt.count <= tests.passedWithTheChange - tests.notReportedWithoutIt,
        !tests.failWithoutIt.contains(""), Set(tests.failWithoutIt).count == tests.failWithoutIt.count
      else {
        throw Mismatch(description: "the fail-before output's result and its counts of tests do not fit each other")
      }
    }
    if let mutants, let failBefore {
      guard mutants.commit == failBefore.commit, mutants.mergeBase == failBefore.mergeBase else {
        throw Mismatch(description: "the two outputs are not of one commit and one merge base")
      }
      guard mutants.testArguments == failBefore.testArguments else {
        throw Mismatch(description: "the two outputs are not of the same test arguments")
      }
    }
    commit = mutants?.commit ?? failBefore!.commit
    mergeBase = mutants?.mergeBase ?? failBefore!.mergeBase
    testArguments = mutants?.testArguments ?? failBefore!.testArguments

    withoutTheChange = failBefore.map {
      WithoutTheChange(
        result: $0.result, reason: $0.reason, tests: $0.tests, filesUndone: $0.filesPutBack.count + $0.filesRemoved.count,
        filesKept: $0.filesKept.filter { $0.why != "noTarget" }.count,
        filesKeptOfNoTarget: $0.filesKept.filter { $0.why == "noTarget" }.map(\.path).sorted(), buildErrors: $0.buildErrors,
        manifestsKept: $0.filesKept.filter { $0.why == "manifest" }.map(\.path),
        testsKept: $0.filesKept.filter { $0.why != "manifest" && $0.why != "noTarget" }.map(\.path),
        filesToUndo: $0.filesToUndo ?? [], filesNotSorted: $0.filesNotSorted ?? [])
    }
    withEachLineChanged = try mutants.map(Self.lines(of:))
  }

  private static func lines(of report: MutantsReport) throws -> WithEachLineChanged {
    var lines = Lines()
    lines.changed = report.counts.lines.changedInSourceFiles
    lines.blankOrComment = report.counts.lines.blankOrComment
    lines.withoutMutants = report.counts.lines.withoutMutants
    lines.withMutants = report.counts.lines.withMutants
    var proven: [Place] = []
    var unnoticed: [Line] = []
    var notDeterminable: [Line] = []
    var muterDisable: [Place] = []
    var tally: [Verdict: Int] = [:]
    for file in report.files {
      for line in file.muterDisable ?? [] {
        guard line >= 1 else {
          throw Mismatch(description: "the mutants output has muter:disable on line \(line) of \(file.path), which is no line")
        }
        muterDisable.append(Place(path: file.path, line: line))
      }
      for line in file.lines {
        guard !line.mutants.isEmpty else {
          throw Mismatch(description: "the mutants output lists \(file.path):\(line.line) with no mutant on it")
        }
        for mutant in line.mutants {
          tally[mutant.verdict, default: 0] += 1
          if let start = mutant.startsOn, start.line < 1 || start.line >= line.line {
            throw Mismatch(
              description: "the mutants output has a change listed at \(file.path):\(line.line) that starts on line \(start.line), "
                + "which is no line above it")
          }
        }
        // Every change a test did not catch is listed with its line, whichever list the line is in.
        let notCaught = line.mutants.filter { $0.verdict != .killed }.map {
          Change(
            column: $0.column, before: $0.before, after: $0.after, verdict: $0.verdict, reason: $0.reason,
            detail: $0.detail, blockEntered: $0.blockEntered, ranInBaseline: $0.ranInBaseline, startsOn: $0.startsOn)
        }
        // A line is as its worst change: unnoticed before not determinable, and that before proven.
        if notCaught.contains(where: { $0.verdict == .survived || $0.verdict == .notReached }) {
          lines.unnoticed += 1
          unnoticed.append(Line(path: file.path, line: line.line, text: line.text, changes: notCaught))
        } else if !notCaught.isEmpty {
          lines.notDeterminable += 1
          notDeterminable.append(Line(path: file.path, line: line.line, text: line.text, changes: notCaught))
        } else {
          lines.proven += 1
          proven.append(Place(path: file.path, line: line.line))
        }
      }
    }
    // The output's own counts have to be what its list adds up to. A receipt is not made of one that disagrees with itself.
    let counts = report.counts.mutants
    // No count is under nothing or over what a file can hold of lines, so the sums below cannot overflow.
    let all = [
      lines.changed, lines.blankOrComment, lines.withoutMutants, lines.withMutants, counts.total, counts.killed, counts.survived,
      counts.notReached, counts.notDeterminable, counts.testedButNotReported, report.counts.lines.changedInTestFiles,
      report.counts.lines.changedInOtherSwiftFiles,
    ]
    guard all.allSatisfy({ (0...1_000_000_000).contains($0) }) else {
      throw Mismatch(description: "the mutants output has a count that is no count of lines or of mutants")
    }
    guard lines.proven + lines.unnoticed + lines.notDeterminable == lines.withMutants,
      lines.blankOrComment + lines.withoutMutants + lines.withMutants == lines.changed,
      tally[.killed, default: 0] == counts.killed, tally[.survived, default: 0] == counts.survived,
      tally[.notReached, default: 0] == counts.notReached, tally[.notDeterminable, default: 0] == counts.notDeterminable,
      counts.killed + counts.survived + counts.notReached + counts.notDeterminable == counts.total
    else { throw Mismatch(description: "the mutants output's counts are not what its lines and mutants add up to") }
    // What the check never writes, and what a receipt would say of it could not all be true.
    if report.status == .judged && report.nothingWasBuilt && counts.total + counts.testedButNotReported > 0 {
      throw Mismatch(description: "the mutants output has small changes listed or tried, and says that nothing was built for them")
    }
    if report.status == .nothingJudged && counts.notDeterminable != counts.total {
      throw Mismatch(description: "the mutants output has a result for a small change, and says that none was judged")
    }
    // The check counts those only once what it tried has been judged.
    if report.status == .nothingJudged && counts.testedButNotReported > 0 {
      throw Mismatch(description: "the mutants output has small changes tried on other lines, and says that none was judged")
    }
    if report.linesNotCounted == true && (report.status == .judged || report.counts != .init() || !report.files.isEmpty) {
      throw Mismatch(description: "the mutants output says that its lines were not counted, and has a result, a count or a file")
    }
    return WithEachLineChanged(
      judged: report.status == .judged, reason: report.reason, lines: lines, mutants: counts,
      coverageRead: report.coverage?.read ?? false, proven: proven, unnoticed: unnoticed, notDeterminable: notDeterminable,
      noTestRun: report.status == .judged && report.nothingWasBuilt && lines.changed > 0 ? true : nil,
      linesNotCounted: report.linesNotCounted == true ? true : nil, muterDisable: muterDisable.isEmpty ? nil : muterDisable,
      inTestFiles: report.counts.lines.changedInTestFiles, inOtherSwiftFiles: report.counts.lines.changedInOtherSwiftFiles)
  }

  public func json() throws -> Data {
    let encoder = JSONEncoder()
    encoder.outputFormatting = [.prettyPrinted, .sortedKeys, .withoutEscapingSlashes]
    return try encoder.encode(self) + Data("\n".utf8)
  }
}

// MARK: - For a reviewer

extension Receipt {
  /// How many lines of a list the summary shows before it says how many more there are.
  static let shown = 20

  /// How many changes of one line a list shows before it says how many more there are.
  static let shownOfALine = 5

  /// How many bytes the list that comes first may take, so that what follows it has room where a summary is cut at a
  /// length, as a comment on a pull request is (`action/comment.sh`).
  static let leadBytes = 30_000

  /// What the summary says of the check that changes lines, for a change with no line that it counts.
  static let noSourceLine =
    "No line was added or changed in a Swift file of a library, executable or macro target, so there was no line to try a small "
    + "change on, and this check says nothing of the change."

  /// What the check that changes lines does not count of a change, for where no small change is listed or no line is
  /// counted. All of it is said there, each number where it is not 0: a line that was only removed, or a file of
  /// another language, is in no count, and the receipt could read as if nothing of the kind had changed. Nil where the
  /// lines were not counted at all.
  private static func allNotCounted(_ check: WithEachLineChanged) -> String? {
    if check.linesNotCounted == true { return nil }
    let (tests, others) = (check.inTestFiles, check.inOtherSwiftFiles)
    func lines(_ count: Int) -> String { "\(count) changed \(word(count, "line", "lines"))" }
    var what = ["lines that were only removed", "files that are not Swift"]
    if tests > 0 { what.append("\(lines(tests)) in test files") }
    if others > 0 { what.append((tests > 0 ? "\(others)" : lines(others)) + " " + inOthers) }
    return "Not counted: " + what.dropLast().joined(separator: ", ") + ", and " + what[what.count - 1] + "."
  }

  /// The changed lines of Swift files that are not counted, each number where it is not 0, for the paragraph on how the
  /// changed lines divide. Nil if there is none.
  private static func linesNotCounted(_ check: WithEachLineChanged) -> String? {
    let (tests, others) = (check.inTestFiles, check.inOtherSwiftFiles)
    func lines(_ count: Int) -> String { "\(count) \(word(count, "line", "lines"))" }
    if others == 0 { return tests == 0 ? nil : "Not counted: \(lines(tests)) in test files." }
    return "Not counted: " + (tests == 0 ? lines(others) : "\(lines(tests)) in test files, and \(others)") + " " + inOthers + "."
  }

  private static let inOthers = "in other Swift files, such as a manifest, a plugin's file or one of no target"

  /// Text that is not the receipt's own, as a Markdown code span: a line of
  /// the project, a file's name, a test's name, a message of the compiler or
  /// of a check. The summary is to be posted where the code under review was
  /// written by the party being reviewed, so none of it may be read as
  /// Markdown. In a code span nothing is: no link, heading, image, HTML or
  /// mention. A line break, a control character or a control of direction
  /// becomes a space, long runs of backticks are shortened, the text is cut
  /// to a length, and the span is fenced with more backticks than the text
  /// holds in a row.
  static func code(_ text: String, atMost limit: Int = 90) -> String {
    var plain = plain(text)
    if plain.count > limit { plain = plain.prefix(limit - 1) + "…" }
    if plain.allSatisfy({ $0 == " " }) { return "(nothing)" }
    // Backticks are counted as Markdown reads them, one Unicode scalar each. A Swift character is not one: a
    // backtick with a combining mark after it is one character that is not "`", and Markdown still reads the
    // backtick, which would end a fence of one where the text has it.
    var longest = 0
    var run = 0
    for scalar in plain.unicodeScalars {
      run = scalar == "`" ? run + 1 : 0
      longest = max(longest, run)
    }
    let fence = String(repeating: "`", count: longest + 1)
    let ends = [plain.unicodeScalars.first, plain.unicodeScalars.last]
    let pad = ends.contains("`") || ends.contains(" ") ? " " : ""
    return fence + pad + plain + pad + fence
  }

  /// Recorded text as `code` has it before it cuts it.
  private static func plain(_ text: String) -> String {
    shortened(
      String(
        text.map { character in
          character.isNewline || turnsText(character)
            || character.unicodeScalars.contains { $0.properties.generalCategory == .control } ? " " : character
        }))
  }

  /// A line of a file as a code span. Where the two are too long the path alone is cut, since without its number a
  /// place is none.
  static func place(_ path: String, _ line: Int, atMost limit: Int) -> String {
    let number = ":\(line)"
    guard plain(path + number).count > limit else { return code(path + number, atMost: limit) }
    return code(plain(path).prefix(limit - number.count - 1) + "…" + number, atMost: limit)
  }

  /// The controls of the direction text is shown in: the Arabic letter mark,
  /// the left-to-right and right-to-left marks, the embeddings and overrides
  /// and the end of one, and the isolates and the end of one. Each is a
  /// format character and not a control, so the test for control characters
  /// lets it through. Inside a code span one can still reorder how the text
  /// beside the span is shown, so that a line of the summary reads as what it
  /// does not say. None is passed on: in recorded text each becomes a space.
  static let directionControls: Set<Unicode.Scalar> = [
    "\u{061C}", "\u{200E}", "\u{200F}", "\u{202A}", "\u{202B}", "\u{202C}", "\u{202D}", "\u{202E}", "\u{2066}", "\u{2067}",
    "\u{2068}", "\u{2069}",
  ]

  /// Whether a character of recorded text holds a control of direction.
  static func turnsText(_ character: Character) -> Bool {
    character.unicodeScalars.contains { directionControls.contains($0) }
  }

  /// How many backticks in a row are shown of recorded text.
  static let longestRun = 8

  /// Text with each longer run of backticks cut to `longestRun` and "…", so
  /// that the fence of its code span stays short. They are counted as `code`
  /// counts them for the fence, one Unicode scalar each.
  static func shortened(_ text: String) -> String {
    var out = String.UnicodeScalarView()
    var run = 0
    for scalar in text.unicodeScalars {
      run = scalar == "`" ? run + 1 : 0
      if run <= longestRun { out.append(scalar) } else if run == longestRun + 1 { out.append("…") }
    }
    return String(out)
  }

  /// Recorded text with each line break and control of direction made a space
  /// and long runs of backticks shortened, as `quoted` and `reasonLine` take it
  /// before they cut it into words.
  static func flattened(_ text: String) -> String {
    shortened(String(text.map { $0.isNewline || turnsText($0) ? " " : $0 }))
  }

  /// A message of a check or of the compiler, as code spans: one if it is
  /// short, and several, cut at spaces, if it is long, so that a line can be
  /// broken between them.
  static func quoted(_ text: String, atMost limit: Int = 400) -> String {
    var plain = flattened(text)
    if plain.count > limit { plain = plain.prefix(limit - 1) + "…" }
    var spans: [String] = []
    var current = ""
    for word in plain.split(separator: " ") {
      if !current.isEmpty, current.count + 1 + word.count > 100 {
        spans.append(code(current, atMost: 140))
        current = String(word)
      } else {
        current += (current.isEmpty ? "" : " ") + word
      }
    }
    return (spans + [code(current, atMost: 140)]).joined(separator: " ")
  }

  /// A line that gives a check's reason after `lead`. The reason is one code
  /// span where the whole line fits in `lineWidth`, and is cut into several
  /// by `quoted` where it does not, so that the line can be broken.
  static func reasonLine(_ lead: String, _ reason: String) -> String {
    // Its spaces as `quoted` leaves them: a line break or a control of direction is a space, and spaces in a row, at
    // its start or at its end are not kept, so that a reason reads the same whether it is cut or not.
    let words = flattened(reason).split(separator: " ").joined(separator: " ")
    let whole = lead + code(words, atMost: lineWidth)
    return whole.count <= lineWidth ? whole : lead + quoted(reason)
  }

  /// A change as two code spans. Where both are too long to show whole, what
  /// they begin with in common is left out, so that what differs is shown.
  static func change(_ before: String, _ after: String, atMost limit: Int = 60) -> String {
    var (shownBefore, shownAfter) = (before, after)
    if before.count > limit || after.count > limit {
      let common = zip(before, after).prefix { $0 == $1 }.count
      let cut = max(0, common - 12)
      if cut > 0 {
        shownBefore = "…" + before.dropFirst(cut)
        shownAfter = "…" + after.dropFirst(cut)
      }
    }
    return code(shownBefore, atMost: limit) + " to " + code(shownAfter, atMost: limit)
  }

  /// How long a line of the summary may be before it is broken: about as wide as a screen.
  static let lineWidth = 150

  /// A line of the summary, broken where it is longer than a screen is wide.
  /// It is broken at a space that is not inside a code span, and what
  /// follows the break is indented to stay in its list item. A table's row
  /// is left whole.
  static func wrapped(_ line: String, width: Int = lineWidth) -> [String] {
    guard line.count > width, !line.hasPrefix("|") else { return [line] }
    // The pieces a line may be broken between: words, and code spans whole.
    var pieces: [String] = []
    var current = ""
    var fence = 0  // the length of the backtick run that opened the code span this is in, or 0
    var run = 0
    func closeRun() {
      if run > 0 {
        if fence == 0 { fence = run } else if fence == run { fence = 0 }
        run = 0
      }
    }
    // Backticks are counted as `code` counts them, one Unicode scalar each, as Markdown reads them. A backtick with a
    // combining mark after it is one Swift character that is not "`", and counted by character it would open or end
    // no span, so that a space inside a span could be taken for one outside it and the line broken there.
    for character in line {
      for scalar in character.unicodeScalars {
        if scalar == "`" { run += 1 } else { closeRun() }
      }
      if character == " " && fence == 0 {
        pieces.append(current)
        current = ""
      } else {
        current.append(character)
      }
    }
    closeRun()
    pieces.append(current)

    let lead = line.prefix { $0 == " " }
    let indent = String(lead) + (line.dropFirst(lead.count).hasPrefix("- ") ? "  " : "")
    var out: [String] = []
    var row = ""
    for (index, piece) in pieces.enumerated() {
      if index > 0, !row.isEmpty, row.count + 1 + piece.count > width, !row.allSatisfy({ $0 == " " }) {
        out.append(row)
        row = indent + piece
      } else {
        row += (index == 0 ? "" : " ") + piece
      }
    }
    return out + [row]
  }

  /// The items of a list of lines: as many as are shown, and at the end how many more there are. With a limit in bytes,
  /// they are taken while they fit with that end, each whole, and are counted as they are written, with their line ends.
  private static func some<T>(_ items: [T], within limit: Int = .max, _ line: (T) -> [String]) -> [String] {
    func bytes(_ rows: [String]) -> Int { rows.flatMap { wrapped($0) }.reduce(0) { $0 + $1.utf8.count + 1 } }
    func end(after taken: Int) -> [String] {
      if taken == items.count { return [] }
      let whole = "\(items.count) \(word(items.count, "line", "lines"))"
      return [
        (taken == 0 ? "- the \(whole) \(word(items.count, "is", "are"))" : "- and \(items.count - taken) more of these \(whole),") + " in "
          + code("receipt.json")
      ]
    }
    var (out, taken, size): ([String], Int, Int) = ([], 0, 0)
    for item in items.prefix(shown) {
      let rows = line(item)
      size += bytes(rows)
      if size + bytes(end(after: taken + 1)) > limit { break }
      out += rows
      taken += 1
    }
    return out + end(after: taken)
  }

  private static func names(_ tests: [String]) -> [String] {
    var out = tests.prefix(5).map { "  - " + code($0, atMost: 130) }
    if tests.count > 5 { out.append("  - and \(tests.count - 5) more of these \(tests.count)") }
    return out
  }

  /// A line no test caught every change of, with what is known of each such change, or without it where a heading gives it.
  /// A removed call that starts further up is an item of its own, with the line it starts on: the text of the line it
  /// ends on, often a brace alone, does not say what was removed. Where there are more changes than are shown, those no
  /// test noticed come before those that are not determinable, and the last row says how many more there are.
  private static func listed(_ line: Line, saying: Bool = true) -> [String] {
    let place = "- " + Self.place(line.path, line.line, atMost: 120)
    func item(_ one: Change) -> String { "  - " + change(one.before, one.after) + (saying ? ": " + said(of: one) : "") }
    let all = line.changes.count
    var changes = line.changes
    if all > shownOfALine {
      let first = changes.filter { $0.verdict != .notDeterminable } + changes.filter { $0.verdict == .notDeterminable }
      changes = Array(first.prefix(shownOfALine))
    }
    let here = changes.filter { $0.startsOn == nil }
    return (here.isEmpty ? [] : [place + " " + code(line.text)] + here.map(item))
      + changes.flatMap { one in
        one.startsOn.map { [place + ", lines \($0.line) to \(line.line): " + code($0.text), item(one)] } ?? []
      }
      + (all > changes.count ? ["  - and \(all - changes.count) more of these \(all) on this line, in " + code("receipt.json")] : [])
  }

  /// Items in a row: so many at most, and then how many more there are.
  private static func row<T>(_ items: [T], atMost most: Int, _ span: (T) -> String) -> String {
    items.prefix(most).map(span).joined(separator: " ") + (items.count > most ? " and \(items.count - most) more of these \(items.count)" : "")
  }

  /// Files by name, each cut short. A name of spaces, line ends and the like is said to be one: "(nothing)" in a list of
  /// files would read as if there were none.
  private static func files(_ paths: [String], atMost most: Int) -> String {
    row(paths, atMost: most) { path in
      let name = code(path, atMost: 60)
      return name == "(nothing)" ? "(a name that cannot be shown)" : name
    }
  }

  /// The manifests that were kept, by name.
  private static func manifests(_ paths: [String]) -> String {
    word(paths.count, "the manifest ", "the manifests ") + files(paths, atMost: 5)
  }

  /// The word that goes with a count: the first for one, and the second for any other.
  private static func word(_ count: Int, _ one: String, _ many: String) -> String { count == 1 ? one : many }

  /// How many of a whole, with the whole's name: "2 of the 4 lines", and "the 1 line" where the whole is one.
  private static func share(_ count: Int, of total: Int, _ one: String, _ many: String) -> String {
    count == 1 && total == 1 ? "the 1 \(one)" : "\(count) of the \(total) \(word(total, one, many))"
  }

  /// A summary for a reviewer, in Markdown, meant to fit on one screen. What a reviewer can act on comes first: the
  /// changes no test noticed, or why there are none to show. Then each check has its own part.
  public func markdown() -> String {
    var out = ["# Receipt for " + Self.code(String(commit.prefix(9))) + ", against " + Self.code(String(mergeBase.prefix(9))), ""]
    out += lead() + [""]
    out.append(
      testArguments.isEmpty
        ? "No test arguments were given."
        : "Test arguments given: " + testArguments.map { Self.code($0, atMost: 130) }.joined(separator: " "))
    out += ["", "## Without the change", ""] + partWithoutTheChange()
    // The lead may have said all there is, and then there is no heading with nothing under it.
    let part = partWithEachLineChanged()
    if !part.isEmpty { out += ["", "## With a small change on each changed line", ""] + part }
    return out.flatMap { Self.wrapped($0) }.joined(separator: "\n") + "\n"
  }

  /// What comes first: what the check that changes lines came to, and where a comment may have kept a change from its list.
  private func lead() -> [String] {
    guard let check = withEachLineChanged else {
      return ["**Whether a test would notice a small change to a changed line was not looked at:** that check was not run."]
    }
    return Self.outcome(of: check) + (Self.leavingOut(check).map { ["", $0] } ?? [])
  }

  /// Where `muter:disable` is, and what a comment that starts with it does. Nil if it is nowhere. Which code such a
  /// comment covers is not known, so no line is said to have been left out.
  private static func leavingOut(_ check: WithEachLineChanged) -> String? {
    guard let places = check.muterDisable, !places.isEmpty else { return nil }
    // No small change can be missing where no line is code, and where nothing was judged and nothing is listed there may
    // have been no list.
    let mayBeMissing = check.lines.blankOrComment < check.lines.changed && (check.judged || check.mutants.total > 0)
    return (mayBeMissing ? "**Small changes may be missing:** " : "") + "`muter:disable` is at "
      + row(places, atMost: 3) { place($0.path, $0.line, atMost: 120) }
      + ". A comment that starts with it tells the mutation tool to list no small change for some of the code in its file."
  }

  /// What the check that changes lines came to, in one of the forms below. Only where some change was judged is
  /// anything said of what a test did. The other forms say why there is nothing to say, and none of them may read as
  /// if a test had passed.
  private static func outcome(of check: WithEachLineChanged) -> [String] {
    let (lines, mutants) = (check.lines, check.mutants)
    let unknown =
      mutants.notDeterminable == 0
      ? "" : " \(mutants.notDeterminable) of the \(mutants.total) \(Self.word(mutants.notDeterminable, "is", "are")) not determinable."
    func changes(_ count: Int) -> String { Self.share(count, of: mutants.total, "small change listed", "small changes listed") }
    let (one, many) = ("changed line counted in Swift source files", "changed lines counted in Swift source files")
    func ofLines(_ count: Int) -> String { Self.share(count, of: lines.changed, one, many) }

    // Where no small change is listed, all that is not counted is said here: without it this could read as if nothing
    // else had changed. Elsewhere the lines that are not counted are said with how the others divide.
    let notCounted = Self.allNotCounted(check)
    let noLine = [([Self.noSourceLine] + [notCounted].compactMap { $0 }).joined(separator: " ")]

    // Nothing was judged.
    if !check.judged {
      let reason = Self.reasonLine("**No small change to a changed line was judged.** ", check.reason ?? "no reason was recorded")
      if lines.changed == 0 && check.linesNotCounted != true { return [reason, ""] + noLine }
      return [reason] + (mutants.total == 0 ? notCounted.map { ["", $0] } ?? [] : [])
    }
    // Some change was noticed by no test.
    if !check.unnoticed.isEmpty {
      return ["**No test noticed \(changes(mutants.survived + mutants.notReached)), on \(ofLines(lines.unnoticed)):**", ""]
        + Self.some(check.unnoticed, within: Self.leadBytes) { Self.listed($0) }
        + ["", "A change no test noticed is not proof of a missing test. Some changes cannot alter what the code does." + unknown]
    }
    // Some change was caught, and none was noticed by no test. The lines are those a change is listed for: one may have
    // been caught on fewer of them.
    if mutants.killed > 0 {
      let others = lines.changed - lines.withMutants
      return [
        "**A test caught \(changes(mutants.killed)) for \(ofLines(lines.withMutants)).**" + unknown
          + (others == 0 ? "" : " Nothing is said of the other \(Self.word(others, "line", "\(others) lines")).")
      ]
    }
    // Changes were listed, and none gave an answer.
    if mutants.total > 0 {
      return [
        (mutants.total == 1
          ? "**The 1 small change listed gave no answer:** it is"
          : "**None of the \(mutants.total) small changes listed gave an answer:** they are")
          + " not determinable, on \(ofLines(lines.notDeterminable))."
      ]
    }
    // No line that is counted changed.
    if lines.changed == 0 { return noLine }
    // No change was listed. That nothing was built for it is said below, under this check's own heading: here it could
    // stand right above what the other check says of its runs of the tests.
    let nothingListed =
      lines.blankOrComment == lines.changed
        ? "**\(Self.word(lines.changed, "The 1 \(one)", "Each of the \(lines.changed) \(many)")) is blank or starts with `//`, so no "
          + "small change was listed, and nothing is said here of whether a test would notice one.**"
        : "**No small change was listed on \(Self.word(lines.changed, "the 1 \(one)", "any of the \(lines.changed) \(many)")), "
          + "so nothing is said here of whether a test would notice one.**"
    return [([nothingListed] + [notCounted].compactMap { $0 }).joined(separator: " ")]
  }

  /// What is under the heading of the check that undoes the change.
  private func partWithoutTheChange() -> [String] {
    // What neither check looked at, for where this one gave no answer. Where no small change is listed the lead has said
    // what is not counted.
    let byNeither =
      (withEachLineChanged?.mutants.total ?? 0) == 0
      ? [] : ["Lines only removed and files that are not Swift are not judged here, and not counted below."]
    guard let check = withoutTheChange else { return [(["Not run."] + byNeither).joined(separator: " ")] }
    var out: [String] = []
    let tests = check.tests
    let passed =
      "With the change, \(tests.passedWithTheChange) of \(tests.withTheChange) "
      + Self.word(tests.withTheChange, "test", "tests") + " \(Self.word(tests.passedWithTheChange, "passes", "pass"))."
    switch check.result {
    case .testsNotice:
      let those = Self.word(tests.passedWithTheChange, "that 1", "those \(tests.passedWithTheChange)")
      out.append("**Tests fail without the change.** \(passed) Without it, of \(those) by name:")
      out.append("")
      out.append("- \(tests.failWithoutIt.count) \(Self.word(tests.failWithoutIt.count, "fails", "fail"))" + (tests.failWithoutIt.isEmpty ? "" : ":"))
      out += Self.names(tests.failWithoutIt)
      out.append(
        "- \(tests.notReportedWithoutIt) \(Self.word(tests.notReportedWithoutIt, "is", "are")) in no report of the tests, "
          + "which shows nothing either way")
    case .noTestNotices:
      out.append(
        "**No test fails without the change.** \(passed) Without it, "
          + Self.word(tests.passedWithTheChange, "it is reported again and did not fail.", "every one of them is reported again and none failed."))
    case .doesNotBuildWithoutIt:
      out.append("**Not shown this way.** Without the change the tests do not build, so none of them can say anything:")
      out.append("")
      out += check.buildErrors.prefix(3).map { "- " + Self.code($0, atMost: 140) }
    case .notDeterminable:
      out.append(Self.reasonLine("**Not determinable.** ", check.reason ?? "no reason was recorded"))
    }
    // The files that were kept, whatever the result. Of those that are no target's two at most are named.
    let (manifests, testFiles, apart) = (check.manifestsKept, check.testsKept, check.filesKeptOfNoTarget)
    let named = Self.files(apart, atMost: 2)
    let explained =
      "A file that is no target's is not undone, since what it is for is not known. If the code reads it, that part of the "
      + "change was not tried."
    if check.result != .notDeterminable {
      let all = check.filesUndone + check.filesKept + apart.count
      var files = "Files of the change undone for this: \(check.filesUndone) of \(all)."
      // A test that fails says so of all that was undone, and not which file or line of it the test is about.
      if check.result == .testsNotice {
        files += Self.word(
          check.filesUndone,
          " That file was undone as a whole, so this is not of each line.",
          " They were undone together, so this is of the change as a whole, and not of each file or line.")
      }
      if !apart.isEmpty {
        let parts =
          (testFiles.isEmpty ? [] : ["\(testFiles.count) of \(all) as tests"])
          + (manifests.isEmpty ? [] : ["\(manifests.count) of \(all) as manifests (\(Self.files(manifests, atMost: 5)))"])
        files += " Kept: " + parts.map { $0 + ", " }.joined() + (parts.isEmpty ? "" : "and ")
          + "\(apart.count) of \(all) as no target's: \(named). \(explained)"
      } else if !manifests.isEmpty {
        // A manifest that changed is always named, since nothing that changed in it was tried.
        files += Self.word(check.filesKept, " The other was kept: ", " The others were kept: ") + Self.manifests(manifests)
          + (testFiles.isEmpty ? "" : Self.word(testFiles.count, ", and a test", ", and tests"))
          + ". A manifest is not undone, so what changed in it was not tried."
      } else if !testFiles.isEmpty {
        files += Self.word(testFiles.count, " The other is a test, and was kept.", " The others are tests, and were kept.")
      }
      out += ["", ([files] + (check.result == .doesNotBuildWithoutIt ? byNeither : [])).joined(separator: " ")]
    } else {
      // For a change of comments alone the reason has said what there is to say of the files to undo, and a short receipt
      // stays short. The others are named, first those that are not Swift, in which the other check counts nothing.
      let left = check.reason == FailBeforeRun.commentsAlone ? [] : check.filesToUndo + check.filesNotSorted
      let notUndone = left.filter { !$0.hasSuffix(".swift") } + left.filter { $0.hasSuffix(".swift") }
      let parts =
        (manifests.isEmpty ? [] : [Self.manifests(manifests)])
        + (testFiles.isEmpty ? [] : [Self.word(testFiles.count, "the test file ", "the test files ") + Self.files(testFiles, atMost: 2)])
      var files: [String] = []
      if !notUndone.isEmpty { files.append("Not undone, as the check ended before that: \(Self.files(notUndone, atMost: 5)).") }
      if !parts.isEmpty { files.append("Kept: \(parts.joined(separator: ", and ")).") }
      if !files.isEmpty { files.append("What changed in \(Self.word(notUndone.count + check.filesKept, "it", "them")) is not judged here.") }
      files += byNeither
      if !files.isEmpty { out += ["", files.joined(separator: " ")] }
      if !apart.isEmpty {
        out.append("")
        out.append("\(apart.count) of the files of the change \(Self.word(apart.count, "is", "are")) no target's: \(named). \(explained)")
      }
    }
    return out
  }

  /// What is under the heading of the check that changes lines: how the changed lines divide, the counts, and what is
  /// not determinable. What the lead said is not said again, so that there may be nothing.
  private func partWithEachLineChanged() -> [String] {
    guard let check = withEachLineChanged else { return ["Not run."] }
    let (lines, mutants) = (check.lines, check.mutants)
    // With no such line there is nothing to count, and a list and two tables of noughts say less than the lead.
    guard lines.changed > 0 else { return [] }
    // Where no small change is listed, the lead has said what is not counted. Here the paragraph starts with the changed lines.
    let notCounted = mutants.total == 0 ? nil : Self.linesNotCounted(check)
    var paragraphs = [[([Self.divided(check)] + [notCounted].compactMap { $0 }).joined(separator: " ")]]

    // With no change listed that has said so, and two tables of noughts would say nothing more. With every change not
    // determinable they would give the same count twice and noughts for the rest, which one sentence says: the lead's
    // where the check judged, and this one where the lead gives the reason that nothing was judged.
    if mutants.total > 0 && mutants.notDeterminable == mutants.total {
      if !check.judged {
        paragraphs.append([
          Self.word(mutants.total, "It gave no answer", "None of them gave an answer")
            + ": \(mutants.total) of \(mutants.total) \(Self.word(mutants.total, "change is", "changes are")) not determinable, on "
            + "\(lines.notDeterminable) of \(lines.withMutants) \(Self.word(lines.withMutants, "line", "lines"))."
        ])
      }
    } else if mutants.total > 0 {
      paragraphs.append([
        "| Of those \(lines.withMutants) of \(lines.changed) lines | Lines |",
        "|---|---|",
        "| a test caught every change listed for the line | \(lines.proven) of \(lines.withMutants) |",
        "| no test noticed some change on the line | \(lines.unnoticed) of \(lines.withMutants) |",
        "| neither, and some change is not determinable | \(lines.notDeterminable) of \(lines.withMutants) |",
      ])
      paragraphs.append([
        "| Of the changes listed, \(mutants.total) in all | Changes |",
        "|---|---|",
        "| a test caught it | \(mutants.killed) of \(mutants.total) |",
        "| no test noticed it | \(mutants.survived + mutants.notReached) of \(mutants.total) |",
        "| not determinable | \(mutants.notDeterminable) of \(mutants.total) |",
      ])
    }
    if mutants.testedButNotReported > 0 {
      let (elsewhere, tried) = (mutants.testedButNotReported, mutants.total + mutants.testedButNotReported)
      paragraphs.append([
        "\(elsewhere) of the \(tried) \(Self.word(tried, "change", "changes")) tried "
          + Self.word(elsewhere, "was on a line that did not change, and is", "were on lines that did not change, and are")
          + " not among the \(mutants.total) of \(tried) counted here."
      ])
    }
    if !check.notDeterminable.isEmpty {
      let heading =
        "**Not determinable on \(check.notDeterminable.count) of \(lines.withMutants) \(Self.word(lines.withMutants, "line", "lines"))"
      // A reason that every change of the list has, those of lines past what is shown too, is given once with the
      // heading, and not again for each change. If it is the reason given above for nothing judged, it is pointed to,
      // also for one change alone, whose reason otherwise stands beside it.
      // Only a recorded reason is: a change with none is not said to share one, nor to have the one above, though the
      // words the receipt uses for "none" may be a recorded reason's too.
      let details = check.notDeterminable.flatMap(\.changes).map(\.detail)
      let recorded = details.compactMap { $0 }
      let shared = recorded.count == details.count && Set(recorded).count == 1 ? recorded.first : nil
      let isAbove = !check.judged && shared == check.reason
      if let shared, isAbove || details.count > 1 {
        paragraphs.append([
          isAbove
            ? heading + Self.word(details.count, ", for the reason above:**", ", each change for the reason above:**")
            : Self.reasonLine(heading + ", each change for one reason:** ", shared)
        ])
        paragraphs.append(Self.some(check.notDeterminable) { Self.listed($0, saying: false) })
      } else {
        paragraphs.append([heading + ":**"])
        paragraphs.append(Self.some(check.notDeterminable) { Self.listed($0) })
      }
    }
    return Array(paragraphs.joined(separator: [""]))
  }

  /// How the changed lines divide, in one paragraph: each count is of all the lines that changed. A line that is blank
  /// or starts with `//` is told by its text alone, and is not called a comment: in a string of several lines it is none.
  private static func divided(_ check: WithEachLineChanged) -> String {
    let (lines, mutants) = (check.lines, check.mutants)
    let start =
      "\(lines.changed) \(word(lines.changed, "changed line is", "changed lines are")) in Swift files of library, "
      + "executable and macro targets: "
      + "\(lines.blankOrComment) of \(lines.changed) \(word(lines.blankOrComment, "is blank or starts", "are blank or start")) with `//`; "
      + "\(lines.withoutMutants) of \(lines.changed) \(word(lines.withoutMutants, "is another line", "are other lines"))"
    // Where nothing was judged and nothing is listed, the mutation tool may not have been asked for its list, or may
    // have failed, so it is not said to have found nothing to change.
    if !check.judged && mutants.total == 0 {
      return start + ", for which no small change is given, since nothing was judged."
    }
    let of = "\(lines.withMutants) of \(lines.changed) \(word(lines.withMutants, "has", "have"))"
    let last: String
    switch mutants.total {
    case 0, 1: last = "\(of) a small change listed."
    default: last = "\(of) small changes listed, \(mutants.total) in all."
    }
    return start + " with no small change listed"
      + (lines.withoutMutants == 0 ? "" : ", which says nothing about \(word(lines.withoutMutants, "its", "their")) tests") + "; " + last
      + (check.noTestRun == true ? " Nothing was built for this check and no test was run." : "")
  }

  /// What is known of a change a test did not catch, in a reviewer's words.
  /// What a check recorded is quoted as a code span.
  static func said(of change: Change) -> String {
    switch (change.verdict, change.blockEntered, change.ranInBaseline) {
    case (.notDeterminable, _, _): return "not determinable: " + quoted(change.detail ?? "no reason recorded", atMost: 300)
    case (.notReached, false, _): return "no test enters the block this is in"
    case (.notReached, _, _):
      return "a test enters the block this is in, and with nothing changed no code on this line ran"
    case (_, _, true): return "no test fails; with nothing changed, code on this line ran"
    default: return "no test fails; a test enters the block this is in, and whether code on this line ran is not known"
    }
  }
}

// MARK: - For GitHub's diff

extension Receipt {
  private struct Sarif: Encodable {
    struct Run: Encodable {
      struct Tool: Encodable {
        struct Driver: Encodable {
          struct Rule: Encodable {
            struct Text: Encodable { let text: String }
            let id: String
            let shortDescription: Text
          }
          let name: String
          let rules: [Rule]
        }
        let driver: Driver
      }
      struct Result: Encodable {
        struct Message: Encodable { let text: String }
        struct Location: Encodable {
          struct Physical: Encodable {
            struct Artifact: Encodable {
              let uri: String
              let uriBaseId = "%SRCROOT%"
            }
            struct Region: Encodable { let startLine: Int }
            let artifactLocation: Artifact
            let region: Region
          }
          let physicalLocation: Physical
        }
        let ruleId: String
        let level: String
        let message: Message
        let locations: [Location]
      }
      let tool: Tool
      let results: [Result]
    }
    let schema = "https://json.schemastore.org/sarif-2.1.0.json"
    let version = "2.1.0"
    let runs: [Run]

    enum CodingKeys: String, CodingKey {
      case schema = "$schema"
      case version, runs
    }
  }

  /// Text as a SARIF message holds it plainly. Braces and square brackets
  /// have a meaning there, of a placeholder and of a link, and so does the
  /// backslash that takes it from them.
  static func sarifText(_ text: String) -> String {
    var out = ""
    for character in text {
      switch character {
      case "{": out += "{{"
      case "}": out += "}}"
      case "[", "]", "\\": out += "\\" + String(character)
      default: out.append(character.isNewline ? " " : character)
      }
    }
    return out
  }

  /// A file's path in the repository as a reference SARIF can resolve: a
  /// space, a `#` and whatever else a path may not hold as it is are encoded.
  static func sarifPath(_ path: String) -> String {
    var allowed = CharacterSet.urlPathAllowed
    allowed.remove(charactersIn: ";?#%")
    return path.addingPercentEncoding(withAllowedCharacters: allowed) ?? path
  }

  /// Every change a test did not catch, as SARIF 2.1.0, which GitHub shows
  /// as annotations in a diff: a warning for one no test noticed, a note for
  /// one that is not determinable. A change a test caught has no result.
  ///
  /// A result is placed on its line and not on a column. The column the
  /// mutation tool gives counts bytes, and SARIF counts UTF-16 units or code
  /// points; the two differ on any line with a character outside ASCII
  /// before the place. The column is in `receipt.json`.
  public func sarif() throws -> Data {
    typealias Run = Sarif.Run
    var results: [Run.Result] = []
    for line in (withEachLineChanged?.unnoticed ?? []) + (withEachLineChanged?.notDeterminable ?? []) {
      for change in line.changes {
        let unknown = change.verdict == .notDeterminable
        let what = "Changing '\(change.before)' to '\(change.after)'"
        let said =
          unknown
          ? "\(what) gave no answer: \(change.detail ?? "no reason recorded")."
          : "\(what): \(Self.said(of: change))."
        results.append(
          Run.Result(
            ruleId: change.verdict.rawValue, level: unknown ? "note" : "warning", message: .init(text: Self.sarifText(said)),
            locations: [
              .init(
                physicalLocation: .init(
                  artifactLocation: .init(uri: Self.sarifPath(line.path)), region: .init(startLine: line.line)))
            ]))
      }
    }
    let rules: [(Verdict, String)] = [
      (.survived, "A small change to this line made no test fail, though a test enters the block it is in."),
      (.notReached, "A small change to this line made no test fail, and no test is seen to run it."),
      (.notDeterminable, "A small change to this line gave no answer."),
    ]
    let sarif = Sarif(runs: [
      Run(
        tool: .init(
          driver: .init(name: "telltale", rules: rules.map { .init(id: $0.0.rawValue, shortDescription: .init(text: $0.1)) })),
        results: results)
    ])
    let encoder = JSONEncoder()
    encoder.outputFormatting = [.prettyPrinted, .sortedKeys, .withoutEscapingSlashes]
    return try encoder.encode(sarif) + Data("\n".utf8)
  }
}
