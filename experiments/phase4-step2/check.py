#!/usr/bin/env python3
"""The checks of step 2 of Phase 4 that run on this machine: B2, B3, B4, B5 and B7 of ACCEPTANCE.md.

    swift build -j 4
    python3 experiments/phase4-step2/check.py --tool <swift-mutator>            # B2, B3, B4 and B5
    python3 experiments/phase4-step2/check.py --tool <swift-mutator> b4         # one of b2b3, b4, b5
    python3 experiments/phase4-step2/check.py --tool <swift-mutator> b7         # the two faults of B7

It prints one line for each expectation, with its count and its denominator, and ends with 0 only if
each it ran passes: one that fails or is unknown ends it with 1. It writes its records under
experiments/phase4-step2/runs/ (b2-b3.json, b4.json, b5.json, b7.json), with no path of this machine in
them, and its work under .work/phase4-step2/ of the checkout it is in. It needs a Swift toolchain, git,
this checkout's build of telltale (.build/debug/telltale, or --telltale <file>) and, for the cases of B4
that name mutants and for B7, the SwiftMutator binary of experiments/phase1-step2/REPORT.md, given with
--tool. Without it those cases are unknown. It makes its packages with the helpers of regression/run.py,
in a folder of its own.

B2 and B3. Five cases of fail-before of the set, one of each of its four results and one that undoes
nothing, each run twice: without --times and with it. B2: each case has the result named for it, and
undoes nothing if it is the one that is to; between them the five have each of the four results and
one undoes nothing; the two runs' fail-before.json are the same bytes, their exit statuses are the same,
and what they print is the same once the run's own paths of its out file and work folder are set aside.
B3: the times have the parts named for the case (B2_CASES), by name and how many of each, from what
fail-before goes through for it, with seconds of 0 or more, and what is left over last and once (the
set's times_wrong); the parts and what is left over sum to the whole to within a hundredth of a second;
the whole is within one second of the time the command took, measured here; what is left over is under
a tenth of the whole; and no path of this machine is in the times or in fail-before.json. No other check
is made of the seconds.

B4. action/checks.sh of this checkout, with a wrapper in telltale's place that notes each call and runs
the real one, on the made package p3-source. The cases are those ACCEPTANCE.md lists: fail-before
alone with a path of the mutation tool at which nothing is, mutants alone, no checks key, both named
(in either order), and four configurations that name the checks wrongly. "As checks.sh of before this
step gives" is the script of b584f07, the commit of main this step starts from (`git show
b584f07:action/checks.sh`, and not main's, which holds this step once it is merged), run with the same
telltale on the same package; fail-before-times.json, which that script does not write, is left out of
the files compared byte for byte. Where fail-before runs, fail-before-times.json must be there and parse
as a times file. One more case, beyond the list, is counted apart: mutants named and the path of the
mutation tool empty.

B5. The expected files of the set's four receipts of fail-before alone, read as they are recorded.

B7. For each patch under faults/, in a worktree of its own of this commit under .work/phase4-step2/b7/:
`git apply`, `swift build -j 4`, then what could notice that fault there. Fault (a), checks.sh runs
telltale mutants though only fail-before is named, is caught only if this script's B4 there finds, in
its case of fail-before alone or of mutants alone, the check that was not named started. Fault (b),
--times changes fail-before.json, is caught only if a fail-before.json made with --times differs from
the one made without: in the set's case fail-before/printed-noticed-with-times, or in this script's B2
there. Any other difference is not a fault caught. The worktree is removed after, and `git worktree
prune` is run.
"""
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
RUNS = HERE / "runs"
WORK = ROOT / ".work" / "phase4-step2"
CHECKS_SH = ROOT / "action" / "checks.sh"
DEFAULT_TELLTALE = ROOT / ".build" / "debug" / "telltale"
FAULTS = HERE / "faults"

spec = importlib.util.spec_from_file_location("regression_run", ROOT / "regression" / "run.py")
regression = importlib.util.module_from_spec(spec)
spec.loader.exec_module(regression)
# The packages are made in this step's own folder, and not in the set's.
regression.WORK = WORK / "regression-helpers"

