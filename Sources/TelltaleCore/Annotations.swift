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
  ///
  /// A warning names the changes on its line that no test noticed, three at most, each cut short. A
  /// change that is not determinable is counted and not named: it is not what the warning is for.
  public func githubAnnotations(limit: Int = 10) -> [String] {
    let lines = withEachLineChanged?.unnoticed ?? []
    let shown = max(0, limit)
    func short(_ text: String) -> String { text.count <= 80 ? text : text.prefix(79) + "…" }
    var out = lines.prefix(shown).map { line in
      let noticed = line.changes.filter { $0.verdict != .notDeterminable }
      let named = noticed.prefix(3).map { "'\(short($0.before))' to '\(short($0.after))': \(Self.said(of: $0))" }
      var message = "With a small change to this line, no test fails. " + named.joined(separator: "; ")
      if noticed.count > 3 { message += "; and \(noticed.count - 3) more of the \(noticed.count) such changes on this line" }
      if noticed.count < line.changes.count {
        message += ". \(line.changes.count - noticed.count) of the \(line.changes.count) changes listed for this line are not determinable"
      }
      return "::warning file=\(Self.escaped(line.path, property: true)),line=\(line.line),title=No test noticed a change to this line::"
        + Self.escaped(message)
    }
    if lines.count > shown {
      out.append(
        "::notice title=More lines no test noticed::"
          + "\(lines.count - shown) of the \(lines.count) lines no test noticed are not shown on the diff. receipt.json has all of them.")
    }
    return out
  }
}
