#!/usr/bin/env python3
"""Step 4 of Phase 4: the expectations of ACCEPTANCE.md that are checked from kept files and small made packages.

    python3 experiments/phase4-step4/accept.py z1 [--repos <folder>]
    swift build -j 4 && python3 experiments/phase4-step4/accept.py z4
    swift build -j 4 && python3 experiments/phase4-step4/accept.py z7 --tool <swift-mutator>
    swift build -j 4 && python3 experiments/phase4-step4/accept.py z8 --tool <swift-mutator>
    python3 experiments/phase4-step4/accept.py z9 [--repos <folder>]
    python3 experiments/phase4-step4/accept.py z12

Each prints one line for each thing it checks and a last line with how many of them pass, and ends with 0 only if all
do. What cannot be checked is unknown, with its reason, and does not pass. Scratch goes under .work/phase4-step4/,
which is not committed. To add one, write a function that returns its checks as (name, "pass", "FAIL" or "unknown",
what was seen) and name it in COMMANDS.

`z1` holds the rule for a change of comments alone (A1) to the 24 rows of step 3, with git and the package's description
at each row's commit, and with no build of a package. The rows are read from experiments/phase4-step3/rows/. The
packages' clones are those under <folder>, by default .work/repos/ of this checkout, each named as its repository is;
AGENTS.md says how they were made. They are only read: each is cloned again under .work/phase4-step4/z1/, and the
commits are checked out there, since `swift package describe` needs a folder and makes a build folder in it.

The rule on a file's text is Sources/TelltaleCore/CommentsAlone.swift itself, compiled by itself with a main of a few
lines. What is around it, which files a check looks at and whether each is a source and nothing else, is written here a
second time from ACCEPTANCE.md, and not taken from the tool, so that the two can disagree. A row is of comments alone if
that holds of every file either check would look at, and there is one: for fail-before the files it would undo, and for
the other check the source files with a line that was added or changed. Both are given for each row. Rows 14, 17 and 22
are to be of comments alone for both, and the other 21 for neither.

It needs git, a Swift toolchain, and the network only if a package's description does.

`z4` holds the order of the receipt (A3) to the rows of step 3 that have one, 22 of 24. From each row's kept
mutants.json and fail-before.json, this checkout's build of telltale makes the receipt again, under
.work/phase4-step4/z4/, and it is compared with the receipt that is kept: (a) where some change was noticed by no test,
in 5 rows, the first such line of source is within the first 10 lines of receipt.md; (b) no receipt.md has more lines
than it had; (c) receipt.json, receipt.sarif and what `telltale annotations` prints for the new and the kept
receipt.json are the same bytes. The kept rows are only read. It builds nothing and needs no clone.

`z7` runs action/checks.sh of this checkout, with TELLTALE_DEADLINE in its environment, on small packages made with the
helpers of regression/run.py under .work/phase4-step4/z7/. Each case is to end with 0, to say what each check was given,
and to make a receipt that gives the reason and no count of what did not end; and nothing the checks started may run
after it. In three cases `swift`, and in one of them the mutation tool too, is regression/stand_in_waits.py, which builds
nothing and starts a child in a process group of its own. Three build a package for real, with the mutation tool given
by --tool: they are unknown without it. The last has a deadline that is no number, and is to end with 1 and say so. One of them has a test that waits for ten minutes once its code was changed
by the mutation tool, so that the limit comes while a change is tested. How long the checks take on this machine is
measured first, in a run with no deadline, and the deadlines of the two rest on that. If the limit still comes in
another step, the case is unknown.

`z8` runs action/checks.sh in the same way, with no deadline, on that package, one test of which fails without the
change. The logs its comment names are to be in out/logs, with the name of that test in those of the run without the
change, and nothing else is to be there: no clone, no build, and no log the project holds itself.

Both say after each case how long it took. They need git, a Swift toolchain and this checkout's build of telltale.

`z9` holds the rule for the line a removed call starts on (C3) to every removed call in the kept mutants.json of the 24
rows: 29 in all. The rule is Sources/TelltaleCore/RemovedCall.swift itself, compiled by itself with a main of a few
lines. It is given each file as it is at the row's merge commit, read with git from the packages' clones, which are as
for `z1` and are only read, and the call's end and text as they were recorded. Each of the 29 is to be found in its
file, 7 of them are to start on an earlier line than they end on, and those are to be the 7 below, by row, line and
start: row 2, where a comment stands above a call of one line, is not among them. It builds no package and needs no
network.

`z12` holds action/checks.sh to the limit on the logs it keeps, under /bin/bash and with a script in the place of
telltale that builds nothing: it leaves files in the work folder as the checks do, and ends as it is told. The large ones
are sparse. The files kept are 500 at most, the last 5 MB of each and 100 MB in all, and the line that says so is held to
what is there: so many of how many whole, cut and left out. No name of a file is in what the script prints, also where
one cannot be copied; only the folders of attempts are taken; no process is started for a file that is left out, by the
commands counted; and the status and the rest of what is printed are the same with all this as with no file at all. It
needs no build, no mutation tool and no git, and takes some seconds.
"""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
WORK = ROOT / ".work" / "phase4-step4"
ROWS = ROOT / "experiments" / "phase4-step3" / "rows"


class Unknown(Exception):
    """Something could not be looked at, so what rests on it is unknown."""


def run(command, folder, data=None):
    """What a command prints, as bytes. Unknown if it fails."""
    done = subprocess.run([str(word) for word in command], cwd=folder, input=data, capture_output=True)
    if done.returncode != 0:
        said = done.stderr.decode("utf-8", errors="replace").strip().splitlines()
        raise Unknown(f"{Path(command[0]).name} {command[1]} ended with status {done.returncode}" + (f": {said[-1]}" if said else ""))
    return done.stdout


def git(folder, *arguments):
    return run(["git", "--no-optional-locks", "-c", "core.quotePath=false", "-c", "core.hooksPath=" + os.devnull,
                "-c", "advice.detachedHead=false", *arguments], folder)


# ---------------------------------------------------------------------------
# Z1
# ---------------------------------------------------------------------------

