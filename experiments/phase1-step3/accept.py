#!/usr/bin/env python3
"""Phase 1, step 3: run the wrapper on the acceptance cases and check ACCEPTANCE.md.

    swift build -j 4
    python3 experiments/phase1-step3/accept.py run unit         # the wrapper's own tests, seconds
    python3 experiments/phase1-step3/accept.py run fixture      # about 50 s
    python3 experiments/phase1-step3/accept.py run 888          # about 80 s
    python3 experiments/phase1-step3/accept.py run 885          # about 7 min
    python3 experiments/phase1-step3/accept.py run failing unblamable other-baseline scratch-path existing-out
    python3 experiments/phase1-step3/accept.py check            # writes acceptance.json and outputs/

It needs the SwiftMutator binary of step 2, and step 2's clone of swift-collections and fixture
package under .work/trial/. One case runs at a time. `check` reads what the runs left under
.work/step3/accept/ and judges every expectation from that, not from what the wrapper says of itself
where another source exists.
"""
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / "phase1-step2"))
import fixture  # noqa: E402  (step 2's fixture package and what its source dictates)

WORK = ROOT / ".work" / "step3" / "accept"
TELLTALE = ROOT / ".build" / "out" / "Products" / "Debug" / "telltale"
TOOL = ROOT / ".work" / "tools" / "SwiftMutator" / ".build" / "out" / "Products" / "Release" / "swift-mutator"
FAKE = HERE / "fake_tool.py"
RUNS = HERE.parent / "phase1-step2" / "runs.json"
TRAITS = ["--traits", "UnstableHashedContainers,UnstableContainersPreview,UnstableSortedCollections"]
PRS = {  # base, merge commit, test filter, the run of step 2 to compare with, tests in the baseline
    "888": ("187c38b16", "172e2d0ef", r"^(ContainersTests)\.", "G", 58),
    "885": ("aaba16c8c", "02363b16b", r"^(BitCollectionsTests)\.", "E", 129),
}
REPORTS = ["fixture", "888", "885", "failing", "unblamable", "other-baseline"]  # cases that leave a report
CASES = ["unit", *REPORTS, "scratch-path", "existing-out"]


def git(folder, *args):
    return subprocess.run(["git", "-c", "user.name=fixture", "-c", "user.email=fixture@example.invalid",
                           "-c", "advice.detachedHead=false", *args],
                          cwd=folder, check=True, capture_output=True, text=True).stdout


def fixture_project():
    """A clean clone of step 2's fixture package: one commit `base`, one commit `change`."""
    if not fixture.PROJECT.exists():
        fixture.make()
    project = WORK / "Fixture"
    if not project.exists():
        git(ROOT, "clone", "-q", str(fixture.PROJECT), str(project))
    return project


def prepare(case):
    """Returns (project, base, tool, test arguments, environment)."""
    if case in PRS:
        base, head, pattern = PRS[case][:3]
        project = WORK / "swift-collections"
        if not project.exists():
            git(ROOT, "clone", "-q", str(ROOT / ".work" / "trial" / "swift-collections"), str(project))
        git(project, "checkout", "-q", "--detach", head)
        return project, base, TOOL, [*TRAITS, "--filter", pattern], {}
    if case == "fixture":
        return fixture_project(), "HEAD^", TOOL, [], {}
    if case == "scratch-path":  # a shared build folder, which would let a second build land on the first
        return fixture_project(), "HEAD^", TOOL, ["--scratch-path", str(WORK / "shared-build")], {}
    if case == "existing-out":  # --out names a folder that is there, with a file in it
        return fixture_project(), "HEAD^", TOOL, [], {}
    if case == "failing":  # the same package with one test that cannot pass
        project = WORK / "Failing"
        if not project.exists():
            git(ROOT, "clone", "-q", str(fixture_project()), str(project))
            test = project / "Tests/LibTests/LibTests.swift"
            text = test.read_text()
            assert "XCTAssertEqual(countUp(to: 3), 3)" in text
            test.write_text(text.replace("XCTAssertEqual(countUp(to: 3), 3)", "XCTAssertEqual(countUp(to: 3), 4)"))
            git(project, "commit", "-q", "-am", "a test that fails")
        return project, "HEAD~2", TOOL, [], {}
    return fixture_project(), "HEAD^", FAKE, [], {"FAKE_TOOL_MODE": case}


