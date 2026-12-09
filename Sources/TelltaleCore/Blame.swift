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
/// error is taken to be in. That is a guess, and it can be wrong: an error
/// in the unchanged branch at the end of such a chain, or in a declaration
/// further down, is blamed on the last switch above it.
///
/// A wrong guess costs mutants and not a verdict, for two reasons. Nothing
/// is judged from a build that failed. And leaving a line out changes which
/// lines the tool is offered, not the code that is built and tested.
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

  /// The errors a build log reports in source files, once each: in Swift
  /// files only, or in files of any kind, such as C.
  public static func errors(inBuildLog log: String, swiftOnly: Bool = true) -> [CompilerError] {
    let pattern = swiftOnly ? #/^(/.+?\.swift):(\d+):\d+: error: (.+)$/# : #/^(/.+?):(\d+):\d+: error: (.+)$/#
    var seen: Set<String> = []
    var errors: [CompilerError] = []
    for line in log.withoutColour.lines {
      guard let match = line.wholeMatch(of: pattern), let number = Int(match.2) else { continue }
      let error = CompilerError(path: String(match.1), line: number, message: String(match.3))
      if seen.insert("\(error.path):\(error.line):\(error.message)").inserted { errors.append(error) }
    }
    return errors
  }

  /// The identifier of the switch on the nearest line above `line`, in the rewritten file.
  public static func switchID(above line: Int, inRewritten source: String) -> String? {
    let pattern = #/\.environment\["([^"]+)"\] != nil/#
    let lines = source.lines
    guard line >= 2, line <= lines.count else { return nil }
    for index in stride(from: line - 2, through: 0, by: -1) {
      if let match = lines[index].firstMatch(of: pattern) { return String(match.1) }
    }
    return nil
  }
}
