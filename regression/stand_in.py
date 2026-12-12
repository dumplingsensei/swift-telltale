#!/usr/bin/env python3
"""A stand-in for SwiftMutator, for two cases the real tool does not produce on demand.

It answers the two commands telltale mutants issues and writes the files the
real tool would, so that telltale's handling of them can be checked.
FAKE_TOOL_MODE chooses the case:

  unblamable       the build of the copy fails with an error above every switch
                   in the file, so the switch nearest above it does not exist
  other-baseline   the run finishes, and its baseline log names as many tests
                   as the package has, one of them under another name

It is the stand-in of step 3 of Phase 1 (experiments/phase1-step3/fake_tool.py),
with this text changed and nothing else. regression/run.py uses it, on step 2's
fixture package.
"""
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

MUTANT = {
    "id": "Lib_0000000000000000_ReplaceReturnValue_28_3_584", "filePath": "Sources/Lib/Lib.swift",
    "mutationOperatorId": "ReplaceReturnValue", "position": {"line": 28, "column": 3, "utf8Offset": 584},
    "snapshot": {"before": "a + b", "after": "0", "description": "replaced the return value"},
}


SWITCH = '  if __SwiftMutator_0.environment["%s"] != nil, __SwiftMutator_0.ran {\n' % MUTANT["id"]


def xctest(tests):
    """XCTest's lines for one class of passing tests, as `swift test --verbose` prints them."""
    cls = tests[0].split(" ")[0].split(".")[1]
    lines = [f"Test Suite '{cls}' started at 2026-12-09 12:00:00.000."]
    for test in tests:
        lines += [f"Test Case '-[{test}]' started.", f"Test Case '-[{test}]' passed (0.001 seconds)."]
    plural = "test" if len(tests) == 1 else "tests"
    return lines + [f"Test Suite '{cls}' passed at 2026-12-09 12:00:00.001.",
                    f"\t Executed {len(tests)} {plural}, with 0 failures (0 unexpected) in 0.001 (0.001) seconds"]


def test_log(renamed):
    """The fixture's five tests, all passing. With `renamed`, testPick has another name."""
    pick = "testPicked" if renamed else "testPick"
    lines = xctest(["LibTests.LibTests testCountUp", "LibTests.LibTests testLower", f"LibTests.LibTests {pick}"])
    lines += xctest(["LibCrashTests.LibCrashTests testPickAsIndex"])
    lines += ["Test run started.", "Test totals() started.", "Test totals() passed after 0.001 seconds.",
              "Test run with 1 test in 0 suites passed after 0.001 seconds."]
    return "\n".join(lines) + "\n"


def main():
    command, project = sys.argv[1], Path.cwd()
    copy = project.parent / f"{project.name}_plan.noindex"
    mode = os.environ["FAKE_TOOL_MODE"]
    if command == "mutate-without-running":
        shutil.copytree(project, copy, ignore=shutil.ignore_patterns(".git", ".build"))
        with open(copy / MUTANT["filePath"], "a") as rewritten:  # a switch, below every line of the file
            rewritten.write(SWITCH)
        (project / "muter-mappings.json").write_text(json.dumps({
            "formatVersion": 4, "mutatedProject": f"../{copy.name}",
            "mappings": [{"filePath": MUTANT["filePath"], "mappings": [MUTANT]}]}))
        return 0
    if command != "run-without-mutating":
        return 64
    logs = project.parent / f"{project.name}_muter_logs" / "session"
    logs.mkdir(parents=True)
    if mode == "unblamable":
        (logs / "baseline run.log").write_text(
            f"{copy.resolve()}/Sources/Lib/Lib.swift:1:1: error: something no mutant is to blame for\n")
        (logs / "results.jsonl").write_text(json.dumps(
            {"kind": "stopped", "step": "baseline", "detail": "baselineTestFailed", "reason": "failed"}) + "\n")
        return 3
    if mode == "other-baseline":
        (copy / ".build").mkdir()
        (copy / ".build" / "Lib.swiftmodule").write_text("")  # what a build would leave
        (logs / "baseline run.log").write_text(test_log(renamed=True))
        (logs / "mutant.log").write_text(
            f"Mutant:    {MUTANT['filePath']}:28:3\nOperator:  ReplaceReturnValue\n" + test_log(renamed=True))
        lines = [
            {"kind": "header", "session": 1, "usingTestPlan": True, "timeoutSeconds": 20,
             "provenance": {"swiftMutator": {
                 "version": "stand-in", "executableSHA256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}}},
            {"kind": "mutant", "session": 1, "path": MUTANT["filePath"], "line": 28, "column": 3,
             "mutationOperatorId": "ReplaceReturnValue", "snapshot": MUTANT["snapshot"], "outcome": "passed",
             "activated": True, "endedBy": "exited", "exitStatus": 0, "log": "mutant.log", "switchID": MUTANT["id"]},
            {"kind": "end", "session": 1, "reason": "finished", "recorded": 1},
        ]
        (logs / "results.jsonl").write_text("".join(json.dumps(line) + "\n" for line in lines))
        return 0
    return 64


if __name__ == "__main__":
    sys.exit(main())
