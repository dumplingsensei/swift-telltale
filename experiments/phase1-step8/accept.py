#!/usr/bin/env python3
"""Phase 1, step 8: run fail-before as it asks `swift test list` for a touched target's tests, and check ACCEPTANCE.md.

    swift build -j 4
    python3 experiments/phase1-step8/accept.py run unit printed-quiet printed-noticed printed-skip crash-xctest \\
        crash-swift-testing same-name skips-itself skips-without skips-without-printed exits-early \\
        split-declaration tests-in-library st-touched st-left-out odd-declarations nested-class st-switched-off \\
        inherited-in-support inherited-across-targets failing-with tests-not-run added-file tests-only one-left-out
    python3 experiments/phase1-step8/accept.py run 888 885 825 827          # about 1 to 2 min each
    python3 experiments/phase1-step8/accept.py run mutants-fixture mutants-early
    python3 experiments/phase1-step8/accept.py old                          # builds step 7's tool and runs it once
    python3 experiments/phase1-step8/accept.py check                        # writes acceptance.json and outputs/

It runs step 7's cases again, but for the one of an escape character, and four of its own, with the
runners of the steps before and a work folder of its own, .work/step8/accept/. `old` makes a worktree of
this repository at the commit step 7's tool was last merged at.
"""
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

spec = importlib.util.spec_from_file_location("step7", HERE.parent / "phase1-step7" / "accept.py")
step7 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(step7)
step6, step5, step3, words = step7.step6, step7.step5, step7.step3, step7.words

WORK = ROOT / ".work" / "step8" / "accept"
OLD_COMMIT = "688621d"  # main with step 7 and what followed it merged: the tool that reads a test file's text
OLD = ROOT / ".work" / "step8" / "old"
NEW = ["st-touched", "st-left-out", "odd-declarations", "nested-class", "st-switched-off", "inherited-in-support", "inherited-across-targets"]
PRINTED = [case for case in step7.PRINTED if case != "escape-in-message"] + NEW
REPORTS = [*step6.PRS, *PRINTED, *step6.MADE]
CASES = ["unit", *REPORTS, *step6.MUTANTS]
step7.WORK = step6.WORK = step3.WORK = step5.WORK = WORK
step7.PRINTED = step6.PRINTED = PRINTED
step7.REPORTS = step6.REPORTS = step3.REPORTS = REPORTS
step7.CASES = step6.CASES = step3.CASES = CASES
step6.OLD = OLD

EXTRA = "@Suite struct First {\n  @Test func extra() { #expect(twice(2) == 4) }"
ODD = """}
  func
    testSplit() { XCTAssertEqual(twice(3), 6) }
  func `testQuoted`() { XCTAssertEqual(twice(3), 6) }
  func /* note */ testNoted() { XCTAssertEqual(twice(3), 6) }
  func test🚀() { XCTAssertEqual(twice(3), 6) }
  @objc(testLegacy) func checkLegacy() { XCTAssertEqual(twice(3), 6) }
}"""
ODD_NAMES = ["testSplit", "testQuoted", "testNoted", "test🚀", "testLegacy"]
NESTED = "\nenum Outer {\n  final class Inner: XCTestCase {\n    func testNested() { XCTAssertEqual(twice(1), 2) }\n  }\n}\n"
step6.CHANGES.update({
    # L2. The change adds a Swift Testing test, and no test notices the change.
    "st-touched": {"Sources/Lib/Lib.swift": step6.UNUSED,
                   "Tests/NewTests/NewTests.swift": step6.NEW_TESTS.replace("@Suite struct First {", EXTRA)},
    # L4. Five tests declared in ways the reading of text missed.
    "odd-declarations": {"Sources/Lib/Lib.swift": step6.UNUSED,
                         "Tests/LibTests/LibTests.swift": step6.LIB_TESTS.replace("}\n}", ODD)},
    # L5. A test case class nested in a type.
    "nested-class": {"Sources/Lib/Lib.swift": step6.UNUSED, "Tests/LibTests/LibTests.swift": step6.LIB_TESTS + NESTED},
})
# L3. The change of L2, with a filter that runs one suite of the two.
step6.CHANGES["st-left-out"] = step6.CHANGES["st-touched"]
# Added after review. The change of L2, with Swift Testing switched off.
step6.CHANGES["st-switched-off"] = step6.CHANGES["st-touched"]
# Added after review. A support library with a test case class that a test target's class inherits from.
# One of its files imports XCTest. The test method is in another, which names neither XCTest nor Testing,
# and the change rewrites what that method expects.
SUPPORT_MANIFEST = step6.MANIFEST.replace(
    '.testTarget(name: "LibTests", dependencies: ["Lib"]),',
    '.target(name: "Support", dependencies: ["Lib"]),\n    .testTarget(name: "LibTests", dependencies: ["Lib", "Support"]),')
