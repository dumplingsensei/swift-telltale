import Foundation

/// Which lines of which files ran in one test run, read from an export of
/// `llvm-cov` (`llvm-cov export`, as JSON).
///
/// The export gives, for each file, the points where the count changes. A
/// line is cut at those points into stretches, and each stretch has a count
/// or has none. `lineRan` answers from the stretches that hold code:
///
/// - true if any of them ran;
/// - false if every one of them has a count and it is 0;
/// - nothing if one of them has no count, or the line is not in the data.
///
/// This is not the count `llvm-cov` shows beside a line. That count is 0
/// for a line that starts inside a region that did not run and goes on,
/// after the region ends, with code that did: the last line of
///
///     items.map {
///       $0 + 1
///     }.count + offset
///
/// when the closure was never called. A review showed mutants on such lines
/// that changed what the tests printed.
public struct Coverage: Sendable, Equatable {
  /// One point where the count changes: `[line, column, count, hasCount, isRegionEntry, isGapRegion]`.
  struct Segment: Equatable, Sendable {
    let line: Int
    let column: Int
    let count: Int
    let hasCount: Bool
    let isRegionEntry: Bool
    let isGap: Bool
  }

  /// By file, as the coverage data names it: an absolute path.
  let files: [String: [Segment]]

  public struct Unreadable: Error, CustomStringConvertible {
    public let description: String
  }

  public init(exportJSON: Data) throws {
    guard let root = try JSONSerialization.jsonObject(with: exportJSON) as? [String: Any],
      root["type"] as? String == "llvm.coverage.json.export", let exports = root["data"] as? [[String: Any]]
    else { throw Unreadable(description: "the coverage file is not an llvm-cov export") }
    var files: [String: [Segment]] = [:]
    for export in exports {
      for file in export["files"] as? [[String: Any]] ?? [] {
        guard let name = file["filename"] as? String, let raw = file["segments"] as? [[Any]] else {
          throw Unreadable(description: "a file in the coverage data has no name or no segments")
        }
        guard files[name] == nil else {
          throw Unreadable(description: "the coverage data holds \(name) twice")
        }
        files[name] = try raw.map { fields in
          // Numbers and truth values are told apart: JSON's `1` is not `true` here.
          guard fields.count >= 5, let line = Self.integer(fields[0]), let column = Self.integer(fields[1]),
            let count = Self.integer(fields[2]), line >= 1, column >= 1, count >= 0,
            let hasCount = Self.truth(fields[3]),
            let isRegionEntry = Self.truth(fields[4])
          else { throw Unreadable(description: "a segment of \(name) is not five or six values of the kinds expected") }
          let isGap = fields.count > 5 ? Self.truth(fields[5]) ?? false : false
          return Segment(
            line: line, column: column, count: count, hasCount: hasCount, isRegionEntry: isRegionEntry, isGap: isGap)
        }
      }
    }
    guard !files.isEmpty else { throw Unreadable(description: "the coverage data holds no file") }
    self.files = files
  }

  init(files: [String: [Segment]]) {
    self.files = files
  }

  private static func isBoolean(_ value: Any) -> Bool {
    (value as? NSNumber).map { CFGetTypeID($0) == CFBooleanGetTypeID() } ?? false
  }
  private static func integer(_ value: Any) -> Int? {
    // A whole number that fits. A fraction too large for `Double` to show as one is refused with the rest.
    guard !isBoolean(value), let number = value as? NSNumber, let exact = Int(exactly: number.doubleValue),
      abs(number.doubleValue) < 9_007_199_254_740_992
    else { return nil }
    return exact
  }
  private static func truth(_ value: Any) -> Bool? {
    isBoolean(value) ? (value as? NSNumber)?.boolValue : nil
  }

