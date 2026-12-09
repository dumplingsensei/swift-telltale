import Foundation

public struct Git {
  public let directory: URL
  public let executable: String

  public init(directory: URL, executable: String = Shell.find("git") ?? "/usr/bin/git") {
    self.directory = directory
    self.executable = executable
  }

  public func text(_ arguments: String...) throws -> String {
    try Shell.capture(executable, arguments, in: directory).trimmingCharacters(in: .whitespacesAndNewlines)
  }

  /// The full name of the commit a ref points to.
  public func commit(_ ref: String) throws -> String {
    try text("rev-parse", "--verify", "--quiet", "\(ref)^{commit}")
  }

  public func mergeBase(_ one: String, _ other: String) throws -> String {
    try text("merge-base", one, other)
  }

  public func topLevel() throws -> URL {
    URL(fileURLWithPath: try text("rev-parse", "--show-toplevel")).resolvingSymlinksInPath()
  }

  /// What `git status` lists: changed, staged and untracked files. Ignored files are not listed.
  public func uncommitted() throws -> [String] {
    try Shell.capture(executable, ["status", "--porcelain"], in: directory)
      .split(separator: "\n").map(String.init)
  }

  /// The change from one commit to another in Swift files, with no context
  /// lines, so every `+` line is a line the change added or changed.
  public func swiftDiff(from base: String, to head: String) throws -> String {
    try Shell.capture(
      executable,
      [
        "-c", "core.quotePath=false", "diff", "--no-color", "--no-ext-diff", "-M", "--unified=0",
        base, head, "--", "*.swift",
      ], in: directory)
  }

  /// A clone of this repository at one commit, in a folder of its own.
  public func clone(to destination: URL, at commit: String) throws {
    try FileManager.default.createDirectory(
      at: destination.deletingLastPathComponent(), withIntermediateDirectories: true)
    _ = try Shell.capture(
      executable, ["clone", "--quiet", "--no-hardlinks", directory.path, destination.path],
      in: destination.deletingLastPathComponent())
    _ = try Shell.capture(executable, ["checkout", "--quiet", "--detach", commit], in: destination)
  }
}

public enum Diff {
  /// The lines each file gained or had changed, by the file's path after
  /// the change, read from `git diff --unified=0`. A file that was deleted
  /// has no entry.
  public static func changedLines(inUnifiedDiff text: String) -> [String: [Int]] {
    let hunk = #/^@@ -\d+(?:,(\d+))? \+(\d+)(?:,(\d+))? @@/#
    var result: [String: [Int]] = [:]
    var file: String?
    var contentLinesLeft = 0  // lines of the current hunk still to come; they may look like headers

    for line in text.split(separator: "\n", omittingEmptySubsequences: false) {
      if contentLinesLeft > 0 {
        if line.hasPrefix("+") || line.hasPrefix("-") { contentLinesLeft -= 1 }
        continue
      }
      if line.hasPrefix("+++ ") {
        var path = String(line.dropFirst(4))
        if path.hasSuffix("\t") { path.removeLast() }  // git ends a path that holds a space with a tab
        file = path.hasPrefix("b/") ? String(path.dropFirst(2)) : nil
      } else if let match = line.prefixMatch(of: hunk) {
        let removed = match.1.flatMap { Int($0) } ?? 1
        let start = Int(match.2) ?? 0
        let added = match.3.flatMap { Int($0) } ?? 1
        contentLinesLeft = removed + added
        if let file, added > 0 {
          result[file, default: []].append(contentsOf: start..<(start + added))
        }
      }
    }
    return result
  }
}

/// What kind of code a file of a package is, from `swift package describe`.
public enum FileKind: String, Codable, Sendable {
  case source, test, other
}

public struct PackageLayout: Sendable {
  struct Description: Decodable {
    struct Target: Decodable {
      let name: String
      let type: String
      let path: String
      let sources: [String]?
    }
    let targets: [Target]
  }

  private let kinds: [String: FileKind]

  public init(describeJSON: Data) throws {
    let description = try JSONDecoder().decode(Description.self, from: describeJSON)
    var kinds: [String: FileKind] = [:]
    for target in description.targets {
      let kind: FileKind
      switch target.type {
      case "test": kind = .test
      case "library", "executable", "macro": kind = .source
      default: kind = .other
      }
      for source in target.sources ?? [] {
        kinds["\(target.path)/\(source)"] = kind
      }
    }
    self.kinds = kinds
  }

  /// A file that belongs to no target, such as `Package.swift`, is `other`.
  public func kind(of path: String) -> FileKind {
    kinds[path] ?? .other
  }
}
