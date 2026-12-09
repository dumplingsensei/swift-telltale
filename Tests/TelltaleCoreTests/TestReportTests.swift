import Foundation
import Testing

@testable import TelltaleCore

/// The two report files as Swift 6.4.2 writes them, taken from a run of a small package.
@Suite struct TestReportTests {
  /// SwiftPM's, for XCTest's tests. `testSkips` skipped itself, and reads as the tests that passed do.
  static let xctest = """
    <?xml version="1.0" encoding="UTF-8"?>

    <testsuites>
    <testsuite name="TestResults" errors="0" tests="4" failures="1" time="0.35">
    <testcase classname="LibTests.ATests" name="testCrashes" time="0.047">
    <failure message="failure"></failure>
    </testcase>
    <testcase classname="LibTests.ATests" name="testPasses" time="0.048">
    </testcase>
    <testcase classname="LibTests.ATests" name="testSkips" time="0.048">
    </testcase>
    <testcase classname="LibTests.BTests" name="testPasses" time="0.050">
    </testcase>
    </testsuite>
    </testsuites>

    """

  /// Swift Testing's own. Two suites have a test named `same()`. `each(_:)` has three arguments, and
  /// failed for two of them, three times in all. The second suite element is of a bundle with no test.
  static let swiftTesting = """
    <?xml version="1.0" encoding="UTF-8"?>
    <testsuites>
        <testsuite name="TestResults" errors="0" tests="4" failures="4" skipped="1" time="0.0007">
            <testcase classname="NewTests" name="free()" time="0.0002"/>
            <testcase classname="NewTests.Second" name="off()">
                <skipped>off</skipped>
            </testcase>
            <testcase classname="NewTests.Second" name="same()" time="0.0001"/>
            <testcase classname="NewTests.First" name="same()" time="0.0006">
                <failure message="Expectation failed: answer() == 2 (error)"/>
            </testcase>
            <testcase classname="NewTests.First" name="each(_:)" time="0.0002">
                <failure message="Expectation failed: n &gt; 5 (error)"/>
                <failure message="Expectation failed: n &gt; 5 (error)"/>
                <failure message="Expectation failed: n &gt; 1 (error)"/>
            </testcase>
        </testsuite>
        <testsuite name="TestResults" errors="0" tests="0" failures="0" skipped="0" time="0.0001"/>
    </testsuites>
    """

  private func cases(_ text: String, _ library: TestReport.Library) throws -> [String] {
    try TestReport.cases(inXUnit: Data(text.utf8), of: library).map { "\($0.name) \($0.outcome.rawValue)" }
  }

