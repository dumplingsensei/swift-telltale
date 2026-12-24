import CryptoKit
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
  /// What follows `swift test`: traits, a filter, and so on. `-j` and `--verbose` are added.
  public var testArguments: [String]
  public var jobs: Int
  /// A folder for clones, builds and logs. It is created, and has to be empty or absent.
  public var work: URL
  /// How many times the build with the switches in it may be tried, leaving out lines after each failure.
  public var maxAttempts = 4
  public var baselineTimeout: TimeInterval = 3600
  public var toolTimeout: TimeInterval = 6 * 3600
  /// How long the whole check may take, if there is a limit.
  public var limit: TimeLimit?

  public init(project: URL, base: String, tool: URL, swift: String, testArguments: [String], jobs: Int, work: URL) {
    self.project = project
    self.base = base
    self.tool = tool
    self.swift = swift
    self.testArguments = testArguments
    self.jobs = jobs
    self.work = work
  }

  /// Arguments that would move the build out of the folder this run checks,
  /// skip the build, take the test names out of the output, or change how
  /// the tests are run and where their report goes, which the checks set.
  static let refused = [
    "--scratch-path", "--build-path", "--package-path", "--chdir", "-C", "--skip-build", "--parallel",
    "--no-parallel", "--num-workers", "--xunit-output", "--quiet", "-q", "--list-tests", "-l", "--show-codecov-path",
    "--show-coverage-path", "--show-code-coverage-path",
  ]
  static let verbosity = ["-v", "--verbose", "--very-verbose", "--vv"]
  /// The options of `swift test` whose value is a flag for another tool.
  static let passedOn = ["-Xcc", "-Xswiftc", "-Xlinker", "-Xcxx", "-Xbuild-tools-swiftc", "-Xmanifest", "-Xxcbuild"]

  /// The arguments that are `swift test`'s own: all but those that follow an option whose value is a
  /// flag for another tool.
  static func own(_ arguments: [String]) -> [String] {
    var out: [String] = []
    var isForAnotherTool = false
    for argument in arguments {
      if !isForAnotherTool { out.append(argument) }
      isForAnotherTool = !isForAnotherTool && passedOn.contains(argument)
    }
    return out
  }

  /// The first argument that is refused, if any. `--name=value` is read as `--name`.
  ///
  /// `@file` is refused too: `swift test` reads more arguments from that file, after this has looked,
  /// and the file can be one the change touched. So is a run of the short flags `q`, `v`, `l` and `s`
  /// with `q` or `l` in it. What follows `-Xswiftc`, `-Xlinker` and their like is a flag for another
  /// tool, and only the first of these is asked of it. What follows that is `swift test`'s again,
  /// whatever the flag for the other tool reads like.
  public static func refusedArgument(in arguments: [String]) -> String? {
    var isForAnotherTool = false
    for argument in arguments {
      if argument.hasPrefix("@") { return argument }
      if isForAnotherTool {
        isForAnotherTool = false
        continue
      }
      if passedOn.contains(argument) {
        isForAnotherTool = true
        continue
      }
      if argument.wholeMatch(of: #/-[qvls]*[ql][qvls]*/#) != nil { return argument }
      if refused.contains(where: { argument == $0 || ($0.hasPrefix("--") && argument.hasPrefix($0 + "=")) }) { return argument }
    }
    return nil
  }
}

/// Runs SwiftMutator on the lines a change added or changed, and judges each
/// mutant by rule 2 of the plan.
///
/// The order of work, and what each step rests on:
///
/// 1. The project is cloned, the text of the changed files is read, and they
///    are sorted by the package's description, which takes no build. If the
///    change has no line in a source file, or changes the source files it has
///    lines in by blank and comment lines alone (`Git.changedCommentsAlone`),
///    the run ends here: nothing is built, and the tool is not run.
/// 2. A second clone is made. In it the tool is offered the changed lines of
///    source files as "the lines changed since" a base made for the purpose
///    (`Git.offer`), lists the mutants on them, and writes a copy with every
///    switch in it (`mutate-without-running`). The code under test is not
///    edited at any point. If this first list holds no mutant on a changed
///    line, the run ends here, judged, with nothing built and no test run. A
///    comment in the source can be why (`MutantsReport.File.muterDisable`).
///    If the list cannot be had or read, nothing is judged.
/// 3. The unchanged project, in the first clone, is built from nothing and
///    tested. If its tests do not pass, nothing is judged. This comes after
///    the list because it is most of the time, and with nothing listed there
///    is nothing for it to be compared with. If the files could not be sorted
///    in step 1, it comes before step 2.
/// 4. The tool builds the copy of step 2 once and tests it as it is
///    (`run-without-mutating`). This path stops at a compile error. It does
///    not take the mutant out and build again in the same folder, as the
///    tool's `run` does, because a build on top of an instrumented build
///    folder is what rule 4 forbids.
/// 5. If the build fails, the error is traced to a mutant, that mutant's line
///    is no longer offered, and steps 2 and 4 start again from a new clone. A
///    list that is empty then says nothing new: what is known of the mutants
///    listed at first is what the failed builds showed.
/// 6. The tool's baseline, in the build with the switches in it, has to hold
///    the tests of step 3 with the same outcomes. If not, nothing is judged.
/// 7. Each mutant is judged from its result line and its own test log.
///
/// With a time limit, every step is held to it from the clone on. If it is
/// reached, the check ends there and nothing is judged: what was judged until
/// then is not given in part.
public struct MutantsRun {
  public let options: MutantsOptions
  public let progress: @Sendable (String) -> Void

