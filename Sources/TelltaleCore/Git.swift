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
    // No hook runs in a repository this makes or reads, whatever the user's settings or templates install.
    "-c", "core.hooksPath=/dev/null",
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

  /// The names at the root of a commit's tree: files, folders, links.
  public func rootNames(at commit: String) throws -> [String] {
    try raw(["ls-tree", "--name-only", "-z", commit]).split(separator: "\0", omittingEmptySubsequences: true).map(String.init)
  }

  /// Whether a commit holds, at its root, a name that the file system may
  /// take for `name`: the same but for the case of its letters.
  public func holdsAtRoot(_ name: String, at commit: String) throws -> Bool {
    try rootNames(at: commit).contains { $0.lowercased() == name.lowercased() }
  }

  /// Given before git's own command, these have a path read as the path it is: not as a pattern, and with
  /// its characters as they were given, which git may otherwise compose on macOS.
  private static let literal = ["--literal-pathspecs", "-c", "core.precomposeUnicode=false"]

  /// What a commit's tree has at a path, of any type, or nil if it has nothing there. The name git gives with
  /// it has to be the path, byte for byte: to Swift two texts of other bytes can be equal.
  private func listed(_ path: String, at commit: String) throws -> (mode: String, type: String, object: String)? {
    // "<mode> <type> <object>\t<path>\0"
    for entry in try raw(Self.literal + ["ls-tree", "-z", commit, "--", path]).utf8.split(separator: 0) {
      let fields = entry.prefix { $0 != UInt8(ascii: "\t") }
      guard entry.dropFirst(fields.count + 1).elementsEqual(path.utf8) else { continue }
      let parts = fields.split(separator: UInt8(ascii: " ")).map { String(decoding: $0, as: UTF8.self) }
      return parts.count == 3 ? (parts[0], parts[1], parts[2]) : nil
    }
    return nil
  }

  /// Whether a path is a file the commit holds.
  public func tracks(_ path: String, at commit: String) throws -> Bool {
    try listed(path, at: commit) != nil
  }

  /// A file as a commit holds it: its mode, and its bytes with no filter
  /// applied. Nil if the path is not an ordinary file there: a symbolic
  /// link, a submodule, a folder, or nothing.
  public func file(_ path: String, at commit: String) throws -> (mode: String, object: String, bytes: Data)? {
    guard let entry = try listed(path, at: commit), entry.type == "blob", entry.mode == "100644" || entry.mode == "100755"
    else { return nil }
    return (
      entry.mode, entry.object, try Shell.captureData(executable, Self.fixed + ["cat-file", "blob", entry.object], in: directory)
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
  /// changed, `D` deleted, and so on. A rename is a deletion and an
  /// addition, and a submodule that moved is listed whatever its settings say.
  public func changedPaths(from base: String, to head: String) throws -> [(status: String, path: String)] {
    let fields = try raw(["diff", "--no-renames", "--ignore-submodules=none", "--name-status", "-z", base, head, "--"])
      .split(separator: "\0", omittingEmptySubsequences: true).map(String.init)
    return stride(from: 0, to: fields.count - 1, by: 2).map { (fields[$0], fields[$0 + 1]) }
  }

  /// Whether each of some files is one that a change altered in blank and comment lines alone. For both
  /// checks, a change is of comments alone if this holds of every file they would look at.
  ///
  /// It holds of a file that was changed, and not added, removed or renamed; that is Swift; that the
  /// package has as code to build and as nothing else (`PackageLayout.isCodeAlone`); that is an ordinary
  /// file of one mode in both commits; and whose two versions differ in such lines alone, by their bytes
  /// as the commits hold them (`CommentsAlone`). No setting of git's can hide a line from that. Of no file
  /// at all it does not hold: that is another case, and each check has its own answer to it.
  func changedCommentsAlone(in paths: [String], from base: String, to head: String, layout: PackageLayout) throws -> Bool {
    guard !paths.isEmpty else { return false }
    let changedInPlace = Set(try changedPaths(from: base, to: head).filter { $0.status == "M" }.map(\.path))
    return try paths.allSatisfy { path in
      guard changedInPlace.contains(path), path.hasSuffix(".swift"), layout.isCodeAlone(path),
        let before = try file(path, at: base), let after = try file(path, at: head), before.mode == after.mode
      else { return false }
      return CommentsAlone.holds(before: Array(before.bytes), after: Array(after.bytes))
    }
  }

  /// What a commit holds at a path: a file, a symbolic link or a submodule,
  /// with its mode and object. Nil for a folder or for nothing.
  public func entry(_ path: String, at commit: String) throws -> (mode: String, type: String, object: String)? {
    guard let entry = try listed(path, at: commit), entry.type != "tree" else { return nil }
    return entry
  }

  /// A commit on top of `head` whose tree is `head`'s, but for `paths`,
  /// which are as `base` has them: a path `base` does not hold is not there.
  ///
  /// It is made from git's objects. Nothing in the folder is read or
  /// written, so no path can lead anywhere but into the tree.
  public func commit(of head: String, withPaths paths: [String], asAt base: String) throws -> String {
    let gitFolder = URL(fileURLWithPath: try text("rev-parse", "--absolute-git-dir"))
    let index = gitFolder.appendingPathComponent("telltale-undo-index")
    defer { try? FileManager.default.removeItem(at: index) }
    let withIndex = ["GIT_INDEX_FILE": index.path]

    _ = try raw(["read-tree", head], environment: withIndex)
    // Every path goes first, so that a file may take the place of a folder, or the other way round.
    for path in paths {
      _ = try raw(Self.literal + ["update-index", "--force-remove", "--", path], environment: withIndex)
    }
    for path in paths {
      guard let entry = try entry(path, at: base) else { continue }
      _ = try raw(
        Self.literal + ["update-index", "--add", "--replace", "--cacheinfo", "\(entry.mode),\(entry.object),\(path)"],
        environment: withIndex)
    }
    let tree = try raw(["write-tree"], environment: withIndex).trimmingCharacters(in: .whitespacesAndNewlines)
    return try text("commit-tree", tree, "-p", head, "-m", "telltale: the commit without its change")
  }

  /// The paths at which two commits differ.
  public func pathsDiffering(from one: String, to other: String) throws -> [String] {
    try changedPaths(from: one, to: other).map(\.path).sorted()
  }

  /// A clone of this repository with nothing checked out.
  public func cloneWithoutCheckout(to destination: URL) throws -> Git {
    let parent = destination.deletingLastPathComponent()
    try FileManager.default.createDirectory(at: parent, withIntermediateDirectories: true)
    _ = try Shell.capture(
      executable, Self.fixed + ["clone", "--quiet", "--no-hardlinks", "--no-checkout", directory.path, destination.path],
      in: parent)
    return Git(directory: destination, executable: executable)
  }

  /// Checks a commit out into a folder where nothing is checked out yet, so
  /// that every file is written as that commit's own settings say.
  public func checkOut(_ commit: String) throws {
    _ = try text("checkout", "--quiet", "--detach", commit)
  }

  /// A clone of this repository at one commit, in a folder of its own.
  public func clone(to destination: URL, at commit: String) throws -> Git {
    let parent = destination.deletingLastPathComponent()
    try FileManager.default.createDirectory(at: parent, withIntermediateDirectories: true)
    _ = try Shell.capture(
      executable, Self.fixed + ["clone", "--quiet", "--no-hardlinks", directory.path, destination.path], in: parent)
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
      _ = try raw(Self.literal + ["update-index", "--cacheinfo", "\(file.mode),\(blob),\(path)"], environment: withIndex)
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
  /// such a file out would be leaving its lines out of the count. It throws
  /// too for a diff whose hunks do not hold as many lines as they say.
  ///
  /// What a line is, and where a name starts and ends, is told by bytes, as
  /// git writes them. By characters a line whose text starts with one that
  /// joins the one before it, as an accent does, would not start with `+`.
  public static func changedSwiftLines(inUnifiedDiff text: String) throws -> [String: [Int]] {
    let hunk = #/^@@ -\d+(?:,(\d+))? \+(\d+)(?:,(\d+))? @@/#
    let otherCount = Unreadable(description: "git's diff has a hunk that does not hold as many lines as it says")
    var result: [String: [Int]] = [:]
    var file: String?
    // Lines of the current hunk still to come, on each side. They may look like headers.
    var oldLeft = 0
    var newLeft = 0
    var newLine = 0

    // Cut at line feeds only: a line of a file with CRLF endings keeps its carriage return here.
    var lines = Array(text.utf8).split(separator: UInt8(ascii: "\n"), omittingEmptySubsequences: false)
    if lines.last?.isEmpty == true { lines.removeLast() }  // what is behind the last line feed is no line
    for line in lines {
      if oldLeft > 0 || newLeft > 0 {
        // Only a line that starts with `+` was added. A hunk with context lines, which
        // `-U0` does not ask for, is still read line by line. An empty one can have lost its space.
        switch line.first {
        case UInt8(ascii: "+"):
          if let file { result[file, default: []].append(newLine) }
          newLine += 1
          newLeft -= 1
        case UInt8(ascii: "-"):
          oldLeft -= 1
        case UInt8(ascii: " "), nil:
          newLine += 1
          newLeft -= 1
          oldLeft -= 1
        case UInt8(ascii: "\\"): break  // the line before it has no line feed at its end
        default: throw otherCount
        }
        guard oldLeft >= 0, newLeft >= 0 else { throw otherCount }
        continue
      }
      if line.starts(with: "+++ ".utf8) {
        var path = line.dropFirst(4)
        if path.last == UInt8(ascii: "\t") { path.removeLast() }  // git ends a path that holds a space with a tab
        guard path.first != UInt8(ascii: "\"") else {
          throw Unreadable(
            description: "a changed file has a name git writes in quotes, which is not supported: \(String(decoding: path, as: UTF8.self))")
        }
        let isSwift = path.starts(with: "b/".utf8) && path.suffix(6).elementsEqual(".swift".utf8)
        file = isSwift ? String(decoding: path.dropFirst(2), as: UTF8.self) : nil
      } else if line.starts(with: "@@".utf8) {
        guard let match = String(decoding: line, as: UTF8.self).prefixMatch(of: hunk) else {
          throw Unreadable(description: "git's diff has a hunk whose first line is not one this can read")
        }
        oldLeft = match.1.flatMap { Int($0) } ?? 1
        newLine = Int(match.2) ?? 0
        newLeft = match.3.flatMap { Int($0) } ?? 1
      } else if let first = line.first, "+- ".utf8.contains(first), !line.starts(with: "--- ".utf8) {
        throw otherCount  // a line of a hunk, and that hunk has all it said it holds
      }
    }
    guard oldLeft == 0, newLeft == 0 else { throw otherCount }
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
      struct Resource: Decodable {
        let path: String
      }
      let name: String
      let c99name: String?
      let type: String
      let path: String
      let sources: [String]?
      let resources: [Resource]?
      let target_dependencies: [String]?
    }
    let path: String?
    let targets: [Target]
  }

  public struct Target: Sendable, Equatable {
    public let name: String
    /// The name of the target's module, which is what a test's name carries.
    public let module: String
    public let isTest: Bool
    public let path: String
  }

  /// Whose a file is, as far as a tool that undoes a change needs to know.
  public enum Ownership: Sendable, Equatable {
    /// A test target's: a source, a resource, or a file in its folder.
    case tests(Target)
    /// Another target's.
    case notTests
    /// No target's: a file that is no target's source or resource and in no target's folder. What it
    /// is for is not known. It can be documentation, or a fixture a test reads.
    case noTarget
    /// Not to be told. A target at the package's root has no folder of its own, and the package's
    /// description names its sources and resources as they are now. A header of such a target is not
    /// among them, and a file the change removed is not either.
    case unclear
  }

  /// Whether a path is in a folder. A name that starts with a character that joins the one before it, as an accent
  /// does, joins the slash, so that by characters the path does not start with the folder and a slash. So both are cut
  /// at the slash as a byte, and the names are compared as text, in which two spellings of one letter are the same.
  static func isInside(_ path: String, _ folder: String) -> Bool { rest(of: path, in: folder) != nil }

  /// What follows a folder and a slash in the path of something in it. Nil if the path is not in the folder.
  static func rest(of path: String, in folder: String) -> String? {
    let slash = UInt8(ascii: "/")
    let names = path.utf8.split(separator: slash, omittingEmptySubsequences: false).map { String(decoding: $0, as: UTF8.self) }
    let outer = folder.utf8.split(separator: slash, omittingEmptySubsequences: false).map { String(decoding: $0, as: UTF8.self) }
    guard names.count > outer.count, names.starts(with: outer) else { return nil }
    return names.dropFirst(outer.count).joined(separator: "/")
  }

  private let kinds: [String: FileKind]
  private let owners: [String: Int]
  /// Folders named as resources, with the target that names them.
  private let resourceFolders: [(path: String, target: Int)]
  /// The sources of targets that are no test targets, less those a test target names too.
  private let codeSources: Set<String>
  /// Whether the description names a resource and not where the package is, so that which file of the
  /// package the resource is cannot be told.
  private let hasUnplacedResource: Bool
  /// For each target, the targets of the package it depends on, by name.
  private let dependencies: [String: [String]]
  public let targets: [Target]

  public init(describeJSON: Data) throws {
    let description = try JSONDecoder().decode(Description.self, from: describeJSON)
    let root = description.path.map { URL(fileURLWithPath: $0).resolvingSymlinksInPath().path }
    var kinds: [String: FileKind] = [:]
    var owners: [String: Int] = [:]
    var resourceFolders: [(path: String, target: Int)] = []
    var (codeSources, testSources) = (Set<String>(), Set<String>())
    for (index, target) in description.targets.enumerated() {
      let kind: FileKind
      switch target.type {
      case "test": kind = .test
      case "library", "executable", "macro": kind = .source
      default: kind = .other
      }
      for source in target.sources ?? [] {
        // A target at the package's root has the path ".", and git names its files without it.
        let path = target.path == "." ? source : "\(target.path)/\(source)"
        kinds[path] = kind
        owners[path] = index
        if kind == .test { testSources.insert(path) } else { codeSources.insert(path) }
      }
      // A resource is given by its place on this machine. It is a file, or a folder with all that is in it.
      for resource in target.resources ?? [] {
        let full = URL(fileURLWithPath: resource.path).resolvingSymlinksInPath().path
        guard let root, let path = Self.rest(of: full, in: root) else { continue }
        owners[path] = index
        resourceFolders.append((path, index))
      }
    }
    self.kinds = kinds
    self.owners = owners
    self.resourceFolders = resourceFolders
    self.codeSources = codeSources.subtracting(testSources)
    hasUnplacedResource = root == nil && description.targets.contains { $0.resources?.isEmpty == false }
    dependencies = Dictionary(description.targets.map { ($0.name, $0.target_dependencies ?? []) }, uniquingKeysWith: { one, _ in one })
    targets = description.targets.map {
      Target(name: $0.name, module: $0.c99name ?? $0.name, isTest: $0.type == "test", path: $0.path)
    }
  }

  /// A file that belongs to no target, such as `Package.swift`, is `other`.
  public func kind(of path: String) -> FileKind {
    kinds[path] ?? .other
  }

  /// Whether the package has a file as code to build and as nothing else: the description names it among
  /// the sources of a target that is no test target, and neither among a test target's nor as a resource
  /// of any target, by itself or in a folder. A file can be named as both a source and a resource, and
  /// what reads a resource sees its comments.
  func isCodeAlone(_ path: String) -> Bool {
    codeSources.contains(path) && !hasUnplacedResource
      && !resourceFolders.contains { path == $0.path || Self.isInside(path, $0.path) }
  }

  /// Whose a path is. A target's source or resource is that target's. Any
  /// other path belongs to the target whose folder it is in, the innermost
  /// if folders nest, so a fixture beside the tests is the tests'.
  ///
  /// A file that is in no target's folder is no target's, unless a target is at the package's root.
  /// Every file is in the folder of a target there. With a target at the root that is no test target,
  /// the file is taken for that target's, as a header of it is. With a test target at the root it is
  /// no target's, and kept either way, unless the change removed it: then it could have been that
  /// target's test file, and whose it was is not to be told. With both at the root it is not to be told.
  ///
  /// - Parameter removed: whether the change removed the file, so that the package's description, which
  ///   is of the package with the change, cannot have it.
  public func ownership(of path: String, removed: Bool = false) -> Ownership {
    func of(_ index: Int) -> Ownership { targets[index].isTest ? .tests(targets[index]) : .notTests }
    if let index = owners[path] { return of(index) }
    if let resource = resourceFolders.first(where: { Self.isInside(path, $0.path) }) { return of(resource.target) }
    let inside = targets.indices.filter { targets[$0].path != "." && Self.isInside(path, targets[$0].path) }
    if let owner = inside.max(by: { targets[$0].path.count < targets[$1].path.count }) { return of(owner) }
    let testsAtRoot = targets.contains { $0.isTest && $0.path == "." }
    if targets.contains(where: { !$0.isTest && $0.path == "." }) { return testsAtRoot ? .unclear : .notTests }
    return testsAtRoot && removed ? .unclear : .noTarget
  }

  /// The target a path belongs to, or nil if that cannot be told: it is a source of that target, or
  /// it is in the folder of that target and of no other. Two targets can share a folder and each name
  /// its sources, and a file there that neither names is not known to be either's.
  public func target(of path: String) -> Target? {
    if let index = owners[path] { return targets[index] }
    let inside = targets.filter { $0.path != "." && Self.isInside(path, $0.path) }
    return inside.count == 1 ? inside[0] : nil
  }

  /// A target and every target of the package it depends on, directly or through another, with the
  /// source files of each. A class of one target can inherit from a class of another it depends on.
  public func withDependencies(_ target: Target) -> [(target: String, sources: [String])] {
    var (names, queue) = ([target.name], [target.name])
    while let name = queue.popLast() {
      for next in dependencies[name] ?? [] where !names.contains(next) {
        names.append(next)
        queue.append(next)
      }
    }
    return names.sorted().map { name in
      (name, kinds.keys.filter { path in owners[path].map { targets[$0].name == name } ?? false }.sorted())
    }
  }

  /// The test target a path is known to belong to.
  public func testTarget(of path: String) -> Target? {
    if case .tests(let target) = ownership(of: path) { return target }
    return nil
  }
}
