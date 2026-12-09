import Foundation
import TelltaleCore

let usage = """
  telltale mutants --base <ref> --tool <path> [options] [-- <swift test arguments>]

    Makes a small change on each line that HEAD added or changed since its
    merge base with <ref>, and reports which changes no test noticed.

  telltale fail-before --base <ref> [options] [-- <swift test arguments>]

    Undoes what HEAD changed since its merge base with <ref>, but for its
    tests, and reports which tests then fail.

    --base <ref>          The branch or commit the change is measured from.
    --project <folder>    The project, the root of its git repository. Default: the current folder.
    --work <folder>       Where clones, builds and logs go. It has to be empty or absent.
                          Default: a new folder in the temporary directory.
    --out <file>          Where the JSON result is written. It must not be there yet.
                          Default: mutants.json or fail-before.json in the work folder.
    --jobs <n>            Build jobs. Default: TELLTALE_JOBS, or 4.
    -- <arguments>        What follows `swift test`, such as --traits or --filter.

  telltale receipt [--mutants <file>] [--fail-before <file>] --out-dir <folder>

    Puts the two checks' results for one commit together: receipt.json,
    receipt.md for a reviewer, and receipt.sarif for annotations in a diff.
    It builds nothing. The folder is made if it is not there, and must not
    hold a receipt yet.

  For mutants only:
    --tool <path>         The SwiftMutator executable. Or set TELLTALE_SWIFT_MUTATOR.
    --max-attempts <n>    How often to start again without a line whose mutant does not compile. Default: 4.

  Exit status: 0 if the check gave a result, 1 if it could not, 2 for a mistake in the command.
  """

func fail(_ message: String) -> Never {
  FileHandle.standardError.write(Data((message + "\n").utf8))
  exit(2)
}

var arguments = Array(CommandLine.arguments.dropFirst())

if arguments.first == "receipt" {
  var given: [String: String] = [:]
  var at = 1
  while at < arguments.count {
    guard ["--mutants", "--fail-before", "--out-dir"].contains(arguments[at]), at + 1 < arguments.count else {
      fail("Unknown option \(arguments[at]) for receipt, or no value for it.\n\n\(usage)")
    }
    given[arguments[at]] = arguments[at + 1]
    at += 2
  }
  guard let folder = given["--out-dir"].map({ URL(fileURLWithPath: $0) }) else { fail("--out-dir is needed.\n\n\(usage)") }
  func read<T: Decodable>(_ option: String, as type: T.Type) -> T? {
    guard let path = given[option] else { return nil }
    guard let data = FileManager.default.contents(atPath: path), let value = try? JSONDecoder().decode(type, from: data) else {
      fail("\(path) is not the output of telltale \(option.dropFirst(2)).")
    }
    return value
  }
  do {
    let receipt = try Receipt(
      mutants: read("--mutants", as: MutantsReport.self), failBefore: read("--fail-before", as: FailBeforeReport.self))
    let files = [("receipt.json", try receipt.json()), ("receipt.md", Data(receipt.markdown().utf8)), ("receipt.sarif", try receipt.sarif())]
    try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
    // Nothing is written over. All three are checked before any is made.
    for (name, _) in files {
      var status = stat()
      guard lstat(folder.appendingPathComponent(name).path, &status) != 0 else {
        fail("\(folder.appendingPathComponent(name).path) is there already. Remove it, or name another folder.")
      }
    }
    for (name, data) in files {
      let descriptor = open(folder.appendingPathComponent(name).path, O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW, 0o644)
      guard descriptor >= 0 else { fail("\(name) could not be written: \(String(cString: strerror(errno))).") }
      FileHandle(fileDescriptor: descriptor, closeOnDealloc: true).write(data)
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

let shared = ["--base", "--project", "--work", "--out", "--jobs"]
let allowed = command == "mutants" ? shared + ["--tool", "--max-attempts"] : shared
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

/// Writes the result to a file that this call creates. If anything is at
/// the path by now, a link included, nothing is written there. Returns why
/// not, or nil if it was written.
func writeNew(_ data: Data, to file: URL) -> String? {
  let descriptor = open(file.path, O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW, 0o644)
  guard descriptor >= 0 else { return String(cString: strerror(errno)) }
  let handle = FileHandle(fileDescriptor: descriptor, closeOnDealloc: true)
  handle.write(data)
  return nil
}

/// Prints the summary, writes the result, and ends with 0 if the check gave one.
func finish(summary: String, json: Data, gaveAResult: Bool) -> Never {
  print(summary)
  if let why = writeNew(json, to: out) {
    fail("The result was not written to \(out.path): \(why). The summary above is all of it.")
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
    let report = try MutantsRun(options: options, progress: say).run()
    finish(summary: report.summary(), json: try report.json(), gaveAResult: report.status == .judged)
  } else {
    let options = FailBeforeOptions(
      project: project, base: base, swift: swift, testArguments: testArguments, jobs: jobs, work: work)
    let report = try FailBeforeRun(options: options, progress: say).run()
    finish(summary: report.summary(), json: try report.json(), gaveAResult: report.result != .notDeterminable)
  }
} catch let error as UsageError {
  fail(error.description)
} catch {
  fail("telltale stopped: \(error)")
}