  public init(options: MutantsOptions, progress: @escaping @Sendable (String) -> Void = { _ in }) {
    self.options = options
    self.progress = progress
  }

  /// A clone in which the tool listed the mutants and wrote its copy, with nothing built yet.
  private struct Planned {
    let clone: URL
    let planFile: URL
    /// The copy with every switch in it, beside the clone.
    let copy: URL
    let plan: ToolPlan
    /// The plan's mutants on changed lines. There is at least one.
    let tested: [MutantKey]
  }

  private enum Listing {
    /// The tool listed no mutant on a changed line.
    case nothing
    case planned(Planned)
    case failed(String)
  }

  private struct Ran {
    /// The plan's mutants on changed lines, and how many it held on other lines.
    let tested: [MutantKey]
    let onOtherLines: Int
    let sharedSwitch: Set<MutantKey>
    let switchIDs: [MutantKey: String]
    let results: ToolResults
    let logs: URL
    let baseline: TestLog
  }

  private enum AttemptEnd {
    case noMutants
    case ran(Ran)
    case buildFailed(blamed: [MutantKey: String])
    case failed(String)
  }

  public func run() throws -> MutantsReport {
    let setup = try RunSetup(
      project: options.project, base: options.base, work: options.work, testArguments: options.testArguments,
      jobs: options.jobs, reserved: ["muter-mappings.json", ".build"])
    var report = MutantsReport(
      status: .nothingJudged, commit: setup.head, mergeBase: setup.mergeBase, testArguments: options.testArguments)
    report.tool.executableSHA256 = try Self.sha256(of: options.tool)
    var known = Known()
    // The setup's commands are not under the limit, so that there is always an output that names the commits.
    let ended = Result { try Shell.$limit.withValue(options.limit) { try check(setup, &report, &known) } }

    // Here, and only here, it is asked whether the check ran out of time: an error of the limit may have been turned
    // into something else on its way.
    guard let why = options.limit?.reason else { return try ended.get() }
    report.status = .nothingJudged
    report.reason = why
    (report.coverage, report.counts, report.files) = (nil, .init(), [])
    if let leftOut = known.attempt { report.attempts.append(.init(linesLeftOut: leftOut, ended: "timeLimit")) }
    if let kinds = known.kinds {
      Compose.fill(
        &report, changed: known.changed, kind: { kinds[$0] ?? .other }, source: { known.texts[$0] },
        judgements: Self.unknown(known.listed ?? [], why))
    } else {
      report.linesNotCounted = true
    }
    report.scrub(with: setup.scrubber)
    return report
  }

  /// What a run has found out so far, for the output if the time limit ends it.
  private struct Known {
    /// By file, the lines the change added or changed.
    var changed: [String: [Int]] = [:]
    /// By file, the text of each of those that could be read, as it was before anything ran.
    var texts: [String: String] = [:]
    /// What kind of file each is, once they were sorted.
    var kinds: [String: FileKind]?
    /// The mutants of the first plan that are on a changed line, once there is one.
    var listed: [MutantKey]?
    /// The lines left out of the attempt that is under way and not yet in the report. The first is under way from the
    /// start, but not while the unchanged project is built and tested, so that a report with an attempt and no
    /// baseline is one of a run that built nothing.
    var attempt: [MutantsReport.Attempt.LeftOut]? = []
  }

