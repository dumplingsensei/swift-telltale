import Foundation

public struct Git {
  public let directory: URL
  public let executable: String

  /// Settings that keep the user's own git configuration from changing what
  /// is read or written here.
  private static let fixed = [
    "-c", "core.quotePath=false", "-c", "diff.noprefix=false", "-c", "diff.mnemonicPrefix=false",
    "-c", "user.name=telltale", "-c", "user.email=telltale@example.invalid", "-c", "advice.detachedHead=false",
    "-c", "core.useReplaceRefs=true",
  ]

  public init(directory: URL, executable: String = Shell.find("git") ?? "/usr/bin/git") {
    self.directory = directory
    self.executable = executable
  }

  public func raw(_ arguments: [String], environment: [String: String] = [:]) throws -> String {
    try Shell.capture(executable, Self.fixed + arguments, in: directory, environment: environment)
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

  /// What `git status` lists: changed, staged and untracked files. Ignored
  /// files are not listed. The repository's index is not refreshed on disk,
  /// which plain `git status` does.
  public func uncommitted() throws -> [String] {
    try raw(["--no-optional-locks", "status", "--porcelain"]).lines.filter { !$0.isEmpty }
  }

  /// The commits this repository replaces with others (`git replace`).
  public func replacements() throws -> [String] {
    try raw(["replace", "--list"]).lines.filter { !$0.isEmpty }
  }

  /// Makes every git command in this repository follow replacements,
  /// whatever the user's own configuration says. The tool's git calls are
  /// made here too.
  public func followReplacements() throws {
    _ = try text("config", "core.useReplaceRefs", "true")
  }

  /// Whether a path is a file the commit holds.
  public func tracks(_ path: String, at commit: String) throws -> Bool {
    !(try text("ls-tree", commit, "--", path)).isEmpty
  }

  /// A file as a commit holds it: its mode, and its bytes with no filter
  /// applied. Nil if the path is not an ordinary file there: a symbolic
  /// link, a submodule, a folder, or nothing.
  public func file(_ path: String, at commit: String) throws -> (mode: String, object: String, bytes: Data)? {
    // "<mode> <type> <object>\t<path>"
    let entry = try text("ls-tree", commit, "--", path)
    let fields = entry.prefix { $0 != "\t" }.split(separator: " ")
    guard fields.count == 3, fields[1] == "blob", fields[0] == "100644" || fields[0] == "100755" else { return nil }
    return (
      String(fields[0]), String(fields[2]),
      try Shell.captureData(executable, Self.fixed + ["cat-file", "blob", String(fields[2])], in: directory)
    )
  }

  /// The options SwiftMutator gives `git diff` for changed lines, and prefixes that no setting can change.
  private static let diffOptions = [
    "diff", "-U0", "-a", "--inter-hunk-context=0", "--diff-algorithm=myers", "--find-renames",
    "--ignore-submodules=all", "--no-ext-diff", "--no-textconv", "--no-color", "--src-prefix=a/", "--dst-prefix=b/",
  ]

  /// The lines each Swift file gained or had changed from one commit to
  /// another. The whole change is asked for, so that a file renamed to a
  /// `.swift` name with its text unchanged is a rename and not new lines.
  public func changedSwiftLines(from base: String, to head: String) throws -> [String: [Int]] {
    try Diff.changedSwiftLines(inUnifiedDiff: try raw(Self.diffOptions + [base, head, "--"]))
  }

  /// The lines of Swift files in the working tree that a commit does not
  /// hold, which is the comparison SwiftMutator makes for `--since`.
  public func changedSwiftLines(since base: String) throws -> [String: [Int]] {
    try Diff.changedSwiftLines(inUnifiedDiff: try raw(Self.diffOptions + [base, "--"]))
  }

  /// Every path that differs between two commits, with how: `A` added, `M`
  /// changed, `D` deleted, and so on. A rename is a deletion and an addition.
  public func changedPaths(from base: String, to head: String) throws -> [(status: String, path: String)] {
    let fields = try raw(["diff", "--no-renames", "--name-status", "-z", base, head, "--"])
      .split(separator: "\0", omittingEmptySubsequences: true).map(String.init)
    return stride(from: 0, to: fields.count - 1, by: 2).map { (fields[$0], fields[$0 + 1]) }
  }

  /// Puts paths of the working tree back to what they were at a commit:
  /// one that the commit does not hold is removed, any other is checked out
  /// from it.
  public func putBack(_ changes: [(status: String, path: String)], to base: String) throws {
    for change in changes {
      if change.status == "A" {
        try FileManager.default.removeItem(at: directory.appendingPathComponent(change.path))
      } else {
        _ = try raw(["checkout", "--quiet", base, "--", change.path])
      }
    }
  }

  /// The paths at which the working tree and the index differ from a commit.
  public func pathsDiffering(from commit: String) throws -> [String] {
    try raw(["diff", "--no-renames", "--name-only", "-z", commit, "--"])
      .split(separator: "\0", omittingEmptySubsequences: true).map(String.init).sorted()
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

  /// Tells the tool which lines to mutate, by making them "the lines changed
  /// since" a commit made for the purpose.
  ///
  /// That base holds the checked-out commit's files less the lines in
  /// `offered`, and has the commit's own parents. The commit is then given
  /// the base as its parent with `git replace --graft`. The commit keeps its
  /// name, its tree and its date, the working tree and the index are not
  /// written to, and no file is read or written through the file system: the
  /// base is put together from git's objects. What differs from the real
  /// history is that the commit has one more ancestor, so anything that
  /// counts ancestors, as `git describe` does past a tag, is one higher.
  ///
  /// `offered` has to come from `Offer.lines`, which makes sure git can show
  /// the lines in one way only. That is checked here, with the comparison
  /// the tool makes.
  ///
  /// - Returns: the base, to give the tool as `--since`.
  public func offer(lines offered: [String: Set<Int>]) throws -> String {
    let head = try commit("HEAD")
    let parents = try text("rev-list", "--parents", "-n", "1", head).split(separator: " ").dropFirst()
    let gitFolder = URL(fileURLWithPath: try text("rev-parse", "--absolute-git-dir"))
    let index = gitFolder.appendingPathComponent("telltale-offer-index")
    let scratch = gitFolder.appendingPathComponent("telltale-offer-blob")
    defer {
      try? FileManager.default.removeItem(at: index)
      try? FileManager.default.removeItem(at: scratch)
    }
    let withIndex = ["GIT_INDEX_FILE": index.path]

    _ = try raw(["read-tree", head], environment: withIndex)
    for (path, numbers) in offered where !numbers.isEmpty {
      guard let file = try file(path, at: head) else {
        throw CommandFailure(description: "\(path) is not an ordinary file in the commit, so its lines cannot be offered")
      }
      // Git has to store the file in the folder as the commit stores it. Where it would not, as for a file
      // kept with CRLF that an attribute says to convert, git compares another text than the commit's, and
      // which one it compares depends on whether it reads the file again. So that is settled here.
      guard try text("hash-object", "--", path) == file.object else {
        throw CommandFailure(
          description: "git would store \(path) otherwise than the commit does (a line-ending or filter setting), "
            + "so its lines cannot be offered")
      }
      try Offer.without(numbers, in: file.bytes).write(to: scratch)
      let blob = try text("hash-object", "-w", "--no-filters", scratch.path)
      _ = try raw(["update-index", "--cacheinfo", "\(file.mode),\(blob),\(path)"], environment: withIndex)
    }
    let baseTree = try raw(["write-tree"], environment: withIndex).trimmingCharacters(in: .whitespacesAndNewlines)
    let base = try raw(
      ["commit-tree", baseTree] + parents.flatMap { ["-p", String($0)] }
        + ["-m", "telltale: the base the lines are offered against"]
    ).trimmingCharacters(in: .whitespacesAndNewlines)
    _ = try text("replace", "--graft", head, base)

    guard try commit("HEAD") == head, try mergeBase(base, head) == base else {
      throw CommandFailure(description: "the clone's history is not the commit on top of the base that was made")
    }
    guard try changedSwiftLines(since: base).mapValues({ Set($0) }) == offered.filter({ !$0.value.isEmpty }) else {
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
  public struct Unreadable: Error, CustomStringConvertible {
    public let description: String
  }

  /// The lines each Swift file gained or had changed, by the file's path
  /// after the change, read from `git diff -U0` with the prefixes `a/` and
  /// `b/`. A file that was deleted has no entry, and neither has a file
  /// whose name does not end in `.swift`.
  ///
  /// It throws for a file name git writes in quotes, which it does for a
  /// name with a quote, a backslash or a control character in it. Leaving
  /// such a file out would be leaving its lines out of the count.
  public static func changedSwiftLines(inUnifiedDiff text: String) throws -> [String: [Int]] {
    let hunk = #/^@@ -\d+(?:,(\d+))? \+(\d+)(?:,(\d+))? @@/#
    var result: [String: [Int]] = [:]
    var file: String?
    // Lines of the current hunk still to come, on each side. They may look like headers.
    var oldLeft = 0
    var newLeft = 0
    var newLine = 0

    // Cut at line feeds only: a line of a file with CRLF endings keeps its carriage return here.
    for bytes in text.utf8.split(separator: UInt8(ascii: "\n"), omittingEmptySubsequences: false) {
      let line = String(decoding: bytes, as: UTF8.self)
      if oldLeft > 0 || newLeft > 0 {
        // Only a line that starts with `+` was added. A hunk with context lines, which
        // `-U0` does not ask for, is still read line by line.
        if line.hasPrefix("+") {
          if let file { result[file, default: []].append(newLine) }
          newLine += 1
          newLeft -= 1
        } else if line.hasPrefix("-") {
          oldLeft -= 1
        } else if line.hasPrefix(" ") {
          newLine += 1
          newLeft -= 1
          oldLeft -= 1
        }
        continue
      }
      if line.hasPrefix("+++ ") {
        var path = String(line.dropFirst(4))
        if path.hasSuffix("\t") { path.removeLast() }  // git ends a path that holds a space with a tab
        guard !path.hasPrefix("\"") else {
          throw Unreadable(description: "a changed file has a name git writes in quotes, which is not supported: \(path)")
        }
        file = path.hasPrefix("b/") && path.hasSuffix(".swift") ? String(path.dropFirst(2)) : nil
      } else if let match = line.prefixMatch(of: hunk) {
        oldLeft = match.1.flatMap { Int($0) } ?? 1
        newLine = Int(match.2) ?? 0
        newLeft = match.3.flatMap { Int($0) } ?? 1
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
  /// The test targets: name and folder.
  public let testTargets: [(name: String, path: String)]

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
        // A target at the package's root has the path ".", and git names its files without it.
        kinds[target.path == "." ? source : "\(target.path)/\(source)"] = kind
      }
    }
    self.kinds = kinds
    testTargets = description.targets.filter { $0.type == "test" }.map { ($0.name, $0.path) }
  }

  /// The test target a path belongs to: one whose folder it is in, whether or
  /// not it is one of the target's sources. A fixture beside the tests is the tests'.
  public func testTarget(of path: String) -> String? {
    testTargets.first { $0.path == "." || path.hasPrefix($0.path + "/") }?.name
  }

  /// A file that belongs to no target, such as `Package.swift`, is `other`.
  public func kind(of path: String) -> FileKind {
    kinds[path] ?? .other
  }
}
