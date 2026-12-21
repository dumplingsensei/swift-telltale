#!/usr/bin/env python3
"""Step 4 of Phase 4, part B: where the time of the two checks goes on a large package.

    python3 experiments/phase4-step4/profile.py run --out <folder outside the checkout> [--jobs 4]
        [--budget-minutes 480] [--limit-minutes 180] [--stages facts,builds,...] [--tool <swift-mutator>]
    python3 experiments/phase4-step4/profile.py summary --out <folder>
    python3 experiments/phase4-step4/profile.py self-test [--tool <swift-mutator>] [--telltale <file>]

The rules are those of "Part B" in ACCEPTANCE.md beside this file. `run` builds telltale from this checkout, and the
mutation tool from its public repository at the commit the trial pinned unless --tool names a build of it, and then
runs the seven stages on apple/swift-collections at one commit, with changes made up here on top (SUBJECT, below).
Two ideas are decided by what it measures: I3 (four test processes in fail-before) and I4 (four workers in the
mutation tool). Five are only reported: I1 (the list first), I2 (coverage only once a change survives), I5 (the tests
in release), I6 (first the test targets that can reach the change) and I7 (one first run for both checks).

It needs macOS, git, Swift 6.4 or later, perl, ps, shasum, the network and 20 GB, and no gh, and looks for them
before anything is timed. It reads this checkout, which has to have no change that is not committed, and writes
nothing in it. It makes commits only in clones under --out that it throws away, and pushes nothing. SwiftPM and
the compiler also use their own caches in the user's Library folder. All else it writes is under --out:

    records/<name>.json   one for each command, written when it ends: arguments, start, wall and processor seconds,
                          status, what was read from its output, and its outcome, which is "ended", "failed",
                          "stopped at its limit" or "not started: <reason>"
    tests/<name>.json     each test of a run of the tests, with its outcome and seconds, and sums by test target
    result.json           everything the ideas are judged by; summary.md is one page of the same
    keep/, keep.tar.gz    the four above, which is what is handed back; nothing below is
    logs/, build/, work/  the commands' output, the tools' builds and the clones
    settings.json, lock   what a run that goes on must have the same, and what keeps two runs apart

A command is given --limit-minutes, and then it and all it started are ended. None is started once the budget is
used up, or if it needs one that did not end; the others still are. A run of the tests in which one failed is a
command that failed. `run` again with the same --out leaves the records that ended and does the rest, if the
checkout, the tools, the toolchain and the machine are the same. What a command printed is not handed back: its end
is shown here if it failed, and the whole is in logs/. What is handed back is searched for absolute paths, addresses
of e-mail, tokens and the machine's and the user's names: if one is there, this says so and hands back nothing.

`run` ends with 0 if every command ended, with 1 if one did not or something is wrong with what is handed back
(the summary is written all the same, and says what is unknown), and with 2 if it could not start. `summary` makes
result.json, summary.md and keep/ again. How long a run takes is not measured: from the seconds the replay of step 3
kept, about an hour and a half on that machine, and a runner was 2.2 to 5.4 times slower.

`self-test` checks the arithmetic on made-up numbers, and does a whole run on a tiny package it makes in a
temporary folder: a minute or two. Without --telltale it builds that too, and without --tool it leaves out the three
stages that need the mutation tool, and says so.
"""
import argparse
import contextlib
import fcntl
import getpass
import hashlib
import json
import os
import re
import shutil
import signal
import socket
import statistics
import subprocess
import sys
import tarfile
import tempfile
import time
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

CHECKOUT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True  # Nothing is written in the checkout, not even what git ignores.
sys.path.insert(0, str(CHECKOUT / "experiments" / "phase4-step3"))
import replay  # noqa: E402  Its patterns of what may not be kept, and how it reads a text for them.

WRAP = CHECKOUT / "experiments" / "phase3-step6" / "wrap"
MUTATOR = {"url": "https://github.com/Joseph-Cursio/SwiftMutator.git",
           "commit": "29ed9407732b99e739a5e5e159fa0c9afa624075"}
# What is started asks for nothing at the terminal, and no variable points git or SwiftPM at another folder.
ENVIRONMENT = {**{name: value for name, value in os.environ.items()
                  if not name.startswith("GIT_") and name != "SWIFTPM_BUILD_DIR"}, "GIT_TERMINAL_PROMPT": "0"}
COMMANDS = {  # Each stage and its commands, in their order. Z6 counts these.
    "facts": ["facts"], "builds": ["build-plain", "build-coverage", "build-release"],
    "suite": ["suite-serial-1", "suite-workers1-1", "suite-workers4-1", "suite-workers4-2", "suite-workers1-2",
              "suite-serial-2", "suite-coverage", "suite-release"],
    "target": ["target-serial"], "listing": ["listing-none", "listing-one", "listing-three"],
    "tool-one": ["tool-one"], "tool-workers": ["tool-workers-1", "tool-workers-4"]}
STAGES = list(COMMANDS)
# A probe is a file and lines of it that stand there once, one after the other. Each gets a comment at its end, so
# nothing behaves otherwise and the line counts as changed. The mutation tool lists one small change on each line of
# "one" and of "three", and none on that of "none".
SUBJECT = {
    "url": "https://github.com/apple/swift-collections.git", "name": "swift-collections",
    "commit": "c33ed4ebffe1a598ab71ea1fe0be6d397d1180d0", "target": "TrailingElementsTests",
    "args": ["--traits", "UnstableHashedContainers,UnstableContainersPreview,UnstableSortedCollections"],
    "probes": {
        "none": ["Sources/TrailingElementsModule/TrailingElements.swift", "  var trailingCount: Int { get }"],
        "one": ["Sources/TrailingElementsModule/TrailingPadding.swift", "        unsafe finalPointer.deinitialize(count: 1)"],
        "three": ["Sources/TrailingElementsModule/TrailingArray.swift", "    unsafe rawElements.deinitialize()",
                  "    unsafe _pointer.deinitialize(count: 1)", "    unsafe _storage.deallocate()"]}}


class Problem(Exception):
    """What a command left is not what was expected, or the run cannot start. The first argument is this script's
    own words and may be handed back; a second is what a command said, and is only shown."""


class Unknown(Exception):
    """A number that something needs was not measured, with why."""


# ---- The arithmetic, fixed before the run ----

IDEAS = {"I3": "four test processes in fail-before",
         "I4": "four workers in the mutation tool (6: an estimate from three at a time)",
         "I1": "the list first, which is A2, against the tool today",
         "I2": "coverage only once a change survives", "I5": "the package's tests in release",
         "I6": "first the test targets that can reach the change", "I7": "one first run for both checks"}
# The ideas that are decided: the ways of running the tests whose two runs must agree, and the comparison for rule 2.
DECIDED = {"I3": (["workers1", "workers4"], "workers1-workers4"), "I4": ([], "small-changes")}
CASES = {"I2": ["one survives", "none survives"], "I6": ["all are caught there", "none is caught there"]}
# The numbers the arithmetic takes, and the commands each is the median of. measured() makes "ratio" and "outside".
TIMES = {"plainBuild": ["build-plain"], "coverageBuild": ["build-coverage"], "releaseBuild": ["build-release"],
         "serial": ["suite-serial-1", "suite-serial-2"], "workers1": ["suite-workers1-1", "suite-workers1-2"],
         "workers4": ["suite-workers4-1", "suite-workers4-2"], "coverage": ["suite-coverage"],
         "release": ["suite-release"], "target": ["target-serial"], "listing": ["listing-none"], "toolOne": ["tool-one"]}