TIMES_NAMES = {"git", "clone", "describe", "build", "tests", "list", "other", "leftOver"}
# The commit of main this step starts from. "checks.sh of before this step" is that commit's, and not main's:
# once the step is merged, main holds this step's script.
BEFORE = "b584f07"
TIMES = "fail-before-times.json"
MACHINE_PATH = re.compile(r"/(Users|Volumes|private|var/folders|home|opt)/|/tmp/")


class Paths:
    """Sets the paths of this machine aside in what is kept."""

    def __init__(self, tool):
        self.pairs = [(os.path.realpath(sys.executable), "python3"), (sys.executable, "python3")]
        if tool:
            self.pairs.append((str(tool), "<the SwiftMutator binary>"))
        self.pairs += [(str(WORK), "<work>"), (str(ROOT), "<checkout>"), (str(Path.home()), "<home>"),
                       (os.path.realpath(tempfile.gettempdir()), "<temporary folder>"), (tempfile.gettempdir(), "<temporary folder>")]

    def __call__(self, text):
        for path, name in self.pairs:
            text = text.replace(path, name)
        return text


def keep(name, record, paths):
    """Writes a record under runs/, with no path of this machine in it."""
    text = paths(json.dumps(record, indent=1, ensure_ascii=False)) + "\n"
    found = MACHINE_PATH.search(text)
    if found:
        raise SystemExit(f"{name} would hold a path of this machine ({found.group(0)}...); nothing was written")
    RUNS.mkdir(exist_ok=True)
    (RUNS / name).write_text(text, encoding="utf-8")


def fresh(folder):
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    return folder


def package(name):
    """The made package of the set's case of that name, made anew, and its base commit."""
    project = regression.make_package(name)
    base = subprocess.run(["git", "rev-parse", "HEAD^"], cwd=project, capture_output=True, text=True, check=True).stdout.strip()
    return project, base


# ---------------------------------------------------------------------------
# B2 and B3
# ---------------------------------------------------------------------------

# Each case: the result it is to have, whether it is to undo nothing, and the parts its times are to have, by
# name and number. Commands of one kind that run one after the other are one part, so the parts follow from
# what fail-before does for the case (FailBefore.swift): the setup's git commands; the clone of the commit
# with the change; the package's description and git's look at the change, for what to undo; and, unless
# that is nothing, the build and the tests with the change, the description and git's look again, the
# listing of the tests if the change touches a test target, the copy without the change (a clone, git's
# commit of it, a checkout, git's look that it is clean) and its build and tests. A run of the tests is a
# build, and a part of the tests too only if it said that the build was complete. Then what is left over.
B2_CASES = [
    ("fail-before/printed-noticed", "testsNotice", False,
     {"git": 5, "clone": 3, "describe": 2, "build": 2, "tests": 2, "list": 1, "leftOver": 1}),
    ("fail-before/printed-quiet", "noTestNotices", False,
     {"git": 5, "clone": 3, "describe": 2, "build": 2, "tests": 2, "leftOver": 1}),
    # Without the change the build fails: no part of the tests for it.
    ("fail-before/added-file", "doesNotBuildWithoutIt", False,
     {"git": 5, "clone": 3, "describe": 2, "build": 2, "tests": 1, "list": 1, "leftOver": 1}),
    # With the change a test fails, and the check ends there.
    ("fail-before/failing-with", "notDeterminable", False, {"git": 2, "clone": 1, "describe": 1, "build": 1, "tests": 1, "leftOver": 1}),
    # Nothing to undo: nothing is built.
    ("fail-before/p3-text-only", "notDeterminable", True, {"git": 2, "clone": 1, "describe": 1, "leftOver": 1}),
]
RESULTS = {"testsNotice", "noTestNotices", "doesNotBuildWithoutIt", "notDeterminable"}
NOTHING_TO_UNDO = "so there is nothing to undo"


def undoes_nothing(report):
    """Whether a fail-before.json is of a change with nothing to undo: it says so, and puts back and removes nothing."""
    return report.get("filesPutBack") == [] and report.get("filesRemoved") == [] \
        and str(report.get("reason") or "").endswith(NOTHING_TO_UNDO)


