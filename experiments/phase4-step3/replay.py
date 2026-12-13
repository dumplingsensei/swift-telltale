#!/usr/bin/env python3
"""Step 3 of Phase 4: replays merged pull requests of three public packages, for the owner to sort.

    python3 experiments/phase4-step3/replay.py sample                   # uses the network, read-only
    python3 experiments/phase4-step3/replay.py sample --check
    swift build -c release -j 4 --product telltale
    python3 experiments/phase4-step3/replay.py run --pilot --tool <swift-mutator>
    python3 experiments/phase4-step3/replay.py run --tool <swift-mutator> [--row N]
    python3 experiments/phase4-step3/replay.py try <package> <pull request> --tool <swift-mutator>
    python3 experiments/phase4-step3/replay.py keep [--pilot]
    python3 experiments/phase4-step3/replay.py sheet
    python3 experiments/phase4-step3/replay.py tally
    python3 experiments/phase4-step3/replay.py check
    python3 experiments/phase4-step3/replay.py self-test

The rules are those of experiments/phase4-step3/ACCEPTANCE.md. Files that are kept are written under
experiments/phase4-step3/; scratch, the runs' outputs and their logs go under .work/phase4-step3/, which is not
committed. Everything this script starts gets TELLTALE_JOBS=4.

`sample` is the one command that uses the network. For each package it runs `git fetch origin` in its clone under
.work/repos/<name> (with gc and maintenance off; it sees that the clone's checked-out commit and `git status
--porcelain` are the same before and after, and stops if not), and reads from GitHub, through `gh` and read-only
calls to the three repositories alone: the default branch and its commit, the merged pull requests of the default
branch since 2025-06-08 (number, time of merging, base branch, merge commit, number of changed files) and, for each
pull request the rule comes to, the REST list of its files (name, status, and the previous name of a renamed file). It
applies the rule of "The sample" (apply_rule) and writes github/<package>.json (what GitHub answered, trimmed to
those fields, with the moment it was asked), sample.json (the rows, the moment the sample was made and each default
branch's commit), pilot.json (the 9th of each package) and left-out.json (each pull request the rule's "Head and
base" left out, with its reason). It refuses to write over a sample.json that is there. The order is by the time of
merging, latest first, and by number where two times are the same; the order of GitHub's list is not used. A pull
request is left out when the files that differ between its merge commit and the merge commit's first parent (`git
diff --no-renames`) are not the files GitHub lists, with a renamed file listed by its name and its previous name.
`sample --check` uses no network: it applies the rule to the kept answers and the local clones, and says whether that
gives the kept sample.json, pilot.json and left-out.json, byte for byte.

`run` runs the sample's rows one at a time (`--row N` one of them, `--pilot` the pilot's rows, in a folder of their
own) as "What is run" says. A row's project is a new clone of the clone under .work/repos/: `git clone --no-checkout
--no-hardlinks`, then a fetch from it of its remote-tracking refs (where the merge commits are), then the merge commit
checked out, detached; the clone under .work/repos/ is only read. action/checks.sh runs with
.build/release/telltale of this checkout (the workflow builds telltale with -c release; it refuses if that file is not
there or is older than a file under Sources/ or Package.swift), the mutation tool given with --tool, the first parent
as the base and a configuration with the package's test arguments and no "checks". It runs in a session of its own,
with a limit of 40 minutes from its start. At the limit, before anything is ended, the descendants of the script are
listed by parent (`ps`); they, the processes of its session and every process whose command line names the row's
folder or the scratch folder are stopped, listed again until nothing new is found, and ended; then they are looked for
again and ended until none is left (end_all). The same is done after a script that ended by itself, and, before the
error goes up, after anything that fails once the script is started. result.json records how many were ended and the
pids of any that could not be: then the row has no result and the run stops with a line that says so, and a row is
not started while a process of an earlier run of it is there. The moment each line of the script's standard output
arrives is noted, and each check's seconds are read from them. A row whose first fail-before.json names a test as failing without the
change, or counts fewer tests that passed with the change than tests with the change (tests.passedWithTheChange less
than tests.withTheChange; Addendum 1 of ACCEPTANCE.md), runs `telltale fail-before` a second time with the same base,
project and test arguments, a new work folder and a limit of 20 minutes, and records whether its output is the first's
byte for byte. result.json and row.json record whether the rule called for a second run and why, or that the rule
could not be read from the output (none, or a field missing or of another type): no second run is made then, and that
is not counted as none needed. Then the row's clone and work
folders are removed; its outputs and logs stay in .work/phase4-step3/<sample|pilot>/<NN>/, and result.json is written
there last. A row with a result.json is not run again; a row without one is started again from nothing. Before the
first run of anything, and after each run, the checked-out commit and `git status --porcelain` of each clone under
.work/repos/ are written to .work/phase4-step3/clones-before.json and clones-after.json (Y3); a row after which a
clone differs stops the run. One run goes at a time (a lock on .work/phase4-step3/lock).

`try` runs one pull request of Phase 0's sample that is in neither sample.json nor pilot.json, as a row is run, into
.work/phase4-step3/try/<name>-<number>/, with the merge commit Phase 0 recorded, and then what `keep` would keep of it
into kept/ there, saying what the scan would refuse. It writes nothing else.

`run` and `try` record in each row's result.json, for Y9 of Addendum 2, the SHA-256 of the mutation tool given and,
where that file lies inside a git checkout, the commit checked out there and the tracked files that differ from it
(`git status --porcelain`, untracked files aside), named relative to the checkout: no path of this machine.

`keep` copies each row's outputs into rows/<NN>/ (`--pilot`: pilot-rows/<NN>/): the receipt's files as the tool wrote
them, mutants.json, fail-before.json, fail-before-times.json, fail-before-second.json (the second run's output, if it
wrote one), and row.json, the counts of "What is counted by rule" for that row, with the script's last line and the
record of the mutation tool. It writes runs/clones.json, the records of Y3. It refuses, and writes nothing, if a row's
result.json is not the sample's row of that number (its number, package, pull request, merge commit or base), does not
say whether there is a receipt, or says there is one and receipt.md is not there; it says which row. Everything it
would write is made under .work/ first and scanned, and it refuses to keep anything if a file, or its name, holds a
path of this machine, an address of e-mail (a quoted local part too), the host's name (joined to other words by "-" or
"." too) or what looks like a token, whatever the case, read raw, with JSON's escapes read (an escaped slash, \\uXXXX)
and, for JSON, as JSON decodes it with every pair kept, so that a key given twice hides nothing: it names the file and
the field, and edits nothing, the script's last line and the clones' git status included.

`sheet` writes sheet.md, a table of the rows with only the fields "What the owner is given" names, and tallies.json,
the counts of "What is counted by rule", for all rows, for each package, and each of those without the rows the tool
was built against (those Phase 0's sample has). It writes neither unless the kept rows are exactly the sample's, each
in the folder of its number with a row.json that agrees with the sample's row, and the reason of each row without a
receipt is one of the rule's two as the run recorded it: the limit's words where the limit ended the script, or the
script's last line where it ended with 1.

`tally` reads sort.json and writes decision.json: the counts of the owner's answers over the rows covered, for all
and for each package, and which end of "What decides" applies. sort.json is the owner's answers, as JSON, with the
number of rows covered, m, which the owner names before reading the first receipt (Addendum 2 of ACCEPTANCE.md):

    {"rowsCovered": 24,
     "answers": [
      {"row": 1, "do": "act", "wrong": "no", "note": "Sources/Foo/Bar.swift:12, I would ask for a test"},
      {"row": 2, "do": "nothing", "wrong": "not looked", "note": ""}
    ]}

"rowsCovered" is a whole number from 12 to 24, and no more than the sample's rows. The rows covered are rows 1 to m,
with a receipt or without, and every count is of those m. "row" is a whole number, not true or false; "do" is one of
act, lean, nothing, unreadable; "wrong" one of yes, no, not looked; "note" is a string, and is not empty where "do" is
act or "wrong" is yes. A row without a receipt has no answer. It refuses what is malformed or not allowed: no
rowsCovered or one out of its bounds, a word that is not one of these, an answer without one of its two parts, an act
or a yes without a note, an answer for a row beyond m, for a row that has no receipt or is not in the sample, two
answers for one row, a key given twice in one object. A covered row with a receipt and no answer is not refused: the
sort is not complete, decision.json gives the counts of what was sorted, names the rows not sorted, and ends as the
first end does, recommending nothing. If no covered row has a receipt, no answer is right and "What decides" is applied
to the counts as they are. A tally that refuses leaves no decision.json, an earlier one included.

`check` judges Y1 to Y6 and Y9 from the files, each pass, fail or unknown with what was seen, and writes
runs/check.json. Unknown is never pass. Y3 is unknown unless the records from before the runs and from after each cover
all three clones. Y9 is pass where every row of the sample was run with one record of the mutation tool, in a checkout
at commit 29ed9407 with no tracked file but Package.resolved differing, and unknown otherwise, never fail. What check
writes is made of counts, the step's file names and the rule's words: no exception's text and no path; a judgement it
cannot make is unknown, with what could not be done. Y5 is judged last, and reads what is about to be written, so that
the file agrees with it. Y7 and Y8 are this script's self-test.

`self-test` needs no network and no real package. It runs the sample's rule on made-up answers, the sheet and tally
on made-up rows and answers, a stand-in for checks.sh that does not end and starts processes of its own (in a group,
in a session of its own, and one that leaves the script's tree), a process that cannot be ended, a run stopped and
started again, the second run of fail-before, keep on files and results that may not be kept, check on made-up steps,
the record of a made-up mutation tool and the lock, each in a temporary folder it removes. It prints each case and how many of how many are as they should be, and ends with 0 only if all
are.
"""
import argparse
import contextlib
import fcntl
import hashlib
import io
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STEP = ROOT / "experiments" / "phase4-step3"
WORK = ROOT / ".work" / "phase4-step3"
REPOS = ROOT / ".work" / "repos"
CHECKS = ROOT / "action" / "checks.sh"
TELLTALE = ROOT / ".build" / "release" / "telltale"
PHASE0_SAMPLE = ROOT / "experiments" / "phase0" / "sample.json"
PHASE0_RESULTS = ROOT / "experiments" / "phase0" / "results.jsonl"
STEP_RELATIVE = "experiments/phase4-step3"

PACKAGES = [
    {"repo": "apple/swift-argument-parser", "name": "swift-argument-parser", "testArguments": []},
    {"repo": "apple/swift-collections", "name": "swift-collections",
     "testArguments": ["--traits", "UnstableHashedContainers,UnstableContainersPreview,UnstableSortedCollections"]},
    {"repo": "swiftlang/swift-markdown", "name": "swift-markdown", "testArguments": []},
]
BY_REPO = {one["repo"]: one for one in PACKAGES}
SINCE = "2025-06-08"
PER_PACKAGE = 8
MAX_FILES = 10
LISTED_AT_MOST = 1000
STEP7 = {("apple/swift-argument-parser", number) for number in (977, 966, 964, 911, 908)}

LIMIT = 40 * 60
SECOND_LIMIT = 20 * 60
SLOW = 446                   # "how many rows took more than 446 seconds": more than 446 (Addendum 2), not 2400 / 5.38
SCREEN = 50                  # a receipt of more lines than this is more than a screen
REASON_LIMIT = "the checks did not end in 40 minutes"
JOBS = "4"

MUTANTS_LINE = re.compile(r"^telltale mutants (ended with status \d+|was not run)")
FAIL_BEFORE_LINE = re.compile(r"^telltale fail-before (ended with status \d+|was not run)")
RECEIPT_LINE = "The receipt is made."

DO = ("act", "lean", "nothing", "unreadable")
WRONG = ("yes", "no", "not looked")
COVERED_AT_LEAST = 12
PINNED_TOOL_COMMIT = "29ed9407"          # experiments/phase1-step2/REPORT.md
TOOL_MAY_DIFFER = {"Package.resolved"}   # Addendum 2, Y9
CLONES = tuple(one["name"] for one in PACKAGES)
FORBIDDEN_KEYS = {"title", "author", "login", "user", "name", "body", "email", "assignees", "reviewers"}


def dump(data):
    return json.dumps(data, indent=1, ensure_ascii=False) + "\n"


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def environment():
    env = dict(os.environ)
    env["TELLTALE_JOBS"] = JOBS
    return env


def git(folder, *arguments, check=True):
    done = subprocess.run(["git", *arguments], cwd=folder, capture_output=True, text=True, env=environment())
    if check and done.returncode != 0:
        raise GitFailed(f"git {' '.join(arguments[:3])} ended with {done.returncode}: {done.stderr.strip()[-300:]}")
    return done


class GitFailed(Exception):
    pass


class Layout:
    """Where the step's files are: this checkout's, or a temporary folder's in the self-test."""

    def __init__(self, step=STEP, work=WORK, repos=REPOS, root=ROOT):
        self.step, self.work, self.repos, self.root = Path(step), Path(work), Path(repos), Path(root)
        self.sample = self.step / "sample.json"
        self.pilot = self.step / "pilot.json"
        self.left_out = self.step / "left-out.json"
        self.github = self.step / "github"
        self.runs = self.step / "runs"
        self.sheet = self.step / "sheet.md"
        self.tallies = self.step / "tallies.json"
        self.sort = self.step / "sort.json"
        self.decision = self.step / "decision.json"

    def kept_rows(self, pilot=False):
        return self.step / ("pilot-rows" if pilot else "rows")

    def set_folder(self, pilot=False):
        return self.work / ("pilot" if pilot else "sample")

    def rows(self, pilot=False):
        data = json.loads((self.pilot if pilot else self.sample).read_text())
        return data["rows"]


def folder_name(row):
    return f"{row.get('row', row.get('pilot', 0)):02d}"


def label(row):
    if "row" in row:
        return f"row {row['row']}"
    if "pilot" in row:
        return f"pilot row {row['pilot']}"
    return "the try"


# ------------------------------------------------------------------------------------------------- what may not be kept

# SwiftPM's name of a manifest for one version of Swift, such as Package@swift-5.7.swift, has the form of an address of
# e-mail and is not one. It alone is set aside before the address is looked for, and only as a token of exactly that
# form: nothing joined to it before, and after it no letter, digit, "_", "-", "@", or "." with more of a name after it,
# so that Package@swift-5.7.swift.example.org is still read as an address. It is set aside as a space, so that the
# text on its two sides is not joined. Every other pattern reads it.
MANIFEST_NAME = re.compile(r"(?<![A-Za-z0-9._%+@-])Package@swift-\d+(\.\d+)*\.swift(?![A-Za-z0-9_@-]|\.[A-Za-z0-9-])")
ADDRESS = "an address of e-mail"
PRIVATE = [
    ("a path of this machine", re.compile(r"/Users/", re.I)),
    ("a path of this machine", re.compile(r"/Volumes/", re.I)),
    ("a path of this machine", re.compile(r"/private/", re.I)),
    ("a path of this machine", re.compile(r"/var/folders", re.I)),
    ("a path of this machine", re.compile(r"/opt/", re.I)),
    # The local part as RFC 5322 allows it unquoted, or quoted ("qa"@example.invalid).
    (ADDRESS, re.compile(r"(?:\"[^\"\r\n]*\"|[A-Za-z0-9._%+\-!#$&'*/=?^`{|}~]+)@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*"
                         r"\.[A-Za-z]{2,}", re.I)),
    ("what looks like a token", re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}")),
    ("what looks like a token", re.compile(r"github_pat_[A-Za-z0-9_]{20,}")),
]
UNICODE_ESCAPE = re.compile(r"\\u([0-9A-Fa-f]{4})")


def host_names():
    names = set()
    found = socket.gethostname()
    names |= {found, found.split(".")[0]}
    for key in ("ComputerName", "LocalHostName", "HostName"):
        try:
            done = subprocess.run(["scutil", "--get", key], capture_output=True, text=True, timeout=10)
            if done.returncode == 0:
                names.add(done.stdout.strip())
        except (OSError, subprocess.TimeoutExpired):
            pass
    return sorted(one for one in names if len(one) >= 3 and one.lower() not in ("localhost", "local"))


def private_patterns(extra_hosts=()):
    patterns = list(PRIVATE)
    for name in [*host_names(), *extra_hosts]:
        # Whatever the case, and with only a letter or a digit taken as more of a name: a host's name is often joined
        # to other words by "-" or "." (FIXTURE-HOST-build.log).
        patterns.append(("the host's name", re.compile(r"(?<![A-Za-z0-9])" + re.escape(name) + r"(?![A-Za-z0-9])", re.I)))
    return patterns


class Pairs(list):
    """An object of JSON as the pairs it was read as, in order, a key that is there twice twice."""


def json_pairs(text):
    """JSON read with every pair kept: an object is Pairs, so that a key given twice hides nothing from the scan."""
    return json.loads(text, object_pairs_hook=Pairs)


def strings_with_fields(value, field="$"):
    """Every string in a value read from JSON, its keys too, with the field it is at."""
    if isinstance(value, str):
        yield field, value
    elif isinstance(value, (dict, Pairs)):
        for key, one in (value.items() if isinstance(value, dict) else value):
            yield f"{field} (a key)", key
            yield from strings_with_fields(one, f"{field}.{key}")
    elif isinstance(value, list):
        for index, one in enumerate(value):
            yield from strings_with_fields(one, f"{field}[{index}]")


def with_escapes_read(line):
    """The line with JSON's escaped slash read as a slash and each \\uXXXX as the character it stands for."""
    return UNICODE_ESCAPE.sub(lambda found: chr(int(found.group(1), 16)), line.replace("\\/", "/"))


def private_hits_in_text(text, shown_as, patterns, as_json=False):
    """(file, field, what) for each piece of the text that may not be kept. The text itself is not given."""
    hits = set()
    pieces = [("the file's name", shown_as)]
    for number, line in enumerate(text.splitlines(), 1):
        pieces.append((f"line {number}", line))
        pieces.append((f"line {number}, with JSON's escapes read", with_escapes_read(line)))
    if as_json:
        try:
            pieces += list(strings_with_fields(json_pairs(text)))
        except ValueError:
            hits.add((shown_as, "the file", "text that is not JSON, as its name says it is"))
    for field, piece in pieces:
        for what, pattern in patterns:
            if pattern.search(MANIFEST_NAME.sub(" ", piece) if what == ADDRESS else piece):
                hits.add((shown_as, field, what))
    return hits


def private_hits_in_file(path, shown_as, patterns):
    """(file, field, what) for each piece of text in the file, and its name, that may not be kept."""
    try:
        text = path.read_bytes().decode("utf-8")
    except UnicodeDecodeError:
        return sorted({(shown_as, "the file", "text that is not UTF-8, which is not kept")}
                      | private_hits_in_text("", shown_as, patterns))
    except OSError:
        return [(shown_as, "the file", "a file that could not be read, which is not kept")]
    return sorted(private_hits_in_text(text, shown_as, patterns, as_json=path.suffix in (".json", ".sarif")))


def private_hits(folder, patterns, skip=()):
    """The hits of every file under the folder. skip: names, or paths relative to the folder, that are not read."""
    hits = []
    for path in sorted(Path(folder).rglob("*")):
        relative = str(path.relative_to(folder))
        if path.is_file() and path.name not in skip and relative not in skip and "__pycache__" not in path.parts:
            hits += private_hits_in_file(path, relative, patterns)
    return hits


