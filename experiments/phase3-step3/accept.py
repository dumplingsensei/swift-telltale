#!/usr/bin/env python3
"""Phase 3, step 3: run the two checks on changes with nothing for them to look at, and check ACCEPTANCE.md.

    swift build -j 4
    python3 experiments/phase3-step3/accept.py run        # five made packages, both checks on each: over a minute
    python3 experiments/phase3-step3/accept.py old        # builds the tool before this step, for its receipts
    python3 experiments/phase3-step3/accept.py check      # writes acceptance.json and outputs/

It makes its packages itself, in .work/phase3-step3/, and needs the mutation tool that step 3 of Phase 1
names. `old` makes a worktree of this repository at the commit before this step. S3, S7 and S8 are not
checked here: S3 is step 9's own runner, run again, S7 is `swift test`, and S8 is a run on GitHub.
"""
import json
import re
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WORK = ROOT / ".work" / "phase3-step3"
TELLTALE = ROOT / ".build" / "out" / "Products" / "Debug" / "telltale"
TOOL = ROOT / ".work" / "tools" / "SwiftMutator" / ".build" / "out" / "Products" / "Release" / "swift-mutator"
OLD_COMMIT = "7da0dbe"  # main before this step
OLD = WORK / "old"
OLD_TELLTALE = OLD / ".build" / "out" / "Products" / "Debug" / "telltale"
SENTENCE = ("No line was added or changed in a source file, so there was no line to try a small change on, and this check, which "
            "looks at source lines only, says nothing of the other files of the change.")

MANIFEST = """// swift-tools-version:6.0
import PackageDescription
let package = Package(
  name: "Made",
  targets: [.target(name: "Lib"), .testTarget(name: "LibTests", dependencies: ["Lib"])]
)
"""
LIB = "public func twice(_ value: Int) -> Int {\n  value * 2\n}\n"
TESTS = "import XCTest\nimport Lib\nfinal class LibTests: XCTestCase {\n  func testTwice() { XCTAssertEqual(twice(2), 4) }\n}\n"
BASE = {"Package.swift": MANIFEST, ".gitignore": ".build/\n", "Sources/Lib/Lib.swift": LIB,
        "Tests/LibTests/LibTests.swift": TESTS, "notes.txt": "first\n"}
# name: (what the base commit has that BASE does not, what the change writes)
CASES = {
    "text-only": ({}, {"notes.txt": "second\n"}),
    "tests-only": ({}, {"Tests/LibTests/LibTests.swift": TESTS.replace("}\n}", "}\n  func testTwiceAgain() { XCTAssertEqual(twice(3), 6) }\n}")}),
    "comment-only": ({}, {"Sources/Lib/Lib.swift": "// Twice its argument.\n" + LIB}),
    "source": ({}, {"Sources/Lib/Lib.swift": LIB + "public func half(_ value: Int) -> Int {\n  value / 2\n}\n",
                    "Tests/LibTests/LibTests.swift": TESTS.replace("}\n}", "}\n  func testHalf() { XCTAssertEqual(half(4), 2) }\n}")}),
    "broken-manifest": ({"Package.swift": MANIFEST.replace("targets: [", "targets: [[")}, {"notes.txt": "second\n"}),
}
CHECKS = ["mutants", "fail-before"]


def git(folder, *args):
    return subprocess.run(["git", "-c", "user.name=fixture", "-c", "user.email=fixture@example.invalid", *args],
                          cwd=folder, check=True, capture_output=True, text=True).stdout


def project(case):
    folder = WORK / "made" / case / "Made"
    if not folder.exists():
        base, change = CASES[case]
        for files, message in (({**BASE, **base}, "base"), (change, "change")):
            for path, text in files.items():
                (folder / path).parent.mkdir(parents=True, exist_ok=True)
                (folder / path).write_text(text)
            if message == "base":
                git(folder, "init", "-q")
            git(folder, "add", "-A")
            git(folder, "commit", "-q", "-m", message)
    return folder


def code_state():
    return {"commit": git(ROOT, "rev-parse", "HEAD").strip(),
            "code_uncommitted": bool(git(ROOT, "status", "--porcelain", "--", "Sources", "Package.swift"))}