OF_COMMENTS_ALONE = {14, 17, 22}
COMMENTS_MAIN = """import Foundation
let files = CommandLine.arguments.dropFirst().map { [UInt8](FileManager.default.contents(atPath: $0)!) }
print(CommentsAlone.holds(before: files[0], after: files[1]) ? "yes" : "no")
"""


def the_rule(folder, file, main):
    """A rule of the tool, compiled by itself: the program of its file and this main."""
    (folder / "main.swift").write_text(main)
    program = folder / "the-rule"
    run(["swiftc", "-o", program, ROOT / "Sources" / "TelltaleCore" / file, folder / "main.swift"], folder)
    return program


def repos_given(arguments):
    """The folder of the packages' clones."""
    if arguments and not (arguments[0] == "--repos" and len(arguments) == 2):
        sys.exit(__doc__)
    return Path(arguments[1]).expanduser().absolute() if arguments else ROOT / ".work" / "repos"


def clone(repos, package, folder):
    """A clone of the package's clone, with the refs it has of the package's repository, where the merge commits are."""
    name = package.split("/")[1]
    if not (repos / name / ".git").exists():
        raise Unknown(f"there is no clone named {name} in the folder of the packages' clones")
    git(folder, "clone", "--quiet", "--no-checkout", "--no-hardlinks", repos / name, folder / name)
    git(folder / name, "fetch", "--quiet", "origin", "+refs/remotes/origin/*:refs/remotes/upstream/*")
    return folder / name


class Package:
    """The files of a package by its description: sources by whether a test target names them, resources, and the
    folders of its targets."""

    def __init__(self, folder):
        described = json.loads(run(["swift", "package", "describe", "--type", "json"], folder))
        root = os.path.realpath(described["path"]) + "/"
        self.tests, self.code, self.resources, self.folders, self.built = set(), set(), set(), [], set()
        for target in described["targets"]:
            is_test = target["type"] == "test"
            self.folders.append((target["path"], is_test))
            for source in target.get("sources", []):
                path = source if target["path"] == "." else f"{target['path']}/{source}"
                (self.tests if is_test else self.code).add(path)
                if target["type"] in ("library", "executable", "macro"):
                    self.built.add(path)
            for resource in target.get("resources", []):
                full = os.path.realpath(resource["path"])
                if full.startswith(root):
                    self.resources.add((full[len(root):], is_test))
        if any(path == "." for path, _ in self.folders):
            raise Unknown("the package has a target at its root, which this script does not read")

    def resource_of(self, path):
        """Whether the target whose resource the path is, is a test target; or None if it is no target's resource."""
        return next((is_test for one, is_test in self.resources if path == one or path.startswith(one + "/")), None)

    def undone(self, path):
        """Whether fail-before would undo a change of this path: a target's that is no test target, by its sources and
        resources, or by the innermost folder of a target it is in. A manifest is kept, and so is what is no target's."""
        if re.fullmatch(r"Package(@swift-[\d.]+)?\.swift|Package\.resolved", path) or path in self.tests:
            return False
        if self.resource_of(path) is not None:
            return not self.resource_of(path)
        around = [(len(folder), not is_test) for folder, is_test in self.folders if path.startswith(folder + "/")]
        return path in self.code or (bool(around) and max(around)[1])

    def only_code(self, path):
        return path in self.code and path not in self.tests and self.resource_of(path) is None


def entry(folder, commit, path):
    """A path's (mode, object) in a commit, if it is an ordinary file there; or None."""
    fields = git(folder, "--literal-pathspecs", "ls-tree", commit, "--", path).decode().split("\t")[0].split()
    return (fields[0], fields[2]) if len(fields) == 3 and fields[0] in ("100644", "100755") else None


def with_added_lines(folder, base, commit):
    """The files with a line that was added or changed, a renamed file by what differs from the file it was."""
    fields = git(folder, "diff", "--find-renames", "--diff-algorithm=myers", "--numstat", "-z", base, commit, "--").decode().split("\0")
    out = set()
    while fields[0]:  # "<added>\t<removed>\t<path>", or with no path and the old and the new one as two fields more
        added, _, path = fields.pop(0).split("\t", 2)
        if not path:
            _, path = fields.pop(0), fields.pop(0)
        if added not in ("0", "-"):
            out.add(path)
    return out


def look(folder, rule, base, commit):
    """For fail-before and for the other check: (whether the change is of comments alone, how many files it looks at)."""
    git(folder, "checkout", "--quiet", "--force", "--detach", commit)
    package = Package(folder)
    listed = git(folder, "diff", "--no-renames", "--name-status", "-z", base, commit, "--").decode().split("\0")[:-1]
    changed = dict(zip(listed[1::2], listed[0::2]))
    added = with_added_lines(folder, base, commit)

    def of_comments(path):
        before, after = entry(folder, base, path), entry(folder, commit, path)
        if not (changed.get(path) == "M" and path.endswith(".swift") and package.only_code(path) and before and after
                and before[0] == after[0]):
            return False
        versions = [folder.parent / "before", folder.parent / "after"]
        for file, (_, blob) in zip(versions, (before, after)):
            file.write_bytes(git(folder, "cat-file", "blob", blob))
        return run([rule, *versions], folder.parent) == b"yes\n"

    out = []
    for paths in ([path for path in changed if package.undone(path)],
                  [path for path in added if path.endswith(".swift") and path in package.built]):
        out.append((bool(paths) and all(map(of_comments, paths)), len(paths)))
    return out