def fail_before(telltale, project, base, arguments, folder, times):
    out, work = folder / "fail-before.json", folder / "work"
    command = [str(telltale), "fail-before", "--base", base, "--project", str(project), "--work", str(work), "--out", str(out)]
    if times:
        command += ["--times", str(folder / "times.json")]
    if arguments:
        command += ["--", *arguments]
    began = time.monotonic()
    done = subprocess.run(command, cwd=folder, capture_output=True, timeout=3600)
    seconds = time.monotonic() - began
    printed = [stream.decode("utf-8", "replace").replace(str(out), "<out>").replace(str(work.resolve()), "<work>")
               .replace(str(work), "<work>") for stream in (done.stdout, done.stderr)]
    return {"status": done.returncode, "seconds": seconds, "printed": printed,
            "json": out.read_bytes() if out.is_file() else None}


def b2_b3(telltale, paths):
    cases, b2_met, b3_met, results, nothing_undone = [], 0, 0, set(), 0
    for full, result, nothing, parts in B2_CASES:
        case = regression.BY_NAME[full]
        name = case.name
        project, base = package(case.package)
        folder = fresh(WORK / "b2-b3" / name)
        without = fail_before(telltale, project, base, case.arguments, fresh(folder / "without"), times=False)
        with_ = fail_before(telltale, project, base, case.arguments, fresh(folder / "with"), times=True)
        times_file = folder / "with" / "times.json"
        try:
            report = json.loads(without["json"]) if without["json"] else {}
        except ValueError:
            report = {}
        got, undid_nothing = report.get("result"), bool(report) and undoes_nothing(report)
        results.add(got)
        nothing_undone += undid_nothing
        record = {"case": full, "expected result": result, "result": got, "expected to undo nothing": nothing,
                  "undoes nothing": undid_nothing,
                  "exit status without --times": without["status"], "exit status with --times": with_["status"]}
        b2 = {"the result is the one named for the case": got == result,
              "it undoes nothing if, and only if, it is the case that is to": undid_nothing == nothing,
              "fail-before.json the same bytes": without["json"] is not None and without["json"] == with_["json"],
              "the same exit status": without["status"] == with_["status"],
              "the same printed, but for the run's own paths": without["printed"] == with_["printed"]}
        record["B2"] = b2
        b3 = {}
        try:
            times_text = times_file.read_text(encoding="utf-8")
            times = json.loads(times_text)
            wrong = regression.times_wrong(times, parts)
            parts_got, whole = times["parts"], times["whole"]
            total = sum(part["seconds"] for part in parts_got)
            left = [part["seconds"] for part in parts_got if part["name"] == "leftOver"]
            b3 = {"of the schema telltale.failBeforeTimes/0, with the parts named for the case, each as often as named, "
                  "and seconds of 0 or more": wrong is None,
                  "the parts and what is left over sum to the whole, to a hundredth": abs(total - whole) <= 0.01,
                  "the whole within one second of the command's time measured here": abs(whole - with_["seconds"]) <= 1,
                  "what is left over under a tenth of the whole": bool(left) and left[0] < 0.1 * whole,
                  "no path of this machine in the times or fail-before.json": not MACHINE_PATH.search(times_text)
                  and not MACHINE_PATH.search((with_["json"] or b"").decode("utf-8", "replace"))
                  and str(ROOT) not in times_text}
            record["parts named for the case"] = parts
            if wrong:
                record["what is wrong with the parts"] = wrong
            record["times"] = times
            record["sum of the parts"] = round(total, 3)
            record["seconds of the command, measured here"] = round(with_["seconds"], 3)
            record["seconds of the run without --times, measured here"] = round(without["seconds"], 3)
        except (OSError, ValueError, KeyError, TypeError) as error:
            b3 = {"the times file can be read": False}
            record["why the times cannot be read"] = str(error)
        record["B3"] = b3
        b2_met += all(b2.values())
        b3_met += bool(b3) and all(b3.values())
        cases.append(record)
        print(f"  {full}: B2 {'met' if all(b2.values()) else 'NOT met'}, B3 {'met' if b3 and all(b3.values()) else 'NOT met'}",
              flush=True)
    # Between them, the cases have each of the four results, and one undoes nothing.
    spread = {"each of the four results is among the cases' results": RESULTS <= results,
              "one of the cases undoes nothing": nothing_undone >= 1}
    keep("b2-b3.json", {"what": "B2 and B3 of experiments/phase4-step2/ACCEPTANCE.md", "cases": cases,
                        "B2, of the cases together": spread}, paths)
    n = len(B2_CASES)
    b2_state = "pass" if b2_met == n and all(spread.values()) else "FAIL"
    return [("B2", b2_state, f"{b2_met} of {n} cases have the result named for them and give the same fail-before.json, exit status and "
                             f"printed lines with --times and without; between them they have {len(RESULTS & results)} of the 4 results, "
                             f"and {nothing_undone} of them undo nothing"),
            ("B3", "pass" if b3_met == n else "FAIL", f"{b3_met} of {n} runs with --times have the parts named for them, times that sum "
                                f"to the whole, are within a second of the command's time, leave under a tenth over, and hold no path")]


