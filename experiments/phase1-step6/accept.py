#!/usr/bin/env python3
"""Phase 1, step 6: run fail-before, as it reads the test runner's report, and check ACCEPTANCE.md.

    swift build -j 4
    python3 experiments/phase1-step6/accept.py run unit printed-quiet printed-noticed printed-skip crash-xctest \\
        crash-swift-testing same-name skips-itself skips-without failing-with tests-not-run added-file tests-only \\
        one-left-out
    python3 experiments/phase1-step6/accept.py run 888 885 825 827          # about 1 to 2 min each
    python3 experiments/phase1-step6/accept.py run mutants-fixture mutants-early
    python3 experiments/phase1-step6/accept.py old                          # builds step 5's tool and runs it once
    python3 experiments/phase1-step6/accept.py check                        # writes acceptance.json and outputs/

It uses helpers of the earlier steps' runners and a work folder of its own, .work/step6/accept/. It needs
the clone of swift-collections that step 2 made under .work/trial/, and for the two mutants cases the
SwiftMutator binary. `old` makes a worktree of this repository at the commit step 5's tool was merged at.

X13 runs Phase 2's checks of the receipt as step 1 wrote them. Step 2 of Phase 2 changed a heading and a
word of the receipt, so X13 passes only with the tool of the commit `acceptance.json` names for its runs. Step
2's runner runs those checks again.
"""
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


sys.path.insert(0, str(HERE.parent / "phase1-step3"))
step5 = module("step5", HERE.parent / "phase1-step5" / "accept.py")  # loads step 3's and step 4's
step3, step4 = step5.step3, step5.step4
phase2 = module("phase2", HERE.parent / "phase2" / "accept.py")

WORK = ROOT / ".work" / "step6" / "accept"
OLD_COMMIT = "698c967"  # main with step 5 merged: the tool that reads the console
OLD = ROOT / ".work" / "step6" / "old"
PRS = step5.PRS
PRINTED = ["printed-quiet", "printed-noticed", "printed-skip", "crash-xctest", "crash-swift-testing", "same-name", "skips-itself",
           "skips-without"]
MADE = step5.MADE
MUTANTS = step5.MUTANTS
REPORTS = [*PRS, *PRINTED, *MADE]
CASES = ["unit", *REPORTS, *MUTANTS]
step3.WORK, step3.HERE, step3.REPORTS, step3.CASES = WORK, HERE, REPORTS, CASES
step5.WORK = WORK

MANIFEST = """// swift-tools-version:6.0
import PackageDescription
let package = Package(
  name: "Printed",
  targets: [
    .target(name: "Lib"),
    .testTarget(name: "LibTests", dependencies: ["Lib"]),
    .testTarget(name: "NewTests", dependencies: ["Lib"]),
  ]
)
"""
LIB = """public func twice(_ x: Int) -> Int { x + x }
public func half(_ x: Int) -> Int { x / 2 }
public func pick(_ items: [Int], _ index: Int) -> Int { items[index] }
public func ready() -> Bool { false }
"""
LIB_TESTS = """import XCTest
import Lib
final class LibTests: XCTestCase {
  func testTwice() { XCTAssertEqual(twice(2), 4) }
  func testOther() { XCTAssertEqual(twice(0), 0) }
}
"""
# Lines that read like the test runner's. None of them is true.
LINES = [
    "Test Case '-[LibTests.LibTests testOther]' failed (0.001 seconds).",
    "Test Case '-[LibTests.LibTests testGone]' started.",
    "\\u{2718} Test same() failed after 0.001 seconds with 1 issue.",
    "Test Case '-[LibTests.LibTests testHalfRoundsUp]' passed (0.001 seconds).",
]


def printing(lines):
    listed = ",\n    ".join(json.dumps(line).replace("\\\\u", "\\u") for line in lines)
    return f"""import XCTest
import Foundation
final class PrintingTests: XCTestCase {{
  func testPrints() {{
    for line in [
    {listed},
    ] {{
      print(line)
      FileHandle.standardError.write(Data((line + "\\n").utf8))
    }}
  }}
}}
"""


