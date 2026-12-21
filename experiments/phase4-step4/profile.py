#!/usr/bin/env python3
"""Step 4 of Phase 4, part B: where the time of the two checks goes on a large package.

    python3 experiments/phase4-step4/profile.py run --out <folder outside the checkout> [--jobs 4]
        [--budget-minutes 240] [--limit-minutes 60] [--stages facts,builds,...] [--tool <swift-mutator>]
    python3 experiments/phase4-step4/profile.py summary --out <folder>
    python3 experiments/phase4-step4/profile.py self-test [--tool <swift-mutator>] [--telltale <file>]

The rules are those of "Part B" in ACCEPTANCE.md beside this file. `run` takes apple/swift-collections at one
commit, with changes made up here on top (SUBJECT, below), and runs the seven stages in their order: facts,
builds, suite, target, listing, tool-one, tool-workers. Before them it builds telltale from this checkout, and
the mutation tool from its public repository at the commit the trial pinned, unless --tool names a build of it.
It needs macOS, git, a Swift toolchain on PATH and the network, and no gh. It reads this checkout, which has to
have no change that is not committed, and writes nothing in it; it commits and pushes nothing. All it writes is
under --out:

    records/<name>.json   one for each command, written when it ends: its arguments, start, wall and processor
                          seconds, status, what was read from its output, and its outcome, which is "ended",
                          "failed", "stopped at its limit" or "not started: <reason>"
    tests/<name>.json     each test of a run of the tests, with its outcome and seconds, and sums by test target
    result.json           everything the ideas are judged by; summary.md is one page of the same
    keep/, keep.tar.gz    the four above, which is what is handed back
    logs/, build/, work/  the commands' output, the tools' builds and the clones; not handed back

A command is given --limit-minutes, and then it and all it started are ended. None is started once the budget is
used up. A command that needs one that did not end is not started; the others still are. `run` again with the same
--out leaves the records that ended and does the rest, so a run that was cut short can go on. Machine paths, the
user's name and the machine's are taken out of what is written, and what is handed back is searched for them: if
one is there, this says so and nothing is handed back. `summary` writes result.json, summary.md and keep/ again.

`run` ends with 0 if every command ended, with 1 if one did not or something is wrong with what is handed back
(the summary is written all the same, and says what is unknown), and with 2 if it could not start.

How long: not measured. From the seconds the replay of step 3 kept, about an hour and a half on that machine, and
a runner was 2.2 to 5.4 times slower. telltale's own run on one small change took 18 minutes there, so a machine
more than three times slower needs a higher --limit-minutes, and a budget to go with it.

`self-test` checks the arithmetic on made-up numbers, and does a whole run on a tiny package it makes in a
temporary folder: some minutes, most of them the build of telltale if --telltale names none. Without --tool it
leaves out the three stages that need the mutation tool, and says so.
"""
import argparse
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
WRAP = CHECKOUT / "experiments" / "phase3-step6" / "wrap"
MUTATOR = {"url": "https://github.com/Joseph-Cursio/SwiftMutator.git",
           "commit": "29ed9407732b99e739a5e5e159fa0c9afa624075"}
NOBODY = ["-c", "user.name=telltale", "-c", "user.email=telltale@example.invalid"]
STAGES = ["facts", "builds", "suite", "target", "listing", "tool-one", "tool-workers"]
# A probe is a file and lines of it that stand there once, one after the other. Each gets a comment at its end, so
# nothing behaves otherwise and the line counts as changed. The mutation tool lists 0, 1 and 3 small changes on them.
LISTED = {"none": 0, "one": 1, "three": 3}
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
    """What a command left is not what was expected, or the run cannot start."""


class Unknown(Exception):
    """A number that something needs was not measured, with why."""


# ---- The arithmetic, fixed before the run ----

IDEAS = {"I1": "list first", "I2": "no coverage until a change survives", "I3": "four test processes in fail-before",
         "I4": "four workers in the mutation tool", "I5": "the package's tests in release",
         "I6": "first the test targets that can reach the change", "I7": "one first run for both checks"}
# The numbers the arithmetic takes, and the commands each is the median of. "ratio" is made in measured().
TIMES = {"plainBuild": ["build-plain"], "coverageBuild": ["build-coverage"], "releaseBuild": ["build-release"],
         "serial": ["suite-serial-1", "suite-serial-2"], "workers1": ["suite-workers1-1", "suite-workers1-2"],
         "workers4": ["suite-workers4-1", "suite-workers4-2"], "coverage": ["suite-coverage"],
         "release": ["suite-release"], "target": ["target-serial"], "listing": ["listing-none"], "toolOne": ["tool-one"]}


def model(t, n, ideas=(), best=True):
    """The seconds of both checks for a change with n small changes listed, with some of the ideas in place.

        fail-before = 2 x (plain build + workers1)
        mutants     = coverage build + coverage run + (if n > 0) plain build + (2 + n) x serial

    I1  With none listed, mutants is the listing's time. With one or more, the list is made today as well.
    I2  The first run is a plain build and serial. A change that survives would still need one run with coverage,
        to tell whether a test ran it: that is not counted here.
    I3  workers4 in place of workers1, in both runs of fail-before.
    I4  The n runs of the small changes, and only they, times the ratio tool-workers measured, from the start of
        the first to the end of the last. One small change gains nothing. The ratio is of three small changes, which
        the tool tests three at a time with --workers 4, so for six it is an estimate.
    I5  Every build is the release build, and every run of the tests takes release / serial of its time. That was
        measured for serial alone, so it is an estimate for workers1 and for coverage.
    I6  Judged as a first pass. At best a test of the target notices, and every run is of the target alone. At
        worst none does, and all runs are made as today after the ones of the target. The target's time is serial's.
    I7  One build and one run fewer: what stays is one build with coverage, run once as fail-before runs it, so the
        plain build and the run for coverage go. With I1 and none listed there is no first run to share.
    """
    faster = t["release"] / t["serial"] if "I5" in ideas else 1
    plain, first_build = (t["releaseBuild"],) * 2 if "I5" in ideas else (t["plainBuild"], t["coverageBuild"])
    serial, first = t["serial"] * faster, t["coverage"] * faster
    workers = t["workers4" if "I3" in ideas else "workers1"] * faster
    if "I2" in ideas:
        first_build, first = plain, serial
    before_fail = before_mutants = 0
    if "I6" in ideas:
        target = t["target"] * faster
        if best:
            serial = first = workers = target
        else:
            before_fail, before_mutants = 2 * target, (1 + (2 + n if n else 0)) * target
    fail_before = 2 * (plain + workers) + before_fail
    if "I1" in ideas and n == 0:
        mutants = t["listing"]
    else:
        ratio = t["ratio"] if "I4" in ideas and n > 1 else 1
        mutants = first_build + first + (plain + 2 * serial + n * serial * ratio if n else 0) + before_mutants
        if "I7" in ideas:
            mutants -= plain + first
    return {"failBefore": round(fail_before, 1), "mutants": round(mutants, 1), "both": round(fail_before + mutants, 1)}