# ---------------------------------------------------------------------------------------------------------- the sample


class Unavailable(Exception):
    """The merge commit cannot be compared with its first parent in the clone."""


def phase0_index():
    """(package, number) -> Phase 0's category, for every pull request of Phase 0's sample."""
    categories = {}
    for line in PHASE0_RESULTS.read_text().splitlines():
        if line.strip():
            record = json.loads(line)
            categories[(record["repo"], record["pr"])] = record.get("category")
    return {(entry["repo"], entry["pr"]): categories.get((entry["repo"], entry["pr"]))
            for entry in json.loads(PHASE0_SAMPLE.read_text())}


def git_diff_of(repos):
    """For the rule: the merge commit's first parent, the files that differ between the two (no renames), and how many
    parents the merge commit has, read from the clone under .work/repos/."""
    def diff_of(repo, merge):
        folder = Path(repos) / BY_REPO[repo]["name"]
        if git(folder, "cat-file", "-e", f"{merge}^{{commit}}", check=False).returncode != 0:
            raise Unavailable("the merge commit is not in the clone after a fetch")
        parents = git(folder, "rev-list", "--parents", "-n", "1", merge).stdout.split()[1:]
        if not parents:
            raise Unavailable("the merge commit has no parent")
        names = git(folder, "-c", "core.quotePath=false", "diff", "--no-renames", "--no-ext-diff", "--name-only", "-z",
                    parents[0], merge).stdout.split("\0")
        return parents[0], sorted(one for one in names if one), len(parents)
    return diff_of


def github_paths(files):
    paths = set()
    for one in files:
        paths.add(one["filename"])
        if one.get("status") == "renamed" and one.get("previous_filename"):
            paths.add(one["previous_filename"])
    return paths


def apply_rule(answers, diff_of, fetch_files=None):
    """The rule of "The sample". answers: package -> what GitHub answered. Returns (taken, left out): for each package
    the pull requests the rule takes, latest first, at most PER_PACKAGE + 1 (the last is the pilot), and those that
    "Head and base" left out. fetch_files(package, number) is asked for a pull request whose files are not in its
    answer; without it, such a pull request is an error."""
    taken, left_out = {}, []
    for package in PACKAGES:
        repo = package["repo"]
        answer = answers[repo]
        taken[repo] = []
        ordered = sorted(answer["pullRequests"], key=lambda one: (one["mergedAt"], one["number"]), reverse=True)
        for pull in ordered:
            if len(taken[repo]) == PER_PACKAGE + 1:
                break
            if pull["baseRefName"] != answer["defaultBranch"] or pull["mergedAt"][:10] < SINCE:
                continue
            if pull["changedFiles"] > MAX_FILES:
                continue
            if pull.get("files") is None:
                if fetch_files is None:
                    raise RuntimeError(f"{repo}: the answer for pull request {pull['number']} holds no list of its "
                                       f"files, which the rule reads")
                pull["files"] = fetch_files(repo, pull["number"])
            files = pull["files"]
            if len(files) > MAX_FILES:
                continue
            if not any(one["filename"].startswith("Sources/") and one["filename"].endswith(".swift") for one in files):
                continue
            base = {"package": repo, "pullRequest": pull["number"], "merged": pull["mergedAt"][:10],
                    "mergeCommit": pull.get("mergeCommit")}
            if not pull.get("mergeCommit"):
                left_out.append({**base, "firstParent": None, "reason": "GitHub gives no merge commit"})
                continue
            try:
                parent, paths, parents = diff_of(repo, pull["mergeCommit"])
            except Unavailable as why:
                left_out.append({**base, "firstParent": None, "reason": str(why)})
                continue
            listed = github_paths(files)
            if set(paths) != listed:
                reason = ("the merge commit and its first parent do not differ: the change had landed before" if not paths
                          else "the files that differ between the merge commit and its first parent are not the files "
                               "GitHub lists")
                left_out.append({**base, "firstParent": parent, "mergeCommitParents": parents, "reason": reason,
                                 "onlyInGit": sorted(set(paths) - listed), "onlyOnGitHub": sorted(listed - set(paths))})
                continue
            taken[repo].append({**base, "firstParent": parent, "changedFiles": len(files)})
    return taken, left_out


def with_marks(entry, phase0):
    key = (entry["package"], entry["pullRequest"])
    return {**entry, "phase0": {"inSample": key in phase0, "category": phase0.get(key)},
            "replayedInPhase3Step7": key in STEP7}


def interleave(taken, phase0):
    rows, pilot = [], []
    for index in range(PER_PACKAGE):
        for package in PACKAGES:
            if index < len(taken[package["repo"]]):
                rows.append({"row": len(rows) + 1, **with_marks(taken[package["repo"]][index], phase0)})
    for package in PACKAGES:
        if len(taken[package["repo"]]) > PER_PACKAGE:
            pilot.append({"pilot": len(pilot) + 1, **with_marks(taken[package["repo"]][PER_PACKAGE], phase0)})
    return rows, pilot


def render_sample(answers, taken, left_out, phase0):
    rows, pilot = interleave(taken, phase0)
    made = max(answer["asked"] for answer in answers.values())
    packages = [{"package": one["repo"], "defaultBranch": answers[one["repo"]]["defaultBranch"],
                 "defaultBranchCommit": answers[one["repo"]]["defaultBranchCommit"],
                 "rows": sum(1 for row in rows if row["package"] == one["repo"])} for one in PACKAGES]
    rule = f"{STEP_RELATIVE}/ACCEPTANCE.md, The sample"
    return {
        "sample.json": dump({"made": made, "rule": rule, "packages": packages, "rows": rows}),
        "pilot.json": dump({"made": made, "rule": rule + ": the 9th of each package", "rows": pilot}),
        "left-out.json": dump({"made": made, "rule": rule + ": Head and base", "leftOut": left_out}),
    }


def render_answer(answer):
    """github/<package>.json: what GitHub answered, trimmed to what the rule reads, latest first."""
    pulls = sorted(answer["pullRequests"], key=lambda one: (one["mergedAt"], one["number"]), reverse=True)
    return dump({**answer, "pullRequests": pulls})


def clone_state(folder):
    head = git(folder, "rev-parse", "HEAD").stdout.strip()
    status = git(folder, "--no-optional-locks", "status", "--porcelain").stdout
    return {"head": head, "status": status}


def clone_states(repos):
    return {path.name: clone_state(path) for path in sorted(Path(repos).iterdir()) if (path / ".git").exists()}


def gh(*arguments):
    done = subprocess.run(["gh", *arguments], capture_output=True, text=True)
    if done.returncode != 0:
        raise SystemExit(f"gh {' '.join(arguments[:4])} ended with {done.returncode}: {done.stderr.strip()[-300:]}")
    return done.stdout


def fetch_files_from_github(repo, number):
    lines = gh("api", "--method", "GET", "--paginate", f"repos/{repo}/pulls/{number}/files?per_page=100",
               "--jq", ".[] | {filename, status, previous_filename}").splitlines()
    files = []
    for line in lines:
        one = json.loads(line)
        files.append({key: one[key] for key in ("filename", "status", "previous_filename") if one.get(key) is not None})
    return files


def sample(layout):
    if layout.sample.exists():
        print(f"{layout.sample.relative_to(layout.root)} is there already, and is not changed once made. "
              f"`sample --check` applies the rule to it again.")
        return 1
    answers = {}
    for package in PACKAGES:
        repo, folder = package["repo"], layout.repos / package["name"]
        before = clone_state(folder)
        git(folder, "-c", "gc.auto=0", "-c", "maintenance.auto=false", "fetch", "--quiet", "origin")
        after = clone_state(folder)
        if before != after:
            print(f"The clone of {repo} is not as it was after `git fetch origin`: nothing is written.")
            return 1
        default = json.loads(gh("repo", "view", repo, "--json", "defaultBranchRef"))["defaultBranchRef"]["name"]
        asked = now()
        listed = json.loads(gh("pr", "list", "-R", repo, "--state", "merged", "--base", default,
                               "--search", f"merged:>={SINCE}", "--limit", str(LISTED_AT_MOST),
                               "--json", "number,mergedAt,baseRefName,mergeCommit,changedFiles"))
        if len(listed) >= LISTED_AT_MOST:
            print(f"{repo}: GitHub listed {len(listed)} pull requests, the most it gives: some may be missing.")
            return 1
        commit = gh("api", "--method", "GET", f"repos/{repo}/branches/{default}", "--jq", ".commit.sha").strip()
        fetched = git(folder, "rev-parse", f"refs/remotes/origin/{default}", check=False).stdout.strip() or None
        answers[repo] = {
            "package": repo, "asked": asked, "defaultBranch": default, "defaultBranchCommit": commit,
            "defaultBranchCommitInTheClone": fetched,
            "pullRequests": [{"number": one["number"], "mergedAt": one["mergedAt"], "baseRefName": one["baseRefName"],
                              "mergeCommit": (one.get("mergeCommit") or {}).get("oid"),
                              "changedFiles": one["changedFiles"]} for one in listed],
        }
    taken, left_out = apply_rule(answers, git_diff_of(layout.repos), fetch_files_from_github)
    texts = render_sample(answers, taken, left_out, phase0_index())
    for package in PACKAGES:
        texts[f"github/{package['name']}.json"] = render_answer(answers[package["repo"]])
    with tempfile.TemporaryDirectory(prefix="telltale-sample-") as scratch:
        for name, text in texts.items():
            (Path(scratch) / name).parent.mkdir(parents=True, exist_ok=True)
            (Path(scratch) / name).write_text(text)
        hits = private_hits(scratch, private_patterns())
        if hits:
            print("Not written: what would be kept holds what may not be:")
            for hit in hits:
                print(f"  {hit[0]}, {hit[1]}: {hit[2]}")
            return 1
        for name in texts:
            target = layout.step / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(Path(scratch) / name, target)
    rows = json.loads(texts["sample.json"])["rows"]
    for package in PACKAGES:
        mine = [row for row in rows if row["package"] == package["repo"]]
        print(f"{package['repo']}: {len(mine)} rows, pull requests {', '.join(str(row['pullRequest']) for row in mine)}")
    print(f"{len(rows)} rows; pilot: " + ", ".join(f"{one['package']} {one['pullRequest']}"
                                                   for one in json.loads(texts["pilot.json"])["rows"]))
    print(f"Left out by Head and base: {len(left_out)}")
    for one in left_out:
        print(f"  {one['package']} {one['pullRequest']}: {one['reason']}")
    return 0


def sample_check(layout):
    answers = {}
    for package in PACKAGES:
        path = layout.github / f"{package['name']}.json"
        if not path.is_file():
            print(f"{path.relative_to(layout.root)} is not there: the rule cannot be applied again.")
            return 1
        answers[package["repo"]] = json.loads(path.read_text())
    try:
        taken, left_out = apply_rule(answers, git_diff_of(layout.repos))
    except (RuntimeError, GitFailed) as why:
        print(f"The rule could not be applied again: {why}")
        return 1
    texts = render_sample(answers, taken, left_out, phase0_index())
    same = 0
    for name, text in texts.items():
        path = layout.step / name
        alike = path.is_file() and path.read_text() == text
        same += alike
        print(f"{name}: {'the same, byte for byte' if alike else 'NOT what the rule gives'}")
    print(f"{same} of {len(texts)} files are what the rule gives with no network.")
    return 0 if same == len(texts) else 1


# --------------------------------------------------------------------------------------------------------- processes


def process_table():
    """pid -> (parent's pid, state, command line) of every process, from `ps`, zombies aside."""
    listed = subprocess.run(["ps", "-axww", "-o", "pid=,ppid=,stat=,command="], capture_output=True, text=True,
                            errors="replace").stdout.split("\n")
    table = {}
    for line in listed:
        parts = line.split(None, 3)
        if len(parts) < 3 or not parts[0].isdigit() or not parts[1].isdigit() or parts[2].startswith("Z"):
            continue
        table[int(parts[0])] = (int(parts[1]), parts[2], parts[3] if len(parts) > 3 else "")
    return table


def own_line(table):
    """This process and those it was started by: never ended here."""
    mine, pid = set(), os.getpid()
    while pid > 1 and pid not in mine:
        mine.add(pid)
        pid = table.get(pid, (1,))[0]
    return mine


def names_a_folder(command, marks):
    return any(re.search(re.escape(str(mark)) + r"(?=/|\s|$)", command) for mark in marks)


def session_members(session, table=None):
    """The processes of a session that are not zombies."""
    members = []
    for pid in (table if table is not None else process_table()):
        try:
            if os.getsid(pid) == session:
                members.append(pid)
        except OSError:
            pass
    return members


def to_end(root, marks, known=(), table=None, include_root=True):
    """What is to be ended of what a script started: the script (root) if it is there and not yet reaped
    (include_root: once it is reaped its number may be another process's), the processes of its session,
    those whose command line names one of the folders in marks, and every descendant of any of these or of a process
    in known, by parent. Zombies and this process's own line aside."""
    table = process_table() if table is None else table
    found = {pid for pid in ((root,) if include_root else ()) + tuple(known) if pid in table}
    found |= set(session_members(root, table))
    found |= {pid for pid, (_, _, command) in table.items() if marks and names_a_folder(command, marks)}
    children = {}
    for pid, (parent, _, _) in table.items():
        children.setdefault(parent, []).append(pid)
    waiting = list(found | {pid for pid in known})
    while waiting:
        for child in children.get(waiting.pop(), []):
            if child not in found:
                found.add(child)
                waiting.append(child)
    return found - own_line(table)


class LeftRunning(Exception):
    pass


def end_all(process, marks=(), wait=60, kill=os.kill):
    """Ends the script and all it started: first the descendants of the script, listed by parent while it is still
    there, the processes of its session and those whose command line names one of the folders in marks are stopped
    (SIGSTOP), and listed again until nothing new is found, so that none can start another unseen; then all are ended
    (SIGKILL). Afterwards they are looked for again, the folders' names too, and ended, until none is left or `wait`
    seconds have gone. Returns {"ended": how many were ended, "left": the pids still there}."""
    root = process.pid
    deadline = time.monotonic() + wait
    stopped = set()
    while time.monotonic() < deadline:
        new = to_end(root, marks, stopped, include_root=process.poll() is None) - stopped
        if not new:
            break
        for pid in new:
            try:
                kill(pid, signal.SIGSTOP)
            except (ProcessLookupError, PermissionError):
                pass
            stopped.add(pid)
    ended = set()
    found = set(stopped)
    while True:
        for pid in found:
            try:
                kill(pid, signal.SIGKILL)
                ended.add(pid)
            except ProcessLookupError:
                pass
            except PermissionError:
                pass
        try:
            process.wait(timeout=0.5)
        except subprocess.TimeoutExpired:
            pass
        found = to_end(root, marks, found, include_root=process.poll() is None)
        if not found or time.monotonic() > deadline:
            break
    if process.poll() is None and root not in found:
        process.wait()
    return {"ended": len(ended), "left": sorted(found)}


def run_limited(command, cwd, limit, stdout_log, stderr_log, started=None, marks=(), kill=os.kill, wait=60):
    """Runs the command in a session of its own, noting the moment each line of its standard output arrives, and at
    the limit ends it and all it started (end_all; marks: the folders whose name in a command line marks a process as
    the row's). Whatever fails after it is started, it and what it started are ended before the error goes up.
    Returns its status (None at the limit), whether the limit ended it, its seconds, its lines [(seconds, text)], how
    many processes were ended and the pids of any that could not be."""
    lines = []
    begin = time.monotonic()
    with open(stderr_log, "wb") as errors:
        process = subprocess.Popen(command, cwd=cwd, env=environment(), stdin=subprocess.DEVNULL,
                                   stdout=subprocess.PIPE, stderr=errors, start_new_session=True)
    ending = None
    try:
        if started:
            started(process.pid)

        def read():
            with open(stdout_log, "wb") as written:
                for raw in iter(process.stdout.readline, b""):
                    lines.append((round(time.monotonic() - begin, 3), raw.decode("utf-8", "replace").rstrip("\n")))
                    written.write(raw)
                    written.flush()

        reader = threading.Thread(target=read, daemon=True)
        reader.start()
        at_limit = False
        try:
            status = process.wait(timeout=limit)
        except subprocess.TimeoutExpired:
            at_limit, status = True, None
        seconds = round(time.monotonic() - begin, 3)
        ending = end_all(process, marks, wait=wait, kill=kill)
    finally:
        if ending is None:
            left = end_all(process, marks, wait=wait, kill=kill)["left"]
            if left:
                print(f"After an error, {len(left)} processes the script started could not be ended: {left}",
                      file=sys.stderr, flush=True)
    reader.join(timeout=30)
    # A process outside the session that still holds the pipe keeps the reader waiting. Closing the pipe under it
    # would wait for it too, so it is left to the reader, which ends with this process.
    if not reader.is_alive():
        process.stdout.close()
    return {"status": status, "endedAtLimit": at_limit, "seconds": seconds, "lines": list(lines),
            "processesEnded": ending["ended"], "processesLeft": ending["left"]}


# ------------------------------------------------------------------------------------------------------------- a row


class Settings:
    """What a run uses: this checkout's, or stand-ins in the self-test."""

    def __init__(self, telltale, tool, checks=CHECKS, limit=LIMIT, second_limit=SECOND_LIMIT, make_clone=None,
                 watch=REPOS, tool_record=None, kill=os.kill, end_wait=60):
        self.telltale, self.tool, self.checks = Path(telltale), Path(tool) if tool else None, Path(checks)
        self.limit, self.second_limit = limit, second_limit
        self.make_clone = make_clone or make_clone_from(REPOS)
        self.watch = Path(watch) if watch else None
        self.tool_record = tool_record
        self.kill, self.end_wait = kill, end_wait


def tool_record(tool):
    """Y9 of Addendum 2: the SHA-256 of the mutation tool given and, where that file lies inside a git checkout, the
    commit checked out there and the tracked files that differ from it (`git status --porcelain`, tracked files only),
    named relative to the checkout. It holds no path of this machine."""
    path = Path(tool).resolve()
    digest = hashlib.sha256()
    with open(path, "rb") as read:
        for block in iter(lambda: read.read(1 << 20), b""):
            digest.update(block)
    record = {"sha256": digest.hexdigest(), "checkout": None}
    top = git(path.parent, "rev-parse", "--show-toplevel", check=False)
    if top.returncode != 0 or not top.stdout.strip():
        record["seen"] = "the file lies in no git checkout"
        return record
    folder = Path(top.stdout.strip())
    commit = git(folder, "rev-parse", "--verify", "HEAD", check=False)
    status = git(folder, "--no-optional-locks", "-c", "core.quotePath=false", "status", "--porcelain=v1", "-z",
                 "--untracked-files=no", check=False)
    differ = None
    if status.returncode == 0:
        differ, entries = [], status.stdout.split("\0")
        index = 0
        while index < len(entries):
            entry = entries[index]
            index += 1
            if len(entry) < 4:
                continue
            differ.append(entry[3:])
            if entry[0] in "RC":          # a rename or a copy: the next entry is the name it had
                if index < len(entries) and entries[index]:
                    differ.append(entries[index])
                index += 1
        differ = sorted(set(differ))
    record["checkout"] = {"commit": commit.stdout.strip() if commit.returncode == 0 else None,
                          "trackedFilesThatDiffer": differ}
    return record


class CloneFailed(Exception):
    pass