  /// The text of each file in a clone in which nothing has run yet. It is read there and not from git's objects, so that
  /// a file stored through a filter reads as the mutation tool sees it. A file that cannot be read is left out, and so is
  /// a symbolic link, which is not followed: it can lead out of the clone, to what has no end.
  static func texts(of paths: some Sequence<String>, in clone: URL) -> [String: String] {
    var texts: [String: String] = [:]
    for path in paths {
      let file = clone.appendingPathComponent(path)
      guard (try? file.resourceValues(forKeys: [.isRegularFileKey]))?.isRegularFile == true else { continue }
      texts[path] = try? String(contentsOf: file, encoding: .utf8)
    }
    return texts
  }

  /// Each of the mutants as not determinable for one reason.
  private static func unknown(_ mutants: [MutantKey], _ why: String) -> [MutantKey: Judgement] {
    Dictionary(uniqueKeysWithValues: Set(mutants).map { ($0, Judgement.unknown(.runNotUsable, why)) })
  }

  /// The check itself, from the clone on.
  private func check(_ setup: RunSetup, _ report: inout MutantsReport, _ known: inout Known) throws -> MutantsReport {
    let (project, git, head, mergeBase) = (setup.project, setup.git, setup.head, setup.mergeBase)
    let (work, scrubber, testArguments) = (setup.work, setup.scrubber, setup.testArguments)
    options.limit?.now("the project was copied and its changed files were sorted")
    let changed = try git.changedSwiftLines(from: mergeBase, to: head)
    known.changed = changed

    let name = project.lastPathComponent
    // The clone the unchanged project is built and tested in. Its tests may write over a source file, and what is said of
    // a line is to be of the commit, so the texts are read before anything runs here.
    let baselineClone = work.appendingPathComponent("baseline").appendingPathComponent(name)
    _ = try git.clone(to: baselineClone, at: head)
    known.texts = Self.texts(of: changed.keys, in: baselineClone)

    var ranInBaseline: [MutantKey: Bool] = [:]
    var blockEntered: [MutantKey: Bool] = [:]
    func finish(_ judgements: [MutantKey: Judgement]) -> MutantsReport {
      Compose.fill(
        &report, changed: changed, kind: { known.kinds?[$0] ?? .other }, source: { known.texts[$0] },
        judgements: judgements, ranInBaseline: ranInBaseline, blockEntered: blockEntered)
      report.scrub(with: scrubber)
      return report
    }
    func refuse(_ why: String, _ mutants: [MutantKey] = []) -> MutantsReport {
      report.status = .nothingJudged
      report.reason = why
      return finish(Self.unknown(mutants, why))
    }
    /// The package as its description has it, which takes no build.
    func describedPackage() throws -> PackageLayout {
      try PackageLayout(
        describeJSON: Data(
          try Shell.capture(options.swift, ["package", "describe", "--type", "json"], in: baselineClone).utf8))
    }
    /// The changed lines of the source files, by file.
    func sourceLines(_ kinds: [String: FileKind]) -> [String: Set<Int>] {
      changed.filter { kinds[$0.key] == .source }.mapValues { Set($0) }
    }

    // The files are sorted by the package as the commit has it: what a run of the tests might write over the
    // manifest is not seen here. If they cannot be sorted before a build, the run goes on with the build, and
    // says below what that says.
    let early: (kinds: [String: FileKind], ofCommentsAlone: Bool)? = try? {
      let layout = try describedPackage()
      let kinds = try Self.kinds(of: changed.keys, at: head, git: git, layout: layout)
      return (kinds, try Self.changesCommentsAlone(kinds, from: mergeBase, to: head, git: git, layout: layout))
    }()
    try options.limit?.check()
    // A change with no line in a source file has no line for this check, whatever a build would show, and one of
    // comments alone has no line that a mutant could be made of. So nothing is built for either, and the
    // mutation tool is not run.
    if let early, early.ofCommentsAlone || !early.kinds.values.contains(.source) {
      known.kinds = early.kinds
      report.status = .judged
      return finish([:])
    }

    let configuration = work.appendingPathComponent("swift-mutator.yml")
    try toolConfiguration(testArguments: testArguments).write(to: configuration, atomically: true, encoding: .utf8)
    let firstFolder = work.appendingPathComponent("attempt-1")

    // The first list, before anything is built. With nothing on it, the run of the unchanged project would have
    // nothing to be compared with, so it is not made. A list that fails is a reason for nothing judged, and
    // never an empty one.
    var first: (planned: Planned, lines: [String: Set<Int>])?
    if let early {
      known.kinds = early.kinds
      let lines = sourceLines(early.kinds)
      progress("Listing mutants")
      options.limit?.now("the small changes were listed")
      let listing: Listing
      do {
        listing = try list(
          folder: firstFolder, name: name, git: git, head: head, configuration: configuration, changedSource: lines,
          leftOut: [:], listed: &known.listed)
      } catch let reached as TimeLimit.Reached {
        throw reached
      } catch {
        listing = .failed("\(error)")
      }
      switch listing {
      case .nothing:
        report.attempts.append(.init(linesLeftOut: [], ended: "noMutants"))
        report.status = .judged
        return finish([:])
      case .failed(let why):
        report.attempts.append(.init(linesLeftOut: [], ended: "failed", detail: why))
        return refuse(why, known.listed ?? [])
      case .planned(let planned): first = (planned, lines)
      }
    }

    // The unchanged project, built from nothing.
    progress("Building and testing the unchanged project")
    options.limit?.now("the unchanged project was built and tested")
    known.attempt = nil
    let baselineLog = work.appendingPathComponent("baseline.log")
    // The same run gives line coverage, which is what can tell a survivor a test ran from one no test got to.
    // If the user's arguments say either way, they stand.
    let saysEitherWay = options.testArguments.contains { $0 == "--enable-code-coverage" || $0 == "--disable-code-coverage" }
    let withCoverage = saysEitherWay ? [] : ["--enable-code-coverage"]
    // The tests' lines go to standard output. The build's and SwiftPM's own messages go to standard error,
    // and are kept in a file of their own, so that none can land in the middle of a test's line.
    let baselineRun = try Shell.run(
      options.swift, ["test"] + testArguments + withCoverage, in: baselineClone, output: baselineLog,
      errors: work.appendingPathComponent("baseline.err"), timeout: options.baselineTimeout)
    let ownBaseline = TestLog.parse((try? String(contentsOf: baselineLog, encoding: .utf8)) ?? "")
    options.limit?.now("the changed files were sorted again")
    let kinds = try Self.kinds(of: changed.keys, at: head, git: git, layout: try describedPackage())
    known.kinds = kinds
    let changedSource = sourceLines(kinds)

    if baselineRun.timedOut {
      return refuse("the unchanged project's tests did not finish in \(Int(options.baselineTimeout)) s")
    }
    guard baselineRun.status == 0, !ownBaseline.anyFailure else {
      return refuse(
        "the unchanged project does not build or its tests do not pass (swift test ended with status \(baselineRun.status))"
      )
    }
    guard !ownBaseline.cases.isEmpty else { return refuse("the unchanged project's test run names no test") }
    guard ownBaseline.countsMatchCases, ownBaseline.unfinished.isEmpty else {
      return refuse("the unchanged project's test log names other tests than its totals count")
    }
    guard Self.holdsBuildProducts(baselineClone.appendingPathComponent(".build")) else {
      return refuse("the unchanged project was not built in the folder this run made for it")
    }
    report.baseline = MutantsReport.Baseline(
      tests: ownBaseline.cases.count, skipped: ownBaseline.cases.filter { $0.outcome == .skipped }.count,
      sameInInstrumentedBuild: nil)

    // The files are sorted otherwise after the build than before it, as when a test writes over the manifest. The
    // first list is then of other lines than these, so it is put aside and made again.
    if let made = first, made.lines != changedSource {
      (first, known.listed) = (nil, nil)
      try FileManager.default.moveItem(at: firstFolder, to: work.appendingPathComponent("list-of-other-lines"))
    }

    // The tool, from a new clone each time. The first is the one the list was made in, if it was.
    var leftOut: [String: Set<Int>] = [:]
    var blamed: [MutantKey: String] = [:]

    for attempt in 1...max(1, options.maxAttempts) {
      let leftOutCount = leftOut.values.map(\.count).reduce(0, +)
      progress(
        attempt > 1 ? "Trying again without \(leftOutCount) line(s)"
          : first == nil ? "Listing and testing mutants" : "Testing mutants")
      let leftOutList = leftOut.flatMap { path, lines in
        lines.map { MutantsReport.Attempt.LeftOut(path: path, line: $0) }
      }.sorted { ($0.path, $0.line) < ($1.path, $1.line) }
      known.attempt = leftOutList
      options.limit?.now("the small changes were tried")
      func record(_ ended: String, _ detail: String? = nil) {
        known.attempt = nil
        report.attempts.append(.init(linesLeftOut: leftOutList, ended: ended, detail: detail))
      }

      let end: AttemptEnd
      do {
        let listing: Listing
        if attempt == 1, let first {
          listing = .planned(first.planned)
        } else {
          listing = try list(
            folder: work.appendingPathComponent("attempt-\(attempt)"), name: name, git: git, head: head,
            configuration: configuration, changedSource: changedSource, leftOut: leftOut, listed: &known.listed)
        }
        switch listing {
        case .nothing: end = .noMutants
        case .failed(let why): end = .failed(why)
        case .planned(let planned): end = try runPlan(planned, configuration: configuration)
        }
      } catch let reached as TimeLimit.Reached {
        throw reached
      } catch {
        end = .failed("\(error)")
      }

      switch end {
      case .noMutants:
        record("noMutants")
        report.status = .judged
        // With lines left out, what is known of the mutants listed before is what the failed builds showed.
        return finish(
          Compose.judgements(
            listed: known.listed ?? [], tested: [], results: [], log: { _ in nil }, baseline: ownBaseline,
            blamed: blamed, timeoutSeconds: nil))

      case .failed(let why):
        record("failed", why)
        return refuse(why, known.listed ?? [])

      case .buildFailed(let newlyBlamed):
        record(
          "buildFailed",
          newlyBlamed.sorted { $0.key < $1.key }.map { "\($0.key.path):\($0.key.line): \($0.value)" }
            .joined(separator: "; "))
        var progressMade = false
        for (key, error) in newlyBlamed {
          blamed[key] = error
          if leftOut[key.path, default: []].insert(key.line).inserted { progressMade = true }
        }
        guard progressMade else {
          return refuse(
            "the build with the switches in it failed again at a line that was already left out", known.listed ?? [])
        }

      case .ran(let ran):
        record("ran")
        report.tool.version = ran.results.toolVersion
        guard ran.results.toolSHA256 == nil || ran.results.toolSHA256 == report.tool.executableSHA256 else {
          return refuse("the tool reports another executable than the one this run started", known.listed ?? ran.tested)
        }
        if let difference = Compose.difference(ownBaseline: ownBaseline, toolBaseline: ran.baseline) {
          report.baseline?.sameInInstrumentedBuild = false
          return refuse(difference, known.listed ?? ran.tested)
        }
        report.baseline?.sameInInstrumentedBuild = true
        report.counts.mutants.testedButNotReported = ran.onOtherLines
        report.status = .judged
        let judged = Compose.judgements(
            listed: known.listed ?? ran.tested, tested: ran.tested, results: ran.results.mutants,
            log: { result in
              // The log a result names has to be that mutant's own, by what its first lines say.
              guard let name = result.log,
                let text = try? String(contentsOf: ran.logs.appendingPathComponent(name), encoding: .utf8),
                TestLog.isLog(of: result.key, text)
              else { return nil }
              return TestLog.parse(text)
            }, baseline: ran.baseline, blamed: blamed, sharedSwitch: ran.sharedSwitch, switchIDs: ran.switchIDs,
            timeoutSeconds: ran.results.timeoutSeconds)

        // What the tool recorded of each mutant that has one result: whether the block it is in was entered.
        var resultCounts: [MutantKey: Int] = [:]
        for result in ran.results.mutants { resultCounts[result.key, default: 0] += 1 }
        for result in ran.results.mutants where resultCounts[result.key] == 1 {
          blockEntered[result.key] = result.activated
        }

        // Line coverage of the unchanged project's run, checked against what the mutants themselves show.
        options.limit?.now("it was looked up which lines the tests ran")
        var note = MutantsReport.CoverageNote(read: false)
        do {
          let coverage = try Coverage(
            exportJSON: try exportCoverage(of: baselineClone, to: work.appendingPathComponent("coverage.json")))
          // By file: the name coverage has for it, and its lines as the run that was measured had them.
          var known: [String: (name: String, lines: [String])?] = [:]
          let checked = CoverageCheck.ranInBaseline(judgements: judged) { key in
            if known[key.path] == nil {
              let text = try? String(contentsOf: baselineClone.appendingPathComponent(key.path), encoding: .utf8)
              let name = coverage.name(of: key.path, builtIn: baselineClone)
              known[key.path] = .some(name.flatMap { name in text.map { (name, $0.lines) } })
            }
            guard let file = known[key.path]! else { return nil }
            return coverage.lineRan(key.line, inFile: file.name, lines: file.lines)
          }
          note.read = true
          note.filesNotUsed = checked.notUsed.sorted { $0.key < $1.key }.map { .init(path: $0.key, why: $0.value) }
          ranInBaseline = checked.ran
        } catch let reached as TimeLimit.Reached {
          throw reached
        } catch {
          note.whyNot = scrubber.message("\(error)")
        }
        report.coverage = note
        return finish(CoverageCheck.applying(ranInBaseline, to: judged))
      }
    }
    return refuse(
      "the build with the switches in it still failed after \(options.maxAttempts) attempts", known.listed ?? [])
  }