def z1(arguments):
    repos = repos_given(arguments)
    folder = WORK / "z1"
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    rows = [json.loads((one / "row.json").read_text(encoding="utf-8")) for one in sorted(ROWS.iterdir())]
    numbers = [row["row"] for row in rows]
    checks = [("the rows", "pass" if numbers == list(range(1, 25)) else "FAIL", f"{len(rows)} rows are kept, where 24 are to be")]
    rule = the_rule(folder, "CommentsAlone.swift", COMMENTS_MAIN)
    clones = {}
    for row in rows:
        name, package = f"row {row['row']}", row["package"]
        try:
            if package not in clones:
                clones[package] = clone(repos, package, folder)
            before, other = look(clones[package], rule, row["firstParent"], row["mergeCommit"])
        except Unknown as why:
            checks.append((name, "unknown", str(why)))
            continue
        wanted = row["row"] in OF_COMMENTS_ALONE
        said = [f"{check}: {'yes' if answer else 'no'}, of {count} file{'' if count == 1 else 's'}"
                for check, (answer, count) in (("fail-before", before), ("mutants", other))]
        checks.append((name, "pass" if before[0] == other[0] == wanted else "FAIL",
                       f"{package} {row['pullRequest']}, of comments alone for {'; '.join(said)}; expected {'yes' if wanted else 'no'}"))
    return checks


# ---------------------------------------------------------------------------
# Z4
# ---------------------------------------------------------------------------

TELLTALE = ROOT / ".build" / "debug" / "telltale"
WITH_A_RECEIPT, WITH_ONE_UNNOTICED, FIRST_LINES = 22, 5, 10


def first_unnoticed(kept, lines):
    """On which line of a receipt.md, from 1, the first line of source that receipt.json has a change unnoticed for is
    shown as an item of a list: 0 if on none. None if receipt.json has no such line."""
    unnoticed = json.loads(kept)["withEachLineChanged"]["unnoticed"]
    if not unnoticed:
        return None
    item = f"- `{unnoticed[0]['path']}:{unnoticed[0]['line']}` "
    return next((number for number, line in enumerate(lines, 1) if line.startswith(item)), 0)


def again(row, folder):
    """A row's receipt made again: (on which line its first unnoticed line is, or None; how many lines receipt.md had and
    has; which outputs are not the same bytes)."""
    out = folder / row.name
    try:
        kept = {name: (row / name).read_bytes() for name in ("receipt.md", "receipt.json", "receipt.sarif")}
        run([TELLTALE, "receipt", "--mutants", row / "mutants.json", "--fail-before", row / "fail-before.json", "--out-dir", out], folder)
        made = {name: (out / name).read_bytes() for name in kept}
    except OSError as error:
        raise Unknown(f"{Path(error.filename).name} could not be read or run: {error.strerror}")
    for files, receipt in ((kept, row / "receipt.json"), (made, out / "receipt.json")):
        files["the annotations"] = run([TELLTALE, "annotations", "--receipt", receipt], folder)
    lines = made["receipt.md"].decode("utf-8").splitlines()
    return (first_unnoticed(kept["receipt.json"], lines), (len(kept["receipt.md"].decode("utf-8").splitlines()), len(lines)),
            [name for name in kept if name != "receipt.md" and kept[name] != made[name]])


def z4(arguments):
    if arguments:
        sys.exit(__doc__)
    if not TELLTALE.is_file():
        raise Unknown("there is no build of telltale in this checkout")
    folder = WORK / "z4"
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    rows = [row for row in sorted(ROWS.iterdir()) if (row / "receipt.md").exists()]
    seen, unknown = {}, []
    for row in rows:
        try:
            seen[row.name] = again(row, folder)
        except Unknown as why:
            unknown.append(f"row {row.name}: {why}")
    places = {name: place for name, (place, _, _) in seen.items() if place is not None}
    lengths = {name: lines for name, (_, lines, _) in seen.items()}
    others = {name: files for name, (_, _, files) in seen.items()}

    def judged(name, good, expected, said):
        """One expectation: `good` has, for each row looked at, whether it holds there."""
        met, wrong = sum(good.values()), [row for row, holds in good.items() if not holds]
        state = "FAIL" if wrong else "unknown" if unknown else "pass" if met == expected else "FAIL"
        return (name, state, f"{met} of {expected} {said}" + (f"; not in row {', '.join(wrong)}" if wrong else "")
                + (f"; {'; '.join(unknown)}" if unknown else ""))

    return [
        ("the rows", "pass" if len(rows) == WITH_A_RECEIPT else "FAIL",
         f"{len(rows)} rows have a receipt, where {WITH_A_RECEIPT} are to have one"),
        judged("(a)", {row: 0 < place <= FIRST_LINES for row, place in places.items()}, WITH_ONE_UNNOTICED,
               f"with an unnoticed change show its first line of source within {FIRST_LINES} lines: "
               + ", ".join(f"row {row} on line {place}" for row, place in places.items())),
        judged("(b)", {row: new <= old for row, (old, new) in lengths.items()}, WITH_A_RECEIPT,
               "are no longer than they were, in lines: " + ", ".join(f"{old} to {new}" for old, new in lengths.values())),
        judged("(c)", {row: not files for row, files in others.items()}, WITH_A_RECEIPT,
               "have the same bytes in receipt.json, receipt.sarif and the annotations"),
    ]


# ---------------------------------------------------------------------------
# Z7 and Z8
# ---------------------------------------------------------------------------

CHECKS_SH = ROOT / "action" / "checks.sh"
WAITS = "TELLTALE_Z7_WAITS"
NOTICED = "testTwice"
# A change that one test notices, with lines the mutation tool can change. In a run with WAITS in its environment the
# test waits where `twice` gives neither what it gives with the change nor what it gave before, as after each of the
# four changes the tool makes to the last line. The tool stops each after 20 s, and at the first test that fails, so
# the other test, which comes first, passes whatever is changed. The project holds files named as the checks' own logs.
OLD_LIB = "public func twice(_ value: Int) -> Int {\n  value + 1\n}\n"
NEW_LIB = """public func twice(_ value: Int) -> Int {
  if value < 0 {
    return 0 - twice(0 - value)
  }
  return value * 4 - value * 2
}
"""
TESTS = """import Foundation
import XCTest
import Lib
final class LibTests: XCTestCase {
  func testTwice() {
    if ![3, 4].contains(twice(2)), ProcessInfo.processInfo.environment["%s"] != nil { Thread.sleep(forTimeInterval: 600) }
    XCTAssertEqual(twice(2), 4)
  }
  func testNothing() { XCTAssertEqual(twice(0) - twice(0), 0) }
}
""" % WAITS
OWN_LOGS = {"with.log": "the project's own\n", "run.log": "the project's own\n", "Logs/plan.log": "the project's own\n"}