CODE = ["Package.swift", "Sources", "Tests"]
# The unit tests that show one mutant turned into "not determinable", as A6 lists them: a pass whose log
# is not the baseline's run, a failure without the code run, a pass without the code run where no mutant
# was recorded as run, and a planned mutant with no result or two.
DEMOTIONS = ["passingIsNotSurvivedUnlessTheRunIsShownWhole", "aFailedTestWithoutTheCodeRunIsNotDeterminable",
             "notReachedNeedsAMutantOfTheRunThatIsItselfJudgedAndRecordedAsRun", "everyListedMutantGetsOneJudgement"]


def code_state():
    """The commit checked out, and whether the wrapper's code differs from it."""
    return {"commit": git(ROOT, "rev-parse", "HEAD").strip(), "code_uncommitted": bool(git(ROOT, "status", "--porcelain", "--", *CODE))}


def run(case):
    started = time.time()
    if case == "unit":
        done = subprocess.run(["swift", "test", "-j", "4"], cwd=ROOT, capture_output=True, text=True)
        said = re.findall(r"Test run with (\d+) tests? in (\d+) suites? (passed|failed)", done.stdout + done.stderr)
        record = {"exit_status": done.returncode, "wall_s": round(time.time() - started, 1), "test_runs": said, **code_state()}
    else:
        subprocess.run(["swift", "build", "-j", "4"], cwd=ROOT, check=True, capture_output=True)  # the binary is this code's
        started = time.time()
        project, base, tool, test_arguments, extra = prepare(case)
        work, out = WORK / f"{case}-work", WORK / f"{case}.json"
        shutil.rmtree(work, ignore_errors=True)
        if case == "existing-out":
            out = WORK / "existing-out-folder"
            out.mkdir(exist_ok=True)
            (out / "kept.txt").write_text("not the wrapper's to remove\n")
        else:
            out.unlink(missing_ok=True)
        command = [str(TELLTALE), "mutants", "--base", base, "--tool", str(tool), "--project", str(project),
                   "--work", str(work), "--out", str(out)]
        if test_arguments:
            command += ["--", *test_arguments]
        done = subprocess.run(command, capture_output=True, text=True, env={**os.environ, **extra})
        record = {"exit_status": done.returncode, "wall_s": round(time.time() - started, 1),
                  "arguments_after_swift_test": ["--scratch-path", "<a folder>"] if case == "scratch-path" else test_arguments,
                  "base": base, "head": git(project, "rev-parse", "HEAD").strip(),
                  "tool": "the stand-in" if tool == FAKE else "SwiftMutator", **code_state()}
    (WORK / f"{case}.out").write_text(done.stdout + done.stderr)
    (WORK / f"{case}.run.json").write_text(json.dumps(record))
    print(case, "| exit", done.returncode, "|", record["wall_s"], "s", flush=True)


def listed(report):
    """Every mutant of a report, as (identity, mutant, its line). Not a dictionary: a repeat has to show."""
    return [((f["path"], line["line"], m["column"], m["mutationOperator"], m["before"], m["after"]), m, line)
            for f in report["files"] for line in f["lines"] for m in line["mutants"]]


def load(case):
    out, ran = WORK / f"{case}.json", WORK / f"{case}.run.json"
    if not out.exists() or not ran.exists():
        return None, None
    return json.loads(out.read_text()), json.loads(ran.read_text())


def counts_disagree(case, report):
    """Where a report's counts are not what its own list of mutants and lines adds up to."""
    found = listed(report)
    counts, lines = report["counts"]["mutants"], report["counts"]["lines"]
    tally = {v: sum(1 for _k, m, _l in found if m["verdict"] == v)
             for v in ("killed", "survived", "notReached", "notDeterminable")}
    wrong = [f"{case}: counts {name} as {counts[name]}, and lists {tally[name]}" for name in tally if counts[name] != tally[name]]
    if counts["total"] != len(found):
        wrong.append(f"{case}: counts {counts['total']} mutants, and lists {len(found)}")
    if lines["withMutants"] != sum(len(f["lines"]) for f in report["files"]):
        wrong.append(f"{case}: counts {lines['withMutants']} lines with mutants, and lists another number")
    if lines["changedInSourceFiles"] != sum(f["changedLines"] for f in report["files"]):
        wrong.append(f"{case}: counts {lines['changedInSourceFiles']} changed source lines, and its files add up to another number")
    return wrong