def run():
    subprocess.run(["swift", "build", "-j", "4"], cwd=ROOT, check=True, capture_output=True)
    WORK.mkdir(parents=True, exist_ok=True)
    for case in CASES:
        for check in CHECKS:
            label = f"{case}.{check}"
            work, out = WORK / f"{label}-work", WORK / f"{label}.json"
            shutil.rmtree(work, ignore_errors=True)
            out.unlink(missing_ok=True)
            arguments = [str(TELLTALE), check, "--base", "HEAD^", "--project", str(project(case)), "--work", str(work), "--out", str(out)]
            if check == "mutants":
                arguments += ["--tool", str(TOOL)]
            started = time.time()
            done = subprocess.run(arguments, capture_output=True, text=True)
            (WORK / f"{label}.out").write_text(done.stdout + done.stderr)
            (WORK / f"{label}.run.json").write_text(json.dumps(
                {"exit_status": done.returncode, "wall_s": round(time.time() - started, 1), **code_state()}))
            print(label, "| exit", done.returncode, "|", round(time.time() - started, 1), "s", flush=True)
    return 0


def old():
    if not OLD.exists():
        git(ROOT, "worktree", "add", "--detach", str(OLD), OLD_COMMIT)
    subprocess.run(["swift", "build", "-j", "4"], cwd=OLD, check=True, capture_output=True)
    print("the tool before this step is built, at", git(OLD, "rev-parse", "--short", "HEAD").strip())
    # What that tool does where the manifest does not compile, to hold S6's "as before" against.
    work, out = WORK / "old-broken-manifest.mutants-work", WORK / "old-broken-manifest.mutants.json"
    shutil.rmtree(work, ignore_errors=True)
    out.unlink(missing_ok=True)
    done = subprocess.run([str(OLD_TELLTALE), "mutants", "--base", "HEAD^", "--project", str(project("broken-manifest")), "--work", str(work),
                           "--out", str(out), "--tool", str(TOOL)], capture_output=True, text=True)
    (WORK / "old-broken-manifest.mutants.run.json").write_text(json.dumps(
        {"exit_status": done.returncode, "wrote_output": out.exists(), "commit": git(OLD, "rev-parse", "HEAD").strip()}))
    print("on the broken manifest it ends with status", done.returncode)
    return 0


def load(case, check):
    out, ran = WORK / f"{case}.{check}.json", WORK / f"{case}.{check}.run.json"
    return (json.loads(out.read_text()) if out.exists() else None), (json.loads(ran.read_text()) if ran.exists() else None)


def built(case, check):
    """Whether the check's work folder holds anything a build leaves."""
    work = WORK / f"{case}.{check}-work"
    return any(p.suffix in (".o", ".swiftmodule", ".xctest", ".swiftdeps") for p in work.rglob("*"))


def nothing_to_look_at(case, lines_in_tests):
    """S1 and S2: both checks end before a build, and say so."""
    wrong = []
    mutants, ran = load(case, "mutants")
    undone, ran_undo = load(case, "fail-before")
    if mutants is None or undone is None:
        return "unknown", f"the {case} case was not run"
    lines = mutants["counts"]["lines"]
    if ran["exit_status"] != 0 or mutants["status"] != "judged" or lines["changedInSourceFiles"] != 0 \
            or mutants.get("baseline") is not None or mutants["attempts"] or mutants["files"]:
        wrong.append(f"mutants: exit {ran['exit_status']}, {mutants['status']}, {lines['changedInSourceFiles']} source lines, "
                     f"baseline {mutants.get('baseline')}, {len(mutants['attempts'])} attempts")
    if lines["changedInTestFiles"] != lines_in_tests:
        wrong.append(f"mutants: {lines['changedInTestFiles']} lines in test files, expected {lines_in_tests}")
    tests = undone["tests"]
    if ran_undo["exit_status"] != 1 or undone["result"] != "notDeterminable" or "nothing to undo" not in (undone.get("reason") or "") \
            or (tests["withTheChange"], tests["passedWithTheChange"]) != (0, 0) or undone["filesPutBack"] or undone["filesRemoved"]:
        wrong.append(f"fail-before: exit {ran_undo['exit_status']}, {undone['result']}, {undone.get('reason')!r}, "
                     f"{tests['passedWithTheChange']} of {tests['withTheChange']} tests")
    for check in CHECKS:
        if built(case, check):
            wrong.append(f"{check}: its work folder holds a build")
    if wrong:
        return "fail", wrong
    return "pass", (f"mutants: judged, 0 lines in source files and {lines['changedInTestFiles']} in test files, no run of the unchanged "
                    f"project, {ran['wall_s']} s; fail-before: not determinable, {undone['reason']!r}, 0 of 0 tests, {ran_undo['wall_s']} s; "
                    "no build in either work folder")


