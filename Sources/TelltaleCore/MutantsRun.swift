import Foundation

public struct UsageError: Error, CustomStringConvertible {
  public let description: String
  public init(_ description: String) { self.description = description }
}

public struct MutantsOptions: Sendable {
  /// The root of the project's git repository, with the commit under test checked out and nothing uncommitted.
  public var project: URL
  /// The ref the change is measured from. Its merge base with HEAD is used.
  public var base: String
  /// The SwiftMutator executable.
  public var tool: URL
  public var swift: String
  /// What follows `swift test`: traits, a filter, and so on. `-j` is added.
  public var testArguments: [String]
  public var jobs: Int
  /// A folder for clones, builds and logs. It is created, and has to be empty or absent.
  public var work: URL
  /// How many times the build with the switches in it may be tried, leaving out lines after each failure.
  public var maxAttempts = 4
  public var baselineTimeout: TimeInterval = 3600
  public var toolTimeout: TimeInterval = 6 * 3600

  public init(project: URL, base: String, tool: URL, swift: String, testArguments: [String], jobs: Int, work: URL) {
    self.project = project
    self.base = base
    self.tool = tool
    self.swift = swift
    self.testArguments = testArguments
    self.jobs = jobs
    self.work = work
  }
}

/// Runs SwiftMutator on the lines a change added or changed, and judges each
/// mutant by rule 2 of the plan.
///
/// The order of work, and what each step rests on:
///
/// 1. The unchanged project is cloned, built from nothing and tested. If its
///    tests do not pass, nothing is judged.
/// 2. A second clone is given to the tool, which lists the mutants and
///    writes a copy with every switch in it (`mutate-without-running`).
/// 3. The tool builds that copy once and tests it as it is
///    (`run-without-mutating`). This path stops at a compile error. It does
///    not take the mutant out and build again in the same folder, as the
///    tool's `run` does, because a build on top of an instrumented build
///    folder is what rule 4 forbids.
/// 4. If the build fails, the error is traced to a mutant, that mutant's line
///    is left out, and steps 2 and 3 start again from a new clone.
/// 5. The tool's baseline, in the build with the switches in it, has to hold
///    the tests of step 1 with the same outcomes. If not, nothing is judged.
public struct MutantsRun {
  public let options: MutantsOptions
  public let progress: @Sendable (String) -> Void

  public init(options: MutantsOptions, progress: @escaping @Sendable (String) -> Void = { _ in }) {
    self.options = options
    self.progress = progress
  }

  private enum AttemptEnd {
    case noMutants
    case ran(tested: [MutantKey], results: ToolResults, logs: URL, baseline: TestLog)
    case buildFailed(blamed: [MutantKey: String])
    case failed(String)
  }

