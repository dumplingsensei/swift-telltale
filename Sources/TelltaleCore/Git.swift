import Foundation

public struct Git {
  public let directory: URL
  public let executable: String

  /// Settings that keep the user's own git configuration from changing what
  /// is read or written here.
  private static let fixed = [
    "-c", "core.quotePath=false", "-c", "diff.noprefix=false", "-c", "diff.mnemonicPrefix=false",
    "-c", "user.name=telltale", "-c", "user.email=telltale@example.invalid", "-c", "advice.detachedHead=false",
  ]

  public init(directory: URL, executable: String = Shell.find("git") ?? "/usr/bin/git") {
    self.directory = directory
    self.executable = executable
  }

  public func raw(_ arguments: [String]) throws -> String {
    try Shell.capture(executable, Self.fixed + arguments, in: directory)
  }

  public func text(_ arguments: String...) throws -> String {
    try raw(arguments).trimmingCharacters(in: .whitespacesAndNewlines)
  }

  /// The full name of the commit a ref points to.
  public func commit(_ ref: String) throws -> String {
    try text("rev-parse", "--verify", "--quiet", "\(ref)^{commit}")
  }

  public func mergeBase(_ one: String, _ other: String) throws -> String {
    try text("merge-base", one, other)
  }

  public func topLevel() throws -> URL {
    URL(fileURLWithPath: try text("rev-parse", "--show-toplevel")).resolvingSymlinksInPath()
  }

  /// What `git status` lists: changed, staged and untracked files. Ignored files are not listed.
  public func uncommitted() throws -> [String] {
    try raw(["status", "--porcelain"]).lines.filter { !$0.isEmpty }
  }

  /// The lines each Swift file gained or had changed from one commit to
  /// another, asked for as SwiftMutator asks git for them.
  public func changedSwiftLines(from base: String, to head: String) throws -> [String: [Int]] {
    Diff.changedLines(
      inUnifiedDiff: try raw([
        "diff", "-U0", "-a", "--inter-hunk-context=0", "--diff-algorithm=myers", "--find-renames",
        "--ignore-submodules=all", "--no-ext-diff", "--no-textconv", "--no-color", "--src-prefix=a/",
        "--dst-prefix=b/", base, head, "--", "*.swift",
      ]))
  }

  /// A clone of this repository at one commit, in a folder of its own.
  public func clone(to destination: URL, at commit: String) throws -> Git {
    let parent = destination.deletingLastPathComponent()
    try FileManager.default.createDirectory(at: parent, withIntermediateDirectories: true)
    _ = try Shell.capture(
      executable, ["clone", "--quiet", "--no-hardlinks", directory.path, destination.path], in: parent)
    let clone = Git(directory: destination, executable: executable)
    _ = try clone.text("checkout", "--quiet", "--detach", commit)
    return clone
  }

  /// Puts two commits of this run's making into the clone, and checks out
  /// the second:
  ///
  /// - a base whose files are the checked-out commit's, less the lines in `offered`;
  /// - on top of it, a commit with exactly the tree of the checked-out commit.
  ///
  /// So the sources that get built are untouched, and "the lines changed
  /// since the base" are `offered` and nothing else. That is how the tool is
  /// told which lines to mutate, and how a line is left out, without a
  /// comment or any other edit to the code under test.
  ///
  /// `offered` has to come from `Offer.lines`, which makes sure git can show
  /// the lines in one way only. That is checked here.
  ///
  /// - Returns: the base, to give the tool as `--since`.
  public func offer(lines offered: [String: Set<Int>]) throws -> String {
    let head = try commit("HEAD")
    let headTree = try text("rev-parse", "\(head)^{tree}")
    for (path, numbers) in offered where !numbers.isEmpty {
      let file = directory.appendingPathComponent(path)
      try Offer.without(numbers, in: try Data(contentsOf: file)).write(to: file)
    }
    _ = try text("add", "--all")
    let baseTree = try text("write-tree")
    let base = try text("commit-tree", baseTree, "-p", head, "-m", "telltale: the base the lines are offered against")
    let top = try text("commit-tree", headTree, "-p", base, "-m", "telltale: the commit under test")
    _ = try text("checkout", "--quiet", "--force", "--detach", top)

    guard try uncommitted().isEmpty, try text("rev-parse", "HEAD^{tree}") == headTree else {
      throw CommandFailure(description: "the clone does not hold the commit under test after the lines were offered")
    }
    let shown = try changedSwiftLines(from: base, to: top).mapValues { Set($0) }
    guard shown == offered.filter({ !$0.value.isEmpty }) else {
      throw CommandFailure(description: "git does not show the offered lines, and only those, as changed")
    }
    return base
  }
}

