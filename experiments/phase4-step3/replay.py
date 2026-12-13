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
with a limit of 40 minutes from its start: at the limit every process of that session is ended (telltale starts each
command in a process group of its own, so the session, and not the group, is what holds them all), and the harness
sees that none is left before it goes on. The moment each line of the script's standard output arrives is noted, and
each check's seconds are read from them. A row whose first fail-before.json names a test as failing without the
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

`keep` copies each row's outputs into rows/<NN>/ (`--pilot`: pilot-rows/<NN>/): the receipt's files as the tool wrote
them, mutants.json, fail-before.json, fail-before-times.json, fail-before-second.json (the second run's output, if it
wrote one), and row.json, the counts of "What is counted by rule" for that row. It writes runs/clones.json, the records
of Y3. It refuses to keep anything if a file holds a path of this machine, an address of e-mail, the host's name or what
looks like a token, read raw, with JSON's escaped slash read as a slash and, for JSON, as JSON decodes it, whatever
the case: it names the file and the field, and edits nothing.

`sheet` writes sheet.md, a table of the rows with only the fields "What the owner is given" names, and tallies.json,
the counts of "What is counted by rule", for all rows, for each package, and each of those without the rows the tool
was built against (those Phase 0's sample has).

`tally` reads sort.json and writes decision.json: the counts of the owner's answers over the rows covered, for all
and for each package, and which end of "What decides" applies. sort.json is the owner's answers, as JSON:

    {"answers": [
      {"row": 1, "do": "act", "wrong": "no", "note": "Sources/Foo/Bar.swift:12, I would ask for a test"},
      {"row": 2, "do": "nothing", "wrong": "not looked", "note": ""}
    ]}

"do" is one of act, lean, nothing, unreadable; "wrong" one of yes, no, not looked; "note" is a string, and is not
empty where "do" is act or "wrong" is yes. A row without a receipt has no answer. It refuses answers that are
incomplete: a row with a receipt before the last row answered that has none, a word that is not one of these, an act or
a yes without a note, an answer for a row that has no receipt or is not in the sample, two answers for one row.

`check` judges Y1 to Y6 from the files, each pass, fail or unknown with what was seen, and writes runs/check.json.
Unknown is never pass. Y7 and Y8 are this script's self-test.

`self-test` needs no network and no real package. It runs the sample's rule on made-up answers, the sheet and tally
on made-up rows and answers, a stand-in for checks.sh that does not end and starts processes of its own, a run stopped
and started again, the second run of fail-before, and keep on files with what may not be kept, each in a temporary
folder it removes. It prints each case and how many of how many are as they should be, and ends with 0 only if all
are.
"""
import argparse
import contextlib
import fcntl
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
SLOW = LIMIT / 5.38          # 446.1 s: "how many rows took more than 446 seconds"
SCREEN = 50                  # a receipt of more lines than this is more than a screen
REASON_LIMIT = "the checks did not end in 40 minutes"
JOBS = "4"

MUTANTS_LINE = re.compile(r"^telltale mutants (ended with status \d+|was not run)")
FAIL_BEFORE_LINE = re.compile(r"^telltale fail-before (ended with status \d+|was not run)")
RECEIPT_LINE = "The receipt is made."

DO = ("act", "lean", "nothing", "unreadable")
WRONG = ("yes", "no", "not looked")
COVERED_AT_LEAST = 12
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
# e-mail and is not one. It alone is set aside before the address is looked for; every other pattern reads it.
MANIFEST_NAME = re.compile(r"(?<![A-Za-z0-9._%+-])Package@swift-\d+(\.\d+)*\.swift(?![A-Za-z0-9-])")
ADDRESS = "an address of e-mail"
PRIVATE = [
    ("a path of this machine", re.compile(r"/Users/", re.I)),
    ("a path of this machine", re.compile(r"/Volumes/", re.I)),
    ("a path of this machine", re.compile(r"/private/", re.I)),
    ("a path of this machine", re.compile(r"/var/folders", re.I)),
    ("a path of this machine", re.compile(r"/opt/", re.I)),
    (ADDRESS, re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}", re.I)),
    ("what looks like a token", re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}")),
    ("what looks like a token", re.compile(r"github_pat_[A-Za-z0-9_]{20,}")),
]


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
        patterns.append(("the host's name", re.compile(r"(?<![A-Za-z0-9-])" + re.escape(name) + r"(?![A-Za-z0-9-])", re.I)))
    return patterns


def strings_with_fields(value, field="$"):
    """Every string in a value read from JSON, its keys too, with the field it is at."""
    if isinstance(value, str):
        yield field, value
    elif isinstance(value, dict):
        for key, one in value.items():
            yield f"{field} (a key)", key
            yield from strings_with_fields(one, f"{field}.{key}")
    elif isinstance(value, list):
        for index, one in enumerate(value):
            yield from strings_with_fields(one, f"{field}[{index}]")


def private_hits_in_file(path, shown_as, patterns):
    """(file, field, what) for each piece of text in the file that may not be kept. The text itself is not given."""
    hits = set()
    try:
        text = path.read_bytes().decode("utf-8")
    except UnicodeDecodeError:
        return [(shown_as, "the file", "text that is not UTF-8, which is not kept")]
    pieces = []
    for number, line in enumerate(text.splitlines(), 1):
        pieces.append((f"line {number}", line))
        pieces.append((f"line {number}, with JSON's escaped slash read as a slash", line.replace("\\/", "/")))
    if path.suffix in (".json", ".sarif"):
        try:
            pieces += list(strings_with_fields(json.loads(text)))
        except ValueError:
            hits.add((shown_as, "the file", "text that is not JSON, as its name says it is"))
    for field, piece in pieces:
        for what, pattern in patterns:
            if pattern.search(MANIFEST_NAME.sub("", piece) if what == ADDRESS else piece):
                hits.add((shown_as, field, what))
    return sorted(hits)


def private_hits(folder, patterns, skip=()):
    hits = []
    for path in sorted(Path(folder).rglob("*")):
        if path.is_file() and path.name not in skip and "__pycache__" not in path.parts:
            hits += private_hits_in_file(path, str(path.relative_to(folder)), patterns)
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


def session_members(session):
    """The processes of a session that are not zombies."""
    listed = subprocess.run(["ps", "-A", "-o", "pid=,stat="], capture_output=True, text=True).stdout.split("\n")
    members = []
    for line in listed:
        parts = line.split()
        if len(parts) < 2 or parts[1].startswith("Z"):
            continue
        pid = int(parts[0])
        try:
            if os.getsid(pid) == session:
                members.append(pid)
        except OSError:
            pass
    return members


class LeftRunning(Exception):
    pass


def end_session(process, wait=60):
    """Ends every process of the session the process leads, and waits until none is left. Returns how many were
    ended. Raises LeftRunning if some are still there after `wait` seconds."""
    session = process.pid
    ended = set()
    deadline = time.monotonic() + wait
    while True:
        members = session_members(session)
        if process.poll() is None and session not in members:
            members.append(session)
        if not members:
            if process.poll() is None:
                process.wait()
            return len(ended)
        for pid in members:
            try:
                os.kill(pid, signal.SIGKILL)
                ended.add(pid)
            except ProcessLookupError:
                pass
        try:
            process.wait(timeout=0.5)
        except subprocess.TimeoutExpired:
            pass
        if time.monotonic() > deadline:
            raise LeftRunning(f"processes of session {session} are still there after {wait} s: {members[:10]}")


def run_limited(command, cwd, limit, stdout_log, stderr_log, started=None):
    """Runs the command in a session of its own, noting the moment each line of its standard output arrives, and ends
    the session at the limit. Returns its status (None at the limit), whether the limit ended it, its seconds, its
    lines [(seconds, text)], and how many processes of its session were ended."""
    lines = []
    begin = time.monotonic()
    with open(stderr_log, "wb") as errors:
        process = subprocess.Popen(command, cwd=cwd, env=environment(), stdin=subprocess.DEVNULL,
                                   stdout=subprocess.PIPE, stderr=errors, start_new_session=True)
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
    except BaseException:
        end_session(process)
        raise
    seconds = round(time.monotonic() - begin, 3)
    ended = end_session(process)
    reader.join(timeout=30)
    # A process outside the session that still holds the pipe keeps the reader waiting. Closing the pipe under it
    # would wait for it too, so it is left to the reader, which ends with this process.
    if not reader.is_alive():
        process.stdout.close()
    return {"status": status, "endedAtLimit": at_limit, "seconds": seconds, "lines": list(lines),
            "processesEnded": ended}


# ------------------------------------------------------------------------------------------------------------- a row


class Settings:
    """What a run uses: this checkout's, or stand-ins in the self-test."""

    def __init__(self, telltale, tool, checks=CHECKS, limit=LIMIT, second_limit=SECOND_LIMIT, make_clone=None,
                 watch=REPOS):
        self.telltale, self.tool, self.checks = Path(telltale), Path(tool) if tool else None, Path(checks)
        self.limit, self.second_limit = limit, second_limit
        self.make_clone = make_clone or make_clone_from(REPOS)
        self.watch = Path(watch) if watch else None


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


def leftover_problem(folder):
    marker = folder / "session.json"
    if not marker.is_file():
        return None
    session = (read_json(marker) or {}).get("session")
    if session and session_members(session):
        return (f"processes of an earlier run of {folder.name} are still there (session {session}): end them before "
                f"the row is started again")
    return None


def run_row(row, folder, settings, scratch, test_arguments, before_file=None):
    """Runs one row into its folder. Returns its result, or the one there already."""
    result_file = folder / "result.json"
    if result_file.is_file():
        return read_json(result_file), False
    problem = leftover_problem(folder) if folder.exists() else None
    if problem:
        raise LeftRunning(problem)
    shutil.rmtree(folder, ignore_errors=True)
    shutil.rmtree(scratch, ignore_errors=True)
    (folder / "out").mkdir(parents=True)
    scratch.mkdir(parents=True)
    project = scratch / "project"
    result = {"package": row["package"], "pullRequest": row["pullRequest"], "mergeCommit": row["mergeCommit"],
              "firstParent": row["firstParent"], "testArguments": test_arguments, "started": now()}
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

            def note_session(pid):
                (folder / "session.json").write_text(dump({"session": pid}))

            first = run_limited(["bash", str(settings.checks), str(settings.telltale),
                                 str(settings.tool) if settings.tool else "", str(project), row["firstParent"],
                                 str(configuration), str(folder / "out"), str(scratch / "work")],
                                scratch, settings.limit, folder / "script.out", folder / "script.err", note_session)
            result.update({key: first[key] for key in ("status", "endedAtLimit", "seconds", "lines", "processesEnded")})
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
                                     second_folder / "errors.txt", note_session)
                output = second_folder / "fail-before.json"
                wrote = output.is_file() and output.stat().st_size > 0
                result["second"] = {
                    "ran": True, "status": second["status"], "endedInItsLimit": not second["endedAtLimit"],
                    "seconds": second["seconds"], "wroteOutput": wrote,
                    "sameBytes": (output.read_bytes() == (folder / "out" / "fail-before.json").read_bytes())
                    if wrote and not second["endedAtLimit"] else None,
                    "processesEnded": second["processesEnded"]}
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
    """Runs the rows that have no result, one at a time. Returns 0, or 1 if a clone changed."""
    layout.work.mkdir(parents=True, exist_ok=True)
    before = layout.work / "clones-before.json"
    if settings.watch is not None and not before.is_file():
        before.write_text(dump(clone_states(settings.watch)))
    try:
        for row in rows:
            test_arguments = BY_REPO.get(row["package"], {}).get("testArguments", [])
            result, ran = run_row(row, set_folder / folder_name(row), settings, layout.work / "scratch",
                                  test_arguments, before if settings.watch is not None else None)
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
    settings = Settings(TELLTALE, Path(tool).absolute())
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
    settings = Settings(TELLTALE, Path(tool).absolute())
    before = layout.work / "clones-before.json"
    if not before.is_file():
        before.write_text(dump(clone_states(settings.watch)))
    try:
        result, ran = run_row(row, folder, settings, layout.work / "scratch", BY_REPO[repo]["testArguments"], before)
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
    })
    return counts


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