def plain(path):
    return re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", path.read_text(errors="replace"))


def tests_passed(log):
    """The tests a console log names as passed, sorted, and how many lines name any other outcome."""
    text = plain(log)
    passed = re.findall(r"Test Case '(.+?)' passed \(", text) + re.findall(r"\bTest (?!Case |Suite |run |case )(.+?) passed after ", text)
    others = len(re.findall(r"Test Case '.+?' (?:failed|skipped) \(|\bTest (?!Case |Suite |run |case ).+? (?:failed after |skipped[.:])", text))
    return sorted(passed), others


def attempts_of(case):
    """For each attempt of a case, in order: its folder, the tool's one log folder, and the clone."""
    found = []
    for folder in sorted((WORK / f"{case}-work").glob("attempt-*")):
        logs = [d for d in folder.glob("*_muter_logs/*") if d.is_dir()]
        # The clone, not the tool's copy of it, which holds a .git folder too.
        clone = next(d for d in folder.iterdir() if (d / ".git").exists() and not d.name.endswith("_plan.noindex"))
        found.append((folder, logs[0] if len(logs) == 1 else None, clone))
    return found


def untouched(case, head):
    """What each attempt left on disk: a clone that is still the commit under test, and one build, in the copy."""
    problems = []
    baseline = next(d for d in (WORK / f"{case}-work" / "baseline").iterdir() if (d / ".git").exists())
    for folder, logs, clone in attempts_of(case):
        status = git(clone, "status", "--porcelain").split("\n")
        if [s for s in status if s and s != "?? muter-mappings.json"]:
            problems.append(f"{folder.name}: the clone has other changes than the tool's plan: {status}")
        if git(clone, "rev-parse", "HEAD").strip() != head:
            problems.append(f"{folder.name}: the clone's HEAD is not the commit under test")
        for what in (["rev-parse", "HEAD^{tree}"], ["describe", "--always"], ["log", "-1", "--format=%H %ct %s"]):
            if git(clone, *what) != git(baseline, *what):
                problems.append(f"{folder.name}: `git {' '.join(what)}` differs from the unchanged clone's")
        if logs is None or list(logs.glob("failed build*")):
            problems.append(f"{folder.name}: not one log folder, or the tool built again in the same folder")
        copy = folder / f"{clone.name}_plan.noindex"  # what was built: the tool's copy, which holds the .git folder too
        for what in (["rev-parse", "HEAD"], ["describe", "--always"], ["log", "-1", "--format=%H %ct %s"]):
            if not (copy / ".git").exists() or git(copy, *what) != git(baseline, *what):
                problems.append(f"{folder.name}: in the copy that was built, `git {' '.join(what)}` differs from the unchanged clone's")
        builds = sorted(str(p.parent.relative_to(folder)) for p in folder.glob("*/.build"))
        if builds != [f"{clone.name}_plan.noindex"]:
            problems.append(f"{folder.name}: build folders in {builds}, expected one, in the copy")
    return problems