  /// Each changed Swift file's kind, by the package's description. A source file that the commit holds as
  /// a symbolic link, or as anything but a file, is not mutated.
  static func kinds(
    of paths: some Sequence<String>, at head: String, git: Git, layout: PackageLayout
  ) throws -> [String: FileKind] {
    var kinds: [String: FileKind] = [:]
    for path in paths {
      let kind = layout.kind(of: path)
      let ordinary = try git.file(path, at: head) != nil
      kinds[path] = kind == .source && !ordinary ? .other : kind
    }
    return kinds
  }

  /// Whether the source files with changed lines are each changed in blank and comment lines alone. The
  /// other files of the change are not asked about: this check looks at source lines only.
  static func changesCommentsAlone(
    _ kinds: [String: FileKind], from base: String, to head: String, git: Git, layout: PackageLayout
  ) throws -> Bool {
    try git.changedCommentsAlone(in: kinds.filter { $0.value == .source }.keys.sorted(), from: base, to: head, layout: layout)
  }

  /// The arguments both of the tool's commands get.
  private static func common(_ configuration: URL) -> [String] { ["--skip-update-check", "-c", configuration.path] }

  /// One clone and one plan of the tool's in it. Nothing is built.
  ///
  /// - Parameter listed: the mutants of the first plan that are on a changed line. The first call sets it,
  ///   and a later one may list no other.
  private func list(
    folder: URL, name: String, git: Git, head: String, configuration: URL, changedSource: [String: Set<Int>],
    leftOut: [String: Set<Int>], listed: inout [MutantKey]?
  ) throws -> Listing {
    let files = FileManager.default
    let cloneFolder = folder.appendingPathComponent(name)
    let clone = try git.clone(to: cloneFolder, at: head)
    try clone.followReplacements()

    var offered: [String: Set<Int>] = [:]
    for (path, lines) in changedSource {
      guard let file = try clone.file(path, at: head) else { return .failed("\(path) is not an ordinary file") }
      offered[path] = Offer.lines(in: file.bytes, changed: lines, leftOut: leftOut[path] ?? [])
    }
    let since = try clone.offer(lines: offered)

    // The tool leaves an old plan alone when it finds no mutant, so a plan here has to be this run's.
    let planFile = cloneFolder.appendingPathComponent("muter-mappings.json")
    guard !files.fileExists(atPath: planFile.path), !files.fileExists(atPath: cloneFolder.appendingPathComponent(".build").path)
    else { return .failed("the clone holds a plan or a build folder before the tool has run") }

    let planned = try Shell.run(
      options.tool.path,
      ["mutate-without-running", "--since", since, "--changed-lines", "--skip-coverage"] + Self.common(configuration),
      in: cloneFolder, output: folder.appendingPathComponent("plan.log"), timeout: options.baselineTimeout)
    guard planned.succeeded else {
      return .failed("the tool could not list the mutants (status \(planned.status)); see plan.log in the work folder")
    }
    guard files.fileExists(atPath: planFile.path) else { return .nothing }
    let plan = try ToolPlan(json: Data(contentsOf: planFile))

    let keys = plan.mutants.map(\.key)
    guard Set(keys).count == keys.count else {
      return .failed("the tool listed two mutants with the same place, operator and text")
    }
    // A mutant is reported under the line the tool records it at. That is where a removed call ends, and where
    // most others start. One recorded at a line that did not change is tested and counted, and not reported: it is
    // on a line that only reads the same as a changed one, or its code covers a changed line and is recorded at
    // another.
    let tested = keys.filter { changedSource[$0.path]?.contains($0.line) ?? false }
    if let listed {
      guard Set(tested).isSubset(of: listed) else {
        return .failed("with lines left out, the tool listed a mutant it had not listed before")
      }
    } else {
      listed = tested
    }
    if tested.isEmpty { return .nothing }

    let copy = folder.appendingPathComponent("\(name)_plan.noindex")
    guard cloneFolder.appendingPathComponent(plan.mutatedProject).standardizedFileURL.path == copy.path,
      files.fileExists(atPath: copy.path)
    else { return .failed("the plan does not name the copy this run expects beside the clone, or it is not there") }
    return .planned(Planned(clone: cloneFolder, planFile: planFile, copy: copy, plan: plan, tested: tested))
  }

