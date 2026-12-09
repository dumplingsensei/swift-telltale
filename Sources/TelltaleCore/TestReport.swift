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
/// itself as it has one that passed. XCTest's own line for a skipped test
/// is on the console, so that one outcome is still read there. The console
/// can so take a test out of those that passed. It cannot make a test fail,
/// and it cannot make a failed test pass.
public struct TestReport: Equatable, Sendable {
  public enum Library: String, Sendable, CaseIterable, Comparable {
    case xctest, swiftTesting
    public static func < (a: Library, b: Library) -> Bool { a.rawValue < b.rawValue }

    /// What the library calls itself.
    public var title: String { self == .xctest ? "XCTest" : "Swift Testing" }
  }

  public typealias Case = TestLog.Case

  /// Every test of the files that were read, with its outcome, sorted. An
  /// XCTest test is named `-[Module.Class method]`, as XCTest names it, and
  /// a Swift Testing test `Module.Suite/function(labels:)`.
  public var cases: [Case] = []
  /// The libraries whose file was there and was read.
  public var read: Set<Library> = []
  /// The libraries whose file was there and could not be read, with why.
  public var unusable: [Library: String] = [:]

  public init() {}

  /// Whether no file was written at all.
  public var isEmpty: Bool { read.isEmpty && unusable.isEmpty }

  public var anyFailure: Bool { cases.contains { $0.outcome == .failed } }

  /// Where each library's file is, given the path handed to `--xunit-output`.
  public static func file(of library: Library, at path: URL) -> URL {
    guard library == .swiftTesting else { return path }
    let name = path.deletingPathExtension().lastPathComponent + "-swift-testing." + path.pathExtension
    return path.deletingLastPathComponent().appendingPathComponent(name)
  }

  /// Reads the files a test run left.
  ///
  /// - Parameters:
  ///   - path: the path handed to `--xunit-output`.
  ///   - console: the run's standard output, for XCTest's lines about tests that skipped themselves.
  public static func read(at path: URL, console: String) -> TestReport {
    var report = TestReport()
    let skipped = skippedXCTests(inConsole: console)
    for library in Library.allCases {
      // A link is not followed: the file is one the test command made at this path.
      let file = file(of: library, at: path)
      var status = stat()
      guard lstat(file.path, &status) == 0 else { continue }
      guard status.st_mode & S_IFMT == S_IFREG, let data = FileManager.default.contents(atPath: file.path) else {
        report.unusable[library] = "it is not a file that can be read"
        continue
      }
      do {
        let cases = try cases(inXUnit: data, of: library)
        report.cases += cases.map { testCase in
          library == .xctest && testCase.outcome == .passed && skipped.contains(testCase.name)
            ? Case(name: testCase.name, outcome: .skipped) : testCase
        }
        report.read.insert(library)
      } catch let error as Unusable {
        report.unusable[library] = error.description
      } catch {
        report.unusable[library] = "\(error)"
      }
    }
    report.cases.sort()
    return report
  }

  /// The XCTest tests of which the console holds XCTest's line that they were skipped.
  public static func skippedXCTests(inConsole console: String) -> Set<String> {
    var names: Set<String> = []
    for line in console.withoutColour.lines {
      for match in line.matches(of: #/Test Case '(-\[.+?\])' skipped \(/#) { names.insert(String(match.1)) }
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
  /// `error` and `skipped`. A suite's totals have to fit its entries.
  /// Anything else is not read, since what it would mean is not known.
  public static func cases(inXUnit data: Data, of library: Library) throws -> [Case] {
    // A document type can define entities, and a report has no use for one.
    guard data.range(of: Data("<!DOCTYPE".utf8)) == nil, data.range(of: Data("<!ENTITY".utf8)) == nil else {
      throw Unusable(description: "it declares a document type")
    }
    let reader = Reader(library: library)
    let parser = XMLParser(data: data)
    parser.shouldResolveExternalEntities = false
    parser.delegate = reader
    guard parser.parse(), reader.problem == nil else {
      throw Unusable(description: reader.problem ?? "it is not well-formed XML")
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
    private var suite: (tests: Int, failures: Int, skipped: Int?, entries: Int, failed: Int, skippedEntries: Int)?
    private var entry: (name: String, failed: Bool, skipped: Bool)?

    init(library: Library) { self.library = library }

    private func stop(_ parser: XMLParser, _ why: String) {
      if problem == nil { problem = why }
      parser.abortParsing()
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
        guard let tests = attributes["tests"].flatMap(Int.init), let failures = attributes["failures"].flatMap(Int.init),
          tests >= 0, failures >= 0
        else { return stop(parser, "a testsuite gives no count of tests or of failures") }
        let errors = attributes["errors"].flatMap(Int.init) ?? 0
        let skipped = attributes["skipped"].map { Int($0) ?? -1 }
        guard errors >= 0, skipped ?? 0 >= 0 else { return stop(parser, "a testsuite gives a count that is not a number") }
        suite = (tests, failures + errors, skipped, 0, 0, 0)
      case (["testsuites", "testsuite"], "testcase"):
        guard let type = attributes["classname"], let name = attributes["name"], !type.isEmpty, !name.isEmpty else {
          return stop(parser, "a testcase has no classname or no name")
        }
        entry = (library == .xctest ? "-[\(type) \(name)]" : "\(type)/\(name)", false, false)
      case (["testsuites", "testsuite", "testcase"], "failure"), (["testsuites", "testsuite", "testcase"], "error"):
        entry?.failed = true
      case (["testsuites", "testsuite", "testcase"], "skipped"):
        entry?.skipped = true
      default:
        stop(parser, "it holds a \(element) element where none is known")
      }
    }

    func parser(_ parser: XMLParser, didEndElement element: String, namespaceURI: String?, qualifiedName: String?) {
      path.removeLast()
      if element == "testcase", let entry {
        cases.append(Case(name: entry.name, outcome: entry.failed ? .failed : entry.skipped ? .skipped : .passed))
        suite?.entries += 1
        if entry.failed { suite?.failed += 1 } else if entry.skipped { suite?.skippedEntries += 1 }
        self.entry = nil
      } else if element == "testsuite", let suite {
        // SwiftPM counts every entry as a test. Swift Testing leaves out those it gives as skipped.
        let counted = suite.entries == suite.tests || suite.entries == suite.tests + (suite.skipped ?? 0)
        // Swift Testing counts failures by what was recorded, so a test can have more than one.
        let failures = (suite.failures == 0) == (suite.failed == 0) && suite.failures >= suite.failed
        let skipped = suite.skipped.map { $0 == suite.skippedEntries } ?? true
        if !counted || !failures || !skipped { stop(parser, "a testsuite's totals do not fit its entries") }
        self.suite = nil
      }
    }
  }
}
