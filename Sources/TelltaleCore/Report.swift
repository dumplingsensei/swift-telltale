import Foundation

/// What `telltale mutants` found. This is the engine's output, not a receipt
/// format: Phase 2 decides what a reviewer is shown.
///
/// The wrapper puts no path of this machine and no host name into it: where
/// a message from the compiler or an argument of the user's holds the work
/// folder, the project folder, the home folder or the host name, that part is
/// replaced. A path elsewhere that the user passes as a test argument is kept.
public struct MutantsReport: Codable, Sendable, Equatable {
  public enum Status: String, Codable, Sendable {
    /// Mutants were judged. Some may still be not determinable, one by one. Also the status of a change
    /// with no mutant to judge, for which nothing was built and no test was run: `baseline` is then
    /// absent. `attempts` is empty if the tool was not asked for its list, since the change has no line in
    /// a source file or alters source files in blank and comment lines alone, and it has one entry,
    /// `noMutants`, if the tool's list held nothing on a changed line.
    case judged
    /// No mutant was judged. `reason` says why.
    case nothingJudged
  }

  public struct Tool: Codable, Sendable, Equatable {
    public var name = "SwiftMutator"
    /// The commit of the tool this wrapper was tried against. Nothing checks
    /// that the executable that ran was built from it.
    public var triedAgainstCommit = "29ed9407"
    /// The version the executable reports for itself.
    public var version: String?
    /// The SHA-256 of the executable that ran, computed by the wrapper.
    public var executableSHA256: String?
  }

  public struct Baseline: Codable, Sendable, Equatable {
    /// Tests named with an outcome in the run of the unchanged project.
    public var tests: Int
    public var skipped: Int
    /// Whether the build with every switch in it, and no mutant selected, ran the same tests with the same outcomes.
    public var sameInInstrumentedBuild: Bool?
  }

  public struct Attempt: Codable, Sendable, Equatable {
    public struct LeftOut: Codable, Sendable, Equatable {
      public var path: String
      public var line: Int
    }
    /// Lines left out of this attempt because an earlier build failed at a mutant on them.
    public var linesLeftOut: [LeftOut]
    /// `ran`, `noMutants`, `buildFailed` or `failed`, or `timeLimit` if the time limit of the whole check ended it.
    public var ended: String
    public var detail: String?
  }

  public struct Counts: Codable, Sendable, Equatable {
    public struct Lines: Codable, Sendable, Equatable {
      /// Lines the change added or changed in Swift files of library, executable and macro targets.
      public var changedInSourceFiles = 0
      /// Of those, lines that are blank or start with `//`, by their text alone.
      public var blankOrComment = 0
      public var withMutants = 0
      /// Code lines no mutant was made for. This says nothing about their tests.
      public var withoutMutants = 0
      public var changedInTestFiles = 0
      public var changedInOtherSwiftFiles = 0
    }
    public struct Mutants: Codable, Sendable, Equatable {
      public var total = 0
      public var killed = 0
      public var survived = 0
      public var notReached = 0
      public var notDeterminable = 0
      /// Mutants the tool tested that are not in `total`, because the line
      /// it records them at did not change: that line reads the same as one
      /// that did (see `Offer`), or the mutant's code covers a changed line
      /// and is recorded at another. A removed call is recorded where it
      /// ends, and most others where they start. They are tested only if
      /// some mutant is recorded at a changed line; if none is, the tool is
      /// not run and this is 0.
      public var testedButNotReported = 0
    }
    public var lines = Lines()
    public var mutants = Mutants()
  }

  /// The line a removed call starts on.
  public struct Start: Codable, Sendable, Equatable {
    public var line: Int
    public var text: String
  }

  public struct Mutant: Codable, Sendable, Equatable {
    public var column: Int
    public var mutationOperator: String
    public var before: String
    public var after: String
    public var verdict: Verdict
    public var reason: Reason?
    public var detail: String?
    /// What the tool recorded in the mutant's own test run: whether the
    /// block its switch wraps was entered. Absent if the tool recorded
    /// nothing or the mutant has no one result. A "not reached" with this
    /// false rests on the tool's record. One with this true rests on
    /// coverage, which is the weaker of the two: see `ranInBaseline`.
    public var blockEntered: Bool?
    /// Whether code on the line it is listed under ran in the unchanged project's
    /// test run, by coverage: true if any did, false if none did. Absent if
    /// coverage was not read, has no count for part of the line, or was not
    /// used for this file. True says something on the line ran, not that
    /// the mutant's own code did. False is not given where the code
    /// around the line may run at another time than it is written in, as
    /// far as a test on the text can tell (see `Coverage.lineRan`).
    public var ranInBaseline: Bool?
    /// For a removed call that starts on an earlier line than the one it is
    /// listed under, which is the line it ends on: where it starts. Absent
    /// for every other mutant, and where the start could not be read from
    /// the file (see `RemovedCall`).
    public var startsOn: Start?
  }