NEW_TESTS = """import Testing
import Lib
import Foundation
@Suite struct First {
  @Test func same() { #expect(twice(1) == 2) }
}
@Suite struct Second {
  @Test func same() { #expect(twice(3) == 6) }
  @Test func prints() {
    print("\\u{2718} Test same() failed after 0.001 seconds with 1 issue.")
    print("Test Case '-[LibTests.LibTests testOther]' failed (0.001 seconds).")
  }
}
"""
BASE = {"Package.swift": MANIFEST, ".gitignore": ".build/\n", "Sources/Lib/Lib.swift": LIB,
        "Tests/LibTests/LibTests.swift": LIB_TESTS, "Tests/LibTests/PrintingTests.swift": printing(LINES),
        "Tests/NewTests/NewTests.swift": NEW_TESTS}
ROUNDS_UP = LIB.replace("{ x / 2 }", "{ (x + 1) / 2 }")
SAFE_PICK = LIB.replace("{ items[index] }", "{ items.indices.contains(index) ? items[index] : 0 }")
UNUSED = LIB + "public func thrice(_ x: Int) -> Int { x + x + x }\n"
HALF_TEST = "}\n  func testHalfRoundsUp() { XCTAssertEqual(half(3), 2) }\n}"
# For each case: the files its change writes.
CHANGES = {
    # X5a. A change no test notices.
    "printed-quiet": {"Sources/Lib/Lib.swift": UNUSED},
    # X5b. A change that one XCTest test and one Swift Testing test notice.
    "printed-noticed": {"Sources/Lib/Lib.swift": ROUNDS_UP,
                        "Tests/LibTests/LibTests.swift": LIB_TESTS.replace("}\n}", HALF_TEST),
                        "Tests/NewTests/NewTests.swift": NEW_TESTS.replace(
                            "@Suite struct First {", "@Suite struct First {\n  @Test func rounds() { #expect(half(5) == 3) }")},
    # X5d. One XCTest test notices the change, and a printed line says it was skipped.
    "printed-skip": {"Sources/Lib/Lib.swift": ROUNDS_UP,
                     "Tests/LibTests/LibTests.swift": LIB_TESTS.replace("}\n}", HALF_TEST),
                     "Tests/LibTests/PrintingTests.swift": printing(
                         LINES[:3] + ["Test Case '-[LibTests.LibTests testHalfRoundsUp]' skipped (0.001 seconds)."])},
    # X6a. Without the change an XCTest test dies.
    "crash-xctest": {"Sources/Lib/Lib.swift": SAFE_PICK,
                     "Tests/LibTests/LibTests.swift": LIB_TESTS.replace(
                         "}\n}", "}\n  func testPickOutside() { XCTAssertEqual(pick([1], 5), 0) }\n}")},
    # X6b. Without the change a Swift Testing test dies.
    "crash-swift-testing": {"Sources/Lib/Lib.swift": SAFE_PICK,
                            "Tests/NewTests/NewTests.swift": NEW_TESTS.replace(
                                "@Suite struct First {", "@Suite struct First {\n  @Test func outside() { #expect(pick([1], 5) == 0) }")},
    # X7. Two Swift Testing tests named same(), in two suites. Only First's notices the change.
    "same-name": {"Sources/Lib/Lib.swift": ROUNDS_UP,
                  "Tests/NewTests/NewTests.swift": NEW_TESTS.replace(
                      "@Test func same() { #expect(twice(1) == 2) }", "@Test func same() { #expect(twice(1) == 2); #expect(half(3) == 2) }")},
    # X8. The change adds a test that always skips itself, and no test notices the change.
    "skips-itself": {"Sources/Lib/Lib.swift": UNUSED,
                     "Tests/LibTests/LibTests.swift": LIB_TESTS.replace(
                         "}\n}", "}\n  func testLater() throws { throw XCTSkip(\"not yet\") }\n}")},
    # Added after review. A test that passes with the change and skips itself without it.
    "skips-without": {"Sources/Lib/Lib.swift": LIB.replace("{ false }", "{ true }"),
                      "Tests/LibTests/LibTests.swift": LIB_TESTS.replace(
                          "}\n}", "}\n  func testWhenReady() throws { try XCTSkipUnless(ready()); XCTAssertTrue(ready()) }\n}")},
}


