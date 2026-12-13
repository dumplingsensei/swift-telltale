import Foundation
import Testing

@testable import TelltaleCore

/// What `telltale fail-before --times` writes: the parts of a run, from the commands it started.
///
/// One test at a time: several of them time commands, and one writes much output.
@Suite(.serialized) struct TimesTests {
  typealias Name = FailBeforeTimes.Name
  static let git = "/usr/bin/git"
  static let swift = "/usr/bin/swift"
  static let fixed = ["-c", "core.quotePath=false", "-c", "core.hooksPath=/dev/null"]

  private func scratch() -> URL {
    FileManager.default.temporaryDirectory.appendingPathComponent("telltale-test-\(UUID().uuidString)")
  }

  @Test func namesACommandByWhatItDoes() {
    #expect(CommandClock.name(of: Self.git, Self.fixed + ["rev-parse", "HEAD"]) == .git)
    #expect(CommandClock.name(of: Self.git, Self.fixed + ["--literal-pathspecs", "ls-tree", "HEAD", "--", "a"]) == .git)
    #expect(CommandClock.name(of: Self.git, Self.fixed + ["clone", "--quiet", "/a", "/b"]) == .clone)
    #expect(CommandClock.name(of: Self.git, Self.fixed + ["checkout", "--quiet", "--detach", "abc"]) == .clone)
    // A value of `-c` is not the subcommand, whatever it says.
    #expect(CommandClock.name(of: Self.git, ["-c", "clone", "status"]) == .git)
    #expect(CommandClock.name(of: Self.swift, ["package", "describe", "--type", "json"]) == .describe)
    #expect(CommandClock.name(of: Self.swift, ["test", "list", "--skip-build"]) == .list)
    #expect(CommandClock.name(of: Self.swift, ["test", "--parallel", "--num-workers", "1"]) == .build)
    #expect(CommandClock.name(of: Self.swift, ["build"]) == .other)
    #expect(CommandClock.name(of: "/bin/sh", ["-c", "git clone"]) == .other)
    #expect(CommandClock().timesBuild(Self.swift, ["test", "--verbose"]))
    #expect(!CommandClock().timesBuild(Self.swift, ["test", "list"]))
  }

  @Test func knowsTheLineThatSaysTheBuildIsComplete() {
    #expect(CommandClock.saysBuildComplete("Build complete! (5.03 sec)"))
    #expect(CommandClock.saysBuildComplete("Build complete!"))
    #expect(CommandClock.saysBuildComplete("\u{1B}[1mBuild complete!\u{1B}[0m (0.2s)"))
    #expect(!CommandClock.saysBuildComplete("print(\"Build complete!\")"))
    #expect(!CommandClock.saysBuildComplete("Build of product 'telltale' complete! (1.0s)"))
  }

  @Test func putsThePartsTogetherInOrder() throws {
    let start = ContinuousClock.now
    let clock = CommandClock(start: start)
    func at(_ milliseconds: Int) -> ContinuousClock.Instant { start + .milliseconds(milliseconds) }
    clock.ran(Self.git, ["rev-parse", "HEAD"], from: at(10), to: at(30))
    clock.ran(Self.git, ["status"], from: at(31), to: at(50))
    clock.ran(Self.git, ["clone", "a", "b"], from: at(50), to: at(150))
    clock.ran(Self.swift, ["package", "describe"], from: at(160), to: at(400))
    clock.ran(Self.swift, ["test", "--parallel"], from: at(400), to: at(2400), built: at(1900))
    clock.ran(Self.swift, ["test", "list"], from: at(2410), to: at(2600))
    // A run whose build was not seen to complete is all build.
    clock.ran(Self.swift, ["test", "--parallel"], from: at(2600), to: at(3000))
    let times = clock.times(at: at(3100))
    #expect(times.schema == "telltale.failBeforeTimes/0")
    #expect(times.parts.map(\.name) == [.git, .clone, .describe, .build, .tests, .list, .build, .leftOver])
    #expect(times.parts.map(\.seconds) == [0.039, 0.1, 0.24, 1.5, 0.5, 0.19, 0.4, 0.131])
    #expect(times.whole == 3.1)
    #expect(abs(times.parts.reduce(0) { $0 + $1.seconds } - times.whole) < 0.000_001)
  }