  /// Whether code on a line ran. See the type's comment for the three answers.
  ///
  /// "Did not run" is given only where the data can be taken at its word.
  /// A count belongs to where code is written, not to when it runs, and
  /// some code runs at another time than the code around it and has no
  /// count of its own: the initial values in a closure's capture list, the
  /// default arguments of a nested function, the static and lazy properties
  /// of a nested type. A review found all three counted 0 while they ran.
  /// So if the source between the point where the count became 0 and the
  /// end of the line holds a nested function or type, a `static` or `lazy`
  /// declaration, or the start of a capture list, there is no answer. This
  /// is a test on text. It errs to "no answer", and it can only know the
  /// constructs it lists.
  ///
  /// - Parameters:
  ///   - file: the path the data uses for the file.
  ///   - lines: the file's lines, as the run that was measured had them.
  public func lineRan(_ line: Int, inFile file: String, lines: [String]) -> Bool? {
    guard let segments = files[file], line >= 1, line <= lines.count else { return nil }
    let bytes = Array(lines[line - 1].utf8)
    // The stretches of the line: from its start under the segment in force there, then from each segment on it.
    var starts: [(column: Int, segment: Segment?)] = [(1, segments.last { $0.line < line })]
    for segment in segments where segment.line == line { starts.append((segment.column, segment)) }

    var zeroFrom: [Segment] = []
    var anyWithoutCount = false
    for (index, start) in starts.enumerated() {
      let end = index + 1 < starts.count ? starts[index + 1].column : bytes.count + 1
      let from = max(start.column, 1) - 1
      let to = min(max(end, 1) - 1, bytes.count)
      // Columns count from 1, in bytes. A stretch of blanks, or of a comment to the end of the line, holds no code.
      guard from < to else { continue }
      let stretch = bytes[from..<to].drop { $0 == UInt8(ascii: " ") || $0 == UInt8(ascii: "\t") }
      guard !stretch.isEmpty, !stretch.starts(with: Array("//".utf8)) else { continue }
      guard let segment = start.segment, segment.hasCount else {
        anyWithoutCount = true
        continue
      }
      if segment.count > 0 { return true }
      zeroFrom.append(segment)
    }
    guard !zeroFrom.isEmpty, !anyWithoutCount else { return nil }
    // Every stretch with code has a count of 0. Is there code in them that runs at another time?
    for segment in zeroFrom where Self.holdsCodeOfAnotherTime(lines, from: segment, throughLine: line) { return nil }
    return false
  }

  /// Whether the source from a segment's place to the end of a line holds a
  /// construct whose code can run when the code around it does not.
  static func holdsCodeOfAnotherTime(_ lines: [String], from segment: Segment, throughLine line: Int) -> Bool {
    guard segment.line >= 1, segment.line <= line, line <= lines.count else { return true }
    var text = String(decoding: lines[segment.line - 1].utf8.dropFirst(max(segment.column, 1) - 1), as: UTF8.self)
    if segment.line < line { text += "\n" + lines[segment.line..<line].joined(separator: "\n") }
    let declaration = #/\b(func|init|subscript|struct|class|enum|actor|extension|protocol|static|lazy)\b/#
    let captureList = #/\{\s*\[/#
    return text.contains(declaration) || text.contains(captureList)
  }

  /// The data's name for a file of the project, given the folder the project was built in.
  public func name(of path: String, builtIn folder: URL) -> String? {
    let wanted = folder.appendingPathComponent(path).standardizedFileURL.path
    if files[wanted] != nil { return wanted }
    // The build may name the folder through a link, as /private/var for /var.
    return files.keys.first { URL(fileURLWithPath: $0).resolvingSymlinksInPath().path == wanted }
  }
}

public enum CoverageCheck {
  /// What coverage says of each mutant's line, after checking it against
  /// what the mutants themselves show.
  ///
  /// A mutant that a test killed ran, so its line has to have run. If a
  /// file's coverage says a killed mutant's line did not, that file's
  /// coverage is not used, and its mutants get no answer.
  ///
  /// A mutant whose block was not entered is not checked. Its line may well
  /// have run: in `if n == 0 { return false }` the condition runs and the
  /// block need not.
  ///
  /// - Parameters:
  ///   - lineRan: whether code on a mutant's line ran in the unchanged project's test run, or nil if not known.
  /// - Returns: for each mutant, what is known of its line, where the file's coverage holds up;
  ///   and the files whose coverage did not hold up, with why.
  public static func ranInBaseline(
    judgements: [MutantKey: Judgement], lineRan: (MutantKey) -> Bool?
  ) -> (ran: [MutantKey: Bool], notUsed: [String: String]) {
    var notUsed: [String: String] = [:]
    for (key, judgement) in judgements.sorted(by: { $0.key < $1.key }) where notUsed[key.path] == nil {
      if judgement.verdict == .killed && lineRan(key) == false {
        notUsed[key.path] = "line \(key.line) holds a mutant that a test killed, and coverage says the line did not run"
      }
    }
    var result: [MutantKey: Bool] = [:]
    for key in judgements.keys where notUsed[key.path] == nil {
      if let ran = lineRan(key) { result[key] = ran }
    }
    return (result, notUsed)
  }

  /// The judgements with coverage applied: a mutant judged survived whose
  /// line did not run is not reached. Nothing else changes.
  public static func applying(_ ran: [MutantKey: Bool], to judgements: [MutantKey: Judgement]) -> [MutantKey: Judgement] {
    judgements.reduce(into: [:]) { result, entry in
      result[entry.key] =
        entry.value.verdict == .survived && ran[entry.key] == false
        ? Judgement(
          .notReached, nil,
          "a test entered the block it is in, and no code on its line ran in the unchanged project's test run")
        : entry.value
    }
  }
}