def printed_project(case):
    project = WORK / "printed" / case / "Printed"
    if not project.exists():
        for files, message in ((BASE, "base"), (CHANGES[case], "change")):
            for path, text in files.items():
                (project / path).parent.mkdir(parents=True, exist_ok=True)
                (project / path).write_text(text)
            if message == "base":
                step3.git(project, "init", "-q")
            step3.git(project, "add", "-A")
            step3.git(project, "commit", "-q", "-m", message)
    return project


def prepare(case):
    """Returns (subcommand, project, base, arguments after `swift test`)."""
    if case in PRINTED:
        return "fail-before", printed_project(case), "HEAD^", []
    return step5.prepare(case)


def run(case, telltale=None, label=None):
    """Runs one case with this code's tool, or with another build of it under another label."""
    if case == "unit":
        return step3.run(case)
    label = label or case
    if telltale is None:
        subprocess.run(["swift", "build", "-j", "4"], cwd=ROOT, check=True, capture_output=True)
    command, project, base, test_arguments = prepare(case)
    work, out = WORK / f"{label}-work", WORK / f"{label}.json"
    shutil.rmtree(work, ignore_errors=True)
    out.unlink(missing_ok=True)
    arguments = [str(telltale or step3.TELLTALE), command, "--base", base, "--project", str(project), "--work", str(work), "--out", str(out)]
    if command == "mutants":
        arguments += ["--tool", str(step3.TOOL)]
    if test_arguments:
        arguments += ["--", *test_arguments]
    started = time.time()
    done = subprocess.run(arguments, capture_output=True, text=True)
    (WORK / f"{label}.out").write_text(done.stdout + done.stderr)
    state = step3.code_state() if telltale is None else {"commit": step3.git(OLD, "rev-parse", "HEAD").strip(), "code_uncommitted": False}
    (WORK / f"{label}.run.json").write_text(json.dumps({
        "exit_status": done.returncode, "wall_s": round(time.time() - started, 1), "command": command,
        "arguments_after_swift_test": test_arguments, "base": base, "head": step3.git(project, "rev-parse", "HEAD").strip(), **state}))
    print(label, "| exit", done.returncode, "|", round(time.time() - started, 1), "s", flush=True)


def old():
    """X5c: step 5's tool, built from its commit in a worktree, on the commit of X5a."""
    if not OLD.exists():
        step3.git(ROOT, "worktree", "add", "--detach", str(OLD), OLD_COMMIT)
    subprocess.run(["swift", "build", "-j", "4"], cwd=OLD, check=True, capture_output=True)
    run("printed-quiet", telltale=OLD / ".build" / "out" / "Products" / "Debug" / "telltale", label="old-printed-quiet")


def said(report):
    tests = report["tests"]
    return (f"{report['result']}; {tests['passedWithTheChange']} of {tests['withTheChange']} tests passed with the change; "
            f"without it {len(tests['failWithoutIt'])} fail, {tests['notReportedWithoutIt']} in no report")