  @Test func whatIsLeftOverIsNeverBelowZero() {
    let start = ContinuousClock.now
    let clock = CommandClock(start: start)
    // Each rounds up, and together they are more than the whole as it rounds.
    clock.ran(Self.git, ["status"], from: start, to: start + .microseconds(1_600))
    clock.ran(Self.swift, ["package", "describe"], from: start + .microseconds(1_600), to: start + .microseconds(3_200))
    let times = clock.times(at: start + .microseconds(3_200))
    #expect(times.parts.map(\.seconds) == [0.002, 0.002, 0])
    #expect(times.whole == 0.003)
  }

  @Test func aBuildSeenOutsideItsCommandIsNotTakenForOne() {
    let start = ContinuousClock.now
    let clock = CommandClock(start: start)
    clock.ran(Self.swift, ["test"], from: start + .seconds(1), to: start + .seconds(2), built: start + .seconds(3))
    #expect(clock.times(at: start + .seconds(2)).parts.map(\.name) == [.build, .leftOver])
  }

  @Test func holdsNamesAndSecondsOnly() throws {
    let start = ContinuousClock.now
    let clock = CommandClock(start: start)
    clock.ran(Self.git, Self.fixed + ["clone", "/somewhere/private", "/elsewhere/work"], from: start, to: start + .seconds(1))
    let text = String(decoding: try clock.times(at: start + .seconds(2)).json(), as: UTF8.self)
    #expect(!text.contains("somewhere") && !text.contains("elsewhere") && !text.contains("hooksPath"))
    let object = try #require(try JSONSerialization.jsonObject(with: Data(text.utf8)) as? [String: Any])
    #expect(Set(object.keys) == ["schema", "parts", "whole"])
    let parts = try #require(object["parts"] as? [[String: Any]])
    #expect(parts.allSatisfy { Set($0.keys) == ["name", "seconds"] })
    #expect(parts.compactMap { $0["name"] as? String } == ["clone", "leftOver"])
    #expect(text.hasSuffix("}\n"))
  }

  /// A stand-in for `swift` in a folder of its own, which writes what it is given and then sleeps. Each run of it
  /// first adds its process id to `pids` in the folder: Shell.run gives it a process group of its own, of that id,
  /// so `endStandIns(in:)` can end whatever it started.
  private func standIn(_ script: String) throws -> (folder: URL, swift: String) {
    let folder = scratch()
    try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
    let swift = folder.appendingPathComponent("swift")
    let pids = folder.appendingPathComponent("pids").path
    try Data("#!/bin/sh\necho $$ >> '\(pids)'\n\(script)\n".utf8).write(to: swift)
    try FileManager.default.setAttributes([.posixPermissions: 0o755], ofItemAtPath: swift.path)
    return (folder, swift.path)
  }

  /// Kills the process group of every run of the stand-in in the folder, and removes the folder. Each test calls it
  /// in a `defer`, so that what a stand-in started is not left running when the behaviour under test is broken or
  /// an expectation fails: the stand-ins sleep for up to 30 s.
  private func endStandIns(in folder: URL) {
    let pids = (try? String(contentsOf: folder.appendingPathComponent("pids"), encoding: .utf8)) ?? ""
    for pid in pids.split(separator: "\n").compactMap({ pid_t($0) }) where pid > 1 {
      kill(-pid, SIGKILL)
    }
    try? FileManager.default.removeItem(at: folder)
  }

  @Test func shellSplitsARunOfTheTestsWhereItSaysTheBuildIsComplete() throws {
    // The line comes in two writes, on standard error, with a carriage return at its end, and the command
    // goes on for 3 s after it.
    let (folder, swift) = try standIn(
      "sleep 0.3; printf 'Compiling\\nBuild comp' 1>&2; sleep 0.2; printf 'lete! (0.5s)\\r\\n' 1>&2; sleep 3; echo done")
    defer { endStandIns(in: folder) }
    let clock = CommandClock()
    let result = try Shell.$clock.withValue(clock) {
      try Shell.run(
        swift, ["test", "--parallel"], in: folder, output: folder.appendingPathComponent("out"),
        errors: folder.appendingPathComponent("err"), timeout: 10)
    }
    #expect(result.status == 0)
    let parts = clock.times().parts
    #expect(parts.map(\.name) == [.build, .tests, .leftOver])
    // The build is at least the 0.5 s the command slept before the line was whole, however slow the machine.
    // The tests are the 3 s it slept after the line, less how late the line was seen: it may be seen up to
    // 2 s late, which a loaded machine needs, and a line seen only when the command has ended, which leaves
    // the tests nothing, still fails.
    #expect(parts[0].seconds >= 0.5)
    #expect(parts[1].seconds >= 1)
    #expect(try String(contentsOf: folder.appendingPathComponent("out"), encoding: .utf8) == "done\n")
  }