def model(t, n, idea="", case=""):
    """The seconds of both checks for a change with n small changes tried, with one idea in place or none. No number
    is rounded here.

        fail-before = 2 x (plain build + workers1)
        mutants     = coverage build + coverage run + plain build + (2 + n) x serial    (none tried: the listing alone)

    "today" is the tool before A2: with none tried, mutants is the coverage build and run. I1 is what stands above.
    I2  The first run is a plain build and serial, and a build and a run with coverage come after if one survives.
    I3  workers4 in place of workers1, in both runs of fail-before.
    I4  The n runs take the ratio tool-workers measured, from the first's start to the last's end, and what four
        workers cost outside that is added. With one change the tool uses one worker, so nothing changes. The ratio
        is of three changes, tested three at a time, so for six it is an estimate.
    I5  Every build is the release build, and every run takes release / serial of its time. That was measured for
        serial alone, so it is an estimate for workers1 and for coverage.
    I6  Only the n runs change: each is of the target alone where a test there catches the change, and all the tests
        are run after it where none does. It pays from a share caught of target / serial.
    I7  One build with coverage, run once as fail-before runs it, is the first of both checks, so a plain build and
        the coverage run go. That run is not measured, and is taken to last as long as workers1.
    """
    faster = t["release"] / t["serial"] if idea == "I5" else 1
    plain, covered = (t["releaseBuild"],) * 2 if idea == "I5" else (t["plainBuild"], t["coverageBuild"])
    serial, coverage = t["serial"] * faster, t["coverage"] * faster
    fail_before = 2 * (plain + t["workers4" if idea == "I3" else "workers1"] * faster)
    first, changes, after = covered + coverage, n * serial, 0
    if idea == "I2":
        first, after = plain + serial, covered + coverage if case == "one survives" else 0
    elif idea == "I4" and n > 1:
        changes, after = changes * t["ratio"], t["outside"]
    elif idea == "I6":
        changes = n * (t["target"] + (serial if case == "none is caught there" else 0))
    elif idea == "I7":
        first -= plain + coverage
    mutants = first + plain + 2 * serial + changes + after
    if n == 0:
        mutants = first if idea == "today" else t["listing"]
    return {"failBefore": fail_before, "mutants": mutants, "both": fail_before + mutants}


def z6(t, outcomes):
    """Whether every command of the seven stages ended, and whether the model of mutants for one small change, as the
    tool is today, is within a quarter of what tool-one took. Without the second no idea is let through."""
    expected = [name for names in COMMANDS.values() for name in names]
    row = {"commands": len(expected), "notEnded": [name for name in expected if outcomes.get(name) != "ended"]}
    row["ended"] = len(expected) - len(row["notEnded"])
    try:
        row["model"], row["toolOne"] = model(t, 1, "today")["mutants"], t["toolOne"]
        row["apart"] = abs(row["model"] - row["toolOne"]) / row["toolOne"]
        row["modelHolds"] = row["apart"] <= 0.25
        row["why"] = f"the model gives {row['model']:.1f} s for what took {row['toolOne']:.1f} s"
    except Unknown as error:
        row["modelHolds"], row["why"] = False, f"the model cannot be checked: {error}"
    return {**row, "passed": row["modelHolds"] and not row["notEnded"]}


def judge(t, compared, check):
    """Each idea's times with the share taken off, and rules 1 and 2 for those that are decided. Rule 3 is not for a
    script to say."""
    ideas = {}
    for idea, what in IDEAS.items():
        row, unknown = {"idea": what, "decided": idea in DECIDED, "times": {}}, None
        ideas[idea] = row
        try:
            for case in CASES.get(idea, [""]):
                row["times"][case] = {}
                for n in (0, 1, 6):
                    new, old = model(t, n, idea, case), model(t, n, "today" if idea == "I1" else "")
                    row["times"][case][str(n)] = {**new, "shareSaved": 1 - new["both"] / old["both"], "without": old}
            if idea == "I6":
                row["paysFromShareCaught"] = t["target"] / t["serial"]
        except Unknown as error:
            row["times"], unknown = {}, str(error)
        if idea not in DECIDED:
            row["verdict"] = "reported, not decided" + (f"; unknown: {unknown}" if unknown else "")
            continue
        if unknown or not check["modelHolds"]:
            row["rule1"], row["rule1Why"] = "unknown", unknown or check["why"]
        else:
            most, tried = max((row["times"][""][n]["shareSaved"], n) for n in "16")
            row["rule1"], row["rule1Why"] = "pass" if most >= 0.25 else "fail", f"{most:.2%} off at most, with {tried} tried"
        ways, new_way = DECIDED[idea]
        unsteady = [way for way in ways if compared[way]["verdict"] != "same"]
        verdict = compared[new_way]["verdict"]
        row["rule2"] = "unknown" if unsteady else {"same": "pass", "differ": "fail"}.get(verdict, "unknown")
        row["rule2Why"] = f"two runs of {unsteady[0]}: {compared[unsteady[0]]['why']}" if unsteady else (
            f"{new_way}: {compared[new_way]['why']}")
        row["letThrough"] = row["rule1"] == row["rule2"] == "pass"
    return ideas


# ---- Reading what the commands leave ----

def read_console(text):
    """XCTest's tests and Swift Testing's, each a [name, outcome, seconds], from their lines on the console, as
    TestLog.swift reads them. A Swift Testing test is named there without its suite and its target. The totals the
    two print have to count the same tests."""
    xctest, testing, counted, bundle = [], [], [0, 0], False
    for line in re.sub("\x1b\\[[0-9;]*[A-Za-z]", "", text).split("\n"):
        case = re.search(r"Test Case '(.+?)' (passed|failed|skipped) \(([\d.]+) seconds\)", line)
        total = re.search(r"Executed (\d+) tests?, with ", line)
        run = re.search(r"Test run with (\d+) tests? .*(?:passed|failed) after ", line)
        if case:
            xctest.append([case[1], case[2], float(case[3])])
        elif re.search(r"Test Suite '.+\.xctest' (passed|failed) at ", line):
            bundle = True
        elif total:
            counted[0], bundle = counted[0] + (int(total[1]) if bundle else 0), False
        elif run:
            counted[1] += int(run[1])
        elif not re.search("Test Suite '|Test Case '|Test run |Test case ", line):
            ended = re.search(r"\bTest (.+?) (passed|failed) after ([\d.]+) seconds", line)
            skipped = re.search(r"\bTest (.+?) skipped[.:]", line)
            if ended:
                testing.append([re.sub(r" with \d+ test cases?$", "", ended[1]), ended[2], float(ended[3])])
            elif skipped:
                testing.append([skipped[1], "skipped", 0.0])
    if [len(xctest), len(testing)] != counted:
        raise Problem(f"the console names {len(xctest)} and {len(testing)} tests of XCTest and Swift Testing, and "
                      f"its totals count {counted[0]} and {counted[1]}")
    return xctest, testing


def read_files(xml, console):
    """The same from the two report files of --xunit-output, held against the console. XCTest's file has a test that
    was skipped as one that passed, so there the console's word is taken, as fail-before takes it. Swift Testing's
    has names the console has not, so of those only the outcomes are counted, and no time for one that was skipped."""
    cases, on_console = read_console(console)
    said, xctest, testing, odd = {}, [], [], 0
    for name, outcome, _ in cases:
        said.setdefault(name, []).append(outcome)

    def outcome_of(case):
        kinds = {child.tag for child in case}
        return "failed" if kinds & {"failure", "error"} else "skipped" if "skipped" in kinds else "passed"
    for case in ET.parse(xml).iter("testcase"):
        name, by_file = f"-[{case.get('classname')} {case.get('name')}]", outcome_of(case)
        fits = [o for o in said.get(name, []) if o == by_file or (by_file, o) == ("passed", "skipped")]
        if fits:
            said[name].remove(fits[0])
            xctest.append([name, fits[0], float(case.get("time") or 0)])
        odd += not fits
    unnamed = sum(map(len, said.values()))
    if odd or unnamed:
        raise Problem(f"{odd} tests of XCTest's report file are not on the console with the same outcome, and {unnamed} "
                      "of the console's are not in the file")
    other = xml.with_name(xml.stem + "-swift-testing.xml")
    if on_console or other.exists():
        testing = [[f"{case.get('classname')}/{case.get('name')}", outcome_of(case), float(case.get("time") or 0)]
                   for case in ET.parse(other).iter("testcase")]
    if sorted(outcome for _, outcome, _ in testing) != sorted(outcome for _, outcome, _ in on_console):
        raise Problem(f"Swift Testing's report file holds {len(testing)} tests and the console names {len(on_console)}, or "
                      "their outcomes are not the same")
    return xctest, testing