  /// What became of the line coverage of the unchanged project's test run.
  public struct CoverageNote: Codable, Sendable, Equatable {
    public struct NotUsed: Codable, Sendable, Equatable {
      public var path: String
      public var why: String
    }
    /// Whether the coverage file was found and read.
    public var read: Bool
    public var whyNot: String?
    /// Files whose coverage contradicted what their mutants showed, and so was not used.
    public var filesNotUsed: [NotUsed] = []
  }

  public struct Line: Codable, Sendable, Equatable {
    public var line: Int
    public var text: String
    public var mutants: [Mutant]
  }

  public struct File: Codable, Sendable, Equatable {
    public var path: String
    public var changedLines: Int
    public var lines: [Line]
    /// Changed code lines with no mutant, as inclusive ranges.
    public var linesWithoutMutants: [[Int]]
    /// The lines of the file, from 1, changed or not, that hold the text `muter:disable`. Absent if none does. A comment
    /// that starts with it, as one of `muter:disable-next-line` does too, tells the mutation tool to list no mutant for
    /// some of the code, and the tool does not say that it left any out. This is a rule on the text, since there is no
    /// parser here: it finds a string or a sentence that only names the word too, and what a comment covers is not known.
    public var muterDisable: [Int]?
  }

  public var schema = "telltale.mutants/0"
  public var status: Status
  public var reason: String?
  public var commit: String
  public var mergeBase: String
  public var testArguments: [String]
  public var tool = Tool()
  public var baseline: Baseline?
  public var coverage: CoverageNote?
  public var attempts: [Attempt] = []
  public var counts = Counts()
  public var files: [File] = []
  /// True where the time limit ended the run before the changed files were sorted, so that which of the changed
  /// lines are of source files is not known. Every count is then 0 for want of an answer, and no file is listed.
  /// Absent otherwise.
  public var linesNotCounted: Bool?

  /// Whether the run ended before anything was built, so that no test was run.
  ///
  /// A run that judged has a baseline if it built one. One that judged nothing has none either way, and is
  /// known by its attempts: a first list that failed, or that the time limit ended or came before, is recorded
  /// there, and a baseline that failed, or that the limit ended, is not.
  public var nothingWasBuilt: Bool { baseline == nil && (status == .judged || !attempts.isEmpty) }

  public func json() throws -> Data {
    let encoder = JSONEncoder()
    encoder.outputFormatting = [.prettyPrinted, .sortedKeys, .withoutEscapingSlashes]
    return try encoder.encode(self) + Data("\n".utf8)
  }

