#!/usr/bin/env python3
"""Phase 1, step 4: run the wrapper on the acceptance cases and check ACCEPTANCE.md.

    swift build -j 4
    python3 experiments/phase1-step4/accept.py run unit early resumed capture no-coverage fixture 888 885
    python3 experiments/phase1-step4/accept.py run failing unblamable other-baseline scratch-path existing-out
    python3 experiments/phase1-step4/accept.py run early-step3     # the same package with step 3's wrapper
    python3 experiments/phase1-step4/accept.py check               # writes acceptance.json and outputs/

It uses step 3's runner and checks (experiments/phase1-step3/accept.py) with a work folder of its own,
.work/step4/accept/, and adds the cases and checks of this step. `early-step3` needs step 3's wrapper
built in a checkout of its own: see OLD below.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / "phase1-step3"))
import accept as step3  # noqa: E402

WORK = ROOT / ".work" / "step4" / "accept"
step3.WORK, step3.HERE = WORK, HERE
step3.REPORTS = ["early", "resumed", "capture", "no-coverage", *step3.REPORTS]
step3.CASES = ["unit", *step3.REPORTS, "scratch-path", "existing-out"]
# Step 3's wrapper, built from its last commit in a checkout of its own:
#   git worktree add .work/step4/old 5925100 && (cd .work/step4/old && swift build -j 4)
OLD = ROOT / ".work" / "step4" / "old" / ".build" / "out" / "Products" / "Debug" / "telltale"
OLD_COMMIT = "5925100"

MANIFEST = """// swift-tools-version:6.0
import PackageDescription
let package = Package(
  name: "Early",
  targets: [.target(name: "Lib"), .testTarget(name: "LibTests", dependencies: ["Lib"])]
)
"""
LIB = """public func plainEarly(_ value: Int) -> Int {
  if value == 0 { return 42 }
  return value + 1
}

@_alwaysEmitIntoClient
public func clientEarly(_ value: Int) -> Int {
  if value == 0 { return 42 }
  return value + 1
}

@_alwaysEmitIntoClient
public func clientWhole(_ a: Int, _ b: Int) -> Int {
  a + b
}

@inlinable
public func inlinableEarly(_ value: Int) -> Int {
  if value == 0 { return 42 }
  return value + 1
}

public func unreached(_ x: Int) -> Int {
  x + 1
}