def keep(layout, pilot=False, patterns=None):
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
    partial = target.parent / f".{target.name}.partial"
    shutil.rmtree(partial, ignore_errors=True)
    partial.mkdir(parents=True)
    try:
        for name, row in have.items():
            (partial / name).mkdir()
            copy_outputs(set_folder / name, partial / name, row, read_json(set_folder / name / "result.json"))
        hits = private_hits(partial, patterns or private_patterns())
        if hits:
            print("Not kept: these files hold what may not be kept. The tool's outputs are not edited; say what to do.")
            for hit in hits:
                print(f"  {target.name}/{hit[0]}, {hit[1]}: {hit[2]}")
            return 1
        shutil.rmtree(target, ignore_errors=True)
        partial.rename(target)
    finally:
        shutil.rmtree(partial, ignore_errors=True)
    before, after = layout.work / "clones-before.json", layout.work / "clones-after.json"
    if before.is_file() and after.is_file():
        layout.runs.mkdir(parents=True, exist_ok=True)
        (layout.runs / "clones.json").write_text(dump({"before": read_json(before), "after": read_json(after)}))
    print(f"Kept {len(have)} of {len(rows)} rows in {target.relative_to(layout.root)}.")
    return 0


# ------------------------------------------------------------------------------------------------- the sheet


