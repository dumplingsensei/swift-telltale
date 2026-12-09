#!/usr/bin/env python3
"""Phase 2, step 2: the receipt's words, as ACCEPTANCE.md has them.

    python3 experiments/phase2-step2/accept.py before   # once, with the tool as it was: writes before/
    swift build -j 4
    python3 experiments/phase2-step2/accept.py          # writes outputs/ and acceptance.json; runs swift test

The inputs are outputs of the two checks that are already in this repository: step 4's of `telltale
mutants` and step 6's of `telltale fail-before`. Making a receipt builds nothing. The checks of step 1
are run from its runner, which is told the new heading.
"""
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

spec = importlib.util.spec_from_file_location("phase2", HERE.parent / "phase2" / "accept.py")
phase2 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(phase2)

OLD_HEADING, HEADING = phase2.HEADING, "## With a small change on each changed line"
BEFORE, OUT = HERE / "before", HERE / "outputs"
# The mutants input and the fail-before input of each receipt.
CASES = {"885": ("885", "885"), "888": ("888", "888"), "825": (None, "825"), "fixture": ("fixture", None),
         "fail-before-unknown": (None, "tests-only"), "nothing-judged": ("unblamable", None)}
FILES = ("receipt.json", "receipt.md", "receipt.sarif")
phase2.FAIL_BEFORE = HERE.parent / "phase1-step6" / "outputs"

SUBJECTS = "test tests change changes line lines commit code project build check checks receipt request it".split()
MUST_FIND = ["The change passed.", "It passed.", "Passed.", "The tests show that the change passed.",
             "This line passed its tests.", "With the change, the build passes.", "A safe change.", "Score: 3 of 4."]
# Added after a review: two starts of a sentence that W3b names and the first version of `sentences` missed.
ALSO_FIND = ["For the build, the tests are done:Passed.", "Tests ran\n* the change passed"]
MUST_NOT_FIND = ["With the change, 129 of 129 tests pass.", "No test passed with the change.",
                 "Every test passes without the change."]


def made_with():
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    dirty = bool(subprocess.run(["git", "status", "--porcelain", "--", "Sources", "Package.swift"], cwd=ROOT, capture_output=True, text=True).stdout)
    return {"commit": commit, "code_uncommitted": dirty}


def make_all(folder):
    shutil.rmtree(folder, ignore_errors=True)
    for case, (mutants, fail_before) in CASES.items():
        done = phase2.make(case, mutants, fail_before, folder / case)
        if done.returncode != 0:
            sys.exit(f"{case}: telltale receipt ended with status {done.returncode}: {done.stderr}")


def sentences(text):
    """W3b's sentences: one starts after a full stop, a question mark, an exclamation mark or a colon, at a
    blank line, at a heading, at a list item, and at a cell of a table. After one of those marks whatever
    follows it, a space or not."""
    parts, current = [], []
    for line in text.replace("**", "").split("\n"):
        item = re.match(r"\s*(?:[-*+]|\d+[.)])\s+", line)
        if not line.strip() or line.startswith("#") or item:
            parts.append(" ".join(current))
            current = []
        current.append(line[item.end():].strip() if item else line.strip().lstrip("#").strip())
    parts.append(" ".join(current))
    found = [piece.strip() for part in parts for cell in part.split("|") for piece in re.split(r"(?<=[.!?:])", cell)]
    return [piece for piece in found if piece]


def verdict_words(text):
    """The sentences of a text that W3 does not allow, each with the word it has."""
    found = []
    for sentence in sentences(text):
        for match in re.finditer(r"\b(score|safe|verified)\b", sentence, re.I):
            found.append((match.group(1).lower(), sentence))
        for match in re.finditer(r"\b(pass|passes|passed|passing)\b", sentence, re.I):
            subjects = re.findall(r"\b(" + "|".join(SUBJECTS) + r")\b", sentence[:match.start()], re.I)
            if not subjects or subjects[-1].lower() not in ("test", "tests"):
                found.append((match.group(1).lower(), sentence))
    return found


def summary(folder, case):
    return (folder / case / "receipt.md").read_text()


