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
own) as "What is run" says. It refuses to start a row of the sample (not of the pilot, not `try`) unless
covered.json is there, is well formed and is committed: tracked, and the same as at HEAD, staged or not; it says
which of these is missing, and records in each row's result.json the m and the commit of covered.json it ran with.
covered.json is the number of rows covered, which the owner names, and commits, before the sample is run
(Addendum 3 of ACCEPTANCE.md):

    {"rowsCovered": 24, "named": "2026-12-14"}

"rowsCovered" is a whole number from 12 (or the sample's rows, if fewer) to the sample's rows, and "named" the day it
was named, as YYYY-MM-DD; no other field, and no key twice. This script never writes it.

A row's project is a new clone of the clone under .work/repos/: `git clone --no-checkout --no-hardlinks`, then a
fetch from it of its remote-tracking refs (where the merge commits are), then the merge commit checked out, detached;
the clone under .work/repos/ is only read. action/checks.sh runs with .build/release/telltale of this checkout (the
workflow builds telltale with -c release; it refuses if that file is not there or is older than a file under Sources/
or Package.swift), the mutation tool given with --tool, the first parent as the base and a configuration with the
package's test arguments and no "checks". The record of the mutation tool (Y9) is taken for every row just before
its script starts. The script runs in a session of its own, with a limit of 40 minutes from its start. While it
runs, the process table (`ps`, with each process's start) is looked at every half second, and each process in its
session or with a parent that is the script's is kept as the script's with its pid and its start, so that a pid used
again later is not taken for it. At the limit, after the script ends by itself, and before an error goes up once the
script is started, what is the script's is stopped, looked for again until nothing new is found, and ended, and
looked for and ended again until none is left (end_all). Nothing else is ended: a process whose command line names
the row's folder or the scratch folder and that was never seen as the script's is recorded and the run stops with a
line that says so. Where `ps` fails or gives a table without this process, that is never read as no process: the
script's process group is ended by signal, the script is waited for with a limit, and the row has no outcome.

A row's outcome (Addendum 3): a receipt where the script ended with status 0 and left a receipt.md that is not empty;
otherwise no receipt, with "the checks did not end in 40 minutes" where the limit ended it, and else "the script
ended with status n", followed by ": " and the script's last line that is not blank where it wrote one
(status_reason, outcome_of). A row has no outcome where the harness failed before the script ended or could not end
or see what it started: the clone could not be made, the run was stopped from outside, a process could not be ended,
the table could not be read, or a signal ended the script that the harness did not send. Nothing that looks like a
result is written then, the row is started again from nothing on the next run, and the run stops. Each start of a
row, and of its second run of fail-before, is recorded in .work/phase4-step3/<sample|pilot>/starts.json before it
begins, with its outcome, or with its cause in plain words and no path; a start that the machine's going down cut
short keeps the cause it was given at its start, that it recorded none. Processes that could not be ended, and those
that were not the script's, are recorded with pid and start in .work/phase4-step3/left.json, and no row is started
while one of them is there (the same pid with the same start), or while a process names the row's folder or the
scratch folder.

The moment each line of the script's standard output arrives is noted, and each check's seconds are read from them. A
row whose first fail-before.json names a test as failing without the change, or counts fewer tests that passed with
the change than tests with the change (tests.passedWithTheChange less than tests.withTheChange; Addendum 1 of
ACCEPTANCE.md), runs `telltale fail-before` a second time with the same base, project and test arguments, a new work
folder and a limit of 20 minutes, and records whether its output is the first's byte for byte. The row's outcome and
its files are made durable (flushed to the disk, result.json by a replace that a crash cannot leave half done) before
the second run starts, with the second run "to be made". A run stopped during the second run leaves the outcome as it
is; the next run makes only the second run again, in a new clone. result.json and row.json record whether the rule
called for a second run and why, or that the rule could not be read from the output (none, a field missing or of
another type, names that are not strings, or more tests passed than there were): no second run is made then, and
that is not counted as none needed. Then the row's clone and work folders are removed; its outputs and logs stay in
.work/phase4-step3/<sample|pilot>/<NN>/. A row with an outcome is not run again; a result.json of an earlier harness,
which does not record when its script started, is not taken for one: the run stops and says so. Before the first run
of anything, and after each run, the checked-out commit and `git status --porcelain` of each clone under .work/repos/
are written, with the moment, to .work/phase4-step3/clones-before.json and clones-after.json (Y3); a row after which a
clone differs stops the run. One run goes at a time (a lock on .work/phase4-step3/lock).

`try` runs one pull request of Phase 0's sample that is in neither sample.json nor pilot.json, as a row is run, into
.work/phase4-step3/try/<name>-<number>/, with the merge commit Phase 0 recorded, prints the first parent Phase 0
recorded beside the clone's, and then puts what `keep` would keep of it into kept/ there, saying what the scan and
the validator of a row would refuse. It writes nothing else.

The record of the mutation tool (Y9) is the SHA-256 of the file given and, where that file lies inside a git
checkout, the commit checked out there and the tracked files that differ from it (`git status --porcelain`,
untracked files aside), named relative to the checkout: no path of this machine.

`keep` copies each row's outputs into rows/<NN>/ (`--pilot`: pilot-rows/<NN>/), holding the run's lock: for a row
with a receipt, the files the tool writes in its receipt folder (receipt.md, receipt.json, receipt.sarif), any other
file there being refused and named; for a row without one, none of that folder's files; and of mutants.json,
fail-before.json, fail-before-times.json and fail-before-second.json (the second run's output), each that is there
and reads as JSON; and row.json, the counts of "What is counted by rule" for that row, with the script's last line,
the record of the mutation tool and, for each output, whether it was kept, was not there, or was unreadable. It writes
runs/clones.json, the records of Y3 (and removes one that is there when the records under .work/ are gone), and
runs/starts.json (`--pilot`: runs/pilot-starts.json), the record of the starts. It refuses, and writes nothing, if a
row's result.json is not the sample's row of that number (its number, package, pull request, merge commit or base),
does not say whether there is a receipt, gives an outcome that its status, its last line and its receipt.md do not
give, has its second run still to be made, or is of an earlier harness, or if a row.json does not hold (row_problems,
below); it says which row. A kept row is never changed: where what would be kept of it now differs from what is kept,
byte for byte, keep refuses and names the row and the file; a new row is put in place by one rename. Everything it
would write is made under .work/ first and scanned, and it refuses to keep anything if a file, or its name, holds an
absolute path (a "/" that starts a path of two parts or more, or a file: address; web addresses with a domain are let
through, as PUBLIC says), an address of e-mail (a quoted local part or a domain literal too), the host's name
whatever its length (joined to other words by "-" or "." too) or what looks like a token, whatever the case, read
raw, with JSON's escapes, HTML's references and %-escapes read, and, for JSON, as JSON decodes it with every pair
kept, so that a key given twice hides nothing, and with a string that is itself JSON read again as JSON: it names the
file and the field, and edits nothing, the script's last line and the clones' git status included.

One validator of a kept row, row_problems, is used by keep, sheet, tally and Y2. A row's record is to be the sample's
row of that number; to say with true or false whether there is a receipt and whether the limit ended the script; to
give a status, a limit and a reason that agree with that as Addendum 3 words it; to have a receipt.md there that is
not empty exactly where it has a receipt, and no file of the receipt where it has none; to have its second run of
fail-before made where the rule called for one; and to hold no file but those keep keeps.

`sheet` removes sheet.md and tallies.json first, then writes sheet.md, a table of the rows with only the fields "What
the owner is given" names, and tallies.json, the counts of "What is counted by rule" over all the rows of the sample,
for each package, and each of those without the rows Phase 0's sample has, every count with its denominator; what
cannot be read (a count of tests, the verdict of fail-before) is left out of a sum and the rows it could be read for
are its denominator. fail-before's reasons are given beside its verdicts, and the starts of rows from
runs/starts.json, how many gave no outcome and their causes. It writes neither unless the kept rows are exactly the
sample's, each in the folder of its number, and each holds (row_problems).

`tally` reads m from covered.json and sort.json, and writes decision.json: the counts of the owner's answers over the
rows covered, for all, for each package and without the rows Phase 0's sample has, each with its denominator; how
many of the rows sorted have "wrong" yes, no and not looked; and which end of "What decides" applies, read over all
the rows covered. It judges Y1, Y2, Y4, Y5, Y6 and Y9 itself, as check does (it does not read runs/check.json), and
writes each verdict into decision.json; if one of them is not pass, the counts are written as they are, the end
recommends nothing, and decision.json names the ones that did not pass (Addendum 3). End 3's sentence says how many
receipts were looked at for what is wrong in them. sort.json is the owner's answers, as JSON:

    {"answers": [
      {"row": 1, "do": "act", "wrong": "no", "note": "Sources/Foo/Bar.swift:12, I would ask for a test"},
      {"row": 2, "do": "nothing", "wrong": "not looked", "note": ""}
    ]}

The rows covered are rows 1 to m, with a receipt or without. "row" is a whole number, not true or false; "do" is one
of act, lean, nothing, unreadable; "wrong" one of yes, no, not looked; "note" is a string, and is not empty where "do"
is act or "wrong" is yes. A row without a receipt has no answer. It refuses what is malformed or not allowed: a
sort.json with a rowsCovered of its own or another field, a covered.json that is not there or not well formed, a word
that is not one of these, an answer without one of its two parts, an act or a yes without a note, an answer for a row
beyond m, for a row that has no receipt or is not in the sample, two answers for one row, a key given twice in one
object. A covered row with a receipt and no answer is not refused: the sort is not complete, decision.json gives the
counts of what was sorted, names the rows not sorted, and ends as the first end does, recommending nothing. If no
covered row has a receipt, no answer is right and "What decides" is applied to the counts as they are. A tally that
refuses leaves no decision.json, an earlier one included.

`check` judges Y1 to Y6 and Y9 from the files (judge_expectations), each pass, fail or unknown with what was seen, and
writes runs/check.json. Unknown is never pass. Y1 also says whether covered.json is in a commit, changed by no later
one, and whether that commit is an ancestor of the first commit that holds a kept row, and each kept row was run with
it. Y3 is unknown unless the records from before the runs and from after each hold, for each of the three clones, a
full commit and the text of git status, and the record from after is later than the last row's end. Y9 is pass where
every row of the sample was started and run with one record of the mutation tool, of a checksum of 64 hexadecimal
digits, in a checkout at a full commit that begins with 29ed9407 with no tracked file but Package.resolved differing,
and unknown otherwise, never fail. What check writes is made of counts, the step's file names and the rule's words: no
exception's text, no path, and a field of a record only where the scan lets it through; a judgement it cannot make is
unknown, with what could not be done. Y5 is judged last, and reads what is about to be written, so that the file
agrees with it. Y7 and Y8 are this script's self-test.

`self-test` needs no network and no real package. It runs the sample's rule on made-up answers, the scan on made-up
text, covered.json and what `run` asks of it, the outcome of a row, the sheet and tally on made-up rows and answers,
a stand-in for checks.sh that does not end and starts processes of its own (in a group, in a session of its own, and
one that leaves the script's tree after it was seen), a process that cannot be ended, a reader of a row's log that is
not the script's, a table of processes that cannot be read, a clone that cannot be made, a script ended at the limit
with half its files written, a run stopped and started again, during the checks and during the second run of
fail-before, keep on files and results that may not be kept, check on made-up steps and histories, the record of a
made-up mutation tool and the lock, each in a temporary folder it removes. It prints each case and how many of how
many are as they should be, with any text the scan would refuse left out, and ends with 0 only if all are.
"""
import argparse
import contextlib
import errno
import fcntl
import hashlib
import html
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
import urllib.parse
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
        self.covered = self.step / "covered.json"
        self.left = self.work / "left.json"
        self.relative = self.step.relative_to(self.root).as_posix()

    def kept_rows(self, pilot=False):
        return self.step / ("pilot-rows" if pilot else "rows")

    def set_folder(self, pilot=False):
        return self.work / ("pilot" if pilot else "sample")

    def starts(self, pilot=False):
        """The record of each start of a row, under .work/ (Addendum 3)."""
        return self.set_folder(pilot) / "starts.json"

    def kept_starts(self, pilot=False):
        return self.runs / ("pilot-starts.json" if pilot else "starts.json")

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
PATH = "a path of this machine"
# What the search for an absolute path lets through, because it is public and names nothing of this machine. Each is
# taken out of the text, as a space, before an absolute path is looked for; every other pattern reads the text as it
# is, so that an address or the host's name inside one of these is still found.
PUBLIC = [
    # A web address whose host has a domain, such as https://github.com/apple/swift-collections/pull/890: the sheet
    # links each pull request on GitHub and a receipt may link a file there. Its path is a path on that host, not on
    # this machine. A host without a domain (localhost) or of digits alone (192.0.2.1) is not let through: it is this
    # machine or its network.
    re.compile(r"(?i)(?<![A-Za-z0-9])https?://[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}(?::\d+)?"
               r"(?:[/?#][^\s\"'<>()\[\]{}|\\^`]*)?"),
    # A path under the tool's own placeholder for its work folder, such as <work>/baseline/project/Sources/A/b.swift:
    # telltale writes "<work>" in place of the folder it clones and builds in (Scrubber, in
    # Sources/TelltaleCore/MutantsRun.swift), so the path names nothing of this machine. Only the exact token "<work>"
    # directly followed by "/", with nothing of a name joined to it before, and only up to the first space or quote; a
    # path with a ".." part anywhere in it is not let through at all, so <work>/../../Users/x is still read. What is
    # left after it, a second absolute path among it, is read as any other text.
    re.compile(r"(?<![^\s\"'`(\[{=])<work>/(?![^\s\"'<>|()\[\]{}`,;]*(?<![^/])\.\.(?![^/\s\"'<>|()\[\]{}`,;]))"
               r"[^\s\"'<>|()\[\]{}`,;]*"),
]
# Any absolute path: a "/" that starts a path of two parts or more (/a/b, /tmp/), where nothing of a name is joined to
# it before (Sources/A/b.swift and ../a/b are relative). It reads every folder alike; no list of folders is trusted.
ABSOLUTE_PATH = re.compile(r"(?<![A-Za-z0-9_.%+\-])/[^/\s\"'<>|()\[\]{}`,;]+/")
LOCAL_PART = r"(?:\"[^\"\r\n]*\"|[A-Za-z0-9._%+\-!#$&'*/=?^`{|}~]+)"
PRIVATE = [
    (PATH, ABSOLUTE_PATH),
    # The tool's placeholder for its work folder in any form PUBLIC does not let through, whatever its case
    # (<Work>/x, <work>x/y, x<work>/y, <work> alone): it is not what the tool writes, and may be a path made to look
    # like one.
    (PATH, re.compile(r"(?i)<work>")),
    (PATH, re.compile(r"(?i)(?<![A-Za-z0-9])file:/")),              # a file: address, file:///Applications/X.app
    # The local part as RFC 5322 allows it unquoted, or quoted ("qa"@example.invalid); the domain a name with a dot,
    # or a literal in brackets (qa@[192.0.2.1], qa@[IPv6:2001:db8::1]).
    (ADDRESS, re.compile(LOCAL_PART + r"@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}", re.I)),
    (ADDRESS, re.compile(LOCAL_PART + r"@\[[^\]\s]+\]", re.I)),
    ("what looks like a token", re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}")),
    ("what looks like a token", re.compile(r"github_pat_[A-Za-z0-9_]{20,}")),
]
UNICODE_ESCAPE = re.compile(r"\\u([0-9A-Fa-f]{4})")
JSON_DEPTH = 4               # how many times a string that holds JSON text is read again as JSON
REFUSED_VALUE = "(a value the scan refuses, not written)"


def scutil_name(key):
    try:
        done = subprocess.run(["scutil", "--get", key], capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return done.stdout.strip() if done.returncode == 0 else None


def host_names(gethostname=socket.gethostname, ask=scutil_name):
    """The host's names, each whatever its length: what socket gives, its first label, and the three names macOS
    keeps. Only "localhost" is left out, which names every machine."""
    found = gethostname()
    names = {found, found.split(".")[0]}
    for key in ("ComputerName", "LocalHostName", "HostName"):
        names.add(ask(key) or "")
    return sorted(one for one in names if one.strip() and one.lower() != "localhost")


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


def json_inside(text):
    """What a string holds where it is itself JSON text (an object, a list or a string), read with every pair kept;
    None where it is not."""
    stripped = text.strip()
    if not stripped or stripped[0] not in "{[\"":
        return None
    try:
        return json_pairs(stripped)
    except (ValueError, RecursionError):
        return None


def strings_with_fields(value, field="$", depth=0):
    """Every string in a value read from JSON, its keys too, with the field it is at. A string that is itself JSON
    text is read again as JSON, up to JSON_DEPTH times, and its strings are given too ("(as JSON)" in the field)."""
    if isinstance(value, str):
        yield field, value
        if depth < JSON_DEPTH:
            inner = json_inside(value)
            if inner is not None:
                yield from strings_with_fields(inner, f"{field} (as JSON)", depth + 1)
    elif isinstance(value, (dict, Pairs)):
        for key, one in (value.items() if isinstance(value, dict) else value):
            yield f"{field} (a key)", key
            yield from strings_with_fields(one, f"{field}.{key}", depth)
    elif isinstance(value, list):
        for index, one in enumerate(value):
            yield from strings_with_fields(one, f"{field}[{index}]", depth)


def with_escapes_read(text):
    """The text with JSON's escaped slash read as a slash and each \\uXXXX as the character it stands for."""
    return UNICODE_ESCAPE.sub(lambda found: chr(int(found.group(1), 16)), text.replace("\\/", "/"))


def readings(field, piece):
    """A piece as it is, and as it reads with JSON's escapes, with HTML's character references (&#64;) and with
    escapes of a web address (%40) read, each that differs."""
    yield field, piece
    seen = {piece}
    for how, read in (("JSON's escapes", with_escapes_read(piece)), ("HTML's references", html.unescape(piece)),
                      ("%-escapes", urllib.parse.unquote(piece))):
        if read not in seen:
            seen.add(read)
            yield f"{field}, with {how} read", read


def prepared(what, piece):
    if what == ADDRESS:
        return MANIFEST_NAME.sub(" ", piece)
    if what == PATH:
        for public in PUBLIC:
            piece = public.sub(" ", piece)
    return piece


def private_hits_in_text(text, shown_as, patterns, as_json=False):
    """(file, field, what) for each piece of the text that may not be kept. The text itself is not given."""
    hits = set()
    pieces = list(readings("the file's name", shown_as))
    for number, line in enumerate(text.splitlines(), 1):
        pieces += readings(f"line {number}", line)
    if as_json:
        try:
            for field, piece in strings_with_fields(json_pairs(text)):
                pieces += readings(field, piece)
        except (ValueError, RecursionError):
            hits.add((shown_as, "the file", "text that is not JSON, as its name says it is"))
    for field, piece in pieces:
        for what, pattern in patterns:
            if pattern.search(prepared(what, piece)):
                hits.add((shown_as, field, what))
    return hits


def shown(value, patterns):
    """A field of a record as it may be written into a file this step keeps: as it is, if the scan lets it through,
    and otherwise REFUSED_VALUE."""
    text = str(value)
    return REFUSED_VALUE if private_hits_in_text(text, "", patterns) else text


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

SAMPLE_INTERVAL = 0.5        # seconds between two looks at the process table while a script runs
PS = ("ps", "-axww", "-o", "pid=,ppid=,stat=,lstart=,command=")


class TableUnreadable(Exception):
    """The process table could not be read. What is running is then not known, which is never taken for nothing."""


def process_table(command=PS):
    """pid -> (parent's pid, state, start, command line) of every process but zombies, from `ps`. The start is the
    moment ps gives, to the second, so that a pid used again later is not taken for the process seen with it before.
    Raises TableUnreadable where ps cannot be started, ends with another status than 0, or gives a table that does not
    hold this process: an empty or a cut answer is not read as no process."""
    try:
        done = subprocess.run(list(command), capture_output=True, text=True, errors="replace", timeout=30,
                              env={**os.environ, "LC_ALL": "C"})
    except (OSError, subprocess.SubprocessError):
        raise TableUnreadable("ps could not be started")
    if done.returncode != 0:
        raise TableUnreadable(f"ps ended with status {done.returncode}")
    table = {}
    for line in done.stdout.split("\n"):
        parts = line.split(None, 8)
        if len(parts) < 8 or not parts[0].isdigit() or not parts[1].isdigit():
            continue
        if not parts[2].startswith("Z"):
            table[int(parts[0])] = (int(parts[1]), parts[2], " ".join(parts[3:8]), parts[8] if len(parts) > 8 else "")
    if os.getpid() not in table:
        raise TableUnreadable("ps gave a table that does not hold this process")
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


def start_of(table, pid):
    one = table.get(pid)
    return one[2] if one else None


class Tracker:
    """What is the script's: the script itself, and each process seen in its session or with a parent that is the
    script's, while it ran, with the moment each started. The table is looked at every `interval` seconds, on a thread
    of its own, until the script is to be ended. A process is the script's only as the pid and the start it was seen
    with, so that a pid used again later is another process; the script's own pid is taken only the first time."""

    def __init__(self, read_table=process_table, interval=SAMPLE_INTERVAL):
        self.read_table, self.interval = read_table, interval
        self.root, self.root_seen = None, False
        self.seen = {}
        self.unreadable = 0
        self.guard = threading.Lock()
        self.halt = threading.Event()
        self.thread = None

    def start(self, root):
        self.root = root
        self.sample()
        self.thread = threading.Thread(target=self.loop, daemon=True)
        self.thread.start()

    def loop(self):
        while not self.halt.wait(self.interval):
            self.sample()

    def stop(self):
        self.halt.set()
        if self.thread is not None and self.thread is not threading.current_thread():
            self.thread.join(timeout=60)

    def sample(self):
        """The table, with what of it is the script's taken in; None where it could not be read, which is counted."""
        try:
            table = self.read_table()
        except TableUnreadable:
            with self.guard:
                self.unreadable += 1
            return None
        with self.guard:
            self.take_in(table)
        return table

    def take_in(self, table):
        sessions = {}

        def in_session(pid):
            if pid not in sessions:
                try:
                    sessions[pid] = os.getsid(pid) == self.root
                except OSError:
                    sessions[pid] = False
            return sessions[pid]

        found = True
        while found:
            found = False
            for pid, (parent, _, start, _) in table.items():
                if self.seen.get(pid) == start:
                    continue
                if pid == self.root:
                    mine = not self.root_seen
                    self.root_seen = True
                else:
                    mine = (parent in self.seen and start_of(table, parent) == self.seen[parent]) or in_session(pid)
                if mine:
                    self.seen[pid] = start
                    found = True

    def members(self, table):
        """The pids of the table that are the script's, this process's own line aside."""
        with self.guard:
            mine = {pid for pid, (_, _, start, _) in table.items() if self.seen.get(pid) == start}
        return mine - own_line(table)

    def is_mine(self, pid, start):
        with self.guard:
            return self.seen.get(pid) == start


def send(kill, pid, signum):
    try:
        kill(pid, signum)
        return True
    except (ProcessLookupError, PermissionError):
        return False


def reap(process, seconds):
    try:
        process.wait(timeout=max(seconds, 0.05))
    except subprocess.TimeoutExpired:
        pass


PID_MAX = 99999 if sys.platform == "darwin" else 4194304     # the largest pid the system gives


def session_without_table(session):
    """The pids of a session, found without ps: each pid the system could give is asked for its session. A session's
    id is its first process's pid, and is not given to another session while this one has a process."""
    found = []
    for pid in range(2, PID_MAX + 1):
        try:
            if os.getsid(pid) == session and pid != os.getpid():
                found.append(pid)
        except OSError:
            pass
    return found


def end_all(process, tracker, marks=(), wait=60, kill=os.kill):
    """Ends what is the script's (Tracker), and nothing else. It is first stopped (SIGSTOP) and the table looked at
    again until nothing new of the script's is found, so that none can start another unseen; then all of it is ended
    (SIGKILL), looked for again and ended until none is left or `wait` seconds have gone. The script is waited for
    with a limit, never without one. A process whose command line names one of the folders in marks and that was
    never seen as the script's is not ended: it is given back as a stranger. Where the table cannot be read, now or
    once while the script ran, what had been stopped, the script's process group and the processes of its session
    are ended by signal, and "seen" is False: what is left is then not known, which is never read as nothing left.
    Returns {"ended", "left": [pid], "leftRecords": [[pid, start]], "strangers": [[pid, start]], "seen"}."""
    tracker.stop()
    deadline = time.monotonic() + wait
    stopped, ended, left = {}, set(), {}
    table = tracker.sample()
    while table is not None:
        new = {pid: start_of(table, pid) for pid in tracker.members(table) if stopped.get(pid) != start_of(table, pid)}
        if not new or time.monotonic() > deadline:
            break
        for pid in new:
            send(kill, pid, signal.SIGSTOP)
        stopped.update(new)
        table = tracker.sample()
    while table is not None:
        for pid in stopped:
            if send(kill, pid, signal.SIGKILL):
                ended.add(pid)
        if process.poll() is None:
            reap(process, 0.5)
        table = tracker.sample()
        if table is None:
            break
        stopped = {pid: start_of(table, pid) for pid in tracker.members(table)}
        left = dict(stopped)
        if not stopped or time.monotonic() > deadline:
            break
    strangers = []
    if table is None:
        # What is running cannot be seen: what had been stopped, the script's process group and the processes of its
        # session (session_without_table) are ended by signal, until none of its session is found or the time is up.
        for pid in stopped:
            send(kill, pid, signal.SIGKILL)
        while True:
            with contextlib.suppress(OSError):
                os.killpg(process.pid, signal.SIGKILL)
            members = session_without_table(process.pid)
            for pid in members:
                send(kill, pid, signal.SIGKILL)
            if process.poll() is None:
                reap(process, 0.5)
            if not members or time.monotonic() > deadline:
                break
        left = {}
    else:
        own = own_line(table)
        strangers = sorted([pid, start] for pid, (_, _, start, command) in table.items()
                           if marks and pid not in own and not tracker.is_mine(pid, start)
                           and names_a_folder(command, marks))
    if process.poll() is None:
        reap(process, deadline - time.monotonic())
    seen = table is not None and tracker.unreadable == 0
    return {"ended": len(ended), "left": sorted(left), "leftRecords": sorted([pid, start] for pid, start in left.items()),
            "strangers": strangers, "seen": seen}


def run_limited(command, cwd, limit, stdout_log, stderr_log, started=None, marks=(), kill=os.kill, wait=60,
                read_table=process_table, interval=SAMPLE_INTERVAL):
    """Runs the command in a session of its own, noting the moment each line of its standard output arrives and what
    is its (Tracker), and at the limit ends it and all that is its (end_all; marks: the folders whose name in a command
    line that is not the script's makes a stranger). Whatever fails after it is started, what is its is ended before
    the error goes up. Returns its status (None at the limit), whether the limit ended it, its seconds, its lines
    [(seconds, text)], how many processes were ended, those that could not be, the strangers, and whether the table
    could be read throughout."""
    lines = []
    begin = time.monotonic()
    tracker = Tracker(read_table, interval)
    with open(stderr_log, "wb") as errors:
        process = subprocess.Popen(command, cwd=cwd, env=environment(), stdin=subprocess.DEVNULL,
                                   stdout=subprocess.PIPE, stderr=errors, start_new_session=True)
    ending, reader = None, None
    try:
        tracker.start(process.pid)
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
        ending = end_all(process, tracker, marks, wait=wait, kill=kill)
    finally:
        if ending is None:
            after = end_all(process, tracker, marks, wait=wait, kill=kill)
            if after["left"] or not after["seen"]:
                print(f"After an error, what the script started could not all be ended or seen: left {after['left']}, "
                      f"seen {after['seen']}", file=sys.stderr, flush=True)
    if reader is not None:
        reader.join(timeout=30)
        # A process outside the session that still holds the pipe keeps the reader waiting. Closing the pipe under it
        # would wait for it too, so it is left to the reader, which ends with this process.
        if not reader.is_alive():
            process.stdout.close()
    return {"status": status, "endedAtLimit": at_limit, "seconds": seconds, "lines": list(lines),
            "processesEnded": ending["ended"], "processesLeft": ending["left"], "leftRecords": ending["leftRecords"],
            "strangers": ending["strangers"], "seen": ending["seen"]}


# ------------------------------------------------------------------------------------------------------- files kept

def fsync_folder(folder):
    with contextlib.suppress(OSError):
        handle = os.open(folder, os.O_RDONLY)
        try:
            os.fsync(handle)
        finally:
            os.close(handle)


def write_durably(path, text):
    """Writes the file by a replace that a crash cannot leave half done: a file beside it, flushed to the disk, then
    renamed over it, and its folder flushed."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(path.name + ".partial")
    with open(partial, "w") as written:
        written.write(text)
        written.flush()
        os.fsync(written.fileno())
    os.replace(partial, path)
    fsync_folder(path.parent)


def make_durable(folder):
    """Flushes every file under the folder, and the folders, to the disk."""
    folder = Path(folder)
    if not folder.is_dir():
        return
    for path in sorted(folder.rglob("*")):
        if path.is_file() and not path.is_symlink():
            with contextlib.suppress(OSError):
                handle = os.open(path, os.O_RDONLY)
                try:
                    os.fsync(handle)
                finally:
                    os.close(handle)
        elif path.is_dir():
            fsync_folder(path)
    fsync_folder(folder)


# ------------------------------------------------------------------------------------------------------------- a row


class Settings:
    """What a run uses: this checkout's, or stand-ins in the self-test."""

    def __init__(self, telltale, tool, checks=CHECKS, limit=LIMIT, second_limit=SECOND_LIMIT, make_clone=None,
                 watch=REPOS, record_tool=None, kill=os.kill, end_wait=60, left_file=None, read_table=process_table,
                 interval=SAMPLE_INTERVAL, covered=None, on_start=None):
        self.telltale, self.tool, self.checks = Path(telltale), Path(tool) if tool else None, Path(checks)
        self.limit, self.second_limit = limit, second_limit
        self.make_clone = make_clone or make_clone_from(REPOS)
        self.watch = Path(watch) if watch else None
        self.record_tool = record_tool or (lambda: tool_record(self.tool) if self.tool else None)
        self.kill, self.end_wait = kill, end_wait
        self.left_file = Path(left_file) if left_file else None      # run and try give .work/phase4-step3/left.json
        self.read_table, self.interval = read_table, interval
        self.covered = covered
        self.on_start = on_start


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


def whole_number(value):
    return isinstance(value, int) and not isinstance(value, bool)


def names_of_tests(value):
    """The list of names of tests, or None where it is not a list of strings: a null in it is no test."""
    return value if isinstance(value, list) and all(isinstance(one, str) for one in value) else None


def counts_of_tests(tests):
    """(tests with the change, tests that passed with it), or (None, None) where they are not whole numbers from 0
    with no more passed than there were: "2 of 1 tests passed" cannot be read."""
    counted, passed = tests.get("withTheChange"), tests.get("passedWithTheChange")
    if whole_number(counted) and whole_number(passed) and 0 <= passed <= counted:
        return counted, passed
    return None, None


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
    raw = tests.get("failWithoutIt")
    names = names_of_tests(raw)
    if names is None:
        problems.append("tests.failWithoutIt is " + ("missing" if raw is None else "not a list of names"))
    elif names:
        calls.append(f"it names {len(names)} test{'' if len(names) == 1 else 's'} as failing without the change")
    else:
        reads.append("it names no test as failing without the change")
    counted, passed = counts_of_tests(tests)
    if counted is not None:
        (calls if passed < counted else reads).append(f"{passed} of {counted} tests passed with the change")
    else:
        bad = [f"tests.{key} is " + ("missing" if tests.get(key) is None else "not a whole number from 0")
               for key in ("withTheChange", "passedWithTheChange")
               if not whole_number(tests.get(key)) or tests.get(key) < 0]
        problems += bad or ["tests.passedWithTheChange is more than tests.withTheChange"]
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


# A row's outcome (Addendum 3). These three are the one place where it is read.

def receipt_md_holds(path):
    """Whether a receipt.md is there and is not empty: a file, not a link, with more than white space in it."""
    try:
        path = Path(path)
        return path.is_file() and not path.is_symlink() and path.read_bytes().strip() != b""
    except OSError:
        return False


def status_reason(status, last):
    """The second of the rule's reasons: "the script ended with status n", and, where the script wrote a last line,
    ": " and that line."""
    return f"the script ended with status {status}" + (f": {last}" if last else "")


def outcome_of(status, at_limit, last, receipt_md):
    """(True, None) for a receipt, which needs status 0 and a receipt.md that is not empty; else (False, the reason):
    the limit's where the limit ended the script, and otherwise status_reason."""
    if at_limit:
        return False, REASON_LIMIT
    if same_value(status, 0) and receipt_md_holds(receipt_md):
        return True, None
    return False, status_reason(status, last)


def script_last_line(result):
    """The script's last line that is not blank, as the run recorded it; None if it recorded none."""
    lines = result.get("lines") if isinstance(result, dict) else None
    if not isinstance(lines, list):
        return None
    for one in reversed(lines):
        if isinstance(one, (list, tuple)) and len(one) == 2 and isinstance(one[1], str) and one[1].strip():
            return one[1].strip()
    return None


def same_value(one, other):
    return one == other and type(one) is type(other)


def now_precise():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def parse_time(text):
    if not isinstance(text, str):
        return None
    for form in ("%Y-%m-%dT%H:%M:%S.%fZ", "%Y-%m-%dT%H:%M:%SZ"):
        try:
            return datetime.strptime(text, form).replace(tzinfo=timezone.utc)
        except ValueError:
            pass
    return None


def watched_problem(settings, before_file):
    if settings.watch is None or not before_file.is_file():
        return None
    before, after = clones_of(read_json(before_file))[1], clone_states(settings.watch)
    if before is None:
        return "the record of the clones from before the runs cannot be read"
    changed = sorted(name for name in set(before) | set(after) if before.get(name) != after.get(name))
    return f"the clones {', '.join(changed)} under .work/repos/ are not as they were before the runs" if changed else None


class HarnessFailed(Exception):
    """The harness failed before the script ended, or could not end or see what it started: the row has no outcome
    (Addendum 3). The cause is in plain words, with no path."""

    def __init__(self, cause):
        super().__init__(cause)
        self.cause = cause


class LeftRunning(Exception):
    """A row is not started: a process of an earlier run may still be there, or its records cannot be read."""


class StrangerSeen(Exception):
    """A process that is not the script's names the row's folder: the run stops, and the row's outcome stands."""


CAUSE_CLONE = "the row's clone could not be made"
CAUSE_STOPPED = "the run was stopped from outside"
CAUSE_LEFT = "a process the script started could not be ended"
CAUSE_UNSEEN = "the processes could not be seen, so whether any of the script's is left is not known"
CAUSE_SIGNAL = "the script was ended by a signal that the harness did not send"
CAUSE_ERROR = "the harness failed with an error of its own"
CAUSE_UNKNOWN = "the harness ended before the row had an outcome and recorded no cause; the machine may have gone down"
STRANGER = "a process that is not the script's names the row's folder"


def read_list(path, name):
    """A record that is a list in JSON, or [] where it is not there. Raises LeftRunning where it cannot be read."""
    if path is None or not Path(path).is_file():
        return []
    data = read_json(path)
    if not isinstance(data, list):
        raise LeftRunning(f"{name} cannot be read as a list: nothing is run until it is looked at")
    return data


def note_start(starts, row, part):
    """Appends a start to the record of starts, with no outcome yet and the cause that stands if the harness ends
    before it records one. Returns its index."""
    if starts is None:
        return None
    entries = read_list(starts, "the record of starts")
    entries.append({**{key: row[key] for key in ("row", "pilot") if key in row}, "package": row["package"],
                    "pullRequest": row["pullRequest"], "part": part, "started": now_precise(), "outcome": None,
                    "cause": CAUSE_UNKNOWN})
    write_durably(starts, dump(entries))
    return len(entries) - 1


def end_start(starts, index, outcome=None, cause=None):
    if starts is None or index is None:
        return
    entries = read_list(starts, "the record of starts")
    entries[index].update({"outcome": outcome, "cause": cause, "ended": now_precise()})
    write_durably(starts, dump(entries))


def record_left(left_file, records, of, kind):
    """Appends processes (pid and start) to the record that every later run reads before it starts a row."""
    if left_file is None:
        return
    entries = read_list(left_file, "the record of processes left")
    entries += [{"pid": pid, "start": start, "of": of, "kind": kind, "when": now()} for pid, start in records]
    write_durably(left_file, dump(entries))


def leftover_problem(folder, scratch, settings):
    """Why no row is started now, or None: a process recorded in the record of processes left is still there (the
    same pid with the same start), a process names the row's folder or the scratch folder, or the table cannot be
    read."""
    try:
        recorded = read_list(settings.left_file, "the record of processes left")
    except LeftRunning as why:
        return str(why)
    try:
        table = settings.read_table()
    except TableUnreadable:
        return "the processes could not be seen, so whether one of an earlier run is still there is not known"
    alive = sorted(one.get("pid") for one in recorded if isinstance(one, dict) and isinstance(one.get("pid"), int)
                   and start_of(table, one["pid"]) == one.get("start"))
    if alive:
        return (f"{len(alive)} processes recorded in .work/phase4-step3/left.json are still there ({alive[:10]}): "
                f"nothing is started while they may be running")
    naming = {pid for pid, (_, _, _, command) in table.items() if names_a_folder(command, (folder, scratch))}
    naming -= own_line(table)
    if naming:
        return (f"{len(naming)} processes name {folder.name}'s folder or the scratch folder ({sorted(naming)[:10]}): "
                f"end them before the row is started")
    return None


def harness_problem(ran, settings, row, what):
    """Raises HarnessFailed where a run of the script, or of the second fail-before, did not end as the harness can
    stand by: the table could not be read, a process could not be ended (recorded, so that a later run waits for
    it), or a signal ended it that the harness did not send."""
    if not ran["seen"]:
        raise HarnessFailed(CAUSE_UNSEEN)
    if ran["processesLeft"]:
        record_left(settings.left_file, ran["leftRecords"], f"{label(row)}, {what}", "the script's")
        raise HarnessFailed(CAUSE_LEFT)
    if whole_number(ran["status"]) and ran["status"] < 0:
        raise HarnessFailed(CAUSE_SIGNAL)


def second_pending(result):
    second = result.get("second") if isinstance(result, dict) else None
    return isinstance(second, dict) and second.get("state") == "to be made"


def run_part(starts, row, part, body):
    """Runs one part of a row with its start recorded: its outcome where it has one, its cause where the harness
    failed or the run was stopped."""
    entry = note_start(starts, row, part)
    try:
        outcome = body()
    except HarnessFailed as why:
        end_start(starts, entry, cause=why.cause)
        raise
    except KeyboardInterrupt:
        end_start(starts, entry, cause=CAUSE_STOPPED)
        raise
    except (LeftRunning, StrangerSeen):
        raise
    except Exception:
        end_start(starts, entry, cause=CAUSE_ERROR)
        raise
    end_start(starts, entry, outcome=outcome)


def clone_into(settings, row, scratch, project):
    shutil.rmtree(scratch, ignore_errors=True)
    scratch.mkdir(parents=True)
    try:
        settings.make_clone(row, project)
    except CloneFailed as why:
        print(f"The clone of {label(row)} could not be made: {why}", file=sys.stderr, flush=True)
        raise HarnessFailed(CAUSE_CLONE)


def run_row(row, folder, settings, scratch, test_arguments, before_file=None, starts=None):
    """Runs one row into its folder (Addendum 3). A row with an outcome is not run again; a row whose second run of
    fail-before is still to be made makes that alone. Returns (its result, what was run, or None for nothing)."""
    result_file = folder / "result.json"
    result = None
    if result_file.is_file():
        result = read_json(result_file)
        if not isinstance(result, dict):
            raise LeftRunning(f"the result.json of {folder.name} cannot be read: it is not run again until it is "
                              f"looked at")
        if parse_time(result.get("scriptStarted")) is None:
            raise LeftRunning(f"the result.json of {folder.name} is a record of an earlier harness, which this one does "
                              f"not take for an outcome: remove the row's folder under .work/ to run it again")
        if not second_pending(result):
            return result, None
    problem = leftover_problem(folder, scratch, settings)
    if problem:
        raise LeftRunning(problem)
    project = scratch / "project"
    ran = []
    try:
        if result is None:
            holder = {}
            run_part(starts, row, "the checks",
                     lambda: first_part(row, folder, settings, scratch, project, test_arguments, holder))
            result = holder["result"]
            ran.append("the checks")
            if holder.get("strangers"):
                record_left(settings.left_file, holder["strangers"], label(row), "not the script's")
                raise StrangerSeen(f"its outcome stands; {STRANGER} ({[one[0] for one in holder['strangers']][:10]}), "
                                   f"so the next part and the next row are not started")
        if second_pending(result):
            holder = {}
            run_part(starts, row, "fail-before a second time",
                     lambda: second_part(row, folder, settings, scratch, project, test_arguments, result, holder))
            ran.append("fail-before a second time")
            if holder.get("strangers"):
                record_left(settings.left_file, holder["strangers"], label(row), "not the script's")
                raise StrangerSeen(f"its outcome stands; {STRANGER} ({[one[0] for one in holder['strangers']][:10]}), "
                                   f"so the next row is not started")
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    if before_file is not None:
        result["clonesProblem"] = watched_problem(settings, before_file)
        write_durably(result_file, dump(result))
    return result, " and ".join(ran)


def first_part(row, folder, settings, scratch, project, test_arguments, holder):
    """The checks, from nothing. The outcome and the files are made durable before anything else is started."""
    shutil.rmtree(folder, ignore_errors=True)
    (folder / "out").mkdir(parents=True)
    begin = time.monotonic()
    result = {"package": row["package"], "pullRequest": row["pullRequest"], "mergeCommit": row["mergeCommit"],
              "firstParent": row["firstParent"], "testArguments": test_arguments}
    for key in ("row", "pilot"):
        if key in row:
            result[key] = row[key]
    clone_into(settings, row, scratch, project)
    configuration = folder / "configuration.json"
    configuration.write_text(dump({"testArguments": test_arguments}))
    marks = (folder, scratch)

    def note_session(pid):
        (folder / "session.json").write_text(dump({"session": pid}))
        if settings.on_start:
            settings.on_start(folder, pid)

    # Y9: the tool's record is taken for every row, just before its script starts.
    result["mutationTool"] = settings.record_tool()
    result["coveredAtStart"] = settings.covered
    result["scriptStarted"] = now_precise()
    first = run_limited(["bash", str(settings.checks), str(settings.telltale),
                         str(settings.tool) if settings.tool else "", str(project), row["firstParent"],
                         str(configuration), str(folder / "out"), str(scratch / "work")],
                        scratch, settings.limit, folder / "script.out", folder / "script.err", note_session,
                        marks, settings.kill, settings.end_wait, settings.read_table, settings.interval)
    harness_problem(first, settings, row, "the checks")
    result.update({key: first[key] for key in ("status", "endedAtLimit", "seconds", "lines", "processesEnded")})
    result["checkSeconds"] = check_seconds(first["lines"])
    receipt, reason = outcome_of(first["status"], first["endedAtLimit"], script_last_line(result),
                                 folder / "out" / "receipt" / "receipt.md")
    result.update({"receipt": receipt, "reason": reason})
    rule = second_run_rule(read_json(folder / "out" / "fail-before.json"))
    result["secondRule"] = rule
    result["second"] = {"state": "to be made"} if rule["runsAgain"] else None
    result["ended"] = now_precise()
    result["harnessSeconds"] = round(time.monotonic() - begin, 3)
    make_durable(folder)
    write_durably(folder / "result.json", dump(result))
    holder["result"] = result
    holder["strangers"] = first["strangers"]
    return "a receipt" if receipt else "no receipt"


def second_part(row, folder, settings, scratch, project, test_arguments, result, holder):
    """Fail-before a second time, where the first run's outcome is durable already. A clone is made again where the
    first's is gone (a run that was stopped during the second run)."""
    if not project.is_dir():
        clone_into(settings, row, scratch, project)
    second_folder = folder / "second"
    shutil.rmtree(second_folder, ignore_errors=True)
    second_folder.mkdir()
    command = [str(settings.telltale), "fail-before", "--base", row["firstParent"], "--project", str(project),
               "--work", str(scratch / "second-work"), "--out", str(second_folder / "fail-before.json"), "--times",
               str(second_folder / "fail-before-times.json")]
    if test_arguments:
        command += ["--", *test_arguments]
    second = run_limited(command, scratch, settings.second_limit, second_folder / "log.txt",
                         second_folder / "errors.txt", None, (folder, scratch), settings.kill, settings.end_wait,
                         settings.read_table, settings.interval)
    harness_problem(second, settings, row, "fail-before a second time")
    output = second_folder / "fail-before.json"
    wrote = output.is_file() and output.stat().st_size > 0
    result["second"] = {
        "state": "made", "ran": True, "status": second["status"], "endedInItsLimit": not second["endedAtLimit"],
        "seconds": second["seconds"], "wroteOutput": wrote, "readable": wrote and read_json(output) is not None,
        "sameBytes": (output.read_bytes() == (folder / "out" / "fail-before.json").read_bytes())
        if wrote and not second["endedAtLimit"] and (folder / "out" / "fail-before.json").is_file() else None,
        "processesEnded": second["processesEnded"], "ended": now_precise()}
    make_durable(second_folder)
    write_durably(folder / "result.json", dump(result))
    holder["strangers"] = second["strangers"]
    return "made"


def describe(row, result):
    where = f"{label(row)} ({row['package']} pull request {row['pullRequest']})"
    second = result.get("second")
    tail = (", fail-before a second time still to be made" if second_pending(result) else "")
    if result.get("receipt"):
        return f"{where}: receipt, script {result.get('seconds')} s{tail}"
    return (f"{where}: no receipt, {result.get('reason')}" + (f", script {result['seconds']} s" if result.get("seconds")
                                                               else "") + tail)


def clone_record(repos):
    return {"when": now_precise(), "clones": clone_states(repos)}


def clones_of(record):
    """(when, {clone: {"head", "status"}}) of a record of the clones: {"when": ..., "clones": {...}}, or one of the
    earlier form that is the mapping alone, with no time. (None, None) where it is neither."""
    if not isinstance(record, dict):
        return None, None
    if isinstance(record.get("clones"), dict):
        return record.get("when"), record["clones"]
    return None, record


def run_rows(rows, set_folder, settings, layout, starts=None):
    """Runs the rows that have no outcome, one at a time. Returns 0, or 1 where the run stops: a clone changed, the
    harness failed for a row (it then has no outcome, and its start is recorded with the cause), a process is left
    or could not be seen, or a process that is not the script's names a row's folder. The next row is not started
    then. A run stopped from outside goes up as KeyboardInterrupt."""
    layout.work.mkdir(parents=True, exist_ok=True)
    set_folder.mkdir(parents=True, exist_ok=True)
    starts = starts or set_folder / "starts.json"
    before = layout.work / "clones-before.json"
    if settings.watch is not None and not before.is_file():
        write_durably(before, dump(clone_record(settings.watch)))
    try:
        for row in rows:
            test_arguments = BY_REPO.get(row["package"], {}).get("testArguments", [])
            try:
                result, ran = run_row(row, set_folder / folder_name(row), settings, layout.work / "scratch",
                                      test_arguments, before if settings.watch is not None else None, starts)
            except HarnessFailed as why:
                print(f"Stopped at {label(row)}: it has no outcome, and is run again from nothing once this is put "
                      f"right: {why.cause}.", flush=True)
                return 1
            except (LeftRunning, StrangerSeen) as why:
                print(f"Stopped at {label(row)}: {why}.", flush=True)
                return 1
            print((f"ran {ran}: " if ran else "had its outcome already, not run again: ") + describe(row, result),
                  flush=True)
            if ran and result.get("clonesProblem"):
                print(f"Stopped: {result['clonesProblem']}.")
                return 1
    finally:
        if settings.watch is not None:
            write_durably(layout.work / "clones-after.json", dump(clone_record(settings.watch)))
    return 0


def telltale_problem(telltale):
    shown_command = "swift build -c release -j 4 --product telltale"
    if not telltale.is_file():
        return f"telltale is not built at .build/release/telltale: run `{shown_command}` first."
    sources = [path for path in (ROOT / "Sources").rglob("*") if path.is_file()] + [ROOT / "Package.swift"]
    if telltale.stat().st_mtime < max(path.stat().st_mtime for path in sources):
        return f".build/release/telltale is older than a file under Sources/ or Package.swift: run `{shown_command}` first."
    return None


def describe_tool(record):
    if not isinstance(record, dict):
        return "none recorded"
    checkout = record.get("checkout")
    if not checkout:
        return f"SHA-256 {str(record.get('sha256'))[:12]}, in no git checkout"
    differ = checkout.get("trackedFilesThatDiffer")
    return (f"SHA-256 {str(record.get('sha256'))[:12]}, in a checkout of commit {str(checkout.get('commit'))[:9]}, "
            f"tracked files that differ: " + ("not read" if differ is None else ", ".join(differ) or "none"))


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


# ------------------------------------------------------------------------------------------------- the rows covered

COVERED_KEYS = ("rowsCovered", "named")
DAY = re.compile(r"\d{4}-\d{2}-\d{2}")


def no_key_twice_in(name):
    def hook(pairs):
        keys = [key for key, _ in pairs]
        twice = sorted({key for key in keys if keys.count(key) > 1})
        if twice:
            raise Refused(f"an object in {name} gives {', '.join(repr(key) for key in twice)} twice, so which one the "
                          f"owner meant is not clear")
        return dict(pairs)
    return hook


def read_covered(path, rows_count):
    """covered.json (Addendum 3): {"rowsCovered": m, "named": "YYYY-MM-DD"}, m a whole number from 12 (or the
    sample's rows, if fewer) to the sample's rows, and the day the owner named it. Returns the record; raises Refused
    with what is missing or wrong."""
    path = Path(path)
    if not path.is_file():
        raise Refused("covered.json is not there: the owner names the rows covered in it, and it is committed, before "
                      "the sample is run (Addendum 3)")
    try:
        data = json.loads(path.read_text(), object_pairs_hook=no_key_twice_in("covered.json"))
    except (ValueError, OSError):
        raise Refused("covered.json is not JSON")
    if not isinstance(data, dict):
        raise Refused('covered.json is not {"rowsCovered": m, "named": "YYYY-MM-DD"}')
    extra = sorted(set(data) - set(COVERED_KEYS))
    if extra:
        raise Refused(f"covered.json gives {', '.join(map(repr, extra))}, which is not one of its fields "
                      f"({', '.join(COVERED_KEYS)})")
    low, high = min(COVERED_AT_LEAST, rows_count), rows_count
    m = data.get("rowsCovered")
    if not whole_number(m) or not low <= m <= high:
        raise Refused(f"covered.json's rowsCovered is {m!r}, and is to be a whole number from {low} to {high}")
    named = data.get("named")
    if not isinstance(named, str) or not DAY.fullmatch(named) or parse_time(named + "T00:00:00Z") is None:
        raise Refused("covered.json's named is not the day the owner named the rows covered, as YYYY-MM-DD")
    return data


def covered_problem(layout):
    """For `run` of the sample: (None, {"rowsCovered": m, "commit": the commit that last changed covered.json}), or
    (what is missing, None): covered.json not there, not well formed, not tracked, or not as committed."""
    try:
        record = read_covered(layout.covered, len(layout.rows()))
    except Refused as why:
        return str(why), None
    relative = f"{layout.relative}/covered.json"
    try:
        tracked = git(layout.root, "ls-files", "--error-unmatch", "--", relative, check=False).returncode == 0
        if not tracked:
            return "covered.json is not committed: commit it before the sample is run (Addendum 3)", None
        if git(layout.root, "status", "--porcelain", "--", relative).stdout.strip():
            return "covered.json is not as committed: it differs from HEAD, staged or not", None
        commit = git(layout.root, "log", "-n", "1", "--format=%H", "--", relative).stdout.strip()
    except (GitFailed, OSError):
        return "git could not say whether covered.json is committed", None
    return None, {"rowsCovered": record["rowsCovered"], "commit": commit}


def run(layout, tool, pilot, row_number):
    covered = None
    if not pilot:
        problem, covered = covered_problem(layout)
        if problem:
            print(f"Nothing is run: {problem}.")
            return 1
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
    print(f"The mutation tool: {describe_tool(tool_record(tool))}.", flush=True)
    settings = Settings(TELLTALE, Path(tool).absolute(), left_file=layout.left, covered=covered)
    return run_rows(rows, layout.set_folder(pilot), settings, layout, layout.starts(pilot))


def try_lines(phase0_record, parent, result):
    """What `try` prints of a run beside what Phase 0 recorded."""
    lines = [f"Phase 0 recorded first parent {str(phase0_record.get('base') or 'none')[:9]}; the clone gives "
             f"{parent[:9]}."]
    for name, seconds in (result.get("checkSeconds") or {}).items():
        lines.append(f"  {name}: {seconds} s")
    rule = result.get("secondRule")
    if isinstance(rule, dict):
        said = {True: "run", False: "not run, the rule does not call for it",
                None: "not run, the rule could not be read"}.get(rule.get("runsAgain"), "not read")
        lines.append(f"  fail-before a second time: {said} ({rule.get('why')})")
    if result.get("second"):
        lines.append(f"  fail-before a second time: {result['second']}")
    return lines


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
    phase0_record = next((json.loads(line) for line in PHASE0_RESULTS.read_text().splitlines()
                          if line.strip() and json.loads(line)["repo"] == repo and json.loads(line)["pr"] == number),
                         None)
    if phase0_record is None or not phase0_record.get("head"):
        print(f"Pull request {number} of {repo} is not in Phase 0's records with a merge commit.")
        return 1
    for problem in (telltale_problem(TELLTALE), tool_problem(tool)):
        if problem:
            print(f"Nothing is run: {problem}")
            return 1
    folder_of_repo = layout.repos / BY_REPO[repo]["name"]
    parent = git(folder_of_repo, "rev-parse", f"{phase0_record['head']}^1").stdout.strip()
    row = with_marks({"package": repo, "pullRequest": number, "merged": phase0_record.get("merged_at"),
                      "mergeCommit": phase0_record["head"], "firstParent": parent, "changedFiles": None},
                     phase0_index())
    lock = take_lock(layout)
    if lock is None:
        print("Another run holds .work/phase4-step3/lock: nothing is run.")
        return 1
    signal.signal(signal.SIGTERM, interrupted)
    folder = layout.work / "try" / f"{BY_REPO[repo]['name']}-{number}"
    print(f"The mutation tool: {describe_tool(tool_record(tool))}.", flush=True)
    settings = Settings(TELLTALE, Path(tool).absolute(), left_file=layout.left)
    before = layout.work / "clones-before.json"
    if not before.is_file():
        write_durably(before, dump(clone_record(settings.watch)))
    try:
        result, ran = run_row(row, folder, settings, layout.work / "scratch", BY_REPO[repo]["testArguments"], before,
                              layout.work / "try" / "starts.json")
    except HarnessFailed as why:
        print(f"Stopped: it has no outcome: {why.cause}.")
        return 1
    except (LeftRunning, StrangerSeen) as why:
        print(f"Stopped: {why}.")
        return 1
    finally:
        write_durably(layout.work / "clones-after.json", dump(clone_record(settings.watch)))
    print((f"ran {ran}: " if ran else "had its outcome already, not run again: ") + describe(row, result))
    for line in try_lines(phase0_record, parent, result):
        print(line)
    kept = folder / "kept"
    shutil.rmtree(kept, ignore_errors=True)
    kept.mkdir()
    counts, refused = copy_outputs(folder, kept, row, result)
    hits = private_hits(kept, private_patterns())
    problems = row_problems(row, counts, kept) + [f"{one} is not a file the tool writes there, and is not kept"
                                                  for one in refused]
    print(f"What keep would keep of it is in {kept.relative_to(layout.root)}: "
          + ("nothing the scan refuses." if not hits else "the scan would refuse:"))
    for hit in hits:
        print(f"  {hit[0]}, {hit[1]}: {hit[2]}")
    for problem in problems:
        print(f"  keep would refuse: {problem}")
    return 0 if result.get("clonesProblem") is None else 1


# ------------------------------------------------------------------------------------------------- what is counted

RECEIPT_FILES = ("receipt.md", "receipt.json", "receipt.sarif")       # what `telltale receipt` writes in its folder
OUTPUT_FILES = (("mutants.json", "out/mutants.json"), ("fail-before.json", "out/fail-before.json"),
                ("fail-before-times.json", "out/fail-before-times.json"),
                ("fail-before-second.json", "second/fail-before.json"))
KEPT_FILES = set(RECEIPT_FILES) | {name for name, _ in OUTPUT_FILES} | {"row.json"}


def fail_before_counts(data):
    """fail-before's verdict, reason, the tests it names and its counts, each None where it cannot be read; None for
    the whole where there is no output that could be read."""
    if not isinstance(data, dict):
        return None
    tests = data.get("tests") if isinstance(data.get("tests"), dict) else {}
    names = names_of_tests(tests.get("failWithoutIt"))
    counted, passed = counts_of_tests(tests)
    return {"result": data["result"] if isinstance(data.get("result"), str) else None,
            "reason": data["reason"] if isinstance(data.get("reason"), str) else None,
            "testsNamed": len(names) if names is not None else None,
            "withTheChange": counted, "passedWithTheChange": passed}


def each_line_counts(receipt):
    """The other check's counts from receipt.json, each None where it is not a whole number from 0."""
    each = receipt.get("withEachLineChanged") if isinstance(receipt, dict) else None
    if not isinstance(each, dict):
        return None
    lines = each.get("lines") if isinstance(each.get("lines"), dict) else {}
    mutants = each.get("mutants") if isinstance(each.get("mutants"), dict) else {}

    def number(source, key):
        value = source.get(key)
        return value if whole_number(value) and value >= 0 else None

    survived, not_reached = number(mutants, "survived"), number(mutants, "notReached")
    return {"judged": each.get("judged") if isinstance(each.get("judged"), bool) else None,
            "linesChanged": number(lines, "changed"), "linesWithChanges": number(lines, "withMutants"),
            "changesListed": number(mutants, "total"), "caught": number(mutants, "killed"),
            "unnoticed": survived + not_reached if None not in (survived, not_reached) else None,
            "notDeterminable": number(mutants, "notDeterminable")}


def row_counts(row, result, folder, outputs=None):
    """row.json: the counts of "What is counted by rule" for one row, from its files alone."""
    out = folder / "out"
    receipt = result.get("receipt") is True
    receipt_json = read_json(out / "receipt" / "receipt.json") if receipt else None
    receipt_md = out / "receipt" / "receipt.md"
    try:
        lines = len(receipt_md.read_text().splitlines()) if receipt and receipt_md.is_file() else None
    except (OSError, ValueError):
        lines = None
    seconds = result.get("checkSeconds") if isinstance(result.get("checkSeconds"), dict) else {}
    second = result.get("second") if isinstance(result.get("second"), dict) else None
    script = result.get("seconds")
    counts = {key: row[key] for key in ("row", "pilot") if key in row}
    counts.update({
        "package": row["package"], "pullRequest": row["pullRequest"], "mergeCommit": row["mergeCommit"],
        "firstParent": row["firstParent"],
        "builtAgainst": bool(row.get("phase0", {}).get("inSample")),
        "phase0Category": row.get("phase0", {}).get("category"),
        "replayedInPhase3Step7": bool(row.get("replayedInPhase3Step7")),
        "receipt": result.get("receipt"), "reason": result.get("reason"),
        "scriptStatus": result.get("status"), "endedAtLimit": result.get("endedAtLimit"),
        "scriptLastLine": script_last_line(result),
        "scriptStarted": result.get("scriptStarted"), "ended": result.get("ended"),
        "failBefore": fail_before_counts(read_json(out / "fail-before.json")),
        "withEachLineChanged": each_line_counts(receipt_json),
        "seconds": {"script": script if isinstance(script, (int, float)) and not isinstance(script, bool) else None,
                    "mutants": seconds.get("mutants"), "failBefore": seconds.get("failBefore"),
                    "receipt": seconds.get("receipt")},
        "receiptLines": lines, "receiptOver50Lines": None if lines is None else lines > SCREEN,
        "secondFailBeforeRule": result.get("secondRule"),
        "secondFailBefore": None if not second else (
            {"state": second.get("state")} if second.get("state") != "made" else {
                "state": "made", "endedInItsLimit": second.get("endedInItsLimit"), "status": second.get("status"),
                "wroteOutput": second.get("wroteOutput"), "readable": second.get("readable"),
                "sameBytes": second.get("sameBytes"), "ended": second.get("ended")}),
        "mutationTool": result.get("mutationTool"),
        "coveredAtStart": result.get("coveredAtStart"),
        "outputs": outputs,
    })
    counts["over446Seconds"] = None if counts["seconds"]["script"] is None else counts["seconds"]["script"] > SLOW
    return counts


IDENTITY = ("package", "pullRequest", "mergeCommit", "firstParent")


def identity_problem(row, record, what):
    number = "pilot" if "pilot" in row else "row"
    keys = (number, *IDENTITY) if number in row else IDENTITY
    differ = [key for key in keys if not same_value(record.get(key), row.get(key))]
    if differ:
        return (f"its {what} names another {', '.join(differ)} than the {'pilot' if number == 'pilot' else 'sample'}"
                f"'s row {row.get(number, '')}".rstrip())
    return None


def row_problems(row, counts, folder):
    """The one validator of a kept row, used by keep, sheet, tally and Y2 (B3): what is wrong with its row.json and
    the files beside it in the folder, or []. Its record is to be the sample's row of that number; to say with true
    or false whether there is a receipt and whether the limit ended the script; to give a status, a limit and a reason
    that agree with that as Addendum 3 words it; to have a receipt.md there that is not empty exactly where it has a
    receipt, and none of the receipt's files where it has none; to have its second run of fail-before made where the
    rule called for one; and to hold no file but those keep keeps."""
    if not isinstance(counts, dict):
        return ["its row.json cannot be read as an object"]
    problems = []
    wrong = identity_problem(row, counts, "row.json")
    if wrong:
        problems.append(wrong)
    receipt, at_limit = counts.get("receipt"), counts.get("endedAtLimit")
    status, reason, last = counts.get("scriptStatus"), counts.get("reason"), counts.get("scriptLastLine")
    if not isinstance(receipt, bool):
        problems.append("it does not say with true or false whether there is a receipt")
    if not isinstance(at_limit, bool):
        problems.append("it does not say with true or false whether the limit ended the script")
    if last is not None and not isinstance(last, str):
        problems.append("the script's last line it gives is not text")
    if receipt is True:
        if at_limit is not False:
            problems.append("it says there is a receipt, and that the limit ended the script")
        if not same_value(status, 0):
            problems.append("it says there is a receipt, and the script's status is not 0")
        if reason is not None:
            problems.append("it says there is a receipt, and gives a reason for none")
        if not receipt_md_holds(folder / "receipt.md"):
            problems.append("it says there is a receipt, and receipt.md is not there or is empty")
    elif receipt is False:
        if at_limit is True:
            if reason != REASON_LIMIT:
                problems.append("the limit ended the script, and its reason is not the limit's")
            if status is not None:
                problems.append("the limit ended the script, and it gives the script's status")
        elif at_limit is False:
            if not whole_number(status):
                problems.append("it has no receipt and gives no status of the script")
            elif reason != status_reason(status, last if isinstance(last, str) else None):
                problems.append(f"its reason is not the rule's for a script that ended with status {status}")
        kept = [name for name in RECEIPT_FILES if (folder / name).exists()]
        if kept:
            problems.append(f"it has no receipt, and a file of the receipt is kept: {', '.join(kept)}")
    rule = counts.get("secondFailBeforeRule")
    second = counts.get("secondFailBefore")
    if isinstance(rule, dict) and rule.get("runsAgain") is True and not (isinstance(second, dict)
                                                                        and second.get("state") == "made"):
        problems.append("the rule called for a second run of fail-before, and it is not made")
    others = sorted(path.name for path in Path(folder).iterdir() if path.name not in KEPT_FILES) \
        if Path(folder).is_dir() else []
    if others:
        problems.append(f"it holds files that keep does not keep: {', '.join(others[:10])}")
    return problems


def result_problem(row, result, folder):
    """Why a row's result.json under .work/ cannot be kept as that row's, or None: it cannot be read, names another
    row, package, pull request, merge commit or base than the sample's row of that number, does not say whether there
    is a receipt, gives an outcome that its status, its last line and its receipt.md do not give (outcome_of), its
    second run of fail-before is still to be made, or it does not say when its script started."""
    if not isinstance(result, dict):
        return "its result.json cannot be read as an object"
    wrong = identity_problem(row, result, "result.json")
    if wrong:
        return wrong
    if not isinstance(result.get("receipt"), bool) or not isinstance(result.get("endedAtLimit"), bool):
        return "its result.json does not say with true or false whether there is a receipt and whether the limit ended it"
    status = result.get("status")
    if not (status is None or whole_number(status)):
        return "its result.json gives a status that is not a whole number"
    if outcome_of(status, result["endedAtLimit"], script_last_line(result), folder / "out" / "receipt" / "receipt.md") \
            != (result["receipt"], result.get("reason")):
        return "its result.json gives an outcome that its status, its last line and its receipt.md do not give"
    if second_pending(result):
        return "its second run of fail-before is still to be made: run it again first"
    if parse_time(result.get("scriptStarted")) is None:
        return "its result.json does not say when its script started (a record of an earlier harness)"
    return None


def copy_outputs(folder, target, row, result):
    """Copies into target what is kept of a row: for a row with a receipt, the files the tool writes in its receipt
    folder (RECEIPT_FILES), any other file there being refused and named; for a row without one, none of that folder's
    files; and each of the outputs named (OUTPUT_FILES) that is there and reads as JSON. row.json says of each output
    whether it was kept, was not there, or was unreadable. Returns (row.json's counts, the files refused)."""
    refused = []
    receipt_folder = folder / "out" / "receipt"
    if result.get("receipt") is True and receipt_folder.is_dir():
        for path in sorted(receipt_folder.iterdir()):
            if path.name in RECEIPT_FILES and path.is_file() and not path.is_symlink():
                shutil.copyfile(path, target / path.name)
            else:
                refused.append(f"out/receipt/{path.name}")
    outputs = {}
    for name, source in OUTPUT_FILES:
        path = folder / source
        if not path.is_file() or path.is_symlink():
            outputs[name] = "not there"
        elif read_json(path) is None:
            outputs[name] = "unreadable"
        else:
            shutil.copyfile(path, target / name)
            outputs[name] = "kept"
    counts = row_counts(row, result, folder, outputs)
    (target / "row.json").write_text(dump(counts))
    return counts, refused


SCRIPT_LINE_FIELDS = ("$.reason", "$.scriptLastLine")


def folder_difference(staged, kept):
    """What differs between what keep would keep of a row now and what is kept of it: a file's name, or None."""
    names = sorted({path.name for path in staged.iterdir()} | {path.name for path in kept.iterdir()})
    for name in names:
        one, other = staged / name, kept / name
        if not one.is_file() or not other.is_file() or one.read_bytes() != other.read_bytes():
            return name
    return None


def place(staged, final):
    """Puts a staged folder where it is kept by one rename, which a crash cannot leave half done."""
    try:
        os.rename(staged, final)
    except OSError as why:
        if why.errno != errno.EXDEV:
            raise
        partial = final.with_name(f".{final.name}.partial")
        shutil.rmtree(partial, ignore_errors=True)
        shutil.copytree(staged, partial)
        make_durable(partial)
        os.rename(partial, final)
    fsync_folder(final.parent)


def keep(layout, pilot=False, patterns=None):
    """Copies each row's outputs, and the records of the clones and of the starts, into the step's folder. It holds
    the run's lock. Everything it would write is made under .work/ first, checked and scanned; if anything is refused,
    nothing is written. A kept row is never changed: a row kept already is left as it is if what would be kept of it
    now is the same, byte for byte, and otherwise keep refuses and names the row and the file."""
    lock = take_lock(layout)
    if lock is None:
        print("Not kept: another run, or keep, holds .work/phase4-step3/lock.")
        return 1
    try:
        return keep_held(layout, pilot, patterns or private_patterns())
    finally:
        lock.close()


def keep_held(layout, pilot, patterns):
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
    staged_rows, staged_runs = staging / target.name, staging / "runs"
    staged_rows.mkdir(parents=True)
    staged_runs.mkdir()
    try:
        for name, row in have.items():
            (staged_rows / name).mkdir()
            counts, refused = copy_outputs(set_folder / name, staged_rows / name, row, results[name])
            problems += [f"{label(row)} (folder {name}): {one} is not a file the tool writes in its receipt folder, "
                         f"and is not kept" for one in refused]
            problems += [f"{label(row)} (folder {name}): {one}" for one in row_problems(row, counts, staged_rows / name)]
        before, after = layout.work / "clones-before.json", layout.work / "clones-after.json"
        records = (read_json(before), read_json(after)) if before.is_file() and after.is_file() else None
        if records:
            (staged_runs / "clones.json").write_text(dump({"before": records[0], "after": records[1]}))
        if layout.starts(pilot).is_file():
            shutil.copyfile(layout.starts(pilot), staged_runs / layout.kept_starts(pilot).name)
        if problems:
            print("Not kept, nothing is written:")
            for problem in problems:
                print(f"  {problem}")
            return 1
        hits = private_hits(staging, patterns)
        if hits:
            print("Not kept, nothing is written: these files hold what may not be kept. The tool's outputs, the "
                  "script's lines and the records are not edited; say what to do.")
            for hit in hits:
                note = ""
                if hit[0].endswith("/row.json") and hit[1] in SCRIPT_LINE_FIELDS:
                    note = " (this is the script's last line, which the rule gives in the row's reason; it is not edited)"
                elif hit[0] == "runs/clones.json":
                    note = " (the record of the clones under .work/repos/, from git status)"
                print(f"  {hit[0]}, {hit[1]}: {hit[2]}{note}")
            return 1
        changed, new = [], []
        for name, row in have.items():
            if (target / name).exists():
                difference = folder_difference(staged_rows / name, target / name)
                if difference:
                    changed.append(f"{label(row)} (folder {name}): {difference} differs from what is kept")
            else:
                new.append(name)
        if changed:
            print("Not kept, nothing is written: a kept row is not changed.")
            for one in changed:
                print(f"  {one}")
            return 1
        target.mkdir(parents=True, exist_ok=True)
        for name in new:
            make_durable(staged_rows / name)
            place(staged_rows / name, target / name)
        layout.runs.mkdir(parents=True, exist_ok=True)
        for path in sorted(staged_runs.iterdir()):
            write_durably(layout.runs / path.name, path.read_text())
        removed = ""
        if not records and (layout.runs / "clones.json").exists():
            (layout.runs / "clones.json").unlink()
            removed = "; runs/clones.json is removed, as the records of the clones under .work/ are not there"
    finally:
        shutil.rmtree(staging, ignore_errors=True)
    print(f"Kept {len(have)} of {len(rows)} rows in {target.relative_to(layout.root)}, {len(new)} of them new"
          + (", with the record of the clones" if records else "") + removed + ".")
    return 0


# ------------------------------------------------------------------------------------------------- the sheet


def kept_row_counts(layout, rows):
    """The kept row.json of each of the sample's rows that holds (row_problems), in its order; the numbers of the rows
    not kept; and what is wrong with what is kept: a folder under rows/ that is no row's of the sample, or a row that
    does not hold."""
    counts, missing, problems = [], [], []
    folders = {folder_name(row) for row in rows}
    if layout.kept_rows().is_dir():
        strays = sorted(path.name for path in layout.kept_rows().iterdir() if path.name not in folders)
        if strays:
            problems.append(f"folders under rows/ that are no row's of the sample: {', '.join(strays)}")
    for row in rows:
        folder = layout.kept_rows() / folder_name(row)
        if not (folder / "row.json").is_file():
            missing.append(row["row"])
            continue
        one = read_json(folder / "row.json")
        wrong = row_problems(row, one, folder)
        if wrong:
            problems.append(f"rows/{folder_name(row)}: {'; '.join(wrong)}")
            continue
        counts.append(one)
    return counts, missing, problems


def cell(text):
    return str(text).replace("\\", "\\\\").replace("|", "\\|").replace("\n", " ")


def sheet_start(row):
    """A row's first three cells on the sheet: its number, its package, its pull request with its address."""
    address = f"https://github.com/{row['package']}/pull/{row['pullRequest']}"
    return f"| {row['row']} | {row['package']} | [{row['pullRequest']}]({address}) | "


def sheet_line(counts):
    """A row of the sheet, from a row that holds (row_problems): the path of its receipt, or the rule's reason."""
    path = f"rows/{counts['row']:02d}/receipt.md"
    last = f"[{path}]({path})" if counts["receipt"] else f"no receipt: {cell(counts['reason'])}"
    return f"{sheet_start(counts)}{last} |"


SHEET_HEAD = ["| Row | Package | Pull request | Receipt |", "|---|---|---|---|"]


def render_sheet(all_counts):
    return "\n".join(SHEET_HEAD + [sheet_line(one) for one in all_counts]) + "\n"


def of(count, whole):
    return {"n": count, "of": whole}


def known_sum(values, whole):
    """The sum of the values that could be read, how many those are, and of how many rows."""
    known = [value for value in values if isinstance(value, (int, float)) and not isinstance(value, bool)]
    return {"sum": round(sum(known), 3), "rows": len(known), "of": whole}


def seconds_of(one, key):
    seconds = one.get("seconds")
    value = seconds.get(key) if isinstance(seconds, dict) else None
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def group_counts(rows):
    whole = len(rows)
    receipts = [one for one in rows if one["receipt"]]
    no_receipt = [one for one in rows if not one["receipt"]]
    statuses = {}
    for one in no_receipt:
        if not one["endedAtLimit"]:
            statuses[str(one["scriptStatus"])] = statuses.get(str(one["scriptStatus"]), 0) + 1
    fail = [one["failBefore"] for one in rows if isinstance(one.get("failBefore"), dict)]
    verdicts = {}
    for one in fail:
        verdict = verdicts.setdefault(one.get("result") if isinstance(one.get("result"), str) else "(could not be read)",
                                      {"rows": 0, "reasons": {}})
        verdict["rows"] += 1
        reason = one.get("reason") if isinstance(one.get("reason"), str) else "(none given)"
        verdict["reasons"][reason] = verdict["reasons"].get(reason, 0) + 1
    named = [one["testsNamed"] for one in fail if whole_number(one.get("testsNamed"))]
    each = [one["withEachLineChanged"] for one in rows if isinstance(one.get("withEachLineChanged"), dict)]
    script = [seconds_of(one, "script") for one in rows if seconds_of(one, "script") is not None]
    lines = [one["receiptLines"] for one in receipts if whole_number(one.get("receiptLines"))]
    second = [one["secondFailBefore"] for one in rows
              if isinstance(one.get("secondFailBefore"), dict) and one["secondFailBefore"].get("state") == "made"]
    return {
        "rows": whole,
        "receipt": of(len(receipts), whole),
        "noReceipt": {**of(len(no_receipt), whole),
                      "atTheLimit": of(sum(1 for one in no_receipt if one["endedAtLimit"]), whole),
                      "byStatus": {status: of(count, whole) for status, count in sorted(statuses.items())},
                      "reasons": {reason: of(sum(1 for one in no_receipt if one["reason"] == reason), whole)
                                  for reason in sorted({one["reason"] for one in no_receipt})}},
        "failBefore": {
            "rowsWithAnOutput": of(len(fail), whole),
            "verdicts": {name: {"rows": of(entry["rows"], len(fail)),
                                "reasons": {reason: of(count, entry["rows"])
                                            for reason, count in sorted(entry["reasons"].items())}}
                         for name, entry in sorted(verdicts.items())},
            "testsNamed": {"sum": sum(named), "rows": len(named), "of": whole},
            "rowsNamingATest": of(sum(1 for count in named if count), len(named))},
        "withEachLineChanged": {
            "rowsWithCounts": of(len(each), whole),
            **{key: known_sum([one.get(key) for one in each], whole) for key in
               ("linesChanged", "linesWithChanges", "changesListed", "caught", "unnoticed", "notDeterminable")}},
        "seconds": {"script": {**known_sum(script, whole), "most": max(script) if script else None},
                    **{key: known_sum([seconds_of(one, key) for one in rows], whole)
                       for key in ("mutants", "failBefore", "receipt")}},
        "over446Seconds": of(sum(1 for value in script if value > SLOW), len(script)),
        "receiptLines": {"sum": sum(lines), "rows": len(lines), "of": len(receipts), "most": max(lines, default=None),
                         "over50": of(sum(1 for count in lines if count > SCREEN), len(lines))},
        "failBeforeTwice": {"ran": of(len(second), whole),
                            "sameBytes": of(sum(1 for one in second if one.get("sameBytes") is True), len(second)),
                            "differ": of(sum(1 for one in second if one.get("sameBytes") is False), len(second)),
                            "notCompared": of(sum(1 for one in second if one.get("sameBytes") is None), len(second)),
                            "didNotEndInItsLimit": of(sum(1 for one in second if one.get("endedInItsLimit") is False),
                                                      len(second)),
                            "wroteNoOutput": of(sum(1 for one in second if one.get("endedInItsLimit") is True
                                                    and not one.get("wroteOutput")), len(second)),
                            "outputUnreadable": of(sum(1 for one in second if one.get("wroteOutput") is True
                                                       and one.get("readable") is False), len(second))},
    }


def starts_counts(starts):
    """The starts of rows (Addendum 3): how many, how many gave no outcome, and the causes, each with its
    denominator; None where no record of them is kept."""
    if not isinstance(starts, list):
        return None
    entries = [one for one in starts if isinstance(one, dict)]
    without = [one for one in entries if one.get("outcome") is None]
    causes = {}
    for one in without:
        causes[str(one.get("cause"))] = causes.get(str(one.get("cause")), 0) + 1
    return {"starts": len(entries), "withoutAnOutcome": of(len(without), len(entries)),
            "causes": {cause: of(count, len(without)) for cause, count in sorted(causes.items())},
            "rowsWithoutAnOutcomeOnce": sorted({one.get("row", one.get("pilot")) for one in without
                                                if whole_number(one.get("row", one.get("pilot")))})}


def render_tallies(all_counts, starts=None):
    def both(rows):
        return {"all": group_counts(rows),
                "withoutBuiltAgainst": group_counts([one for one in rows if not one.get("builtAgainst")])}
    return dump({
        **both(all_counts),
        "byPackage": {package["repo"]: both([one for one in all_counts if one["package"] == package["repo"]])
                      for package in PACKAGES},
        "phase0BesideFailBefore": [
            {"row": one["row"], "package": one["package"], "pullRequest": one["pullRequest"],
             "phase0Category": one.get("phase0Category"),
             "failBefore": one["failBefore"].get("result") if isinstance(one.get("failBefore"), dict) else None,
             "failBeforeTestsNamed": one["failBefore"].get("testsNamed") if isinstance(one.get("failBefore"), dict)
             else None}
            for one in all_counts if one.get("builtAgainst")],
        "starts": starts_counts(starts),
    })


def sheet(layout):
    """Writes sheet.md and tallies.json, or, where it refuses, leaves neither: earlier ones are removed first."""
    layout.sheet.unlink(missing_ok=True)
    layout.tallies.unlink(missing_ok=True)
    rows = layout.rows()
    all_counts, missing, problems = kept_row_counts(layout, rows)
    if missing:
        print(f"No sheet: rows {', '.join(map(str, missing))} are not kept yet (run, then keep).")
        return 1
    starts = read_json(layout.kept_starts()) if layout.kept_starts().is_file() else None
    if layout.kept_starts().is_file() and not isinstance(starts, list):
        problems.append("runs/starts.json cannot be read as a list")
    if problems:
        print("No sheet: what is kept is not the sample's rows as the rule reads them:")
        for problem in problems:
            print(f"  {problem}")
        return 1
    write_durably(layout.sheet, render_sheet(all_counts))
    write_durably(layout.tallies, render_tallies(all_counts, starts))
    counted = starts_counts(starts)
    print(f"Wrote sheet.md and tallies.json for {len(all_counts)} rows: "
          f"{sum(1 for one in all_counts if one['receipt'])} with a receipt; "
          + (f"{counted['withoutAnOutcome']['n']} of {counted['starts']} starts gave no outcome."
             if counted else "no record of the starts is kept."))
    return 0


# ------------------------------------------------------------------------------------------------- the owner's answers


class Refused(Exception):
    pass


def read_sort(text):
    """sort.json as JSON, refusing an object that gives a key twice."""
    try:
        return json.loads(text, object_pairs_hook=no_key_twice_in("sort.json"))
    except ValueError:
        raise Refused("sort.json is not JSON")


def tally_counts(all_counts, answers, m):
    """decision.json from the kept rows, the owner's answers and m, the rows covered, from covered.json (Addendum 3):
    the rows covered are rows 1 to m. Raises Refused for answers that are malformed or not allowed, and for a sort.json
    that gives its own rowsCovered. A covered row with a receipt and no answer is not refused: the sort is not
    complete, the counts are of what was sorted, and the end is the first's kind, which recommends nothing."""
    by_row = {one["row"]: one for one in all_counts}
    if not isinstance(answers, dict) or not isinstance(answers.get("answers"), list):
        raise Refused('sort.json is not {"answers": [...]}')
    if "rowsCovered" in answers:
        raise Refused("sort.json gives rowsCovered: the rows covered are named in covered.json alone (Addendum 3)")
    extra = sorted(set(answers) - {"answers"})
    if extra:
        raise Refused(f"sort.json gives {', '.join(map(repr, extra))}, which is not one of its fields")
    if not whole_number(m) or not min(COVERED_AT_LEAST, len(by_row)) <= m <= len(by_row):
        raise Refused(f"the rows covered, {m!r}, are not a whole number from {min(COVERED_AT_LEAST, len(by_row))} to "
                      f"{len(by_row)}")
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
    sorted_rows = len(given)
    looked = sum(1 for one in given.values() if one["wrong"] in ("yes", "no"))
    largest = []
    if not_sorted:
        end = {"number": 1, "says": "the sort is not complete: the counts of what was sorted, and no recommendation"}
    elif m < COVERED_AT_LEAST:
        end = {"number": 1, "says": f"fewer than {COVERED_AT_LEAST} rows covered: the counts, and no recommendation"}
    elif everything["wrongYes"]["n"] * 4 >= m:
        end = {"number": 2, "says": "wrong: yes for a quarter of the rows covered or more: no outside project is asked "
                                    "yet, and the next step is what the owner found wrong"}
    elif (everything["act"]["n"] + everything["lean"]["n"]) * 2 >= m:
        end = {"number": 3, "says": f"act and lean together are half of the rows covered or more: ask an outside "
                                    f"project. {looked} of the {sorted_rows} receipts sorted were looked at for what is "
                                    f"wrong in them"}
    else:
        three = {"nothing": everything["nothing"]["n"], "unreadable": everything["unreadable"]["n"],
                 "no receipt": everything["noReceipt"]["n"]}
        most = max(three.values())
        largest = [name for name, count in three.items() if count == most]
        end = {"number": 4, "says": "otherwise: no outside project is asked yet; the largest of nothing, unreadable "
                                    "and no receipt says what the next step is about"}
    return {"rowsCovered": m, "sortComplete": not not_sorted, "rowsNotSorted": not_sorted, "counts": everything,
            "withoutBuiltAgainst": counts([one for one in covered if not one.get("builtAgainst")]),
            "byPackage": {package["repo"]: counts([one for one in covered if one["package"] == package["repo"]])
                          for package in PACKAGES},
            "wrongAmongSorted": {word: of(sum(1 for one in given.values() if one["wrong"] == word), sorted_rows)
                                 for word in WRONG},
            "end": end, "largest": largest}


DECIDING = ("Y1", "Y2", "Y4", "Y5", "Y6", "Y9")      # Addendum 3: "What decides" is applied only if these pass


def decide(decision, verdicts):
    """Puts the verdicts of the six beside the counts; where one is not pass, the end recommends nothing and says
    which did not pass (Addendum 3)."""
    decision["expectations"] = {name: verdicts.get(name, {"verdict": "unknown", "seen": "not judged"})
                                for name in DECIDING}
    not_passed = [name for name in DECIDING if decision["expectations"][name].get("verdict") != "pass"]
    decision["expectationsNotPassed"] = not_passed
    if not_passed:
        decision["end"] = {"number": None, "says": f"recommends nothing: {', '.join(not_passed)} did not pass, and "
                                                   f"What decides is applied only if {', '.join(DECIDING)} pass"}
        decision["largest"] = []
    return decision


def tally(layout, judge=None, patterns=None, rule_again=None):
    """Writes decision.json, or, where it refuses, leaves none: an earlier one is removed first. It judges Y1, Y2, Y4,
    Y5, Y6 and Y9 itself (judge_expectations, as check does; judge: a stand-in in the self-test)."""
    layout.decision.unlink(missing_ok=True)
    patterns = patterns or private_patterns()
    rows = layout.rows()
    all_counts, missing, problems = kept_row_counts(layout, rows)
    if missing or problems:
        print("Nothing counted: " + "; ".join(([f"rows {', '.join(map(str, missing))} are not kept"] if missing else [])
                                             + problems) + ".")
        return 1
    try:
        m = read_covered(layout.covered, len(rows))["rowsCovered"]
    except Refused as why:
        print(f"Nothing counted: {why}.")
        return 1
    if not layout.sort.is_file():
        print("Nothing counted: sort.json is not there.")
        return 1
    try:
        decision = tally_counts(all_counts, read_sort(layout.sort.read_text()), m)
    except (Refused, OSError, UnicodeDecodeError) as why:
        print(f"Refused, nothing counted: {why if isinstance(why, Refused) else 'sort.json could not be read'}. "
              f"This session asks the owner; it does not complete the answers.")
        return 1
    verdicts = judge() if judge else judge_expectations(layout, rule_again=rule_again, patterns=patterns,
                                                        names=DECIDING)
    decide(decision, verdicts)
    text = dump(decision)
    hits = private_hits_in_text(text, "decision.json", patterns, as_json=True)
    if hits:
        print("Refused, nothing counted: decision.json would hold what may not be kept: "
              + "; ".join(f"{one[1]}: {one[2]}" for one in sorted(hits)[:10]))
        return 1
    write_durably(layout.decision, text)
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
        if line != sheet_line(counts):
            return "fail", f"row {row['row']} is not made only of its number, package, pull request and receipt"
    return "pass", f"{len(body)} rows, the sample's in its order, each of only the fields named, and nothing else"


FULL_COMMIT = re.compile(r"[0-9a-f]{40}")
SHA256 = re.compile(r"[0-9a-f]{64}")


def last_end(all_counts):
    """The latest end recorded of the kept rows, the second runs of fail-before included; None where a row records
    no end."""
    ends = []
    for one in all_counts:
        ended = parse_time(one.get("ended"))
        if ended is None:
            return None
        ends.append(ended)
        second = one.get("secondFailBefore")
        if isinstance(second, dict) and second.get("state") == "made":
            if parse_time(second.get("ended")) is None:
                return None
            ends.append(parse_time(second["ended"]))
    return max(ends) if ends else None


def judge_clones(records, outside, end):
    """Y3 from runs/clones.json, the paths outside this step's folder that git status shows here, and the latest end
    of the kept rows. Unknown unless the record from before the runs and the one from after each hold, for each of the
    three clones, a full commit and the text of git status, and the record from after is later than the last row's
    end (Addendum 2, B7)."""
    if not isinstance(records, dict):
        return "unknown", "runs/clones.json is not there, or holds no record from before the runs and from after"
    (_, before), (after_when, after) = clones_of(records.get("before")), clones_of(records.get("after"))
    if before is None or after is None:
        return "unknown", "runs/clones.json holds no record from before the runs and from after"

    def holds(state):
        return (isinstance(state, dict) and isinstance(state.get("head"), str) and FULL_COMMIT.fullmatch(state["head"])
                and isinstance(state.get("status"), str))

    lacking = [f"{name} {when}" for when, record in (("before", before), ("after", after)) for name in CLONES
               if not holds(record.get(name))]
    both = [name for name in CLONES if holds(before.get(name)) and holds(after.get(name))]
    changed = [name for name in both if before[name] != after[name]]
    after_time = parse_time(after_when)
    timing = ("the rows' ends are not all recorded" if end is None
              else "the record from after has no time" if after_time is None
              else "the record from after is not later than the last row's end" if after_time <= end else None)
    seen = (f"{len(both)} of {len(CLONES)} clones recorded in full before and after; changed: "
            f"{', '.join(changed) or 'none'}; not recorded in full: {', '.join(lacking) or 'none'}; "
            f"{timing or 'the record from after is later than the last row end'}; outside this step's folder git "
            f"status shows {len(outside)} paths")
    if changed or outside:
        return "fail", seen
    if lacking or timing:
        return "unknown", seen
    return "pass", seen


def judge_tool(all_counts, rows, missing, problems, patterns=None):
    """Y9 from the record of the mutation tool in each kept row of the sample: pass, or unknown with what was seen.
    Never fail: an executable alone does not tell what it was built from. Each row's script is to have been started,
    with the record taken just before it, and every record the same: a checksum of 64 hexadecimal digits, in a
    checkout at a full commit that begins with the pin, with no tracked file but Package.resolved differing. What of
    a record is written goes through the scan first (shown)."""
    patterns = patterns or PRIVATE
    if not rows:
        return "unknown", "no sample.json"
    if missing or problems:
        return "unknown", f"of {len(rows)} rows, {len(missing)} not kept and {len(problems)} kept rows not the sample's"
    not_started = [one["row"] for one in all_counts if parse_time(one.get("scriptStarted")) is None]
    if not_started:
        return "unknown", f"rows whose script is not recorded as started: {not_started[:10]}"
    records = [one.get("mutationTool") for one in all_counts]
    without = sum(1 for record in records if not isinstance(record, dict))
    if without:
        return "unknown", f"{without} of {len(rows)} kept rows have no record of the mutation tool"
    distinct = sorted({json.dumps(record, sort_keys=True) for record in records})
    if len(distinct) != 1:
        return "unknown", f"the {len(rows)} rows were run with {len(distinct)} different records of the mutation tool"
    record = json.loads(distinct[0])
    digest = record.get("sha256")
    if not isinstance(digest, str) or not SHA256.fullmatch(digest):
        return "unknown", "the record's checksum is not 64 hexadecimal digits"
    checkout = record.get("checkout")
    if not isinstance(checkout, dict):
        return "unknown", (f"SHA-256 {digest[:12]}: the file lies in no git checkout, and an executable alone does not "
                           f"tell what it was built from")
    commit, differ = checkout.get("commit"), checkout.get("trackedFilesThatDiffer")
    if not isinstance(commit, str) or not FULL_COMMIT.fullmatch(commit) or not commit.startswith(PINNED_TOOL_COMMIT):
        return "unknown", (f"SHA-256 {digest[:12]}: its checkout's commit, {shown(commit, patterns)[:40]}, is not a full "
                           f"commit that begins with {PINNED_TOOL_COMMIT}")
    if not isinstance(differ, list) or not all(isinstance(one, str) for one in differ):
        return "unknown", f"SHA-256 {digest[:12]}, commit {commit[:9]}: which tracked files differ could not be read"
    extra = sorted(set(differ) - TOOL_MAY_DIFFER)
    if extra:
        return "unknown", (f"SHA-256 {digest[:12]}, commit {commit[:9]}: {len(extra)} tracked files other than "
                           f"{', '.join(sorted(TOOL_MAY_DIFFER))} differ: "
                           f"{', '.join(shown(one, patterns) for one in extra[:10])}")
    return "pass", (f"each of {len(rows)} rows was run with the mutation tool of SHA-256 {digest[:12]}, in a checkout "
                    f"at commit {commit[:9]}, tracked files that differ: {', '.join(differ) or 'none'}")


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
ORDER = {"fail": 0, "unknown": 1, "pass": 2}


def worst(*verdicts):
    return min(verdicts, key=lambda one: ORDER[one[0]])


def judge_covered(layout, rows, all_counts):
    """Y1's part for covered.json (Addendum 3): it is in a commit, changed by no later commit and not since, well
    formed, and that commit comes before the first commit that holds a kept row and is an ancestor of it; and each
    kept row was run with it as committed (the commit and m its record of the run names)."""
    root, relative = layout.root, f"{layout.relative}/covered.json"
    added = git(root, "log", "--diff-filter=A", "--format=%H", "--", relative).stdout.split()
    touched = git(root, "log", "--format=%H", "--", relative).stdout.split()
    dirty = git(root, "status", "--porcelain", "--", relative).stdout.strip()
    first_row = git(root, "log", "--reverse", "--format=%H", "--", f"{layout.relative}/rows").stdout.split()
    if not added:
        if first_row:
            return "fail", "a kept row is committed, and covered.json is in no commit"
        return "unknown", "covered.json is in no commit yet"
    if len(touched) != 1 or dirty:
        return "fail", "covered.json was changed after the commit that added it"
    try:
        m = read_covered(layout.covered, len(rows))["rowsCovered"]
    except Refused:
        return "fail", "covered.json is not well formed"
    if first_row and (first_row[0] == added[-1] or git(root, "merge-base", "--is-ancestor", added[-1], first_row[0],
                                                       check=False).returncode != 0):
        return "fail", "the commit that added covered.json is not an ancestor of the first commit that holds a kept row"
    wrong = [one["row"] for one in all_counts if not (isinstance(one.get("coveredAtStart"), dict)
                                                      and one["coveredAtStart"].get("commit") == added[-1]
                                                      and same_value(one["coveredAtStart"].get("rowsCovered"), m))]
    if wrong:
        return "fail", f"rows not run with covered.json as committed: {wrong[:10]}"
    return "pass", (f"covered.json (m = {m}) is in commit {added[-1][:9]}, changed by no later commit, and "
                    + ("no commit holds a kept row yet" if not first_row else
                       f"is an ancestor of the first commit that holds a kept row, {first_row[0][:9]}")
                    + f"; {len(all_counts)} kept rows were run with it")


def judge_expectations(layout, rule_again=None, patterns=None, names=("Y1", "Y2", "Y3", "Y4", "Y5", "Y6", "Y9"),
                       rewriting=()):
    """Judges the expectations named, from the files, each {"verdict": pass, fail or unknown, "seen"}, in that order.
    What each says is made here, of counts, the step's file names and the rule's words: no exception's text and no
    path, and a field of a record only as the scan lets it through. A judgement that cannot be made is unknown, with
    what could not be done. Y5 is judged last; rewriting names the files it does not read because they are about to be
    written again (check's own)."""
    rule_again = rule_again or rule_again_by_running
    patterns = patterns or private_patterns()
    verdicts = {}

    def judged(name, could_not, function):
        if name not in names:
            return
        try:
            verdict, seen = function()
        except Exception:  # what it says is not kept: it may hold a path
            verdict, seen = "unknown", could_not
        verdicts[name] = {"verdict": verdict, "seen": seen}

    try:
        rows = layout.rows() if layout.sample.is_file() else []
        all_counts, missing, problems = kept_row_counts(layout, rows) if rows else ([], [], [])
    except Exception:  # a sample.json that cannot be read: Y2, Y6 and Y9 say there is none
        rows, all_counts, missing, problems = [], [], [], []

    def y1_sample():
        rule_ok, rule_seen = rule_again()
        if rule_ok is None:
            return "unknown", rule_seen
        if not rule_ok:
            return "fail", f"the rule applied again does not give the kept files: {rule_seen}"
        sample_path = f"{layout.relative}/sample.json"
        added = git(layout.root, "log", "--diff-filter=A", "--format=%H", "--", sample_path).stdout.split()
        touched = git(layout.root, "log", "--format=%H", "--", sample_path).stdout.split()
        dirty = git(layout.root, "status", "--porcelain", "--", sample_path).stdout.strip()
        outputs = [f"{layout.relative}/{name}" for name in ("rows", "pilot-rows", "sheet.md", "tallies.json",
                                                             "runs/clones.json", "runs/starts.json")]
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

    def y1():
        one = y1_sample()
        try:
            other = judge_covered(layout, rows, all_counts)
        except Exception:  # what it says is not kept: it may hold a path
            other = ("unknown", "the history of covered.json could not be read")
        return worst(one, other)[0], f"{one[1]}; {other[1]}"

    def y2():
        if not rows:
            return "unknown", "no sample.json"
        receipts = [one for one in all_counts if one["receipt"] is True]
        by_limit = [one for one in all_counts if one["receipt"] is False and one["endedAtLimit"] is True]
        by_status = [one for one in all_counts if one["receipt"] is False and one["endedAtLimit"] is False]
        seen = (f"of {len(rows)} rows: {len(receipts)} with a receipt, {len(by_limit)} no receipt at the limit, "
                f"{len(by_status)} no receipt with the script's status")
        if problems:
            return "fail", seen + f"; kept rows that do not hold: {len(problems)}"
        if missing:
            return "unknown", seen + f"; rows not kept yet: {missing}"
        return "pass", seen

    def y3():
        records = read_json(layout.runs / "clones.json")
        status_here = git(layout.root, "status", "--porcelain", "--untracked-files=all").stdout.splitlines()
        outside = [line[3:] for line in status_here if not line[3:].strip('"').startswith(layout.relative + "/")]
        if missing or problems:
            return "unknown", f"of {len(rows)} rows, {len(missing)} not kept and {len(problems)} that do not hold"
        return judge_clones(records, outside, last_end(all_counts))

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

    def y5():
        hits = private_hits(layout.step, patterns, skip=("replay.py", *rewriting))
        keys = []
        for path in [layout.sample, layout.pilot, layout.left_out, *sorted(layout.github.glob("*.json"))]:
            data = read_json(path)
            if data is not None:
                keys += [f"{path.name}: {shown(field, patterns)}: {shown(key, patterns)}"
                         for field, key in strings_with_fields(data)
                         if field.endswith("(a key)") and isinstance(key, str) and key.lower() in FORBIDDEN_KEYS]
        if hits or keys:
            return "fail", (f"{len(hits)} files and fields hold what may not be kept "
                            f"({'; '.join(f'{one[0]}, {one[1]}: {one[2]}' for one in hits[:10])}); keys of a title or "
                            f"a person: {keys[:10]}")
        files = sum(1 for path in layout.step.rglob("*") if path.is_file() and path.name != "replay.py"
                    and str(path.relative_to(layout.step)) not in rewriting and "__pycache__" not in path.parts)
        return "pass", (f"{files} files kept here, replay.py{''.join(f' and {one}' for one in rewriting)} aside, hold no "
                        f"path of this machine, address, host's name or token, and the sample's files have no key of a "
                        f"title or a person, whatever its case")

    judged("Y1", "the rule could not be applied again, or the history of sample.json or covered.json could not be read",
           y1)
    judged("Y2", "the kept rows could not be read", y2)
    judged("Y3", "the record of the clones or git status here could not be read", y3)
    judged("Y4", "git diff here could not be read", y4)
    judged("Y6", "the sheet could not be read", y6)
    judged("Y9", "the records of the mutation tool could not be read",
           lambda: judge_tool(all_counts, rows, missing, problems, patterns))
    judged("Y5", "the files kept here could not be read", y5)
    # What is about to be written is read as Y5 reads a kept file: a note that would hold what may not be kept is not
    # written, so that what is written agrees with Y5.
    for one in verdicts.values():
        if private_hits_in_text(one["seen"], "", patterns):
            one["seen"] = NOT_WRITTEN
    return {name: verdicts[name] for name in names if name in verdicts}


def check(layout, rule_again=None, patterns=None):
    """Judges Y1 to Y6 and Y9 (judge_expectations) and writes runs/check.json. Y5 reads what is about to be written as
    well."""
    patterns = patterns or private_patterns()
    ordered = judge_expectations(layout, rule_again=rule_again, patterns=patterns, rewriting=("runs/check.json",))
    text = dump(ordered)
    if private_hits_in_text(text, "runs/check.json", patterns, as_json=True):
        ordered = {name: {"verdict": "unknown" if name == "Y5" else one["verdict"], "seen": NOT_WRITTEN}
                   for name, one in ordered.items()}
        text = dump(ordered)
    for name, one in ordered.items():
        print(f"{name}: {one['verdict']}: {one['seen']}")
    write_durably(layout.runs / "check.json", text)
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
time.sleep(1000)' "$fixture/own-group.pid" > /dev/null &
    # A child in a session of its own: only its parent shows it is the script's.
    python3 -c 'import os, sys, time
os.setsid()
open(sys.argv[1], "w").write(str(os.getpid()))
time.sleep(1000)' "$fixture/own-session.pid" > /dev/null &
    # A process that leaves the script's tree and session, after it was seen below the script by its parent.
    python3 -c 'import os, sys, time
if os.fork():
    time.sleep(2)
    sys.exit(0)
os.setsid()
open(sys.argv[1], "w").write(str(os.getpid()))
time.sleep(1000)' "$fixture/left-tree.pid" > /dev/null &
    sleep 1000 > /dev/null &
    echo $! > "$fixture/child.pid"
    echo "started"
    while true; do sleep 1; done ;;
  hang-once)
    if [ ! -e "$fixture/release" ]; then
      echo first > "$out/first-attempt.txt"
      sleep 1000 > /dev/null &
      echo $! > "$fixture/child.pid"
      touch "$fixture/started"
      while true; do sleep 1; done
    fi ;;
  status1)
    echo "telltale mutants ended with status 2"
    echo "telltale mutants could not be run. Its log is mutants.log, in the logs the run keeps when it fails."
    exit 1 ;;
  debris)
    printf '{"result": "testsNot' > "$out/fail-before.json"
    mkdir -p "$out/receipt"
    printf '# Receipt\n\nHalf of' > "$out/receipt/receipt.md"
    echo "started"
    while true; do sleep 1; done ;;
  quick-child)
    sleep 1000 > /dev/null &
    echo $! > "$fixture/child.pid"
    # In the script's session and a group of its own: without the table, only the session shows it is the script's.
    python3 -c 'import os, sys, time