@_alwaysEmitIntoClient
public func clientUnreached(_ x: Int) -> Int {
  x + 1
}
"""
TESTS = """import XCTest
import Lib
final class LibTests: XCTestCase {
  func testPlainEarly() { XCTAssertEqual(plainEarly(0), 42) }
  func testClientEarly() { XCTAssertEqual(clientEarly(0), 42) }
  func testClientWhole() { XCTAssertEqual(clientWhole(2, 3), 5) }
  func testInlinableEarly() { XCTAssertEqual(inlinableEarly(0), 42) }
}
"""
# By the text of the line a mutant is on: the group of C1 it belongs to.
BELOW_THE_RETURN, RAN, NEVER_CALLED = "below the return every test takes", "ran", "in a function no test calls"
GROUPS = {"return value + 1": BELOW_THE_RETURN, "if value == 0 { return 42 }": RAN, "a + b": RAN, "x + 1": NEVER_CALLED}


# A line that starts inside code that did not run and goes on with code that did. Added after review: the
# count llvm-cov shows beside line 5 is 0, and the mutants on `n + 45` run in every test.
RESUMED_LIB = """public func seed() -> Int { 3 }
public func suffix(_ left: Bool, _ n: Int) -> Int {
  _ = left && (
    seed() == 0
  ); return n + 45
}
"""
RESUMED_TESTS = """import XCTest
import Lib
final class LibTests: XCTestCase {
  func testSuffixRuns() { _ = suffix(false, 2) }
  func testSeed() { XCTAssertEqual(seed(), 3) }
}
"""


# Code that runs at another time than the code it is written in. Added after the second review: the closure
# is never called, so its region has a count of 0, and its capture list is evaluated when the closure is made.
CAPTURE_LIB = """public func record(_ n: Int) -> Int { n }
public func make(_ n: Int) -> () -> Int {
  return { [
    x = record(n + 10)
  ] in
    x
  }
}
"""
CAPTURE_TESTS = """import XCTest
import Lib
final class LibTests: XCTestCase {
  func testMake() { _ = make(2) }
  func testRecord() { XCTAssertEqual(record(1), 1) }
}
"""


def package(name, lib, tests):
    """A package with one commit `base` and one commit `change` that adds all of its code."""
    project = WORK / name
    if not project.exists():
        for folder in ("Sources/Lib", "Tests/LibTests"):
            (project / folder).mkdir(parents=True)
        (project / "Package.swift").write_text(MANIFEST)
        (project / ".gitignore").write_text(".build/\n")
        (project / "Sources/Lib/Lib.swift").write_text("// Nothing yet.\n")
        (project / "Tests/LibTests/LibTests.swift").write_text("import XCTest\n")
        step3.git(project, "init", "-q")
        step3.git(project, "add", "-A")
        step3.git(project, "commit", "-q", "-m", "base")
        (project / "Sources/Lib/Lib.swift").write_text(lib)
        (project / "Tests/LibTests/LibTests.swift").write_text(tests)
        step3.git(project, "add", "-A")
        step3.git(project, "commit", "-q", "-m", "change")
    return project


def early_project():
    return package("Early", LIB, TESTS)


_prepare = step3.prepare


def prepare(case):
    if case in ("early", "early-step3"):
        return early_project(), "HEAD^", step3.TOOL, [], {}
    if case == "no-coverage":  # the same package, with coverage turned off by the user's own argument
        return early_project(), "HEAD^", step3.TOOL, ["--disable-code-coverage"], {}
    if case == "resumed":
        return package("Resumed", RESUMED_LIB, RESUMED_TESTS), "HEAD^", step3.TOOL, [], {}
    if case == "capture":
        return package("Capture", CAPTURE_LIB, CAPTURE_TESTS), "HEAD^", step3.TOOL, [], {}
    return _prepare(case)


step3.prepare = prepare


def run(case):
    if case != "early-step3":
        return step3.run(case)
    current = step3.TELLTALE
    step3.TELLTALE = OLD
    try:
        step3.run(case)
    finally:
        step3.TELLTALE = current
    record = json.loads((WORK / f"{case}.run.json").read_text())
    record["wrapper_commit"] = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=OLD.parents[4], capture_output=True, text=True).stdout.strip()
    (WORK / f"{case}.run.json").write_text(json.dumps(record))


def by_group(report):
    groups = {}
    for _key, m, line in step3.listed(report):
        groups.setdefault(GROUPS.get(line["text"], f"no group for {line['text']!r}"), []).append((line["line"], m))
    return groups


def coverage_read(case, report):
    note = report.get("coverage") or {}
    return [] if note.get("read") is True and not note.get("filesNotUsed") else [f"{case}: coverage {note}"]


def check_early():
    report, ran = step3.load("early")
    old, old_ran = step3.load("early-step3")
    if report is None or old is None:
        return "unknown", "the early or the early-step3 case was not run"
    wrong = coverage_read("early", report) + step3.counts_disagree("early", report)
    groups = by_group(report)
    # For each group: the verdicts it may have, ranInBaseline, and blockEntered (what the tool recorded).
    want = {BELOW_THE_RETURN: ({"notReached"}, False, True), RAN: ({"killed", "survived"}, True, True),
            NEVER_CALLED: ({"notReached"}, False, False)}
    for group in groups:
        if group not in want:
            wrong.append(group)
    said = []
    for group, (verdicts, ran_in_baseline, block_entered) in want.items():
        found = groups.get(group, [])
        if not found:
            wrong.append(f"no mutant {group}")
        for line, m in found:
            if (m["verdict"] not in verdicts or m.get("ranInBaseline") is not ran_in_baseline
                    or m.get("blockEntered") is not block_entered):
                wrong.append(f"line {line}, {m['before']} to {m['after']}: {m['verdict']}, ranInBaseline "
                             f"{m.get('ranInBaseline')}, blockEntered {m.get('blockEntered')}")
        said.append(f"{len(found)} {group}: {sorted({m['verdict'] for _l, m in found})}, ranInBaseline {ran_in_baseline}, "
                    f"blockEntered {block_entered}")
    if report["status"] != "judged" or ran["exit_status"] != 0:
        wrong.append(f"status {report['status']}, exit status {ran['exit_status']}")
    # The same package, at the same commit, with step 3's wrapper: the same mutants, the first group "survived".
    before = by_group(old).get(BELOW_THE_RETURN, [])
    if not old_ran.get("wrapper_commit", "").startswith(OLD_COMMIT):
        wrong.append(f"early-step3 was run with the wrapper at {old_ran.get('wrapper_commit')}, not {OLD_COMMIT}")
    if (old_ran["exit_status"] != 0 or old["status"] != "judged"
            or len({old_ran["head"], ran["head"], old["commit"], report["commit"]}) != 1
            or report["testArguments"] or old["testArguments"]):
        wrong.append("the run with step 3's wrapper did not judge, or the two runs are not of one commit with no arguments")
    if sorted(key for key, _m, _l in step3.listed(old)) != sorted(key for key, _m, _l in step3.listed(report)):
        wrong.append("the two wrappers did not report the same mutants")
    if len(before) != len(groups.get(BELOW_THE_RETURN, [])) or any(m["verdict"] != "survived" for _l, m in before):
        wrong.append(f"with step 3's wrapper the mutants below the return are {[m['verdict'] for _l, m in before]}")
    said.append(f"with step 3's wrapper the {len(before)} below the return were survived")
    return ("pass" if not wrong else "fail"), (said if not wrong else wrong)


def check_ran(case, want):
    """Every mutant's ranInBaseline is what its verdict asks for: `want` maps a verdict to the value."""
    report, _ = step3.load(case)
    if report is None:
        return [f"the {case} case was not run"], ""
    wrong = coverage_read(case, report)
    found = step3.listed(report)
    for key, m, _line in found:
        if m["verdict"] in want and m.get("ranInBaseline") is not want[m["verdict"]]:
            wrong.append(f"{case}: {key[0]}:{key[1]} {m['before']} to {m['after']}: {m['verdict']}, ranInBaseline {m.get('ranInBaseline')}")
    tally = {}
    for _key, m, _line in found:
        tally[(m["verdict"], m.get("ranInBaseline"))] = tally.get((m["verdict"], m.get("ranInBaseline")), 0) + 1
    return wrong, ", ".join(f"{n} {v} with ranInBaseline {r}" for (v, r), n in sorted(tally.items(), key=str))


