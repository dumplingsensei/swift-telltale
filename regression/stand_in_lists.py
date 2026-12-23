#!/usr/bin/env python3
"""A second stand-in for SwiftMutator, for what its list can be that the real tool does not produce on demand.

FAKE_TOOL_MODE chooses the case:

  list-fails       the listing ends with status 7 and leaves no plan
  plan-not-read    the listing ends well and leaves a plan that names a file
                   outside the project, which telltale does not read
  unchanged-line   the listing ends well, and its plan has one change, on line 2
                   of the file, which is for a package where that line is old
  empty-list-later the build fails at the switch of the one change listed, and
                   the listing without that line leaves no plan, as the real
                   tool leaves none when it finds nothing to change. Which lines
                   are offered is asked of git, as the real tool asks it

It was added in step 4 of Phase 4. It is not a part of stand_in.py, from which it
takes the change it lists and that change's switch, because the hash of that file
is in the expected files of the cases that use it. regression/run.py uses it, on
step 2's fixture package, and for unchanged-line on a package of step 3 of Phase 3.
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # so that no folder of compiled Python is left beside this file
from stand_in import MUTANT, SWITCH  # noqa: E402

ON_AN_OLD_LINE = {
    "id": "Lib_0000000000000000_ReplaceReturnValue_2_3_43", "filePath": "Sources/Lib/Lib.swift",
    "mutationOperatorId": "ReplaceReturnValue", "position": {"line": 2, "column": 3, "utf8Offset": 43},
    "snapshot": {"before": "value * 2", "after": "0", "description": "replaced the return value"},
}


def offered(base, text):
    """Whether a line with this text is among those the file has and the base has not, which is what telltale offers."""
    shown = subprocess.run(["git", "diff", "-U0", "--no-color", "--no-ext-diff", base, "--", MUTANT["filePath"]],
                           check=True, capture_output=True, text=True).stdout
    return f"+{text}" in shown.splitlines()


def main():
    command, project, mode = sys.argv[1], Path.cwd(), os.environ["FAKE_TOOL_MODE"]
    copy = project.parent / f"{project.name}_plan.noindex"
    if command == "mutate-without-running":
        if mode == "list-fails":
            print("the stand-in lists nothing and fails")
            return 7
        if mode == "empty-list-later" and not offered(sys.argv[sys.argv.index("--since") + 1], "  a + b"):
            return 0
        listed = {"unchanged-line": ON_AN_OLD_LINE, "plan-not-read": {**MUTANT, "filePath": "../Lib.swift"},
                  "empty-list-later": MUTANT}[mode]
        shutil.copytree(project, copy, ignore=shutil.ignore_patterns(".git", ".build"))
        with open(copy / MUTANT["filePath"], "a") as rewritten:  # a switch, below every line of the file
            rewritten.write(SWITCH)
        (project / "muter-mappings.json").write_text(json.dumps({
            "formatVersion": 4, "mutatedProject": f"../{copy.name}",
            "mappings": [{"filePath": listed["filePath"], "mappings": [listed]}]}))
        return 0
    if command != "run-without-mutating" or mode != "empty-list-later":
        return 64
    logs = project.parent / f"{project.name}_muter_logs" / "session"
    logs.mkdir(parents=True)
    rewritten = copy.resolve() / MUTANT["filePath"]
    below = len(rewritten.read_text().splitlines()) + 1  # the switch is on the file's last line
    (logs / "baseline run.log").write_text(f"{rewritten}:{below}:1: error: the stand-in's change does not compile\n")
    (logs / "results.jsonl").write_text(json.dumps(
        {"kind": "stopped", "step": "baseline", "detail": "baselineTestFailed", "reason": "failed"}) + "\n")
    return 3


if __name__ == "__main__":
    sys.exit(main())
