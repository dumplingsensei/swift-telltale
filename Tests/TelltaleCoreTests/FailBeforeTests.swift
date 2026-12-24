import Foundation
import Testing

@testable import TelltaleCore

@Suite struct FailBeforeCompareTests {
  typealias Outcome = TestLog.Outcome
  static let lower = "-[LibTests.LibTests testLower]"
  static let countUp = "-[LibTests.LibTests testCountUp]"
  static let pick = "-[LibCrashTests.LibCrashTests testPick]"
  static let totals = "NewTests.Sums/totals()"

  /// The reports of a small package: three XCTest tests in two modules and one Swift Testing test.
  static func report(
    _ outcomes: [String: Outcome] = [:], without left: Set<String> = [],
    read: Set<TestReport.Library> = [.xctest, .swiftTesting]
  ) -> TestReport {
    var report = TestReport()
    report.read = read
    for name in [lower, countUp, pick, totals] where !left.contains(name) {
      report.cases.append(.init(name: name, outcome: outcomes[name] ?? .passed))
    }
    report.cases.sort()
    return report
  }

  private let with = FailBeforeCompareTests.report()
  private func compare(_ without: TestReport, status: Int32 = 0, touched: [FailBeforeRun.TouchedTests] = [])
    -> (result: FailBeforeReport.Result, reason: String?, failed: [String], notReported: Int)
  {
    FailBeforeRun.compare(with: with, without: without, withoutStatus: status, touched: touched)
  }
  private func file(_ module: String) -> FailBeforeRun.TouchedTests {
    .init(module: module, file: "Tests/\(module)/Some.swift")
  }
  /// The four tests of the small package, as `swift test list` would give them, and more if asked.
  private func listed(_ more: [String] = []) -> FailBeforeRun.Listed {
    .tests([Self.lower, Self.countUp, Self.pick, Self.totals] + more)
  }

  @Test func aTestThatFailsWithoutTheChangeNoticesIt() {
    let found = compare(Self.report([Self.lower: .failed, Self.totals: .failed]), status: 1)
    #expect(found.result == .testsNotice)
    #expect(found.failed == [Self.lower, Self.totals].sorted())
    #expect(found.notReported == 0)
  }

  @Test func aRunThatIsTheSameIsNoTestNotices() {
    #expect(compare(Self.report()).result == .noTestNotices)
  }

  @Test func aRunThatIsNotTheSameIsNeverNoTestNotices() {
    // A test of the run with the change is in no report, and nothing failed.
    let found = compare(Self.report(without: [Self.pick]))
    #expect(found.result == .notDeterminable)
    #expect(found.notReported == 1)
    #expect(compare(Self.report(), status: 1).result == .notDeterminable)  // every test passed, and the command did not
    var substituted = Self.report(without: [Self.countUp])
    substituted.cases.append(.init(name: "-[LibTests.LibTests testSubstitute]", outcome: .passed))
    substituted.cases.sort()
    #expect(compare(substituted).result == .notDeterminable)
    // A test that passed with the change and is skipped without it.
    #expect(compare(Self.report([Self.lower: .skipped])).result == .notDeterminable)
    // One more test than with the change.
    var more = Self.report()
    more.cases.append(.init(name: "-[LibTests.LibTests testNew]", outcome: .passed))
    #expect(compare(more).result == .notDeterminable)
  }

  @Test func aWitnessNeedsATestCommandThatFailed() {
    let found = compare(Self.report([Self.lower: .failed]), status: 0)
    #expect(found.result == .notDeterminable)
    #expect(found.failed == [Self.lower])
  }

  @Test func aTestThatFailsCountsThoughAnotherIsInNoReport() {
    // Swift Testing's process died and wrote no file. An XCTest test failed in a process of its own.
    let found = compare(Self.report([Self.lower: .failed], without: [Self.totals], read: [.xctest]), status: 1)
    #expect(found.result == .testsNotice)
    #expect(found.failed == [Self.lower])
    #expect(found.notReported == 1)
  }

  @Test func aReportThatIsGoneNamesNoTest() {
    // Swift Testing's process died, and no test of XCTest's failed.
    let gone = compare(Self.report(without: [Self.totals], read: [.xctest]), status: 1)
    #expect(gone.result == .notDeterminable)
    #expect(gone.reason?.contains("the report of Swift Testing's tests was not written") == true)
    #expect(gone.failed.isEmpty)
    #expect(gone.notReported == 1)

    var unread = Self.report(without: [Self.totals], read: [.xctest])
    unread.unusable[.swiftTesting] = "it is not well-formed XML"
    let found = compare(unread, status: 1)
    #expect(found.result == .notDeterminable)
    #expect(found.reason?.contains("cannot be read (it is not well-formed XML)") == true)

    // A report without the change that the run with it did not have.
    let fewer = FailBeforeRun.compare(
      with: Self.report(without: [Self.totals], read: [.xctest]), without: Self.report(without: [Self.totals]), withoutStatus: 0,
      touched: [])
    #expect(fewer.result == .notDeterminable)
  }

  @Test func aChangeToTestsThatDidNotRunIsNeverNoTestNotices() {
    func found(_ module: String, _ listed: FailBeforeRun.Listed) -> (result: FailBeforeReport.Result, reason: String?) {
      let found = FailBeforeRun.compare(with: with, without: with, withoutStatus: 0, touched: [file(module)], listed: listed)
      return (found.result, found.reason)
    }
    // Every test `swift test` lists for the touched target passed.
    #expect(found("LibTests", listed()).result == .noTestNotices)
    // Swift Testing's too: which tests a target has is not read from its files.
    #expect(found("NewTests", listed()).result == .noTestNotices)

    // The target has a test more, which did not run: a filter left it out.
    let leftOut = found("LibTests", listed(["-[LibTests.LibTests testLeftOut]", "-[OtherTests.OtherTests testElsewhere]"]))
    #expect(leftOut.result == .notDeterminable)
    #expect(leftOut.reason?.contains("1 of the 3 tests") == true)
    #expect(leftOut.reason?.contains("-[LibTests.LibTests testLeftOut]") == true)
    // A test of another target that did not run says nothing of this one.
    #expect(found("NewTests", listed(["-[LibTests.LibTests testLeftOut]"])).result == .noTestNotices)
    // A test of the same name in another type does not stand in.
    #expect(found("LibTests", listed(["-[LibTests.Other testLower]"])).reason?.contains("-[LibTests.Other testLower]") == true)
    // Listed twice and passed once: one did not pass.
    #expect(found("NewTests", listed([Self.totals])).reason?.contains("1 of the 2 tests") == true)

    // No test of the target is listed, the list could not be had, or it was not asked for.
    #expect(found("OtherTests", listed()).result == .notDeterminable)
    #expect(found("LibTests", .failed("swift test list ended with status 1")).reason?.contains("could not be listed") == true)
    #expect(found("LibTests", .notAsked).result == .notDeterminable)
    // With no test file touched, the list is not asked about.
    #expect(compare(Self.report()).result == .noTestNotices)
  }