  /// A summary for a terminal. Every count is given with what it is a count of.
  public func summary() -> String {
    var out: [String] = []
    out.append("Changed-line mutation at \(commit.prefix(9)), against merge base \(mergeBase.prefix(9))")
    out.append("")
    if status == .nothingJudged {
      out.append("No mutant was judged: \(reason ?? "no reason recorded").")
      out.append("")
    }
    let lines = counts.lines
    if linesNotCounted == true {
      // The reason of a check that had no time left says this itself.
      let isSaid = reason?.hasSuffix("nothing was built and no test was run") == true
      if nothingWasBuilt && !isSaid { out.append("Nothing was built and no test was run.") } else { out.removeLast() }
      return out.joined(separator: "\n") + "\n"
    }
    if nothingWasBuilt {
      let why =
        status == .nothingJudged ? "The run ended before the unchanged project was built"
        : lines.changedInSourceFiles == 0 ? "No line was added or changed in a Swift file of a library, executable or macro target"
        : attempts.isEmpty ? "The change alters Swift files of library, executable and macro targets in blank and comment lines alone"
        : "The mutation tool lists no mutant on a line added or changed in a Swift file of a library, executable or macro target"
      out.append("\(why), so nothing was built, no test was run and no line was tried.")
    }
    out.append("Lines added or changed in Swift files of library, executable and macro targets: \(lines.changedInSourceFiles)")
    out.append("  blank, or starts with //:  \(lines.blankOrComment)")
    if status == .nothingJudged && counts.mutants.total == 0 {
      // The tool may not have been asked for its list, or may have failed, so it is not said to have made none.
      out.append("  code:                      \(lines.withoutMutants)  (no mutant is given for them, since nothing was judged)")
    } else {
      out.append("  with at least one mutant:  \(lines.withMutants)")
      out.append("  code, but no mutant made:  \(lines.withoutMutants)  (says nothing about their tests)")
    }
    if lines.changedInTestFiles + lines.changedInOtherSwiftFiles > 0 {
      out.append(
        "  not counted: \(lines.changedInTestFiles) in test files, \(lines.changedInOtherSwiftFiles) in other Swift files"
      )
    }
    let leavingOut = files.flatMap { file in (file.muterDisable ?? []).map { "\(file.path):\($0)" } }
    if !leavingOut.isEmpty {
      // As in the receipt, none can be missing where no line is code, or where there may have been no list.
      let mayBeMissing = lines.blankOrComment < lines.changedInSourceFiles && (status == .judged || counts.mutants.total > 0)
      out.append(
        (mayBeMissing ? "Mutants may be missing: " : "") + "muter:disable is at " + leavingOut.prefix(3).joined(separator: " ")
          + (leavingOut.count > 3 ? " and \(leavingOut.count - 3) more of these \(leavingOut.count)" : "")
          + ". A comment that starts with it tells the mutation tool to list no mutant for some of the code in its file.")
    }
    out.append("")
    let mutants = counts.mutants
    // With nothing judged and nothing listed, noughts would read as the count of a list that was made.
    if status == .judged || mutants.total > 0 {
      out.append("Mutants on those lines: \(mutants.total)")
      out.append("  killed            \(mutants.killed)  a test failed when the code was changed")
      out.append("  survived          \(mutants.survived)  a test entered the block it is in, and every test still passed")
      out.append("  not reached       \(mutants.notReached)  no test entered the block it is in, or none ran its line")
      out.append("  not determinable  \(mutants.notDeterminable)")
      if let coverage, !coverage.read {
        out.append("  Coverage was not read (\(coverage.whyNot ?? "no reason recorded")), so a survivor may be a change no test ran.")
      }
      for file in coverage?.filesNotUsed ?? [] {
        out.append("  Coverage of \(file.path) was not used: \(file.why).")
      }
      if mutants.testedButNotReported > 0 {
        out.append(
          "  (\(mutants.testedButNotReported) more were tested at a line that did not change, and are not reported)"
        )
      }
    }

    func list(_ title: String, _ verdict: Verdict) {
      var rows: [String] = []
      for file in files {
        for line in file.lines {
          for mutant in line.mutants where mutant.verdict == verdict {
            let lines = mutant.startsOn.map { ", lines \($0.line) to \(line.line)" } ?? ""
            var row = "  \(file.path):\(line.line):\(mutant.column)\(lines)  \(mutant.before) → \(mutant.after)"
            if let detail = mutant.detail { row += "\n      \(detail)" }
            rows.append(row)
          }
        }
      }
      guard !rows.isEmpty else { return }
      out.append("")
      out.append(title)
      out.append(contentsOf: rows)
    }
    if status == .judged {
      list("Changes no test noticed:", .survived)
      list("Changes no test ran:", .notReached)
      list("Not determinable:", .notDeterminable)
      if mutants.survived > 0 {
        out.append("")
        out.append(
          "A change that no test noticed is not proof of a missing test: some changes cannot alter what the code does."
        )
        let unknown = files.flatMap(\.lines).flatMap(\.mutants).filter { $0.verdict == .survived && $0.ranInBaseline != true }.count
        if unknown > 0 {
          out.append(
            "For \(unknown) of them nothing says a test ran the changed line: only that the block around it was entered.")
        }
      }
    }
    for (index, attempt) in attempts.enumerated() where !["ran", "noMutants", "timeLimit"].contains(attempt.ended) {
      out.append("")
      // What ended the last attempt can be the reason that nothing was judged, which is given above.
      let isAbove = status == .nothingJudged && attempt.detail != nil && attempt.detail == reason
      out.append("Attempt \(index + 1) ended with \(attempt.ended)" + (isAbove ? ", for the reason above." : ": \(attempt.detail ?? "")"))
    }
    return out.joined(separator: "\n") + "\n"
  }
}