os.setpgrp()
open(sys.argv[1], "w").write(str(os.getpid()))
time.sleep(1000)' "$fixture/own-group.pid" > /dev/null &
    while [ ! -s "$fixture/own-group.pid" ]; do sleep 0.1; done ;;
esac
echo '{"schema": "stand-in"}' > "$out/mutants.json"
echo "telltale mutants ended with status 0"
cp "$project/fail-before.json" "$out/fail-before.json"
echo '{"schema": "stand-in"}' > "$out/fail-before-times.json"
echo "telltale fail-before ended with status 0"
mkdir -p "$out/receipt"
if [ "$behaviour" = empty-receipt ]; then : > "$out/receipt/receipt.md"
else printf '# Receipt\n\nOne line.\n' > "$out/receipt/receipt.md"; fi
cp "$project/receipt.json" "$out/receipt/receipt.json"
[ "$behaviour" = stray ] && echo "a note" > "$out/receipt/notes.txt"
echo "The receipt is made."
"""

STAND_IN_TELLTALE = r"""#!/bin/bash
while [ $# -gt 0 ]; do
  case "$1" in --out) out=$2; shift 2 ;; --project) project=$2; shift 2 ;; *) shift ;; esac
done
fixture=$(cat "$project/fixture")
echo "second $(cat "$project/row")" >> "$fixture/invocations"
if [ -e "$project/second-hang-once" ] && [ ! -e "$fixture/release-second" ]; then
  touch "$fixture/second-started"
  while true; do sleep 1; done
