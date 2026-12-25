#!/usr/bin/env python3
"""Step 5 of Phase 4, part one of the harness: asks GitHub, applies the rule of the sample, runs the pilot and the rows,
and keeps what they left.

    python3 experiments/phase4-step5/replay.py ask                  # once; network, `gh` logged in, reads only
    python3 experiments/phase4-step5/replay.py candidates --check   # the rule again, with no network
    python3 experiments/phase4-step5/replay.py clones               # the clones on another machine; network, no login
    python3 experiments/phase4-step5/replay.py setup                # builds the two programs, and records the machine
    python3 experiments/phase4-step5/replay.py self-test
    python3 experiments/phase4-step5/replay.py pilot [--new] [--other-machine]
    python3 experiments/phase4-step5/replay.py sample [--check]
    python3 experiments/phase4-step5/replay.py run
    python3 experiments/phase4-step5/replay.py status
    python3 experiments/phase4-step5/replay.py keep [--unfinished]
    python3 experiments/phase4-step5/replay.py keep --second-runs   # once the owner's answers are committed
    python3 experiments/phase4-step5/replay.py pack
    python3 experiments/phase4-step5/replay.py unpack <archive>

The rules are those of RULES.md beside this file, which is locked: every command first holds the files lock.json names,
and lock.json itself, to their SHA-256, and stops where one differs. What is kept goes to this folder. Clones, builds,
raw outputs and logs go to .work/phase4-step5/, which is not committed. The sheet, the answers and the tallies are not
here: they are the second part's, sort.py. `self-test` runs the cases of both parts.

It uses the harness of step 3 (experiments/phase4-step3/replay.py) as a module, held to its SHA-256, for what is still
right: following a script's processes and ending all of them, writing so that a crash leaves nothing half done, the
scan for what may not be kept, the rule for a second run of fail-before, the record of starts, the lock on the work
folder. What the rules of this step changed is written here.

ask. For each of the four packages: the default branch and its commit, and every merged pull request into it, all pages,
held to GitHub's own totalCount, with number, time of merging, base branch, merge commit, and the numbers of files and
of lines added and removed. No title, text, author, label, comment or name of a head branch is asked for. The REST list
of a pull request's files (name, status, previous name) is asked only for those the rule comes to. Then the clones, by
https, and the rule. It writes github/<name>.json, left-out.json and candidates.json, prints counts and no number of a
pull request, and refuses if one of its files is there.

setup. telltale and checks.sh are of a clone of this checkout at the frozen commit, the mutation tool of a clone at its
pinned commit; both are built with `swift build -c release -j 4`. `--rehearsal` allows another Swift, and takes a built
mutation tool with `--mutator`; it writes a record of another name, which `pilot` and `run` do not read.

pilot. P4 first: the self-test, in a process of its own. Then the rows, by "The pilot". Status 0 if three packages
passed. `run` starts only when everything it rests on is committed and as it was in the pilot; see run_problem(). Where
this file is not the one the sample's pilot was made with, `run` first runs the self-test as P4 does, and starts no row
unless it passes; .work/ and then runs/harness-tests.json have when, with which SHA-256 and what it came to. `run` may be
ended and started again at any time, and goes on where it was. In a terminal that may close:

    nohup python3 experiments/phase4-step5/replay.py run > /dev/null 2>&1 &

keep. A row's folder says of the second run of fail-before that the rule called for one or not, and why, and nothing
else: no output, no verdict, no start of it. The owner opens that folder to read the receipt. `keep --second-runs` puts
its record and its output into second-runs/<NN>/, and when the owner was told of C5 into runs/c5.json. It refuses until
sort.json is committed and as it is at HEAD, and changes no file of a row.

`keep` lets through one kind of absolute path: one that stands in a file the row's pull request changed, before or after,
since that is public text a receipt may quote; runs/scan.json has how often. The end of an image's name, such as
Icon@2x.png, is not taken for an address. `pack` writes two archives, for machines of the one who runs this and for
nobody else: they hold the names of the machines that `keep` looks for, and the raw logs.

What a program started here gets of the environment is an allow-list (PASSED_ON), and git a configuration of its own
with a made-up name. Only `gh`, in `ask`, gets the real environment.

What the harness reads where the rules leave a choice. Each is the reading closest to the words, and is said in the
report:

 1. Files. "1 to 10 changed files as GitHub lists them" is GitHub's count of them, and its list may hold no more than
    10. A list shorter than the count is "could not be compared" also where nothing in it is under Sources/: it is then
    not known whether the pull request is eligible, and it is left out either way.
 2. Under Sources/. A file GitHub lists whose own name (`filename`) begins with "Sources/" at the repository's root and
    ends in ".swift". One that was removed counts, since it is listed by that name. One that was renamed counts by its
    new name alone: moved out of Sources/ it does not count, moved into it it does.
 3. The comparison reads no .gitattributes: the clones have no files checked out, and git no configuration of a user or
    of the system. An attribute can make git take a text file for a binary one, and which attributes were read would
    otherwise depend on what the clone has checked out.
 4. P1. Four jobs, as everywhere. Where the build does not end with status 0, `swift test` is not run, and P1 fails.
 5. P3 fails on the reasons with which a check stops at its run of the project with nothing changed (P3_REASONS): it
    does not build, its tests fail or do not end, or what they reported cannot be read or holds no test. A reason found
    later, by comparing two runs or in the mutation tool's own build, is another. An output that is not there, or a
    reason the table does not have, is unknown.
 6. Where P4 fails, that pilot ends there, since the whole of it is made again. A pilot row in which the harness fails
    three times stops its pilot. Each pilot that was begun is one of the three, whichever machine it was on.
 7. "Run a second time", of the pilot, is checks.sh alone. The first two packages are those of lock.json, and one with
    too few candidates, of which no row is run, is not run twice.
 8. A machine that slept or was suspended while a script ran, or whose clock was set by more than ten seconds then, is a
    run "stopped from outside".
 9. The second run of fail-before is ended by the harness at 20 minutes, and telltale is given no limit of its own, as
    in step 3, so that the two outputs can be the same. It is called for by the rule of step 3 also where the row has no
    receipt, and also where the first output says that its time ran out, where the comparison can only be unknown.
10. A receipt whose count for the stop cannot be read has no outcome, and the run stops there as failed until that is
    looked at. The harness does not guess, and does not start the row again: it has a receipt.
"""
import argparse
import contextlib
import hashlib
import importlib.util
import io
import json
import os
import re
import secrets
import shutil
import signal
import subprocess
import sys
import tarfile
import tempfile
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RELATIVE = "experiments/phase4-step5"
STEP3 = ROOT / "experiments" / "phase4-step3" / "replay.py"
STEP3_SHA256 = "2ac2cfedb6420056a17bcec4048f9e81fb404dd8dc65e6f62418e958fe01be46"
LOCK_SHA256 = "b768eed8de67060cb4098bccd72bdbbea023e37589fa3ef138cef172b856cbb3"
FROZEN_PATHS = ("Package.swift", "Sources", "Tests", "action", ".github", "regression")
MUTATOR_REPOSITORY = "Joseph-Cursio/SwiftMutator"
SWIFT = "6.4.2"

SINCE, BEFORE = "2025-06-08T00:00:00Z", "2026-12-25T00:00:00Z"
MAX_FILES = 10
RANKS = 24                       # how far the rule looks: rank 18, and the six behind it a pilot may need
NOT_THE_SAME = "not the same change"
NOT_COMPARED = "could not be compared"

SOURCE_FILES = ("RULES.md", "SCREENING.md", "SORT_SHEET_TEMPLATE.md", "screen.py", "screening.json", "lock.json")
COMMITTED = ("candidates.json", "pilot.json", "sample.json", "lock.json", "replay.py")
RECEIPT_FILES = ("receipt.md", "receipt.json", "receipt.sarif")
TOOL_OUTPUTS = ("fail-before.json", "mutants.json", *(f"receipt/{name}" for name in RECEIPT_FILES))
OUTPUT_FILES = (("mutants.json", "out/mutants.json"), ("fail-before.json", "out/fail-before.json"),
                ("fail-before-times.json", "out/fail-before-times.json"))
STARTS = 3
SLOW = 446                       # step 3's bound for a runner, in seconds
ASLEEP = 10                      # seconds by which two clocks may part before the machine is taken to have slept


