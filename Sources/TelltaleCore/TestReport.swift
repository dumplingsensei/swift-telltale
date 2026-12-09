import Foundation

/// What the report files of `swift test --parallel --xunit-output` say was
/// run. Fail-before reads these and not the console, because a test can
/// print a line that reads like the test runner's.
///
/// There are two files. SwiftPM writes one for XCTest's tests, each of
/// which it runs in a process of its own: an entry says whether that
/// process ended well. Swift Testing writes the other itself, at the same
/// path with `-swift-testing` before the extension, from the process its
/// tests run in. If that process dies, the file is not written.
///
/// One thing the files do not give: SwiftPM's has a test that skipped
/// itself, or whose process ended with status 0 before the test did, as it
/// has one that passed. XCTest's own lines that a test passed and that it
/// was skipped are on the console. The tests they name are kept beside the
/// files' outcomes, in `saidPassed` and `saidSkipped`, and never mixed into
/// them. An XCTest test is among those that passed only if XCTest said
/// that it passed and did not say that it was skipped. Two runs are
/// compared by their files, and what the console adds can only take away:
/// a test out of those that count, or the finding that two runs are the
/// same (see `FailBeforeRun.compare`).
///
/// An entry is one test function. A Swift Testing test with arguments is
/// one entry however many arguments it ran with, and two functions of one
/// name that differ in their parameters' types are two entries of one
/// name.
public struct TestReport: Equatable, Sendable {
  public enum Library: String, Sendable, CaseIterable, Comparable {
    case xctest, swiftTesting
    public static func < (a: Library, b: Library) -> Bool { a.rawValue < b.rawValue }

    /// What the library calls itself.
    public var title: String { self == .xctest ? "XCTest" : "Swift Testing" }
  }

  public typealias Case = TestLog.Case

  /// Every entry of the files that were read, with the outcome the file
  /// gives it, sorted. An XCTest test is named `-[Module.Class method]`, as
  /// XCTest names it, and a Swift Testing test
  /// `Module.Suite/function(labels:)`.
  public var cases: [Case] = []
  /// XCTest tests that their file has as passed and of which the console
  /// holds XCTest's line that they were skipped.
  public var saidSkipped: Set<String> = []
  /// XCTest tests that their file has as passed and of which the console
  /// holds XCTest's line that they passed.
  public var saidPassed: Set<String> = []
  /// Whether a console was read with the files. If none was, what it says is not asked for.
  public var consoleRead = false
  /// The libraries whose file was there and was read.
  public var read: Set<Library> = []
  /// The libraries whose file was there and could not be read, with why.
  public var unusable: [Library: String] = [:]

  public init() {}

  /// Whether no file was written at all.
  public var isEmpty: Bool { read.isEmpty && unusable.isEmpty }

  public var anyFailure: Bool { cases.contains { $0.outcome == .failed } }

  /// The entries that passed: by their file, and for an XCTest test, if a console was read, said by
  /// XCTest to have passed and not said to have been skipped. An XCTest test's name starts with `-[`,
  /// and a Swift Testing test's with a module's name.
  public var passed: [Case] {
    cases.filter { test in
      test.outcome == .passed && !saidSkipped.contains(test.name)
        && (!consoleRead || !test.name.hasPrefix("-[") || saidPassed.contains(test.name))
    }
  }

  /// Where each library's file is, given the path handed to `--xunit-output`.
  public static func file(of library: Library, at path: URL) -> URL {
    guard library == .swiftTesting else { return path }
    let name = path.deletingPathExtension().lastPathComponent + "-swift-testing." + path.pathExtension
    return path.deletingLastPathComponent().appendingPathComponent(name)
  }

  /// Removes what is at the two paths, so that a file found there after a
  /// test run is one that run wrote. A link is removed and not followed.
  ///
  /// - Returns: whether nothing is at either path now. If something is, a
  ///   report read from there could be an old one.
  public static func clear(at path: URL) -> Bool {
    var nothingLeft = true
    for library in Library.allCases {
      let file = file(of: library, at: path)
      unlink(file.path)
      var status = stat()
      if lstat(file.path, &status) == 0 || errno != ENOENT { nothingLeft = false }
    }
    return nothingLeft
  }

