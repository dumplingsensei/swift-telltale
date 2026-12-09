import Foundation

/// How a command ended.
public struct CommandResult: Sendable, Equatable {
  public let status: Int32
  public let timedOut: Bool
  public let seconds: Double

  public var succeeded: Bool { status == 0 && !timedOut }
}

public struct CommandFailure: Error, CustomStringConvertible {
  public let description: String
}

public enum Shell {
  /// Runs a command to its end, with its output and errors written to `log`.
  ///
  /// The output goes to a file and not a pipe, so a long build cannot fill a
  /// buffer nobody reads. After `timeout` seconds the command is asked to
  /// stop, and killed ten seconds later if it has not.
  public static func run(
    _ executable: String, _ arguments: [String], in directory: URL, log: URL, timeout: TimeInterval
  ) throws -> CommandResult {
    FileManager.default.createFile(atPath: log.path, contents: nil)
    let handle = try FileHandle(forWritingTo: log)
    defer { try? handle.close() }

    let process = Process()
    process.executableURL = URL(fileURLWithPath: executable)
    process.arguments = arguments
    process.currentDirectoryURL = directory
    process.standardInput = FileHandle.nullDevice
    process.standardOutput = handle
    process.standardError = handle

    let done = DispatchSemaphore(value: 0)
    process.terminationHandler = { _ in done.signal() }
    let start = Date()
    try process.run()

    var timedOut = false
    if done.wait(timeout: .now() + timeout) == .timedOut {
      timedOut = true
      process.terminate()
      if done.wait(timeout: .now() + 10) == .timedOut {
        kill(process.processIdentifier, SIGKILL)
        done.wait()
      }
    }
    return CommandResult(
      status: process.terminationStatus, timedOut: timedOut, seconds: Date().timeIntervalSince(start))
  }

  /// Runs a short command and returns what it printed. Its errors go to a
  /// file of their own, so they can neither block it nor mix into the output.
  public static func capture(_ executable: String, _ arguments: [String], in directory: URL) throws -> String {
    let errors = FileManager.default.temporaryDirectory.appendingPathComponent("telltale-\(UUID().uuidString).err")
    FileManager.default.createFile(atPath: errors.path, contents: nil)
    defer { try? FileManager.default.removeItem(at: errors) }
    let errorHandle = try FileHandle(forWritingTo: errors)
    defer { try? errorHandle.close() }

    let process = Process()
    process.executableURL = URL(fileURLWithPath: executable)
    process.arguments = arguments
    process.currentDirectoryURL = directory
    process.standardInput = FileHandle.nullDevice
    let output = Pipe()
    process.standardOutput = output
    process.standardError = errorHandle
    try process.run()
    let data = output.fileHandleForReading.readDataToEndOfFile()
    process.waitUntilExit()

    guard process.terminationStatus == 0 else {
      let said = (try? String(contentsOf: errors, encoding: .utf8)) ?? ""
      let command = ([URL(fileURLWithPath: executable).lastPathComponent] + arguments).joined(separator: " ")
      throw CommandFailure(
        description: "`\(command)` ended with status \(process.terminationStatus): "
          + said.trimmingCharacters(in: .whitespacesAndNewlines))
    }
    return String(decoding: data, as: UTF8.self)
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
}
