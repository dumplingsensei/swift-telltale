#!/usr/bin/env python3
"""Phase 2, step 1: make the receipts of ACCEPTANCE.md and check them.

    swift build -j 4 && swift test -j 4
    python3 experiments/phase2/accept.py        # writes outputs/ and acceptance.json; builds nothing else

The inputs are outputs of the two checks that are already in this repository. The checks below read the
three files of each receipt, not the tool's own account of them.

Since step 6 of Phase 1 the tool reads fail-before's output of schema /1 only, and step 5's outputs, which
this reads, are of /0. So this runs as it was recorded only with the tool of the commit `acceptance.json`
names. Step 6's runner makes the receipts again from its own outputs and runs these checks on them.

Step 2 of Phase 2 changed the heading of the summary's second section. HEADING is what it was here. Step
2's runner sets it to the new one and runs these checks again.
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
HEADING = "## With each changed line changed"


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


def without_code(text):
    """A summary's own words: what is left when its code spans, of any fence length, are taken out."""
    return re.sub(r"(`+)(?:(?!\1).)*?\1", "", text)


def blocks(markdown):
    """The list items of a summary: each top-level bullet with the nested bullets under it."""
    found, current = [], None
    for line in markdown.splitlines():
        if line.startswith("- "):
            current = [line]
            found.append(current)
        elif line.startswith("  ") and current is not None:
            current.append(line)
        else:
            current = None
    return ["\n".join(block) for block in found]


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
    items = blocks(markdown)
    for line in listed:  # each is in the summary, with its text, and every surviving change is under it and not elsewhere
        mine = [b for b in items if b.startswith(f"- `{line['path']}:{line['line']}` `{line['text']}`")]
        if len(mine) != 1 or any(f"`{c['before']}` to `{c['after']}`" not in mine[0] for c in line["changes"]) \
                or mine[0].count("\n  - ") != len(line["changes"]):
            wrong.append(f"line {line['line']} is not in the summary once, with its text and its own changes under it")
    return ("pass" if not wrong else "fail"), (f"lines {lines_of(receipt)}; 27 mutants, 15 killed, 12 survived; 8 lines listed" if not wrong else wrong)


def check_888():
    receipt, markdown, sarif = read("888")
    tests = receipt["withoutTheChange"]["tests"]
    names = ["-[ContainersTests.Container_SpanwiseZip_Tests test_earlyExitWithinSpan]", "-[ContainersTests.Container_SpanwiseZip_Tests test_spanLayouts]"]
    wrong = []
    if tests["failWithoutIt"] != names or any(f"`{n}`" not in markdown for n in names):
        wrong.append(f"fail-before names {tests['failWithoutIt']}")
    mutants = receipt["withEachLineChanged"]["mutants"]
    if lines_of(receipt)[0] != 2 or lines_of(receipt)[3:] != (2, 2, 0, 0) or (mutants["total"], mutants["killed"]) != (4, 4):
        wrong.append(f"lines {lines_of(receipt)}, mutants {mutants}")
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
    # ACCEPTANCE.md says of line 11 that two mutants do not compile and two were left out with them. That is
    # what the source dictates. What the check records is one compiler's error and three left out, because a
    # build reports one of the two and the line is then left out whole. The receipt can only give what was
    # recorded, and the report says the expectation described the source and not the record.
    if sorted(reasons) != ["doesNotCompile", "leftOutWithItsLine", "leftOutWithItsLine", "leftOutWithItsLine", "timedOut"]:
        wrong.append(f"reasons {reasons}")
    items = blocks(markdown)
    eleven = [b for b in items if b.startswith("- `Sources/Lib/Lib.swift:11`")]
    seventeen = [b for b in items if b.startswith("- `Sources/Lib/Lib.swift:17`")]
    if len(eleven) != 1 or eleven[0].count("not determinable:") != 4 or "the build failed at its code: referencing operator function '<='" not in eleven[0] \
            or len(seventeen) != 1 or "time limit" not in seventeen[0]:
        wrong.append("the two lines are not in the summary with their reasons under them")
    if receipt.get("withoutTheChange") is not None or "## Without the change\n\nNot run." not in markdown:
        wrong.append("the fail-before section does not say the check was not run")
    return ("pass" if not wrong else "fail"), (f"lines {lines_of(receipt)}; not determinable with reasons {sorted(set(reasons))}" if not wrong else wrong)


def check_denominators():
    """R4: in the mutation section, outside code, every number is a part with its whole ("a of b", a no more
    than b), or is the whole the section opens with or the whole of a list ("N in all")."""
    wrong = []
    for case in CASES:
        _, markdown, _ = read(case)
        if HEADING not in markdown:
            wrong.append(f"{case}: the summary has no section headed {HEADING[3:]!r}")
            continue
        section = without_code(markdown.split(HEADING)[1])
        for line in section.splitlines():
            rest = line
            for part, whole in re.findall(r"\b(\d+) of (?:the |those |these )?(\d+)\b", line):
                if int(part) > int(whole):
                    wrong.append(f"{case}: {part} of {whole}")
            rest = re.sub(r"\b\d+ of (?:the |those |these )?\d+\b", "", rest)
            rest = re.sub(r"^\d+ lines were added or changed|\b\d+ in all\b", "", rest)
            if re.search(r"\d", rest):
                wrong.append(f"{case}: a number with nothing it is out of: {line.strip()[:90]}")
    return ("pass" if not wrong else "fail"), ("every number in the mutation section is a part of a whole that is on its line" if not wrong else wrong)


