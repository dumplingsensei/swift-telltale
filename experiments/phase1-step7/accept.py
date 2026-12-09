#!/usr/bin/env python3
"""Phase 1, step 7: run fail-before as it is after its second review, and check ACCEPTANCE.md.

    swift build -j 4
    python3 experiments/phase1-step7/accept.py run unit printed-quiet printed-noticed printed-skip crash-xctest \\
        crash-swift-testing same-name skips-itself skips-without skips-without-printed exits-early \\
        split-declaration escape-in-message tests-in-library failing-with tests-not-run added-file tests-only one-left-out
    python3 experiments/phase1-step7/accept.py run 888 885 825 827          # about 1 to 2 min each
    python3 experiments/phase1-step7/accept.py run mutants-fixture mutants-early
    python3 experiments/phase1-step7/accept.py check                        # writes acceptance.json and outputs/

It runs step 6's cases again and four of its own, with step 6's runner and a work folder of its own,
.work/step7/accept/. It needs what step 6's runner needs, but for the build of step 5's tool. Step 2 of
Phase 2's runner is used for the receipts.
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


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


step6 = module("step6", HERE.parent / "phase1-step6" / "accept.py")
step3, step5 = step6.step3, step6.step5
words = module("words", HERE.parent / "phase2-step2" / "accept.py")

WORK = ROOT / ".work" / "step7" / "accept"
NEW = ["skips-without-printed", "exits-early", "split-declaration", "escape-in-message", "tests-in-library"]
PRINTED = [*step6.PRINTED, *NEW]
REPORTS = [*step6.PRS, *PRINTED, *step6.MADE]
CASES = ["unit", *REPORTS, *step6.MUTANTS]
step6.WORK = step3.WORK = step5.WORK = WORK
step6.PRINTED, step6.REPORTS, step6.CASES = PRINTED, REPORTS, CASES
step3.REPORTS, step3.CASES = REPORTS, CASES

WHEN_READY = "testWhenReady"
SKIPPED_LINE = f"Test Case '-[LibTests.LibTests {WHEN_READY}]' skipped (0.001 seconds)."
# A function of the code under test that ends the process with status 0. The change takes that out.
LEAVES = "import Foundation\n" + step6.LIB + "public func leave() { exit(0) }\n"
step6.CHANGES.update({
    # Y2b. As skips-without, and a test prints in both runs that the test was skipped.
    "skips-without-printed": {**step6.CHANGES["skips-without"],
                              "Tests/LibTests/PrintingTests.swift": step6.printing(step6.LINES + [SKIPPED_LINE])},
    # Y2c. Without the change, the code under test ends the process before the test's assertion.
    "exits-early": {"Sources/Lib/Lib.swift": LEAVES.replace("{ exit(0) }", "{ }"),
                    "Tests/LibTests/LibTests.swift": step6.LIB_TESTS.replace(
                        "}\n}", "}\n  func testLeaves() { leave(); XCTAssertEqual(twice(1), 2) }\n}")},
    # Y3. `func` and the test's name on two lines, and a filter that leaves that test out.
    "split-declaration": {"Sources/Lib/Lib.swift": step6.UNUSED,
                          "Tests/LibTests/LibTests.swift": step6.LIB_TESTS.replace(
                              "}\n}", "}\n  func\n    testSplit() { XCTAssertEqual(twice(3), 6) }\n}")},
    # Y4. Without the change a Swift Testing test fails with an escape character in its message.
    "escape-in-message": {"Sources/Lib/Lib.swift": step6.ROUNDS_UP,
                          "Tests/NewTests/NewTests.swift": step6.NEW_TESTS.replace(
                              "@Suite struct First {",
                              "@Suite struct First {\n  @Test func coloured() { if half(3) != 2 { Issue.record(\"\\u{1B}[31mnot rounded up\\u{1B}[0m\") } }")},
})
# Added after the review of this step. A Swift Testing test declared in the code under test. The change
# rewrites it with the code, so without the change it is another test, and that one fails.
IN_LIBRARY = "import Testing\n" + step6.LIB + "@Test func inLibrary() { #expect(twice(2) == EXPECTED) }\n"
step6.CHANGES["tests-in-library"] = {"Sources/Lib/Lib.swift": IN_LIBRARY.replace("EXPECTED", "4")}
BASES = {"exits-early": {**step6.BASE, "Sources/Lib/Lib.swift": LEAVES},
         "tests-in-library": {**step6.BASE, "Sources/Lib/Lib.swift": IN_LIBRARY.replace("EXPECTED", "5")}}
ARGUMENTS = {"split-declaration": ["--filter", r"LibTests\.LibTests/test(Twice|Other)$"]}


def printed_project(case):
    project = WORK / "printed" / case / "Printed"
    if not project.exists():
        for files, message in ((BASES.get(case, step6.BASE), "base"), (step6.CHANGES[case], "change")):
            for path, text in files.items():
                (project / path).parent.mkdir(parents=True, exist_ok=True)
                (project / path).write_text(text)
            if message == "base":
                step3.git(project, "init", "-q")
            step3.git(project, "add", "-A")
            step3.git(project, "commit", "-q", "-m", message)
    return project


def prepare(case):
    if case in PRINTED:
        return "fail-before", printed_project(case), "HEAD^", ARGUMENTS.get(case, [])
    return step5.prepare(case)


step6.printed_project, step6.prepare = printed_project, prepare
made, summed = step6.made, step6.summed


def entry(case, run, test, failed=False):
    """Whether a run's report file of XCTest's tests has the test as passed, or as failed."""
    inside = r"<failure[^>]*>\s*(</failure>)?\s*" if failed else ""
    return re.search(rf'<testcase classname="LibTests.LibTests" name="{test}"[^>]*>\s*{inside}</testcase>',
                     (WORK / f"{case}-work" / f"{run}.xml").read_text()) is not None


def said(case, run, test, outcome):
    return f"Test Case '-[LibTests.LibTests {test}]' {outcome} (" in (WORK / f"{case}-work" / f"{run}.log").read_text()


def check_ends_differently():
    differs = "the console does not say what it says with the change"
    result, evidence = summed([
        ("skips-without", dict(result="notDeterminable", exit_status=1, passed=(7, 7), phrases=[differs, WHEN_READY])),
        ("skips-without-printed", dict(result="notDeterminable", exit_status=1, passed=(7, 6), phrases=[differs, WHEN_READY])),
        ("exits-early", dict(result="notDeterminable", exit_status=1, passed=(7, 7), phrases=[differs, "testLeaves"])),
        ("printed-quiet", dict(result="noTestNotices", exit_status=0, passed=(6, 6))),
    ])
    if result != "pass":
        return result, evidence
    wrong = []
    for case, test in (("skips-without", WHEN_READY), ("skips-without-printed", WHEN_READY), ("exits-early", "testLeaves")):
        # Y2d. The files read alike, and the test command ended well both times.
        if not entry(case, "with", test) or not entry(case, "without", test):
            wrong.append(f"{case}: a report file does not have {test} as passed")
        if "ended with status" in (step3.load(case)[0].get("reason") or ""):
            wrong.append(f"{case}: a test command did not end with status 0")
        if not said(case, "with", test, "passed") or said(case, "without", test, "passed"):
            wrong.append(f"{case}: XCTest's line that {test} passed is not in the one console only")
    # What makes each case what it is.
    if not said("skips-without", "without", WHEN_READY, "skipped") or said("skips-without", "with", WHEN_READY, "skipped"):
        wrong.append("skips-without: the test is not said to be skipped without the change only")
    if not said("skips-without-printed", "with", WHEN_READY, "skipped") or not said("skips-without-printed", "without", WHEN_READY, "skipped"):
        wrong.append("skips-without-printed: the line is not on the console of both runs")
    if said("exits-early", "without", "testLeaves", "skipped") or "testLeaves]' started" not in (WORK / "exits-early-work" / "without.log").read_text():
        wrong.append("exits-early: without the change the test did not start, or was skipped")
    return ("pass" if not wrong else "fail"), (evidence + ["in the three, both report files have the test as passed, and XCTest says that it passed with the change only"] if not wrong else wrong)


def check_in_library():
    """Not in ACCEPTANCE.md: a case of the reviews after this step was merged."""
    # The test is in the report twice: each of the two test targets links the code under test, and Swift
    # Testing finds it in both.
    result, evidence = summed([("tests-in-library", dict(result="notDeterminable", exit_status=1, passed=(8, 8), undoes=False,
                                                         phrases=["Sources/Lib/Lib.swift", "holds test code"]))])
    if result != "pass":
        return result, evidence
    report, work = step3.load("tests-in-library")[0], WORK / "tests-in-library-work"
    # Nothing is built without the change, and nothing is said to have been undone.
    if (work / "without").exists() or report["filesPutBack"] or report["filesRemoved"]:
        return "fail", ["a second clone was made, or the output says that something was undone"]
    if len(re.findall(r'<testcase classname="Lib" name="inLibrary\(\)"', (work / "with-swift-testing.xml").read_text())) != 2:
        return "fail", ["the report of the run with the change does not have Lib/inLibrary() twice"]
    return "pass", evidence + ["no second build is made; the test is in the report of the run with the change twice"]


def check_split():
    return summed([("split-declaration", dict(result="notDeterminable", exit_status=1, passed=(2, 2), phrases=["its test testSplit did not pass"]))])


def check_escape():
    result, evidence = summed([("escape-in-message", dict(result="testsNotice", exit_status=0, passed=(7, 7), failing=["NewTests.First/coloured()"]))])
    if result != "pass":
        # What was there in place of what Y4 expects, for the report.
        work = WORK / "escape-in-message-work"
        said = [line for line in (work / "without.err").read_text(errors="replace").splitlines() if line.startswith("error: ")]
        written = (work / "without-swift-testing.xml").exists()
        return result, (evidence if isinstance(evidence, list) else [evidence]) + [
            f"the report of Swift Testing's tests of the run without the change is there: {written}; swift test said: {said[:2]}"]
    if b"\x1b[31m" not in (WORK / "escape-in-message-work" / "without-swift-testing.xml").read_bytes():
        return "fail", ["the report of the run without the change holds no escape character, so the case shows nothing"]
    return "pass", evidence + ["the report file of the run without the change holds the escape character as a byte"]


def check_refused():
    project, work = printed_project("printed-quiet"), WORK / "refused-work"
    wrong = []
    for argument in ("-vl", "-ql", "--disable-xctest", "@flags.args"):
        shutil.rmtree(work, ignore_errors=True)
        done = subprocess.run([str(step3.TELLTALE), "fail-before", "--base", "HEAD^", "--project", str(project), "--work", str(work),
                               "--", argument], capture_output=True, text=True)
        if done.returncode != 2 or f"{argument} is not supported as a test argument" not in done.stderr or work.exists():
            wrong.append(f"{argument}: exit status {done.returncode}, said {done.stderr.strip()[:120]!r}, work folder made: {work.exists()}")
        if argument.startswith("@") and "--option=@flags.args" not in done.stderr:
            wrong.append(f"{argument}: the message does not name the form --option=@flags.args")
    return ("pass" if not wrong else "fail"), ("-vl, -ql, --disable-xctest and @flags.args: each refused with exit status 2, nothing built" if not wrong else wrong)


def check_receipt_refuses():
    folder = WORK / "doctored"
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir()

    def receipt(source, name):
        out = folder / f"{name}-receipt"
        done = subprocess.run([str(step3.TELLTALE), "receipt", "--fail-before", str(source), "--out-dir", str(out)], capture_output=True, text=True)
        return done.returncode, out.exists() and any(out.iterdir())

    def doctored(name, case, edit):
        report = json.loads((WORK / f"{case}.json").read_text())
        edit(report)
        (folder / f"{name}.json").write_text(json.dumps(report))
        return receipt(folder / f"{name}.json", name)

    def counts(result, passed, failing, not_reported):
        def edit(report):
            report["result"] = result
            report["tests"] = {"withTheChange": passed, "passedWithTheChange": passed, "failWithoutIt": failing, "notReportedWithoutIt": not_reported}
        return edit

    witness = "-[LibTests.LibTests testPickOutside]"
    cases = {
        "a. not determinable, one passed, two witnesses, one in no report": ("tests-only", counts("notDeterminable", 1, ["a", "b"], 1)),
        "b. does not build, two passed, none in no report": ("added-file", counts("doesNotBuildWithoutIt", 2, [], 0)),
        "c. a witness named twice": ("crash-xctest", counts("testsNotice", 7, [witness, witness], 0)),
        "d. a witness with no name": ("crash-xctest", counts("testsNotice", 7, [""], 0)),
    }
    wrong = []
    for index, (name, (case, edit)) in enumerate(cases.items()):
        status, written = doctored(f"doctored-{index}", case, edit)
        if status != 2 or written:
            wrong.append(f"{name}: exit status {status}, something written: {written}")
    # The edit itself must not be what is refused: the same outputs with nothing changed make a receipt.
    for case in REPORTS:
        status, written = receipt(WORK / f"{case}.json", case)
        if status != 0 or not written:
            wrong.append(f"{case}: no receipt of this step's own output (exit status {status})")
    return ("pass" if not wrong else "fail"), (f"the four are refused with exit status 2 and nothing written; each of this step's {len(REPORTS)} outputs makes a receipt" if not wrong else wrong)


def check_step6_made():
    """Y7. X5b, X5d, X6, X7, X8 and X9 of step 6."""
    result, evidence = summed([
        ("printed-noticed", dict(result="testsNotice", exit_status=0, passed=(8, 8),
                                 failing=["-[LibTests.LibTests testHalfRoundsUp]", "NewTests.First/rounds()"])),
        ("printed-skip", dict(result="notDeterminable", exit_status=1, passed=(7, 6),
                              phrases=["no test that passed with it is reported as failed"])),
        ("crash-xctest", dict(result="testsNotice", exit_status=0, passed=(7, 7), failing=["-[LibTests.LibTests testPickOutside]"])),
        # The report is not written, or is written in part: both happen when the process dies.
        ("crash-swift-testing", dict(result="notDeterminable", exit_status=1, passed=(7, 7), not_reported=4,
                                     phrases=["the report of Swift Testing's tests"])),
    ])
    if result != "pass":
        return result, evidence
    wrong = []
    reason = step3.load("crash-swift-testing")[0]["reason"]
    if "was not written" not in reason and "cannot be read" not in reason:
        wrong.append(f"crash-swift-testing: the reason says neither that the report was not written nor that it cannot be read: {reason!r}")
    # X5d. The printed line has to be what took the test out. The files have it as passed and then as failed,
    # and XCTest itself says that it passed with the change: it did not skip itself.
    test = "testHalfRoundsUp"
    if not entry("printed-skip", "with", test) or not entry("printed-skip", "without", test, failed=True):
        wrong.append("printed-skip: the report files do not have the test as passed with the change and failed without it")
    if not said("printed-skip", "with", test, "passed") or not said("printed-skip", "with", test, "skipped"):
        wrong.append("printed-skip: the console of the run with the change does not have both XCTest's line that the test passed and the printed one")
    if wrong:
        return "fail", wrong
    for check in (step6.check_same_name, step6.check_skips, step6.check_step5_made):
        result, more = check()
        if result != "pass":
            return result, more
        evidence += more
    return "pass", evidence


def check_words():
    """Y10. Step 2 of Phase 2's checks of the receipt, with this step's outputs of fail-before."""
    if not (HERE / "outputs" / "885.json").exists():
        return "unknown", "this step's outputs are not written"
    out = WORK / "receipts"
    words.phase2.FAIL_BEFORE = HERE / "outputs"
    words.OUT = words.phase2.OUT = out
    words.phase2.HEADING, words.phase2.CASES = words.HEADING, words.CASES
    words.make_all(out)
    checks = {"W1": words.check_heading, "W2": words.check_tests_pass, "W3": words.check_verdict_words,
              "W4": words.check_nothing_else, "W5": words.check_step1}
    wrong, shown = [], []
    for name, check in checks.items():
        result, evidence = check()
        if result != "pass":
            wrong.append(f"{name}: {result}, {evidence}")
        shown.append(f"{name}: {result}")
    if wrong:
        # What is there in place of what Y10 expects, for the report. The receipt of the change of tests
        # only is of a package that is made anew by each runner, and so of another commit.
        case = "fail-before-unknown"
        was, now = (json.loads((folder / case / "receipt.json").read_text()) for folder in (words.BEFORE, out))
        ids = {key: (was.pop(key), now.pop(key)) for key in ("commit", "mergeBase")}
        summary = (words.BEFORE / case / "receipt.md").read_text().replace(words.OLD_HEADING, words.HEADING)
        for before, after in ids.values():
            summary = summary.replace(before[:9], after[:9])
        wrong.append(f"{case}: but for the commit and the merge base, receipt.json is what it was: {was == now}; and receipt.md: "
                     f"{summary == (out / case / 'receipt.md').read_text()}")
    return ("pass" if not wrong else "fail"), (shown if not wrong else wrong)


def check_unit():
    """Y11. The unit tests ran and passed, and the tests it names are among them."""
    unit = WORK / "unit.run.json"
    if not unit.exists():
        return "unknown", "the unit tests were not run"
    unit = json.loads(unit.read_text())
    if unit["exit_status"] != 0 or not unit["test_runs"] or any(run[2] != "passed" for run in unit["test_runs"]):
        return "fail", [f"unit tests: {unit}"]
    sources = "".join(path.read_text() for path in sorted((ROOT / "Tests" / "TelltaleCoreTests").glob("*.swift")))
    named = ["twoEntriesOfOneNameAreCountedAsTwo", "whatTheConsoleSaysOfATestHasToBeTheSameInBothRuns", "aPathThatCannotBeClearedIsSaidSo",
             "totalsThatDoNotFitTheEntriesAreNotRead", "aControlCharacterInAReportIsNotRead", "readsTheTestsATouchedFileDefines"]
    missing = [name for name in named if f"@Test func {name}(" not in sources]
    if missing:
        return "fail", [f"no unit test named {name}" for name in missing]
    # Y11 names what six tests were to hold. After a review of this step, two of them hold the opposite:
    # a name with an entry that did not pass is no witness, and a report with a control character is not
    # read. So Y11 is not met as it was written, and that is recorded as what it is.
    return "fail", (f"{' + '.join(run[0] for run in unit['test_runs'])} tests passed, and the {len(named)} tests Y11 names are among them. "
                    "Two of them hold the opposite of what Y11 names, by a review of this step: a name of which one entry did not "
                    "pass is no witness, and a report with a control character is not read")


def check():
    counted = "-[BitCollectionsTests.BitSetCountedTests {}]"
    zip_tests = "-[ContainersTests.Container_SpanwiseZip_Tests {}]"
    prs = [step6.check_pr("888", "testsNotice", [zip_tests.format("test_earlyExitWithinSpan"), zip_tests.format("test_spanLayouts")], 58),
           step6.check_pr("885", "testsNotice", [counted.format("test_isEqual"), counted.format("test_isStrictSubset")], 129),
           step6.check_pr("825", "noTestNotices", [], 36), step6.check_pr("827", "doesNotBuildWithoutIt", passed=180)]
    worst = next((result for result in ("fail", "unknown") if any(pr[0] == result for pr in prs)), "pass")
    checks = {
        "Y1. The four pull requests give what they gave": (worst, [pr[1] for pr in prs]),
        "Y2. A test that ends differently without the change": check_ends_differently(),
        "Y3. A declaration over two lines": check_split(),
        "Y4. An escape character in a failure's message": check_escape(),
        "Y5. Arguments refused": check_refused(),
        "Y6. The receipt and counts that do not fit": check_receipt_refuses(),
        "Y7. Step 6's other made cases give what they gave": check_step6_made(),
        "Added after the step was merged: a test declared in the code under test": check_in_library(),
        "Y8. What is undone is what is said": step6.check_undone(),
        "Y8. Nothing private in the outputs": step3.check_private(),
        "Y9. The other check still holds": step5.check_mutants(),
        "Y11. The unit tests pass": check_unit(),
        "The runs are of this code": step3.check_code(),
    }
    outputs = HERE / "outputs"
    shutil.rmtree(outputs, ignore_errors=True)
    if checks["Y8. Nothing private in the outputs"][0] == "pass":
        outputs.mkdir()
        for case in REPORTS:
            shutil.copy(WORK / f"{case}.json", outputs / f"{case}.json")
    checks["Y10. The receipt's checks still pass"] = check_words()
    record = {name: {"result": result, "evidence": evidence} for name, (result, evidence) in checks.items()}
    record["runs"] = {case: json.loads((WORK / f"{case}.run.json").read_text()) for case in CASES if (WORK / f"{case}.run.json").exists()}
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
    if sys.argv[1:] == ["check"]:
        return check()
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.exit(main())