fi
if [ -e "$project/fail-before-second.json" ]; then cp "$project/fail-before-second.json" "$out"
else cp "$project/fail-before.json" "$out"; fi
"""

MADE_UP_RECEIPT = {"withEachLineChanged": {"judged": True,
                                           "lines": {"changed": 5, "withMutants": 2},
                                           "mutants": {"total": 4, "killed": 2, "survived": 1, "notReached": 0,
                                                       "notDeterminable": 1}}}
MADE_UP_TOOL = {"sha256": "a" * 64, "checkout": {"commit": PINNED_TOOL_COMMIT + "b" * 32,
                                                 "trackedFilesThatDiffer": ["Package.resolved"]}}
NOT_PRINTED = "(not printed: it holds what the scan refuses)"
FAST = 0.2                   # the self-test looks at the processes more often than a run does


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
        if row.get("secondHangOnce"):
            (project / "second-hang-once").write_text("")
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


def made_up_row(number, **more):
    return {"row": number, "package": PACKAGES[0]["repo"], "pullRequest": number, "mergeCommit": "m",
            "firstParent": "p", **more}


def test_settings(layout, fixture, checks, telltale, **more):
    named = {"limit": 30, "second_limit": 30, "make_clone": stand_in_clone(fixture), "watch": None,
             "left_file": layout.work / "left.json", "interval": FAST, "record_tool": lambda: MADE_UP_TOOL,
             "end_wait": 10, **more}
    return Settings(telltale, None, checks=checks, **named)


def fixture_run(fixture_file):
    """For the self-test: runs made-up rows with the stand-ins, as `run` would, in another process."""
    fixture = json.loads(Path(fixture_file).read_text())
    layout = Layout(step=fixture["step"], work=fixture["work"], repos=fixture["work"], root=fixture["root"])
    checks, telltale = Path(fixture["checks"]), Path(fixture["telltale"])
    settings = test_settings(layout, Path(fixture["fixture"]), checks, telltale, limit=fixture["limit"],
                             second_limit=fixture["limit"])
    signal.signal(signal.SIGTERM, interrupted)
    try:
        return run_rows(fixture["rows"], layout.set_folder(), settings, layout)
    except KeyboardInterrupt:
        return 130


def gone(pid, within=5):
    """Whether no process of that number is left, a zombie aside, within some seconds. A look that fails is not
    taken for proof: only "no such process", or ps saying that it is a zombie."""
    deadline = time.monotonic() + within
    while time.monotonic() < deadline:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        except PermissionError:
            return False
        done = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True)
        if done.returncode == 0 and done.stdout.strip().startswith("Z"):
            return True
        time.sleep(0.2)
    return False


def end_quietly(pids):
    for pid in pids:
        with contextlib.suppress(OSError, ValueError, TypeError):
            os.kill(int(pid), signal.SIGKILL)


def pids_in(fixture, names):
    found = []
    for name in names:
        with contextlib.suppress(OSError, ValueError):
            found.append(int((fixture / name).read_text().strip()))
    return found


QUIET_GIT = ["-c", "user.name=stand-in", "-c", "user.email=stand-in" + "@" + "example.invalid", "-c",
             "commit.gpgsign=false"]


def made_up_repo(folder):
    folder.mkdir(parents=True, exist_ok=True)
    git(folder, "init", "--quiet", "--initial-branch=main")
    return folder


def commit_all(folder, message, *paths):
    git(folder, "add", "--", *(paths or (".",)))
    git(folder, *QUIET_GIT, "commit", "--quiet", "--allow-empty", "-m", message)
    return git(folder, "rev-parse", "HEAD").stdout.strip()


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

    # The first package: pull requests that the rule takes or passes over, listed in an order that is not that of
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
        made_up_repo(folder)
        (folder / "Sources" / "A").mkdir(parents=True)
        (folder / "Sources" / "A" / "old.swift").write_text("let a = 1\n" * 20)
        commit_all(folder, "base")
        git(folder, "mv", "Sources/A/old.swift", "Sources/A/new.swift")
        merge = commit_all(folder, "rename")
        parent, paths, _ = git_diff_of(repos)(asp, merge)
        listed = [source("Sources/A/new.swift", "renamed", "Sources/A/old.swift")]
        cases.append(("the rule with git: a rename is the two names in git and in GitHub's list",
                      set(paths) == github_paths(listed) and set(paths) != {one["filename"] for one in listed},
                      str(paths), "['Sources/A/new.swift', 'Sources/A/old.swift']"))
    return cases


def scan_cases():
    """B1: the scan refuses any absolute path, a file: address, each form of an address, a path inside a string that
    is itself JSON, and the host's name whatever its length; it lets through web addresses with a domain and what the
    tool writes of a public package."""
    two_letters = "qz"                       # a made-up host's name of two letters
    patterns = private_patterns(extra_hosts=(two_letters, "made-up-host-name"))
    inner = '{"path":"\\/UsErS\\/fixture\\/x"}'
    refused = {
        "a path under the tmp folder": ("/tmp/fixture-work/project/.build/x", False),
        "a path under the Library folder": ("/Library/Developer/Xcode/toolchain", False),
        "a path under the var folder": ("/var/tmp/build/tool", False),
        "a path in the home folder's short form": ("~/fixture/x", False),
        "a file: address": ("file:///Applications/Xcode.app/Contents/Developer", False),
        "a web address of this machine's own": ("http://localhost:8080/fixture/x", False),
        "a web address of an address of digits": ("http://192.0.2.1/fixture/x", False),
        "an address with a domain literal": ("qa@[192.0.2.1]", False),
        "an address with an IPv6 literal": ("qa@[IPv6:2001:db8::1]", False),
        "an address with its at sign as an HTML reference": ("qa&#64;example.invalid", False),
        "an address with its at sign as a %-escape": ("qa%40example.invalid", False),
        "a path in a JSON string that is itself JSON, with escaped slashes": (dump({"detail": inner}), True),
        "the host's name of two letters": ("it was built on qz today", False),
        "the host's name of two letters, in capitals and joined": ("QZ-build.log", False),
        "the tool's placeholder followed by a space and an absolute path": ("of <work> /Users/fixture/x", False),
        "the tool's placeholder in another case": ("of <Work>/baseline/project/Sources/A/b.swift", False),
        "the tool's placeholder in capitals": ("of <WORK>/baseline/project/Sources/A/b.swift", False),
        "the tool's placeholder joined to a name before it": ("of x<work>/baseline/project/Sources/A/b.swift", False),
        "the tool's placeholder joined to a name after it": ("of <work>x/baseline/project/Sources/A/b.swift", False),
        "the tool's placeholder with a second absolute path later in the line":
            ("of <work>/baseline/project/Sources/A/b.swift and of /Users/fixture/x", False),
        "the tool's placeholder with a second absolute path later in a string that is itself JSON":
            (dump({"detail": dump({"whyNot": "a segment of <work>/baseline/project/A.swift is not read; see "
                                             "/Users/fixture/x"})}), True),
        "the tool's placeholder with a second absolute path joined by a space-free separator":
            ("of <work>/baseline/a.swift,/Users/fixture/x", False),
        "the tool's placeholder with a .. part, upwards to a path of this machine": ("of <work>/../../Users/fixture/x",
                                                                                     False),
        "the tool's placeholder with a .. part after a folder": ("of <work>/baseline/../../../Users/fixture/x", False),
        "the tool's placeholder with a .. part at its end": ("of <work>/baseline/..", False),
    }
    cases = []
    names = host_names(gethostname=lambda: "qz.local", ask=lambda key: {"ComputerName": "Q"}.get(key))
    cases.append(("B1: the host's names are kept whatever their length, one letter or two",
                  names == ["Q", "qz", "qz.local"], str(names), "['Q', 'qz', 'qz.local']"))
    for name, (text, as_json) in refused.items():
        hits = private_hits_in_text(text, "made-up.json" if as_json else "made-up.txt", patterns, as_json=as_json)
        ok = bool(hits) and (not as_json or any("(as JSON)" in hit[1] for hit in hits))
        cases.append((f"B1: the scan refuses {name}", ok, f"{len(hits)} hits, fields {sorted({hit[1] for hit in hits})}",
                      "refused" + (", in a field read as JSON" if as_json else "")))
    allowed = {
        "a web address on GitHub with a path": "See https://github.com/apple/swift-collections/pull/890 for it.",
        "a link in a table of the sheet": "| 1 | apple/swift-argument-parser | [942](https://github.com/apple/swift-"
                                          "argument-parser/pull/942) | [rows/01/receipt.md](rows/01/receipt.md) |",
        "a path of a package's file": "Sources/ArgumentParser/Parsable Types/CommandConfiguration.swift:12",
        "a manifest for one version of Swift": "It changed Package@swift-5.7.swift.",
        "a test's name": "-[BasicContainersTests.RigidArrayTests test_replace_consuming_full]",
        "a relative path upwards": "../phase1-step2/REPORT.md",
        "a day written with slashes": "12/13/2026",
        "a word with a slash": "and/or, lines changed / lines",
        "the schema of SARIF": '{"$schema": "https://json.schemastore.org/sarif-2.1.0.json"}',
        # What the tool wrote in mutants.json, coverage.whyNot, in the pilot (Scrubber, Sources/TelltaleCore/
        # MutantsRun.swift, writes <work> for its work folder).
        "the tool's placeholder for its work folder, as the tool writes it":
            "a segment of <work>/baseline/project/Sources/ArgumentParser/Parsing/ArgumentSet.swift is not five or six "
            "values of the kinds expected",
        "the tool's placeholder for its work folder, in a JSON string":
            dump({"coverage": {"whyNot": "a segment of <work>/baseline/project/Sources/ArgumentParser/Parsing/"
                                         "ArgumentSet.swift is not five or six values of the kinds expected"}}),
        "the tool's placeholder with a dotted name in its path": "<work>/baseline/project/.build/a..b/x.swift",
    }
    for name, text in allowed.items():
        hits = private_hits_in_text(text, "made-up.json" if text.startswith("{") else "made-up.txt", patterns,
                                    as_json=text.startswith("{"))
        cases.append((f"B1: the scan lets through {name}", not hits, f"{len(hits)} hits {sorted(hits)[:3]}", "none"))
    return cases


MADE_UP_STARTED = "2026-12-13T10:00:00.000000Z"
MADE_UP_ENDED = "2026-12-13T10:05:00.000000Z"


def made_up_counts(number, package, receipt=True, last=None, built=False, covered=None):
    last = last if last is not None else (RECEIPT_LINE if receipt else "telltale mutants could not be run.")
    return {"row": number, "package": package, "pullRequest": 1000 + number, "mergeCommit": "m", "firstParent": "p",
            "builtAgainst": built, "phase0Category": "A" if built else None, "replayedInPhase3Step7": False,
            "receipt": receipt, "reason": None if receipt else status_reason(1, last),
            "scriptStatus": 0 if receipt else 1, "endedAtLimit": False, "scriptLastLine": last,
            "scriptStarted": MADE_UP_STARTED, "ended": MADE_UP_ENDED,
            "failBefore": {"result": "noTestNotices", "reason": None, "testsNamed": 0, "withTheChange": 7,
                           "passedWithTheChange": 7},
            "withEachLineChanged": None, "seconds": {"script": 100.0, "mutants": 50.0, "failBefore": 40.0,
                                                     "receipt": 1.0},
            "over446Seconds": False, "receiptLines": 20 if receipt else None,
            "receiptOver50Lines": False if receipt else None,
            "secondFailBeforeRule": {"runsAgain": False, "why": "it names no test as failing without the change; "
                                                                "7 of 7 tests passed with the change"},
            "secondFailBefore": None, "mutationTool": MADE_UP_TOOL, "coveredAtStart": covered,
            "outputs": {name: "kept" for name, _ in OUTPUT_FILES[:3]} | {"fail-before-second.json": "not there"}}


def made_up_rows(count=24, without=(), covered=None):
    return [made_up_counts(number, PACKAGES[(number - 1) % 3]["repo"], receipt=number not in without, covered=covered)
            for number in range(1, count + 1)]


def sample_of(all_counts):
    return [{key: one[key] for key in ("row", *IDENTITY)} for one in all_counts]


def layout_with_kept(root, all_counts, sample=None, layout=None, receipt_text="# Receipt\n"):
    """A made-up step with sample.json and, for each of the counts given, rows/<NN>/row.json (NN from the counts'
    own number, unless the count says where with "folder"), with receipt.md beside it where it says there is a
    receipt."""
    layout = layout or made_up_layout(root)
    layout.sample.write_text(dump({"rows": sample if sample is not None else sample_of(all_counts)}))
    for one in all_counts:
        one = dict(one)
        folder = layout.kept_rows() / one.pop("folder", folder_name(one))
        folder.mkdir(parents=True)
        (folder / "row.json").write_text(dump(one))
        if one.get("receipt") is True:
            (folder / "receipt.md").write_text(receipt_text)
    return layout


def write_covered(layout, m=12):
    layout.covered.write_text(dump({"rowsCovered": m, "named": "2026-12-13"}))


def quietly(function, *arguments, **named):
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed):
        status = function(*arguments, **named)
    return status, printed.getvalue()


def stub_rule():
    return True, "3 of 3 files are what the rule gives with no network"


def covered_cases(root):
    """A1: covered.json, what `run` asks of it, and how it is read."""
    cases = []
    path = root / "covered.json"
    root.mkdir(parents=True, exist_ok=True)
    texts = {
        "not there": None,
        "not JSON": "{",
        "not an object": "[12]",
        "no rowsCovered": '{"named": "2026-12-13"}',
        "rowsCovered 11": '{"rowsCovered": 11, "named": "2026-12-13"}',
        "rowsCovered 25, more than the sample's rows": '{"rowsCovered": 25, "named": "2026-12-13"}',
        "rowsCovered that is true": '{"rowsCovered": true, "named": "2026-12-13"}',
        "rowsCovered 12.0": '{"rowsCovered": 12.0, "named": "2026-12-13"}',
        "no day named": '{"rowsCovered": 12}',
        "a day that is not one": '{"rowsCovered": 12, "named": "2026-13-40"}',
        "a field of its own": '{"rowsCovered": 12, "named": "2026-12-13", "note": "x"}',
        "a key given twice": '{"rowsCovered": 12, "rowsCovered": 24, "named": "2026-12-13"}',
    }
    for name, text in texts.items():
        path.unlink(missing_ok=True)
        if text is not None:
            path.write_text(text)
        try:
            read_covered(path, 24)
            cases.append((f"A1: covered.json is refused where it has {name}", False, "read", "refused"))
        except Refused as why:
            cases.append((f"A1: covered.json is refused where it has {name}", True, f"refused: {why}", "refused"))
    path.write_text('{"rowsCovered": 24, "named": "2026-12-13"}')
    cases.append(("A1: covered.json with m from 12 to the sample's rows and a day is read",
                  read_covered(path, 24)["rowsCovered"] == 24, str(read_covered(path, 24)), "rowsCovered 24"))
    # What run asks: there, well formed, tracked, and as committed.
    repo = made_up_repo(root / "repo")
    layout = Layout(step=repo / "step", work=root / "work", repos=root / "repos", root=repo)
    layout.step.mkdir(parents=True)
    layout.sample.write_text(dump({"rows": [{"row": n, **{key: "x" for key in IDENTITY}} for n in range(1, 25)]}))
    layout.pilot.write_text(dump({"rows": []}))
    commit_all(repo, "sample", "step/sample.json", "step/pilot.json")
    seen = {}
    seen["not there"] = covered_problem(layout)
    status_absent, printed_absent = quietly(run, layout, None, False, None)
    status_pilot, printed_pilot = quietly(run, layout, None, True, None)
    write_covered(layout, 24)
    seen["not committed"] = covered_problem(layout)
    git(repo, "add", "step/covered.json")
    seen["staged and not committed"] = covered_problem(layout)
    commit = commit_all(repo, "covered", "step/covered.json")
    seen["committed"] = covered_problem(layout)
    write_covered(layout, 12)
    seen["changed after the commit"] = covered_problem(layout)
    status_changed, printed_changed = quietly(run, layout, None, False, None)
    ok = (seen["not there"][0] and "not there" in seen["not there"][0] and seen["not committed"][0]
          and "not committed" in seen["not committed"][0] and seen["staged and not committed"][0]
          and seen["committed"] == (None, {"rowsCovered": 24, "commit": commit})
          and seen["changed after the commit"][0] and "not as committed" in seen["changed after the commit"][0])
    cases.append(("A1: run's gate: covered.json not there, not committed, staged only, or changed after its commit is "
                  "refused; committed, it gives m and the commit",
                  bool(ok), "; ".join(f"{name}: {one[0] or one[1]}" for name, one in seen.items()),
                  "refused, refused, refused, m 24 with the commit, refused"))
    cases.append(("A1: run refuses to start a row of the sample without covered.json, and says what is missing; the "
                  "pilot is not refused for it",
                  status_absent == 1 and "covered.json is not there" in printed_absent and status_changed == 1
                  and "not as committed" in printed_changed and "covered.json" not in printed_pilot,
                  f"sample: {printed_absent.strip()[:90]}; pilot: {printed_pilot.strip()[:60]}",
                  "the sample refused for covered.json; the pilot not for it"))
    return cases


def sheet_cases(root):
    rows = made_up_rows(6, without=(4,))
    text = render_sheet(rows)
    lines = text.splitlines()
    fields_only = all(re.fullmatch(r"\| \d+ \| [a-z]+/[a-z-]+ \| \[\d+\]\(https://github\.com/[a-z]+/[a-z-]+/pull/\d+\) "
                                   r"\| (\[rows/\d\d/receipt\.md\]\(rows/\d\d/receipt\.md\)|no receipt: .+) \|", line)
                      for line in lines[2:])
    wanted_reason = "no receipt: the script ended with status 1: telltale mutants could not be run."
    cases = [("the sheet: each row holds its number, package, pull request with its address, and receipt or reason, "
              "and nothing else", fields_only and len(lines) == 8 and wanted_reason in lines[5], lines[5],
              "row 4: no receipt with the rule's reason"),
             ("the sheet: Y6 passes on the sheet the harness writes", judge_sheet(text, rows, rows)[0] == "pass",
              judge_sheet(text, rows, rows)[1], "pass")]
    added = text.replace("| 2 | apple/swift-collections |", "| 2 | apple/swift-collections (a fix) |")
    cases.append(("the sheet: Y6 fails on a sheet with a word more", judge_sheet(added, rows, rows)[0] == "fail",
                  judge_sheet(added, rows, rows)[1], "fail"))
    titled = text + "\nA summary of what the receipts show.\n"
    cases.append(("the sheet: Y6 fails on a sheet with a line more", judge_sheet(titled, rows, rows)[0] == "fail",
                  judge_sheet(titled, rows, rows)[1], "fail"))
    tallies = json.loads(render_tallies([{**one, "builtAgainst": one["row"] == 1} for one in rows]))
    cases.append(("A5: the tallies, with and without the rows Phase 0's sample has, each count with its denominator",
                  tallies["all"]["rows"] == 6 and tallies["withoutBuiltAgainst"]["rows"] == 5
                  and tallies["all"]["noReceipt"]["n"] == 1 and tallies["all"]["noReceipt"]["of"] == 6
                  and tallies["withoutBuiltAgainst"]["receipt"] == {"n": 4, "of": 5}
                  and len(tallies["phase0BesideFailBefore"]) == 1,
                  f"{tallies['all']['rows']} and {tallies['withoutBuiltAgainst']['rows']} rows", "6 and 5"))
    # Addendum 2: more than 446 seconds is more than 446.
    over = {seconds: row_counts({"row": 1, **sample_of(rows)[0]}, {"receipt": False, "seconds": seconds},
                                root / "no-such-folder")["over446Seconds"] for seconds in (446.0, 446.05)}
    cases.append(("Addendum 2: a row of 446.05 seconds took more than 446, and one of 446 did not",
                  over == {446.0: False, 446.05: True}, str(over), "{446.0: False, 446.05: True}"))
    # The reason of a row without a receipt is the rule's, or there is no sheet.
    limit_row = {**made_up_counts(2, PACKAGES[1]["repo"], receipt=False, last="started"), "endedAtLimit": True,
                 "scriptStatus": None, "reason": REASON_LIMIT}
    status2 = {**made_up_counts(3, PACKAGES[2]["repo"], receipt=False, last="a line"), "scriptStatus": 2,
               "reason": status_reason(2, "a line")}
    status0 = {**made_up_counts(5, PACKAGES[1]["repo"], receipt=False, last=RECEIPT_LINE), "scriptStatus": 0,
               "reason": status_reason(0, RECEIPT_LINE)}
    good = [rows[0], limit_row, status2, rows[3], status0]
    layout = layout_with_kept(root / "reasons-good", good)
    status, printed = quietly(sheet, layout)
    written = layout.sheet.read_text() if layout.sheet.is_file() else ""
    cases.append(("A3: the limit's reason, and 'the script ended with status n' with its last line for status 1, 2 "
                  "and 0 without a receipt, are the rows' reasons on the sheet",
                  status == 0 and f"no receipt: {REASON_LIMIT} |" in written
                  and f"no receipt: {status_reason(1, 'telltale mutants could not be run.')} |" in written
                  and "no receipt: the script ended with status 2: a line |" in written
                  and f"no receipt: the script ended with status 0: {RECEIPT_LINE} |" in written,
                  f"status {status}: {printed.strip()[:100]}", "the sheet is written with the four reasons"))
    # B3: one validator of a row. Each of these is refused by sheet and by tally, and Y2 does not pass.
    base = rows[3]
    broken = {
        "a reason that is missing": ({**base, "reason": None}, True),
        "a reason that is not the rule's": ({**base, "reason": "telltale mutants could not be run."}, True),
        "no status where the limit did not end it": ({**base, "scriptStatus": None}, True),
        "another reason where the limit ended it": ({**base, "endedAtLimit": True, "scriptStatus": None}, True),
        "a receipt flag that is not true or false": ({**made_up_counts(4, base["package"]), "receipt": "yes"}, True),
        "a receipt and the limit too": ({**made_up_counts(4, base["package"]), "endedAtLimit": True}, True),
        "a receipt and a status that is not 0": ({**made_up_counts(4, base["package"]), "scriptStatus": 1}, True),
        "a receipt whose receipt.md is not there": (made_up_counts(4, base["package"]), "missing"),
        "a receipt whose receipt.md is empty": (made_up_counts(4, base["package"]), "empty"),
        "no receipt, and a receipt.md kept": (base, "kept"),
        "a second run the rule called for, not made": ({**made_up_counts(4, base["package"]),
                                                        "secondFailBeforeRule": {"runsAgain": True, "why": "x"}}, True),
    }
    for index, (name, (one, receipt_md)) in enumerate(broken.items()):
        layout = layout_with_kept(root / f"broken-{index}", [rows[0], rows[1], rows[2], one])
        write_covered(layout, 4)
        layout.sort.write_text(dump({"answers": []}))
        folder = layout.kept_rows() / "04"
        if receipt_md == "missing":
            (folder / "receipt.md").unlink()
        elif receipt_md == "empty":
            (folder / "receipt.md").write_text("\n")
        elif receipt_md == "kept":
            (folder / "receipt.md").write_text("# Half of a receipt\n")
        status_sheet, printed_sheet = quietly(sheet, layout)
        status_tally, printed_tally = quietly(tally, layout, judge=lambda: {})
        y2 = judge_expectations(layout, rule_again=stub_rule, patterns=PRIVATE, names=("Y2",))["Y2"]
        cases.append((f"B3: {name}: sheet and tally refuse, and Y2 does not pass",
                      status_sheet == 1 and not layout.sheet.exists() and "rows/04" in printed_sheet
                      and status_tally == 1 and not layout.decision.exists() and y2["verdict"] != "pass",
                      f"sheet {status_sheet}, tally {status_tally}, Y2 {y2['verdict']}: {printed_sheet.strip()[-110:]}",
                      "1, 1, not pass"))
    # The kept rows must be the sample's: two that both say they are row 1 (in 01 and 02).
    twice = [{**rows[0], "folder": "01"}, {**rows[0], "folder": "02"}, rows[2]]
    layout = layout_with_kept(root / "twice", twice, sample=sample_of(rows[:3]))
    status, printed = quietly(sheet, layout)
    cases.append(("the sheet is not written where two kept rows both say they are row 1",
                  status == 1 and not layout.sheet.exists() and "rows/02" in printed,
                  f"status {status}, sheet written: {layout.sheet.exists()}", "status 1, no sheet, 02 named"))
    stray = layout_with_kept(root / "stray", rows[:3] + [{**rows[3], "folder": "07"}], sample=sample_of(rows[:3]))
    status, printed = quietly(sheet, stray)
    cases.append(("the sheet is not written where a folder under rows/ is no row's of the sample",
                  status == 1 and not stray.sheet.exists() and "07" in printed, f"status {status}",
                  "status 1, no sheet, 07 named"))
    # B13: a refused sheet leaves neither the earlier sheet nor the earlier tallies.
    layout = layout_with_kept(root / "earlier", rows)
    first, _ = quietly(sheet, layout)
    written = layout.sheet.is_file() and layout.tallies.is_file()
    (layout.kept_rows() / "02" / "receipt.md").unlink()
    second, printed = quietly(sheet, layout)
    cases.append(("B13: a refused sheet leaves no sheet.md and no tallies.json, earlier ones included",
                  first == 0 and written and second == 1 and not layout.sheet.exists() and not layout.tallies.exists(),
                  f"first {first} (written {written}), then {second}, left: sheet {layout.sheet.exists()}, tallies "
                  f"{layout.tallies.exists()}", "0 and written, then 1 and neither"))
    # B10: what cannot be read of fail-before is unknown, with the rows it could be read for as the denominator.
    unread = {"failWithoutIt missing": {"result": "noTestNotices", "tests": {"withTheChange": 7,
                                                                             "passedWithTheChange": 7}},
              "a list holding null": {"result": "testsNotice", "tests": {"failWithoutIt": [None],
                                                                         "withTheChange": 7, "passedWithTheChange": 7}},
              "2 of 1 tests passed": {"result": "noTestNotices", "tests": {"failWithoutIt": [], "withTheChange": 1,
                                                                           "passedWithTheChange": 2}},
              "a verdict that is not text": {"result": 3, "tests": {"failWithoutIt": ["-[T t]"], "withTheChange": 7,
                                                                    "passedWithTheChange": 7}}}
    read = {name: fail_before_counts(data) for name, data in unread.items()}
    rules = {name: second_run_rule(data)["runsAgain"] for name, data in unread.items()}
    cases.append(("B10: a missing failWithoutIt, or a list holding null, names an unknown number of tests, not 0 or 1; "
                  "2 of 1 passed is unknown; a verdict that is not text is unknown",
                  read["failWithoutIt missing"]["testsNamed"] is None and read["a list holding null"]["testsNamed"] is None
                  and read["2 of 1 tests passed"]["withTheChange"] is None
                  and read["2 of 1 tests passed"]["passedWithTheChange"] is None
                  and read["a verdict that is not text"]["result"] is None
                  and read["a verdict that is not text"]["testsNamed"] == 1
                  and rules == {"failWithoutIt missing": None, "a list holding null": None, "2 of 1 tests passed": None,
                                "a verdict that is not text": True},
                  f"{read}; rule {rules}", "None, None, None and None, None; the rule unread for the first three"))
    mixed = [dict(one) for one in rows]
    mixed[0]["failBefore"] = {**read["a list holding null"]}
    mixed[1]["failBefore"] = {"result": "testsNotice", "reason": None, "testsNamed": 2, "withTheChange": 7,
                              "passedWithTheChange": 7}
    mixed[2]["failBefore"] = {"result": "notDeterminable", "reason": "the build failed", "testsNamed": 0,
                              "withTheChange": None, "passedWithTheChange": None}
    counted = json.loads(render_tallies(mixed))["all"]["failBefore"]
    cases.append(("B10: tallies.json counts the tests named over the rows they could be read for, and gives "
                  "fail-before's reasons beside its verdicts",
                  counted["testsNamed"] == {"sum": 2, "rows": 5, "of": 6}
                  and counted["rowsNamingATest"] == {"n": 1, "of": 5}
                  and counted["verdicts"]["notDeterminable"]["reasons"] == {"the build failed": {"n": 1, "of": 1}}
                  and counted["verdicts"]["testsNotice"]["rows"] == {"n": 2, "of": 6},
                  f"{counted['testsNamed']}, {counted['rowsNamingATest']}, {counted['verdicts'].get('notDeterminable')}",
                  "2 over 5 of 6 rows; 1 of 5 naming a test; the reason beside notDeterminable"))
    return cases


def tally_cases(root):
    rows = made_up_rows(24, without=(5, 9))

    def answers(words, wrong=None, notes=None, upto=24):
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
        return {"answers": out}

    cases = []

    def end_case(name, given, m, number, largest=None, check=None):
        try:
            decision = tally_counts(rows, given, m)
            ok = decision["end"]["number"] == number and (largest is None or decision["largest"] == largest)
            ok = ok and (check is None or check(decision))
            seen = (f"end {decision['end']['number']} ({decision['end']['says'][:40]}), m {decision['rowsCovered']}, "
                    f"largest {decision['largest']}, not sorted {decision['rowsNotSorted'][:4]}")
        except Refused as why:
            ok, seen = False, f"refused: {why}"
        cases.append((name, ok, seen, f"end {number}" + (f", largest {largest}" if largest else "")))

    end_case("tally: a covered row with a receipt and no answer is not refused: end 1's kind, the sort not complete, "
             "the rows missing named", answers(["act"], upto=11), 24, 1,
             check=lambda d: not d["sortComplete"] and d["rowsNotSorted"] == [n for n in range(12, 25) if n != 5 and n != 9]
             and "not complete" in d["end"]["says"] and d["counts"]["notSorted"] == {"n": 13, "of": 24}
             and d["counts"]["act"] == {"n": 9, "of": 24})
    end_case("tally: wrong yes for a quarter or more", answers(["nothing"], wrong={r: "yes" for r in (1, 2, 3, 4, 6, 7)}),
             24, 2)
    end_case("A6: act and lean half or more: end 3, whose sentence says how many receipts were looked at for what is "
             "wrong, and the yes, no and not looked of the rows sorted beside it",
             answers(["act", "lean", "nothing", "act", "lean", "act", "nothing", "lean", "act", "unreadable", "act"],
                     wrong={1: "not looked", 2: "not looked", 3: "not looked", 4: "yes"}), 24, 3,
             check=lambda d: "19 of the 22 receipts sorted were looked at for what is wrong in them" in d["end"]["says"]
             and d["wrongAmongSorted"] == {"yes": {"n": 1, "of": 22}, "no": {"n": 18, "of": 22},
                                           "not looked": {"n": 3, "of": 22}})
    end_case("tally: otherwise, the largest named", answers(["nothing", "nothing", "unreadable", "act"]), 24, 4,
             ["nothing"])

    def given(numbers, words):
        return {"answers": [{"row": r, "do": w, "wrong": "no", "note": "a line" if w == "act" else ""}
                            for r, w in zip(numbers, words)]}

    # Rows 1 to 12 covered, 5 and 9 without a receipt: nothing 3, unreadable 3, no receipt 2, act and lean 4.
    end_case("tally: a tie in the fourth, nothing and unreadable",
             given((1, 2, 3, 4, 6, 7, 8, 10, 11, 12), ("nothing", "nothing", "unreadable", "unreadable", "act", "lean",
                                                       "nothing", "unreadable", "act", "lean")), 12,
             4, ["nothing", "unreadable"])
    saved = list(rows)
    rows[:] = made_up_rows(24, without=(2, 5, 9))
    end_case("tally: a tie of three in the fourth",
             given((1, 3, 4, 6, 7, 8, 10, 11, 12), ("nothing", "unreadable", "act", "nothing", "unreadable", "lean",
                                                    "nothing", "unreadable", "act")), 12,
             4, ["nothing", "unreadable", "no receipt"])
    rows[:] = made_up_rows(24, without=range(13, 25))
    end_case("Addendum 2: receipts for rows 1 to 12, none for 13 to 24, m 24: every count is of 24",
             given(range(1, 13), ["nothing"] * 12), 24, 4, ["nothing", "no receipt"],
             check=lambda d: d["rowsCovered"] == 24 and d["counts"]["noReceipt"] == {"n": 12, "of": 24}
             and d["counts"]["nothing"] == {"n": 12, "of": 24} and d["sortComplete"])
    rows[:] = made_up_rows(24, without=range(1, 13))
    end_case("Addendum 2: no covered row has a receipt, no answer: What decides applies to the counts",
             {"answers": []}, 12, 4, ["no receipt"],
             check=lambda d: d["sortComplete"] and d["counts"]["noReceipt"] == {"n": 12, "of": 12})
    rows[:] = made_up_rows(10)
    end_case("tally: fewer than 12 rows covered, in a sample of 10", answers(["act"], upto=10), 10, 1,
             check=lambda d: d["sortComplete"] and "fewer than 12" in d["end"]["says"])
    # A5: the owner's answers over the rows covered, also without the rows Phase 0's sample has and by package.
    rows[:] = [{**one, "builtAgainst": one["row"] in (1, 2, 3)} for one in made_up_rows(24, without=(5, 9))]
    end_case("A5: decision.json counts the rows covered for all, without the rows Phase 0's sample has, and for each "
             "package, each with its denominator; What decides reads them all",
             answers(["nothing"]), 24, 4, ["nothing"],
             check=lambda d: d["counts"]["nothing"] == {"n": 22, "of": 24}
             and d["withoutBuiltAgainst"]["nothing"] == {"n": 19, "of": 21}
             and d["byPackage"][PACKAGES[1]["repo"]]["noReceipt"] == {"n": 1, "of": 8})
    rows[:] = saved
    good = answers(["nothing"])
    first = good["answers"][0]
    refusals = [
        ("a first answer that is not one of the four", {"answers": [{**first, "do": "maybe"}] + good["answers"][1:]}),
        ("a second answer that is not one of the three", {"answers": [{**first, "wrong": "perhaps"}]
                                                          + good["answers"][1:]}),
        ("an answer without its second part", {"answers": [{key: value for key, value in first.items()
                                                            if key != "wrong"}] + good["answers"][1:]}),
        ("act without a note", {"answers": [{**first, "do": "act", "note": " "}] + good["answers"][1:]}),
        ("yes without a note", {"answers": [{**first, "wrong": "yes", "note": ""}] + good["answers"][1:]}),
        ("an answer for a row without a receipt", {"answers": good["answers"] + [
            {"row": 5, "do": "nothing", "wrong": "no", "note": ""}]}),
        ("an answer for a row not in the sample", {"answers": good["answers"] + [
            {"row": 25, "do": "nothing", "wrong": "no", "note": ""}]}),
        ("two answers for one row", {"answers": good["answers"] + [first]}),
        ("a row that is true and not a number", {"answers": [{**first, "row": True}] + good["answers"][1:]}),
        ("A1: a sort.json that gives its own rowsCovered", {**good, "rowsCovered": 24}),
    ]
    for name, one in refusals:
        try:
            tally_counts(rows, one, 24)
            cases.append((f"tally refuses {name}", False, "counted", "refused"))
        except Refused as why:
            cases.append((f"tally refuses {name}", True, f"refused: {why}", "refused"))
    try:
        tally_counts(rows, answers(["nothing"]), 12)
        cases.append(("tally refuses an answer for a row beyond the rows covered", False, "counted", "refused"))
    except Refused as why:
        cases.append(("tally refuses an answer for a row beyond the rows covered", True, f"refused: {why}", "refused"))
    try:
        read_sort('{"answers": [{"row": 1, "do": "act", "do": "nothing", "wrong": "no", "note": "a line"}]}')
        cases.append(("tally refuses an answer that gives a key twice", False, "read", "refused"))
    except Refused as why:
        cases.append(("tally refuses an answer that gives a key twice", True, f"refused: {why}", "refused"))
    # A refused tally leaves no decision.json, and one that counts writes it; m comes from covered.json alone.
    every_pass = lambda: {name: {"verdict": "pass", "seen": "made up"} for name in DECIDING}  # noqa: E731
    layout = layout_with_kept(root / "tally", rows)
    layout.sort.write_text(dump(good))
    status_none, printed_none = quietly(tally, layout, judge=every_pass)
    write_covered(layout, 24)
    status_good, _ = quietly(tally, layout, judge=every_pass)
    written = layout.decision.is_file() and json.loads(layout.decision.read_text())["rowsCovered"] == 24
    layout.sort.write_text(dump({**good, "rowsCovered": 12}))
    status_own, printed_own = quietly(tally, layout, judge=every_pass)
    layout.sort.write_text(dump({"answers": [{**first, "row": True}] + good["answers"][1:]}))
    status_bad, printed = quietly(tally, layout, judge=every_pass)
    cases.append(("A1: tally reads m from covered.json, refuses without it, and refuses a sort.json that gives its own; "
                  "a refused tally leaves no decision.json, an earlier one included",
                  status_none == 1 and "covered.json is not there" in printed_none and status_good == 0 and written
                  and status_own == 1 and "covered.json alone" in printed_own and status_bad == 1
                  and not layout.decision.exists() and "Refused" in printed,
                  f"without covered.json {status_none}, then {status_good} (written {written}), with its own m "
                  f"{status_own}, then {status_bad}, decision.json left: {layout.decision.exists()}",
                  "1, 0 and written, 1, 1 and none"))
    # A2: tally judges the six itself; one that is not pass gives every count and recommends nothing.
    layout.sort.write_text(dump(answers(["act", "lean"])))
    status_all, _ = quietly(tally, layout, judge=every_pass)
    recommended = json.loads(layout.decision.read_text())["end"]["number"] if layout.decision.is_file() else None
    one_fails = lambda: {**every_pass(), "Y4": {"verdict": "unknown", "seen": "made up"},  # noqa: E731
                         "Y3": {"verdict": "fail", "seen": "made up"}}
    status_one, _ = quietly(tally, layout, judge=one_fails)
    decided = json.loads(layout.decision.read_text()) if layout.decision.is_file() else {}
    y3_only = lambda: {**every_pass(), "Y3": {"verdict": "fail", "seen": "made up"},  # noqa: E731
                       "Y7": {"verdict": "fail", "seen": "made up"}}
    status_y3, _ = quietly(tally, layout, judge=y3_only)
    y3_end = json.loads(layout.decision.read_text())["end"]["number"] if layout.decision.is_file() else None
    cases.append(("A2: where Y4 is unknown, decision.json gives every count, recommends nothing and names Y4; Y3 and Y7 "
                  "do not decide it",
                  status_all == 0 and recommended == 3 and status_one == 0 and decided.get("end", {}).get("number") is None
                  and "recommends nothing" in decided.get("end", {}).get("says", "")
                  and decided.get("expectationsNotPassed") == ["Y4"] and decided["counts"]["act"]["n"] == 11
                  and decided["expectations"]["Y4"]["verdict"] == "unknown" and status_y3 == 0 and y3_end == 3,
                  f"all pass: end {recommended}; Y4 unknown: end {decided.get('end')}, not passed "
                  f"{decided.get('expectationsNotPassed')}; Y3 and Y7 fail: end {y3_end}",
                  "end 3; end none, recommends nothing, Y4; end 3"))
    cases += decided_by_files_case(root / "by-files")
    return cases


def decided_by_files_case(root):
    """A2 with the real judgements: a made-up step in a git repository where the six pass, then without its sheet. A
    check.json that says pass is not read."""
    repo = made_up_repo(root)
    layout = Layout(step=repo / "step", work=repo.parent / "by-files-work", repos=repo.parent / "repos", root=repo)
    layout.step.mkdir(parents=True)
    rows = made_up_rows(12, without=(5,))
    layout.sample.write_text(dump({"rows": sample_of(rows)}))
    commit_all(repo, "sample")
    write_covered(layout, 12)
    covered_commit = commit_all(repo, "covered")
    rows = made_up_rows(12, without=(5,), covered={"rowsCovered": 12, "commit": covered_commit})
    layout_with_kept(root, rows, layout=layout)
    commit_all(repo, "rows")
    quietly(sheet, layout)
    layout.sort.write_text(dump({"answers": [{"row": one["row"], "do": "act", "wrong": "no", "note": "a line"}
                                             for one in rows if one["receipt"]]}))
    patterns = private_patterns(extra_hosts=("made-up-host-name",))
    status_pass, printed_pass = quietly(tally, layout, patterns=patterns, rule_again=stub_rule)
    passed = json.loads(layout.decision.read_text()) if layout.decision.is_file() else {}
    (layout.runs).mkdir(parents=True, exist_ok=True)
    (layout.runs / "check.json").write_text(dump({name: {"verdict": "pass", "seen": "an earlier check"}
                                                  for name in DECIDING}))
    layout.sheet.unlink()
    status_no, _ = quietly(tally, layout, patterns=patterns, rule_again=stub_rule)
    without = json.loads(layout.decision.read_text()) if layout.decision.is_file() else {}
    covered_y1 = passed.get("expectations", {}).get("Y1", {}).get("seen", "")
    return [("A2: tally judges the six from the files: all pass and it recommends; without sheet.md Y6 is unknown and "
             "it recommends nothing, a check.json that says pass notwithstanding",
             status_pass == 0 and passed.get("expectationsNotPassed") == [] and passed["end"]["number"] == 3
             and "covered.json (m = 12)" in covered_y1 and status_no == 0
             and without.get("expectationsNotPassed") == ["Y6"] and without["end"]["number"] is None,
             f"first: not passed {passed.get('expectationsNotPassed')}, end {passed.get('end', {}).get('number')} "
             f"({printed_pass.strip()[:60]}); without the sheet: not passed {without.get('expectationsNotPassed')}",
             "[] and end 3; then ['Y6'] and no end")]


def limit_cases(root):
    cases = []
    layout = made_up_layout(root / "limit")
    fixture = root / "limit" / "fixture"
    fixture.mkdir()
    checks, telltale = stand_ins(root / "limit" / "bin")
    records = []

    def record_tool():
        records.append(time.monotonic())
        return MADE_UP_TOOL

    settings = test_settings(layout, fixture, checks, telltale, limit=4, record_tool=record_tool)
    row = made_up_row(1, behaviour="hang")
    names = ("own-group.pid", "own-session.pid", "left-tree.pid", "child.pid")
    try:
        result, _ = run_row(row, layout.set_folder() / "01", settings, layout.work / "scratch", [],
                            starts=layout.set_folder() / "starts.json")
        pids = pids_in(fixture, names)
        left = [pid for pid in pids if not gone(pid)]
    finally:
        end_quietly(pids_in(fixture, names))
    cases.append(("B4: the limit: a script that does not end, with a child, a process in a group of its own, one in a "
                  "session of its own, and one that left its tree and session after it was seen below it, is ended "
                  "with all four, and the record says so",
                  len(pids) == 4 and not left and result["endedAtLimit"] and (result.get("processesEnded") or 0) >= 4,
                  f"{len(pids)} processes noted, {len(left)} left, ended at the limit: {result['endedAtLimit']}, "
                  f"ended {result.get('processesEnded')}", "4 noted, 0 left"))
    counts = row_counts(row, result, layout.set_folder() / "01")
    cases.append(("the limit: the row reads no receipt with the limit's reason",
                  counts["receipt"] is False and counts["reason"] == REASON_LIMIT
                  and render_sheet([counts]).splitlines()[2].endswith(f"no receipt: {REASON_LIMIT} |"),
                  str(counts["reason"]), REASON_LIMIT))
    # Status 1, a receipt.md that is empty, the second run of fail-before, and the rule read or not.
    rows = [
        made_up_row(2, behaviour="status1"),
        made_up_row(3, failBeforeMadeUp=made_up_fail_before(["-[T.T testA]"])),
        made_up_row(4, failBeforeMadeUp=made_up_fail_before(["-[T.T testA]"]), failBeforeSecond=made_up_fail_before()),
        made_up_row(5),
        made_up_row(6, failBeforeMadeUp=made_up_fail_before(counted=7, passed=6)),
        made_up_row(7, failBeforeMadeUp={"result": "noTestNotices", "tests": {"failWithoutIt": []}}),
        made_up_row(8, failBeforeMadeUp={"result": "noTestNotices",
                                         "tests": {"failWithoutIt": "-[T.T testA]", "withTheChange": "7",
                                                   "passedWithTheChange": True}}),
        made_up_row(9, failBeforeMadeUp=["not", "an", "object"]),
        made_up_row(10, behaviour="empty-receipt"),
        made_up_row(11, failBeforeMadeUp={"result": "noTestNotices",
                                          "tests": {"failWithoutIt": [], "withTheChange": 1, "passedWithTheChange": 2}}),
    ]
    settings.limit = 30
    before = len(records)
    results = {one["row"]: run_row(one, layout.set_folder() / folder_name(one), settings, layout.work / "scratch",
                                   [], starts=layout.set_folder() / "starts.json")[0] for one in rows}
    cases.append(("A3: a script that ends with 1: no receipt, and the reason is 'the script ended with status 1' with "
                  "its last line",
                  results[2]["receipt"] is False and results[2]["reason"] == status_reason(
                      1, "telltale mutants could not be run. Its log is mutants.log, in the logs the run keeps when it "
                         "fails."), str(results[2]["reason"]), "the script ended with status 1: its last line"))
    cases.append(("A3: a script that ends with 0 and leaves an empty receipt.md has no receipt, with the second reason",
                  results[10]["receipt"] is False and results[10]["reason"] == status_reason(0, RECEIPT_LINE),
                  str(results[10]["reason"]), status_reason(0, RECEIPT_LINE)))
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
    cases.append(("B8: run takes the record of the mutation tool for every row, just before its script starts, and "
                  "keep's row.json has it with the script's start",
                  len(records) - before == len(rows) and results[5].get("mutationTool") == MADE_UP_TOOL
                  and parse_time(results[5].get("scriptStarted")) is not None
                  and counts[5].get("mutationTool") == MADE_UP_TOOL
                  and counts[5].get("scriptStarted") == results[5]["scriptStarted"],
                  f"{len(records) - before} records for {len(rows)} rows", f"{len(rows)} records"))
    unread = [7, 8, 9, 11]
    cases.append(("Addendum 1 and B10: the counts missing, fields of another type, an output that is no object, or 2 "
                  "of 1 passed: no crash, no second run, the record says the rule could not be read, and the tests "
                  "named are unknown",
                  all(results[n]["second"] is None and results[n]["secondRule"]["runsAgain"] is None
                      and record(n).get("runsAgain") is None
                      and "the rule could not be read" in record(n).get("why", "") for n in unread)
                  and "tests.withTheChange is missing" in record(7)["why"]
                  and "tests.failWithoutIt is not a list" in record(8)["why"]
                  and "tests.passedWithTheChange is not a whole number" in record(8)["why"]
                  and "more than tests.withTheChange" in record(11)["why"]
                  and counts[8]["failBefore"]["testsNamed"] is None and counts[9]["failBefore"] is None,
                  "; ".join(f"row {n}: {record(n)}" for n in unread),
                  "runsAgain None and 'the rule could not be read' for rows 7, 8, 9 and 11"))
    cases += started_fails_case(root / "started")
    cases += left_running_case(root / "left")
    cases += stranger_case(root / "stranger")
    cases += unseen_case(root / "unseen")
    cases += clone_fails_case(root / "clone")
    cases += debris_case(root / "debris")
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
        time.sleep(0.5)
        raise OSError("the session's file could not be written")

    raised = False
    try:
        run_limited(["bash", "-c", script], base, 30, base / "out.txt", base / "err.txt", started, marks=(base,),
                    interval=FAST)
    except OSError:
        raised = True
    child = pids_in(base, ("child.pid",))
    script_gone = bool(noted) and gone(noted[0])
    child_gone = bool(child) and gone(child[0])
    end_quietly(child + noted)
    return [("the limit: where noting the script's session fails, the script and its child are ended before the error "
             "goes up", raised and child_gone and script_gone,
             f"the error went up: {raised}, the child gone: {child_gone}, the script gone: {script_gone}",
             "the error goes up, nothing left")]


def left_running_case(base):
    """A process that cannot be ended (a stand-in for kill refuses it): the row has no outcome, its start is recorded
    with the cause, the run stops with a line that says so, and the next row is not started. B11: the process is
    recorded, and a later run refuses while it is there; once it is gone the row runs again from nothing."""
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

    settings = test_settings(layout, fixture, checks, telltale, limit=3, kill=kill, end_wait=3)
    rows = [made_up_row(10, behaviour="hang"), made_up_row(11)]
    names = ("own-group.pid", "own-session.pid", "left-tree.pid", "child.pid")
    try:
        status, text = quietly(run_rows, rows, layout.set_folder(), settings, layout)
        recorded = read_json(layout.work / "left.json") or []
        settings_again = test_settings(layout, fixture, checks, telltale, limit=3)
        status_while, text_while = quietly(run_rows, rows, layout.set_folder(), settings_again, layout)
        end_quietly(protected)
        protected_gone = bool(protected) and gone(protected[0])
        status_after, _ = quietly(run_rows, rows, layout.set_folder(), settings_again, layout)
    finally:
        end_quietly(protected + pids_in(fixture, names))
    invocations = (fixture / "invocations").read_text().split("\n") if (fixture / "invocations").is_file() else []
    started_rows = [line.split()[0] for line in invocations if line.strip()]
    starts = read_json(layout.set_folder() / "starts.json") or []
    first_start = starts[0] if starts else {}
    ok = (status == 1 and "Stopped at row 10" in text and CAUSE_LEFT in text and started_rows[:1] == ["10"]
          and first_start.get("outcome") is None and first_start.get("cause") == CAUSE_LEFT
          and [one.get("pid") for one in recorded] == protected)
    cases = [("the limit: a process that cannot be ended gives the row no outcome, the start is recorded with its "
              "cause, the run stops with a line that says so, and the next row is not started", bool(ok),
              f"status {status}, printed {text.strip()[-120:]!r}, rows started {started_rows}, first start "
              f"{first_start.get('cause')}", "status 1, row 10 stopped, row 11 not started")]
    cases.append(("B11: a later run refuses while a process recorded in left.json is there, and once it is gone the "
                  "row is run again from nothing",
                  status_while == 1 and "left.json are still there" in text_while and protected_gone
                  and status_after == 0 and started_rows == ["10", "10", "11"]
                  and (layout.set_folder() / "11" / "result.json").is_file(),
                  f"while there: {status_while} {text_while.strip()[-80:]!r}; after: {status_after}, rows started "
                  f"{started_rows}", "1 while there, then 0 with rows 10 and 11"))
    own = {"pid": os.getpid(), "start": "Thu Jan  1 00:00:00 1970", "of": "made up", "kind": "the script's"}
    write_durably(layout.work / "left.json", dump([own]))
    problem = leftover_problem(layout.set_folder() / "12", layout.work / "scratch", settings_again)
    cases.append(("B11: a pid recorded with another start is another process, and does not stop a run",
                  problem is None, str(problem), "None"))
    earlier = layout.set_folder() / "13"
    earlier.mkdir(parents=True)
    (earlier / "result.json").write_text(dump({"row": 13, "package": PACKAGES[0]["repo"], "receipt": True,
                                               "status": 0, "reason": None}))
    write_durably(layout.work / "left.json", dump([]))
    status_old, text_old = quietly(run_rows, [made_up_row(13)], layout.set_folder(), settings_again, layout)
    cases.append(("a result.json of an earlier harness, with no start of its script, is not taken for an outcome: the "
                  "run stops and says so", status_old == 1 and "earlier harness" in text_old,
                  f"status {status_old}: {text_old.strip()[-90:]!r}", "status 1, an earlier harness named"))
    return cases


def stranger_case(base):
    """B4: a reader of the row's log (tail -F), started beside the script and never its, is not ended: it is recorded,
    the run stops with a line that says so, the row's outcome stands, and the next row is not started while it is
    there."""
    layout = made_up_layout(base)
    fixture = base / "fixture"
    fixture.mkdir()
    checks, telltale = stand_ins(base / "bin")
    readers = []

    def on_start(folder, pid):
        if not readers:
            readers.append(subprocess.Popen(["tail", "-F", str(folder / "script.out")], stdout=subprocess.DEVNULL,
                                            stderr=subprocess.DEVNULL))

    settings = test_settings(layout, fixture, checks, telltale, on_start=on_start)
    rows = [made_up_row(20), made_up_row(21)]
    try:
        status, text = quietly(run_rows, rows, layout.set_folder(), settings, layout)
        alive = bool(readers) and readers[0].poll() is None
        recorded = read_json(layout.work / "left.json") or []
        settings.on_start = None
        status_while, text_while = quietly(run_rows, rows, layout.set_folder(), settings, layout)
    finally:
        for reader in readers:
            reader.kill()
            reader.wait(timeout=10)
    status_after, _ = quietly(run_rows, rows, layout.set_folder(), settings, layout)
    invocations = [line.split()[0] for line in (fixture / "invocations").read_text().split("\n") if line.strip()]
    ok = (status == 1 and STRANGER in text and alive and (layout.set_folder() / "20" / "result.json").is_file()
          and [one.get("kind") for one in recorded] == ["not the script's"]
          and recorded[0].get("pid") == readers[0].pid and status_while == 1 and status_after == 0
          and invocations == ["20", "21"])
    return [("B4: a reader that names the row's folder and was never the script's is not ended; it is recorded, the "
             "run stops with a line that says so, the outcome stands, and the next row waits until it is gone",
             bool(ok), f"status {status}, the reader alive: {alive}, recorded {[one.get('kind') for one in recorded]}, "
                       f"then {status_while} and {status_after}, rows started {invocations}",
             "1, alive, recorded, 1, then 0; rows 20 and 21 each once")]


def unseen_case(base):
    """B5: the process table cannot be read once the script runs: the script's group is ended by signal, the wait has
    a limit, and the row has no outcome with the cause "could not be seen", which stops the run. ps that fails or
    gives nothing is not read as no process."""
    layout = made_up_layout(base)
    fixture = base / "fixture"
    fixture.mkdir()
    checks, telltale = stand_ins(base / "bin")
    calls = []

    def flaky():
        calls.append(1)
        if len(calls) == 1:
            return process_table()
        raise TableUnreadable("made up")

    settings = test_settings(layout, fixture, checks, telltale, read_table=flaky)
    rows = [made_up_row(1, behaviour="quick-child"), made_up_row(2)]
    try:
        began = time.monotonic()
        status, text = quietly(run_rows, rows, layout.set_folder(), settings, layout)
        took = time.monotonic() - began
        child = pids_in(fixture, ("child.pid", "own-group.pid"))
        child_gone = len(child) == 2 and all(gone(pid) for pid in child)
    finally:
        end_quietly(pids_in(fixture, ("child.pid", "own-group.pid")))
    starts = read_json(layout.set_folder() / "starts.json") or []
    cases = [("B5: where the table cannot be read, the script's group and session are ended by signal (a child in the "
              "group, and one in a group of its own), the row has no outcome with 'could not be seen' as its cause, "
              "and the run stops",
              status == 1 and CAUSE_UNSEEN in text and child_gone and took < 60
              and not (layout.set_folder() / "01" / "result.json").exists()
              and [one.get("cause") for one in starts] == [CAUSE_UNSEEN],
              f"status {status}, the child gone: {child_gone}, {round(took, 1)} s, causes "
              f"{[one.get('cause') for one in starts]}", "1, gone, no result, could not be seen")]
    looks = {}
    for name, command in (("ps that fails", ("false",)), ("ps that gives nothing", ("true",))):
        try:
            process_table(command)
            looks[name] = "read as a table"
        except TableUnreadable:
            looks[name] = "unreadable"
    cases.append(("B5: ps that ends with another status than 0, or gives nothing, is not read as no process",
                  looks == {"ps that fails": "unreadable", "ps that gives nothing": "unreadable"}, str(looks),
                  "unreadable, unreadable"))
    # The wait has a limit: a script that a stand-in for kill never ends is given back as left, in time.
    process = subprocess.Popen(["sleep", "1000"], start_new_session=True, stdout=subprocess.DEVNULL)
    tracker = Tracker(interval=FAST)
    tracker.start(process.pid)
    began = time.monotonic()
    try:
        ended = end_all(process, tracker, wait=2, kill=lambda pid, signum: None)
        took = time.monotonic() - began
    finally:
        process.kill()
        process.wait(timeout=10)
    cases.append(("B5: the end of a script that cannot be ended waits with a limit and gives it back as left",
                  ended["left"] == [process.pid] and ended["seen"] and took < 15,
                  f"left {ended['left'] == [process.pid]}, {round(took, 1)} s", "left, in less than 15 s"))
    alive = subprocess.Popen(["sleep", "1000"], stdout=subprocess.DEVNULL)
    try:
        still = gone(alive.pid, within=1)
    finally:
        alive.kill()
        alive.wait(timeout=10)
    cases.append(("B5: the self-test's own look takes only 'no such process' or a zombie for gone",
                  still is False and gone(alive.pid), f"a live process gone: {still}", "False, then True"))
    return cases


def clone_fails_case(base):
    """A3: the clone cannot be made: the row has no outcome, nothing that looks like a result is written, the start is
    recorded with its cause in plain words and no path, and the row is run again from nothing next time. keep copies
    the record to runs/starts.json, and the sheet's tallies.json counts it."""
    layout = made_up_layout(base)
    fixture = base / "fixture"
    fixture.mkdir()
    checks, telltale = stand_ins(base / "bin")
    working = stand_in_clone(fixture)

    def failing(row, project):
        raise CloneFailed("git clone ended with 128: fatal: could not read /made/up/folder/x")

    rows = [{**made_up_row(1), "pullRequest": 1001}, {**made_up_row(2), "pullRequest": 1002}]
    layout.sample.write_text(dump({"rows": rows}))
    settings = test_settings(layout, fixture, checks, telltale, make_clone=failing)
    errors = io.StringIO()
    with contextlib.redirect_stderr(errors):
        status, text = quietly(run_rows, layout.rows(), layout.set_folder(), settings, layout)
    starts = read_json(layout.set_folder() / "starts.json") or []
    no_result = not (layout.set_folder() / "01" / "result.json").exists()
    settings.make_clone = working
    again, _ = quietly(run_rows, layout.rows(), layout.set_folder(), settings, layout)
    starts_after = read_json(layout.set_folder() / "starts.json") or []
    kept, _ = quietly(keep, layout, patterns=PRIVATE)
    made, printed = quietly(sheet, layout)
    tallied = (read_json(layout.tallies) or {}).get("starts") or {}
    text_of_starts = (layout.set_folder() / "starts.json").read_text()
    return [("A3: a clone that cannot be made gives the row no outcome and no result; the start is recorded with its "
             "cause and no path; the run stops", status == 1 and CAUSE_CLONE in text and no_result
             and [(one.get("row"), one.get("outcome"), one.get("cause")) for one in starts] == [(1, None, CAUSE_CLONE)]
             and not private_hits_in_text(text_of_starts, "starts.json", PRIVATE, as_json=True),
             f"status {status}, no result {no_result}, starts {[(one.get('row'), one.get('cause')) for one in starts]}",
             "1, no result, one start of row 1 with the clone's cause"),
            ("A3: the row is then run from nothing; keep copies the starts to runs/starts.json, and tallies.json counts "
             "the starts that gave no outcome", again == 0 and len(starts_after) == 3 and kept == 0
             and (layout.runs / "starts.json").is_file() and made == 0
             and tallied.get("withoutAnOutcome") == {"n": 1, "of": 3}
             and tallied.get("causes") == {CAUSE_CLONE: {"n": 1, "of": 1}},
             f"run {again}, {len(starts_after)} starts, keep {kept}, sheet {made}: {tallied}",
             "0, 3 starts, kept, 1 of 3 without an outcome")]


