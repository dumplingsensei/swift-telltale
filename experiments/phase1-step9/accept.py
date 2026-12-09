#!/usr/bin/env python3
"""Phase 1, step 9: run fail-before as it keeps a changed file that is no target's, and check ACCEPTANCE.md.

    swift build -j 4
    python3 experiments/phase1-step9/accept.py run unit printed-quiet printed-noticed printed-skip crash-xctest \\
        crash-swift-testing same-name skips-itself skips-without skips-without-printed exits-early \\
        split-declaration tests-in-library st-touched st-left-out odd-declarations nested-class st-switched-off \\
        inherited-in-support inherited-across-targets fixture-outside fixture-alone root-tests failing-with \\
        tests-not-run added-file tests-only one-left-out
    python3 experiments/phase1-step9/accept.py run 888 885 825 827          # about 1 to 2 min each
    python3 experiments/phase1-step9/accept.py run mutants-fixture mutants-early
    python3 experiments/phase1-step9/accept.py old                          # builds step 8's tool and runs it once
    python3 experiments/phase1-step9/accept.py check                        # writes acceptance.json and outputs/

It runs step 8's cases again and three of its own, with the runners of the steps before and a work folder
of its own, .work/step9/accept/. `old` makes a worktree of this repository at the commit step 8's tool was
last merged at.
"""
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

spec = importlib.util.spec_from_file_location("step8", HERE.parent / "phase1-step8" / "accept.py")
step8 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(step8)
step7, step6, step5, step3 = step8.step7, step8.step6, step8.step5, step8.step3

WORK = ROOT / ".work" / "step9" / "accept"
OLD_COMMIT = "231daa9"  # main with step 8 and what followed it merged: the tool that undoes a file of no target
OLD = ROOT / ".work" / "step9" / "old"
NEW = ["fixture-outside", "fixture-alone", "root-tests"]
PRINTED = [*step8.PRINTED, *NEW]
REPORTS = [*step6.PRS, *PRINTED, *step6.MADE]
CASES = ["unit", *REPORTS, *step6.MUTANTS]
step8.WORK = step7.WORK = step6.WORK = step3.WORK = step5.WORK = WORK
step8.PRINTED = step7.PRINTED = step6.PRINTED = PRINTED
step8.REPORTS = step7.REPORTS = step6.REPORTS = step3.REPORTS = REPORTS
step8.CASES = step7.CASES = step6.CASES = step3.CASES = CASES
step8.HERE = HERE
step6.OLD = OLD

FIXTURE = "Fixtures/expected.txt"
# A test that reads what it expects from a file at the package's root, outside its target's folder.
SNAPSHOT = """}
  func testSnapshot() throws {
    let root = URL(fileURLWithPath: #filePath).deletingLastPathComponent().deletingLastPathComponent().deletingLastPathComponent()
    let expected = try String(contentsOf: root.appendingPathComponent("Fixtures/expected.txt"), encoding: .utf8)
    XCTAssertEqual(expected.trimmingCharacters(in: .whitespacesAndNewlines), String(twice(2)))
  }
}"""
WITH_FIXTURE = {**step6.BASE, FIXTURE: "5\n", "Tests/LibTests/LibTests.swift": step6.LIB_TESTS.replace("}\n}", SNAPSHOT)}
# A package whose test target is at its root, and names its sources.
ROOT_MANIFEST = """// swift-tools-version:6.0
import PackageDescription
let package = Package(
  name: "Printed",
  targets: [
    .target(name: "Lib"),
    .testTarget(name: "RootTests", dependencies: ["Lib"], path: ".", sources: ["RootTests"]),
  ]
)
"""
ROOT_TESTS = "import XCTest\nimport Lib\nfinal class RootTests: XCTestCase {\n  func testTwice() { XCTAssertEqual(twice(2), 4) }\n}\n"
step7.BASES.update({
    "fixture-outside": WITH_FIXTURE, "fixture-alone": WITH_FIXTURE,
    "root-tests": {"Package.swift": ROOT_MANIFEST, ".gitignore": ".build/\n", "Sources/Lib/Lib.swift": step6.LIB,
                   "RootTests/RootTests.swift": ROOT_TESTS, "notes.txt": "first\n"},
})
step6.CHANGES.update({
    # F2. The change corrects the fixture and adds a function no test calls.
    "fixture-outside": {FIXTURE: "4\n", "Sources/Lib/Lib.swift": step6.UNUSED},
    # F3. The change corrects the fixture and nothing else.
    "fixture-alone": {FIXTURE: "4\n"},
    # F4. A file that is nobody's, beside a test target at the root.
    "root-tests": {"notes.txt": "second\n", "Sources/Lib/Lib.swift": step6.UNUSED},
})
summed = step6.summed
undone_as_step5_has_it = step5.undone


