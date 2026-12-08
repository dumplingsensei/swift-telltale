#!/usr/bin/env python3
"""Phase 1, step 2: helpers for the SwiftMutator trial. See PROTOCOL.md.

The tool is driven by hand from the shell; this script does the two things
that have to be the same every time.

    trial.py baseline --commit C --targets T [T ...] [--no-traits]
        Build the unmutated commit from no build folder, run the tests of the
        targets and record which cases ran. This is the roster that every
        hand check at that commit is held to.

    trial.py hand --commit C --targets T [T ...] --file F --line L --column K
                  --before TEXT --after TEXT [--label NAME]
        Apply one mutation by hand, build from no build folder, run the same
        tests and record the verdict in hand-checks.jsonl.

    trial.py tool --name N --pr PR [--warm] [-- FLAGS ...]
        Run SwiftMutator on a PR's changed lines in the trial clone and keep
        what the report needs beside its output: what the project's build
        folder held before, and whether the tool's copy reused it.

    trial.py results FILE
        Print a SwiftMutator results file as one line per mutant, with the
        class PROTOCOL.md's M4 asks for.

    trial.py collect
        Reduce the results files of the runs listed in RUNS to runs.json. The
        tool's own files name this machine and hold absolute paths, so they
        are not committed as they are.

Hand checks use a clone of their own, .work/trial/hand-collections, so they
never touch the project the tool is working on. Throwaway code. Stdlib only.
"""

import argparse
import hashlib
import json
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "experiments" / "phase1"))
import rebuild as rb  # noqa: E402

TRIAL = ROOT / ".work" / "trial"
REPO = TRIAL / "hand-collections"
SOURCE = ROOT / ".work" / "repos" / "swift-collections"
LOGS = TRIAL / "hand-logs"
CHECKS = HERE / "hand-checks.jsonl"
BASELINES = HERE / "hand-baselines.json"
RUNS_OUT = HERE / "runs.json"
TOOL = ROOT / ".work" / "tools" / "SwiftMutator" / ".build" / "out" / "Products" / "Release" / "swift-mutator"
PRS = {888: ("187c38b16", "172e2d0ef", "ContainersTests"), 885: ("aaba16c8c", "02363b16b", "BitCollectionsTests")}
# The first six runs were started by hand from the shell. Later ones go through `tool`, which records
# its own state, and are picked up from .work/trial/run-*.state.json.
# run -> (PR, the tool's log folder, what the project folder held, flags besides the common ones)
RUNS = {
    "A": (888, "Dec 9, 2026 at 3:18 AM", "no build folder", ["--skip-coverage"]),
    "B": (888, "Dec 9, 2026 at 3:19 AM", "a build folder built from the unmutated commit", ["--skip-coverage"]),
    "C": (888, "Dec 9, 2026 at 3:20 AM", "the same build folder",
          ["--skip-coverage", "--keep-all-logs", "--no-stop-at-first-failure"]),
    "D": (888, "Dec 9, 2026 at 3:21 AM", "no build folder", ["--keep-all-logs"]),
    "E": (885, "Dec 9, 2026 at 3:23 AM", "no build folder", ["--skip-coverage", "--keep-all-logs"]),
    "F": (885, "Dec 9, 2026 at 3:28 AM", "no build folder", ["--keep-all-logs"]),
}
COMMON = ["run", "--since", "<base>", "--changed-lines", "--skip-update-check", "--workers", "1", "-c", "<config>"]


def git(*args):
    return subprocess.run(["git", *args], cwd=REPO, check=True, capture_output=True, text=True).stdout


def checkout(commit):
    if not REPO.is_dir():
        subprocess.run(["git", "clone", "-q", str(SOURCE), str(REPO)], check=True)
    git("checkout", "-q", "-f", "--detach", commit)
    git("clean", "-q", "-fd", "-e", ".build")
    head = git("rev-parse", "HEAD").strip()
    if not head.startswith(commit) or git("status", "--porcelain").strip():
        sys.exit(f"{REPO} is not a clean checkout of {commit}")
    return head