def debris_case(base):
    """B9: a script ended at the limit after it wrote a cut fail-before.json and half a receipt.md: keep keeps no file
    of the receipt folder and not the output that does not parse, row.json says it was unreadable, and Y2 passes on
    what is kept; a kept receipt.md for that row would make Y2 fail."""
    layout = made_up_layout(base)
    fixture = base / "fixture"
    fixture.mkdir()
    checks, telltale = stand_ins(base / "bin")
    rows = [made_up_row(1, behaviour="debris")]
    layout.sample.write_text(dump({"rows": [{key: rows[0][key] for key in ("row", *IDENTITY)}]}))
    settings = test_settings(layout, fixture, checks, telltale, limit=3)
    status, _ = quietly(run_rows, rows, layout.set_folder(), settings, layout)
    result = read_json(layout.set_folder() / "01" / "result.json") or {}
    kept, printed = quietly(keep, layout, patterns=PRIVATE)
    folder = layout.kept_rows() / "01"
    counts = read_json(folder / "row.json") or {}
    files = sorted(path.name for path in folder.iterdir()) if folder.is_dir() else []
    y2 = judge_expectations(layout, rule_again=stub_rule, patterns=PRIVATE, names=("Y2",))["Y2"]
    (folder / "receipt.md").write_text("# Half of\n")
    y2_after = judge_expectations(layout, rule_again=stub_rule, patterns=PRIVATE, names=("Y2",))["Y2"]
    return [("B9: a row ended at the limit with a cut fail-before.json and half a receipt.md: no receipt file and no "
             "unreadable output is kept, row.json says it was unreadable, and Y2 passes; a receipt.md put beside it "
             "makes Y2 fail",
             status == 0 and result.get("reason") == REASON_LIMIT and kept == 0 and "receipt.md" not in files
             and "fail-before.json" not in files and (counts.get("outputs") or {}).get("fail-before.json") == "unreadable"
             and y2["verdict"] == "pass" and y2_after["verdict"] == "fail",
             f"run {status}, keep {kept} {printed.strip()[-80:]!r}, files {files}, outputs {counts.get('outputs')}, Y2 "
             f"{y2['verdict']} then {y2_after['verdict']}", "kept without them, unreadable, pass then fail")]