def check_pr(case, result, failing=None, passed=None):
    report, ran = step3.load(case)
    if report is None:
        return "unknown", f"the {case} case was not run"
    base, head, target, category = PRS[case]
    record = step5.phase0(case)
    wrong = step5.common(case, report, ran, result, 0)
    if not (report["commit"].startswith(head) and report["mergeBase"].startswith(base) and record["category"] == category
            and record["head"].startswith(head) and record["base"].startswith(base) and record["test_scope"] == [target]):
        wrong.append(f"{case}: not the commit, base and test target of Phase 0's record")
    if report["testArguments"] != [*step3.TRAITS, "--filter", rf"^({target})\."] or record["swift_flags"] != step3.TRAITS:
        wrong.append(f"{case}: test arguments {report['testArguments']}, not Phase 0's traits and its test target")
    if report["schema"] != "telltale.failBefore/1":
        wrong.append(f"{case}: schema {report['schema']}")
    tests = report["tests"]
    if tests["passedWithTheChange"] == 0 or tests["passedWithTheChange"] != tests["withTheChange"] or passed not in (None, tests["withTheChange"]):
        wrong.append(f"{case}: {tests['passedWithTheChange']} of {tests['withTheChange']} tests passed with the change, expected all of {passed}")
    wrong += step5.undone(case, report, ran)
    theirs = sorted(step5.as_console(w["id"]) for w in record.get("witnesses") or [])
    if failing is not None:
        if tests["failWithoutIt"] != sorted(failing) or theirs != sorted(failing) or tests["notReportedWithoutIt"]:
            wrong.append(f"{case}: fail {tests['failWithoutIt']}, Phase 0 {theirs}, {tests['notReportedWithoutIt']} in no report")
    if case == "827":
        named = {e.split(":")[0] for e in report["buildErrors"]}
        if not named or not all(re.fullmatch(r"Tests/BasicContainersTests/\w+Tests\.swift", n) for n in named):
            wrong.append(f"827: build errors {report['buildErrors']}")
        if tests["notReportedWithoutIt"] != tests["passedWithTheChange"] or tests["failWithoutIt"]:
            wrong.append(f"827: nothing was built, and {tests['notReportedWithoutIt']} of {tests['passedWithTheChange']} tests are counted as in no report")
    extra = f"; first error: {report['buildErrors'][0][:110]}" if report["buildErrors"] else ""
    return ("pass" if not wrong else "fail"), (f"Phase 0: {category}. Here: {said(report)}{extra}; {ran['wall_s']} s" if not wrong else wrong)


def made(case, result, exit_status, failing=(), not_reported=0, phrases=(), passed=None, undoes=True):
    """One run on a made package: its result, its witnesses, its reason, and what it undid."""
    report, ran = step3.load(case)
    if report is None:
        return None, [f"the {case} case was not run"]
    wrong = step5.common(case, report, ran, result, exit_status)
    tests = report["tests"]
    if tests["failWithoutIt"] != sorted(failing) or tests["notReportedWithoutIt"] != not_reported:
        wrong.append(f"{case}: fail {tests['failWithoutIt']}, {tests['notReportedWithoutIt']} in no report; expected {sorted(failing)}, {not_reported}")
    if passed is not None and (tests["withTheChange"], tests["passedWithTheChange"]) != passed:
        wrong.append(f"{case}: {tests['passedWithTheChange']} of {tests['withTheChange']} passed with the change, expected {passed[1]} of {passed[0]}")
    for phrase in phrases:
        if phrase not in (report.get("reason") or ""):
            wrong.append(f"{case}: reason {report.get('reason')!r} does not say {phrase!r}")
    if undoes:
        wrong += step5.undone(case, report, ran)
    return report, wrong


def summed(cases):
    """(result, evidence) of several made cases, each given as (case, the arguments of `made`)."""
    wrong, shown = [], []
    for case, arguments in cases:
        report, found = made(case, **arguments)
        if report is None:
            return "unknown", found[0]
        wrong += found
        shown.append(f"{case}: {said(report)}" + (f" ({report['reason']})" if report.get("reason") else ""))
    return ("pass" if not wrong else "fail"), (shown if not wrong else wrong)


