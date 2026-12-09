import Foundation

/// What `telltale fail-before` found. Like `MutantsReport`, this is the
/// engine's output and not a receipt format.
public struct FailBeforeReport: Codable, Sendable, Equatable {
  public enum Result: String, Codable, Sendable {
    /// At least one test that passes with the change fails, or is cut short, without it.
    case testsNotice
    /// Without the change, every test ran and had the outcome it has with it.
    case noTestNotices
    /// Without the change the tests do not build, so none can say anything.
    case doesNotBuildWithoutIt
    /// Anything else. `reason` says what.
    case notDeterminable
  }

  public struct Kept: Codable, Sendable, Equatable {
    public var path: String
    /// `test` or `manifest`.
    public var why: String
  }

  public struct Tests: Codable, Sendable, Equatable {
    /// Tests named with an outcome in the run with the change, and how many of them passed.
    public var withTheChange = 0
    public var passedWithTheChange = 0
    /// Of those that passed: named with a failed outcome in the run without the change.
    public var failWithoutIt: [String] = []
    /// Of those that passed: started without the change and have no outcome, as when the process dies in one.
    public var cutShortWithoutIt: [String] = []
    /// Of those that passed: not named at all without the change. After a
    /// test is cut short the rest of its process's tests do not run. These
    /// show nothing either way.
    public var notRunWithoutIt = 0
  }

  public var schema = "telltale.failBefore/0"
  public var result: Result
  public var reason: String?
  public var commit: String
  public var mergeBase: String
  public var testArguments: [String]
  /// Files the change touched, put back to what they were at the merge base.
  public var filesPutBack: [String] = []
  /// Files the change added, removed.
  public var filesRemoved: [String] = []
  /// Files the change touched that were left as the change has them.
  public var filesKept: [Kept] = []
  public var tests = Tests()
  /// The compiler's first errors, if the run without the change did not build.
  public var buildErrors: [String] = []

  public func json() throws -> Data {
    let encoder = JSONEncoder()
    encoder.outputFormatting = [.prettyPrinted, .sortedKeys, .withoutEscapingSlashes]
    return try encoder.encode(self) + Data("\n".utf8)
  }

  public func summary() -> String {
    var out = ["Fail-before at \(commit.prefix(9)), against merge base \(mergeBase.prefix(9))", ""]
    out.append(
      "Undone: \(filesPutBack.count) file(s) put back, \(filesRemoved.count) removed. "
        + "Kept: \(filesKept.count) (tests and manifests).")
    out.append("Tests with the change: \(tests.withTheChange), of which \(tests.passedWithTheChange) passed.")
    out.append("")
    switch result {
    case .testsNotice:
      out.append("The tests notice the change. Without it:")
      out.append("  \(tests.failWithoutIt.count) fail")
      for name in tests.failWithoutIt.prefix(20) { out.append("    \(name)") }
      out.append("  \(tests.cutShortWithoutIt.count) are cut short, as by a crash")
      for name in tests.cutShortWithoutIt.prefix(20) { out.append("    \(name)") }
      out.append("  \(tests.notRunWithoutIt) did not run, which shows nothing either way")
    case .noTestNotices:
      out.append("No test notices the change: without it, every test ran and passed as it does with it.")
    case .doesNotBuildWithoutIt:
      out.append("Without the change the tests do not build, so this check can say nothing:")
      for error in buildErrors { out.append("  \(error)") }
    case .notDeterminable:
      out.append("Not determinable: \(reason ?? "no reason recorded").")
    }
    return out.joined(separator: "\n") + "\n"
  }

  mutating func scrub(with scrubber: Scrubber) {
    reason = reason.map { scrubber.message($0) }
    testArguments = testArguments.map { scrubber($0) }
    buildErrors = buildErrors.map { scrubber.message($0) }
  }
}

public struct FailBeforeOptions: Sendable {
  public var project: URL
  public var base: String
  public var swift: String
  public var testArguments: [String]
  public var jobs: Int
  public var work: URL
  public var timeout: TimeInterval = 3600

  public init(project: URL, base: String, swift: String, testArguments: [String], jobs: Int, work: URL) {
    self.project = project
    self.base = base
    self.swift = swift
    self.testArguments = testArguments
    self.jobs = jobs
    self.work = work
  }
}

