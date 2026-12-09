import Foundation

/// What both checks do before they build anything: make sure the project is
/// one they can work on, and find the commit and the change.
public struct RunSetup {
  public let project: URL
  public let git: Git
  /// The commit under test.
  public let head: String
  /// Where the change is measured from.
  public let mergeBase: String
  /// The folder for clones, builds and logs. It exists and is empty.
  public let work: URL
  public let scrubber: Scrubber
  /// The user's test arguments, with `--verbose` unless they set a verbosity, and `-j`.
  public let testArguments: [String]

  /// - Parameters:
  ///   - reserved: names at the project's root that this run writes in its clones, and that the project
  ///     therefore must not track.
  public init(
    project: URL, base: String, work: URL, testArguments: [String], jobs: Int, reserved: [String]
  ) throws {
    let files = FileManager.default
    let project = project.resolvingSymlinksInPath()
    let git = Git(directory: project)

    guard try git.topLevel().path == project.path else {
      throw UsageError("\(project.path) is not the root of a git repository. A project in a subfolder is not supported.")
    }
    let uncommitted = try git.uncommitted()
    guard uncommitted.isEmpty else {
      throw UsageError(
        "The project has uncommitted or untracked files, and the result is for a commit. Commit or remove them first:\n"
          + uncommitted.prefix(10).joined(separator: "\n"))
    }
    if let refused = MutantsOptions.refusedArgument(in: testArguments) {
      if refused.hasPrefix("@") {
        throw UsageError(
          "\(refused) is not supported as a test argument: swift test reads more arguments from a file named so, after "
            + "this has looked at them. If it is the value of an option, write the two as one: --option=\(refused)")
      }
      throw UsageError(
        "\(refused) is not supported as a test argument: the build has to be in the folder this run makes, "
          + "it has to be built here, the output has to name each test, and the checks set how the tests are run.")
    }
    if files.fileExists(atPath: work.path), !(try files.contentsOfDirectory(atPath: work.path)).isEmpty {
      throw UsageError("The work folder \(work.path) is not empty.")
    }
    let head = try git.commit("HEAD")
    guard try git.replacements().isEmpty else {
      throw UsageError(
        "The repository replaces commits with others (git replace). A clone does not carry that, so it would "
          + "not build what this repository shows. That is not supported.")
    }
    // By any spelling the file system would take for it: `.BUILD` is `.build` where case does not count.
    for name in reserved where try git.holdsAtRoot(name, at: head) {
      throw UsageError(
        "The project tracks \(name), which the tool or the build writes in every clone. That is not supported.")
    }
    try files.createDirectory(at: work, withIntermediateDirectories: true)

    self.project = project
    self.git = git
    self.head = head
    self.mergeBase = try git.mergeBase(try git.commit(base), head)
    self.work = work.resolvingSymlinksInPath()
    self.scrubber = Scrubber(work: self.work, project: project)
    // Without a verbosity, a quiet run's output names no test.
    // A `-v` behind `-Xswiftc` is the compiler's and not `swift test`'s.
    let verbose = MutantsOptions.own(testArguments).contains(where: MutantsOptions.verbosity.contains) ? [] : ["--verbose"]
    self.testArguments = testArguments + verbose + ["-j", String(jobs)]
  }

  /// Whether a build folder holds a compiled Swift module, which it does only if a build wrote to it.
  static func holdsBuildProducts(_ build: URL) -> Bool {
    guard let walker = FileManager.default.enumerator(at: build, includingPropertiesForKeys: nil) else { return false }
    for case let file as URL in walker where file.pathExtension == "swiftmodule" { return true }
    return false
  }
}