def compare(first, second):
    """Two runs' tests, by name. A name stands for more than one test where Swift Testing's console leaves out the
    suite: if those have more than one outcome in a run, or are not as many in both, which is which cannot be told."""
    a, b = {}, {}
    for tests, names in ((first, a), (second, b)):
        for name, outcome, _ in tests:
            names.setdefault(name, []).append(outcome)
    both, every = a.keys() & b.keys(), a.keys() | b.keys()
    unclear = sorted(n for n in every if len(set(a.get(n, []))) > 1 or len(set(b.get(n, []))) > 1
                     or n in both and len(a[n]) != len(b[n]))
    differ, one_only = sorted(n for n in both - set(unclear) if a[n] != b[n]), sorted(a.keys() ^ b.keys())
    same = len(both - set(unclear)) - len(differ)
    verdict = "unknown" if unclear else "differ" if differ else "same" if both and not one_only else "unknown"
    return {"verdict": verdict, "names": len(every), "compared": len(both), "same": same, "differ": len(differ),
            "unclear": len(unclear), "inOneOnly": len(one_only), "namesOfThem": (differ + unclear + one_only)[:20],
            "why": f"{same} of {len(both)} names compared have the same outcomes, {len(differ)} differ, {len(unclear)} "
                   f"stand for tests that cannot be told apart, and {len(one_only)} of {len(every)} are in one only"}


def tool_times(folder, listed, workers):
    """The mutation tool's own record of one run: its settings, its times and each small change's verdict. It has to
    be of the small changes that were listed and of no other, each tried once, with an outcome that can be used."""
    files = list(folder.glob("*_muter_logs/*/results.jsonl"))
    if len(files) != 1:
        raise Problem(f"{len(files)} results files of the mutation tool where one was expected")
    lines = [json.loads(line) for line in files[0].read_text().splitlines()]
    head, changes = lines[0], [line for line in lines if line["kind"] == "mutant"]
    if head["kind"] != "header" or lines[-1].get("reason") != "finished":
        raise Problem("the mutation tool's results file is not that of a run that finished")
    places = [f"{c['path']}:{c['line']}:{c['column']} {c['mutationOperatorId']}" for c in changes]
    if sorted(places) != sorted(listed) or any("rerun" in c or "reusedFrom" in c for c in changes):
        raise Problem(f"the mutation tool has {len(places)} results, {len(set(places) & set(listed))} of the "
                      f"{len(listed)} small changes listed among them, or one of them was tried again")
    if head.get("workers") != min(workers, len(listed)):
        raise Problem(f"the mutation tool did not test {min(workers, len(listed))} small changes at a time")
    usable = {("failed", True): "killed", ("runtimeError", True): "killed", ("passed", True): "survived",
              ("passed", False): "not reached"}  # As Verdict.swift: a failure where the code did not run is no kill.
    verdicts = [usable.get((c["outcome"], c.get("activated"))) for c in changes]
    if None in verdicts:
        raise Problem(f"{verdicts.count(None)} of {len(verdicts)} small changes timed out or have no outcome that can be used")
    ends = [datetime.strptime(c["finishedAt"], "%Y-%m-%dT%H:%M:%S.%fZ").timestamp() for c in changes]
    return {**{key: head.get(key) for key in ("workers", "stopsAtFirstFailure", "baselineSeconds", "testRunSeconds",
                                              "timeoutSeconds")},
            "testBundlesRunDirectly": head.get("testBundlesRunDirectly", False),
            "phaseSeconds": max(ends) - min(end - c["durationSeconds"] for end, c in zip(ends, changes)),
            "smallChanges": [{"at": place, "verdict": verdict, "seconds": c["durationSeconds"], "endedBy": c["endedBy"]}
                             for place, verdict, c in zip(places, verdicts, changes)]}


# ---- Running commands ----

def git(*arguments, cwd=None):
    """Takes no lock it can do without, runs no hook, commits as nobody, and is given 30 minutes."""
    done = subprocess.run(["git", "--no-optional-locks", "-c", "core.hooksPath=/dev/null", "-c", "commit.gpgsign=false",
                           "-c", "user.name=telltale", "-c", "user.email=telltale@example.invalid", *map(str, arguments)],
                          cwd=cwd, env=ENVIRONMENT, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=1800)
    if done.returncode:
        raise Problem(f"git {arguments[0]} ended with status {done.returncode}", done.stderr.strip()[-300:])
    return done.stdout.strip()


def ask(*argv):
    """A fact that the run can do without, or that it is not known."""
    with contextlib.suppress(OSError, subprocess.SubprocessError):
        return subprocess.run(argv, capture_output=True, text=True, timeout=120, check=True).stdout.strip() or "not known"
    return "not known"


def swift_number(text):
    """(6, 4) from what `swift --version` says, or (0, 0)."""
    found = re.search(r"Swift version (\d+)\.(\d+)", text)
    return (int(found[1]), int(found[2])) if found else (0, 0)


def preflight(out, urls):
    """What the run needs, looked for before anything is timed."""
    if sys.platform != "darwin":
        raise Problem("this run needs macOS")
    lacking = [name for name in ("git", "swift", "perl", "ps", "shasum") if not shutil.which(name)]
    if not lacking and subprocess.run(["perl", "-MTime::HiRes", "-e", "1"], capture_output=True).returncode:
        lacking = ["perl's Time::HiRes, which the wrapper of swift and git takes the time with"]
    if lacking:
        raise Problem(f"not found: {', '.join(lacking)}")
    version = swift_number(ask("swift", "--version"))
    if version < (6, 4):
        raise Problem(f"swift on PATH is of version {version[0]}.{version[1]} (0.0: it gave none), and the package's manifest "
                      "is of 6.4: an older swift would read another")
    for url in urls:
        try:
            git("ls-remote", "--quiet", url, "HEAD")
        except (Problem, subprocess.TimeoutExpired) as error:
            raise Problem(f"{url} cannot be reached", *error.args) from None
    place = next(folder for folder in (out, *out.parents) if folder.exists())
    free = shutil.disk_usage(place).free / 1e9
    if free < 20:
        raise Problem(f"{free:.1f} GB are free at {place}, and the run needs 20")


def machine():
    return {"model": ask("sysctl", "-n", "hw.model"), "memory": ask("sysctl", "-n", "hw.memsize"), "host": socket.gethostname()}


def settings_of(subject, jobs, tool=None, telltale=None):
    """What has to be the same for a run to go on with what an earlier one left."""
    def sha256(file):
        return file and hashlib.sha256(Path(file).read_bytes()).hexdigest()
    return {"subject": subject, "jobs": jobs, "tool": tool and str(Path(tool).resolve()), "toolSha256": sha256(tool),
            "telltale": telltale and str(Path(telltale).resolve()), "telltaleSha256": sha256(telltale),
            "checkoutCommit": git("rev-parse", "HEAD", cwd=CHECKOUT), "scriptSha256": sha256(__file__),
            "swiftVersion": ask("swift", "--version"), "machine": machine()}


def end_session(session, grace):
    """Ends every process of a session: telltale and the mutation tool give what they start groups of their own, so
    ending a group is not enough. With a grace, each is first asked to stop, and given that many seconds."""
    def members():
        table = subprocess.run(["ps", "-axo", "pid=,stat="], capture_output=True, text=True, check=True).stdout
        for pid in (int(row.split()[0]) for row in table.splitlines() if not row.split()[1].startswith("Z")):
            with contextlib.suppress(ProcessLookupError, PermissionError):
                if os.getsid(pid) == session:
                    yield pid
    begun = time.monotonic()
    while left := list(members()):
        waited = time.monotonic() - begun
        if waited > grace + 60:
            raise Problem(f"{len(left)} processes that the command started could not be ended")
        for pid in left:
            with contextlib.suppress(ProcessLookupError):
                os.kill(pid, signal.SIGKILL if waited >= grace else signal.SIGTERM)
        time.sleep(0.2)


def command(argv, cwd, out, errors, env, limit):
    """Runs a command to its end, or to the limit in seconds: its wall and processor seconds, its status, and whether
    the limit ended it. The processor's seconds are of the command and the processes it waited for."""
    with open(out, "wb") as o, open(errors, "wb") as e:
        begun = time.monotonic()
        child = subprocess.Popen([str(argument) for argument in argv], cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                                 stdout=o, stderr=e, start_new_session=True)
    stopped = False
    try:
        while True:
            pid, status, used = os.wait4(child.pid, os.WNOHANG)
            wall = time.monotonic() - begun
            if pid:
                child.returncode = os.WEXITSTATUS(status) if os.WIFEXITED(status) else 128 + os.WTERMSIG(status)
                return wall, used.ru_utime + used.ru_stime, child.returncode, stopped
            if wall >= limit and not stopped:
                stopped = True
                end_session(child.pid, 10)
            time.sleep(0.05)
    finally:
        end_session(child.pid, 0)