def check_one_screen():
    wrong, said = [], []
    for case in CASES:
        _, markdown, _ = read(case)
        lines = markdown.rstrip("\n").split("\n")
        if len(lines) > 60 or max(map(len, lines)) > 160:
            wrong.append(f"{case}: {len(lines)} lines, the longest {max(map(len, lines))} characters")
        said.append(f"{case}: {len(lines)} lines, longest {max(map(len, lines))}")
    return ("pass" if not wrong else "fail"), (said + ["a list of more than 20 lines is cut: a unit test"] if not wrong else wrong)


def own_words(case):
    """A receipt's own words: its summary without the code spans, its SARIF rules, and each SARIF message
    without what it quotes."""
    receipt, markdown, sarif = read(case)
    # The project's own code and test names are taken out first: what is left is the receipt's words.
    # In the summary they are code spans. In a SARIF message they are what the receipt's JSON gives as a
    # change's two texts and its reason, escaped as SARIF's message syntax has it.
    check = receipt.get("withEachLineChanged") or {"unnoticed": [], "notDeterminable": []}
    changes = [c for line in check["unnoticed"] + check["notDeterminable"] for c in line["changes"]]
    def escaped(text):
        return re.sub(r"([\\{}\[\]])", r"\\\1", text)
    # A change's texts are taken out with the quotation marks they stand in, so that a one-letter
    # text does not take letters out of the receipt's own words.
    quoted = {f"'{escaped(c[side])}'" for c in changes for side in ("before", "after")}
    quoted |= {escaped(c["detail"]) for c in changes if c.get("detail")}
    messages = []
    for result in sarif["runs"][0]["results"]:
        text = result["message"]["text"]
        for part in sorted(quoted, key=len, reverse=True):
            text = text.replace(part, " ")
        messages.append(text)
    rules = [rule["shortDescription"]["text"] for rule in sarif["runs"][0]["tool"]["driver"]["rules"]]
    return [without_code(markdown), *rules, *messages]


def check_no_verdict():
    wrong = []
    for case in CASES:
        found = re.findall(r"\b(pass|passed|passes|score|safe|verified)\b", " ".join(own_words(case)), re.I)
        if found:
            wrong.append(f"{case}: {sorted(set(found))}")
    return ("pass" if not wrong else "fail"), (
        "none of pass, passed, score, safe, verified in the three receipts' own words, summary and SARIF; what they quote is not looked at"
        if not wrong else wrong)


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
    listed = [c for l in check["unnoticed"] + check["notDeterminable"] for c in l["changes"]]
    notes = sum(1 for r in sarif["runs"][0]["results"] if r["level"] == "note")
    if not (sum(c["verdict"] == "notDeterminable" for c in listed) == check["mutants"]["notDeterminable"] == notes):
        wrong.append("the three files do not agree on how many changes are not determinable")
    unknown = subprocess.run([str(TELLTALE), "receipt", "--fail-before", str(FAIL_BEFORE / "tests-only.json"), "--out-dir", str(OUT / "fail-before-unknown")], capture_output=True, text=True)
    if unknown.returncode != 0 or "**Not determinable.** `the change touches no file but tests" not in (OUT / "fail-before-unknown" / "receipt.md").read_text():
        wrong.append("a fail-before that is not determinable does not give a receipt that says so")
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
    """Against the check's own output, not against the receipt's copy of it."""
    _, _, sarif = read("885")
    results = sarif["runs"][0]["results"]
    source = json.loads((MUTANTS / "885.json").read_text())
    want = sorted((f["path"], line["line"]) for f in source["files"] for line in f["lines"] for m in line["mutants"] if m["verdict"] != "killed")
    got = sorted((r["locations"][0]["physicalLocation"]["artifactLocation"]["uri"], r["locations"][0]["physicalLocation"]["region"]["startLine"])
                 for r in results)
    declared = {rule["id"] for rule in sarif["runs"][0]["tool"]["driver"]["rules"]}
    wrong = []
    if sarif.get("version") != "2.1.0" or len(results) != 12 or got != want or any(r["ruleId"] != "survived" for r in results):
        wrong.append(f"version {sarif.get('version')}, {len(results)} results")
    if any(r["ruleId"] not in declared for r in results):
        wrong.append("a rule that is not declared")
    if wrong:
        return "fail", wrong
    # R9 asks for each mutant's column too. The receipt gives none, on purpose: the mutation tool's column
    # counts bytes, SARIF's counts UTF-16 units or code points, and the check's output keeps a line's text
    # without its indentation, so the one cannot be made from the other. That is a fail of R9 as it was
    # written, and it is recorded as one.
    if not all("startColumn" in r["locations"][0]["physicalLocation"]["region"] for r in results):
        return "fail", ("SARIF 2.1.0 with 12 results, each at its mutant's file and line, and the rule of each declared. "
                        "No result has a column, which R9 asks for: left out on purpose, see the report")
    return "pass", "SARIF 2.1.0 with 12 results, each at its mutant's file, line and column"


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
            if re.search(r"/Users/|/Volumes/|/private/|/var/folders|/opt/|/tmp/|[A-Z]:\\\\|\d{4}-\d\d-\d\d[T ]\d\d:", shown) or (len(host) > 3 and host in shown.lower()):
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