def check_fixture():
    result, evidence = step3.check_fixture()
    wrong, said = check_ran("fixture", {"killed": True, "survived": True, "notReached": False})
    return ("pass" if result == "pass" and not wrong else "fail" if result != "unknown" else "unknown"), (
        [evidence, said] if result == "pass" and not wrong else [evidence, *wrong])


def check_888():
    result, evidence = step3.check_pr("888")
    wrong, said = check_ran("888", {"killed": True})
    return ("pass" if result == "pass" and not wrong else "fail" if result != "unknown" else "unknown"), (
        [evidence, said] if result == "pass" and not wrong else [evidence, *wrong])


def check_885():
    report, ran = step3.load("885")
    if report is None:
        return "unknown", "the 885 case was not run"
    base, head, pattern, step2_run, _tests = step3.PRS["885"]
    step2 = json.loads(step3.RUNS.read_text())[step2_run]
    theirs = {(m["path"], m["line"], m["column"], m["operator"], m["before"], m["after"]):
              ("killed" if m["class"].startswith("killed") else "survived" if m["class"] == "survived, its code ran" else m["class"])
              for m in step2["mutants"]}
    found = step3.listed(report)
    wrong = coverage_read("885", report) + step3.counts_disagree("885", report) + step3.untouched("885", ran["head"])
    if len(found) != len(theirs) or {key for key, _m, _l in found} != set(theirs):
        wrong.append("the mutants are not those of step 2")
    if not (report["commit"].startswith(head) and ran["head"].startswith(head) and report["mergeBase"].startswith(base)):
        wrong.append(f"commit {report['commit'][:9]} and merge base {report['mergeBase'][:9]}, expected {head} and {base}")
    arguments = [*step3.TRAITS, "--filter", pattern]
    if report["testArguments"] != arguments or ran["arguments_after_swift_test"] != arguments or step2["test_filter"] != pattern:
        wrong.append(f"test arguments {report['testArguments']}, given as {ran['arguments_after_swift_test']}")
    measured = []
    for key, m, _line in found:
        was = theirs.get(key)
        if was == "killed":
            if m["verdict"] != "killed" or m.get("ranInBaseline") is not True:
                wrong.append(f"{key[0]}:{key[1]}: killed in step 2, here {m['verdict']} with ranInBaseline {m.get('ranInBaseline')}")
        elif was == "survived":
            ok = (m["verdict"], m.get("ranInBaseline")) in (("survived", True), ("notReached", False))
            if not ok:
                wrong.append(f"{key[0]}:{key[1]}: survived in step 2, here {m['verdict']} with ranInBaseline {m.get('ranInBaseline')}")
            measured.append(f"{key[0].split('/')[-1]}:{key[1]}:{key[2]} {m['before']} to {m['after']}: {m['verdict']}")
    if report["status"] != "judged" or ran["exit_status"] != 0 or [a["ended"] for a in report["attempts"]] != ["ran"]:
        wrong.append(f"status {report['status']}, exit status {ran['exit_status']}")
    killed = sum(1 for _k, m, _l in found if m["verdict"] == "killed")
    return ("pass" if not wrong else "fail"), (
        [f"{killed} killed, each with ranInBaseline true; the 12 that step 3 called survived, by coverage:", *measured,
         f"{ran['wall_s']} s"] if not wrong else wrong)