def build_and_test(name, targets, traits):
    """From no build folder. The same commands step 1 used, in this clone."""
    LOGS.mkdir(parents=True, exist_ok=True)
    rb.remove(REPO / ".build")
    flags = rb.TRAITS if traits else []
    code, secs, timed_out = rb.phase0.logged(
        ["swift", "build", "--build-tests", "-j", rb.JOBS, *flags], REPO, LOGS / f"{name}.build.log", rb.BUILD_TIMEOUT)
    rec = {"build_ok": code == 0 and not timed_out, "build_s": secs}
    if rec["build_ok"]:
        xml = LOGS / f"{name}.xml"
        for path in rb.phase0.xunit_paths(xml):
            path.unlink(missing_ok=True)
        cmd = ["swift", "test", "--skip-build", "--parallel", "--num-workers", rb.JOBS, *flags,
               "--filter", "^(" + "|".join(targets) + r")\.", "--xunit-output", str(xml)]
        code, secs, timed_out = rb.phase0.logged(cmd, REPO, LOGS / f"{name}.test.log", rb.TEST_TIMEOUT)
        rec.update({"test_s": secs, "test_rc": code, "test_timed_out": timed_out, **rb.summarise(xml)})
    return rec


def key(commit, targets, traits):
    return f"{commit[:10]} {'+'.join(sorted(targets))} {'traits' if traits else 'no-traits'}"


def baseline(args):
    traits = not args.no_traits
    head = checkout(args.commit)
    rec = build_and_test(f"baseline-{key(head, args.targets, traits).replace(' ', '_')}", args.targets, traits)
    rec["complete"] = bool(rec["build_ok"] and rec["results_parsed"] and not rec["test_timed_out"]
                           and rec["test_rc"] == 0 and rec["tests_run"] and not rec["failed"] and not rec["skipped"]
                           and sorted(rec["roster"]) == sorted(args.targets)) if rec["build_ok"] else False
    # Complete means every case ran and passed. A skipped case would let a hand check hide behind it.
    known = json.loads(BASELINES.read_text()) if BASELINES.exists() else {}
    known[key(head, args.targets, traits)] = {"commit": head, "targets": sorted(args.targets), "traits": traits, **rec}
    BASELINES.write_text(json.dumps(known, indent=1) + "\n")
    print(json.dumps({k: v for k, v in rec.items() if k != "roster"}))


def hand(args):
    head = checkout(args.commit)
    known = json.loads(BASELINES.read_text()) if BASELINES.exists() else {}
    base = known.get(key(head, args.targets, True))
    if not base or not base["complete"]:
        sys.exit("no complete baseline for this commit and these targets; run `baseline` first")
    path = (REPO / args.file).resolve()
    if args.file not in git("ls-files", "--", args.file).split("\n") or REPO.resolve() not in path.parents:
        sys.exit(f"{args.file} is not a tracked file of the clone")
    lines = path.read_text().split("\n")
    line = lines[args.line - 1]
    at = len(line.encode()[:args.column - 1].decode())  # the tool's columns count UTF-8 bytes
    if args.before == args.after:
        sys.exit("the edit changes nothing")
    if line[at:at + len(args.before)] != args.before:
        sys.exit(f"{args.file}:{args.line}:{args.column} holds {line[at:at + len(args.before) + 8]!r}, not {args.before!r}")
    lines[args.line - 1] = line[:at] + args.after + line[at + len(args.before):]
    label = args.label or f"{Path(args.file).stem}-{args.line}-{args.column}"
    try:
        path.write_text("\n".join(lines))
        changed = git("diff", "--stat").strip().splitlines()[-1].strip()
        rec = build_and_test(f"hand-{head[:10]}-{label}", args.targets, True)
    finally:
        checkout(args.commit)
    why = rb.incomplete(rec, base["roster"])
    if not rec["build_ok"]:
        verdict = "does not build"
    elif why:
        verdict = f"unknown: {why}"
    elif rec.get("test_rc") is None:
        verdict = "unknown: no exit status"
    elif rec["skipped"]:
        verdict = "unknown: a test was skipped"  # the roster holds ids, not outcomes, and the baseline skips none
    else:
        verdict = "caught" if rec["failed"] else "not caught"
    out = {"commit": head, "targets": sorted(args.targets), "tool_mutant": args.tool_id, "file": args.file,
           "line": args.line, "column": args.column, "before": args.before, "after": args.after, "diff": changed,
           "verdict": verdict, "roster_matches_baseline": rec.get("roster") == base["roster"], **rec}
    with CHECKS.open("a") as fh:
        fh.write(json.dumps(out) + "\n")
    print(json.dumps({k: out[k] for k in ("tool_mutant", "line", "before", "after", "verdict", "tests_run", "skipped",
                                           "failed", "test_rc", "build_s", "test_s") if k in out}))


