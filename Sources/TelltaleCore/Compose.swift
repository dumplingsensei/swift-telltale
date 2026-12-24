import Foundation

/// The steps from the tool's files to the report that need no process and
/// no file system, so they can be tested on recorded input.
public enum Compose {
  /// One judgement for every mutant the tool listed before any line was left out.
  ///
  /// - Parameters:
  ///   - listed: every mutant of the first plan that is on a changed line.
  ///   - tested: the mutants of the plan that ran.
  ///   - results: the mutant lines of that run's results file.
  ///   - log: the test log of a result's mutant, or nil if the log it names is not that mutant's.
  ///   - blamed: mutants a failed build's error was found in, with the error.
  ///   - sharedSwitch: mutants whose switch in the built copy is another mutant's too.
  ///   - switchIDs: the switch the plan gives each mutant. A result that names another is not used.
  public static func judgements(
    listed: [MutantKey], tested: [MutantKey], results: [ToolResult], log: (ToolResult) -> TestLog?,
    baseline: TestLog, blamed: [MutantKey: String], sharedSwitch: Set<MutantKey> = [],
    switchIDs: [MutantKey: String] = [:], timeoutSeconds: Double?
  ) -> [MutantKey: Judgement] {
    let testedSet = Set(tested)
    var byKey: [MutantKey: [ToolResult]] = [:]
    var usesOfLog: [String: Int] = [:]
    for result in results {
      byKey[result.key, default: []].append(result)
      if let log = result.log { usesOfLog[log, default: 0] += 1 }
    }

    /// The one usable result of a mutant that was tested, or the reason there is none.
    func usable(_ key: MutantKey) -> (ToolResult?, Judgement?) {
      if sharedSwitch.contains(key) {
        return (
          nil,
          .unknown(.sharesItsSwitch, "it shares its switch with another mutant, so a run cannot tell the two apart")
        )
      }
      let found = byKey[key] ?? []
      if found.isEmpty { return (nil, .unknown(.noResult, "the tool listed it and gave no result for it")) }
      if found.count > 1 {
        return (nil, .unknown(.moreThanOneResult, "the tool gave \(found.count) results for it"))
      }
      if let planned = switchIDs[key], found[0].switchID != planned {
        return (nil, .unknown(.unexpectedResult, "its result does not name the switch the plan gives it"))
      }
      if let log = found[0].log, usesOfLog[log, default: 0] > 1 {
        return (nil, .unknown(.unexpectedResult, "its result names a log that another result names too"))
      }
      return (found[0], nil)
    }
    func judge(_ result: ToolResult, someMutantRan: Bool) -> Judgement {
      Judge.judge(
        result, log: log(result), baseline: baseline, someMutantRan: someMutantRan,
        timeoutSeconds: timeoutSeconds)
    }

    // The record of running is shown to work by a mutant that is itself judged killed or survived.
    // Whether one is does not depend on the answer, so it is found first.
    let someMutantRan = tested.contains { key in
      guard let result = usable(key).0, result.activated == true else { return false }
      let verdict = judge(result, someMutantRan: false).verdict
      return verdict == .killed || verdict == .survived
    }

    var judgements: [MutantKey: Judgement] = [:]
    for key in listed {
      if let error = blamed[key] {
        judgements[key] = .unknown(.doesNotCompile, "the build failed at its code: \(error)")
      } else if !testedSet.contains(key) {
        judgements[key] = .unknown(
          .leftOutWithItsLine,
          "left out with its line: the build failed at another mutant there, or on a line that reads the same")
      } else {
        let (result, problem) = usable(key)
        judgements[key] = problem ?? judge(result!, someMutantRan: someMutantRan)
      }
    }
    return judgements
  }

  /// Why two logs of the unchanged tests do not show the same run, or nil if they do.
  public static func difference(ownBaseline own: TestLog, toolBaseline tool: TestLog) -> String? {
    if tool.cases.isEmpty { return "the tool's baseline log names no test" }
    if tool.anyFailure { return "the tool's baseline log holds a failure" }
    if !tool.unfinished.isEmpty { return "the tool's baseline log holds a test that started and did not finish" }
    if !tool.countsMatchCases { return "the tool's baseline log names other tests than its totals count" }
    if own.cases != tool.cases {
      var counts: [TestLog.Case: Int] = [:]
      for testCase in own.cases { counts[testCase, default: 0] += 1 }
      for testCase in tool.cases { counts[testCase, default: 0] -= 1 }
      let example = counts.filter { $0.value != 0 }.keys.sorted().first.map { " (for one: \($0.name))" } ?? ""
      return "the unchanged project ran \(own.cases.count) tests and the build with the switches in it ran "
        + "\(tool.cases.count), or with other outcomes\(example)"
    }
    return nil
  }

  /// Whether a line holds nothing a mutant could be made of. A text test:
  /// blank, or starting with `//`, by its bytes, as `CommentsAlone` tells it. A line inside a `/* */`
  /// comment is not seen.
  public static func isBlankOrComment(_ line: String) -> Bool {
    let trimmed = line.utf8.drop(while: { $0 == UInt8(ascii: " ") || $0 == UInt8(ascii: "\t") })
    return trimmed.isEmpty || trimmed.starts(with: "//".utf8)
  }