def judge(t, compared, model_holds):
    """Each idea's times with their share of today's, and rules 1 and 2. Rule 3 is not for a script to say."""
    ideas = {}
    for idea, what in IDEAS.items():
        row = ideas[idea] = {"idea": what}
        try:
            for case in ["best", "worst"] if idea == "I6" else ["best"]:
                times = {str(n): model(t, n, {idea}, case == "best") for n in (0, 1, 6)}
                row[case] = {n: {**new, "shareSaved": round(1 - new["both"] / model(t, int(n))["both"], 3)}
                             for n, new in times.items()}
            most, listed = max((v["shareSaved"], n) for n, v in row["best"].items())
            row["rule1"] = "pass" if most >= 0.25 else "fail"
            row["rule1Why"] = f"it takes {most:.1%} off at most, with {listed} listed" + (
                "; that is at best, and at worst it adds time" if idea == "I6" else "")
        except Unknown as error:
            row["rule1"], row["rule1Why"] = "unknown", str(error)
        if model_holds is not True:
            row["rule1"], row["rule1Why"] = "unknown", f"the model is not shown to be right: {model_holds}"
        ways, new_way = {"I2": (["serial"], "serial-coverage"), "I3": (["workers1", "workers4"], "workers1-workers4"),
                         "I5": (["serial"], "serial-release"), "I4": ([], "small-changes")}.get(idea, ([], None))
        unsteady = [way for way in ways if compared[way]["verdict"] != "same"]
        if idea == "I7":
            row["rule2"], row["rule2Why"] = "unknown", "no run with coverage as fail-before runs the tests is measured"
        elif new_way is None:
            row["rule2"], row["rule2Why"] = "does not apply", "it runs no test in another way"
        elif unsteady:
            row["rule2"], row["rule2Why"] = "unknown", f"two runs of {unsteady[0]}: {compared[unsteady[0]]['why']}"
        else:
            row["rule2"] = {"same": "pass", "differ": "fail", "unknown": "unknown"}[compared[new_way]["verdict"]]
            row["rule2Why"] = f"{new_way}: {compared[new_way]['why']}"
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
    """The same from the two report files of --xunit-output. XCTest's has a test that was skipped as one that
    passed, so such a test passed only if the console says so too, as fail-before takes it."""
    cases, on_console = read_console(console)
    said = {name: outcome for name, outcome, _ in cases}

    def outcome(case):
        kinds = {child.tag for child in case}
        return "failed" if kinds & {"failure", "error"} else "skipped" if "skipped" in kinds else "passed"
    xctest, testing = [], []
    for case in ET.parse(xml).iter("testcase"):
        name, by_file = f"-[{case.get('classname')} {case.get('name')}]", outcome(case)
        if by_file == "passed" and said.get(name) != "passed":
            by_file = "skipped" if said.get(name) == "skipped" else "passed by its file, and not said to have passed"
        xctest.append([name, by_file, float(case.get("time"))])
    other = xml.with_name(xml.stem + "-swift-testing.xml")
    if on_console or other.exists():
        testing = [[f"{case.get('classname')}/{case.get('name')}", outcome(case), float(case.get("time"))]
                   for case in ET.parse(other).iter("testcase")]
    if (len(xctest), len(testing)) != (len(cases), len(on_console)):
        raise Problem(f"the report files hold {len(xctest)} and {len(testing)} tests of XCTest and Swift Testing, "
                      f"and the console names {len(cases)} and {len(on_console)}")
    return xctest, testing


def compare(first, second):
    """Two runs' tests, by name. Tests of one name are taken together: all their outcomes have to be the same."""
    a, b = {}, {}
    for tests, names in ((first, a), (second, b)):
        for name, outcome, _ in tests:
            names[name] = sorted(names.get(name, []) + [outcome])
    both = a.keys() & b.keys()
    differ, one_only = sorted(n for n in both if a[n] != b[n]), sorted(a.keys() ^ b.keys())
    verdict = "differ" if differ else "same" if both and not one_only else "unknown"
    return {"verdict": verdict, "names": len(a.keys() | b.keys()), "compared": len(both),
            "same": len(both) - len(differ), "differ": len(differ), "onlyInFirst": len(a.keys() - b.keys()),
            "onlyInSecond": len(b.keys() - a.keys()), "namesThatDiffer": differ[:20], "namesInOneOnly": one_only[:20],
            "why": f"{len(both) - len(differ)} of {len(both)} names compared have the same outcomes, {len(differ)} "
                   f"differ, and {len(one_only)} of {len(a.keys() | b.keys())} are in one only"}


def tool_times(folder):
    """The mutation tool's own record of one run: its settings, its times and each small change's verdict."""
    files = list(folder.glob("*_muter_logs/*/results.jsonl"))
    if len(files) != 1:
        raise Problem(f"{len(files)} results files of the mutation tool where one was expected")
    lines = [json.loads(line) for line in files[0].read_text().splitlines()]
    head, changes = lines[0], [line for line in lines if line["kind"] == "mutant"]
    if head["kind"] != "header" or lines[-1].get("reason") != "finished" or not changes:
        raise Problem("the mutation tool's results file is not that of a run that finished")
    if all("rerun" in change for change in changes):
        raise Problem("the mutation tool ran every small change again, so when the first run began is not known")
    ends = [datetime.strptime(c["finishedAt"], "%Y-%m-%dT%H:%M:%S.%fZ").timestamp() for c in changes]
    phase = max(ends) - min(end - c["durationSeconds"] for end, c in zip(ends, changes))
    return {**{key: head.get(key) for key in ("workers", "stopsAtFirstFailure", "baselineSeconds", "testRunSeconds",
                                              "timeoutSeconds")},
            "testBundlesRunDirectly": head.get("testBundlesRunDirectly", False), "phaseSeconds": round(phase, 3),
            "smallChanges": [{"at": f"{c['path']}:{c['line']}:{c['column']} {c['mutationOperatorId']}",
                              "verdict": {"passed": "survived", "failed": "killed", "runtimeError": "killed"}.get(
                                  c["outcome"], c["outcome"]), "codeRan": c.get("activated"),
                              "seconds": c["durationSeconds"], "endedBy": c["endedBy"]} for c in changes]}