def make_clone_from(repos):
    def make_clone(row, project):
        source = Path(repos) / BY_REPO[row["package"]]["name"]
        merge, parent = row["mergeCommit"], row["firstParent"]
        try:
            git(project.parent, "clone", "--quiet", "--no-checkout", "--no-hardlinks", str(source), str(project))
            git(project, "fetch", "--quiet", "--no-tags", "origin", "+refs/remotes/origin/*:refs/remotes/source/*")
            git(project, "-c", "advice.detachedHead=false", "checkout", "--quiet", "--detach", merge)
            head = git(project, "rev-parse", "HEAD").stdout.strip()
            first = git(project, "rev-parse", f"{merge}^1").stdout.strip()
            status = git(project, "status", "--porcelain").stdout
        except GitFailed as why:
            raise CloneFailed(str(why))
        if head != merge or first != parent or status:
            raise CloneFailed(f"the clone is not the merge commit with its first parent and nothing changed "
                              f"(HEAD {head[:9]}, first parent {first[:9]}, {len(status.splitlines())} lines of status)")
    return make_clone


def check_seconds(lines):
    def at(match):
        for seconds, text in lines:
            if match(text):
                return seconds
        return None
    mutants = at(lambda text: MUTANTS_LINE.match(text))
    fail_before = at(lambda text: FAIL_BEFORE_LINE.match(text))
    receipt = at(lambda text: text == RECEIPT_LINE)
    return {"mutants": mutants,
            "failBefore": round(fail_before - mutants, 3) if None not in (fail_before, mutants) else None,
            "receipt": round(receipt - fail_before, 3) if None not in (receipt, fail_before) else None}


def tests_named(fail_before):
    """The tests a fail-before.json names as failing. Its only list of tests is failWithoutIt: of a run with the change
    it gives counts and no names. An output without that list, or with one of another type, names none here;
    second_run_rule says where that is so."""
    tests = fail_before.get("tests") if isinstance(fail_before, dict) else None
    names = tests.get("failWithoutIt") if isinstance(tests, dict) else None
    return list(names) if isinstance(names, list) else []


def whole_number(value):
    return isinstance(value, int) and not isinstance(value, bool)


def second_run_rule(fail_before):
    """Whether fail-before runs a second time, by Addendum 1 of ACCEPTANCE.md: where the first fail-before.json names
    a test as failing without the change (tests.failWithoutIt), or where its count of tests that passed with the change
    is less than its count of tests with the change (tests.passedWithTheChange < tests.withTheChange). Returns
    {"runsAgain": True, False or None, "why": text}. None is where the rule could not be read from the output: there is
    none, or a field it reads is missing or of another type, and neither part that could be read calls for a second
    run. It is not taken for False."""
    if not isinstance(fail_before, dict):
        why = ("the first run wrote no fail-before.json that could be read" if fail_before is None
               else "the first fail-before.json is not an object")
        return {"runsAgain": None, "why": f"the rule could not be read from the output: {why}"}
    tests = fail_before.get("tests")
    if not isinstance(tests, dict):
        return {"runsAgain": None, "why": "the rule could not be read from the output: tests is "
                                          + ("missing" if tests is None else "not an object")}
    calls, problems, reads = [], [], []
    names = tests.get("failWithoutIt")
    if isinstance(names, list):
        if names:
            calls.append(f"it names {len(names)} test{'' if len(names) == 1 else 's'} as failing without the change")
        else:
            reads.append("it names no test as failing without the change")
    else:
        problems.append("tests.failWithoutIt is " + ("missing" if names is None else "not a list"))
    counted, passed = tests.get("withTheChange"), tests.get("passedWithTheChange")
    if whole_number(counted) and whole_number(passed):
        if passed < counted:
            calls.append(f"{passed} of {counted} tests passed with the change")
        else:
            reads.append(f"{passed} of {counted} tests passed with the change")
    for key, value in (("withTheChange", counted), ("passedWithTheChange", passed)):
        if not whole_number(value):
            problems.append(f"tests.{key} is " + ("missing" if value is None else "not a whole number"))
    unread = f"; the rule could not be read from the rest of the output: {', '.join(problems)}" if problems else ""
    if calls:
        return {"runsAgain": True, "why": "; ".join(calls) + unread}
    if problems:
        return {"runsAgain": None, "why": f"the rule could not be read from the output: {', '.join(problems)}"
                                          + (f"; {'; '.join(reads)}" if reads else "")}
    return {"runsAgain": False, "why": "; ".join(reads)}


def read_json(path):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return None


def watched_problem(settings, before_file):
    if settings.watch is None or not before_file.is_file():
        return None
    before, after = json.loads(before_file.read_text()), clone_states(settings.watch)
    changed = sorted(name for name in set(before) | set(after) if before.get(name) != after.get(name))
    return f"the clones {', '.join(changed)} under .work/repos/ are not as they were before the runs" if changed else None


def leftover_problem(folder, scratch):
    """Whether a process of an earlier run of the row is still there: of the session noted, or one whose command line
    names the row's folder or the scratch folder."""
    table = process_table()
    session = (read_json(folder / "session.json") or {}).get("session") if folder.exists() else None
    found = set(session_members(session, table)) if whole_number(session) else set()
    found |= {pid for pid, (_, _, command) in table.items() if names_a_folder(command, (folder, scratch))}
    found -= own_line(table)
    if found:
        return (f"{len(found)} processes of an earlier run of {folder.name} are still there ({sorted(found)[:10]}): "
                f"end them before the row is started again")
    return None


def stop_if_left(name, ran, folder):
    """A row after which processes are left that could not be ended has no result: left.json records how many were
    ended and which are left, and the run stops."""
    if ran["processesLeft"]:
        (folder / "left.json").write_text(dump({"of": name, "processesEnded": ran["processesEnded"],
                                                "processesLeft": ran["processesLeft"], "when": now()}))
        raise LeftRunning(f"{len(ran['processesLeft'])} processes that {name} of {folder.name} started could not be "
                          f"ended ({ran['processesLeft'][:10]}): the next row is not started while they may be running")


def run_row(row, folder, settings, scratch, test_arguments, before_file=None):
    """Runs one row into its folder. Returns its result, or the one there already."""
    result_file = folder / "result.json"
    if result_file.is_file():
        return read_json(result_file), False
    problem = leftover_problem(folder, scratch)
    if problem:
        raise LeftRunning(problem)
    shutil.rmtree(folder, ignore_errors=True)
    shutil.rmtree(scratch, ignore_errors=True)
    (folder / "out").mkdir(parents=True)
    scratch.mkdir(parents=True)
    project = scratch / "project"
    result = {"package": row["package"], "pullRequest": row["pullRequest"], "mergeCommit": row["mergeCommit"],
              "firstParent": row["firstParent"], "testArguments": test_arguments, "started": now(),
              "mutationTool": settings.tool_record}
    for key in ("row", "pilot"):
        if key in row:
            result[key] = row[key]
    begin = time.monotonic()
    try:
        try:
            settings.make_clone(row, project)
        except CloneFailed as why:
            result.update({"receipt": False, "status": None, "endedAtLimit": False, "seconds": None, "lines": [],
                           "reason": f"the row's clone could not be made: {why}",
                           "secondRule": second_run_rule(None), "second": None})
        else:
            configuration = folder / "configuration.json"
            configuration.write_text(dump({"testArguments": test_arguments}))
            marks = (folder, scratch)

            def note_session(pid):
                (folder / "session.json").write_text(dump({"session": pid}))

            first = run_limited(["bash", str(settings.checks), str(settings.telltale),
                                 str(settings.tool) if settings.tool else "", str(project), row["firstParent"],
                                 str(configuration), str(folder / "out"), str(scratch / "work")],
                                scratch, settings.limit, folder / "script.out", folder / "script.err", note_session,
                                marks, settings.kill, settings.end_wait)
            stop_if_left("the script", first, folder)
            result.update({key: first[key] for key in ("status", "endedAtLimit", "seconds", "lines", "processesEnded",
                                                       "processesLeft")})
            result["checkSeconds"] = check_seconds(first["lines"])
            last = first["lines"][-1][1].strip() if first["lines"] else ""
            if first["endedAtLimit"]:
                result.update({"receipt": False, "reason": REASON_LIMIT})
            elif first["status"] == 0 and (folder / "out" / "receipt" / "receipt.md").is_file():
                result.update({"receipt": True, "reason": None})
            elif first["status"] == 1:
                result.update({"receipt": False, "reason": last or "the script ended with status 1 and printed nothing"})
            else:
                result.update({"receipt": False,
                               "reason": f"the script ended with status {first['status']}, which the rule does not name"
                                         + (f"; its last line: {last}" if last else "")})
            rule = second_run_rule(read_json(folder / "out" / "fail-before.json"))
            result["secondRule"] = rule
            result["second"] = None
            if rule["runsAgain"]:
                second_folder = folder / "second"
                second_folder.mkdir()
                command = [str(settings.telltale), "fail-before", "--base", row["firstParent"], "--project",
                           str(project), "--work", str(scratch / "second-work"), "--out",
                           str(second_folder / "fail-before.json"), "--times",
                           str(second_folder / "fail-before-times.json")]
                if test_arguments:
                    command += ["--", *test_arguments]
                second = run_limited(command, scratch, settings.second_limit, second_folder / "log.txt",
                                     second_folder / "errors.txt", note_session, marks, settings.kill,
                                     settings.end_wait)
                stop_if_left("the second fail-before", second, folder)
                output = second_folder / "fail-before.json"
                wrote = output.is_file() and output.stat().st_size > 0
                result["second"] = {
                    "ran": True, "status": second["status"], "endedInItsLimit": not second["endedAtLimit"],
                    "seconds": second["seconds"], "wroteOutput": wrote,
                    "sameBytes": (output.read_bytes() == (folder / "out" / "fail-before.json").read_bytes())
                    if wrote and not second["endedAtLimit"] else None,
                    "processesEnded": second["processesEnded"], "processesLeft": second["processesLeft"]}
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    result["harnessSeconds"] = round(time.monotonic() - begin, 3)
    if before_file is not None:
        result["clonesProblem"] = watched_problem(settings, before_file)
    partial = folder / "result.json.partial"
    partial.write_text(dump(result))
    partial.rename(result_file)
    return result, True


def describe(row, result):
    where = f"{label(row)} ({row['package']} pull request {row['pullRequest']})"
    if result.get("receipt"):
        return f"{where}: receipt, script {result['seconds']} s"
    return f"{where}: no receipt, {result.get('reason')}" + (f", script {result['seconds']} s" if result.get("seconds") else "")


def run_rows(rows, set_folder, settings, layout, interrupt_after=None):
    """Runs the rows that have no result, one at a time. Returns 0, or 1 if a clone changed or a row left processes
    that could not be ended (or found some of an earlier run): the next row is not started then."""
    layout.work.mkdir(parents=True, exist_ok=True)
    before = layout.work / "clones-before.json"
    if settings.watch is not None and not before.is_file():
        before.write_text(dump(clone_states(settings.watch)))
    try:
        for row in rows:
            test_arguments = BY_REPO.get(row["package"], {}).get("testArguments", [])
            try:
                result, ran = run_row(row, set_folder / folder_name(row), settings, layout.work / "scratch",
                                      test_arguments, before if settings.watch is not None else None)
            except LeftRunning as why:
                print(f"Stopped at {label(row)}: {why}.", flush=True)
                return 1
            print(("ran " if ran else "had a result already, not run again: ") + describe(row, result), flush=True)
            if ran and result.get("clonesProblem"):
                print(f"Stopped: {result['clonesProblem']}.")
                return 1
    finally:
        if settings.watch is not None:
            (layout.work / "clones-after.json").write_text(dump(clone_states(settings.watch)))
    return 0


def telltale_problem(telltale):
    shown = "swift build -c release -j 4 --product telltale"
    if not telltale.is_file():
        return f"telltale is not built at .build/release/telltale: run `{shown}` first."
    sources = [path for path in (ROOT / "Sources").rglob("*") if path.is_file()] + [ROOT / "Package.swift"]
    if telltale.stat().st_mtime < max(path.stat().st_mtime for path in sources):
        return f".build/release/telltale is older than a file under Sources/ or Package.swift: run `{shown}` first."
    return None


def describe_tool(record):
    if record is None:
        return "none recorded"
    checkout = record.get("checkout")
    if not checkout:
        return f"SHA-256 {record['sha256'][:12]}, in no git checkout"
    differ = checkout.get("trackedFilesThatDiffer")
    return (f"SHA-256 {record['sha256'][:12]}, in a checkout of commit {str(checkout.get('commit'))[:9]}, tracked files "
            f"that differ: " + ("not read" if differ is None else ", ".join(differ) or "none"))


def tool_problem(tool):
    if not tool:
        return "give the mutation tool with --tool <swift-mutator> (experiments/phase1-step2/REPORT.md)."
    if not (Path(tool).is_file() and os.access(tool, os.X_OK)):
        return "the --tool given is not an executable file."
    return None