/// Which lines of a file to offer the tool, so that git can show them as
/// changed in one way only.
///
/// The base that `Git.offer` makes is the file less the offered lines. If a
/// line that stays has the text of a line that goes, git may pair it with
/// either, and report another line as the changed one. So lines are offered
/// by their text: every line of the file whose text is that of a changed
/// line, unless that text is one that was left out. Then no line that stays
/// can be mistaken for one that goes.
///
/// The cost: a line that did not change is offered if it reads the same as
/// one that did, and a changed line is left out if it reads the same as one
/// that was left out. Mutants on the first are tested and not reported, and
/// mutants on the second are reported as not determinable.
public enum Offer {
  /// The file's lines, each with the line feed that ends it. The last has none if the file does not end in one.
  static func split(_ file: Data) -> [Data] {
    var lines: [Data] = []
    var start = file.startIndex
    for index in file.indices where file[index] == UInt8(ascii: "\n") {
      lines.append(Data(file[start...index]))
      start = file.index(after: index)
    }
    if start < file.endIndex { lines.append(Data(file[start...])) }
    return lines
  }

  /// - Parameters:
  ///   - changed: the lines the change added or changed.
  ///   - leftOut: lines of `changed` that are not to be offered.
  public static func lines(in file: Data, changed: Set<Int>, leftOut: Set<Int>) -> Set<Int> {
    let texts = split(file)
    func text(_ number: Int) -> Data? { number >= 1 && number <= texts.count ? texts[number - 1] : nil }
    let leftOutTexts = Set(leftOut.compactMap(text))
    let offeredTexts = Set(changed.compactMap(text)).subtracting(leftOutTexts)
    return Set(texts.indices.filter { offeredTexts.contains(texts[$0]) }.map { $0 + 1 })
  }

  /// The file less the lines numbered.
  static func without(_ numbers: Set<Int>, in file: Data) -> Data {
    var result = Data()
    for (index, line) in split(file).enumerated() where !numbers.contains(index + 1) { result.append(line) }
    return result
  }
}

public enum Diff {
  /// The lines each file gained or had changed, by the file's path after
  /// the change, read from `git diff -U0` with the prefixes `a/` and `b/`.
  /// A file that was deleted has no entry.
  public static func changedLines(inUnifiedDiff text: String) -> [String: [Int]] {
    let hunk = #/^@@ -\d+(?:,(\d+))? \+(\d+)(?:,(\d+))? @@/#
    var result: [String: [Int]] = [:]
    var file: String?
    var contentLinesLeft = 0  // lines of the current hunk still to come; they may look like headers

    // Cut at line feeds only: a line of a file with CRLF endings keeps its carriage return here.
    for bytes in text.utf8.split(separator: UInt8(ascii: "\n"), omittingEmptySubsequences: false) {
      let line = String(decoding: bytes, as: UTF8.self)
      if contentLinesLeft > 0 {
        if line.hasPrefix("+") || line.hasPrefix("-") { contentLinesLeft -= 1 }
        continue
      }
      if line.hasPrefix("+++ ") {
        var path = String(line.dropFirst(4))
        if path.hasSuffix("\t") { path.removeLast() }  // git ends a path that holds a space with a tab
        file = path.hasPrefix("b/") ? String(path.dropFirst(2)) : nil
      } else if let match = line.prefixMatch(of: hunk) {
        let removed = match.1.flatMap { Int($0) } ?? 1
        let start = Int(match.2) ?? 0
        let added = match.3.flatMap { Int($0) } ?? 1
        contentLinesLeft = removed + added
        if let file, added > 0 {
          result[file, default: []].append(contentsOf: start..<(start + added))
        }
      }
    }
    return result
  }
}

/// What kind of code a file of a package is, from `swift package describe`.
public enum FileKind: String, Codable, Sendable {
  case source, test, other
}

public struct PackageLayout: Sendable {
  struct Description: Decodable {
    struct Target: Decodable {
      let name: String
      let type: String
      let path: String
      let sources: [String]?
    }
    let targets: [Target]
  }

  private let kinds: [String: FileKind]

  public init(describeJSON: Data) throws {
    let description = try JSONDecoder().decode(Description.self, from: describeJSON)
    var kinds: [String: FileKind] = [:]
    for target in description.targets {
      let kind: FileKind
      switch target.type {
      case "test": kind = .test
      case "library", "executable", "macro": kind = .source
      default: kind = .other
      }
      for source in target.sources ?? [] {
        kinds["\(target.path)/\(source)"] = kind
      }
    }
    self.kinds = kinds
  }

  /// A file that belongs to no target, such as `Package.swift`, is `other`.
  public func kind(of path: String) -> FileKind {
    kinds[path] ?? .other
  }
}