  public func run() throws -> MutantsReport {
    let files = FileManager.default
    let project = options.project.resolvingSymlinksInPath()
    let git = Git(directory: project)

    guard try git.topLevel().path == project.path else {
      throw UsageError("\(project.path) is not the root of a git repository. A project in a subfolder is not supported.")
    }
    let uncommitted = try git.uncommitted()
    guard uncommitted.isEmpty else {
      throw UsageError(
        "The project has uncommitted or untracked files, and the result is for a commit. Commit or remove them first:\n"
          + uncommitted.prefix(10).joined(separator: "\n"))
    }
    guard options.testArguments.allSatisfy({ $0 != "--parallel" }) else {
      throw UsageError("--parallel is not supported: the console output of a parallel run does not name each test.")
    }
    if files.fileExists(atPath: options.work.path),
      !(try files.contentsOfDirectory(atPath: options.work.path)).isEmpty
    {
      throw UsageError("The work folder \(options.work.path) is not empty.")
    }
    try files.createDirectory(at: options.work, withIntermediateDirectories: true)
    let work = options.work.resolvingSymlinksInPath()

    let head = try git.commit("HEAD")
    let mergeBase = try git.mergeBase(try git.commit(options.base), head)
    let changed = Diff.changedLines(inUnifiedDiff: try git.swiftDiff(from: mergeBase, to: head))
    let testArguments = options.testArguments + ["-j", String(options.jobs)]
    var report = MutantsReport(
      status: .nothingJudged, commit: head, mergeBase: mergeBase, testArguments: options.testArguments)

    func scrub(_ text: String) -> String {
      text.replacingOccurrences(of: work.path, with: "<work>").replacingOccurrences(of: project.path, with: "<project>")
    }

    // 1. The unchanged project, built from nothing.
    let name = project.lastPathComponent
    let baselineClone = work.appendingPathComponent("baseline").appendingPathComponent(name)
    try git.clone(to: baselineClone, at: head)
    progress("Building and testing the unchanged project")
    let baselineLog = work.appendingPathComponent("baseline.log")
    let baselineRun = try Shell.run(
      options.swift, ["test"] + testArguments, in: baselineClone, log: baselineLog, timeout: options.baselineTimeout)
    let ownBaseline = TestLog.parse((try? String(contentsOf: baselineLog, encoding: .utf8)) ?? "")
    let layout = try PackageLayout(
      describeJSON: Data(
        try Shell.capture(options.swift, ["package", "describe", "--type", "json"], in: baselineClone).utf8))
    func sourceText(_ path: String) -> String? {
      try? String(contentsOf: baselineClone.appendingPathComponent(path), encoding: .utf8)
    }
    func finish(_ judgements: [MutantKey: Judgement]) -> MutantsReport {
      Compose.fill(&report, changed: changed, kind: layout.kind(of:), source: sourceText, judgements: judgements)
      return report
    }

    if baselineRun.timedOut {
      report.reason = "the unchanged project's tests did not finish in \(Int(options.baselineTimeout)) s"
      return finish([:])
    }
    guard baselineRun.status == 0, !ownBaseline.anyFailure else {
      report.reason =
        "the unchanged project does not build or its tests do not pass (swift test ended with status \(baselineRun.status))"
      return finish([:])
    }
    guard !ownBaseline.cases.isEmpty, ownBaseline.countsMatchCases else {
      report.reason =
        ownBaseline.cases.isEmpty
        ? "the unchanged project's test run names no test"
        : "the unchanged project's test log names other tests than its suites count"
      return finish([:])
    }
    report.baseline = MutantsReport.Baseline(
      tests: ownBaseline.cases.count, skipped: ownBaseline.cases.filter { $0.outcome == .skipped }.count,
      sameInInstrumentedBuild: nil)

    // 2 to 4. The tool, from a new clone each time.
    let configuration = work.appendingPathComponent("swift-mutator.yml")
    try toolConfiguration(testArguments: testArguments).write(to: configuration, atomically: true, encoding: .utf8)

    var exclusions = Exclusions()
    var listed: [MutantKey]?
    var blamed: [MutantKey: String] = [:]

    for attempt in 1...max(1, options.maxAttempts) {
      progress(
        attempt == 1
          ? "Listing and testing mutants" : "Trying again without \(exclusions.lines.values.map(\.count).reduce(0, +)) line(s)")
      let leftOut = exclusions.lines.flatMap { path, lines in
        lines.map { MutantsReport.Attempt.LeftOut(path: path, line: $0) }
      }.sorted { ($0.path, $0.line) < ($1.path, $1.line) }
      let folder = work.appendingPathComponent("attempt-\(attempt)")
      let end = try self.attempt(
        folder: folder, name: name, git: git, head: head, mergeBase: mergeBase, configuration: configuration,
        exclusions: exclusions, listed: &listed)

      switch end {
      case .noMutants:
        report.attempts.append(.init(linesLeftOut: leftOut, ended: "noMutants", detail: nil))
        if listed == nil {
          report.status = .judged
          return finish([:])
        }
        // Every line with a mutant was left out. What is known is what the failed builds showed.
        report.status = .judged
        return finish(
          Compose.judgements(
            listed: listed!, tested: [], results: [], log: { _ in nil }, baseline: ownBaseline, blamed: blamed,
            timeoutSeconds: nil))

      case .failed(let why):
        report.attempts.append(.init(linesLeftOut: leftOut, ended: "failed", detail: scrub(why)))
        report.reason = scrub(why)
        return finish(unusable(listed ?? [], why: scrub(why)))

      case .buildFailed(let newlyBlamed):
        let detail = newlyBlamed.sorted { $0.key < $1.key }
          .map { "\($0.key.path):\($0.key.line): \($0.value)" }.joined(separator: "; ")
        report.attempts.append(.init(linesLeftOut: leftOut, ended: "buildFailed", detail: scrub(detail)))
        var progressMade = false
        for (key, error) in newlyBlamed {
          blamed[key] = scrub(error)
          if exclusions.leaveOut(path: key.path, line: key.line) { progressMade = true }
        }
        guard progressMade else {
          let why = "the build with the switches in it failed again at a line that was already left out"
          report.reason = why
          return finish(unusable(listed ?? [], why: why))
        }

      case .ran(let tested, let results, let logs, let toolBaseline):
        report.attempts.append(.init(linesLeftOut: leftOut, ended: "ran", detail: nil))
        report.tool.version = results.toolVersion
        report.tool.executableSHA256 = results.toolSHA256
        if let difference = Compose.difference(ownBaseline: ownBaseline, toolBaseline: toolBaseline) {
          report.baseline?.sameInInstrumentedBuild = false
          report.reason = difference
          return finish(unusable(listed ?? tested, why: difference))
        }
        report.baseline?.sameInInstrumentedBuild = true
        let extra = Set(results.mutants.map(\.key)).subtracting(tested)
        guard extra.isEmpty else {
          let why = "the tool gave results for \(extra.count) mutant(s) its plan does not list"
          report.reason = why
          return finish(unusable(listed ?? tested, why: why))
        }
        report.status = .judged
        return finish(
          Compose.judgements(
            listed: listed ?? tested, tested: tested, results: results.mutants,
            log: { name in
              (try? String(contentsOf: logs.appendingPathComponent(name), encoding: .utf8)).map(TestLog.parse)
            }, baseline: toolBaseline, blamed: blamed, timeoutSeconds: results.timeoutSeconds))
      }
    }

    let why = "the build with the switches in it still failed after \(options.maxAttempts) attempts"
    report.reason = why
    return finish(unusable(listed ?? [], why: why))
  }