def resume_cases(root, script):
    cases = []
    layout = made_up_layout(root / "resume")
    fixture = root / "resume" / "fixture"
    fixture.mkdir()
    checks, telltale = stand_ins(root / "resume" / "bin")
    rows = [made_up_row(number, behaviour="hang-once" if number == 2 else "ok") for number in (1, 2, 3)]
    rows.append(made_up_row(4, failBeforeMadeUp=made_up_fail_before(["-[T.T testA]"]), secondHangOnce=True))
    description = root / "resume" / "fixture.json"
    description.write_text(dump({"step": str(layout.step), "work": str(layout.work), "root": str(root),
                                 "telltale": str(telltale), "checks": str(checks), "limit": 60,
                                 "fixture": str(fixture), "rows": rows}))
    code = ("import importlib.util, sys\nsys.dont_write_bytecode = True\n"
            "spec = importlib.util.spec_from_file_location('replay', sys.argv[1])\n"
            "module = importlib.util.module_from_spec(spec)\nspec.loader.exec_module(module)\n"
            "sys.exit(module.fixture_run(sys.argv[2]))\n")

    def start_and_stop(mark):
        harness = subprocess.Popen([sys.executable, "-c", code, str(script), str(description)],
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            deadline = time.monotonic() + 60
            while not (fixture / mark).exists() and time.monotonic() < deadline and harness.poll() is None:
                time.sleep(0.1)
            time.sleep(0.5)
            harness.send_signal(signal.SIGINT)
            return harness.wait(timeout=90)
        finally:
            if harness.poll() is None:
                harness.kill()
                harness.wait(timeout=10)

    status = start_and_stop("started")
    child = pids_in(fixture, ("child.pid",))
    child_gone = bool(child) and gone(child[0])
    end_quietly(child)
    first = (layout.set_folder() / "02" / "out" / "first-attempt.txt").is_file()
    starts = read_json(layout.set_folder() / "starts.json") or []
    cases.append(("a run stopped in row 2: its processes are ended, row 2 has no outcome, and its start is recorded "
                  "as stopped from outside",
                  child_gone and first and not (layout.set_folder() / "02" / "result.json").exists()
                  and (layout.set_folder() / "01" / "result.json").is_file() and status == 130
                  and [(one.get("row"), one.get("cause")) for one in starts][-1:] == [(2, CAUSE_STOPPED)],
                  f"status {status}, the child gone: {child_gone}, row 2's result: "
                  f"{(layout.set_folder() / '02' / 'result.json').exists()}, last start "
                  f"{[(one.get('row'), one.get('cause')) for one in starts][-1:]}", "ended, no result for row 2"))
    (fixture / "release").write_text("")
    status_second = start_and_stop("second-started")
    stopped = read_json(layout.set_folder() / "04" / "result.json") or {}
    starts = read_json(layout.set_folder() / "starts.json") or []
    cases.append(("A4: a run stopped during the second fail-before leaves row 4's outcome and files as the first run "
                  "made them, with the second run still to be made",
                  status_second == 130 and stopped.get("receipt") is True and second_pending(stopped)
                  and (layout.set_folder() / "04" / "out" / "receipt" / "receipt.md").is_file()
                  and [(one.get("row"), one.get("part"), one.get("outcome") or one.get("cause"))
                       for one in starts][-2:] == [(4, "the checks", "a receipt"),
                                                   (4, "fail-before a second time", CAUSE_STOPPED)],
                  f"status {status_second}, receipt {stopped.get('receipt')}, second {stopped.get('second')}, last two "
                  f"starts {[(one.get('part'), one.get('outcome') or one.get('cause')) for one in starts][-2:]}",
                  "130, the receipt, the second to be made"))
    (fixture / "release-second").write_text("")
    again = subprocess.run([sys.executable, "-c", code, str(script), str(description)], capture_output=True, text=True,
                           timeout=120)
    invocations = [line for line in (fixture / "invocations").read_text().split("\n") if line.strip()]
    runs = [line.split()[0] for line in invocations if not line.startswith("second")]
    seconds = [line for line in invocations if line.startswith("second")]
    done = read_json(layout.set_folder() / "04" / "result.json") or {}
    cases.append(("started again: row 1 is not run again, row 2 is started from nothing, row 3 is run once",
                  again.returncode == 0 and runs[:4] == ["1", "2", "2", "3"]
                  and not (layout.set_folder() / "02" / "out" / "first-attempt.txt").exists()
                  and all((layout.set_folder() / name / "result.json").is_file() for name in ("01", "02", "03")),
                  f"the stand-in was started for rows {runs}", "1, 2, 2, 3, and row 2's first files gone"))
    cases.append(("A4: started again after a stop in the second run, only the second run is made again, and the "
                  "outcome stands",
                  again.returncode == 0 and runs.count("4") == 1 and seconds == ["second 4", "second 4"]
                  and (done.get("second") or {}).get("state") == "made" and done["second"].get("sameBytes") is True
                  and done.get("receipt") is True and done.get("scriptStarted") == stopped.get("scriptStarted"),
                  f"checks for row 4: {runs.count('4')}, second runs {seconds}, second {done.get('second', {}).get('state')}",
                  "the checks once, the second twice, made"))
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
                   "secondRule": {"runsAgain": False, "why": "made up"}, "second": None, "mutationTool": MADE_UP_TOOL,
                   "scriptStarted": MADE_UP_STARTED, "ended": MADE_UP_ENDED}
    clones = {"when": MADE_UP_ENDED, "clones": {name: {"head": "c" * 40, "status": ""} for name in CLONES}}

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
    # B6: a kept row is not changed; keep holds the lock; a record of the clones that is gone does not stand.
    kept_before = (layout.kept_rows() / "01" / "mutants.json").read_bytes()
    again, _ = quietly(keep, layout, patterns=patterns)
    (folder / "out" / "mutants.json").write_text(dump({"schema": "another"}))
    changed, printed = quietly(keep, layout, patterns=patterns)
    unchanged = (layout.kept_rows() / "01" / "mutants.json").read_bytes() == kept_before
    cases.append(("B6: keep again with nothing changed is fine; after a file under .work/ changed, keep refuses, names "
                  "the row and the file, and the kept row is as it was",
                  again == 0 and changed == 1 and "row 1" in printed and "mutants.json" in printed and unchanged,
                  f"again {again}, after the change {changed}: {printed.strip()[-90:]!r}, unchanged {unchanged}",
                  "0, then 1 naming row 1 and mutants.json, unchanged"))
    (folder / "out" / "mutants.json").write_text(dump({"schema": "x"}))
    held = take_lock(layout)
    try:
        locked, printed_locked = quietly(keep, layout, patterns=patterns)
    finally:
        if held is not None:
            held.close()
    cases.append(("B6: keep refuses while a run holds the lock", held is not None and locked == 1
                  and "lock" in printed_locked, f"status {locked}", "refused"))
    (layout.work / "clones-before.json").unlink()
    gone_records, _ = quietly(keep, layout, patterns=patterns)
    cases.append(("B6: a runs/clones.json does not stand when the records under .work/ are gone",
                  gone_records == 0 and not (layout.runs / "clones.json").exists(),
                  f"status {gone_records}, clones.json there: {(layout.runs / 'clones.json').exists()}", "removed"))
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
    last_with_path = "cannot open /Users/somebody/x"
    bad = [
        ("a path of this machine in receipt.md", {"out/receipt/receipt.md": "# Receipt\n\nSee /Users/somebody/x\n"},
         None, None, "receipt.md", "line 3"),
        ("a path in capitals in mutants.json", {"out/mutants.json": dump({"log": "/VOLUMES/Disk/x"})},
         None, None, "mutants.json", "$.log"),
        ("a path under the tmp folder in mutants.json", {"out/mutants.json": dump(
            {"log": "/tmp/fixture-work/project/.build/x"})}, None, None, "mutants.json", "$.log"),
        ("an address of e-mail only as JSON decodes it", {"out/fail-before.json": '{"reason": "somebody\\u0040Example'
                                                                                 '.INVALID"}\n'},
         None, None, "fail-before.json", "$.reason"),
        ("a path with JSON's escaped slash", {"out/receipt/receipt.json": '{"text": "\\/private\\/var\\/x"}\n'},
         None, None, "receipt.json", "with JSON's escapes read"),
        ("the host's name in receipt.sarif", {"out/receipt/receipt.sarif": dump({"runs": [{"host": host.upper()}]})},
         None, None, "receipt.sarif", "$.runs[0].host"),
        ("a path in a key", {"out/fail-before-times.json": dump({"/opt/x": 1})},
         None, None, "fail-before-times.json", "(a key)"),
        ("an address beside a manifest's name", {"out/fail-before.json": dump(
            {"filesKept": [{"path": "Package@swift-5.7.swift"}, {"path": address}]})},
         None, None, "fail-before.json", "$.filesKept[1].path"),
        ("an address in a clone's git status, in runs/clones.json", {}, None,
         {"when": MADE_UP_ENDED, "clones": {**clones["clones"], CLONES[0]: {"head": "c" * 40,
                                                                             "status": f"?? notes-from-{address}.txt\n"}}},
         "runs/clones.json", "status"),
        ("the host's name in another case, joined by hyphens", {"out/receipt/receipt.md": "# FIXTURE-HOST-build.log\n"},
         None, None, "receipt.md", "line 1"),
        ("an address whose local part is quoted", {"out/mutants.json": dump({"log": '"qa"@example.invalid'})},
         None, None, "mutants.json", "$.log"),
        ("a manifest's name with a domain joined to it", {"out/mutants.json": dump(
            {"log": "Package@swift-5.7.swift.example.org"})}, None, None, "mutants.json", "$.log"),
        ("a path behind a key given twice and escapes", {"out/fail-before.json":
                                                         '{"detail":"\\u002fUsERs\\u002ffixture","detail":"ok"}\n'},
         None, None, "fail-before.json", "$.detail"),
        ("the script's last line holding a path, in the reason of a row without a receipt", {}, {
            **good_result, "receipt": False, "status": 1, "reason": status_reason(1, last_with_path),
            "lines": [[3.0, last_with_path]]}, None, "row.json", "$.scriptLastLine"),
    ]
    for name, change, result, clones_before, file_name, field in bad:
        write(change, result, clones_before)
        status, text = quietly(keep, layout, patterns=patterns)
        named = any(file_name in line and field in line for line in text.splitlines())
        said = "script's last line" in text if "last line" in name else True
        cases.append((f"keep refuses {name}, naming the file and the field, and writes nothing",
                      status == 1 and named and said and nothing_written()
                      and host not in text.lower() and other_host not in text.lower(),
                      f"status {status}, named: {named}, written: {not nothing_written()}",
                      "status 1, named, nothing written"))
        clear()
    # B2: only the files the tool writes in the receipt folder are kept; any other is refused and named.
    write({"out/receipt/notes.txt": "a note\n"})
    status, text = quietly(keep, layout, patterns=patterns)
    cases.append(("B2: keep refuses a file in the receipt folder that the tool does not write, and names it",
                  status == 1 and "out/receipt/notes.txt" in text and nothing_written(), f"status {status}: "
                  f"{text.strip()[-100:]!r}", "status 1, notes.txt named"))
    clear()
    # A3 and B9: a row without a receipt keeps none of the receipt folder's files, nor an output that does not parse.
    write({"out/receipt/receipt.md": "# Half of", "out/fail-before.json": '{"result": "testsNot'},
          {**good_result, "receipt": False, "status": None, "endedAtLimit": True, "reason": REASON_LIMIT,
           "lines": [[3.0, "started"]]})
    status, text = quietly(keep, layout, patterns=patterns)
    files = sorted(path.name for path in (layout.kept_rows() / "01").iterdir()) if status == 0 else []
    counts = read_json(layout.kept_rows() / "01" / "row.json") or {}
    cases.append(("A3 and B9: a row without a receipt keeps no file of the receipt folder and no output that does not "
                  "parse, and row.json says which was unreadable",
                  status == 0 and not set(files) & set(RECEIPT_FILES) and "fail-before.json" not in files
                  and (counts.get("outputs") or {}).get("fail-before.json") == "unreadable"
                  and counts.get("failBefore") is None,
                  f"status {status}, files {files}, outputs {counts.get('outputs')}", "row.json and mutants.json and the times"))
    clear()
    # A result that is not the sample's row, or gives an outcome its files do not give.
    refusals = [
        ("a result that says there is a receipt where receipt.md is not there", {"out/receipt/receipt.md": None},
         None, "outcome"),
        ("a result that says there is a receipt where receipt.md is empty", {"out/receipt/receipt.md": " \n"},
         None, "outcome"),
        ("a result that gives a reason that is not the rule's", {}, {
            **good_result, "receipt": False, "status": 1, "reason": "telltale mutants could not be run.",
            "lines": [[3.0, "telltale mutants could not be run."]]}, "outcome"),
        ("a result whose second run is still to be made", {}, {**good_result, "second": {"state": "to be made"}},
         "still to be made"),
        ("a result that does not say when its script started", {}, {**good_result, "scriptStarted": None},
         "started"),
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
    """check on made-up steps: what it writes, Y1's part for covered.json, Y2 and Y6 with kept rows that are not the
    sample's, Y3, Y5's keys and Y9."""
    cases = []
    patterns = private_patterns(extra_hosts=("made-up-host-name",))
    rows = made_up_rows(6, without=(4,))
    layout = layout_with_kept(root / "check-good", rows)
    quietly(sheet, layout)

    def rule_fails():
        raise OSError("cannot run /Users/somebody/x/replay.py")

    _, first = quietly(check, layout, rule_again=rule_fails, patterns=patterns)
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
                  f"Y1 {verdicts['Y1']['verdict']}, Y5 {first_y5} then {verdicts['Y5']['verdict']}",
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
    # B1: a field of a record holding a path is not copied into check.json.
    with_path = [{**one, "mutationTool": {**MADE_UP_TOOL, "checkout": {
        **MADE_UP_TOOL["checkout"], "trackedFilesThatDiffer": ["Package.resolved", "/tmp/fixture-work/x/y"]}}}
        for one in rows]
    tmp_layout = layout_with_kept(root / "check-tmp", with_path)
    quietly(check, tmp_layout, rule_again=stub_rule, patterns=patterns)
    tmp_written = (tmp_layout.runs / "check.json").read_text()
    tmp_verdicts = json.loads(tmp_written)
    cases.append(("B1: check does not copy a path from a record of the mutation tool into check.json; Y9 is unknown "
                  "and says a value was refused",
                  "/tmp/" not in tmp_written and tmp_verdicts["Y9"]["verdict"] == "unknown"
                  and REFUSED_VALUE in tmp_verdicts["Y9"]["seen"] and tmp_verdicts["Y5"]["verdict"] == "fail",
                  f"Y9 {tmp_verdicts['Y9']['verdict']}: {tmp_verdicts['Y9']['seen'][:90]}; Y5 "
                  f"{tmp_verdicts['Y5']['verdict']}", "no path written, Y9 unknown, Y5 fail (the kept row holds it)"))
    # B2: a key of a title or a person in the sample's files, whatever its case.
    titled = layout_with_kept(root / "check-titled", rows, sample=[{**one, "Title": "x"} for one in sample_of(rows)])
    y5 = judge_expectations(titled, rule_again=stub_rule, patterns=patterns, names=("Y5",))["Y5"]
    cases.append(("B2: Y5 fails on a key of a title in sample.json whatever its case",
                  y5["verdict"] == "fail" and "Title" in y5["seen"], y5["seen"][:100], "fail"))
    # Two kept rows that both say they are row 1, in 01 and 02, and the sheet the earlier harness wrote from them.
    twice = [{**rows[0], "folder": "01"}, {**rows[0], "folder": "02"}, rows[2]]
    layout = layout_with_kept(root / "check-twice", twice, sample=sample_of(rows[:3]))
    layout.sheet.write_text(render_sheet([rows[0], rows[0], rows[2]]))
    quietly(check, layout, rule_again=stub_rule, patterns=patterns)
    verdicts = json.loads((layout.runs / "check.json").read_text())
    cases.append(("check: two kept rows that both say they are row 1: Y2 and Y6 do not pass",
                  verdicts["Y2"]["verdict"] == "fail" and verdicts["Y6"]["verdict"] == "fail",
                  f"Y2 {verdicts['Y2']['verdict']}, Y6 {verdicts['Y6']}", "fail and fail"))
    # B7: Y3 is unknown unless each record holds a full commit and the status for each clone, and the record from
    # after is later than the last row's end.
    full = {name: {"head": "c" * 40, "status": ""} for name in CLONES}
    end = parse_time(MADE_UP_ENDED)
    later, earlier = "2026-12-13T11:00:00.000000Z", "2026-12-13T10:04:00.000000Z"

    def records(before, after, when=later):
        return {"before": {"when": "2026-12-13T09:00:00.000000Z", "clones": before},
                "after": {"when": when, "clones": after}}

    y3 = {"no clone recorded": judge_clones(records({}, {}), [], end)[0],
          "three empty records": judge_clones(records({name: {} for name in CLONES}, {name: {} for name in CLONES}),
                                              [], end)[0],
          "a commit that is not full": judge_clones(records({**full, CLONES[0]: {"head": "c" * 9, "status": ""}},
                                                            {**full, CLONES[0]: {"head": "c" * 9, "status": ""}}),
                                                    [], end)[0],
          "no status": judge_clones(records({**full, CLONES[1]: {"head": "c" * 40}},
                                            {**full, CLONES[1]: {"head": "c" * 40}}), [], end)[0],
          "two of three": judge_clones(records({name: full[name] for name in CLONES[:2]},
                                               {name: full[name] for name in CLONES[:2]}), [], end)[0],
          "the after-record before the last row's end": judge_clones(records(full, full, earlier), [], end)[0],
          "no end of the rows": judge_clones(records(full, full), [], None)[0],
          "an earlier form with no time": judge_clones({"before": full, "after": full}, [], end)[0],
          "all three in full, after the end": judge_clones(records(full, full), [], end)[0],
          "one changed": judge_clones(records(full, {**full, CLONES[1]: {"head": "d" * 40, "status": ""}}), [], end)[0],
          "a path outside the step": judge_clones(records(full, full), ["PLAN.md"], end)[0]}
    wanted = {name: "unknown" for name in y3}
    wanted.update({"all three in full, after the end": "pass", "one changed": "fail", "a path outside the step": "fail"})
    cases.append(("B7: Y3 is unknown with empty records, a commit not full, no status, two of three, an after-record "
                  "not later than the last row's end or with no time; pass in full; fail where one changed",
                  y3 == wanted, str(y3), str(wanted)))
    # B8: Y9 passes only with the record taken for each started row, at the commit pinned in full, its checksum of 64
    # hexadecimal digits, and only Package.resolved differing.
    sample = sample_of(rows)

    def y9(record, which=None, started=MADE_UP_STARTED):
        counts = [{**one, "mutationTool": record if which is None or one["row"] in which else MADE_UP_TOOL,
                   "scriptStarted": started if which is None or one["row"] in which else MADE_UP_STARTED}
                  for one in rows]
        return judge_tool(counts, sample, [], [], patterns)[0]

    checkout = MADE_UP_TOOL["checkout"]
    y9s = {"pinned, Package.resolved differs": y9(MADE_UP_TOOL),
           "pinned, nothing differs": y9({**MADE_UP_TOOL, "checkout": {**checkout, "trackedFilesThatDiffer": []}}),
           "no record": y9(None),
           "no record for one row": y9(None, which={3}),
           "no checksum": y9({**MADE_UP_TOOL, "sha256": None}),
           "a checksum of x": y9({**MADE_UP_TOOL, "sha256": "x"}),
           "a commit 29ed9407oops": y9({**MADE_UP_TOOL, "checkout": {**checkout, "commit": "29ed9407oops"}}),
           "a short commit of the pin": y9({**MADE_UP_TOOL, "checkout": {**checkout, "commit": PINNED_TOOL_COMMIT}}),
           "a row whose script was not started": y9(MADE_UP_TOOL, which={2}, started=None),
           "in no checkout": y9({**MADE_UP_TOOL, "checkout": None}),
           "another commit": y9({**MADE_UP_TOOL, "checkout": {**checkout, "commit": "f" * 40}}),
           "another file differs": y9({**MADE_UP_TOOL, "checkout": {
               **checkout, "trackedFilesThatDiffer": ["Package.resolved", "Sources/x.swift"]}}),
           "what differs not read": y9({**MADE_UP_TOOL, "checkout": {**checkout, "trackedFilesThatDiffer": None}}),
           "two tools": y9({**MADE_UP_TOOL, "sha256": "e" * 64}, which={2}),
           "a row not kept": judge_tool([], sample, [1], [])[0]}
    wanted = {name: "pass" if name.startswith("pinned") else "unknown" for name in y9s}
    cases.append(("B8: Y9 passes with the record of each started row at the commit pinned, in full, a checksum of 64 "
                  "hexadecimal digits and only Package.resolved differing; else unknown, never fail",
                  y9s == wanted, str(y9s), str(wanted)))
    cases += covered_history_cases(root / "history", patterns)
    return cases


def covered_history_cases(root, patterns):
    """A1: Y1 says whether the commit that added covered.json comes before, and is an ancestor of, the first commit
    that holds a kept row, and whether each kept row was run with it."""
    cases = []
    seen = {}
    for name in ("in order", "rows before covered.json", "changed after", "not committed", "rows run without it"):
        repo = made_up_repo(root / name.replace(" ", "-").replace(".", ""))
        layout = Layout(step=repo / "step", work=root / "work", repos=root / "repos", root=repo)
        layout.step.mkdir(parents=True)
        rows = made_up_rows(12, without=(5,))
        layout.sample.write_text(dump({"rows": sample_of(rows)}))
        commit_all(repo, "sample")
        if name == "rows before covered.json":
            layout_with_kept(root, rows, layout=layout)
            commit_all(repo, "rows")
            write_covered(layout)
            commit_all(repo, "covered")
        elif name == "not committed":
            write_covered(layout)
        else:
            write_covered(layout)
            commit = commit_all(repo, "covered")
            covered = None if name == "rows run without it" else {"rowsCovered": 12, "commit": commit}
            layout_with_kept(root, made_up_rows(12, without=(5,), covered=covered), layout=layout)
            commit_all(repo, "rows")
            if name == "changed after":
                write_covered(layout, 13)
                commit_all(repo, "covered again")
        kept, _, _ = kept_row_counts(layout, layout.rows())
        verdict, said = judge_covered(layout, layout.rows(), kept)
        seen[name] = verdict
        if name == "in order":
            y1 = judge_expectations(layout, rule_again=stub_rule, patterns=patterns, names=("Y1",))["Y1"]
    wanted = {"in order": "pass", "rows before covered.json": "fail", "changed after": "fail", "not committed": "unknown",
              "rows run without it": "fail"}
    cases.append(("A1: Y1's part for covered.json: pass where it was committed before the first kept row and each row "
                  "was run with it; fail where the rows came first, it changed after, or a row was run without it; "
                  "unknown before it is committed", seen == wanted and y1["verdict"] == "pass"
                  and "ancestor of the first commit that holds a kept row" in y1["seen"], f"{seen}; Y1 {y1['verdict']}",
                  str(wanted)))
    return cases


def tool_cases(root):
    """Y9's record on a made-up checkout of a mutation tool: the checksum, the commit, the tracked files that differ,
    relative to the checkout, and no path of this machine."""
    cases = []
    folder = root / "tool-checkout"
    made_up_repo(folder)
    (folder / "Sources").mkdir(parents=True)
    for name in ("Package.swift", "Package.resolved", "Sources/x.swift"):
        (folder / name).write_text("one\n")
    (folder / ".gitignore").write_text(".build/\n")
    commit = commit_all(folder, "base")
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
                  f"{clean['checkout']['trackedFilesThatDiffer']}, {resolved['checkout']['trackedFilesThatDiffer']}, "
                  f"{more['checkout']['trackedFilesThatDiffer']}", "[], [Package.resolved], four names"))
    cases.append(("Y9: a file in no git checkout is recorded with its checksum and no checkout; no record holds a path",
                  alone["checkout"] is None and alone["sha256"] == clean["sha256"] and str(root) not in text
                  and str(root.resolve()) not in text and not private_hits_in_text(text, "", PRIVATE),
                  f"checkout {alone['checkout']}", "no checkout, no path"))
    return cases