class Profile:
    def __init__(self, out, settings, budget=480.0, limit=180.0, stages=STAGES):
        """Takes the folder for this run alone, and goes on with what is in it if its settings are the same."""
        self.out, self.budget, self.limit, self.stages = out, budget, limit, set(stages)
        self.begun, self.asked, self.changed, self.listed = time.monotonic(), [], {}, []
        if out == CHECKOUT or CHECKOUT in out.parents:
            raise Problem(f"{out} is inside the checkout, which this run must not write in")
        file = out / "settings.json"
        if out.exists() and not file.exists() and {one.name for one in out.iterdir()} - {"lock"}:
            raise Problem(f"{out} holds something, and not an earlier run of this")
        for folder in ("records", "tests", "logs", "work", "build"):
            (out / folder).mkdir(parents=True, exist_ok=True)
        self.lock = open(out / "lock", "w")
        try:
            fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise Problem(f"another run is using {out}") from None
        if not file.exists():
            self.write("settings.json", {**settings, "started": time.time()})
        kept = json.loads(file.read_text("utf-8"))
        others = [name for name, value in settings.items() if kept.get(name) != value]
        if others:
            raise Problem(f"{out} is of a run that differs from this one in: {', '.join(others)}")
        self.subject, self.jobs, self.started, self.given = kept["subject"], kept["jobs"], kept["started"], kept
        self.tool = Path(kept["tool"] or out / "build/mutation-tool/release/swift-mutator")
        self.telltale = Path(kept["telltale"] or out / "build/telltale/release/telltale")
        self.swift, self.configuration = shutil.which("swift"), out / "swift-mutator.yml"

    def shown(self, argument):
        """An argument as it may be written: the few paths this run knows by a name of their own."""
        for path, name in ((self.out, "<out>"), (self.tool, "<swift-mutator>"), (self.telltale, "<telltale>"),
                           (CHECKOUT, "<checkout>"), (self.swift, "swift")):
            argument = str(argument).replace(str(path), name)
        return argument

    def say(self, text):
        print(f"[{(time.monotonic() - self.begun) / 60:6.1f} min] {text}", flush=True)

    def write(self, name, value):
        """Writes a file under --out whole, or not at all."""
        part = self.out / f"{name}.part"
        part.write_text(value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, indent=1) + "\n", "utf-8")
        os.replace(part, self.out / name)

    def record(self, name):
        file = self.out / "records" / f"{name}.json"
        return json.loads(file.read_text("utf-8")) if file.exists() else {"outcome": "no record"}

    def ended(self, name):
        return self.record(name)["outcome"] == "ended"

    def place(self, name):
        return self.out / "work" / name / self.subject["name"]

    def drop(self, name):
        if (self.out / "work" / name).exists():
            shutil.rmtree(self.out / "work" / name)

    def step(self, stage, name, argv, needs=(), before=None, after=None, cwd=None, env=None, users=(), drops=()):
        """One command and its record. `before` gets its folder ready and is not timed; `after` reads what it left if
        it ended with status 0. A step of no stage is run for the stages that use it. What it `drops` is not needed
        once it has ended."""
        if not self.stages & {stage, *users}:
            return
        self.asked.append(name)
        if self.ended(name):
            return self.say(f"{name}: kept, since it ended in an earlier run")
        record = {"stage": stage, "name": name, "arguments": [self.shown(a) for a in argv],
                  "startOffset": round(time.time() - self.started, 1), "wallSeconds": None, "cpuSeconds": None,
                  "status": None, "outcome": "ended"}
        lacking, tested = [need for need in needs if not self.ended(need)], self.out / "tests" / f"{name}.json"
        why, said, logs = None, [], [self.out / "logs" / f"{name}.{kind}" for kind in ("out", "err")]
        if lacking:
            record["outcome"] = f"not started: {lacking[0]} did not end"
        elif time.monotonic() - self.begun >= self.budget * 60:
            record["outcome"] = "not started: the budget of minutes is used up"
        else:
            self.say(f"{name}: started")
            try:
                for old in [tested, *logs, *logs[0].parent.glob(f"{name}*.xml")]:
                    old.unlink(missing_ok=True)
                if before:
                    before()
                record["wallSeconds"], record["cpuSeconds"], record["status"], stopped = command(
                    argv, cwd or self.out, *logs, {**ENVIRONMENT, **(env or {})}, self.limit * 60)
                if stopped:
                    record["outcome"], why = "stopped at its limit", f"it was given {self.limit:g} minutes"
                elif record["status"]:
                    why = f"it ended with status {record['status']}"
                elif after:
                    record["found"] = after()
            except Problem as error:
                why, *said = error.args
            except Exception as error:  # Whatever it is, it is this command's failure, and the run goes on.
                why, said = f"what it left could not be read: {type(error).__name__}", [str(error)]
            if why:
                record.update(why=why, outcome="failed" if record["outcome"] == "ended" else record["outcome"])
        self.write(f"records/{name}.json", record)
        self.say(f"{name}: {record['outcome']}" + (f" after {record['wallSeconds']:.1f} s" if record["wallSeconds"] else "")
                 + (f": {why}" if why else ""))
        if why:  # Shown here, and not in the record, which is handed back.
            tails = [line for log in logs if log.exists() for line in log.read_text("utf-8", "replace").splitlines()[-12:]]
            print(*said, *tails, f"The whole of what it printed: {logs[0]} and {logs[1]}", sep="\n    | ", flush=True)
        if record["outcome"] == "ended":
            for folder in drops:
                self.drop(folder)

    def fresh(self, name, probe=None):
        """A new clone of the package at its commit, with the probe's edit committed on top."""
        self.drop(name)
        folder = self.place(name)
        folder.parent.mkdir(parents=True)
        git("clone", "--quiet", "--no-checkout", self.place("package"), folder)
        git("checkout", "--quiet", "--detach", self.subject["commit"], cwd=folder)
        if probe:
            path, *lines = self.subject["probes"][probe]
            text, old = (folder / path).read_text("utf-8"), "\n".join(["", *lines, ""])
            if text.count(old) != 1:
                raise Problem(f"the lines of the probe {probe} are {text.count(old)} times in its file, not once")
            first = text[:text.index(old)].count("\n") + 2
            self.changed[name] = {(path, first + i) for i in range(len(lines))}
            new = "\n".join(["", *(f"{line} // probe" for line in lines), ""])
            (folder / path).write_text(text.replace(old, new), "utf-8")
            git("commit", "--quiet", "--all", "--message", f"probe: {probe}", cwd=folder)

    def list_of(self, name, probe):
        """The small changes the plan holds: as many as the probe is for, and each on a line the probe changed."""
        plan, found = self.place(name) / "muter-mappings.json", []
        if plan.exists():
            found = [(m["filePath"], m["position"], m["mutationOperatorId"])
                     for file in json.loads(plan.read_text())["mappings"] for m in file["mappings"]]
        elsewhere = sum((path, at["line"]) not in self.changed[name] for path, at, _ in found)
        expected = 0 if probe == "none" else len(self.changed[name])
        if len(found) != expected or elsewhere:
            raise Problem(f"{len(found)} small changes are listed, {elsewhere} of them on lines the probe did not change, "
                          f"where {expected} were expected")
        return [f"{path}:{at['line']}:{at['column']} {kind}" for path, at, kind in found]

    def ready(self, name, probe):
        """A new clone with the probe and the list of its small changes, for the tool's run that follows. Not timed."""
        self.fresh(name, probe)
        logs = [self.out / "logs" / f"{name}-list.{kind}" for kind in ("out", "err")]
        status = command(self.lists, self.place(name), *logs, ENVIRONMENT, self.limit * 60)[2]
        if status:
            raise Problem(f"the mutation tool's list ended with status {status}")
        self.listed = self.list_of(name, probe)

    def facts(self):
        names = {"chip": "machdep.cpu.brand_string", "model": "hw.model", "cores": "hw.physicalcpu",
                 "memoryBytes": "hw.memsize", "performanceCores": "hw.perflevel0.physicalcpu",
                 "efficiencyCores": "hw.perflevel1.physicalcpu"}
        version = re.search(r"Swift version [\w.]+(?: \([\w. -]+\))?", (self.out / "logs/facts.out").read_text("utf-8"))
        return {**{fact: ask("sysctl", "-n", name) for fact, name in names.items()}, "macOS": ask("sw_vers", "-productVersion"),
                "swift": version[0], "xcode": " ".join(ask("xcodebuild", "-version").split()),
                "checkoutCommit": self.given["checkoutCommit"]}

    def tests(self, name, xml):
        console = (self.out / "logs" / f"{name}.out").read_text("utf-8", "replace")
        xctest, testing = read_files(xml, console) if xml else read_console(console)
        tests, by_target = xctest + testing, {}
        failed = sum(outcome == "failed" for _, outcome, _ in tests)
        if failed or not tests:
            raise Problem(f"{failed} of {len(tests)} tests failed, where some have to be run and none may fail")
        for test, _, seconds in tests:
            known = xml or test.startswith("-[")
            target = re.match(r"(?:-\[)?(\w+)", test)[1] if known else "Swift Testing, its target not on the console"
            number, sum_of = by_target.get(target, (0, 0.0))
            by_target[target] = (number + 1, round(sum_of + seconds, 4))
        self.write(f"tests/{name}.json", json.dumps({"byTarget": by_target, "tests": tests}, ensure_ascii=False) + "\n")
        return {"xctest": len(xctest), "swiftTesting": len(testing), "skipped": sum(o == "skipped" for _, o, _ in tests)}

    def one(self):
        """What telltale says of the one small change, the calls it made of swift and git, and the mutation tool's times."""
        folder = self.out / "work" / "tool-one"
        report = json.loads((folder / "mutants.json").read_text("utf-8"))
        changes = [m for file in report["files"] for line in file["lines"] for m in line["mutants"]]
        if report["status"] != "judged" or len(changes) != 1 or len(report["attempts"]) != 1:
            raise Problem(f"telltale gives {len(changes)} small changes after {len(report['attempts'])} attempts, where one "
                          "judged after one attempt was expected", str(report.get("reason")))
        calls = []
        for line in (folder / "wrap.log").read_text("utf-8").splitlines():
            name, depth, start, end, status, _, arguments = line.split("\t")
            calls.append({"name": name, "depth": int(depth), "seconds": round(float(end) - float(start), 3),
                          "status": int(status),  # And no argument that is a path or an address.
                          "arguments": " ".join(word for word in arguments.split() if not re.search("[/@]", word))})
        return {"verdict": changes[0]["verdict"], "calls": calls,
                "mutationTool": tool_times(folder / "work" / "attempt-1", self.listed, 1)}

    def run(self):
        swift, args, jobs, out = self.swift, self.subject["args"], ["-j", str(self.jobs)], self.out
        asked = [*args, "--verbose", *jobs]  # What telltale puts after `swift test`: RunSetup, in Setup.swift.
        tool, telltale, commit = self.tool, self.telltale, self.subject["commit"]
        needs_tool = {"listing", "tool-one", "tool-workers"}

        def binary(name, file, given, package, users, before=None):
            self.step("setup", name, ["shasum", file] if given else [
                swift, "build", "-c", "release", *jobs, "--product", file.name, "--package-path", package,
                "--scratch-path", out / "build" / name], users=users, before=before,
                after=lambda: {"sha256": hashlib.sha256(file.read_bytes()).hexdigest(), "given": bool(given)})

        def clone(name, url, commit):
            self.drop(name)
            git("clone", "--quiet", url, self.place(name))
            git("checkout", "--quiet", "--detach", commit, cwd=self.place(name))

        self.step("facts", "facts", [swift, "--version"], after=self.facts)
        binary("telltale", telltale, self.given["telltale"], CHECKOUT, {"tool-one"})
        binary("mutation-tool", tool, self.given["tool"], self.place("mutation-tool"), needs_tool,
               None if self.given["tool"] else lambda: clone("mutation-tool", MUTATOR["url"], MUTATOR["commit"]))
        self.step("setup", "package", ["git", "-C", self.place("package"), "rev-parse", "HEAD"],
                  users=set(STAGES) - {"facts"}, before=lambda: clone("package", self.subject["url"], commit))

        # `swift test -c release` turns testable imports on by itself, and `swift build` does not.
        flags = {"plain": [], "coverage": ["--enable-code-coverage"], "release": ["-c", "release"]}
        for form, own in flags.items():
            testable = ["-Xswiftc", "-enable-testing"] if form == "release" else []
            self.step("builds", f"build-{form}", [swift, "build", "--build-tests", *own, *testable, *asked],
                      needs=["package"], before=lambda form=form: self.fresh(form), cwd=self.place(form))

        def suite(stage, name, more=()):
            form = name.split("-")[1]
            place = form if form in flags else "plain"
            xml = out / "logs" / f"{name}.xml" if form.startswith("workers") else None
            workers = ["--parallel", "--num-workers", form[-1], "--xunit-output", xml] if xml else []
            self.step(stage, name, [swift, "test", *workers, *asked, *flags.get(form, []), "--skip-build", *more],
                      needs=[f"build-{place}"], cwd=self.place(place), after=lambda: self.tests(name, xml),
                      drops=[form] if form in ("coverage", "release") else ())
        for name in COMMANDS["suite"]:
            suite("suite", name)
        suite("target", "target-serial", ["--filter", self.subject["target"]])

        # The mutation tool's configuration and commands are those of MutantsRun.swift. Its base is the package's
        # commit, and not the one telltale makes for it: for these probes the changed lines are the same.
        self.configuration.write_text(f"executable: {json.dumps(swift)}\narguments:\n" + "".join(
            f"- {json.dumps(argument)}\n" for argument in ["test", *asked]))
        common = ["--skip-update-check", "-c", self.configuration]
        self.lists = [tool, "mutate-without-running", "--since", commit, "--changed-lines", "--skip-coverage", *common]
        for name in COMMANDS["listing"]:
            probe = name.split("-")[1]
            self.step("listing", name, self.lists, needs=["mutation-tool", "package"], drops=[name], cwd=self.place(name),
                      before=lambda: self.fresh(name, probe), after=lambda: {"smallChanges": self.list_of(name, probe)})

        def with_one():
            self.ready("tool-one", "one")  # Only for its list: telltale takes a clone with nothing in it.
            self.fresh("tool-one", "one")
        work = out / "work" / "tool-one"
        self.step("tool-one", "tool-one", [
            telltale, "mutants", "--base", commit, "--tool", tool, "--project", self.place("tool-one"),
            "--work", work / "work", "--out", work / "mutants.json", "--jobs", self.jobs, "--", *args],
            needs=["telltale", "mutation-tool", "package"], before=with_one, after=self.one, drops=["tool-one"],
            env={"PATH": f"{WRAP}:{os.environ['PATH']}", "WRAP_REAL_SWIFT": swift, "WRAP_REAL_GIT": shutil.which("git"),
                 "WRAP_LOG": str(work / "wrap.log")})
        for name in COMMANDS["tool-workers"]:
            self.step("tool-workers", name, [tool, "run-without-mutating", self.place(name) / "muter-mappings.json",
                                             "--workers", name[-1], "--keep-all-logs", *common], drops=[name],
                      needs=["mutation-tool", "package"], before=lambda: self.ready(name, "three"), cwd=self.place(name),
                      after=lambda: tool_times(self.place(name).parent, self.listed, int(name[-1])))

    # ---- What is made of the records ----

    def measured(self):
        """The numbers of TIMES, each the median of its commands. One that is not known raises Unknown when it is used."""
        class Times(dict):
            def __missing__(times, key):
                raise Unknown(unknown[key])
        times, values, unknown = Times(), {}, {}
        for key, names in {**TIMES, "ratio": COMMANDS["tool-workers"]}.items():
            records = [self.record(name) for name in names]
            lacking = [f"{name}: {r['outcome']}" for name, r in zip(names, records) if r["outcome"] != "ended"]
            if lacking:
                unknown[key] = lacking[0]
            if key != "ratio":
                values[key] = [r["wallSeconds"] if r["outcome"] == "ended" else None for r in records]
                times.update({} if lacking else {key: statistics.median(values[key])})
        if "ratio" in unknown:
            unknown["outside"] = unknown["ratio"]
            return times, values, unknown, {"verdict": "unknown", "why": unknown["ratio"]}
        (phase1, all1), (phase4, all4) = ((r["found"]["phaseSeconds"], r["wallSeconds"]) for r in records)
        times["ratio"], times["outside"] = phase4 / phase1, (all4 - phase4) - (all1 - phase1)
        return times, values, unknown, compare(*(
            [[c["at"], c["verdict"], 0] for c in r["found"]["smallChanges"]] for r in records))

    def compared(self, first, second):
        for name in (first, second):
            if not self.ended(name):
                return {"verdict": "unknown", "why": f"{name}: {self.record(name)['outcome']}"}
        return compare(*(json.loads((self.out / "tests" / f"{n}.json").read_text("utf-8"))["tests"] for n in (first, second)))

    def summary(self):
        """Writes result.json, summary.md and keep/. Returns whether nothing private is in them."""
        t, values, unknown, small = self.measured()
        pairs = {"serial": ("serial-1", "serial-2"), "workers1": ("workers1-1", "workers1-2"),
                 "workers4": ("workers4-1", "workers4-2"), "serial-coverage": ("serial-1", "coverage"),
                 "serial-release": ("serial-1", "release"), "workers1-workers4": ("workers1-1", "workers4-1")}
        compared = {key: self.compared(f"suite-{a}", f"suite-{b}") for key, (a, b) in pairs.items()}
        compared["small-changes"] = small
        records = [json.loads(file.read_text("utf-8")) for file in sorted((self.out / "records").glob("*.json"))]
        records.sort(key=lambda r: r["startOffset"])
        outcomes = {r["name"]: r["outcome"] for r in records}
        check = z6(t, outcomes)
        found = {r["name"]: r.get("found") for r in records if r["outcome"] == "ended"}
        result = {
            "schema": "telltale.profile/1", "subject": self.subject, "jobs": self.jobs, "facts": found.get("facts"),
            "mutationToolCommit": None if self.given["tool"] else MUTATOR["commit"],
            "tools": {name: found.get(name) for name in ("telltale", "mutation-tool")},
            "outcomes": outcomes, "why": {r["name"]: r["why"] for r in records if "why" in r}, "z6": check,
            "seconds": values, "medians": dict(t), "notKnown": unknown,
            "suites": {name: what for name, what in found.items() if "swiftTesting" in (what or {})},
            "comparisons": compared, "toolOne": found.get("tool-one"),
            "toolWorkers": {name: found.get(name) for name in COMMANDS["tool-workers"]},
            "ideas": judge(t, compared, check)}
        self.write("result.json", result)
        self.write("summary.md", page(result))
        return self.keep()

    def keep(self):
        files = [self.out / "result.json", self.out / "summary.md", *sorted((self.out / "records").glob("*.json")),
                 *sorted((self.out / "tests").glob("*.json"))]
        patterns = [*replay.private_patterns(), ("an address with a password or a token", re.compile(r"://[^/\s\"']*@")),
                    ("the user's name", re.compile(rf"(?<!\w){re.escape(getpass.getuser())}(?!\w)"))]
        hits = set()
        for file in files:
            # The names shown() puts in place of a path are taken out first, and what follows one is then a relative
            # path: another absolute path beside it is still found, and so is one that goes up with "..".
            text = re.sub(r"<(?:out|checkout|swift-mutator|telltale)>(?![^\s\"]*\.\.)", "x", file.read_text("utf-8"))
            hits |= replay.private_hits_in_text(text, str(file.relative_to(self.out)), patterns, file.suffix == ".json")
        for old in (self.out / "keep", self.out / "keep.tar.gz"):
            if old.exists():
                shutil.rmtree(old) if old.is_dir() else old.unlink()
        if hits:
            print(f"NOTHING IS HANDED BACK: {len(hits)} places hold what may not be.",
                  *(": ".join(hit) for hit in sorted(hits)[:20]), sep="\n  ", flush=True)
            return False
        for file in files:
            to = self.out / "keep" / file.relative_to(self.out)
            to.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(file, to)

        def nobody(entry):  # An archive names the user who owns each file.
            entry.uid = entry.gid = 0
            entry.uname = entry.gname = ""
            return entry
        with tarfile.open(self.out / "keep.tar.gz", "w:gz") as archive:
            archive.add(self.out / "keep", "keep", filter=nobody)
        self.say(f"to hand back: {self.out / 'keep.tar.gz'}")
        return True