def kept_row_counts(layout, rows):
    counts, missing = [], []
    for row in rows:
        path = layout.kept_rows() / folder_name(row) / "row.json"
        if path.is_file():
            counts.append(json.loads(path.read_text()))
        else:
            missing.append(row["row"])
    return counts, missing


def cell(text):
    return str(text).replace("\\", "\\\\").replace("|", "\\|").replace("\n", " ")


def sheet_line(counts):
    number = counts["row"]
    address = f"https://github.com/{counts['package']}/pull/{counts['pullRequest']}"
    path = f"rows/{number:02d}/receipt.md"
    last = f"[{path}]({path})" if counts["receipt"] else f"no receipt: {cell(counts['reason'])}"
    return f"| {number} | {counts['package']} | [{counts['pullRequest']}]({address}) | {last} |"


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
    all_counts, missing = kept_row_counts(layout, rows)
    if missing:
        print(f"No sheet: rows {', '.join(map(str, missing))} are not kept yet (run, then keep).")
        return 1
    layout.sheet.write_text(render_sheet(all_counts))
    layout.tallies.write_text(render_tallies(all_counts))
    print(f"Wrote sheet.md and tallies.json for {len(all_counts)} rows: "
          f"{sum(1 for one in all_counts if one['receipt'])} with a receipt.")
    return 0


