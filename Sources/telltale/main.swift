import Foundation
import TelltaleCore

// The time a check may take counts from here, the start of the process.
let started = ContinuousClock.now

let usage = """
  telltale mutants --base <ref> --tool <path> [options] [-- <swift test arguments>]

    Makes a small change on each line that HEAD added or changed since its
    merge base with <ref>, and reports which changes no test noticed.

  telltale fail-before --base <ref> [options] [-- <swift test arguments>]

    Undoes what HEAD changed since its merge base with <ref>, but for its
    tests, and reports which tests then fail. The tests are run with
    --parallel --num-workers 1 --xunit-output, and which of them failed is
    read from the report files that writes, not from what is printed.

    --base <ref>          The branch or commit the change is measured from.
    --project <folder>    The project, the root of its git repository. Default: the current folder.
    --work <folder>       Where clones, builds and logs go. It has to be empty or absent.
                          Default: a new folder in the temporary directory.
    --out <file>          Where the JSON result is written. It must not be there yet.
                          Default: mutants.json or fail-before.json in the work folder.
    --jobs <n>            Build jobs. Default: TELLTALE_JOBS, or 4.
    --time-limit <n>      How many seconds the whole command may take, from its start. When they are over,
                          what it started is ended, and the result says so and judges nothing.
                          Whole seconds, 0 or more. Default: no limit.
    -- <arguments>        What follows `swift test`, such as --traits or --filter.

  telltale receipt [--mutants <file>] [--fail-before <file>] --out-dir <folder>

    Puts the two checks' results for one commit together: receipt.json,
    receipt.md for a reviewer, and receipt.sarif for annotations in a diff.
    It builds nothing. The folder is made if it is not there, and must not
    hold a receipt yet.

  telltale annotations --receipt <receipt.json>

    Prints a GitHub workflow command for each line no test noticed, ten at
    most, for a runner to show on the lines of a pull request.

  For mutants only:
    --tool <path>         The SwiftMutator executable. Or set TELLTALE_SWIFT_MUTATOR.
    --max-attempts <n>    How often to start again without a line whose mutant does not compile. Default: 4.

  For fail-before only:
    --times <file>        Also write how long each part of the check took, as JSON, in the order they
                          came: git's commands, the copies of the project, reading the package's
                          description, each build, each run of the tests, each listing of them, what
                          is left over, and the whole. It must not be there yet. It is written when
                          the result is, after it, and changes nothing of the result.

  Exit status: 0 if the check gave a result, 1 if it could not, 2 for a mistake in the command.
  """

func fail(_ message: String) -> Never {
  FileHandle.standardError.write(Data((message + "\n").utf8))
  exit(2)
}

var arguments = Array(CommandLine.arguments.dropFirst())

/// Makes a file and writes all of the data to it. If anything is at the
/// path, a link included, nothing is written. If the write fails part of the
/// way, what was made is removed. Returns why it failed, or nil.
func createExclusively(_ file: URL, _ data: Data) -> String? {
  let descriptor = open(file.path, O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW, 0o644)
  guard descriptor >= 0 else { return String(cString: strerror(errno)) }
  var failure: String?
  data.withUnsafeBytes { bytes in
    var written = 0
    while written < bytes.count {
      let count = write(descriptor, bytes.baseAddress! + written, bytes.count - written)
      if count < 0 && errno == EINTR { continue }
      guard count > 0 else {
        failure = String(cString: strerror(errno))
        return
      }
      written += count
    }
  }
  close(descriptor)
  if failure != nil { unlink(file.path) }
  return failure
}

if arguments.first == "annotations" {
  // telltale annotations --receipt <receipt.json>: the lines no test noticed, as GitHub workflow commands.
  guard arguments.count == 3, arguments[1] == "--receipt" else { fail("annotations takes --receipt <file>.\n\n\(usage)") }
  guard let data = FileManager.default.contents(atPath: arguments[2]), let receipt = try? JSONDecoder().decode(Receipt.self, from: data) else {
    fail("\(arguments[2]) is not a receipt that can be read.")
  }
  guard receipt.schema == "telltale.receipt/2" else { fail("the receipt is of \(receipt.schema), which this version does not read.") }
  for line in receipt.githubAnnotations() { print(line) }
  exit(0)
}

