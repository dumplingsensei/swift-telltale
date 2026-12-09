#!/usr/bin/env python3
"""Phase 2, step 1: make the receipts of ACCEPTANCE.md and check them.

    swift build -j 4 && swift test -j 4
    python3 experiments/phase2/accept.py        # writes outputs/ and acceptance.json; builds nothing else

The inputs are outputs of the two checks that are already in this repository. The checks below read the
three files of each receipt, not the tool's own account of them.
"""
import json
import re
import shutil
import socket
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TELLTALE = ROOT / ".build" / "out" / "Products" / "Debug" / "telltale"
MUTANTS, FAIL_BEFORE = ROOT / "experiments/phase1-step4/outputs", ROOT / "experiments/phase1-step5/outputs"
OUT = HERE / "outputs"
CASES = {"885": ("885", "885"), "888": ("888", "888"), "fixture": ("fixture", None)}  # mutants input, fail-before input


def make(case, mutants, fail_before, folder):
    command = [str(TELLTALE), "receipt", "--out-dir", str(folder)]
    if mutants:
        command += ["--mutants", str(MUTANTS / f"{mutants}.json")]
    if fail_before:
        command += ["--fail-before", str(FAIL_BEFORE / f"{fail_before}.json")]
    return subprocess.run(command, capture_output=True, text=True)


def read(case):
    folder = OUT / case
    return (json.loads((folder / "receipt.json").read_text()), (folder / "receipt.md").read_text(),
            json.loads((folder / "receipt.sarif").read_text()))


def lines_of(receipt):
    check = receipt["withEachLineChanged"]
    lines = check["lines"]
    return (lines["changed"], lines["blankOrComment"], lines["withoutMutants"], lines["withMutants"],
            lines["proven"], lines["unnoticed"], lines["notDeterminable"])


def check_885():
    receipt, markdown, _ = read("885")
    tests, mutants = receipt["withoutTheChange"]["tests"], receipt["withEachLineChanged"]["mutants"]
    wrong = []
    if (receipt["withoutTheChange"]["result"], len(tests["cutShortWithoutIt"]), len(tests["failWithoutIt"]),
            tests["notRunWithoutIt"], tests["passedWithTheChange"]) != ("testsNotice", 1, 0, 67, 129):
        wrong.append(f"fail-before: {receipt['withoutTheChange']['result']}, {tests}")
    if lines_of(receipt) != (34, 13, 11, 10, 2, 8, 0):
        wrong.append(f"lines {lines_of(receipt)}")
    if (mutants["total"], mutants["killed"], mutants["survived"]) != (27, 15, 12):
        wrong.append(f"mutants {mutants}")
    listed = receipt["withEachLineChanged"]["unnoticed"]
    if len(listed) != 8 or sum(len(l["changes"]) for l in listed) != 12 or any(not l["text"] or not l["path"] for l in listed):
        wrong.append("the unnoticed lines are not 8 with 12 changes, each with its file and text")
    for line in listed:  # each is in the summary, with its text and every surviving change
        if f"{line['path']}:{line['line']} `{line['text']}`" not in markdown or any(f"`{c['before']}` to `{c['after']}`" not in markdown for c in line["changes"]):
            wrong.append(f"line {line['line']} is not in the summary with its text and changes")
    return ("pass" if not wrong else "fail"), (f"lines {lines_of(receipt)}; 27 mutants, 15 killed, 12 survived; 8 lines listed" if not wrong else wrong)


def check_888():
    receipt, markdown, sarif = read("888")
    tests = receipt["withoutTheChange"]["tests"]
    names = ["-[ContainersTests.Container_SpanwiseZip_Tests test_earlyExitWithinSpan]", "-[ContainersTests.Container_SpanwiseZip_Tests test_spanLayouts]"]
    wrong = []
    if tests["failWithoutIt"] != names or any(f"`{n}`" not in markdown for n in names):
        wrong.append(f"fail-before names {tests['failWithoutIt']}")
    if lines_of(receipt)[0] != 2 or lines_of(receipt)[3:] != (2, 2, 0, 0) or receipt["withEachLineChanged"]["mutants"]["killed"] != 4:
        wrong.append(f"lines {lines_of(receipt)}")
    if receipt["withEachLineChanged"]["unnoticed"] or sarif["runs"][0]["results"]:
        wrong.append("an unnoticed line or a SARIF result where there is none")
    return ("pass" if not wrong else "fail"), (f"2 tests named; lines {lines_of(receipt)}; no unnoticed line" if not wrong else wrong)