  /// One build of the copy a plan was made with, and one run of the plan.
  private func runPlan(_ planned: Planned, configuration: URL) throws -> AttemptEnd {
    let files = FileManager.default
    let (plan, copy, folder) = (planned.plan, planned.copy, planned.copy.deletingLastPathComponent())
    let keys = plan.mutants.map(\.key)
    var idCounts: [String: Int] = [:]
    for mutant in plan.mutants { idCounts[mutant.id, default: 0] += 1 }
    let sharedSwitch = Set(plan.mutants.filter { idCounts[$0.id]! > 1 }.map(\.key))

    // The tool leaves a build folder with a lock file in the copy. The one build is to start from nothing.
    let build = copy.appendingPathComponent(".build")
    if files.fileExists(atPath: build.path) { try files.removeItem(at: build) }

    let ran = try Shell.run(
      options.tool.path,
      ["run-without-mutating", planned.planFile.path, "--workers", "1", "--keep-all-logs"] + Self.common(configuration),
      in: planned.clone, output: folder.appendingPathComponent("run.log"), timeout: options.toolTimeout)
    if ran.timedOut { return .failed("the tool did not finish in \(Int(options.toolTimeout)) s") }

    let logsRoot = folder.appendingPathComponent("\(planned.clone.lastPathComponent)_muter_logs")
    let sessions = try files.contentsOfDirectory(at: logsRoot, includingPropertiesForKeys: nil)
      .filter { $0.hasDirectoryPath }
    guard sessions.count == 1, let logs = sessions.first else {
      return .failed("the tool left \(sessions.count) log folders where one was expected (status \(ran.status))")
    }
    guard !(try files.contentsOfDirectory(atPath: logs.path)).contains(where: { $0.hasPrefix("failed build") }) else {
      return .failed("the tool built more than once in the same folder, so its results are not used")
    }
    let results = ToolResults(
      jsonLines: try String(contentsOf: logs.appendingPathComponent("results.jsonl"), encoding: .utf8))
    let baselineText =
      (try? String(contentsOf: logs.appendingPathComponent("baseline run.log"), encoding: .utf8)) ?? ""

    switch results.shape {
    case .stoppedBeforeMutants(let step, let detail, let reason):
      guard ran.status == 3, step == "baseline", reason == "failed" else {
        return .failed("the tool stopped at its \(step) step (\(detail), \(reason), status \(ran.status))")
      }
      let errors = Blame.errors(inBuildLog: baselineText).filter {
        URL(fileURLWithPath: $0.path).standardizedFileURL.path.hasPrefix(copy.path + "/")
      }
      guard !errors.isEmpty else {
        return .failed(
          "the tool's baseline failed (\(detail)) with no compiler error in the copy; "
            + "see the tool's baseline log in the work folder")
      }
      var idToKey: [String: MutantKey] = [:]
      for mutant in plan.mutants where idCounts[mutant.id] == 1 { idToKey[mutant.id] = mutant.key }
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
      guard Self.holdsBuildProducts(build) else {
        return .failed("the copy with the switches in it was not built in its own build folder")
      }
      guard !results.mutants.isEmpty, Set(results.mutants.map(\.key)).isSubset(of: keys) else {
        return .failed("the tool gave no results, or results for mutants its plan does not list")
      }
      return .ran(
        Ran(
          tested: planned.tested, onOtherLines: keys.count - planned.tested.count, sharedSwitch: sharedSwitch,
          switchIDs: Dictionary(uniqueKeysWithValues: plan.mutants.map { ($0.key, $0.id) }), results: results,
          logs: logs, baseline: TestLog.parse(baselineText)))
    }
  }

