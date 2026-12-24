import Foundation

/// What `telltale fail-before` found. Like `MutantsReport`, this is the
/// engine's output and not a receipt format.
public struct FailBeforeReport: Codable, Sendable, Equatable {
  public enum Result: String, Codable, Sendable {
    /// At least one test that passes with the change fails without it.
    case testsNotice
    /// Without the change, the reports hold the same tests with the same
    /// outcomes, and the console says of each XCTest test what it says with it.
    case noTestNotices
    /// Without the change the tests do not build, so none can say anything.
    case doesNotBuildWithoutIt
    /// Anything else. `reason` says what.
    case notDeterminable
  }

  public struct Kept: Codable, Sendable, Equatable {
    public var path: String
    /// `test`, `manifest`, or `noTarget` for a file that belongs to no target, of which it is not
    /// known what it is for.
    public var why: String
  }

  public struct Tests: Codable, Sendable, Equatable {
    /// Entries in the test runner's reports of the run with the change, and
    /// how many of them passed: not failed and not skipped. An entry is a
    /// test function, whatever number of arguments it ran with.
    public var withTheChange = 0
    public var passedWithTheChange = 0
    /// Names of those that passed which are failed in a report of the run
    /// without the change. An XCTest test whose process died is among
    /// them. It is filled in whatever the result is. These are names and
    /// the counts are of entries: where two entries have one name, a name
    /// here can stand for more than one test.
    public var failWithoutIt: [String] = []
    /// Of those that passed: how many have no entry in the reports of the
    /// run without the change. These show nothing either way. Where a name
    /// has entries that passed and entries that did not, and fewer entries
    /// without the change, which of them are gone is not known, and as
    /// many as could be of those that passed are counted: the number is
    /// then the most it can be.
    public var notReportedWithoutIt = 0
  }

  /// `/0` read the tests' outcomes from the console, and had tests cut short and tests not run. `/1`
  /// undid a changed file that is no target's, where `/2` keeps it and says so.
  public static let currentSchema = "telltale.failBefore/2"

  public var schema = FailBeforeReport.currentSchema
  public var result: Result
  public var reason: String?
  public var commit: String
  public var mergeBase: String
  public var testArguments: [String]
  /// Files the change touched, put back to what they were at the merge base.
  public var filesPutBack: [String] = []
  /// Files the change added, removed.
  public var filesRemoved: [String] = []
  /// Files the change touched that are kept as the change has them: its tests, its manifests and those of no
  /// target. Where the run ended before the files were sorted these are the manifests alone, and where a file
  /// stopped the sorting they are the manifests and what was sorted before it.
  public var filesKept: [Kept] = []
  /// Files that were sorted as ones to undo, and were not undone since the check ended before that. Nil where there
  /// is none.
  ///
  /// However the run ends, each file of the change is in exactly one of `filesPutBack`, `filesRemoved`, `filesKept`,
  /// `filesToUndo` and `filesNotSorted`.
  public var filesToUndo: [String]?
  /// Files the check had not sorted when it ended, so that it is not known whether they were to be undone or kept:
  /// all but the manifests where it ended before the sorting, and where a file stopped the sorting, that file and
  /// those behind it but the manifests. Nil where there is none.
  public var filesNotSorted: [String]?
  public var tests = Tests()
  /// The compiler's first errors, if the run without the change did not build.
  public var buildErrors: [String] = []
  /// Whether the check ended before it built anything, so that no test was run. It is for the summary, and
  /// is not written: the reason says it in the output where it is not plain from what was to be undone.
  var nothingBuilt = false
  /// Whether the time limit ended the check. For the summary too: the reason says it in the output.
  var endedAtTheLimit = false

  /// Every field but those two.
  enum CodingKeys: String, CodingKey {
    case schema, result, reason, commit, mergeBase, testArguments, filesPutBack, filesRemoved, filesKept, filesToUndo
    case filesNotSorted, tests, buildErrors
  }

  /// Takes over how the files of the change were sorted, none of which is undone yet.
  mutating func take(_ plan: FailBeforeRun.Plan) {
    filesKept = plan.kept
    filesToUndo = plan.undo.isEmpty ? nil : plan.undo
    filesNotSorted = plan.notSorted.isEmpty ? nil : plan.notSorted
  }

  public func json() throws -> Data {
    let encoder = JSONEncoder()
    encoder.outputFormatting = [.prettyPrinted, .sortedKeys, .withoutEscapingSlashes]
    return try encoder.encode(self) + Data("\n".utf8)
  }

