#!/usr/bin/env python3
"""A stand-in for SwiftMutator, for two cases the real tool does not produce on demand.

It answers the two commands the wrapper issues and writes the files the real
tool would, so the wrapper's handling of them can be checked. FAKE_TOOL_MODE
chooses the case:

  unblamable       the build of the copy fails with an error above every switch
  other-baseline   the run finishes, and its baseline log names another test

It is used by accept.py only.
"""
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


def main():
    command, project = sys.argv[1], Path.cwd()
    copy = project.parent / f"{project.name}_plan.noindex"
    mode = os.environ["FAKE_TOOL_MODE"]
    if command == "mutate-without-running":
        shutil.copytree(project, copy, ignore=shutil.ignore_patterns(".git", ".build"))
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
        (logs / "baseline run.log").write_text(
            "Test Suite 'Other' started at 2026-12-09 12:00:00.000.\n"
            "Test Case '-[OtherTests.Other testSomethingElse]' passed (0.001 seconds).\n"
            "Test Suite 'Other' passed at 2026-12-09 12:00:00.001.\n"
            "\t Executed 1 test, with 0 failures (0 unexpected) in 0.001 (0.001) seconds\n")
        (logs / "mutant.log").write_text(
            "Test Suite 'Other' passed at 2026-12-09 12:00:01.001.\n"
            "\t Executed 1 test, with 0 failures (0 unexpected) in 0.001 (0.001) seconds\n")
        lines = [
            {"kind": "header", "usingTestPlan": True, "timeoutSeconds": 20,
             "provenance": {"swiftMutator": {"version": "fake", "executableSHA256": "fake"}}},
            {"kind": "mutant", "path": MUTANT["filePath"], "line": 28, "column": 3,
             "mutationOperatorId": "ReplaceReturnValue", "snapshot": MUTANT["snapshot"], "outcome": "passed",
             "activated": True, "endedBy": "exited", "exitStatus": 0, "log": "mutant.log"},
            {"kind": "end", "reason": "finished", "recorded": 1},
        ]
        (logs / "results.jsonl").write_text("".join(json.dumps(line) + "\n" for line in lines))
        return 0
    return 64


if __name__ == "__main__":
    sys.exit(main())