def check_contradiction():
    """C5, as far as it still stands: the unit tests that hold it passed. See the report for the half that was wrong."""
    out = WORK / "unit.out"
    if not out.exists():
        return "unknown", "the unit tests were not run"
    text = step3.plain(out)
    names = ["aFileWhoseCoverageContradictsAKillIsNotUsed", "aBlockNotEnteredOnALineThatRanIsNoContradiction",
             "aKilledMutantWithNoAnswerForItsLineSaysNothingAgainstTheFile"]
    missing = [n for n in names if f"Test {n}() passed after" not in text]
    return ("pass" if not missing else "fail"), (f"{len(names)} unit tests seen to pass by name" if not missing else missing)


def check_no_coverage():
    """C6: with coverage turned off, the wrapper gives what step 3's wrapper gives, and says coverage was not read."""
    report, ran = step3.load("no-coverage")
    old, _ = step3.load("early-step3")
    if report is None or old is None:
        return "unknown", "the no-coverage or the early-step3 case was not run"
    wrong = step3.counts_disagree("no-coverage", report)
    note = report.get("coverage") or {}
    if note.get("read") is not False or not note.get("whyNot"):
        wrong.append(f"coverage {note}")
    ours = sorted((key, m["verdict"], m.get("ranInBaseline")) for key, m, _l in step3.listed(report))
    theirs = sorted((key, m["verdict"], None) for key, m, _l in step3.listed(old))
    if ours != theirs:
        wrong.append("the verdicts are not those of step 3's wrapper, or a mutant has ranInBaseline")
    if report["status"] != "judged" or ran["exit_status"] != 0 or report["testArguments"] != ["--disable-code-coverage"]:
        wrong.append(f"status {report['status']}, exit status {ran['exit_status']}, arguments {report['testArguments']}")
    text = step3.plain(WORK / "unit.out") if (WORK / "unit.out").exists() else ""
    names = ["withNoCoverageNothingChanges", "refusesWhatIsNotACoverageExport"]
    wrong += [f"no passing line for the unit test {n}" for n in names if f"Test {n}() passed after" not in text]
    return ("pass" if not wrong else "fail"), (
        f"{len(ours)} mutants as step 3's wrapper has them, none with ranInBaseline; coverage not read: {note.get('whyNot')}"
        if not wrong else wrong)