def receipt(telltale, mutants, undone, out):
    shutil.rmtree(out, ignore_errors=True)
    done = subprocess.run([str(telltale), "receipt", "--mutants", str(mutants), "--fail-before", str(undone), "--out-dir", str(out)],
                          capture_output=True, text=True)
    return done.returncode, done.stderr.strip()[:200]


def check_receipt():
    """S4. The sentence where there is no source line, and nothing else moved."""
    wrong, shown = [], []
    for case in ("text-only", "tests-only"):
        out = WORK / "receipts" / case
        status, said = receipt(TELLTALE, WORK / f"{case}.mutants.json", WORK / f"{case}.fail-before.json", out)
        if status != 0:
            return "fail", [f"no receipt of {case}: {said}"]
        summary = (out / "receipt.md").read_text()
        part = summary.split("## With a small change on each changed line", 1)[-1].strip().replace("\n", " ")
        if part != SENTENCE or "0 of 0" in summary or "|" in summary:
            wrong.append(f"{case}: the part of the check that changes lines is {part[:160]!r}")
        shown.append(f"{case}: the one sentence, no table, {len(summary.splitlines())} lines in all")
    if not OLD_TELLTALE.exists():
        return "unknown", "the tool before this step is not built"
    pairs = {"source": (WORK / "source.mutants.json", WORK / "source.fail-before.json"),
             "this repository's fa5d2c8": (ROOT / "experiments/phase3/by-hand/mutants.json", ROOT / "experiments/phase3/by-hand/fail-before.json")}
    for name, (mutants, undone) in pairs.items():
        label = name.split()[-1]
        new, before = WORK / "receipts" / f"{label}-new", WORK / "receipts" / f"{label}-old"
        for telltale, out in ((TELLTALE, new), (OLD_TELLTALE, before)):
            status, said = receipt(telltale, mutants, undone, out)
            if status != 0:
                return "fail", [f"no receipt of {name}: {said}"]
        files = sorted(p.name for p in new.iterdir())
        differing = [f for f in files if (new / f).read_bytes() != (before / f).read_bytes()]
        if differing or files != sorted(p.name for p in before.iterdir()) or "0 lines were added" in (new / "receipt.md").read_text():
            wrong.append(f"{name}: {differing} differ from what the tool before this step makes of the same outputs")
        shown.append(f"{name}: {len(files)} files, each byte for byte what the tool at {OLD_COMMIT} makes")
    return ("pass" if not wrong else "fail"), (shown if not wrong else wrong)


def check_comment():
    """S5. A comment line in a source file is a line in a source file."""
    mutants, ran = load("comment-only", "mutants")
    undone, _ = load("comment-only", "fail-before")
    if mutants is None or undone is None:
        return "unknown", "the comment-only case was not run"
    lines = mutants["counts"]["lines"]
    ok = (mutants.get("baseline") or {}).get("tests") == 1 and lines["changedInSourceFiles"] == 1 and lines["blankOrComment"] == 1 \
        and built("comment-only", "mutants") and undone["tests"]["withTheChange"] == 1 and undone["filesPutBack"] == ["Sources/Lib/Lib.swift"]
    said = (f"mutants: {mutants['status']}, {lines['changedInSourceFiles']} line in a source file, {lines['blankOrComment']} of it a comment, "
            f"the unchanged project's run has {(mutants.get('baseline') or {}).get('tests')} test, {ran['wall_s']} s; "
            f"fail-before: {undone['result']}, {undone['tests']['passedWithTheChange']} of {undone['tests']['withTheChange']} tests")
    return ("pass" if ok else "fail"), said