def check_heading():
    wrong = [case for case in CASES
             if summary(OUT, case).split("\n").count(HEADING) != 1 or OLD_HEADING[3:] in summary(OUT, case)]
    return ("pass" if not wrong else "fail"), ("each of the six summaries has the new heading once and the old one nowhere" if not wrong else wrong)


def check_tests_pass():
    wrong = []
    for case, said in {"885": "129 of 129", "888": "58 of 58", "825": "36 of 36"}.items():
        if f"With the change, {said} tests pass." not in summary(OUT, case):
            wrong.append(f"{case}: no 'With the change, {said} tests pass.'")
    for case in CASES:
        if re.search(r"\bsucce", phase2.without_code(summary(OUT, case)), re.I):
            wrong.append(f"{case}: a form of 'succeed' in the summary's own words")
    return ("pass" if not wrong else "fail"), ("129 of 129, 58 of 58 and 36 of 36 tests pass; no summary says succeed" if not wrong else wrong)


def check_verdict_words():
    wrong = []
    for sentence in MUST_FIND + ALSO_FIND:
        if not verdict_words(sentence):
            wrong.append(f"the check finds nothing in {sentence!r}")
    for sentence in MUST_NOT_FIND:
        if verdict_words(sentence):
            wrong.append(f"the check finds something in {sentence!r}")
    allowed = 0
    for case in CASES:
        for text in phase2.own_words(case):
            for word, sentence in verdict_words(text):
                wrong.append(f"{case}: {word!r} in {sentence[:100]!r}")
            allowed += len(re.findall(r"\b(pass|passes|passed|passing)\b", text, re.I))
    return ("pass" if not wrong else "fail"), (
        f"the check finds the {len(MUST_FIND)} sentences it must, {len(ALSO_FIND)} more added after a review, and none of the "
        f"{len(MUST_NOT_FIND)} it must not; in the six receipts' "
        f"own words no score, safe or verified, and a form of pass {allowed} times, each of a test" if not wrong else wrong)


def check_nothing_else():
    wrong = []
    for case in CASES:
        for name in ("receipt.json", "receipt.sarif"):
            if (OUT / case / name).read_bytes() != (BEFORE / case / name).read_bytes():
                wrong.append(f"{case}/{name} is not what it was")
        was = summary(BEFORE, case)
        if OLD_HEADING not in was or (case in ("885", "888", "825")) != ("tests succeed." in was):
            wrong.append(f"{case}: the summary in before/ is not as the tool before the change wrote it")
        if was.replace(OLD_HEADING, HEADING).replace("tests succeed.", "tests pass.") != summary(OUT, case):
            wrong.append(f"{case}/receipt.md differs in more than the heading and the one word")
    return ("pass" if not wrong else "fail"), (
        "receipt.json and receipt.sarif are the same bytes as before; each summary is the one before with the heading and the word replaced"
        if not wrong else wrong)