  public func summary() -> String {
    var out = ["Fail-before at \(commit.prefix(9)), against merge base \(mergeBase.prefix(9))", ""]
    let apart = filesKept.filter { $0.why == "noTarget" }.count
    let undone = filesPutBack.count + filesRemoved.count
    if undone == 0 {
      // Each number is given where it is not 0. Among the files not sorted there can be some that would have been kept.
      if !filesKept.isEmpty {
        out.append(
          "Files of the change known to be kept: \(filesKept.count), of which \(filesKept.count - apart) as tests and manifests, and "
            + "\(apart) as no target's. None was undone.")
      }
      if let filesToUndo, !filesToUndo.isEmpty {
        out.append("Files of the change that were to be undone and were not: \(filesToUndo.count).")
      }
      if let filesNotSorted, !filesNotSorted.isEmpty {
        out.append("Files of the change of which it is not known whether they were to be undone or kept: \(filesNotSorted.count).")
      }
    } else {
      out.append(
        "Of the \(undone + filesKept.count) file(s) of the change: \(filesPutBack.count) put back and \(filesRemoved.count) removed, "
          + "to undo them; \(filesKept.count - apart) kept as tests and manifests, and \(apart) kept as no target's.")
    }
    if nothingBuilt {
      out.append("Nothing was built and no test was run.")
    } else if tests.withTheChange > 0 || !endedAtTheLimit {  // a run of the tests that the limit cut short has no count
      out.append("Tests with the change: \(tests.withTheChange), of which \(tests.passedWithTheChange) passed.")
    }
    if out.last != "" { out.append("") }
    switch result {
    case .testsNotice:
      out.append("Tests fail without the change. Of the \(tests.passedWithTheChange) that passed with it:")
      out.append("  \(tests.failWithoutIt.count) fail, counted by name")
      for name in tests.failWithoutIt.prefix(20) { out.append("    \(name)") }
      if tests.failWithoutIt.count > 20 { out.append("    and \(tests.failWithoutIt.count - 20) more") }
      out.append("  \(tests.notReportedWithoutIt) are in no report of the tests, which shows nothing either way")
    case .noTestNotices:
      out.append("No test fails without the change: the reports of the two runs hold the same tests with the same outcomes.")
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
  /// How long the whole check may take, if there is a limit.
  public var limit: TimeLimit?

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
/// The manifests a change touches are told by their paths alone. They and the
/// other files, as ones not sorted yet, are listed before the first step, so
/// that every file of the change is in the output however the run ends.
///
/// 1. A clone at the commit. The change's files are sorted by the package's
///    description, which takes no build. If there is nothing to undo, or what
///    there is was changed in blank and comment lines alone
///    (`Git.changedCommentsAlone`), the run ends here with that as the
///    reason: nothing is built and no test is run.
/// 2. The clone is built from nothing and tested. If its tests do not pass,
///    nothing is judged.
/// 3. A second clone at the commit, with every file the change touched put
///    back to what it was at the merge base, except test targets' files,
///    package manifests, and files that are no target's. Built from nothing
///    and tested.
/// 4. The two runs are compared test by test, by name.
///
/// With a time limit, every step is held to it from the clone on. If it is
/// reached, the check ends there and is not determinable.
///
/// Which tests there are and which failed is read from the report files
/// `swift test` writes (see `TestReport`), and not from the console. For
/// that the tests are run with `--parallel`, which gives each XCTest test a
/// process of its own, and with one worker, so that one runs at a time.
/// The console is read for what the files do not have of an XCTest test,
/// and can only take away (see `compare`).
public struct FailBeforeRun {
  public let options: FailBeforeOptions
  public let progress: @Sendable (String) -> Void

  public init(options: FailBeforeOptions, progress: @escaping @Sendable (String) -> Void = { _ in }) {
    self.options = options
    self.progress = progress
  }

  /// What is put before the user's test arguments. Without `--parallel` no report of XCTest's tests is
  /// written. One worker: tests that are not safe side by side must not fail for that reason alone.
  static func runnerArguments(report: URL) -> [String] {
    ["--parallel", "--num-workers", "1", "--xunit-output", report.path]
  }

  /// Whether a path is a package manifest or its lock file, at the project's root.
  static func isManifest(_ path: String) -> Bool {
    path.wholeMatch(of: #/Package(@swift-[\d.]+)?\.swift|Package\.resolved/#) != nil
  }

  /// The manifests among some paths, in their order.
  static func manifests(in paths: [String]) -> [FailBeforeReport.Kept] {
    paths.filter(isManifest).map { .init(path: $0, why: "manifest") }
  }

  public func run() throws -> FailBeforeReport {
    // The tests are run in a way `swift test` has for XCTest only.
    if let off = options.testArguments.first(where: { $0.wholeMatch(of: #/--(disable-xctest|no-enable-xctest|enable-xctest=.*)(=.*)?/#) != nil }) {
      throw UsageError(
        "\(off) is not supported as a test argument: fail-before runs the tests with --parallel, which swift test "
          + "does not take without XCTest.")
    }
    let setup = try RunSetup(
      project: options.project, base: options.base, work: options.work, testArguments: options.testArguments,
      jobs: options.jobs, reserved: [".build"])
    var report = FailBeforeReport(
      result: .notDeterminable, commit: setup.head, mergeBase: setup.mergeBase, testArguments: options.testArguments)
    report.nothingBuilt = true
    // Nothing is sorted yet but the manifests, and each file of the change is in the output whatever comes after this.
    var unsorted = Plan()
    unsorted.leave(try setup.git.changedPaths(from: setup.mergeBase, to: setup.head).map(\.path))
    report.take(unsorted)
    // What is above is not under the limit, so that there is always an output that names the commits and the files.
    let ended = Result { try Shell.$limit.withValue(options.limit) { try check(setup, &report) } }

    // Here, and only here, it is asked whether the check ran out of time: an error of the limit may have been turned
    // into something else on its way.
    guard let why = options.limit?.reason else { return try ended.get() }
    (report.result, report.reason, report.buildErrors) = (.notDeterminable, why, [])
    report.endedAtTheLimit = true
    report.scrub(with: setup.scrubber)
    return report
  }

  /// The check itself, from the clone on.
  private func check(_ setup: RunSetup, _ report: inout FailBeforeReport) throws -> FailBeforeReport {
    let (git, head, mergeBase, work) = (setup.git, setup.head, setup.mergeBase, setup.work)
    func finish(_ result: FailBeforeReport.Result, _ reason: String? = nil) -> FailBeforeReport {
      report.result = result
      report.reason = reason
      report.scrub(with: setup.scrubber)
      return report
    }

    // The clone with the change.
    options.limit?.now("the project was copied and its changed files were sorted")
    let name = setup.project.lastPathComponent
    let withClone = work.appendingPathComponent("with").appendingPathComponent(name)
    _ = try git.clone(to: withClone, at: head)

    /// What to undo, by the package's description, which takes no build.
    func plan() throws -> (plan: Plan, layout: PackageLayout) {
      let layout = try PackageLayout(
        describeJSON: Data(try Shell.capture(options.swift, ["package", "describe", "--type", "json"], in: withClone).utf8))
      return (try Self.plan(from: mergeBase, to: head, git: git, layout: layout, checkout: withClone), layout)
    }
    func nothingToUndo(_ plan: Plan) -> String {
      let apart = plan.kept.contains { $0.why == "noTarget" }
      return "the change touches no file but tests\(apart ? ", manifests and files that are no target's" : " and manifests"), so there is "
        + "nothing to undo"
    }
    // A change with nothing to undo has nothing for this check, whatever a build would show. So nothing is
    // built for it. The files are sorted by the package as the commit has it: what a run of the tests might
    // write over the manifest is not seen here. If the files cannot be sorted before a build, or one of
    // them stands in the way, the run goes on, and says below what a build says.
    //
    // Nor is anything built for a change that alters what there is to undo in blank and comment lines alone. The
    // two builds would be of the same code. What is lost is what a test could say that reads the source's text,
    // or that depends on the line a function is called from.
    if let (early, layout) = try? plan() {
      report.take(early)  // from here on, however the run ends
      if early.stop == nil {
        let ofCommentsAlone = (try? git.changedCommentsAlone(in: early.undo, from: mergeBase, to: head, layout: layout)) ?? false
        if early.undo.isEmpty || ofCommentsAlone {
          return finish(.notDeterminable, ofCommentsAlone ? Self.commentsAlone : nothingToUndo(early))
        }
      }
    }

    try options.limit?.check()

    progress("Building and testing with the change")
    options.limit?.now("the project was built and tested with the change")
    report.nothingBuilt = false
    // The tests' lines go to standard output, and the build's and SwiftPM's own messages to standard error.
    // They are kept apart: in one file, a message can land in the middle of a test's line and hide its outcome.
    let withLog = work.appendingPathComponent("with.log")
    let withFile = work.appendingPathComponent("with.xml")
    guard TestReport.clear(at: withFile) else { return finish(.notDeterminable, Self.notCleared) }
    let withRun = try Shell.run(
      options.swift, ["test"] + Self.runnerArguments(report: withFile) + setup.testArguments, in: withClone,
      output: withLog, errors: work.appendingPathComponent("with.err"), timeout: options.timeout)
    // A run that was stopped at the time limit left nothing to rely on, so nothing of it is read.
    if withRun.timedOut { return finish(.notDeterminable, "with the change, the tests did not finish in \(Int(options.timeout)) s") }
    let with = TestReport.read(at: withFile, console: (try? String(contentsOf: withLog, encoding: .utf8)) ?? "")
    report.tests.withTheChange = with.cases.count
    report.tests.passedWithTheChange = with.passed.count
    guard withRun.status == 0, !with.anyFailure else {
      return finish(
        .notDeterminable,
        "with the change, the project does not build or its tests do not pass (swift test ended with status \(withRun.status))")
    }
    if let (library, why) = with.unusable.sorted(by: { $0.key < $1.key }).first {
      return finish(.notDeterminable, "with the change, the report of \(library.title)'s tests cannot be read: \(why)")
    }
    guard !with.cases.isEmpty else {
      return finish(.notDeterminable, "with the change, the test runner's reports hold no test")
    }
    guard RunSetup.holdsBuildProducts(withClone.appendingPathComponent(".build")) else {
      return finish(.notDeterminable, "the project was not built in the folder this run made for it")
    }

    // What to undo, again: the run above could have changed nothing of it, and the order of what is
    // said stays what it was.
    options.limit?.now("it was worked out what is to be undone")
    let planned = try plan().plan
    report.take(planned)
    if let stop = planned.stop { return finish(.notDeterminable, stop) }
    let (undo, testCode, touched) = (planned.undo, planned.testCode, planned.touched)
    guard !undo.isEmpty else { return finish(.notDeterminable, nothingToUndo(planned)) }
    // Which tests a touched test target has: `swift test`'s own list, of what was just built.
    var listed = Listed.notAsked
    if !touched.isEmpty {
      let list = try Shell.run(
        options.swift, ["test", "list", "--skip-build"] + Self.listArguments(setup.testArguments), in: withClone,
        output: work.appendingPathComponent("list.log"), errors: work.appendingPathComponent("list.err"), timeout: options.timeout)
      if list.timedOut {
        listed = .failed("swift test list did not finish in \(Int(options.timeout)) s")
      } else if list.status != 0 {
        listed = .failed("swift test list ended with status \(list.status)")
      } else if let output = try? String(contentsOf: work.appendingPathComponent("list.log"), encoding: .utf8) {
        listed = .tests(Self.tests(inList: output))
      } else {
        listed = .failed("what swift test list wrote could not be read")
      }
    }
    if let (path, why) = testCode.first {
      return finish(
        .notDeterminable,
        "the change touches \(path), which is no test target's, and \(why) (\(testCode.count) of the \(undo.count) files to undo are "
          + "such). Undone, it could make "
          + "other tests of those that are kept, so the two runs would not be known to be of the same tests")
    }

    // The commit without its change is made from git's objects and then checked out into an empty folder
    // by git. So no path is written through a link, and every file is written as that commit's own
    // settings say, which a file put back into a checkout of the other commit would not be.
    options.limit?.now("the change was undone in a copy of the project")
    let withoutClone = work.appendingPathComponent("without").appendingPathComponent(name)
    let without = try git.cloneWithoutCheckout(to: withoutClone)
    let undone = try without.commit(of: head, withPaths: undo, asAt: mergeBase)
    guard try without.pathsDiffering(from: head, to: undone) == undo.sorted() else {
      return finish(.notDeterminable, "the commit made without the change does not differ from the commit in exactly the files that were to be undone")
    }
    for path in undo {
      let (now, before) = (try without.entry(path, at: undone), try without.entry(path, at: mergeBase))
      guard now?.mode == before?.mode, now?.object == before?.object else {
        return finish(.notDeterminable, "\(path) is not, without the change, what it was at the merge base")
      }
    }
    guard try !without.holdsAtRoot(".build", at: undone) else {
      return finish(.notDeterminable, "without the change the project tracks .build, by some spelling, which the build writes")
    }
    try without.checkOut(undone)
    (report.filesRemoved, report.filesPutBack, report.filesToUndo) = (planned.removed, planned.putBack, nil)
    guard try without.uncommitted().isEmpty else {
      return finish(.notDeterminable, "git does not check the commit without the change out as it stores it (a line-ending or filter setting)")
    }

    progress("Building and testing without the change")
    options.limit?.now("the project was built and tested without the change")
    let withoutLog = work.appendingPathComponent("without.log")
    let withoutErrors = work.appendingPathComponent("without.err")
    let withoutFile = work.appendingPathComponent("without.xml")
    // Whatever is at the path now is not this run's: the run with the change could have written there.
    guard TestReport.clear(at: withoutFile) else { return finish(.notDeterminable, Self.notCleared) }
    let withoutRun = try Shell.run(
      options.swift, ["test"] + Self.runnerArguments(report: withoutFile) + setup.testArguments, in: withoutClone,
      output: withoutLog, errors: withoutErrors, timeout: options.timeout)
    if withoutRun.timedOut {
      return finish(.notDeterminable, "without the change, the tests did not finish in \(Int(options.timeout)) s")
    }
    let withoutText = (try? String(contentsOf: withoutLog, encoding: .utf8)) ?? ""
    let withoutMessages = (try? String(contentsOf: withoutErrors, encoding: .utf8)) ?? ""
    // The outcomes are the files'. What the console says of XCTest's tests is kept beside them.
    let withoutReport = TestReport.read(at: withoutFile, console: withoutText)

    // No report at all. The build says on standard error, on a line of its own, when it is complete. If it
    // did not, the build is what failed, whatever stopped it: a compiler, a plugin, the manifest. No test
    // ran then, so no test wrote that line.
    if withoutReport.isEmpty {
      report.tests.notReportedWithoutIt = with.passed.count
      guard withoutRun.status != 0 else {
        return finish(.notDeterminable, "without the change, the test command ended with status 0 and wrote no report of the tests")
      }
      let messages = withoutMessages.withoutColour.lines
      // The line as SwiftPM writes it, whole, on either stream. A build plugin can write it too, and then
      // this says the build completed when it did not: the result is still that nothing can be said.
      guard !(messages + withoutText.withoutColour.lines).contains(where: { $0.wholeMatch(of: #/Build complete!( \(.*\))?/#) != nil })
      else {
        return finish(
          .notDeterminable,
          "without the change, the build completed and no report of the tests was written, as when the process the "
            + "tests run in dies; which test it was in is not in a report")
      }
      let prefix = withoutClone.path + "/"
      let placed = Blame.errors(inBuildLog: withoutMessages + "\n" + withoutText, swiftOnly: false)
      if placed.isEmpty {
        // An error with no place the pattern knows: `#error`, a plugin that failed, a manifest that does not load.
        report.buildErrors = Array(messages.filter { $0.hasPrefix("error: ") }.prefix(5)).map { String($0.dropFirst(7)) }
      } else {
        report.buildErrors = placed.prefix(5).map { error in
          // A file of the project by its path in it. Any other by its name alone: where it is, is this machine's business.
          let path = URL(fileURLWithPath: error.path).standardizedFileURL.path
          let shown = path.hasPrefix(prefix) ? String(path.dropFirst(prefix.count)) : URL(fileURLWithPath: path).lastPathComponent
          return "\(shown):\(error.line): \(error.message)"
        }
      }
      guard !report.buildErrors.isEmpty else {
        return finish(.notDeterminable, "without the change, the build did not complete and its log holds no error")
      }
      return finish(.doesNotBuildWithoutIt)
    }

    let compared = Self.compare(
      with: with, without: withoutReport, withoutStatus: withoutRun.status, touched: touched, listed: listed)
    report.tests.failWithoutIt = compared.failed
    report.tests.notReportedWithoutIt = compared.notReported
    return finish(compared.result, compared.reason)
  }

  /// What to undo: everything the change touched but its tests, the manifests and files that are no
  /// target's. Each file of the change is in exactly one of `undo`, `kept` and `notSorted`.
  struct Plan {
    /// Why nothing can be judged, if a file of the change stands in the way. What is kept is then what was looked at
    /// before it, and every manifest.
    var stop: String?
    var undo: [String] = []
    var testCode: [(path: String, why: String)] = []
    var touched: [TouchedTests] = []
    var kept: [FailBeforeReport.Kept] = []
    var removed: [String] = []
    var putBack: [String] = []
    /// The file that stops the sorting and those behind it, but the manifests.
    var notSorted: [String] = []

    /// Leaves files unsorted, but for the manifests among them, which are told by their paths alone and are kept.
    mutating func leave(_ paths: [String]) {
      kept += FailBeforeRun.manifests(in: paths)
      notSorted += paths.filter { !FailBeforeRun.isManifest($0) }
    }
  }

  /// The files of a change sorted into those to undo and those to keep.
  ///
  /// - Parameter checkout: a folder with `head` checked out, in which sources the change did not touch are read.
  static func plan(from mergeBase: String, to head: String, git: Git, layout: PackageLayout, checkout: URL) throws -> Plan {
    var plan = Plan()
    // For each target that is not a test target: its first source file with test code in it, if any.
    var testCodeIn: [String: (target: String, file: String)?] = [:]
    let changes = try git.changedPaths(from: mergeBase, to: head)
    for (index, change) in changes.enumerated() {
      /// The plan as it is at this file, which stops the sorting, with the files from here on left unsorted.
      func stopped(_ why: String) -> Plan {
        plan.stop = why
        plan.leave(changes[index...].map(\.path))
        return plan
      }
      // A submodule is a commit of another repository, and which of its files a build would use is not in this one.
      for commit in [mergeBase, head] where try git.entry(change.path, at: commit)?.type == "commit" {
        return stopped("the change touches a submodule, \(change.path), which is not supported")
      }
      if Self.isManifest(change.path) {
        plan.kept.append(.init(path: change.path, why: "manifest"))
        continue
      }
      switch layout.ownership(of: change.path, removed: change.status == "D") {
      case .unclear:
        return stopped(
          "the package has a target at its root, and \(change.path) is no target's source or resource as the package is now, so "
            + "whether it is the tests' cannot be told")
      case .tests(let target):
        plan.kept.append(.init(path: change.path, why: "test"))
        plan.touched.append(TouchedTests(module: target.module, file: change.path))
      case .noTarget:
        // What it is for is not known, so it is not undone, and the output says that it was kept.
        plan.kept.append(.init(path: change.path, why: "noTarget"))
      case .notTests:
        // Test code that is not a test target's: a class that tests inherit from, a test declared beside
        // the code. Undone, it makes other tests of the ones that are kept. It can be in this file. Or
        // this file can hold a test of a class that another file declares, of its target or of a target
        // that one depends on.
        if Self.isSourceCode(change.path) {
          let versions = try [mergeBase, head].compactMap { try git.file(change.path, at: $0) }
          if versions.contains(where: { Self.holdsTestCode(String(decoding: $0.bytes, as: UTF8.self)) }) {
            plan.testCode.append((change.path, "it names XCTest or Testing in an import, as test code does"))
          } else if let target = layout.target(of: change.path) {
            if testCodeIn[target.name] == nil {
              var found: (target: String, file: String)?
              for (name, sources) in layout.withDependencies(target) where found == nil {
                let holder = sources.first { path in
                  Self.isSourceCode(path)
                    && ((try? String(contentsOf: checkout.appendingPathComponent(path), encoding: .utf8)).map(Self.holdsTestCode) ?? false)
                }
                if let holder { found = (name, holder) }
              }
              testCodeIn[target.name] = .some(found)
            }
            if let (holder, file) = testCodeIn[target.name] ?? nil {
              let whose = holder == target.name ? "its target \(holder)" : "\(holder), a target that its target \(target.name) depends on,"
              plan.testCode.append((change.path, "\(whose) has a file that names XCTest or Testing in an import, as test code does (\(file)), which this file can be part of"))
            }
          }
        }
        plan.undo.append(change.path)
        if change.status == "A" { plan.removed.append(change.path) } else { plan.putBack.append(change.path) }
      }
    }
    return plan
  }

  /// Whether a path is a file of source code, by its ending: Swift, or one of the C family.
  static func isSourceCode(_ path: String) -> Bool {
    ["swift", "m", "mm", "h", "c", "cc", "cpp", "hpp"].contains((path as NSString).pathExtension.lowercased())
  }

  /// Whether a source file holds test code, by a test on its text: it imports XCTest or Testing. In
  /// Swift that is `import`, a kind of declaration perhaps, and the module's name, with white space,
  /// line ends and block comments between them as the language lets them be, and whatever is before
  /// `import` on its line. In the C family it is `#import` or `#include` of a header of XCTest, or
  /// `@import XCTest`. Lines that are `//` comments are left out.
  ///
  /// A file cannot use either without importing it, unless another file of its target, or of a target
  /// of this package that one depends on, lets the whole module see it. Those are looked at too. What
  /// this cannot see: a module of another package that passes XCTest on, and a header that is not
  /// among a target's sources.
  ///
  /// A file that names XCTest in a string or a pattern without the word `import` before it is no test
  /// code: this file is one. An import inside a string of several lines, or in a block comment, is
  /// taken for one: a file is rather taken for test code than missed.
  static func holdsTestCode(_ text: String) -> Bool {
    let code = text.lines.filter { !$0.drop(while: { $0 == " " || $0 == "\t" }).hasPrefix("//") }.joined(separator: "\n")
    // Not `\b` behind the name: by the rules it follows, `XCTest.XCTestCase` is one word. Between two
    // words there is white space, a line end or a block comment.
    let swift =
      #/(?:^|[^\w.`])import(?:\s|\/\*[\s\S]*?\*\/)+(?:(?:class|struct|enum|protocol|typealias|func|let|var)(?:\s|\/\*[\s\S]*?\*\/)+)?`?(?:XCTest|Testing)`?(?![\w`])/#
    return code.contains(swift) || code.contains(#/#\s*(?:import|include)\s*[<"]XCTest\//#)
  }

  static let commentsAlone =
    "the change alters the files to undo in blank and comment lines alone, so nothing was built and no test was run"

  static let notCleared =
    "something is where the test runner's report is to be written and cannot be removed, so that a report found there "
    + "could be an old one"

  /// A file of a test target that the change touched.
  struct TouchedTests {
    /// The module of the test target the file is in, which a test's name starts with.
    let module: String
    let file: String
  }

  /// What `swift test list` gave for the tests of the package.
  enum Listed {
    /// The tests, each by the name the reports have it under.
    case tests([String])
    /// The list could not be had, with why.
    case failed(String)
    /// Not asked for: the change touches no test target.
    case notAsked
  }

  /// The user's arguments for `swift test list`: all but those that narrow which tests are run, with
  /// their values, those that switch a test library off, and a verbosity. The list is to be of every
  /// test, and with a verbosity a Swift Testing test's line has the place it is written at behind it.
  static func listArguments(_ arguments: [String]) -> [String] {
    var out: [String] = []
    var (isValue, isForAnotherTool) = (false, false)
    for argument in arguments {
      if isForAnotherTool {
        isForAnotherTool = false
        out.append(argument)
      } else if isValue {
        isValue = false
      } else if ["--filter", "--skip", "--test-product"].contains(argument) {
        isValue = true
      } else if !["--filter=", "--skip=", "--test-product="].contains(where: argument.hasPrefix), !MutantsOptions.verbosity.contains(argument),
        argument.wholeMatch(of: #/--(enable|disable|no-enable)-(experimental-)?(swift-testing|xctest)(=.*)?/#) == nil
      {
        isForAnotherTool = MutantsOptions.passedOn.contains(argument)
        out.append(argument)
      }
    }
    return out
  }

  /// The tests in the output of `swift test list`, each by the name the reports have it under.
  ///
  /// A line of the list is `Module.Class/method` for an XCTest test, which a report has as
  /// `-[Module.Class method]`. A Swift Testing test's line ends with its parameters in brackets:
  /// `Module.Suite/function()`, with `/` between nested suites, and `Module.function()` in no suite.
  /// A report has it as `Module.Suite.Inner/function()` and `Module/function()`. A name in backticks
  /// can have `.` and `/` in it, which are then no separators. A line can have
  /// `/File.swift:line:column` behind it, which is taken off. A line that is neither is not a test's.
  static func tests(inList output: String) -> [String] {
    output.lines.compactMap { whole in
      let line = whole.replacing(#/\/[^\/`]+:\d+:\d+$/#, with: "")
      guard line.hasSuffix(")") else {
        guard let match = line.wholeMatch(of: #/(\w+(?:\.[^\s\/]+)+)\/([^\s\/()]+)/#) else { return nil }
        return "-[\(match.1) \(match.2)]"
      }
      // The parts of a Swift Testing test's name, split at `.` and `/` outside backticks and brackets.
      var parts = [""]
      var (quoted, depth) = (false, 0)
      for character in line {
        if character == "`" { quoted.toggle() }
        if !quoted, character == "(" { depth += 1 }
        if !quoted, character == ")" { depth -= 1 }
        if !quoted, depth == 0, character == "." || character == "/" { parts.append("") } else { parts[parts.count - 1].append(character) }
      }
      guard parts.count >= 2, parts.allSatisfy({ !$0.isEmpty }), parts[0].wholeMatch(of: #/\w+/#) != nil else { return nil }
      return parts.dropLast().joined(separator: ".") + "/" + parts[parts.count - 1]
    }
  }

  /// The two runs, test by test.
  ///
  /// A name can stand for more than one entry: two Swift Testing functions
  /// that differ in their parameters' types have one name. So a name is a
  /// witness only if every entry of it passed with the change, it has as
  /// many entries without the change, and at least one of those failed.
  /// Then some test of that name passed with the change and fails without
  /// it, whichever it is. That rests on the tests being the same in both
  /// runs, as the tests of a test target are, which are kept.
  ///
  /// What the console says of XCTest's tests comes in twice, and both times
  /// it can only take away. An XCTest test is among those that passed with
  /// the change only if XCTest said that it passed and did not say that it
  /// was skipped. And "no test notices" is given only if,
  /// of every XCTest test both files have as passed, the console of the two
  /// runs says the same of the two, and at least one of them with the
  /// change. A test that skips itself, or whose process ends with status 0
  /// before the test does, or that XCTest does not find, is in SwiftPM's
  /// file as one that passed.
  ///
  /// All of this takes the tests to be the same in both runs. That holds
  /// for the tests of test targets, whose files are kept, as long as the
  /// change undoes no file with test code in it: `run()` stops before this
  /// if it does.
  ///
  /// - Parameters:
  ///   - with: the reports of the run with the change, which passed.
  ///   - without: the reports of the run without it, of which at least one file was there.
  ///   - touched: the test files the change touched.
  ///   - listed: the package's tests by `swift test list`, which is asked if a test file was touched.
  static func compare(
    with: TestReport, without: TestReport, withoutStatus: Int32, touched: [TouchedTests], listed: Listed = .notAsked
  ) -> (result: FailBeforeReport.Result, reason: String?, failed: [String], notReported: Int) {
    var entriesWith: [String: Int] = [:]
    for testCase in with.cases { entriesWith[testCase.name, default: 0] += 1 }
    var passedWith: [String: Int] = [:]
    for testCase in with.passed { passedWith[testCase.name, default: 0] += 1 }
    var outcomesWithout: [String: [TestLog.Outcome]] = [:]
    for testCase in without.cases { outcomesWithout[testCase.name, default: []].append(testCase.outcome) }
    let failed = passedWith.filter { name, passed in
      let outcomes = outcomesWithout[name] ?? []
      return passed == entriesWith[name] && outcomes.count == passed && outcomes.contains(.failed)
    }.keys.sorted()
    let notReported = passedWith.reduce(0) { sum, name in
      sum + min(name.value, max(0, (entriesWith[name.key] ?? 0) - (outcomesWithout[name.key]?.count ?? 0)))
    }
    func answer(_ result: FailBeforeReport.Result, _ reason: String? = nil)
      -> (result: FailBeforeReport.Result, reason: String?, failed: [String], notReported: Int)
    { (result, reason, failed, notReported) }

    if !failed.isEmpty {
      // A test command that ends well had no failed test. If a report has one, the two do not fit.
      guard withoutStatus != 0 else {
        return answer(
          .notDeterminable,
          "without the change a test is reported as failed, and the test command ended with status 0")
      }
      return answer(.testsNotice)
    }

    // A file that was there with the change and is not now, or cannot be read. Swift Testing writes its
    // own from the process its tests run in, and writes none, or a part of one, if that process dies.
    // `swift test` reads what that process wrote before the file is where it was asked for, and leaves
    // none if it cannot: a failure's message with an escape character in it does that on Swift 6.4.2.
    let lost = with.read.subtracting(without.read).sorted()
    if let library = lost.first {
      let why =
        without.unusable[library].map { "cannot be read (\($0))" }
        ?? "was not written, as when the process the tests run in dies, or when swift test cannot read what that process "
        + "wrote; which test it was in is not in a report"
      return answer(
        .notDeterminable,
        "without the change no test that passed with it is reported as failed, and the report of \(library.title)'s tests \(why)")
    }
    guard withoutStatus == 0, without.read == with.read, without.unusable.isEmpty, without.cases == with.cases else {
      return answer(
        .notDeterminable,
        "without the change no test that passed with it is reported as failed, and the reports are not those of the run with it "
          + "(status \(withoutStatus), \(without.cases.count) tests where the run with the change has \(with.cases.count))")
    }
    // An XCTest test its file has as passed, of which XCTest said nothing: it is not known to have run.
    // SwiftPM writes such an entry for a test it asked for and XCTest did not find.
    if with.consoleRead {
      let unsaid = Set(with.cases.filter { $0.outcome == .passed && $0.name.hasPrefix("-[") }.map(\.name))
        .subtracting(with.saidPassed).subtracting(with.saidSkipped).sorted()
      if let name = unsaid.first {
        return answer(
          .notDeterminable,
          "\(unsaid.count) XCTest test(s) are in the report as passed, and XCTest does not say on the console that they passed "
            + "or were skipped (the first is \(name)), as when a test is not run at all")
      }
    }
    // The files read alike. What the console says of an XCTest test both have as passed has to be alike too.
    let differing = Set(with.cases.filter { $0.outcome == .passed }.map(\.name)).filter { name in
      with.saidPassed.contains(name) != without.saidPassed.contains(name)
        || with.saidSkipped.contains(name) != without.saidSkipped.contains(name)
    }.sorted()
    if let name = differing.first {
      return answer(
        .notDeterminable,
        "without the change no test is reported as failed, and of \(differing.count) XCTest test(s) the console does not say what "
          + "it says with the change, that the test passed or that it was skipped (the first is \(name)): as when a test "
          + "skips itself, or its process ends before the test does, in one run and not in the other")
    }
    // Two tests of one name with different outcomes: one could have taken the other's, and the reports would read the same.
    var outcomes: [String: Set<TestLog.Outcome>] = [:]
    for testCase in with.cases { outcomes[testCase.name, default: []].insert(testCase.outcome) }
    if let name = outcomes.filter({ $0.value.count > 1 }).keys.sorted().first {
      return answer(
        .notDeterminable,
        "two tests named \(name) had different outcomes with the change, and the reports cannot tell them apart")
    }
    guard !passedWith.isEmpty else {
      return answer(.notDeterminable, "no test passed with the change, so that none fails without it says nothing")
    }
    // A change to tests that did not run is never "no test fails". Every test of a test target the change
    // touches has to have passed with the change, as often as `swift test` lists it. By target and not
    // by file: the list does not say which file a test is in.
    for module in Set(touched.map(\.module)).sorted() {
      let file = touched.filter { $0.module == module }.map(\.file).sorted()[0]
      let says = "so that every test passes without the change says nothing of them"
      let tests: [String]
      switch listed {
      case .tests(let all): tests = all.filter { $0.hasPrefix("-[\(module).") || $0.hasPrefix("\(module).") || $0.hasPrefix("\(module)/") }
      case .failed(let why):
        return answer(.notDeterminable, "the change touches \(file), and the tests of its target \(module) could not be listed (\(why)), \(says)")
      case .notAsked:
        return answer(.notDeterminable, "the change touches \(file), and the tests of its target \(module) were not listed, \(says)")
      }
      guard !tests.isEmpty else {
        return answer(.notDeterminable, "the change touches \(file), and swift test lists no test of its target \(module), \(says)")
      }
      var wanted: [String: Int] = [:]
      for name in tests { wanted[name, default: 0] += 1 }
      let missing = wanted.filter { passedWith[$0.key, default: 0] < $0.value }
      if let name = missing.keys.sorted().first {
        return answer(
          .notDeterminable,
          "the change touches \(file), and \(missing.reduce(0) { $0 + $1.value - passedWith[$1.key, default: 0] }) of the \(tests.count) "
            + "tests swift test lists for its target "
            + "\(module) did not pass with the change (the first is \(name)): they did not run, or were skipped, \(says)")
      }
    }
    return answer(.noTestNotices)
  }
}