def the_set():
    """regression/run.py as a module, whose packages are made in this step's folder."""
    spec = importlib.util.spec_from_file_location("regression_run", ROOT / "regression" / "run.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.WORK = WORK / "packages"
    module.PACKAGES["noticed"] = ("Made", [
        ("base", {**module.NOTHING_BASE, **OWN_LOGS, "Sources/Lib/Lib.swift": OLD_LIB, "Tests/LibTests/LibTests.swift": TESTS}),
        ("change", {"Sources/Lib/Lib.swift": NEW_LIB})])
    return module


class Checks:
    """One run of checks.sh, in a folder of its own."""

    def __init__(self, folder, project, tool, seconds=None, checks=None, environment=None, telltale=None, deadline=None):
        shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir(parents=True)
        self.folder, self.out = folder, folder / "out"
        configuration = folder / "telltale.json"
        configuration.write_text(json.dumps({"testArguments": [], **({"checks": checks} if checks else {})}))
        base = git(project, "rev-parse", "HEAD^").decode().strip()
        environment = {**os.environ, "TELLTALE_JOBS": "4", **(environment or {})}
        environment.pop("TELLTALE_DEADLINE", None)
        began = time.time()
        if seconds is not None:
            deadline = int(began) + seconds
        if deadline is not None:
            environment["TELLTALE_DEADLINE"] = str(deadline)
        done = subprocess.run(["bash", str(CHECKS_SH), str(telltale or TELLTALE), str(tool), str(project), base, str(configuration),
                               str(self.out), str(folder / "work")], capture_output=True, text=True, env=environment)
        self.took = time.time() - began
        self.status, self.said = done.returncode, done.stdout + done.stderr
        receipt = self.out / "receipt" / "receipt.json"
        self.receipt = json.loads(receipt.read_text(encoding="utf-8")) if receipt.is_file() else {}
        markdown = self.out / "receipt" / "receipt.md"
        self.markdown = markdown.read_text(encoding="utf-8") if markdown.is_file() else ""

    def part(self, check):
        return self.receipt.get({"fail-before": "withoutTheChange", "mutants": "withEachLineChanged"}[check])

    def given(self, check):
        """The time limit checks.sh says it gave the check, in seconds; or None if it says it gave none."""
        found = re.search(rf"^telltale {check} is given a time limit of (\d+) s", self.said, re.M)
        return int(found.group(1)) if found else None

    def cut(self, check, words):
        """What is wrong with what the receipt has of a check that is to have ended for want of time; `words` begin the
        reason, or are in it."""
        part = self.part(check)
        if part is None:
            return [f"the receipt has nothing of {check}"]
        reason, wrong = part.get("reason") or "", []
        limit = self.given(check)
        if limit is None or f"{limit} s" not in reason or words not in reason:
            wrong.append(f"{check}'s reason is {reason!r}, and it was given {limit} s")
        if " ".join(reason.split()) not in " ".join(self.markdown.replace("`", " ").split()):
            wrong.append(f"receipt.md does not give {check}'s reason")
        if check == "fail-before":
            tests = part["tests"]
            if part["result"] != "notDeterminable" or tests["failWithoutIt"] or tests["withTheChange"] or tests["notReportedWithoutIt"]:
                wrong.append("fail-before has a result or a count of tests")
            if re.search(r"\d+ of \d+", section(self.markdown, "Without the change")):
                wrong.append("receipt.md has a count under fail-before's heading")
        else:
            counts = part["mutants"]
            if part["judged"] or counts["killed"] or counts["survived"] or counts["notReached"] or counts["notDeterminable"] != counts["total"]:
                wrong.append("mutants has a verdict on some change")
            if "| a test caught" in self.markdown or "A test caught" in self.markdown or "No test noticed" in self.markdown:
                wrong.append("receipt.md has a count of what tests caught")
        return wrong

    def left_running(self):
        """What is wrong if a process that names a path in this run's folder still runs. It is ended here."""
        listed = subprocess.run(["ps", "-axww", "-o", "pid=,command="], capture_output=True, text=True).stdout.splitlines()
        left = [line.split(None, 1) for line in listed if str(self.folder) in line]
        for pid, _ in left:
            subprocess.run(["kill", "-9", pid])
        return [f"{len(left)} processes of the run still ran after it: {left[0][1][:120]}"] if left else []


def section(markdown, heading):
    return markdown.partition(f"## {heading}\n")[2].partition("\n## ")[0]


def tool_given(arguments):
    if arguments and not (arguments[0] == "--tool" and len(arguments) == 2):
        sys.exit(__doc__)
    if not TELLTALE.is_file():
        raise Unknown("there is no build of telltale in this checkout")
    return Path(arguments[1]).expanduser().absolute() if arguments else None


def with_stand_in(module, folder, project, mode, seconds, checks=None):
    """checks.sh with the stand-in that waits in the place of `swift` and of the mutation tool."""
    stand_in = module.STAND_IN_THAT_WAITS
    helpers = folder.parent / f"{folder.name}-swift"
    shutil.rmtree(helpers, ignore_errors=True)
    (helpers / "bin").mkdir(parents=True)
    (helpers / "bin" / "swift").symlink_to(stand_in)
    run = Checks(folder, project, stand_in, seconds, checks, {
        "PATH": f"{helpers / 'bin'}{os.pathsep}{os.environ['PATH']}", "FAKE_TOOL_MODE": mode,
        "REGRESSION_WAITING": str(helpers / module.WAITING)})
    wrong = module.waiting_check(helpers, 2)
    return run, ([wrong] if wrong else [])


SLEEPS_TO_THE_DEADLINE = """#!/bin/bash
# telltale, but that fail-before ends only at the deadline.
"$REAL_TELLTALE" "$@"
status=$?
if [ "$1" = fail-before ]; then while [ "$(date +%s)" -lt "$TELLTALE_DEADLINE" ]; do sleep 1; done; fi
exit "$status"
"""
TRIED, NO_TIME = "was reached while the small changes were tried", "no time was left for this check"


def z7(arguments):
    tool, module, checks = tool_given(arguments), the_set(), []
    folder = WORK / "z7"
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)

    def judged(name, run, wrong, seen):
        wrong = ([f"checks.sh ended with {run.status}: {run.said.strip()[-200:]}"] if run.status != 0 else []) + wrong + run.left_running()
        checks.append((name, "FAIL" if wrong else "pass", ("; ".join(wrong) if wrong else seen) + f"; {run.took:.1f} s"))

    # With the stand-in, so that the limit comes where it is to come on any machine.
    fixture = module.make_package("fixture")
    limit = module.LIMIT
    run, wrong = with_stand_in(module, folder / "fail-before-over", fixture, "tests", limit)
    judged("fail-before over the limit, and what is left for mutants", run,
           wrong + run.cut("fail-before", "was reached while the project was built and tested with the change")
           + run.cut("mutants", NO_TIME if run.given("mutants") == 0 else "the time limit"),
           f"fail-before had {run.given('fail-before')} s, mutants {run.given('mutants')} s, and none of the 2 processes waiting runs")
    run, wrong = with_stand_in(module, folder / "fail-before-alone", fixture, "tests", limit, ["fail-before"])
    judged("fail-before alone, over the limit", run,
           wrong + run.cut("fail-before", "was reached while the project was built and tested with the change")
           + (["the receipt has something of mutants"] if run.part("mutants") else []),
           f"it had {run.given('fail-before')} s, and none of the 2 processes waiting runs")
    run, wrong = with_stand_in(module, folder / "mutants-alone", fixture, "tool", limit, ["mutants"])
    judged("mutants alone, over the limit", run,
           wrong + run.cut("mutants", TRIED) + (["the receipt has something of fail-before"] if run.part("fail-before") else [])
           + ([] if (run.part("mutants") or {}).get("mutants", {}).get("total") == 1 else ["the 1 change listed is not in the receipt"]),
           f"it had {run.given('mutants')} s, its 1 change is not determinable, and none of the 2 processes waiting runs")

    # A deadline that is no number stops the script before any check.
    run = Checks(folder / "no-number", fixture, "nothing", deadline="soon")
    good = run.status == 1 and "TELLTALE_DEADLINE is not a whole number" in run.said and not (run.out / "fail-before.json").exists()
    checks.append(("a deadline that is no number", "pass" if good else "FAIL",
                   f"checks.sh ended with {run.status} and said: {run.said.strip()}; {run.took:.1f} s"))

    # For real.
    names = ["no deadline", "mutants over the limit, while the mutation tool tests a change", "nothing left for mutants"]
    if tool is None or not os.access(tool, os.X_OK):
        return checks + [(name, "unknown", "no mutation tool was given (--tool)") for name in names]
    noticed = module.make_package("noticed")
    run = Checks(folder / "no-deadline", noticed, tool)
    before, whole = failing_without(run), run.took
    judged(names[0], run, before + ([] if run.given("fail-before") is None is run.given("mutants") and
                                    run.said.count("is given no time limit") == 2 else ["a check was given a time limit"])
           + ([] if (run.part("mutants") or {}).get("judged") else ["mutants judged nothing"]),
           "neither check was given a limit, and both gave a result")
    if run.status != 0 or not (run.out / "fail-before-times.json").is_file():
        return checks + [(name, "unknown", "the run with no deadline did not end well") for name in names[1:]]
    first = json.loads((run.out / "fail-before-times.json").read_text())["whole"]

    # Half as long again as the whole took, and some seconds. The changes the test waits at take longer than that.
    run = Checks(folder / "mutants-over", noticed, tool, int(whole * 1.5) + 10, environment={WAITS: "1"})
    reason = (run.part("mutants") or {}).get("reason") or ""
    if run.status == 0 and "was reached while" in reason + ((run.part("fail-before") or {}).get("reason") or "") and TRIED not in reason:
        run.left_running()
        checks.append((names[1], "unknown", f"the limit came in another step: {reason}; {run.took:.1f} s"))
    else:
        logs = list((run.out / "logs" / "mutants" / "attempt-1" / "changes").glob("*.log"))
        judged(names[1], run, failing_without(run) + run.cut("mutants", TRIED)
               + ([] if (run.part("mutants") or {}).get("mutants", {}).get("total") else ["no change is listed"])
               + ([] if any(log.name == "baseline run.log" for log in logs) else ["the tool did not get to the changes"]),
               f"fail-before gave its result, mutants had {run.given('mutants')} s and its "
               f"{(run.part('mutants') or {}).get('mutants', {}).get('total')} changes are not determinable, and nothing of the run runs")

    # fail-before gives its result, and the deadline has come when it is the other's turn.
    late = folder / "late-telltale"
    late.write_text(SLEEPS_TO_THE_DEADLINE)
    late.chmod(0o755)
    run = Checks(folder / "nothing-left", noticed, tool, int(first * 2) + 10, environment={"REAL_TELLTALE": str(TELLTALE)}, telltale=late)
    if run.status == 0 and "was reached while" in ((run.part("fail-before") or {}).get("reason") or ""):
        checks.append((names[2], "unknown", f"fail-before itself ran out of time; {run.took:.1f} s"))
    else:
        judged(names[2], run, failing_without(run) + run.cut("mutants", NO_TIME)
               + ([] if run.given("mutants") == 0 else [f"mutants was given {run.given('mutants')} s"]),
               "fail-before gave its result, and mutants had 0 s and started nothing")
    return checks