def classify(m):
    """One class per results line, from the line alone. The words are the tool's labels, not findings.

    A line whose fields do not fit together is said to be unknown, not fitted into a class.
    """
    outcome, activated, ended = m.get("outcome"), m.get("activated"), m.get("endedBy")
    if outcome == "buildError":
        # One bucket in the file: the tool writes `endedBy: couldNotRun` both for a mutant it took out of
        # the build because it does not compile and for one whose test command could not start.
        return "not tested, build error" + (", taken out with others" if m.get("leftOutWithOthers") is True else "")
    if outcome == "timeout":
        return "timed out, its code ran" if activated is True else "timed out, its code not shown running"
    if outcome in ("failed", "runtimeError"):
        label = "a failed test" if outcome == "failed" else "a crash"
        if activated is True:
            return f"killed, labelled {label}, its code ran"
        return f"labelled {label}, its code not shown running"  # not a kill: nothing ties the failure to the mutant
    if outcome == "passed":
        if ended != "exited" or m.get("exitStatus") != 0:
            return "labelled passed, but the run did not exit with status 0"
        if activated is True:
            return "survived, its code ran"
        return "its code did not run" if activated is False else "passed, activation not recorded"
    return f"unknown outcome ({outcome})"


def results(args):
    for line in Path(args.file).read_text().splitlines():
        m = json.loads(line)
        if m["kind"] == "mutant":
            print(f"{m['path']}:{m['line']}:{m['column']} {m['mutationOperatorId']} "
                  f"[{m['snapshot']['description']}] -> {classify(m)} "
                  f"({m.get('durationSeconds')} s, ended {m.get('endedBy')}, failed tests {m.get('failedTestCount')})")
        elif m["kind"] in ("header", "end", "stopped", "control"):
            keep = ("kind", "baselineSeconds", "mutantsDiscovered", "mutantsToTest", "reason", "detail", "recorded",
                    "testDurationSeconds", "outcome", "durationSeconds")
            print(json.dumps({k: m[k] for k in keep if k in m}))


def plain(path):
    return re.sub(r"\x1b\[[0-9;]*m", "", Path(path).read_text(errors="replace"))


def executed(log, target):
    """How many tests the log says the target's bundle executed, or None if it does not say."""
    found = re.findall(rf"Test Suite '{re.escape(target)}\.xctest' (?:passed|failed) at .*\n\s*Executed (\d+) tests?", log)
    return int(found[-1]) if found else None


def folder_state(build):
    """What a build folder holds: how many files, how many object files, and a digest of each object file."""
    if not build.is_dir():
        return {"exists": False}
    files = [f for f in build.rglob("*") if f.is_file()]
    objects = {str(f.relative_to(build)): hashlib.sha256(f.read_bytes()).hexdigest() for f in files if f.suffix == ".o"}
    return {"exists": True, "files": len(files), "object_files": len(objects), "objects": objects}


