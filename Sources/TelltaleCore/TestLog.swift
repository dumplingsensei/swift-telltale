import Foundation

/// What the console output of a test run says was run.
///
/// It reads XCTest's `Test Case` lines and Swift Testing's `Test … passed`
/// lines, test by test, and the totals each library prints, which have to
/// agree with them. Runs are compared by the names and outcomes of their
/// tests, never by a count alone.
///
/// SwiftMutator drops the test-by-test lines from a mutant's log unless the
/// test command sets a verbosity, so the wrapper always passes `--verbose`.
///
/// Two things a log does not give. Swift Testing prints a test's name and
/// not its suite, so two tests of one name in different suites are one name
/// twice: they are told apart by how often the name occurs, not by which is
/// which. And the arguments of a parameterised Swift Testing test are not
/// read: such a test is one name with one outcome.
public struct TestLog: Equatable, Sendable {
  public enum Outcome: String, Codable, Sendable, Comparable {
    case passed, failed, skipped
    public static func < (a: Outcome, b: Outcome) -> Bool { a.rawValue < b.rawValue }
  }

  public struct Case: Hashable, Sendable, Comparable {
    public let name: String
    public let outcome: Outcome

    public init(name: String, outcome: Outcome) {
      self.name = name
      self.outcome = outcome
    }

    public static func < (a: Case, b: Case) -> Bool { (a.name, a.outcome) < (b.name, b.outcome) }
  }

  /// Every test named with an outcome, sorted.
  public var cases: [Case] = []
  /// Every test named as started, sorted.
  public var started: [String] = []
  /// How many of `cases` are XCTest's, and how many Swift Testing's.
  public var xctestCases = 0
  public var swiftTestingCases = 0
  /// The sum of XCTest's `Executed N tests` under each test class.
  public var xctestExecuted = 0
  /// The same sums one and two levels up, under each bundle and under each
  /// `All tests` or `Selected tests`. Nil if the log holds no suite of that
  /// level. They repeat the classes' numbers, and have to.
  public var xctestExecutedInBundles: Int?
  public var xctestExecutedInAll: Int?
  /// The sum of Swift Testing's `Test run with N tests`.
  public var swiftTestingTests = 0
  /// A suite or a run at any level said it failed, or counted a failure.
  public var totalsReportFailure = false

  public init() {}

  public var anyFailure: Bool {
    totalsReportFailure || cases.contains { $0.outcome == .failed }
  }

  /// The tests' own lines and the libraries' totals count the same tests.
  /// A log where they do not is not one to rely on.
  public var countsMatchCases: Bool {
    xctestCases == xctestExecuted && (xctestExecutedInBundles ?? xctestCases) == xctestCases
      && (xctestExecutedInAll ?? xctestCases) == xctestCases && swiftTestingCases == swiftTestingTests
  }

  /// Tests that started and have no outcome, as when the process died in one.
  public var unfinished: [String] {
    var finished: [String: Int] = [:]
    for testCase in cases { finished[testCase.name, default: 0] += 1 }
    var result: [String] = []
    for name in started {
      if let left = finished[name], left > 0 {
        finished[name] = left - 1
      } else {
        result.append(name)
      }
    }
    return result
  }

  /// A whole run, and the same one: every test finished, nothing failed, the
  /// totals agree with the tests, and the tests are `other`'s by name and outcome.
  public func isWholeRun(of other: TestLog) -> Bool {
    !anyFailure && countsMatchCases && unfinished.isEmpty && cases == other.cases
  }

  public static func parse(_ raw: String) -> TestLog {
    let caseFinished = #/Test Case '(.+?)' (passed|failed|skipped) \(/#
    let caseStarted = #/Test Case '(.+?)' started\./#
    let suiteFinished = #/Test Suite '(.+?)' (passed|failed) at /#
    let executedLine =
      #/Executed (\d+) tests?, with (?:(\d+) tests? skipped and )?(\d+) failures? \((\d+) unexpected\)/#
    let runFinished = #/Test run with (\d+) tests? in \d+ suites? (passed|failed) after /#
    let testFinished = #/\bTest (.+?) (passed|failed) after /#
    let testSkipped = #/\bTest (.+?) skipped[.:]/#
    let testStarted = #/\bTest (.+?) started\./#
    let caseCount = #/ with \d+ test cases?$/#  // what Swift Testing adds to a parameterised test's name when it ends

    var log = TestLog()
    var openSuite: (name: String, failed: Bool)?

    for line in raw.withoutColour.lines {
      if let match = line.firstMatch(of: caseFinished) {
        log.cases.append(Case(name: String(match.1), outcome: Outcome(rawValue: String(match.2))!))
        log.xctestCases += 1
      } else if let match = line.firstMatch(of: caseStarted) {
        log.started.append(String(match.1))
      } else if let match = line.firstMatch(of: suiteFinished) {
        openSuite = (String(match.1), match.2 == "failed")
        if match.2 == "failed" { log.totalsReportFailure = true }
      } else if let match = line.firstMatch(of: executedLine) {
        defer { openSuite = nil }
        if (Int(match.3) ?? 0) > 0 { log.totalsReportFailure = true }
        guard let suite = openSuite else { continue }
        let executed = Int(match.1) ?? 0
        if suite.name == "All tests" || suite.name == "Selected tests" {
          log.xctestExecutedInAll = (log.xctestExecutedInAll ?? 0) + executed
        } else if suite.name.hasSuffix(".xctest") {
          log.xctestExecutedInBundles = (log.xctestExecutedInBundles ?? 0) + executed
        } else {
          log.xctestExecuted += executed
        }
      } else if line.contains("Test Suite '") || line.contains("Test Case '") {
        continue  // other XCTest lines, which Swift Testing's patterns must not read
      } else if let match = line.firstMatch(of: runFinished) {
        log.swiftTestingTests += Int(match.1) ?? 0
        if match.2 == "failed" { log.totalsReportFailure = true }
      } else if line.contains("Test run ") || line.contains("Test case ") {
        continue  // "Test run started.", and the lines for one argument of a parameterised test
      } else if let match = line.firstMatch(of: testFinished) {
        let name = String(match.1).replacing(caseCount, with: "")
        log.cases.append(Case(name: name, outcome: Outcome(rawValue: String(match.2))!))
        log.swiftTestingCases += 1
      } else if let match = line.firstMatch(of: testSkipped) {
        log.cases.append(Case(name: String(match.1), outcome: .skipped))
        log.swiftTestingCases += 1
      } else if let match = line.firstMatch(of: testStarted) {
        log.started.append(String(match.1))
      }
    }
    log.cases.sort()
    log.started.sort()
    return log
  }
}