def page(r):
    """summary.md, from what result.json holds and nothing else. Only here are numbers rounded."""
    def table(head, rows):
        return ["", "| " + " | ".join(head) + " |", "|" + "---|" * len(head), *(
            "| " + " | ".join("unknown" if cell is None else str(cell) for cell in row) + " |" for row in rows)]

    def seconds(value):
        return "unknown" if value is None else f"{value:.1f} s"
    check = r["z6"]
    lines = [f"# {r['subject']['name']} at {r['subject']['commit'][:8]}: where the time goes", "",
             f"Z6 is {'' if check['passed'] else 'not '}passed: {check['ended']} of {check['commands']} commands of the seven "
             f"stages ended, and {check['why']}" + (f", {check['apart']:.2%} apart" if "apart" in check else "") +
             f". {r['jobs']} build jobs. Seconds are of this machine; the shares are what is compared."]
    lines += table(["Fact", "Of this machine"], (r["facts"] or {}).items())
    not_ended = {name: outcome for name, outcome in r["outcomes"].items() if outcome != "ended"}
    lines += ["", f"Of the {len(r['outcomes'])} commands asked for, those that build the tools and clone among them, "
              f"{len(r['outcomes']) - len(not_ended)} ended.",
              *(": ".join(filter(None, [f"- {name}", outcome, r["why"].get(name)])) for name, outcome in not_ended.items())]
    lines += table(["Measured", "Seconds", "Median"], [
        [key, ", ".join(map(seconds, values)), seconds(r["medians"].get(key))] for key, values in r["seconds"].items()])
    lines += table(["Run of the tests", "XCTest", "Swift Testing", "Skipped"], [
        [name, s["xctest"], s["swiftTesting"], s["skipped"]] for name, s in r["suites"].items()])
    lines += table(["Compared by name", "Verdict", "Why"], [[k, c["verdict"], c["why"]] for k, c in r["comparisons"].items()])
    if "ratio" in r["medians"]:
        lines += ["", f"With four workers the small changes take {r['medians']['ratio']:.1%} of their time with one, and "
                  f"what is outside them {r['medians']['outside']:+.1f} s."]
    base = r["ideas"]["I1"]["times"].get("", {})  # What I1 is judged against is the tool today.
    lines += table(["Model", "None tried", "1 tried", "6 tried"], [
        [f"{part}, {form}"] + [seconds((base[n] if form == "with A2" else base[n]["without"])[part]) if base else None
                               for n in "016"]
        for form in ("with A2", "today") for part in ("failBefore", "mutants", "both")])
    lines += table(["Idea", "Both checks with 0 / 1 / 6 tried, and the share taken off", "Rule 1", "Rule 2", "Let through"], [
        [f"{idea} {row['idea']}" + (f", {case}" if case else ""),
         " / ".join(f"{one['both']:.1f} s, {one['shareSaved']:.2%}" for one in times.values()) or None,
         *([row["verdict"], "", ""] if not row["decided"] else
           [f"{row['rule1']}: {row['rule1Why']}", f"{row['rule2']}: {row['rule2Why']}", "yes" if row["letThrough"] else "no"])]
        for idea, row in r["ideas"].items() for case, times in (row["times"] or {"": {}}).items()])
    if "paysFromShareCaught" in r["ideas"]["I6"]:
        lines += ["", f"I6 pays where more than {r['ideas']['I6']['paysFromShareCaught']:.2%} of the changes are caught there."]
    return "\n".join(lines + ["", "Rule 3 is not judged here."]) + "\n"


