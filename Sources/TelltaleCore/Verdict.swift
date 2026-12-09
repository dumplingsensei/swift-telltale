import Foundation

/// The four things that may be said about a mutant. How a mutant was killed
/// is not among them: SwiftMutator's labels for a failed test and for a
/// crash changed with its settings in the trial, so they are read as one.
/// What a kill does need is in `Judge`.
public enum Verdict: String, Codable, Sendable, CaseIterable {
  /// The block it is in was entered, and a test failed that passes without it.
  case killed
  /// The block it is in was entered, and every test of the baseline ran and
  /// passed. The tool's record is of the statement list its switch wraps,
  /// often a whole function body, so this does not say the changed
  /// expression itself ran: a return above it can leave it unrun.
  case survived
  /// The block it is in was not entered, in a run that was whole, in a
  /// build where the record of that works. This is the tool's one strong
  /// signal about what ran.
  case notReached
  /// Anything else. The reason says what.
  case notDeterminable
}

/// Why a mutant is not determinable. The raw values are part of the output.
public enum Reason: String, Codable, Sendable {
  case timedOut
  case doesNotCompile
  case leftOutWithItsLine
  case buildError
  case noResult
  case moreThanOneResult
  case sharesItsSwitch
  case failedButNotRecordedAsRun
  case noBaselineTestFailed
  case testRunNotTheBaselines
  case recordOfRunningNotShownToWork
  case unexpectedResult
  case runNotUsable
}

public struct Judgement: Equatable, Sendable {
  public let verdict: Verdict
  public let reason: Reason?
  public let detail: String?

  public init(_ verdict: Verdict, _ reason: Reason? = nil, _ detail: String? = nil) {
    self.verdict = verdict
    self.reason = reason
    self.detail = detail
  }

  public static func unknown(_ reason: Reason, _ detail: String) -> Judgement {
    Judgement(.notDeterminable, reason, detail)
  }
}

public enum Judge {
  /// Rule 2 of the plan, applied to one line of the results file and the
  /// log of that mutant's test run.
  ///
  /// The tool's word is not taken for an outcome. A kill needs a test of the
  /// baseline that failed, or was cut short, in the mutant's own log. A pass
  /// needs every test of the baseline, by name, with the outcome it had.
  ///
  /// - Parameters:
  ///   - log: the mutant's own test log, if the tool kept one and it could be read.
  ///   - baseline: the tool's baseline log, from the same build.
  ///   - someMutantRan: whether a mutant of this run that was itself judged
  ///     killed or survived was recorded as having run, which is what shows
  ///     the record works in this build.
  public static func judge(
    _ result: ToolResult, log: TestLog?, baseline: TestLog, someMutantRan: Bool, timeoutSeconds: Double?
  ) -> Judgement {
    if result.isRerun {
      return .unknown(.unexpectedResult, "the result comes from a rerun or an earlier run, which was not asked for")
    }
    switch result.outcome {
    case "failed", "runtimeError":
      guard result.activated == true else {
        return .unknown(
          .failedButNotRecordedAsRun, "a test run failed, but the changed code is not recorded as having run")
      }
      guard let log else {
        return .unknown(.noBaselineTestFailed, "the log of its test run is missing or could not be read")
      }
      // How the run ended has to fit a failure: not at the time limit, and not by itself with status 0.
      let endings = ["exited", "stoppedAtFailedTest", "stoppedAtCrash"]
      let exitedBadly = result.exitStatus.map { $0 != 0 } ?? false
      guard let endedBy = result.endedBy, endings.contains(endedBy), endedBy != "exited" || exitedBadly else {
        return .unknown(
          .unexpectedResult,
          "the tool reports a failed run that ended by \(result.endedBy ?? "nothing it names"), which does not fit")
      }
      // A name counts only if every test of that name passed in the baseline: Swift Testing does not
      // print the suite, so a name can stand for more than one test.
      let notPassedBefore = Set(baseline.cases.filter { $0.outcome != .passed }.map(\.name))
      let passedBefore = Set(baseline.cases.map(\.name)).subtracting(notPassedBefore)
      let failed = log.cases.contains { $0.outcome == .failed && passedBefore.contains($0.name) }
      let cutShort = log.unfinished.contains { passedBefore.contains($0) }
      guard failed || cutShort else {
        return .unknown(
          .noBaselineTestFailed,
          "the test run failed, but its log names no test of the baseline that failed or was cut short")
      }
      return Judgement(.killed)

    case "passed":
      guard result.endedBy == "exited", result.exitStatus == 0 else {
        return .unknown(
          .testRunNotTheBaselines,
          "the tests are reported as passing, but the run did not end by itself with status 0")
      }
      guard let log else {
        return .unknown(.testRunNotTheBaselines, "the log of its test run is missing or could not be read")
      }
      guard log.isWholeRun(of: baseline) else {
        return .unknown(
          .testRunNotTheBaselines,
          "the tests are reported as passing, but its log does not hold every test of the baseline, "
            + "each with the outcome it had (\(log.cases.count) tests named, the baseline has \(baseline.cases.count))")
      }
      guard let activated = result.activated else {
        return .unknown(.unexpectedResult, "the result does not say whether the changed code ran")
      }
      if activated { return Judgement(.survived) }
      guard someMutantRan else {
        return .unknown(
          .recordOfRunningNotShownToWork,
          "the changed code is not recorded as having run, and no mutant judged in this build was, "
            + "so the record is not shown to work")
      }
      return Judgement(.notReached)

    case "timeout":
      let limit = timeoutSeconds.map { " of \(Int($0.rounded())) s" } ?? ""
      return .unknown(.timedOut, "its test run was stopped at the time limit\(limit)")

    case "buildError":
      return .unknown(.buildError, "the tool reports a build error for it")

    default:
      return .unknown(.unexpectedResult, "the tool reports an outcome this version does not know: \(result.outcome)")
    }
  }
}