if arguments.first == "receipt" {
  var given: [String: String] = [:]
  var at = 1
  while at < arguments.count {
    let name = arguments[at]
    if name == "--help" || name == "-h" {
      print(usage)
      exit(0)
    }
    guard ["--mutants", "--fail-before", "--out-dir"].contains(name) else { fail("Unknown option \(name) for receipt.\n\n\(usage)") }
    guard at + 1 < arguments.count, !arguments[at + 1].isEmpty, !arguments[at + 1].hasPrefix("--") else {
      fail("\(name) needs a value.")
    }
    guard given[name] == nil else { fail("\(name) is given twice.") }
    given[name] = arguments[at + 1]
    at += 2
  }
  guard let folder = given["--out-dir"].map({ URL(fileURLWithPath: $0).standardizedFileURL }) else {
    fail("--out-dir is needed.\n\n\(usage)")
  }
  func read<T: Decodable>(_ option: String, as type: T.Type) -> T? {
    guard let path = given[option] else { return nil }
    guard let data = FileManager.default.contents(atPath: path) else { fail("\(path) could not be read.") }
    do {
      return try JSONDecoder().decode(type, from: data)
    } catch {
      fail("\(path) is not an output of telltale \(option.dropFirst(2)) that this version reads.")
    }
  }
  do {
    let receipt = try Receipt(
      mutants: read("--mutants", as: MutantsReport.self), failBefore: read("--fail-before", as: FailBeforeReport.self))
    let files = [("receipt.json", try receipt.json()), ("receipt.md", Data(receipt.markdown().utf8)), ("receipt.sarif", try receipt.sarif())]
    // The folder is the one named, not what a link of that name points to.
    var status = stat()
    if lstat(folder.path, &status) == 0 {
      guard status.st_mode & S_IFMT == S_IFDIR else { fail("\(folder.path) is not a folder, or is a link to one.") }
    } else {
      try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
    }
    // Nothing is written over. All three are looked for before any is made.
    for (name, _) in files where lstat(folder.appendingPathComponent(name).path, &status) == 0 {
      fail("\(folder.appendingPathComponent(name).path) is there already. Remove it, or name another folder.")
    }
    // All three or none: if one cannot be written, those already made are removed.
    var made: [URL] = []
    for (name, data) in files {
      let file = folder.appendingPathComponent(name)
      if let why = createExclusively(file, data) {
        made.forEach { unlink($0.path) }
        fail("\(name) could not be written: \(why). No receipt was left in \(folder.path).")
      }
      made.append(file)
    }
    print(receipt.markdown())
    exit(0)
  } catch let error as Receipt.Mismatch {
    fail(error.description)
  } catch {
    fail("telltale stopped: \(error)")
  }
}

guard let command = arguments.first, ["mutants", "fail-before"].contains(command) else {
  print(usage)
  exit(arguments.isEmpty || arguments.first == "--help" || arguments.first == "-h" ? 0 : 2)
}
arguments.removeFirst()

var testArguments: [String] = []
if let separator = arguments.firstIndex(of: "--") {
  testArguments = Array(arguments[(separator + 1)...])
  arguments = Array(arguments[..<separator])
}

let shared = ["--base", "--project", "--work", "--out", "--jobs", "--time-limit"]
let allowed = command == "mutants" ? shared + ["--tool", "--max-attempts"] : shared + ["--times"]
var values: [String: String] = [:]
var index = 0
while index < arguments.count {
  let name = arguments[index]
  if name == "--help" || name == "-h" {
    print(usage)
    exit(0)
  }
  guard allowed.contains(name) else { fail("Unknown option \(name) for \(command).\n\n\(usage)") }
  guard index + 1 < arguments.count else { fail("\(name) needs a value.") }
  values[name] = arguments[index + 1]
  index += 2
}

let environment = ProcessInfo.processInfo.environment
let current = URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
func url(_ path: String) -> URL { URL(fileURLWithPath: path, relativeTo: current).standardizedFileURL }

guard let base = values["--base"] else { fail("--base is needed.\n\n\(usage)") }
guard let jobs = Int(values["--jobs"] ?? environment["TELLTALE_JOBS"] ?? "4"), jobs >= 1 else {
  fail("--jobs needs a number of 1 or more.")
}
var limit: TimeLimit?
if let given = values["--time-limit"] {
  guard !given.isEmpty, given.utf8.allSatisfy((UInt8(ascii: "0")...UInt8(ascii: "9")).contains), let seconds = Int(given) else {
    fail("--time-limit needs a whole number of seconds, 0 or more.")
  }
  limit = TimeLimit(seconds: seconds, from: started)
}
guard let swift = Shell.find("swift") else { fail("No swift was found in PATH.") }