  /// Reads the files a test run left.
  ///
  /// - Parameters:
  ///   - path: the path handed to `--xunit-output`.
  ///   - console: the run's standard output, for XCTest's lines that a test passed and that it was
  ///     skipped, or nil if they are not wanted.
  public static func read(at path: URL, console: String? = nil) -> TestReport {
    var report = TestReport()
    for library in Library.allCases {
      // A link is not followed: the file is one the test command made at this path.
      let file = file(of: library, at: path)
      var status = stat()
      guard lstat(file.path, &status) == 0 else {
        if errno != ENOENT { report.unusable[library] = "it cannot be looked at" }
        continue
      }
      guard status.st_mode & S_IFMT == S_IFREG, let data = FileManager.default.contents(atPath: file.path) else {
        report.unusable[library] = "it is not a file that can be read"
        continue
      }
      do {
        let cases = try cases(inXUnit: data, of: library)
        report.cases += cases
        report.read.insert(library)
        if library == .xctest, let console {
          let passed = Set(cases.filter { $0.outcome == .passed }.map(\.name))
          report.saidSkipped = xctests(saidToBe: "skipped", inConsole: console).intersection(passed)
          report.saidPassed = xctests(saidToBe: "passed", inConsole: console).intersection(passed)
        }
      } catch let error as Unusable {
        report.unusable[library] = error.description
      } catch {
        report.unusable[library] = "\(error)"
      }
    }
    report.cases.sort()
    report.consoleRead = console != nil
    return report
  }

  /// The XCTest tests of which the console holds XCTest's line that they `passed` or were `skipped`.
  ///
  /// The line is looked for anywhere in a line of the console, as it is: a test can have written
  /// something before it with no line end. A name has no quotation mark and no bracket in it, so what a
  /// test wrote before the line is not taken into the name.
  public static func xctests(saidToBe outcome: String, inConsole console: String) -> Set<String> {
    var names: Set<String> = []
    for line in console.lines {
      for match in line.matches(of: #/Test Case '(-\[[^'\[\]]+\])' (passed|skipped) \(/#) where match.2 == outcome {
        names.insert(String(match.1))
      }
    }
    return names
  }

  public struct Unusable: Error, CustomStringConvertible, Equatable {
    public let description: String
  }