# ---- The self-test ----

TINY = {
    "Package.swift": """// swift-tools-version:6.2
import PackageDescription
let package = Package(name: "Tiny", targets: [
  .target(name: "Pile", swiftSettings: [.strictMemorySafety()]),
  .testTarget(name: "PileTests", dependencies: ["Pile"]), .testTarget(name: "LeafTests", dependencies: ["Pile"]),
])
""", ".gitignore": ".build/\n", "Sources/Pile/Pile.swift": """public final class Ledger {
  public private(set) var closed = 0
  public init() {}
  public func close() { closed += 1 }
}
@frozen @safe public struct Pile: ~Copyable {
  @usableFromInline @unsafe let _pointer: UnsafeMutablePointer<Int>
  @usableFromInline let ledger: Ledger
  public init(_ value: Int, ledger: Ledger) {
    unsafe _pointer = .allocate(capacity: 1)
    unsafe _pointer.initialize(to: value)
    self.ledger = ledger
  }
  @_alwaysEmitIntoClient public var value: Int { unsafe _pointer.pointee }
  @_alwaysEmitIntoClient deinit {
    ledger.close()
    unsafe _pointer.deinitialize(count: 1)
    unsafe _pointer.deallocate()
  }
}
func hidden(_ value: Int) -> Int { value }
""", "Tests/PileTests/PileTests.swift": """import XCTest
@testable import Pile
final class PileTests: XCTestCase {
  func testValue() { XCTAssertEqual(Pile(3, ledger: Ledger()).value, 3) }
  func testHidden() { XCTAssertEqual(hidden(4), 4) }
  func testSkipped() throws { throw XCTSkip("not here") }
}
""", "Tests/LeafTests/LeafTests.swift": """import Testing
import Pile
@Suite struct Closing {
  @Test func closes() { let ledger = Ledger(); do { _ = Pile(1, ledger: ledger) }; #expect(ledger.closed == 1) }
  @Test(.disabled("not here")) func later() {}
  @Test("Several", arguments: 0...2) func holds(value: Int) { #expect(Pile(value, ledger: Ledger()).value == value) }
}
"""}
PILE, LINE = "Sources/Pile/Pile.swift", "    unsafe _pointer.deinitialize(count: 1)"
TINY_PROBES = {"none": [PILE, "  @usableFromInline let ledger: Ledger"], "one": [PILE, LINE],
               "three": [PILE, "    ledger.close()", LINE, "    unsafe _pointer.deallocate()"]}