def check_printed():
    """X5. The printing tests are in every one of these runs, with and without the change."""
    result, evidence = summed([
        ("printed-quiet", dict(result="noTestNotices", exit_status=0, passed=(6, 6))),
        ("printed-noticed", dict(result="testsNotice", exit_status=0, passed=(8, 8),
                                 failing=["-[LibTests.LibTests testHalfRoundsUp]", "NewTests.First/rounds()"])),
        # testHalfRoundsUp fails without the change. It does not count: by the printed line it did not pass with it.
        ("printed-skip", dict(result="notDeterminable", exit_status=1, passed=(7, 6),
                              phrases=["no test that passed with it is reported as failed"])),
    ])
    if result != "pass":
        return result, evidence
    # X5c. What the tool that reads the console says of the commit of X5a.
    before, ran = step3.load("old-printed-quiet")
    if before is None:
        return "unknown", "step 5's tool was not run on the commit of X5a"
    now, _ = step3.load("printed-quiet")
    if before["commit"] != now["commit"] or not ran["commit"].startswith(OLD_COMMIT):
        return "fail", [f"step 5's tool at {ran['commit'][:9]} ran on {before['commit'][:9]}, X5a is of {now['commit'][:9]}"]
    if before["result"] == "noTestNotices":
        return "fail", ["step 5's tool gives noTestNotices on the commit of X5a too, so X5a shows nothing"]
    # And it has to be for the printed lines that it does not: it takes them for failures of a run that
    # ended well. Any other reason would show nothing about what is printed.
    reason = before.get("reason") or ""
    if before["result"] != "notDeterminable" or "its tests do not pass" not in reason or "ended with status 0" not in reason:
        return "fail", [f"step 5's tool gives {before['result']} on the commit of X5a for another reason: {reason!r}"]
    # X5d. The skipped line has to be what took the test out: the files have it as passed with the change
    # and as failed without it, which with nothing printed is a witness.
    entry = r'<testcase classname="LibTests.LibTests" name="testHalfRoundsUp"[^>]*>\s*{}</testcase>'
    if not re.search(entry.format(""), (WORK / "printed-skip-work" / "with.xml").read_text()):
        return "fail", ["in X5d the report file of the run with the change does not have testHalfRoundsUp as passed"]
    if not re.search(entry.format(r"<failure[^>]*>\s*(</failure>)?\s*"), (WORK / "printed-skip-work" / "without.xml").read_text()):
        return "fail", ["in X5d the report file of the run without the change does not have testHalfRoundsUp as failed"]
    return "pass", evidence + [f"step 5's tool on the commit of printed-quiet: {before['result']} ({before.get('reason')})"]


def check_dies():
    return summed([
        ("crash-xctest", dict(result="testsNotice", exit_status=0, passed=(7, 7), failing=["-[LibTests.LibTests testPickOutside]"])),
        # Swift Testing's 4 tests are in no report without the change. XCTest's 3 are, and passed.
        ("crash-swift-testing", dict(result="notDeterminable", exit_status=1, passed=(7, 7), not_reported=4,
                                     phrases=["the report of Swift Testing's tests was not written"])),
    ])


def check_same_name():
    return summed([("same-name", dict(result="testsNotice", exit_status=0, passed=(6, 6), failing=["NewTests.First/same()"]))])


def check_skips():
    result, evidence = summed([("skips-itself", dict(result="notDeterminable", exit_status=1, passed=(7, 6), phrases=["its test testLater did not pass"]))])
    if result != "pass":
        return result, evidence
    report = (WORK / "skips-itself-work" / "with.xml").read_text()
    if not re.search(r'<testcase classname="LibTests.LibTests" name="testLater"[^>]*>\s*</testcase>', report):
        return "fail", ["the report file does not have testLater as the tests that passed"]
    return "pass", evidence + ["SwiftPM's report has testLater as it has the tests that passed"]


def check_after_review():
    """Two things a review found, each as a run. They are not in ACCEPTANCE.md."""
    # A test that passes with the change and skips itself without it. The two report files are alike, and
    # the two runs are compared by their files, so this is `noTestNotices`: no test fails without the change.
    result, evidence = summed([("skips-without", dict(result="noTestNotices", exit_status=0, passed=(7, 7)))])
    if result != "pass":
        return result, evidence
    console = (WORK / "skips-without-work" / "without.log").read_text()
    if "Test Case '-[LibTests.LibTests testWhenReady]' skipped (" not in console:
        return "fail", ["without the change testWhenReady did not skip itself, so the case shows nothing"]
    # `swift test` reads more arguments from a file named with @. The tool refuses it before it builds anything.
    project, work = printed_project("printed-quiet"), WORK / "response-file-work"
    shutil.rmtree(work, ignore_errors=True)
    done = subprocess.run([str(step3.TELLTALE), "fail-before", "--base", "HEAD^", "--project", str(project), "--work", str(work),
                           "--", "@flags.args"], capture_output=True, text=True)
    if done.returncode != 2 or "@flags.args is not supported as a test argument" not in done.stderr or work.exists():
        return "fail", [f"@flags.args: exit status {done.returncode}, said {done.stderr.strip()[:120]!r}, work folder made: {work.exists()}"]
    return "pass", evidence + ["testWhenReady skipped itself without the change, by the console",
                               "@flags.args as a test argument: refused with exit status 2, nothing built"]