# ------------------------------------------------------------------------------------------------- the owner's answers


class Refused(Exception):
    pass


def tally_counts(all_counts, answers):
    """decision.json from the kept rows and the owner's answers. Raises Refused for answers that are incomplete."""
    by_row = {one["row"]: one for one in all_counts}
    if not isinstance(answers, dict) or not isinstance(answers.get("answers"), list):
        raise Refused('sort.json is not {"answers": [...]}')
    given = {}
    for answer in answers["answers"]:
        if not isinstance(answer, dict) or not isinstance(answer.get("row"), int):
            raise Refused(f"an answer has no row number: {answer!r}")
        number = answer["row"]
        if number in given:
            raise Refused(f"row {number} has two answers")
        if number not in by_row:
            raise Refused(f"row {number} is not a row of the sample")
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
    if not given:
        raise Refused("sort.json has no answer")
    last = max(given)
    unsorted = [number for number in sorted(by_row) if number < last and by_row[number]["receipt"]
                and number not in given]
    if unsorted:
        raise Refused(f"rows {', '.join(map(str, unsorted))} have a receipt, come before row {last}, the last "
                      f"answered, and have no answer")
    covered = [by_row[number] for number in sorted(by_row) if number <= last]

    def counts(rows):
        whole = len(rows)
        mine = [given[one["row"]] for one in rows if one["row"] in given]
        return {"rowsCovered": whole,
                **{word: of(sum(1 for one in mine if one["do"] == word), whole) for word in DO},
                "noReceipt": of(sum(1 for one in rows if not one["receipt"]), whole),
                "wrongYes": of(sum(1 for one in mine if one["wrong"] == "yes"), whole),
                "wrongNo": of(sum(1 for one in mine if one["wrong"] == "no"), whole),
                "wrongNotLooked": of(sum(1 for one in mine if one["wrong"] == "not looked"), whole)}

    everything = counts(covered)
    m = len(covered)
    largest = []
    if m < COVERED_AT_LEAST:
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
    return {"lastRowSorted": last, "rowsCovered": m, "counts": everything,
            "byPackage": {package["repo"]: counts([one for one in covered if one["package"] == package["repo"]])
                          for package in PACKAGES},
            "end": end, "largest": largest}


def tally(layout):
    all_counts, missing = kept_row_counts(layout, layout.rows())
    if missing:
        print(f"Nothing counted: rows {', '.join(map(str, missing))} are not kept.")
        return 1
    if not layout.sort.is_file():
        print("Nothing counted: sort.json is not there.")
        return 1
    try:
        decision = tally_counts(all_counts, json.loads(layout.sort.read_text()))
    except (Refused, ValueError) as why:
        print(f"Refused, nothing counted: {why}. This session asks the owner; it does not complete the answers.")
        return 1
    layout.decision.write_text(dump(decision))
    print(f"{decision['rowsCovered']} rows covered; end {decision['end']['number']}: {decision['end']['says']}"
          + (f"; largest: {', '.join(decision['largest'])}" if decision["largest"] else ""))
    return 0


# ------------------------------------------------------------------------------------------------- check


def judge_sheet(text, all_counts):
    """Y6: (pass or fail, what was seen)."""
    lines = [line for line in text.split("\n") if line.strip()]
    if lines[:2] != SHEET_HEAD:
        return "fail", "the sheet does not start with its table's head"
    body = lines[2:]
    if len(body) != len(all_counts):
        return "fail", f"{len(body)} rows on the sheet for {len(all_counts)} rows of the sample"
    for line, counts in zip(body, all_counts):
        if line != sheet_line(counts):
            return "fail", f"row {counts['row']} is not made only of its number, package, pull request and receipt"
    return "pass", f"{len(body)} rows, each of only the fields named, and nothing else on the sheet"