  @Test func shellTimesEveryCommandWhileAClockIsBound() throws {
    let (folder, swift) = try standIn("sleep 0.2; echo 'Build complete!'")
    defer { endStandIns(in: folder) }
    let clock = CommandClock()
    try Shell.$clock.withValue(clock) {
      _ = try Shell.capture(swift, ["package", "describe", "--type", "json"], in: folder)
      // One stream for both: the line on standard output is seen too.
      _ = try Shell.run(swift, ["test"], in: folder, output: folder.appendingPathComponent("log"), timeout: 10)
    }
    // Nothing is noted when no clock is bound.
    _ = try Shell.capture(swift, ["package", "describe"], in: folder)
    let parts = clock.times().parts
    #expect(parts.map(\.name) == [.describe, .build, .tests, .leftOver])
    #expect(parts[0].seconds >= 0.2)
    #expect(parts[1].seconds >= 0.2)
  }

  @Test func shellGivesTheSameResultWithAClock() throws {
    let (folder, swift) = try standIn("echo 'Build complete!' 1>&2; echo out; exit 3")
    defer { endStandIns(in: folder) }
    func run(_ name: String) throws -> (CommandResult, String, String) {
      let (out, err) = (folder.appendingPathComponent("\(name).out"), folder.appendingPathComponent("\(name).err"))
      let result = try Shell.run(swift, ["test"], in: folder, output: out, errors: err, timeout: 10)
      return (result, try String(contentsOf: out, encoding: .utf8), try String(contentsOf: err, encoding: .utf8))
    }
    let without = try run("without")
    let with = try Shell.$clock.withValue(CommandClock()) { try run("with") }
    #expect(with.0.status == 3 && without.0.status == 3)
    #expect(with.1 == without.1 && with.2 == without.2)
  }

  @Test func shellHoldsTheTimeLimitTheSameWithAClock() throws {
    // Much output, then 30 s: with a clock, the reading of the output must not let the command run past its
    // limit. When the loop that holds the limit read the output itself, it took over 20 s here to read
    // 400,000 lines before it looked at the limit again.
    let (folder, swift) = try standIn("/usr/bin/yes 'a line of output' | /usr/bin/head -n 400000; sleep 30; exit 0")
    defer { endStandIns(in: folder) }
    func run(_ name: String) throws -> CommandResult {
      try Shell.run(
        swift, ["test"], in: folder, output: folder.appendingPathComponent("\(name).out"),
        errors: folder.appendingPathComponent("\(name).err"), timeout: 0.3)
    }
    // The test runner's threads hold SIGTERM back, and a command started from one would inherit that and not
    // stop when asked to. This thread lets it through for the length of the two runs, as the tool's own does.
    var term = sigset_t()
    var held = sigset_t()
    sigemptyset(&term)
    sigaddset(&term, SIGTERM)
    pthread_sigmask(SIG_UNBLOCK, &term, &held)
    defer { pthread_sigmask(SIG_SETMASK, &held, nil) }
    let without = try run("without")
    let clock = CommandClock()
    let with = try Shell.$clock.withValue(clock) { try run("with") }
    #expect(with.timedOut && without.timedOut)
    #expect(with.status == without.status && with.status == 128 + SIGTERM)
    // Stopped long before the 30 s the command would go on for: under 10 s, which a loaded machine keeps
    // too. What it sleeps is not waited out, since the command is stopped.
    #expect(with.seconds < 10 && without.seconds < 10)
    #expect(clock.times().parts.map(\.name) == [.build, .leftOver])
  }