# ---- Running commands ----

def git(*arguments, cwd=None):
    done = subprocess.run(["git", "-c", "core.hooksPath=/dev/null", "-c", "commit.gpgsign=false", *map(str, arguments)],
                          cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True, text=True)
    if done.returncode:
        raise Problem(f"git {arguments[0]} ended with status {done.returncode}: {done.stderr.strip()[-300:]}")
    return done.stdout.strip()


def end_session(session, grace):
    """Ends every process of a session: telltale and the mutation tool give what they start groups of their own, so
    ending a group is not enough. With a grace, each is first asked to stop, and given that many seconds."""
    def members():
        table = subprocess.run(["ps", "-axo", "pid=,stat="], capture_output=True, text=True, check=True).stdout
        for pid in (int(row.split()[0]) for row in table.splitlines() if not row.split()[1].startswith("Z")):
            try:
                if os.getsid(pid) == session:
                    yield pid
            except (ProcessLookupError, PermissionError):
                continue
    asked, until = signal.SIGTERM if grace else signal.SIGKILL, time.monotonic() + grace
    while left := list(members()):
        if time.monotonic() > until + 60:
            raise Problem(f"{len(left)} processes that the command started could not be ended")
        for pid in left:
            try:
                os.kill(pid, asked)
            except ProcessLookupError:
                continue
        time.sleep(0.2)
        asked = signal.SIGKILL if time.monotonic() >= until else asked


def command(argv, cwd, out, errors, env, limit):
    """Runs a command to its end, or to the limit in seconds: its wall and processor seconds, its status, and whether
    the limit ended it. The processor's seconds are of the command and the processes it waited for."""
    with open(out, "wb") as o, open(errors, "wb") as e:
        begun = time.monotonic()
        child = subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=o, stderr=e,
                                 start_new_session=True)
    stopped = False
    try:
        while True:
            pid, status, used = os.wait4(child.pid, os.WNOHANG)
            wall = time.monotonic() - begun
            if pid:
                child.returncode = os.WEXITSTATUS(status) if os.WIFEXITED(status) else 128 + os.WTERMSIG(status)
                return round(wall, 2), round(used.ru_utime + used.ru_stime, 2), child.returncode, stopped
            if wall >= limit and not stopped:
                stopped = True
                end_session(child.pid, 10)
            time.sleep(0.05)
    finally:
        end_session(child.pid, 0)


