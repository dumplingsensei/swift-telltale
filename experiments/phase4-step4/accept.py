#!/usr/bin/env python3
"""Step 4 of Phase 4: the expectations of ACCEPTANCE.md that are checked from kept files and small made packages.

    python3 experiments/phase4-step4/accept.py z1 [--repos <folder>]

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
"""
import json
import os
import re
import shutil
import subprocess
import sys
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
MAIN = """import Foundation
let files = CommandLine.arguments.dropFirst().map { [UInt8](FileManager.default.contents(atPath: $0)!) }
print(CommentsAlone.holds(before: files[0], after: files[1]) ? "yes" : "no")
"""


def the_rule(folder):
    """The rule of the tool, compiled by itself: a program that is given the two versions of a file."""
    (folder / "main.swift").write_text(MAIN)
    program = folder / "comments-alone"
    run(["swiftc", "-o", program, ROOT / "Sources" / "TelltaleCore" / "CommentsAlone.swift", folder / "main.swift"], folder)
    return program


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
    repos = Path(arguments[1]).expanduser().absolute() if arguments[:1] == ["--repos"] and len(arguments) == 2 else None
    if arguments and repos is None:
        sys.exit(__doc__)
    repos = repos or ROOT / ".work" / "repos"
    folder = WORK / "z1"
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    rows = [json.loads((one / "row.json").read_text(encoding="utf-8")) for one in sorted(ROWS.iterdir())]
    numbers = [row["row"] for row in rows]
    checks = [("the rows", "pass" if numbers == list(range(1, 25)) else "FAIL", f"{len(rows)} rows are kept, where 24 are to be")]
    rule = the_rule(folder)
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


COMMANDS = {"z1": z1}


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