  /// Line coverage of the test run just made in `clone`, over every test bundle of the package.
  ///
  /// The file `swift test` writes itself is not used. It is an export over
  /// one test bundle, so a package with several holds the source files of
  /// one bundle's targets only. The profile data it is made from holds
  /// them all, so the export is made again here with every bundle named.
  func exportCoverage(of clone: URL, to file: URL) throws -> Data {
    let files = FileManager.default
    let codecov = URL(
      fileURLWithPath: try Shell.capture(
        options.swift, ["test", "--show-codecov-path"] + options.testArguments, in: clone
      ).trimmingCharacters(in: .whitespacesAndNewlines)
    ).deletingLastPathComponent()
    let profile = codecov.appendingPathComponent("default.profdata")
    guard files.fileExists(atPath: profile.path) else {
      throw CommandFailure(description: "the test run left no profile data")
    }
    // A test bundle is a folder with the binary inside it on macOS, and the binary itself elsewhere.
    let products = codecov.deletingLastPathComponent()
    let binaries = try files.contentsOfDirectory(at: products, includingPropertiesForKeys: nil)
      .filter { $0.pathExtension == "xctest" }.sorted { $0.path < $1.path }
      .map { bundle -> URL in
        let inside = bundle.appendingPathComponent("Contents/MacOS")
          .appendingPathComponent(bundle.deletingPathExtension().lastPathComponent)
        return files.fileExists(atPath: inside.path) ? inside : bundle
      }
    guard let first = binaries.first else { throw CommandFailure(description: "the build left no test bundle") }
    guard let tool = (try? Shell.capture("/usr/bin/xcrun", ["-f", "llvm-cov"], in: clone))?
      .trimmingCharacters(in: .whitespacesAndNewlines) ?? Shell.find("llvm-cov")
    else { throw CommandFailure(description: "no llvm-cov was found") }
    let exported = try Shell.run(
      tool, ["export", "-instr-profile=\(profile.path)", first.path] + binaries.dropFirst().flatMap { ["-object", $0.path] },
      in: clone, output: file, errors: file.appendingPathExtension("err"), timeout: 600)
    guard exported.succeeded else {
      throw CommandFailure(description: "llvm-cov export ended with status \(exported.status)")
    }
    return try Data(contentsOf: file)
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

  /// Whether a build folder holds a compiled Swift module, which it does only if a build wrote to it.
  static func holdsBuildProducts(_ build: URL) -> Bool {
    guard let walker = FileManager.default.enumerator(at: build, includingPropertiesForKeys: nil) else { return false }
    for case let file as URL in walker where file.pathExtension == "swiftmodule" { return true }
    return false
  }

  static func sha256(of file: URL) throws -> String {
    SHA256.hash(data: try Data(contentsOf: file)).map { String(format: "%02x", $0) }.joined()
  }
}

/// Takes this machine's folders and name out of text that goes into the report.
public struct Scrubber: Sendable {
  let replacements: [(String, String)]