def take_lock(layout):
    layout.work.mkdir(parents=True, exist_ok=True)
    held = open(layout.work / "lock", "a")
    try:
        fcntl.flock(held.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        held.close()
        return None
    return held


def interrupted(signum, frame):
    raise KeyboardInterrupt(f"signal {signum}")


def run(layout, tool, pilot, row_number):
    for problem in (telltale_problem(TELLTALE), tool_problem(tool)):
        if problem:
            print(f"Nothing is run: {problem}")
            return 1
    rows = layout.rows(pilot)
    if row_number is not None:
        rows = [row for row in rows if row.get("pilot" if pilot else "row") == row_number]
        if not rows:
            print(f"There is no row {row_number} in {'pilot' if pilot else 'sample'}.json.")
            return 1
    lock = take_lock(layout)
    if lock is None:
        print("Another run holds .work/phase4-step3/lock: nothing is run.")
        return 1
    signal.signal(signal.SIGTERM, interrupted)
    record = tool_record(tool)
    print(f"The mutation tool: {describe_tool(record)}.", flush=True)
    settings = Settings(TELLTALE, Path(tool).absolute(), tool_record=record)
    return run_rows(rows, layout.set_folder(pilot), settings, layout)


def try_one(layout, package, number, tool):
    repo = next((one["repo"] for one in PACKAGES if package in (one["repo"], one["name"])), None)
    if repo is None:
        print(f"{package} is not one of the three packages.")
        return 1
    for name in ("sample.json", "pilot.json"):
        path = layout.step / name
        if path.is_file() and any(row["package"] == repo and row["pullRequest"] == number
                                  for row in json.loads(path.read_text())["rows"]):
            print(f"Pull request {number} of {repo} is in {name}: its rows are run later, after a review.")
            return 1
    record = next((json.loads(line) for line in PHASE0_RESULTS.read_text().splitlines()
                   if line.strip() and json.loads(line)["repo"] == repo and json.loads(line)["pr"] == number), None)
    if record is None or not record.get("head"):
        print(f"Pull request {number} of {repo} is not in Phase 0's records with a merge commit.")
        return 1
    for problem in (telltale_problem(TELLTALE), tool_problem(tool)):
        if problem:
            print(f"Nothing is run: {problem}")
            return 1
    folder_of_repo = layout.repos / BY_REPO[repo]["name"]
    parent = git(folder_of_repo, "rev-parse", f"{record['head']}^1").stdout.strip()
    phase0 = phase0_index()
    row = with_marks({"package": repo, "pullRequest": number, "merged": record.get("merged_at"),
                      "mergeCommit": record["head"], "firstParent": parent, "changedFiles": None}, phase0)
    lock = take_lock(layout)
    if lock is None:
        print("Another run holds .work/phase4-step3/lock: nothing is run.")
        return 1
    signal.signal(signal.SIGTERM, interrupted)
    folder = layout.work / "try" / f"{BY_REPO[repo]['name']}-{number}"
    record = tool_record(tool)
    print(f"The mutation tool: {describe_tool(record)}.", flush=True)
    settings = Settings(TELLTALE, Path(tool).absolute(), tool_record=record)
    before = layout.work / "clones-before.json"
    if not before.is_file():
        before.write_text(dump(clone_states(settings.watch)))
    try:
        result, ran = run_row(row, folder, settings, layout.work / "scratch", BY_REPO[repo]["testArguments"], before)
    except LeftRunning as why:
        print(f"Stopped: {why}.")
        return 1
    finally:
        (layout.work / "clones-after.json").write_text(dump(clone_states(settings.watch)))
    print(("ran " if ran else "had a result already, not run again: ") + describe(row, result))
    print(f"Phase 0 recorded first parent {record.get('base', '')[:9]}; the clone gives {parent[:9]}.")
    for name, seconds in (result.get("checkSeconds") or {}).items():
        print(f"  {name}: {seconds} s")
    rule = result.get("secondRule")
    if rule:
        said = {True: "run", False: "not run, the rule does not call for it",
                None: "not run, the rule could not be read"}[rule["runsAgain"]]
        print(f"  fail-before a second time: {said} ({rule['why']})")
    if result.get("second"):
        print(f"  fail-before a second time: {result['second']}")
    kept = folder / "kept"
    shutil.rmtree(kept, ignore_errors=True)
    kept.mkdir()
    copy_outputs(folder, kept, row, result)
    hits = private_hits(kept, private_patterns())
    print(f"What keep would keep of it is in {kept.relative_to(layout.root)}: "
          + ("nothing the scan refuses." if not hits else "the scan would refuse:"))
    for hit in hits:
        print(f"  {hit[0]}, {hit[1]}: {hit[2]}")
    return 0 if result.get("clonesProblem") is None else 1


# ------------------------------------------------------------------------------------------------- what is counted


def row_counts(row, result, folder):
    """row.json: the counts of "What is counted by rule" for one row, from its files alone."""
    out = folder / "out"
    fail_before = read_json(out / "fail-before.json")
    receipt = read_json(out / "receipt" / "receipt.json") if result.get("receipt") else None
    each = (receipt or {}).get("withEachLineChanged")
    receipt_md = out / "receipt" / "receipt.md"
    lines = len(receipt_md.read_text().splitlines()) if result.get("receipt") and receipt_md.is_file() else None
    seconds = result.get("checkSeconds") or {}
    second = result.get("second")
    counts = {key: row[key] for key in ("row", "pilot") if key in row}
    counts.update({
        "package": row["package"], "pullRequest": row["pullRequest"], "mergeCommit": row["mergeCommit"],
        "firstParent": row["firstParent"],
        "builtAgainst": bool(row.get("phase0", {}).get("inSample")),
        "phase0Category": row.get("phase0", {}).get("category"),
        "replayedInPhase3Step7": bool(row.get("replayedInPhase3Step7")),
        "receipt": bool(result.get("receipt")), "reason": result.get("reason"),
        "scriptStatus": result.get("status"), "endedAtLimit": bool(result.get("endedAtLimit")),
        "scriptLastLine": script_last_line(result),
        "failBefore": None if not isinstance(fail_before, dict) else {
            "result": fail_before.get("result"), "reason": fail_before.get("reason"),
            "testsNamed": len(tests_named(fail_before))},
        "withEachLineChanged": None if not each else {
            "judged": each.get("judged"),
            "linesChanged": each["lines"]["changed"], "linesWithChanges": each["lines"]["withMutants"],
            "changesListed": each["mutants"]["total"], "caught": each["mutants"]["killed"],
            "unnoticed": each["mutants"]["survived"] + each["mutants"]["notReached"],
            "notDeterminable": each["mutants"]["notDeterminable"]},
        "seconds": {"script": result.get("seconds"), "mutants": seconds.get("mutants"),
                    "failBefore": seconds.get("failBefore"), "receipt": seconds.get("receipt")},
        "over446Seconds": result.get("seconds") is not None and result["seconds"] > SLOW,
        "receiptLines": lines, "receiptOver50Lines": None if lines is None else lines > SCREEN,
        "secondFailBeforeRule": result.get("secondRule"),
        "secondFailBefore": None if not second else {
            "endedInItsLimit": second["endedInItsLimit"], "status": second["status"],
            "wroteOutput": second["wroteOutput"], "sameBytes": second["sameBytes"]},
        "mutationTool": result.get("mutationTool"),
    })
    return counts


def script_last_line(result):
    """The last line of the script's standard output, as the run recorded it; None if it recorded none."""
    lines = result.get("lines")
    if not isinstance(lines, list) or not lines:
        return None
    last = lines[-1]
    return last[1].strip() if isinstance(last, list) and len(last) == 2 and isinstance(last[1], str) else None


def rule_reason(counts):
    """The reason the rule gives a row without a receipt, if the row's record is one of the rule's two: the limit's
    words where the limit ended the script, or the script's last line, as the run recorded it, where it ended with 1.
    None for any other record."""
    if counts.get("receipt") is not False:
        return None
    if counts.get("endedAtLimit") is True and counts.get("reason") == REASON_LIMIT:
        return REASON_LIMIT
    last = counts.get("scriptLastLine")
    if (counts.get("endedAtLimit") is False and same_value(counts.get("scriptStatus"), 1) and isinstance(last, str) and last
            and counts.get("reason") == last):
        return last
    return None


def copy_outputs(folder, target, row, result):
    out = folder / "out"
    if (out / "receipt").is_dir():
        for path in sorted((out / "receipt").iterdir()):
            if path.is_file():
                shutil.copy(path, target / path.name)
    for name in ("mutants.json", "fail-before.json", "fail-before-times.json"):
        if (out / name).is_file():
            shutil.copy(out / name, target / name)
    if (folder / "second" / "fail-before.json").is_file():
        shutil.copy(folder / "second" / "fail-before.json", target / "fail-before-second.json")
    (target / "row.json").write_text(dump(row_counts(row, result, folder)))


IDENTITY = ("package", "pullRequest", "mergeCommit", "firstParent")


def same_value(one, other):
    return one == other and type(one) is type(other)


def result_problem(row, result, folder):
    """Why a row's result cannot be kept as that row's, or None: it cannot be read, it names another row, package, pull
    request, merge commit or base than the sample's row of that number, it does not say whether there is a receipt, or
    it says there is one and the tool's receipt.md is not there."""
    if not isinstance(result, dict):
        return "its result.json cannot be read as an object"
    number = "pilot" if "pilot" in row else "row"
    differ = [key for key in (number, *IDENTITY) if not same_value(result.get(key), row.get(key))]
    if differ:
        return (f"its result.json names another {', '.join(differ)} than the {'pilot' if number == 'pilot' else 'sample'}"
                f"'s row {row[number]}")
    if not isinstance(result.get("receipt"), bool):
        return "its result.json does not say whether there is a receipt"
    if result["receipt"] and not (folder / "out" / "receipt" / "receipt.md").is_file():
        return "its result.json says there is a receipt, and out/receipt/receipt.md is not there"
    return None


SCRIPT_LINE_FIELDS = ("$.reason", "$.scriptLastLine")


def keep(layout, pilot=False, patterns=None):
    """Copies each row's outputs, and the record of the clones, into the step's folder. Everything it would write is
    made in a folder under .work/ first and scanned; if anything is refused, nothing is written."""
    rows = layout.rows(pilot)
    set_folder = layout.set_folder(pilot)
    target = layout.kept_rows(pilot)
    kept_now = {path.name for path in target.iterdir() if path.is_dir()} if target.is_dir() else set()
    have = {folder_name(row): row for row in rows if (set_folder / folder_name(row) / "result.json").is_file()}
    lost = sorted(kept_now - set(have))
    if lost:
        print(f"Not kept: {', '.join(lost)} are kept in {target.relative_to(layout.root)} and have no result under "
              f".work/: they would be lost.")
        return 1
    results, problems = {}, []
    for name, row in have.items():
        results[name] = read_json(set_folder / name / "result.json")
        problem = result_problem(row, results[name], set_folder / name)
        if problem:
            problems.append(f"{label(row)} (folder {name}): {problem}")
    if problems:
        print("Not kept, nothing is written:")
        for problem in problems:
            print(f"  {problem}")
        return 1
    layout.work.mkdir(parents=True, exist_ok=True)
    staging = layout.work / "keep-staging"
    shutil.rmtree(staging, ignore_errors=True)
    staged_rows, staged_clones = staging / target.name, staging / "runs" / "clones.json"
    staged_rows.mkdir(parents=True)
    wrote_clones = False
    try:
        for name, row in have.items():
            (staged_rows / name).mkdir()
            copy_outputs(set_folder / name, staged_rows / name, row, results[name])
        before, after = layout.work / "clones-before.json", layout.work / "clones-after.json"
        if before.is_file() and after.is_file():
            staged_clones.parent.mkdir()
            staged_clones.write_text(dump({"before": read_json(before), "after": read_json(after)}))
        hits = private_hits(staging, patterns or private_patterns())
        if hits:
            print("Not kept, nothing is written: these files hold what may not be kept. The tool's outputs, the "
                  "script's lines and the clones' record are not edited; say what to do.")
            for hit in hits:
                note = ""
                if hit[0].endswith("/row.json") and hit[1] in SCRIPT_LINE_FIELDS:
                    note = " (this is the script's last line, which the rule gives as the row's reason; it is not edited)"
                elif hit[0] == "runs/clones.json":
                    note = " (the record of the clones under .work/repos/, from git status)"
                print(f"  {hit[0]}, {hit[1]}: {hit[2]}{note}")
            return 1
        shutil.rmtree(target, ignore_errors=True)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(staged_rows), str(target))
        if staged_clones.is_file():
            layout.runs.mkdir(parents=True, exist_ok=True)
            shutil.copy(staged_clones, layout.runs / "clones.json")
            wrote_clones = True
    finally:
        shutil.rmtree(staging, ignore_errors=True)
    print(f"Kept {len(have)} of {len(rows)} rows in {target.relative_to(layout.root)}"
          + (", and the record of the clones in runs/clones.json." if wrote_clones else "."))
    return 0


# ------------------------------------------------------------------------------------------------- the sheet


def kept_row_counts(layout, rows):
    """The kept row.json of each of the sample's rows, in its order; the numbers of the rows not kept; and what is wrong
    with what is kept: a folder under rows/ that is no row's of the sample, or a row.json that cannot be read or does
    not agree with the sample's row of its folder's number (its number, package, pull request, merge commit, base)."""
    counts, missing, problems = [], [], []
    folders = {folder_name(row) for row in rows}
    if layout.kept_rows().is_dir():
        strays = sorted(path.name for path in layout.kept_rows().iterdir() if path.is_dir() and path.name not in folders)
        if strays:
            problems.append(f"folders under rows/ that are no row's of the sample: {', '.join(strays)}")
    for row in rows:
        path = layout.kept_rows() / folder_name(row) / "row.json"
        if not path.is_file():
            missing.append(row["row"])
            continue
        one = read_json(path)
        if not isinstance(one, dict):
            problems.append(f"rows/{folder_name(row)}/row.json cannot be read as an object")
            continue
        differ = [key for key in ("row", *IDENTITY) if not same_value(one.get(key), row.get(key))]
        if differ:
            problems.append(f"rows/{folder_name(row)}/row.json does not agree with the sample's row {row['row']} in "
                            f"{', '.join(differ)}")
            continue
        counts.append(one)
    return counts, missing, problems


def reason_problems(all_counts):
    """The rows without a receipt whose record gives neither of the rule's two reasons."""
    return [f"row {one['row']} has no receipt, and its record gives neither of the rule's reasons (the limit's, or the "
            f"script's last line where it ended with 1)" for one in all_counts
            if not one.get("receipt") and rule_reason(one) is None]


def cell(text):
    return str(text).replace("\\", "\\\\").replace("|", "\\|").replace("\n", " ")


def sheet_start(row):
    """A row's first three cells on the sheet: its number, its package, its pull request with its address."""
    address = f"https://github.com/{row['package']}/pull/{row['pullRequest']}"
    return f"| {row['row']} | {row['package']} | [{row['pullRequest']}]({address}) | "


def sheet_line(counts):
    """A row of the sheet. A row without a receipt gives the rule's reason (rule_reason); a record that gives neither
    of the rule's reasons has no line (ValueError)."""
    path = f"rows/{counts['row']:02d}/receipt.md"
    if counts["receipt"]:
        last = f"[{path}]({path})"
    else:
        reason = rule_reason(counts)
        if reason is None:
            raise ValueError(f"row {counts['row']} gives neither of the rule's reasons")
        last = f"no receipt: {cell(reason)}"
    return f"{sheet_start(counts)}{last} |"


SHEET_HEAD = ["| Row | Package | Pull request | Receipt |", "|---|---|---|---|"]


def render_sheet(all_counts):
    return "\n".join(SHEET_HEAD + [sheet_line(one) for one in all_counts]) + "\n"


def of(count, whole):
    return {"n": count, "of": whole}


def group_counts(rows):
    whole = len(rows)
    receipts = [one for one in rows if one["receipt"]]
    no_receipt = [one for one in rows if not one["receipt"]]
    with_fail_before = [one for one in rows if one["failBefore"]]
    results = {}
    for one in with_fail_before:
        results[one["failBefore"]["result"]] = results.get(one["failBefore"]["result"], 0) + 1
    each = [one["withEachLineChanged"] for one in rows if one["withEachLineChanged"]]
    seconds = [one["seconds"]["script"] for one in rows if one["seconds"]["script"] is not None]

    def total(key):
        values = [one["seconds"][key] for one in rows if one["seconds"][key] is not None]
        return {"sum": round(sum(values), 3), "rows": len(values)}

    second = [one["secondFailBefore"] for one in rows if one["secondFailBefore"]]
    return {
        "rows": whole,
        "receipt": of(len(receipts), whole),
        "noReceipt": {**of(len(no_receipt), whole),
                      "limit": sum(1 for one in no_receipt if one["endedAtLimit"]),
                      "status1": sum(1 for one in no_receipt if not one["endedAtLimit"] and one["scriptStatus"] == 1),
                      "other": sum(1 for one in no_receipt if not one["endedAtLimit"] and one["scriptStatus"] != 1)},
        "failBefore": {"rowsWithOutput": of(len(with_fail_before), whole), "results": dict(sorted(results.items())),
                       "testsNamed": sum(one["failBefore"]["testsNamed"] for one in with_fail_before),
                       "rowsNamingATest": of(sum(1 for one in with_fail_before if one["failBefore"]["testsNamed"]),
                                             whole)},
        "withEachLineChanged": {
            "rowsWithCounts": of(len(each), whole),
            **{key: sum(one[key] for one in each) for key in
               ("linesChanged", "linesWithChanges", "changesListed", "caught", "unnoticed", "notDeterminable")}},
        "seconds": {"script": {"sum": round(sum(seconds), 3), "rows": len(seconds),
                               "most": max(seconds) if seconds else None},
                    "mutants": total("mutants"), "failBefore": total("failBefore"), "receipt": total("receipt")},
        "over446Seconds": of(sum(1 for one in rows if one["over446Seconds"]), whole),
        "receiptLines": {"sum": sum(one["receiptLines"] or 0 for one in receipts),
                         "most": max((one["receiptLines"] or 0 for one in receipts), default=None),
                         "over50": of(sum(1 for one in receipts if one["receiptOver50Lines"]), len(receipts))},
        "failBeforeTwice": {"ran": of(len(second), whole),
                            "sameBytes": of(sum(1 for one in second if one["sameBytes"] is True), len(second)),
                            "differ": of(sum(1 for one in second if one["sameBytes"] is False), len(second)),
                            "didNotEndInItsLimit": of(sum(1 for one in second if not one["endedInItsLimit"]),
                                                      len(second)),
                            "wroteNoOutput": of(sum(1 for one in second if one["endedInItsLimit"]
                                                    and not one["wroteOutput"]), len(second))},
    }


def render_tallies(all_counts):
    def both(rows):
        return {"all": group_counts(rows), "withoutBuiltAgainst": group_counts([one for one in rows
                                                                               if not one["builtAgainst"]])}
    return dump({
        **both(all_counts),
        "byPackage": {package["repo"]: both([one for one in all_counts if one["package"] == package["repo"]])
                      for package in PACKAGES},
        "phase0BesideFailBefore": [
            {"row": one["row"], "package": one["package"], "pullRequest": one["pullRequest"],
             "phase0Category": one["phase0Category"],
             "failBefore": one["failBefore"]["result"] if one["failBefore"] else None,
             "failBeforeTestsNamed": one["failBefore"]["testsNamed"] if one["failBefore"] else None}
            for one in all_counts if one["builtAgainst"]],
    })


def sheet(layout):
    rows = layout.rows()
    all_counts, missing, problems = kept_row_counts(layout, rows)
    if missing:
        print(f"No sheet: rows {', '.join(map(str, missing))} are not kept yet (run, then keep).")
        return 1
    problems += reason_problems(all_counts)
    if problems:
        print("No sheet: what is kept is not the sample's rows as the rule reads them:")
        for problem in problems:
            print(f"  {problem}")
        return 1
    layout.sheet.write_text(render_sheet(all_counts))
    layout.tallies.write_text(render_tallies(all_counts))
    print(f"Wrote sheet.md and tallies.json for {len(all_counts)} rows: "
          f"{sum(1 for one in all_counts if one['receipt'])} with a receipt.")
    return 0


# ------------------------------------------------------------------------------------------------- the owner's answers


class Refused(Exception):
    pass


def no_key_twice(pairs):
    keys = [key for key, _ in pairs]
    twice = sorted({key for key in keys if keys.count(key) > 1})
    if twice:
        raise Refused(f"an object in sort.json gives {', '.join(repr(key) for key in twice)} twice, so which one the "
                      f"owner meant is not clear")
    return dict(pairs)


def read_sort(text):
    """sort.json as JSON, refusing an object that gives a key twice."""
    try:
        return json.loads(text, object_pairs_hook=no_key_twice)
    except ValueError:
        raise Refused("sort.json is not JSON")


def tally_counts(all_counts, answers):
    """decision.json from the kept rows and the owner's answers (Addendum 2): the rows covered are rows 1 to m, m from
    sort.json. Raises Refused for answers that are malformed or not allowed. A covered row with a receipt and no answer
    is not refused: the sort is not complete, the counts are of what was sorted, and the end is the first's kind, which
    recommends nothing."""
    by_row = {one["row"]: one for one in all_counts}
    if not isinstance(answers, dict) or not isinstance(answers.get("answers"), list):
        raise Refused('sort.json is not {"rowsCovered": m, "answers": [...]}')
    m = answers.get("rowsCovered")
    low, high = min(COVERED_AT_LEAST, len(by_row)), min(3 * PER_PACKAGE, len(by_row))
    if not whole_number(m) or not low <= m <= high:
        raise Refused(f"sort.json's rowsCovered is {m!r}, and is to be a whole number from {low} to {high}, named "
                      f"before the first receipt is read")
    given = {}
    for answer in answers["answers"]:
        if not isinstance(answer, dict) or not whole_number(answer.get("row")):
            raise Refused(f"an answer has no row number: {answer!r}")
        number = answer["row"]
        if number in given:
            raise Refused(f"row {number} has two answers")
        if number not in by_row:
            raise Refused(f"row {number} is not a row of the sample")
        if number > m:
            raise Refused(f"row {number} is beyond the {m} rows covered, and is not sorted")
        if not by_row[number]["receipt"]:
            raise Refused(f"row {number} has no receipt, and is not sorted")
        if answer.get("do") not in DO:
            raise Refused(f"row {number}: {answer.get('do')!r} is not one of {', '.join(DO)}")
        if answer.get("wrong") not in WRONG:
            raise Refused(f"row {number}: {answer.get('wrong')!r} is not one of {', '.join(WRONG)}")
        note = answer.get("note", "")
        if not isinstance(note, str):
            raise Refused(f"row {number}: the note is not text")
        if answer["do"] == "act" and not note.strip():
            raise Refused(f"row {number}: act, and the note does not name the line or the sentence")
        if answer["wrong"] == "yes" and not note.strip():
            raise Refused(f"row {number}: wrong yes, and the note does not say what")
        given[number] = answer
    covered = [by_row[number] for number in sorted(by_row) if number <= m]
    not_sorted = [one["row"] for one in covered if one["receipt"] and one["row"] not in given]

    def counts(rows):
        whole = len(rows)
        mine = [given[one["row"]] for one in rows if one["row"] in given]
        return {"rowsCovered": whole,
                **{word: of(sum(1 for one in mine if one["do"] == word), whole) for word in DO},
                "noReceipt": of(sum(1 for one in rows if not one["receipt"]), whole),
                "notSorted": of(sum(1 for one in rows if one["row"] in not_sorted), whole),
                "wrongYes": of(sum(1 for one in mine if one["wrong"] == "yes"), whole),
                "wrongNo": of(sum(1 for one in mine if one["wrong"] == "no"), whole),
                "wrongNotLooked": of(sum(1 for one in mine if one["wrong"] == "not looked"), whole)}

    everything = counts(covered)
    largest = []
    if not_sorted:
        end = {"number": 1, "says": "the sort is not complete: the counts of what was sorted, and no recommendation"}
    elif m < COVERED_AT_LEAST:
        end = {"number": 1, "says": f"fewer than {COVERED_AT_LEAST} rows covered: the counts, and no recommendation"}
    elif everything["wrongYes"]["n"] * 4 >= m:
        end = {"number": 2, "says": "wrong: yes for a quarter of the rows covered or more: no outside project is asked "
                                    "yet, and the next step is what the owner found wrong"}
    elif (everything["act"]["n"] + everything["lean"]["n"]) * 2 >= m:
        end = {"number": 3, "says": "act and lean together are half of the rows covered or more: ask an outside project"}
    else:
        three = {"nothing": everything["nothing"]["n"], "unreadable": everything["unreadable"]["n"],
                 "no receipt": everything["noReceipt"]["n"]}
        most = max(three.values())
        largest = [name for name, count in three.items() if count == most]
        end = {"number": 4, "says": "otherwise: no outside project is asked yet; the largest of nothing, unreadable "
                                    "and no receipt says what the next step is about"}
    return {"rowsCovered": m, "sortComplete": not not_sorted, "rowsNotSorted": not_sorted, "counts": everything,
            "byPackage": {package["repo"]: counts([one for one in covered if one["package"] == package["repo"]])
                          for package in PACKAGES},
            "end": end, "largest": largest}


