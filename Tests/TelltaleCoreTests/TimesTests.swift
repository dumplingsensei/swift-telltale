import Foundation
import Testing

@testable import TelltaleCore

/// What `telltale fail-before --times` writes: the parts of a run, from the commands it started.
@Suite struct TimesTests {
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

  /// A stand-in for `swift` in a folder of its own, which writes what it is given and then sleeps.
  private func standIn(_ script: String) throws -> (folder: URL, swift: String) {
    let folder = scratch()
    try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
    let swift = folder.appendingPathComponent("swift")
    try Data("#!/bin/sh\n\(script)\n".utf8).write(to: swift)
    try FileManager.default.setAttributes([.posixPermissions: 0o755], ofItemAtPath: swift.path)
    return (folder, swift.path)
  }

  @Test func shellSplitsARunOfTheTestsWhereItSaysTheBuildIsComplete() throws {
    // The line comes in two writes, on standard error, with a carriage return at its end.
    let (folder, swift) = try standIn(
      "sleep 0.3; printf 'Compiling\\nBuild comp' 1>&2; sleep 0.2; printf 'lete! (0.5s)\\r\\n' 1>&2; sleep 0.6; echo done")
    defer { try? FileManager.default.removeItem(at: folder) }
    let clock = CommandClock()
    let result = try Shell.$clock.withValue(clock) {
      try Shell.run(
        swift, ["test", "--parallel"], in: folder, output: folder.appendingPathComponent("out"),
        errors: folder.appendingPathComponent("err"), timeout: 10)
    }
    #expect(result.status == 0)
    let parts = clock.times().parts
    #expect(parts.map(\.name) == [.build, .tests, .leftOver])
    // Seen within a look or two of when it was written.
    #expect(parts[0].seconds >= 0.5 && parts[0].seconds < 1)
    #expect(parts[1].seconds >= 0.4 && parts[1].seconds < 1.2)
    #expect(try String(contentsOf: folder.appendingPathComponent("out"), encoding: .utf8) == "done\n")
  }

  @Test func shellTimesEveryCommandWhileAClockIsBound() throws {
    let (folder, swift) = try standIn("sleep 0.2; echo 'Build complete!'")
    defer { try? FileManager.default.removeItem(at: folder) }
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
    defer { try? FileManager.default.removeItem(at: folder) }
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
}