  public init(work: URL, project: URL) {
    var replacements = [(work.path, "<work>"), (project.path, "<project>"), (NSHomeDirectory(), "<home>")]
    let host = ProcessInfo.processInfo.hostName
    for name in Set([host, String(host.split(separator: ".").first ?? "")]) where name.count > 3 {
      replacements.append((name, "<host>"))
    }
    self.replacements = replacements.filter { $0.0.count > 1 }.sorted { $0.0.count > $1.0.count }
  }

  /// For text the user gave, such as a test argument: this machine's folders and name are replaced.
  public func callAsFunction(_ text: String) -> String {
    replacements.reduce(text) { $0.replacingOccurrences(of: $1.0, with: $1.1) }
  }

  /// For text the wrapper wrote around a message of the compiler or the
  /// tool: the same, and another absolute path is cut down to its last part
  /// where it can be told to be one, which is when it has two parts or more
  /// and no space. This is a best effort on free text, not a guarantee.
  public func message(_ text: String) -> String {
    self(text).replacing(#/(^|[^\w<>.])/(?:[^\s/:'"]+/)+/#) { String($0.1) }
  }
}

extension MutantsReport {
  /// Applies the scrubber to every text that did not come from the project's sources.
  mutating func scrub(with scrubber: Scrubber) {
    reason = reason.map { scrubber.message($0) }
    tool.version = tool.version.map { scrubber.message($0) }
    testArguments = testArguments.map { scrubber($0) }
    for index in attempts.indices { attempts[index].detail = attempts[index].detail.map { scrubber.message($0) } }
    for file in files.indices {
      for line in files[file].lines.indices {
        for mutant in files[file].lines[line].mutants.indices {
          files[file].lines[line].mutants[mutant].detail = files[file].lines[line].mutants[mutant].detail.map {
            scrubber.message($0)
          }
        }
      }
    }
  }
}