def undone(case, report, ran):
    """Step 5's check of what was undone, which knows two kinds of kept file. A file kept as no target's is
    held to what they are: it is not among the files undone, and what was built does not differ from the
    commit in it."""
    files = [{**file, "why": "test"} if file["why"] == "noTarget" else file for file in report["filesKept"]]
    return undone_as_step5_has_it(case, {**report, "filesKept": files}, ran)


step5.undone = undone


def old():
    """F2: step 8's tool, built from its commit in a worktree, on the commit of fixture-outside."""
    if not OLD.exists():
        step3.git(ROOT, "worktree", "add", "--detach", str(OLD), OLD_COMMIT)
    subprocess.run(["swift", "build", "-j", "4"], cwd=OLD, check=True, capture_output=True)
    step6.run("fixture-outside", telltale=OLD / ".build" / "out" / "Products" / "Debug" / "telltale", label="old-fixture-outside")


def kept(report, why):
    return sorted(file["path"] for file in report["filesKept"] if file["why"] == why)


def kept_only(report, path):
    """Whether the one file an output has as kept is this one, as no target's."""
    return report["filesKept"] == [{"path": path, "why": "noTarget"}]


def check_prs():
    """F1. Step 8's check of the four, which was written for the schema before this one."""
    load = step3.load

    def as_before(case):
        report, ran = load(case)
        return (None if report is None else {**report, "schema": "telltale.failBefore/1"}), ran

    step3.load = as_before
    try:
        result, evidence = step8.check_prs()
    finally:
        step3.load = load
    if result != "pass":
        return result, evidence
    apart = {}
    for case in step6.PRS:
        report = load(case)[0]
        if report["schema"] != "telltale.failBefore/2":
            return "fail", [f"{case}: schema {report['schema']}"]
        apart[case] = kept(report, "noTarget")
    return "pass", evidence + [f"files of no target that were kept: {apart}"]


def check_fixture():
    result, evidence = summed([("fixture-outside", dict(result="noTestNotices", exit_status=0, passed=(7, 7)))])
    if result != "pass":
        return result, evidence
    report = step3.load("fixture-outside")[0]
    if not kept_only(report, FIXTURE) or report["filesPutBack"] != ["Sources/Lib/Lib.swift"] or report["filesRemoved"]:
        return "fail", [f"kept as no target's: {kept(report, 'noTarget')}; put back: {report['filesPutBack']}"]
    before, ran = step3.load("old-fixture-outside")
    if before is None:
        return "unknown", "step 8's tool was not run on the commit of fixture-outside"
    if before["commit"] != report["commit"] or not ran["commit"].startswith(OLD_COMMIT):
        return "fail", [f"step 8's tool at {ran['commit'][:9]} ran on {before['commit'][:9]}, the case is of {report['commit'][:9]}"]
    if before["result"] != "testsNotice" or before["tests"]["failWithoutIt"] != ["-[LibTests.LibTests testSnapshot]"] \
            or FIXTURE not in before["filesPutBack"]:
        return "fail", [f"step 8's tool gives {before['result']} for that commit, with {before['tests']['failWithoutIt']}"]
    return "pass", evidence + [f"{FIXTURE} is kept as no target's, and one file is put back",
                               f"step 8's tool on that commit: {before['result']}, {before['tests']['failWithoutIt']}, with the fixture put back"]


def check_alone():
    result, evidence = summed([("fixture-alone", dict(result="notDeterminable", exit_status=1, passed=(7, 7), undoes=False,
                                                      phrases=["files that are no target's", "nothing to undo"]))])
    if result != "pass":
        return result, evidence
    report = step3.load("fixture-alone")[0]
    if not kept_only(report, FIXTURE) or report["filesPutBack"] or report["filesRemoved"] or (WORK / "fixture-alone-work" / "without").exists():
        return "fail", ["the fixture is not the one kept file, a file is said to be undone, or a second clone was made"]
    return "pass", evidence + ["the fixture is the one kept file, nothing is said to be undone, and no second build was made"]


def check_root():
    result, evidence = summed([("root-tests", dict(result="noTestNotices", exit_status=0, passed=(1, 1)))])
    if result != "pass":
        return result, evidence
    report = step3.load("root-tests")[0]
    if not kept_only(report, "notes.txt") or report["filesPutBack"] != ["Sources/Lib/Lib.swift"]:
        return "fail", [f"kept as no target's: {kept(report, 'noTarget')}; put back: {report['filesPutBack']}"]
    return "pass", evidence + ["notes.txt is kept as no target's, beside a test target at the root"]


