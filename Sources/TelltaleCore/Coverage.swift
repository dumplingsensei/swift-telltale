import Foundation

/// How often each line of each file ran in one test run, read from the JSON
/// that `swift test --enable-code-coverage` writes (the format of
/// `llvm-cov export`).
///
/// A line's count is worked out as `llvm-cov` works it out for its line
/// view: the count of the region the line starts in, or the highest count of
/// a region that starts on the line, whichever is more. So a count of 0 says
/// no part of the line ran. A line that holds no code is not in the data.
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
        files[name] = try raw.map { fields in
          // Numbers and truth values are told apart: JSON's `1` is not `true` here.
          guard fields.count >= 5, let line = Self.integer(fields[0]), let column = Self.integer(fields[1]),
            let count = Self.integer(fields[2]), let hasCount = Self.truth(fields[3]),
            let isRegionEntry = Self.truth(fields[4])
          else { throw Unreadable(description: "a segment of \(name) is not five or six values of the kinds expected") }
          let isGap = fields.count > 5 ? Self.truth(fields[5]) ?? false : false
          return Segment(
            line: line, column: column, count: count, hasCount: hasCount, isRegionEntry: isRegionEntry, isGap: isGap)
        }
      }
    }
    self.files = files
  }

  init(files: [String: [Segment]]) {
    self.files = files
  }

  private static func isBoolean(_ value: Any) -> Bool {
    (value as? NSNumber).map { CFGetTypeID($0) == CFBooleanGetTypeID() } ?? false
  }
  private static func integer(_ value: Any) -> Int? {
    isBoolean(value) ? nil : (value as? NSNumber)?.intValue
  }
  private static func truth(_ value: Any) -> Bool? {
    isBoolean(value) ? (value as? NSNumber)?.boolValue : nil
  }

  /// How often a line ran, or nil if the file is not in the data or the line
  /// holds no code there. `file` is the path the data uses.
  public func count(line: Int, inFile file: String) -> Int? {
    guard let segments = files[file] else { return nil }
    // The segment in force when the line starts, and those that start on it.
    let wrapped = segments.last { $0.line < line }
    let onLine = segments.filter { $0.line == line }
    func startsRegion(_ segment: Segment) -> Bool { !segment.isGap && segment.hasCount && segment.isRegionEntry }
    let regionsStarting = onLine.filter(startsRegion)
    let startsSkipped = onLine.first.map { !$0.hasCount && $0.isRegionEntry } ?? false
    let mapped = !startsSkipped && ((wrapped?.hasCount ?? false) || !regionsStarting.isEmpty)
    guard mapped else { return nil }
    return max(wrapped.map { $0.hasCount ? $0.count : 0 } ?? 0, regionsStarting.map(\.count).max() ?? 0)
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
  /// A mutant that was killed ran, so its line has to have run. A mutant
  /// whose block was not entered did not run, so its line must not have. If
  /// a file's coverage says otherwise for any mutant, that file's coverage
  /// is not used, and its mutants get no answer.
  ///
  /// - Parameters:
  ///   - count: how often a mutant's line ran in the unchanged project's test run, or nil if not known.
  /// - Returns: for each mutant, whether its line ran, where that is known and the file's coverage holds up;
  ///   and the files whose coverage did not hold up, with why.
  public static func ranInBaseline(
    judgements: [MutantKey: Judgement], count: (MutantKey) -> Int?
  ) -> (ran: [MutantKey: Bool], notUsed: [String: String]) {
    var notUsed: [String: String] = [:]
    for (key, judgement) in judgements.sorted(by: { $0.key < $1.key }) where notUsed[key.path] == nil {
      guard let ran = count(key) else { continue }
      if judgement.verdict == .killed && ran == 0 {
        notUsed[key.path] = "line \(key.line) holds a mutant that a test killed, and coverage says the line did not run"
      } else if judgement.verdict == .notReached && ran > 0 {
        notUsed[key.path] =
          "line \(key.line) holds a mutant whose block no test entered, and coverage says the line ran"
      }
    }
    var result: [MutantKey: Bool] = [:]
    for key in judgements.keys where notUsed[key.path] == nil {
      if let ran = count(key) { result[key] = ran > 0 }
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
          "a test entered the block it is in, and no part of its line ran in the unchanged project's test run")
        : entry.value
    }
  }
}