def tally(layout):
    """Writes decision.json, or, where it refuses, leaves none: an earlier one is removed first."""
    layout.decision.unlink(missing_ok=True)
    all_counts, missing, problems = kept_row_counts(layout, layout.rows())
    if missing or problems:
        print("Nothing counted: " + "; ".join(([f"rows {', '.join(map(str, missing))} are not kept"] if missing else [])
                                             + problems) + ".")
        return 1
    if not layout.sort.is_file():
        print("Nothing counted: sort.json is not there.")
        return 1
    try:
        decision = tally_counts(all_counts, read_sort(layout.sort.read_text()))
    except (Refused, OSError, UnicodeDecodeError) as why:
        print(f"Refused, nothing counted: {why if isinstance(why, Refused) else 'sort.json could not be read'}. "
              f"This session asks the owner; it does not complete the answers.")
        return 1
    layout.decision.write_text(dump(decision))
    print(f"{decision['rowsCovered']} rows covered; end {decision['end']['number']}: {decision['end']['says']}"
          + (f"; rows not sorted: {', '.join(map(str, decision['rowsNotSorted']))}" if decision["rowsNotSorted"] else "")
          + (f"; largest: {', '.join(decision['largest'])}" if decision["largest"] else ""))
    return 0


# ------------------------------------------------------------------------------------------------- check


def judge_sheet(text, all_counts, rows, problems=()):
    """Y6: (pass, fail or unknown, what was seen). The sheet's lines are to be the sample's rows, in its order, each
    made only of the fields named, as the kept rows give them."""
    lines = [line for line in text.split("\n") if line.strip()]
    if lines[:2] != SHEET_HEAD:
        return "fail", "the sheet does not start with its table's head"
    body = lines[2:]
    if len(body) != len(rows):
        return "fail", f"{len(body)} rows on the sheet for {len(rows)} rows of the sample"
    for index, (line, row) in enumerate(zip(body, rows), 1):
        if not line.startswith(sheet_start(row)):
            return "fail", f"line {index} of the sheet's table is not the sample's row {row['row']}"
    if problems:
        return "unknown", (f"the kept rows are not the sample's ({len(problems)} problems), so the last cell of each "
                           f"line cannot be held against them")
    by_row = {one["row"]: one for one in all_counts}
    for line, row in zip(body, rows):
        counts = by_row.get(row["row"])
        if counts is None:
            return "unknown", f"row {row['row']} is not kept"
        try:
            wanted = sheet_line(counts)
        except ValueError:
            return "fail", f"row {row['row']} is on the sheet, and its record gives neither of the rule's reasons"
        if line != wanted:
            return "fail", f"row {row['row']} is not made only of its number, package, pull request and receipt"
    return "pass", f"{len(body)} rows, the sample's in its order, each of only the fields named, and nothing else"


def judge_clones(records, outside):
    """Y3 from runs/clones.json and the paths outside this step's folder that git status shows here. Unknown unless
    the record from before the runs and the one from after each cover all three clones (Addendum 2)."""
    if not isinstance(records, dict) or not all(isinstance(records.get(when), dict) for when in ("before", "after")):
        return "unknown", "runs/clones.json is not there, or holds no record from before the runs and from after"
    before, after = records["before"], records["after"]
    lacking = [f"{name} {when}" for when, record in (("before", before), ("after", after)) for name in CLONES
               if not isinstance(record.get(name), dict)]
    both = sorted(set(before) & set(after))
    changed = [name for name in both if before[name] != after[name]]
    seen = (f"{len(both)} clones recorded before and after; changed: {', '.join(changed) or 'none'}; not recorded: "
            f"{', '.join(lacking) or 'none'}; outside this step's folder git status shows {len(outside)} paths")
    if changed or outside:
        return "fail", seen
    if lacking:
        return "unknown", seen
    return "pass", seen


def judge_tool(all_counts, rows, missing, problems):
    """Y9 from the record of the mutation tool in each kept row of the sample: pass, or unknown with what was seen.
    Never fail: an executable alone does not tell what it was built from."""
    if not rows:
        return "unknown", "no sample.json"
    if missing or problems:
        return "unknown", f"of {len(rows)} rows, {len(missing)} not kept and {len(problems)} kept rows not the sample's"
    records = [one.get("mutationTool") for one in all_counts]
    without = sum(1 for record in records if not isinstance(record, dict))
    if without:
        return "unknown", f"{without} of {len(rows)} kept rows have no record of the mutation tool"
    distinct = sorted({json.dumps(record, sort_keys=True) for record in records})
    if len(distinct) != 1:
        return "unknown", f"the {len(rows)} rows were run with {len(distinct)} different records of the mutation tool"
    record = json.loads(distinct[0])
    digest = str(record.get("sha256"))[:12]
    checkout = record.get("checkout")
    if not isinstance(checkout, dict):
        return "unknown", f"SHA-256 {digest}: the file lies in no git checkout, and an executable alone does not tell " \
                          f"what it was built from"
    commit, differ = checkout.get("commit"), checkout.get("trackedFilesThatDiffer")
    if not isinstance(commit, str) or not commit.startswith(PINNED_TOOL_COMMIT):
        return "unknown", f"SHA-256 {digest}: its checkout is at commit {str(commit)[:9]}, not {PINNED_TOOL_COMMIT}"
    if not isinstance(differ, list):
        return "unknown", f"SHA-256 {digest}, commit {commit[:9]}: which tracked files differ could not be read"
    extra = sorted(set(map(str, differ)) - TOOL_MAY_DIFFER)
    if extra:
        return "unknown", (f"SHA-256 {digest}, commit {commit[:9]}: tracked files other than "
                           f"{', '.join(sorted(TOOL_MAY_DIFFER))} differ: {', '.join(extra[:10])}")
    return "pass", (f"each of {len(rows)} rows was run with the mutation tool of SHA-256 {digest}, in a checkout at "
                    f"commit {commit[:9]}, tracked files that differ: {', '.join(differ) or 'none'}")


RULE_AGAIN_LINE = re.compile(r"^(\d+) of (\d+) files are what the rule gives with no network\.$")


def read_rule_again(code, stdout):
    """Y1's part from `sample --check`: (True, False or None, what was seen), from its last line alone, which this
    script writes; nothing else of what it printed is taken."""
    last = stdout.strip().splitlines()[-1] if stdout.strip() else ""
    found = RULE_AGAIN_LINE.match(last)
    if not found:
        return None, f"`sample --check` gave no count of the files (it ended with {code}): the rule could not be applied"
    same, whole = int(found.group(1)), int(found.group(2))
    return same == whole and code == 0, f"{same} of {whole} files are what the rule gives with no network"


def rule_again_by_running():
    done = subprocess.run([sys.executable, str(Path(__file__).resolve()), "sample", "--check"], capture_output=True,
                          text=True, errors="replace")
    return read_rule_again(done.returncode, done.stdout)


NOT_WRITTEN = "what was seen is not written: it would hold what may not be kept"


def check(layout, rule_again=rule_again_by_running, patterns=None):
    """Judges Y1 to Y6 and Y9 and writes runs/check.json. What each says is made here, of counts, the step's file
    names and the rule's words: no exception's text and no path. A judgement that cannot be made is unknown, with
    what could not be done. Y5 is judged last, and reads what is about to be written as well."""
    patterns = patterns or private_patterns()
    verdicts = {}

    def judged(name, could_not, function):
        try:
            verdict, seen = function()
        except Exception:  # what it says is not kept: it may hold a path
            verdict, seen = "unknown", could_not
        verdicts[name] = {"verdict": verdict, "seen": seen}

    def y1():
        rule_ok, rule_seen = rule_again()
        if rule_ok is None:
            return "unknown", rule_seen
        if not rule_ok:
            return "fail", f"the rule applied again does not give the kept files: {rule_seen}"
        sample_path = f"{STEP_RELATIVE}/sample.json"
        added = git(layout.root, "log", "--diff-filter=A", "--format=%H", "--", sample_path).stdout.split()
        touched = git(layout.root, "log", "--format=%H", "--", sample_path).stdout.split()
        dirty = git(layout.root, "status", "--porcelain", "--", sample_path).stdout.strip()
        outputs = [f"{STEP_RELATIVE}/{name}" for name in ("rows", "pilot-rows", "sheet.md", "tallies.json",
                                                           "runs/clones.json")]
        first_output = git(layout.root, "log", "--reverse", "--format=%H", "--", *outputs).stdout.split()
        if not added:
            return ("fail" if first_output else "unknown",
                    "sample.json is in no commit" + (", and a run's output is" if first_output else " yet"))
        if len(touched) != 1 or dirty:
            return "fail", "sample.json was changed after the commit that added it"
        if first_output and (first_output[0] == added[-1] or git(layout.root, "merge-base", "--is-ancestor", added[-1],
                                                                  first_output[0], check=False).returncode != 0):
            return "fail", "a run's output was committed with or before sample.json"
        return "pass", (f"{rule_seen}; sample.json is in commit {added[-1][:9]}, changed by no later commit, and "
                        + ("no commit holds a run's output yet" if not first_output else
                           f"the first commit with a run's output, {first_output[0][:9]}, comes after it"))

    try:
        rows = layout.rows() if layout.sample.is_file() else []
        all_counts, missing, problems = kept_row_counts(layout, rows) if rows else ([], [], [])
    except Exception:  # a sample.json that cannot be read: Y2, Y6 and Y9 say there is none
        rows, all_counts, missing, problems = [], [], [], []

    def y2():
        if not rows:
            return "unknown", "no sample.json"
        receipts = [one for one in all_counts if one.get("receipt") is True]
        by_limit = [one for one in all_counts if one.get("endedAtLimit") is True and rule_reason(one) == REASON_LIMIT]
        by_status = [one for one in all_counts if one.get("endedAtLimit") is False and rule_reason(one) is not None]
        no_md = [one["row"] for one in receipts if not (layout.kept_rows() / folder_name(one) / "receipt.md").is_file()]
        other = [one["row"] for one in all_counts if one not in receipts + by_limit + by_status]
        seen = (f"of {len(rows)} rows: {len(receipts)} with a receipt, {len(by_limit)} no receipt at the limit, "
                f"{len(by_status)} no receipt with the script's last line (status 1)")
        if problems or other or no_md:
            return "fail", (seen + f"; rows with another reason: {other}; receipts not kept: {no_md}; kept rows that "
                                   f"are not the sample's: {len(problems)}")
        if missing:
            return "unknown", seen + f"; rows not kept yet: {missing}"
        return "pass", seen

    def y3():
        records = read_json(layout.runs / "clones.json")
        status_here = git(layout.root, "status", "--porcelain", "--untracked-files=all").stdout.splitlines()
        outside = [line[3:] for line in status_here if not line[3:].strip('"').startswith(STEP_RELATIVE + "/")]
        return judge_clones(records, outside)

    def y4():
        start = git(layout.root, "merge-base", "HEAD", "main", check=False).stdout.strip()
        if not start:
            return "unknown", "no merge base with main"
        areas = ["Sources", "action", ".github", "regression"]
        differ = git(layout.root, "diff", "--name-only", start, "--", *areas).stdout.split()
        new = git(layout.root, "ls-files", "--others", "--exclude-standard", "--", *areas).stdout.split()
        if differ or new:
            return "unknown", (f"{len(differ) + len(new)} files changed under {', '.join(areas)} since {start[:9]}: "
                               f"the set in regression/ must be run again, and this script cannot see that run")
        return "pass", f"nothing changed under {', '.join(areas)} since {start[:9]}, files not committed included"

    def y6():
        if not layout.sheet.is_file():
            return "unknown", "sheet.md is not there"
        if not rows:
            return "unknown", "no sample.json"
        if missing:
            return "unknown", f"rows not kept: {missing}"
        return judge_sheet(layout.sheet.read_text(), all_counts, rows, problems)

    judged("Y1", "the rule could not be applied again, or the history of sample.json could not be read", y1)
    judged("Y2", "the kept rows could not be read", y2)
    judged("Y3", "the record of the clones or git status here could not be read", y3)
    judged("Y4", "git diff here could not be read", y4)
    judged("Y6", "the sheet could not be read", y6)
    judged("Y9", "the records of the mutation tool could not be read",
           lambda: judge_tool(all_counts, rows, missing, problems))

    def y5():
        hits = private_hits(layout.step, patterns, skip=("replay.py", "runs/check.json"))
        keys = []
        for path in [layout.sample, layout.pilot, layout.left_out, *sorted(layout.github.glob("*.json"))]:
            data = read_json(path)
            if data is not None:
                keys += [f"{path.name}: {field}" for field, key in strings_with_fields(data)
                         if field.endswith("(a key)") and key in FORBIDDEN_KEYS]
        if hits or keys:
            return "fail", (f"{len(hits)} files and fields hold what may not be kept "
                            f"({'; '.join(f'{one[0]}, {one[1]}: {one[2]}' for one in hits[:10])}); keys of a title or "
                            f"a person: {keys[:10]}")
        files = sum(1 for path in layout.step.rglob("*") if path.is_file() and path.name != "replay.py"
                    and path != layout.runs / "check.json")
        return "pass", (f"{files} files kept here, replay.py and runs/check.json aside, hold no path of this machine, "
                        f"address, host's name or token, and the sample's files have no key of a title or a person; "
                        f"runs/check.json as written holds none either")

    judged("Y5", "the files kept here could not be read", y5)
    # What is about to be written is read as Y5 reads a kept file: a note that would hold what may not be kept is not
    # written, so that runs/check.json agrees with Y5.
    for one in verdicts.values():
        if private_hits_in_text(one["seen"], "", patterns):
            one["seen"] = NOT_WRITTEN
    ordered = {name: verdicts[name] for name in ("Y1", "Y2", "Y3", "Y4", "Y5", "Y6", "Y9")}
    text = dump(ordered)
    if private_hits_in_text(text, "runs/check.json", patterns, as_json=True):
        ordered = {name: {"verdict": "unknown" if name == "Y5" else one["verdict"], "seen": NOT_WRITTEN}
                   for name, one in ordered.items()}
        text = dump(ordered)
    for name, one in ordered.items():
        print(f"{name}: {one['verdict']}: {one['seen']}")
    layout.runs.mkdir(parents=True, exist_ok=True)
    partial = layout.runs / "check.json.partial"
    partial.write_text(text)
    partial.rename(layout.runs / "check.json")
    passed = sum(1 for one in ordered.values() if one["verdict"] == "pass")
    print(f"{passed} of {len(ordered)} pass.")
    return 0 if passed == len(ordered) else 1


# ------------------------------------------------------------------------------------------------- self-test

STAND_IN_CHECKS = r"""#!/bin/bash
telltale=$1 mutator=$2 project=$3 base=$4 configuration=$5 out=$6 work=$7
fixture=$(cat "$project/fixture") row=$(cat "$project/row") behaviour=$(cat "$project/behaviour")
echo "$row $behaviour" >> "$fixture/invocations"
mkdir -p "$out/logs" "$work"
case "$behaviour" in
  hang)
    python3 -c 'import os, sys, time
os.setpgrp()
open(sys.argv[1], "w").write(str(os.getpid()))
time.sleep(1000)' "$fixture/own-group.pid" &
    # A child in a session of its own: only its parent, listed before anything is ended, shows it is the script's.
    python3 -c 'import os, sys, time
os.setsid()
open(sys.argv[1], "w").write(str(os.getpid()))
time.sleep(1000)' "$fixture/own-session.pid" &
    # A process that leaves the script's tree and session at once, and whose command line names the row's folder.
    python3 -c 'import os, sys, time
if os.fork():
    sys.exit(0)
os.setsid()
open(sys.argv[1], "w").write(str(os.getpid()))
time.sleep(1000)' "$fixture/orphan.pid" "$out" &
    sleep 1000 &
    echo $! > "$fixture/child.pid"
    echo "started"
    while true; do sleep 1; done ;;
  hang-once)
    if [ ! -e "$fixture/release" ]; then
      echo first > "$out/first-attempt.txt"
      sleep 1000 &
      echo $! > "$fixture/child.pid"
      touch "$fixture/started"
      while true; do sleep 1; done
    fi ;;
  status1)
    echo "telltale mutants ended with status 2"
    echo "telltale mutants could not be run. Its log is mutants.log, in the logs the run keeps when it fails."
    exit 1 ;;
esac
echo '{"schema": "stand-in"}' > "$out/mutants.json"
echo "telltale mutants ended with status 0"
cp "$project/fail-before.json" "$out/fail-before.json"
echo '{"schema": "stand-in"}' > "$out/fail-before-times.json"
echo "telltale fail-before ended with status 0"
mkdir -p "$out/receipt"
printf '# Receipt\n\nOne line.\n' > "$out/receipt/receipt.md"
cp "$project/receipt.json" "$out/receipt/receipt.json"
echo "The receipt is made."
"""

STAND_IN_TELLTALE = r"""#!/bin/bash
while [ $# -gt 0 ]; do
  case "$1" in --out) out=$2; shift 2 ;; --project) project=$2; shift 2 ;; *) shift ;; esac
done
fixture=$(cat "$project/fixture")
echo "second $(cat "$project/row")" >> "$fixture/invocations"
if [ -e "$project/fail-before-second.json" ]; then cp "$project/fail-before-second.json" "$out"
else cp "$project/fail-before.json" "$out"; fi
"""

MADE_UP_RECEIPT = {"withEachLineChanged": {"judged": True,
                                           "lines": {"changed": 5, "withMutants": 2},
                                           "mutants": {"total": 4, "killed": 2, "survived": 1, "notReached": 0,
                                                       "notDeterminable": 1}}}


def made_up_fail_before(names=(), counted=7, passed=7):
    return {"result": "testsNotice" if names else "noTestNotices",
            "tests": {"failWithoutIt": list(names), "withTheChange": counted, "passedWithTheChange": passed}}


def stand_in_clone(fixture):
    def make_clone(row, project):
        project.mkdir(parents=True)
        (project / "fixture").write_text(str(fixture))
        (project / "row").write_text(str(row.get("row", row.get("pilot", 0))))
        (project / "behaviour").write_text(row.get("behaviour", "ok"))
        (project / "fail-before.json").write_text(dump(row.get("failBeforeMadeUp", made_up_fail_before())))
        if "failBeforeSecond" in row:
            (project / "fail-before-second.json").write_text(dump(row["failBeforeSecond"]))
        (project / "receipt.json").write_text(dump(MADE_UP_RECEIPT))
    return make_clone


def stand_ins(base):
    base.mkdir(parents=True, exist_ok=True)
    checks, telltale = base / "checks.sh", base / "telltale"
    checks.write_text(STAND_IN_CHECKS)
    telltale.write_text(STAND_IN_TELLTALE)
    telltale.chmod(0o755)
    return checks, telltale


def made_up_layout(root):
    layout = Layout(step=root / "step", work=root / "work", repos=root / "repos", root=root)
    layout.step.mkdir(parents=True)
    layout.work.mkdir(parents=True)
    return layout


def fixture_run(fixture_file):
    """For the self-test: runs made-up rows with the stand-ins, as `run` would, in another process."""
    fixture = json.loads(Path(fixture_file).read_text())
    layout = Layout(step=fixture["step"], work=fixture["work"], repos=fixture["work"], root=fixture["root"])
    settings = Settings(fixture["telltale"], None, checks=fixture["checks"], limit=fixture["limit"],
                        second_limit=fixture["limit"], make_clone=stand_in_clone(Path(fixture["fixture"])), watch=None)
    signal.signal(signal.SIGTERM, interrupted)
    try:
        return run_rows(fixture["rows"], layout.set_folder(), settings, layout)
    except KeyboardInterrupt:
        return 130


def gone(pid):
    """Whether no process of that number is left, a zombie aside, within five seconds."""
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        state = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()
        if not state or state.startswith("Z"):
            return True
        time.sleep(0.2)
    return False