  /// The numbers of the lines that hold `muter:disable`, from 1, or nil if none does. See `MutantsReport.File.muterDisable`.
  ///
  /// Looked for by its bytes, so that no mark that joins a character of the word or beside it can hide it.
  static func linesWithMuterDisable(_ lines: [String]) -> [Int]? {
    let found = lines.indices.filter { lines[$0].utf8.contains("muter:disable".utf8) }.map { $0 + 1 }
    return found.isEmpty ? nil : found
  }

  /// Fills in the report's counts and files.
  ///
  /// - Parameters:
  ///   - changed: by file, the lines the change added or changed.
  ///   - kind: what kind of file each is.
  ///   - source: a file's text at the commit under test.
  ///   - judgements: one for each mutant, all of them on changed lines of source files.
  ///   - ranInBaseline: for a mutant, whether its line ran in the unchanged project's test run, where known.
  ///   - blockEntered: for a mutant, what the tool recorded of the block it is in, where it recorded anything.
  public static func fill(
    _ report: inout MutantsReport, changed: [String: [Int]], kind: (String) -> FileKind,
    source: (String) -> String?, judgements: [MutantKey: Judgement], ranInBaseline: [MutantKey: Bool] = [:],
    blockEntered: [MutantKey: Bool] = [:]
  ) {
    var lines = MutantsReport.Counts.Lines()
    var mutants = MutantsReport.Counts.Mutants()
    mutants.testedButNotReported = report.counts.mutants.testedButNotReported
    var files: [MutantsReport.File] = []
    var byFileAndLine: [String: [Int: [MutantKey]]] = [:]
    for key in judgements.keys { byFileAndLine[key.path, default: [:]][key.line, default: []].append(key) }

    for path in changed.keys.sorted() {
      let changedLines = Set(changed[path] ?? [])
      switch kind(path) {
      case .test: lines.changedInTestFiles += changedLines.count
      case .other: lines.changedInOtherSwiftFiles += changedLines.count
      case .source:
        lines.changedInSourceFiles += changedLines.count
        let whole = source(path)
        let text = whole?.lines
        let bytes = whole.map { Array($0.utf8) } ?? []
        // Where a removed call starts, if that is above the line it ends on, which is the one it is listed under.
        func start(of key: MutantKey) -> MutantsReport.Start? {
          guard key.mutationOperator == "RemoveSideEffects", let text,
            let line = RemovedCall.startLine(in: bytes, endLine: key.line, endColumn: key.column, text: Array(key.before.utf8)),
            line < key.line
          else { return nil }
          return .init(line: line, text: text[line - 1].trimmingCharacters(in: .whitespaces))
        }
        let byLine = byFileAndLine[path] ?? [:]
        var withMutants: [MutantsReport.Line] = []
        var without: [Int] = []
        for number in changedLines.sorted() {
          let lineText = text.flatMap { number >= 1 && number <= $0.count ? $0[number - 1] : nil }
          if let here = byLine[number] {
            withMutants.append(
              MutantsReport.Line(
                line: number, text: (lineText ?? "").trimmingCharacters(in: .whitespaces),
                mutants: here.sorted().map { key in
                  let judgement = judgements[key]!
                  return MutantsReport.Mutant(
                    column: key.column, mutationOperator: key.mutationOperator, before: key.before,
                    after: key.after, verdict: judgement.verdict, reason: judgement.reason, detail: judgement.detail,
                    blockEntered: blockEntered[key], ranInBaseline: ranInBaseline[key], startsOn: start(of: key))
                }))
          } else if let lineText, isBlankOrComment(lineText) {
            lines.blankOrComment += 1
          } else {
            without.append(number)  // a line whose text could not be read is counted as code
          }
        }
        lines.withMutants += withMutants.count
        lines.withoutMutants += without.count
        files.append(
          MutantsReport.File(
            path: path, changedLines: changedLines.count, lines: withMutants, linesWithoutMutants: ranges(without),
            muterDisable: text.flatMap(linesWithMuterDisable)))
      }
    }

    for judgement in judgements.values {
      mutants.total += 1
      switch judgement.verdict {
      case .killed: mutants.killed += 1
      case .survived: mutants.survived += 1
      case .notReached: mutants.notReached += 1
      case .notDeterminable: mutants.notDeterminable += 1
      }
    }
    report.counts = MutantsReport.Counts(lines: lines, mutants: mutants)
    report.files = files
  }

  /// Sorted numbers as inclusive ranges: 3, 4, 5, 9 becomes [3, 5], [9, 9].
  static func ranges(_ sorted: [Int]) -> [[Int]] {
    var result: [[Int]] = []
    for number in sorted {
      if let last = result.last, last[1] + 1 == number {
        result[result.count - 1][1] = number
      } else {
        result.append([number, number])
      }
    }
    return result
  }
}
