#!/usr/bin/env python3
"""Phase 1, step 3: run the wrapper on the acceptance cases and check ACCEPTANCE.md.

    python3 experiments/phase1-step3/accept.py run fixture      # about 45 s
    python3 experiments/phase1-step3/accept.py run 888          # about 80 s
    python3 experiments/phase1-step3/accept.py run 885          # about 7 min
    python3 experiments/phase1-step3/accept.py run failing unblamable other-baseline
    python3 experiments/phase1-step3/accept.py check            # writes acceptance.json and outputs/

It needs the wrapper built (`swift build -j 4`), the SwiftMutator binary of step 2, and step 2's
clone of swift-collections and fixture package under .work/trial/. One case runs at a time.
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
PRS = {  # base, merge commit, test filter, the run of step 2 to compare with
    "888": ("187c38b16", "172e2d0ef", r"^(ContainersTests)\.", "G"),
    "885": ("aaba16c8c", "02363b16b", r"^(BitCollectionsTests)\.", "E"),
}
CASES = ["fixture", "888", "885", "failing", "unblamable", "other-baseline"]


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
        base, head, pattern, _ = PRS[case]
        project = WORK / "swift-collections"
        if not project.exists():
            git(ROOT, "clone", "-q", str(ROOT / ".work" / "trial" / "swift-collections"), str(project))
        git(project, "checkout", "-q", "--detach", head)
        return project, base, TOOL, [*TRAITS, "--filter", pattern], {}
    if case == "fixture":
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


def run(case):
    project, base, tool, test_arguments, extra = prepare(case)
    work, out = WORK / f"{case}-work", WORK / f"{case}.json"
    shutil.rmtree(work, ignore_errors=True)
    out.unlink(missing_ok=True)
    command = [str(TELLTALE), "mutants", "--base", base, "--tool", str(tool), "--project", str(project),
               "--work", str(work), "--out", str(out)]
    if test_arguments:
        command += ["--", *test_arguments]
    started = time.time()
    done = subprocess.run(command, capture_output=True, text=True, env={**os.environ, **extra})
    (WORK / f"{case}.out").write_text(done.stdout + done.stderr)
    (WORK / f"{case}.run.json").write_text(json.dumps({
        "exit_status": done.returncode, "wall_s": round(time.time() - started, 1),
        "arguments_after_swift_test": test_arguments, "base": base, "tool": "the stand-in" if tool == FAKE else "SwiftMutator"}))
    print(case, "| exit", done.returncode, "|", round(time.time() - started, 1), "s", flush=True)


def mutants(report):
    return {(f["path"], line["line"], m["column"], m["mutationOperator"], m["before"], m["after"]): (m, line)
            for f in report["files"] for line in f["lines"] for m in line["mutants"]}


def load(case):
    out, ran = WORK / f"{case}.json", WORK / f"{case}.run.json"
    if not out.exists() or not ran.exists():
        return None, None
    return json.loads(out.read_text()), json.loads(ran.read_text())


def check_fixture():
    report, ran = load("fixture")
    if report is None:
        return "unknown", "the fixture case was not run"
    want = {fixture.KILLED: "killed", fixture.BOTH: "killed", fixture.SURVIVED: "survived",
            fixture.NOT_RUN: "notReached", fixture.TIMED_OUT: "notDeterminable", fixture.NO_COMPILE: "notDeterminable"}
    found, wrong, seen = mutants(report), [], set()
    for (_path, _line, _column, _op, before, after), (m, line) in found.items():
        key = (line["text"], before, after)
        seen.add(key)
        if key not in fixture.EXPECTED:
            wrong.append(f"no expectation for {key}")
            continue
        expected = "notDeterminable" if line["text"] == "a < b ? a : b" else want[fixture.EXPECTED[key][0]]
        if m["verdict"] != expected:
            wrong.append(f"{key}: {m['verdict']}, expected {expected}")
        if fixture.EXPECTED[key][0] == fixture.TIMED_OUT and m.get("reason") != "timedOut":
            wrong.append(f"{key}: reason {m.get('reason')}, expected timedOut")
    wrong += [f"not reported: {key}" for key in fixture.EXPECTED if key not in seen]
    on_the_line = [m for (m, line) in found.values() if line["text"] == "a < b ? a : b"]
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
    return ("pass" if not wrong else "fail"), (f"{len(found)} mutants, totals {totals}, attempts {ended}" if not wrong else wrong)


def check_pr(case):
    report, ran = load(case)
    if report is None:
        return "unknown", f"the {case} case was not run"
    step2 = json.loads(RUNS.read_text())[PRS[case][3]]
    theirs = {(m["path"], m["line"], m["column"], m["operator"], m["before"], m["after"]):
              ("killed" if m["class"].startswith("killed") else
               "survived" if m["class"] == "survived, its code ran" else m["class"]) for m in step2["mutants"]}
    ours = {key: m["verdict"] for key, (m, _line) in mutants(report).items()}
    wrong = [f"{key}: {ours.get(key)} here, {theirs.get(key)} in step 2"
             for key in sorted(set(ours) | set(theirs)) if ours.get(key) != theirs.get(key)]
    ended = [a["ended"] for a in report["attempts"]]
    if ended != ["ran"]:
        wrong.append(f"attempts ended {ended}, expected one run")
    if report["status"] != "judged" or ran["exit_status"] != 0:
        wrong.append(f"status {report['status']}, exit status {ran['exit_status']}")
    tally = {v: sum(1 for x in ours.values() if x == v) for v in ("killed", "survived", "notReached", "notDeterminable")}
    return ("pass" if not wrong else "fail"), (
        f"{len(ours)} mutants, each as in run {PRS[case][3]} of step 2: {tally}; {ran['wall_s']} s" if not wrong else wrong)


def check_lines():
    wrong, said = [], []
    for case, want in (("885", {"changedInSourceFiles": 34, "withMutants": 10, "changedInTestFiles": 15}),
                       ("888", {"changedInSourceFiles": 2})):
        report, _ = load(case)
        if report is None:
            return "unknown", f"the {case} case was not run"
        lines = report["counts"]["lines"]
        wrong += [f"#{case}: {name} is {lines[name]}, expected {value}" for name, value in want.items() if lines[name] != value]
        if lines["changedInSourceFiles"] != lines["blankOrComment"] + lines["withMutants"] + lines["withoutMutants"]:
            wrong.append(f"#{case}: the three kinds of line do not add up to the lines counted")
        per_file = {f["path"]: f["changedLines"] for f in report["files"] if f["kind"] == "source"}
        said.append(f"#{case}: {lines} by file {per_file}")
    return ("pass" if not wrong else "fail"), (said if not wrong else wrong)


def check_baselines():
    wrong, said = [], []
    for case, tests in (("fixture", 5), ("888", 58), ("885", 129)):
        report, _ = load(case)
        if report is None:
            return "unknown", f"the {case} case was not run"
        baseline = report.get("baseline") or {}
        if baseline.get("tests") != tests or baseline.get("sameInInstrumentedBuild") is not True:
            wrong.append(f"{case}: {baseline}, expected {tests} tests, the same in the instrumented build")
        said.append(f"{case}: {baseline.get('tests')} tests in both")
    return ("pass" if not wrong else "fail"), (said if not wrong else wrong)


def check_refusals():
    wrong, said = [], []
    for case, phrase in (("failing", "tests do not pass"), ("unblamable", "no mutant could be blamed"),
                         ("other-baseline", "the unchanged project ran")):
        report, ran = load(case)
        if report is None:
            return "unknown", f"the {case} case was not run"
        counts = report["counts"]["mutants"]
        judged = counts["killed"] + counts["survived"] + counts["notReached"]
        if report["status"] != "nothingJudged" or ran["exit_status"] != 1 or judged or phrase not in (report.get("reason") or ""):
            wrong.append(f"{case}: status {report['status']}, exit status {ran['exit_status']}, {judged} judged, "
                         f"reason {report.get('reason')!r}")
        said.append(f"{case}: nothing judged, exit status 1: {report.get('reason')}")
    return ("pass" if not wrong else "fail"), (said if not wrong else wrong)


def check_private():
    host = socket.gethostname().split(".")[0].lower()
    patterns = [r"/Users/", r"/Volumes/", r"/private/", r"/tmp/", r"/var/folders", r"\.local\b"]
    wrong, files = [], 0
    for case in CASES:
        out = WORK / f"{case}.json"
        if not out.exists():
            return "unknown", f"the {case} case was not run"
        text = out.read_text()
        files += 1
        wrong += [f"{case}.json matches {p}" for p in patterns if re.search(p, text)]
        if len(host) > 3 and host in text.lower():
            wrong.append(f"{case}.json holds this machine's name")
    return ("pass" if not wrong else "fail"), (f"{files} outputs hold no absolute path and no host name" if not wrong else wrong)


def check():
    checks = {
        "A1. The fixture": check_fixture(),
        "A2. swift-collections #888": check_pr("888"),
        "A3. swift-collections #885": check_pr("885"),
        "A4. Lines": check_lines(),
        "A5. The baseline check": check_baselines(),
        "A6. It refuses when it should (the three runs; the four demotions are unit tests)": check_refusals(),
        "A7. Nothing private in the output": check_private(),
    }
    (HERE / "outputs").mkdir(exist_ok=True)
    for case in CASES:
        if (WORK / f"{case}.json").exists():
            shutil.copy(WORK / f"{case}.json", HERE / "outputs" / f"{case}.json")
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