# ---------------------------------------------------------------------------
# B4
# ---------------------------------------------------------------------------

WRAPPER = """#!/bin/sh
# Notes which command of telltale was started, and starts it.
printf '%s\\n' "$1" >> "$TELLTALE_CALLS"
exec "$REAL_TELLTALE" "$@"
"""

INVALID = {  # name: (the value of checks, a piece of what checks.sh must say)
    "an empty list": ([], "checks is an empty list"),
    "a name that is not a check": (["fail-before", "coverage"], 'checks names "coverage", which is not a check'),
    "a check named twice": (["fail-before", "fail-before"], "checks names fail-before twice"),
    "a value that is no list": ("fail-before", "checks is not a list"),
}


def section(markdown, number):
    """The text under the receipt's second-level heading of that number, from 1, stripped."""
    sections = re.split(r"^## .*$", markdown, flags=re.M)
    return sections[number].strip() if len(sections) > number else None


def files_of(out):
    """The files a run of checks.sh left in its out folder, but its logs, by their path in it."""
    return {str(path.relative_to(out)): path.read_bytes() for path in sorted(out.rglob("*"))
            if path.is_file() and path.relative_to(out).parts[0] != "logs"}


def is_times(data):
    """Whether the bytes are there and parse as a times file of the schema, with its parts and its whole."""
    try:
        times = json.loads(data)
    except (TypeError, ValueError):
        return False
    return isinstance(times, dict) and times.get("schema") == "telltale.failBeforeTimes/0" and isinstance(times.get("parts"), list) \
        and bool(times["parts"]) and isinstance(times.get("whole"), (int, float))


def checks_sh(script, telltale, mutator, project, base, configuration, folder):
    """Runs a checks.sh through the wrapper. Returns what it did."""
    fresh(folder)
    wrapper = folder / "telltale"
    wrapper.write_text(WRAPPER)
    wrapper.chmod(0o755)
    calls = folder / "calls.txt"
    calls.write_text("")
    config = folder / "telltale.json"
    if configuration is not None:
        config.write_text(json.dumps(configuration) + "\n")
    out, work = folder / "out", folder / "work"
    environment = {**os.environ, "TELLTALE_CALLS": str(calls), "REAL_TELLTALE": str(telltale)}
    done = subprocess.run(["bash", str(script), str(wrapper), str(mutator), str(project), base, str(config), str(out), str(work)],
                          capture_output=True, text=True, env=environment, timeout=7200)
    return {"status": done.returncode, "stdout": done.stdout, "stderr": done.stderr,
            "calls": [line for line in calls.read_text().splitlines() if line], "files": files_of(out) if out.is_dir() else {},
            "out": out}


def receipt_of(telltale, folder, **inputs):
    """The receipt `telltale receipt` makes of the outputs given, by itself."""
    made = fresh(folder)
    command = [str(telltale), "receipt"]
    for option, path in inputs.items():
        command += [f"--{option.replace('_', '-')}", str(path)]
    subprocess.run(command + ["--out-dir", str(made / "receipt")], capture_output=True, check=True)
    return {f"receipt/{path.name}": path.read_bytes() for path in sorted((made / "receipt").iterdir())}