def lock_cases(root):
    """A second run while one holds the lock refuses, and a run that crashed leaves no lock."""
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
        holder.stdout.close()
    after = take_lock(layout)
    free = after is not None
    if after is not None:
        after.close()
    return [("a second run while one holds the lock refuses, and a run that was killed leaves the lock free",
             refused and free, f"refused while held: {refused}, free after the holder was killed: {free}",
             "refused, then free")]


def outcome_cases(root):
    """A3: the outcome is read in one place, from the status, the limit, the last line and receipt.md."""
    root.mkdir(parents=True, exist_ok=True)
    full, empty, blank, missing = root / "full.md", root / "empty.md", root / "blank.md", root / "missing.md"
    full.write_text("# Receipt\n")
    empty.write_text("")
    blank.write_text(" \n\n")
    seen = {"status 0 and a receipt": outcome_of(0, False, RECEIPT_LINE, full),
            "status 0 and an empty receipt.md": outcome_of(0, False, RECEIPT_LINE, empty),
            "status 0 and a receipt.md of white space": outcome_of(0, False, RECEIPT_LINE, blank),
            "status 0 and no receipt.md": outcome_of(0, False, RECEIPT_LINE, missing),
            "status 1 with a last line": outcome_of(1, False, "it failed", full),
            "status 1 with no line": outcome_of(1, False, None, missing),
            "status 2": outcome_of(2, False, "a line", missing),
            "the limit": outcome_of(None, True, "started", full)}
    wanted = {"status 0 and a receipt": (True, None),
              "status 0 and an empty receipt.md": (False, f"the script ended with status 0: {RECEIPT_LINE}"),
              "status 0 and a receipt.md of white space": (False, f"the script ended with status 0: {RECEIPT_LINE}"),
              "status 0 and no receipt.md": (False, f"the script ended with status 0: {RECEIPT_LINE}"),
              "status 1 with a last line": (False, "the script ended with status 1: it failed"),
              "status 1 with no line": (False, "the script ended with status 1"),
              "status 2": (False, "the script ended with status 2: a line"),
              "the limit": (False, REASON_LIMIT)}
    lines = {"the last line that is not blank": script_last_line({"lines": [[1.0, "a"], [2.0, "b"], [3.0, "  "]]}),
             "none": script_last_line({"lines": []})}
    return [("A3: a receipt needs status 0 and a receipt.md that is not empty; otherwise the limit's reason or 'the "
             "script ended with status n' with its last line where there is one",
             seen == wanted and lines == {"the last line that is not blank": "b", "none": None},
             str(seen), str(wanted))]