def check_step1():
    """W5. R1 is as step 6's X13 has it. The others are step 1's checks, on all six receipts where a check
    goes over the receipts, and with the new heading."""
    wrong, shown = [], []
    receipt, markdown, _ = phase2.read("885")
    tests, mutants = receipt["withoutTheChange"]["tests"], receipt["withEachLineChanged"]["mutants"]
    names = ["-[BitCollectionsTests.BitSetCountedTests test_isEqual]", "-[BitCollectionsTests.BitSetCountedTests test_isStrictSubset]"]
    listed = receipt["withEachLineChanged"]["unnoticed"]
    if (receipt["withoutTheChange"]["result"], tests["failWithoutIt"], tests["notReportedWithoutIt"], tests["passedWithTheChange"],
            tests["withTheChange"]) != ("testsNotice", names, 0, 129, 129):
        wrong.append(f"R1: fail-before {receipt['withoutTheChange']['result']}, {tests}")
    if "**Tests fail without the change.**" not in markdown or any(f"  - `{n}`" not in markdown for n in names) \
            or "- 0 are in no report of the tests" not in markdown:
        wrong.append("R1: the summary does not say that tests fail without the change, with the two named and none in no report")
    recorded = json.loads((HERE.parent / "phase2" / "outputs" / "885" / "receipt.json").read_text())
    if phase2.lines_of(receipt) != (34, 13, 11, 10, 2, 8, 0) or (mutants["total"], mutants["killed"], mutants["survived"]) != (27, 15, 12) \
            or len(listed) != 8 or receipt["withEachLineChanged"] != recorded["withEachLineChanged"]:
        wrong.append(f"R1: lines {phase2.lines_of(receipt)}, mutants {mutants}, or the mutation section is not what step 1 recorded")
    shown.append("R1: the mutation section as step 1 recorded it; tests fail without the change, two named, none in no report")
    step1 = json.loads((HERE.parent / "phase2" / "acceptance.json").read_text())
    checks = {"R2. swift-collections #888": phase2.check_888, "R3. Step 2's fixture": phase2.check_fixture,
              "R4. Every count has its denominator": phase2.check_denominators, "R5. One screen": phase2.check_one_screen,
              "R7. Unknown is kept apart": phase2.check_unknown_apart, "R8. The two inputs have to be of one commit": phase2.check_one_commit,
              "R9. SARIF": phase2.check_sarif, "R10. Same input, same output": phase2.check_same_bytes}
    for name, check in checks.items():
        if name.startswith("R7"):
            # This check makes these two receipts itself, and the tool does not write over a receipt.
            for made in ("fail-before-unknown", "nothing-judged"):
                shutil.rmtree(OUT / made)
        result, evidence = check()
        if name.startswith("R9"):
            # Recorded as failed, for the column SARIF does not have. It has to fail for that and nothing else.
            if (result, evidence) != ("fail", step1[name]["evidence"]):
                wrong.append(f"R9: {result}, {evidence}")
            # Step 1's check says that no result has a column as soon as one has none. Here none may have one.
            sarif = phase2.read("885")[2]
            if any("startColumn" in r["locations"][0]["physicalLocation"]["region"] for r in sarif["runs"][0]["results"]):
                wrong.append("R9: some result has a column")
        elif result != "pass":
            wrong.append(f"{name}: {result}, {evidence}")
        shown.append(f"{name.split('.')[0]}: {result}")
    # Not an expectation: R6 as step 1 wrote it, which this step was to stop meeting.
    result, evidence = phase2.check_no_verdict()
    shown.append(f"R6 as step 1 wrote it: {result}, {evidence}")
    return ("pass" if not wrong else "fail"), (shown if not wrong else wrong)


def check_unit():
    done = subprocess.run(["swift", "test", "-j", "4"], cwd=ROOT, capture_output=True, text=True)
    said = re.findall(r"Test run with (\d+) tests in (\d+) suites passed", done.stdout + done.stderr)
    if done.returncode != 0 or not said:
        return "fail", f"swift test ended with status {done.returncode}"
    return "pass", f"{said[-1][0]} tests in {said[-1][1]} suites"


def main():
    if sys.argv[1:] == ["before"]:
        make_all(BEFORE)
        (BEFORE / "made-with.json").write_text(json.dumps(made_with(), indent=1) + "\n")
        return 0
    if sys.argv[1:]:
        sys.exit(__doc__)
    phase2.OUT, phase2.HEADING, phase2.CASES = OUT, HEADING, CASES
    make_all(OUT)
    checks = {
        "W1. The heading": check_heading(), "W2. A test passes": check_tests_pass(),
        "W3. Nothing but a test passes": check_verdict_words(), "W4. Nothing else is different": check_nothing_else(),
        "W5. Step 1's other expectations hold": check_step1(), "W6. The unit tests pass": check_unit(),
    }
    shutil.rmtree(OUT / "again", ignore_errors=True)
    record = {name: {"result": result, "evidence": evidence} for name, (result, evidence) in checks.items()}
    record["made with"] = made_with()
    (HERE / "acceptance.json").write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n")
    for name, (result, evidence) in checks.items():
        print(f"{result:<8}{name}\n        {evidence}")
    return 0 if all(result == "pass" for result, _ in checks.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