def b4(telltale, tool, paths, script=CHECKS_SH):
    project, base = package("p3-source")
    root = fresh(WORK / "b4")
    nothing = root / "nothing-is-here"
    old_script = root / f"checks-of-{BEFORE}.sh"
    old_script.write_text(subprocess.run(["git", "show", f"{BEFORE}:action/checks.sh"], cwd=ROOT, capture_output=True, text=True,
                                         check=True).stdout)
    tool_hash = hashlib.sha256(tool.read_bytes()).hexdigest() if tool and tool.is_file() else None
    set_aside = lambda files: {name: regression.set_aside(data, tool_hash) for name, data in files.items()}
    cases = []

    def case(name, checks, unknown=None, beyond=False):
        record = {"case": name, "beyond ACCEPTANCE.md's list": beyond}
        if unknown:
            record.update({"result": "unknown", "why": unknown})
        else:
            record["checks made"] = {what: bool(met) for what, met in checks.items()}
            record["result"] = "met" if all(checks.values()) else "NOT met"
        cases.append(record)
        print(f"  {name}: {record['result']}" + (f" ({unknown})" if unknown else ""), flush=True)
        return record

    def said(run):
        return {"exit status": run["status"], "telltale started as": run["calls"], "stdout": run["stdout"].splitlines(),
                "stderr": run["stderr"].splitlines(), "files": sorted(run["files"])}

    # fail-before alone, with a path of the mutation tool at which nothing is.
    run = checks_sh(script, telltale, nothing, project, base, {"testArguments": [], "checks": ["fail-before"]}, root / "fail-before-alone")
    md = run["files"].get("receipt/receipt.md", b"").decode()
    alone = receipt_of(telltale, root / "fail-before-alone-receipt", fail_before=run["out"] / "fail-before.json") \
        if "fail-before.json" in run["files"] else {}
    record = case('"checks": ["fail-before"], and nothing at the path of the mutation tool', {
        "ends with 0": run["status"] == 0,
        "fail-before.json and the receipt are there": {"fail-before.json", "receipt/receipt.json", "receipt/receipt.md",
                                                        "receipt/receipt.sarif"} <= set(run["files"]),
        "mutants.json is not there": "mutants.json" not in run["files"],
        "no telltale mutants was started": "mutants" not in run["calls"],
        "the second section of receipt.md is \"Not run.\" and nothing else": section(md, 2) == "Not run.",
        "the receipt is what telltale receipt --fail-before makes of that fail-before.json": bool(alone) and all(
            run["files"].get(name) == data for name, data in alone.items()),
        f"{TIMES} is there and is a times file": is_times(run["files"].get(TIMES)),
    })
    record["what it did"] = said(run)

    # mutants alone.
    if tool is None or not tool.is_file():
        case('"checks": ["mutants"]', {}, unknown="no path of the mutation tool was given (--tool)")
    else:
        run = checks_sh(script, telltale, tool, project, base, {"testArguments": [], "checks": ["mutants"]}, root / "mutants-alone")
        md = run["files"].get("receipt/receipt.md", b"").decode()
        alone = receipt_of(telltale, root / "mutants-alone-receipt", mutants=run["out"] / "mutants.json") \
            if "mutants.json" in run["files"] else {}
        record = case('"checks": ["mutants"]', {
            "ends with 0": run["status"] == 0,
            "mutants.json and the receipt are there": {"mutants.json", "receipt/receipt.json", "receipt/receipt.md",
                                                        "receipt/receipt.sarif"} <= set(run["files"]),
            "fail-before.json and its times are not there": not {"fail-before.json", TIMES} & set(run["files"]),
            "no telltale fail-before was started": "fail-before" not in run["calls"],
            "the first section of receipt.md is \"Not run.\" and nothing else": section(md, 1) == "Not run.",
            "the receipt is what telltale receipt --mutants makes of that mutants.json": bool(alone) and all(
                run["files"].get(name) == data for name, data in alone.items()),
        })
        record["what it did"] = said(run)

    # Both, by default and by name, against the script of before this step.
    both = {"no checks key": {"testArguments": []}, '"checks": ["mutants", "fail-before"]': {"testArguments": [], "checks": [
        "mutants", "fail-before"]}, '"checks": ["fail-before", "mutants"]': {"testArguments": [], "checks": ["fail-before", "mutants"]}}
    if tool is None or not tool.is_file():
        for name in both:
            case(name, {}, unknown="no path of the mutation tool was given (--tool)")
    else:
        old = checks_sh(old_script, telltale, tool, project, base, {"testArguments": []}, root / f"both-of-{BEFORE}")
        # The times file is left out of the files compared byte for byte, by name: its seconds are of the run, and
        # the script of before this step writes none.
        old_files = {name: data for name, data in set_aside(old["files"]).items() if name != TIMES}
        for index, (name, configuration) in enumerate(both.items()):
            run = checks_sh(script, telltale, tool, project, base, configuration, root / f"both-{index}")
            files = set_aside(run["files"])
            record = case(name, {
                "ends with 0, as the script of before does": run["status"] == 0 == old["status"],
                f"the files are those of the script of before, and {TIMES}": set(files) == set(old_files) | {TIMES},
                "each of those of the script of before is the same bytes, but for the hash of the mutation tool's binary":
                    bool(old_files) and all(files.get(file) == data for file, data in old_files.items()),
                f"{TIMES} is there and is a times file": is_times(run["files"].get(TIMES)),
                "what it prints is what the script of before prints": run["stdout"] == old["stdout"],
                "telltale was started as by the script of before": run["calls"] == old["calls"],
            })
            record["what it did"] = said(run)
            record["what the script of before did"] = said(old)

    # The checks named wrongly.
    for name, (checks, words) in INVALID.items():
        run = checks_sh(script, telltale, tool or nothing, project, base, {"testArguments": [], "checks": checks},
                        root / f"invalid-{len(cases)}")
        record = case(f'"checks": {json.dumps(checks)}, {name}', {
            "ends with 1": run["status"] == 1,
            "no check was started, nor telltale at all": run["calls"] == [],
            "it says which": words in run["stdout"],
            "it wrote no output": run["files"] == {},
        })
        record["what it did"] = said(run)

    # Beyond the list: mutants named and no path of the mutation tool.
    run = checks_sh(script, telltale, "", project, base, {"testArguments": [], "checks": ["mutants"]}, root / "no-tool-path")
    record = case('"checks": ["mutants"], and the path of the mutation tool empty', {
        "ends with 1": run["status"] == 1, "no check was started, nor telltale at all": run["calls"] == [],
        "it says which": "no path of the mutation tool was given" in run["stdout"], "it wrote no output": run["files"] == {},
    }, beyond=True)
    record["what it did"] = said(run)

    keep("b4.json", {"what": "B4 of experiments/phase4-step2/ACCEPTANCE.md, on the made package p3-source of regression/run.py",
                     "script": f"action/checks.sh of this checkout; the script of before this step is git show {BEFORE}:action/checks.sh",
                     "telltale": "this checkout's build, through a wrapper that notes each call, for both scripts",
                     "cases": cases}, paths)
    listed = [record for record in cases if not record["beyond ACCEPTANCE.md's list"]]
    beyond = [record for record in cases if record["beyond ACCEPTANCE.md's list"]]
    met = sum(record["result"] == "met" for record in listed)
    unknown = sum(record["result"] == "unknown" for record in listed)
    state = "pass" if met == len(listed) else ("unknown" if met + unknown == len(listed) else "FAIL")
    lines = [("B4", state, f"{met} of {len(listed)} cases of ACCEPTANCE.md's list met, {unknown} unknown")]
    beyond_met = sum(record["result"] == "met" for record in beyond)
    lines.append(("B4, beyond the list", "pass" if beyond_met == len(beyond) else "FAIL", f"{beyond_met} of {len(beyond)} cases met"))
    return lines