def check_broken():
    """S6. Where the package's description cannot be had."""
    mutants, ran = load("broken-manifest", "mutants")
    undone, ran_undo = load("broken-manifest", "fail-before")
    if ran is None or ran_undo is None:
        return "unknown", "the broken-manifest case was not run"
    wrong = []
    if ran["exit_status"] != 1 or mutants is None or mutants["status"] != "nothingJudged" or "does not build" not in (mutants.get("reason") or ""):
        said = (WORK / "broken-manifest.mutants.out").read_text().strip().splitlines()
        wrong.append(f"mutants: exit {ran['exit_status']}, " + (f"{mutants['status']}, {mutants.get('reason')!r}" if mutants else
                                                                 f"no output; it said: {said[-1][:200] if said else ''!r}"))
    if ran_undo["exit_status"] != 1 or undone is None or undone["result"] != "notDeterminable" or "does not build" not in (undone.get("reason") or ""):
        wrong.append(f"fail-before: exit {ran_undo['exit_status']}, {undone and undone['result']}, {undone and undone.get('reason')!r}")
    before = WORK / "old-broken-manifest.mutants.run.json"
    if not before.exists():
        return "unknown", "the tool before this step was not run on the broken manifest"
    before = json.loads(before.read_text())
    as_before = f"the tool before this step, at {before['commit'][:9]}: mutants ends with status {before['exit_status']}" \
        + ("" if before["wrote_output"] else " and writes no output")
    if wrong:
        return "fail", [*wrong, as_before]
    return "pass", f"mutants: nothing judged, {mutants['reason']!r}; fail-before: not determinable, {undone['reason']!r}; both exit 1; {as_before}"


def kept():
    """What `check` copies to outputs/, as (file, its name there): the checks' outputs of the made packages, of
    which each holds the made package's files and no other project's, and the two receipts. Nothing else that
    happens to lie in the work folder."""
    files = [(WORK / f"{case}.{check}.json", f"{case}.{check}.json") for case in CASES for check in CHECKS]
    files += [(WORK / "receipts" / case / "receipt.md", f"{case}.receipt.md") for case in ("text-only", "tests-only")]
    return [(path, name) for path, name in files if path.is_file()]


def check_private():
    """S9. No path or name of this machine in what is kept."""
    host = socket.gethostname()
    values = [str(WORK), str(ROOT), str(Path.home()), host, host.split(".")[0]]
    patterns = [r"/Users/", r"/Volumes/", r"/private/", r"/tmp/", r"/var/folders", r"/home/"]
    wrong, files = [], kept()
    for path, name in files:
        text = path.read_text()
        found = [v for v in values if v and v in text] + [p for p in patterns if re.search(p, text)]
        if found:
            wrong.append(f"{name}: {found}")
    return ("pass" if not wrong and files else "fail"), (f"the {len(files)} outputs and receipts that are kept hold none" if not wrong else wrong)


def check_code():
    """Every case was run with the tool's code as it is at the commit checked out now."""
    now, wrong = code_state(), []
    for case in CASES:
        for check in CHECKS:
            _, ran = load(case, check)
            if ran is None or ran["commit"] != now["commit"] or ran["code_uncommitted"] or now["code_uncommitted"]:
                wrong.append(f"{case}.{check}")
    return ("pass" if not wrong else "fail"), (f"all {len(CASES) * len(CHECKS)} runs are of {now['commit'][:9]}" if not wrong else wrong)


def check():
    checks = {
        "S1. A change to no Swift file": nothing_to_look_at("text-only", 0),
        "S2. A change to tests only": nothing_to_look_at("tests-only", 1),
        "S4. The receipt": check_receipt(),
        "S5. A source file with comments only is not such a change": check_comment(),
        "S6. Where the package's description cannot be had": check_broken(),
        "S9. Nothing private in the outputs": check_private(),
        "The runs are of this code": check_code(),
    }
    outputs = HERE / "outputs"
    shutil.rmtree(outputs, ignore_errors=True)
    if checks["S9. Nothing private in the outputs"][0] == "pass":
        outputs.mkdir()
        for path, name in kept():
            shutil.copy(path, outputs / name)
    record = {name: {"result": result, "evidence": evidence} for name, (result, evidence) in checks.items()}
    record["runs"] = {f"{case}.{check}": load(case, check)[1] for case in CASES for check in CHECKS}
    (HERE / "acceptance.json").write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n")
    for name, (result, evidence) in checks.items():
        print(f"{result:<8}{name}\n        {evidence}")
    return 0 if all(result == "pass" for result, _ in checks.values()) else 1


def main():
    if sys.argv[1:] == ["run"]:
        return run()
    if sys.argv[1:] == ["old"]:
        return old()
    if sys.argv[1:] == ["check"]:
        return check()
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.exit(main())
