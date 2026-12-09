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
    mutants = file.mappings.flatMap(\.mappings).map {
      Mutant(
        id: $0.id,
        key: MutantKey(
          path: $0.filePath, line: $0.position.line, column: $0.position.column,
          mutationOperator: $0.mutationOperatorId, before: $0.snapshot.before, after: $0.snapshot.after))
    }
  }
}

/// One mutant's line of the results file.
public struct ToolResult: Sendable, Equatable {
  public var key: MutantKey
  public var outcome: String
  public var activated: Bool?
  public var endedBy: String?
  public var exitStatus: Int?
  public var log: String?
  public var isRerun: Bool

  public init(
    key: MutantKey, outcome: String, activated: Bool?, endedBy: String?, exitStatus: Int?, log: String?,
    isRerun: Bool = false
  ) {
    self.key = key
    self.outcome = outcome
    self.activated = activated
    self.endedBy = endedBy
    self.exitStatus = exitStatus
    self.log = log
    self.isRerun = isRerun
  }
}

/// The results file of one run of the plan.
public struct ToolResults: Sendable {
  public enum Shape: Sendable, Equatable {
    /// One header, the mutants, and an end line that says the run finished.
    case finished
    /// The run stopped before its first mutant, at the step named.
    case stoppedBeforeMutants(step: String, detail: String)
    /// Anything else. The text says what was found.
    case unusable(String)
  }

  public let shape: Shape
  public var mutants: [ToolResult]
  public let usedTestPlan: Bool
  public let timeoutSeconds: Double?
  public let toolVersion: String?
  public let toolSHA256: String?

  public init(jsonLines text: String) {
    var lines: [[String: Any]] = []
    var unreadable = 0
    for line in text.split(separator: "\n") where !line.allSatisfy(\.isWhitespace) {
      if let object = try? JSONSerialization.jsonObject(with: Data(line.utf8)) as? [String: Any] {
        lines.append(object)
      } else {
        unreadable += 1
      }
    }
    let kinds = lines.map { $0["kind"] as? String ?? "" }
    let header = lines.first { $0["kind"] as? String == "header" }
    let provenance = (header?["provenance"] as? [String: Any])?["swiftMutator"] as? [String: Any]
    usedTestPlan = header?["usingTestPlan"] as? Bool ?? false
    timeoutSeconds = (header?["timeoutSeconds"] as? NSNumber)?.doubleValue
    toolVersion = provenance?["version"] as? String
    toolSHA256 = provenance?["executableSHA256"] as? String

    mutants = lines.filter { $0["kind"] as? String == "mutant" }.compactMap { line in
      guard let path = line["path"] as? String, let lineNumber = line["line"] as? Int,
        let column = line["column"] as? Int, let op = line["mutationOperatorId"] as? String,
        let snapshot = line["snapshot"] as? [String: Any], let before = snapshot["before"] as? String,
        let after = snapshot["after"] as? String, let outcome = line["outcome"] as? String
      else { return nil }
      return ToolResult(
        key: MutantKey(
          path: path, line: lineNumber, column: column, mutationOperator: op, before: before, after: after),
        outcome: outcome, activated: line["activated"] as? Bool, endedBy: line["endedBy"] as? String,
        exitStatus: line["exitStatus"] as? Int, log: line["log"] as? String,
        isRerun: line["rerun"] != nil || line["reusedFrom"] != nil)
    }

    let mutantLines = kinds.filter { $0 == "mutant" }.count
    if unreadable > 0 {
      shape = .unusable("\(unreadable) of its lines could not be read")
    } else if kinds.first == "stopped", lines.count == 1 {
      shape = .stoppedBeforeMutants(
        step: lines[0]["step"] as? String ?? "unknown", detail: lines[0]["detail"] as? String ?? "unknown")
    } else if kinds.first != "header" || kinds.last != "end" || kinds.filter({ $0 == "header" }).count != 1
      || kinds.filter({ $0 == "end" }).count != 1 || Set(kinds).subtracting(["header", "mutant", "end"]).count > 0
    {
      shape = .unusable("it is not one session of a header, mutants and an end")
    } else if lines.last?["reason"] as? String != "finished" {
      shape = .unusable("the run ended with \"\(lines.last?["reason"] as? String ?? "no reason")\"")
    } else if lines.last?["recorded"] as? Int != mutantLines || mutants.count != mutantLines {
      shape = .unusable("its end line counts other mutants than it holds, or a mutant's line lacks a field")
    } else {
      shape = .finished
    }
  }
}