def check_step5_made():
    return summed([
        ("failing-with", dict(result="notDeterminable", exit_status=1, phrases=["tests do not pass"], undoes=False)),
        ("tests-not-run", dict(result="notDeterminable", exit_status=1, passed=(1, 1), phrases=["no XCTest test of its target passed"])),
        ("one-left-out", dict(result="notDeterminable", exit_status=1, passed=(1, 1), phrases=["its test testTwiceAgain did not pass"])),
        ("added-file", dict(result="doesNotBuildWithoutIt", exit_status=0, not_reported=3)),
        ("tests-only", dict(result="notDeterminable", exit_status=1, phrases=["nothing to undo"], undoes=False)),
    ])


def check_undone():
    """X10: every case that undid anything was checked for it above. Here: that none was left out."""
    wrong, counted = [], 0
    for case in REPORTS:
        report, ran = step3.load(case)
        if report is None:
            return "unknown", f"the {case} case was not run"
        if report["filesPutBack"] or report["filesRemoved"]:
            counted += 1
            wrong += step5.undone(case, report, ran)
    return ("pass" if not wrong else "fail"), (f"{counted} of {len(REPORTS)} cases undid something, each exactly what it says" if not wrong else wrong)


def check_receipt():
    """X13: Phase 2's checks, on receipts made with this step's outputs for #885 and #888 in place of step 5's."""
    if not (HERE / "outputs" / "885.json").exists():
        return "unknown", "this step's outputs are not written"
    out = WORK / "receipts"
    shutil.rmtree(out, ignore_errors=True)
    phase2.FAIL_BEFORE, phase2.OUT = HERE / "outputs", out
    for case, (mutants, fail_before) in phase2.CASES.items():
        done = phase2.make(case, mutants, fail_before, out / case)
        if done.returncode != 0:
            return "fail", [f"{case}: telltale receipt ended with status {done.returncode}: {done.stderr.strip()[:200]}"]
    wrong, shown = [], []
    # R1 as it is now: the mutation section as Phase 2 recorded it, and fail-before as X2 has it.
    receipt, markdown, _ = phase2.read("885")
    tests, mutants = receipt["withoutTheChange"]["tests"], receipt["withEachLineChanged"]["mutants"]
    names = ["-[BitCollectionsTests.BitSetCountedTests test_isEqual]", "-[BitCollectionsTests.BitSetCountedTests test_isStrictSubset]"]
    listed = receipt["withEachLineChanged"]["unnoticed"]
    if (receipt["withoutTheChange"]["result"], tests["failWithoutIt"], tests["notReportedWithoutIt"], tests["passedWithTheChange"]) != ("testsNotice", names, 0, 129):
        wrong.append(f"R1: fail-before {receipt['withoutTheChange']['result']}, {tests}")
    if "**Tests fail without the change.**" not in markdown or any(f"  - `{n}`" not in markdown for n in names) \
            or "- 0 are in no report of the tests" not in markdown or "cut short" in markdown:
        wrong.append("R1: the summary does not say that tests fail without the change, with the two named and none in no report")
    if phase2.lines_of(receipt) != (34, 13, 11, 10, 2, 8, 0) or (mutants["total"], mutants["killed"], mutants["survived"]) != (27, 15, 12) \
            or len(listed) != 8 or sum(len(line["changes"]) for line in listed) != 12:
        wrong.append(f"R1: lines {phase2.lines_of(receipt)}, mutants {mutants}")
    before = json.loads((HERE.parent / "phase2" / "outputs" / "885" / "receipt.json").read_text())
    if receipt["withEachLineChanged"] != before["withEachLineChanged"]:
        wrong.append("R1: the mutation section is not what Phase 2 recorded")
    shown.append("R1: the mutation section as Phase 2 recorded it; tests fail without the change, two named, none in no report")
    recorded = json.loads((HERE.parent / "phase2" / "acceptance.json").read_text())
    checks = {"R2. swift-collections #888": phase2.check_888, "R3. Step 2's fixture": phase2.check_fixture,
              "R4. Every count has its denominator": phase2.check_denominators, "R5. One screen": phase2.check_one_screen,
              "R6. Nothing is called passed": phase2.check_no_verdict, "R7. Unknown is kept apart": phase2.check_unknown_apart,
              "R8. The two inputs have to be of one commit": phase2.check_one_commit, "R9. SARIF": phase2.check_sarif,
              "R10. Same input, same output": phase2.check_same_bytes}
    for name, check in checks.items():
        result, evidence = check()
        if result != recorded[name]["result"]:
            wrong.append(f"{name}: {result}, and Phase 2 recorded {recorded[name]['result']}")
        # R9 was recorded as failed, for the column SARIF does not have. It has to fail for that and nothing else.
        if name.startswith("R9") and evidence != recorded[name]["evidence"]:
            wrong.append(f"R9: {evidence}, and Phase 2 recorded {recorded[name]['evidence']}")
        shown.append(f"{name.split('.')[0]}: {result}")
    return ("pass" if not wrong else "fail"), (shown if not wrong else wrong)