def check_fixture():
    report, ran = load("fixture")
    if report is None:
        return "unknown", "the fixture case was not run"
    want = {fixture.KILLED: "killed", fixture.BOTH: "killed", fixture.SURVIVED: "survived",
            fixture.NOT_RUN: "notReached", fixture.TIMED_OUT: "notDeterminable", fixture.NO_COMPILE: "notDeterminable"}
    found, wrong, seen = listed(report), [], []
    for (_path, _line, _column, _op, before, after), m, line in found:
        key = (line["text"], before, after)
        seen.append(key)
        if key not in fixture.EXPECTED:
            wrong.append(f"no expectation for {key}")
            continue
        expected = "notDeterminable" if line["text"] == "a < b ? a : b" else want[fixture.EXPECTED[key][0]]
        if m["verdict"] != expected:
            wrong.append(f"{key}: {m['verdict']}, expected {expected}")
        if fixture.EXPECTED[key][0] == fixture.TIMED_OUT and m.get("reason") != "timedOut":
            wrong.append(f"{key}: reason {m.get('reason')}, expected timedOut")
    wrong += [f"not reported: {key}" for key in fixture.EXPECTED if key not in seen]
    if len(seen) != len(set(seen)):
        wrong.append("a mutant is reported twice")
    on_the_line = [m for _key, m, line in found if line["text"] == "a < b ? a : b"]
    reasons = sorted(m.get("reason") or "" for m in on_the_line)
    if not (len(on_the_line) == 4 and "doesNotCompile" in reasons
            and set(reasons) <= {"doesNotCompile", "leftOutWithItsLine"}):
        wrong.append(f"the four mutants of the line that does not compile have reasons {reasons}")
    if not any(m.get("reason") == "doesNotCompile" and re.search(r"'<='|'!='", m.get("detail") or "")
               for m in on_the_line):
        wrong.append("no mutant carries the compiler's error")
    ended = [a["ended"] for a in report["attempts"]]
    if ended != ["buildFailed", "ran"]:
        wrong.append(f"attempts ended {ended}, expected a failed build and then a run")
    counts = report["counts"]["mutants"]
    totals = (counts["killed"], counts["survived"], counts["notReached"], counts["notDeterminable"], counts["total"])
    if totals != (7, 3, 2, 5, 17):
        wrong.append(f"totals {totals}, expected (7, 3, 2, 5, 17)")
    if report["status"] != "judged" or ran["exit_status"] != 0:
        wrong.append(f"status {report['status']}, exit status {ran['exit_status']}")

    # What the attempts left on disk, not what the report says of them.
    attempts = attempts_of("fixture")
    if len(attempts) != 2 or any(logs is None for _f, logs, _c in attempts):
        wrong.append(f"{len(attempts)} attempt folders, or one without exactly one log folder")
    else:
        (first, first_logs, _), (second, second_logs, _) = attempts
        first_results = [json.loads(line) for line in (first_logs / "results.jsonl").read_text().splitlines()]
        if [line["kind"] for line in first_results] != ["stopped"]:
            wrong.append("the first attempt's results file holds more than the line that says it stopped")
        second_results = [json.loads(line) for line in (second_logs / "results.jsonl").read_text().splitlines()]
        if sum(line["kind"] == "mutant" for line in second_results) != 13:
            wrong.append("the second attempt did not test 13 mutants")
    wrong += untouched("fixture", ran["head"]) + counts_disagree("fixture", report)
    return ("pass" if not wrong else "fail"), (
        f"{len(found)} mutants, totals {totals}, attempts {ended}, one build folder per attempt, "
        "and every clone is still the commit" if not wrong else wrong)


def check_pr(case):
    report, ran = load(case)
    if report is None:
        return "unknown", f"the {case} case was not run"
    base, head, pattern, step2_run, _tests = PRS[case]
    step2 = json.loads(RUNS.read_text())[step2_run]
    theirs = [((m["path"], m["line"], m["column"], m["operator"], m["before"], m["after"]),
               "killed" if m["class"].startswith("killed") else
               "survived" if m["class"] == "survived, its code ran" else m["class"]) for m in step2["mutants"]]
    ours = [(key, m["verdict"]) for key, m, _line in listed(report)]
    wrong = []
    if len(dict(ours)) != len(ours) or len(dict(theirs)) != len(theirs):
        wrong.append("a mutant appears twice, here or in step 2")
    ours_by, theirs_by = dict(ours), dict(theirs)
    wrong += [f"{key}: {ours_by.get(key)} here, {theirs_by.get(key)} in step 2"
              for key in sorted(set(ours_by) | set(theirs_by)) if ours_by.get(key) != theirs_by.get(key)]
    ended = [a["ended"] for a in report["attempts"]]
    if ended != ["ran"] or len(attempts_of(case)) != 1:
        wrong.append(f"attempts ended {ended} in {len(attempts_of(case))} folders, expected one run")
    if report["status"] != "judged" or ran["exit_status"] != 0:
        wrong.append(f"status {report['status']}, exit status {ran['exit_status']}")
    if not (report["commit"].startswith(head) and ran["head"].startswith(head) and report["mergeBase"].startswith(base)):
        wrong.append(f"commit {report['commit'][:9]} and merge base {report['mergeBase'][:9]}, expected {head} and {base}")
    if report["testArguments"] != [*TRAITS, "--filter", pattern] or step2["test_filter"] != pattern:
        wrong.append(f"test arguments {report['testArguments']}")
    wrong += untouched(case, ran["head"]) + counts_disagree(case, report)
    tally = {v: sum(1 for _k, x in ours if x == v) for v in ("killed", "survived", "notReached", "notDeterminable")}
    return ("pass" if not wrong else "fail"), (
        f"{len(ours)} mutants at {head}, each as in run {step2_run} of step 2: {tally}; {ran['wall_s']} s" if not wrong else wrong)