def answer(number, pr, merged, files, base="main", merge=None, changed=None):
    return {"number": pr, "mergedAt": merged, "baseRefName": base, "mergeCommit": merge or f"m{pr}",
            "changedFiles": changed if changed is not None else len(files), "files": files}


def source(name="Sources/A/a.swift", status="modified", previous=None):
    one = {"filename": name, "status": status}
    if previous:
        one["previous_filename"] = previous
    return one


def rule_fixture():
    """Made-up answers of GitHub for the three packages, and what git gives for each merge commit."""
    asp, col, md = (one["repo"] for one in PACKAGES)
    diffs = {}

    def pull(repo, pr, merged, files, git_paths=None, **more):
        diffs[(repo, f"m{pr}")] = (f"p{pr}", sorted(git_paths if git_paths is not None else github_paths(files)), 1)
        return answer(None, pr, merged, files, **more)

    # The first package: 12 pull requests that the rule takes or passes over, listed in an order that is not that of
    # merging, so that the order must come from the times.
    first = [
        pull(asp, 100, "2026-11-30T10:00:00Z", [source()]),
        pull(asp, 90, "2026-12-01T09:00:00Z", [source()]),                    # opened before 100, merged after it
        pull(asp, 101, "2026-11-29T10:00:00Z", [source(f"Sources/A/f{i}.swift") for i in range(11)]),   # 11 files
        pull(asp, 102, "2026-11-28T10:00:00Z", [source("Tests/ATests/t.swift")]),                       # no Sources/
        pull(asp, 103, "2026-11-27T10:00:00Z", [source("Sources/A/notes.md")]),                         # not .swift
        pull(asp, 104, "2026-11-26T10:00:00Z", [source(), source("Tests/ATests/t.swift")],
             git_paths=["Sources/A/a.swift"]),                                                          # left out
        pull(asp, 105, "2026-11-25T10:00:00Z", [source("Sources/A/new.swift", "renamed", "Sources/A/old.swift")]),
        pull(asp, 106, "2026-11-24T10:00:00Z", [source()], git_paths=[]),                               # landed before
        pull(asp, 107, "2026-11-23T10:00:00Z", [source()], base="release/1.0"),                         # other base
        pull(asp, 108, "2026-11-22T10:00:00Z", [source()]),
        pull(asp, 109, "2026-11-21T10:00:00Z", [source()]),
        pull(asp, 110, "2026-11-20T10:00:00Z", [source()]),
        pull(asp, 111, "2026-11-19T10:00:00Z", [source()]),
        pull(asp, 112, "2026-11-18T10:00:00Z", [source()]),
        pull(asp, 113, "2026-11-17T10:00:00Z", [source()]),
        pull(asp, 114, "2026-11-16T10:00:00Z", [source()]),
        pull(asp, 115, "2026-11-15T10:00:00Z", [source()]),
        pull(asp, 50, "2025-06-07T23:00:00Z", [source()]),                                              # too early
    ]
    first[2]["changedFiles"] = 11
    second = [pull(col, 200 + i, f"2026-10-{20 - i:02d}T10:00:00Z", [source()]) for i in range(3)]      # fewer than 8
    third = [pull(md, 300 + i, f"2026-09-{20 - i:02d}T10:00:00Z", [source()]) for i in range(10)]
    answers = {}
    for repo, pulls in ((asp, first), (col, second), (md, third)):
        answers[repo] = {"package": repo, "asked": "2026-12-13T00:00:00Z", "defaultBranch": "main",
                         "defaultBranchCommit": "c" * 40, "defaultBranchCommitInTheClone": "c" * 40,
                         "pullRequests": pulls}

    def diff_of(repo, merge):
        return diffs[(repo, merge)]
    return answers, diff_of


def rule_cases():
    answers, diff_of = rule_fixture()
    taken, left_out = apply_rule(json.loads(json.dumps(answers)), diff_of)
    rows, pilot = interleave(taken, {("apple/swift-argument-parser", 108): "A"})
    asp, col, md = (one["repo"] for one in PACKAGES)
    order = [(row["package"], row["pullRequest"]) for row in rows]
    cases = []
    cases.append(("the rule: the latest by the time of merging, not by the order listed",
                  [row["pullRequest"] for row in rows if row["package"] == asp][:2] == [90, 100],
                  str([row["pullRequest"] for row in rows if row["package"] == asp][:2]), "[90, 100]"))
    wanted_order = [(asp, 90), (col, 200), (md, 300), (asp, 100), (col, 201), (md, 301), (asp, 105), (col, 202),
                    (md, 302), (asp, 108), (md, 303), (asp, 109), (md, 304), (asp, 110), (md, 305), (asp, 111),
                    (md, 306), (asp, 112), (md, 307)]
    cases.append(("the rule: rows across packages in turn, a package with fewer than 8 leaving no gap",
                  order == wanted_order and [row["row"] for row in rows] == list(range(1, len(rows) + 1)),
                  f"{len(rows)} rows, {order[:5]}...", f"{len(wanted_order)} rows in turn"))
    cases.append(("the rule: the 9th of each package is the pilot, and none for a package with fewer than 9",
                  [(one["package"], one["pullRequest"], one["pilot"]) for one in pilot] == [(asp, 113, 1), (md, 308, 2)]
                  and all(row["pullRequest"] not in (113, 308) for row in rows),
                  str([(one["package"], one["pullRequest"]) for one in pilot]), "113 and 308, pilot rows 1 and 2"))
    reasons = {one["pullRequest"]: one["reason"] for one in left_out}
    cases.append(("the rule: a pull request whose files differ is left out with its reason, and the next is taken",
                  set(reasons) == {104, 106} and "not the files GitHub lists" in reasons[104]
                  and "landed before" in reasons[106] and 108 in [row["pullRequest"] for row in rows],
                  str(reasons), "104 and 106 left out, each with its reason; 108 taken"))
    taken_numbers = {row["pullRequest"] for row in rows} | {one["pullRequest"] for one in pilot}
    cases.append(("the rule: more than 10 files, no .swift file under Sources/, another base and too early are passed "
                  "over", not taken_numbers & {101, 102, 103, 107, 50}, str(sorted(taken_numbers & {101, 102, 103, 107,
                                                                                                    50})), "none"))
    cases.append(("the rule: a renamed file, listed with its previous name, does not make a pull request differ",
                  105 in taken_numbers and 105 not in reasons, f"105 taken: {105 in taken_numbers}", "taken"))
    cases.append(("the rule: Phase 0's category and step 7 are marked",
                  next(row for row in rows if row["pullRequest"] == 108)["phase0"] == {"inSample": True, "category": "A"}
                  and not next(row for row in rows if row["pullRequest"] == 90)["phase0"]["inSample"],
                  "108 marked A", "108 in Phase 0 with A, 90 not"))
    # The rule with git itself, on a made-up repository: a rename, git without renames gives both names.
    with tempfile.TemporaryDirectory(prefix="telltale-rename-") as scratch:
        repos = Path(scratch)
        folder = repos / BY_REPO[asp]["name"]
        folder.mkdir()
        quiet = ["-c", "user.name=stand-in", "-c", "user.email=stand-in" + "@" + "example.invalid", "-c", "commit.gpgsign=false"]
        git(folder, "init", "--quiet")
        (folder / "Sources" / "A").mkdir(parents=True)
        (folder / "Sources" / "A" / "old.swift").write_text("let a = 1\n" * 20)
        git(folder, "add", ".")
        git(folder, *quiet, "commit", "--quiet", "-m", "base")
        git(folder, "mv", "Sources/A/old.swift", "Sources/A/new.swift")
        git(folder, *quiet, "commit", "--quiet", "-m", "rename")
        merge = git(folder, "rev-parse", "HEAD").stdout.strip()
        parent, paths, _ = git_diff_of(repos)(asp, merge)
        listed = [source("Sources/A/new.swift", "renamed", "Sources/A/old.swift")]
        cases.append(("the rule with git: a rename is the two names in git and in GitHub's list",
                      set(paths) == github_paths(listed) and set(paths) != {one["filename"] for one in listed},
                      str(paths), "['Sources/A/new.swift', 'Sources/A/old.swift']"))
    return cases


MADE_UP_TOOL = {"sha256": "a" * 64, "checkout": {"commit": PINNED_TOOL_COMMIT + "b" * 32,
                                                 "trackedFilesThatDiffer": ["Package.resolved"]}}


def made_up_counts(number, package, receipt=True, reason=None, built=False):
    return {"row": number, "package": package, "pullRequest": 1000 + number, "mergeCommit": "m", "firstParent": "p",
            "builtAgainst": built, "phase0Category": "A" if built else None, "replayedInPhase3Step7": False,
            "receipt": receipt, "reason": reason, "scriptStatus": 0 if receipt else 1, "endedAtLimit": False,
            "scriptLastLine": RECEIPT_LINE if receipt else reason,
            "failBefore": {"result": "noTestNotices", "reason": None, "testsNamed": 0},
            "withEachLineChanged": None, "seconds": {"script": 100.0, "mutants": 50.0, "failBefore": 40.0,
                                                     "receipt": 1.0},
            "over446Seconds": False, "receiptLines": 20 if receipt else None,
            "receiptOver50Lines": False if receipt else None,
            "secondFailBeforeRule": {"runsAgain": False, "why": "it names no test as failing without the change; "
                                                                "7 of 7 tests passed with the change"},
            "secondFailBefore": None, "mutationTool": MADE_UP_TOOL}


def made_up_rows(count=24, without=()):
    return [made_up_counts(number, PACKAGES[(number - 1) % 3]["repo"], receipt=number not in without,
                           reason=None if number not in without else "telltale mutants could not be run.")
            for number in range(1, count + 1)]


def sample_of(all_counts):
    return [{key: one[key] for key in ("row", *IDENTITY)} for one in all_counts]


def layout_with_kept(root, all_counts, sample=None):
    """A made-up step with sample.json and, for each of the counts given, rows/<NN>/row.json (NN from the counts'
    own number, unless the count says where with "folder")."""
    layout = made_up_layout(root)
    layout.sample.write_text(dump({"rows": sample if sample is not None else sample_of(all_counts)}))
    for one in all_counts:
        one = dict(one)
        folder = layout.kept_rows() / one.pop("folder", folder_name(one))
        folder.mkdir(parents=True)
        (folder / "row.json").write_text(dump(one))
        if one["receipt"]:
            (folder / "receipt.md").write_text("# Receipt\n")
    return layout


def quietly(function, *arguments, **named):
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed):
        status = function(*arguments, **named)
    return status, printed.getvalue()


def sheet_cases(root):
    rows = made_up_rows(6, without=(4,))
    text = render_sheet(rows)
    lines = text.splitlines()
    fields_only = all(re.fullmatch(r"\| \d+ \| [a-z]+/[a-z-]+ \| \[\d+\]\(https://github\.com/[a-z]+/[a-z-]+/pull/\d+\) "
                                   r"\| (\[rows/\d\d/receipt\.md\]\(rows/\d\d/receipt\.md\)|no receipt: .+) \|", line)
                      for line in lines[2:])
    cases = [("the sheet: each row holds its number, package, pull request with its address, and receipt or reason, "
              "and nothing else", fields_only and len(lines) == 8 and "no receipt: telltale mutants could not be run."
              in lines[5], lines[5], "row 4: no receipt with its reason"),
             ("the sheet: Y6 passes on the sheet the harness writes", judge_sheet(text, rows, rows)[0] == "pass",
              judge_sheet(text, rows, rows)[1], "pass")]
    added = text.replace("| 2 | apple/swift-collections |", "| 2 | apple/swift-collections (a fix) |")
    cases.append(("the sheet: Y6 fails on a sheet with a word more", judge_sheet(added, rows, rows)[0] == "fail",
                  judge_sheet(added, rows, rows)[1], "fail"))
    titled = text + "\nA summary of what the receipts show.\n"
    cases.append(("the sheet: Y6 fails on a sheet with a line more", judge_sheet(titled, rows, rows)[0] == "fail",
                  judge_sheet(titled, rows, rows)[1], "fail"))
    tallies = json.loads(render_tallies([{**one, "builtAgainst": one["row"] == 1} for one in rows]))
    cases.append(("the tallies: with and without the rows the tool was built against",
                  tallies["all"]["rows"] == 6 and tallies["withoutBuiltAgainst"]["rows"] == 5
                  and tallies["all"]["noReceipt"]["n"] == 1 and len(tallies["phase0BesideFailBefore"]) == 1,
                  f"{tallies['all']['rows']} and {tallies['withoutBuiltAgainst']['rows']} rows", "6 and 5"))
    # Addendum 2: more than 446 seconds is more than 446.
    over = {seconds: row_counts({"row": 1, **sample_of(rows)[0]}, {"receipt": False, "seconds": seconds},
                                root / "no-such-folder")["over446Seconds"] for seconds in (446.0, 446.05)}
    cases.append(("Addendum 2: a row of 446.05 seconds took more than 446, and one of 446 did not",
                  over == {446.0: False, 446.05: True}, str(over), "{446.0: False, 446.05: True}"))
    # The reason of a row without a receipt is the rule's, as the run recorded it, or there is no sheet.
    limit_row = {**made_up_counts(2, PACKAGES[1]["repo"], receipt=False, reason=REASON_LIMIT), "endedAtLimit": True,
                 "scriptStatus": None, "scriptLastLine": "started"}
    good = [rows[0], limit_row, rows[2], rows[3]]
    layout = layout_with_kept(root / "reasons-good", good)
    status, printed = quietly(sheet, layout)
    written = layout.sheet.read_text() if layout.sheet.is_file() else ""
    cases.append(("the sheet: the limit's reason, and the script's last line where it ended with 1, are the rows' reasons",
                  status == 0 and f"no receipt: {REASON_LIMIT} |" in written
                  and "no receipt: telltale mutants could not be run. |" in written,
                  f"status {status}", "the sheet is written with both reasons"))
    others = {
        "the row's clone could not be made": {**made_up_counts(4, PACKAGES[0]["repo"], receipt=False,
                                                               reason="the row's clone could not be made: x"),
                                              "scriptStatus": None, "scriptLastLine": None},
        "a reason that is not the script's last line": {**made_up_counts(4, PACKAGES[0]["repo"], receipt=False,
                                                                         reason="something else"),
                                                        "scriptLastLine": "telltale mutants could not be run."},
        "status 2 with its last line": {**made_up_counts(4, PACKAGES[0]["repo"], receipt=False, reason="a line"),
                                        "scriptStatus": 2, "scriptLastLine": "a line"},
        "another reason where the limit ended it": {**made_up_counts(4, PACKAGES[0]["repo"], receipt=False,
                                                                     reason="a line"),
                                                    "endedAtLimit": True, "scriptStatus": None},
    }
    for index, (name, one) in enumerate(others.items()):
        layout = layout_with_kept(root / f"reasons-{index}", [rows[0], rows[1], rows[2], one])
        status, printed = quietly(sheet, layout)
        cases.append((f"the sheet is not written where a row's reason is not the rule's: {name}",
                      status == 1 and not layout.sheet.exists() and "row 4" in printed,
                      f"status {status}, sheet written: {layout.sheet.exists()}", "status 1, no sheet, row 4 named"))
    # The kept rows must be the sample's: two that both say they are row 1 (in 01 and 02).
    twice = [{**rows[0], "folder": "01"}, {**rows[0], "folder": "02"}, rows[2]]
    layout = layout_with_kept(root / "twice", twice, sample=sample_of(rows[:3]))
    status, printed = quietly(sheet, layout)
    cases.append(("the sheet is not written where two kept rows both say they are row 1",
                  status == 1 and not layout.sheet.exists() and "rows/02/row.json does not agree" in printed,
                  f"status {status}, sheet written: {layout.sheet.exists()}", "status 1, no sheet, 02 named"))
    stray = layout_with_kept(root / "stray", rows[:3] + [{**rows[3], "folder": "07"}], sample=sample_of(rows[:3]))
    status, printed = quietly(sheet, stray)
    cases.append(("the sheet is not written where a folder under rows/ is no row's of the sample",
                  status == 1 and not stray.sheet.exists() and "07" in printed, f"status {status}",
                  "status 1, no sheet, 07 named"))
    return cases


