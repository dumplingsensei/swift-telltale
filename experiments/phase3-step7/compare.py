"""Compares a run's outputs on GitHub with this machine's, for S6 and S7.

    python3 experiments/phase3-step7/compare.py <pull request> <folder of the run's artifact>

The folder holds what the run uploaded: fail-before.json, mutants.json and receipt/receipt.md, or
receipt.md beside the two, as runner/<pull request>/ keeps them. This machine's are in
local/<pull request>/.

Every field of the two outputs is compared. A difference in what S6 or S7 judges counts: for
fail-before, the whole output; for mutants, every field but `tool` and `coverage`, so every small
change with all it says (place, kind, verdict, reason, detail), each file's counts, the baseline's
and the totals. A difference in `tool` or `coverage` is printed apart and does not count: the
mutation tool is built on each machine, and the record of what ran decides nothing when neither
machine has it. A small change or a fail-before result that did not finish in time on either
machine is named apart too, and does not count, as S7 says; a total that differs only because of
such a change still counts here, and is to be explained by hand. It ends with 1 if a difference
counts.
"""
import json
import pathlib
import sys

here = pathlib.Path(__file__).parent
APART = {"mutants.json": ("tool", "coverage"), "fail-before.json": ()}


def differences(a, b, where=""):
    """Every path at which two JSON values differ, with the two values."""
    if isinstance(a, dict) and isinstance(b, dict):
        found = []
        for key in sorted(set(a) | set(b)):
            found += differences(a.get(key, "<absent>"), b.get(key, "<absent>"), f"{where}.{key}")
        return found
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        found = []
        for index, (x, y) in enumerate(zip(a, b)):
            found += differences(x, y, f"{where}[{index}]")
        return found
    return [] if a == b else [(where, a, b)]


def timed_out(output):
    """Places in an output that say something did not finish in time."""
    found = []

    def walk(value, where):
        if isinstance(value, dict):
            if value.get("reason") == "timedOut" or "did not finish" in str(value.get("reason", "")):
                found.append(where)
            for key, inner in value.items():
                walk(inner, f"{where}.{key}")
        elif isinstance(value, list):
            for index, inner in enumerate(value):
                walk(inner, f"{where}[{index}]")

    walk(output, "")
    return found


def main():
    number, folder = sys.argv[1], pathlib.Path(sys.argv[2])
    local = here / "local" / number
    counted = 0
    for name in ("fail-before.json", "mutants.json"):
        mine = json.loads((local / name).read_text())
        theirs = json.loads((folder / name).read_text())
        late = sorted(set(timed_out(mine)) | set(timed_out(theirs)))
        for where in late:
            print(f"{name}{where}: did not finish in time on one machine or both; named apart")
        for where, x, y in differences(mine, theirs):
            apart = where.split(".")[1].split("[")[0] in APART[name] or any(where.startswith(t) for t in late)
            if not apart:
                counted += 1
            label = "apart" if apart else "COUNTS"
            print(f"{name}{where} ({label}):\n  here:   {json.dumps(x)[:300]}\n  runner: {json.dumps(y)[:300]}")
    receipt = folder / "receipt" / "receipt.md"
    if not receipt.exists():
        receipt = folder / "receipt.md"
    if (local / "receipt.md").read_text() != receipt.read_text():
        counted += 1
        print("receipt.md differs (COUNTS)")
    print(f"{number}: {'differs' if counted else 'the same'}")
    sys.exit(1 if counted else 0)


main()
