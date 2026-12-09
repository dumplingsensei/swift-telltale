import Foundation

/// A receipt's findings as GitHub workflow commands, which a runner turns
/// into annotations on the lines of a pull request.
///
/// A command is one line, `::warning file=...,line=...,title=...::message`.
/// What is the project's own, a path or a line of its code, is escaped, so
/// that it cannot end the command or start another.
extension Receipt {
  /// A value of a command: its message, or a property if `property` is true.
  static func escaped(_ text: String, property: Bool = false) -> String {
    var out = text.replacingOccurrences(of: "%", with: "%25").replacingOccurrences(of: "\r", with: "%0D")
      .replacingOccurrences(of: "\n", with: "%0A")
    if property { out = out.replacingOccurrences(of: ":", with: "%3A").replacingOccurrences(of: ",", with: "%2C") }
    return out
  }

  /// One warning for each line no test noticed, `limit` at most, and a notice of how many more there are.
  /// GitHub shows ten annotations of a kind for a step.
  public func githubAnnotations(limit: Int = 10) -> [String] {
    let lines = withEachLineChanged?.unnoticed ?? []
    var out = lines.prefix(limit).map { line in
      let changes = line.changes.prefix(3).map { "'\($0.before)' to '\($0.after)': \(Self.said(of: $0))" }
      let more = line.changes.count > 3 ? "; and \(line.changes.count - 3) more of the \(line.changes.count) on this line" : ""
      return "::warning file=\(Self.escaped(line.path, property: true)),line=\(line.line),title=No test noticed a change to this line::"
        + Self.escaped("With a small change to this line, no test fails. " + changes.joined(separator: "; ") + more)
    }
    if lines.count > limit {
      out.append(
        "::notice title=More lines no test noticed::"
          + "\(lines.count - limit) of the \(lines.count) lines no test noticed are not shown on the diff. The receipt has all of them.")
    }
    return out
  }
}