def check_lines():
    wrong, said = [], []
    for case, want, per_file in (
            ("885", {"changedInSourceFiles": 34, "withMutants": 10, "changedInTestFiles": 15},
             {"Sources/BitCollections/BitSet/BitSet.Counted.swift": 12,
              "Sources/InternalCollectionsUtilities/Range+Extras.swift": 22}),
            ("888", {"changedInSourceFiles": 2},
             {"Sources/ContainersPreview/Protocols/Container/Container+SpanwiseZip.swift": 2})):
        report, _ = load(case)
        if report is None:
            return "unknown", f"the {case} case was not run"
        lines = report["counts"]["lines"]
        wrong += [f"#{case}: {name} is {lines[name]}, expected {value}" for name, value in want.items() if lines[name] != value]
        if lines["changedInSourceFiles"] != lines["blankOrComment"] + lines["withMutants"] + lines["withoutMutants"]:
            wrong.append(f"#{case}: the three kinds of line do not add up to the lines counted")
        found = {f["path"]: f["changedLines"] for f in report["files"]}
        if found != per_file:
            wrong.append(f"#{case}: lines by file {found}, expected {per_file}")
        with_mutants = sum(len(f["lines"]) for f in report["files"])
        if with_mutants != lines["withMutants"]:
            wrong.append(f"#{case}: {with_mutants} lines listed with mutants, {lines['withMutants']} counted")
        said.append(f"#{case}: {lines}, by file {list(found.values())}")
    return ("pass" if not wrong else "fail"), (said if not wrong else wrong)


def check_baselines():
    """From the two logs themselves: the wrapper's run of the unchanged project, and the tool's baseline."""
    wrong, said = [], []
    for case, tests in (("fixture", 5), ("888", PRS["888"][4]), ("885", PRS["885"][4])):
        report, _ = load(case)
        if report is None:
            return "unknown", f"the {case} case was not run"
        own, own_others = tests_passed(WORK / f"{case}-work" / "baseline.log")
        logs = attempts_of(case)[-1][1]
        tool, tool_others = tests_passed(logs / "baseline run.log")
        if not (own == tool and len(own) == tests and own_others == 0 and tool_others == 0):
            wrong.append(f"{case}: {len(own)} passed in the wrapper's log and {len(tool)} in the tool's, the same "
                         f"names: {own == tool}; other outcomes: {own_others} and {tool_others}; expected {tests}")
        baseline = report.get("baseline") or {}
        if baseline != {"tests": tests, "skipped": 0, "sameInInstrumentedBuild": True}:
            wrong.append(f"{case}: the report says {baseline}")
        said.append(f"{case}: {len(own)} tests, the same names in both logs, all passed")
    return ("pass" if not wrong else "fail"), (said if not wrong else wrong)


