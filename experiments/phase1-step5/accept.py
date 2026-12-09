#!/usr/bin/env python3
"""Phase 1, step 5: run fail-before on the acceptance cases and check ACCEPTANCE.md.

    swift build -j 4
    python3 experiments/phase1-step5/accept.py run unit failing-with tests-not-run added-file tests-only one-left-out
    python3 experiments/phase1-step5/accept.py run 888 885 825 827          # about 2 min each
    python3 experiments/phase1-step5/accept.py run mutants-fixture mutants-early
    python3 experiments/phase1-step5/accept.py check                        # writes acceptance.json and outputs/

It uses helpers of the earlier steps' runners and a work folder of its own, .work/step5/accept/. It needs
the clone of swift-collections that step 2 made under .work/trial/, and for the last two cases the
SwiftMutator binary.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / "phase1-step3"))
import accept as step3  # noqa: E402  (step 3's runner; step 4's, loaded below by its path, imports the same module)
import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location("step4", HERE.parent / "phase1-step4" / "accept.py")
step4 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(step4)  # points step3 at step 4's folders; they are pointed at this step's below

WORK = ROOT / ".work" / "step5" / "accept"
PRS = {  # base, head, the test target Phase 0 ran, Phase 0's category
    "888": ("187c38b16", "172e2d0ef", "ContainersTests", "A"),
    "885": ("aaba16c8c", "02363b16b", "BitCollectionsTests", "A2"),
    "825": ("24b919a5b", "13045ef84", "HeapTests", "B"),
    "827": ("ed857ee87", "5bfbff491", "BasicContainersTests", "C"),
}
MADE = ["failing-with", "tests-not-run", "added-file", "tests-only", "one-left-out"]
MUTANTS = ["mutants-fixture", "mutants-early"]
REPORTS = [*PRS, *MADE]
CASES = ["unit", *REPORTS, *MUTANTS]
step3.WORK, step3.HERE, step3.REPORTS, step3.CASES = WORK, HERE, REPORTS, CASES

MANIFEST = """// swift-tools-version:6.0
import PackageDescription
let package = Package(
  name: "Made",
  targets: [
    .target(name: "Lib"),
    .testTarget(name: "LibTests", dependencies: ["Lib"]),
    .testTarget(name: "OtherTests", dependencies: ["Lib"]),
  ]
)
"""
LIB = "public func twice(_ x: Int) -> Int { x + x }\n"
LIB_TESTS = """import XCTest
import Lib
final class LibTests: XCTestCase {
  func testTwice() { XCTAssertEqual(twice(2), 4) }
}
"""
OTHER_TESTS = """import XCTest
import Lib
final class OtherTests: XCTestCase {
  func testTwiceOfNothing() { XCTAssertEqual(twice(0), 0) }
}
"""
# For each made case: the files its change writes, and the arguments after `swift test`.
CHANGES = {
    # A test that cannot pass, added with a change to the source.
    "failing-with": ({"Sources/Lib/Lib.swift": LIB + "public func thrice(_ x: Int) -> Int { x + x + x }\n",
                      "Tests/LibTests/LibTests.swift": LIB_TESTS.replace("XCTAssertEqual(twice(2), 4)", "XCTAssertEqual(twice(2), 5)")}, []),
    # The change touches OtherTests, and the filter leaves OtherTests out.
    "tests-not-run": ({"Sources/Lib/Lib.swift": LIB + "public func thrice(_ x: Int) -> Int { x + x + x }\n",
                       "Tests/OtherTests/OtherTests.swift": OTHER_TESTS.replace("twice(0), 0)", "twice(0), 0); XCTAssertEqual(twice(1), 2)")},
                      ["--filter", r"^LibTests\."]),
    # A new source file, and a test that uses it.
    "added-file": ({"Sources/Lib/New.swift": "public func neu() -> Int { 1 }\n",
                    "Tests/LibTests/LibTests.swift": LIB_TESTS.replace("}\n}", "}\n  func testNeu() { XCTAssertEqual(neu(), 1) }\n}")}, []),
    # Added after review: the change adds a test to a file, and the filter runs the file's other test only.
    "one-left-out": ({"Sources/Lib/Lib.swift": LIB + "public func thrice(_ x: Int) -> Int { x + x + x }\n",
                      "Tests/LibTests/LibTests.swift": LIB_TESTS.replace("}\n}", "}\n  func testTwiceAgain() { XCTAssertEqual(twice(3), 6) }\n}")},
                     ["--filter", r"^LibTests\.LibTests/testTwice$"]),
    # Only a test file.
    "tests-only": ({"Tests/LibTests/LibTests.swift": LIB_TESTS.replace("}\n}", "}\n  func testTwiceAgain() { XCTAssertEqual(twice(3), 6) }\n}")}, []),
}


def made_project(case):
    project = WORK / "made" / case / "Made"
    if not project.exists():
        base = {"Package.swift": MANIFEST, ".gitignore": ".build/\n", "Sources/Lib/Lib.swift": LIB,
                "Tests/LibTests/LibTests.swift": LIB_TESTS, "Tests/OtherTests/OtherTests.swift": OTHER_TESTS}
        for files, message in ((base, "base"), (CHANGES[case][0], "change")):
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
    if case in PRS:
        base, head, target, _ = PRS[case]
        project = WORK / "swift-collections"
        if not project.exists():
            step3.git(ROOT, "clone", "-q", str(ROOT / ".work" / "trial" / "swift-collections"), str(project))
        step3.git(project, "checkout", "-q", "--detach", head)
        return "fail-before", project, base, [*step3.TRAITS, "--filter", rf"^({target})\."]
    if case in MADE:
        return "fail-before", made_project(case), "HEAD^", CHANGES[case][1]
    if case == "mutants-fixture":
        return "mutants", step3.fixture_project(), "HEAD^", []
    return "mutants", step4.early_project(), "HEAD^", []


def run(case):
    started = time.time()
    if case == "unit":
        return step3.run(case)
    subprocess.run(["swift", "build", "-j", "4"], cwd=ROOT, check=True, capture_output=True)
    command, project, base, test_arguments = prepare(case)
    work, out = WORK / f"{case}-work", WORK / f"{case}.json"
    shutil.rmtree(work, ignore_errors=True)
    out.unlink(missing_ok=True)
    arguments = [str(step3.TELLTALE), command, "--base", base, "--project", str(project), "--work", str(work), "--out", str(out)]
    if command == "mutants":
        arguments += ["--tool", str(step3.TOOL)]
    if test_arguments:
        arguments += ["--", *test_arguments]
    started = time.time()
    done = subprocess.run(arguments, capture_output=True, text=True)
    (WORK / f"{case}.out").write_text(done.stdout + done.stderr)
    (WORK / f"{case}.run.json").write_text(json.dumps({
        "exit_status": done.returncode, "wall_s": round(time.time() - started, 1), "command": command,
        "arguments_after_swift_test": test_arguments, "base": base, "head": step3.git(project, "rev-parse", "HEAD").strip(),
        **step3.code_state()}))
    print(case, "| exit", done.returncode, "|", round(time.time() - started, 1), "s", flush=True)


def load(case):
    return step3.load(case)


def common(case, report, ran, result, exit_status):
    """What every fail-before case has to show, whatever its result."""
    wrong = []
    if report["result"] != result or ran["exit_status"] != exit_status:
        wrong.append(f"{case}: result {report['result']} with exit status {ran['exit_status']}, expected {result} with {exit_status}: "
                     f"{report.get('reason')}")
    if report["commit"] != ran["head"] or report["testArguments"] != ran["arguments_after_swift_test"]:
        wrong.append(f"{case}: the report is of commit {report['commit'][:9]} with {report['testArguments']}, the run of {ran['head'][:9]}")
    return wrong


def undone(case, report, ran):
    """F6: the commit that was built without the change differs from the commit in exactly the files the report
    says were undone, and holds each of them as the merge base does."""
    clones = list((WORK / f"{case}-work" / "without").glob("*/.git"))
    if len(clones) != 1:
        return [f"{case}: {len(clones)} second clones"]
    clone = clones[0].parent

    def names(*args):
        return sorted(p for p in step3.git(clone, "diff", "--no-renames", "--name-only", *args).split("\n") if p)

    def held(commit, path):
        """What a commit holds at a path: its mode, kind and object, or None."""
        listed = subprocess.run(["git", "--literal-pathspecs", "ls-tree", commit, "--", path], cwd=clone, capture_output=True, text=True).stdout
        return listed.split("\t")[0] if listed.strip() else None

    said = sorted(report["filesPutBack"] + report["filesRemoved"])
    kept = {k["path"] for k in report["filesKept"]}
    wrong = []
    if names(ran["head"], "HEAD") != said or not said:
        wrong.append(f"{case}: what was built differs from the commit in {names(ran['head'], 'HEAD')}, the report says {said}")
    if step3.git(clone, "rev-parse", "HEAD^").strip() != ran["head"]:
        wrong.append(f"{case}: what was built is not a commit on top of the commit under test")
    for path in said:
        if held("HEAD", path) != held(report["mergeBase"], path) or (path in report["filesRemoved"]) != (held("HEAD", path) is None):
            wrong.append(f"{case}: {path} is not, in what was built, what it is at the merge base")
    if kept & set(said) or any(k["why"] not in ("test", "manifest") for k in report["filesKept"]):
        wrong.append(f"{case}: a file is both kept and undone, or kept for another reason than test or manifest")
    for path in kept:
        if held("HEAD", path) != held(ran["head"], path):
            wrong.append(f"{case}: {path} was to be kept and is not as the commit has it")
    if sorted(said + list(kept)) != names(report["mergeBase"], ran["head"]):
        wrong.append(f"{case}: undone and kept together are not the files the change touched")
    return wrong


def phase0(case):
    for line in (ROOT / "experiments" / "phase0" / "results.jsonl").read_text().splitlines():
        record = json.loads(line)
        if record["repo"] == "apple/swift-collections" and str(record["pr"]) == case:
            return record
    raise KeyError(case)


def as_console(xunit_id):
    """Phase 0 names a test `Module.Class/method`; the console names it `-[Module.Class method]`."""
    cls, method = xunit_id.split("/", 1)
    return f"-[{cls} {method}]"


def check_pr(case, result, exit_status=0):
    report, ran = load(case)
    if report is None:
        return "unknown", f"the {case} case was not run"
    base, head, target, category = PRS[case]
    record = phase0(case)
    wrong = common(case, report, ran, result, exit_status)
    if not (report["commit"].startswith(head) and report["mergeBase"].startswith(base) and record["category"] == category
            and record["head"].startswith(head) and record["base"].startswith(base) and record["test_scope"] == [target]):
        wrong.append(f"{case}: not the commit, base and test target of Phase 0's record")
    if report["testArguments"] != [*step3.TRAITS, "--filter", rf"^({target})\."] or record["swift_flags"] != step3.TRAITS:
        wrong.append(f"{case}: test arguments {report['testArguments']}, not Phase 0's traits and its test target")
    if report["tests"]["passedWithTheChange"] == 0 or report["tests"]["passedWithTheChange"] != report["tests"]["withTheChange"]:
        wrong.append(f"{case}: {report['tests']['passedWithTheChange']} of {report['tests']['withTheChange']} tests passed with the change")
    wrong += undone(case, report, ran)
    tests, theirs = report["tests"], sorted(as_console(w["id"]) for w in record.get("witnesses") or [])
    said = f"{tests['passedWithTheChange']} tests with the change; without it {len(tests['failWithoutIt'])} fail, " \
           f"{len(tests['cutShortWithoutIt'])} cut short, {tests['notRunWithoutIt']} not run"
    if case == "888":
        if tests["failWithoutIt"] != theirs or len(theirs) != 2 or tests["cutShortWithoutIt"] or tests["notRunWithoutIt"]:
            wrong.append(f"888: {said}; fail: {tests['failWithoutIt']}, Phase 0: {theirs}")
    elif case == "885":
        allowed = {"-[BitCollectionsTests.BitSetCountedTests test_isEqual]", "-[BitCollectionsTests.BitSetCountedTests test_isStrictSubset]"}
        if (tests["failWithoutIt"] or not tests["cutShortWithoutIt"] or not set(tests["cutShortWithoutIt"]) <= allowed
                or not allowed <= set(theirs) or tests["notRunWithoutIt"] == 0):
            wrong.append(f"885: {said}; cut short: {tests['cutShortWithoutIt']}")
    elif case == "825":
        if tests["failWithoutIt"] or tests["cutShortWithoutIt"] or tests["notRunWithoutIt"] or theirs:
            wrong.append(f"825: {said}")
    elif case == "827":
        # ACCEPTANCE.md names one file, RigidDictionaryTests.swift, from Phase 0's record. The build stops at
        # the first test file that fails to compile, and which that is differs from run to run: the first run
        # of this step had that file, a later one UniqueDictionaryTests.swift. So the check is for an error in
        # a test file of the target, and the report says the expectation was too narrow.
        named = {e.split(":")[0] for e in report["buildErrors"]}
        if not named or not all(re.fullmatch(r"Tests/BasicContainersTests/\w+Tests\.swift", n) for n in named):
            wrong.append(f"827: build errors {report['buildErrors']}")
        if tests["notRunWithoutIt"] != tests["passedWithTheChange"]:
            wrong.append(f"827: nothing was built, and {tests['notRunWithoutIt']} of {tests['passedWithTheChange']} tests are counted as not run")
    extra = f"; first error: {report['buildErrors'][0][:110]}" if report["buildErrors"] else ""
    return ("pass" if not wrong else "fail"), (
        f"Phase 0: {category}. Here: {report['result']}; {said}{extra}; {ran['wall_s']} s" if not wrong else wrong)


def check_made():
    want = {"failing-with": ("notDeterminable", 1, "tests do not pass"),
            "tests-not-run": ("notDeterminable", 1, "no XCTest test of its target passed"),
            "one-left-out": ("notDeterminable", 1, "its test testTwiceAgain did not pass"),
            "added-file": ("doesNotBuildWithoutIt", 0, None),
            "tests-only": ("notDeterminable", 1, "nothing to undo")}
    wrong, said = [], []
    for case, (result, exit_status, phrase) in want.items():
        report, ran = load(case)
        if report is None:
            return "unknown", f"the {case} case was not run"
        wrong += common(case, report, ran, result, exit_status)
        if phrase and phrase not in (report.get("reason") or ""):
            wrong.append(f"{case}: reason {report.get('reason')!r}")
        if case == "added-file":
            wrong += undone(case, report, ran)
            if report["filesRemoved"] != ["Sources/Lib/New.swift"] or not any("LibTests.swift" in e and "neu" in e for e in report["buildErrors"]):
                wrong.append(f"added-file: removed {report['filesRemoved']}, errors {report['buildErrors']}")
        if case in ("tests-not-run", "one-left-out"):
            wrong += undone(case, report, ran)
            tests = report["tests"]
            if tests["failWithoutIt"] or tests["cutShortWithoutIt"] or tests["notRunWithoutIt"] or tests["passedWithTheChange"] != 1:
                wrong.append(f"{case}: {tests}")
        said.append(f"{case}: {report['result']}" + (f" ({report['reason']})" if report.get("reason") else ""))
    return ("pass" if not wrong else "fail"), (said if not wrong else wrong)


def check_mutants():
    """F8: `telltale mutants` gives what step 4 recorded for the same two packages."""
    wrong, said = [], []
    for case, recorded in (("mutants-fixture", "fixture"), ("mutants-early", "early")):
        report, ran = load(case)
        if report is None:
            return "unknown", f"the {case} case was not run"
        before = json.loads((HERE.parent / "phase1-step4" / "outputs" / f"{recorded}.json").read_text())
        ours = sorted((key, m["verdict"], m.get("blockEntered"), m.get("ranInBaseline")) for key, m, _l in step3.listed(report))
        theirs = sorted((key, m["verdict"], m.get("blockEntered"), m.get("ranInBaseline")) for key, m, _l in step3.listed(before))
        if ours != theirs or not ours or ran["exit_status"] != 0 or report["commit"] != before["commit"]:
            wrong.append(f"{case}: not the mutants, verdicts and observations step 4 recorded")
        said.append(f"{case}: {len(ours)} mutants as step 4 recorded them")
    unit = WORK / "unit.run.json"
    if not unit.exists():
        return "unknown", "the unit tests were not run"
    unit = json.loads(unit.read_text())
    if unit["exit_status"] != 0 or not unit["test_runs"] or any(r[2] != "passed" for r in unit["test_runs"]):
        wrong.append(f"unit tests: {unit}")
    said.append(f"unit tests: {' + '.join(r[0] for r in unit['test_runs'])} passed")
    return ("pass" if not wrong else "fail"), (said if not wrong else wrong)


def check():
    checks = {
        "F1. #888: tests fail on an assertion without the change": check_pr("888", "testsNotice"),
        "F2. #885: tests are cut short without the change": check_pr("885", "testsNotice"),
        "F3. #825: everything passes without the change": check_pr("825", "noTestNotices"),
        "F4. #827: the tests do not build without the change (which test file the error is in was too narrow: see the report)": check_pr("827", "doesNotBuildWithoutIt"),
        "F5. The made cases": check_made(),
        "F6 is part of F1 to F5: what is undone is what is said": ("pass", "checked in each case above that undoes anything"),
        "F7. Nothing private in these outputs": step3.check_private(),
        "F8. Steps 3 and 4 still hold": check_mutants(),
        "The runs are of this code": step3.check_code(),
    }
    if any(checks[name][0] != "pass" for name in list(checks)[:5]):
        checks["F6 is part of F1 to F5: what is undone is what is said"] = ("fail", "one of F1 to F5 did not pass")
    outputs = HERE / "outputs"
    shutil.rmtree(outputs, ignore_errors=True)
    if step3.check_private()[0] == "pass":
        outputs.mkdir()
        for case in REPORTS:
            shutil.copy(WORK / f"{case}.json", outputs / f"{case}.json")
    record = {name: {"result": result, "evidence": evidence} for name, (result, evidence) in checks.items()}
    record["runs"] = {case: json.loads((WORK / f"{case}.run.json").read_text())
                      for case in CASES if (WORK / f"{case}.run.json").exists()}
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
    if sys.argv[1:] == ["check"]:
        return check()
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.exit(main())