def check(layout):
    verdicts = {}

    def say(name, verdict, seen):
        verdicts[name] = {"verdict": verdict, "seen": seen}
        print(f"{name}: {verdict}: {seen}")

    # Y1
    try:
        quiet = subprocess.run([sys.executable, str(Path(__file__).resolve()), "sample", "--check"],
                               capture_output=True, text=True)
        rule_ok = quiet.returncode == 0
        rule_seen = quiet.stdout.strip().splitlines()[-1] if quiet.stdout.strip() else quiet.stderr.strip()[-200:]
    except OSError as why:
        rule_ok, rule_seen = None, str(why)
    sample_path = f"{STEP_RELATIVE}/sample.json"
    added = git(layout.root, "log", "--diff-filter=A", "--format=%H", "--", sample_path).stdout.split()
    touched = git(layout.root, "log", "--format=%H", "--", sample_path).stdout.split()
    dirty = git(layout.root, "status", "--porcelain", "--", sample_path).stdout.strip()
    outputs = [f"{STEP_RELATIVE}/{name}" for name in ("rows", "pilot-rows", "sheet.md", "tallies.json",
                                                       "runs/clones.json")]
    first_output = git(layout.root, "log", "--reverse", "--format=%H", "--", *outputs).stdout.split()
    if rule_ok is None:
        say("Y1", "unknown", f"the rule could not be applied again: {rule_seen}")
    elif not rule_ok:
        say("Y1", "fail", f"the rule applied again does not give the kept files: {rule_seen}")
    elif not added:
        say("Y1", "fail" if first_output else "unknown",
            "sample.json is in no commit" + (", and a run's output is" if first_output else " yet"))
    elif len(touched) != 1 or dirty:
        say("Y1", "fail", "sample.json was changed after the commit that added it")
    elif first_output and (first_output[0] == added[-1] or git(layout.root, "merge-base", "--is-ancestor", added[-1],
                                                                first_output[0], check=False).returncode != 0):
        say("Y1", "fail", "a run's output was committed with or before sample.json")
    else:
        say("Y1", "pass", f"{rule_seen}; sample.json is in commit {added[-1][:9]}, changed by no later commit, and "
                          + ("no commit holds a run's output yet" if not first_output else
                             f"the first commit with a run's output, {first_output[0][:9]}, comes after it"))
    # Y2
    rows = layout.rows() if layout.sample.is_file() else []
    all_counts, missing = kept_row_counts(layout, rows)
    if not rows:
        say("Y2", "unknown", "no sample.json")
    else:
        receipts = [one for one in all_counts if one["receipt"]]
        by_limit = [one for one in all_counts if not one["receipt"] and one["endedAtLimit"]
                    and one["reason"] == REASON_LIMIT]
        by_status = [one for one in all_counts if not one["receipt"] and not one["endedAtLimit"]
                     and one["scriptStatus"] == 1 and one["reason"]]
        no_md = [one["row"] for one in receipts if not (layout.kept_rows() / folder_name(one) / "receipt.md").is_file()]
        other = [one["row"] for one in all_counts if one not in receipts + by_limit + by_status]
        seen = (f"of {len(rows)} rows: {len(receipts)} with a receipt, {len(by_limit)} no receipt at the limit, "
                f"{len(by_status)} no receipt with the script's last line (status 1)")
        if other or no_md:
            say("Y2", "fail", seen + f"; rows with another reason: {other}; receipts not kept: {no_md}")
        elif missing:
            say("Y2", "unknown", seen + f"; rows not kept yet: {missing}")
        else:
            say("Y2", "pass", seen)
    # Y3
    records = read_json(layout.runs / "clones.json")
    status_here = git(layout.root, "status", "--porcelain", "--untracked-files=all").stdout.splitlines()
    outside = [line[3:] for line in status_here if not line[3:].strip('"').startswith(STEP_RELATIVE + "/")]
    if not records:
        say("Y3", "unknown", "runs/clones.json is not there")
    else:
        changed = sorted(name for name in set(records["before"]) | set(records["after"])
                         if records["before"].get(name) != records["after"].get(name))
        seen = (f"{len(records['before'])} clones; changed: {changed or 'none'}; outside this step's folder git status "
                f"shows {len(outside)} paths")
        say("Y3", "pass" if not changed and not outside else "fail", seen)
    # Y4
    start = git(layout.root, "merge-base", "HEAD", "main", check=False).stdout.strip()
    if not start:
        say("Y4", "unknown", "no merge base with main")
    else:
        areas = ["Sources", "action", ".github", "regression"]
        differ = git(layout.root, "diff", "--name-only", start, "--", *areas).stdout.split()
        new = git(layout.root, "ls-files", "--others", "--exclude-standard", "--", *areas).stdout.split()
        if differ or new:
            say("Y4", "unknown", f"{len(differ) + len(new)} files changed under {', '.join(areas)} since {start[:9]}: "
                                 f"the set in regression/ must be run again, and this script cannot see that run")
        else:
            say("Y4", "pass", f"nothing changed under {', '.join(areas)} since {start[:9]}, files not committed included")
    # Y5
    hits = private_hits(layout.step, private_patterns(), skip=("replay.py",))
    keys = []
    for path in [layout.sample, layout.pilot, layout.left_out, *sorted(layout.github.glob("*.json"))]:
        data = read_json(path)
        if data is not None:
            keys += [f"{path.name}: {field}" for field, key in strings_with_fields(data)
                     if field.endswith("(a key)") and key in FORBIDDEN_KEYS]
    if hits or keys:
        say("Y5", "fail", f"{len(hits)} files and fields hold what may not be kept "
                          f"({'; '.join(f'{one[0]}, {one[1]}: {one[2]}' for one in hits[:10])}); keys of a title or a "
                          f"person: {keys[:10]}")
    else:
        files = sum(1 for path in layout.step.rglob("*") if path.is_file() and path.name != "replay.py")
        say("Y5", "pass", f"{files} files kept here, replay.py aside, hold no path of this machine, address, host's "
                          f"name or token, and the sample's files have no key of a title or a person")
    # Y6
    if not layout.sheet.is_file():
        say("Y6", "unknown", "sheet.md is not there")
    elif missing:
        say("Y6", "unknown", f"rows not kept: {missing}")
    else:
        say("Y6", *judge_sheet(layout.sheet.read_text(), all_counts))
    layout.runs.mkdir(parents=True, exist_ok=True)
    (layout.runs / "check.json").write_text(dump(verdicts))
    passed = sum(1 for one in verdicts.values() if one["verdict"] == "pass")
    print(f"{passed} of {len(verdicts)} pass.")
    return 0 if passed == len(verdicts) else 1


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