def failing_without(run):
    """What is wrong if fail-before does not say that the one test noticed the change."""
    part = run.part("fail-before") or {}
    good = part.get("result") == "testsNotice" and [name for name in part["tests"]["failWithoutIt"] if NOTICED in name]
    return [] if good else [f"fail-before did not say that {NOTICED} fails without the change"]


def z8(arguments):
    tool, module = tool_given(arguments), the_set()
    if tool is None or not os.access(tool, os.X_OK):
        raise Unknown("no mutation tool was given (--tool)")
    run = Checks(WORK / "z8", module.make_package("noticed"), tool)
    logs = run.out / "logs"
    there = {str(path.relative_to(logs)) for path in logs.rglob("*") if not path.is_dir()}
    texts = {name: (logs / name).read_text(encoding="utf-8", errors="replace") for name in there}
    total = ((run.part("mutants") or {}).get("mutants") or {}).get("total", 0)
    attempts = json.loads((run.out / "mutants.json").read_text())["attempts"] if (run.out / "mutants.json").is_file() else []
    changes = [name for name in there if re.fullmatch(r"mutants/attempt-\d+/changes/.*\.log", name)]
    tried = [name for name in changes if texts[name].startswith("Mutant:")]
    expected = {"configuration.log", "fail-before.log", "mutants.log", "receipt.log", "mutants/baseline.log", "mutants/baseline.err"} \
        | {f"fail-before/{name}.{ending}" for name in ("with", "without") for ending in ("log", "err", "xml")} \
        | {f"mutants/attempt-{number}/{name}" for number in range(1, len(attempts) + 1)
           for name in ("plan.log", "run.log", "changes/results.jsonl", "changes/baseline run.log")}
    failed = [name for name in ("fail-before/without.log", "fail-before/without.xml") if NOTICED in texts.get(name, "")]
    says = re.search(rf"error: .*{NOTICED}.*", texts.get("fail-before/without.log", "") + texts.get("fail-before/without.err", ""))
    odd = [name for name in there if "the project's own" in texts[name] or name.endswith((".swift", ".swiftmodule"))
           or re.search(r'[":<>|*?\r\n\\]', name)]
    missing = sorted(expected - there)
    good = lambda holds: "pass" if holds else "FAIL"
    return [
        ("the run", good(run.status == 0 and not failing_without(run) and total), f"checks.sh ended with {run.status}, {total} changes listed; {run.took:.1f} s"),
        ("the logs", good(there and not missing), f"{len(expected) - len(missing)} of {len(expected)} files are there"
         + (f"; missing: {', '.join(missing)}" if missing else "")),
        ("the log of each change", good(total and len(tried) >= total), f"{len(tried)} logs of a change are there, for {total} changes"),
        ("the failed test", good(len(failed) == 2 and says), f"{NOTICED} is named in {len(failed)} of 2 files of the run without the "
         f"change, and what it said is {'there: ' + says.group(0)[-90:] if says else 'not there'}"),
        ("nothing else", good(there and not odd), f"{len(odd)} of {len(there)} files are the project's own, of a build, or have a name an "
         "upload does not take" + (f": {', '.join(odd[:3])}" if odd else "")),
        ("no process left", good(not run.left_running()), "none of the run's processes runs after it"),
    ]


