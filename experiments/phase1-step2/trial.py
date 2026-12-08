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
import json
import subprocess
import sys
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
PRS = {888: ("187c38b16", "172e2d0ef", "ContainersTests"), 885: ("aaba16c8c", "02363b16b", "BitCollectionsTests")}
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
                           and rec["test_rc"] == 0 and rec["tests_run"] and not rec["failed"]
                           and sorted(rec["roster"]) == sorted(args.targets)) if rec["build_ok"] else False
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
    path = REPO / args.file
    lines = path.read_text().split("\n")
    line = lines[args.line - 1]
    at = len(line.encode()[:args.column - 1].decode())  # the tool's columns count UTF-8 bytes
    if line[at:at + len(args.before)] != args.before:
        sys.exit(f"{args.file}:{args.line}:{args.column} holds {line[at:at + len(args.before) + 8]!r}, not {args.before!r}")
    lines[args.line - 1] = line[:at] + args.after + line[at + len(args.before):]
    path.write_text("\n".join(lines))
    changed = git("diff", "--stat").strip().splitlines()[-1].strip()
    label = args.label or f"{Path(args.file).stem}-{args.line}-{args.column}"
    rec = build_and_test(f"hand-{head[:10]}-{label}", args.targets, True)
    why = rb.incomplete(rec, base["roster"])
    if not rec["build_ok"]:
        verdict = "does not build"
    elif why:
        verdict = f"unknown: {why}"
    else:
        verdict = "caught" if rec["failed"] else "not caught"
    out = {"commit": head, "targets": sorted(args.targets), "file": args.file, "line": args.line,
           "column": args.column, "before": args.before, "after": args.after, "diff": changed,
           "verdict": verdict, **{k: v for k, v in rec.items() if k != "roster"}}
    with CHECKS.open("a") as fh:
        fh.write(json.dumps(out) + "\n")
    checkout(args.commit)
    print(json.dumps({k: out[k] for k in ("file", "line", "column", "before", "after", "verdict", "tests_run",
                                           "failed", "test_rc", "build_s", "test_s") if k in out}))


def classify(m):
    """PROTOCOL.md, M4: exactly one class per mutant, from its results line alone."""
    outcome, activated = m.get("outcome"), m.get("activated")
    if outcome == "buildError":
        return "did not compile"
    if outcome == "timeout":
        return "timed out"
    if outcome in ("failed", "runtimeError"):
        kind = "failed test" if outcome == "failed" else "crash"
        return f"killed by a {kind}" if activated is True else f"killed by a {kind}, code not shown running"
    if outcome == "passed":
        return {True: "survived, code ran", False: "code not run"}.get(activated, "passed, activation unknown")
    return f"unclassified ({outcome})"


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


def collect(_args):
    import re
    found = {}
    for name, (pr, folder, state, flags) in RUNS.items():
        base, head, target = PRS[pr]
        logs = TRIAL / "swift-collections_muter_logs" / folder
        lines = [json.loads(line) for line in (logs / "results.jsonl").read_text().splitlines()]
        header, end = lines[0], lines[-1]
        if header["kind"] != "header" or end["kind"] != "end":
            sys.exit(f"run {name}: the results file is not whole")
        planned = sorted(m["id"] for f in json.loads((TRIAL / f"plan-{pr}.json").read_text())["mappings"]
                         for m in f["mappings"])
        mutants = sorted((m for m in lines if m["kind"] == "mutant"),
                         key=lambda m: (m["path"], m["line"], m["column"], m["mutationOperatorId"]))
        out = (TRIAL / f"run-{pr}-{name}.out").read_text()
        log = re.sub(r"\x1b\[[0-9;]*m", "", (logs / "baseline run.log").read_text(errors="replace"))
        minutes, seconds = re.search(r"cpu (?:(\d+):)?([\d.]+) total", out).groups()
        found[name] = {
            "pr": pr, "since": base, "head": head, "test_filter": f"^({target})\\.",
            "project_folder_held": state, "flags": COMMON + flags,
            "wall_s": round(int(minutes or 0) * 60 + float(seconds), 1),
            "baseline_s": round(header["baselineSeconds"], 1), "test_run_s": round(header["testRunSeconds"], 1),
            "baseline_build_s": float(re.search(r"Build complete! \(([\d.]+) ?s", log).group(1)),
            "baseline_tests_executed": max(int(n) for n in re.findall(r"Executed (\d+) tests", log)),
            "timeout_s": round(header["timeoutSeconds"], 1), "stops_at_first_failure": header["stopsAtFirstFailure"],
            "coverage": not header["skipCoverage"], "ended": end["reason"],
            "planned_with_skip_coverage": len(planned),
            "every_planned_mutant_has_a_result": planned == sorted(m["switchID"] for m in mutants),
            "mutants": [{"path": m["path"], "line": m["line"], "column": m["column"], "id": m["switchID"],
                         "operator": m["mutationOperatorId"], "change": m["snapshot"]["description"],
                         "outcome": m["outcome"], "activated": m.get("activated"), "ended_by": m["endedBy"],
                         "failed_test_count": m.get("failedTestCount"), "duration_s": round(m["durationSeconds"], 1),
                         "class": classify(m)} for m in mutants],
        }
        print(name, pr, found[name]["wall_s"], len(mutants), found[name]["every_planned_mutant_has_a_result"])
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
    p = sub.add_parser("results")
    p.add_argument("file")
    p.set_defaults(fn=results)
    sub.add_parser("collect").set_defaults(fn=collect)
    args = parser.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
