#!/usr/bin/env python3
"""A stand-in for `swift` and for SwiftMutator together, in which one command does not end.

For the time limit of a check. The limit has to come in the step a case names, on any machine, so nothing
here is built: every command answers at once, but for the one that waits. That one starts a child in a
process group of its own, as the mutation tool does with what it starts, writes its own process id and the
child's to $REGRESSION_WAITING, and then both wait for a minute, which is long after the limit.
FAKE_TOOL_MODE chooses which one waits:

  tests      `swift test`
  tool       the mutation tool's run, after a list with one change in it and a run of the tests that passes
  coverage   the command that asks `swift test` where coverage is, after the tool's run has ended well

As `swift` it gives the description of step 2's fixture package and the log of its five tests, all passing.
As the mutation tool it lists the change that stand_in.py lists. It is not a part of stand_in.py, because
the hash of that file is in the expected files of the cases that use it, and so is the hash of this one.
regression/run.py uses it, and so does experiments/phase4-step4/accept.py.
"""
import hashlib
import json
import os
import shutil
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True  # so that no folder of compiled Python is left beside this file
from stand_in import MUTANT, SWITCH, test_log  # noqa: E402

TESTS = ("LibTests", "LibSwiftTests", "LibCrashTests")


def wait():
    child = os.posix_spawn("/bin/sleep", ["stand_in_waits: a child", "60"], os.environ, setpgroup=0)
    with open(os.environ["REGRESSION_WAITING"], "a") as noted:
        noted.write(f"{os.getpid()}\n{child}\n")
    time.sleep(60)
    return 1


def description():
    lib = {"name": "Lib", "type": "library", "path": "Sources/Lib", "sources": ["Lib.swift"]}
    return {"name": "Fixture", "path": str(Path.cwd()), "targets": [lib] + [
        {"name": name, "type": "test", "path": f"Tests/{name}", "sources": [f"{name}.swift"], "target_dependencies": ["Lib"]}
        for name in TESTS]}


def swift(arguments, mode):
    if arguments[:2] == ["package", "describe"]:
        print(json.dumps(description()))
        return 0
    if arguments[:1] != ["test"]:
        return 64
    if mode == "tests" or (mode == "coverage" and "--show-codecov-path" in arguments):
        return wait()
    Path(".build").mkdir()
    Path(".build/Lib.swiftmodule").write_text("")  # what a build would leave
    print(test_log(renamed=False), end="")
    return 0


def main():
    command, project, mode = sys.argv[1], Path.cwd(), os.environ["FAKE_TOOL_MODE"]
    copy = project.parent / f"{project.name}_plan.noindex"
    if command == "mutate-without-running":
        shutil.copytree(project, copy, ignore=shutil.ignore_patterns(".git", ".build"))
        with open(copy / MUTANT["filePath"], "a") as rewritten:  # a switch, below every line of the file
            rewritten.write(SWITCH)
        (project / "muter-mappings.json").write_text(json.dumps({
            "formatVersion": 4, "mutatedProject": f"../{copy.name}",
            "mappings": [{"filePath": MUTANT["filePath"], "mappings": [MUTANT]}]}))
        return 0
    if command != "run-without-mutating":
        return swift(sys.argv[1:], mode)
    if mode == "tool":
        return wait()
    logs = project.parent / f"{project.name}_muter_logs" / "session"
    logs.mkdir(parents=True)
    (copy / ".build").mkdir()
    (copy / ".build" / "Lib.swiftmodule").write_text("")
    (logs / "baseline run.log").write_text(test_log(renamed=False))
    (logs / "mutant.log").write_text(
        f"Mutant:    {MUTANT['filePath']}:28:3\nOperator:  ReplaceReturnValue\n" + test_log(renamed=False))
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


if __name__ == "__main__":
    sys.exit(main())