def self_test(tool, telltale):
    failed = []

    def check(what, got, wanted):
        print(f"{'ok      ' if got == wanted else 'NOT OK  '} {what}" + ("" if got == wanted else f": {got!r}, not {wanted!r}"))
        if got != wanted:
            failed.append(what)

    def refused(what, words, do, *arguments):
        try:
            got = f"nothing was refused: {do(*arguments)}"
        except Problem as error:
            got = error.args[0]
        check(f"refused: {what}", got if words not in got else words, words)
    made_up = {"plainBuild": 30, "coverageBuild": 40, "releaseBuild": 60, "serial": 200, "workers1": 300, "workers4": 100,
               "coverage": 220, "release": 50, "target": 5, "listing": 2, "ratio": 0.4, "outside": 10}
    for idea, case, wanted in [  # Worked out by hand from the text of model().
            ("", 0, [662, 1550, 2550]), ("today", 0, [920, 1550, 2550]), ("I1", 0, [662, 1550, 2550]),
            ("I2", 0, [662, 1780, 2780]), ("I2", 1, [662, 1520, 2520]), ("I3", 0, [262, 1150, 2150]),
            ("I4", 0, [662, 1550, 1840]), ("I5", 0, [272, 595, 845]), ("I6", 0, [662, 1355, 1380]),
            ("I6", 1, [662, 1555, 2580]), ("I7", 0, [662, 1300, 2300])]:
        name = CASES.get(idea, [""])[case]
        check(f"the model: {idea or 'with A2'} {name}".strip(), [
            round(model(made_up, n, idea, name)["both"], 6) for n in (0, 1, 6)], wanted)
    ways = dict.fromkeys(["serial", "workers1", "workers4", "serial-coverage", "workers1-workers4", "small-changes"],
                         {"verdict": "same", "why": "made up"})
    differ, holds = {"verdict": "differ", "why": "made up"}, {"modelHolds": True}

    def rules(t, changed, check):
        ideas = judge(t, {**ways, **dict.fromkeys(changed, differ)}, check)
        return [f"{ideas[i]['rule1']}, {ideas[i]['rule2']}: {ideas[i]['letThrough']}" for i in DECIDED]
    check("rules 1 and 2", rules(made_up, ["serial"], holds), ["pass, pass: True", "pass, pass: True"])
    check("rule 2 where the ways differ", rules(made_up, ["workers4", "small-changes"], holds),
          ["pass, unknown: False", "pass, fail: False"])
    check("nothing is let through where the model does not hold", rules(made_up, [], {"modelHolds": False, "why": ""}),
          ["unknown, pass: False"] * 2)
    # I3 takes most off with 1 tried, where both checks take 1550 s: 2 x (300 - workers4) of them.
    check("a saving of 24.96% fails and one of 25.04% passes", [
        rules({**made_up, "workers4": 300 - share * 775}, [], holds)[0] for share in (0.2496, 0.2504)],
        ["fail, pass: False", "pass, pass: True"])
    every = {name: "ended" for names in COMMANDS.values() for name in names}
    check("Z6 at 24.96% and at 25.04%, and with a command that did not end", [
        z6({**made_up, "toolOne": 890 / (1 + apart)}, outcomes)["passed"] for apart, outcomes in (
            (0.2496, every), (0.2504, every), (0.2, {**every, "suite-release": "failed"}))], [True, False, False])
    a, b = [["x", "passed", 1], ["x", "passed", 1], ["y", "passed", 1]], [["x", "passed", 1], ["y", "failed", 1]]
    mixed = [["x", "passed", 1], ["x", "failed", 1], ["y", "passed", 1]]
    check("tests compared by name", [compare(*pair)["verdict"] for pair in (
        (a, a), (b, b[:1] + a[2:]), (a, a[:2]), (a, b), (mixed, mixed), ([], []))],
        ["same", "differ", "unknown", "unknown", "unknown", "unknown"])
    check("versions of Swift", [swift_number(said) for said in ("Apple Swift version 6.10.1 (x)", "Swift version 5.9-dev", "")],
          [(6, 10), (5, 9), (0, 0)])
    refused("a console whose totals count other tests", "its totals count 0 and 2", read_console,
            "Test run with 2 tests in 1 suite passed after 1 seconds.")

    with tempfile.TemporaryDirectory(prefix="profile-self-test-") as folder:
        scratch = Path(folder).resolve()
        log, short = [scratch / "o", scratch / "e"], "(set -m; sleep 77.7 & wait) & sleep 77.7"
        wall, _, _, stopped = command(["/bin/bash", "-c", short], folder, *log, None, 1)
        left = subprocess.run(["pgrep", "-f", "sleep 77.7"], capture_output=True, text=True).stdout.split()
        check("a command over its limit is ended with all it started", (stopped, wall < 5, left), (True, True, []))

        line = "Test Case '-[M.C {}]' {} (0.1 seconds)\n"
        console = line.format("a", "passed") + line.format("b", "skipped") + (
            "Test Suite 'M.xctest' passed at \n Executed 2 tests, with 1 test skipped")

        def report(*names):
            cases = "".join(f'<testcase classname="M.C" name="{name}" time="1"/>' for name in names)
            (scratch / "x.xml").write_text(f"<testsuites>{cases}</testsuites>")
            return read_files(scratch / "x.xml", console)[0]
        check("a skipped test in XCTest's file", report("a", "b"), [["-[M.C a]", "passed", 1.0], ["-[M.C b]", "skipped", 1.0]])
        words = "1 tests of XCTest's report file are not on the console with the same outcome"
        refused("a file that names another test", words, report, "a", "c")
        console = console.replace("a]' passed", "a]' failed")
        refused("a test that passed in the file and not on the console", words, report, "a", "b")

        change = {"kind": "mutant", "path": "A.swift", "line": 1, "column": 2, "mutationOperatorId": "R", "outcome": "passed",
                  "activated": True, "finishedAt": "2026-01-01T00:00:09.000Z", "durationSeconds": 4.5, "endedBy": "exited"}

        (scratch / "x_muter_logs/run").mkdir(parents=True)

        def results(*changes, workers=1):
            lines = [{"kind": "header", "workers": workers}, *changes, {"kind": "end", "reason": "finished"}]
            (scratch / "x_muter_logs/run/results.jsonl").write_text("\n".join(map(json.dumps, lines)))
            return tool_times(scratch, ["A.swift:1:2 R"], 4)
        check("the mutation tool's results", [results(change)[k] for k in ("workers", "phaseSeconds")], [1, 4.5])
        for what, words, *changes in [
                ("no result", "0 results", ), ("another place", "0 of the 1", {**change, "line": 3}),
                ("a second try", "tried again", {**change, "rerun": {}}), ("two results", "2 results", change, change),
                ("a timeout", "1 of 1 small changes timed out", {**change, "outcome": "timeout"}),
                ("code not known to have run", "1 of 1 small changes timed out", {**change, "activated": None})]:
            refused(what, words, results, *changes)
        refused("more workers than small changes", "did not test 1 small", lambda: results(change, workers=4))

        package = scratch / "source" / "Tiny"
        for path, text in TINY.items():
            (package / path).parent.mkdir(parents=True, exist_ok=True)
            (package / path).write_text(text)
        git("init", "--quiet", package)
        git("add", "--all", cwd=package)
        git("commit", "--quiet", "--message", "tiny", cwd=package)
        settings = settings_of({"url": str(package), "name": "Tiny", "commit": git("rev-parse", "HEAD", cwd=package),
                                "args": [], "target": "LeafTests", "probes": TINY_PROBES}, 4, tool, telltale)
        settings["subject"]["url"] = os.path.relpath(package)  # A path of this machine is not handed back.
        stages, out = STAGES if tool else STAGES[:4], scratch / "out"

        def go(out, **more):
            run = Profile(out, settings, stages=stages, **more)
            run.run()
            return run, run.summary(), json.loads((out / "result.json").read_text())
        run, _, result = go(scratch / "none", budget=0)
        check("with no budget nothing is started, and rule 1 is unknown", (
            {o.split(":")[0] for o in result["outcomes"].values()}, {result["ideas"][i]["rule1"] for i in DECIDED}),
            ({"not started"}, {"unknown"}))

        run, handed_back, result = go(out)
        check("every command ended", result["why"], {})
        check("those of the stages", result["z6"]["ended"], sum(len(COMMANDS[stage]) for stage in stages))
        read = {n: (s["xctest"], s["swiftTesting"], s["skipped"]) for n, s in result["suites"].items()}
        check("tests read of the target: XCTest's, Swift Testing's and skipped", read.pop("target-serial"), (0, 3, 1))
        check("and in each of the other 8 runs", (len(read), set(read.values())), (8, {(3, 3, 2)}))
        check("the runs' tests are the same", {
            (c["verdict"], c["compared"]) for k, c in result["comparisons"].items() if k != "small-changes"}, {("same", 6)})
        if tool:
            check("listed", [len(run.record(name)["found"]["smallChanges"]) for name in COMMANDS["listing"]], [0, 1, 3])
            check("telltale's one small change", result["toolOne"]["verdict"], "survived")
            check("its runs of swift test were seen", sum(c["name"] == "swift" and c["arguments"].startswith("test")
                                                          for c in result["toolOne"]["calls"]) >= 2, True)
            check("three small changes, by workers", [(f["workers"], sorted(c["verdict"] for c in f["smallChanges"]))
                                                      for f in result["toolWorkers"].values()],
                  [(w, ["killed", "survived", "survived"]) for w in (1, 3)])
            check("rule 2 of I4", result["ideas"]["I4"]["rule2"], "pass")
            print(f"         (Z6 on so small a package says nothing: {result['z6']['why']})")
        check("handed back", (handed_back, sorted(p.name for p in (out / "keep").iterdir())),
              (True, ["records", "result.json", "summary.md", "tests"]))
        with tarfile.open(out / "keep.tar.gz") as archive:
            check("the archive names no user", {(m.uname, m.uid) for m in archive.getmembers()}, {("", 0)})

        refused("a second run while one is going on", "another run is using", Profile, out, settings)
        run.lock.close()
        refused("going on with another checkout and other jobs", "differs from this one in: jobs, checkoutCommit", Profile, out,
                {**settings, "jobs": 5, "checkoutCommit": "0"})
        run.say, without = lambda _: None, {}
        for file in sorted((out / "records").iterdir()):
            kept = file.read_text()
            file.write_text(json.dumps({**json.loads(kept), "outcome": "failed", "found": None}))
            without[file.stem] = run.summary()
            file.write_text(kept)
        check("whichever command did not end, there is a summary", set(without.values()), {True})
        for what, text in {"an absolute path": "/opt/elsewhere/x", "a path out of the folder": "<out>/../../elsewhere/x",
                           "an address of e-mail": "qa" + "@" + "example.invalid", "a token": "ghp_" + "a" * 36,
                           "an address with a password": "https://qa:secret" + "@" + "localhost"}.items():
            (out / "tests/planted.json").write_text(json.dumps([text]))
            check(f"not handed back: {what}", (run.summary(), (out / "keep").exists()), (False, False))
        (out / "tests/planted.json").unlink()
        before = {p.name: p.stat().st_mtime_ns for p in (out / "records").iterdir()}
        (out / "records/target-serial.json").unlink()
        go(out)
        after = {p.name: p.stat().st_mtime_ns for p in (out / "records").iterdir()}
        check("a second run does only what has no record that ended", [n for n in after if after[n] != before[n]],
              ["target-serial.json"])
    if not tool:
        print("NOT RUN  listing, tool-one and tool-workers: no --tool was given")
    print(f"{len(failed)} checks are not ok." if failed else "Every check is ok.")
    return 1 if failed else 0