def sha256_of(path):
    digest = hashlib.sha256()
    with open(path, "rb") as read:
        for block in iter(lambda: read.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def load_step3():
    if sha256_of(STEP3) != STEP3_SHA256:
        raise SystemExit("experiments/phase4-step3/replay.py is not the file this harness was made with.")
    before, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec = importlib.util.spec_from_file_location("phase4_step3_replay", STEP3)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = before
    return module


step3 = load_step3()
dump, now, now_precise = step3.dump, step3.now, step3.now_precise
read_json, write_durably, whole_number = step3.read_json, step3.write_durably, step3.whole_number
HarnessFailed = step3.HarnessFailed

CAUSE_ASLEEP = "the machine slept or was suspended, or its clock was set, while the script ran"


class Refused(Exception):
    """A command does not do what it was asked. The text says why, in plain words."""


class CannotGoOn(Exception):
    """The run stops as failed, and the next `run` goes on. The text names no row and no package."""


class Step:
    """Where the step's files are and what a run uses: this checkout's, or stand-ins in the self-test."""

    def __init__(self, root=ROOT, work=None, **other):
        self.root = Path(root)
        self.step = self.root / RELATIVE
        self.work = Path(work) if work else self.root / ".work" / "phase4-step5"
        self.lock_sha256 = LOCK_SHA256
        self.rehearsal = False
        # What a row is given, in seconds.
        self.deadline, self.limit, self.second_limit = 41 * 60, 45 * 60, 20 * 60
        self.p1_limit, self.p2_limit, self.self_test_limit = 10 * 60, 20 * 60, 60 * 60
        # The sample.
        self.pilot_ranks, self.sample_ranks, self.extra_ranks = (1, 18), tuple(range(2, 18)), tuple(range(19, 25))
        self.needed, self.packages_needed, self.stop_at, self.pilots = 18, 3, 10, 3
        self.swift = SWIFT
        self.disk_needed = 15 * 10 ** 9
        # What the machine is asked. The self-test gives others.
        self.environ = os.environ
        self.clocks = clocks
        self.free = lambda: shutil.disk_usage(self.work).free
        self.read_uuid = read_uuid
        self.gh = "gh"
        self.remote = lambda repo: f"https://github.com/{repo}.git"
        self.self_test_command = [sys.executable, str(Path(__file__).resolve()), "self-test"]
        self.keep_awake = True
        self.mutator = None
        # As step 3's functions name them.
        self.kill, self.end_wait, self.read_table, self.interval = os.kill, 60, step3.process_table, \
            step3.SAMPLE_INTERVAL
        for name, value in other.items():
            if not hasattr(self, name):
                raise TypeError(name)
            setattr(self, name, value)
        self.left_file = self.work / "left.json"
        self.scratch = self.work / "scratch"
        self.tool = self.work / "tool"
        self.repos = self.work / "repos"
        self.setup_file = self.work / ("setup-rehearsal.json" if self.rehearsal else "setup.json")
        self.mutator = Path(self.mutator) if self.mutator else self.tool / "SwiftMutator/.build/release/swift-mutator"
        self.telltale = self.tool / "telltale/.build/release/telltale"
        self.checks = self.tool / "telltale/action/checks.sh"
        self.locked = read_json(self.step / "lock.json") or {}

    # From lock.json.
    @property
    def packages(self):
        """The four packages in order, the backup last: [{"repo", "name"}]."""
        packages = self.locked["packages"]
        return [{"repo": repo, "name": repo.split("/")[1]} for repo in (*packages["primary"], *packages["backup"])]

    @property
    def frozen(self):
        return self.locked["tools"]["telltale"]

    @property
    def pinned(self):
        return self.locked["tools"]["SwiftMutator"]

    def clone_of(self, repo):
        return self.repos / repo.split("/")[1]

    # What is kept.
    def kept(self, name):
        return self.step / name

    def say_file(self):
        return self.work / "say.log"


def verify_lock(step):
    """Every file lock.json names, and lock.json, is as it was at the lock; or Refused."""
    path = step.step / "lock.json"
    if not path.is_file() or sha256_of(path) != step.lock_sha256:
        raise Refused("lock.json is not what it was at the lock")
    differ = [name for name, wanted in sorted(step.locked["files"].items())
              if not (step.step / name).is_file() or sha256_of(step.step / name) != wanted]
    if differ:
        raise Refused(f"what was locked is not as it was at the lock: {', '.join(differ)}")


# ------------------------------------------------------------------------------------------------- the machine

PASSED_ON = ("PATH", "HOME", "USER", "LOGNAME", "TMPDIR", "SHELL", "LANG", "LC_ALL", "LC_COLLATE", "LC_CTYPE",
             "LC_MESSAGES", "LC_MONETARY", "LC_NUMERIC", "LC_TIME", "DEVELOPER_DIR", "TOOLCHAINS", "SDKROOT")
GIT_CONFIGURATION = """[user]
\tname = Made Up
\temail = made.up@example.invalid
[core]
\tattributesFile = /dev/null
\texcludesFile = /dev/null
"""


def clocks():
    """(the time of day, a clock that stands still while the machine sleeps), in seconds."""
    awake = getattr(time, "CLOCK_UPTIME_RAW", time.CLOCK_MONOTONIC)
    return time.time(), time.clock_gettime(awake)


def child_environment(step, **more):
    """What a program started here is given: the names of PASSED_ON that are set, four jobs, git's configuration, and
    what is in `more`. No other variable of the shell, so no token and no other TELLTALE_ or GIT_ variable."""
    configuration = step.work / "gitconfig"
    if not configuration.is_file() or configuration.read_text() != GIT_CONFIGURATION:
        write_durably(configuration, GIT_CONFIGURATION)
    given = {name: step.environ[name] for name in PASSED_ON if step.environ.get(name)}
    given.update({"TELLTALE_JOBS": step3.JOBS, "GIT_CONFIG_GLOBAL": str(configuration), "GIT_CONFIG_NOSYSTEM": "1",
                  **more})
    return given


def ask_machine(step, *command, both=False):
    """What a short command says, or None where it cannot be started or fails."""
    try:
        done = subprocess.run(list(command), capture_output=True, text=True, errors="replace", timeout=120,
                              env=child_environment(step), cwd=step.work)
    except (OSError, subprocess.SubprocessError):
        return None
    return (done.stdout + (done.stderr if both else "")).strip() if done.returncode == 0 else None


def git(step, folder, *arguments, check=True):
    """git, with no configuration of the user's or the system's. Its output is text, and a byte that is not UTF-8 is in
    it as \\xNN."""
    environment = child_environment(step, GIT_ATTR_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0")
    done = subprocess.run(["git", "--no-optional-locks", *arguments], cwd=folder, capture_output=True, text=True,
                          encoding="utf-8", errors="backslashreplace", env=environment)
    if check and done.returncode != 0:
        raise step3.GitFailed(f"git {' '.join(arguments[:2])} ended with {done.returncode}: {done.stderr.strip()[-300:]}")
    return done


def swift_version(step):
    """{"version", "said"}: the release `swift --version` names, exactly as it names it, and its own line; or None."""
    said = ask_machine(step, "swift", "--version", both=True) or ""
    found = re.search(r"Apple Swift version (\S+) \([^)\n]*\)", said)
    return {"version": found.group(1), "said": found.group(0)} if found else None


def macos_version(step):
    return {"version": ask_machine(step, "sw_vers", "-productVersion"),
            "build": ask_machine(step, "sw_vers", "-buildVersion")}


def read_uuid():
    done = subprocess.run(["ioreg", "-rd1", "-c", "IOPlatformExpertDevice"], capture_output=True, text=True)
    found = re.search(r'"IOPlatformUUID" = "([^"]+)"', done.stdout)
    return found.group(1) if found else None


def machine_token(step):
    """The first 16 hexadecimal digits of the SHA-256 of a random salt, kept under .work/ alone, and the machine's own
    id, which is never written."""
    path = step.work / "salt"
    if not path.is_file():
        write_durably(path, secrets.token_hex(32) + "\n")
    uuid = step.read_uuid()
    if not uuid:
        raise Refused("the machine's id cannot be read, so that it is this machine could not be shown later")
    return hashlib.sha256((path.read_text().strip() + uuid).encode()).hexdigest()[:16]


def machine_kind(step):
    def number(name):
        said = ask_machine(step, "sysctl", "-n", name) or ""
        return int(said) if said.isdigit() else None
    return {"model": ask_machine(step, "sysctl", "-n", "hw.model"),
            "processor": ask_machine(step, "sysctl", "-n", "machdep.cpu.brand_string"),
            "processors": number("hw.ncpu"), "memoryBytes": number("hw.memsize")}


def note_hosts(step):
    """Adds this machine's names to a file under .work/ that is never kept, so that they are looked for in what is kept
    on another machine too."""
    known = read_json(step.work / "hosts.json") or []
    names = sorted({*known, *step3.host_names()})
    if names != known:
        write_durably(step.work / "hosts.json", dump(names))


def plain_word(step, pattern):
    """Whether a name already occurs, as the scan would find it, in the files under regression/expected/ or Sources/."""
    for folder in ("regression/expected", "Sources"):
        for path in sorted((step.root / folder).rglob("*")):
            if path.is_file():
                text = path.read_text(errors="replace")
                if pattern.search(text) or pattern.search(str(path.relative_to(step.root))):
                    return True
    return False


def scan_patterns(step, hosts=None):
    """(what may not be kept, how many names of a machine are left out as plain words, how many are looked for)."""
    if hosts is None:
        hosts = {*step3.host_names(), *(read_json(step.work / "hosts.json") or [])}
    patterns, dropped = list(step3.PRIVATE), 0
    for name in sorted(hosts):
        pattern = re.compile(r"(?<![A-Za-z0-9])" + re.escape(name) + r"(?![A-Za-z0-9])", re.I)
        if plain_word(step, pattern):
            dropped += 1
        else:
            patterns.append(("the name of a machine", pattern))
    return patterns, dropped, len(patterns) - len(step3.PRIVATE)


# An image's name for a screen of two or three times the points, such as Icon@2x.png, has the form of an address of
# e-mail and is not one: "2x.png" is no domain.
IMAGE_SCALE = re.compile(r"@[23]x(?=(~[a-z]+)?\.(png|jpe?g|gif|pdf|heic|webp)(?![A-Za-z0-9_@.-]))", re.I)
# A path from its first "/", where step 3's scan would take one to start.
PATH_RUN = re.compile(r"(?<![A-Za-z0-9_.%+\-])/[^\s\"'<>|()\[\]{}`,;\u2026]+")


def public_paths(step, project, row):
    """What reads as an absolute path in the files a pull request changed, at its merge commit and at the first parent:
    a line such as `// /path/to/File.swift:10` is of the public repository, and a receipt can show it. A path of this
    machine's home folder or of this checkout is left out, wherever it stands."""
    mine = [one for one in (step.environ.get("HOME"), str(step.root), str(step.work)) if one and one != "/"]
    found = set()
    for commit in (row["mergeCommit"], row["firstParent"]):
        names = git(step, project, "diff", "--no-renames", "--name-only", "-z", row["firstParent"], row["mergeCommit"]).stdout
        for name in filter(None, names.split("\0")):
            text = git(step, project, "show", f"{commit}:{name}", check=False)
            if text.returncode == 0:
                found |= {one for one in PATH_RUN.findall(text.stdout) if step3.ABSOLUTE_PATH.search(one)}
    return sorted(one for one in found if not any(one.startswith(path) for path in mine))


def private_hits(text, name, patterns, public=(), passed=None):
    """step 3's scan of a file's text and name, without the names of images, and without a path, or the beginning of
    one, that is in the public files (public_paths); `passed` is a list that takes those."""
    def let_through(found):
        path = found.group(0)
        if not step3.ABSOLUTE_PATH.search(path) or not any(one.startswith(path) for one in public):
            return path
        if passed is not None:
            passed.append(path)
        return " "
    if public:
        text = PATH_RUN.sub(let_through, text)
    return sorted(step3.private_hits_in_text(IMAGE_SCALE.sub("", text), IMAGE_SCALE.sub("", name), patterns,
                                             as_json=name.endswith((".json", ".sarif"))))


def write_scanned(step, texts):
    """Writes files of this folder, {name: text}, or none of them where one holds what may not be kept."""
    patterns = scan_patterns(step)[0]
    hits = [hit for name, text in texts.items() for hit in private_hits(text, name, patterns)]
    if hits:
        raise Refused("nothing is written, since it would hold what may not be kept: "
                      + "; ".join(f"{hit[0]}, {hit[1]}: {hit[2]}" for hit in hits[:20]))
    for name, text in texts.items():
        write_durably(step.step / name, text)


# ------------------------------------------------------------------------------------------------- the sample's rule

MERGED_FIELDS = ("number", "mergedAt", "baseRefName", "mergeCommit", "changedFiles", "additions", "deletions")
FILE_FIELDS = ("filename", "status", "previous_filename")
BRANCH_QUERY = """query($owner: String!, $name: String!) {
  repository(owner: $owner, name: $name) { defaultBranchRef { name target { oid } } }
}"""
MERGED_QUERY = """query($owner: String!, $name: String!, $base: String!, $after: String) {
  repository(owner: $owner, name: $name) {
    pullRequests(states: MERGED, baseRefName: $base, first: 100, after: $after,
                 orderBy: {field: CREATED_AT, direction: ASC}) {
      totalCount
      pageInfo { hasNextPage endCursor }
      nodes { number mergedAt baseRefName mergeCommit { oid } changedFiles additions deletions }
    }
  }
}"""


def gh(step, *arguments):
    """`gh`, with the real environment. What it says of an error is not repeated: only its status."""
    try:
        done = subprocess.run([step.gh, *arguments], capture_output=True, text=True, env=dict(step.environ))
    except OSError:
        raise Refused("gh could not be started")
    if done.returncode != 0:
        status = re.search(r"HTTP \d{3}", done.stderr)
        raise Refused(f"gh {arguments[0]} {arguments[1]} ended with status {done.returncode}"
                      + (f" ({status.group(0)})" if status else "") + ": nothing is written")
    return done.stdout


def ask_graphql(step, query, repo, **more):
    owner, name = repo.split("/")
    fields = {"query": query, "owner": owner, "name": name, **more}
    said = gh(step, "api", "graphql", *(part for key, value in fields.items() for part in ("-f", f"{key}={value}")))
    return json.loads(said)["data"]["repository"]


def ask_merged(step, repo):
    """What GitHub says of a package, trimmed to what the rule reads: every merged pull request of the default branch,
    held to GitHub's own count."""
    asked = now()
    branch = ask_graphql(step, BRANCH_QUERY, repo)["defaultBranchRef"]
    found, after = {}, None
    while True:
        page = ask_graphql(step, MERGED_QUERY, repo, base=branch["name"], **({"after": after} if after else {}))
        page = page["pullRequests"]
        for one in page["nodes"]:
            found[one["number"]] = {"number": one["number"], "mergedAt": one["mergedAt"],
                                    "baseRefName": one["baseRefName"],
                                    "mergeCommit": (one["mergeCommit"] or {}).get("oid"),
                                    "changedFiles": one["changedFiles"], "additions": one["additions"],
                                    "deletions": one["deletions"]}
        if not page["pageInfo"]["hasNextPage"]:
            break
        after = page["pageInfo"]["endCursor"]
    if len(found) != page["totalCount"]:
        raise Refused(f"{repo}: {len(found)} merged pull requests were received where GitHub counts "
                      f"{page['totalCount']}: nothing is written, ask again")
    return {"package": repo, "asked": asked, "defaultBranch": branch["name"],
            "defaultBranchCommit": branch["target"]["oid"], "totalCount": page["totalCount"],
            "pullRequests": in_order(found.values())}


def ask_files(step, repo, number):
    said = gh(step, "api", "--method", "GET", "--paginate", f"repos/{repo}/pulls/{int(number)}/files?per_page=100",
              "--jq", ".[] | {filename, status, previous_filename}")
    return [{key: one[key] for key in FILE_FIELDS if one.get(key) is not None}
            for one in map(json.loads, said.splitlines())]


def in_order(pulls):
    """By the time of merging, latest first, and where two are the same the higher number first."""
    return sorted(pulls, key=lambda one: (step3.parse_time(one["mergedAt"]), one["number"]), reverse=True)


ESCAPES = {"a": 7, "b": 8, "t": 9, "n": 10, "v": 11, "f": 12, "r": 13, '"': 34, "\\": 92}


def unquoted(name):
    """A file's name as git writes it: as it is, or in quotes with a character escaped as in C."""
    if not (len(name) > 1 and name[0] == name[-1] == '"'):
        return name
    out, at, inside = bytearray(), 0, name[1:-1]
    while at < len(inside):
        if inside[at] != "\\":
            out += inside[at].encode()
            at += 1
        elif inside[at + 1] in ESCAPES:
            out.append(ESCAPES[inside[at + 1]])
            at += 2
        else:
            out.append(int(inside[at + 1:at + 4], 8))
            at += 4
    return out.decode("utf-8", "backslashreplace")


def compared_in_git(step, clone, merge):
    """(first parent, the files that differ, [lines added, lines removed]) of a merge commit, by the two commands of
    "Head and base"; or a text that says why it could not be compared."""
    if not isinstance(merge, str) or not step3.FULL_COMMIT.fullmatch(merge):
        return "GitHub gives no merge commit"
    if git(step, clone, "cat-file", "-e", f"{merge}^{{commit}}", check=False).returncode != 0:
        return "the merge commit is not in the clone"
    parents = git(step, clone, "rev-list", "--parents", "-n", "1", merge).stdout.split()[1:]
    if not parents or git(step, clone, "cat-file", "-e", f"{parents[0]}^{{commit}}", check=False).returncode != 0:
        return "the merge commit's first parent is not in the clone"
    names = git(step, clone, "diff", "--no-renames", "--name-only", parents[0], merge).stdout.split("\n")
    totals = [0, 0]
    for line in git(step, clone, "diff", "--no-ext-diff", "--no-textconv", "-M50%", "--numstat", parents[0],
                    merge).stdout.split("\n"):
        if line:
            for index, count in enumerate(line.split("\t", 2)[:2]):
                totals[index] += 0 if count == "-" else int(count)
    return parents[0], sorted(unquoted(one) for one in names if one), totals


def is_eligible(pull, answer):
    """Whether what GitHub counts of a pull request makes it eligible, before its files are asked for."""
    merged = step3.parse_time(pull["mergedAt"])
    return (pull["baseRefName"] == answer["defaultBranch"]
            and step3.parse_time(SINCE) <= merged < step3.parse_time(BEFORE)
            and 1 <= pull["changedFiles"] <= MAX_FILES)


def has_source(files):
    return any(one["filename"].startswith("Sources/") and one["filename"].endswith(".swift") for one in files)


def apply_rule(step, answers, fetch=None):
    """"The sample" and "Head and base", for each package as far as rank 24. answers: package -> what GitHub answered.
    fetch(package, number) gives the files of a pull request whose files are not in its answer, and they are put there;
    without it such a pull request is an error. Returns (package -> its candidates by rank, those left out, package ->
    how many eligible were looked at)."""
    candidates, left_out, looked = {}, [], {}
    for repo in (one["repo"] for one in step.packages):
        answer = answers[repo]
        candidates[repo], looked[repo] = [], 0
        for pull in in_order(answer["pullRequests"]):
            if len(candidates[repo]) == RANKS:
                break
            if not is_eligible(pull, answer):
                continue
            if pull.get("files") is None:
                if fetch is None:
                    raise Refused(f"{repo}: the kept answer has no list of files for a pull request the rule comes to")
                pull["files"] = fetch(repo, pull["number"])
            files = pull["files"]
            short = len(files) < pull["changedFiles"]
            if len(files) > MAX_FILES or not (short or has_source(files)):
                continue
            looked[repo] += 1
            entry = {"package": repo, "pullRequest": pull["number"], "merged": pull["mergedAt"],
                     "mergeCommit": pull["mergeCommit"], "firstParent": None}
            seen = ("GitHub's list of files is shorter than its count" if short
                    else compared_in_git(step, step.clone_of(repo), pull["mergeCommit"]))
            if isinstance(seen, str):
                left_out.append({**entry, "reason": NOT_COMPARED, "why": seen})
                continue
            entry["firstParent"], paths, totals = seen
            listed, given = step3.github_paths(files), [pull["additions"], pull["deletions"]]
            differ = {}
            if set(paths) != listed:
                differ["paths"] = {"onlyInGit": sorted(set(paths) - listed),
                                   "onlyOnGitHub": sorted(listed - set(paths))}
            if totals != given:
                differ["totals"] = {"git": totals, "gitHub": given}
            if differ:
                left_out.append({**entry, "reason": NOT_THE_SAME, "differ": differ})
                continue
            candidates[repo].append({"rank": len(candidates[repo]) + 1,
                                     **{key: value for key, value in entry.items() if key != "package"},
                                     "changedFiles": pull["changedFiles"]})
    return candidates, left_out, looked


def render_rule(step, answers, candidates, left_out, looked):
    """{name: text} of candidates.json, left-out.json and github/<name>.json."""
    made, texts = max(answer["asked"] for answer in answers.values()), {}
    for one in step.packages:
        answer = answers[one["repo"]]
        pulls = [{key: pull[key] for key in MERGED_FIELDS}
                 | ({"files": [{key: file[key] for key in FILE_FIELDS if key in file} for file in pull["files"]]}
                    if pull.get("files") is not None else {}) for pull in in_order(answer["pullRequests"])]
        texts[f"github/{one['name']}.json"] = dump({
            **{key: answer[key] for key in ("package", "asked", "defaultBranch", "defaultBranchCommit", "totalCount")},
            "pullRequests": pulls})
    texts["left-out.json"] = dump({"made": made, "rule": f"{RELATIVE}/RULES.md, Head and base", "leftOut": left_out})
    packages = []
    for repo in (one["repo"] for one in step.packages):
        mine = [one for one in left_out if one["package"] == repo]
        packages.append({
            "package": repo, "merged": answers[repo]["totalCount"], "eligibleLookedAt": looked[repo],
            "leftOut": {reason: sum(one["reason"] == reason for one in mine) for reason in (NOT_THE_SAME, NOT_COMPARED)},
            "remain": len(candidates[repo]), "candidates": candidates[repo]})
    texts["candidates.json"] = dump({"made": made, "rule": f"{RELATIVE}/RULES.md, The sample, to rank {RANKS}",
                                     "packages": packages})
    return texts


def describe_candidates(step, text):
    """The counts of candidates.json, and no number of a pull request."""
    return [f"{one['package']}: {one['merged']} merged, {one['eligibleLookedAt']} eligible looked at, left out: "
            f"{one['leftOut'][NOT_THE_SAME]} {NOT_THE_SAME}, {one['leftOut'][NOT_COMPARED]} {NOT_COMPARED}; "
            f"{one['remain']} remain ({step.needed} needed)" for one in json.loads(text)["packages"]]


def clone_public(step, repo):
    """A clone of a public repository with no file checked out, put in place once it is whole."""
    final = step.clone_of(repo)
    partial = final.with_name(final.name + ".partial")
    remove(partial)
    partial.parent.mkdir(parents=True, exist_ok=True)
    git(step, partial.parent, "clone", "--quiet", "--no-checkout", step.remote(repo), str(partial))
    remove(final)
    os.rename(partial, final)


def ask(step):
    names = [f"github/{one['name']}.json" for one in step.packages] + ["left-out.json", "candidates.json"]
    there = [name for name in names if step.kept(name).exists()]
    if there:
        raise Refused(f"GitHub is asked once, and its answers are there: {', '.join(there)}")
    answers = {}
    for one in step.packages:
        answers[one["repo"]] = ask_merged(step, one["repo"])
    for one in step.packages:
        clone_public(step, one["repo"])
    found = apply_rule(step, answers, lambda repo, number: ask_files(step, repo, number))
    texts = render_rule(step, answers, *found)
    for name in names:              # what was answered is not lost where the scan then refuses it
        write_durably(step.work / "asked" / name, texts[name])
    write_scanned(step, {name: texts[name] for name in names})      # candidates.json last: with it, all are there
    print("\n".join(describe_candidates(step, texts["candidates.json"])))
    return 0


def kept_answers(step):
    answers = {}
    for one in step.packages:
        answers[one["repo"]] = read_json(step.kept(f"github/{one['name']}.json"))
        if not isinstance(answers[one["repo"]], dict):
            raise Refused(f"github/{one['name']}.json is not there or cannot be read")
    return answers


def candidates_check(step):
    answers = kept_answers(step)
    texts = render_rule(step, answers, *apply_rule(step, answers))
    same = 0
    for name, text in texts.items():
        alike = step.kept(name).is_file() and step.kept(name).read_bytes() == text.encode()
        same += alike
        print(f"{name}: {'the same, byte for byte' if alike else 'NOT what the rule gives'}")
    print(f"{same} of {len(texts)} files are what the rule gives with no network.")
    return 0 if same == len(texts) else 1


def read_candidates(step):
    """package -> its candidates, by rank."""
    data = read_json(step.kept("candidates.json"))
    if not isinstance(data, dict):
        raise Refused("candidates.json is not there or cannot be read: `ask` makes it")
    return {one["package"]: one["candidates"] for one in data["packages"]}


def missing_commits(step, candidates):
    """How many of the commits candidates.json names are not in the clones, by package."""
    missing = {}
    for repo, ranked in candidates.items():
        wanted = [commit for one in ranked for commit in (one["mergeCommit"], one["firstParent"])]
        clone = step.clone_of(repo)
        missing[repo] = len(wanted) if not clone.is_dir() else sum(
            git(step, clone, "cat-file", "-e", f"{commit}^{{commit}}", check=False).returncode != 0 for commit in wanted)
    return {repo: count for repo, count in missing.items() if count or not step.clone_of(repo).is_dir()}


def clones(step):
    candidates = read_candidates(step)
    for repo in missing_commits(step, candidates):
        clone_public(step, repo)
        print(f"{repo}: cloned", flush=True)
    missing = missing_commits(step, candidates)
    for repo, count in missing.items():
        print(f"{repo}: {count} commits that candidates.json names are not in the clone")
    if not missing:
        print(f"The clones of {len(candidates)} packages hold every commit candidates.json names.")
    return 1 if missing else 0


# ------------------------------------------------------------------------------------------------- the two programs

def remove(path):
    """Removes a folder or a file, also where something in it may not be read or written; what still cannot be removed
    is moved aside, so that what is made at the path next is new."""
    path = Path(path)
    if not os.path.lexists(path):
        return
    if path.is_symlink() or not path.is_dir():
        path.unlink()
        return
    shutil.rmtree(path, ignore_errors=True)
    if path.exists():
        for folder, _, _ in os.walk(path):
            with contextlib.suppress(OSError):
                os.chflags(folder, 0)
                os.chmod(folder, 0o700)
        subprocess.run(["chflags", "-R", "nouchg", str(path)], capture_output=True)
        subprocess.run(["chmod", "-R", "u+rwX", str(path)], capture_output=True)
        shutil.rmtree(path, ignore_errors=True)
    if path.exists():
        os.rename(path, path.with_name(f"{path.name}-left-{time.time_ns()}"))


def program_record(step, program, checkout):
    """The SHA-256 of a built program, and the commit and the changed tracked files of the checkout it was built in."""
    if not Path(program).is_file():
        raise Refused(f"{Path(program).name} is not there: `setup` builds it")
    differ = git(step, checkout, "diff", "--name-only", "--no-renames", "-z", "HEAD").stdout.split("\0")
    return {"sha256": sha256_of(program), "commit": git(step, checkout, "rev-parse", "HEAD").stdout.strip(),
            "trackedFilesThatDiffer": sorted(one for one in differ if one)}


def program_records(step):
    mutator_checkout = step.mutator.parents[2] if step.mutator.parent.name == "release" else step.tool / "SwiftMutator"
    return {"telltale": program_record(step, step.telltale, step.tool / "telltale"),
            "swiftMutator": program_record(step, step.mutator, mutator_checkout)}


def programs_problem(step, records):
    """Why the two programs are not the frozen ones, or None."""
    for name, commit in (("telltale", step.frozen), ("swiftMutator", step.pinned)):
        if records[name]["commit"] != commit:
            return f"{name} is not built from the commit that lock.json names"
        others = set(records[name]["trackedFilesThatDiffer"]) - {"Package.resolved"}
        if others:
            return f"tracked files of {name}'s checkout differ from its commit: {', '.join(sorted(others)[:10])}"
    return None


def machine_record(step):
    """What each row records of the machine it is run on: its token, the line `swift --version` gives, and the macOS."""
    return {"token": machine_token(step), "swift": (swift_version(step) or {}).get("said"), "macOS": macos_version(step)}


def machine_of(setup_record):
    """The same of a record of `setup`."""
    return {"token": setup_record["machineToken"], "swift": setup_record["swift"]["said"], "macOS": setup_record["macOS"]}


def have_jq(step):
    return shutil.which("jq", path=step.environ.get("PATH", "")) is not None


def setup(step, rehearsal=False, mutator=None):
    if step.rehearsal != rehearsal:
        step = Step(step.root, step.work, **{key: getattr(step, key) for key in (
            "lock_sha256", "environ", "read_uuid", "remote", "end_wait", "interval")}, rehearsal=rehearsal, mutator=mutator)
    lock = take_lock(step)
    try:
        if any((step.work / "rows").glob("*")) and not rehearsal:
            raise Refused("rows were started with the programs that are there, and they are not built again")
        swift = swift_version(step)
        if swift is None or (swift["version"] != step.swift and not rehearsal):
            raise Refused(f"`swift --version` says {swift['version'] if swift else 'nothing that can be read'}, and the "
                          f"rules ask for {step.swift}")
        if not have_jq(step):
            raise Refused("jq is not on PATH, and tests of a package that was screened ask for it")
        made = [("telltale", str(step.root), step.frozen, "telltale")]
        if mutator is None:
            made.append(("SwiftMutator", step.remote(MUTATOR_REPOSITORY), step.pinned, "swift-mutator"))
        for name, source, commit, product in made:
            checkout, log = step.tool / name, step.work / "setup"
            log.mkdir(parents=True, exist_ok=True)
            remove(checkout)
            checkout.parent.mkdir(parents=True, exist_ok=True)
            git(step, checkout.parent, "clone", "--quiet", "--no-checkout", "--no-hardlinks", source, str(checkout))
            git(step, checkout, "checkout", "--quiet", "--detach", commit)
            print(f"Building {product} at {commit[:9]}", flush=True)
            ran = run_watched(step, ["swift", "build", "-c", "release", "-j", "4", "--product", product], checkout, 3600,
                              log / f"{product}.log", log / f"{product}.err")
            if ran["status"] != 0:
                raise Refused(f"{product} did not build (status {ran['status']}); its logs are in .work/phase4-step5/setup")
        records = program_records(step)
        problem = programs_problem(step, records)
        if problem:
            raise Refused(problem)
        xcode = ask_machine(step, "xcodebuild", "-version")
        record = {"made": now(), "rehearsal": rehearsal, "swift": swift, "macOS": macos_version(step),
                  "xcode": xcode.splitlines() if xcode else None, "sdk": ask_machine(step, "xcrun", "--show-sdk-version"),
                  "machine": machine_kind(step), "machineToken": machine_token(step), "programs": records}
        note_hosts(step)
        write_durably(step.setup_file, dump(record))
    finally:
        lock.close()
    print(f"Swift {swift['version']}, macOS {record['macOS']['version']} ({record['macOS']['build']}), "
          f"{(record['xcode'] or ['no Xcode'])[0]}, {record['machine']['model']}, {record['machine']['processor']}")
    for name, one in records.items():
        print(f"{name}: SHA-256 {one['sha256']}, commit {one['commit']}, tracked files that differ: "
              f"{', '.join(one['trackedFilesThatDiffer']) or 'none'}")
    if rehearsal:
        print("This is for a rehearsal alone: `pilot` and `run` do not use it.")
    return 0


def read_setup(step):
    record = read_json(step.setup_file)
    if not isinstance(record, dict):
        raise Refused("the setup has not been made on this machine: run `setup` first")
    if record.get("rehearsal") is not step.rehearsal:
        raise Refused("the setup that is there is a rehearsal's, and nothing that counts is made with it")
    return record


def machine_problem(step, setup_record):
    """Why this is not the machine, the Swift, the macOS or the programs of a record of `setup`, or None."""
    if swift_version(step) != setup_record["swift"]:
        return "the Swift on PATH is not the one of the setup"
    if macos_version(step) != setup_record["macOS"]:
        return "the macOS is not the one of the setup"
    if machine_token(step) != setup_record["machineToken"]:
        return "this is not the machine of the setup"
    if program_records(step) != setup_record["programs"]:
        return "the two programs are not those of the setup, by their checksums and checkouts"
    if not have_jq(step):
        return "jq is not on PATH"
    return None


# ------------------------------------------------------------------------------------------------- one script

def run_watched(step, command, cwd, limit, stdout_log, stderr_log, marks=(), started=None, **more):
    """step 3's run_limited, with the environment of child_environment and nothing else, and with how far the two clocks
    parted while it ran. The command is started through `env -i`, which becomes it, so that its process is the same."""
    given = child_environment(step, **more)
    before = step.clocks()
    ran = step3.run_limited(["/usr/bin/env", "-i", *(f"{name}={value}" for name, value in given.items()), *command],
                            cwd, limit, stdout_log, stderr_log, started, marks, step.kill, step.end_wait,
                            step.read_table, step.interval)
    after = step.clocks()
    ran["asleep"] = round((after[0] - before[0]) - (after[1] - before[1]), 3)
    ran["environment"] = sorted(given)
    return ran


def stand_by(step, ran, row, what):
    """Raises HarnessFailed where what a script came to does not stand: its processes could not be seen or ended, a
    signal ended it that the harness did not send, or the machine slept."""
    step3.harness_problem(ran, step, row, what)
    if abs(ran["asleep"]) > ASLEEP:
        raise HarnessFailed(CAUSE_ASLEEP)


def note_error(step, text):
    """What went wrong, in full, for .work/ alone: it can name a row."""
    step.work.mkdir(parents=True, exist_ok=True)
    with open(step.work / "errors.log", "a") as written:
        written.write(f"{now()} {text}\n")


def make_clone(step, row, project):
    """A new clone at the head, detached, from the clone under .work/, with the base in its history."""
    source, merge, parent = step.clone_of(row["package"]), row["mergeCommit"], row["firstParent"]
    remove(step.scratch)
    step.scratch.mkdir(parents=True)
    try:
        git(step, step.scratch, "clone", "--quiet", "--no-checkout", "--no-hardlinks", str(source), str(project))
        git(step, project, "fetch", "--quiet", "--no-tags", "origin", "+refs/remotes/origin/*:refs/remotes/source/*")
        git(step, project, "checkout", "--quiet", "--detach", merge)
        head = git(step, project, "rev-parse", "HEAD").stdout.strip()
        first = git(step, project, "rev-parse", f"{merge}^1").stdout.strip()
        status = git(step, project, "status", "--porcelain").stdout
        if head != merge or first != parent or status:
            raise step3.GitFailed("the clone is not the merge commit with its first parent and nothing changed")
    except (step3.GitFailed, OSError) as why:
        note_error(step, f"{step3.label(row)}: no clone: {why}")
        raise HarnessFailed(step3.CAUSE_CLONE)


NOTE_OF_LOGS = "Not all logs are kept: "

# What a check gives as its reason where its time ran out, whole (Sources/TelltaleCore/TimeLimit.swift, `reason`). The
# output can still hold counts from before the limit: FailBefore.swift overwrites result, reason and buildErrors alone.
TIME_OVER = (
    re.compile(r"the time limit of \d+ s for this check was reached while .+, so the check ended there", re.S),
    re.compile(r"no time was left for this check, whose time limit was \d+ s, so nothing was built and no test was run"),
)


def time_over(reason):
    return isinstance(reason, str) and any(form.fullmatch(reason) for form in TIME_OVER)


class Unread(Exception):
    """A receipt is there, and its receipt.json does not say what is read from it."""


def read_receipt(folder):
    """(the checks whose time ran out [(name, reason)], how many small changes no test noticed), by receipt.json. The
    second is `survived` and `notReached` together, which are 0 where the check judged nothing: the receipt then lists
    none. Raises Unread where one of these cannot be read."""
    receipt = read_json(folder / "receipt.json")
    if not isinstance(receipt, dict):
        raise Unread("receipt.json cannot be read")
    without, each = receipt.get("withoutTheChange"), receipt.get("withEachLineChanged")
    if not isinstance(without, dict) or not isinstance(each, dict):
        raise Unread("receipt.json does not hold both checks")
    if not isinstance(without.get("result"), str) or not isinstance(each.get("judged"), bool):
        raise Unread("receipt.json does not say what a check came to")
    ran_out = []
    if without["result"] == "notDeterminable" and time_over(without.get("reason")):
        ran_out.append(("fail-before", without["reason"]))
    if each["judged"] is False and time_over(each.get("reason")):
        ran_out.append(("mutants", each["reason"]))
    counts = each.get("mutants") if isinstance(each.get("mutants"), dict) else {}
    survived, not_reached = counts.get("survived"), counts.get("notReached")
    if not (whole_number(survived) and whole_number(not_reached) and survived >= 0 and not_reached >= 0):
        raise Unread("receipt.json gives no counts of the small changes no test noticed")
    return ran_out, survived + not_reached


def last_lines(lines):
    """(the script's last line that is not blank, the last one before the note that not all logs are kept, where that
    note is last, or None)."""
    said = [text.strip() for _, text in lines if text.strip()]
    if said and said[-1].startswith(NOTE_OF_LOGS):
        return said[-1], next((one for one in reversed(said) if not one.startswith(NOTE_OF_LOGS)), None)
    return (said[-1] if said else None), None


def outcome_of(status, at_limit, lines, receipt_folder, minutes=45):
    """"The outcome of a row", O1 to O4: {"outcome", "reason", "outOfTime", "unnoticed"}. A receipt is status 0 and a
    receipt.md that is not empty; ended at the limit is O3 whatever files are there. Raises Unread."""
    found = {"outcome": None, "reason": None, "outOfTime": [], "unnoticed": None}
    if at_limit:
        return {**found, "outcome": "O3", "reason": f"ended at {minutes} minutes"}
    if not (step3.same_value(status, 0) and step3.receipt_md_holds(receipt_folder / "receipt.md")):
        return {**found, "outcome": "O4", "reason": step3.status_reason(status, last_lines(lines)[0])}
    ran_out, unnoticed = read_receipt(receipt_folder)
    return {"outcome": "O2" if ran_out else "O1", "reason": "; ".join(f"{name}: {why}" for name, why in ran_out) or None,
            "outOfTime": [name for name, _ in ran_out], "unnoticed": unnoticed}


def check_seconds(lines):
    """How long each part of the script took, by when its lines came: fail-before first, then mutants (step 4)."""
    def at(match):
        return next((seconds for seconds, text in lines if match(text)), None)
    fail_before, mutants = at(step3.FAIL_BEFORE_LINE.match), at(step3.MUTANTS_LINE.match)
    receipt = at(lambda text: text == step3.RECEIPT_LINE)

    def between(later, earlier):
        return round(later - earlier, 3) if None not in (later, earlier) else None
    return {"failBefore": fail_before, "mutants": between(mutants, fail_before), "receipt": between(receipt, mutants)}


def tool_started_a_build(*folders):
    """Whether the mutation tool was started for a build, by run.log in the folder of an attempt. telltale starts the
    tool twice: `mutate-without-running`, which lists and builds nothing, writes plan.log, and `run-without-mutating`,
    which first builds the copy and runs its tests, writes run.log (MutantsRun.swift, `list` and `runPlan`). The file is
    opened as the tool is started (Shell.swift, `run`), and not where no time was left. It is looked for in the work
    folder itself and in the logs checks.sh keeps, logs/mutants/attempt-<n>/run.log."""
    return any(path.is_file() for folder in folders for path in Path(folder).glob("attempt-*/run.log"))


def run_checks(step, row, folder, holder, counted):
    """checks.sh of the frozen commit on one pull request, from nothing: a row's script, and the pilot's P2 and P3. The
    outcome and its files are on the disk before it returns. counted: whether what the receipt lists is recorded, which
    it is not for a pilot row."""
    remove(folder)
    (folder / "out").mkdir(parents=True)
    begin = time.monotonic()
    project = step.scratch / "project"
    make_clone(step, row, project)
    result = {**{key: row[key] for key in ("row", "pilot", "rank", *step3.IDENTITY) if key in row},
              "head": step.head_now, "harness": step.harness_now, "programs": step.programs_now,
              "machine": step.machine_now, "scriptStarted": now_precise(), "deadline": int(step.clocks()[0]) + step.deadline}
    command = ["bash", str(step.checks), str(step.telltale), str(step.mutator), str(project), row["firstParent"],
               str(step.scratch / "no-configuration.json"), str(folder / "out"), str(step.scratch / "work")]
    ran = run_watched(step, command, step.scratch, step.limit, folder / "script.out", folder / "script.err",
                      (folder, step.scratch), TELLTALE_DEADLINE=str(result["deadline"]))
    stand_by(step, ran, row, "the checks")
    out = folder / "out"
    result.update({key: ran[key] for key in ("status", "endedAtLimit", "seconds", "processesEnded", "asleep",
                                             "environment")})
    result["lastLine"], result["lineBeforeTheNote"] = last_lines(ran["lines"])
    result["checkSeconds"] = check_seconds(ran["lines"])
    result["toolStartedABuild"] = tool_started_a_build(step.scratch / "work" / "mutants", out / "logs" / "mutants")
    try:
        found = outcome_of(ran["status"], ran["endedAtLimit"], ran["lines"], out / "receipt", step.limit // 60)
    except Unread as why:
        found = {"outcome": None, "reason": None, "outOfTime": None, "unnoticed": None, "unread": str(why)}
    if counted:
        rule = step3.second_run_rule(read_json(out / "fail-before.json"))
        result.update({**found, "secondRule": rule, "second": {"state": "to be made"} if rule["runsAgain"] else None})
        result["listsUnnoticed"] = None if found["unnoticed"] is None else found["unnoticed"] >= 1
        result["publicPaths"] = public_paths(step, project, row)
    else:
        result.update({key: value for key, value in found.items() if key != "unnoticed"})
    result["ended"] = now_precise()
    result["harnessSeconds"] = round(time.monotonic() - begin, 3)
    step3.make_durable(folder)
    write_durably(folder / "result.json", dump(result))
    holder["strangers"] = ran["strangers"]
    remove(step.scratch)
    return result["outcome"] or "unread"


# ------------------------------------------------------------------------------------------------- the second run

FLAKE_FIELDS = ("failWithoutIt", "withTheChange", "passedWithTheChange")


def readable_fail_before(output):
    """An output of fail-before the comparison can read: its result, and the three fields of tests, each of its kind."""
    if not isinstance(output, dict) or not isinstance(output.get("result"), str):
        return False
    tests = output.get("tests")
    return (isinstance(tests, dict) and step3.names_of_tests(tests.get("failWithoutIt")) is not None
            and step3.counts_of_tests(tests)[0] is not None)


def compare_runs(first, second, second_at_limit):
    """"A test that fails by chance": (unknown, a flake, a disagreement or the same, the first that holds; why)."""
    for output, which in ((first, "first"), (second, "second")):
        if not readable_fail_before(output):
            return "unknown", f"the {which} output is missing or cannot be read"
        if output["result"] == "notDeterminable" and time_over(output.get("reason")):
            return "unknown", f"the {which} output says that its time ran out"
    if second_at_limit:
        return "unknown", "the second run was ended by its limit"
    tests, others = first["tests"], second["tests"]
    differ = [name for name in FLAKE_FIELDS if tests[name] != others[name]]
    judged = {"testsNotice", "noTestNotices"}
    if first["result"] in judged and second["result"] in judged and (first["result"] != second["result"] or differ):
        return "a flake", "both runs judged, and " + ", ".join(
            (["result"] if first["result"] != second["result"] else []) + differ) + " differ"
    if tests["withTheChange"] == others["withTheChange"] > 0 and "passedWithTheChange" in differ:
        return "a flake", "as many tests with the change in both, and not as many passed"
    if first["result"] != second["result"] or tests != others:
        return "a disagreement", "result or tests differ otherwise"
    return "the same", "neither result nor tests differ"


def run_second(step, row, folder, result, holder):
    """Fail-before a second time, alone, in a new clone and a new work folder, ended at its limit."""
    second_folder = folder / "second"
    remove(second_folder)
    second_folder.mkdir()
    started = now_precise()
    project = step.scratch / "project"
    make_clone(step, row, project)
    output = second_folder / "fail-before.json"
    ran = run_watched(step, [str(step.telltale), "fail-before", "--base", row["firstParent"], "--project", str(project),
                             "--work", str(step.scratch / "second-work"), "--out", str(output), "--times",
                             str(second_folder / "fail-before-times.json")],
                      step.scratch, step.second_limit, second_folder / "log.txt", second_folder / "errors.txt",
                      (folder, step.scratch))
    stand_by(step, ran, row, "fail-before a second time")
    first_file = folder / "out" / "fail-before.json"
    first, second = read_json(first_file), read_json(output)
    verdict, why = compare_runs(first, second, ran["endedAtLimit"])
    both = first_file.is_file() and output.is_file()
    result["second"] = {
        "state": "made", "started": started, "machine": step.machine_now, "programs": step.programs_now,
        "status": ran["status"], "endedAtLimit": ran["endedAtLimit"], "seconds": ran["seconds"], "asleep": ran["asleep"], "verdict": verdict, "why": why,
        "sameBytes": first_file.read_bytes() == output.read_bytes() if both else None,
        "otherFieldsThatDiffer": sorted(key for key in {*first, *second} - {"result", "tests"}
                                        if first.get(key) != second.get(key))
        if isinstance(first, dict) and isinstance(second, dict) else None,
        "ended": now_precise()}
    step3.make_durable(second_folder)
    write_durably(folder / "result.json", dump(result))
    holder["strangers"] = ran["strangers"]
    remove(step.scratch)
    return verdict


# ------------------------------------------------------------------------------------------------- starts

PART_CHECKS, PART_SECOND, PART_P1 = "the checks", "fail-before a second time", "P1"


def failed_starts(starts, key, number, parts):
    """The starts of a row, in the parts named, that gave no outcome."""
    return [one for one in step3.read_list(starts, "the record of starts")
            if one.get(key) == number and one["part"] in parts and one["outcome"] is None]


def settle_starts(starts, key, number, part, begun, outcome):
    """A start whose outcome was written, where the machine went down before the record of starts said so."""
    entries = step3.read_list(starts, "the record of starts")
    if entries and begun and outcome:
        last = entries[-1]
        if last.get(key) == number and last["part"] == part and last["outcome"] is None and last["started"] <= begun:
            step3.end_start(starts, len(entries) - 1, outcome=outcome)


def alive(records, table):
    return [pid for pid, start in records if step3.start_of(table, pid) == start]


def before_a_start(step, setup_record, folder):
    """Raises CannotGoOn where nothing may be started: too little disk, other programs than the setup's, another
    machine, Swift or macOS, or a process of an earlier start, which is given some seconds to end. No start is spent on
    it."""
    if step.free() < step.disk_needed:
        raise CannotGoOn(f"less than {step.disk_needed // 10 ** 9} GB of the disk are free")
    step.programs_now = program_records(step)
    if step.programs_now != setup_record["programs"]:
        raise CannotGoOn("the two programs are not those of the setup, by their checksums and checkouts")
    step.machine_now = machine_record(step)
    if step.machine_now != machine_of(setup_record):
        raise CannotGoOn("the machine, its Swift or its macOS is not the one of the setup")
    until = time.monotonic() + step.end_wait
    while True:
        try:
            table = step.read_table()
            recorded = [(one["pid"], one["start"]) for one in step3.read_list(step.left_file, "the record of processes left")]
        except step3.TableUnreadable:
            raise CannotGoOn("the processes could not be seen, so whether one of an earlier start is left is not known")
        except step3.LeftRunning as why:
            raise CannotGoOn(str(why))
        naming = {pid for pid, one in table.items() if step3.names_a_folder(one[3], (step.scratch, folder))}
        if not (alive(recorded, table) or naming - step3.own_line(table)):
            return
        if time.monotonic() > until:
            note_error(step, f"left: {sorted(naming)} {alive(recorded, table)}")
            raise CannotGoOn("a process of an earlier start is still there; its number is in .work/phase4-step5/errors.log")
        time.sleep(min(1, step.interval))


def heed_strangers(step, holder, of):
    """A process that is not the script's and names its folders: the outcome stands, and nothing more is started while
    it is there."""
    records = holder.get("strangers") or []
    until = time.monotonic() + step.end_wait
    while records:
        try:
            if not alive(records, step.read_table()):
                return
        except step3.TableUnreadable:
            pass
        if time.monotonic() > until:
            step3.record_left(step.left_file, records, of, "not the script's")
            raise CannotGoOn("a process that is not the script's names the folders of a start")
        time.sleep(min(1, step.interval))


@contextlib.contextmanager
def heeding_signals():
    """The first signal that asks this process to end is raised as KeyboardInterrupt, and those behind it are ignored,
    so that what was started is ended. A signal that was ignored at the start, as nohup does, stays so."""
    names = (signal.SIGTERM, signal.SIGHUP, signal.SIGINT)
    before = {one: signal.getsignal(one) for one in names}

    def once(signum, frame):
        for one in names:
            signal.signal(one, signal.SIG_IGN)
        raise KeyboardInterrupt(f"signal {signum}")
    for one, handler in before.items():
        if handler is not signal.SIG_IGN:
            signal.signal(one, once)
    try:
        yield
    finally:
        for one, handler in before.items():
            signal.signal(one, handler if handler is not None else signal.SIG_DFL)


def stay_awake(step):
    """Keeps the Mac awake as long as this process is there."""
    if step.keep_awake and shutil.which("caffeinate"):
        subprocess.Popen(["caffeinate", "-i", "-m", "-s", "-w", str(os.getpid())], stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)


def take_lock(step):
    lock = step3.take_lock(step)
    if lock is None:
        raise Refused("another command holds .work/phase4-step5/lock")
    return lock


def note_versions(step):
    """What every result records: this checkout's HEAD, this file's SHA-256, the two programs and the machine. The last
    two are taken again before each start; an O5 whose third start was in an earlier process has them from here."""
    step.head_now = git(step, step.root, "rev-parse", "HEAD").stdout.strip()
    step.harness_now = sha256_of(Path(__file__).resolve())
    step.programs_now, step.machine_now = program_records(step), machine_record(step)
    note_hosts(step)


# ------------------------------------------------------------------------------------------------- the pilot's gates

UNCHANGED, OTHER = "the project with nothing changed", "another reason"

# P3: every reason telltale at the frozen commit gives for judging nothing: the file, the words of its source (a "…"
# stands for what is not looked at between two pieces), which of the two it is, and the reason as a pattern, held to
# the whole text. Those of UNCHANGED are the guards directly behind a check's own run of the project with nothing
# changed: FailBefore.swift between `let withRun` and "What to undo, again", MutantsRun.swift between `let baselineRun`
# and `report.baseline =`. The words are held to the source by the self-test.
FB, MR, CO, GI, TF, SH, TL = ("FailBefore.swift", "MutantsRun.swift", "Compose.swift", "Git.swift", "ToolFiles.swift",
                              "Shell.swift", "TimeLimit.swift")
P3_REASONS = [
    # The time limit, in both checks. P2 fails on it, and P3 does not.
    (TL, "the time limit of … s for this check was reached while …, so the check ended there", OTHER, TIME_OVER[0].pattern),
    (TL, "no time was left for this check, whose time limit was … s, so nothing was built and no test was run", OTHER,
     TIME_OVER[1].pattern),
    # fail-before, at its run with the change, which is the project as it is.
    (FB, "with the change, the tests did not finish in … s", UNCHANGED, r"with the change, the tests did not finish in \d+ s"),
    (FB, "with the change, the project does not build or its tests do not pass (swift test ended with status …)", UNCHANGED,
     r"with the change, the project does not build or its tests do not pass \(swift test ended with status \d+\)"),
    (FB, "with the change, the report of …'s tests cannot be read: …", UNCHANGED,
     r"with the change, the report of .+'s tests cannot be read: .+"),
    (FB, "with the change, the test runner's reports hold no test", UNCHANGED,
     r"with the change, the test runner's reports hold no test"),
    # The same words in both checks, each at its run of the project with nothing changed.
    (FB, "the project was not built in the folder this run made for it", UNCHANGED,
     r"the project was not built in the folder this run made for it"),
    # fail-before, before that run or behind it.
    (FB, "the change alters the files to undo in blank and comment lines alone, so nothing was built and no test was run",
     OTHER, r"the change alters the files to undo in blank and comment lines alone, so nothing was built and no test was run"),
    (FB, "the change touches no file but tests…, so there is nothing to undo", OTHER,
     r"the change touches no file but tests( and manifests|, manifests and files that are no target's), so there is "
     r"nothing to undo"),
    (FB, "something is where the test runner's report is to be written and cannot be removed, so that a report found there ",
     OTHER, r"something is where the test runner's report is to be written and cannot be removed, so that a report found "
            r"there could be an old one"),
    (FB, "the change touches a submodule, …, which is not supported", OTHER,
     r"the change touches a submodule, .+, which is not supported"),
    (FB, "the package has a target at its root, and … is no target's source or resource as the package is now, so ", OTHER,
     r"the package has a target at its root, and .+ is no target's source or resource as the package is now, so whether "
     r"it is the tests' cannot be told"),
    (FB, "the change touches …, which is no test target's, and …", OTHER,
     r"the change touches .+, which is no test target's, and .+ files to undo are such\)\. Undone, it could make other "
     r"tests of those that are kept, so the two runs would not be known to be of the same tests"),
    (FB, "the commit made without the change does not differ from the commit in exactly the files that were to be undone",
     OTHER, r"the commit made without the change does not differ from the commit in exactly the files that were to be undone"),
    (FB, "… is not, without the change, what it was at the merge base", OTHER,
     r".+ is not, without the change, what it was at the merge base"),
    (FB, "without the change the project tracks .build, by some spelling, which the build writes", OTHER,
     r"without the change the project tracks \.build, by some spelling, which the build writes"),
    (FB, "git does not check the commit without the change out as it stores it (a line-ending or filter setting)", OTHER,
     r"git does not check the commit without the change out as it stores it \(a line-ending or filter setting\)"),
    (FB, "without the change, the tests did not finish in … s", OTHER,
     r"without the change, the tests did not finish in \d+ s"),
    (FB, "without the change, the test command ended with status 0 and wrote no report of the tests", OTHER,
     r"without the change, the test command ended with status 0 and wrote no report of the tests"),
    (FB, "without the change, the build completed and no report of the tests was written, as when the process the ", OTHER,
     r"without the change, the build completed and no report of the tests was written, as when the process the tests run "
     r"in dies; which test it was in is not in a report"),
    (FB, "without the change, the build did not complete and its log holds no error", OTHER,
     r"without the change, the build did not complete and its log holds no error"),
    (FB, "without the change a test is reported as failed, and the test command ended with status 0", OTHER,
     r"without the change a test is reported as failed, and the test command ended with status 0"),
    (FB, "without the change no test that passed with it is reported as failed, and the report of …'s tests …", OTHER,
     r"without the change no test that passed with it is reported as failed, and the report of .+'s tests .+"),
    (FB, "without the change no test that passed with it is reported as failed, and the reports are not those of the run with it ",
     OTHER, r"without the change no test that passed with it is reported as failed, and the reports are not those of the "
            r"run with it \(status \d+, \d+ tests where the run with the change has \d+\)"),
    (FB, "… XCTest test(s) are in the report as passed, and XCTest does not say on the console that they passed ", OTHER,
     r"\d+ XCTest test\(s\) are in the report as passed, and XCTest does not say on the console that they passed or were "
     r"skipped \(the first is .+\), as when a test is not run at all"),
    (FB, "without the change no test is reported as failed, and of … XCTest test(s) the console does not say what ", OTHER,
     r"without the change no test is reported as failed, and of \d+ XCTest test\(s\) the console does not say what it "
     r"says with the change, .+"),
    (FB, "two tests named … had different outcomes with the change, and the reports cannot tell them apart", OTHER,
     r"two tests named .+ had different outcomes with the change, and the reports cannot tell them apart"),
    (FB, "no test passed with the change, so that none fails without it says nothing", OTHER,
     r"no test passed with the change, so that none fails without it says nothing"),
    (FB, "so that every test passes without the change says nothing of them", OTHER,
     r"the change touches .+, so that every test passes without the change says nothing of them"),
    # mutants, at its run of the unchanged project.
    (MR, "the unchanged project's tests did not finish in … s", UNCHANGED,
     r"the unchanged project's tests did not finish in \d+ s"),
    (MR, "the unchanged project does not build or its tests do not pass (swift test ended with status …)", UNCHANGED,
     r"the unchanged project does not build or its tests do not pass \(swift test ended with status \d+\)"),
    (MR, "the unchanged project's test run names no test", UNCHANGED, r"the unchanged project's test run names no test"),
    (MR, "the unchanged project's test log names other tests than its totals count", UNCHANGED,
     r"the unchanged project's test log names other tests than its totals count"),
    (MR, "the unchanged project was not built in the folder this run made for it", UNCHANGED,
     r"the unchanged project was not built in the folder this run made for it"),
    # mutants, at the mutation tool's list.
    (MR, "… is not an ordinary file", OTHER, r".+ is not an ordinary file"),
    (MR, "the clone holds a plan or a build folder before the tool has run", OTHER,
     r"the clone holds a plan or a build folder before the tool has run"),
    (MR, "the tool could not list the mutants (status …); see plan.log in the work folder", OTHER,
     r"the tool could not list the mutants \(status \d+\); see plan\.log in the work folder"),
    (MR, "the tool listed two mutants with the same place, operator and text", OTHER,
     r"the tool listed two mutants with the same place, operator and text"),
    (MR, "with lines left out, the tool listed a mutant it had not listed before", OTHER,
     r"with lines left out, the tool listed a mutant it had not listed before"),
    (MR, "the plan does not name the copy this run expects beside the clone, or it is not there", OTHER,
     r"the plan does not name the copy this run expects beside the clone, or it is not there"),
    (GI, "… is not an ordinary file in the commit, so its lines cannot be offered", OTHER,
     r".+ is not an ordinary file in the commit, so its lines cannot be offered"),
    (GI, "git would store … otherwise than the commit does (a line-ending or filter setting), ", OTHER,
     r"git would store .+ otherwise than the commit does \(a line-ending or filter setting\), .+"),
    (GI, "the clone's history is not the commit on top of the base that was made", OTHER,
     r"the clone's history is not the commit on top of the base that was made"),
    (GI, "git does not show the offered lines, and only those, as changed", OTHER,
     r"git does not show the offered lines, and only those, as changed"),
    (TF, "the plan names a file outside the project: …", OTHER, r"the plan names a file outside the project: .+"),
    # mutants, at the mutation tool's build and run, behind a run of the unchanged project that was good.
    (MR, "the tool did not finish in … s", OTHER, r"the tool did not finish in \d+ s"),
    (MR, "the tool left … log folders where one was expected (status …)", OTHER,
     r"the tool left \d+ log folders where one was expected \(status \d+\)"),
    (MR, "the tool built more than once in the same folder, so its results are not used", OTHER,
     r"the tool built more than once in the same folder, so its results are not used"),
    (MR, "the tool stopped at its … step (…, …, status …)", OTHER, r"the tool stopped at its .+ step \(.+, status \d+\)"),
    (MR, "the tool's baseline failed (…) with no compiler error in the copy; ", OTHER,
     r"the tool's baseline failed \(.+\) with no compiler error in the copy; see the tool's baseline log in the work "
     r"folder"),
    (MR, "the build with the switches in it failed, and no mutant could be blamed: …", OTHER,
     r"the build with the switches in it failed, and no mutant could be blamed: .+"),
    (MR, "the tool's results file is not usable: … (status …)", OTHER,
     r"the tool's results file is not usable: .+ \(status \d+\)"),
    (MR, "the tool ended with status …", OTHER, r"the tool ended with status \d+"),
    (MR, "the tool's results are not from a run of the plan", OTHER, r"the tool's results are not from a run of the plan"),
    (MR, "the copy with the switches in it was not built in its own build folder", OTHER,
     r"the copy with the switches in it was not built in its own build folder"),
    (MR, "the tool gave no results, or results for mutants its plan does not list", OTHER,
     r"the tool gave no results, or results for mutants its plan does not list"),
    (MR, "the tool reports another executable than the one this run started", OTHER,
     r"the tool reports another executable than the one this run started"),
    (MR, "the build with the switches in it failed again at a line that was already left out", OTHER,
     r"the build with the switches in it failed again at a line that was already left out"),
    (MR, "the build with the switches in it still failed after … attempts", OTHER,
     r"the build with the switches in it still failed after \d+ attempts"),
    (CO, "the tool's baseline log names no test", OTHER, r"the tool's baseline log names no test"),
    (CO, "the tool's baseline log holds a failure", OTHER, r"the tool's baseline log holds a failure"),
    (CO, "the tool's baseline log holds a test that started and did not finish", OTHER,
     r"the tool's baseline log holds a test that started and did not finish"),
    (CO, "the tool's baseline log names other tests than its totals count", OTHER,
     r"the tool's baseline log names other tests than its totals count"),
    (CO, "the unchanged project ran … tests and the build with the switches in it ran ", OTHER,
     r"the unchanged project ran \d+ tests and the build with the switches in it ran \d+, or with other outcomes.*"),
    # A command that failed while mutants listed or tried the small changes, whose words become the reason. The run of
    # the unchanged project is not among them: an error there ends telltale with no output.
    (SH, "did not finish in … s", OTHER, r"`.+` (did not finish in \d+ s|ended with status \d+): .*"),
    (SH, "could not start …: …", OTHER, r"could not start .+: .+"),
    (SH, "lost track of …: …", OTHER, r"lost track of .+: .+"),
]
P3_FORMS = [(re.compile(pattern, re.S), kind) for _, _, kind, pattern in P3_REASONS]


def reason_kind(reason):
    """UNCHANGED, OTHER, or None where the table does not have the reason. UNCHANGED first, so that a reason that a
    free piece of another form could hold too is never let through."""
    kinds = {kind for form, kind in P3_FORMS if isinstance(reason, str) and form.fullmatch(reason)}
    return UNCHANGED if UNCHANGED in kinds else OTHER if OTHER in kinds else None


def gate_p3(fail_before, mutants):
    """(pass, fail or unknown; why, in words that hold no text of an output; the reasons the table does not have)."""
    verdicts, why, strange = [], [], []
    for name, output, judged, silent in (
            ("fail-before", fail_before, ("testsNotice", "noTestNotices", "doesNotBuildWithoutIt"), "notDeterminable"),
            ("mutants", mutants, ("judged",), "nothingJudged")):
        said = output.get("result" if name == "fail-before" else "status") if isinstance(output, dict) else None
        if said in judged:
            verdicts.append("pass")
        elif said != silent:
            verdicts.append("unknown")
            why.append(f"{name} left no output that can be read")
        else:
            kind = reason_kind(output.get("reason"))
            verdicts.append({UNCHANGED: "fail", OTHER: "pass", None: "unknown"}[kind])
            if kind == UNCHANGED:
                why.append(f"{name} judged nothing because of the project with nothing changed")
            elif kind is None:
                why.append(f"{name} gives a reason that the table of P3 does not have")
                strange.append(f"{name}: {output.get('reason')}")
    return next(one for one in ("fail", "unknown", "pass") if one in verdicts), why, strange


def gate_p2(result, limit):
    """(pass, fail or unknown; why). result: what run_checks recorded."""
    why = []
    if result["outcome"] == "O3":
        return "fail", ["the script was ended at its limit"]
    if result["outcome"] == "O4":
        why.append(f"no receipt, status {result['status']}")
    if result["outcome"] == "O2":
        why.append(f"out of time: {', '.join(result['outOfTime'])}")
    if not isinstance(result["seconds"], (int, float)) or result["seconds"] > limit:
        why.append(f"more than {limit // 60} minutes")
    if why:
        return "fail", why
    return ("pass", []) if result["outcome"] == "O1" else ("unknown", ["the receipt cannot be read"])


def gate_p1(p1):
    """(pass, fail or unknown; why). p1: {"build", "test"}, each {"status", "endedAtLimit", "seconds"} or None."""
    for name in ("build", "test"):
        one = p1.get(name)
        if not isinstance(one, dict) or not (one.get("endedAtLimit") or whole_number(one.get("status"))):
            return "unknown", [f"swift {name} left no status"]
        if one["endedAtLimit"]:
            return "fail", [f"swift {name} was ended at its limit"]
        if one["status"] != 0:
            return "fail", [f"swift {name} ended with status {one['status']}"]
    return "pass", []


def run_p1(step, row, folder, holder):
    """P1: the build of the project and its tests, then its tests, in a new clone at the head."""
    logs = folder / "p1"
    remove(folder)
    logs.mkdir(parents=True)
    project = step.scratch / "project"
    make_clone(step, row, project)
    p1 = {"started": now_precise(), "build": None, "test": None}
    for name, command in (("build", ["swift", "build", "--build-tests", "-j", "4"]), ("test", ["swift", "test", "-j", "4"])):
        ran = run_watched(step, command, project, step.p1_limit, logs / f"{name}.log", logs / f"{name}.err",
                          (folder, step.scratch))
        stand_by(step, ran, row, "P1")
        holder.setdefault("strangers", []).extend(ran["strangers"])
        p1[name] = {key: ran[key] for key in ("status", "endedAtLimit", "seconds")}
        if ran["status"] != 0:
            break
    p1["ended"] = now_precise()
    step3.make_durable(folder)
    write_durably(folder / "p1.json", dump(p1))
    remove(step.scratch)
    return "taken"


# ------------------------------------------------------------------------------------------------- the pilot

UNDER_WAY, MADE = "under way", "made"
P4_FAILED, STOPPED, GIVEN_UP = "P4 failed", "stopped by a failure of the harness", "given up for a new one"


def pilot_folder(step, number):
    return step.work / "pilot" / str(number)


def pilot_records(step):
    """Every pilot there is a record of, by number: those under .work/, and those pilot.json has that are not there."""
    records = {}
    kept = read_json(step.kept("pilot.json"))
    for one in (kept or {}).get("pilots", []):
        records[one["pilot"]] = one
    for path in sorted((step.work / "pilot").glob("*/pilot.json")):
        one = read_json(path)
        if not isinstance(one, dict):
            raise Refused(f"the record of pilot {path.parent.name} cannot be read")
        records[one["pilot"]] = one
    return [records[number] for number in sorted(records)]


def next_pilot_row(step, candidates, done):
    """The next row of a pilot, {"package", "rank", "repeat"}, or None. done: the rows it has finished. For each package
    with enough candidates its two ranks, and then, while none of its rows started a build by the mutation tool, the
    extra ranks one at a time, whatever the gates gave. Then rank 1 of the first two packages again."""
    whole = [one["repo"] for one in step.packages if len(candidates[one["repo"]]) >= step.needed]
    for repo in whole:
        mine = {one["rank"]: one for one in done if one["package"] == repo and not one["repeat"]}
        for rank in step.pilot_ranks:
            if rank not in mine:
                return {"package": repo, "rank": rank, "repeat": False}
        for rank in step.extra_ranks:
            if any(one["toolStartedABuild"] for one in mine.values()) or rank > len(candidates[repo]):
                break
            if rank not in mine:
                return {"package": repo, "rank": rank, "repeat": False}
    for repo in [one["repo"] for one in step.packages][:2]:
        if repo in whole and not any(one["repeat"] and one["package"] == repo for one in done):
            return {"package": repo, "rank": step.pilot_ranks[0], "repeat": True}
    return None


def package_verdicts(step, candidates, done):
    """For each package: whether it passes P1 to P3, which is that each of its pilot rows does and that it has enough
    candidates; and whether one of its rows started a build by the mutation tool."""
    verdicts = []
    for repo in (one["repo"] for one in step.packages):
        mine = [one for one in done if one["package"] == repo and not one["repeat"]]
        remain = len(candidates[repo])
        verdicts.append({
            "package": repo, "candidates": remain, "enoughCandidates": remain >= step.needed, "rows": len(mine),
            "passed": remain >= step.needed and {one["rank"] for one in mine} >= set(step.pilot_ranks)
            and all(one[gate]["verdict"] == "pass" for one in mine for gate in ("P1", "P2", "P3")),
            "toolStartedABuild": any(one["toolStartedABuild"] for one in mine)})
    return verdicts


def same_outputs(one, other):
    """For a row that was run twice: whether the outcome is the same, and the bytes of each output of the tool."""
    found = {"outcome": [read_json(folder / "result.json")["outcome"] for folder in (one, other)]}
    outcome = "the same" if found["outcome"][0] == found["outcome"][1] else "not the same"
    outputs = {}
    for name in TOOL_OUTPUTS:
        first, second = one / "out" / name, other / "out" / name
        there = first.is_file(), second.is_file()
        outputs[name] = ("in neither" if there == (False, False) else "not the same" if there != (True, True)
                         or first.read_bytes() != second.read_bytes() else "the same")
    return {"outcome": outcome, "outputs": outputs,
            "verdict": "not the same" if "not the same" in (outcome, *outputs.values()) else "the same"}


def run_pilot_row(step, row, folder, starts, setup_record):
    """One pilot row to its end: P1, where it is not a repeat, then checks.sh. Raises CannotGoOn after three starts, of
    either part, that gave no outcome."""
    parts = [(PART_P1, folder / "gates" / "p1.json", lambda holder: run_p1(step, row, folder / "gates", holder)),
             (PART_CHECKS, folder / "run" / "result.json",
              lambda holder: run_checks(step, row, folder / "run", holder, counted=False))]
    for part, file, body in parts[1 if row["repeat"] else 0:]:
        while not isinstance(read_json(file), dict):
            if len(failed_starts(starts, "pilot", row["pilot"], (PART_P1, PART_CHECKS))) >= STARTS:
                raise CannotGoOn(f"a pilot row was started {STARTS} times and the harness failed in each")
            before_a_start(step, setup_record, folder)
            holder = {}
            try:
                step3.run_part(starts, row, part, lambda: body(holder))
            except HarnessFailed as why:
                note_error(step, f"pilot row {row['pilot']}, {part}: {why.cause}")
                continue
            finally:
                remove(step.scratch)
            heed_strangers(step, holder, f"pilot row {row['pilot']}")
        begun = read_json(file)
        settle_starts(starts, "pilot", row["pilot"], part, begun.get("scriptStarted") or begun.get("started"), "taken")


def judge_pilot_row(step, row, folder):
    """What pilot.json says of a row: its gates with their seconds, and nothing of what its receipt lists. A reason that
    the table of P3 does not have goes to a file under .work/ alone."""
    result = read_json(folder / "run" / "result.json")
    record = {key: row[key] for key in ("pilot", "package", "rank", "repeat", "pullRequest", "mergeCommit", "firstParent")}
    record["toolStartedABuild"] = result["toolStartedABuild"]
    if not row["repeat"]:
        p1 = read_json(folder / "gates" / "p1.json")
        verdict, why = gate_p1(p1)
        record["P1"] = {"verdict": verdict, "why": why, "build": p1["build"], "test": p1["test"]}
        verdict, why = gate_p2(result, step.p2_limit)
        record["P2"] = {"verdict": verdict, "why": why, "status": result["status"], "seconds": result["seconds"]}
        out = folder / "run" / "out"
        verdict, why, strange = gate_p3(read_json(out / "fail-before.json"), read_json(out / "mutants.json"))
        record["P3"] = {"verdict": verdict, "why": why}
        if strange:
            write_durably(folder / "reasons-not-in-the-table.txt", "\n".join(strange) + "\n")
    else:
        record["seconds"] = result["seconds"]
    return record


def shown_path(step, path):
    return str(path.relative_to(step.root)) if path.is_relative_to(step.root) else path.name


def describe_pilot_row(step, one, folder):
    """What the session is shown of a pilot row: pass, fail or unknown, with seconds."""
    where = f"{one['package']}, rank {one['rank']}"
    if one["repeat"]:
        return [f"{where}, run a second time: {one['compared']['verdict']} ({one['seconds']:.0f} s)"]

    def took(part):
        return f"{part['seconds']:.0f} s" if part else "not run"
    lines = [f"{where}: P1 {one['P1']['verdict']} (build {took(one['P1']['build'])}, tests {took(one['P1']['test'])}), "
             f"P2 {one['P2']['verdict']} ({one['P2']['seconds']:.0f} s), P3 {one['P3']['verdict']}"]
    lines += [f"  {gate}: {why}" for gate in ("P1", "P2", "P3") for why in one[gate]["why"]]
    if one["P1"]["verdict"] != "pass":
        lines.append(f"  P1's logs: {shown_path(step, folder / 'gates' / 'p1')}")
    if (folder / "reasons-not-in-the-table.txt").is_file():
        lines.append(f"  the reason, which is an output's own text: "
                     f"{shown_path(step, folder / 'reasons-not-in-the-table.txt')}")
    return lines


def choose_pilot(step, records, setup_record, new, other_machine):
    """The record of the pilot to go on with, or of a new one; or Refused. A new one is made only where P4 failed or
    a failure of the harness stopped the last; with --new, which gives the unfinished last one up, since the harness
    was put right; or with --other-machine, by "The machine"."""
    last = records[-1] if records else None
    here = setup_record["machineToken"]
    if last is not None:
        same_machine = last["setup"]["machineToken"] == here
        if last["state"] == UNDER_WAY and same_machine and not new:
            if last["harness"] != step.harness_now:
                raise Refused(f"the harness is not the one pilot {last['pilot']} was begun with: `--new` gives that pilot "
                              f"up and begins the next, or put the harness back")
            return last
        if last["state"] == UNDER_WAY and not same_machine:
            raise Refused(f"pilot {last['pilot']} is under way on another machine")
        if last["state"] == MADE:
            failed = sum(any(row["package"] == one["repo"] and not row["repeat"] and row["P1"]["verdict"] == "fail"
                             for row in last["rows"]) for one in step.packages)
            if not (other_machine and not same_machine and failed >= 2):
                raise Refused(f"pilot {last['pilot']} was made and stands: `sample` is next. A pilot on another machine is "
                              f"made only where P1 failed for two or more packages, the owner was asked, and "
                              f"--other-machine is given there")
        if len(records) >= step.pilots:
            raise Refused(f"{len(records)} pilots were made, and no more are: the step ends here")
        if last["state"] == UNDER_WAY:
            last.update({"state": GIVEN_UP, "ended": now()})
            write_durably(pilot_folder(step, last["pilot"]) / "pilot.json", dump(last))
    return {"pilot": len(records) + 1, "began": now(), "ended": None, "state": UNDER_WAY, "harness": step.harness_now,
            "head": step.head_now, "setup": setup_record,
            "environment": sorted(child_environment(step, TELLTALE_DEADLINE="")), "P4": None, "rows": [], "packages": [], "startsWithNoOutcome": []}


def run_p4(step, folder):
    """P4: this file's own test, on this machine, in a process of its own."""
    folder.mkdir(parents=True, exist_ok=True)
    ran = run_watched(step, step.self_test_command, step.work, step.self_test_limit, folder / "self-test.txt",
                      folder / "self-test.err")
    if ran["processesLeft"] or not ran["seen"] or abs(ran["asleep"]) > ASLEEP:
        raise CannotGoOn("the self-test's processes could not be ended or seen, or the machine slept while it ran")
    said = last_lines(ran["lines"])[0] or ""
    counted = re.fullmatch(r"(\d+) of (\d+) cases as they should be\.", said)
    good = ran["status"] == 0 and counted is not None and counted.group(1) == counted.group(2) != "0"
    return {"verdict": "pass" if good else "fail", "status": ran["status"], "seconds": ran["seconds"],
            "cases": [int(one) for one in counted.groups()] if counted else None}


def pilot(step, new=False, other_machine=False):
    lock = take_lock(step)
    try:
        with heeding_signals():
            setup_record = read_setup(step)
            note_versions(step)
            problem = machine_problem(step, setup_record)
            if problem:
                raise Refused(problem)
            candidates = read_candidates(step)
            if missing_commits(step, candidates):
                raise Refused("commits that candidates.json names are not in the clones: run `clones` first")
            if step.kept("sample.json").exists():
                raise Refused("sample.json is there, and no pilot is made after it")
            record = choose_pilot(step, pilot_records(step), setup_record, new, other_machine)
            stay_awake(step)
            try:
                return carry_out_pilot(step, record, candidates, setup_record)
            except KeyboardInterrupt:
                print("Stopped from outside: `pilot` goes on where it was.", flush=True)
                return 130
    finally:
        lock.close()


def carry_out_pilot(step, record, candidates, setup_record):
    folder = pilot_folder(step, record["pilot"])
    starts = folder / "starts.json"

    def save(**more):
        record.update(more)
        record["startsWithNoOutcome"] = [{key: one.get(key) for key in ("pilot", "part", "started", "cause")} for one in
                                         step3.read_list(starts, "the record of starts") if one["outcome"] is None]
        write_durably(folder / "pilot.json", dump(record))

    def stopped(why):
        save(state=STOPPED, ended=now(), why=str(why))
        print(f"Pilot {record['pilot']} is stopped: {why}. Once the harness is put right, `pilot` begins the next.")
        return 1
    save()
    if record["P4"] is None:
        print(f"Pilot {record['pilot']}: P4, the harness's own test", flush=True)
        try:
            p4 = run_p4(step, folder)
        except CannotGoOn as why:
            return stopped(why)
        save(P4=p4)
        print(f"P4 {p4['verdict']} ({p4['seconds']:.0f} s)", flush=True)
    if record["P4"]["verdict"] != "pass":
        save(state=P4_FAILED, ended=now())
        print(f"Pilot {record['pilot']} ends here, since P4 failed: its output is "
              f"{shown_path(step, folder / 'self-test.txt')}. Once the harness is put right, `pilot` begins the next.")
        return 1
    while True:
        chosen = next_pilot_row(step, candidates, record["rows"])
        if chosen is None:
            break
        ranked = candidates[chosen["package"]][chosen["rank"] - 1]
        row = {"pilot": len(record["rows"]) + 1, **chosen,
               **{key: ranked[key] for key in ("pullRequest", "mergeCommit", "firstParent")}}
        row_folder = folder / "rows" / f"{row['pilot']:02d}"
        try:
            run_pilot_row(step, row, row_folder, starts, setup_record)
        except CannotGoOn as why:
            if len(failed_starts(starts, "pilot", row["pilot"], (PART_P1, PART_CHECKS))) >= STARTS:
                return stopped(why)
            save()
            print(f"Failed: {why}. `pilot` goes on where it was.", flush=True)
            return 1
        one = judge_pilot_row(step, row, row_folder)
        if row["repeat"]:
            first = next(other for other in record["rows"] if other["package"] == row["package"]
                         and other["rank"] == row["rank"] and not other["repeat"])
            one["compared"] = same_outputs(folder / "rows" / f"{first['pilot']:02d}" / "run", row_folder / "run")
        save(rows=[*record["rows"], one])
        print("\n".join(describe_pilot_row(step, one, row_folder)), flush=True)
    save(packages=package_verdicts(step, candidates, record["rows"]), state=MADE, ended=now())
    print("\n".join(describe_packages(step, record)))
    passed = sum(one["passed"] for one in record["packages"])
    return 0 if passed >= step.packages_needed else 1


def describe_packages(step, record):
    lines = []
    for one in record["packages"]:
        why = ("" if one["enoughCandidates"] else f": {one['candidates']} candidates, {step.needed} needed")
        none = ("; none of its rows started a build by the mutation tool" if one["rows"] and not one["toolStartedABuild"]
                else "")
        lines.append(f"{one['package']}: {'passes' if one['passed'] else 'fails'}{why}{none}")
    passed = sum(one["passed"] for one in record["packages"])
    lines.append(f"Pilot {record['pilot']}: {passed} of {len(record['packages'])} packages pass, "
                 f"{step.packages_needed} are needed. P4 {record['P4']['verdict']}.")
    return lines


# ------------------------------------------------------------------------------------------------- the sample

def make_sample(step, candidates, pilots):
    """sample.json from the candidates and the last pilot, or None where fewer than three packages pass. What passed is
    worked out again from the gates of the rows."""
    last = pilots[-1]
    if last["state"] != MADE or last["P4"]["verdict"] != "pass":
        return None
    passed = [one["package"] for one in package_verdicts(step, candidates, last["rows"]) if one["passed"]]
    if len(passed) < step.packages_needed:
        return None
    rows = []
    for rank in step.sample_ranks:
        for repo in passed[:step.packages_needed]:
            one = candidates[repo][rank - 1]
            rows.append({"row": len(rows) + 1, "package": repo, "rank": rank, "pullRequest": one["pullRequest"],
                         "merged": one["merged"], "mergeCommit": one["mergeCommit"], "firstParent": one["firstParent"]})
    return {"made": last["ended"], "rule": f"{RELATIVE}/RULES.md, The sample and The pilot", "pilot": last["pilot"],
            "packages": passed[:step.packages_needed], "rows": rows}


def sample(step):
    if step.kept("sample.json").exists():
        raise Refused("sample.json is there, and is not changed once made: `sample --check` makes it again and compares")
    pilots = pilot_records(step)
    if not pilots or pilots[-1]["state"] == UNDER_WAY:
        raise Refused("no pilot was made to its end")
    candidates = read_candidates(step)
    made = make_sample(step, candidates, pilots)
    texts = {"pilot.json": dump({"rule": f"{RELATIVE}/RULES.md, The pilot", "pilots": pilots})}
    if made:
        texts["sample.json"] = dump(made)
    write_scanned(step, texts)
    print(f"pilot.json has {len(pilots)} pilot{'' if len(pilots) == 1 else 's'}, the last: {pilots[-1]['state']}.")
    if pilots[-1]["packages"]:
        print("\n".join(describe_packages(step, pilots[-1])))
    if not made:
        print("Fewer than three packages pass, or the last pilot was not made to its end: no sample is made.")
        return 1
    print(f"sample.json has {len(made['rows'])} rows, of {', '.join(made['packages'])} in turn.")
    return 0


def sample_as_made(step):
    """Whether the kept sample.json is what the kept candidates.json and pilot.json give, byte for byte."""
    kept = read_json(step.kept("pilot.json"))
    if not isinstance(kept, dict) or not kept.get("pilots") or not step.kept("sample.json").is_file():
        return False
    made = make_sample(step, read_candidates(step), kept["pilots"])
    return made is not None and step.kept("sample.json").read_bytes() == dump(made).encode()


def sample_check(step):
    same = sample_as_made(step)
    print(f"sample.json: {'the same, byte for byte' if same else 'NOT what candidates.json and pilot.json give'}")
    return 0 if same else 1


# ------------------------------------------------------------------------------------------------- the rows

PROGRESS_HEAD = ("Each row's number, outcome and seconds. The session opens this only if the harness fails, and the owner "
                 "not before the answers of the sort are committed (RULES.md, \"When the run stops\").\n")


def say(step, text):
    """To standard output and to say.log: one of the four things the run may say, and nothing else."""
    step.work.mkdir(parents=True, exist_ok=True)
    with open(step.say_file(), "a") as written:
        written.write(text + "\n")
    with contextlib.suppress(OSError, ValueError):
        print(text, flush=True)


SAY_RUNS, SAY_C5 = "The run is under way since {when}.", "C5 was seen, at {when}."
SAY_FAILED, SAY_STOPPED = "The run failed, at {when}: {cause}.", "The run has stopped, at {when}, after {rows} rows."


def progress(step, text):
    path = step.work / "progress.log"
    head = "" if path.is_file() else PROGRESS_HEAD
    with open(path, "a") as written:
        written.write(f"{head}{now()} {text}\n")


def committed_problem(step, names):
    """Which of these files of the step's folder is not tracked and the same as at HEAD, or None."""
    for name in names:
        path = step.step / name
        at_head = subprocess.run(["git", "--no-optional-locks", "show", f"HEAD:{RELATIVE}/{name}"], cwd=step.root,
                                 capture_output=True, env=child_environment(step))
        if not path.is_file() or at_head.returncode != 0 or at_head.stdout != path.read_bytes():
            return f"{name} is not committed as it is"
    return None


def frozen_problem(step):
    """Whether something under the frozen paths differs from the frozen commit, at HEAD, in the working tree or as a
    file that is not tracked; or None."""
    differ = set()
    for arguments in (("diff", "--name-only", "--no-renames", "-z", step.frozen, "HEAD"),
                      ("diff", "--name-only", "--no-renames", "-z", step.frozen),
                      ("ls-files", "--others", "--exclude-standard", "-z")):
        differ |= {one for one in git(step, step.root, *arguments, "--", *FROZEN_PATHS).stdout.split("\0") if one}
    if differ:
        return f"the tool is frozen, and differs from its commit in {', '.join(sorted(differ)[:10])}"
    return None


def run_problem(step):
    """Why no row may be started, or None, with the pilot's setup and the sample's rows."""
    problem = committed_problem(step, COMMITTED) or frozen_problem(step)
    if problem is None and sha256_of(Path(__file__).resolve()) != sha256_of(step.step / "replay.py"):
        problem = "the harness that runs is not this checkout's"
    if problem:
        return problem, None, None
    if not sample_as_made(step):
        return "sample.json is not what candidates.json and pilot.json give", None, None
    made = read_json(step.kept("sample.json"))
    of = next(one for one in read_json(step.kept("pilot.json"))["pilots"] if one["pilot"] == made["pilot"])
    setup_record = read_setup(step)
    if setup_record != of["setup"]:
        same = setup_record["machineToken"] == of["setup"]["machineToken"]
        return ("the setup is not the one the pilot of this sample was made with" if same
                else "this is not the machine the pilot of this sample was made on"), None, None
    problem = machine_problem(step, setup_record)
    if problem is None and missing_commits(step, read_candidates(step)):
        problem = "commits that candidates.json names are not in the clones"
    if problem is None and step.free() < step.disk_needed:
        problem = f"less than {step.disk_needed // 10 ** 9} GB of the disk are free"
    return problem, setup_record, made["rows"]


def heed_changed_harness(step):
    """Where this file is not the one the sample's pilot was made with, its own test is run on this machine as in P4, once
    for each SHA-256, and what it came to is recorded. Raises CannotGoOn unless it passes."""
    number = read_json(step.kept("sample.json"))["pilot"]
    of = next(one for one in read_json(step.kept("pilot.json"))["pilots"] if one["pilot"] == number)
    if of["harness"] == step.harness_now:
        return
    path = step.work / "harness-tests.json"
    tests = step3.read_list(path, "the record of the harness's own tests")
    if any(one["harness"] == step.harness_now and one["machineToken"] == step.machine_now["token"]
           and one["verdict"] == "pass" for one in tests):
        return
    record = {"when": now(), "harness": step.harness_now, "pilotsHarness": of["harness"],
              "machineToken": step.machine_now["token"], "verdict": "unknown", "status": None, "seconds": None, "cases": None}
    try:
        record.update(run_p4(step, step.work / "harness" / step.harness_now[:12]))
    finally:
        write_durably(path, dump([*tests, record]))
    if record["verdict"] != "pass":
        raise CannotGoOn("the harness is not the one the pilot was made with, and its own test did not pass")


def row_folder(step, row):
    return step.work / "rows" / f"{row['row']:02d}"


def read_result(folder):
    path = folder / "result.json"
    if not path.is_file():
        return None
    result = read_json(path)
    if not isinstance(result, dict):
        raise CannotGoOn("the record of an earlier outcome cannot be read, and that row is not run again until it is "
                         "looked at")
    return result


def finish_row(step, row, setup_record):
    """One row to its outcome, and its second run of fail-before to its verdict where the rule calls for one. What the
    harness fails in it starts again by itself, three starts in all of each part. Raises CannotGoOn, or
    KeyboardInterrupt, where the run stops; the next `run` goes on."""
    folder, starts = row_folder(step, row), step.work / "starts.json"
    while True:
        result = read_result(folder)
        if result is None:
            part, body = PART_CHECKS, lambda holder: run_checks(step, row, folder, holder, counted=True)
        else:
            settle_starts(starts, "row", row["row"], PART_CHECKS, result.get("scriptStarted"), result["outcome"])
            if result.get("unread"):
                raise CannotGoOn("a receipt is there and what the stop counts cannot be read from it; the row is not "
                                 "started again until that is looked at")
            if not step3.second_pending(result):
                second = result["second"] or {}
                settle_starts(starts, "row", row["row"], PART_SECOND, second.get("started"), second.get("verdict"))
                return result
            part, body = PART_SECOND, lambda holder: run_second(step, row, folder, result, holder)
        failed = failed_starts(starts, "row", row["row"], (part,))
        if len(failed) >= STARTS:
            causes = [one["cause"] for one in failed]
            if part == PART_CHECKS:
                record_o5(step, row, folder, causes)
                continue
            result["second"] = {"state": "failed", "verdict": "unknown", "causes": causes, "ended": now_precise(),
                                "why": f"the harness failed in {STARTS} starts of the second run"}
            write_durably(folder / "result.json", dump(result))
            continue
        before_a_start(step, setup_record, folder)
        holder = {}
        try:
            step3.run_part(starts, row, part, lambda: body(holder))
        except HarnessFailed as why:
            progress(step, f"row {row['row']}, {part}: start {len(failed) + 1} gave no outcome: {why.cause}")
            continue
        finally:
            remove(step.scratch)
        if part == PART_CHECKS:
            made = read_result(folder)
            progress(step, f"row {row['row']}: {made['outcome'] or 'unread'}, {made['seconds']} s")
        heed_strangers(step, holder, "a row")


def record_o5(step, row, folder, causes):
    """O5: the harness failed in three starts."""
    remove(folder)
    folder.mkdir(parents=True)
    result = {**{key: row[key] for key in ("row", "rank", *step3.IDENTITY)}, "head": step.head_now,
              "harness": step.harness_now, "programs": step.programs_now, "machine": step.machine_now, "outcome": "O5",
              "reason": f"the harness failed in {STARTS} starts: " + "; ".join(causes), "causes": causes, "outOfTime": [],
              "unnoticed": None, "listsUnnoticed": False, "status": None, "endedAtLimit": None, "seconds": None,
              "lastLine": None, "lineBeforeTheNote": None, "scriptStarted": None, "secondRule": None, "second": None,
              "toolStartedABuild": None, "ended": now_precise()}
    write_durably(folder / "result.json", dump(result))
    progress(step, f"row {row['row']}: O5, no script ended")


def tell_c5(step, row, result):
    """Says that C5 was seen, once for each row with a flake, and records when."""
    if (result.get("second") or {}).get("verdict") != "a flake":
        return
    path = step.work / "c5.json"
    told = step3.read_list(path, "the record of the C5 notices")
    if any(one["row"] == row["row"] for one in told):
        return
    when = now()
    write_durably(path, dump([*told, {"row": row["row"], "told": when}]))
    say(step, SAY_C5.format(when=when))


def run_rows(step, rows, setup_record):
    """The rows in order, until the tenth receipt that lists a change no test noticed, or until all have an outcome.
    Returns (how many rows, how many such receipts, why it stopped)."""
    lists = 0
    for index, row in enumerate(rows, 1):
        result = finish_row(step, row, setup_record)
        tell_c5(step, row, result)
        lists += result["listsUnnoticed"] is True
        if lists == step.stop_at:
            return index, lists, "at the receipt that made them enough"
    return len(rows), lists, "every row has an outcome"


def write_state(step, **state):
    write_durably(step.work / "state.json", dump(state))


def own_start(step):
    try:
        return step3.start_of(step.read_table(), os.getpid())
    except step3.TableUnreadable:
        return None


def is_running(step, state):
    try:
        return isinstance(state, dict) and step3.start_of(step.read_table(), state.get("pid")) == state.get("start") \
            and state.get("start") is not None
    except step3.TableUnreadable:
        return False


def fail_run(step, cause):
    when = now()
    write_state(step, state="failed", when=when, cause=cause)
    say(step, SAY_FAILED.format(when=when, cause=cause))
    return 1


def run(step):
    """The run. It says only what the four forms above say."""
    stop = read_json(step.work / "stop.json")
    if stop:
        say(step, SAY_STOPPED.format(when=stop["stopped"], rows=stop["rows"]))
        return 0
    lock = step3.take_lock(step)
    if lock is None:
        state = read_json(step.work / "state.json")
        if is_running(step, state):
            print(SAY_RUNS.format(when=state["when"]))
        else:
            print(SAY_FAILED.format(when=now(), cause="another command holds the lock on the work folder"))
        return 1
    try:
        with heeding_signals():
            verify_lock(step)
            problem, setup_record, rows = run_problem(step)
            if problem:
                return fail_run(step, f"no row was started: {problem}")
            note_versions(step)
            when = now()
            write_state(step, state="running", when=when, pid=os.getpid(), start=own_start(step))
            say(step, SAY_RUNS.format(when=when))
            stay_awake(step)
            heed_changed_harness(step)
            count, lists, why = run_rows(step, rows, setup_record)
            stop = {"stopped": now(), "rows": count, "receiptsThatListAChange": lists, "why": why,
                    "frozenAtTheEnd": frozen_problem(step) is None}
            write_durably(step.work / "stop.json", dump(stop))
            write_state(step, state="stopped", when=stop["stopped"], rows=count)
            say(step, SAY_STOPPED.format(when=stop["stopped"], rows=count))
            return 0
    except KeyboardInterrupt:
        fail_run(step, "it was stopped from outside")
        return 130
    except (CannotGoOn, Refused, step3.LeftRunning) as why:
        return fail_run(step, str(why))
    except Exception:
        note_error(step, traceback.format_exc())
        return fail_run(step, "the harness failed with an error of its own, which is in .work/phase4-step5/errors.log")
    finally:
        lock.close()


def status(step):
    """What of the four things holds now."""
    state = read_json(step.work / "state.json")
    stop = read_json(step.work / "stop.json")
    for one in step3.read_list(step.work / "c5.json", "the record of the C5 notices"):
        print(SAY_C5.format(when=one["told"]))
    if stop:
        print(SAY_STOPPED.format(when=stop["stopped"], rows=stop["rows"]))
    elif not isinstance(state, dict):
        print("The run has not been started.")
    elif state["state"] == "failed":
        print(SAY_FAILED.format(when=state["when"], cause=state["cause"]))
    elif is_running(step, state):
        print(SAY_RUNS.format(when=state["when"]))
    else:
        print(SAY_FAILED.format(when=now(), cause="it is not running and did not say why; the machine may have gone down"))
    return 0


# ------------------------------------------------------------------------------------------------- what is kept

def built_or_not(folder, result):
    """What was built, each true, false or None where it cannot be told: by fail-before, by its times; by mutants, the
    unchanged project, by the rule of MutantsReport.nothingWasBuilt; and by the mutation tool."""
    times, mutants = read_json(folder / "out/fail-before-times.json"), read_json(folder / "out/mutants.json")
    parts = times.get("parts") if isinstance(times, dict) else None
    built = {"byFailBefore": any(one.get("name") == "build" for one in parts) if isinstance(parts, list) else None,
             "byMutants": None, "byTheMutationTool": result["toolStartedABuild"]}
    if isinstance(mutants, dict):
        built["byMutants"] = not (mutants.get("baseline") is None
                                  and (mutants.get("status") == "judged" or bool(mutants.get("attempts"))))
    known = [built["byFailBefore"], built["byMutants"]]
    built["nothing"] = None if None in known else not any(known)
    return built


def failed_of(starts, row, part):
    return [{key: one[key] for key in ("part", "started", "cause")} for one in starts
            if one.get("row") == row["row"] and one["part"] == part and one["outcome"] is None]


def row_record(row, result, folder, outputs, starts):
    """row.json: what the report and the tallies need of a row, from its files alone. Of the second run of fail-before it
    has only what the rule that calls for one said."""
    receipt = result["outcome"] in ("O1", "O2")
    each = step3.each_line_counts(read_json(folder / "out/receipt/receipt.json")) if receipt else None
    if each and each["judged"] is not True:
        each["unnoticed"] = None        # nothing was judged: 0 there is for want of an answer
    seconds = {"script": result["seconds"], **(result.get("checkSeconds") or
                                              {"failBefore": None, "mutants": None, "receipt": None})}
    return {
        **{key: row[key] for key in ("row", "package", "rank", "pullRequest", "mergeCommit", "firstParent")},
        "outcome": result["outcome"], "receipt": receipt, "reason": result["reason"], "causes": result.get("causes"),
        "outOfTime": result["outOfTime"], "listsUnnoticed": result["listsUnnoticed"],
        "countedForTheStop": result["unnoticed"], "scriptStatus": result["status"], "endedAtLimit": result["endedAtLimit"],
        "scriptLastLine": result["lastLine"], "lineBeforeTheNote": result["lineBeforeTheNote"],
        "scriptStarted": result["scriptStarted"], "ended": result["ended"], "seconds": seconds,
        "over446Seconds": None if result["seconds"] is None else result["seconds"] > SLOW,
        "failBefore": step3.fail_before_counts(read_json(folder / "out/fail-before.json")), "withEachLineChanged": each,
        "built": built_or_not(folder, result) if result["outcome"] != "O5" else None,
        "secondFailBeforeRule": result["secondRule"], "startsWithNoOutcome": failed_of(starts, row, PART_CHECKS),
        "head": result["head"], "harness": result["harness"], "programs": result["programs"], "machine": result["machine"],
        "outputs": outputs}


OUTCOMES = ("O1", "O2", "O3", "O4", "O5")


def kept_row_problems(row, record, folder):
    """What is wrong with a kept row, or with one about to be kept: its row.json and the files beside it."""
    if not isinstance(record, dict):
        return ["its row.json cannot be read"]
    problems = [f"its {key} is not the sample's" for key in ("row", "package", "rank", "pullRequest", "mergeCommit",
                                                            "firstParent") if not step3.same_value(record.get(key), row[key])]
    receipt = record.get("outcome") in ("O1", "O2")
    if record.get("outcome") not in OUTCOMES or record.get("receipt") is not receipt:
        problems.append("it does not have exactly one of the five outcomes")
    if not isinstance(record.get("listsUnnoticed"), bool) and receipt:
        problems.append("it does not say whether its receipt lists a change no test noticed")
    for name in RECEIPT_FILES:
        if (Path(folder) / name).is_file() is not receipt:
            problems.append(f"{name} is {'not there' if receipt else 'there with no receipt'}")
    if "secondFailBefore" in record or any(one.get("part") != PART_CHECKS for one in record.get("startsWithNoOutcome") or ()):
        problems.append("its row.json says more of a second run than that the rule called for one or not")
    allowed = {*RECEIPT_FILES, *(name for name, _ in OUTPUT_FILES), "row.json"}
    problems += [f"it holds {path.name}, which is not kept" for path in Path(folder).iterdir() if path.name not in allowed]
    return problems


def stage_row(step, row, folder, target, starts):
    """Copies what is kept of a row into a new folder. Returns what is wrong with it."""
    result = read_json(folder / "result.json")
    if not isinstance(result, dict) or result.get("unread") or step3.second_pending(result):
        return ["it has no outcome, or its second run of fail-before is still to be made"]
    target.mkdir(parents=True)
    problems, outputs = [], {}
    if result["outcome"] in ("O1", "O2"):
        for path in sorted((folder / "out/receipt").iterdir()):
            if path.name in RECEIPT_FILES and path.is_file() and not path.is_symlink():
                shutil.copyfile(path, target / path.name)
            else:
                problems.append(f"out/receipt/{path.name} is not a file the tool writes there")
    for name, source in OUTPUT_FILES:
        path = folder / source
        outputs[name] = ("not there" if not path.is_file() or path.is_symlink()
                         else "unreadable" if read_json(path) is None else "kept")
        if outputs[name] == "kept":
            shutil.copyfile(path, target / name)
    record = row_record(row, result, folder, outputs, starts)
    (target / "row.json").write_text(dump(record))
    return problems + kept_row_problems(row, record, target)


def scan_staged(step, staging, public_of):
    """Raises Refused where a staged file holds what may not be kept; the runs/ file named `scan` gets how the scan went.
    public_of: the number of a row's folder -> the paths of its public files."""
    patterns, dropped, used = scan_patterns(step)
    hits, passed = [], []
    for path in sorted(staging.rglob("*")):
        if path.is_file():
            name = path.relative_to(staging)
            public = public_of.get(name.parts[1]) or () if name.parts[0] != "runs" else ()
            try:
                hits += private_hits(path.read_bytes().decode(), str(name), patterns, public, passed)
            except UnicodeDecodeError:
                hits.append((str(name), "the file", "text that is not UTF-8"))
    if hits:
        raise Refused("nothing is kept, since it would hold what may not be: "
                      + "; ".join(f"{hit[0]}, {hit[1]}: {hit[2]}" for hit in hits[:20]))
    return {"when": now(), "namesOfMachinesLookedFor": used, "namesLeftOutAsPlainWords": dropped,
            "pathsOfPublicFilesLetThrough": len(passed)}


def place_staged(step, staging, top, names, runs):
    """Puts the staged folders of rows into <top>/, those that are not there yet, and the files of `runs`, {name: data},
    into runs/. Raises Refused, and changes nothing, where a folder that is kept would change or has no result."""
    target = step.step / top
    kept = {path.name for path in target.iterdir()} if target.is_dir() else set()
    lost = kept - set(names)
    if lost:
        raise Refused(f"kept rows have no result under .work/: {', '.join(sorted(lost))}")
    for name in sorted(kept):
        difference = step3.folder_difference(staging / top / name, target / name)
        if difference:
            raise Refused(f"a kept row is not changed, and {difference} of row {name} would be")
    if names:
        target.mkdir(exist_ok=True)
    for name in names:
        if name not in kept:
            step3.make_durable(staging / top / name)
            step3.place(staging / top / name, target / name)
    for name, data in runs.items():
        write_durably(step.step / "runs" / name, dump(data))


def keep(step, unfinished=False):
    """Copies what is kept of the rows, and the records of the run, into this folder: all of it, or nothing where a file
    holds what may not be kept or a kept row would change. It says how many rows were kept, and no other count, and
    writes nothing of a second run of fail-before."""
    lock = take_lock(step)
    staging = step.work / "keep-staging"
    try:
        stop = read_json(step.work / "stop.json")
        if not stop and not unfinished:
            raise Refused("the run has not stopped, and how far it is is not to be known. For a run that was given up, "
                          "give --unfinished")
        rows = [row for row in read_json(step.kept("sample.json"))["rows"] if (row_folder(step, row) / "result.json").is_file()]
        if stop and len(rows) != stop["rows"]:
            raise Refused("the rows that have an outcome are not those up to the stop")
        remove(staging)
        (staging / "runs").mkdir(parents=True)
        starts, problems = step3.read_list(step.work / "starts.json", "the record of starts"), []
        names = [f"{row['row']:02d}" for row in rows]
        for name, row in zip(names, rows):
            problems += [f"row {name}: {one}" for one in stage_row(step, row, row_folder(step, row), staging / "rows" / name,
                                                                  starts)]
        results = {name: read_json(row_folder(step, row) / "result.json") for name, row in zip(names, rows)}
        environments = {tuple(one.get("environment") or ()) for one in results.values()}
        # What a second run came to is the outcome of its start, so a start of one is not among them.
        runs = {"starts.json": [one for one in starts if one["part"] == PART_CHECKS], "setup.json": read_setup(step),
                "harness-tests.json": step3.read_list(step.work / "harness-tests.json", "the record of the harness's own tests"),
                "environment.json": sorted(list(one) for one in environments if one), **({"stop.json": stop} if stop else {})}
        for name, data in runs.items():
            (staging / "runs" / name).write_text(dump(data))
        if problems:
            raise Refused("nothing is kept: " + "; ".join(problems[:20]))
        scan = scan_staged(step, staging, {name: one.get("publicPaths") for name, one in results.items()})
        place_staged(step, staging, "rows", names, {**runs, "scan.json": scan})
        print(f"{len(rows)} rows are kept.")
        return 0
    finally:
        remove(staging)
        lock.close()


# ------------------------------------------------------------------------------------------------- the second runs, kept

SECOND_FILES = ("second.json", "fail-before.json")


def keep_second(step):
    """Copies what each second run of fail-before came to into second-runs/, once the owner's answers are committed. It
    says how many there are, and not what they came to: `tally` of sort.py does."""
    if committed_problem(step, ("sort.json",)):
        raise Refused("sort.json is not committed as it is, and what a second run came to is held back until the owner's "
                      "answers are")
    lock = take_lock(step)
    staging = step.work / "keep-staging"
    try:
        rows = [(row, record) for row, record, _ in kept_rows(step) if (record["secondFailBeforeRule"] or {}).get("runsAgain")]
        remove(staging)
        (staging / "runs").mkdir(parents=True)
        starts, names, public = step3.read_list(step.work / "starts.json", "the record of starts"), [], {}
        for row, _ in rows:
            name, folder = f"{row['row']:02d}", row_folder(step, row)
            result = read_json(folder / "result.json")
            if not isinstance(result, dict) or not (result.get("second") or {}).get("verdict"):
                raise Refused(f"row {name}: its record of a second run is not there, or has no verdict")
            names.append(name)
            public[name] = result.get("publicPaths")
            target, output = staging / "second-runs" / name, folder / "second/fail-before.json"
            target.mkdir(parents=True)
            seen = ("not there" if not output.is_file() or output.is_symlink() else "unreadable" if read_json(output) is None
                    else "kept")
            if seen == "kept":
                shutil.copyfile(output, target / "fail-before.json")
            (target / "second.json").write_text(dump({
                **{key: row[key] for key in ("row", "package", "pullRequest", "mergeCommit", "firstParent")},
                **result["second"], "output": seen, "startsWithNoOutcome": failed_of(starts, row, PART_SECOND)}))
        told = [one["told"] for one in step3.read_list(step.work / "c5.json", "the record of the C5 notices")]
        (staging / "runs" / "c5.json").write_text(dump(told))
        scan = scan_staged(step, staging, public)
        place_staged(step, staging, "second-runs", names, {"second-scan.json": scan, "c5.json": told})
        print(f"{len(names)} second runs are kept.")
        return 0
    finally:
        remove(staging)
        lock.close()


def kept_second_runs(step):
    """For the second part: {the number of a row: its second.json} of every row the rule called for a second run of.
    Raises Refused where they are not kept, or one does not hold; its verdict is worked out again from the two kept
    outputs."""
    if not (step.step / "runs/c5.json").is_file():
        raise Refused("the second runs are not kept: `replay.py keep --second-runs` does that")
    found, top = {}, step.step / "second-runs"
    called = {folder.name: (row, folder) for row, record, folder in kept_rows(step)
              if (record["secondFailBeforeRule"] or {}).get("runsAgain")}
    there = {path.name for path in top.iterdir()} if top.is_dir() else set()
    if there != set(called):
        raise Refused(f"second-runs/ does not hold the rows the rule called for one of: {', '.join(sorted(there ^ set(called)))}")
    for name, (row, folder) in called.items():
        record = read_json(top / name / "second.json")
        if not isinstance(record, dict) or any(record.get(key) != row[key] for key in ("row", "package", "pullRequest")) \
                or {path.name for path in (top / name).iterdir()} - set(SECOND_FILES):
            raise Refused(f"second-runs/{name} does not hold what is kept of a second run")
        again = ("unknown" if record.get("state") != "made" else compare_runs(
            read_json(folder / "fail-before.json"), read_json(top / name / "fail-before.json"), record.get("endedAtLimit"))[0])
        if record.get("verdict") != again:
            raise Refused(f"second-runs/{name}: its verdict is not what the two kept outputs give")
        found[row["row"]] = record
    return found


def kept_rows(step):
    """For the second part: [(the sample's row, its row.json, its folder)] of every kept row, in order. Raises Refused
    where one does not hold, or where they are not the first rows of the sample without a gap."""
    found, made = [], read_json(step.kept("sample.json"))
    if not isinstance(made, dict):
        raise Refused("sample.json is not there or cannot be read, and no row is kept without it")
    rows = made["rows"]
    for row in rows:
        folder = step.step / "rows" / f"{row['row']:02d}"
        if folder.is_dir():
            record = read_json(folder / "row.json")
            problems = kept_row_problems(row, record, folder)
            if problems:
                raise Refused(f"rows/{folder.name}: {'; '.join(problems)}")
            found.append((row, record, folder))
    if [row["row"] for row, _, _ in found] != list(range(1, len(found) + 1)):
        raise Refused("the kept rows are not the first of the sample, without a gap")
    return found


# ------------------------------------------------------------------------------------------------- pack and unpack

KEPT_BY_THE_HARNESS = ("github", "candidates.json", "left-out.json", "pilot.json", "sample.json", "rows", "second-runs", "runs")
WORK_RELATIVE = ".work/phase4-step5"
WORK_RECORDS = ("setup.json", "setup-rehearsal.json", "salt", "hosts.json", "starts.json", "state.json", "stop.json",
                "c5.json", "left.json", "harness-tests.json", "say.log", "progress.log", "errors.log")


def is_log(relative):
    """Whether a file under .work/ is a raw log, or a pilot row's output: what no later command reads."""
    parts = Path(relative).parts
    if parts[0] == "rows":
        return "logs" in parts or parts[-1] in ("script.out", "script.err", "log.txt", "errors.txt")
    return parts[0] in ("setup", "harness") or (parts[0] == "pilot" and parts[-1] not in ("pilot.json", "starts.json"))


def add_member(archive, path, name):
    """A file of the archive, with no owner's name and no other thing of this machine."""
    info = tarfile.TarInfo(name)
    info.size, info.mtime, info.mode = path.stat().st_size, int(path.stat().st_mtime), 0o644
    with open(path, "rb") as read:
        archive.addfile(info, read)


def pack(step):
    lock = take_lock(step)
    try:
        kept, logs = [], []
        for name in KEPT_BY_THE_HARNESS:
            path = step.step / name
            for file in ([path] if path.is_file() else sorted(path.rglob("*")) if path.is_dir() else []):
                if file.is_file() and not file.is_symlink():
                    kept.append((file, f"{RELATIVE}/{file.relative_to(step.step)}"))
        kept += [(step.work / name, f"{WORK_RELATIVE}/{name}") for name in WORK_RECORDS if (step.work / name).is_file()]
        for top in ("rows", "pilot", "setup", "harness"):
            for file in sorted((step.work / top).rglob("*")):
                if file.is_file() and not file.is_symlink():
                    relative = file.relative_to(step.work)
                    (logs if is_log(relative) else kept).append((file, f"{WORK_RELATIVE}/{relative}"))
        folder = step.work / "packs" / time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
        folder.mkdir(parents=True)
        for name, files in (("step5.tar.gz", kept), ("step5-logs.tar.gz", logs)):
            with tarfile.open(folder / name, "w:gz") as archive:
                for file, as_name in files:
                    add_member(archive, file, as_name)
            print(f"{folder / name}\n  SHA-256 {sha256_of(folder / name)}, {len(files)} files")
        return 0
    finally:
        lock.close()


def unpack(step, archive_path):
    """Puts the first archive of `pack` into this checkout: every file, or none where a member is not a plain file in
    one of the two folders, or a file that is there would change."""
    lock = take_lock(step)
    try:
        members, seen = [], set()
        with tarfile.open(archive_path, "r:*") as archive:
            for info in archive:
                parts = info.name.split("/")
                if info.name.startswith("/") or ".." in parts or "" in parts or "." in parts:
                    raise Refused(f"a member's name is not a plain path: {info.name!r}")
                if not info.isfile():
                    raise Refused(f"a member is not a plain file: {info.name!r}")
                inside = next((parts[2:] for top in (RELATIVE, WORK_RELATIVE) if "/".join(parts[:2]) == top), [])
                if not inside:
                    raise Refused(f"a member is outside the two folders: {info.name!r}")
                own = {*SOURCE_FILES, "replay.py", "sort.py"} if parts[0] == "experiments" else set()
                if inside[0] in own:
                    raise Refused(f"a member is a file that is not the harness's to write: {info.name!r}")
                if info.name.lower() in seen:
                    raise Refused(f"a member is there twice: {info.name!r}")
                seen.add(info.name.lower())
                target = step.root.joinpath(*parts) if parts[0] == "experiments" else step.work.joinpath(*inside)
                top = step.root if parts[0] == "experiments" else step.work
                above = [one for one in target.parents if one != top and one.is_relative_to(top)]
                if any(os.path.lexists(one) and (one.is_symlink() or not one.is_dir()) for one in above):
                    raise Refused(f"a member would go through what is no folder: {info.name!r}")
                data = archive.extractfile(info).read()
                if os.path.lexists(target) and (target.is_symlink() or not target.is_file() or target.read_bytes() != data):
                    raise Refused(f"a file that is there would change: {info.name}")
                members.append((target, data))
        for target, data in members:
            if not target.exists():
                target.parent.mkdir(parents=True, exist_ok=True)
                partial = target.with_name(target.name + ".partial")
                partial.write_bytes(data)
                os.replace(partial, target)
        print(f"{len(members)} files are in place.")
        return 0
    finally:
        lock.close()


# ------------------------------------------------------------------------------------------------- self-test

FAST = 0.2                   # how often the self-test looks at the processes, in seconds
MADE_UP_ADDRESS = "made.up" + "@" + "example.invalid"

STAND_IN_TELLTALE = r'''#!@PYTHON@
"""A stand-in for telltale: it writes what do/<package>-<number>.json says, and notes each call."""
import json, os, signal, subprocess, sys, time
from pathlib import Path
world, command = Path("@WORLD@"), sys.argv[1]
given = dict(zip(sys.argv[2::2], sys.argv[3::2]))

def read(path):
    try: return json.loads(Path(path).read_text())
    except (OSError, ValueError): return {}

if command == "receipt":
    mutants, before = read(given["--mutants"]), read(given["--fail-before"])
    which = mutants["commit"]
else:
    which = (Path(given["--project"]) / "which").read_text().strip()
do = read(world / "do" / f"{which}.json")
second = command == "fail-before" and "--time-limit" not in given
with open(world / "calls.jsonl", "a") as written:
    written.write(json.dumps({"command": command, "which": which, "second": second, "names": sorted(os.environ),
                              "deadline": os.environ.get("TELLTALE_DEADLINE"), "limit": given.get("--time-limit"),
                              "jobs": os.environ.get("TELLTALE_JOBS")}) + "\n")

def hang(name):
    """Never ends, with a child in a session of its own and one that has left the tree."""
    child = ("import os, sys, time\nif sys.argv[2] == 'left' and os.fork():\n    time.sleep(1.5)\n    sys.exit(0)\n"
             "os.setsid()\nopen(sys.argv[1], 'w').write(str(os.getpid()))\ntime.sleep(1000)")
    for kind in ("session", "left"):
        subprocess.Popen([sys.executable, "-c", child, str(world / f"{name}-{kind}.pid"), kind])
    (world / f"{name}.pid").write_text(str(os.getpid()))
    while True: time.sleep(1)

def hang_once(name):
    if do.get(name) and not (world / f"{name}.over").exists():
        (world / f"{name}.over").write_text("")
        hang(name)

if command == "fail-before":
    work = Path(given["--work"])
    work.mkdir(parents=True)
    if second:
        hang_once("secondHangsOnce")
        if do.get("secondHangs"): hang("secondHangs")
    else:
        hang_once("hangsOnce")
        if do.get("hangs"): hang("hangs")
        if do.get("endedBySignal") and not (world / "signal.over").exists():
            (world / "signal.over").write_text("")
            os.kill(os.getppid(), signal.SIGKILL)
            time.sleep(1)
        if do.get("bigLog"): (work / "with.log").write_text("x" * 5000001)
    output = {"result": "noTestNotices", "reason": None,
              "tests": {"failWithoutIt": [], "withTheChange": 7, "passedWithTheChange": 7, "notReportedWithoutIt": 0}}
    output.update(do.get("second" if second and "second" in do else "failBefore", {}))
    Path(given["--out"]).write_text(json.dumps(output))
    Path(given["--times"]).write_text(json.dumps({"parts": [{"name": one, "seconds": 1} for one in do.get("parts", ["git", "build"])]}))
elif command == "mutants":
    attempt = Path(given["--work"]) / "attempt-1"
    attempt.mkdir(parents=True)
    (attempt / "plan.log").write_text("")
    started = do.get("started", True)
    if started: (attempt / "run.log").write_text("")
    survived, not_reached = do.get("unnoticed", [0, 0])
    output = {"commit": which, "status": "judged", "reason": None, "baseline": {"tests": 7} if started else None,
              "attempts": [{"ended": "ran" if started else "noMutants"}],
              "counts": {"mutants": {"total": 3, "killed": 3 - survived - not_reached, "survived": survived,
                                     "notReached": not_reached, "notDeterminable": 0}}}
    output.update(do.get("mutants", {}))
    Path(given["--out"]).write_text(json.dumps(output))
else:
    folder, kind = Path(given["--out-dir"]), do.get("receipt")
    folder.mkdir(parents=True)
    each = {"judged": mutants["status"] == "judged", "reason": mutants["reason"], "mutants": mutants["counts"]["mutants"],
            "lines": {"changed": 5, "withMutants": 2}}
    if kind == "spoiled": each.pop("mutants")
    (folder / "receipt.json").write_text(json.dumps({"withoutTheChange": before, "withEachLineChanged": each}))
    if kind != "none": (folder / "receipt.md").write_text("" if kind == "empty" else "# Receipt\n\nOne line.\n")
    (folder / "receipt.sarif").write_text("{}")
    sys.exit(1 if kind == "status1" else 0)
'''

STAND_IN_SWIFT = r'''#!/bin/bash
world=@WORLD@
if [ "$1" = --version ]; then
  echo "Apple Swift version $(cat "$world/swift-version") (made-up)"; echo "Target: made-up"; exit 0
fi
if [ "$2" = -c ]; then
  product=${!#}
  mkdir -p .build/release && cp "$world/stand-ins/$product" .build/release/ && chmod +x ".build/release/$product"
  exit
fi
said=$(cat "$world/do/$(cat which).$1" 2> /dev/null || echo 0)
echo "swift $*" >> "$world/swift.log"
[ "$said" != hang ] || { sleep 1000 & while true; do sleep 1; done; }
exit "$said"
'''

STAND_IN_GIT = r'''#!/bin/bash
# git, but for a checkout of a commit that is to fail: as many times as the file named after it says.
file=@WORLD@/no-checkout/${!#}
if [ -f "$file" ]; then
  left=$(cat "$file")
  if [ "$left" -gt 0 ]; then echo $((left - 1)) > "$file"; echo "a made-up failure" >&2; exit 1; fi
fi
exec /usr/bin/git "$@"
'''

STAND_IN_GH = r'''#!@PYTHON@
"""A stand-in for gh: it answers the two queries and the list of files from github.json, a page at a time."""
import json, sys
from pathlib import Path
world, arguments = Path("@WORLD@"), sys.argv[1:]
data = json.loads((world / "github.json").read_text())
with open(world / "gh.jsonl", "a") as written: written.write(json.dumps(arguments) + "\n")
if arguments[:2] == ["api", "graphql"]:
    given = dict(one.split("=", 1) for one in arguments[3::2])
    pulls = data[given["owner"] + "/" + given["name"]]
    if "defaultBranchRef" in given["query"]:
        answer = {"defaultBranchRef": {"name": "main", "target": {"oid": pulls["tip"]}}}
    else:
        assert given["base"] == "main" and "states: MERGED" in given["query"]
        size, start = data["pageSize"], int(given.get("after", "0"))
        nodes = pulls["pulls"][start:start + size]
        answer = {"pullRequests": {"totalCount": pulls.get("totalCount", len(pulls["pulls"])), "nodes": nodes,
                  "pageInfo": {"hasNextPage": start + size < len(pulls["pulls"]), "endCursor": str(start + size)}}}
    print(json.dumps({"data": {"repository": answer}}))
else:
    parts = arguments[4].split("?")[0].split("/")
    for one in data["/".join(parts[1:3])]["files"][parts[4]]: print(json.dumps(one))
'''


def case(name, seen, wanted):
    return name, seen == wanted, seen, wanted


def said_by(function, *arguments, **named):
    """(what a function returns, or the text it refuses with; all it wrote to standard output)."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        try:
            result = function(*arguments, **named)
        except (Refused, CannotGoOn) as why:
            result = str(why)
    return result, out.getvalue()


def quiet_git(folder, *arguments, stdin=None):
    environment = {"PATH": "/usr/bin:/bin", "HOME": str(folder), "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1",
                   "GIT_AUTHOR_NAME": "Made Up", "GIT_COMMITTER_NAME": "Made Up", "GIT_AUTHOR_EMAIL": MADE_UP_ADDRESS,
                   "GIT_COMMITTER_EMAIL": MADE_UP_ADDRESS}
    done = subprocess.run(["git", *arguments], cwd=folder, capture_output=True, env=environment, input=stdin)
    if done.returncode != 0:
        raise RuntimeError(f"git {arguments[0]}: {done.stderr.decode()[-300:]}")
    return done.stdout.decode()


def made_up_history(folder, commits):
    """A repository whose main branch has these commits, each {path: bytes, or None to remove it}; or a pair of that and
    the paths of a second parent. Returns their ids."""
    folder.mkdir(parents=True)
    quiet_git(folder, "init", "-q", "-b", "main")
    stream, marks = [], []

    def commit(branch, mark, files, parents):
        stream.append(f"commit refs/heads/{branch}\nmark :{mark}\ncommitter Made Up <{MADE_UP_ADDRESS}> "
                      f"{1780000000 + mark} +0000\ndata 1\nx\n".encode())
        stream.extend(f"{kind} :{parent}\n".encode() for kind, parent in zip(("from", "merge"), parents))
        for path, content in files.items():
            stream.append(f"D {path}\n".encode() if content is None
                          else f"M 100644 inline {path}\ndata {len(content)}\n".encode() + content + b"\n")
        stream.append(b"\n")
    mark = 0
    for one in commits:
        files, beside = one if isinstance(one, tuple) else (one, None)
        parents = marks[-1:]
        if beside is not None:
            mark += 1
            commit("beside", mark, beside, parents)
            parents = [*parents, mark]
        mark += 1
        commit("main", mark, files, parents)
        marks.append(mark)
    quiet_git(folder, "fast-import", "--quiet", "--force", "--export-marks=marks", stdin=b"".join(stream))
    ids = dict(line.split() for line in (folder / "marks").read_text().splitlines())
    (folder / "marks").unlink()
    return [ids[f":{one}"] for one in marks]


def day(number):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(1780315200 + number * 86400))       # from 2026-06-01 on


WORLD_PACKAGES = ("made/one", "made/two", "made/three", "made/four")


def make_world(base, counts=(26, 26, 26, 26), frozen_files=None, locked=None, telltale=None):
    """A checkout, four public packages, GitHub, Swift and telltale, all made up, in a temporary folder. The checkout has
    action/checks.sh as it is here. Each package has as many merged pull requests as `counts` says, each of which
    changes the file `which`, that names it, and a source file. For the second part: more files of the frozen commit,
    {path: bytes}; the text of a locked file, {name: text}; another stand-in for telltale."""
    base = Path(base).resolve()
    for name in ("do", "no-checkout", "stand-ins", "bin", "home"):
        (base / name).mkdir(parents=True)

    def put(path, text):
        path.write_text(text.replace("@WORLD@", str(base)).replace("@PYTHON@", sys.executable))
        path.chmod(0o755)
    put(base / "stand-ins/telltale", telltale or STAND_IN_TELLTALE)
    put(base / "stand-ins/swift-mutator", "#!/bin/bash\nexit 0\n")
    for name, text in (("swift", STAND_IN_SWIFT), ("git", STAND_IN_GIT), ("gh", STAND_IN_GH), ("jq", "#!/bin/bash\n")):
        put(base / "bin" / name, text)
    (base / "swift-version").write_text(SWIFT)
    (base / "uuid").write_text("MADE-UP-UUID")
    github = {"pageSize": 10}
    for repo, count in zip(WORLD_PACKAGES, counts):
        name = repo.split("/")[1]
        commits = [{"which": f"{name}-{number}\n".encode(), "Sources/A/a.swift": b"let a = %d\n" % number}
                   for number in range(count + 1)]
        commits[2] = (commits[2], {"beside": b"x\n"})
        ids = made_up_history(base / "remotes" / name, commits)
        github[repo] = {"tip": ids[-1], "files": {str(number): [{"filename": path, "status": "modified", "patch": "@@"}
                                                                for path in ("Sources/A/a.swift", "which")]
                                                  for number in range(1, count + 1)},
                        "pulls": [{"number": number, "mergedAt": day(number), "baseRefName": "main",
                                   "mergeCommit": {"oid": ids[number]}, "changedFiles": 2, "additions": 2, "deletions": 2}
                                  for number in range(1, count + 1)]}
    (base / "github.json").write_text(dump(github))
    pinned = made_up_history(base / "remotes/SwiftMutator", [{"Package.swift": b"// made up\n"}])[0]
    root = base / "root"
    frozen = made_up_history(root, [{
        "Package.swift": b"// made up\n", "Sources/T/t.swift": b"// a Mac, a vm\n", ".gitignore": b".work/\n",
        "regression/expected/a.txt": b"a mac\n", "Tests/T/t.swift": b"// made up\n",
        "action/checks.sh": (ROOT / "action/checks.sh").read_bytes(), **(frozen_files or {})}])[0]
    quiet_git(root, "checkout", "-q", "main")
    folder = root / RELATIVE
    folder.mkdir(parents=True)
    for name in SOURCE_FILES[:-1]:
        (folder / name).write_text((locked or {}).get(name, f"{name}, made up\n"))
    (folder / "lock.json").write_text(dump({
        "files": {name: sha256_of(folder / name) for name in SOURCE_FILES[:-1]},
        "tools": {"telltale": frozen, "SwiftMutator": pinned},
        "packages": {"primary": list(WORLD_PACKAGES[:3]), "backup": [WORLD_PACKAGES[3]]}}))
    shutil.copyfile(Path(__file__).resolve(), folder / "replay.py")
    commit_world(base, "The lock")
    return base


def commit_world(base, message):
    quiet_git(base / "root", "add", "-A")
    quiet_git(base / "root", "commit", "-q", "-m", message)


PLANTED = {"TELLTALE_DEADLINE": "1", "TELLTALE_TIMEOUT": "1", "GIT_DIR": "/nowhere", "GIT_EXTERNAL_DIFF": "false",
           "GH_TOKEN": "gh" + "p_" + "x" * 30, "LC_SECRET": "a secret", "SSH_AUTH_SOCK": "/nowhere"}


def world_step(base, **other):
    """The Step of a made-up world, with a shell's environment that holds what must not be passed on."""
    base = Path(base).resolve()
    named = read_json(base / "step.json") or {}
    environ = {"PATH": f"{base / 'bin'}:/usr/bin:/bin:/usr/sbin:/sbin", "HOME": str(base / "home"), "USER": "made-up",
               "TMPDIR": tempfile.gettempdir(), "LANG": "en_US.UTF-8", **PLANTED}
    return Step(base / "root", **{
        "lock_sha256": sha256_of(base / "root" / RELATIVE / "lock.json"), "environ": environ,
        "read_uuid": lambda: (base / "uuid").read_text(), "remote": lambda repo: str(base / "remotes" / repo.split("/")[1]),
        "gh": str(base / "bin/gh"), "keep_awake": False, "interval": FAST, "end_wait": 5, "disk_needed": 0, "limit": 60,
        "second_limit": 60, "p1_limit": 60,
        "self_test_command": ["/bin/echo", "3 of 3 cases as they should be."], **named, **other})


def beside(base, name, **other):
    """The Step of a made-up world with a work folder of its own, and the world's clones, programs, setup and salt."""
    step, whole = world_step(base, work=base / name, **other), world_step(base)
    step.work.mkdir()
    for one in ("repos", "tool"):
        (step.work / one).symlink_to(whole.work / one)
    for one in ("setup.json", "salt"):
        shutil.copyfile(whole.work / one, step.work / one)
    note_versions(step)
    return step


def world_command(base, command):
    """For the self-test: a command of a made-up world, in this process, which another started to be ended."""
    return {"run": run, "pilot": pilot}[command](world_step(base))


def started_elsewhere(base, command):
    """A command on the made-up world in a process of its own. It heeds the three signals also where this test was started
    with nohup or behind an &, which hand down that they are ignored."""
    code = ("import importlib.util, signal, sys\nfor one in (signal.SIGHUP, signal.SIGINT, signal.SIGTERM):\n"
            "    signal.signal(one, signal.SIG_DFL)\nspec = importlib.util.spec_from_file_location('replay', sys.argv[1])\n"
            "module = importlib.util.module_from_spec(spec)\nspec.loader.exec_module(module)\n"
            "sys.exit(module.world_command(sys.argv[2], sys.argv[3]))")
    return subprocess.Popen([sys.executable, "-B", "-c", code, str(Path(__file__).resolve()), str(base), command],
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)


def wait_for(condition, seconds=30):
    until = time.monotonic() + seconds
    while time.monotonic() < until:
        if condition():
            return True
        time.sleep(0.1)
    return False


def pids_of(base, name):
    return [int((base / f"{name}{kind}.pid").read_text()) for kind in ("", "-session", "-left")]


def pids_there(base, name):
    return all((base / f"{name}{kind}.pid").is_file() and (base / f"{name}{kind}.pid").read_text()
               for kind in ("", "-session", "-left"))


def calls(base, **wanted):
    path = base / "calls.jsonl"
    found = [json.loads(line) for line in path.read_text().splitlines()] if path.is_file() else []
    return [one for one in found if all(one[key] == value for key, value in wanted.items())]


def do(base, which, **what):
    (base / "do" / f"{which}.json").write_text(json.dumps(what))


OVER = "the time limit of 2460 s for this check was reached while the project was built and tested without the change, so the check ended there"
NO_TIME = "no time was left for this check, whose time limit was 0 s, so nothing was built and no test was run"
NOT_BUILT = "with the change, the project does not build or its tests do not pass (swift test ended with status 1)"


def tests_of(names=(), counted=7, passed=7, unreported=0):
    return {"failWithoutIt": list(names), "withTheChange": counted, "passedWithTheChange": passed,
            "notReportedWithoutIt": unreported}


def rule_cases(base):
    """The rule of the sample, on made-up answers and repositories."""
    binary = b"\0\1\2" * 40
    text = b"".join(b"line %d\n" % number for number in range(20))
    quoted = 'sp\u00e9cial "q".txt'
    commits = [
        {"Sources/A/a.swift": b"a\n", "Sources/A/old.swift": text, "image": binary, "Sources/A/gone.swift": b"b\n",
         ".gitattributes": b"*.swift -diff\n", quoted: b"x\n"},
        {"Sources/A/a.swift": b"b\nc\n"},                                                                       # 1
        {"Sources/A/old.swift": None, "Sources/A/new.swift": text + b"more\n"},                                 # 2 renamed
        {"Sources/A/a.swift": b"d\nc\n", "image": binary + b"\1"},                                              # 3 binary
        {"Sources/A/gone.swift": None},                                                                         # 4 removed
        {"Sources/A/new.swift": None, "Other/new.swift": text + b"more\n"},                                     # 5 moved out
        {"Sources/A/a.swift": b"e\nc\n", "Other/more.txt": b"x\n"},                                             # 6
        {"Sources/A/a.swift": b"f\nc\n"},                                                                       # 7
        {"Sources/A/a.swift": b"g\nc\n", quoted: b"y\n"},                                                     # 8 a name git quotes
    ]
    ids = made_up_history(base / "rule" / "remotes" / "one", commits)
    root = base / "rule" / "root" / RELATIVE
    root.mkdir(parents=True)
    (root / "lock.json").write_text(dump({"files": {}, "tools": {}, "packages": {"primary": ["made/one"], "backup": []}}))
    step = Step(base / "rule" / "root", remote=lambda repo: str(base / "rule/remotes/one"), environ=dict(os.environ))
    clone_public(step, "made/one")

    def file(name, status="modified", previous=None):
        return {"filename": name, "status": status, **({"previous_filename": previous} if previous else {})}

    a = file("Sources/A/a.swift")

    def pull(number, merge, files, added, removed, merged=None, count=None, base_ref="main"):
        return {"number": number, "mergedAt": merged or day(number), "baseRefName": base_ref, "mergeCommit": merge,
                "changedFiles": len(files) if count is None else count, "additions": added, "deletions": removed,
                "files": files}

    def ruled(*pulls):
        answers = {"made/one": {"package": "made/one", "asked": "x", "defaultBranch": "main", "defaultBranchCommit": ids[-1],
                                "totalCount": len(pulls), "pullRequests": list(pulls)}}
        candidates, left_out, looked = apply_rule(step, answers)
        return ([(one["rank"], one["pullRequest"]) for one in candidates["made/one"]],
                [(one["pullRequest"], one["reason"], one.get("why") or one.get("differ")) for one in left_out],
                looked["made/one"])
    good = (ids[1], [a], 2, 1)
    renamed = [file("Sources/A/new.swift", "renamed", "Sources/A/old.swift")]
    results = [
        case("the window: its first second is in, the second before it is not, its last second is in and its end is not",
             ruled(pull(1, *good, merged="2025-06-08T00:00:00Z"), pull(2, *good, merged="2025-06-07T23:59:59Z"),
                   pull(3, *good, merged="2026-12-24T23:59:59Z"), pull(4, *good, merged="2026-12-25T00:00:00Z")),
             ([(1, 3), (2, 1)], [], 2)),
        case("two merged in one second: the higher number is first",
             ruled(pull(8, *good, merged=day(1)), pull(11, *good, merged=day(1)), pull(9, *good, merged=day(2)))[0],
             [(1, 9), (2, 11), (3, 8)]),
        case("a renamed file is taken by both its names, and its lines are those that differ within it",
             ruled(pull(1, ids[2], renamed, 1, 0)), ([(1, 1)], [], 1)),
        case("a renamed file whose lines GitHub gives as all of both: not the same change, by the totals",
             ruled(pull(1, ids[2], renamed, 21, 20)),
             ([], [(1, NOT_THE_SAME, {"totals": {"git": [1, 0], "gitHub": [21, 20]}})], 1)),
        case("a binary file adds and removes none, and a .gitattributes in the repository is not read",
             ruled(pull(1, ids[3], [a, file("image")], 1, 1)), ([(1, 1)], [], 1)),
        case("a source file that was removed counts; one that was moved out of Sources/ does not",
             ruled(pull(1, ids[4], [file("Sources/A/gone.swift", "removed")], 0, 1),
                   pull(2, ids[5], [file("Other/new.swift", "renamed", "Sources/A/new.swift")], 0, 0)), ([(1, 1)], [], 1)),
        case("a name git writes in quotes is read", ruled(pull(1, ids[8], [a, file(quoted)], 2, 2)),
             ([(1, 1)], [], 1)),
        case("not the same change, by the paths: another file, and one more on GitHub",
             ruled(pull(1, ids[6], [a, file("Other/else.txt")], 2, 1)),
             ([], [(1, NOT_THE_SAME, {"paths": {"onlyInGit": ["Other/more.txt"], "onlyOnGitHub": ["Other/else.txt"]}})], 1)),
        case("could not be compared: no merge commit, one that is not in the clone, one with no parent, a short list, and a "
             "short list with no source file in it; the next ones are taken",
             ruled(pull(9, None, [a], 2, 1), pull(8, "0" * 40, [a], 2, 1), pull(7, ids[0], [a], 2, 1),
                   pull(6, ids[1], [a], 2, 1, count=2), pull(5, ids[1], [file("README.md")], 2, 1, count=2), pull(1, *good)),
             ([(1, 1)], [(9, NOT_COMPARED, "GitHub gives no merge commit"),
                         (8, NOT_COMPARED, "the merge commit is not in the clone"),
                         (7, NOT_COMPARED, "the merge commit's first parent is not in the clone"),
                         (6, NOT_COMPARED, "GitHub's list of files is shorter than its count"),
                         (5, NOT_COMPARED, "GitHub's list of files is shorter than its count")], 6)),
        case("not eligible, and in no count: another base, no file, 11 files, no file under Sources/, one below another "
             "Sources/, one that is not Swift",
             ruled(pull(1, *good, base_ref="next"), pull(2, ids[1], [], 0, 0), pull(3, ids[1], [a] * 11, 0, 0),
                   pull(4, ids[1], [file("Tests/a.swift")], 0, 0), pull(5, ids[1], [file("Plugin/Sources/a.swift")], 0, 0),
                   pull(6, ids[1], [file("Sources/A/a.c")], 0, 0)), ([], [], 0)),
        case("the rule looks as far as rank 24 and no further",
             (lambda seen: (len(seen[0]), seen[0][-1], seen[2]))(ruled(*(pull(number, *good) for number in range(1, 31)))),
             (24, (24, 7), 24)),
    ]
    step.environ = {**os.environ, "GIT_EXTERNAL_DIFF": "false", "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "diff.noprefix",
                    "GIT_CONFIG_VALUE_0": "true", "GIT_DIR": "/nowhere"}
    return [*results, case("git's variables in the shell do not reach the comparison", ruled(pull(1, *good))[0], [(1, 1)])]


def reason_cases():
    """The table of P3 against the Swift source it was made from and the outputs that are kept in this repository."""
    sources = {name: re.sub(r'"\s*\n\s*\+ "', "", (ROOT / "Sources/TelltaleCore" / name).read_text())
               for name in {one[0] for one in P3_REASONS}}

    def in_source(file, words):
        pieces = [re.escape(piece) for piece in words.split("…")]
        return re.search(r"[^\n]*?".join(pieces), sources[file].replace('\\"', '"')) is not None
    found, unknown, unchanged = 0, [], set()
    for path in sorted([*(ROOT / "regression/expected").glob("*/*/*.json"),
                        *(ROOT / "experiments/phase4-step3/rows").glob("*/*.json")]):
        output = read_json(path)
        if path.name in ("fail-before.json", "mutants.json") and output.get("reason"):
            found += 1
            kind = reason_kind(output["reason"])
            if kind is None:
                unknown.append(str(path.relative_to(ROOT)))
            elif kind == UNCHANGED:
                unchanged.add(path.parent.name)
    guards = {
        "FailBefore.swift": ("let withRun", "// What to undo, again", FB), "MutantsRun.swift": ("let baselineRun", "report.baseline =", MR)}
    between = {file: len(re.findall(r"refuse\(|finish\(", sources[file].split(begin)[1].split(end)[0]))
               for file, (begin, end, _) in guards.items()}
    good = {"result": "noTestNotices"}, {"status": "judged"}

    def p3(fail_before=None, mutants=None):
        return gate_p3(good[0] if fail_before is None else fail_before, good[1] if mutants is None else mutants)[0]

    def silent(reason):
        return {"result": "notDeterminable", "reason": reason}
    return [
        case("each reason of P3's table is in the Swift source, in the file it names",
             [one[1] for one in P3_REASONS if not in_source(one[0], one[1])], []),
        case("the guards behind each check's run of the project with nothing changed are as many as the table's",
             between, {file: sum(one[0] == file and one[2] == UNCHANGED for one in P3_REASONS) for file in guards}),
        case("every reason in the outputs that are kept is in the table, and those of a project that fails are the known ones",
             (found > 30, unknown, sorted(unchanged)), (True, [], ["failing", "failing-with", "p3-broken-manifest"])),
        case("P3: both judged; without the change it does not build; a comment alone; time over; the project does not "
             "build; its reports hold no test; mutants the same; a reason that is not in the table; no output; no output "
             "beside a fail",
             [p3(), p3({"result": "doesNotBuildWithoutIt"}), p3(silent(
                 "the change alters the files to undo in blank and comment lines alone, so nothing was built and no test was run")),
              p3(silent(OVER)), p3(silent(NOT_BUILT)), p3(silent("with the change, the test runner's reports hold no test")),
              p3(None, {"status": "nothingJudged", "reason": "the unchanged project's test run names no test"}),
              p3(silent("something new")), p3(None, {}), p3(silent(NOT_BUILT), {})],
             ["pass", "pass", "pass", "pass", "fail", "fail", "fail", "unknown", "unknown", "fail"]),
        case("a reason that is not in the table is named", gate_p3(silent("something new"), good[1])[2],
             ["fail-before: something new"]),
    ]


def gate_cases():
    def part(status=0, at_limit=False):
        return {"status": status, "endedAtLimit": at_limit, "seconds": 1.0}

    def result(outcome="O1", seconds=1200.0, **more):
        return {"outcome": outcome, "seconds": seconds, "status": 0, "outOfTime": ["mutants"], **more}
    return [
        case("P1: both good; the build fails; the tests fail; each ended at its limit; none left a status",
             [gate_p1({"build": one, "test": other})[0] for one, other in (
                 (part(), part()), (part(1), None), (part(), part(1)), (part(None, True), None), (part(), part(None, True)),
                 (part(), None), (None, None))],
             ["pass", "fail", "fail", "fail", "fail", "unknown", "unknown"]),
        case("P2: 20 minutes; a thousandth more; a check out of time; ended at the limit; no receipt; a receipt that cannot "
             "be read; that and too long",
             [gate_p2(one, 1200)[0] for one in (result(), result(seconds=1200.001), result("O2"), result("O3"),
                                                result("O4", status=1), result(None), result(None, 1201))],
             ["pass", "fail", "fail", "fail", "fail", "unknown", "fail"]),
    ]


def outcome_cases(base):
    """O1 to O4, on files in a folder; O5 and the first four again are in the made-up run."""
    folder = base / "outcome"
    folder.mkdir()

    def told(status=0, at_limit=False, lines=("The receipt is made.",), without=None, each=None, text="# Receipt\n"):
        (folder / "receipt.md").write_text(text)
        (folder / "receipt.json").write_text(json.dumps({
            "withoutTheChange": {"result": "noTestNotices", **(without or {})},
            "withEachLineChanged": {"judged": True, "mutants": {"survived": 0, "notReached": 0}, **(each or {})}}))
        try:
            found = outcome_of(status, at_limit, [(0, one) for one in lines], folder)
        except Unread:
            return "unread"
        return found["outcome"], found["outOfTime"], found["unnoticed"]
    counted = {"mutants": {"survived": 1, "notReached": 2}}
    note = "Not all logs are kept: of the 1 file, 0 are whole, 1 is cut to its last 5 MB and 0 are left out."
    before = {"result": "notDeterminable", "tests": tests_of(counted=9, passed=8)}
    return [
        case("O1, with the two counts taken together", told(each=counted), ("O1", [], 3)),
        case("O2 by fail-before, with the counts of its first run left in the output", told(without={**before, "reason": OVER}),
             ("O2", ["fail-before"], 0)),
        case("O2 by mutants, which judged nothing and so lists none", told(each={"judged": False, "reason": NO_TIME}),
             ("O2", ["mutants"], 0)),
        case("O2 by both", told(without={**before, "reason": NO_TIME}, each={"judged": False, "reason": OVER})[:2],
             ("O2", ["fail-before", "mutants"])),
        case("a reason that only holds the words of a time limit is not one",
             told(without={**before, "reason": f"the change touches {OVER}, which is no test target's"})[0], "O1"),
        case("O3 whatever files are there", told(None, True), ("O3", [], None)),
        case("O4: a receipt.md without status 0; status 0 with an empty one",
             (told(1)[0], told(0, text=" \n")[0]), ("O4", "O4")),
        case("O4's reason has the last line as it is, and the line before the note on the logs is beside it",
             (outcome_of(1, False, [(0, "It failed."), (1, ""), (2, note)], folder)["reason"],
              last_lines([(0, "It failed."), (1, ""), (2, note)]), last_lines([(0, "It failed.")]), last_lines([(0, note)])),
             (f"the script ended with status 1: {note}", (note, "It failed."), ("It failed.", None), (note, None))),
        case("a receipt whose counts cannot be read is not guessed at",
             (told(each={"mutants": {}}), told(each={"mutants": {"survived": True, "notReached": 0}}), told(each={"judged": None})),
             ("unread",) * 3),
        case("the seconds of the checks, fail-before first",
             check_seconds([(1.0, "telltale fail-before is given a time limit of 9 s"), (5.0, "telltale fail-before ended with status 0"),
                            (5.1, "telltale mutants is given"), (9.0, "telltale mutants ended with status 1"),
                            (9.5, "The receipt is made.")]), {"failBefore": 5.0, "mutants": 4.0, "receipt": 0.5}),
        case("the same where the script ended early", check_seconds([(5.0, "telltale fail-before ended with status 2")]),
             {"failBefore": 5.0, "mutants": None, "receipt": None}),
    ]


def flake_cases():
    def output(result="testsNotice", tests=None, **more):
        return {"result": result, "tests": tests or tests_of(["a"]), **more}
    first = output()
    silent = output("notDeterminable", tests_of())

    def verdict(one, other, at_limit=False):
        return compare_runs(one, other, at_limit)[0]
    return [
        case("the same: nothing differs; something else than result and tests does",
             (verdict(first, output()), verdict(first, output(reason="x"))), ("the same",) * 2),
        case("a flake: result alone; failWithoutIt alone; withTheChange alone; passedWithTheChange alone",
             (verdict(output(tests=tests_of()), output("noTestNotices", tests_of())), verdict(first, output(tests=tests_of(["b"]))),
              verdict(first, output(tests=tests_of(["a"], 8, 7))), verdict(first, output(tests=tests_of(["a"], 7, 6)))),
             ("a flake",) * 4),
        case("a flake by the tests that passed with the change, whatever result is: as many tests in both and above 0",
             (verdict(silent, output("notDeterminable", tests_of(passed=6))), verdict(first, output("notDeterminable", tests_of(passed=6)))),
             ("a flake",) * 2),
        case("a disagreement: one run judged nothing; one did not build; more tests in one where nothing was judged; tests "
             "without the change that are in no report",
             (verdict(first, silent), verdict(first, output("doesNotBuildWithoutIt", tests_of(unreported=7))),
              verdict(silent, output("notDeterminable", tests_of(counted=8, passed=6))),
              verdict(first, output(tests=tests_of(["a"], unreported=1)))), ("a disagreement",) * 4),
        case("no tests in one of them is no flake", verdict(silent, output("notDeterminable", tests_of(counted=0, passed=0))),
             "a disagreement"),
        case("unknown: the first missing; the second missing; one that cannot be read; the time of the first over, and of the "
             "second, with counts that differ; the second ended by its limit",
             (verdict(None, first), verdict(first, None), verdict(first, {"result": "testsNotice"}),
              verdict(output("notDeterminable", tests_of(passed=6), reason=OVER), first),
              verdict(first, output("notDeterminable", tests_of(passed=6), reason=NO_TIME)), verdict(first, first, True)),
             ("unknown",) * 6),
    ]


def pilot_choice_cases(base):
    """Which rows a pilot runs, which packages pass, and what the sample is made of."""
    step = world_step(base)
    names = list(WORLD_PACKAGES)

    def ranked(*counts):
        return {repo: [{"rank": rank, "pullRequest": rank, "merged": "m", "mergeCommit": f"{repo}{rank}", "firstParent": "p"}
                       for rank in range(1, count + 1)] for repo, count in zip(names, counts)}

    def made(candidates, starts=lambda repo, rank: True, gates=lambda repo, rank: ("pass",) * 3):
        done = []
        while (chosen := next_pilot_row(step, candidates, done)) is not None:
            verdicts = dict(zip(("P1", "P2", "P3"), ({"verdict": one} for one in gates(chosen["package"], chosen["rank"]))))
            done.append({**chosen, "toolStartedABuild": starts(chosen["package"], chosen["rank"]), **verdicts})
        return done

    def order(done):
        return [(one["package"][5:], one["rank"], *(["again"] if one["repeat"] else [])) for one in done]

    def chosen(candidates, *failing, gate="P1", verdict="fail", rank=18):
        def gates(repo, at):
            return tuple(verdict if (repo[5:] in failing and at == rank and name == gate) else "pass"
                         for name in ("P1", "P2", "P3"))
        done = made(candidates, gates=gates)
        found = make_sample(step, candidates, [{"state": MADE, "P4": {"verdict": "pass"}, "rows": done, "ended": "t", "pilot": 1}])
        return [one[5:] for one in found["packages"]] if found else None
    full, twice = ranked(24, 24, 24, 24), [("one", 1, "again"), ("two", 1, "again")]
    both = [(name, rank) for name in ("one", "two", "three", "four") for rank in (1, 18)]
    sample_rows = make_sample(step, full, [{"state": MADE, "P4": {"verdict": "pass"}, "rows": made(full), "ended": "t", "pilot": 1}])["rows"]
    return [
        case("ranks 1 and 18 of each package, and then rank 1 of the first two again", order(made(full)), both + twice),
        case("more ranks one at a time until a row starts a build by the mutation tool",
             order(made(full, lambda repo, rank: repo != "made/two" or rank == 21))[2:7], [("two", rank) for rank in (1, 18, 19, 20, 21)]),
        case("as far as there are any, and no further than rank 24",
             (order(made(ranked(20, 24, 0, 0), lambda *_: False))), [("one", rank) for rank in (1, 18, 19, 20)]
             + [("two", rank) for rank in (1, 18, 19, 20, 21, 22, 23, 24)] + twice),
        case("more ranks also where a gate failed", order(made(ranked(24, 0, 0, 0), lambda repo, rank: rank == 19,
                                                              lambda *_: ("fail",) * 3)), [("one", 1), ("one", 18), ("one", 19), ("one", 1, "again")]),
        case("a package with 17 candidates has no row and fails; with 18 it passes",
             (order(made(ranked(17, 18, 18, 18))), chosen(ranked(17, 18, 18, 18))), (both[2:] + twice[1:], ["two", "three", "four"])),
        case("the first three that pass, with none and with each one failing",
             [chosen(full, *one) for one in ((), ("one",), ("two",), ("three",), ("four",))],
             [["one", "two", "three"], ["two", "three", "four"], ["one", "three", "four"], ["one", "two", "four"], ["one", "two", "three"]]),
        case("two failing: no sample", [chosen(full, "one", "two"), chosen(full, "three", "four")], [None, None]),
        case("each gate alone, and unknown, fails a package",
             [chosen(full, "one", gate=gate, verdict=verdict, rank=rank)[0] for gate in ("P1", "P2", "P3")
              for verdict in ("fail", "unknown") for rank in (1, 18)], ["two"] * 12),
        case("the three in turn, ranks 2 to 17: 48 rows",
             (len(sample_rows), [(one["row"], one["package"][5:], one["rank"]) for one in (*sample_rows[:4], sample_rows[-1])]),
             (48, [(1, "one", 2), (2, "two", 2), (3, "three", 2), (4, "one", 3), (48, "three", 17)])),
        case("a pilot whose P4 failed makes no sample",
             make_sample(step, full, [{"state": P4_FAILED, "P4": {"verdict": "fail"}, "rows": made(full), "ended": "t", "pilot": 1}]), None),
    ]


def ask_cases(base):
    step = world_step(base)
    data = json.loads((base / "github.json").read_text())
    data["made/one"]["totalCount"] = 27
    whole = (base / "github.json").read_text()
    (base / "github.json").write_text(dump(data))
    refused = said_by(ask, step)[0]
    (base / "github.json").write_text(whole)
    nothing = [step.kept(name).exists() for name in ("github", "candidates.json", "left-out.json")]
    first = said_by(ask, step)
    asked = [json.loads(line) for line in (base / "gh.jsonl").read_text().splitlines()]
    texts = [step.kept(name).read_bytes() for name in ("candidates.json", "left-out.json", "github/one.json")]
    again = said_by(ask, step)
    fields = set(re.findall(r"[A-Za-z]+", MERGED_QUERY.split("nodes")[1])) | set(re.findall(r"[A-Za-z]+", BRANCH_QUERY.split("{", 2)[2]))
    checked = said_by(candidates_check, step)
    kept = (step.step / "candidates.json").read_text()
    write_durably(step.step / "candidates.json", kept.replace('"rank": 3', '"rank": 4', 1))
    changed = said_by(candidates_check, step)[0]
    write_durably(step.step / "candidates.json", kept)
    shutil.rmtree(step.repos)
    elsewhere = said_by(clones, step)
    one = read_json(step.kept("github/one.json"))
    return [
        case("a number of pull requests that is not GitHub's count: nothing is written",
             ("27" in refused, "nothing is written" in refused, nothing), (True, True, [False] * 3)),
        case("GitHub is asked, all pages, and the counts are printed and no number of a pull request",
             (first[0], first[1].splitlines()[0], len(first[1].splitlines())),
             (0, "made/one: 26 merged, 24 eligible looked at, left out: 0 not the same change, 0 could not be compared; "
                 "24 remain (18 needed)", 4)),
        case("it asks page by page, and for the files of those alone the rule comes to",
             (sum("after=" in part for call in asked for part in call), sum("/files?" in part for call in asked for part in call)),
             (2 * 5, 4 * 24)),
        case("no title, text, author, label, comment or head's name is asked for",
             fields - {"nodes", "number", "mergedAt", "baseRefName", "mergeCommit", "oid", "changedFiles", "additions", "deletions",
                       "repository", "owner", "name", "defaultBranchRef", "target", "query", "String"}, set()),
        case("what is kept has only the fields the rule reads",
             (set(one), {key for pull in one["pullRequests"] for key in pull}, {key for pull in one["pullRequests"]
                                                                               for file in pull.get("files", []) for key in file}),
             ({"package", "asked", "defaultBranch", "defaultBranchCommit", "totalCount", "pullRequests"},
              {*MERGED_FIELDS, "files"}, {"filename", "status"})),
        case("it is asked once", ("asked once" in str(again[0]), texts), (True, [step.kept(name).read_bytes() for name in (
            "candidates.json", "left-out.json", "github/one.json")])),
        case("the rule again with no network is byte for byte the same, and a changed file is found", (checked[0], changed), (0, 1)),
        case("the clones on another machine", (elsewhere[0], missing_commits(step, read_candidates(step))), (0, {})),
    ]


def setup_cases(base):
    step = world_step(base)
    before = read_json(step.setup_file)
    (base / "swift-version").write_text("6.4.4")
    other = said_by(setup, step)[0]
    rehearsed = said_by(setup, step, rehearsal=True)[0]
    unused = said_by(pilot, step)[0]
    (base / "swift-version").write_text("6.4.2-dev")
    near = said_by(setup, step)[0]
    (base / "swift-version").write_text(SWIFT)
    good = said_by(setup, step)
    record = read_json(step.setup_file)
    program = step.telltale
    whole = program.read_bytes()
    program.write_bytes(whole + b"\n")
    changed = machine_problem(step, record)
    program.write_bytes(whole)
    (base / "uuid").write_text("ANOTHER")
    moved = machine_problem(step, record)
    (base / "uuid").write_text("MADE-UP-UUID")
    text = step.setup_file.read_text()
    return [
        case("another Swift is refused, one with more behind the number too; a rehearsal may have it, and nothing that "
             "counts uses it", (before, "ask for 6.4.2" in str(other), "ask for 6.4.2" in str(near), rehearsed,
                                "the setup has not been made" in str(unused)), (None, True, True, 0, True)),
        case("the two programs are made at their commits, and the record names no id and no name of the machine",
             (good[0], record["programs"]["telltale"]["commit"] == step.frozen, record["programs"]["swiftMutator"]["commit"] == step.pinned,
              len(record["machineToken"]), "MADE-UP-UUID" in text, any(name in text for name in step3.host_names() if len(name) > 5)),
             (0, True, True, 16, False, False)),
        case("the same machine holds; another checksum and another machine do not", (machine_problem(step, record), changed, moved),
             (None, "the two programs are not those of the setup, by their checksums and checkouts", "this is not the machine of the setup")),
    ]


def which(package, rank, count=26):
    """The name of the made-up pull request of a rank: the latest is the highest number."""
    return f"{package}-{count + 1 - rank}"


def pilot_cases(base):
    """Whole pilots of the made-up world: P4 failing, one that is stopped and goes on, and one with three packages."""
    failing = said_by(pilot, world_step(base, self_test_command=["/bin/echo", "2 of 3 cases as they should be."]))
    for rank in (1, 18, 19):
        do(base, which("two", rank), started=False, unnoticed=[1, 0])
    (base / "do" / f"{which('three', 18)}.test").write_text("1")
    do(base, which("one", 18), hangsOnce=True)
    process = started_elsewhere(base, "pilot")
    there = wait_for(lambda: pids_there(base, "hangsOnce"))
    pids = pids_of(base, "hangsOnce")
    process.send_signal(signal.SIGTERM)
    cut, _ = process.communicate(timeout=60)
    gone = [step3.gone(pid) for pid in pids]
    step = world_step(base)
    done = said_by(pilot, step)
    third = said_by(pilot, step)[0]
    records = pilot_records(step)
    rows = [(one["package"][5:], one["rank"], one["repeat"]) for one in records[-1]["rows"]]
    sampled = said_by(sample, step)
    checked = said_by(sample_check, step)[0]
    again = said_by(sample, step)[0]
    limited = said_by(choose_pilot, step, [{**records[0], "pilot": number} for number in (1, 2, 3)], read_setup(step), False, False)[0]
    words = done[1] + cut + sampled[1] + dump(records)
    return [
        case("P4 failing ends that pilot before any row", (failing[0], records[0]["state"], records[0]["rows"]), (1, P4_FAILED, [])),
        case("a pilot stopped in a script ends all of it, and goes on where it was",
             (there, process.returncode, gone, [one["cause"] for one in records[-1]["startsWithNoOutcome"]], len(records)),
             (True, 130, [True] * 3, [step3.CAUSE_STOPPED], 2)),
        case("the rows of the pilot, with ranks 19 and 20 of the package whose rows started no build", rows,
             [("one", 1, False), ("one", 18, False), ("two", 1, False), ("two", 18, False), ("two", 19, False), ("two", 20, False),
              ("three", 1, False), ("three", 18, False), ("four", 1, False), ("four", 18, False), ("one", 1, True), ("two", 1, True)]),
        case("P1 of one failing row fails its package, and the backup takes its place",
             (done[0], "made/three, rank 18: P1 fail" in done[1], sampled[0], read_json(step.kept("sample.json"))["packages"]),
             (0, True, 0, ["made/one", "made/two", "made/four"])),
        case("rows run twice are compared", [one["compared"]["verdict"] for one in records[-1]["rows"] if one["repeat"]], ["the same"] * 2),
        case("nothing is said of what a receipt lists", [word for word in ("unnoticed", "no test noticed", "listsUnnoticed", "One line")
                                                          if word in words], []),
        case("a pilot that was made stands, three are the most, and a sample is made once",
             ("sample.json is there" in str(third) or "stands" in str(third), "no more are" in limited, "is not changed once made" in str(again), checked),
             (True, True, True, 0)),
    ]


def second_machine_cases(base):
    """What `pilot` does with the record of another pilot. The records are made up; the choice is the function's."""
    step = world_step(base)
    note_versions(step)
    here = read_setup(step)
    there = {**here, "machineToken": "0" * 16}

    def record(number=1, state=MADE, machine=here, failing=(), harness=step.harness_now):
        return {"pilot": number, "state": state, "setup": machine, "harness": harness, "rows": [
            {"package": repo, "repeat": False, "P1": {"verdict": "fail" if repo[5:] in failing else "pass"}} for repo in WORLD_PACKAGES]}

    def chosen(*records, new=False, other=False):
        try:
            return choose_pilot(step, list(records), here, new, other)["pilot"]
        except Refused:
            return "refused"
    (pilot_folder(step, 7)).mkdir(parents=True)
    results = [
        case("a new pilot after P4 failed or the harness failed; not after one that was made; the third is the last",
             (chosen(record(state=P4_FAILED)), chosen(record(state=STOPPED)), chosen(record()), chosen(
                 record(1, P4_FAILED), record(2, STOPPED)), chosen(record(1, P4_FAILED), record(2, STOPPED), record(3, P4_FAILED))),
             (2, 2, "refused", 3, "refused")),
        case("an unfinished one goes on, with the harness it was begun with alone; --new gives it up",
             (chosen(record(7, UNDER_WAY)), chosen(record(7, UNDER_WAY, harness="other")), chosen(record(7, UNDER_WAY, harness="other"), new=True)),
             (7, "refused", 2)),
        case("on another machine: only where P1 failed for two packages, and with the flag",
             (chosen(record(machine=there, failing=("one", "two")), other=True), chosen(record(machine=there, failing=("one",)), other=True),
              chosen(record(machine=there, failing=("one", "two"))), chosen(record(failing=("one", "two")), other=True),
              chosen(record(state=UNDER_WAY, machine=there))), (2, "refused", "refused", "refused", "refused"))]
    remove(pilot_folder(step, 7))
    return results


def refusal_cases(base):
    """What `run` refuses. Each thing is put back before the next is tried."""
    root, step = base / "root", world_step(base)

    def problem():
        try:
            verify_lock(world_step(base, lock_sha256=step.lock_sha256))
            return run_problem(world_step(base, lock_sha256=step.lock_sha256))[0]
        except Refused as why:
            return str(why)

    def with_text(path, text):
        path, before = root / path, (root / path).read_bytes() if (root / path).is_file() else None
        path.write_text(text if before is None else before.decode() + text)
        found = problem()
        path.unlink() if before is None else path.write_bytes(before)
        return found
    found = [problem()]
    commit_world(base, "The sample")
    found.append(problem())
    found.append(with_text(f"{RELATIVE}/sample.json", "\n"))
    found.append(with_text(f"{RELATIVE}/RULES.md", "\n"))
    found.append(with_text(f"{RELATIVE}/lock.json", "\n"))
    found.append(with_text("Sources/T/t.swift", "\n"))
    found.append(with_text("Tests/T/new.swift", "\n"))
    found.append(with_text(".work/phase4-step5/tool/telltale/.build/release/telltale", "\n"))
    found.append(with_text(".work/phase4-step5/tool/telltale/action/checks.sh", "\n"))
    (base / "uuid").write_text("ANOTHER")
    found.append(problem())
    (base / "uuid").write_text("MADE-UP-UUID")
    (base / "swift-version").write_text("6.4.4")
    found.append(problem())
    (base / "swift-version").write_text(SWIFT)
    quiet_git(root, "commit", "-q", "--allow-empty", "-m", "x")
    (root / "Package.swift").write_text("// changed\n")
    commit_world(base, "A change of the tool")
    found.append(problem())
    quiet_git(root, "reset", "-q", "--hard", "HEAD~1")
    found.append(run_problem(world_step(base, disk_needed=10 ** 18))[0])
    found.append(problem())
    changed = "the two programs are not those of the setup, by their checksums and checkouts"
    return [case(name, seen, wanted) for name, seen, wanted in zip(
        ("a sample.json that is not committed", "all as it is to be", "a sample.json that differs from HEAD's", "a locked file that differs",
         "a lock.json that differs", "a frozen file that differs", "a file under a frozen path that is not tracked",
         "a program with another checksum", "another checks.sh", "another machine", "another Swift", "a frozen file that differs at HEAD",
         "too little disk", "all put back"), found,
        ("candidates.json is not committed as it is", None, "sample.json is not committed as it is",
         "what was locked is not as it was at the lock: RULES.md", "lock.json is not what it was at the lock",
         "the tool is frozen, and differs from its commit in Sources/T/t.swift",
         "the tool is frozen, and differs from its commit in Tests/T/new.swift", changed, changed, "this is not the machine of the setup",
         "the Swift on PATH is not the one of the setup", "the tool is frozen, and differs from its commit in Package.swift",
         "less than 1000000000 GB of the disk are free", None))]


SAID = (r"The run is under way since \S+Z\.", r"C5 was seen, at \S+Z\.", r"The run failed, at \S+Z: [^\n]+\.",
        r"The run has stopped, at \S+Z, after \d+ rows\.")


def not_allowed(text):
    """The lines of what was said that have none of the four forms, or that name a row, a package or a number they may
    not."""
    bad = []
    for line in text.splitlines():
        form = next((index for index, form in enumerate(SAID) if re.fullmatch(form, line)), None)
        rest = re.sub(r"\d{4}-\d\d-\d\dT[\d:]+Z", "", line)
        if form is None or "made/" in rest or re.search(r"\b(row|rank|pull request) \d", rest) or (
                form != 3 and re.search(r"\d", rest.replace("phase4-step5", "").replace("C5", ""))):
            bad.append(line)
    return bad


def run_cases(base):
    """A whole run of the made-up world, stopped from outside twice and gone on: each outcome, each verdict, a failure
    of the harness in one start and in three, the stop at the tenth, what was said, what was given to the scripts."""
    step = world_step(base)
    rows = read_json(step.kept("sample.json"))["rows"]
    names = {row["row"]: which(row["package"][5:], row["rank"]) for row in rows}
    named = {"result": "testsNotice", "tests": tests_of(["a"])}
    lists = {"unnoticed": [1, 0]}
    do(base, names[1], hangsOnce=True, unnoticed=[0, 1])
    do(base, names[2], failBefore={"result": "notDeterminable", "reason": OVER, "tests": tests_of(counted=7, passed=6)})
    do(base, names[3], hangs=True)
    do(base, names[4], receipt="status1", bigLog=True)
    do(base, names[5], failBefore=named, second={**named, "tests": tests_of(["b"])}, **lists)
    do(base, names[6], failBefore=named, second={"result": "notDeterminable", "reason": "without the change, x", "tests": tests_of()})
    do(base, names[7], failBefore=named, secondHangsOnce=True)
    (base / "no-checkout" / rows[7]["mergeCommit"]).write_text("3")
    do(base, names[9], endedBySignal=True, **lists)
    do(base, names[10], failBefore=named, secondHangs=True)
    do(base, names[11], mutants={"status": "nothingJudged", "reason": NO_TIME}, started=False, parts=["git"])
    (base / "no-checkout" / rows[11]["mergeCommit"]).write_text("1")
    for number in (13, 14, 16, 17, 18, 20, 21):
        do(base, names[number], **lists)
    (base / "hangsOnce.over").unlink()
    remove(base / "calls.jsonl")
    # The limit is for the two rows that never end. The first two parts of the run are in processes of their own.
    (base / "step.json").write_text(json.dumps({"limit": 8, "second_limit": 8, "deadline": 1000}))
    said, gone, codes = "", [], []
    for name, how in (("hangsOnce", signal.SIGTERM), ("secondHangsOnce", signal.SIGHUP)):
        remove(base / f"{name}.pid")
        process = started_elsewhere(base, "run")
        if not wait_for(lambda: pids_there(base, name) and not (base / f"{name}.pid").read_text() == "", 120):
            process.kill()
        time.sleep(1)
        during = said_by(status, step)[1]
        pids = pids_of(base, name)
        process.send_signal(how)
        said += process.communicate(timeout=60)[0]
        gone += [step3.gone(pid) for pid in pids]
        codes.append((process.returncode, re.sub(r"\S+Z", "T", during.splitlines()[-1])))
    after = said_by(status, step)[1]
    code, last = said_by(run, world_step(base))
    said += last
    hung = [step3.gone(pid) for name in ("hangs", "secondHangs") for pid in pids_of(base, name)]
    results = {row["row"]: read_json(row_folder(step, row) / "result.json") for row in rows
               if (row_folder(step, row) / "result.json").is_file()}
    starts = read_json(step.work / "starts.json")
    stop = read_json(step.work / "stop.json")

    def causes(number, part=PART_CHECKS):
        return [one["cause"] for one in starts if one["row"] == number and one["part"] == part and one["outcome"] is None]

    def second(number):
        return (results[number]["second"] or {}).get("verdict")
    ran = calls(base, command="fail-before", second=False)
    envelope = calls(base, command="mutants")[0]
    text = (step.work / "say.log").read_text()
    log = (step.work / "progress.log").read_text().splitlines()
    before = (step.work / "say.log").read_text()
    over = said_by(run, world_step(base))
    return [
        case("the run stopped at the tenth receipt that lists a change, and no later row was started",
             (code, stop["rows"], stop["receiptsThatListAChange"], max(results), names[22] in {one["which"] for one in ran},
              stop["frozenAtTheEnd"]), (0, 21, 10, 21, False, True)),
        case("each row's outcome", [results[number]["outcome"] for number in range(1, 13)],
             ["O1", "O2", "O3", "O4", "O1", "O1", "O1", "O5", "O1", "O1", "O2", "O1"]),
        case("a check that ran out of time lists none, and is not taken for one that listed some",
             [(results[number]["outOfTime"], results[number]["listsUnnoticed"]) for number in (2, 11)],
             [(["fail-before"], False), (["mutants"], False)]),
        case("O3 has no receipt read and all it started is ended", (results[3]["unnoticed"], results[3]["endedAtLimit"], hung),
             (None, True, [True] * 6)),
        case("O4 with the note on the logs as its last line",
             (results[4]["reason"].startswith("the script ended with status 1: Not all logs are kept: "), results[4]["lineBeforeTheNote"]),
             (True, "The receipt could not be made. Its log is receipt.log, in the logs the run keeps.")),
        case("O5 after three starts, with the cause of each, and the run went on", results[8]["causes"], [step3.CAUSE_CLONE] * 3),
        case("a start that failed once is started again by itself",
             (causes(12), causes(9)), ([step3.CAUSE_CLONE], [step3.CAUSE_SIGNAL])),
        case("the verdicts of the second runs: unknown by the first's time, a flake, a disagreement, the same, unknown by the limit",
             [second(number) for number in (2, 5, 6, 7, 10, 1)], ["unknown", "a flake", "a disagreement", "the same", "unknown", None]),
        case("ended in the first script and in the second run: all of it is ended, the cause is recorded, and `status` tells it "
             "runs", (codes, gone, causes(1), causes(7), causes(7, PART_SECOND), len([one for one in ran if one["which"] == names[7]])),
             ([(130, "The run is under way since T.")] * 2, [True] * 6, [step3.CAUSE_STOPPED], [], [step3.CAUSE_STOPPED], 1)),
        case("`status` says that it failed, once it was stopped from outside", "The run failed, at" in after, True),
        case("all that was said has one of the four forms", (not_allowed(said), not_allowed(text), said == text), ([], [], True)),
        case("C5 was said once, and when", (text.count("C5 was seen"), [set(one) for one in read_json(step.work / "c5.json")]),
             (1, [{"row", "told"}])),
        case("the log of the rows says first who may open it, and has a line for each outcome",
             (log[0].startswith("Each row's number"), sum(bool(re.search(r"Z row \d+: O[1-5]", line)) for line in log)), (True, 21)),
        case("what was planted in the shell does not reach a script: a deadline, a git folder, tokens, a socket",
             (sorted(set(envelope["names"]) & set(PLANTED)), envelope["deadline"] == "1", envelope["jobs"], 900 < int(envelope["limit"]) <= 1000),
             (["TELLTALE_DEADLINE"], False, "4", True)),
        case("nor the second run, which gets no deadline",
             [name for name in calls(base, second=True)[0]["names"] if name in PLANTED or name.startswith("TELLTALE")], ["TELLTALE_JOBS"]),
        case("every row's record has the commit and the checksums it was run with",
             {(one["head"], one["programs"]["telltale"]["sha256"]) for one in results.values()},
             {(quiet_git(base / "root", "rev-parse", "HEAD").strip(), sha256_of(step.telltale))}),
        case("and the machine's token, its Swift and its macOS, those of the setup, a row with no script and a second run too",
             [one for one in (*(one["machine"] for one in results.values()), results[5]["second"]["machine"])
              if one != machine_of(read_setup(step)) or set(one) != {"token", "swift", "macOS"} or not one["swift"]], []),
        case("a run that has stopped says so again, and starts nothing",
             (over[0], over[1].startswith("The run has stopped"), len(calls(base, command="fail-before", second=False)) == len(ran), before in text),
             (0, True, True, True)),
    ]


def stop_cases(base):
    """The stop on outcomes that are on the disk already, which is how a run that was stopped goes on."""
    step = world_step(base, work=base / "stop-work")
    rows = read_json(step.kept("sample.json"))["rows"]

    def stopped(*lists):
        remove(step.work)
        for row in rows:
            folder = row_folder(step, row)
            folder.mkdir(parents=True)
            (folder / "result.json").write_text(dump({"outcome": "O1", "listsUnnoticed": row["row"] in lists, "second": None}))
        return run_rows(step, rows, None)[:2]
    results = [
        case("the tenth at row 10; at row 31, with more behind it; at row 48; only nine", (
            stopped(*range(1, 49)), stopped(*range(22, 40)), stopped(*range(30, 39), 48), stopped(*range(1, 10))),
             ((10, 10), (31, 10), (48, 10), (48, 9)))]
    remove(step.work)
    return results


def asleep_cases(base):
    """A machine that slept, by made-up clocks, in the first script and in the second run."""
    step = beside(base, "asleep-work")
    row = read_json(step.kept("sample.json"))["rows"][24]
    do(base, which(row["package"][5:], row["rank"]), failBefore={"result": "testsNotice", "tests": tests_of(["a"])})
    slept = iter([300, 0, -300, 4])          # by how much the time of day goes on more than the other clock, a script each
    state = {"calls": 0, "ahead": 0.0}

    def made_up_clocks():
        # Each script asks at its start for its deadline, before it, and behind it; the second run only the last two.
        state["calls"] += 1
        if state["calls"] in (3, 6, 8, 10):
            state["ahead"] += next(slept)
        wall, awake = clocks()
        return wall + state["ahead"], awake
    step.clocks = made_up_clocks
    result = finish_row(step, row, read_setup(world_step(base)))
    starts = read_json(step.work / "starts.json")
    found = [case("a script during which the machine slept, or its clock was set back, gave no outcome and is started again; "
                  "four seconds are let pass", ([(one["part"], one["cause"]) for one in starts], result["outcome"], result["second"]["verdict"]),
                  ([(PART_CHECKS, CAUSE_ASLEEP), (PART_CHECKS, None), (PART_SECOND, CAUSE_ASLEEP), (PART_SECOND, None)], "O1", "the same"))]
    remove(step.work)
    return found


def left_running_cases(base):
    """The harness is killed where it cannot end anything: the script goes on, and nothing is started beside it. And a
    receipt whose counts cannot be read."""
    work = base / "left-work"
    step = beside(base, "left-work", end_wait=1)
    rows, setup_record = read_json(step.kept("sample.json"))["rows"], read_setup(world_step(base))
    row, spoiled, cut, thrice, no_script = rows[27:32]
    script = subprocess.Popen(["bash", "-c", f"sleep 1000; : {step.scratch}/project"], start_new_session=True)

    def tried(which_row):
        try:
            return finish_row(step, which_row, setup_record)["outcome"]
        except CannotGoOn as why:
            return str(why)
    try:
        first = tried(row)
    finally:
        os.killpg(script.pid, signal.SIGKILL)
        script.wait()
    second = tried(row), len(read_json(work / "starts.json"))
    do(base, which(spoiled["package"][5:], spoiled["rank"]), receipt="spoiled")
    before = len(calls(base, command="fail-before"))
    unread = tried(spoiled), tried(spoiled)
    count = len(calls(base, command="fail-before")) - before
    # The outcome was written, and the machine went down before the record of starts said so. And a second run that the
    # harness failed in three times.
    starts = work / "starts.json"
    for one, part, times in ((thrice, PART_SECOND, 3), (cut, PART_CHECKS, 1)):
        folder = row_folder(step, one)
        folder.mkdir(parents=True)
        for _ in range(times):
            step3.note_start(starts, one, part)
        (folder / "result.json").write_text(dump({"outcome": "O1", "scriptStarted": now_precise(), "second": {
            "state": "to be made"} if one is thrice else None}))
    settled = tried(cut), [one["outcome"] for one in read_json(starts) if one["row"] == cut["row"]]
    second_failed = tried(thrice), read_json(row_folder(step, thrice) / "result.json")["second"]
    for _ in range(3):
        step3.note_start(starts, no_script, PART_CHECKS)
    never = tried(no_script), read_json(row_folder(step, no_script) / "result.json")
    found = [
        case("a process of an earlier start that is left: nothing is started, and no start is spent; once it is gone the row runs",
             ("still there" in first, second), (True, ("O1", 1))),
        case("a receipt whose counts cannot be read stops the run, and the row is not started again",
             (["cannot be read from it" in text for text in unread], count), ([True, True], 1)),
        case("an outcome that was written before the machine went down stands, and its start is no failed one", settled, ("O1", ["O1"])),
        case("a second run the harness failed in three times is unknown, and the outcome stands",
             (second_failed[0], second_failed[1]["verdict"], second_failed[1]["causes"]), ("O1", "unknown", [step3.CAUSE_UNKNOWN] * 3)),
        case("a row whose third start went down with the machine is O5 in the next process, with the programs and the machine",
             (never[0], never[1]["programs"] == setup_record["programs"], never[1]["machine"] == machine_of(setup_record)),
             ("O5", True, True))]
    remove(work)
    return found


def changed_harness_cases(base):
    """`run` with a harness that is not the one the pilot was made with: the pilot's record is given another SHA-256."""
    root, whole = base / "root", world_step(base)
    kept = read_json(whole.kept("pilot.json"))
    for one in kept["pilots"]:
        one["harness"] = "0" * 64
    write_durably(whole.kept("pilot.json"), dump(kept))
    commit_world(base, "Another harness")
    step = beside(base, "changed-work", stop_at=1)

    def ran(says):
        step.self_test_command = ["/bin/bash", "-c", f"echo ran >> {base / 'self-tests'}; echo '{says}'"]
        code, said = said_by(run, step)
        return code, not_allowed(said), said.splitlines()[-1].split("Z", 1)[1], (step.work / "rows").exists()
    failed, passed = ran("2 of 3 cases as they should be."), ran("3 of 3 cases as they should be.")
    (step.work / "stop.json").unlink()
    again, count = ran("2 of 3 cases as they should be."), len((base / "self-tests").read_text().splitlines())
    said_by(keep, step)
    tests = read_json(step.step / "runs/harness-tests.json")
    for name in ("rows", "runs"):
        shutil.rmtree(step.step / name)
    remove(step.work)
    quiet_git(root, "reset", "-q", "--hard", "HEAD~1")
    ends = ": the harness is not the one the pilot was made with, and its own test did not pass.", ", after 1 rows."
    return [
        case("a harness that is not the pilot's: its own test runs first, no row starts where it fails, and that is all that is said; "
             "where it passes the rows run", (failed, passed), ((1, [], ends[0], False), (0, [], ends[1], True))),
        case("one that passed on this machine is not tested again", (again[0], count), (0, 2)),
        case("both are kept, each with when, which SHA-256 and what it came to",
             [(one["verdict"], one["cases"], one["harness"] == step.harness_now, one["pilotsHarness"], bool(one["when"])) for one in tests],
             [("fail", [2, 3], True, "0" * 64, True), ("pass", [3, 3], True, "0" * 64, True)])]


def keep_cases(base):
    """`keep`, the scan, `pack` and `unpack`, on the run that was made."""
    step = world_step(base)
    stop = step.work / "stop.json"
    text = stop.read_text()
    stop.unlink()
    early = said_by(keep, step)[0]
    write_durably(stop, text)
    host = "made-up-host-7"
    write_durably(step.work / "hosts.json", dump(["mac", host]))
    log = row_folder(step, {"row": 7}) / "out" / "mutants.json"
    whole = log.read_text()
    log.write_text(whole.replace('"judged"', '"judged", "detail": "on MADE-UP-HOST-7.local"'))
    private = said_by(keep, step)[0]
    nothing = (step.step / "rows").exists()
    log.write_text(whole)
    judged = row_folder(step, {"row": 7}) / "result.json"
    result = judged.read_text()
    log.write_text(whole.replace('"judged"', '"judged", "detail": "// /Users/dev/App/a.swift:3"'))
    a_path = said_by(keep, step)[0]
    history = base / "paths"
    ids = made_up_history(history, [{"Sources/a.swift": b"let a = 1 // /opt/of/before\n", "b.txt": b"/Users/not/changed\n"},
                                    {"Sources/a.swift": b"let a = 2 // /Users/dev/App/a.swift:3\n// /Users/made-up-home/x and /a/b\n"}])
    at_home = Step(base / "root", lock_sha256=step.lock_sha256, environ={**step.environ, "HOME": "/Users/made-up-home"})
    public = public_paths(at_home, history, {"firstParent": ids[0], "mergeCommit": ids[1]})
    judged.write_text(dump({**json.loads(result), "publicPaths": public}))
    let_through = said_by(keep, step)[0], read_json(step.step / "runs/scan.json")["pathsOfPublicFilesLetThrough"]
    for name in ("rows", "runs"):
        shutil.rmtree(step.step / name)
    log.write_text(whole)
    judged.write_text(result)
    first = said_by(keep, step)
    again = said_by(keep, step)[0]
    kept = {number: read_json(step.step / "rows" / f"{number:02d}" / "row.json") for number in (2, 4, 5, 8, 11)}
    scan = read_json(step.step / "runs/scan.json")
    read_back = [(one["row"], record["outcome"]) for one, record, _ in kept_rows(step)][:3]
    log.write_text(whole + "\n")
    changed = said_by(keep, step)[0]
    log.write_text(whole)

    def of_the_second():
        """What is kept that a second run left, but that the rule called for one."""
        found = [str(path.relative_to(step.step)) for top in ("rows", "runs", "second-runs") for path in (step.step / top).rglob("*")
                 if path.is_file() and ("second" in str(path.relative_to(step.step)) or path.name == "c5.json")]
        text = "".join(path.read_text() for path in [*(step.step / "rows").rglob("row.json"), *(step.step / "runs").glob("*")])
        return sorted(found), [word for word in ("a flake", "a disagreement", '"the same"', "a second time", "verdict") if word in text]
    held, rules = of_the_second(), [read_json(step.step / f"rows/{number:02d}/row.json")["secondFailBeforeRule"] for number in (1, 5)]
    unkept = said_by(kept_second_runs, step)[0]
    not_there = said_by(keep_second, step)[0]
    (step.step / "sort.json").write_text("{}\n")
    quiet_git(base / "root", "add", "-A")
    staged = said_by(keep_second, step)[0]
    quiet_git(base / "root", "commit", "-q", "-m", "The answers")
    (step.step / "sort.json").write_text("{ }\n")
    altered = said_by(keep_second, step)[0]
    (step.step / "sort.json").write_text("{}\n")
    rows_before = {path: path.read_bytes() for path in (step.step / "rows").rglob("*") if path.is_file()}
    second = said_by(keep_second, step), said_by(keep_second, step)[0]
    seconds = kept_second_runs(step)
    c5 = read_json(step.step / "runs/c5.json")
    one = step.step / "second-runs/05/second.json"
    text = one.read_text()
    one.write_text(text.replace('"a flake"', '"the same"'))
    not_so = said_by(kept_second_runs, step)[0]
    one.write_text(text)
    rows_after = {path: path.read_bytes() for path in (step.step / "rows").rglob("*") if path.is_file()}
    second_there = sorted(path.name for path in (step.step / "second-runs/05").iterdir())
    packed = said_by(pack, step)
    archives = [Path(line) for line in packed[1].splitlines() if line.startswith("/")]
    other = base / "other"
    shutil.copytree(base / "root", other / "root", ignore=shutil.ignore_patterns(".work"))
    for name in KEPT_BY_THE_HARNESS:
        remove(other / "root" / RELATIVE / name)
    elsewhere = Step(other / "root", lock_sha256=step.lock_sha256, environ=step.environ, read_uuid=step.read_uuid)
    placed = said_by(unpack, elsewhere, archives[0])[0]
    twice = said_by(unpack, elsewhere, archives[0])[0]
    for name in ("rows", "second-runs", "runs"):
        shutil.rmtree(elsewhere.step / name)
    kept_there = said_by(keep, elsewhere)[0], said_by(keep_second, elsewhere)[0]
    same = all((elsewhere.step / path.relative_to(step.step)).read_bytes() == path.read_bytes()
               for top in ("rows", "second-runs") for path in (step.step / top).rglob("*") if path.is_file())
    names = [set(tarfile.open(path).getnames()) for path in archives]
    owners = {(one.uname, one.uid) for path in archives for one in tarfile.open(path)}

    def hostile(name, data=b"x", kind=tarfile.REGTYPE, more=()):
        path = base / "hostile.tar.gz"
        with tarfile.open(path, "w:gz") as archive:
            for one in (f"{WORK_RELATIVE}/new.json", *more, name):
                info = tarfile.TarInfo(one)
                info.size, info.type = (len(data), kind) if one == name else (1, tarfile.REGTYPE)
                info.linkname = "/etc/hosts" if kind in (tarfile.SYMTYPE, tarfile.LNKTYPE) and one == name else ""
                if info.type != tarfile.REGTYPE:
                    info.size = 0
                archive.addfile(info, io.BytesIO(data if one == name else b"x"))
        return said_by(unpack, elsewhere, path)[0]
    (elsewhere.step / "linked").symlink_to(base)
    refused = [hostile("/etc/made-up"), hostile(f"{RELATIVE}/../../../out"), hostile(f"{RELATIVE}/link", kind=tarfile.SYMTYPE),
               hostile(f"{RELATIVE}/hard", kind=tarfile.LNKTYPE), hostile("Sources/T/t.swift"), hostile(".work/other/x"),
               hostile(f"{RELATIVE}/RULES.md"), hostile(f"{RELATIVE}/candidates.json"), hostile(f"{RELATIVE}/linked/x"),
               hostile(f"{RELATIVE}/pipe", kind=tarfile.FIFOTYPE), hostile(f"{RELATIVE}/a", more=(f"{RELATIVE}/A",))]
    return [
        case("a run that has not stopped is not kept, so that how far it is is not told", "has not stopped" in str(early), True),
        case("a machine's name in one output: nothing is kept", ("the name of a machine" in str(private), host in str(private).lower(), nothing),
             (True, False, False)),
        case("a path in an output is not kept, and one that stands in a file the pull request changed is",
             (step3.PATH in str(a_path), let_through), (True, (0, 1))),
        case("the public paths are those of the changed files before and after, without this machine's", public,
             ["/Users/dev/App/a.swift:3", "/a/b", "/opt/of/before"]),
        case("a machine named \"mac\" does not make every file fail: the name is left out, and that is recorded, not which",
             (first[0], first[1], scan["namesLeftOutAsPlainWords"] >= 1, "mac" in dump(scan["namesOfMachinesLookedFor"])), (0, "21 rows are kept.\n", True, False)),
        case("kept again it is the same, and a kept row is never changed", (again, "a kept row is not changed" in str(changed)), (0, True)),
        case("row.json has the outcome, K or not, the tests, what was built, and the machine",
             [(one["outcome"], one["listsUnnoticed"], (one["failBefore"] or {}).get("withTheChange"),
               (one["built"] or {}).get("nothing"), one["machine"] == machine_of(read_setup(step))) for one in kept.values()],
             [("O2", False, 7, False, True), ("O4", None, 7, False, True), ("O1", True, 7, False, True),
              ("O5", False, None, None, True), ("O2", False, 7, True, True)]),
        case("until the answers are committed nothing kept says what a second run came to: only that the rule called for one, and why",
             (held, rules, "are not kept" in str(unkept)),
             (([], []), [{"runsAgain": False, "why": "it names no test as failing without the change; 7 of 7 tests passed with the change"},
                         {"runsAgain": True, "why": "it names 1 test as failing without the change"}], True)),
        case("the second runs are not kept with no sort.json, with one that is staged alone, or with one that is not as at HEAD",
             ["held back" in str(one) for one in (not_there, staged, altered)], [True] * 3),
        case("then they are, beside the rows, whose files stay as they were; and once more it is the same",
             (second, second_there, rows_before == rows_after), (((0, "5 second runs are kept.\n"), 0), ["fail-before.json", "second.json"], True)),
        case("each has its verdict, worked out again from the two outputs, and the starts that failed",
             ({number: one["verdict"] for number, one in seconds.items()}, len(seconds[7]["startsWithNoOutcome"]), "is not what the two" in str(not_so)),
             ({2: "unknown", 5: "a flake", 6: "a disagreement", 7: "the same", 10: "unknown"}, 1, True)),
        case("a check that judged nothing has no count of what was not noticed, and what the stop counted stands beside it",
             (kept[11]["withEachLineChanged"]["unnoticed"], kept[11]["countedForTheStop"]), (None, 0)),
        case("the C5 notices that are kept are times alone", (len(c5), all(isinstance(one, str) for one in c5)), (1, True)),
        case("the second part can read the kept rows in order", read_back, [(1, "O1"), (2, "O2"), (3, "O3")]),
        case("packed and unpacked elsewhere, `keep` there gives the same bytes, of the second runs too",
             (packed[0], placed, twice, kept_there, same), (0, 0, 0, (0, 0), True)),
        case("raw logs are in the second archive alone, clones and builds in neither, and no owner's name in either",
             ([any("/logs/" in name for name in one) for one in names], [any("/tool/" in name or "/repos/" in name for name in one) for one in names],
              owners), ([False, True], [False, False], {("", 0)})),
        case("a hostile archive is refused whole: an absolute name, one with .., two links, two outside the folders, a locked file, "
             "a file that would change, one through a link, a pipe, two names that are one",
             ([isinstance(one, str) for one in refused], (elsewhere.work / "new.json").exists()), ([True] * 11, False)),
    ]


def machine_cases(base):
    """The scan and the clocks, by themselves."""
    step = world_step(base)
    patterns, dropped, used = scan_patterns(step, ["mac", "vm", "Mac", "some-host", "some-host.example"])
    hits = step3.private_hits_in_text("built on SOME-HOST-build, a mac", "x.txt", patterns)
    wall, awake = clocks()
    time.sleep(0.2)
    later = clocks()
    real = Step(base / "root")
    return [
        case("the limits are the rules': 41 and 45 minutes, 20 for the second run, 10 for each half of P1, 20 for P2; ten, 48 rows",
             (real.deadline, real.limit, real.second_limit, real.p1_limit, real.p2_limit, real.stop_at,
              real.packages_needed * len(real.sample_ranks)), (2460, 2700, 1200, 600, 1200, 10, 48)),
        case("names that are plain words here are left out, and another is found whatever its case",
             (dropped, used, sorted(hit[2] for hit in hits)), (3, 2, ["the name of a machine"])),
        case("an image's name is no address of e-mail, and an address is one",
             [len(private_hits(text, "x.txt", step3.PRIVATE)) for text in ("A/Icon@2x.png, B/i@3x~ipad.png", "me@" + "2x.org", "i@2x.png@" + "x.org")],
             [0, 1, 1]),
        case("a path that is in the public files is let through, whole or cut, and no other is",
             [len(private_hits(text, "x.md", step3.PRIVATE, ["/path/to/File.swift:10", "/Users/dev/App/a.swift"])) for text in (
                 "`// /path/to/File.swift:10`", "`/Users/dev/A\u2026`", "/Users/some/App/a.swift", "/path/to/File.swift:10/more")],
             [0, 0, 1, 1]),
        case("the two clocks go on together while the machine is awake", abs((later[0] - wall) - (later[1] - awake)) < 0.1, True),
        case("a table of the processes that cannot be read, a process that is left and a signal from elsewhere are the harness's failures",
             [failure_of(step, **one) for one in ({"seen": False}, {"processesLeft": [1], "leftRecords": [[1, "x"]]}, {"status": -9}, {"asleep": 11.0}, {})],
             [step3.CAUSE_UNSEEN, step3.CAUSE_LEFT, step3.CAUSE_SIGNAL, CAUSE_ASLEEP, None]),
    ]


def failure_of(step, **ran):
    kept = step.left_file.read_text() if step.left_file.is_file() else None
    try:
        stand_by(step, {"seen": True, "processesLeft": [], "leftRecords": [], "status": 0, "asleep": 0.0, **ran}, {"row": 1}, "x")
    except HarnessFailed as why:
        return why.cause
    finally:
        step.left_file.unlink(missing_ok=True) if kept is None else step.left_file.write_text(kept)


def load_part_two():
    """sort.py as a module. It loads this file as one of its own."""
    before, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec = importlib.util.spec_from_file_location("phase4_step5_sort", Path(__file__).resolve().with_name("sort.py"))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = before
    return module


def run_groups(groups):
    """Runs groups of cases and prints each. Returns whether each is as it should be."""
    patterns, results = step3.private_patterns(), []
    for group in groups:
        try:
            found = group()
        except Exception as why:        # a group that cannot be run is not as it should be
            where = " ".join(f"{one.name}:{one.lineno}" for one in traceback.extract_tb(why.__traceback__))
            found = [(f"a group of cases could not be run, at {where}", False, f"{type(why).__name__}: {why}", "its cases")]
        for name, ok, seen, wanted in found:
            results.append(ok)
            print(f"{'as it should be' if ok else 'NOT as it should be'}: {step3.printable(name, patterns)}", flush=True)
            if not ok:
                print(f"    gave:   {step3.printable(seen, patterns)}\n    wanted: {step3.printable(wanted, patterns)}", flush=True)
    return results


def counted_cases(results):
    """The last line of a self-test, which run_p4 reads, and its status."""
    print(f"{sum(results)} of {len(results)} cases as they should be.")
    return 0 if results and all(results) else 1


def self_test():
    """The cases of this file, and then those of the second part: P4 is of the whole harness."""
    with tempfile.TemporaryDirectory(prefix="telltale-step5-self-test-") as scratch:
        base = Path(scratch).resolve()
        world = base / "world"
        results = run_groups([
            lambda: rule_cases(base), reason_cases, gate_cases, lambda: outcome_cases(base), flake_cases,
            lambda: make_world(world) and [], lambda: pilot_choice_cases(world), lambda: ask_cases(world),
            lambda: setup_cases(world), lambda: machine_cases(world), lambda: pilot_cases(world),
            lambda: second_machine_cases(world), lambda: refusal_cases(world), lambda: run_cases(world),
            lambda: stop_cases(world), lambda: asleep_cases(world), lambda: left_running_cases(world),
            lambda: changed_harness_cases(world), lambda: keep_cases(world)])
        if os.environ.get("STEP5_KEEP_WORLD"):
            shutil.copytree(base, os.environ["STEP5_KEEP_WORLD"], symlinks=True)
    results += run_groups([lambda: load_part_two().cases()])
    return counted_cases(results)


# ------------------------------------------------------------------------------------------------- main

def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("ask")
    commands.add_parser("candidates").add_argument("--check", action="store_true", required=True)
    commands.add_parser("clones")
    one = commands.add_parser("setup")
    one.add_argument("--rehearsal", action="store_true")
    one.add_argument("--mutator")
    commands.add_parser("self-test")
    one = commands.add_parser("pilot")
    one.add_argument("--new", action="store_true")
    one.add_argument("--other-machine", action="store_true")
    commands.add_parser("sample").add_argument("--check", action="store_true")
    commands.add_parser("run")
    commands.add_parser("status")
    one = commands.add_parser("keep").add_mutually_exclusive_group()
    one.add_argument("--unfinished", action="store_true")
    one.add_argument("--second-runs", action="store_true")
    commands.add_parser("pack")
    commands.add_parser("unpack").add_argument("archive")
    given = parser.parse_args()
    if given.command == "setup" and given.mutator and not given.rehearsal:
        parser.error("--mutator is for a rehearsal alone")
    step = Step()
    if given.command == "run":
        return run(step)
    try:
        verify_lock(step)
        return {
            "ask": lambda: ask(step), "candidates": lambda: candidates_check(step), "clones": lambda: clones(step),
            "setup": lambda: setup(step, given.rehearsal, given.mutator), "self-test": self_test,
            "pilot": lambda: pilot(step, given.new, given.other_machine),
            "sample": lambda: sample_check(step) if given.check else sample(step), "status": lambda: status(step),
            "keep": lambda: keep_second(step) if given.second_runs else keep(step, given.unfinished), "pack": lambda: pack(step),
            "unpack": lambda: unpack(step, given.archive)}[given.command]()
    except (Refused, CannotGoOn, step3.LeftRunning, step3.GitFailed) as why:
        print(f"Not done: {why}.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