# ---------------------------------------------------------------------------
# Z9
# ---------------------------------------------------------------------------

REMOVED = 29
# The removed calls that start on an earlier line than they end on: (row, the line each ends on): the line it starts on.
EARLIER = {(15, 178): 167, (15, 190): 185, (15, 199): 192, (19, 151): 148, (19, 189): 186, (19, 191): 190, (19, 199): 196}
REMOVED_MAIN = """import Foundation
let given = CommandLine.arguments
let text = [UInt8](FileHandle.standardInput.readDataToEndOfFile())
let file = [UInt8](FileManager.default.contents(atPath: given[1])!)
let start = RemovedCall.startLine(in: file, endLine: Int(given[2])!, endColumn: Int(given[3])!, text: text)
print(start.map(String.init) ?? "none")
"""


def z9(arguments):
    repos = repos_given(arguments)
    folder = WORK / "z9"
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    rule = the_rule(folder, "RemovedCall.swift", REMOVED_MAIN)
    removed, starts, unknown = 0, {}, []
    for kept in sorted(ROWS.glob("*/mutants.json")):
        row = json.loads((kept.parent / "row.json").read_text(encoding="utf-8"))
        for file in json.loads(kept.read_text(encoding="utf-8"))["files"]:
            calls = [(line["line"], mutant) for line in file["lines"] for mutant in line["mutants"]
                     if mutant["mutationOperator"] == "RemoveSideEffects"]
            removed += len(calls)
            try:
                if calls:
                    clone_of = repos / row["package"].split("/")[1]
                    if not (clone_of / ".git").exists():
                        raise Unknown(f"there is no clone named {clone_of.name} in the folder of the packages' clones")
                    (folder / "file").write_bytes(git(clone_of, "cat-file", "blob", f"{row['mergeCommit']}:{file['path']}"))
                for line, mutant in calls:
                    said = run([rule, folder / "file", line, mutant["column"]], folder, mutant["before"].encode()).decode().strip()
                    starts[(row["row"], file["path"], line, mutant["column"])] = None if said == "none" else int(said)
            except Unknown as why:
                unknown.append(f"row {row['row']}: {why}")
    unknown = list(dict.fromkeys(unknown))  # a row's reason once, however many files of it there are
    found = {place: start for place, start in starts.items() if start is not None}
    earlier = {(row, line): start for (row, _, line, _), start in found.items() if start < line}
    second = [start == line for (row, _, line, _), start in found.items() if row == 2]

    def judged(name, wrong, good, seen):
        """`wrong`: whether what was looked at shows by itself that it does not hold, whatever is unknown."""
        state = "FAIL" if wrong else "unknown" if unknown else "pass" if good else "FAIL"
        return (name, state, seen + (f"; {'; '.join(unknown)}" if unknown else ""))

    lost = [f"row {row} line {line}" for (row, _, line, _), start in starts.items() if start is None]
    return [
        ("the removed calls", "pass" if removed == REMOVED else "FAIL", f"{removed} are kept, where {REMOVED} are to be"),
        judged("the text is in the file", bool(lost), len(found) == removed == REMOVED,
               f"{len(found)} of {removed} are found right before their end" + (f"; not {', '.join(lost)}" if lost else "")),
        judged("an earlier start", not earlier.items() <= EARLIER.items(), earlier == EARLIER,
               f"{len(earlier)} of {removed}, where {len(EARLIER)} are to have one"
               + "".join(f"; row {row} lines {start} to {line}" for (row, line), start in earlier.items())),
        judged("row 2", False in second, second == [True], f"{sum(second)} of {len(second)} start on the line they end on, below their comment"),
    ]