def tally_cases(root):
    rows = made_up_rows(24, without=(5, 9))

    def answers(words, wrong=None, notes=None, upto=24, covered=24):
        out = []
        index = 0
        for one in rows:
            if one["row"] > upto or not one["receipt"]:
                continue
            word = words[index % len(words)]
            mark = (wrong or {}).get(one["row"], "no")
            out.append({"row": one["row"], "do": word, "wrong": mark,
                        "note": (notes or {}).get(one["row"], "a line" if word == "act" or mark == "yes" else "")})
            index += 1
        return {"rowsCovered": covered, "answers": out}

    cases = []

    def end_case(name, given, number, largest=None, check=None):
        try:
            decision = tally_counts(rows, given)
            ok = decision["end"]["number"] == number and (largest is None or decision["largest"] == largest)
            ok = ok and (check is None or check(decision))
            seen = (f"end {decision['end']['number']} ({decision['end']['says'][:40]}), m {decision['rowsCovered']}, "
                    f"largest {decision['largest']}, not sorted {decision['rowsNotSorted'][:4]}")
        except Refused as why:
            ok, seen = False, f"refused: {why}"
        cases.append((name, ok, seen, f"end {number}" + (f", largest {largest}" if largest else "")))

    end_case("tally: a covered row with a receipt and no answer is not refused: end 1's kind, the sort not complete, "
             "the rows missing named", answers(["act"], upto=11, covered=24), 1,
             check=lambda d: not d["sortComplete"] and d["rowsNotSorted"] == [n for n in range(12, 25) if n != 5 and n != 9]
             and "not complete" in d["end"]["says"] and d["counts"]["notSorted"] == {"n": 13, "of": 24}
             and d["counts"]["act"] == {"n": 9, "of": 24})
    end_case("tally: wrong yes for a quarter or more", answers(["nothing"], wrong={r: "yes" for r in (1, 2, 3, 4, 6, 7)}), 2)
    end_case("tally: act and lean half or more", answers(["act", "lean", "nothing", "act", "lean", "act",
                                                          "nothing", "lean", "act", "unreadable", "act"]), 3)
    end_case("tally: otherwise, the largest named", answers(["nothing", "nothing", "unreadable", "act"]), 4, ["nothing"])

    def given(numbers, words, covered=12):
        return {"rowsCovered": covered, "answers": [{"row": r, "do": w, "wrong": "no", "note": "a line" if w == "act"
                                                     else ""} for r, w in zip(numbers, words)]}

    # Rows 1 to 12 covered, 5 and 9 without a receipt: nothing 3, unreadable 3, no receipt 2, act and lean 4.
    end_case("tally: a tie in the fourth, nothing and unreadable",
             given((1, 2, 3, 4, 6, 7, 8, 10, 11, 12), ("nothing", "nothing", "unreadable", "unreadable", "act", "lean",
                                                       "nothing", "unreadable", "act", "lean")),
             4, ["nothing", "unreadable"])
    saved = list(rows)
    # Rows 1 to 12 covered, 2, 5 and 9 without a receipt: nothing 3, unreadable 3, no receipt 3, act and lean 3.
    rows[:] = made_up_rows(24, without=(2, 5, 9))
    end_case("tally: a tie of three in the fourth",
             given((1, 3, 4, 6, 7, 8, 10, 11, 12), ("nothing", "unreadable", "act", "nothing", "unreadable", "lean",
                                                    "nothing", "unreadable", "act")),
             4, ["nothing", "unreadable", "no receipt"])
    # Addendum 2: receipts for rows 1 to 12, none for 13 to 24, and m 24: the count is of 24.
    rows[:] = made_up_rows(24, without=range(13, 25))
    end_case("Addendum 2: receipts for rows 1 to 12, none for 13 to 24, m 24: every count is of 24",
             given(range(1, 13), ["nothing"] * 12, covered=24), 4, ["nothing", "no receipt"],
             check=lambda d: d["rowsCovered"] == 24 and d["counts"]["noReceipt"] == {"n": 12, "of": 24}
             and d["counts"]["nothing"] == {"n": 12, "of": 24} and d["sortComplete"])
    # No covered row has a receipt: no answer is right, and "What decides" is applied to the counts as they are.
    rows[:] = made_up_rows(24, without=range(1, 13))
    end_case("Addendum 2: no covered row has a receipt, no answer: What decides applies to the counts",
             {"rowsCovered": 12, "answers": []}, 4, ["no receipt"],
             check=lambda d: d["sortComplete"] and d["counts"]["noReceipt"] == {"n": 12, "of": 12})
    # A sample of fewer than 12 rows: m is all of them, and the end is the first.
    rows[:] = made_up_rows(10)
    end_case("tally: fewer than 12 rows covered, in a sample of 10", answers(["act"], upto=10, covered=10), 1,
             check=lambda d: d["sortComplete"] and "fewer than 12" in d["end"]["says"])
    rows[:] = saved
    good = answers(["nothing"])
    first = good["answers"][0]
    refusals = [
        ("a first answer that is not one of the four", {**good, "answers": [{**first, "do": "maybe"}]
                                                        + good["answers"][1:]}),
        ("a second answer that is not one of the three", {**good, "answers": [{**first, "wrong": "perhaps"}]
                                                          + good["answers"][1:]}),
        ("an answer without its second part", {**good, "answers": [{key: value for key, value in first.items()
                                                                     if key != "wrong"}] + good["answers"][1:]}),
        ("act without a note", {**good, "answers": [{**first, "do": "act", "note": " "}] + good["answers"][1:]}),
        ("yes without a note", {**good, "answers": [{**first, "wrong": "yes", "note": ""}] + good["answers"][1:]}),
        ("an answer for a row without a receipt", {**good, "answers": good["answers"] + [
            {"row": 5, "do": "nothing", "wrong": "no", "note": ""}]}),
        ("an answer for a row not in the sample", {**good, "answers": good["answers"] + [
            {"row": 25, "do": "nothing", "wrong": "no", "note": ""}]}),
        ("an answer for a row beyond the rows covered", {**answers(["nothing"], covered=12), "rowsCovered": 12}),
        ("two answers for one row", {**good, "answers": good["answers"] + [first]}),
        ("a row that is true and not a number", {**good, "answers": [{**first, "row": True}] + good["answers"][1:]}),
        ("no rowsCovered", {"answers": good["answers"]}),
        ("rowsCovered 11", {**good, "rowsCovered": 11}),
        ("rowsCovered 25, more than the sample's rows", {**good, "rowsCovered": 25}),
        ("rowsCovered that is true", {**good, "rowsCovered": True}),
        ("rowsCovered 12.0", {**good, "rowsCovered": 12.0}),
    ]
    for name, one in refusals:
        try:
            tally_counts(rows, one)
            cases.append((f"tally refuses {name}", False, "counted", "refused"))
        except Refused as why:
            cases.append((f"tally refuses {name}", True, f"refused: {why}", "refused"))
    try:
        read_sort('{"rowsCovered": 12, "answers": [{"row": 1, "do": "act", "do": "nothing", "wrong": "no", '
                  '"note": "a line"}]}')
        cases.append(("tally refuses an answer that gives a key twice", False, "read", "refused"))
    except Refused as why:
        cases.append(("tally refuses an answer that gives a key twice", True, f"refused: {why}", "refused"))
    # A refused tally leaves no decision.json, and one that counts writes it.
    layout = layout_with_kept(root / "tally", rows)
    layout.sort.write_text(dump(good))
    status_good, _ = quietly(tally, layout)
    written = layout.decision.is_file()
    layout.sort.write_text(dump({**good, "answers": [{**first, "row": True}] + good["answers"][1:]}))
    status_bad, printed = quietly(tally, layout)
    cases.append(("tally: a refused tally leaves no decision.json, an earlier one included",
                  status_good == 0 and written and status_bad == 1 and not layout.decision.exists()
                  and "Refused" in printed,
                  f"first {status_good} (written {written}), then {status_bad}, decision.json left: "
                  f"{layout.decision.exists()}", "0 and written, then 1 and none"))
    return cases


def limit_cases(root):
    cases = []
    layout = made_up_layout(root / "limit")
    fixture = root / "limit" / "fixture"
    fixture.mkdir()
    checks, telltale = stand_ins(root / "limit" / "bin")
    settings = Settings(telltale, None, checks=checks, limit=3, second_limit=3, make_clone=stand_in_clone(fixture),
                        watch=None)
    row = {"row": 1, "package": PACKAGES[0]["repo"], "pullRequest": 1, "mergeCommit": "m", "firstParent": "p",
           "behaviour": "hang"}
    result, _ = run_row(row, layout.set_folder() / "01", settings, layout.work / "scratch", [])
    names = ("own-group.pid", "own-session.pid", "orphan.pid", "child.pid")
    pids = [int((fixture / name).read_text()) for name in names if (fixture / name).is_file()]
    left = [pid for pid in pids if not gone(pid)]
    cases.append(("the limit: a script that does not end, with a child, a process in a group of its own, one in a "
                  "session of its own, and one that left the script's tree and session and names the row's folder, is "
                  "ended with all four, and the record says so",
                  len(pids) == 4 and not left and result["endedAtLimit"] and result.get("processesLeft") == []
                  and (result.get("processesEnded") or 0) >= 4,
                  f"{len(pids)} processes noted, {len(left)} left, ended at the limit: {result['endedAtLimit']}, "
                  f"ended {result.get('processesEnded')}, left {result.get('processesLeft')}", "4 noted, 0 left"))
    counts = row_counts(row, result, layout.set_folder() / "01")
    cases.append(("the limit: the row reads no receipt with the limit's reason",
                  counts["receipt"] is False and counts["reason"] == REASON_LIMIT
                  and render_sheet([counts]).splitlines()[2].endswith(f"no receipt: {REASON_LIMIT} |"),
                  str(counts["reason"]), REASON_LIMIT))
    # Status 1, and the second run of fail-before: the same bytes, other bytes, and not run.
    rows = [
        {"row": 2, "package": PACKAGES[0]["repo"], "pullRequest": 2, "mergeCommit": "m", "firstParent": "p",
         "behaviour": "status1"},
        {"row": 3, "package": PACKAGES[0]["repo"], "pullRequest": 3, "mergeCommit": "m", "firstParent": "p",
         "failBeforeMadeUp": made_up_fail_before(["-[T.T testA]"])},
        {"row": 4, "package": PACKAGES[0]["repo"], "pullRequest": 4, "mergeCommit": "m", "firstParent": "p",
         "failBeforeMadeUp": made_up_fail_before(["-[T.T testA]"]), "failBeforeSecond": made_up_fail_before()},
        {"row": 5, "package": PACKAGES[0]["repo"], "pullRequest": 5, "mergeCommit": "m", "firstParent": "p"},
        # Addendum 1: no test named and fewer passed than there were; the fields missing; fields of another type.
        {"row": 6, "package": PACKAGES[0]["repo"], "pullRequest": 6, "mergeCommit": "m", "firstParent": "p",
         "failBeforeMadeUp": made_up_fail_before(counted=7, passed=6)},
        {"row": 7, "package": PACKAGES[0]["repo"], "pullRequest": 7, "mergeCommit": "m", "firstParent": "p",
         "failBeforeMadeUp": {"result": "noTestNotices", "tests": {"failWithoutIt": []}}},
        {"row": 8, "package": PACKAGES[0]["repo"], "pullRequest": 8, "mergeCommit": "m", "firstParent": "p",
         "failBeforeMadeUp": {"result": "noTestNotices",
                              "tests": {"failWithoutIt": "-[T.T testA]", "withTheChange": "7",
                                        "passedWithTheChange": True}}},
        {"row": 9, "package": PACKAGES[0]["repo"], "pullRequest": 9, "mergeCommit": "m", "firstParent": "p",
         "failBeforeMadeUp": ["not", "an", "object"]},
    ]
    settings.limit = 30
    settings.tool_record = MADE_UP_TOOL
    results = {one["row"]: run_row(one, layout.set_folder() / folder_name(one), settings, layout.work / "scratch",
                                   [])[0] for one in rows}
    cases.append(("a script that ends with 1: no receipt, and the reason is its last line",
                  results[2]["receipt"] is False and results[2]["reason"].startswith("telltale mutants could not be run"),
                  str(results[2]["reason"]), "the last line"))
    cases.append(("fail-before a second time where the first names a test: the same bytes, and other bytes",
                  (results[3]["second"] or {}).get("sameBytes") is True
                  and (results[4]["second"] or {}).get("sameBytes") is False,
                  f"{(results[3]['second'] or {}).get('sameBytes')} and {(results[4]['second'] or {}).get('sameBytes')}",
                  "True and False"))
    seconds = results[5]["checkSeconds"]
    cases.append(("fail-before is not run again where it names no test and as many passed as there were; each "
                  "check's seconds are read",
                  results[5]["second"] is None and None not in seconds.values() and results[5]["receipt"] is True
                  and results[5]["secondRule"]["runsAgain"] is False,
                  f"second {results[5]['second']}, rule {results[5]['secondRule']}, seconds {seconds}",
                  "none, the rule False, three numbers"))
    counts = {number: row_counts(one, results[number], layout.set_folder() / folder_name(one))
              for number, one in ((one["row"], one) for one in rows)}

    def record(number):
        return counts[number]["secondFailBeforeRule"] or {}

    cases.append(("Addendum 1: a test named, a second run, and row.json says why",
                  results[3]["second"] is not None and record(3).get("runsAgain") is True
                  and "names 1 test" in record(3).get("why", ""),
                  f"second ran: {results[3]['second'] is not None}, row.json {record(3)}",
                  "ran, runsAgain True, names 1 test"))
    cases.append(("Addendum 1: no test named and 6 of 7 passed with the change, a second run",
                  results[6]["second"] is not None and results[6]["second"]["sameBytes"] is True
                  and record(6).get("runsAgain") is True and "6 of 7 tests passed" in record(6).get("why", ""),
                  f"second {results[6]['second']}, row.json {record(6)}", "ran, the same bytes, runsAgain True"))
    cases.append(("Y9: run records the mutation tool in result.json, and keep's row.json has it",
                  results[5].get("mutationTool") == MADE_UP_TOOL
                  and row_counts(rows[3], results[5], layout.set_folder() / "05").get("mutationTool") == MADE_UP_TOOL,
                  str(results[5].get("mutationTool")), str(MADE_UP_TOOL)))
    unread = [7, 8, 9]
    cases.append(("Addendum 1: the counts missing, fields of another type, or an output that is no object: no "
                  "crash, no second run, and the record says the rule could not be read",
                  all(results[n]["second"] is None and results[n]["secondRule"]["runsAgain"] is None
                      and record(n).get("runsAgain") is None
                      and "the rule could not be read" in record(n).get("why", "") for n in unread)
                  and "tests.withTheChange is missing" in record(7)["why"]
                  and "tests.failWithoutIt is not a list" in record(8)["why"]
                  and "tests.passedWithTheChange is not a whole number" in record(8)["why"]
                  and counts[8]["failBefore"]["testsNamed"] == 0 and counts[9]["failBefore"] is None,
                  "; ".join(f"row {n}: {record(n)}" for n in unread),
                  "runsAgain None and 'the rule could not be read' for rows 7, 8 and 9"))
    cases += started_fails_case(root / "started")
    cases += left_running_case(root / "left")
    return cases


def started_fails_case(base):
    """The function that notes the script's session fails: the script and what it started are ended first."""
    base.mkdir(parents=True)
    script = "sleep 1000 & echo $! > child.pid; while true; do sleep 1; done"

    noted = []

    def started(pid):
        noted.append(pid)
        deadline = time.monotonic() + 10
        while not (base / "child.pid").is_file() and time.monotonic() < deadline:
            time.sleep(0.05)
        time.sleep(0.2)
        raise OSError("the session's file could not be written")

    raised = False
    try:
        run_limited(["bash", "-c", script], base, 30, base / "out.txt", base / "err.txt", started, marks=(base,))
    except OSError:
        raised = True
    child = int((base / "child.pid").read_text().strip() or 0) if (base / "child.pid").is_file() else None
    script_gone = bool(noted) and gone(noted[0])
    ok = raised and child is not None and gone(child) and script_gone
    return [("the limit: where noting the script's session fails, the script and its child are ended before the error "
             "goes up", ok, f"the error went up: {raised}, the child gone: {child is not None and gone(child)}, the "
                            f"script gone: {script_gone}", "the error goes up, nothing left")]


def left_running_case(base):
    """A process that cannot be ended (a stand-in for kill refuses it): the row has no result, the run stops with a
    line that says so, and the next row is not started."""
    layout = made_up_layout(base)
    fixture = base / "fixture"
    fixture.mkdir()
    checks, telltale = stand_ins(base / "bin")
    protected = []

    def kill(pid, signum):
        if not protected and (fixture / "child.pid").is_file():
            protected.append(int((fixture / "child.pid").read_text()))
        if pid in protected:
            return
        os.kill(pid, signum)

    settings = Settings(telltale, None, checks=checks, limit=3, second_limit=3, make_clone=stand_in_clone(fixture),
                        watch=None, kill=kill, end_wait=3)
    rows = [{"row": 10, "package": PACKAGES[0]["repo"], "pullRequest": 10, "mergeCommit": "m", "firstParent": "p",
             "behaviour": "hang"},
            {"row": 11, "package": PACKAGES[0]["repo"], "pullRequest": 11, "mergeCommit": "m", "firstParent": "p"}]
    printed = io.StringIO()
    try:
        with contextlib.redirect_stdout(printed):
            status = run_rows(rows, layout.set_folder(), settings, layout)
    finally:
        for pid in protected:
            with contextlib.suppress(OSError):
                os.kill(pid, signal.SIGKILL)
        for name in ("own-group.pid", "own-session.pid", "orphan.pid"):
            if (fixture / name).is_file():
                with contextlib.suppress(OSError, ValueError):
                    os.kill(int((fixture / name).read_text()), signal.SIGKILL)
    invocations = (fixture / "invocations").read_text().split() if (fixture / "invocations").is_file() else []
    text = printed.getvalue()
    ok = (status == 1 and "Stopped at row 10" in text and "could not be ended" in text and "11" not in invocations
          and not (layout.set_folder() / "10" / "result.json").exists() and protected and gone(protected[0])
          and protected == (read_json(layout.set_folder() / "10" / "left.json") or {}).get("processesLeft"))
    return [("the limit: a process that cannot be ended stops the run with a line that says so, and the next row is not "
             "started", bool(ok), f"status {status}, printed {text.strip()[-160:]!r}, rows started {invocations}",
             "status 1, 'Stopped at row 10 ... could not be ended', row 11 not started")]


def resume_cases(root, script):
    cases = []
    layout = made_up_layout(root / "resume")
    fixture = root / "resume" / "fixture"
    fixture.mkdir()
    checks, telltale = stand_ins(root / "resume" / "bin")
    rows = [{"row": number, "package": PACKAGES[0]["repo"], "pullRequest": number, "mergeCommit": "m",
             "firstParent": "p", "behaviour": "hang-once" if number == 2 else "ok"} for number in (1, 2, 3)]
    description = root / "resume" / "fixture.json"
    description.write_text(dump({"step": str(layout.step), "work": str(layout.work), "root": str(root),
                                 "telltale": str(telltale), "checks": str(checks), "limit": 60,
                                 "fixture": str(fixture), "rows": rows}))
    code = ("import importlib.util, sys\nsys.dont_write_bytecode = True\n"
            "spec = importlib.util.spec_from_file_location('replay', sys.argv[1])\n"
            "module = importlib.util.module_from_spec(spec)\nspec.loader.exec_module(module)\n"
            "sys.exit(module.fixture_run(sys.argv[2]))\n")
    harness = subprocess.Popen([sys.executable, "-c", code, str(script), str(description)], stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL)
    deadline = time.monotonic() + 60
    while not (fixture / "started").exists() and time.monotonic() < deadline and harness.poll() is None:
        time.sleep(0.1)
    harness.send_signal(signal.SIGINT)
    status = harness.wait(timeout=60)
    child = int((fixture / "child.pid").read_text()) if (fixture / "child.pid").is_file() else None
    first = (layout.set_folder() / "02" / "out" / "first-attempt.txt").is_file()
    cases.append(("a run stopped in row 2: its processes are ended and row 2 has no result",
                  child is not None and gone(child) and first
                  and not (layout.set_folder() / "02" / "result.json").exists()
                  and (layout.set_folder() / "01" / "result.json").is_file() and status == 130,
                  f"status {status}, the child gone: {child is not None and gone(child)}, row 2's result: "
                  f"{(layout.set_folder() / '02' / 'result.json').exists()}", "ended, no result for row 2"))
    (fixture / "release").write_text("")
    again = subprocess.run([sys.executable, "-c", code, str(script), str(description)], capture_output=True, text=True)
    invocations = (fixture / "invocations").read_text().split("\n")
    runs = [line.split()[0] for line in invocations if line.strip() and not line.startswith("second")]
    cases.append(("started again: row 1 is not run again, row 2 is started from nothing, row 3 is run once",
                  again.returncode == 0 and runs == ["1", "2", "2", "3"]
                  and not (layout.set_folder() / "02" / "out" / "first-attempt.txt").exists()
                  and all((layout.set_folder() / name / "result.json").is_file() for name in ("01", "02", "03")),
                  f"the stand-in was started for rows {runs}", "1, 2, 2, 3, and row 2's first files gone"))
    return cases