# ---------------------------------------------------------------------------
# B5
# ---------------------------------------------------------------------------

COUNTS = re.compile(r"small change|\d+ (of \d+ )?(lines?|changes?)\b|\|\s*(Lines|Changes)\s*\|", re.I)


def b5(paths):
    cases, met = [], 0
    for result in regression.FAIL_BEFORE_ALONE:
        folder = regression.EXPECTED / "receipt" / f"fail-before-alone-{result}"
        record = {"case": f"receipt/fail-before-alone-{result}"}
        try:
            md = (folder / "receipt.md").read_text(encoding="utf-8")
            sarif = json.loads((folder / "receipt.sarif").read_text(encoding="utf-8"))
            annotations = (folder / "annotations").read_bytes()
            receipt = json.loads((folder / "receipt.json").read_text(encoding="utf-8"))
            wanted = {"tests-notice": "testsNotice", "no-test-notices": "noTestNotices", "does-not-build": "doesNotBuildWithoutIt",
                      "not-determinable": "notDeterminable"}[result]
            heading = "## With a small change on each changed line"
            # Since step 4 of Phase 4 a receipt says of a check that was not run, first of all, that it was not. That
            # names a small change and counts none, as the heading does.
            lead = "**Whether a test would notice a small change to a changed line was not looked at:** that check was not run."
            checks = {
                "the second section is \"Not run.\" and nothing else": section(md, 2) == "Not run.",
                "no count of small changes or of lines in receipt.md": heading in md and not COUNTS.search(
                    md.replace(heading, "").replace(lead, "")),
                "receipt.sarif has no result": all(not run.get("results") for run in sarif.get("runs", [])),
                "telltale annotations prints nothing": annotations == b"",
                "telltale receipt ended with 0": (folder / "exit-status").read_text() == "0\n",
                f"receipt.json is of fail-before's result {wanted}, and has nothing of the other check":
                    (receipt.get("withoutTheChange") or {}).get("result") == wanted and receipt.get("withEachLineChanged") is None,
            }
        except (OSError, ValueError, KeyError) as error:
            checks = {"its expected files can be read": False}
            record["why not"] = str(error)
        record["checks made"] = checks
        record["result"] = "met" if all(checks.values()) else "NOT met"
        met += all(checks.values())
        cases.append(record)
        print(f"  {record['case']}: {record['result']}", flush=True)
    keep("b5.json", {"what": "B5 of experiments/phase4-step2/ACCEPTANCE.md, read from the expected files of the set", "cases": cases},
         paths)
    n = len(regression.FAIL_BEFORE_ALONE)
    return [("B5", "pass" if met == n else "FAIL", f"{met} of {n} receipts of fail-before alone have \"Not run.\" for the other check, no count of it, "
                             f"no result in the SARIF and no annotation")]


