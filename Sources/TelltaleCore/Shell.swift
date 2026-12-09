import Foundation

/// How a command ended.
public struct CommandResult: Sendable, Equatable {
  /// The exit status, or 128 plus the signal that ended the command.
  public let status: Int32
  public let timedOut: Bool
  public let seconds: Double

  public var succeeded: Bool { status == 0 && !timedOut }
}

public struct CommandFailure: Error, CustomStringConvertible {
  public let description: String
}

public enum Shell {
  /// Variables of the user's environment that no command started here gets,
  /// because each would move what git or the build reads or writes to
  /// somewhere this run does not look: another repository, index or object
  /// store, a diff with other options, history without its replacements, or
  /// a build folder of the user's choosing.
  static let notInherited: Set<String> = [
    "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_NAMESPACE", "GIT_DIFF_OPTS", "GIT_EXTERNAL_DIFF", "GIT_NO_REPLACE_OBJECTS", "GIT_REPLACE_REF_BASE",
    "GIT_CONFIG_COUNT", "GIT_CONFIG_PARAMETERS", "SWIFTPM_BUILD_DIR",
  ]

  /// Runs a command to its end, with what it prints written to files.
  ///
  /// The command gets a process group of its own. After `timeout` seconds
  /// the whole group is asked to stop, and killed `grace` seconds later. When the
  /// command has ended, whatever is left of its group is killed too, so no
  /// child of a build or a test run keeps writing after this returns.
  ///
  /// Nothing is read through a pipe, so a child that holds its output open
  /// cannot keep this waiting.
  ///
  /// A child that leaves the group, by starting a session of its own, is
  /// not stopped.
  ///
  /// - Parameters:
  ///   - output: where standard output goes.
  ///   - errors: where standard error goes. With nil, it goes to `output`.
  public static func run(
    _ executable: String, _ arguments: [String], in directory: URL, output: URL, errors: URL? = nil,
    environment: [String: String] = [:], timeout: TimeInterval, grace: TimeInterval = 10
  ) throws -> CommandResult {
    var actions: posix_spawn_file_actions_t?
    posix_spawn_file_actions_init(&actions)
    defer { posix_spawn_file_actions_destroy(&actions) }
    let flags = O_WRONLY | O_CREAT | O_TRUNC
    posix_spawn_file_actions_addopen(&actions, 0, "/dev/null", O_RDONLY, 0)
    posix_spawn_file_actions_addopen(&actions, 1, output.path, flags, 0o644)
    if let errors {
      posix_spawn_file_actions_addopen(&actions, 2, errors.path, flags, 0o644)
    } else {
      posix_spawn_file_actions_adddup2(&actions, 1, 2)
    }
    posix_spawn_file_actions_addchdir_np(&actions, directory.path)

    var attributes: posix_spawnattr_t?
    posix_spawnattr_init(&attributes)
    defer { posix_spawnattr_destroy(&attributes) }
    posix_spawnattr_setpgroup(&attributes, 0)
    posix_spawnattr_setflags(&attributes, Int16(POSIX_SPAWN_SETPGROUP))

    var argv: [UnsafeMutablePointer<CChar>?] = ([executable] + arguments).map { strdup($0) }
    argv.append(nil)
    defer { argv.forEach { free($0) } }
    let inherited = ProcessInfo.processInfo.environment.filter { !Self.notInherited.contains($0.key) }
      .merging(environment) { _, given in given }
    var envp: [UnsafeMutablePointer<CChar>?] = inherited.map { strdup("\($0)=\($1)") }
    envp.append(nil)
    defer { envp.forEach { free($0) } }

    var pid: pid_t = 0
    let start = Date()
    let spawned = posix_spawn(&pid, executable, &actions, &attributes, argv, envp)
    guard spawned == 0 else {
      throw CommandFailure(description: "could not start \(executable): \(String(cString: strerror(spawned)))")
    }
    defer { kill(-pid, SIGKILL) }  // whatever the command left running in its group

    var status: Int32 = 0
    var timedOut = false
    var killAt: Date?
    while true {
      let waited = waitpid(pid, &status, WNOHANG)
      if waited == pid { break }
      if waited == -1 && errno != EINTR {
        throw CommandFailure(description: "lost track of \(executable): \(String(cString: strerror(errno)))")
      }
      let now = Date()
      if let deadline = killAt {
        if now >= deadline { kill(-pid, SIGKILL) }
      } else if now.timeIntervalSince(start) >= timeout {
        timedOut = true
        kill(-pid, SIGTERM)
        killAt = now.addingTimeInterval(grace)
      }
      usleep(50_000)
    }
    let signal = status & 0x7f
    let code = signal == 0 ? (status >> 8) & 0xff : 128 + signal
    return CommandResult(status: code, timedOut: timedOut, seconds: Date().timeIntervalSince(start))
  }

  /// Runs a short command and returns what it printed, as bytes. It throws
  /// if the command fails or takes longer than `timeout`.
  public static func captureData(
    _ executable: String, _ arguments: [String], in directory: URL, environment: [String: String] = [:],
    timeout: TimeInterval = 600, grace: TimeInterval = 10
  ) throws -> Data {
    let stem = FileManager.default.temporaryDirectory.appendingPathComponent("telltale-\(UUID().uuidString)")
    let output = stem.appendingPathExtension("out")
    let errors = stem.appendingPathExtension("err")
    defer {
      try? FileManager.default.removeItem(at: output)
      try? FileManager.default.removeItem(at: errors)
    }
    let result = try run(
      executable, arguments, in: directory, output: output, errors: errors, environment: environment,
      timeout: timeout, grace: grace)
    guard result.succeeded else {
      let said = (try? String(contentsOf: errors, encoding: .utf8)) ?? ""
      let command = ([URL(fileURLWithPath: executable).lastPathComponent] + arguments).joined(separator: " ")
      throw CommandFailure(
        description: "`\(command)` "
          + (result.timedOut ? "did not finish in \(Int(timeout)) s" : "ended with status \(result.status)")
          + ": " + said.trimmingCharacters(in: .whitespacesAndNewlines))
    }
    return try Data(contentsOf: output)
  }

  /// As `captureData`, read as text.
  public static func capture(
    _ executable: String, _ arguments: [String], in directory: URL, environment: [String: String] = [:],
    timeout: TimeInterval = 600, grace: TimeInterval = 10
  ) throws -> String {
    String(
      decoding: try captureData(
        executable, arguments, in: directory, environment: environment, timeout: timeout, grace: grace),
      as: UTF8.self)
  }

  /// The first file named `name` in the folders of `PATH`.
  public static func find(_ name: String) -> String? {
    let folders = (ProcessInfo.processInfo.environment["PATH"] ?? "/usr/bin:/bin").split(separator: ":")
    for folder in folders {
      let candidate = "\(folder)/\(name)"
      if FileManager.default.isExecutableFile(atPath: candidate) { return candidate }
    }
    return nil
  }
}

extension String {
  /// The text without terminal colour codes.
  var withoutColour: String {
    replacing(#/\u{1B}\[[0-9;]*[A-Za-z]/#, with: "")
  }

  /// The lines of the text, cut at every line feed and nowhere else, each
  /// without a carriage return at its end.
  ///
  /// `split(separator: "\n")` is not that: to Swift a carriage return and a
  /// line feed together are one character, which is not equal to "\n".
  var lines: [String] {
    utf8.split(separator: UInt8(ascii: "\n"), omittingEmptySubsequences: false).map { line in
      String(decoding: line.last == UInt8(ascii: "\r") ? line.dropLast() : line, as: UTF8.self)
    }
  }
}