  @Test func shellNotesTheLineCloseToWhenItWasWrittenAfterMuchOutput() throws {
    // 100,000 lines before the line, then 4 s: the line is seen soon after it is written, so the tests' part
    // is close to the 4 s.
    let (folder, swift) = try standIn(
      "/usr/bin/yes 'a line of output' | /usr/bin/head -n 100000 1>&2; echo 'Build complete! (1.0s)' 1>&2; sleep 4")
    defer { endStandIns(in: folder) }
    let clock = CommandClock()
    let result = try Shell.$clock.withValue(clock) {
      try Shell.run(
        swift, ["test"], in: folder, output: folder.appendingPathComponent("out"),
        errors: folder.appendingPathComponent("err"), timeout: 60)
    }
    #expect(result.status == 0)
    let parts = clock.times().parts
    #expect(parts.map(\.name) == [.build, .tests, .leftOver])
    // The line may be seen up to 2 s after it was written, which a loaded machine needs. A watch that falls
    // behind the output by more than the 4 s, as the loop that read the output itself did, sees it only
    // when the command has ended, and leaves the tests nothing.
    #expect(parts[1].seconds >= 2)
  }

  @Test func shellTakesNoLineFromTheEndOfOneTooLong() throws {
    // 70,000 bytes with no line end, and the words after a pause: one line, which does not say the build is complete.
    // The pause is long enough for a watch up to 2 s late to have read the 70,000 bytes before the words come,
    // which is when a watch that dropped them took the words for a line.
    let (folder, swift) = try standIn("printf '%070000d' 0; sleep 2.5; printf 'Build complete!\\n'; sleep 0.5")
    defer { endStandIns(in: folder) }
    let clock = CommandClock()
    let result = try Shell.$clock.withValue(clock) {
      try Shell.run(swift, ["test"], in: folder, output: folder.appendingPathComponent("out"), timeout: 10)
    }
    #expect(result.status == 0)
    #expect(clock.times().parts.map(\.name) == [.build, .leftOver])
  }

  /// Whether a scan finds the line that says the build is complete in the pieces, given one after the other.
  private func scan(_ pieces: [String], atTheEnd: Bool = false) -> Bool {
    var scan = Shell.LineScan(test: CommandClock.saysBuildComplete)
    for (index, piece) in pieces.enumerated() {
      let last = atTheEnd && index == pieces.count - 1
      if Array(piece.utf8).withUnsafeBufferPointer({ scan.take($0, atTheEnd: last) }) { return true }
    }
    return false
  }

  @Test func aScanFindsTheLineHoweverItsBytesCome() {
    #expect(scan(["Compiling\nBuild complete! (1.0s)\n"]))
    #expect(scan(["Compiling\nBuild comp", "lete! (1.0s)", "\r\n"]))
    #expect(scan(["\u{1B}[1mBuild complete!\u{1B}[0m\n"]))
    #expect(scan(["Comp", "iling\n", "Build complete!"], atTheEnd: true))
    // A line with no end yet is not a line until the command has ended.
    #expect(!scan(["Build complete!"]))
    #expect(!scan(["print(\"Build complete!\")\n", "Build complete!? no\n"]))
  }

  @Test func aScanTakesNothingForALineUntilTheEndOfOneTooLong() {
    let zeros = String(repeating: "0", count: 70_000)
    // The words at the end of a line too long, however the bytes come.
    #expect(!scan([zeros, "Build complete!\n"]))
    #expect(!scan([zeros + "Build complete!\n"]))
    #expect(!scan([String(repeating: "0", count: 40_000), String(repeating: "0", count: 40_000), "Build complete!\n"]))
    #expect(!scan([zeros, "Build complete!"], atTheEnd: true))
    // The next line is a line again.
    #expect(scan([zeros, "Build complete!\n", "Build complete!\n"]))
    #expect(scan([zeros, "0\nBuild complete!\n"]))
    // A line of the longest that is looked at.
    let longest = String(repeating: " ", count: Shell.LineScan.longest - "Build complete! ()".count)
    #expect(scan(["Build complete! (" + longest + ")\n"]))
    #expect(!scan(["Build complete! (" + longest + " )\n"]))
  }
}