  /// The tests of one report file.
  ///
  /// The file has to be what the two writers are known to write: a
  /// `testsuites` element of `testsuite` elements of `testcase` elements,
  /// each with a `classname` and a `name`, holding nothing but `failure`,
  /// `error` and `skipped`, and not both a failure and a skip. A suite's
  /// totals have to fit its entries. The text is UTF-8. Anything else is
  /// not read, since what it would mean is not known.
  ///
  /// A control character in the file is one such thing. Swift Testing
  /// writes one that is in a failure's message as it is, which XML does not
  /// allow. It is not put right here: where in the file such a byte stands
  /// is not known without reading the file as XML, and it cannot be.
  public static func cases(inXUnit data: Data, of library: Library) throws -> [Case] {
    // Both writers write UTF-8. In another encoding the search below would not find what it looks for.
    guard !data.contains(0), let text = String(data: data, encoding: .utf8) else {
      throw Unusable(description: "it is not UTF-8 text")
    }
    // The declaration, if there is one, is the first thing in the file and ends at the first `?>`.
    if let declaration = text.firstMatch(of: #/^\u{FEFF}?<\?xml[\s\S]*?\?>/#),
      let encoding = declaration.0.firstMatch(of: #/encoding\s*=\s*["']([^"']*)["']/#), encoding.1.lowercased() != "utf-8"
    {
      throw Unusable(description: "it declares an encoding that is not UTF-8")
    }
    // In UTF-8 a byte under 0x20 is that character and never a part of another.
    guard !data.contains(where: { $0 < 0x20 && ![0x09, 0x0A, 0x0D].contains($0) }) else {
      throw Unusable(description: "it holds a control character, as a failure's message can, and XML does not allow one")
    }
    // A document type can define entities, and a report has no use for one.
    guard data.range(of: Data("<!DOCTYPE".utf8)) == nil, data.range(of: Data("<!ENTITY".utf8)) == nil else {
      throw Unusable(description: "it declares a document type")
    }
    let reader = Reader(library: library)
    let parser = XMLParser(data: data)
    parser.shouldResolveExternalEntities = false
    parser.delegate = reader
    guard parser.parse(), reader.problem == nil else {
      throw Unusable(description: reader.problem ?? "it is not well-formed XML, as a file that was not written to its end is not")
    }
    guard reader.sawRoot else { throw Unusable(description: "it has no testsuites element") }
    return reader.cases
  }

  private final class Reader: NSObject, XMLParserDelegate {
    let library: Library
    var cases: [Case] = []
    var problem: String?
    var sawRoot = false
    private var path: [String] = []
    /// What a suite says of itself, and what was counted in it.
    private var suite:
      (tests: Int, failures: Int, errors: Int, skipped: Int?, entries: Int, failureElements: Int, errorElements: Int, skippedEntries: Int)?
    private var entry: (name: String, failed: Bool, skipped: Bool)?

    init(library: Library) { self.library = library }

    private func stop(_ parser: XMLParser, _ why: String) {
      if problem == nil { problem = why }
      parser.abortParsing()
    }

    /// A count: digits only, and no more than a file can hold of anything.
    private func count(_ text: String?) -> Int? {
      guard let text, !text.isEmpty, text.count <= 9, text.allSatisfy({ $0.isASCII && $0.isNumber }) else { return nil }
      return Int(text)
    }

    func parser(
      _ parser: XMLParser, didStartElement element: String, namespaceURI: String?, qualifiedName: String?,
      attributes: [String: String]
    ) {
      defer { path.append(element) }
      switch (path, element) {
      case ([], "testsuites"):
        sawRoot = true
      case (["testsuites"], "testsuite"):
        // A count that is given has to be a number. `tests` and `failures` have to be given.
        var counts: [String: Int] = [:]
        for name in ["tests", "failures", "errors", "skipped"] {
          guard let text = attributes[name] else { continue }
          guard let number = count(text) else { return stop(parser, "a testsuite's count of \(name) is not a number") }
          counts[name] = number
        }
        guard let tests = counts["tests"], let failures = counts["failures"] else {
          return stop(parser, "a testsuite gives no count of tests or of failures")
        }
        suite = (tests, failures, counts["errors"] ?? 0, counts["skipped"], 0, 0, 0, 0)
      case (["testsuites", "testsuite"], "testcase"):
        guard let type = attributes["classname"], let name = attributes["name"], !type.isEmpty, !name.isEmpty else {
          return stop(parser, "a testcase has no classname or no name")
        }
        entry = (library == .xctest ? "-[\(type) \(name)]" : "\(type)/\(name)", false, false)
      case (["testsuites", "testsuite", "testcase"], "failure"):
        entry?.failed = true
        suite?.failureElements += 1
      case (["testsuites", "testsuite", "testcase"], "error"):
        entry?.failed = true
        suite?.errorElements += 1
      case (["testsuites", "testsuite", "testcase"], "skipped"):
        guard entry?.skipped != true else { return stop(parser, "a testcase is skipped twice") }
        entry?.skipped = true
      default:
        stop(parser, "it holds a \(element) element where none is known")
      }
    }

    func parser(_ parser: XMLParser, didEndElement element: String, namespaceURI: String?, qualifiedName: String?) {
      path.removeLast()
      if element == "testcase", let entry {
        guard !(entry.failed && entry.skipped) else { return stop(parser, "a testcase is both failed and skipped") }
        cases.append(Case(name: entry.name, outcome: entry.failed ? .failed : entry.skipped ? .skipped : .passed))
        suite?.entries += 1
        if entry.skipped { suite?.skippedEntries += 1 }
        self.entry = nil
      } else if element == "testsuite", let suite {
        // SwiftPM counts every entry as a test. Swift Testing leaves out those it gives as skipped.
        let counted = suite.entries == suite.tests + (library == .swiftTesting ? suite.skipped ?? 0 : 0)
        // Both count a failure for each failure written: SwiftPM one for a test, Swift Testing one for
        // each thing that went wrong in it. Neither writes an error, and a count of them is held to that.
        let failures = suite.failures == suite.failureElements && suite.errors == suite.errorElements
        let skipped = suite.skipped.map { $0 == suite.skippedEntries } ?? (suite.skippedEntries == 0)
        if !counted || !failures || !skipped { stop(parser, "a testsuite's totals do not fit its entries") }
        self.suite = nil
      }
    }
  }
}