def tool(args):
    """One run of SwiftMutator on a PR's changed lines, with the state before and after."""
    base, head, target = PRS[args.pr]
    project = TRIAL / "swift-collections"
    run_git = lambda *a: subprocess.run(["git", *a], cwd=project, check=True, capture_output=True, text=True).stdout
    run_git("checkout", "-q", "-f", "--detach", head)
    run_git("clean", "-q", "-fdx")  # also removes the build folder
    config = TRIAL / "conf" / f"{args.pr}.yml"
    state = {"name": args.name, "pr": args.pr, "flags": args.flags}
    if args.warm:
        code, secs, _ = rb.phase0.logged(["swift", "build", "--build-tests", "-j", rb.JOBS, *rb.TRAITS], project,
                                         TRIAL / f"run-{args.pr}-{args.name}.prebuild.log", rb.BUILD_TIMEOUT)
        if code:
            sys.exit("the unmutated build failed")
        state["prebuild_s"] = secs
    before = folder_state(project / ".build")
    if before["exists"] != bool(args.warm):
        sys.exit("the project's build folder is not in the state this run was asked to start from")
    cmd = [str(TOOL), "run", "--since", base, "--changed-lines", "--skip-update-check", "--workers", "1",
           "-c", str(config), *args.flags]
    started = time.time()
    code, secs, timed_out = rb.phase0.logged(cmd, project, TRIAL / f"run-{args.pr}-{args.name}.out", 3600)
    after = folder_state(TRIAL / "swift-collections_mutated.noindex" / ".build")
    reused = sum(1 for path, sha in after.get("objects", {}).items() if before.get("objects", {}).get(path) == sha)
    found = re.search(r"^Results file: (.+)/results\.jsonl$", plain(TRIAL / f"run-{args.pr}-{args.name}.out"), re.M)
    state.update({"exit_status": code, "timed_out": timed_out, "wall_s": secs, "started": started,
                  "log_folder": Path(found.group(1)).name if found else None,
                  "project_build_folder_before": {k: v for k, v in before.items() if k != "objects"},
                  "copy_build_folder_after": {k: v for k, v in after.items() if k != "objects"},
                  "object_files_in_copy_identical_to_the_project's": reused})
    (TRIAL / f"run-{args.name}.state.json").write_text(json.dumps(state, indent=1))
    print(json.dumps(state))


def identity(path, line, column, operator, snapshot):
    return (path, line, column, operator, snapshot["before"], snapshot["after"])