def made_up_counts(number, package, receipt=True, reason=None, built=False):
    return {"row": number, "package": package, "pullRequest": 1000 + number, "mergeCommit": "m", "firstParent": "p",
            "builtAgainst": built, "phase0Category": "A" if built else None, "replayedInPhase3Step7": False,
            "receipt": receipt, "reason": reason, "scriptStatus": 0 if receipt else 1, "endedAtLimit": False,
            "failBefore": {"result": "noTestNotices", "reason": None, "testsNamed": 0},
            "withEachLineChanged": None, "seconds": {"script": 100.0, "mutants": 50.0, "failBefore": 40.0,
                                                     "receipt": 1.0},
            "over446Seconds": False, "receiptLines": 20 if receipt else None,
            "receiptOver50Lines": False if receipt else None,
            "secondFailBeforeRule": {"runsAgain": False, "why": "it names no test as failing without the change; "
                                                                "7 of 7 tests passed with the change"},
            "secondFailBefore": None}


def made_up_rows(count=24, without=()):
    return [made_up_counts(number, PACKAGES[(number - 1) % 3]["repo"], receipt=number not in without,
                           reason=None if number not in without else "telltale mutants could not be run.")
            for number in range(1, count + 1)]


def sheet_cases():
    rows = made_up_rows(6, without=(4,))
    text = render_sheet(rows)
    lines = text.splitlines()
    fields_only = all(re.fullmatch(r"\| \d+ \| [a-z]+/[a-z-]+ \| \[\d+\]\(https://github\.com/[a-z]+/[a-z-]+/pull/\d+\) "
                                   r"\| (\[rows/\d\d/receipt\.md\]\(rows/\d\d/receipt\.md\)|no receipt: .+) \|", line)
                      for line in lines[2:])
    cases = [("the sheet: each row holds its number, package, pull request with its address, and receipt or reason, "
              "and nothing else", fields_only and len(lines) == 8 and "no receipt: telltale mutants could not be run."
              in lines[5], lines[5], "row 4: no receipt with its reason"),
             ("the sheet: Y6 passes on the sheet the harness writes", judge_sheet(text, rows)[0] == "pass",
              judge_sheet(text, rows)[1], "pass")]
    added = text.replace("| 2 | apple/swift-collections |", "| 2 | apple/swift-collections (a fix) |")
    cases.append(("the sheet: Y6 fails on a sheet with a word more", judge_sheet(added, rows)[0] == "fail",
                  judge_sheet(added, rows)[1], "fail"))
    titled = text + "\nA summary of what the receipts show.\n"
    cases.append(("the sheet: Y6 fails on a sheet with a line more", judge_sheet(titled, rows)[0] == "fail",
                  judge_sheet(titled, rows)[1], "fail"))
    tallies = json.loads(render_tallies([{**one, "builtAgainst": one["row"] == 1} for one in rows]))
    cases.append(("the tallies: with and without the rows the tool was built against",
                  tallies["all"]["rows"] == 6 and tallies["withoutBuiltAgainst"]["rows"] == 5
                  and tallies["all"]["noReceipt"]["n"] == 1 and len(tallies["phase0BesideFailBefore"]) == 1,
                  f"{tallies['all']['rows']} and {tallies['withoutBuiltAgainst']['rows']} rows", "6 and 5"))
    return cases