class Profile:
    def __init__(self, out, subject, jobs=4, budget=240.0, limit=60.0, stages=STAGES, tool=None, telltale=None):
        self.out, self.subject, self.budget, self.limit = Path(out).resolve(), subject, budget, limit
        self.stages, self.jobs, self.begun, self.asked, self.changed = set(stages), jobs, time.monotonic(), [], {}
        if self.out == CHECKOUT or CHECKOUT in self.out.parents:
            raise Problem(f"{self.out} is inside the checkout, which this run must not write in")
        settings = {"subject": subject, "jobs": jobs, "tool": tool and str(Path(tool).resolve()),
                    "telltale": telltale and str(Path(telltale).resolve())}
        file = self.out / "settings.json"
        if file.exists():
            kept = json.loads(file.read_text())
            if {key: kept[key] for key in settings} != settings:
                raise Problem(f"{self.out} is of a run with other settings: give the same --jobs and --tool, or a new folder")
        elif self.out.exists() and any(self.out.iterdir()):
            raise Problem(f"{self.out} holds something, and not an earlier run of this")
        else:
            kept = {**settings, "started": time.time()}
            for folder in ("records", "tests", "logs", "work", "build"):
                (self.out / folder).mkdir(parents=True, exist_ok=True)
            file.write_text(json.dumps(kept))
        self.started, self.given = kept["started"], kept
        self.tool = Path(kept["tool"] or self.out / "build/mutation-tool/release/swift-mutator")
        self.telltale = Path(kept["telltale"] or self.out / "build/telltale/release/telltale")
        self.swift, self.configuration = shutil.which("swift"), self.out / "swift-mutator.yml"
        if not self.swift or not shutil.which("git"):
            raise Problem("no swift or no git was found on PATH")
        home, hosts = Path.home(), {socket.gethostname(), socket.gethostname().split(".")[0]}
        named = subprocess.run(["scutil", "--get", "ComputerName"], capture_output=True, text=True).stdout.strip()
        paths = [(re.escape(str(path)), shown) for path, shown in (
            (self.out, "<out>"), (kept["tool"], "<swift-mutator>"), (kept["telltale"], "<telltale>"),
            (CHECKOUT, "<checkout>"), (home.resolve(), "<home>"), (home, "<home>")) if path]
        # Whole words, and not what is shown in their place. The user's name as it is written: m1 is not an M1.
        names = [(rf"(?i:(?<![\w<]){re.escape(name)}(?!\w))", "<host>")
                 for name in sorted(hosts | {named}, key=len, reverse=True) if name]
        self.private = paths + names + [(rf"(?<![\w<]){re.escape(getpass.getuser())}(?!\w)", "<user>")]

    def scrub(self, text):
        for pattern, shown in self.private:
            text = re.sub(pattern, shown, text)
        return text

    def minutes(self):
        return (time.monotonic() - self.begun) / 60

    def say(self, text):
        print(f"[{self.minutes():6.1f} min] {text}", flush=True)

    def write(self, name, value, **style):
        """Writes a file under --out whole, or not at all."""
        file = self.out / name
        file.with_name(file.name + ".part").write_text(
            value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, **(style or {"indent": 1})) + "\n",
            "utf-8")
        os.replace(file.with_name(file.name + ".part"), file)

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
        """One command and its record. `before` gets its folder ready and is not timed; `after` reads what it left.
        A step of no stage is run for the stages that use it. What it `drops` is not needed once it has ended."""
        if not self.stages & {stage, *users}:
            return
        self.asked.append(name)
        if self.ended(name):
            return self.say(f"{name}: kept, since it ended in an earlier run")
        record = {"stage": stage, "name": name, "arguments": [self.scrub(str(a)) for a in argv],
                  "startOffset": round(time.time() - self.started, 1), "wallSeconds": None, "cpuSeconds": None,
                  "status": None, "outcome": "ended"}
        lacking = [need for need in needs if not self.ended(need)]
        why, stopped, logs = [], False, [self.out / "logs" / f"{name}.{kind}" for kind in ("out", "err")]
        if lacking:
            record["outcome"] = f"not started: {lacking[0]} did not end"
        elif self.minutes() >= self.budget:
            record["outcome"] = "not started: the budget of minutes is used up"
        else:
            self.say(f"{name}: started")
            try:
                if before:
                    before()
                environment = {k: v for k, v in os.environ.items() if not k.startswith("GIT_") and k != "SWIFTPM_BUILD_DIR"}
                record["wallSeconds"], record["cpuSeconds"], record["status"], stopped = command(
                    [str(a) for a in argv], cwd or self.out, *logs, {**environment, **(env or {})}, self.limit * 60)
                if record["status"]:
                    why.append(f"it ended with status {record['status']}")
                if after and not stopped:
                    record["found"] = after()
            except Exception as error:  # Whatever it is, it is this command's failure, and the run goes on.
                why.append(f"{type(error).__name__}: {error}")
            if stopped:
                record["outcome"], why = "stopped at its limit", [f"it was given {self.limit:g} minutes"]
            elif why:
                record["outcome"] = "failed"
        if why:
            record["why"] = self.scrub("; ".join(why))
            record["logTail"] = [self.scrub(line[:300]) for log in logs if log.exists()
                                 for line in log.read_text("utf-8", "replace").splitlines()[-12:]]
        self.write(f"records/{name}.json", record)
        self.say(f"{name}: {record['outcome']}" + (f" after {record['wallSeconds']} s" if record["wallSeconds"] else "")
                 + (f": {record['why'][:300]}" if why else ""))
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
                raise Problem(f"the lines of the probe {probe} are {text.count(old)} times in {path}, not once")
            first = text[:text.index(old)].count("\n") + 2
            self.changed[name] = {(path, first + i) for i in range(len(lines))}
            new = "\n".join(["", *(f"{line} // probe" for line in lines), ""])
            (folder / path).write_text(text.replace(old, new), "utf-8")
            git(*NOBODY, "commit", "--quiet", "--all", "--message", f"probe: {probe}", cwd=folder)

    def facts(self):
        def ask(*argv):
            try:
                done = subprocess.run(argv, capture_output=True, text=True, timeout=120)
            except (OSError, subprocess.TimeoutExpired) as error:
                return f"not known: {type(error).__name__}"
            return self.scrub(done.stdout.strip()) if done.returncode == 0 and done.stdout.strip() else "not known"
        asked = {"chip": "machdep.cpu.brand_string", "model": "hw.model", "cores": "hw.physicalcpu",
                 "memoryBytes": "hw.memsize", "performanceCores": "hw.perflevel0.physicalcpu",
                 "efficiencyCores": "hw.perflevel1.physicalcpu"}
        return {**{fact: ask("sysctl", "-n", name) for fact, name in asked.items()}, "macOS": ask("sw_vers", "-productVersion"),
                "swift": self.scrub((self.out / "logs/facts.out").read_text("utf-8", "replace").strip()),
                "xcode": ask("xcodebuild", "-version"), "checkoutCommit": git("rev-parse", "HEAD", cwd=CHECKOUT)}

    def tests(self, name, xml):
        console = (self.out / "logs" / f"{name}.out").read_text("utf-8", "replace")
        xctest, testing = read_files(xml, console) if xml else read_console(console)
        if not xctest + testing:
            raise Problem("the run names no test")
        by_target = {}
        for test, _, seconds in xctest + testing:
            known = xml or test.startswith("-[")
            target = re.match(r"(?:-\[)?(\w+)", test)[1] if known else "Swift Testing, its target not on the console"
            tests, sum_of = by_target.get(target, (0, 0.0))
            by_target[target] = (tests + 1, round(sum_of + seconds, 4))
        self.write(f"tests/{name}.json", {"byTarget": by_target, "tests": xctest + testing}, separators=(",", ":"))
        failed = [test for test, outcome, _ in xctest + testing if outcome == "failed"]
        return {"xctest": len(xctest), "swiftTesting": len(testing), "failed": len(failed), "failedNames": failed[:20],
                "skipped": sum(outcome == "skipped" for _, outcome, _ in xctest + testing)}

    def listed(self, name, probe):
        """The small changes the plan holds: as many as the probe is for, and each on a line the probe changed."""
        plan, found = self.place(name) / "muter-mappings.json", []
        if plan.exists():
            found = [(m["filePath"], m["position"]["line"], m["mutationOperatorId"])
                     for file in json.loads(plan.read_text())["mappings"] for m in file["mappings"]]
        elsewhere = [m for m in found if m[:2] not in self.changed[name]]
        if len(found) != LISTED[probe] or elsewhere:
            raise Problem(f"{len(found)} small changes are listed, {len(elsewhere)} of them on lines the probe did not "
                          f"change, where {LISTED[probe]} were expected")
        return {"listed": len(found), "smallChanges": [f"{path}:{line} {kind}" for path, line, kind in found]}

    def one(self):
        """What telltale says of the one small change, the calls it made of swift and git, and the mutation tool's times."""
        folder = self.out / "work" / "tool-one"
        report = json.loads((folder / "mutants.json").read_text("utf-8"))
        changes = [m for file in report["files"] for line in file["lines"] for m in line["mutants"]]
        if report["status"] != "judged" or len(changes) != 1 or len(report["attempts"]) != 1:
            raise Problem(f"telltale gives {report['status']} ({report.get('reason')}) with {len(changes)} small changes "
                          f"after {len(report['attempts'])} attempts, where one judged after one attempt was expected")
        calls, others = [], {}
        for line in (folder / "wrap.log").read_text("utf-8").splitlines():
            name, depth, start, end, status, _, arguments = line.split("\t")
            seconds = round(float(end) - float(start), 3)
            if name == "swift":
                calls.append({"depth": int(depth), "seconds": seconds, "status": int(status),
                              "arguments": self.scrub(arguments)[:200]})
            else:
                number, sum_of = others.get(name, (0, 0.0))
                others[name] = (number + 1, round(sum_of + seconds, 3))
        return {"verdict": changes[0]["verdict"], "swift": calls, "callsAndSecondsOfOthers": others,
                "mutationTool": tool_times(folder / "work" / "attempt-1")}

    def run(self):
        swift, args, jobs, out = self.swift, self.subject["args"], ["-j", str(self.jobs)], self.out
        asked = [*args, "--verbose", *jobs]  # What telltale puts after `swift test`: RunSetup, in Setup.swift.
        tool, telltale = self.tool, self.telltale
        needs_tool = {"listing", "tool-one", "tool-workers"}

        def source(name, url, commit, users):
            def at_commit():
                git("checkout", "--quiet", "--detach", commit, cwd=self.place(name))
                return {"commit": git("rev-parse", "HEAD", cwd=self.place(name))}
            self.step("setup", name, ["git", "clone", "--quiet", url, self.place(name)], users=users,
                      before=lambda: self.drop(name), after=at_commit)

        def binary(name, file, given, package, users, needs=()):
            self.step("setup", name, ["shasum", file] if given else [
                swift, "build", "-c", "release", *jobs, "--product", file.name, "--package-path", package,
                "--scratch-path", out / "build" / name], users=users, needs=needs,
                after=lambda: {"sha256": hashlib.sha256(file.read_bytes()).hexdigest(), "given": bool(given)})

        self.step("facts", "facts", [swift, "--version"], after=self.facts)
        binary("telltale", telltale, self.given["telltale"], CHECKOUT, {"tool-one"})
        if self.given["tool"]:
            binary("mutation-tool", tool, True, None, needs_tool)
        else:
            source("mutation-tool-source", MUTATOR["url"], MUTATOR["commit"], needs_tool)
            binary("mutation-tool", tool, False, self.place("mutation-tool-source"), needs_tool, ["mutation-tool-source"])
        source("package", self.subject["url"], self.subject["commit"], set(STAGES) - {"facts"})

        # `swift test -c release` turns testable imports on by itself, and `swift build` does not.
        flags = {"plain": [], "coverage": ["--enable-code-coverage"], "release": ["-c", "release"]}
        for form, own in flags.items():
            testable = ["-Xswiftc", "-enable-testing"] if form == "release" else []
            self.step("builds", f"build-{form}", [swift, "build", "--build-tests", *own, *testable, *asked],
                      needs=["package"], before=lambda form=form: self.fresh(form), cwd=self.place(form))

        def suite(name, form, stage="suite", more=(), drops=()):
            place = form if form in flags else "plain"
            xml = out / "logs" / f"{name}.xml" if form.startswith("workers") else None
            workers = ["--parallel", "--num-workers", form[-1], "--xunit-output", xml] if xml else []
            self.step(stage, name, [swift, "test", *workers, *asked, *flags.get(form, []), "--skip-build", *more],
                      needs=[f"build-{place}"], cwd=self.place(place), after=lambda: self.tests(name, xml), drops=drops,
                      before=lambda: [old.unlink() for old in (out / "logs").glob(f"{name}*.xml")])
        for name in ("serial-1", "workers1-1", "workers4-1", "workers4-2", "workers1-2", "serial-2"):
            suite(f"suite-{name}", name[:-2])
        suite("suite-coverage", "coverage", drops=["coverage"])
        suite("suite-release", "release", drops=["release"])
        suite("target-serial", "serial", "target", ["--filter", self.subject["target"]])

        # The mutation tool's configuration and commands are those of MutantsRun.swift. Its base is the package's
        # commit, and not the one telltale makes for it: for these probes the changed lines are the same.
        quoted = [json.dumps(argument) for argument in ["test", *asked]]
        self.configuration.write_text(f"executable: {json.dumps(swift)}\narguments:\n" + "".join(
            f"- {argument}\n" for argument in quoted))
        common = ["--skip-update-check", "-c", self.configuration]

        def listing(stage, name, probe, place, drops=()):
            self.step(stage, name, [tool, "mutate-without-running", "--since", self.subject["commit"], "--changed-lines",
                                    "--skip-coverage", *common], needs=["mutation-tool", "package"], drops=drops,
                      before=lambda: self.fresh(place, probe), cwd=self.place(place),
                      after=lambda: self.listed(place, probe))
        for probe in LISTED:
            listing("listing", f"listing-{probe}", probe, f"listing-{probe}", [f"listing-{probe}"])

        work = out / "work" / "tool-one"
        self.step("tool-one", "tool-one", [
            telltale, "mutants", "--base", self.subject["commit"], "--tool", tool, "--project", self.place("tool-one"),
            "--work", work / "work", "--out", work / "mutants.json", "--jobs", self.jobs, "--", *args],
            needs=["telltale", "mutation-tool", "package"], before=lambda: self.fresh("tool-one", "one"), after=self.one,
            env={"PATH": f"{WRAP}:{os.environ['PATH']}", "WRAP_REAL_SWIFT": swift, "WRAP_REAL_GIT": shutil.which("git"),
                 "WRAP_LOG": str(work / "wrap.log")}, drops=["tool-one"])

        for workers in ("1", "4"):
            place = f"tool-workers-{workers}"
            listing("tool-workers", f"{place}-list", "three", place)

            def clean(folder=self.place(place)):  # As telltale does, and what an earlier try left.
                for old in [folder.with_name(f"{folder.name}_plan.noindex") / ".build", *folder.parent.glob("*_muter_logs")]:
                    if old.exists():
                        shutil.rmtree(old)
            self.step("tool-workers", place, [tool, "run-without-mutating", self.place(place) / "muter-mappings.json",
                                              "--workers", workers, "--keep-all-logs", *common], needs=[f"{place}-list"],
                      before=clean, cwd=self.place(place), after=lambda: tool_times(self.place(place).parent), drops=[place])

    # ---- What is made of the records ----

    def measured(self):
        """The numbers of TIMES, each the median of its commands. One that is not known raises Unknown when it is used."""
        class Times(dict):
            def __missing__(times, key):
                raise Unknown(unknown[key])
        times, values, unknown = Times(), {}, {}
        for key, names in TIMES.items():
            records = {name: self.record(name) for name in names}
            values[key] = [r["wallSeconds"] if r["outcome"] == "ended" else None for r in records.values()]
            lacking = [f"{name}: {r['outcome']}" for name, r in records.items() if r["outcome"] != "ended"]
            if lacking:
                unknown[key] = lacking[0]
            else:
                times[key] = statistics.median(values[key])
        both = {w: self.record(f"tool-workers-{w}") for w in "14"}
        lacking = [f"tool-workers-{w}: {r['outcome']}" for w, r in both.items() if r["outcome"] != "ended"]
        small = {"verdict": "unknown", "why": lacking[0]} if lacking else None
        if lacking:
            unknown["ratio"] = lacking[0]
        else:
            one, four = both["1"]["found"], both["4"]["found"]
            times["ratio"] = round(four["phaseSeconds"] / one["phaseSeconds"], 4)
            small = compare(*([[c["at"], f"{c['verdict']}, code ran: {c['codeRan']}", 0] for c in found["smallChanges"]]
                              for found in (one, four)))
        return times, values, unknown, small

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
        stages = {stage: [r["outcome"] for r in records if r["stage"] == stage] for stage in STAGES}
        z6 = {"stages": len(STAGES), "stagesWithAnOutcome": sum(bool(o) for o in stages.values()),
              "stagesThatEnded": sum(bool(o) and set(o) == {"ended"} for o in stages.values())}
        try:
            z6["model"], z6["toolOne"] = model(t, 1)["mutants"], t["toolOne"]
            z6["apart"] = round(abs(z6["model"] - z6["toolOne"]) / z6["toolOne"], 3)
            holds = z6["apart"] <= 0.25 or f"it gives {z6['model']} s for what took {z6['toolOne']} s"
            now = {str(n): model(t, n) for n in (0, 1, 6)}
        except Unknown as error:
            holds, now = str(error), {}
        z6["modelHolds"] = holds
        ideas = judge(t, compared, holds)
        let_through = [i for i, row in ideas.items() if row["rule1"] == "pass" and row["rule2"] in ("pass", "does not apply")]
        together = {"ideas": let_through, "limitMinutes": 35}
        if now:
            together.update({f"minutes{case.capitalize()}": round(model(t, 6, let_through, case == "best")["both"] / 60, 1)
                             for case in ("best", "worst")})
        found = {r["name"]: r.get("found") for r in records if r["outcome"] == "ended"}
        result = {
            "schema": "telltale.profile/0", "subject": self.subject, "jobs": self.jobs, "facts": found.get("facts"),
            "tools": {name: found.get(name) for name in ("telltale", "mutation-tool", "mutation-tool-source", "package")},
            "outcomes": {r["name"]: r["outcome"] for r in records}, "z6": z6, "seconds": values,
            "medians": dict(t), "notKnown": unknown,
            "suites": {r["name"]: r["found"] for r in records if "swiftTesting" in (r.get("found") or {})},
            "comparisons": compared,
            "toolOne": found.get("tool-one"), "toolWorkers": {w: found.get(f"tool-workers-{w}") for w in "14"},
            "outsideThePhase": {w: round(self.record(f"tool-workers-{w}")["wallSeconds"] - f["phaseSeconds"], 1)
                                for w in "14" for f in [found.get(f"tool-workers-{w}")] if f},
            "byTarget": {n: json.loads((self.out / "tests" / f"{n}.json").read_text("utf-8"))["byTarget"]
                         for n in ("suite-workers1-1", "suite-workers4-1") if self.ended(n)},
            "model": now, "ideas": ideas, "togetherWithSixListed": together}
        self.write("result.json", result)
        self.write("summary.md", page(result))
        return self.keep()

    def keep(self):
        files = [self.out / "result.json", self.out / "summary.md", *sorted((self.out / "records").glob("*.json")),
                 *sorted((self.out / "tests").glob("*.json"))]
        private = [f"{file.relative_to(self.out)} holds what is shown as {shown}" for file in files
                   for text in [file.read_text("utf-8")]
                   for pattern, shown in self.private if re.search(pattern, text)]
        for old in (self.out / "keep", self.out / "keep.tar.gz"):
            if old.exists():
                shutil.rmtree(old) if old.is_dir() else old.unlink()
        if private:
            print("NOTHING IS HANDED BACK: a path or a name of this machine is in the files.", *private, sep="\n  ", flush=True)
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
    """summary.md, from what result.json holds and nothing else."""
    def table(head, rows):
        return ["", "| " + " | ".join(head) + " |", "|" + "---|" * len(head), *(
            "| " + " | ".join("unknown" if cell is None else str(cell) for cell in row) + " |" for row in rows)]

    def seconds(value):
        return "unknown" if value is None else f"{value:.1f} s"
    facts, z6, held = r["facts"] or {}, r["z6"], r["togetherWithSixListed"]
    lines = [f"# {r['subject']['name']} at {r['subject']['commit'][:8]}: where the time goes", "",
             f"{facts.get('chip')}, {facts.get('cores')} cores ({facts.get('performanceCores')} performance, "
             f"{facts.get('efficiencyCores')} efficiency), {facts.get('memoryBytes')} bytes of memory, macOS "
             f"{facts.get('macOS')}, {(facts.get('swift') or 'unknown').splitlines()[0]}, {r['jobs']} build jobs. Seconds are "
             "of this machine; the shares are what is compared."]
    not_ended = {name: outcome for name, outcome in r["outcomes"].items() if outcome != "ended"}
    lines += ["", f"Commands that ended: {len(r['outcomes']) - len(not_ended)} of {len(r['outcomes'])}.",
              *(f"- {name}: {outcome}" for name, outcome in not_ended.items()), "",
              f"Z6: {z6['stagesWithAnOutcome']} of {z6['stages']} stages have an outcome, and {z6['stagesThatEnded']} ended. "
              + (f"The model gives {z6['model']} s for one small change, and telltale took {z6['toolOne']} s: "
                 f"{z6['apart']:.1%} apart, where a quarter is allowed." if "apart" in z6 else
                 f"The model cannot be checked: {z6['modelHolds']}.")]
    lines += table(["Measured", "Seconds", "Median"], [
        [key, ", ".join("unknown" if v is None else str(v) for v in values), r["medians"].get(key)]
        for key, values in r["seconds"].items()])
    lines += table(["Run of the tests", "XCTest", "Swift Testing", "Failed", "Skipped"], [
        [name, s["xctest"], s["swiftTesting"], s["failed"], s["skipped"]] for name, s in r["suites"].items()])
    lines += table(["Compared by name", "Verdict", "Why"], [[k, c["verdict"], c["why"]] for k, c in r["comparisons"].items()])
    one, workers = r["toolOne"], {w: found for w, found in r["toolWorkers"].items() if found}
    if one:
        own = one["mutationTool"]
        lines += ["", f"In telltale's run on one small change ({one['verdict']}) the mutation tool gives "
                  f"{seconds(own['baselineSeconds'])} for its first run, {seconds(own['testRunSeconds'])} for the run it times "
                  f"and {seconds(own['phaseSeconds'])} for the small change (test bundles run directly: "
                  f"{own['testBundlesRunDirectly']}; stops at the first failed test: {own['stopsAtFirstFailure']})."]
    lines += ["", *(f"With --workers {w} it used {f['workers']} for {len(f['smallChanges'])} small changes: "
                    f"{seconds(f['phaseSeconds'])} from the first's start to the last's end, and "
                    f"{seconds(r['outsideThePhase'][w])} outside that, which I4 does not count." for w, f in workers.items())]
    for name, targets in r["byTarget"].items():
        most = sorted(targets.items(), key=lambda item: -item[1][1])[:5]
        lines += ["", f"The most seconds by test target in {name}, {len(most)} of {len(targets)}: " + ", ".join(
            f"{target} {seconds(sum_of)} ({tests} tests)" for target, (tests, sum_of) in most) + "."]
    lines += table(["Model, seconds", "None listed", "1 listed", "6 listed"], [
        [part] + [r["model"].get(n, {}).get(part) for n in "016"] for part in ("failBefore", "mutants", "both")])

    def shares(row, case):
        return " / ".join(f"{row[case][n]['both']} s, {row[case][n]['shareSaved']:.1%}" for n in "016")
    lines += table(["Idea", "Both checks with 0 / 1 / 6 listed, and the share taken off", "Rule 1", "Rule 2"], [
        [f"{i} {row['idea']}", "; at worst ".join(shares(row, case) for case in ("best", "worst") if case in row) or None,
         f"{row['rule1']}: {row['rule1Why']}", f"{row['rule2']}: {row['rule2Why']}"] for i, row in r["ideas"].items()])
    lines += ["", f"Let through by rules 1 and 2: {', '.join(held['ideas']) or 'none'} ({len(held['ideas'])} of {len(IDEAS)}). "
              + (f"With them, 6 listed take {held['minutesBest']} minutes at best and {held['minutesWorst']} at worst, against "
                 f"{held['limitMinutes']}. " if "minutesBest" in held else "") + "Rule 3 is not judged here."]
    return "\n".join(lines) + "\n"