ROOT_CASE = """import XCTest
open class RootCase: XCTestCase {
  public func check(_ one: Int, _ other: Int) { XCTAssertEqual(one, other) }
}
"""
SHARED = "import Lib\nopen class SharedChecks: RootCase {\n  public func testShared() { check(twice(2), EXPECTED) }\n}\n"
LOCAL = step6.LIB_TESTS.replace("import Lib\n", "import Lib\nimport Support\n") + "final class LocalChecks: SharedChecks {}\n"
step7.BASES["inherited-in-support"] = {
    **step6.BASE, "Package.swift": SUPPORT_MANIFEST, "Sources/Support/Root.swift": ROOT_CASE,
    "Sources/Support/Shared.swift": SHARED.replace("EXPECTED", "5"), "Tests/LibTests/LibTests.swift": LOCAL}
step6.CHANGES["inherited-in-support"] = {"Sources/Support/Shared.swift": SHARED.replace("EXPECTED", "4")}
# Added after a second review. The same, with the class that imports XCTest in a target of its own, which
# the target with the test method depends on.
ACROSS_MANIFEST = step6.MANIFEST.replace(
    '.testTarget(name: "LibTests", dependencies: ["Lib"]),',
    '.target(name: "Base"),\n    .target(name: "Checks", dependencies: ["Lib", "Base"]),\n'
    '    .testTarget(name: "LibTests", dependencies: ["Lib", "Checks"]),')
ACROSS_SHARED = SHARED.replace("import Lib\n", "import Lib\nimport Base\n")
step7.BASES["inherited-across-targets"] = {
    **step6.BASE, "Package.swift": ACROSS_MANIFEST, "Sources/Base/Root.swift": ROOT_CASE,
    "Sources/Checks/Shared.swift": ACROSS_SHARED.replace("EXPECTED", "5"),
    "Tests/LibTests/LibTests.swift": LOCAL.replace("import Support\n", "import Checks\n")}
step6.CHANGES["inherited-across-targets"] = {"Sources/Checks/Shared.swift": ACROSS_SHARED.replace("EXPECTED", "4")}
step7.ARGUMENTS.update({
    "st-left-out": ["--filter", r"NewTests\.First"],
    "st-switched-off": ["--disable-swift-testing"],
    # Every test of the target but the five.
    "odd-declarations": ["--filter", r"LibTests\.(LibTests/test(Twice|Other)|PrintingTests/testPrints)$"],
})
summed = step6.summed
NOT_PASSED = "did not pass with the change"


def old():
    """L2: step 7's tool, built from its commit in a worktree, on the commit of st-touched."""
    if not OLD.exists():
        step3.git(ROOT, "worktree", "add", "--detach", str(OLD), OLD_COMMIT)
    subprocess.run(["swift", "build", "-j", "4"], cwd=OLD, check=True, capture_output=True)
    step6.run("st-touched", telltale=OLD / ".build" / "out" / "Products" / "Debug" / "telltale", label="old-st-touched")