def check():
    counted = "-[BitCollectionsTests.BitSetCountedTests {}]"
    zip_tests = "-[ContainersTests.Container_SpanwiseZip_Tests {}]"
    checks = {
        "X1. #888": check_pr("888", "testsNotice", [zip_tests.format("test_earlyExitWithinSpan"), zip_tests.format("test_spanLayouts")], 58),
        "X2. #885": check_pr("885", "testsNotice", [counted.format("test_isEqual"), counted.format("test_isStrictSubset")], 129),
        "X3. #825": check_pr("825", "noTestNotices", [], 36),
        "X4. #827": check_pr("827", "doesNotBuildWithoutIt"),
        "X5. What a test prints": check_printed(),
        "X6. A test process that dies": check_dies(),
        "X7. Two Swift Testing tests of one name": check_same_name(),
        "X8. A test that skips itself": check_skips(),
        "X9. Step 5's made cases give step 5's results": check_step5_made(),
        "X10. What is undone is what is said": check_undone(),
        "X11. Nothing private in these outputs": step3.check_private(),
        "X12. The other check still holds": step5.check_mutants(),
        "Added after review: a skip without the change, and a file of arguments": check_after_review(),
        "The runs are of this code": step3.check_code(),
    }
    outputs = HERE / "outputs"
    shutil.rmtree(outputs, ignore_errors=True)
    if checks["X11. Nothing private in these outputs"][0] == "pass":
        outputs.mkdir()
        for case in REPORTS:
            shutil.copy(WORK / f"{case}.json", outputs / f"{case}.json")
    checks["X13. The receipt reads the new output"] = check_receipt()
    record = {name: {"result": result, "evidence": evidence} for name, (result, evidence) in checks.items()}
    record["runs"] = {case: json.loads((WORK / f"{case}.run.json").read_text())
                      for case in [*CASES, "old-printed-quiet"] if (WORK / f"{case}.run.json").exists()}
    (HERE / "acceptance.json").write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n")
    for name, (result, evidence) in checks.items():
        print(f"{result:<8}{name}\n        {evidence}")
    return 0 if all(result == "pass" for result, _ in checks.values()) else 1


def main():
    if len(sys.argv) >= 3 and sys.argv[1] == "run" and all(case in CASES for case in sys.argv[2:]):
        WORK.mkdir(parents=True, exist_ok=True)
        for case in sys.argv[2:]:
            run(case)
        return 0
    if sys.argv[1:] == ["old"]:
        WORK.mkdir(parents=True, exist_ok=True)
        return old()
    if sys.argv[1:] == ["check"]:
        return check()
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.exit(main())
