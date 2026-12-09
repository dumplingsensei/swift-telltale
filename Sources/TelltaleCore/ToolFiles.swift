import Foundation

/// What names a mutant: where it is and what it changes.
///
/// SwiftMutator's own identifier is not used. It does not hold the
/// replacement, so two mutants of one place and operator can share it.
public struct MutantKey: Hashable, Sendable, Comparable, Codable {
  public var path: String
  public var line: Int
  public var column: Int
  public var mutationOperator: String
  public var before: String
  public var after: String

  public init(path: String, line: Int, column: Int, mutationOperator: String, before: String, after: String) {
    self.path = path
    self.line = line
    self.column = column
    self.mutationOperator = mutationOperator
    self.before = before
    self.after = after
  }

  public static func < (a: MutantKey, b: MutantKey) -> Bool {
    (a.path, a.line, a.column, a.mutationOperator, a.before, a.after)
      < (b.path, b.line, b.column, b.mutationOperator, b.before, b.after)
  }
}

/// The test plan `mutate-without-running` writes.
public struct ToolPlan: Sendable {
  public struct Mutant: Sendable {
    public let id: String
    public let key: MutantKey
  }

  public struct Unusable: Error, CustomStringConvertible {
    public let description: String
  }

  /// The folder of the copy with the switches in it, as the plan names it.
  public let mutatedProject: String
  public let mutants: [Mutant]

  private struct File: Decodable {
    struct Group: Decodable {
      struct Entry: Decodable {
        struct Position: Decodable {
          let line: Int
          let column: Int
        }
        struct Snapshot: Decodable {
          let before: String
          let after: String
        }
        let id: String
        let filePath: String
        let mutationOperatorId: String
        let position: Position
        let snapshot: Snapshot
      }
      let mappings: [Entry]
    }
    let mutatedProject: String
    let mappings: [Group]
  }

  public init(json: Data) throws {
    let file = try JSONDecoder().decode(File.self, from: json)
    mutatedProject = file.mutatedProject
    mutants = try file.mappings.flatMap(\.mappings).map {
      guard ToolPlan.staysInside($0.filePath) else {
        throw Unusable(description: "the plan names a file outside the project: \($0.filePath)")
      }
      return Mutant(
        id: $0.id,
        key: MutantKey(
          path: $0.filePath, line: $0.position.line, column: $0.position.column,
          mutationOperator: $0.mutationOperatorId, before: $0.snapshot.before, after: $0.snapshot.after))
    }
  }

  /// Whether a path is relative and never steps out of the folder it starts in.
  static func staysInside(_ path: String) -> Bool {
    !path.isEmpty && !path.hasPrefix("/") && !path.split(separator: "/").contains("..")
  }
}

/// One mutant's line of the results file.
public struct ToolResult: Sendable, Equatable {
  public var key: MutantKey
  public var outcome: String
  public var activated: Bool?
  public var endedBy: String?
  public var exitStatus: Int?
  /// The name of the mutant's log in the run's log folder. Nil if the line names none, or names a path.
  public var log: String?
  /// The switch the tool says it turned on for this run.
  public var switchID: String?
  public var isRerun: Bool

  public init(
    key: MutantKey, outcome: String, activated: Bool?, endedBy: String?, exitStatus: Int?, log: String?,
    switchID: String? = nil, isRerun: Bool = false
  ) {
    self.key = key
    self.outcome = outcome
    self.activated = activated
    self.endedBy = endedBy
    self.exitStatus = exitStatus
    self.log = log
    self.switchID = switchID
    self.isRerun = isRerun
  }
}

/// The results file of one run of the plan.
public struct ToolResults: Sendable {
  public enum Shape: Sendable, Equatable {
    /// One header, the mutants, and an end line that says the run finished, all of one session.
    case finished
    /// The run stopped before its first mutant.
    case stoppedBeforeMutants(step: String, detail: String, reason: String)
    /// Anything else. The text says what was found.
    case unusable(String)
  }