def check_prs():
    counted = "-[BitCollectionsTests.BitSetCountedTests {}]"
    zip_tests = "-[ContainersTests.Container_SpanwiseZip_Tests {}]"
    prs = [step6.check_pr("888", "testsNotice", [zip_tests.format("test_earlyExitWithinSpan"), zip_tests.format("test_spanLayouts")], 58),
           step6.check_pr("885", "testsNotice", [counted.format("test_isEqual"), counted.format("test_isStrictSubset")], 129),
           step6.check_pr("825", "noTestNotices", [], 36), step6.check_pr("827", "doesNotBuildWithoutIt", passed=180)]
    worst = next((result for result in ("fail", "unknown") if any(pr[0] == result for pr in prs)), "pass")
    evidence = [pr[1] for pr in prs]
    if worst == "pass":
        # #825 touches a test file, so its result rests on the list: every test listed for the target passed.
        report = step3.load("825")[0]
        listed = (WORK / "825-work" / "list.log").read_text().splitlines()
        of_target = sorted(f"-[{line.replace('/', ' ')}]" for line in listed if line.startswith("HeapTests."))
        ran = sorted(f"-[{c} {n}]" for c, n in re.findall(r'<testcase classname="([^"]+)" name="([^"]+)"', (WORK / "825-work" / "with.xml").read_text()))
        if not any(kept["why"] == "test" for kept in report["filesKept"]) or len(of_target) != 36 or of_target != ran:
            return "fail", ["#825 does not touch a test file, or the 36 tests the list has of HeapTests are not the 36 of the report"]
        evidence.append("#825 touches a test file, and the 36 tests the list has of HeapTests are the 36 of the report")
    return worst, evidence


def check_swift_testing():
    result, evidence = summed([("st-touched", dict(result="noTestNotices", exit_status=0, passed=(7, 7)))])
    if result != "pass":
        return result, evidence
    before, ran = step3.load("old-st-touched")
    if before is None:
        return "unknown", "step 7's tool was not run on the commit of st-touched"
    now, _ = step3.load("st-touched")
    reason = before.get("reason") or ""
    if before["commit"] != now["commit"] or not ran["commit"].startswith(OLD_COMMIT):
        return "fail", [f"step 7's tool at {ran['commit'][:9]} ran on {before['commit'][:9]}, st-touched is of {now['commit'][:9]}"]
    if before["result"] != "notDeterminable" or "Swift Testing tests in Tests/NewTests/NewTests.swift" not in reason:
        return "fail", [f"step 7's tool gives {before['result']} for the commit of st-touched: {reason!r}"]
    return "pass", evidence + [f"step 7's tool on that commit: {before['result']} ({reason})"]


def check_left_out():
    return summed([("st-left-out", dict(result="notDeterminable", exit_status=1, passed=(2, 2),
                                        phrases=["its target NewTests", NOT_PASSED, "NewTests.Second/"]))])


def check_odd():
    result, evidence = summed([("odd-declarations", dict(result="notDeterminable", exit_status=1, passed=(3, 3),
                                                         phrases=["5 of the 8 tests swift test lists for its target LibTests", NOT_PASSED]))])
    if result != "pass":
        return result, evidence
    listed = (WORK / "odd-declarations-work" / "list.log").read_text().splitlines()
    missing = [name for name in ODD_NAMES if f"LibTests.LibTests/{name}" not in listed]
    report = (WORK / "odd-declarations-work" / "with.xml").read_text()
    ran = [name for name in ODD_NAMES if f'name="{name}"' in report]
    if missing or ran:
        return "fail", [f"the list does not have {missing}, or the report of the run with the change has {ran}"]
    return "pass", evidence + ["the list has each of the five, and the report of the run with the change has none of them"]