def try_cases():
    """B12: try prints Phase 0's first parent beside the clone's, not the record of the mutation tool's."""
    lines = try_lines({"repo": PACKAGES[0]["repo"], "pr": 1, "head": "h" * 40, "base": "b" * 40}, "b" * 40,
                      {"checkSeconds": {"mutants": 1.0}, "secondRule": {"runsAgain": False, "why": "made up"}})
    return [("B12: try prints the first parent Phase 0 recorded, beside the clone's",
             lines[0] == f"Phase 0 recorded first parent {'b' * 9}; the clone gives {'b' * 9}.", lines[0],
             "bbbbbbbbb beside bbbbbbbbb")]


def printable(text, patterns):
    """What the self-test prints: as it is, or NOT_PRINTED where the scan would refuse it, so that its output, which is
    kept, holds nothing that may not be kept, the made-up values of its cases included."""
    return NOT_PRINTED if private_hits_in_text(str(text), "", patterns) else str(text)


def self_test():
    script = Path(__file__).resolve()
    results = []
    patterns = private_patterns()
    with tempfile.TemporaryDirectory(prefix="telltale-replay-self-test-") as scratch:
        root = Path(scratch)
        for group in (rule_cases, scan_cases, lambda: covered_cases(root / "covered"),
                      lambda: outcome_cases(root / "outcome"), lambda: sheet_cases(root / "sheet"),
                      lambda: tally_cases(root / "tally"), lambda: limit_cases(root),
                      lambda: resume_cases(root, script), lambda: keep_cases(root),
                      lambda: check_cases(root / "check"), lambda: tool_cases(root / "tool"),
                      lambda: lock_cases(root), try_cases):
            try:
                found = group()
            except Exception as why:  # a case that cannot be run is not as it should be
                found = [(f"a group of cases could not be run: {type(why).__name__}", False, str(why)[:200], "run")]
            for case in found:
                results.append(case)
                name, ok, seen, wanted = case
                print(f"{'as it should be' if ok else 'NOT as it should be'}: {printable(name, patterns)}\n"
                      f"    gave: {printable(seen, patterns)}\n    wanted: {printable(wanted, patterns)}", flush=True)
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