  private func unusable(_ mutants: [MutantKey], why: String) -> [MutantKey: Judgement] {
    Dictionary(uniqueKeysWithValues: Set(mutants).map { ($0, Judgement.unknown(.runNotUsable, why)) })
  }

  /// One clone, one plan, one build, one run of the plan.
  private func attempt(
    folder: URL, name: String, git: Git, head: String, mergeBase: String, configuration: URL,
    exclusions: Exclusions, listed: inout [MutantKey]?
  ) throws -> AttemptEnd {
    let files = FileManager.default
    let clone = folder.appendingPathComponent(name)
    try git.clone(to: clone, at: head)
    for path in exclusions.lines.keys {
      let file = clone.appendingPathComponent(path)
      let text = try String(contentsOf: file, encoding: .utf8)
      try exclusions.applied(to: text, path: path).write(to: file, atomically: true, encoding: .utf8)
    }

    let common = ["--skip-update-check", "-c", configuration.path]
    let planned = try Shell.run(
      options.tool.path,
      ["mutate-without-running", "--since", mergeBase, "--changed-lines", "--skip-coverage"] + common,
      in: clone, log: folder.appendingPathComponent("plan.log"), timeout: options.baselineTimeout)
    guard planned.succeeded else {
      return .failed("the tool could not list the mutants (status \(planned.status)); see plan.log in the work folder")
    }
    let planFile = clone.appendingPathComponent("muter-mappings.json")
    guard files.fileExists(atPath: planFile.path) else { return .noMutants }
    let plan = try ToolPlan(json: Data(contentsOf: planFile))

    // The plan's places are the clone's. Give them the project's own line numbers.
    var idToKey: [String: MutantKey] = [:]
    var tested: [MutantKey] = []
    for mutant in plan.mutants {
      guard let line = exclusions.ownLine(ofCloneLine: mutant.key.line, path: mutant.key.path) else {
        return .failed("the tool put a mutant on a comment line this run added")
      }
      var key = mutant.key
      key.line = line
      idToKey[mutant.id] = key
      tested.append(key)
    }
    guard Set(tested).count == tested.count else {
      return .failed("the tool listed two mutants with the same place, operator and text")
    }
    if let listed {
      guard Set(tested).isSubset(of: listed) else {
        return .failed("with lines left out, the tool listed a mutant it had not listed before")
      }
    } else {
      listed = tested
    }
    if tested.isEmpty { return .noMutants }

    let copy =
      plan.mutatedProject.hasPrefix("/")
      ? URL(fileURLWithPath: plan.mutatedProject)
      : clone.appendingPathComponent(plan.mutatedProject).standardizedFileURL
    guard files.fileExists(atPath: copy.path) else {
      return .failed("the copy the plan names is not there")
    }
    // The copy may hold a build folder with a lock file in it. The one build is to start from nothing.
    try? files.removeItem(at: copy.appendingPathComponent(".build"))

    let ran = try Shell.run(
      options.tool.path, ["run-without-mutating", planFile.path, "--workers", "1", "--keep-all-logs"] + common,
      in: clone, log: folder.appendingPathComponent("run.log"), timeout: options.toolTimeout)
    if ran.timedOut { return .failed("the tool did not finish in \(Int(options.toolTimeout)) s") }

    let logsRoot = folder.appendingPathComponent("\(name)_muter_logs")
    let sessions = ((try? files.contentsOfDirectory(at: logsRoot, includingPropertiesForKeys: nil)) ?? [])
      .filter { $0.hasDirectoryPath }
    guard sessions.count == 1, let logs = sessions.first else {
      return .failed("the tool left \(sessions.count) log folders where one was expected (status \(ran.status))")
    }
    let logNames = (try? files.contentsOfDirectory(atPath: logs.path)) ?? []
    guard !logNames.contains(where: { $0.hasPrefix("failed build") }) else {
      return .failed("the tool built more than once in the same folder, so its results are not used")
    }
    guard let resultsText = try? String(contentsOf: logs.appendingPathComponent("results.jsonl"), encoding: .utf8)
    else { return .failed("the tool left no results file (status \(ran.status))") }
    let results = ToolResults(jsonLines: resultsText)
    let baselineText =
      (try? String(contentsOf: logs.appendingPathComponent("baseline run.log"), encoding: .utf8)) ?? ""

    switch results.shape {
    case .stoppedBeforeMutants(let step, let detail):
      let errors = Blame.errors(inBuildLog: baselineText).filter { $0.path.hasPrefix(copy.path + "/") }
      guard !errors.isEmpty else {
        return .failed(
          "the tool stopped at its \(step) step (\(detail)) with no compiler error in the copy; "
            + "see the tool's baseline log in the work folder")
      }
      var blamed: [MutantKey: String] = [:]
      for error in errors {
        guard let rewritten = try? String(contentsOfFile: error.path, encoding: .utf8),
          let id = Blame.switchID(above: error.line, inRewritten: rewritten), let key = idToKey[id]
        else { continue }
        if blamed[key] == nil { blamed[key] = error.message }
      }
      guard !blamed.isEmpty else {
        return .failed(
          "the build with the switches in it failed, and no mutant could be blamed: \(errors[0].message)")
      }
      return .buildFailed(blamed: blamed)

    case .unusable(let why):
      return .failed("the tool's results file is not usable: \(why) (status \(ran.status))")

    case .finished:
      guard ran.status == 0 else { return .failed("the tool ended with status \(ran.status)") }
      guard results.usedTestPlan else { return .failed("the tool's results are not from a run of the plan") }
      var ownResults = results.mutants
      for index in ownResults.indices {
        guard let line = exclusions.ownLine(ofCloneLine: ownResults[index].key.line, path: ownResults[index].key.path)
        else { return .failed("the tool gave a result on a comment line this run added") }
        ownResults[index].key.line = line
      }
      var converted = results
      converted.mutants = ownResults
      return .ran(tested: tested, results: converted, logs: logs, baseline: TestLog.parse(baselineText))
    }
  }

  /// SwiftMutator's configuration file. Each argument is written as a JSON
  /// string, which YAML reads as a double-quoted scalar.
  func toolConfiguration(testArguments: [String]) throws -> String {
    func quoted(_ text: String) throws -> String {
      String(decoding: try JSONEncoder().encode(text), as: UTF8.self).replacingOccurrences(of: "\\/", with: "/")
    }
    var lines = ["executable: \(try quoted(options.swift))", "arguments:"]
    for argument in ["test"] + testArguments { lines.append("- \(try quoted(argument))") }
    return lines.joined(separator: "\n") + "\n"
  }
}