  @Test func readsXCTestsReportAsSwiftPMWritesIt() throws {
    #expect(
      try cases(Self.xctest, .xctest) == [
        "-[LibTests.ATests testCrashes] failed", "-[LibTests.ATests testPasses] passed", "-[LibTests.ATests testSkips] passed",
        "-[LibTests.BTests testPasses] passed",
      ])
  }

  @Test func readsSwiftTestingsReportWithItsSuites() throws {
    #expect(
      try cases(Self.swiftTesting, .swiftTesting) == [
        "NewTests/free() passed", "NewTests.Second/off() skipped", "NewTests.Second/same() passed",
        "NewTests.First/same() failed", "NewTests.First/each(_:) failed",
      ])
  }

  @Test func totalsThatDoNotFitTheEntriesAreNotRead() {
    func refused(_ text: String, _ library: TestReport.Library = .xctest) -> Bool {
      (try? TestReport.cases(inXUnit: Data(text.utf8), of: library)) == nil
    }
    #expect(!refused(Self.xctest))
    #expect(refused(Self.xctest.replacingOccurrences(of: "tests=\"4\"", with: "tests=\"5\"")))  // an entry is gone
    #expect(refused(Self.xctest.replacingOccurrences(of: "failures=\"1\"", with: "failures=\"0\"")))
    #expect(refused(Self.xctest.replacingOccurrences(of: "<failure message=\"failure\"></failure>", with: "")))
    #expect(refused(Self.xctest.replacingOccurrences(of: "failures=\"1\"", with: "failures=\"many\"")))
    #expect(refused(Self.xctest.replacingOccurrences(of: " tests=\"4\"", with: "")))
    #expect(!refused(Self.swiftTesting, .swiftTesting))
    #expect(refused(Self.swiftTesting.replacingOccurrences(of: "skipped=\"1\"", with: "skipped=\"0\""), .swiftTesting))
    #expect(refused(Self.swiftTesting.replacingOccurrences(of: "failures=\"4\"", with: "failures=\"1\""), .swiftTesting))
    // An error is a failure, as a count and as an element.
    let error = Self.xctest.replacingOccurrences(of: "errors=\"0\" tests=\"4\" failures=\"1\"", with: "errors=\"1\" tests=\"4\" failures=\"0\"")
      .replacingOccurrences(of: "<failure message=\"failure\"></failure>", with: "<error/>")
    #expect((try? cases(error, .xctest))?.first == "-[LibTests.ATests testCrashes] failed")
  }

  @Test func aFileThatIsNotWhatTheWritersWriteIsNotRead() {
    func why(_ text: String) -> String? {
      do {
        _ = try TestReport.cases(inXUnit: Data(text.utf8), of: .xctest)
        return nil
      } catch { return "\(error)" }
    }
    #expect(why("") != nil)
    #expect(why("not xml") != nil)
    #expect(why(String(Self.xctest.prefix(300))) != nil)  // cut off, as when the writer died
    #expect(why("<?xml version=\"1.0\"?><results/>") == "it holds a results element where none is known")
    #expect(why("<testsuites><testcase classname=\"A\" name=\"b\"/></testsuites>") != nil)
    #expect(why(Self.xctest.replacingOccurrences(of: "classname=\"LibTests.BTests\" ", with: "")) == "a testcase has no classname or no name")
    #expect(why(Self.xctest.replacingOccurrences(of: "name=\"testSkips\"", with: "name=\"\"")) != nil)
    #expect(why(Self.xctest.replacingOccurrences(of: "<failure", with: "<system-out>x</system-out><failure")) != nil)
    #expect(why(Self.xctest.replacingOccurrences(of: "<testsuites>", with: "<!DOCTYPE x [<!ENTITY a \"b\">]><testsuites>")) == "it declares a document type")
    #expect(why(Self.xctest + "<testsuites/>") != nil)  // two documents in one file
    // No tests at all is a report: a filter that matches nothing leaves this.
    #expect(why("<testsuites><testsuite name=\"TestResults\" errors=\"0\" tests=\"0\" failures=\"0\"></testsuite></testsuites>") == nil)
    #expect(why("<testsuites/>") == nil)
  }

  @Test func aNameWithMarksIsReadAsItIs() throws {
    let text = """
      <testsuites><testsuite tests="1" failures="0">
      <testcase classname="M.A&lt;B&gt;" name="t(&quot;x&quot; &amp; y)"/>
      </testsuite></testsuites>
      """
    #expect(try cases(text, .swiftTesting) == ["M.A<B>/t(\"x\" & y) passed"])
  }

  @Test func theConsoleSaysWhichXCTestsSkippedThemselves() {
    let console = """
      Test Case '-[LibTests.ATests testSkips]' started.
      /p/Tests/LibTests/LibTests.swift:9: -[LibTests.ATests testSkips] : Test skipped - always
      \u{1B}[0;32mTest Case '-[LibTests.ATests testSkips]' skipped (0.001 seconds).\u{1B}[0;0m\r
      Test Case '-[LibTests.ATests testPasses]' passed (0.000 seconds).
      seen: Test Case '-[LibTests.BTests testPasses]' skipped (0.000 seconds).
      􀙟  Test off() skipped: "off"
      Test Case 'not a name' skipped (0.000 seconds).
      """
    #expect(TestReport.skippedXCTests(inConsole: console) == ["-[LibTests.ATests testSkips]", "-[LibTests.BTests testPasses]"])
  }

  private func folder() throws -> URL {
    let folder = FileManager.default.temporaryDirectory.appendingPathComponent("telltale-report-\(UUID().uuidString.prefix(8))")
    try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
    return folder
  }

  @Test func theSecondFileIsBesideTheFirst() {
    let path = URL(fileURLWithPath: "/w/with.xml")
    #expect(TestReport.file(of: .xctest, at: path).path == "/w/with.xml")
    #expect(TestReport.file(of: .swiftTesting, at: path).path == "/w/with-swift-testing.xml")
  }

  @Test func readsTheFilesThatAreThere() throws {
    let folder = try folder()
    defer { try? FileManager.default.removeItem(at: folder) }
    let path = folder.appendingPathComponent("run.xml")
    #expect(TestReport.read(at: path, console: "").isEmpty)

    try Data(Self.xctest.utf8).write(to: path)
    let one = TestReport.read(at: path, console: "")
    #expect(one.read == [.xctest])
    #expect(one.cases.count == 4)
    #expect(one.anyFailure)
    #expect(!one.isEmpty)

    try Data(Self.swiftTesting.utf8).write(to: TestReport.file(of: .swiftTesting, at: path))
    let both = TestReport.read(at: path, console: "")
    #expect(both.read == [.xctest, .swiftTesting])
    #expect(both.cases.count == 9)
    #expect(both.cases == both.cases.sorted())
    #expect(both.unusable.isEmpty)

    // A file that is there and cannot be read is not the same as no file.
    try Data("<testsuites>".utf8).write(to: TestReport.file(of: .swiftTesting, at: path))
    let half = TestReport.read(at: path, console: "")
    #expect(half.read == [.xctest])
    #expect(half.unusable.keys.sorted() == [.swiftTesting])
    #expect(half.cases.count == 4)
  }

  @Test func theConsoleTakesATestOutOfThoseThatPassedAndDoesNothingElse() throws {
    let folder = try folder()
    defer { try? FileManager.default.removeItem(at: folder) }
    let path = folder.appendingPathComponent("run.xml")
    try Data(Self.xctest.utf8).write(to: path)
    try Data(Self.swiftTesting.utf8).write(to: TestReport.file(of: .swiftTesting, at: path))
    let console = """
      Test Case '-[LibTests.ATests testSkips]' skipped (0.001 seconds).
      Test Case '-[LibTests.ATests testCrashes]' skipped (0.001 seconds).
      Test Case '-[LibTests.ATests testCrashes]' passed (0.001 seconds).
      Test Case '-[LibTests.BTests testPasses]' failed (0.001 seconds).
      Test Case '-[LibTests.Gone testNever]' failed (0.001 seconds).
      Test Case '-[NewTests/free()]' skipped (0.001 seconds).
      ✘ Test same() failed after 0.001 seconds with 1 issue.
      """
    let outcomes = Dictionary(
      TestReport.read(at: path, console: console).cases.map { ($0.name, $0.outcome) }, uniquingKeysWith: { first, _ in first })
    #expect(outcomes["-[LibTests.ATests testSkips]"] == .skipped)  // the one thing the console is read for
    #expect(outcomes["-[LibTests.ATests testCrashes]"] == .failed)  // a failed test stays failed
    #expect(outcomes["-[LibTests.BTests testPasses]"] == .passed)  // and no printed line makes one fail
    #expect(outcomes["-[LibTests.Gone testNever]"] == nil)  // or adds one
    #expect(outcomes["NewTests/free()"] == .passed)
    #expect(outcomes["NewTests.Second/same()"] == .passed)
    #expect(outcomes.count == 9)
  }

  @Test func aLinkWhereAReportShouldBeIsNotFollowed() throws {
    let folder = try folder()
    defer { try? FileManager.default.removeItem(at: folder) }
    let elsewhere = folder.appendingPathComponent("elsewhere.xml")
    try Data(Self.xctest.utf8).write(to: elsewhere)
    let path = folder.appendingPathComponent("run.xml")
    try FileManager.default.createSymbolicLink(at: path, withDestinationURL: elsewhere)
    let report = TestReport.read(at: path, console: "")
    #expect(report.read.isEmpty)
    #expect(report.unusable[.xctest] != nil)
  }
}