def main():
    parser = argparse.ArgumentParser(description="Where the time of the two checks goes on a large package.")
    commands = parser.add_subparsers(dest="command", required=True)
    run, summary, test = (commands.add_parser(name) for name in ("run", "summary", "self-test"))
    for one in (run, summary):
        one.add_argument("--out", required=True)
    run.add_argument("--jobs", type=int, default=4)
    run.add_argument("--budget-minutes", type=float, default=480)
    run.add_argument("--limit-minutes", type=float, default=180)
    run.add_argument("--stages", default=",".join(STAGES))
    for one in (run, test):
        one.add_argument("--tool")
    test.add_argument("--telltale")
    given = parser.parse_args()
    if given.command == "run" and shutil.which("caffeinate") and "PROFILE_AWAKE" not in os.environ:
        os.environ["PROFILE_AWAKE"] = "1"  # The machine is not to sleep. This process becomes caffeinate's.
        os.execvp("caffeinate", ["caffeinate", "-i", sys.executable, *sys.argv])
    for number in (signal.SIGTERM, signal.SIGHUP):  # So that what is running is ended too, unless nohup is in use.
        if signal.getsignal(number) != signal.SIG_IGN:
            signal.signal(number, lambda number, _: sys.exit(128 + number))
    try:
        if given.command == "self-test":
            return self_test(given.tool, given.telltale)
        out = Path(given.out).resolve()
        if given.command == "summary":
            if not (out / "settings.json").exists():
                raise Problem(f"{out} is not of an earlier run")
            return 0 if Profile(out, {"machine": machine()}).summary() else 1
        stages = given.stages.split(",")
        if set(stages) - set(STAGES) or given.jobs < 1:
            raise Problem(f"--stages takes some of {','.join(STAGES)}, and --jobs a number of 1 or more")
        if git("status", "--porcelain", cwd=CHECKOUT):
            raise Problem("the checkout has changes that are not committed")
        preflight(out, [SUBJECT["url"]] + ([] if given.tool else [MUTATOR["url"]]))
        profile = Profile(out, settings_of(SUBJECT, given.jobs, given.tool), given.budget_minutes, given.limit_minutes, stages)
    except (Problem, OSError) as error:  # A --tool that is not there, for one.
        print(*(error.args if isinstance(error, Problem) else [error]), sep="\n", file=sys.stderr)
        return 2
    profile.run()
    handed_back, changed = profile.summary(), git("status", "--porcelain", cwd=CHECKOUT)
    if changed:
        print(f"THE CHECKOUT WAS CHANGED, which this run must not do:\n{changed}", flush=True)
    not_ended = [name for name in profile.asked if not profile.ended(name)]
    profile.say(f"{len(profile.asked) - len(not_ended)} of {len(profile.asked)} commands ended")
    return 0 if handed_back and not changed and not not_ended else 1


if __name__ == "__main__":
    sys.exit(main())