def check_after_review():
    """Not in ACCEPTANCE.md: two cases of the review of this step."""
    result, evidence = summed([
        # The list is of every test, so the tests of the switched-off library are held not to have passed.
        ("st-switched-off", dict(result="notDeterminable", exit_status=1, passed=(3, 3),
                                 phrases=["4 of the 4 tests swift test lists for its target NewTests", NOT_PASSED])),
        ("inherited-in-support", dict(result="notDeterminable", exit_status=1, passed=(8, 8), undoes=False,
                                      phrases=["Sources/Support/Shared.swift", "its target Support has a file that names XCTest or Testing",
                                               "Sources/Support/Root.swift"])),
        ("inherited-across-targets", dict(result="notDeterminable", exit_status=1, passed=(8, 8), undoes=False,
                                          phrases=["Sources/Checks/Shared.swift", "Base, a target that its target Checks depends on",
                                                   "Sources/Base/Root.swift"])),
    ])
    if result != "pass":
        return result, evidence
    # The inherited test passed with the change, by the report and by XCTest. No second build was made, and
    # the output says of no file that it was undone.
    for case in ("inherited-in-support", "inherited-across-targets"):
        work, report = WORK / f"{case}-work", step3.load(case)[0]
        if not re.search(r'<testcase classname="LibTests.LocalChecks" name="testShared"[^>]*>\s*</testcase>', (work / "with.xml").read_text()) \
                or "Test Case '-[LibTests.LocalChecks testShared]' passed (" not in (work / "with.log").read_text() \
                or (work / "without").exists() or report["filesPutBack"] or report["filesRemoved"]:
            return "fail", [f"{case}: the inherited test did not pass with the change, a second clone was made, or a file is said to be undone"]
    return "pass", evidence + ["in both, the inherited test passed with the change, no second build was made and no file is said to be undone"]


def check_nested():
    return summed([("nested-class", dict(result="notDeterminable", exit_status=1, passed=(7, 6), phrases=["-[LibTests.Outer.Inner testNested]"]))])


def check_made_before():
    """L6. Step 7's made cases. Where a reason was of a touched file's tests, it is in its new form."""
    result, evidence = summed([
        ("printed-noticed", dict(result="testsNotice", exit_status=0, passed=(8, 8),
                                 failing=["-[LibTests.LibTests testHalfRoundsUp]", "NewTests.First/rounds()"])),
        ("printed-skip", dict(result="notDeterminable", exit_status=1, passed=(7, 6),
                              phrases=["no test that passed with it is reported as failed"])),
        ("crash-xctest", dict(result="testsNotice", exit_status=0, passed=(7, 7), failing=["-[LibTests.LibTests testPickOutside]"])),
        ("crash-swift-testing", dict(result="notDeterminable", exit_status=1, passed=(7, 7), not_reported=4,
                                     phrases=["the report of Swift Testing's tests"])),
        ("same-name", dict(result="testsNotice", exit_status=0, passed=(6, 6), failing=["NewTests.First/same()"])),
        # X8, Y3 and two of X9: by target now, naming the test.
        ("skips-itself", dict(result="notDeterminable", exit_status=1, passed=(7, 6),
                              phrases=["its target LibTests", NOT_PASSED, "-[LibTests.LibTests testLater]"])),
        ("split-declaration", dict(result="notDeterminable", exit_status=1, passed=(2, 2),
                                   phrases=["its target LibTests", NOT_PASSED, "-[LibTests.LibTests testSplit]"])),
        ("tests-not-run", dict(result="notDeterminable", exit_status=1, passed=(1, 1), phrases=[NOT_PASSED])),
        ("one-left-out", dict(result="notDeterminable", exit_status=1, passed=(1, 1), phrases=[NOT_PASSED, "testTwiceAgain"])),
        # The case added after step 7, of a test in the code under test. Its reason has other words now.
        ("tests-in-library", dict(result="notDeterminable", exit_status=1, passed=(8, 8), undoes=False,
                                  phrases=["Sources/Lib/Lib.swift", "as test code does"])),
        # The rest of X9.
        ("failing-with", dict(result="notDeterminable", exit_status=1, phrases=["tests do not pass"], undoes=False)),
        ("added-file", dict(result="doesNotBuildWithoutIt", exit_status=0, not_reported=3)),
        ("tests-only", dict(result="notDeterminable", exit_status=1, phrases=["nothing to undo"], undoes=False)),
    ])
    if result != "pass":
        return result, evidence
    # X5d as step 7 had it: the printed line is what took the test out. The files have it as passed and then
    # as failed, and XCTest itself says that it passed with the change.
    test = "testHalfRoundsUp"
    if not step7.entry("printed-skip", "with", test) or not step7.entry("printed-skip", "without", test, failed=True) \
            or not step7.said("printed-skip", "with", test, "passed") or not step7.said("printed-skip", "with", test, "skipped"):
        return "fail", ["printed-skip: the report files or the console of the run with the change are not as X5d needs them"]
    if (WORK / "tests-in-library-work" / "without").exists():
        return "fail", ["tests-in-library: a second clone was made"]
    result, more = step7.check_ends_differently()
    return result, (evidence + more if result == "pass" else more)