def keep_cases(root):
    cases = []
    layout = made_up_layout(root / "keep")
    host, other_host = "made-up-host-name", "fixture-host"
    patterns = private_patterns(extra_hosts=(host, other_host))
    rows = [{"row": 1, "package": PACKAGES[0]["repo"], "pullRequest": 1, "mergeCommit": "m", "firstParent": "p",
             "phase0": {"inSample": False, "category": None}, "replayedInPhase3Step7": False}]
    layout.sample.write_text(dump({"rows": rows}))
    folder = layout.set_folder() / "01"
    (folder / "out" / "receipt").mkdir(parents=True)
    good_result = {"row": 1, "package": PACKAGES[0]["repo"], "pullRequest": 1, "mergeCommit": "m", "firstParent": "p",
                   "receipt": True, "reason": None, "status": 0, "endedAtLimit": False, "seconds": 10.0,
                   "lines": [[10.0, RECEIPT_LINE]], "checkSeconds": {"mutants": 5.0, "failBefore": 4.0, "receipt": 1.0},
                   "second": None, "mutationTool": MADE_UP_TOOL}
    clones = {name: {"head": "c" * 40, "status": ""} for name in CLONES}

    def write(changes=None, result=None, clones_before=None):
        for path in (folder / "out" / "receipt").iterdir():
            path.unlink()
        files = {"out/receipt/receipt.md": "# Receipt\n", "out/receipt/receipt.json": dump(MADE_UP_RECEIPT),
                 "out/receipt/receipt.sarif": dump({"runs": []}), "out/mutants.json": dump({"schema": "x"}),
                 "out/fail-before.json": dump(made_up_fail_before()), "out/fail-before-times.json": dump({"parts": []})}
        files.update(changes or {})
        for name, text in files.items():
            if text is None:
                (folder / name).unlink(missing_ok=True)
            else:
                (folder / name).write_text(text)
        (folder / "result.json").write_text(dump(good_result if result is None else result))
        (layout.work / "clones-before.json").write_text(dump(clones if clones_before is None else clones_before))
        (layout.work / "clones-after.json").write_text(dump(clones))

    def nothing_written():
        return not layout.kept_rows().exists() and not (layout.runs / "clones.json").exists()

    def clear():
        shutil.rmtree(layout.kept_rows(), ignore_errors=True)
        (layout.runs / "clones.json").unlink(missing_ok=True)

    write()
    status, _ = quietly(keep, layout, patterns=patterns)
    cases.append(("keep: files with nothing private are kept, with row.json and the record of the clones",
                  status == 0 and (layout.kept_rows() / "01" / "row.json").is_file()
                  and (layout.kept_rows() / "01" / "receipt.md").is_file() and (layout.runs / "clones.json").is_file(),
                  f"status {status}", "kept"))
    clear()
    write({"out/fail-before.json": dump({"filesKept": [{"path": "Package@swift-5.7.swift", "why": "manifest"},
                                                       {"path": "Sources/Package@swift-6.0.swift"}],
                                         "note": "It changed Package@swift-5.10.swift.",
                                         "tests": {"failWithoutIt": []}})})
    status, printed = quietly(keep, layout, patterns=patterns)
    cases.append(("keep: the name of a manifest for one version of Swift, alone, in a path or at a sentence's end, is "
                  "not taken for an address", status == 0 and (layout.kept_rows() / "01" / "fail-before.json").is_file(),
                  f"status {status} {printed.strip()[-120:]}", "kept"))
    clear()
    address = "somebody" + "@" + "example.invalid"
    bad = [
        ("a path of this machine in receipt.md", {"out/receipt/receipt.md": "# Receipt\n\nSee /Users/somebody/x\n"},
         None, None, "receipt.md", "line 3"),
        ("a path in capitals in mutants.json", {"out/mutants.json": dump({"log": "/VOLUMES/Disk/x"})},
         None, None, "mutants.json", "$.log"),
        ("an address of e-mail only as JSON decodes it", {"out/fail-before.json": '{"reason": "somebody\\u0040Example'
                                                                                 '.INVALID"}\n'},
         None, None, "fail-before.json", "$.reason"),
        ("a path with JSON's escaped slash", {"out/receipt/receipt.json": '{"text": "\\/private\\/var\\/x"}\n'},
         None, None, "receipt.json", "with JSON's escapes read"),
        ("the host's name in receipt.sarif", {"out/receipt/receipt.sarif": dump({"runs": [{"host": host.upper()}]})},
         None, None, "receipt.sarif", "$.runs[0].host"),
        ("a path under the opt folder in a key", {"out/fail-before-times.json": dump({"/opt/x": 1})},
         None, None, "fail-before-times.json", "(a key)"),
        ("an address beside a manifest's name", {"out/fail-before.json": dump(
            {"filesKept": [{"path": "Package@swift-5.7.swift"}, {"path": address}]})},
         None, None, "fail-before.json", "$.filesKept[1].path"),
        # The points of the outside review.
        ("an address in a clone's git status, in runs/clones.json", {}, None,
         {**clones, CLONES[0]: {"head": "c" * 40, "status": f"?? notes-from-{address}.txt\n"}},
         "runs/clones.json", "status"),
        ("the host's name in another case, joined by hyphens", {"out/receipt/receipt.md": "# FIXTURE-HOST-build.log\n"},
         None, None, "receipt.md", "line 1"),
        ("the host's name in the name of a receipt's file", {"out/receipt/FIXTURE-HOST-build.log": "a line\n"},
         None, None, "FIXTURE-HOST-build.log", "the file's name"),
        ("an address whose local part is quoted", {"out/mutants.json": dump({"log": '"qa"@example.invalid'})},
         None, None, "mutants.json", "$.log"),
        ("a manifest's name with a domain joined to it", {"out/mutants.json": dump(
            {"log": "Package@swift-5.7.swift.example.org"})}, None, None, "mutants.json", "$.log"),
        ("a path behind a key given twice and escapes", {"out/fail-before.json":
                                                         '{"detail":"\\u002fUsERs\\u002ffixture","detail":"ok"}\n'},
         None, None, "fail-before.json", "$.detail"),
        ("the script's last line holding a path, as the reason of a row without a receipt", {}, {
            **good_result, "receipt": False, "status": 1, "reason": "cannot open /Users/somebody/x",
            "lines": [[3.0, "cannot open /Users/somebody/x"]]}, None, "row.json", "$.scriptLastLine"),
    ]
    for name, change, result, clones_before, file_name, field in bad:
        write(change, result, clones_before)
        status, text = quietly(keep, layout, patterns=patterns)
        named = any(file_name in line and field in line for line in text.splitlines())
        said = "script's last line" in text if "last line" in name else True
        cases.append((f"keep refuses {name}, naming the file and the field, and writes nothing",
                      status == 1 and named and said and nothing_written()
                      and (field == "the file's name" or (host not in text.lower() and other_host not in text.lower())),
                      f"status {status}, named: {named}, written: {not nothing_written()}",
                      "status 1, named, nothing written"))
        clear()
    # A result that is not the sample's row, or says there is a receipt that is not there.
    refusals = [
        ("a result that says there is a receipt where receipt.md is not there", {"out/receipt/receipt.md": None},
         None, "out/receipt/receipt.md is not there"),
        ("a result that names another merge commit", {}, {**good_result, "mergeCommit": "other"}, "mergeCommit"),
        ("a result that names another base", {}, {**good_result, "firstParent": "other"}, "firstParent"),
        ("a result that names another package", {}, {**good_result, "package": PACKAGES[1]["repo"]}, "package"),
        ("a result that names another pull request", {}, {**good_result, "pullRequest": 2}, "pullRequest"),
        ("a result that says it is another row", {}, {**good_result, "row": 2}, "row"),
        ("a result whose row is true", {}, {**good_result, "row": True}, "row"),
    ]
    for name, change, result, word in refusals:
        write(change, result)
        status, text = quietly(keep, layout, patterns=patterns)
        cases.append((f"keep refuses {name}, saying which row", status == 1 and "row 1" in text and word in text
                      and nothing_written(), f"status {status}: {text.strip()[-150:]}", "status 1, row 1 named"))
        clear()
    return cases


def check_cases(root):
    """check on made-up steps: what it writes, Y2 and Y6 with kept rows that are not the sample's, Y3 and Y9."""
    cases = []
    patterns = private_patterns(extra_hosts=("made-up-host-name",))
    rows = made_up_rows(6, without=(4,))
    layout = layout_with_kept(root / "check-good", rows)
    quietly(sheet, layout)

    def rule_fails():
        raise OSError("cannot run /Users/somebody/x/replay.py")

    first_status, first = quietly(check, layout, rule_again=rule_fails, patterns=patterns)
    written = (layout.runs / "check.json").read_text()
    first_y5 = json.loads(written)["Y5"]["verdict"]
    _, second = quietly(check, layout, rule_again=rule_fails, patterns=patterns)
    again = (layout.runs / "check.json").read_text()
    verdicts = json.loads(again)
    cases.append(("check: an exception with a path of this machine in it is not written, Y1 is unknown, and a second "
                  "check gives Y5 as the first did",
                  "/Users/" not in written and "/Users/" not in first and "/Users/" not in again
                  and verdicts["Y1"]["verdict"] == "unknown" and first_y5 == verdicts["Y5"]["verdict"] == "pass"
                  and not private_hits_in_text(again, "check.json", patterns, as_json=True),
                  f"Y1 {verdicts['Y1']}, Y5 {first_y5} then {verdicts['Y5']['verdict']}",
                  "no path written, Y1 unknown, Y5 pass both times"))
    _, printed = quietly(check, layout, rule_again=lambda: (None, "it said /Users/somebody/x"), patterns=patterns)
    written = (layout.runs / "check.json").read_text()
    cases.append(("check: a note that would hold a path is not written, and Y5 reads what is written",
                  "/Users/" not in written and "/Users/" not in printed
                  and json.loads(written)["Y1"]["seen"] == NOT_WRITTEN,
                  json.loads(written)["Y1"]["seen"], NOT_WRITTEN))
    parsed = read_rule_again(1, "")
    cases.append(("check: Y1 takes from sample --check only its count of files, and is unknown without it",
                  parsed[0] is None and read_rule_again(0, "x\n3 of 3 files are what the rule gives with no network.\n")
                  == (True, "3 of 3 files are what the rule gives with no network")
                  and read_rule_again(1, "2 of 3 files are what the rule gives with no network.\n")[0] is False,
                  str(parsed), "None, then True and False"))
    good = json.loads(written)
    cases.append(("check: Y2 and Y6 pass on kept rows that are the sample's, with the sheet the harness writes",
                  good["Y2"]["verdict"] == "pass" and good["Y6"]["verdict"] == "pass",
                  f"Y2 {good['Y2']}, Y6 {good['Y6']}", "pass and pass"))
    # Two kept rows that both say they are row 1, in 01 and 02, and the sheet the earlier harness wrote from them.
    twice = [{**rows[0], "folder": "01"}, {**rows[0], "folder": "02"}, rows[2]]
    layout = layout_with_kept(root / "check-twice", twice, sample=sample_of(rows[:3]))
    layout.sheet.write_text(render_sheet([rows[0], rows[0], rows[2]]))
    quietly(check, layout, rule_again=lambda: (True, "made up"), patterns=patterns)
    verdicts = json.loads((layout.runs / "check.json").read_text())
    cases.append(("check: two kept rows that both say they are row 1: Y2 and Y6 do not pass",
                  verdicts["Y2"]["verdict"] == "fail" and verdicts["Y6"]["verdict"] == "fail",
                  f"Y2 {verdicts['Y2']['verdict']}, Y6 {verdicts['Y6']}", "fail and fail"))
    # Y3 (Addendum 2): unknown unless the records before and after each cover all three clones.
    same = {name: {"head": "c" * 40, "status": ""} for name in CLONES}
    two = {name: same[name] for name in CLONES[:2]}
    y3 = {"no clone recorded": judge_clones({"before": {}, "after": {}}, [])[0],
          "two of three": judge_clones({"before": two, "after": two}, [])[0],
          "none before": judge_clones({"after": same}, [])[0],
          "all three, the same": judge_clones({"before": same, "after": same}, [])[0],
          "one changed": judge_clones({"before": same, "after": {**same, CLONES[1]: {"head": "d" * 40,
                                                                                   "status": ""}}}, [])[0],
          "a path outside the step": judge_clones({"before": same, "after": same}, ["PLAN.md"])[0]}
    cases.append(("Y3: unknown with no clone or two of three recorded, pass with all three the same, fail where one "
                  "changed", y3 == {"no clone recorded": "unknown", "two of three": "unknown", "none before": "unknown",
                                    "all three, the same": "pass", "one changed": "fail",
                                    "a path outside the step": "fail"}, str(y3), "unknown, unknown, unknown, pass, "
                                                                                 "fail, fail"))
    # Y9: pass only with the record, at the commit pinned, with nothing but Package.resolved differing.
    sample = sample_of(rows)

    def y9(record, which=None):
        counts = [{**one, "mutationTool": record if which is None or one["row"] in which else MADE_UP_TOOL}
                  for one in rows]
        return judge_tool(counts, sample, [], [])[0]

    checkout = MADE_UP_TOOL["checkout"]
    y9s = {"pinned, Package.resolved differs": y9(MADE_UP_TOOL),
           "pinned, nothing differs": y9({**MADE_UP_TOOL, "checkout": {**checkout, "trackedFilesThatDiffer": []}}),
           "no record": y9(None),
           "no record for one row": y9(None, which={3}),
           "in no checkout": y9({**MADE_UP_TOOL, "checkout": None}),
           "another commit": y9({**MADE_UP_TOOL, "checkout": {**checkout, "commit": "f" * 40}}),
           "another file differs": y9({**MADE_UP_TOOL, "checkout": {
               **checkout, "trackedFilesThatDiffer": ["Package.resolved", "Sources/x.swift"]}}),
           "what differs not read": y9({**MADE_UP_TOOL, "checkout": {**checkout, "trackedFilesThatDiffer": None}}),
           "two tools": y9({**MADE_UP_TOOL, "sha256": "e" * 64}, which={2}),
           "a row not kept": judge_tool([], sample, [1], [])[0]}
    wanted = {name: "pass" if name.startswith("pinned") else "unknown" for name in y9s}
    cases.append(("Y9: pass with the record at the commit pinned and only Package.resolved differing; else unknown, "
                  "never fail", y9s == wanted, str(y9s), str(wanted)))
    return cases


def tool_cases(root):
    """Y9's record on a made-up checkout of a mutation tool: the checksum, the commit, the tracked files that differ,
    relative to the checkout, and no path of this machine."""
    cases = []
    folder = root / "tool-checkout"
    (folder / "Sources").mkdir(parents=True)
    quiet = ["-c", "user.name=stand-in", "-c", "user.email=stand-in" + "@" + "example.invalid", "-c",
             "commit.gpgsign=false"]
    git(folder, "init", "--quiet")
    for name in ("Package.swift", "Package.resolved", "Sources/x.swift"):
        (folder / name).write_text("one\n")
    (folder / ".gitignore").write_text(".build/\n")
    git(folder, "add", ".")
    git(folder, *quiet, "commit", "--quiet", "-m", "base")
    commit = git(folder, "rev-parse", "HEAD").stdout.strip()
    tool = folder / ".build" / "release" / "swift-mutator"
    tool.parent.mkdir(parents=True)
    tool.write_bytes(b"made-up executable\n")
    (folder / "untracked.txt").write_text("x\n")
    clean = tool_record(tool)
    (folder / "Package.resolved").write_text("two\n")
    resolved = tool_record(tool)
    (folder / "Sources" / "x.swift").write_text("two\n")
    git(folder, "mv", "Package.swift", "Renamed.swift")
    more = tool_record(tool)
    loose = root / "tool-loose"
    loose.mkdir()
    (loose / "swift-mutator").write_bytes(b"made-up executable\n")
    alone = tool_record(loose / "swift-mutator")
    text = dump([clean, resolved, more, alone])
    cases.append(("Y9: the record holds the checksum, the commit and the tracked files that differ, untracked ones "
                  "aside, relative to the checkout",
                  clean["sha256"] == hashlib.sha256(b"made-up executable\n").hexdigest()
                  and clean["checkout"] == {"commit": commit, "trackedFilesThatDiffer": []}
                  and resolved["checkout"]["trackedFilesThatDiffer"] == ["Package.resolved"]
                  and more["checkout"]["trackedFilesThatDiffer"] == ["Package.resolved", "Package.swift",
                                                                     "Renamed.swift", "Sources/x.swift"],
                  f"{clean['checkout']}, {resolved['checkout']['trackedFilesThatDiffer']}, "
                  f"{more['checkout']['trackedFilesThatDiffer']}", "[], [Package.resolved], four names"))
    cases.append(("Y9: a file in no git checkout is recorded with its checksum and no checkout; no record holds a path",
                  alone["checkout"] is None and alone["sha256"] == clean["sha256"] and str(root) not in text
                  and str(root.resolve()) not in text and not private_hits_in_text(text, "", PRIVATE),
                  f"{alone}", "no checkout, no path"))
    return cases


def lock_cases(root):
    """Point 18 of the review: a second run while one holds the lock refuses, and a run that crashed leaves no lock."""
    layout = made_up_layout(root / "lock")
    code = ("import fcntl, sys, time\nheld = open(sys.argv[1], 'a')\nfcntl.flock(held.fileno(), fcntl.LOCK_EX)\n"
            "print('held', flush=True)\ntime.sleep(1000)\n")
    holder = subprocess.Popen([sys.executable, "-c", code, str(layout.work / "lock")], stdout=subprocess.PIPE,
                              text=True)
    try:
        holder.stdout.readline()
        second = take_lock(layout)
        refused = second is None
        if second is not None:
            second.close()
    finally:
        holder.kill()
        holder.wait()
    after = take_lock(layout)
    free = after is not None
    if after is not None:
        after.close()
    return [("a second run while one holds the lock refuses, and a run that was killed leaves the lock free",
             refused and free, f"refused while held: {refused}, free after the holder was killed: {free}",
             "refused, then free")]


def self_test():
    script = Path(__file__).resolve()
    results = []
    with tempfile.TemporaryDirectory(prefix="telltale-replay-self-test-") as scratch:
        root = Path(scratch)
        for group in (rule_cases, lambda: sheet_cases(root / "sheet"), lambda: tally_cases(root / "tally"),
                      lambda: limit_cases(root), lambda: resume_cases(root, script), lambda: keep_cases(root),
                      lambda: check_cases(root / "check"), lambda: tool_cases(root / "tool"),
                      lambda: lock_cases(root)):
            try:
                found = group()
            except Exception as why:  # a case that cannot be run is not as it should be
                found = [(f"a group of cases could not be run: {type(why).__name__}", False, str(why)[:200], "run")]
            for case in found:
                results.append(case)
                name, ok, seen, wanted = case
                print(f"{'as it should be' if ok else 'NOT as it should be'}: {name}\n    gave: {seen}\n"
                      f"    wanted: {wanted}")
    good = sum(1 for one in results if one[1])
    print(f"{good} of {len(results)} cases as they should be.")
    return 0 if good == len(results) else 1


# ------------------------------------------------------------------------------------------------- main


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("sample")
    one.add_argument("--check", action="store_true")
    one = commands.add_parser("run")
    one.add_argument("--tool")
    one.add_argument("--pilot", action="store_true")
    one.add_argument("--row", type=int)
    one = commands.add_parser("try")
    one.add_argument("package")
    one.add_argument("pull_request", type=int)
    one.add_argument("--tool")
    one = commands.add_parser("keep")
    one.add_argument("--pilot", action="store_true")
    commands.add_parser("sheet")
    commands.add_parser("tally")
    commands.add_parser("check")
    commands.add_parser("self-test")
    arguments = parser.parse_args()
    layout = Layout()
    if arguments.command == "sample":
        return sample_check(layout) if arguments.check else sample(layout)
    if arguments.command == "run":
        return run(layout, arguments.tool, arguments.pilot, arguments.row)
    if arguments.command == "try":
        return try_one(layout, arguments.package, arguments.pull_request, arguments.tool)
    if arguments.command == "keep":
        return keep(layout, arguments.pilot)
    if arguments.command == "sheet":
        return sheet(layout)
    if arguments.command == "tally":
        return tally(layout)
    if arguments.command == "check":
        return check(layout)
    return self_test()


if __name__ == "__main__":
    sys.exit(main())
