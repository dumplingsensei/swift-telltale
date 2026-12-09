import Foundation

/// What the console output of a test run says was run.
///
/// Two levels are read. Test by test: XCTest's `Test Case` lines and Swift
/// Testing's `Test … passed` lines. Suite by suite: XCTest's `Executed N
/// tests` under each test class, and Swift Testing's `Test run with N
/// tests`. SwiftMutator keeps the second level in a mutant's log and drops
/// the first, so a mutant's run is compared with the baseline by counts, and
/// two baselines are compared by names.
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

  /// The counts XCTest prints under one test class, added up if the class is printed more than once.
  public struct Tally: Equatable, Sendable {
    public var executed = 0
    public var skipped = 0
    public var failures = 0
    public var suitesFailed = 0

    public init(executed: Int = 0, skipped: Int = 0, failures: Int = 0, suitesFailed: Int = 0) {
      self.executed = executed
      self.skipped = skipped
      self.failures = failures
      self.suitesFailed = suitesFailed
    }
  }

  /// Every test named with an outcome, sorted.
  public var cases: [Case] = []
  /// How many of `cases` are XCTest's.
  public var xctestCases = 0
  /// By test class. The enclosing suites (`All tests`, `Selected tests`, a
  /// bundle) are left out: how many of those a log holds depends on how the
  /// tests were launched, not on which ran.
  public var classes: [String: Tally] = [:]
  public var swiftTestingTests = 0
  public var swiftTestingRunsFailed = 0

  public init() {}

  public var executed: Int { classes.values.reduce(0) { $0 + $1.executed } + swiftTestingTests }

  public var anyFailure: Bool {
    swiftTestingRunsFailed > 0
      || classes.values.contains { $0.failures > 0 || $0.suitesFailed > 0 }
      || cases.contains { $0.outcome == .failed }
  }

  /// The same counts for every test class and the same number of Swift
  /// Testing tests. This is how a mutant's run is shown to be the baseline's.
  public func hasCounts(of other: TestLog) -> Bool {
    classes == other.classes && swiftTestingTests == other.swiftTestingTests
  }

  /// A log whose test-by-test lines and suite counts disagree is not one to rely on.
  public var countsMatchCases: Bool {
    xctestCases == classes.values.reduce(0) { $0 + $1.executed }
  }

  public static func parse(_ raw: String) -> TestLog {
    let caseLine = #/Test Case '(.+?)' (passed|failed|skipped) \(/#
    let suiteLine = #/Test Suite '(.+?)' (passed|failed) at /#
    let executedLine =
      #/Executed (\d+) tests?, with (?:(\d+) tests? skipped and )?(\d+) failures? \((\d+) unexpected\)/#
    let runLine = #/Test run with (\d+) tests? in \d+ suites? (passed|failed) after /#
    let testLine = #/\bTest (.+?) (passed|failed) after /#
    let skippedLine = #/\bTest (.+?) skipped[.:]/#

    var log = TestLog()
    var openSuite: (name: String, failed: Bool)?

    for line in raw.withoutColour.split(separator: "\n") {
      if let match = line.firstMatch(of: caseLine) {
        log.cases.append(Case(name: String(match.1), outcome: Outcome(rawValue: String(match.2))!))
        log.xctestCases += 1
      } else if let match = line.firstMatch(of: suiteLine) {
        openSuite = (String(match.1), match.2 == "failed")
      } else if let match = line.firstMatch(of: executedLine) {
        defer { openSuite = nil }
        guard let suite = openSuite, !isEnclosing(suite.name) else { continue }
        var tally = log.classes[suite.name] ?? Tally()
        tally.executed += Int(match.1) ?? 0
        tally.skipped += match.2.flatMap { Int($0) } ?? 0
        tally.failures += Int(match.3) ?? 0
        tally.suitesFailed += suite.failed ? 1 : 0
        log.classes[suite.name] = tally
      } else if let match = line.firstMatch(of: runLine) {
        log.swiftTestingTests += Int(match.1) ?? 0
        log.swiftTestingRunsFailed += match.2 == "failed" ? 1 : 0
      } else if line.contains("Test Suite '") || line.contains("Test Case '") {
        continue  // XCTest's "started" lines, which Swift Testing's patterns must not read
      } else if let match = line.firstMatch(of: testLine) {
        log.cases.append(Case(name: String(match.1), outcome: Outcome(rawValue: String(match.2))!))
      } else if let match = line.firstMatch(of: skippedLine) {
        log.cases.append(Case(name: String(match.1), outcome: .skipped))
      }
    }
    log.cases.sort()
    return log
  }

  private static func isEnclosing(_ suite: String) -> Bool {
    suite == "All tests" || suite == "Selected tests" || suite.hasSuffix(".xctest")
  }
}
