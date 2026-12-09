import Foundation

/// The four things that may be said about a mutant. How a mutant was killed
/// is not among them: SwiftMutator's labels for a failed test and for a
/// crash changed with its settings in the trial, so they are read as one.
public enum Verdict: String, Codable, Sendable, CaseIterable {
  /// Its code ran, and a test failed that passes without it.
  case killed
  /// Its code ran, and every test of the baseline ran and passed.
  case survived
  /// Its code did not run, in a run that was whole, in a build where the record of that works.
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
  case failedButNotRecordedAsRun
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
  /// Rule 2 of the plan, applied to one line of the results file.
  ///
  /// - Parameters:
  ///   - log: the mutant's own test log, if the tool kept one and it could be read.
  ///   - baseline: the tool's baseline log, from the same build.
  ///   - someMutantRan: whether any mutant of this run was recorded as having run,
  ///     which is what shows the record works in this build.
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
          .failedButNotRecordedAsRun, "a test failed, but the changed code is not recorded as having run")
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
      guard !log.anyFailure else {
        return .unknown(.testRunNotTheBaselines, "the tests are reported as passing, but its log holds a failure")
      }
      guard log.hasCounts(of: baseline) else {
        return .unknown(
          .testRunNotTheBaselines,
          "its log holds \(log.executed) tests where the baseline holds \(baseline.executed), or in other classes")
      }
      guard let activated = result.activated else {
        return .unknown(.unexpectedResult, "the result does not say whether the changed code ran")
      }
      if activated { return Judgement(.survived) }
      guard someMutantRan else {
        return .unknown(
          .recordOfRunningNotShownToWork,
          "the changed code is not recorded as having run, and no mutant in this build was, "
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
