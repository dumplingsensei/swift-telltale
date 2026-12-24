import Foundation
import Testing

@testable import TelltaleCore

/// A command that ends at its own time limit or at the check's, and what is left of its session.
///
/// Each limit here is of a second or more, and a command that is not stopped goes on for a minute: what is
/// asked is on which side of 30 s it ended, which a slow machine does not change.
///
/// One test at a time: they time commands.
@Suite(.serialized) struct TimeLimitTests {
  private static let root = URL(fileURLWithPath: "/")

  private func scratch() -> URL {
    FileManager.default.temporaryDirectory.appendingPathComponent("telltale-test-\(UUID().uuidString)")
  }

  /// The processes a command wrote to its log, each as "<its id> <its group's id>".
  private func written(in log: URL) -> [(pid: pid_t, group: pid_t)] {
    ((try? String(contentsOf: log, encoding: .utf8)) ?? "").lines.compactMap { line in
      let numbers = line.split(separator: " ").compactMap { pid_t($0) }
      return numbers.count == 2 ? (numbers[0], numbers[1]) : nil
    }
  }

  /// Ends what a test started, if the behaviour under test did not, and removes its log.
  private func clean(_ log: URL) {
    for (pid, _) in written(in: log) where pid > 1 { kill(pid, SIGKILL) }
    try? FileManager.default.removeItem(at: log)
  }

  /// Starts, in a process group of its own, a child that ignores SIGTERM and sleeps for a minute, and waits until it
  /// has written its id and its group's to the log, which is the script's standard output and is given as $1.
  private static let startsAChildThatStays =
    "set -m; sh -c 'trap \"\" TERM; ps -o pid=,pgid= -p $$; exec sleep 60' & while [ ! -s \"$1\" ]; do sleep 0.05; done; "

