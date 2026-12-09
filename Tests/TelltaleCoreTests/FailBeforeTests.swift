import Foundation
import Testing

@testable import TelltaleCore

@Suite struct FailBeforeCompareTests {
  private let with = TestLogTests.baseline
  private func compare(_ without: String, status: Int32 = 0, touched: [FailBeforeRun.TouchedTests] = [])
    -> (result: FailBeforeReport.Result, reason: String?, failed: [String], cutShort: [String], notRun: Int)
  {
    FailBeforeRun.compare(with: with, without: TestLog.parse(without), withoutStatus: status, touched: touched)
  }
  private func file(_ module: String, _ text: String?) -> FailBeforeRun.TouchedTests {
    .init(module: module, file: "Tests/\(module)/Some.swift", text: text)
  }

  @Test func aTestThatFailsWithoutTheChangeNoticesIt() {
    let found = compare(TestLogTests.run(lower: "failed"), status: 1)
    #expect(found.result == .testsNotice)
    #expect(found.failed == ["-[LibTests.LibTests testLower]"])
    #expect(found.cutShort.isEmpty)
    #expect(found.notRun == 0)
  }

  @Test func aTestCutShortNoticesItAndTheRestOfItsProcessIsNotRun() {
    // The process dies in testPick. The log is cut there, so nothing after it in that process is named.
    let found = compare(TestLogTests.run(pickFinishes: false), status: 1)
    #expect(found.result == .testsNotice)
    #expect(found.failed.isEmpty)
    #expect(found.cutShort == ["-[LibCrashTests.LibCrashTests testPick]"])
    #expect(found.notRun == 0)

    let cutEarlier = TestLogTests.run(pickFinishes: false).replacingOccurrences(of: "testPick]' started", with: "testOther]' started")
    let other = compare(cutEarlier, status: 1)
    #expect(other.result == .notDeterminable)  // what was cut short is not a test of the run with the change
    #expect(other.notRun == 1)
  }

  @Test func aWholeRunThatPassesIsNoTestNotices() {
    #expect(compare(TestLogTests.run()).result == .noTestNotices)
  }

  @Test func aRunThatIsNotWholeIsNeverNoTestNotices() {
    // A test of the run with the change is missing, and nothing failed.
    let found = compare(TestLogTests.run(pickStarts: false))
    #expect(found.result == .notDeterminable)
    #expect(found.notRun == 1)
    #expect(compare(TestLogTests.run(), status: 1).result == .notDeterminable)  // every test passed, and the command did not
    let substituted = TestLogTests.run().replacingOccurrences(of: "testCountUp", with: "testSubstitute")
    #expect(compare(substituted).result == .notDeterminable)
  }

  @Test func aWitnessNeedsATestCommandThatFailed() {
    // A test printed a line that reads like the runner's start of it, and then passed. The command ended well.
    let spoofed = TestLogTests.run().replacingOccurrences(
      of: "Test Case '-[LibTests.LibTests testLower]' started.",
      with: "Test Case '-[LibTests.LibTests testLower]' started.\nnote: Test Case '-[LibTests.LibTests testGone]' started.")
    #expect(compare(spoofed).result != .testsNotice)
    // A failed line in the log of a command that ended with status 0 is not believed either.
    let found = compare(TestLogTests.run(lower: "failed"), status: 0)
    #expect(found.result == .notDeterminable)
    #expect(found.failed == ["-[LibTests.LibTests testLower]"])
  }

  @Test func aStartPrintedTwiceDoesNotMakeAFinishedTestCutShort() {
    let twice = TestLogTests.run().replacingOccurrences(
      of: "Test Case '-[LibTests.LibTests testLower]' started.",
      with: "Test Case '-[LibTests.LibTests testLower]' started.\nseen: Test Case '-[LibTests.LibTests testLower]' started.")
    #expect(TestLog.parse(twice).unfinished.isEmpty)
    #expect(compare(twice, status: 1).cutShort.isEmpty)
  }

  @Test func aChangeToTestsThatDidNotRunIsNeverNoTestNotices() {
    let lower = "final class LibTests: XCTestCase {\n  func testLower() {}\n  // func testOld() {}\n}"
    #expect(compare(TestLogTests.run(), touched: [file("LibTests", lower)]).result == .noTestNotices)

    // Another test of the file ran, and the one the file also defines did not: a filter left it out.
    let more = lower + "\nextension LibTests {\n  func testLeftOut() {}\n  func testGeneric<T>(_ x: T) {}\n}"
    let leftOut = compare(TestLogTests.run(), touched: [file("LibTests", more)])
    #expect(leftOut.result == .notDeterminable)
    #expect(leftOut.reason?.contains("testLeftOut") == true)

    // No test of the target ran at all.
    let other = compare(TestLogTests.run(), touched: [file("OtherTests", "func testOther() {}")])
    #expect(other.result == .notDeterminable)
    // A file of the target that defines no test, such as a fixture: some test of the target has to have passed.
    #expect(compare(TestLogTests.run(), touched: [file("LibTests", nil)]).result == .noTestNotices)
    #expect(compare(TestLogTests.run(), touched: [file("OtherTests", nil)]).result == .notDeterminable)
    // Swift Testing: the console does not say which module a test is in.
    #expect(compare(TestLogTests.run(), touched: [file("LibTests", "@Test func totals() {}")]).result == .notDeterminable)
  }