# ---------------------------------------------------------------------------
# B7
# ---------------------------------------------------------------------------

# Which fault each patch is, by its name, as faults/README.md says.
FAULT_KINDS = {"01-mutants-run-when-not-named": "a", "02-times-change-fail-before-json": "b"}
# For fault (a): the cases of B4 that name one check, and what of theirs says that the other was started.
UNNAMED_STARTED = {'"checks": ["fail-before"], and nothing at the path of the mutation tool': ["no telltale mutants was started"],
                   '"checks": ["mutants"]': ["no telltale fail-before was started"]}


def b7(tool, paths):
    patches = sorted(FAULTS.glob("*.patch"))
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    if subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True).stdout.strip():
        return [("B7", "unknown", "the checkout has uncommitted files, and the worktrees are of its commit")]
    if tool is None or not tool.is_file():
        return [("B7", "unknown", "no path of the mutation tool was given (--tool), which this script's B4 needs")]
    faults, caught = [], 0
    for patch in patches:
        tree = WORK / "b7" / patch.stem
        record = {"patch": f"faults/{patch.name}", "commit": commit, "steps": []}
        subprocess.run(["git", "worktree", "remove", "--force", str(tree)], cwd=ROOT, capture_output=True)
        shutil.rmtree(tree, ignore_errors=True)
        tree.parent.mkdir(parents=True, exist_ok=True)

        def step(command, cwd, timeout=7200):
            began = time.monotonic()
            done = subprocess.run(command, cwd=cwd, capture_output=True, text=True, timeout=timeout)
            lines = (done.stdout + done.stderr).splitlines()
            record["steps"].append({"command": paths(" ".join(map(str, command)).replace(str(tree), "<worktree>")),
                                    "exit status": done.returncode, "seconds": round(time.monotonic() - began, 1),
                                    "last lines": [paths(line.replace(str(tree), "<worktree>")) for line in lines[-30:]]})
            return done

        try:
            step(["git", "worktree", "add", "--detach", str(tree), commit], ROOT)
            applied = step(["git", "apply", str(patch)], tree)
            built = step(["swift", "build", "-j", "4"], tree) if applied.returncode == 0 else None
            if built is None or built.returncode != 0:
                record["result"] = "unknown: the patch did not go in, or the tool did not build with it"
            else:
                record["sha256 of telltale with the fault"] = hashlib.sha256((tree / ".build" / "debug" / "telltale").read_bytes()).hexdigest()
                differed = []
                kind = FAULT_KINDS.get(patch.stem)
                record["fault"] = kind or "not one of the two faults this script knows"
                if kind == "a":
                    # Caught only if, with fail-before alone or mutants alone named, the check not named was started.
                    checked = step([sys.executable, "experiments/phase4-step2/check.py", "--tool", str(tool), "b4"], tree)
                    b4_file = tree / "experiments" / "phase4-step2" / "runs" / "b4.json"
                    b4_record = json.loads(b4_file.read_text()) if b4_file.is_file() else {"cases": []}
                    record["B4 there"] = {"exit status": checked.returncode,
                                          "cases": {case["case"]: case["result"] for case in b4_record["cases"]}}
                    for case in b4_record["cases"]:
                        for what in UNNAMED_STARTED.get(case["case"], ()):
                            if case.get("checks made", {}).get(what) is False:
                                differed.append(f"B4: {case['case']}: not met: {what}")
                elif kind == "b":
                    # Caught only if a fail-before.json made with --times differs from the one made without.
                    ran = step([sys.executable, "regression/run.py", "run", "fail-before/printed-noticed-with-times"], tree)
                    record["the set's case there"] = ran.stdout.splitlines()[:1]
                    differed += [paths(line) for line in ran.stdout.splitlines()
                                 if line.startswith("differs") and "fail-before.json differs" in line]
                    checked = step([sys.executable, "experiments/phase4-step2/check.py", "b2b3"], tree)
                    b2_file = tree / "experiments" / "phase4-step2" / "runs" / "b2-b3.json"
                    b2_record = json.loads(b2_file.read_text()) if b2_file.is_file() else {"cases": []}
                    record["B2 there"] = {"exit status": checked.returncode, "fail-before.json the same bytes with --times and without": {
                        case["case"]: case["B2"]["fail-before.json the same bytes"] for case in b2_record["cases"]}}
                    differed += [f"B2: {case['case']}: fail-before.json is not the same bytes with --times and without"
                                 for case in b2_record["cases"] if case["B2"]["fail-before.json the same bytes"] is False]
                record["what differed"] = differed
                record["result"] = "caught" if differed else ("not caught" if kind else "unknown: no rule for this patch")
                caught += bool(differed)
        finally:
            subprocess.run(["git", "worktree", "remove", "--force", str(tree)], cwd=ROOT, capture_output=True)
            shutil.rmtree(tree, ignore_errors=True)
            subprocess.run(["git", "worktree", "prune"], cwd=ROOT, capture_output=True)
        record["worktree removed"] = not tree.exists()
        faults.append(record)
        print(f"  {patch.name}: {record['result']}", flush=True)
    keep("b7.json", {"what": "B7 of experiments/phase4-step2/ACCEPTANCE.md: two faults, each in a worktree of its own",
                     "rule": "fault (a) is caught only if B4's case of fail-before alone, or of mutants alone, started the check "
                             "that was not named; fault (b) only if a fail-before.json made with --times differs from the one made "
                             "without it, in the set's case fail-before/printed-noticed-with-times or in B2",
                     "<the SwiftMutator binary>": "the build of experiments/phase1-step2/REPORT.md, outside the worktree",
                     "faults": faults}, paths)
    unknown = sum(record["result"].startswith("unknown") for record in faults)
    state = "pass" if caught == len(patches) == 2 else ("unknown" if unknown and caught + unknown == len(patches) else "FAIL")
    return [("B7", state, f"{caught} of {len(patches)} faults caught as its rule says, {unknown} unknown")]


def main(argv):
    telltale, tool, names = DEFAULT_TELLTALE, None, []
    rest = list(argv)
    while rest:
        word = rest.pop(0)
        if word in ("--tool", "--telltale") and rest:
            path = Path(rest.pop(0)).expanduser().absolute()
            tool, telltale = (path, telltale) if word == "--tool" else (tool, path)
        elif word in ("b2b3", "b4", "b5", "b7"):
            names.append(word)
        else:
            sys.exit(__doc__)
    names = names or ["b2b3", "b4", "b5"]
    paths = Paths(tool)
    if not (telltale.is_file() and os.access(telltale, os.X_OK)) and set(names) - {"b5", "b7"}:
        sys.exit(f"There is no telltale binary at {telltale}. Build it with swift build -j 4.")
    lines = []
    for name in names:
        print(f"{name}:", flush=True)
        lines += {"b2b3": lambda: b2_b3(telltale, paths), "b4": lambda: b4(telltale, tool, paths, CHECKS_SH),
                  "b5": lambda: b5(paths), "b7": lambda: b7(tool, paths)}[name]()
    print()
    for name, state, words in lines:
        print(f"{name} {state}: {words}")
    return 0 if all(state == "pass" for _, state, _ in lines) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