  @Test func endsACommandAtTheLimitAndSaysSoWithAnErrorOfItsOwn() throws {
    let log = scratch()
    defer { clean(log) }
    let limit = TimeLimit(seconds: 1)
    limit.now("it slept")
    let start = Date()
    #expect(throws: TimeLimit.Reached.self) {
      try Shell.$limit.withValue(limit) {
        try Shell.run("/bin/sh", ["-c", "sleep 60"], in: Self.root, output: log, timeout: 100, grace: 1)
      }
    }
    #expect(Date().timeIntervalSince(start) < 30)
    #expect(limit.reason == "the time limit of 1 s for this check was reached while it slept, so the check ended there")
    // It is remembered as it was, whatever comes after.
    limit.now("it did something else")
    #expect(throws: TimeLimit.Reached.self) { try limit.check() }
    #expect(limit.reason?.contains("while it slept") == true)
    // The same for a command whose output is read.
    let another = TimeLimit(seconds: 1)
    #expect(throws: TimeLimit.Reached.self) {
      try Shell.$limit.withValue(another) { try Shell.capture("/bin/sh", ["-c", "sleep 60"], in: Self.root, grace: 1) }
    }
  }

  @Test func aCommandsOwnTimeoutBeforeTheLimitIsItsOwn() throws {
    let log = scratch()
    defer { clean(log) }
    let limit = TimeLimit(seconds: 100)
    let result = try Shell.$limit.withValue(limit) {
      try Shell.run("/bin/sh", ["-c", "sleep 60"], in: Self.root, output: log, timeout: 1, grace: 1)
    }
    #expect(result.timedOut)
    #expect(result.seconds < 30)
    #expect(limit.reason == nil)
    #expect(throws: CommandFailure.self) {
      try Shell.$limit.withValue(limit) { try Shell.capture("/bin/sh", ["-c", "exit 1"], in: Self.root) }
    }
    #expect(limit.reason == nil)
  }

  @Test func startsNothingOnceTheLimitHasPassed() throws {
    let made = scratch()
    let log = scratch()
    defer { clean(log) }
    defer { try? FileManager.default.removeItem(at: made) }
    for limit in [TimeLimit(seconds: 0), TimeLimit(seconds: 5, from: .now - .seconds(10))] {
      #expect(throws: TimeLimit.Reached.self) {
        try Shell.$limit.withValue(limit) {
          try Shell.run("/usr/bin/touch", [made.path], in: Self.root, output: log, timeout: 10)
        }
      }
      #expect(!FileManager.default.fileExists(atPath: made.path) && !FileManager.default.fileExists(atPath: log.path))
      #expect(
        limit.reason
          == "no time was left for this check, whose time limit was \(limit.seconds) s, so nothing was built and no test was run")
    }
  }

  @Test func aCommandCutAtTheLimitIsAmongTheTimes() throws {
    let log = scratch()
    defer { clean(log) }
    let clock = CommandClock()
    #expect(throws: TimeLimit.Reached.self) {
      try Shell.$clock.withValue(clock) {
        try Shell.$limit.withValue(TimeLimit(seconds: 1)) {
          try Shell.run("/bin/sleep", ["60"], in: Self.root, output: log, timeout: 100, grace: 1)
        }
      }
    }
    #expect(clock.times().parts.map(\.name) == [.other, .leftOver])
  }

  @Test func aChildInAGroupOfItsOwnThatIgnoresTheRequestToStopIsDeadAtTheLimit() throws {
    let log = scratch()
    defer { clean(log) }
    // 3 s, for the child to be started and to write its line also on a loaded machine.
    #expect(throws: TimeLimit.Reached.self) {
      try Shell.$limit.withValue(TimeLimit(seconds: 3)) {
        try Shell.run(
          "/bin/sh", ["-c", Self.startsAChildThatStays + "sleep 60", "sh", log.path], in: Self.root, output: log, timeout: 100, grace: 1)
      }
    }
    let children = written(in: log)
    #expect(children.count == 1)
    for child in children {
      #expect(child.pid == child.group)
      #expect(getsid(child.pid) == -1)  // the system knows no session of a process that has ended
    }
  }

  @Test func aChildInAGroupOfItsOwnIsDeadAfterACommandThatEndedByItself() throws {
    let log = scratch()
    defer { clean(log) }
    let result = try Shell.run(
      "/bin/sh", ["-c", Self.startsAChildThatStays + "exit 3", "sh", log.path], in: Self.root, output: log, timeout: 50)
    #expect(result.status == 3 && !result.timedOut)
    let children = written(in: log)
    #expect(children.count == 1)
    for child in children {
      #expect(child.pid == child.group)
      #expect(getsid(child.pid) == -1)
    }
  }

  @Test func aCommandStartedWhileSIGTERMIsHeldBackIsStillEndedByIt() throws {
    let log = scratch()
    defer { clean(log) }
    var (term, held) = (sigset_t(), sigset_t())
    sigemptyset(&term)
    sigaddset(&term, SIGTERM)
    pthread_sigmask(SIG_BLOCK, &term, &held)
    defer { pthread_sigmask(SIG_SETMASK, &held, nil) }
    let result = try Shell.run("/bin/sleep", ["60"], in: Self.root, output: log, timeout: 1, grace: 30)
    #expect(result.timedOut)
    #expect(result.status == 128 + SIGTERM)
    #expect(result.seconds < 25)
  }
}

/// What the two checks give when their time limit is reached, on a repository of two commits and with a script in the
/// place of `swift` or of the mutation tool, so that nothing is built.
@Suite(.serialized) struct ChecksAtTheTimeLimitTests {
  private static let noTimeLeft = "no time was left for this check, whose time limit was 0 s, so nothing was built and no test was run"

