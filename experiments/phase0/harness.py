#!/usr/bin/env python3
"""Phase 0 harness: does a merged fix PR's test fail on the pre-fix code?

Throwaway code for the experiment described in PLAN.md. Stdlib only.

    harness.py candidates          write sample.json from the selection rule
    harness.py run --repo R        evaluate every sampled PR of one repo
    harness.py run --repo R --pr N evaluate one PR
    harness.py collect             merge per-PR records into results.jsonl
    harness.py report              print the count tables as Markdown

Checkouts, build products, logs and per-PR records live under .work/ at the
repository root, which is not committed.
"""

import argparse
import json
import os
import re
import signal
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WORK = ROOT / ".work"
SAMPLE = HERE / "sample.json"
RESULTS = HERE / "results.jsonl"

REPOS = ["apple/swift-argument-parser", "apple/swift-collections", "swiftlang/swift-markdown"]
SINCE = "2025-06-08"  # 18 months before the experiment
MAX_FILES = 10
PER_REPO = 25

BUILD_TIMEOUT = 1500
CONTROL_TEST_TIMEOUT = 900
MAX_VARIANTS = 8
# Parallel jobs for building and for running tests. Kept low so the machine stays usable.
JOBS = os.environ.get("TELLTALE_JOBS", "4")
# Extra SwiftPM flags per repository. swift-collections keeps much of its newer
# code and tests behind package traits that are off by default, and its own CI
# tests with them on. Without them a PR's new tests may not even be compiled.
FLAGS = {
    "apple/swift-collections": ["--traits", os.environ.get(
        "TELLTALE_COLLECTIONS_TRAITS", "UnstableHashedContainers,UnstableContainersPreview,UnstableSortedCollections")],
}
# Repositories whose full suite is slow: run only the test targets the PR touches.
SCOPED = {"apple/swift-collections"}
MANIFEST = re.compile(r"^Package(@swift-[\d.]+)?\.swift$|^Package\.resolved$")


# --------------------------------------------------------------------------
# Processes


def out(cmd, cwd=None):
    return subprocess.run(cmd, cwd=cwd, check=True, capture_output=True, text=True).stdout