def check_fixture():
    receipt, markdown, _ = read("fixture")
    check = receipt["withEachLineChanged"]
    wrong = []
    if lines_of(receipt) != (33, 5, 20, 8, 2, 4, 2):
        wrong.append(f"lines {lines_of(receipt)}")
    if [l["line"] for l in check["unnoticed"]] != [5, 16, 23, 32] or [l["line"] for l in check["notDeterminable"]] != [11, 17]:
        wrong.append("the lines listed are not 5, 16, 23, 32 and 11, 17")
    reasons = [c["reason"] for l in check["notDeterminable"] for c in l["changes"]]
    if sorted(reasons) != ["doesNotCompile", "leftOutWithItsLine", "leftOutWithItsLine", "leftOutWithItsLine", "timedOut"]:
        wrong.append(f"reasons {reasons}")
    if receipt.get("withoutTheChange") is not None or "## Without the change\n\nNot run." not in markdown:
        wrong.append("the fail-before section does not say the check was not run")
    return ("pass" if not wrong else "fail"), (f"lines {lines_of(receipt)}; not determinable with reasons {sorted(set(reasons))}" if not wrong else wrong)


def check_denominators():
    """R4: in the summary, a count of lines or mutants has what it is out of on its line."""
    wrong = []
    for case in CASES:
        _, markdown, _ = read(case)
        section = markdown.split("## With each changed line changed")[1]
        for line in section.splitlines():
            counts = re.findall(r"(?<![\w.:`-])\d+(?![\w.:`])", re.sub(r"`[^`]*`", "", line))
            if counts and not re.search(r"\d+ of \d+", line) and not re.match(r"\d+ lines were added or changed", line) and not line.startswith(("- Sources/", "  - ")):
                wrong.append(f"{case}: {line.strip()[:80]}")
    return ("pass" if not wrong else "fail"), ("every count in the mutation section is given as a part of a whole" if not wrong else wrong)


def check_one_screen():
    wrong, said = [], []
    for case in CASES:
        _, markdown, _ = read(case)
        lines = markdown.rstrip("\n").split("\n")
        if len(lines) > 60 or max(map(len, lines)) > 160:
            wrong.append(f"{case}: {len(lines)} lines, the longest {max(map(len, lines))} characters")
        said.append(f"{case}: {len(lines)} lines, longest {max(map(len, lines))}")
    return ("pass" if not wrong else "fail"), (said + ["a list of more than 20 lines is cut: a unit test"] if not wrong else wrong)


def check_no_verdict():
    wrong = []
    for case in CASES:
        receipt, markdown, sarif = read(case)
        # The project's own code and test names are taken out first: what is left is the receipt's words.
        words = re.sub(r"`[^`]*`", "", markdown) + " ".join(r["message"]["text"] for r in sarif["runs"][0]["results"])
        words = re.sub(r"`[^`]*`", "", words)
        found = re.findall(r"\b(pass|passed|passes|score|safe|verified)\b", words, re.I)
        if found:
            wrong.append(f"{case}: {sorted(set(found))}")
    return ("pass" if not wrong else "fail"), ("none of pass, passed, score, safe, verified in the receipts' own words" if not wrong else wrong)


def check_unknown_apart():
    receipt, markdown, sarif = read("fixture")
    check = receipt["withEachLineChanged"]
    wrong = []
    if any(c["verdict"] == "notDeterminable" for l in check["unnoticed"] for c in l["changes"]):
        wrong.append("a change that is not determinable is listed as unnoticed")
    if any(c["verdict"] != "notDeterminable" for l in check["notDeterminable"] for c in l["changes"]):
        wrong.append("a change that was judged is listed as not determinable")
    levels = {(r["ruleId"], r["level"]) for r in sarif["runs"][0]["results"]}
    if levels != {("survived", "warning"), ("notReached", "warning"), ("notDeterminable", "note")}:
        wrong.append(f"SARIF levels {sorted(levels)}")
    nothing = subprocess.run([str(TELLTALE), "receipt", "--mutants", str(MUTANTS / "unblamable.json"), "--out-dir", str(OUT / "nothing-judged")], capture_output=True, text=True)
    summary = (OUT / "nothing-judged" / "receipt.md").read_text() if nothing.returncode == 0 else ""
    judged = json.loads((OUT / "nothing-judged" / "receipt.json").read_text())["withEachLineChanged"] if summary else {}
    if "**Nothing was judged.**" not in summary or judged.get("judged") is not False or judged["lines"]["proven"] or judged["lines"]["unnoticed"]:
        wrong.append("a check that judged nothing does not give a receipt that says so, with no line proven or unnoticed")
    return ("pass" if not wrong else "fail"), ("not determinable is listed and levelled apart; a check that judged nothing says so first" if not wrong else wrong)