  public let shape: Shape
  public let mutants: [ToolResult]
  public let usedTestPlan: Bool
  public let timeoutSeconds: Double?
  public let toolVersion: String?
  public let toolSHA256: String?

  /// A value of any JSON type, for keys whose presence is all that matters.
  private struct Present: Decodable {
    init(from decoder: Decoder) throws {}
  }

  /// Every key a line may hold. The decoder refuses a value of another type,
  /// so a number is never read as a truth value or the other way round.
  private struct Line: Decodable {
    struct Provenance: Decodable {
      struct Tool: Decodable {
        let version: String?
        let executableSHA256: String?
      }
      let swiftMutator: Tool?
    }
    struct Snapshot: Decodable {
      let before: String
      let after: String
    }
    let kind: String
    let session: Int?
    let usingTestPlan: Bool?
    let timeoutSeconds: Double?
    let provenance: Provenance?
    let path: String?
    let line: Int?
    let column: Int?
    let mutationOperatorId: String?
    let snapshot: Snapshot?
    let outcome: String?
    let activated: Bool?
    let endedBy: String?
    let exitStatus: Int?
    let log: String?
    let switchID: String?
    let rerun: Present?
    let reusedFrom: Present?
    let reason: String?
    let recorded: Int?
    let step: String?
    let detail: String?
  }

  public init(jsonLines text: String) {
    var lines: [Line] = []
    var unreadable = 0
    for line in text.lines where !line.allSatisfy(\.isWhitespace) {
      if let decoded = try? JSONDecoder().decode(Line.self, from: Data(line.utf8)) {
        lines.append(decoded)
      } else {
        unreadable += 1
      }
    }
    let kinds = lines.map(\.kind)
    let header = lines.first { $0.kind == "header" }
    usedTestPlan = header?.usingTestPlan ?? false
    timeoutSeconds = header?.timeoutSeconds
    toolVersion = header?.provenance?.swiftMutator?.version
    toolSHA256 = header?.provenance?.swiftMutator?.executableSHA256

    let mutantLines = lines.filter { $0.kind == "mutant" }
    mutants = mutantLines.compactMap { line in
      guard let path = line.path, let number = line.line, let column = line.column,
        let mutationOperator = line.mutationOperatorId, let snapshot = line.snapshot, let outcome = line.outcome
      else { return nil }
      let log = line.log.flatMap { $0.contains("/") || $0 == ".." || $0.isEmpty ? nil : $0 }
      return ToolResult(
        key: MutantKey(
          path: path, line: number, column: column, mutationOperator: mutationOperator, before: snapshot.before,
          after: snapshot.after),
        outcome: outcome, activated: line.activated, endedBy: line.endedBy, exitStatus: line.exitStatus, log: log,
        switchID: line.switchID, isRerun: line.rerun != nil || line.reusedFrom != nil)
    }

    if unreadable > 0 {
      shape = .unusable("\(unreadable) of its lines could not be read")
    } else if kinds == ["stopped"] {
      shape = .stoppedBeforeMutants(
        step: lines[0].step ?? "unknown", detail: lines[0].detail ?? "unknown", reason: lines[0].reason ?? "unknown")
    } else if kinds.first != "header" || kinds.last != "end" || kinds.filter({ $0 == "header" }).count != 1
      || kinds.filter({ $0 == "end" }).count != 1 || !Set(kinds).isSubset(of: ["header", "mutant", "end"])
    {
      shape = .unusable("it is not one session of a header, mutants and an end")
    } else if Set(lines.map(\.session)).count != 1 || lines[0].session == nil {
      shape = .unusable("its lines do not all name one session")
    } else if lines.last?.reason != "finished" {
      shape = .unusable("the run ended with \"\(lines.last?.reason ?? "no reason")\"")
    } else if lines.last?.recorded != mutantLines.count || mutants.count != mutantLines.count {
      shape = .unusable("its end line counts other mutants than it holds, or a mutant's line lacks a field")
    } else {
      shape = .finished
    }
  }
}
