import Foundation
import Testing

@testable import TelltaleCore

@Suite struct FailBeforeCompareTests {
  private let with = TestLogTests.baseline
  private func compare(_ without: String, status: Int32 = 0, touched: Set<String> = [])
    -> (result: FailBeforeReport.Result, reason: String?, failed: [String], cutShort: [String], notRun: Int)
  {
    FailBeforeRun.compare(with: with, without: TestLog.parse(without), withoutStatus: status, touchedTestTargets: touched)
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

  @Test func aChangeToTestsThatDidNotRunIsNeverNoTestNotices() {
    #expect(compare(TestLogTests.run(), touched: ["LibTests"]).result == .noTestNotices)
    let found = compare(TestLogTests.run(), touched: ["LibTests", "OtherTests"])
    #expect(found.result == .notDeterminable)
    #expect(found.reason?.contains("OtherTests") == true)
    // A target's name is its module's, with what is not a letter, a digit or `_` replaced.
    #expect(compare(TestLogTests.run(), touched: ["Lib-Tests"]).result == .notDeterminable)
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
    let found = FailBeforeRun.compare(with: with, without: without, withoutStatus: 1, touchedTestTargets: [])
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

  @Test func aFileInATestTargetsFolderIsTheTests() throws {
    let layout = try PackageLayout(
      describeJSON: Data(
        #"""
        {"targets":[{"name":"Lib","type":"library","path":"Sources/Lib","sources":["Lib.swift"]},
        {"name":"LibTests","type":"test","path":"Tests/LibTests","sources":["LibTests.swift"]}]}
        """#.utf8))
    #expect(layout.testTarget(of: "Tests/LibTests/LibTests.swift") == "LibTests")
    #expect(layout.testTarget(of: "Tests/LibTests/Fixtures/input.json") == "LibTests")
    #expect(layout.testTarget(of: "Tests/LibTestsExtra/X.swift") == nil)
    #expect(layout.testTarget(of: "Sources/Lib/Lib.swift") == nil)
  }

  /// A repository with two commits: `base`, and a change that edits one file, adds one and deletes one.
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

  @Test func putsBackExactlyWhatItIsTold() throws {
    let (git, base) = try repository()
    defer { try? FileManager.default.removeItem(at: git.directory) }
    let head = try git.commit("HEAD")
    let changes = try git.changedPaths(from: base, to: head)
    // A rename is a deletion and an addition.
    #expect(
      changes.map { "\($0.status) \($0.path)" }.sorted() == [
        "A Sources/Added.swift", "A Sources/New Name.swift", "D Sources/Old Name.swift", "M Sources/Edited.swift",
      ])

    try git.putBack(changes.filter { $0.path != "Sources/Added.swift" }, to: base)
    #expect(try git.pathsDiffering(from: head) == ["Sources/Edited.swift", "Sources/New Name.swift", "Sources/Old Name.swift"])
    let read = { try String(contentsOf: git.directory.appendingPathComponent($0), encoding: .utf8) }
    #expect(try read("Sources/Edited.swift") == "before\n")
    #expect(try read("Sources/Old Name.swift") == "moved\n")
    #expect(try read("Sources/Added.swift") == "new\n")  // not asked for, so left as the change has it
    #expect(!FileManager.default.fileExists(atPath: git.directory.appendingPathComponent("Sources/New Name.swift").path))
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