def check_refusals():
    wrong, said = [], []
    for case, phrase in (("failing", "tests do not pass"), ("unblamable", "no mutant could be blamed"),
                         ("other-baseline", "or with other outcomes (for one: -[LibTests.LibTests testPick")):
        report, ran = load(case)
        if report is None:
            return "unknown", f"the {case} case was not run"
        counts = report["counts"]["mutants"]
        judged = counts["killed"] + counts["survived"] + counts["notReached"]
        wrong += counts_disagree(case, report)
        if report["status"] != "nothingJudged" or ran["exit_status"] != 1 or judged or phrase not in (report.get("reason") or ""):
            wrong.append(f"{case}: status {report['status']}, exit status {ran['exit_status']}, {judged} judged, "
                         f"reason {report.get('reason')!r}")
        said.append(f"{case}: nothing judged, exit status 1: {report.get('reason')}")
    report, _ = load("other-baseline")
    if report and "ran 5 tests and the build with the switches in it ran 5" not in (report.get("reason") or ""):
        wrong.append("other-baseline: the two baselines do not hold the same number of tests, so a count would tell them apart")

    ran = WORK / "scratch-path.run.json"
    if not ran.exists():
        return "unknown", "the scratch-path case was not run"
    status = json.loads(ran.read_text())["exit_status"]
    refused = "--scratch-path is not supported" in (WORK / "scratch-path.out").read_text()
    if status != 2 or not refused or (WORK / "scratch-path.json").exists() or (WORK / "shared-build").exists():
        wrong.append(f"scratch-path: exit status {status}, refusal printed: {refused}, or something was built or written")
    said.append("scratch-path: refused before anything was built, exit status 2")

    ran = WORK / "existing-out.run.json"
    if not ran.exists():
        return "unknown", "the existing-out case was not run"
    status = json.loads(ran.read_text())["exit_status"]
    kept = WORK / "existing-out-folder" / "kept.txt"
    if status != 2 or not kept.exists() or (WORK / "existing-out-work").exists():
        wrong.append(f"existing-out: exit status {status}, the file in the folder still there: {kept.exists()}")
    said.append("existing-out: refused, and what --out named was left as it was, exit status 2")

    unit = WORK / "unit.run.json"
    if not unit.exists():
        return "unknown", "the unit tests were not run"
    unit = json.loads(unit.read_text())
    runs = unit["test_runs"]
    if unit["exit_status"] != 0 or not runs or any(r[2] != "passed" for r in runs):
        wrong.append(f"unit tests: {unit}")
    said_by_tests = plain(WORK / "unit.out")
    missing = [name for name in DEMOTIONS if not re.search(rf"\bTest {name}\(\) passed after", said_by_tests)]
    if missing:
        wrong.append(f"unit tests: no passing line for {missing}")
    said.append(f"unit tests: {' + '.join(r[0] for r in runs)} passed, among them the {len(DEMOTIONS)} that hold the demotions")
    return ("pass" if not wrong else "fail"), (said if not wrong else wrong)


def check_code():
    """Every case was run with the wrapper's code as it is at the commit checked out now.

    For the unit tests that is the sources and the tests. For the other cases it is what the binary is
    built from: the sources.
    """
    wrong = []
    for case in CASES:
        ran = WORK / f"{case}.run.json"
        if not ran.exists():
            return "unknown", f"the {case} case was not run"
        state = json.loads(ran.read_text())
        paths = CODE if case == "unit" else CODE[:2]
        same = subprocess.run(["git", "diff", "--quiet", state["commit"], "HEAD", "--", *paths], cwd=ROOT).returncode == 0
        if state["code_uncommitted"] or not same or git(ROOT, "status", "--porcelain", "--", *CODE):
            wrong.append(f"{case}: run at {state['commit'][:9]}, uncommitted code then: {state['code_uncommitted']}, "
                         f"the same code as now: {same}")
    return ("pass" if not wrong else "fail"), (f"all {len(CASES)} cases ran with the code of the commit checked out" if not wrong else wrong)


def check_private():
    host = socket.gethostname()
    values = {"the work folder": str(WORK), "the repository": str(ROOT), "the home folder": str(Path.home()),
              "the host name": host, "the short host name": host.split(".")[0]}
    patterns = [r"/Users/", r"/Volumes/", r"/private/", r"/tmp/", r"/var/folders", r"\.local\b", r"/opt/", r"(?<![<>\w])/[A-Za-z]\w+/\w+/"]
    wrong, files = [], 0
    for case in REPORTS:
        out = WORK / f"{case}.json"
        if not out.exists():
            return "unknown", f"the {case} case was not run"
        text = out.read_text()
        files += 1
        wrong += [f"{case}.json holds {name}" for name, value in values.items() if len(value) > 3 and value.lower() in text.lower()]
        wrong += [f"{case}.json matches {p}" for p in patterns if re.search(p, text)]
    return ("pass" if not wrong else "fail"), (
        f"{files} outputs hold none of this machine's folders or names, and nothing that reads as an absolute path"
        if not wrong else wrong)


def check():
    checks = {
        "A1. The fixture": check_fixture(),
        "A2. swift-collections #888": check_pr("888"),
        "A3. swift-collections #885": check_pr("885"),
        "A4. Lines": check_lines(),
        "A5. The baseline check": check_baselines(),
        "A6. It refuses when it should": check_refusals(),
        "A7. Nothing private in the output (for these six outputs; see the report for what it cannot cover)": check_private(),
        "The runs are of this code": check_code(),
    }
    outputs = HERE / "outputs"
    shutil.rmtree(outputs, ignore_errors=True)
    if check_private()[0] == "pass":  # an output that fails A7 is not copied anywhere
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