/// The second check of the plan: undo the change's non-test files, keep its
/// tests, and see whether a test fails.
///
/// 1. A clone at the commit, built from nothing and tested. If its tests do
///    not pass, nothing is judged.
/// 2. A second clone at the commit, with every file the change touched put
///    back to what it was at the merge base, except test targets' files and
///    package manifests. Built from nothing and tested.
/// 3. The two runs are compared test by test, by name.
public struct FailBeforeRun {
  public let options: FailBeforeOptions
  public let progress: @Sendable (String) -> Void

  public init(options: FailBeforeOptions, progress: @escaping @Sendable (String) -> Void = { _ in }) {
    self.options = options
    self.progress = progress
  }

  /// Whether a path is a package manifest or its lock file, at the project's root.
  static func isManifest(_ path: String) -> Bool {
    path.wholeMatch(of: #/Package(@swift-[\d.]+)?\.swift|Package\.resolved/#) != nil
  }

  public func run() throws -> FailBeforeReport {
    let setup = try RunSetup(
      project: options.project, base: options.base, work: options.work, testArguments: options.testArguments,
      jobs: options.jobs, reserved: [".build"])
    let (git, head, mergeBase, work) = (setup.git, setup.head, setup.mergeBase, setup.work)
    var report = FailBeforeReport(
      result: .notDeterminable, commit: head, mergeBase: mergeBase, testArguments: options.testArguments)
    func finish(_ result: FailBeforeReport.Result, _ reason: String? = nil) -> FailBeforeReport {
      report.result = result
      report.reason = reason
      report.scrub(with: setup.scrubber)
      return report
    }

    // 1. With the change.
    let name = setup.project.lastPathComponent
    let withClone = work.appendingPathComponent("with").appendingPathComponent(name)
    _ = try git.clone(to: withClone, at: head)
    progress("Building and testing with the change")
    // The tests' lines go to standard output, and the build's and SwiftPM's own messages to standard error.
    // They are kept apart: in one file, a message can land in the middle of a test's line and hide its outcome.
    let withLog = work.appendingPathComponent("with.log")
    let withRun = try Shell.run(
      options.swift, ["test"] + setup.testArguments, in: withClone, output: withLog,
      errors: work.appendingPathComponent("with.err"), timeout: options.timeout)
    let with = TestLog.parse((try? String(contentsOf: withLog, encoding: .utf8)) ?? "")
    report.tests.withTheChange = with.cases.count
    report.tests.passedWithTheChange = with.cases.filter { $0.outcome == .passed }.count
    if withRun.timedOut { return finish(.notDeterminable, "with the change, the tests did not finish in \(Int(options.timeout)) s") }
    guard withRun.status == 0, !with.anyFailure else {
      return finish(
        .notDeterminable,
        "with the change, the project does not build or its tests do not pass (swift test ended with status \(withRun.status))")
    }
    guard !with.cases.isEmpty, with.countsMatchCases, with.unfinished.isEmpty else {
      return finish(.notDeterminable, "with the change, the test run names no test, or its totals do not fit its tests")
    }
    guard RunSetup.holdsBuildProducts(withClone.appendingPathComponent(".build")) else {
      return finish(.notDeterminable, "the project was not built in the folder this run made for it")
    }

    // 2. What to undo: everything the change touched but its tests and the manifests.
    let layout = try PackageLayout(
      describeJSON: Data(try Shell.capture(options.swift, ["package", "describe", "--type", "json"], in: withClone).utf8))
    var undo: [(status: String, path: String)] = []
    var touchedTestTargets: Set<String> = []
    for change in try git.changedPaths(from: mergeBase, to: head) {
      if Self.isManifest(change.path) {
        report.filesKept.append(.init(path: change.path, why: "manifest"))
      } else if let target = layout.testTarget(of: change.path) {
        report.filesKept.append(.init(path: change.path, why: "test"))
        touchedTestTargets.insert(target)
      } else {
        undo.append(change)
        if change.status == "A" { report.filesRemoved.append(change.path) } else { report.filesPutBack.append(change.path) }
      }
    }
    guard !undo.isEmpty else {
      return finish(.notDeterminable, "the change touches no file but tests and manifests, so there is nothing to undo")
    }

    let withoutClone = work.appendingPathComponent("without").appendingPathComponent(name)
    let without = try git.clone(to: withoutClone, at: head)
    try without.putBack(undo, to: mergeBase)
    guard try without.pathsDiffering(from: head) == undo.map(\.path).sorted() else {
      return finish(.notDeterminable, "the second clone does not differ from the commit in exactly the files that were to be undone")
    }

    progress("Building and testing without the change")
    let withoutLog = work.appendingPathComponent("without.log")
    let withoutErrors = work.appendingPathComponent("without.err")
    let withoutRun = try Shell.run(
      options.swift, ["test"] + setup.testArguments, in: withoutClone, output: withoutLog, errors: withoutErrors,
      timeout: options.timeout)
    let withoutText = (try? String(contentsOf: withoutLog, encoding: .utf8)) ?? ""
    let log = TestLog.parse(withoutText)
    if withoutRun.timedOut {
      return finish(.notDeterminable, "without the change, the tests did not finish in \(Int(options.timeout)) s")
    }

    // No test started: the build failed, or something else did before the tests.
    if log.cases.isEmpty && log.started.isEmpty && withoutRun.status != 0 {
      let prefix = withoutClone.path + "/"
      let errors = Blame.errors(
        inBuildLog: ((try? String(contentsOf: withoutErrors, encoding: .utf8)) ?? "") + "\n" + withoutText)
      guard !errors.isEmpty else {
        return finish(.notDeterminable, "without the change, the run failed before any test and the log holds no compiler error")
      }
      report.buildErrors = errors.prefix(5).map { error in
        let path = URL(fileURLWithPath: error.path).standardizedFileURL.path
        return "\(path.hasPrefix(prefix) ? String(path.dropFirst(prefix.count)) : path):\(error.line): \(error.message)"
      }
      return finish(.doesNotBuildWithoutIt)
    }

    let compared = Self.compare(with: with, without: log, withoutStatus: withoutRun.status, touchedTestTargets: touchedTestTargets)
    report.tests.failWithoutIt = compared.failed
    report.tests.cutShortWithoutIt = compared.cutShort
    report.tests.notRunWithoutIt = compared.notRun
    return finish(compared.result, compared.reason)
  }

  /// The two runs, test by test.
  ///
  /// - Parameters:
  ///   - with: the run with the change, which passed.
  ///   - without: the run without it, in which at least one test started or the run ended well.
  ///   - touchedTestTargets: test targets in which the change touched a file.
  static func compare(
    with: TestLog, without log: TestLog, withoutStatus: Int32, touchedTestTargets: Set<String>
  ) -> (result: FailBeforeReport.Result, reason: String?, failed: [String], cutShort: [String], notRun: Int) {
    // A name counts only if every test of that name passed with the change: Swift Testing does not print
    // the suite, so a name can stand for more than one test.
    let notPassed = Set(with.cases.filter { $0.outcome != .passed }.map(\.name))
    let passed = Set(with.cases.map(\.name)).subtracting(notPassed)
    let named = Set(log.cases.map(\.name)).union(log.started)
    let failed = Set(log.cases.filter { $0.outcome == .failed }.map(\.name)).intersection(passed).sorted()
    let cutShort = Set(log.unfinished).intersection(passed).sorted()
    let notRun = passed.subtracting(named).count
    if !failed.isEmpty || !cutShort.isEmpty { return (.testsNotice, nil, failed, cutShort, notRun) }

    guard withoutStatus == 0, log.isWholeRun(of: with) else {
      return (
        .notDeterminable,
        "without the change no test is seen to fail or to be cut short, and the run is not the whole of the run with it "
          + "(status \(withoutStatus), \(log.cases.count) tests named where the run with the change names \(with.cases.count))",
        failed, cutShort, notRun
      )
    }
    // A change to tests that did not run is never "no test notices".
    for target in touchedTestTargets.sorted() {
      let module = String(target.map { $0.isLetter || $0.isNumber || $0 == "_" ? $0 : "_" })
      guard with.cases.contains(where: { $0.name.hasPrefix("-[\(module).") }) else {
        return (
          .notDeterminable,
          "the change touches tests of \(target), and no XCTest test of \(target) is seen to have run, so that "
            + "every test passes without the change says nothing of them",
          failed, cutShort, notRun
        )
      }
    }
    return (.noTestNotices, nil, failed, cutShort, notRun)
  }
}