def check_resumed():
    """Added after review: a line that starts in code that did not run and goes on with code that did."""
    report, ran = step3.load("resumed")
    if report is None:
        return "unknown", "the resumed case was not run"
    wrong = coverage_read("resumed", report) + step3.counts_disagree("resumed", report)
    on = {"); return n + 45": [], "seed() == 0": []}
    for _key, m, line in step3.listed(report):
        if line["text"] in on:
            on[line["text"]].append(m)
    for m in on["); return n + 45"]:
        if (m["verdict"], m.get("ranInBaseline")) != ("survived", True):
            wrong.append(f"on the line that goes on with code that ran: {m['before']} to {m['after']}: {m['verdict']}, {m.get('ranInBaseline')}")
    for m in on["seed() == 0"]:
        if (m["verdict"], m.get("ranInBaseline")) != ("notReached", False):
            wrong.append(f"on the line that did not run: {m['before']} to {m['after']}: {m['verdict']}, {m.get('ranInBaseline')}")
    if not on["); return n + 45"] or not on["seed() == 0"]:
        wrong.append(f"no mutant on one of the two lines: {[len(v) for v in on.values()]}")
    if report["status"] != "judged" or ran["exit_status"] != 0:
        wrong.append(f"status {report['status']}, exit status {ran['exit_status']}")
    return ("pass" if not wrong else "fail"), (
        f"{len(on['); return n + 45'])} mutants on the line that goes on with code that ran: survived, ranInBaseline true; "
        f"{len(on['seed() == 0'])} on the line that did not run: not reached, false" if not wrong else wrong)


def check_capture():
    """Added after the second review: code that runs when the code it is written in does not."""
    report, ran = step3.load("capture")
    if report is None:
        return "unknown", "the capture case was not run"
    wrong = coverage_read("capture", report) + step3.counts_disagree("capture", report)
    found = [m for _key, m, line in step3.listed(report) if line["text"] == "x = record(n + 10)"]
    if not found:
        wrong.append("no mutant on the line of the capture list")
    for m in found:
        if (m["verdict"], m.get("blockEntered"), m.get("ranInBaseline")) != ("survived", True, None):
            wrong.append(f"{m['before']} to {m['after']}: {m['verdict']}, blockEntered {m.get('blockEntered')}, "
                         f"ranInBaseline {m.get('ranInBaseline')}")
    if report["status"] != "judged" or ran["exit_status"] != 0:
        wrong.append(f"status {report['status']}, exit status {ran['exit_status']}")
    return ("pass" if not wrong else "fail"), (
        f"{len(found)} mutants in the capture list of a closure that is never called: survived, with no answer from coverage"
        if not wrong else wrong)


def check():
    checks = {
        "C1. The early-return package": check_early(),
        "C2. Step 2's fixture": check_fixture(),
        "C3. swift-collections #888": check_888(),
        "C4. swift-collections #885": check_885(),
        "C5. Coverage that contradicts a killed mutant is not used (unit tests; half of C5 was wrong, see the report)": check_contradiction(),
        "C6. No coverage, no change": check_no_coverage(),
        "Added after review. A line that starts in code that did not run and goes on with code that did": check_resumed(),
        "Added after the second review. Code that runs at another time than it is written in": check_capture(),
        "C7. Step 3: lines": step3.check_lines(),
        "C7. Step 3: the baseline check": step3.check_baselines(),
        "C7. Step 3: refusals": step3.check_refusals(),
        "C7. Step 3: nothing private in these outputs": step3.check_private(),
        "The runs are of this code": step3.check_code(),
    }
    outputs = HERE / "outputs"
    shutil.rmtree(outputs, ignore_errors=True)
    if step3.check_private()[0] == "pass":
        outputs.mkdir()
        for case in step3.REPORTS:
            shutil.copy(WORK / f"{case}.json", outputs / f"{case}.json")
    record = {name: {"result": result, "evidence": evidence} for name, (result, evidence) in checks.items()}
    record["runs"] = {case: json.loads((WORK / f"{case}.run.json").read_text())
                      for case in [*step3.CASES, "early-step3"] if (WORK / f"{case}.run.json").exists()}
    (HERE / "acceptance.json").write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n")
    for name, (result, evidence) in checks.items():
        print(f"{result:<8}{name}\n        {evidence}")
    return 0 if all(result == "pass" for result, _ in checks.values()) else 1


def main():
    cases = [*step3.CASES, "early-step3"]
    if len(sys.argv) >= 3 and sys.argv[1] == "run" and all(case in cases for case in sys.argv[2:]):
        WORK.mkdir(parents=True, exist_ok=True)
        for case in sys.argv[2:]:
            run(case)
        return 0
    if sys.argv[1:] == ["check"]:
        return check()
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.exit(main())
