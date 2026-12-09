import Foundation

/// The steps from the tool's files to the report that need no process and
/// no file system, so they can be tested on recorded input.
public enum Compose {
  /// One judgement for every mutant the tool listed before any line was left out.
  ///
  /// - Parameters:
  ///   - listed: every mutant of the first plan.
  ///   - tested: the mutants of the plan that ran. With no line left out it is `listed`.
  ///   - results: the mutant lines of that run's results file.
  ///   - log: a mutant's test log, by the file name its result gives.
  ///   - blamed: mutants a failed build's error was found in, with the error.
  public static func judgements(
    listed: [MutantKey], tested: [MutantKey], results: [ToolResult], log: (String) -> TestLog?,
    baseline: TestLog, blamed: [MutantKey: String], timeoutSeconds: Double?
  ) -> [MutantKey: Judgement] {
    let testedSet = Set(tested)
    var byKey: [MutantKey: [ToolResult]] = [:]
    for result in results { byKey[result.key, default: []].append(result) }
    let someMutantRan = results.contains { $0.activated == true }

    var judgements: [MutantKey: Judgement] = [:]
    for key in listed {
      if let error = blamed[key] {
        judgements[key] = .unknown(.doesNotCompile, "the build failed at its code: \(error)")
      } else if !testedSet.contains(key) {
        judgements[key] = .unknown(
          .leftOutWithItsLine, "left out with its line, where the build failed at another mutant")
      } else {
        let found = byKey[key] ?? []
        if found.isEmpty {
          judgements[key] = .unknown(.noResult, "the tool listed it and gave no result for it")
        } else if found.count > 1 {
          judgements[key] = .unknown(.moreThanOneResult, "the tool gave \(found.count) results for it")
        } else {
          judgements[key] = Judge.judge(
            found[0], log: found[0].log.flatMap(log), baseline: baseline, someMutantRan: someMutantRan,
            timeoutSeconds: timeoutSeconds)
        }
      }
    }
    return judgements
  }

  /// Why two logs of the unchanged tests do not show the same run, or nil if they do.
  public static func difference(ownBaseline own: TestLog, toolBaseline tool: TestLog) -> String? {
    if tool.cases.isEmpty { return "the tool's baseline log names no test" }
    if tool.anyFailure { return "the tool's baseline log holds a failure" }
    if !tool.countsMatchCases { return "the tool's baseline log names other tests than its suites count" }
    if own.cases != tool.cases {
      let ownSet = Set(own.cases)
      let toolSet = Set(tool.cases)
      let example = ownSet.symmetricDifference(toolSet).sorted().first.map { " (for one: \($0.name))" } ?? ""
      return "the unchanged project ran \(own.cases.count) tests and the build with the switches in it ran "
        + "\(tool.cases.count), or with other outcomes\(example)"
    }
    return nil
  }

  /// Whether a line holds nothing a mutant could be made of. A text test:
  /// blank, or starting with `//`. A line inside a `/* */` comment is not seen.
  public static func isBlankOrComment(_ line: Substring) -> Bool {
    let trimmed = line.drop(while: { $0 == " " || $0 == "\t" })
    return trimmed.isEmpty || trimmed.hasPrefix("//")
  }

  /// Fills in the report's counts and files.
  ///
  /// - Parameters:
  ///   - changed: by file, the lines the change added or changed.
  ///   - kind: what kind of file each is.
  ///   - source: a file's text at the commit under test.
  public static func fill(
    _ report: inout MutantsReport, changed: [String: [Int]], kind: (String) -> FileKind,
    source: (String) -> String?, judgements: [MutantKey: Judgement]
  ) {
    var counts = MutantsReport.Counts()
    var files: [MutantsReport.File] = []
    var mutantsByFile: [String: [MutantKey]] = [:]
    for key in judgements.keys { mutantsByFile[key.path, default: []].append(key) }

    for path in Set(changed.keys).union(mutantsByFile.keys).sorted() {
      let fileKind = kind(path)
      let changedLines = Set(changed[path] ?? [])
      let mutants = (mutantsByFile[path] ?? []).sorted()
      switch fileKind {
      case .test: counts.lines.changedInTestFiles += changedLines.count
      case .other: counts.lines.changedInOtherSwiftFiles += changedLines.count
      case .source: counts.lines.changedInSourceFiles += changedLines.count
      }
      if fileKind != .source && mutants.isEmpty { continue }

      let text = source(path)?.split(separator: "\n", omittingEmptySubsequences: false) ?? []
      func lineText(_ number: Int) -> Substring { number >= 1 && number <= text.count ? text[number - 1] : "" }

      var lines: [MutantsReport.Line] = []
      let mutantLines = Set(mutants.map(\.line))
      for number in mutantLines.sorted() {
        let counted = fileKind == .source && changedLines.contains(number)
        let here = mutants.filter { $0.line == number }
        lines.append(
          MutantsReport.Line(
            line: number, text: lineText(number).trimmingCharacters(in: .whitespaces), countedAsChanged: counted,
            mutants: here.map { key in
              let judgement = judgements[key]!
              return MutantsReport.Mutant(
                column: key.column, mutationOperator: key.mutationOperator, before: key.before, after: key.after,
                verdict: judgement.verdict, reason: judgement.reason, detail: judgement.detail)
            }))
        if !counted { counts.mutants.onLinesNotCounted += here.count }
      }

      var without: [Int] = []
      if fileKind == .source {
        for number in changedLines.sorted() where !mutantLines.contains(number) {
          if isBlankOrComment(lineText(number)) {
            counts.lines.blankOrComment += 1
          } else {
            without.append(number)
          }
        }
        counts.lines.withMutants += changedLines.intersection(mutantLines).count
        counts.lines.withoutMutants += without.count
      }
      files.append(
        MutantsReport.File(
          path: path, kind: fileKind, changedLines: changedLines.count, lines: lines,
          linesWithoutMutants: ranges(without)))
    }

    for judgement in judgements.values {
      counts.mutants.total += 1
      switch judgement.verdict {
      case .killed: counts.mutants.killed += 1
      case .survived: counts.mutants.survived += 1
      case .notReached: counts.mutants.notReached += 1
      case .notDeterminable: counts.mutants.notDeterminable += 1
      }
    }
    report.counts = counts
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