  @Test func aTestThatWasSkippedDidNotRun() {
    let skipped = Self.report([Self.lower: .skipped])
    let found = FailBeforeRun.compare(with: skipped, without: skipped, withoutStatus: 0, touched: [file("LibTests")], listed: listed())
    #expect(found.result == .notDeterminable)
    #expect(found.reason?.contains("testLower") == true)
    // And it is no witness if it fails without the change: it did not pass with it.
    let fails = FailBeforeRun.compare(with: skipped, without: Self.report([Self.lower: .failed]), withoutStatus: 1, touched: [])
    #expect(fails.result == .notDeterminable)
    #expect(fails.failed.isEmpty)
  }

  @Test func aSkipTheConsoleTellsOfOnlyTakesATestOut() {
    // The files have testLower as passed. The console of the run with the change says it was skipped.
    var said = Self.report()
    said.saidSkipped = [Self.lower]
    // It is no witness.
    let fails = FailBeforeRun.compare(with: said, without: Self.report([Self.lower: .failed]), withoutStatus: 1, touched: [])
    #expect(fails.result == .notDeterminable)
    #expect(fails.failed.isEmpty)
    // A touched file's test that did not run is still caught. The console says the same in both runs
    // here, so that it is this check that answers.
    let touched = FailBeforeRun.compare(with: said, without: said, withoutStatus: 0, touched: [file("LibTests")], listed: listed())
    #expect(touched.result == .notDeterminable)
    #expect(touched.reason?.contains("did not pass with the change (the first is -[LibTests.LibTests testLower])") == true)
    // Another witness still counts, and the test taken out is not counted as missing.
    let other = FailBeforeRun.compare(
      with: said, without: Self.report([Self.lower: .failed, Self.pick: .failed]), withoutStatus: 1, touched: [])
    #expect(other.result == .testsNotice)
    #expect(other.failed == [Self.pick])
    // The files are alike. The console says of testLower in one run what it does not say in the other,
    // so the two runs are not known to be the same.
    let differs = FailBeforeRun.compare(with: said, without: Self.report(), withoutStatus: 0, touched: [])
    #expect(differs.result == .notDeterminable)
    #expect(differs.reason?.contains("testLower") == true)
    // Said in both, the test is out of those that count and the runs are alike.
    #expect(FailBeforeRun.compare(with: said, without: said, withoutStatus: 0, touched: []).result == .noTestNotices)
    var saidWithout = Self.report([Self.lower: .failed])
    saidWithout.saidSkipped = [Self.lower]  // never set by the tool for this run, and it would change nothing
    #expect(compare(saidWithout, status: 1).result == .testsNotice)
    // With every test taken out there is nothing that says anything.
    var all = Self.report()
    all.saidSkipped = [Self.lower, Self.countUp, Self.pick, Self.totals]
    #expect(FailBeforeRun.compare(with: all, without: Self.report(), withoutStatus: 0, touched: []).result == .notDeterminable)
  }

  @Test func whatTheConsoleSaysOfATestHasToBeTheSameInBothRuns() {
    func report(passed: Set<String> = [Self.lower, Self.countUp, Self.pick], skipped: Set<String> = []) -> TestReport {
      var report = Self.report()
      (report.saidPassed, report.saidSkipped) = (passed, skipped)
      return report
    }
    func result(_ with: TestReport, _ without: TestReport) -> FailBeforeReport.Result {
      FailBeforeRun.compare(with: with, without: without, withoutStatus: 0, touched: []).result
    }
    #expect(result(report(), report()) == .noTestNotices)
    // Without the change the test's process ended before the test did: the file has it as passed, and
    // XCTest never said so.
    #expect(result(report(), report(passed: [Self.countUp, Self.pick])) == .notDeterminable)
    // It skipped itself without the change.
    #expect(result(report(), report(passed: [Self.countUp, Self.pick], skipped: [Self.lower])) == .notDeterminable)
    // The same, and the run with the change prints that it was skipped: the two are still not alike.
    #expect(result(report(skipped: [Self.lower]), report(passed: [Self.countUp, Self.pick], skipped: [Self.lower])) == .notDeterminable)
    // A test that skips itself in both runs is alike in both.
    let skips = report(passed: [Self.countUp, Self.pick], skipped: [Self.lower])
    #expect(result(skips, skips) == .noTestNotices)
    // Neither console has XCTest's lines at all: alike.
    #expect(result(report(passed: []), report(passed: [])) == .noTestNotices)
    // What is said never makes a witness, and never unmakes one that passed with the change.
    var fails = Self.report([Self.lower: .failed])
    fails.saidPassed = [Self.lower, Self.countUp, Self.pick]
    let found = FailBeforeRun.compare(with: report(), without: fails, withoutStatus: 1, touched: [])
    #expect(found.result == .testsNotice)
    #expect(found.failed == [Self.lower])
  }

