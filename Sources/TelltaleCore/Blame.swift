import Foundation

/// Finding the mutant a compiler error belongs to, in the copy SwiftMutator
/// rewrote.
///
/// The copy holds each mutant as a branch under a line that names it:
///
///     if X.environment["<id>"] != nil, X.ran {
///       <the changed code>
///     } else if X.environment["<other id>"] != nil, X.ran {
///
/// So the switch named on the nearest line above an error is the mutant the
/// error is taken to be in. That can be wrong: an error in the unchanged
/// branch at the end of such a chain is blamed on the last mutant above it.
/// A wrong guess is safe, because nothing is judged from a build that
/// failed. It only costs a mutant that could have been tested.
public enum Blame {
  public struct CompilerError: Equatable, Sendable {
    public let path: String
    public let line: Int
    public let message: String

    public init(path: String, line: Int, message: String) {
      self.path = path
      self.line = line
      self.message = message
    }
  }

  /// The errors a build log reports in Swift files, once each.
  public static func errors(inBuildLog log: String) -> [CompilerError] {
    let pattern = #/^(/.+?\.swift):(\d+):\d+: error: (.+)$/#
    var seen: Set<String> = []
    var errors: [CompilerError] = []
    for line in log.withoutColour.split(separator: "\n") {
      guard let match = line.wholeMatch(of: pattern), let number = Int(match.2) else { continue }
      let error = CompilerError(path: String(match.1), line: number, message: String(match.3))
      if seen.insert("\(error.path):\(error.line):\(error.message)").inserted { errors.append(error) }
    }
    return errors
  }

  /// The identifier of the switch on the nearest line above `line`, in the rewritten file.
  public static func switchID(above line: Int, inRewritten source: String) -> String? {
    let pattern = #/\.environment\["([^"]+)"\] != nil/#
    let lines = source.split(separator: "\n", omittingEmptySubsequences: false)
    guard line >= 2, line <= lines.count else { return nil }
    for index in stride(from: line - 2, through: 0, by: -1) {
      if let match = lines[index].firstMatch(of: pattern) { return String(match.1) }
    }
    return nil
  }
}

/// Lines of the project left out of a run, and the arithmetic between a
/// file's own line numbers and those of the clone the tool is given, which
/// has one comment line more above each line left out.
public struct Exclusions: Sendable, Equatable {
  public static let directive = "// muter:disable-next-line"

  /// By file, the lines left out, as the file's own line numbers.
  public private(set) var lines: [String: Set<Int>] = [:]

  public init() {}

  public var isEmpty: Bool { lines.isEmpty }

  /// Returns false if the line was already left out.
  @discardableResult
  public mutating func leaveOut(path: String, line: Int) -> Bool {
    lines[path, default: []].insert(line).inserted
  }

  public func contains(path: String, line: Int) -> Bool {
    lines[path]?.contains(line) ?? false
  }

  /// The file's own number for a line of the clone, or nil for a comment line this added.
  public func ownLine(ofCloneLine cloneLine: Int, path: String) -> Int? {
    var own = cloneLine
    for excluded in (lines[path] ?? []).sorted() {
      // The comment for `excluded` sits at clone line `excluded + (comments above it)`.
      let commentLine = excluded + (cloneLine - own)
      if cloneLine == commentLine { return nil }
      if cloneLine > commentLine { own -= 1 } else { break }
    }
    return own
  }

  /// The source with a directive above each line left out, indented as that line is.
  public func applied(to source: String, path: String) -> String {
    guard let excluded = lines[path], !excluded.isEmpty else { return source }
    var result: [Substring] = []
    for (index, line) in source.split(separator: "\n", omittingEmptySubsequences: false).enumerated() {
      if excluded.contains(index + 1) {
        result.append(line.prefix(while: { $0 == " " || $0 == "\t" }) + Self.directive[...])
      }
      result.append(line)
    }
    return result.joined(separator: "\n")
  }
}