  @Test func aTestOfTheSameNameInAnotherTypeDoesNotStandIn() {
    // The file changes LibTests.testLower. Only Other.testLower ran, of the same module.
    let other = TestLog.parse(TestLogTests.run().replacingOccurrences(of: "LibTests.LibTests testLower", with: "LibTests.Other testLower"))
    let touched = [file("LibTests", "final class LibTests: XCTestCase {\n  func testLower() {}\n}")]
    let found = FailBeforeRun.compare(with: other, without: other, withoutStatus: 0, touched: touched)
    #expect(found.result == .notDeterminable)
    #expect(found.reason?.contains("testLower") == true)
    #expect(FailBeforeRun.compare(with: with, without: with, withoutStatus: 0, touched: touched).result == .noTestNotices)
  }

  @Test func aNameThatBothPassedAndFailedWithoutTheChangeIsNoWitness() {
    // testLower fails. It also prints a line that says testCountUp failed, and testCountUp passed.
    let printed = TestLogTests.run(lower: "failed").replacingOccurrences(
      of: "Test Case '-[LibTests.LibTests testLower]' started.",
      with: "Test Case '-[LibTests.LibTests testLower]' started.\nTest Case '-[LibTests.LibTests testCountUp]' failed (0.000 seconds).")
    let found = compare(printed, status: 1)
    #expect(found.result == .testsNotice)
    #expect(found.failed == ["-[LibTests.LibTests testLower]"])
  }

  @Test func aTestThatWasSkippedDidNotRun() {
    let skipped = TestLogTests.run().replacingOccurrences(
      of: "Test Case '-[LibTests.LibTests testLower]' passed (0.000 seconds).",
      with: "Test Case '-[LibTests.LibTests testLower]' skipped (0.000 seconds).")
    let found = FailBeforeRun.compare(
      with: TestLog.parse(skipped), without: TestLog.parse(skipped), withoutStatus: 0,
      touched: [file("LibTests", "func testLower() {}")])
    #expect(found.result == .notDeterminable)
    #expect(found.reason?.contains("testLower") == true)
  }

  @Test func twoTestsOfOneNameWithDifferentOutcomesAreNeverNoTestNotices() {
    // A.shared() passes and B.shared() is disabled; without the change it is the other way round. The logs read the same.
    let log = TestLog.parse(
      """
      Test run started.
      Test shared() passed after 0.001 seconds.
      Test shared() skipped.
      Test run with 2 tests in 2 suites passed after 0.001 seconds.
      """)
    let found = FailBeforeRun.compare(with: log, without: log, withoutStatus: 0, touched: [])
    #expect(found.result == .notDeterminable)
    #expect(found.reason?.contains("shared()") == true)
  }

  @Test func readsTheTestsATouchedFileDefines() {
    let touched = FailBeforeRun.TouchedTests(
      module: "M", file: "Tests/M/T.swift",
      text: "  func testOne() {}\n\tfunc testTwo<T>(_ x: T) {}\n  // func testCommented() {}\n  func helper() {}\n  func test() async throws {}")
    #expect(touched.functions.map(\.name) == ["testOne", "testTwo", "test"])
    #expect(touched.functions.allSatisfy { $0.type == nil })
    #expect(!touched.usesSwiftTesting)
    let typed = FailBeforeRun.TouchedTests(
      module: "M", file: "Tests/M/T.swift",
      text: "final class First: XCTestCase {\n  func testA() {}; func testB() {}\n}\nextension Outer.Second {\n  func testA() {}\n}")
    #expect(typed.functions.map { "\($0.type ?? "-").\($0.name)" } == ["First.testA", "First.testB", "Second.testA"])
    #expect(typed.names(of: typed.functions[0]).exact == "-[M.First testA]")
    #expect(FailBeforeRun.TouchedTests(module: "M", file: "f", text: "@Suite struct S {}").usesSwiftTesting)
    #expect(FailBeforeRun.TouchedTests(module: "M", file: "f", text: nil).functions.isEmpty)
  }

  @Test func aNameThatAlsoStandsForATestThatDidNotPassIsNoWitness() {
    let with = TestLog.parse(
      """
      Test run started.
      Test same() passed after 0.001 seconds.
      Test same() skipped.
      Test run with 2 tests in 2 suites passed after 0.001 seconds.
      """)
    let without = TestLog.parse(
      """
      Test run started.
      Test same() failed after 0.001 seconds with 1 issue.
      Test same() skipped.
      Test run with 2 tests in 2 suites failed after 0.001 seconds with 1 issue.
      """)
    let found = FailBeforeRun.compare(with: with, without: without, withoutStatus: 1, touched: [])
    #expect(found.result == .notDeterminable)
    #expect(found.failed.isEmpty)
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
    // With a test target at the root, a file that is nobody's source or resource and in nobody's folder may be its fixture.
    #expect(layout.ownership(of: "fixture.txt") == .unclear)
    #expect(layout.ownership(of: "Sources/Lib/Lib.swift") == .notTests)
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
    #expect(layout.ownership(of: "other.txt") == .unclear)
    // Without a test target at the root, a file that is nobody's is not the tests'.
    let plain = try PackageLayout(
      describeJSON: Data(#"{"targets":[{"name":"Lib","type":"library","path":"Sources/Lib","sources":["Lib.swift"]}]}"#.utf8))
    #expect(plain.ownership(of: "other.txt") == .notTests)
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
    report.tests = .init(withTheChange: 5, passedWithTheChange: 5, failWithoutIt: ["-[A.B c]"], cutShortWithoutIt: [], notRunWithoutIt: 2)
    #expect(try JSONDecoder().decode(FailBeforeReport.self, from: report.json()) == report)
    let summary = report.summary()
    #expect(summary.contains("The tests notice the change."))
    #expect(summary.contains("-[A.B c]"))
    #expect(summary.contains("2 did not run"))
  }
}