def check_one_commit():
    folder = OUT / "refused"
    done = make("refused", "885", "888", folder)
    wrong = []
    if done.returncode != 2 or folder.exists() and any(folder.iterdir()) or "not of one commit" not in done.stderr:
        wrong.append(f"exit status {done.returncode}, said {done.stderr.strip()[:100]!r}, or something was written")
    shutil.rmtree(folder, ignore_errors=True)
    return ("pass" if not wrong else "fail"), ("outputs of two commits: refused with exit status 2, nothing written" if not wrong else wrong)


def check_sarif():
    receipt, _, sarif = read("885")
    results = sarif["runs"][0]["results"]
    want = sorted((l["path"], l["line"], c["column"]) for l in receipt["withEachLineChanged"]["unnoticed"] for c in l["changes"])
    got = sorted((r["locations"][0]["physicalLocation"]["artifactLocation"]["uri"], r["locations"][0]["physicalLocation"]["region"]["startLine"],
                  r["locations"][0]["physicalLocation"]["region"]["startColumn"]) for r in results)
    wrong = []
    if sarif.get("version") != "2.1.0" or len(results) != 12 or got != want or any(r["ruleId"] != "survived" for r in results):
        wrong.append(f"version {sarif.get('version')}, {len(results)} results")
    return ("pass" if not wrong else "fail"), ("SARIF 2.1.0 with 12 results, each at its mutant's file, line and column" if not wrong else wrong)


def check_same_bytes():
    host = socket.gethostname().split(".")[0].lower()
    wrong = []
    for case, (mutants, fail_before) in CASES.items():
        again = OUT / "again"
        shutil.rmtree(again, ignore_errors=True)
        make(case, mutants, fail_before, again)
        for name in ("receipt.json", "receipt.md", "receipt.sarif"):
            text = (OUT / case / name).read_bytes()
            if text != (again / name).read_bytes():
                wrong.append(f"{case}/{name} differs between two runs")
            shown = text.decode()
            if re.search(r"/Users/|/Volumes/|/private/|/var/folders|\d{4}-\d\d-\d\dT", shown) or (len(host) > 3 and host in shown.lower()):
                wrong.append(f"{case}/{name} holds a path of this machine, its name, or a time")
        shutil.rmtree(again)
    return ("pass" if not wrong else "fail"), ("the same bytes twice; no time, host name or absolute path" if not wrong else wrong)


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    for case, (mutants, fail_before) in CASES.items():
        done = make(case, mutants, fail_before, OUT / case)
        if done.returncode != 0:
            sys.exit(f"{case}: telltale receipt ended with status {done.returncode}: {done.stderr}")
    checks = {
        "R1. swift-collections #885": check_885(), "R2. swift-collections #888": check_888(),
        "R3. Step 2's fixture": check_fixture(), "R4. Every count has its denominator": check_denominators(),
        "R5. One screen": check_one_screen(), "R6. Nothing is called passed": check_no_verdict(),
        "R7. Unknown is kept apart": check_unknown_apart(), "R8. The two inputs have to be of one commit": check_one_commit(),
        "R9. SARIF": check_sarif(), "R10. Same input, same output": check_same_bytes(),
    }
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    dirty = bool(subprocess.run(["git", "status", "--porcelain", "--", "Sources", "Package.swift"], cwd=ROOT, capture_output=True, text=True).stdout)
    record = {name: {"result": result, "evidence": evidence} for name, (result, evidence) in checks.items()}
    record["made with"] = {"commit": commit, "code_uncommitted": dirty}
    (HERE / "acceptance.json").write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n")
    for name, (result, evidence) in checks.items():
        print(f"{result:<8}{name}\n        {evidence}")
    return 0 if all(result == "pass" for result, _ in checks.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