  @Test func knowsAFileWithTestCodeInIt() {
    // A class that tests inherit from, in a support library. A test declared beside the code.
    #expect(FailBeforeRun.holdsTestCode("import XCTest\nopen class SharedChecks: XCTestCase {\n  func testShared() {}\n}"))
    #expect(FailBeforeRun.holdsTestCode("import Testing\npublic func value() -> Int { 1 }\n@Test func inLibrary() {}"))
    #expect(FailBeforeRun.holdsTestCode("  @_exported import  XCTest"))
    #expect(FailBeforeRun.holdsTestCode("@testable @preconcurrency import Testing"))
    #expect(FailBeforeRun.holdsTestCode("import class XCTest.XCTestCase"))
    #expect(FailBeforeRun.holdsTestCode("#if canImport(XCTest)\nimport XCTest\n#endif"))
    // Wherever the language lets an import be: behind another on its line, with a comment or a line end
    // between its words, in backticks, with a word of access before it.
    for text in [
      "import Foundation; import XCTest", "import /* the framework */ XCTest", "import\n  XCTest", "import `XCTest`",
      "public import class XCTest.XCTestCase", "internal import Testing", "import class\n  XCTest.XCTestCase",
    ] { #expect(FailBeforeRun.holdsTestCode(text), "\(text)") }
    // An Objective-C file imports XCTest in its own ways.
    #expect(FailBeforeRun.holdsTestCode("@import XCTest;\n@implementation RootChecks\n@end"))
    #expect(FailBeforeRun.holdsTestCode("#import <XCTest/XCTest.h>"))
    #expect(FailBeforeRun.holdsTestCode("#include \"XCTest/XCTest.h\""))
    #expect(FailBeforeRun.isSourceCode("Sources/ObjCSupport/ObjCSupport.m") && FailBeforeRun.isSourceCode("Sources/Lib/Lib.swift"))
    #expect(!FailBeforeRun.isSourceCode("README.md") && !FailBeforeRun.isSourceCode("Fixtures/expected.txt"))
    // A file that only names one of them imports neither: in another word, a comment, a string or a
    // pattern, as the file that looks for test code has them.
    #expect(!FailBeforeRun.holdsTestCode("import Foundation\npublic func testing() -> Bool { true }\nlet importXCTestLater = 1"))
    #expect(!FailBeforeRun.holdsTestCode("import TestingSupport\nimport XCTestExtras\nstruct Suite {}"))
    #expect(!FailBeforeRun.holdsTestCode("// import XCTest\n/** See `XCTestCase` and `@Test`. */\npublic let limit = 3"))
    #expect(!FailBeforeRun.holdsTestCode("let said = \"it names XCTest or Testing in an import\"\nif canImport(XCTest) {}\nlet reimportXCTest = 1"))
    #expect(!FailBeforeRun.holdsTestCode("important XCTest\nlet x = module.import XCTest"))
    // Taken for an import, though it is none: a file is rather taken for test code than missed.
    #expect(FailBeforeRun.holdsTestCode("let template = \"\"\"\n  import XCTest\n  \"\"\""))
    #expect(!FailBeforeRun.holdsTestCode("line.contains(#/\\bXCTestCase\\b|@Test\\b|@Suite\\b/#)"))
  }

  @Test func aTestXCTestSaidNothingOfIsNotKnownToHaveRun() {
    // SwiftPM writes a passing entry for a test it asked XCTest for and XCTest did not find: a test case
    // class nested in a type. The console of neither run has a line for it.
    var report = Self.report()
    (report.consoleRead, report.saidPassed) = (true, [Self.countUp, Self.pick])
    let found = FailBeforeRun.compare(with: report, without: report, withoutStatus: 0, touched: [])
    #expect(found.result == .notDeterminable)
    #expect(found.reason?.contains("testLower") == true)
    // Said to have passed or to have been skipped, in both runs alike, it is as any other test.
    report.saidSkipped = [Self.lower]
    #expect(FailBeforeRun.compare(with: report, without: report, withoutStatus: 0, touched: []).result == .noTestNotices)
    // It does not unmake a witness.
    var fails = Self.report([Self.pick: .failed])
    (fails.consoleRead, fails.saidPassed) = (true, [Self.countUp])
    report.saidSkipped = []
    #expect(FailBeforeRun.compare(with: report, without: fails, withoutStatus: 1, touched: []).result == .testsNotice)
  }

  @Test func twoEntriesOfOneNameAreCountedAsTwo() {
    // Swift Testing gives two functions that differ in their parameters' types one name.
    let twice = "NewTests.Sums/same(_:)"
    func report(_ outcomes: [Outcome]) -> TestReport {
      var report = Self.report()
      report.cases += outcomes.map { .init(name: twice, outcome: $0) }
      report.cases.sort()
      return report
    }
    // Both passed with the change and one fails without it: some test of that name notices it.
    let one = FailBeforeRun.compare(with: report([.passed, .passed]), without: report([.failed, .passed]), withoutStatus: 1, touched: [])
    #expect(one.result == .testsNotice)
    #expect(one.failed == [twice])
    // One entry with the change and two without it, both failed: which is the one that passed is not known.
    let more = FailBeforeRun.compare(with: report([.passed]), without: report([.failed, .failed]), withoutStatus: 1, touched: [])
    #expect(more.result == .notDeterminable)
    #expect(more.failed.isEmpty)
    // Two with the change and one without it: one is missing, and the other's failure is no witness.
    let fewer = FailBeforeRun.compare(with: report([.passed, .passed]), without: report([.failed]), withoutStatus: 1, touched: [])
    #expect(fewer.failed.isEmpty)
    #expect(fewer.notReported == 1)
    // Both missing are two missing.
    #expect(FailBeforeRun.compare(with: report([.passed, .passed]), without: Self.report(), withoutStatus: 0, touched: []).notReported == 2)
    // One of the two did not pass with the change. One failure without it can be that one's: no witness.
    let mixed = FailBeforeRun.compare(with: report([.passed, .skipped]), without: report([.failed, .skipped]), withoutStatus: 1, touched: [])
    #expect(mixed.failed.isEmpty)
    // Nor do two failures make one. If the tests are the same in both runs the one that passed fails, and
    // two runs of as many entries are not known to be of the same tests.
    let both = FailBeforeRun.compare(with: report([.passed, .skipped]), without: report([.failed, .failed]), withoutStatus: 1, touched: [])
    #expect(both.result == .notDeterminable)
    #expect(both.failed.isEmpty)
    // Such a name gone from the reports: the one that passed is counted as in no report.
    #expect(FailBeforeRun.compare(with: report([.passed, .skipped]), without: Self.report(), withoutStatus: 0, touched: []).notReported == 1)
    #expect(FailBeforeRun.compare(with: report([.passed, .skipped]), without: report([.passed]), withoutStatus: 0, touched: []).notReported == 1)
  }

  @Test func twoTestsOfOneNameWithDifferentOutcomesAreNeverNoTestNotices() {
    var twice = Self.report()
    twice.cases.append(.init(name: Self.totals, outcome: .skipped))
    twice.cases.sort()
    let found = FailBeforeRun.compare(with: twice, without: twice, withoutStatus: 0, touched: [])
    #expect(found.result == .notDeterminable)
    #expect(found.reason?.contains("totals()") == true)

    // Such a name is no witness either: one of its two did not pass with the change.
    var without = Self.report([Self.totals: .failed])
    without.cases.append(.init(name: Self.totals, outcome: .skipped))
    #expect(FailBeforeRun.compare(with: twice, without: without, withoutStatus: 1, touched: []).failed.isEmpty)
    // Nor is a name that has more entries without the change than with it.
    var both = Self.report([Self.lower: .failed])
    both.cases.append(.init(name: Self.lower, outcome: .passed))
    #expect(compare(both, status: 1).failed.isEmpty)
  }

  @Test func readsTheTestsSwiftTestLists() throws {
    // As Swift 6.4.2 prints them, with a line that is no test's.
    let output = """
      ReproTests.PlainTests/testPlain
      ReproTests.EndToEnd.Checks/testNested
      OtherTests.OtherTests/test🚀
      ReproTests.Sums/Inner/deep()
      ReproTests.Sums/adds()
      ReproTests.Sums/each(_:)
      ReproTests.free()
      NewTests.First/extra()/NewTests.swift:5:4
      Only_Testing.`path/name`()
      Only_Testing.`Suite 1.0`/`a.b`(_:)/Only.swift:9:4
      warning: something else
      """
    #expect(
      FailBeforeRun.tests(inList: output) == [
        "-[ReproTests.PlainTests testPlain]", "-[ReproTests.EndToEnd.Checks testNested]", "-[OtherTests.OtherTests test🚀]",
        "ReproTests.Sums.Inner/deep()", "ReproTests.Sums/adds()", "ReproTests.Sums/each(_:)", "ReproTests/free()",
        "NewTests.First/extra()", "Only_Testing/`path/name`()", "Only_Testing.`Suite 1.0`/`a.b`(_:)",
      ])
    // The names are those a report gives: the list and the report of one run have to meet.
    let swiftTesting = "<testsuites><testsuite tests=\"2\" failures=\"0\" skipped=\"0\">"
      + "<testcase classname=\"ReproTests.Sums.Inner\" name=\"deep()\"/><testcase classname=\"ReproTests\" name=\"free()\"/></testsuite></testsuites>"
    #expect(try TestReport.cases(inXUnit: Data(swiftTesting.utf8), of: .swiftTesting).map(\.name) == ["ReproTests.Sums.Inner/deep()", "ReproTests/free()"])
  }