# ---------------------------------------------------------------------------
# Z12
# ---------------------------------------------------------------------------

BASH = Path("/bin/bash")
MOST_FILES, MOST_OF_A_FILE, MOST_IN_ALL = 500, 5_000_000, 100_000_000
# In the place of telltale. It leaves the files its plan names in the work folder of its check, each so many bytes long
# with its own number at the end, and ends with the status the plan gives the check, with an output unless that is 3.
LEAVES_FILES = """#!%s -I
import json, os, sys
command, given = sys.argv[1], dict(zip(sys.argv[2::2], sys.argv[3::2]))
plan = json.load(open(os.environ["Z12_PLAN"]))
if command == "receipt":
    os.makedirs(given["--out-dir"])
    sys.exit(0)
for number, (path, size) in enumerate(plan["files"]):
    check, _, path = path.partition("/")
    if check != command:
        continue
    path = os.path.join(given["--work"], path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if size == "a link":
        os.symlink("/etc/hosts", path)
    elif size == "a pipe":
        os.mkfifo(path)
    else:
        end = b"%%08d" %% number
        with open(path, "wb") as file:
            file.seek(size - len(end))
            file.write(end)
    if path.endswith("not readable.log"):
        os.chmod(path, 0)
status = plan["statuses"][command]
if status != 3:
    for one in ("--out", "--times"):
        if one in given:
            open(given[one], "w").write("{}")
sys.exit(status)
"""
# The commands a copy could start, each in the place of itself: it adds a line to a file, and becomes the real one.
COUNTED = ["basename", "cat", "cp", "dd", "head", "ls", "mkdir", "mv", "python3", "rm", "sed", "stat", "tail", "tr", "wc"]
CHANGES = "mutants/attempt-1/Made_muter_logs/logs"


class Leaves:
    """One run of checks.sh whose checks leave the files given: (where in the work folder, how many bytes)."""

    def __init__(self, name, files, statuses=(0, 0), counted=False):
        folder = WORK / "z12" / name
        shutil.rmtree(folder, ignore_errors=True)
        (folder / "Made").mkdir(parents=True)
        (folder / "bin").mkdir()
        telltale, plan, self.out = folder / "telltale", folder / "plan.json", folder / "out"
        telltale.write_text(LEAVES_FILES % sys.executable)
        telltale.chmod(0o755)
        plan.write_text(json.dumps({"files": files, "statuses": dict(zip(("fail-before", "mutants"), statuses))}))
        for command in COUNTED if counted else []:
            (folder / "bin" / command).write_text(f'#!/bin/sh\necho {command} >> "$Z12_COUNT"\nexec {shutil.which(command)} "$@"\n')
            (folder / "bin" / command).chmod(0o755)
        environment = {**os.environ, "Z12_PLAN": str(plan), "Z12_COUNT": str(folder / "count"),
                       "PATH": f"{folder / 'bin'}{os.pathsep}{os.environ['PATH']}"}
        environment.pop("TELLTALE_DEADLINE", None)
        began = time.time()
        done = subprocess.run([str(BASH), str(CHECKS_SH), str(telltale), str(telltale), str(folder / "Made"), "base",
                               str(folder / "no configuration"), str(self.out), str(folder / "work")], capture_output=True, env=environment)
        self.took, self.status = time.time() - began, done.returncode
        self.printed = (done.stdout + done.stderr).decode("utf-8", errors="replace")
        self.said = [line for line in self.printed.splitlines() if line.startswith("Not all logs are kept")]
        self.rest = [line for line in self.printed.splitlines() if not line.startswith("Not all logs are kept")]
        self.commands = (folder / "count").read_text().splitlines() if (folder / "count").exists() else []
        logs = self.out / "logs"
        # Those of the checks are in folders. Beside these are the script's own.
        self.kept = {str(path.relative_to(logs)): path for path in logs.rglob("*") if path.is_file() and path.parent != logs}
        self.copying = logs / "copying.log"
        shutil.rmtree(folder / "work", ignore_errors=True)

    def sizes(self):
        return [path.stat().st_size for path in self.kept.values()]

    def size(self, name):
        """How long one kept file is. None if it was not kept."""
        return self.kept[name].stat().st_size if name in self.kept else None

    def ends(self):
        """The number each kept file ends with, which is its place in the plan. -1 for one that ends with none."""
        out = []
        for path in self.kept.values():
            with open(path, "rb") as file:
                file.seek(-min(8, path.stat().st_size), os.SEEK_END)
                end = file.read()
            out.append(int(end) if re.fullmatch(rb"\d{8}", end) else -1)
        return sorted(out)


def not_all(files, whole, cut, left):
    def count(number, word=""):
        return f"{number} {'is' if number == 1 else 'are'}{word}"
    return [f"Not all logs are kept: of the {files} file{'' if files == 1 else 's'}, {count(whole)} whole, "
            f"{count(cut, ' cut to')} {'its' if cut == 1 else 'their'} last 5 MB and {count(left)} left out."]