def logged(cmd, cwd, log, timeout):
    """Run cmd with output to a log file. Returns (exit code, seconds, timed out)."""
    start = time.monotonic()
    with open(log, "wb") as fh:
        proc = subprocess.Popen(cmd, cwd=cwd, stdout=fh, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            code = proc.wait(timeout=timeout)
            timed_out = False
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            code = proc.wait()
            timed_out = True
    return code, round(time.monotonic() - start, 1), timed_out


# --------------------------------------------------------------------------
# Sample selection


def candidates(_args):
    sample = []
    for repo in REPOS:
        default = json.loads(out(["gh", "repo", "view", repo, "--json", "defaultBranchRef"]))["defaultBranchRef"]["name"]
        prs = json.loads(out([
            "gh", "pr", "list", "-R", repo, "--state", "merged", "--limit", "400",
            "--search", f"merged:>={SINCE}", "--json", "number,title,mergedAt,files,baseRefName",
        ]))
        keep = []
        for pr in prs:
            paths = [f["path"] for f in pr["files"]]
            if pr["baseRefName"] != default or len(paths) > MAX_FILES:
                continue
            if not any(p.startswith("Sources/") for p in paths) or not any(p.startswith("Tests/") for p in paths):
                continue
            keep.append({"repo": repo, "pr": pr["number"], "merged_at": pr["mergedAt"][:10],
                         "files": len(paths), "title": pr["title"], "kind": None})
        keep.sort(key=lambda e: (e["merged_at"], e["pr"]), reverse=True)
        print(f"{repo}: {len(keep)} match the rule, taking {min(len(keep), PER_REPO)}", file=sys.stderr)
        sample += keep[:PER_REPO]
    SAMPLE.write_text(json.dumps(sample, indent=1, ensure_ascii=False) + "\n")


# --------------------------------------------------------------------------
# Git states


def changed(repo_dir, base, head):
    raw = out(["git", "diff", "--no-renames", "--name-status", "-z", base, head], cwd=repo_dir).split("\0")
    return [(raw[i], raw[i + 1]) for i in range(0, len(raw) - 1, 2)]


def resolve_base(repo_dir, head, pr_files, commit_count):
    """Find the target-branch state just before the PR. Returns (sha, strategy)."""
    parents = out(["git", "rev-list", "--parents", "-n", "1", head], cwd=repo_dir).split()[1:]
    tries = [(parents[0], "merge" if len(parents) == 2 else "squash")]
    if len(parents) == 1 and commit_count > 1:
        tries.append((f"{head}~{commit_count}", "rebase"))
    for ref, strategy in tries:
        try:
            sha = out(["git", "rev-parse", "--verify", "-q", ref + "^{commit}"], cwd=repo_dir).strip()
        except subprocess.CalledProcessError:
            continue
        if {path for _, path in changed(repo_dir, sha, head)} == set(pr_files):
            return sha, strategy
    return None, None


def checkout(repo_dir, sha):
    subprocess.run(["git", "checkout", "-q", "-f", "--detach", sha], cwd=repo_dir, check=True)
    subprocess.run(["git", "clean", "-q", "-fd", "-e", ".build"], cwd=repo_dir, check=True)


def revert(repo_dir, base, changes):
    """Put the given changed paths back to their state at base."""
    for status, path in changes:
        if status == "A":
            (repo_dir / path).unlink()
        else:
            subprocess.run(["git", "checkout", "-q", base, "--", path], cwd=repo_dir, check=True)


def force_recompile(repo_dir):
    """Make the next build recompile every Swift file.

    An incremental build is not enough after a source edit. When only the body
    of an inlinable function changes, SwiftPM rebuilds that module and leaves
    the test files that inlined the old body alone, so the tests keep passing
    against code that is no longer there (seen on swift-collections #888).
    """
    files = [f for f in out(["git", "ls-files", "-z", "*.swift"], cwd=repo_dir).split("\0")
             if f and not MANIFEST.match(f) and (repo_dir / f).exists()]
    for i in range(0, len(files), 500):
        subprocess.run(["touch", "--", *files[i:i + 500]], cwd=repo_dir, check=True)


# --------------------------------------------------------------------------
# Build, test, parse


def xunit_paths(xml):
    return xml, xml.with_name(xml.stem + "-swift-testing.xml")


def parse_xunit(path, prefix):
    if not path.exists():
        return None
    text = path.read_text(errors="replace")
    try:
        root = ET.fromstring(text)
    except ET.ParseError:
        # Captured test output can hold characters XML 1.0 forbids.
        root = ET.fromstring(re.sub(r"[^\x09\x0A\x0D\x20-퟿-�]", "", text))
    tests = {}
    for case in root.iter("testcase"):
        tid = f"{prefix}{case.get('classname')}/{case.get('name')}"
        failure = case.find("failure")
        if failure is None:
            failure = case.find("error")
        if failure is not None:
            status, message = "fail", (failure.get("message") or "") + (failure.text or "")
        elif case.find("skipped") is not None:
            status, message = "skip", ""
        else:
            status, message = "pass", ""
        if tid in tests and tests[tid]["status"] == "fail":
            continue  # a parameterised test stays failed if any case failed
        tests[tid] = {"status": status, "message": message}
    return tests


def build_errors(log):
    seen = []
    text = re.sub(r"\x1b\[[0-9;]*m", "", log.read_text(errors="replace"))
    for line in text.splitlines():
        if re.search(r":\d+:\d+: error: ", line):
            line = re.sub(r"^.*?/\.work/repos/[^/]+/", "", line.strip())
            if line not in seen:
                seen.append(line)
    return seen[:8] or [l.strip() for l in text.splitlines() if l.startswith("error: ")][:8]


def evaluate(repo_dir, logs, label, test_timeout, flags):
    """Build the tests and run them in the current checkout state."""
    code, secs, timed_out = logged(["swift", "build", "--build-tests", "-j", JOBS, *flags["build"]], repo_dir, logs / f"{label}.build.log", BUILD_TIMEOUT)
    res = {"build_ok": code == 0 and not timed_out, "build_s": secs}
    if not res["build_ok"]:
        res["build_errors"] = ["build timed out"] if timed_out else build_errors(logs / f"{label}.build.log")
        return res
    res.update(run_tests(repo_dir, logs, label, test_timeout, flags))
    return res


def run_tests(repo_dir, logs, label, test_timeout, flags, skip=(), only=()):
    xml, st_xml = xunit_paths(logs / f"{label}.xml")
    for path in (xml, st_xml):
        path.unlink(missing_ok=True)
    cmd = ["swift", "test", "--skip-build", "--parallel", "--num-workers", JOBS, *flags["test"], "--xunit-output", str(xml), "--experimental-xunit-message-failure"]
    for tid in skip:
        cmd += ["--skip", "^" + re.escape(tid) + "$"]
    for tid in only:
        cmd += ["--filter", "^" + re.escape(tid) + "$"]
    log = logs / f"{label}.test.log"
    code, secs, timed_out = logged(cmd, repo_dir, log, test_timeout)
    text = log.read_text(errors="replace")
    xctest, swift_testing = parse_xunit(xml, ""), parse_xunit(st_xml, "st:")
    return {
        "test_rc": code, "test_s": secs, "test_timed_out": timed_out,
        "tests": {**(xctest or {}), **(swift_testing or {})},
        "xctest_xml": xctest is not None, "swift_testing_xml": swift_testing is not None,
        # The parallel runner prints one progress line per finished XCTest test.
        "finished": set(re.findall(r"^\[\d+/\d+\] Testing (\S+)", text, re.M)),
        "log": text,
    }


def run_treatment_tests(repo_dir, logs, label, head, test_timeout, flags):
    """Run tests; if the run hangs, skip the tests that never finished and rerun."""
    hung = []
    for attempt in range(4):
        res = run_tests(repo_dir, logs, f"{label}.{attempt}" if attempt else label, test_timeout, flags, skip=hung)
        if not res["test_timed_out"]:
            break
        stuck = [t for t in head["tests"] if not t.startswith("st:") and t not in res["finished"] and t not in hung]
        if not stuck or len(stuck) > 24:
            res["hang_unresolved"] = True
            break
        hung += stuck
    res["hung"] = hung
    return res


def failure_kind(tid, message, log):
    if tid.startswith("st:"):
        return "assertion"  # Swift Testing only writes a failure it recorded itself
    cls, name = tid.split("/", 1)
    text = message + "\n" + "\n".join(l for l in log.splitlines() if f"-[{cls} {name}]" in l)
    if re.search(r"error: -\[", text):
        return "assertion"
    # A process that dies without a message (stack overflow) leaves only the runner's line.
    died = f"-XCTest {tid} " in log and re.search(re.escape(f"-XCTest {tid} ") + r".*exited with unexpected signal", log)
    if died or re.search(r"Fatal error|signal|Exited with|crashed", text):
        return "crash"
    return "unknown"


def find_witnesses(head, treat, base):
    """Tests that pass on head and do not pass under treatment."""
    found = []
    for tid, at_head in sorted(head["tests"].items()):
        if at_head["status"] != "pass":
            continue
        at_treat = treat["tests"].get(tid)
        if tid in treat.get("hung", ()):
            kind, message = "timeout", ""
        elif at_treat is None:
            kind, message = "missing", ""
        elif at_treat["status"] == "fail":
            kind, message = failure_kind(tid, at_treat["message"], treat["log"]), at_treat["message"]
        else:
            continue
        found.append({"id": tid, "kind": kind, "new": tid not in base["tests"], "message": message})
    return found


def trim(message, limit=700):
    message = re.sub(r"\S*/\.work/repos/[^/]+/", "", message).strip()
    at = re.search(r"^.*(error: |Fatal error)", message, re.M)  # skip the runner's preamble
    message = message[at.start():] if at else message
    return message[:limit] + (" […]" if len(message) > limit else "")


# --------------------------------------------------------------------------
# One PR


def run_pr(entry):
    repo, number = entry["repo"], entry["pr"]
    name = repo.split("/")[1]
    repo_dir = WORK / "repos" / name
    logs = WORK / "logs" / name / str(number)
    logs.mkdir(parents=True, exist_ok=True)
    flags = {"build": FLAGS.get(repo, []), "test": list(FLAGS.get(repo, []))}
    meta = json.loads(out(["gh", "pr", "view", str(number), "-R", repo, "--json", "title,url,mergeCommit,commits,files,mergedAt"]))
    rec = {
        "repo": repo, "pr": number, "url": meta["url"], "title": meta["title"], "kind": entry.get("kind"),
        "merged_at": meta["mergedAt"][:10], "base": None, "head": meta["mergeCommit"]["oid"],
        "merge_strategy": None, "category": None, "witnesses": [], "failure_text": "",
        "durations": {}, "counts": {}, "narrowing": [], "notes": [], "swift_flags": flags["build"], "test_scope": "all", "treatment_build": "full recompile",
    }
    head = rec["head"]
    base, strategy = resolve_base(repo_dir, head, [f["path"] for f in meta["files"]], len(meta["commits"]))
    if base is None:
        rec["category"] = "D"
        empty = not changed(repo_dir, head + "~1", head)
        rec["notes"].append("the merge commit changes no files, so there is nothing to revert" if empty else
                            "could not find a base whose diff to the merge commit matches the PR's file list")
        return rec
    rec["base"], rec["merge_strategy"] = base, strategy

    changes = changed(repo_dir, base, head)
    tests = [c for c in changes if c[1].startswith("Tests/")]
    manifest = [c for c in changes if MANIFEST.match(c[1])]
    source = [c for c in changes if c not in tests and c not in manifest]
    rec["files"] = {"source": [p for _, p in source], "test": [p for _, p in tests], "manifest": [p for _, p in manifest]}
    targets = sorted({p.split("/")[1] for _, p in tests})
    if repo in SCOPED and all(t.endswith("Tests") for t in targets):
        flags["test"] += ["--filter", "^(" + "|".join(targets) + r")\."]
        rec["test_scope"] = targets
    if manifest:
        rec["notes"].append("PR changes the package manifest; the manifest is kept at head under treatment")

    def timed(label, res):
        rec["durations"][f"{label}_build"] = res["build_s"]
        if "test_s" in res:
            rec["durations"][f"{label}_test"] = res["test_s"]

    # Controls.
    states = {}
    for label, sha in (("base", base), ("head", head)):
        checkout(repo_dir, sha)
        if label == "head":
            force_recompile(repo_dir)  # witnesses are judged against head, so head must be fresh
        states[label] = res = evaluate(repo_dir, logs, label, CONTROL_TEST_TIMEOUT, flags)
        timed(label, res)
        if not res["build_ok"]:
            rec["category"] = "D"
            rec["notes"].append(f"control failed: {label} does not build")
            rec["failure_text"] = "\n".join(res["build_errors"])
            return rec
        if res["test_timed_out"]:
            rec["category"] = "D"
            rec["notes"].append(f"control failed: {label} tests timed out")
            return rec
        failed = {t for t, r in res["tests"].items() if r["status"] == "fail"}
        if failed:
            # A control failure only counts if it repeats. Timing tests fail under load.
            again = run_tests(repo_dir, logs, f"{label}.retry", CONTROL_TEST_TIMEOUT, flags)
            flaky = sorted(t for t in failed if again["tests"].get(t, {}).get("status") == "pass")
            for tid in flaky:
                res["tests"][tid] = again["tests"][tid]
            if flaky:
                rec["notes"].append(f"failed once on {label}, passed on rerun (treated as flaky): " + ", ".join(flaky[:5]))
    base_res, head_res = states["base"], states["head"]
    failing = {label: {t for t, r in res["tests"].items() if r["status"] == "fail"} for label, res in states.items()}
    rec["counts"] = {
        "tests_base": len(base_res["tests"]), "tests_head": len(head_res["tests"]),
        "tests_added": len(set(head_res["tests"]) - set(base_res["tests"])),
        "tests_removed": len(set(base_res["tests"]) - set(head_res["tests"])),
    }
    if failing["head"] - failing["base"]:
        rec["category"] = "D"
        rec["notes"].append("control failed: tests fail on head: " + ", ".join(sorted(failing["head"] - failing["base"])[:5]))
        return rec
    if failing["head"]:
        rec["notes"].append("ignored, fail on both base and head: " + ", ".join(sorted(failing["head"])[:5]))
    if failing["base"] - failing["head"]:
        rec["notes"].append("fail on base, pass on head: " + ", ".join(sorted(failing["base"] - failing["head"])[:5]))
    if not head_res["tests"]:
        rec["category"] = "D"
        rec["notes"].append("no test results parsed on head")
        return rec

    test_timeout = max(120, 5 * head_res["test_s"])

    def treatment(label, to_revert):
        checkout(repo_dir, head)
        revert(repo_dir, base, to_revert)
        force_recompile(repo_dir)
        code, secs, timed_out = logged(["swift", "build", "--build-tests", "-j", JOBS, *flags["build"]], repo_dir, logs / f"{label}.build.log", BUILD_TIMEOUT)
        res = {"build_ok": code == 0 and not timed_out, "build_s": secs}
        if not res["build_ok"]:
            res["build_errors"] = ["build timed out"] if timed_out else build_errors(logs / f"{label}.build.log")
            return res, []
        res.update(run_treatment_tests(repo_dir, logs, label, head_res, test_timeout, flags))
        return res, find_witnesses(head_res, res, base_res)

    treat, found = treatment("treatment", source)
    timed("treatment", treat)
    if not treat["build_ok"]:
        rec["category"] = "C"
        rec["failure_text"] = "\n".join(treat["build_errors"])
        variants = []
        swift_source = [c for c in source if c[1].endswith(".swift")]
        if len(swift_source) > 1:
            variants += [(f"revert only {c[1]}", [c]) for c in swift_source]
        if len(tests) > 1:
            variants += [(f"revert all source, keep only {c[1]}", source + [t for t in tests if t != c]) for c in tests]
        if not variants:
            rec["notes"].append("no narrower variant: one Swift source file and one test file")
        if len(variants) > MAX_VARIANTS:
            rec["notes"].append(f"{len(variants)} narrower variants, tried the first {MAX_VARIANTS}")
        for i, (label, to_revert) in enumerate(variants[:MAX_VARIANTS]):
            res, wit = treatment(f"variant{i}", to_revert)
            rec["narrowing"].append({
                "variant": label, "builds": res["build_ok"],
                # A variant that puts test files back removes tests; those are not witnesses.
                "witnesses": [{"id": w["id"], "kind": w["kind"], "new": w["new"]} for w in wit if w["kind"] != "missing"],
                "build_s": res["build_s"], "test_s": res.get("test_s"),
            })
        return rec

    if treat.get("hang_unresolved"):
        rec["notes"].append("treatment tests hung and the hanging tests could not be isolated")
    if not treat["swift_testing_xml"] and head_res["swift_testing_xml"]:
        rec["notes"].append("no Swift Testing results under treatment (the test process probably died)")
    if not treat["xctest_xml"] and head_res["xctest_xml"]:
        rec["notes"].append("no XCTest results under treatment")

    # Run the treatment tests a second time to weed out flaky failures.
    again = None
    rerun = [w["id"] for w in found if w["kind"] in ("assertion", "crash", "unknown")]
    if rerun and len(rerun) <= 30 and len(rerun) == len(found) and not any(t.startswith("st:") for t in rerun):
        again = run_tests(repo_dir, logs, "treatment.confirm", test_timeout, flags, only=rerun)
        if set(rerun) - set(again["tests"]):
            again = None  # the filter missed a test; fall back to the whole suite
    if found and again is None:
        again = run_tests(repo_dir, logs, "treatment.confirm", test_timeout, flags, skip=treat.get("hung", ()))
    if again:
        rec["durations"]["treatment_confirm_test"] = again["test_s"]
    for w in found:
        if w["kind"] == "timeout":
            w["confirmed"] = None
        else:
            second = again["tests"].get(w["id"])
            w["confirmed"] = (second is None) if w["kind"] == "missing" else bool(second and second["status"] == "fail")
    solid = [w for w in found if w["confirmed"] is not False]
    if len(solid) < len(found):
        rec["notes"].append("failed once, passed on rerun (treated as flaky): "
                            + ", ".join(w["id"] for w in found if w["confirmed"] is False))
    if solid:
        rec["failure_text"] = trim(next((w["message"] for w in solid if w["message"]), ""))
    rec["witnesses"] = [{k: w[k] for k in ("id", "kind", "new", "confirmed")} for w in found][:40]
    rec["counts"]["witnesses"] = len(solid)
    rec["counts"]["witnesses_new"] = sum(w["new"] for w in solid)
    if any(w["kind"] == "assertion" for w in solid):
        rec["category"] = "A"
    elif solid:
        rec["category"] = "A2"
    else:
        rec["category"] = "B"
    return rec


# --------------------------------------------------------------------------
# Commands


def run(args):
    sample = [e for e in json.loads(SAMPLE.read_text()) if e["repo"] == args.repo]
    if args.pr:
        sample = [e for e in sample if e["pr"] in args.pr]
    records = WORK / "records" / args.repo.split("/")[1]
    records.mkdir(parents=True, exist_ok=True)
    for entry in sample:
        target = records / f"{entry['pr']}.json"
        if target.exists() and not args.force:
            continue
        start = time.monotonic()
        try:
            rec = run_pr(entry)
        except Exception as exc:  # keep going; the failure is itself a result
            rec = {**entry, "category": "D", "notes": [f"harness error: {type(exc).__name__}: {exc}"]}
        rec["durations"] = {**rec.get("durations", {}), "total": round(time.monotonic() - start, 1)}
        target.write_text(json.dumps(rec, ensure_ascii=False) + "\n")
        print(f"{args.repo}#{entry['pr']}: {rec['category']} in {rec['durations']['total']}s "
              f"{'; '.join(rec.get('notes', []))}", flush=True)


def load_records():
    recs = [json.loads(p.read_text()) for p in sorted((WORK / "records").glob("*/*.json"))]
    order = {(e["repo"], e["pr"]): i for i, e in enumerate(json.loads(SAMPLE.read_text()))}
    return sorted(recs, key=lambda r: order.get((r["repo"], r["pr"]), 1e9))


def collect(_args):
    recs = load_records()
    RESULTS.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs))
    print(f"{len(recs)} records -> {RESULTS.relative_to(ROOT)}")


