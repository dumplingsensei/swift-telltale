/// Where a call that the mutation tool removed starts, read from the file by its bytes.
///
/// The tool records such a call where it ends, with its text on one line: each line of it trimmed, the blank ones left
/// out and the rest joined with a space. So the file is read backwards from the recorded end, and what is read has to
/// be that text, byte for byte but for the white space.
///
/// This file uses no other part of the module, so that a script can compile it by itself and hold the rule to the
/// commits of a public package (`experiments/phase4-step4/accept.py`).
public enum RemovedCall {
  /// The line the call starts on, or nil if the file does not hold `text` right before the end, or if that cannot be
  /// told.
  ///
  /// The text the tool gives begins with the comments above the call, if there are any. They are read as the language
  /// reads them, `/* */` and one inside another too, and the call starts on the first line with anything else on it.
  ///
  /// - Parameters:
  ///   - line: the line the call ends on, from 1. Lines are cut at line feeds.
  ///   - column: the column after its last byte, from 1 and in bytes, as the tool counts.
  ///   - text: the call as the tool gives it.
  public static func startLine(in file: [UInt8], endLine line: Int, endColumn column: Int, text: [UInt8]) -> Int? {
    guard let end = offset(in: file, line: line, column: column) else { return nil }
    // A carriage return by itself ends a line to the tool and not here, so its lines would be numbered otherwise.
    for index in file[..<end].indices where file[index] == UInt8(ascii: "\r") {
      if index + 1 == file.count || file[index + 1] != UInt8(ascii: "\n") { return nil }
    }
    guard let start = matchStart(in: file, before: end, text: text), !cutsAName(file, at: start),
      let call = afterComments(file[start..<end])
    else { return nil }
    return 1 + file[..<call].reduce(0) { $1 == UInt8(ascii: "\n") ? $0 + 1 : $0 }
  }

  /// The place of a line and column in the file, or nil if the file has no such line, or the line no such column. The
  /// column after a line's last byte is one of the line's.
  private static func offset(in file: [UInt8], line: Int, column: Int) -> Int? {
    guard line >= 1, column >= 1 else { return nil }
    var start = 0
    for _ in 1..<line {
      guard let feed = file[start...].firstIndex(of: UInt8(ascii: "\n")) else { return nil }
      start = feed + 1
    }
    let end = file[start...].firstIndex(of: UInt8(ascii: "\n")) ?? file.count
    return column - 1 <= end - start ? start + column - 1 : nil
  }

  /// Where the text begins that ends at `end`, with white space left out on both sides. Nil if it is not there, or if
  /// it is white space alone.
  private static func matchStart(in file: [UInt8], before end: Int, text: [UInt8]) -> Int? {
    var start: Int?
    var index = end
    for byte in text.reversed() where !isSpace(byte) {
      repeat {
        guard index > 0 else { return nil }
        index -= 1
      } while isSpace(file[index])
      guard file[index] == byte else { return nil }
      start = index
    }
    return start
  }

  /// Whether a place is inside a name or a number, where no call can start.
  private static func cutsAName(_ file: [UInt8], at index: Int) -> Bool {
    func isOfAName(_ byte: UInt8) -> Bool {
      switch byte {
      case UInt8(ascii: "a")...UInt8(ascii: "z"), UInt8(ascii: "A")...UInt8(ascii: "Z"), UInt8(ascii: "0")...UInt8(ascii: "9"),
        UInt8(ascii: "_"), 0x80...: return true
      default: return false
      }
    }
    return index > 0 && isOfAName(file[index - 1]) && isOfAName(file[index])
  }

  /// The place of the first byte that is no white space and in no comment, for a text that begins outside one. Nil if
  /// there is none, as where a comment does not end.
  private static func afterComments(_ text: ArraySlice<UInt8>) -> Int? {
    var index = text.startIndex
    var depth = 0
    while index < text.endIndex {
      let rest = text[index...]
      if rest.starts(with: "/*".utf8) {
        depth += 1
        index += 2
      } else if depth > 0 {
        let ends = rest.starts(with: "*/".utf8)
        depth -= ends ? 1 : 0
        index += ends ? 2 : 1
      } else if rest.starts(with: "//".utf8) {
        index = rest.firstIndex(of: UInt8(ascii: "\n")) ?? text.endIndex
      } else if isSpace(text[index]) {
        index += 1
      } else {
        return index
      }
    }
    return nil
  }

  /// A space, a tab, a line feed, a carriage return, a vertical tab or a form feed. The tool leaves out other white
  /// space at a line's end too. A call with that is not matched.
  private static func isSpace(_ byte: UInt8) -> Bool { byte == UInt8(ascii: " ") || (0x09...0x0D).contains(byte) }
}