def check_words():
    """L9. W1, W2, W3 and W5 of step 2 of Phase 2, with this step's outputs of fail-before."""
    if not (HERE / "outputs" / "885.json").exists():
        return "unknown", "this step's outputs are not written"
    out = WORK / "receipts"
    words.phase2.FAIL_BEFORE = HERE / "outputs"
    words.OUT = words.phase2.OUT = out
    words.phase2.HEADING, words.phase2.CASES = words.HEADING, words.CASES
    words.make_all(out)
    checks = {"W1": words.check_heading, "W2": words.check_tests_pass, "W3": words.check_verdict_words, "W5": words.check_step1}
    wrong = [f"{name}: {result}, {evidence}" for name, (result, evidence) in ((name, check()) for name, check in checks.items()) if result != "pass"]
    return ("pass" if not wrong else "fail"), ("W1, W2, W3 and W5 pass" if not wrong else wrong)


def check_unit():
    unit = WORK / "unit.run.json"
    if not unit.exists():
        return "unknown", "the unit tests were not run"
    unit = json.loads(unit.read_text())
    if unit["exit_status"] != 0 or not unit["test_runs"] or any(run[2] != "passed" or int(run[0]) <= 100 for run in unit["test_runs"]):
        return "fail", [f"unit tests: {unit}"]
    return "pass", f"{' + '.join(run[0] for run in unit['test_runs'])} tests passed"


def check():
    checks = {
        "L1. The four pull requests give what they gave": check_prs(),
        "L2. A touched file of Swift Testing tests can be judged": check_swift_testing(),
        "L3. A Swift Testing test that a filter leaves out": check_left_out(),
        "L4. Declarations the reading of text missed": check_odd(),
        "L5. A test case class nested in a type": check_nested(),
        "L6. Step 7's made cases give their results": check_made_before(),
        "Added after review: a library switched off, and tests inherited from support libraries": check_after_review(),
        "L7. What is undone is what is said": step6.check_undone(),
        "L7. Nothing private in the outputs": step3.check_private(),
        "L8. The other check still holds": step5.check_mutants(),
        "L10. The unit tests pass": check_unit(),
        "The runs are of this code": step3.check_code(),
    }
    outputs = HERE / "outputs"
    shutil.rmtree(outputs, ignore_errors=True)
    if checks["L7. Nothing private in the outputs"][0] == "pass":
        outputs.mkdir()
        for case in REPORTS:
            shutil.copy(WORK / f"{case}.json", outputs / f"{case}.json")
    checks["L9. The receipt's checks"] = check_words()
    record = {name: {"result": result, "evidence": evidence} for name, (result, evidence) in checks.items()}
    record["runs"] = {case: json.loads((WORK / f"{case}.run.json").read_text())
                      for case in [*CASES, "old-st-touched"] if (WORK / f"{case}.run.json").exists()}
    (HERE / "acceptance.json").write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n")
    for name, (result, evidence) in checks.items():
        print(f"{result:<8}{name}\n        {evidence}")
    return 0 if all(result == "pass" for result, _ in checks.values()) else 1


def main():
    if len(sys.argv) >= 3 and sys.argv[1] == "run" and all(case in CASES for case in sys.argv[2:]):
        WORK.mkdir(parents=True, exist_ok=True)
        for case in sys.argv[2:]:
            step6.run(case)
        return 0
    if sys.argv[1:] == ["old"]:
        WORK.mkdir(parents=True, exist_ok=True)
        return old()
    if sys.argv[1:] == ["check"]:
        return check()
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.exit(main())