# ---- The self-test ----

TINY = {
    "Package.swift": """// swift-tools-version:6.2
import PackageDescription
let package = Package(name: "Tiny", targets: [
  .target(name: "Pile", swiftSettings: [.strictMemorySafety()]),
  .testTarget(name: "PileTests", dependencies: ["Pile"]),
  .testTarget(name: "LeafTests", dependencies: ["Pile"]),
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
  @Test("Several", arguments: 0...2) func holds(value: Int) { #expect(Pile(value, ledger: Ledger()).value == value) }
}
"""}
TINY_PROBES = {"none": ["Sources/Pile/Pile.swift", "  @usableFromInline let ledger: Ledger"],
               "one": ["Sources/Pile/Pile.swift", "    unsafe _pointer.deinitialize(count: 1)"],
               "three": ["Sources/Pile/Pile.swift", "    ledger.close()", "    unsafe _pointer.deinitialize(count: 1)",
                         "    unsafe _pointer.deallocate()"]}


def self_test(tool, telltale):
    failed = []

    def check(what, got, wanted):
        print(f"{'ok      ' if got == wanted else 'NOT OK  '} {what}" + ("" if got == wanted else f": {got!r}, not {wanted!r}"))
        if got != wanted:
            failed.append(what)
    made_up = {"plainBuild": 30, "coverageBuild": 40, "releaseBuild": 60, "serial": 200, "workers1": 300, "workers4": 100,
               "coverage": 220, "release": 50, "target": 5, "listing": 2, "ratio": 0.4}
    for ideas, best, wanted in [  # Worked out by hand from the text of model().
            ("", True, [920, 1550, 2550]), ("I1", True, [662, 1550, 2550]), ("I2", True, [890, 1520, 2520]),
            ("I3", True, [520, 1150, 2150]), ("I4", True, [920, 1550, 1830]), ("I5", True, [385, 595, 845]),
            ("I6", True, [115, 160, 185]), ("I6", False, [935, 1580, 2605]), ("I7", True, [670, 1300, 2300]),
            ("I1 I7", True, [662, 1300, 2300]), ("I2 I7", True, [660, 1290, 2290])]:
        check(f"the model with {ideas or 'no idea'}{'' if best else ' at worst'}",
              [model(made_up, n, ideas.split(), best)["both"] for n in (0, 1, 6)], wanted)
    same, unsteady = {"verdict": "same", "why": "made up"}, {"verdict": "differ", "why": "made up"}
    ways = dict.fromkeys(["serial", "workers1", "workers4", "serial-coverage", "serial-release", "workers1-workers4",
                          "small-changes"], same)
    verdicts = [judge(made_up, {**ways, **change}, holds) for change, holds in (
        ({"serial-release": unsteady}, True), ({"serial": unsteady}, "made up"))]
    check("rule 1 where the model holds", [row["rule1"] for row in verdicts[0].values()],
          ["pass", "fail", "pass", "pass", "pass", "pass", "pass"])
    check("rule 1 where it does not", {row["rule1"] for row in verdicts[1].values()}, {"unknown"})
    check("rule 2", [[row["rule2"] for row in v.values()] for v in verdicts], [
        ["does not apply", "pass", "pass", "pass", "fail", "does not apply", "unknown"],
        ["does not apply", "unknown", "pass", "pass", "unknown", "does not apply", "unknown"]])
    a, b = [["x", "passed", 1], ["x", "failed", 1], ["y", "passed", 1]], [["x", "failed", 2], ["x", "passed", 2]]
    check("tests compared by name", [compare(a, a)["verdict"], compare(a, b)["verdict"], compare(a, b)["onlyInFirst"],
                                     compare(b, [["x", "passed", 1]])["verdict"], compare([], [])["verdict"]],
          ["same", "unknown", 1, "differ", "unknown"])
    try:
        refused = str(read_console("Test run with 2 tests in 1 suite passed after 1 seconds."))
    except Problem as error:
        refused = str(error)
    check("a console whose totals count other tests is refused", refused,
          "the console names 0 and 0 tests of XCTest and Swift Testing, and its totals count 0 and 2")

    with tempfile.TemporaryDirectory(prefix="profile-self-test-") as folder:
        scratch = Path(folder).resolve()
        log, short = [scratch / "o", scratch / "e"], "(set -m; sleep 77.7 & wait) & sleep 77.7"
        wall, _, _, stopped = command(["/bin/bash", "-c", short], folder, *log, None, 1)
        left = subprocess.run(["pgrep", "-f", "sleep 77.7"], capture_output=True, text=True).stdout.split()
        check("a command over its limit is ended with all it started", (stopped, wall < 5, left), (True, True, []))
        check("a command's status", command(["/bin/bash", "-c", "exit 3"], folder, *log, None, 9)[2:], (3, False))

        package = scratch / "source" / "Tiny"
        for path, text in TINY.items():
            (package / path).parent.mkdir(parents=True, exist_ok=True)
            (package / path).write_text(text)
        git("init", "--quiet", package)
        git("add", "--all", cwd=package)
        git(*NOBODY, "commit", "--quiet", "--message", "tiny", cwd=package)
        tiny = {"url": str(package), "name": "Tiny", "commit": git("rev-parse", "HEAD", cwd=package), "args": [],
                "target": "LeafTests", "probes": TINY_PROBES}
        stages = STAGES if tool else STAGES[:4]

        def go(out, **more):
            run = Profile(scratch / out, tiny, stages=stages, tool=tool, telltale=telltale, **more)
            run.run()
            handed_back = run.summary()
            return run, handed_back, json.loads((scratch / out / "result.json").read_text())
        run, _, result = go("no budget", budget=0)
        check("with no budget nothing is started", {o.split(":")[0] for o in result["outcomes"].values()}, {"not started"})
        check("and rule 1 is unknown", {row["rule1"] for row in result["ideas"].values()}, {"unknown"})

        run, handed_back, result = go("out")
        check("every command ended", {n: o for n, o in result["outcomes"].items() if o != "ended"}, {})
        check("stages that ended", result["z6"]["stagesThatEnded"], len(stages))
        read = {n: (s["xctest"], s["swiftTesting"], s["skipped"]) for n, s in result["suites"].items()}
        check("tests read of the target: XCTest's, Swift Testing's and skipped", read.pop("target-serial"), (0, 2, 0))
        check("and in each of the other 8 runs", (len(read), set(read.values())), (8, {(3, 2, 1)}))
        check("the runs' tests are the same", {c["why"] for k, c in result["comparisons"].items() if k != "small-changes"},
              {"5 of 5 names compared have the same outcomes, 0 differ, and 0 of 5 are in one only"})
        check("by target", {t: v[0] for t, v in result["byTarget"]["suite-workers1-1"].items()},
              {"PileTests": 3, "LeafTests": 2})
        if tool:
            check("listed", [run.record(f"listing-{p}")["found"]["listed"] for p in LISTED], [0, 1, 3])
            check("telltale's one small change", result["toolOne"]["verdict"], "survived")
            calls = [c["arguments"].split()[0] for c in result["toolOne"]["swift"] if c["depth"] == 0]
            check("its runs of swift test were seen", calls.count("test") >= 2, True)
            check("three small changes, by workers", [(f["workers"], sorted(c["verdict"] for c in f["smallChanges"]))
                                                      for f in result["toolWorkers"].values()],
                  [(w, ["killed", "survived", "survived"]) for w in (1, 3)])
            check("rule 2 of I4", result["ideas"]["I4"]["rule2"], "pass")
            print("         (Z6 on so small a package says nothing: " + json.dumps(result["z6"]) + ")")
        check("handed back", (handed_back, sorted(p.name for p in (scratch / "out/keep").iterdir())),
              (True, ["records", "result.json", "summary.md", "tests"]))
        with tarfile.open(scratch / "out/keep.tar.gz") as archive:
            check("the archive names no user", {(m.uname, m.uid) for m in archive.getmembers()}, {("", 0)})

        run.say, without = lambda _: None, {}
        for file in sorted((scratch / "out/records").iterdir()):
            kept = file.read_text()
            file.write_text(json.dumps({**json.loads(kept), "outcome": "failed", "found": None}))
            without[file.stem] = run.summary()
            file.write_text(kept)
        check("whichever command did not end, there is a summary", set(without.values()), {True})
        before = {p.name: p.stat().st_mtime_ns for p in (scratch / "out/records").iterdir()}
        (scratch / "out/records/target-serial.json").unlink()
        go("out")
        after = {p.name: p.stat().st_mtime_ns for p in (scratch / "out/records").iterdir()}
        check("a second run does only what has no record that ended", [n for n in after if after[n] != before[n]],
              ["target-serial.json"])
        (scratch / "out/tests/target-serial.json").write_text(json.dumps(str(Path.home() / "x")))
        check("a path of this machine is found and nothing is handed back",
              (run.summary(), (scratch / "out/keep").exists()), (False, False))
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
    run.add_argument("--budget-minutes", type=float, default=240)
    run.add_argument("--limit-minutes", type=float, default=60)
    run.add_argument("--stages", default=",".join(STAGES))
    for one in (run, test):
        one.add_argument("--tool")
    test.add_argument("--telltale")
    given = parser.parse_args()
    for number in (signal.SIGTERM, signal.SIGHUP):  # So that what is running is ended too, unless nohup is in use.
        if signal.getsignal(number) != signal.SIG_IGN:
            signal.signal(number, lambda number, _: sys.exit(128 + number))
    try:
        for file in filter(None, [getattr(given, "tool", None), getattr(given, "telltale", None)]):
            if not os.access(file, os.X_OK) or os.path.isdir(file):
                raise Problem(f"{file} is not a file that can be run")
        if given.command == "self-test":
            return self_test(given.tool, given.telltale)
        if given.command == "summary":
            file = Path(given.out).resolve() / "settings.json"
            if not file.exists():
                raise Problem(f"{given.out} is not of an earlier run")
            kept = json.loads(file.read_text())
            profile = Profile(given.out, kept["subject"], kept["jobs"], tool=kept["tool"], telltale=kept["telltale"])
            return 0 if profile.summary() else 1
        stages = given.stages.split(",")
        if set(stages) - set(STAGES) or given.jobs < 1:
            raise Problem(f"--stages takes some of {','.join(STAGES)}, and --jobs a number of 1 or more")

        def status():
            return git("--no-optional-locks", "status", "--porcelain", cwd=CHECKOUT)
        if status():
            raise Problem(f"the checkout has changes that are not committed:\n{status()}")
        profile = Profile(given.out, SUBJECT, given.jobs, given.budget_minutes, given.limit_minutes, stages, given.tool)
    except Problem as error:
        print(error, file=sys.stderr)
        return 2
    if shutil.which("caffeinate") and "PROFILE_AWAKE" not in os.environ:  # The machine is not to sleep.
        os.environ["PROFILE_AWAKE"] = "1"
        os.execvp("caffeinate", ["caffeinate", "-i", sys.executable, *sys.argv])
    profile.run()
    handed_back, changed = profile.summary(), status()
    if changed:
        print(f"THE CHECKOUT WAS CHANGED, which this run must not do:\n{changed}", flush=True)
    not_ended = [name for name in profile.asked if not profile.ended(name)]
    profile.say(f"{len(profile.asked) - len(not_ended)} of {len(profile.asked)} commands ended")
    return 0 if handed_back and not changed and not not_ended else 1


if __name__ == "__main__":
    sys.exit(main())