  /// Makes a project with a change to a source file, from the first of two texts to the other, and a stand-in for `swift`
  /// that runs `script`, and hands on the project, the stand-in and a folder for the work.
  private func withProject(
    _ script: String, texts: [String] = ["let one = 1\n", "let one = 2\n"], _ body: (URL, URL, URL) throws -> Void
  ) throws {
    let files = FileManager.default
    let folder = files.temporaryDirectory.resolvingSymlinksInPath().appendingPathComponent("telltale-test-\(UUID().uuidString)")
    let (project, swift) = (folder.appendingPathComponent("Made"), folder.appendingPathComponent("swift"))
    try files.createDirectory(at: project.appendingPathComponent("Sources/Lib"), withIntermediateDirectories: true)
    defer { try? files.removeItem(at: folder) }
    try Data("#!/bin/sh\n\(script)\n".utf8).write(to: swift)
    try files.setAttributes([.posixPermissions: 0o755], ofItemAtPath: swift.path)
    let git = Git(directory: project)
    _ = try git.text("init", "--quiet")
    for text in texts {
      try Data(text.utf8).write(to: project.appendingPathComponent("Sources/Lib/Lib.swift"))
      _ = try git.text("add", "--all")
      _ = try git.text("commit", "--quiet", "--no-gpg-sign", "-m", "one")
    }
    try body(project, swift, folder.appendingPathComponent("work"))
  }

  private func mutants(_ project: URL, _ swift: URL, _ work: URL, _ limit: TimeLimit?) throws -> MutantsReport {
    var options = MutantsOptions(project: project, base: "HEAD^", tool: swift, swift: swift.path, testArguments: [], jobs: 1, work: work)
    options.limit = limit
    return try MutantsRun(options: options).run()
  }

  private func failBefore(_ project: URL, _ swift: URL, _ work: URL, _ limit: TimeLimit) throws -> FailBeforeReport {
    var options = FailBeforeOptions(project: project, base: "HEAD^", swift: swift.path, testArguments: [], jobs: 1, work: work)
    options.limit = limit
    return try FailBeforeRun(options: options).run()
  }

  @Test func withNoTimeLeftNothingIsStartedAndTheOutputSaysSo() throws {
    try withProject("touch \"$0.started\"") { project, swift, work in
      let head = try Git(directory: project).commit("HEAD")
      let lines = try mutants(project, swift, work.appendingPathComponent("mutants"), TimeLimit(seconds: 0))
      #expect(lines.status == .nothingJudged && lines.reason == Self.noTimeLeft && lines.commit == head)
      #expect(lines.nothingWasBuilt && lines.baseline == nil && lines.files.isEmpty && lines.linesNotCounted == true)
      #expect(lines.attempts.map(\.ended) == ["timeLimit"])
      let undone = try failBefore(project, swift, work.appendingPathComponent("fail-before"), TimeLimit(seconds: 0))
      #expect(undone.result == .notDeterminable && undone.reason == Self.noTimeLeft && undone.commit == head)
      #expect(undone.tests == .init() && undone.filesPutBack.isEmpty && undone.filesKept.isEmpty)
      #expect(undone.filesToUndo == nil && undone.filesNotSorted == ["Sources/Lib/Lib.swift"])

      #expect(!FileManager.default.fileExists(atPath: swift.path + ".started"))
      for clone in ["mutants/baseline/Made", "fail-before/with/Made"] {
        #expect(!FileManager.default.fileExists(atPath: work.appendingPathComponent(clone).path))
      }

      // Neither summary has a count, and the receipt does not say that no line of a source file changed.
      for summary in [lines.summary(), undone.summary()] {
        #expect(summary.contains(Self.noTimeLeft))
        #expect(!summary.contains("Mutants on those lines") && !summary.contains("Lines added") && !summary.contains("Tests with the change"))
      }
      #expect(undone.summary().contains("\nNothing was built and no test was run.\n"))
      let receipt = try Receipt(mutants: lines, failBefore: undone)
      #expect(receipt.withEachLineChanged?.linesNotCounted == true)
      // Read again it is the same but for the names of the files not sorted, which are fail-before.json's to give.
      var read = try JSONDecoder().decode(Receipt.self, from: receipt.json())
      #expect(read.withoutTheChange?.filesNotSorted == [])
      read.withoutTheChange?.filesNotSorted = ["Sources/Lib/Lib.swift"]
      #expect(read == receipt)
      let markdown = receipt.markdown()
      #expect(markdown.contains("**No small change to a changed line was judged.**"))
      #expect(!markdown.contains("No line was added or changed") && !markdown.contains("## With a small change"))
    }
  }