def check_receipt():
    """F5. What a receipt says of files that are no target's."""
    folder = WORK / "receipts-of-kept"
    shutil.rmtree(folder, ignore_errors=True)

    def receipt(source, name):
        out = folder / name
        done = subprocess.run([str(step3.TELLTALE), "receipt", "--fail-before", str(source), "--out-dir", str(out)], capture_output=True, text=True)
        return done, out

    wrong = []
    done, out = receipt(WORK / "fixture-outside.json", "with")
    if done.returncode != 0:
        return "fail", [f"no receipt of fixture-outside: {done.stderr.strip()[:200]}"]
    summary = (out / "receipt.md").read_text().replace("\n", " ")
    made = json.loads((out / "receipt.json").read_text())
    if f"and 1 as no target's: `{FIXTURE}`" not in summary or "is not undone, since what it is for is not known" not in summary \
            or "Files of the change undone for this: 1 of 2." not in summary:
        wrong.append("the summary does not name the fixture as kept and no target's, of 2 files")
    if made["withoutTheChange"]["filesKeptOfNoTarget"] != [FIXTURE] or made["schema"] != "telltale.receipt/2":
        wrong.append(f"receipt.json: {made['withoutTheChange'].get('filesKeptOfNoTarget')}, schema {made['schema']}")
    done, out = receipt(WORK / "st-touched.json", "without")
    summary = (out / "receipt.md").read_text().replace("\n", " ") if done.returncode == 0 else ""
    if "The others are tests and manifests, and were kept." not in summary or "no target's" in summary:
        wrong.append("a receipt of an output with no such file speaks of files that are no target's, or was not made")
    # Of a result that is not determinable: the file is named there too. And a change of tests only says
    # nothing of such files, in its reason or beside it.
    done, out = receipt(WORK / "fixture-alone.json", "alone")
    summary = (out / "receipt.md").read_text().replace("\n", " ") if done.returncode == 0 else ""
    if f"1 of the files of the change is no target's: `{FIXTURE}`" not in summary:
        wrong.append("a receipt of a result that is not determinable does not name the kept file")
    done, out = receipt(WORK / "tests-only.json", "tests-only")
    if done.returncode != 0 or "no target's" in (out / "receipt.md").read_text():
        wrong.append("a receipt of a change of tests only speaks of files that are no target's, or was not made")
    done, out = receipt(HERE.parent / "phase1-step8" / "outputs" / "885.json", "older")
    if done.returncode != 2 or out.exists() and any(out.iterdir()) or "telltale.failBefore/1" not in done.stderr:
        wrong.append(f"an output of the schema before: exit status {done.returncode}, {done.stderr.strip()[:120]!r}")
    return ("pass" if not wrong else "fail"), (
        "the fixture is named in the summary and in receipt.json, of a result that is not determinable too; a receipt of an output "
        "with no such file says nothing of them; "
        "an output of telltale.failBefore/1 is refused" if not wrong else wrong)


def check_step8():
    """F6. L2 to L6 of step 8 and its cases added after review. L2 without the part that is of step 7's tool."""
    wrong, shown = [], []
    checks = {"L2": lambda: summed([("st-touched", dict(result="noTestNotices", exit_status=0, passed=(7, 7)))]),
              "L3": step8.check_left_out, "L4": step8.check_odd, "L5": step8.check_nested, "L6": step8.check_made_before,
              "added after review": step8.check_after_review}
    for name, check in checks.items():
        result, evidence = check()
        if result == "unknown":
            return result, evidence
        if result != "pass":
            wrong.append(f"{name}: {evidence}")
        shown.append(f"{name}: {result}")
    return ("pass" if not wrong else "fail"), (shown if not wrong else wrong)


def check():
    checks = {
        "F1. The four pull requests give what they gave": check_prs(),
        "F2. A fixture outside the test target's folder": check_fixture(),
        "F3. A change of such a file alone": check_alone(),
        "F4. A package with a test target at its root": check_root(),
        "F5. The receipt says what was kept": check_receipt(),
        "F6. Step 8's cases give their results": check_step8(),
        "F7. What is undone is what is said": step6.check_undone(),
        "F7. Nothing private in the outputs": step3.check_private(),
        "F8. The other check still holds": step5.check_mutants(),
        "F10. The unit tests pass": step8.check_unit(),
        "The runs are of this code": step3.check_code(),
    }
    outputs = HERE / "outputs"
    shutil.rmtree(outputs, ignore_errors=True)
    if checks["F7. Nothing private in the outputs"][0] == "pass":
        outputs.mkdir()
        for case in REPORTS:
            shutil.copy(WORK / f"{case}.json", outputs / f"{case}.json")
    checks["F9. The receipt's checks"] = step8.check_words()
    record = {name: {"result": result, "evidence": evidence} for name, (result, evidence) in checks.items()}
    record["runs"] = {case: json.loads((WORK / f"{case}.run.json").read_text())
                      for case in [*CASES, "old-fixture-outside"] if (WORK / f"{case}.run.json").exists()}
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
