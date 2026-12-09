import Foundation

/// What the two checks found for one commit, put together for a reviewer.
///
/// It gives no verdict on the change: it has no "passed" and no score.
/// Whether what it shows is enough is a policy's to say.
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
    public var filesKept: Int
    public var buildErrors: [String]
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
  }

  public struct Line: Codable, Sendable, Equatable {
    public var path: String
    public var line: Int
    public var text: String
    /// The changes that put the line where it is listed: those no test
    /// noticed, or those that are not determinable.
    public var changes: [Change]
  }

  /// How the changed lines of source files divide. Each number is a count
  /// of lines, and `changed` is what they are all out of.
  public struct Lines: Codable, Sendable, Equatable {
    public var changed = 0
    public var blankOrComment = 0
    /// Code on which nothing was tried.
    public var withoutMutants = 0
    public var withMutants = 0
    /// Of `withMutants`: every change tried on the line made a test fail.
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
    public var unnoticed: [Line]
    public var notDeterminable: [Line]
  }

  public var schema = "telltale.receipt/0"
  public var commit: String
  public var mergeBase: String
  public var testArguments: [String]
  public var withoutTheChange: WithoutTheChange?
  public var withEachLineChanged: WithEachLineChanged?

  /// Puts the two checks' outputs together. They have to be of one commit,
  /// one merge base and one set of test arguments.
  public init(mutants: MutantsReport?, failBefore: FailBeforeReport?) throws {
    guard mutants != nil || failBefore != nil else {
      throw Mismatch(description: "a receipt needs the output of at least one check")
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
        filesKept: $0.filesKept.count, buildErrors: $0.buildErrors)
    }
    withEachLineChanged = mutants.map(Self.lines(of:))
  }

  private static func lines(of report: MutantsReport) -> WithEachLineChanged {
    var lines = Lines()
    lines.changed = report.counts.lines.changedInSourceFiles
    lines.blankOrComment = report.counts.lines.blankOrComment
    lines.withoutMutants = report.counts.lines.withoutMutants
    lines.withMutants = report.counts.lines.withMutants
    var unnoticed: [Line] = []
    var notDeterminable: [Line] = []
    for file in report.files {
      for line in file.lines {
        func changes(_ wanted: Set<Verdict>) -> [Change] {
          line.mutants.filter { wanted.contains($0.verdict) }.map {
            Change(
              column: $0.column, before: $0.before, after: $0.after, verdict: $0.verdict, reason: $0.reason,
              detail: $0.detail, blockEntered: $0.blockEntered, ranInBaseline: $0.ranInBaseline)
          }
        }
        // A line is as its worst change: unnoticed before not determinable, and that before proven.
        let missed = changes([.survived, .notReached])
        let unknown = changes([.notDeterminable])
        if !missed.isEmpty {
          lines.unnoticed += 1
          unnoticed.append(Line(path: file.path, line: line.line, text: line.text, changes: missed))
        } else if !unknown.isEmpty {
          lines.notDeterminable += 1
          notDeterminable.append(Line(path: file.path, line: line.line, text: line.text, changes: unknown))
        } else {
          lines.proven += 1
        }
      }
    }
    return WithEachLineChanged(
      judged: report.status == .judged, reason: report.reason, lines: lines, mutants: report.counts.mutants,
      coverageRead: report.coverage?.read ?? false, unnoticed: unnoticed, notDeterminable: notDeterminable)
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

  /// Code in a Markdown line: in backticks, with a backtick of its own
  /// replaced, and cut to a length that leaves the line readable.
  private static func code(_ text: String, atMost limit: Int = 90) -> String {
    let plain = text.replacingOccurrences(of: "`", with: "'")
    return "`" + (plain.count > limit ? plain.prefix(limit - 1) + "…" : plain) + "`"
  }

  /// A line of the summary, broken at spaces where it is longer than a
  /// screen is wide. What follows the break is indented to stay in its list
  /// item. A table's row is left whole.
  private static func wrapped(_ line: String, width: Int = 150) -> [String] {
    guard line.count > width, !line.hasPrefix("|") else { return [line] }
    let lead = line.prefix { $0 == " " }
    let indent = String(lead) + (line.dropFirst(lead.count).hasPrefix("- ") ? "  " : "")
    var out: [String] = []
    var current = ""
    for word in line.split(separator: " ", omittingEmptySubsequences: false) {
      if !current.isEmpty, current.count + 1 + word.count > width {
        out.append(current)
        current = indent + word
      } else {
        current += (current.isEmpty ? "" : " ") + word
      }
    }
    return out + [current]
  }

  private static func some<T>(_ items: [T], _ line: (T) -> [String], more: (Int) -> String) -> [String] {
    var out = items.prefix(shown).flatMap(line)
    if items.count > shown { out.append(more(items.count - shown)) }
    return out
  }

  /// A summary for a reviewer, in Markdown, meant to fit on one screen.
  public func markdown() -> String {
    var out = ["# Receipt for \(commit.prefix(9)), against \(mergeBase.prefix(9))", ""]
    out.append("Tests were run with " + Self.code((["swift", "test"] + testArguments).joined(separator: " "), atMost: 400) + ".")
    out.append("")

    out.append("## Without the change")
    out.append("")
    if let check = withoutTheChange {
      let tests = check.tests
      let succeeded = "\(tests.passedWithTheChange) of \(tests.withTheChange) tests succeed with the change."
      switch check.result {
      case .testsNotice:
        out.append("**The tests notice the change.** \(succeeded) Without it, of those \(tests.passedWithTheChange):")
        out.append("")
        out.append("- \(tests.failWithoutIt.count) \(tests.failWithoutIt.count == 1 ? "fails" : "fail")" + (tests.failWithoutIt.isEmpty ? "" : ":"))
        out += tests.failWithoutIt.prefix(5).map { "  - " + Self.code($0) }
        if tests.failWithoutIt.count > 5 { out.append("  - and \(tests.failWithoutIt.count - 5) more") }
        out.append(
          "- \(tests.cutShortWithoutIt.count) \(tests.cutShortWithoutIt.count == 1 ? "is" : "are") cut short, as by a crash"
            + (tests.cutShortWithoutIt.isEmpty ? "" : ":"))
        out += tests.cutShortWithoutIt.prefix(5).map { "  - " + Self.code($0) }
        if tests.cutShortWithoutIt.count > 5 { out.append("  - and \(tests.cutShortWithoutIt.count - 5) more") }
        out.append("- \(tests.notRunWithoutIt) \(tests.notRunWithoutIt == 1 ? "does" : "do") not run, which shows nothing either way")
      case .noTestNotices:
        out.append(
          "**No test notices the change.** \(succeeded) Without it, every one of them ran and none failed.")
      case .doesNotBuildWithoutIt:
        out.append("**Not shown this way.** Without the change the tests do not build, so none of them can say anything:")
        out.append("")
        out += check.buildErrors.prefix(3).map { "- " + Self.code($0) }
      case .notDeterminable:
        out.append("**Not determinable.** \(check.reason ?? "No reason was recorded.")")
      }
      out.append("")
      out.append(
        "Files of the change undone for this: \(check.filesUndone) of \(check.filesUndone + check.filesKept). The others are "
          + "tests and manifests, and were kept.")
    } else {
      out.append("Not run.")
    }
    out.append("")

    out.append("## With each changed line changed")
    out.append("")
    guard let check = withEachLineChanged else {
      out.append("Not run.")
      return out.flatMap { Self.wrapped($0) }.joined(separator: "\n") + "\n"
    }
    if !check.judged {
      out.append("**Nothing was judged.** \(check.reason ?? "No reason was recorded.")")
      out.append("")
    }
    let (lines, mutants) = (check.lines, check.mutants)
    out.append("\(lines.changed) lines were added or changed in source files:")
    out.append("")
    out.append("- \(lines.blankOrComment) of \(lines.changed) are blank or a comment;")
    out.append("- on \(lines.withoutMutants) of \(lines.changed) nothing was tried, which says nothing about their tests;")
    out.append("- on \(lines.withMutants) of \(lines.changed) a small change was made, to see whether a test fails.")
    out.append("")
    out.append("| Of those \(lines.withMutants) of \(lines.changed) lines | Lines | Changes tried |")
    out.append("|---|---|---|")
    out.append("| a test failed for every change | \(lines.proven) of \(lines.withMutants) | \(mutants.killed) of \(mutants.total) |")
    out.append(
      "| no test noticed a change | \(lines.unnoticed) of \(lines.withMutants) | \(mutants.survived + mutants.notReached) of \(mutants.total) |")
    out.append("| not determinable | \(lines.notDeterminable) of \(lines.withMutants) | \(mutants.notDeterminable) of \(mutants.total) |")
    out.append("")

    if !check.unnoticed.isEmpty {
      out.append("**No test noticed a change on \(check.unnoticed.count) of \(lines.withMutants) lines:**")
      out.append("")
      out += Self.some(check.unnoticed) { line in
        ["- \(line.path):\(line.line) " + Self.code(line.text)]
          + line.changes.map { change in
            "  - " + Self.code(change.before) + " to " + Self.code(change.after) + ": " + Self.said(of: change)
          }
      } more: { "- and \($0) more lines, in `receipt.json`" }
      out.append("")
      out.append("A change no test noticed is not proof of a missing test. Some changes cannot alter what the code does.")
      out.append("")
    }
    if !check.notDeterminable.isEmpty {
      out.append("**Not determinable on \(check.notDeterminable.count) of \(lines.withMutants) lines:**")
      out.append("")
      out += Self.some(check.notDeterminable) { line in
        ["- \(line.path):\(line.line) " + Self.code(line.text)]
          + line.changes.map { "  - " + Self.code($0.before) + " to " + Self.code($0.after) + ": " + ($0.detail ?? "no reason recorded") }
      } more: { "- and \($0) more lines, in `receipt.json`" }
      out.append("")
    }
    return out.flatMap { Self.wrapped($0) }.joined(separator: "\n") + "\n"
  }

  /// What is known of a change no test noticed, in a reviewer's words.
  static func said(of change: Change) -> String {
    switch (change.verdict, change.blockEntered, change.ranInBaseline) {
    case (.notReached, false, _): return "no test runs the block this is in"
    case (.notReached, _, _): return "a test enters the block this is in, and none runs code on this line"
    case (_, _, true): return "a test runs code on this line, and none fails"
    default: return "a test enters the block this is in, and none fails; whether one runs code on this line is not known"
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
            struct Artifact: Encodable { let uri: String }
            struct Region: Encodable {
              let startLine: Int
              let startColumn: Int
            }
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

  /// The changes no test noticed, and those not determinable, as SARIF
  /// 2.1.0, which GitHub shows as annotations in a diff. A change a test
  /// caught has no result.
  public func sarif() throws -> Data {
    typealias Run = Sarif.Run
    var results: [Run.Result] = []
    func add(_ lines: [Line]) {
      for line in lines {
        for change in line.changes {
          let unknown = change.verdict == .notDeterminable
          let what = "Changing " + Self.code(change.before) + " to " + Self.code(change.after)
          results.append(
            Run.Result(
              ruleId: change.verdict.rawValue, level: unknown ? "note" : "warning",
              message: .init(
                text: unknown
                  ? "\(what) could not be tried: \(change.detail ?? "no reason recorded")."
                  : "\(what) made no test fail: \(Self.said(of: change))."),
              locations: [
                .init(
                  physicalLocation: .init(
                    artifactLocation: .init(uri: line.path), region: .init(startLine: line.line, startColumn: change.column)))
              ]))
        }
      }
    }
    add(withEachLineChanged?.unnoticed ?? [])
    add(withEachLineChanged?.notDeterminable ?? [])
    let rules: [(Verdict, String)] = [
      (.survived, "A small change to this line made no test fail, though a test enters the block it is in."),
      (.notReached, "No test runs this code."),
      (.notDeterminable, "A small change to this line could not be tried."),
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