  @Test func theListIsOfEveryTest() {
    #expect(
      FailBeforeRun.listArguments(["--traits", "A,B", "--filter", "^(HeapTests)\\.", "--skip=Slow", "--skip", "X", "--verbose", "--filter=Y", "-j", "4"])
        == ["--traits", "A,B", "-j", "4"])
    // So would naming one test product of several.
    #expect(FailBeforeRun.listArguments(["--test-product", "LibTests", "--test-product=NewTests", "-c", "debug"]) == ["-c", "debug"])
    // A switch that turns a test library off would take its tests out of the list.
    #expect(FailBeforeRun.listArguments(["--disable-swift-testing", "--enable-xctest", "--no-enable-swift-testing", "-c", "release"]) == ["-c", "release"])
    // A flag for the compiler is kept, whatever it reads like.
    #expect(FailBeforeRun.listArguments(["-Xswiftc", "-v", "-v", "-Xswiftc", "--filter"]) == ["-Xswiftc", "-v", "-Xswiftc", "--filter"])
  }

  @Test func theTestsAreRunOneProcessAtATimeWithAReport() {
    let arguments = FailBeforeRun.runnerArguments(report: URL(fileURLWithPath: "/w/with.xml"))
    #expect(arguments == ["--parallel", "--num-workers", "1", "--xunit-output", "/w/with.xml"])
    #expect(MutantsOptions.refusedArgument(in: ["--no-parallel"]) == "--no-parallel")
    #expect(MutantsOptions.refusedArgument(in: ["--filter", "X", "--xunit-output=/x.xml"]) == "--xunit-output=/x.xml")
    #expect(MutantsOptions.refusedArgument(in: ["--num-workers", "8"]) == "--num-workers")
    // `swift test` reads more arguments from a file named so, after these have been looked at.
    #expect(MutantsOptions.refusedArgument(in: ["--filter", "X", "@flags.args"]) == "@flags.args")
    #expect(MutantsOptions.refusedArgument(in: ["-qq"]) == "-qq")
    #expect(MutantsOptions.refusedArgument(in: ["-vq"]) == "-vq")
    // `l` lists the tests and runs none, alone or in a run of short flags.
    for flags in ["-l", "-vl", "-ql", "-lv", "-vls", "--show-codecov-path", "--show-code-coverage-path"] { #expect(MutantsOptions.refusedArgument(in: [flags]) == flags) }
    // A flag for the linker or the compiler is not one of `swift test`'s, whatever it reads like.
    #expect(MutantsOptions.refusedArgument(in: ["-Xlinker", "-l", "-Xlinker", "c", "-Xswiftc", "-q"]) == nil)
    #expect(MutantsOptions.refusedArgument(in: ["-Xlinker", "-lz", "--filter=@Suite|Other", "--disable-swift-testing"]) == nil)
    #expect(MutantsOptions.refusedArgument(in: ["-Xswiftc", "@flags.args"]) == "@flags.args")
    // One argument is the other tool's, and the next is `swift test`'s again.
    #expect(MutantsOptions.refusedArgument(in: ["-Xswiftc", "-Xfrontend", "--show-codecov-path"]) == "--show-codecov-path")
    #expect(MutantsOptions.refusedArgument(in: ["-Xswiftc", "-Xfrontend", "--no-parallel"]) == "--no-parallel")
    #expect(MutantsOptions.refusedArgument(in: ["-Xfake", "-l"]) == "-l")
    // A `-v` for the compiler is not a verbosity of `swift test`, which is then still asked to name each test.
    #expect(MutantsOptions.own(["-Xswiftc", "-v", "--filter", "X", "-Xswiftc", "-Xfrontend", "-v"]) == ["-Xswiftc", "--filter", "X", "-Xswiftc", "-v"])
    // Refused by fail-before alone, which runs the tests in a way `swift test` has for XCTest only.
    #expect(MutantsOptions.refusedArgument(in: ["--disable-xctest"]) == nil)
    #expect(MutantsOptions.refusedArgument(in: ["-v", "-Xswiftc", "-require-explicit-sendable", "-c", "release"]) == nil)
  }
}

@Suite struct FailBeforePiecesTests {
  @Test func knowsAManifestAtTheRootOnly() {
    #expect(FailBeforeRun.isManifest("Package.swift"))
    #expect(FailBeforeRun.isManifest("Package@swift-6.0.swift"))
    #expect(FailBeforeRun.isManifest("Package.resolved"))
    #expect(!FailBeforeRun.isManifest("Sources/Package.swift"))
    #expect(!FailBeforeRun.isManifest("Packages.swift"))
  }