let project = values["--project"].map(url) ?? current
let work =
  values["--work"].map(url)
  ?? FileManager.default.temporaryDirectory.appendingPathComponent("telltale-\(UUID().uuidString.prefix(8))")
let out = values["--out"].map(url) ?? work.appendingPathComponent("\(command).json")
// A result left by an earlier run must not be taken for this one's if this one stops early. The file is
// the user's, so it is not removed here either.
// `lstat` and not a test that follows links: a link to nowhere is something at that path too.
var outStatus = stat()
guard lstat(out.path, &outStatus) != 0 else {
  fail("\(out.path) is there already. Remove it, or name another file with --out.")
}

// The folder it is to go in has to be there before two builds are spent. The work folder is made later.
if values["--out"] != nil {
  var isFolder: ObjCBool = false
  let parent = out.deletingLastPathComponent().path
  guard FileManager.default.fileExists(atPath: parent, isDirectory: &isFolder), isFolder.boolValue,
    FileManager.default.isWritableFile(atPath: parent)
  else { fail("\(parent) is not a folder that can be written to, so \(out.lastPathComponent) cannot be made there.") }
}

// The times, like the result, are not written over, and their folder has to be there before anything is built.
let times = values["--times"].map(url)
if let times {
  guard times.path != out.path else { fail("--times and --out name the same file, \(out.path).") }
  var timesStatus = stat()
  guard lstat(times.path, &timesStatus) != 0 else {
    fail("\(times.path) is there already. Remove it, or name another file with --times.")
  }
  var isFolder: ObjCBool = false
  let parent = times.deletingLastPathComponent().path
  guard FileManager.default.fileExists(atPath: parent, isDirectory: &isFolder), isFolder.boolValue,
    FileManager.default.isWritableFile(atPath: parent)
  else { fail("\(parent) is not a folder that can be written to, so \(times.lastPathComponent) cannot be made there.") }
}
// The whole of the check is timed from here, if it is to be.
let clock = times == nil ? nil : CommandClock()

/// Prints the summary, writes the result, and ends with 0 if the check gave one. With --times, the times
/// are written after the result; if they cannot be, standard error says so, and nothing else changes.
func finish(summary: String, json: Data, gaveAResult: Bool) -> Never {
  print(summary)
  if let why = createExclusively(out, json) {
    fail("The result was not written to \(out.path): \(why). The summary above is all of it.")
  }
  if let times, let clock {
    do {
      if let why = createExclusively(times, try clock.times().json()) {
        FileHandle.standardError.write(Data("The times were not written to \(times.path): \(why).\n".utf8))
      }
    } catch {
      FileHandle.standardError.write(Data("The times were not written to \(times.path): \(error).\n".utf8))
    }
  }
  print("Result: \(out.path)")
  print("Logs:   \(work.path)")
  exit(gaveAResult ? 0 : 1)
}

let say: @Sendable (String) -> Void = { message in
  FileHandle.standardError.write(Data("telltale: \(message)\n".utf8))
}

do {
  if command == "mutants" {
    guard let toolPath = values["--tool"] ?? environment["TELLTALE_SWIFT_MUTATOR"] else {
      fail("--tool is needed, or TELLTALE_SWIFT_MUTATOR.\n\n\(usage)")
    }
    guard FileManager.default.isExecutableFile(atPath: url(toolPath).path) else {
      fail("\(toolPath) is not an executable file.")
    }
    guard let maxAttempts = Int(values["--max-attempts"] ?? "4"), maxAttempts >= 1 else {
      fail("--max-attempts needs a number of 1 or more.")
    }
    var options = MutantsOptions(
      project: project, base: base, tool: url(toolPath), swift: swift, testArguments: testArguments, jobs: jobs,
      work: work)
    options.maxAttempts = maxAttempts
    options.limit = limit
    let report = try MutantsRun(options: options, progress: say).run()
    finish(summary: report.summary(), json: try report.json(), gaveAResult: report.status == .judged)
  } else {
    var options = FailBeforeOptions(
      project: project, base: base, swift: swift, testArguments: testArguments, jobs: jobs, work: work)
    options.limit = limit
    let report = try Shell.$clock.withValue(clock) { try FailBeforeRun(options: options, progress: say).run() }
    finish(summary: report.summary(), json: try report.json(), gaveAResult: report.result != .notDeterminable)
  }
} catch let error as UsageError {
  fail(error.description)
} catch {
  fail("telltale stopped: \(error)")
}