  @Test func aLimitReachedWhereAnErrorIsTurnedIntoAnotherWayToGoOnStillEndsTheCheck() throws {
    // The package's description does not come. Without it either check would go on to a build.
    try withProject("exec sleep 60") { project, swift, work in
      // git's part before it is of the same stage, so on a machine where that takes the 2 s the output is the same.
      let said = "the time limit of 2 s for this check was reached while the project was copied and its changed files were sorted, "
        + "so the check ended there"
      let lines = try mutants(project, swift, work.appendingPathComponent("mutants"), TimeLimit(seconds: 2))
      #expect(lines.status == .nothingJudged && lines.reason == said)
      #expect(lines.nothingWasBuilt && lines.linesNotCounted == true)
      let undone = try failBefore(project, swift, work.appendingPathComponent("fail-before"), TimeLimit(seconds: 2))
      #expect(undone.result == .notDeterminable && undone.reason == said && undone.filesKept.isEmpty)
      #expect(undone.filesToUndo == nil && undone.filesNotSorted == ["Sources/Lib/Lib.swift"])
      #expect(undone.summary().contains("\nNothing was built and no test was run.\n"))
    }
  }

  @Test func aLimitReachedInTheTestsLeavesWhatWasToBeUndoneKnown() throws {
    let describe = #"echo '{"targets":[{"name":"Lib","type":"library","path":"Sources/Lib","sources":["Lib.swift"]}]}'"#
    let script = "if [ \"$1\" = package ]; then \(describe); exit; fi; : > \"$0.tried\"; exec sleep 600"
    try withProject(script) { project, swift, work in
      // The limit is to come in the tests, and git's part and the sorting before them can take a slow machine longer than
      // 5 s. The stand-in leaves a mark when the tests are run, and without it the check is run again with a longer limit.
      let tried = { FileManager.default.fileExists(atPath: swift.path + ".tried") }
      var limit = 5
      var undone = try failBefore(project, swift, work, TimeLimit(seconds: limit))
      for longer in [30, 90] where !tried() {
        limit = longer
        undone = try failBefore(project, swift, work.appendingPathExtension("\(limit)"), TimeLimit(seconds: limit))
      }
      let why: Comment = "\(undone.reason ?? "no reason")"
      try #require(tried(), why)
      #expect(
        undone.reason
          == "the time limit of \(limit) s for this check was reached while the project was built and tested with the change, "
          + "so the check ended there")
      #expect(undone.result == .notDeterminable && undone.filesPutBack.isEmpty && undone.filesKept.isEmpty)
      #expect(undone.filesToUndo == ["Sources/Lib/Lib.swift"] && undone.filesNotSorted == nil)
    }
  }

  /// A stand-in for `swift` and for the mutation tool, which lists one change on line 2 of the source file. The tests
  /// pass, and write `written` over that file. The run of the tool that comes after them does `end`.
  private static func testsThatWriteOverTheSource(_ written: String, end: String) -> String {
    #"""
    case "$1" in
    package) echo '{"targets":[{"name":"Lib","type":"library","path":"Sources/Lib","sources":["Lib.swift"]}]}';;
    mutate-without-running)
      mkdir ../Made_plan.noindex
      echo '{"formatVersion":4,"mutatedProject":"../Made_plan.noindex","mappings":[{"filePath":"Sources/Lib/Lib.swift","mappings":[
        {"id":"one","filePath":"Sources/Lib/Lib.swift","mutationOperatorId":"ReplaceReturnValue",
        "position":{"line":2,"column":11,"utf8Offset":0},"snapshot":{"before":"2","after":"0","description":""}}]}]}' > muter-mappings.json;;
    test)
      printf '\#(written)' > Sources/Lib/Lib.swift
      mkdir .build && : > .build/Lib.swiftmodule
      echo 'Test run started.'
      echo 'Test a() started.'
      echo 'Test a() passed after 0.001 seconds.'
      echo 'Test run with 1 test in 0 suites passed after 0.001 seconds.';;
    run-without-mutating) \#(end);;
    esac
    """#
  }

  @Test(arguments: [true, false]) func whatTheTestsWriteOverASourceFileIsNotTakenForTheCommits(_ holdsTheComment: Bool) throws {
    let (with, without) = ("// muter:disable\n", "\n")
    let (committed, written) = holdsTheComment ? (with, without) : (without, with)
    // The limit is to come while the tool runs, after the tests have written. How long git's part, the list and the tests
    // take before that is the machine's to say, so no one limit is sure to be long enough. The tool leaves a mark when it
    // is run and then sleeps past every limit here, and where the limit came before the mark, the check is run again with
    // a longer one. Only the run that left the mark is judged.
    for atTheLimit in [false, true] {
      let script = Self.testsThatWriteOverTheSource(
        written.replacingOccurrences(of: "\n", with: "\\n") + "let one = 3\\n",
        end: atTheLimit ? ": > \"$0.tried\"; exec sleep 600" : "exit 1")
      try withProject(script, texts: ["let one = 1\n", committed + "let one = 2\n"]) { project, swift, folder in
        let tried = { FileManager.default.fileExists(atPath: swift.path + ".tried") }
        var work = folder
        var report = try mutants(project, swift, work, atTheLimit ? TimeLimit(seconds: 10) : nil)
        for seconds in [30, 90] where atTheLimit && !tried() {
          work = folder.appendingPathExtension("\(seconds)")
          report = try mutants(project, swift, work, TimeLimit(seconds: seconds))
        }
        let why: Comment = "\(report.reason ?? "no reason")"
        try #require(tried() == atTheLimit, why)
        // It ended once the tests had written, by a reason or at the limit.
        #expect(report.status == .nothingJudged && report.attempts.map(\.ended) == [atTheLimit ? "timeLimit" : "failed"])
        #expect(report.reason?.contains(" was reached while the small changes were tried, ") == atTheLimit, why)
        let now = try String(contentsOf: work.appendingPathComponent("baseline/Made/Sources/Lib/Lib.swift"), encoding: .utf8)
        #expect(now == written + "let one = 3\n")

        #expect(report.files.map(\.muterDisable) == [holdsTheComment ? [1] : nil])
        #expect(report.files.first?.lines.map(\.line) == [2] && report.files.first?.lines.map(\.text) == ["let one = 2"])
      }
    }
  }

  @Test func theTextOfALinkOrOfAFileThatIsNotThereIsNotRead() throws {
    try withProject("exit 1") { project, _, _ in
      let folder = project.appendingPathComponent("Sources/Lib")
      try FileManager.default.createSymbolicLink(
        at: folder.appendingPathComponent("Link.swift"), withDestinationURL: folder.appendingPathComponent("Lib.swift"))
      let paths = ["Lib", "Link", "Gone"].map { "Sources/Lib/\($0).swift" }
      #expect(MutantsRun.texts(of: paths, in: project) == [paths[0]: "let one = 2\n"])
    }
  }

  @Test func theSummaryOfARunOfTheTestsThatWasCutShortHasNoCountOfThem() {
    var report = FailBeforeReport(result: .notDeterminable, reason: "the time was up", commit: "c", mergeBase: "b", testArguments: [])
    report.endedAtTheLimit = true
    #expect(!report.summary().contains("Tests with the change") && !report.summary().contains("Nothing was built"))
    // The run with the change ended before the limit came, and has its count.
    report.tests.withTheChange = 4
    report.tests.passedWithTheChange = 3
    #expect(report.summary().contains("Tests with the change: 4, of which 3 passed."))
  }
}