def tally_cases():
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

    def end_case(name, given, number, largest=None):
        try:
            decision = tally_counts(rows, given)
            ok = decision["end"]["number"] == number and (largest is None or decision["largest"] == largest)
            seen = f"end {decision['end']['number']}, m {decision['rowsCovered']}, largest {decision['largest']}"
        except Refused as why:
            ok, seen = False, f"refused: {why}"
        cases.append((name, ok, seen, f"end {number}" + (f", largest {largest}" if largest else "")))

    end_case("tally: fewer than 12 rows covered", answers(["act"], upto=11), 1)
    end_case("tally: wrong yes for a quarter or more", answers(["nothing"], wrong={r: "yes" for r in (1, 2, 3, 4, 6, 7)}), 2)
    end_case("tally: act and lean half or more", answers(["act", "lean", "nothing", "act", "lean", "act",
                                                          "nothing", "lean", "act", "unreadable", "act"]), 3)
    end_case("tally: otherwise, the largest named", answers(["nothing", "nothing", "unreadable", "act"]), 4, ["nothing"])

    def given(numbers, words):
        return {"answers": [{"row": r, "do": w, "wrong": "no", "note": "a line" if w == "act" else ""}
                            for r, w in zip(numbers, words)]}

    # Rows 1 to 12 covered, 5 and 9 without a receipt: nothing 3, unreadable 3, no receipt 2, act and lean 4.
    end_case("tally: a tie in the fourth, nothing and unreadable",
             given((1, 2, 3, 4, 6, 7, 8, 10, 11, 12), ("nothing", "nothing", "unreadable", "unreadable", "act", "lean",
                                                       "nothing", "unreadable", "act", "lean")),
             4, ["nothing", "unreadable"])
    # Rows 1 to 12 covered, 2, 5 and 9 without a receipt: nothing 3, unreadable 3, no receipt 3, act and lean 3.
    saved = list(rows)
    rows[:] = made_up_rows(24, without=(2, 5, 9))
    end_case("tally: a tie of three in the fourth",
             given((1, 3, 4, 6, 7, 8, 10, 11, 12), ("nothing", "unreadable", "act", "nothing", "unreadable", "lean",
                                                    "nothing", "unreadable", "act")),
             4, ["nothing", "unreadable", "no receipt"])
    rows[:] = saved
    good = answers(["nothing"])
    refusals = [
        ("a row with a receipt before the last answered, without an answer",
         {"answers": [one for one in good["answers"] if one["row"] != 3]}),
        ("a first answer that is not one of the four", {"answers": [{**good["answers"][0], "do": "maybe"}]
                                                        + good["answers"][1:]}),
        ("a second answer that is not one of the three", {"answers": [{**good["answers"][0], "wrong": "perhaps"}]
                                                          + good["answers"][1:]}),
        ("act without a note", {"answers": [{**good["answers"][0], "do": "act", "note": " "}] + good["answers"][1:]}),
        ("yes without a note", {"answers": [{**good["answers"][0], "wrong": "yes", "note": ""}] + good["answers"][1:]}),
        ("an answer for a row without a receipt", {"answers": good["answers"] + [{"row": 5, "do": "nothing",
                                                                                   "wrong": "no", "note": ""}]}),
        ("an answer for a row not in the sample", {"answers": good["answers"] + [{"row": 25, "do": "nothing",
                                                                                   "wrong": "no", "note": ""}]}),
        ("two answers for one row", {"answers": good["answers"] + [good["answers"][0]]}),
    ]
    for name, given in refusals:
        try:
            tally_counts(rows, given)
            cases.append((f"tally refuses {name}", False, "counted", "refused"))
        except Refused as why:
            cases.append((f"tally refuses {name}", True, f"refused: {why}", "refused"))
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
    pids = [int((fixture / name).read_text()) for name in ("own-group.pid", "child.pid") if (fixture / name).is_file()]
    left = [pid for pid in pids if not gone(pid)]
    cases.append(("the limit: a script that does not end, with a child and a process in a group of its own, is ended "
                  "with both", len(pids) == 2 and not left and result["endedAtLimit"],
                  f"{len(pids)} processes noted, {len(left)} left, ended at the limit: {result['endedAtLimit']}",
                  "2 noted, 0 left"))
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
    return cases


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
    host = "made-up-host-name"
    patterns = private_patterns(extra_hosts=(host,))
    rows = [{"row": 1, "package": PACKAGES[0]["repo"], "pullRequest": 1, "mergeCommit": "m", "firstParent": "p",
             "phase0": {"inSample": False, "category": None}, "replayedInPhase3Step7": False}]
    layout.sample.write_text(dump({"rows": rows}))
    folder = layout.set_folder() / "01"
    (folder / "out" / "receipt").mkdir(parents=True)
    result = {"receipt": True, "reason": None, "status": 0, "endedAtLimit": False, "seconds": 10.0,
              "checkSeconds": {"mutants": 5.0, "failBefore": 4.0, "receipt": 1.0}, "second": None}
    (folder / "result.json").write_text(dump(result))

    def write(changes):
        files = {"out/receipt/receipt.md": "# Receipt\n", "out/receipt/receipt.json": dump(MADE_UP_RECEIPT),
                 "out/receipt/receipt.sarif": dump({"runs": []}), "out/mutants.json": dump({"schema": "x"}),
                 "out/fail-before.json": dump(made_up_fail_before()), "out/fail-before-times.json": dump({"parts": []})}
        files.update(changes)
        for name, text in files.items():
            (folder / name).write_text(text)

    write({})
    status = keep(layout, patterns=patterns)
    cases.append(("keep: files with nothing private are kept, with row.json",
                  status == 0 and (layout.kept_rows() / "01" / "row.json").is_file()
                  and (layout.kept_rows() / "01" / "receipt.md").is_file(), f"status {status}", "kept"))
    shutil.rmtree(layout.kept_rows())
    bad = [
        ("a path of this machine in receipt.md", {"out/receipt/receipt.md": "# Receipt\n\nSee /Users/somebody/x\n"},
         "receipt.md", "line 3"),
        ("a path in capitals in mutants.json", {"out/mutants.json": dump({"log": "/VOLUMES/Disk/x"})},
         "mutants.json", "$.log"),
        ("an address of e-mail only as JSON decodes it", {"out/fail-before.json": '{"reason": "somebody\\u0040Example'
                                                                                 '.INVALID"}\n'},
         "fail-before.json", "$.reason"),
        ("a path with JSON's escaped slash", {"out/receipt/receipt.json": '{"text": "\\/private\\/var\\/x"}\n'},
         "receipt.json", "with JSON's escaped slash"),
        ("the host's name in receipt.sarif", {"out/receipt/receipt.sarif": dump({"runs": [{"host": host.upper()}]})},
         "receipt.sarif", "$.runs[0].host"),
        ("a path under the opt folder in a key", {"out/fail-before-times.json": dump({"/opt/x": 1})},
         "fail-before-times.json", "(a key)"),
        ("an address beside a manifest's name", {"out/fail-before.json": dump(
            {"filesKept": [{"path": "Package@swift-5.7.swift"}, {"path": "somebody" + "@" + "example.invalid"}]})},
         "fail-before.json", "$.filesKept[1].path"),
    ]
    write({"out/fail-before.json": dump({"filesKept": [{"path": "Package@swift-5.7.swift", "why": "manifest"}],
                                         "tests": {"failWithoutIt": []}})})
    with contextlib.redirect_stdout(io.StringIO()):
        status = keep(layout, patterns=patterns)
    cases.append(("keep: the name of a manifest for one version of Swift is not taken for an address",
                  status == 0 and (layout.kept_rows() / "01" / "fail-before.json").is_file(), f"status {status}",
                  "kept"))
    shutil.rmtree(layout.kept_rows(), ignore_errors=True)
    for name, change, file_name, field in bad:
        write(change)
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            status = keep(layout, patterns=patterns)
        text = printed.getvalue()
        named = any(file_name in line and field in line for line in text.splitlines())
        cases.append((f"keep refuses {name}, naming the file and the field",
                      status == 1 and named and not layout.kept_rows().exists() and host not in text.lower(),
                      f"status {status}, named: {named}, kept: {layout.kept_rows().exists()}",
                      "status 1, named, nothing kept"))
        write({})
    return cases


def self_test():
    script = Path(__file__).resolve()
    results = []
    with tempfile.TemporaryDirectory(prefix="telltale-replay-self-test-") as scratch:
        root = Path(scratch)
        for group in (rule_cases, sheet_cases, tally_cases, lambda: limit_cases(root),
                      lambda: resume_cases(root, script), lambda: keep_cases(root)):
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