def z12(arguments):
    if arguments:
        sys.exit(__doc__)
    if not BASH.is_file():
        raise Unknown(f"there is no {BASH}")
    checks = []

    def judged(name, expected, runs):
        """`expected`: what is to hold, by name."""
        wrong = [what for what, holds in expected.items() if not holds]
        checks.append((name, "FAIL" if wrong else "pass", f"{len(expected) - len(wrong)} of {len(expected)} hold"
                       + (f"; not: {'; '.join(wrong)}" if wrong else "") + "".join(f"; {line}" for run in runs for line in run.said)
                       + f"; {sum(run.took for run in runs):.1f} s"))

    few = [("fail-before/with.log", 100), ("fail-before/with.err", 100), ("fail-before/without.xml", 100), ("fail-before/list.txt", 100),
           ("mutants/baseline.log", 100), ("mutants/attempt-1/plan.log", MOST_OF_A_FILE), ("mutants/attempt-1/Made/run.log", 100),
           ("mutants/attempt-12/run.log", 100), ("mutants/list-of-other-lines/plan.log", 100), (CHANGES + "/a change.log", 100)]
    run = Leaves("few", few)
    judged("within the limit", {
        "it ends with 0": run.status == 0, "it says nothing of logs left out": not run.said,
        "each log is at its place, and no other file": set(run.kept) == {
            "fail-before/with.log", "fail-before/with.err", "fail-before/without.xml", "mutants/baseline.log", "mutants/attempt-1/plan.log",
            "mutants/attempt-12/run.log", "mutants/list-of-other-lines/plan.log", "mutants/attempt-1/changes/a change.log"},
        "each is whole": sorted(run.sizes()) == [100] * 7 + [MOST_OF_A_FILE], "nothing is said of the copying": not run.copying.exists(),
    }, [run])

    # The first is longer than 5 MB, and there are 612 in all; and then a thousand more.
    def many(count):
        return [("fail-before/with.log", 60_000_000_000)] + [(f"{CHANGES}/{number:04}.log", 100) for number in range(1, count)]
    run, more = Leaves("many", many(612), counted=True), Leaves("more", many(1612), counted=True)
    copies = [one.commands.count("tail") for one in (run, more)]
    judged("more files than the limit", {
        "both end with 0": run.status == more.status == 0,
        "112 of 612 are left out": run.said == not_all(612, 499, 1, 112), "1112 of 1612 are left out": more.said == not_all(1612, 499, 1, 1112),
        "500 of each are there, the first of them": run.ends() == more.ends() == list(range(500)),
        "the long one is its last 5 MB": max(run.sizes(), default=None) == MOST_OF_A_FILE == run.size("fail-before/with.log"),
        "one copy is made for each file kept": copies == [500, 500],
        "a thousand more files start no more commands": len(run.commands) == len(more.commands) > 0,
    }, [run, more])

    run = Leaves("large", [(f"{CHANGES}/{number:04}.log", 8_000_000 if number % 2 else MOST_OF_A_FILE) for number in range(30)])
    judged("more bytes than the limit", {
        "it ends with 0": run.status == 0, "10 of 30 are left out": run.said == not_all(30, 10, 10, 10),
        "the first 20 are there": run.ends() == list(range(20)), "they are 100 MB": sum(run.sizes()) == MOST_IN_ALL,
    }, [run])

    # Each character an upload does not take, and what a runner would read as a command.
    marks = ['"', ":", "<", ">", "|", "*", "?", "\r", "\n", "\\"]
    names = [f"MARK{mark}{number}.log" for number, mark in enumerate(marks)] \
        + ["MARK\n::error::MARK.log", "MARK\r\n::add-mask::MARK\n", "MARK::error::MARK", "MARK same?.log", "MARK same*.log", "-MARK [é] $(x) `y`"]
    unreadable = "MARK\n::error::not readable.log"
    folders = ["attempt-", "attempt-1x", "attempt-MARK", "attempt-2\n::error::MARK", "attempt-1::error::MARK", "attempt--1"]
    run = Leaves("names", [(f"{CHANGES}/{name}", 100) for name in names + [unreadable]]
                 + [(f"mutants/{folder}/plan.log", 100) for folder in folders]
                 + [(f"{CHANGES}/link", "a link"), (f"{CHANGES}/pipe", "a pipe"), ("mutants/attempt-34/run.log", 100)])
    written = {re.sub(r'[":<>|*?\r\n\\]', "_", name) for name in names} | {"2-MARK same_.log"}
    judged("names with line ends and other characters", {
        "it ends with 0": run.status == 0, f"{len(names) + 1} of {len(names) + 2} are whole, and the unreadable one is left out":
            run.said == not_all(len(names) + 2, len(names) + 1, 0, 1),
        "each of the 10 characters is written as _": {Path(name).name for name in run.kept if "changes/" in name} == written,
        "two that are then the same are both there": len([name for name in run.kept if name.endswith("MARK same_.log")]) == 2,
        "only the folders of attempts are taken": {Path(name).parts[1] for name in run.kept} == {"attempt-1", "attempt-34"},
        "no name is printed": "MARK" not in run.printed and "::" not in run.printed and "readable" not in run.printed,
        "a file among the logs says why one was not copied": run.copying.is_file() and "denied" in run.copying.read_text(errors="replace"),
    }, [run])

    # What each check ends with, and whether checks.sh is to end with 0: 0 and 1 leave an output, 2 is a check that could
    # not be run, and 3 one that wrote none.
    lost = [(f"{CHANGES}/{number:03}.log", 100) for number in range(520)] + [(f"{CHANGES}/not readable.log", 100)]
    expected, seen = {}, []
    for statuses, wanted in (((0, 0), 0), ((1, 1), 0), ((2, 0), 1), ((0, 2), 1), ((0, 3), 1)):
        none, all_of_them = Leaves("status-none", [], statuses), Leaves("status-all", lost, statuses)
        seen.append(all_of_them)
        expected[f"{wanted} for checks that end with {statuses[0]} and {statuses[1]}, and nothing else is printed"] = \
            none.status == all_of_them.status == wanted and none.rest == all_of_them.rest and not none.said and len(all_of_them.said) == 1
    judged("the status", expected, seen[:1])
    if all(state == "pass" for _, state, _ in checks):
        shutil.rmtree(WORK / "z12")  # it holds the 100 MB
    return checks


COMMANDS = {"z1": z1, "z4": z4, "z7": z7, "z8": z8, "z9": z9, "z12": z12}


def main(argv):
    if not argv or argv[0] not in COMMANDS:
        sys.exit(__doc__)
    try:
        checks = COMMANDS[argv[0]](argv[1:])
    except Unknown as why:
        checks = [(argv[0], "unknown", str(why))]
    for name, state, seen in checks:
        print(f"{state:<8} {name}: {seen}")
    passed = sum(1 for _, state, _ in checks if state == "pass")
    print(f"{argv[0].upper()}: {passed} of {len(checks)} checks pass, {sum(1 for c in checks if c[1] == 'unknown')} unknown")
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