  @Test func aFileBelongsToTheInnermostTargetItIsIn() throws {
    let layout = try PackageLayout(
      describeJSON: Data(
        #"""
        {"targets":[{"name":"Lib","c99name":"Lib","type":"library","path":"Sources/Lib","sources":["Lib.swift"]},
        {"name":"1-tests","c99name":"__tests","type":"test","path":"Tests/LibTests","sources":["LibTests.swift"]},
        {"name":"Support","c99name":"Support","type":"library","path":"Tests/LibTests/Support","sources":["S.swift"]},
        {"name":"RootTests","c99name":"RootTests","type":"test","path":".","sources":["Root/RootTests.swift"]}]}
        """#.utf8))
    #expect(layout.testTarget(of: "Tests/LibTests/LibTests.swift")?.module == "__tests")
    #expect(layout.testTarget(of: "Tests/LibTests/Fixtures/input.json")?.name == "1-tests")
    #expect(layout.testTarget(of: "Tests/LibTests/Support/S.swift") == nil)  // a library's source, in a folder of its own
    #expect(layout.testTarget(of: "Tests/LibTests/Support/notes.txt") == nil)  // the innermost target's, and it is not a test
    #expect(layout.testTarget(of: "Tests/LibTestsExtra/X.swift") == nil)
    #expect(layout.testTarget(of: "Sources/Lib/Lib.swift") == nil)  // not the root target's, which owns only its sources
    #expect(layout.testTarget(of: "Root/RootTests.swift")?.name == "RootTests")
    // A file that is nobody's source or resource and in nobody's folder is no target's, whatever it is for:
    // with a test target at the root it may be that target's fixture.
    #expect(layout.ownership(of: "fixture.txt") == .noTarget)
    #expect(layout.ownership(of: "Tests/LibTests/Fixtures/input.json") == .tests(try #require(layout.testTarget(of: "Tests/LibTests/LibTests.swift"))))
    #expect(layout.ownership(of: "Sources/Lib/Lib.swift") == .notTests)
    // A file's target, with the target's sources: where test code that the file is part of can be.
    #expect(layout.target(of: "Tests/LibTests/Support/S.swift")?.name == "Support")
    #expect(layout.target(of: "Sources/Lib/New.swift")?.name == "Lib")  // in the folder of one target only
    // In the folder of two targets and a source of neither: whose it is, is not known.
    #expect(layout.target(of: "Tests/LibTests/Support/New.swift") == nil)
    #expect(layout.target(of: "README.md") == nil)
  }

  @Test func aTargetIsLookedAtWithWhatItDependsOn() throws {
    // `Checks` has a class that inherits from one of `Base`, which imports XCTest. Two targets share a folder.
    let layout = try PackageLayout(
      describeJSON: Data(
        #"""
        {"targets":[{"name":"Lib","type":"library","path":"Sources/Lib","sources":["Lib.swift"]},
        {"name":"Base","type":"library","path":"Sources/Base","sources":["Root.swift"],"target_dependencies":["Lib"]},
        {"name":"Checks","type":"library","path":"Sources/Checks","sources":["Shared.swift"],"target_dependencies":["Base"]},
        {"name":"One","type":"library","path":"Shared","sources":["One.swift"]},
        {"name":"Other","type":"library","path":"Shared","sources":["Other.swift"]}]}
        """#.utf8))
    let checks = try #require(layout.target(of: "Sources/Checks/Shared.swift"))
    #expect(layout.withDependencies(checks).map(\.target) == ["Base", "Checks", "Lib"])
    #expect(layout.withDependencies(checks).first?.sources == ["Sources/Base/Root.swift"])
    #expect(layout.withDependencies(try #require(layout.target(of: "Sources/Lib/Lib.swift"))).map(\.target) == ["Lib"])
    #expect(layout.target(of: "Shared/One.swift")?.name == "One")
    #expect(layout.target(of: "Shared/Example.swift") == nil)
  }

  @Test func aResourceIsItsTargets() throws {
    let layout = try PackageLayout(
      describeJSON: Data(
        #"""
        {"path":"/p/Pkg","targets":[
        {"name":"Lib","c99name":"Lib","type":"library","path":"Sources/Lib","sources":["Lib.swift"]},
        {"name":"RootTests","c99name":"RootTests","type":"test","path":".","sources":["Root/RootTests.swift"],
         "resources":[{"path":"/p/Pkg/fixture.txt","rule":{"copy":{}}},{"path":"/p/Pkg/Fixtures","rule":{"copy":{}}}]}]}
        """#.utf8))
    #expect(layout.testTarget(of: "fixture.txt")?.name == "RootTests")
    #expect(layout.testTarget(of: "Fixtures/deep/input.json")?.name == "RootTests")
    #expect(layout.ownership(of: "other.txt") == .noTarget)
    // A file the change removed is not in the description of the package as it is now. With a test target
    // at the root it could have been that target's test file.
    #expect(layout.ownership(of: "Root/Gone.swift", removed: true) == .unclear)
    // A target at the root that is no test target: a file that is nobody's by the description is taken for
    // its own, as a header of it is, and as a source the change removed or renamed is.
    let atRoot = try PackageLayout(
      describeJSON: Data(
        #"""
        {"targets":[{"name":"CLib","type":"library","path":".","sources":["Implementation/lib.c"]},
        {"name":"LibTests","type":"test","path":"Tests/LibTests","sources":["LibTests.swift"]}]}
        """#.utf8))
    #expect(atRoot.ownership(of: "Headers/Lib.h") == .notTests)
    #expect(atRoot.ownership(of: "Implementation/Old.swift", removed: true) == .notTests)
    #expect(atRoot.ownership(of: "Tests/LibTests/Fixtures/a.txt") == .tests(try #require(atRoot.testTarget(of: "Tests/LibTests/LibTests.swift"))))
    // Both a test target and another at the root: not to be told.
    let both = try PackageLayout(
      describeJSON: Data(
        #"""
        {"targets":[{"name":"Lib","type":"library","path":".","sources":["Lib/Lib.swift"]},
        {"name":"RootTests","type":"test","path":".","sources":["Root/RootTests.swift"]}]}
        """#.utf8))
    #expect(both.ownership(of: "notes.txt") == .unclear)
    // Without a target at the root it is no target's, removed or not. A file in a library's folder is the library's.
    let plain = try PackageLayout(
      describeJSON: Data(#"{"targets":[{"name":"Lib","type":"library","path":"Sources/Lib","sources":["Lib.swift"]}]}"#.utf8))
    #expect(plain.ownership(of: "other.txt") == .noTarget)
    #expect(plain.ownership(of: "other.txt", removed: true) == .noTarget)
    #expect(plain.ownership(of: "Sources/Lib/CMakeLists.txt") == .notTests)
  }

  /// A repository with two commits: `base`, and a change that edits one file, adds one and renames one.
  private func repository() throws -> (git: Git, base: String) {
    let folder = FileManager.default.temporaryDirectory.appendingPathComponent("telltale-test-\(UUID().uuidString)")
    try FileManager.default.createDirectory(at: folder.appendingPathComponent("Sources"), withIntermediateDirectories: true)
    let git = Git(directory: folder)
    func write(_ path: String, _ text: String) throws { try Data(text.utf8).write(to: folder.appendingPathComponent(path)) }
    _ = try git.text("init", "--quiet")
    try write("Sources/Kept.swift", "one\n")
    try write("Sources/Edited.swift", "before\n")
    try write("Sources/Old Name.swift", "moved\n")
    _ = try git.text("add", "--all")
    _ = try git.text("commit", "--quiet", "--no-gpg-sign", "-m", "base")
    let base = try git.commit("HEAD")
    try write("Sources/Edited.swift", "after\n")
    try write("Sources/Added.swift", "new\n")
    try FileManager.default.moveItem(
      at: folder.appendingPathComponent("Sources/Old Name.swift"), to: folder.appendingPathComponent("Sources/New Name.swift"))
    _ = try git.text("add", "--all")
    _ = try git.text("commit", "--quiet", "--no-gpg-sign", "-m", "change")
    return (git, base)
  }

  @Test func undoesExactlyThePathsItIsTold() throws {
    let (git, base) = try repository()
    defer { try? FileManager.default.removeItem(at: git.directory) }
    let head = try git.commit("HEAD")
    let changes = try git.changedPaths(from: base, to: head)
    // A rename is a deletion and an addition.
    #expect(
      changes.map { "\($0.status) \($0.path)" }.sorted() == [
        "A Sources/Added.swift", "A Sources/New Name.swift", "D Sources/Old Name.swift", "M Sources/Edited.swift",
      ])

    let paths = changes.map(\.path).filter { $0 != "Sources/Added.swift" }
    let undone = try git.commit(of: head, withPaths: paths, asAt: base)
    #expect(try git.pathsDiffering(from: head, to: undone) == ["Sources/Edited.swift", "Sources/New Name.swift", "Sources/Old Name.swift"])
    #expect(try git.entry("Sources/Edited.swift", at: undone)?.object == git.entry("Sources/Edited.swift", at: base)?.object)
    #expect(try git.entry("Sources/Old Name.swift", at: undone) != nil)
    #expect(try git.entry("Sources/New Name.swift", at: undone) == nil)
    #expect(try git.entry("Sources/Added.swift", at: undone) != nil)  // not asked for, so as the change has it
    #expect(try git.entry("Sources", at: undone) == nil)  // a folder is not an entry
    // A name at the root, by any case of its letters.
    #expect(try git.holdsAtRoot("sources", at: undone))
    #expect(try git.holdsAtRoot("SOURCES", at: undone))
    #expect(try !git.holdsAtRoot(".build", at: undone))
    // The folder the repository is checked out in was not touched.
    #expect(try git.commit("HEAD") == head)
    #expect(try git.uncommitted().isEmpty)
  }

  /// A package of a library and its tests, with a change to a manifest, a source, two tests and a file of no target, and
  /// a stand-in for `swift` that gives `describe` for the package's description and then runs `script`. Hands on what
  /// fail-before finds. Each of the files has the first text and then the second, and `added` only the second.
  private func found(
    _ script: String, describe: String = described, limit: TimeLimit? = nil, texts: [String] = ["one\n", "two\n"], added: [String] = []
  ) throws -> FailBeforeReport {
    let files = FileManager.default
    let folder = files.temporaryDirectory.resolvingSymlinksInPath().appendingPathComponent("telltale-test-\(UUID().uuidString)")
    let (project, swift) = (folder.appendingPathComponent("Made"), folder.appendingPathComponent("swift"))
    defer { try? files.removeItem(at: folder) }
    for path in ["Sources/Lib", "Tests/LibTests"] {
      try files.createDirectory(at: project.appendingPathComponent(path), withIntermediateDirectories: true)
    }
    try Data("#!/bin/sh\nif [ \"$1\" = package ]; then \(describe); exit; fi\n\(script)\n".utf8).write(to: swift)
    try files.setAttributes([.posixPermissions: 0o755], ofItemAtPath: swift.path)
    let git = Git(directory: project)
    _ = try git.text("init", "--quiet")
    for (index, text) in texts.enumerated() {
      for path in Self.changed + (index == 0 ? [] : added) { try Data(text.utf8).write(to: project.appendingPathComponent(path)) }
      _ = try git.text("add", "--all")
      _ = try git.text("commit", "--quiet", "--no-gpg-sign", "-m", "one")
    }
    var options = FailBeforeOptions(
      project: project, base: "HEAD^", swift: swift.path, testArguments: [], jobs: 1, work: folder.appendingPathComponent("work"))
    options.limit = limit
    return try FailBeforeRun(options: options).run()
  }

  private static let changed = [
    "Notes.txt", "Package.resolved", "Package.swift", "Sources/Lib/Lib.swift", "Tests/LibTests/A.swift", "Tests/LibTests/B.swift",
  ]

  private static let described = """
    echo '{"targets":[{"name":"Lib","type":"library","path":"Sources/Lib","sources":["Lib.swift"]},
    {"name":"LibTests","type":"test","path":"Tests/LibTests","sources":["A.swift","B.swift"]}]}'
    """

  /// The files kept, each with why, and what the receipt says of them.
  private func kept(_ report: FailBeforeReport) throws -> (files: [String], receipt: String) {
    let markdown = try Receipt(mutants: nil, failBefore: report).markdown().replacingOccurrences(of: "\n", with: " ")
    let from = try #require(markdown.range(of: "Kept: "))
    return (report.filesKept.map { "\($0.why) \($0.path)" }, markdown[from.lowerBound...].components(separatedBy: "  ")[0])
  }

  private static let manifests = ["manifest Package.resolved", "manifest Package.swift"]
  private static let manifestsAlone =
    "Kept: the manifests `Package.resolved` `Package.swift`. What changed in them is not judged here."

  @Test func whatWasKeptIsKnownWhereTheTestsFailWithTheChange() throws {
    let report = try found("exit 1")
    #expect(report.reason == "with the change, the project does not build or its tests do not pass (swift test ended with status 1)")
    #expect(report.filesPutBack.isEmpty && report.filesRemoved.isEmpty)
    let (files, said) = try kept(report)
    #expect(files == ["noTarget Notes.txt"] + Self.manifests + ["test Tests/LibTests/A.swift", "test Tests/LibTests/B.swift"])
    #expect(
      said == "Kept: the manifests `Package.resolved` `Package.swift`, and the test files `Tests/LibTests/A.swift` "
        + "`Tests/LibTests/B.swift`. What changed in them is not judged here.")
    #expect(
      report.summary().contains(
        "\nOf the 6 file(s) of the change none was undone: 1 to be undone, 0 not sorted, 4 kept as tests and manifests, and 1 kept as no target's.\n"))
  }

  @Test func theManifestsAreKnownWhereTheFilesWereNotSorted() throws {
    // No time at all, and a package that cannot be described.
    let none = try found("exit 1", limit: TimeLimit(seconds: 0))
    #expect(none.reason?.hasPrefix("no time was left for this check") == true)
    let undescribed = try found("exit 1", describe: "exit 1")
    #expect(undescribed.reason?.contains("(swift test ended with status 1)") == true)
    for report in [none, undescribed] {
      let (files, said) = try kept(report)
      #expect(files == Self.manifests && said == Self.manifestsAlone)
      #expect(
        report.summary().contains(
          "\nOf the 6 file(s) of the change none was undone: 0 to be undone, 4 not sorted, 2 kept as tests and manifests, and 0 kept as no target's.\n"))
    }
  }

  @Test func aFileThatStopsTheSortingDoesNotHideTheManifestsBehindIt() throws {
    // With a target of each kind at the root it is not to be told whose the first file is.
    let atRoot = """
      echo '{"targets":[{"name":"Lib","type":"library","path":".","sources":["Sources/Lib/Lib.swift"]},
      {"name":"LibTests","type":"test","path":".","sources":["Tests/LibTests/A.swift","Tests/LibTests/B.swift"]}]}'
      """
    let (files, said) = try kept(try found("exit 1", describe: atRoot))
    #expect(files == Self.manifests && said == Self.manifestsAlone)

    // A submodule among the files: what was sorted before it is there too, and each manifest once.
    let (git, base) = try repository()
    defer { try? FileManager.default.removeItem(at: git.directory) }
    let object = try #require(try git.entry("Sources/Kept.swift", at: "HEAD")).object
    for (mode, id, path) in [
      ("100644", object, "Package.resolved"), ("100644", object, "Package.swift"), ("160000", base, "Package@swift-5.9.swift"),
      ("160000", base, "Parts"), ("100644", object, "Zero/Package.swift"),
    ] { _ = try git.text("update-index", "--add", "--cacheinfo", "\(mode),\(id),\(path)") }
    _ = try git.text("commit", "--quiet", "--no-gpg-sign", "-m", "parts")
    let layout = try PackageLayout(describeJSON: Data(#"{"targets":[{"name":"Lib","type":"library","path":"Sources"}]}"#.utf8))
    let plan = try FailBeforeRun.plan(from: base, to: git.commit("HEAD"), git: git, layout: layout, checkout: git.directory)
    #expect(plan.stop == "the change touches a submodule, Package@swift-5.9.swift, which is not supported")
    #expect(plan.kept.map { "\($0.why) \($0.path)" } == Self.manifests + ["manifest Package@swift-5.9.swift"])
  }

  /// A stand-in's tests that pass, with a report of one test. In the copy without the change it runs `without` first.
  private static func passing(without: String = ":") -> String {
    """
    if [ "$2" = list ]; then echo 'LibTests.a()'; exit; fi
    case "$PWD" in */without/*) \(without);; esac
    mkdir -p .build && : > .build/Lib.swiftmodule
    echo '<testsuites><testsuite tests="1" failures="0" skipped="0"><testcase classname="LibTests" name="a()"/></testsuite></testsuites>' \
      > "${6%.xml}-swift-testing.xml"
    """
  }

  /// Every file of the change is in one of the five lists, and in one alone.
  private func eachInOneList(_ report: FailBeforeReport, _ changed: [String] = changed) -> Bool {
    let lists = [report.filesPutBack, report.filesRemoved, report.filesKept.map(\.path), report.filesToUndo ?? [], report.filesNotSorted ?? []]
    return lists.flatMap { $0 }.sorted() == changed.sorted()
  }

  /// What the two new lists are in the output's JSON: nil for a key that is not there.
  private func written(_ report: FailBeforeReport) throws -> (toUndo: [String]?, notSorted: [String]?) {
    let json = try #require(try JSONSerialization.jsonObject(with: report.json()) as? [String: Any])
    #expect(try JSONDecoder().decode(FailBeforeReport.self, from: report.json()).filesToUndo == report.filesToUndo)
    #expect(try JSONDecoder().decode(FailBeforeReport.self, from: report.json()).filesNotSorted == report.filesNotSorted)
    #expect(json["schema"] as? String == "telltale.failBefore/2")
    for key in ["filesToUndo", "filesNotSorted"] { #expect(json[key] == nil || (json[key] as? [String])?.isEmpty == false) }
    return (json["filesToUndo"] as? [String], json["filesNotSorted"] as? [String])
  }

  private static let lib = "Sources/Lib/Lib.swift"
  private static let notManifests = changed.filter { !$0.hasPrefix("Package") }

  @Test func eachFileIsInOneListWhereTheCheckEndsBeforeTheSorting() throws {
    let reports = [try found("exit 1", limit: TimeLimit(seconds: 0)), try found("exit 1", describe: "exit 1")]
    for report in reports {
      #expect(eachInOneList(report) && report.filesKept.count == 2)
      let (toUndo, notSorted) = try written(report)
      #expect(toUndo == nil && notSorted == Self.notManifests)
      #expect(report.summary().contains(" none was undone: 0 to be undone, 4 not sorted, 2 kept as tests and manifests, "))
    }
  }

  @Test func eachFileIsInOneListWhereAFileStopsTheSorting() throws {
    let (git, base) = try repository()
    defer { try? FileManager.default.removeItem(at: git.directory) }
    let object = try #require(try git.entry("Sources/Kept.swift", at: "HEAD")).object
    func commit(_ files: [(mode: String, id: String, path: String)]) throws -> FailBeforeRun.Plan {
      for (mode, id, path) in files { _ = try git.text("update-index", "--add", "--cacheinfo", "\(mode),\(id),\(path)") }
      _ = try git.text("commit", "--quiet", "--no-gpg-sign", "-m", "more")
      let layout = try PackageLayout(
        describeJSON: Data(
          #"""
          {"targets":[{"name":"Core","type":"library","path":"Core"},{"name":"Lib","type":"library","path":"Sources"},
          {"name":"LibTests","type":"test","path":"Tests"}]}
          """#.utf8))
      return try FailBeforeRun.plan(from: base, to: git.commit("HEAD"), git: git, layout: layout, checkout: git.directory)
    }
    let sources = ["Sources/Added.swift", "Sources/Edited.swift", "Sources/New Name.swift", "Sources/Old Name.swift"]
    let sorted = try commit([("100644", object, "Core/Core.swift"), ("100644", object, "Package.swift"), ("100644", object, "Tests/T.swift")])
    #expect(sorted.stop == nil && sorted.notSorted.isEmpty && sorted.undo == ["Core/Core.swift"] + sources)
    #expect(sorted.kept.map(\.path) == ["Package.swift", "Tests/T.swift"])
    // A submodule behind the first file, with a manifest, sources and a test behind it.
    let stopped = try commit([("160000", base, "Nested")])
    #expect(stopped.stop == "the change touches a submodule, Nested, which is not supported")
    #expect(stopped.undo == ["Core/Core.swift"] && stopped.kept.map { "\($0.why) \($0.path)" } == ["manifest Package.swift"])
    #expect(stopped.notSorted == ["Nested"] + sources + ["Tests/T.swift"])
    var report = FailBeforeReport(result: .notDeterminable, reason: stopped.stop, commit: "c", mergeBase: "b", testArguments: [])
    report.take(stopped)
    #expect(eachInOneList(report, ["Core/Core.swift", "Nested", "Package.swift"] + sources + ["Tests/T.swift"]))
    let (toUndo, notSorted) = try written(report)
    #expect(toUndo == ["Core/Core.swift"] && notSorted == stopped.notSorted)
    #expect(
      report.summary().contains(
        "\nOf the 8 file(s) of the change none was undone: 1 to be undone, 6 not sorted, 1 kept as tests and manifests, and 0 kept as no target's.\n"))
    // The first file stops it, by the package's description, and then the tests fail: the output is of that sorting.
    let atRoot = Self.described.replacingOccurrences(of: #""path":"[^"]*""#, with: #""path":".""#, options: .regularExpression)
    let first = try found("exit 1", describe: atRoot)
    #expect(try eachInOneList(first) && written(first) == (nil, Self.notManifests))
  }

  @Test func eachFileIsInOneListWhereTheCheckEndsBetweenTheSortingAndTheUndoing() throws {
    // Tests that fail with the change.
    let failing = try found("exit 1")
    // Test code in a library target, which is seen after a build.
    let inLibrary = try found(Self.passing(), texts: ["import XCTest\nlet a = 1\n", "import XCTest\nlet a = 2\n"])
    #expect(inLibrary.reason?.hasPrefix("the change touches Sources/Lib/Lib.swift, which is no test target's, and it names XCTest") == true)
    // Comments alone, for which nothing is built.
    let comments = try found("exit 1", texts: ["// one\n", "// two\n"])
    #expect(comments.reason == FailBeforeRun.commentsAlone)
    for report in [failing, inLibrary, comments] {
      #expect(report.result == .notDeterminable && eachInOneList(report) && report.filesKept.count == 5)
      let (toUndo, notSorted) = try written(report)
      #expect(toUndo == [Self.lib] && notSorted == nil)
      #expect(report.summary().contains(" none was undone: 1 to be undone, 0 not sorted, 4 kept as tests and manifests, and 1 kept as no target's.\n"))
    }
    // The receipt names the file, but not where the reason has said all there is to say of it.
    func said(_ report: FailBeforeReport) throws -> String {
      try Receipt(mutants: nil, failBefore: report).markdown().replacingOccurrences(of: "\n", with: " ")
    }
    #expect(try said(failing).contains("  Not undone, as the check ended before that: `Sources/Lib/Lib.swift`. Kept: the manifests "))
    #expect(try !said(comments).contains("Lib/Lib.swift") && said(comments).contains("  Kept: the manifests "))
  }

  @Test func eachFileIsInOneListOnceTheChangeWasUndone() throws {
    let new = "Sources/Lib/New.swift"
    let describe = Self.described.replacingOccurrences(of: #"["Lib.swift"]"#, with: #"["Lib.swift","New.swift"]"#)
    for (without, result) in [
      (":", FailBeforeReport.Result.noTestNotices), ("echo 'error: no' >&2; exit 1", .doesNotBuildWithoutIt), ("exit 1", .notDeterminable),
    ] {
      let report = try found(Self.passing(without: without), describe: describe, added: [new])
      #expect(report.result == result, "\(report.reason ?? "")")
      #expect(report.filesPutBack == [Self.lib] && report.filesRemoved == [new] && eachInOneList(report, Self.changed + [new]))
      let (toUndo, notSorted) = try written(report)
      #expect(toUndo == nil && notSorted == nil)
      #expect(!report.summary().contains("none was undone") && report.summary().contains("Of the 7 file(s) of the change: 1 put back and 1 removed, "))
      #expect(try !Receipt(mutants: nil, failBefore: report).markdown().contains("Not undone"))
    }
    // Nor is there a file to undo where there is none.
    let alone = Self.described.replacingOccurrences(of: #""path":"Sources/Lib""#, with: #""path":"Sources/Other""#)
    let nothing = try found("exit 1", describe: alone)
    #expect(nothing.reason?.hasSuffix("so there is nothing to undo") == true && eachInOneList(nothing))
    #expect(try written(nothing) == (nil, nil))
    #expect(nothing.summary().contains("\nOf the 6 file(s) of the change none was undone: 0 to be undone, 0 not sorted, "))
    // Where no file of the change is known no number is given.
    let unknown = FailBeforeReport(result: .notDeterminable, reason: "no", commit: "c", mergeBase: "b", testArguments: [])
    #expect(!unknown.summary().contains("of the change"))
  }

  @Test func anOutputOfBeforeTheTwoListsIsReadAsItWas() throws {
    let old = Data(
      #"""
      {"schema":"telltale.failBefore/2","result":"notDeterminable","reason":"no","commit":"c","mergeBase":"b","testArguments":[],"filesPutBack":[],
      "filesRemoved":[],"filesKept":[{"path":"Package.swift","why":"manifest"}],"buildErrors":[],
      "tests":{"withTheChange":0,"passedWithTheChange":0,"failWithoutIt":[],"notReportedWithoutIt":0}}
      """#.utf8)
    let report = try JSONDecoder().decode(FailBeforeReport.self, from: old)
    #expect(report.filesToUndo == nil && report.filesNotSorted == nil && report.filesKept.count == 1)
    #expect(try written(report) == (nil, nil))
    #expect(try kept(report).receipt == "Kept: the manifest `Package.swift`. What changed in it is not judged here.")
  }

  @Test func aLinkPutBackIsNotWrittenThrough() throws {
    // At the base `Fixture` is a link to a folder outside the repository. The change makes it a folder with a file.
    let outside = FileManager.default.temporaryDirectory.appendingPathComponent("telltale-test-\(UUID().uuidString)")
    try FileManager.default.createDirectory(at: outside, withIntermediateDirectories: true)
    try Data("keep me\n".utf8).write(to: outside.appendingPathComponent("child"))
    let folder = FileManager.default.temporaryDirectory.appendingPathComponent("telltale-test-\(UUID().uuidString)")
    try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
    defer {
      try? FileManager.default.removeItem(at: folder)
      try? FileManager.default.removeItem(at: outside)
    }
    let git = Git(directory: folder)
    _ = try git.text("init", "--quiet")
    try FileManager.default.createSymbolicLink(at: folder.appendingPathComponent("Fixture"), withDestinationURL: outside)
    _ = try git.text("add", "--all")
    _ = try git.text("commit", "--quiet", "--no-gpg-sign", "-m", "base")
    let base = try git.commit("HEAD")
    try FileManager.default.removeItem(at: folder.appendingPathComponent("Fixture"))
    try FileManager.default.createDirectory(at: folder.appendingPathComponent("Fixture"), withIntermediateDirectories: true)
    try Data("new\n".utf8).write(to: folder.appendingPathComponent("Fixture/child"))
    _ = try git.text("add", "--all")
    _ = try git.text("commit", "--quiet", "--no-gpg-sign", "-m", "change")
    let head = try git.commit("HEAD")

    let clone = try git.cloneWithoutCheckout(to: folder.appendingPathComponent("clone-of-it"))
    let paths = try clone.changedPaths(from: base, to: head).map(\.path)
    #expect(paths.sorted() == ["Fixture", "Fixture/child"])
    let undone = try clone.commit(of: head, withPaths: paths, asAt: base)
    #expect(try clone.entry("Fixture", at: undone)?.mode == "120000")
    try clone.checkOut(undone)
    #expect(try clone.uncommitted().isEmpty)
    // The link is back, and what it points to is as it was.
    #expect(try String(contentsOf: outside.appendingPathComponent("child"), encoding: .utf8) == "keep me\n")
  }

  @Test func aFileIsCheckedOutAsItsOwnCommitsSettingsSay() throws {
    // The change is to .gitattributes alone: the fixture goes from CRLF to LF in the folder, and its stored text is the same.
    let folder = FileManager.default.temporaryDirectory.appendingPathComponent("telltale-test-\(UUID().uuidString)")
    try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
    defer { try? FileManager.default.removeItem(at: folder) }
    let git = Git(directory: folder)
    func write(_ path: String, _ text: String) throws { try Data(text.utf8).write(to: folder.appendingPathComponent(path)) }
    _ = try git.text("init", "--quiet")
    try write(".gitattributes", "fixture.txt text eol=crlf\n")
    try write("fixture.txt", "one\ntwo\n")
    _ = try git.text("add", "--all")
    _ = try git.text("commit", "--quiet", "--no-gpg-sign", "-m", "base")
    let base = try git.commit("HEAD")
    try write(".gitattributes", "fixture.txt text eol=lf\n")
    _ = try git.text("add", "--all")
    _ = try git.text("commit", "--quiet", "--no-gpg-sign", "-m", "change")
    let head = try git.commit("HEAD")

    let clone = try git.cloneWithoutCheckout(to: folder.appendingPathComponent("clone-of-it"))
    let undone = try clone.commit(of: head, withPaths: [".gitattributes"], asAt: base)
    try clone.checkOut(undone)
    let fixture = try Data(contentsOf: clone.directory.appendingPathComponent("fixture.txt"))
    #expect(fixture == Data("one\r\ntwo\r\n".utf8))
  }

  @Test func readsACompilersErrorInAFileOfAnyKind() {
    let log = "/w/P/Sources/C/c.c:3:5: error: use of undeclared identifier 'x'\n/w/P/S.swift:1:1: error: no\n"
    #expect(Blame.errors(inBuildLog: log).map(\.path) == ["/w/P/S.swift"])
    #expect(Blame.errors(inBuildLog: log, swiftOnly: false).map(\.path) == ["/w/P/Sources/C/c.c", "/w/P/S.swift"])
  }

  @Test func theReportReadsBackTheSameAndSaysWhatItFound() throws {
    var report = FailBeforeReport(result: .testsNotice, commit: "c", mergeBase: "b", testArguments: ["--filter", "X"])
    report.filesPutBack = ["Sources/Lib/Lib.swift"]
    report.filesKept = [.init(path: "Tests/LibTests/LibTests.swift", why: "test")]
    report.tests = .init(withTheChange: 5, passedWithTheChange: 5, failWithoutIt: ["-[A.B c]"], notReportedWithoutIt: 2)
    #expect(report.schema == "telltale.failBefore/2")
    #expect(try JSONDecoder().decode(FailBeforeReport.self, from: report.json()) == report)
    let summary = report.summary()
    #expect(summary.contains("Tests fail without the change."))
    #expect(summary.contains("-[A.B c]"))
    #expect(summary.contains("2 are in no report"))
  }
}