def collect(_args):
    found = {}
    runs = dict(RUNS)
    for state_file in sorted(TRIAL.glob("run-*.state.json")):
        state = json.loads(state_file.read_text())
        runs[state["name"]] = (state["pr"], state["log_folder"], state, state["flags"])
    for name, (pr, folder, state, flags) in runs.items():
        base, head, target = PRS[pr]
        logs = TRIAL / "swift-collections_muter_logs" / folder
        lines = [json.loads(line) for line in (logs / "results.jsonl").read_text().splitlines()]
        header, end = lines[0], lines[-1]
        mutants = sorted((m for m in lines if m["kind"] == "mutant"),
                         key=lambda m: (m["path"], m["line"], m["column"], m["mutationOperatorId"]))
        kinds = [line["kind"] for line in lines]
        if (kinds[0] != "header" or kinds[-1] != "end" or kinds.count("header") != 1 or kinds.count("end") != 1
                or set(kinds) - {"header", "mutant", "end"} or end.get("reason") != "finished"
                or end.get("recorded") != len(mutants) or any("rerun" in m or "reusedFrom" in m for m in mutants)
                or any(m.get("log") and not (logs / m["log"]).exists() for m in mutants)):
            sys.exit(f"run {name}: the results file is not one whole, finished session of first runs with its logs")
        plan = [m for f in json.loads((TRIAL / f"plan-{pr}.json").read_text())["mappings"] for m in f["mappings"]]
        planned = sorted(identity(m["filePath"], m["position"]["line"], m["position"]["column"],
                                  m["mutationOperatorId"], m["snapshot"]) for m in plan)
        got = sorted(identity(m["path"], m["line"], m["column"], m["mutationOperatorId"], m["snapshot"]) for m in mutants)
        baseline_log = plain(logs / "baseline run.log")
        rec = {
            "pr": pr, "since": base, "head": head, "test_filter": f"^({target})\\.",
            "flags": COMMON + flags,
            "baseline_s": round(header["baselineSeconds"], 1), "test_run_s": round(header["testRunSeconds"], 1),
            "baseline_build_s": float(re.search(r"Build complete! \(([\d.]+) ?s", baseline_log).group(1)),
            "baseline_tests_started": len(set(re.findall(r"Test Case '(.+?)' started", baseline_log))),
            "baseline_tests_executed": executed(baseline_log, target),
            "timeout_s": round(header["timeoutSeconds"], 1), "stops_at_first_failure": header["stopsAtFirstFailure"],
            "coverage": not header["skipCoverage"], "ended": end["reason"],
            "mutants_left_out_by_coverage": [
                {k: m.get(k) for k in ("path", "line", "column", "mutationOperatorId")}
                for m in header.get("mutantsNotCovered", [])],
            "planned_with_skip_coverage": len(planned),
            # By place, operator and the text before and after, not by the tool's id.
            "every_planned_mutant_has_one_result": planned == got and len(set(got)) == len(got),
        }
        if isinstance(state, dict):
            rec.update({"wall_s": state["wall_s"], "exit_status": state["exit_status"],
                        "project_build_folder_before": state["project_build_folder_before"],
                        "copy_build_folder_after": state["copy_build_folder_after"],
                        "object_files_in_copy_identical_to_the_project's":
                            state["object_files_in_copy_identical_to_the_project's"]})
        else:
            minutes, seconds = re.search(r"cpu (?:(\d+):)?([\d.]+) total", (TRIAL / f"run-{pr}-{name}.out").read_text()).groups()
            rec.update({"wall_s": round(int(minutes or 0) * 60 + float(seconds), 1),
                        "project_build_folder_before": f"{state} (as set up by hand; no inventory was kept)"})
        rec["mutants"] = []
        for m in mutants:
            log = plain(logs / m["log"]) if m.get("log") else None
            rec["mutants"].append({
                "path": m["path"], "line": m["line"], "column": m["column"], "id": m["switchID"],
                "operator": m["mutationOperatorId"], "before": m["snapshot"]["before"], "after": m["snapshot"]["after"],
                "change": m["snapshot"]["description"], "outcome": m["outcome"], "activated": m.get("activated"),
                "ended_by": m["endedBy"], "exit_status": m.get("exitStatus"),
                "left_out_with_others": m.get("leftOutWithOthers"),
                "failed_test_count": m.get("failedTestCount"),
                "killed_by": [k["name"] for k in m.get("killedBy", [])],
                "duration_s": round(m["durationSeconds"], 1), "class": classify(m),
                # What the mutant's own log shows, where the run kept it.
                "log_shows": None if log is None else {
                    "a_failed_assertion": bool(re.search(r"error: -\[.+\] : ", log)),
                    "a_process_ended_by_a_signal": "exited with unexpected signal" in log,
                    # None when the bundle's run did not reach its summary, as when its process died.
                    "tests_executed": executed(log, target)}})
        found[name] = rec
        print(name, pr, rec["wall_s"], len(mutants), rec["every_planned_mutant_has_one_result"])
    RUNS_OUT.write_text(json.dumps(found, indent=1) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, fn in (("baseline", baseline), ("hand", hand)):
        p = sub.add_parser(name)
        p.add_argument("--commit", required=True)
        p.add_argument("--targets", nargs="+", required=True)
        p.set_defaults(fn=fn)
        if name == "baseline":
            p.add_argument("--no-traits", action="store_true")
        else:
            p.add_argument("--file", required=True)
            p.add_argument("--line", type=int, required=True)
            p.add_argument("--column", type=int, required=True)
            p.add_argument("--before", required=True)
            p.add_argument("--after", required=True)
            p.add_argument("--label")
            p.add_argument("--tool-id", required=True, help="the id of the tool's mutant this edit stands for")
    p = sub.add_parser("results")
    p.add_argument("file")
    p.set_defaults(fn=results)
    sub.add_parser("collect").set_defaults(fn=collect)
    p = sub.add_parser("tool")
    p.add_argument("--name", required=True)
    p.add_argument("--pr", type=int, required=True, choices=sorted(PRS))
    p.add_argument("--warm", action="store_true", help="build the unmutated commit in the project folder first")
    p.add_argument("flags", nargs="*")
    p.set_defaults(fn=tool)
    args = parser.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
