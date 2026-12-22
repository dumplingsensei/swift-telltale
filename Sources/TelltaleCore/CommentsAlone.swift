/// Whether two versions of a Swift file differ in blank lines and comment lines alone, by their bytes.
///
/// A comment line is one that starts with `//`, after spaces and tabs. The rule is a test on the text and
/// not a reading of the language, so it is only relied on where the text cannot mislead it: see `marks`.
///
/// This file uses no other part of the module, so that a script can compile it by itself and hold the rule
/// to the commits of a public package (`experiments/phase4-step4/accept.py`).
public enum CommentsAlone {
  /// What neither version may hold, anywhere.
  ///
  /// The first three begin what goes on over several lines, a string, a comment or a regular expression,
  /// inside which a line that starts with `//` is no comment, or a line that does not is one. The others
  /// put a line's or a column's number into the code, so that a comment above them changes what the code
  /// does. A carriage return with no line feed after it is a mark too, and is looked for by itself: it ends
  /// a line to the compiler, so that code can follow a `//` on what is one line here.
  static let marks: [[UInt8]] = [
    "\"\"\"", "/*", "#/", "#line", "#column", "#sourceLocation", "#_sourceLocation",
  ].map { Array($0.utf8) }

  /// Whether every line that is not the same in the two versions is blank or a comment: with the blank
  /// lines and the comment lines left out, the two are the same lines, byte for byte and in one order.
  ///
  /// A line is taken with what ends it. So a line of code that changes its line end, or gets one, has
  /// changed, as it has to git. Two versions that are the same hold to this too, since no line of them
  /// differs: it is asked of files that a change touched.
  public static func holds(before: [UInt8], after: [UInt8]) -> Bool {
    !hasMark(before) && !hasMark(after) && linesOfCode(before) == linesOfCode(after)
  }

  static func hasMark(_ text: [UInt8]) -> Bool {
    for index in text.indices {
      switch text[index] {
      case UInt8(ascii: "\r"):
        if index + 1 == text.count || text[index + 1] != UInt8(ascii: "\n") { return true }
      case UInt8(ascii: "\""), UInt8(ascii: "/"), UInt8(ascii: "#"):
        if marks.contains(where: { text[index...].starts(with: $0) }) { return true }
      default: break
      }
    }
    return false
  }

  /// The lines that are neither blank nor a comment, each with the line feed that ends it, if one does.
  /// Lines are cut at line feeds only.
  static func linesOfCode(_ text: [UInt8]) -> [ArraySlice<UInt8>] {
    var lines: [ArraySlice<UInt8>] = []
    var start = text.startIndex
    while start < text.endIndex {
      let end = text[start...].firstIndex(of: UInt8(ascii: "\n")).map { $0 + 1 } ?? text.endIndex
      if !isBlankOrComment(text[start..<end]) { lines.append(text[start..<end]) }
      start = end
    }
    return lines
  }

  /// A blank line holds spaces and tabs only, before the line feed, or the carriage return and line feed,
  /// that end it. Any other character that is not seen, such as a form feed, makes it no blank line.
  static func isBlankOrComment(_ line: ArraySlice<UInt8>) -> Bool {
    let rest = line.drop { $0 == UInt8(ascii: " ") || $0 == UInt8(ascii: "\t") }
    return rest.isEmpty || rest.elementsEqual("\n".utf8) || rest.elementsEqual("\r\n".utf8) || rest.starts(with: "//".utf8)
  }
}