def report(_args):
    recs = [json.loads(line) for line in RESULTS.read_text().splitlines()]
    cats = ["A", "A2", "B", "C", "D"]

    def table(title, key):
        print(f"\n{title}\n\n| | " + " | ".join(cats) + " | total | usable | builds under treatment |\n|---|" + "---|" * (len(cats) + 3))
        groups = sorted({key(r) for r in recs}) + ["all"]
        for group in groups:
            count = Counter(r["category"] for r in recs if group == "all" or key(r) == group)
            usable = sum(count[c] for c in ("A", "A2", "B", "C"))
            built = usable - count["C"]
            share = f"{built}/{usable} ({100 * built / usable:.0f}%)" if usable else "n/a"
            print(f"| {group} | " + " | ".join(str(count[c]) for c in cats) + f" | {sum(count.values())} | {usable} | {share} |")

    table("By repository", lambda r: r["repo"])
    table("By kind", lambda r: str(r["kind"]))
    table("Fix PRs by repository", lambda r: r["repo"] if r["kind"] == "fix" else "(not a fix)")
    print("\n| repo | PR | kind | cat | witnesses (new) | kinds | treatment build s | treatment test s | title |\n|---|---|---|---|---|---|---|---|---|")
    for r in recs:
        kinds = ",".join(sorted({w["kind"] for w in r.get("witnesses", []) if w.get("confirmed") is not False}))
        c, d = r.get("counts", {}), r.get("durations", {})
        print(f"| {r['repo'].split('/')[1]} | {r['pr']} | {r.get('kind')} | {r['category']} | "
              f"{c.get('witnesses', '')} ({c.get('witnesses_new', '')}) | {kinds} | "
              f"{d.get('treatment_build', '')} | {d.get('treatment_test', '')} | {r['title']} |")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("candidates").set_defaults(fn=candidates)
    run_parser = sub.add_parser("run")
    run_parser.add_argument("--repo", required=True, choices=REPOS)
    run_parser.add_argument("--pr", type=int, action="append")
    run_parser.add_argument("--force", action="store_true")
    run_parser.set_defaults(fn=run)
    sub.add_parser("collect").set_defaults(fn=collect)
    sub.add_parser("report").set_defaults(fn=report)
    args = parser.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
