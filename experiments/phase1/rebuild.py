#!/usr/bin/env python3
"""Phase 1, step 1: which rebuild after a source edit matches a clean build?

Phase 0 found that an incremental SwiftPM build can leave test modules stale
after an edit to an inlinable function body. A mutation engine rebuilds after
every edit, so it needs the cheapest rebuild that is still sound. This harness
measures candidates on swift-collections.

An edit re-introduces a bug that a merged PR fixed: the PR's source change is
applied in reverse on a fixed commit. Phase 0 already showed which tests catch
each one. For every edit and every rebuild strategy the harness starts from
the same freshly built state, applies the edit, rebuilds, runs the tests of
the affected test targets and records every test's outcome. A strategy agrees
with a clean build for an edit if the same tests ran and each one passed,
failed or was skipped exactly as after a clean build. A trial whose test run
is incomplete is judged "unknown", never "agrees".

    rebuild.py edits                    write edits.json from the Phase 0 results
    rebuild.py prepare                  build the pristine snapshots (slow, once)
    rebuild.py control                  run the tests on the unedited commit
    rebuild.py run [--edit N] [--strategy S]
    rebuild.py collect                  merge records into results.jsonl
    rebuild.py report                   print the tables as Markdown

Throwaway code. Stdlib only. It borrows the process and xUnit helpers from the
Phase 0 harness. State lives under .work/phase1/, which is not committed.
"""

import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import statistics
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "experiments" / "phase0"))
import harness as phase0  # noqa: E402

WORK = ROOT / ".work"
REPO = "apple/swift-collections"
REPO_DIR = WORK / "repos" / "swift-collections"
COMMIT = "1fafba0208bc3daf47ecd707fc41d2f40c4337e7"  # default branch when the Phase 0 sample was taken
STATE = WORK / "phase1"
EDITS = HERE / "edits.json"
RESULTS = HERE / "results.jsonl"
MANIFEST = HERE / "run-manifest.json"
CONTROL = HERE / "control.json"

JOBS = os.environ.get("TELLTALE_JOBS", "4")
TRAITS = ["--traits", "UnstableHashedContainers,UnstableContainersPreview,UnstableSortedCollections"]
BUILD_TIMEOUT = 1500
TEST_TIMEOUT = 600

# Build variants: extra flags that every build and test run of the variant gets.
VARIANTS = {
    "default": [],
    "no-incremental-imports": ["-Xswiftc", "-disable-incremental-imports"],
    "native": ["--build-system", "native"],  # the older build system, deprecated in this toolchain
}
# strategy -> (variant, starts from that variant's pristine snapshot?, what it does before building,
#              the clean strategy it is judged against)
STRATEGIES = {
    "incremental": ("default", True, "nothing", "clean"),
    "no-incremental-imports": ("no-incremental-imports", True, "nothing", "clean"),
    "touch-tests": ("default", True, "touch every Swift file under Tests/", "clean"),
    "touch-dependents": ("default", True, "touch every Swift file of the targets that depend on an edited target", "clean"),
    "touch-all": ("default", True, "touch every Swift file in the package", "clean"),
    "clean": ("default", False, "delete the build folder", "clean"),
    "no-incremental-imports-clean": ("no-incremental-imports", False, "delete the build folder", "clean"),
    "native-incremental": ("native", True, "nothing", "native-clean"),
    "native-clean": ("native", False, "delete the build folder", "native-clean"),
}
MAIN = ["incremental", "no-incremental-imports", "touch-tests", "touch-dependents", "touch-all", "clean"]
NATIVE = ["native-incremental", "native-clean"]
# Run on a few edits only, so not part of the matrix that has to be complete.
SUPPLEMENTARY = ["no-incremental-imports-clean"]


def git(*args, **kwargs):
    return subprocess.run(["git", *args], cwd=REPO_DIR, check=True, capture_output=True, text=True, **kwargs).stdout


def swift_files(prefix=""):
    return [f for f in git("ls-files", "-z", "*.swift").split("\0")
            if f and f.startswith(prefix) and not phase0.MANIFEST.match(f)]


def build_flags(variant):
    return TRAITS + VARIANTS[variant]


def remove(path):
    """Delete a folder and make sure it is gone. A clean build that is not clean proves nothing."""
    if path.exists():
        shutil.rmtree(path)
    if path.exists():
        sys.exit(f"could not remove {path}")


def configuration():
    """What a trial's result depends on besides the edit and the strategy."""
    config = {
        "repository": REPO, "commit": COMMIT,
        "swift": phase0.out(["swift", "--version"]).strip().splitlines()[0],
        "os": f"macOS {platform.mac_ver()[0]} {platform.machine()}",
        "jobs_and_test_workers": JOBS, "package_flags": TRAITS, "variants": VARIANTS,
    }
    config["id"] = hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest()[:12]
    return config


# --------------------------------------------------------------------------
# Build and test


def build(variant, log):
    code, secs, timed_out = phase0.logged(
        ["swift", "build", "--build-tests", "-j", JOBS, *build_flags(variant)], REPO_DIR, log, BUILD_TIMEOUT)
    # The log names no files, so there is no measure of how much was recompiled.
    return {"build_ok": code == 0 and not timed_out, "build_s": secs}


def summarise(xml):
    """Every test's outcome from the xUnit files of one run, reduced to what a comparison needs."""
    results, parsed = {}, False
    for path, prefix in zip(phase0.xunit_paths(xml), ("", "st:")):
        found = phase0.parse_xunit(path, prefix)
        if found is not None and (prefix == "" or found):
            parsed = True
        results.update(found or {})
    count = lambda status: sum(1 for r in results.values() if r["status"] == status)
    outcomes = sorted((test, r["status"]) for test, r in results.items())
    return {"results_parsed": parsed, "tests_run": len(results),
            "passed": count("pass"), "skipped": count("skip"),
            "failed": sorted(t for t, r in results.items() if r["status"] == "fail"),
            # One value that is equal exactly when the same tests ran with the same outcomes.
            "outcomes": hashlib.sha256(json.dumps(outcomes).encode()).hexdigest()[:16]}


def test(variant, targets, stem):
    xml = Path(f"{stem}.xml")
    for path in phase0.xunit_paths(xml):
        path.unlink(missing_ok=True)
    cmd = ["swift", "test", "--skip-build", "--parallel", "--num-workers", JOBS, *build_flags(variant),
           "--filter", "^(" + "|".join(targets) + r")\.", "--xunit-output", str(xml)]
    code, secs, timed_out = phase0.logged(cmd, REPO_DIR, Path(f"{stem}.test.log"), TEST_TIMEOUT)
    return {"test_s": secs, "test_rc": code, "test_timed_out": timed_out, **summarise(xml)}


def complete(rec):
    """Did the trial build and produce a full set of test results?"""
    return bool(rec.get("build_ok") and rec.get("results_parsed") and rec.get("tests_run")
                and not rec.get("test_timed_out"))


# --------------------------------------------------------------------------
# Pristine state


def pin():
    git("checkout", "-q", "-f", "--detach", COMMIT)
    git("clean", "-q", "-fd", "-e", ".build")
    if git("rev-parse", "HEAD").strip() != COMMIT or git("status", "--porcelain").strip():
        sys.exit(f"{REPO_DIR} is not a clean checkout of {COMMIT}")


def restore_sources():
    pin()
    for path, stamp in json.loads((STATE / "mtimes.json").read_text()).items():
        os.utime(REPO_DIR / path, ns=(stamp, stamp))


def restore_build(variant, from_snapshot=True):
    remove(REPO_DIR / ".build")
    if from_snapshot:
        snapshot = STATE / f"pristine-{variant}"
        made_for = Path(f"{snapshot}.config")
        if made_for.exists() and made_for.read_text() != configuration()["id"]:
            sys.exit(f"{snapshot} was built for another configuration; run `prepare` again")
        # -c clones on APFS, so a snapshot costs seconds and almost no space.
        subprocess.run(["cp", "-Rcp", str(snapshot), str(REPO_DIR / ".build")], check=True)


def write_manifest(timings):
    MANIFEST.write_text(json.dumps({"configuration": configuration(), "pristine_builds": timings}, indent=1) + "\n")


def prepare(args):
    STATE.mkdir(parents=True, exist_ok=True)
    pin()
    if not (STATE / "mtimes.json").exists():
        stamps = {f: (REPO_DIR / f).stat().st_mtime_ns
                  for f in git("ls-files", "-z").split("\0") if f and (REPO_DIR / f).is_file()}
        (STATE / "mtimes.json").write_text(json.dumps(stamps))
    restore_sources()
    record = STATE / "prepare.json"
    timings = json.loads(record.read_text()) if record.exists() else {}
    for variant in args.variant or VARIANTS:
        remove(REPO_DIR / ".build")
        cold = build(variant, STATE / f"prepare-{variant}.cold.log")
        null = build(variant, STATE / f"prepare-{variant}.null.log")
        if not cold["build_ok"] or not null["build_ok"]:
            sys.exit(f"pristine build failed for {variant}; see {STATE}")
        snapshot = STATE / f"pristine-{variant}"
        remove(snapshot)
        subprocess.run(["cp", "-Rcp", str(REPO_DIR / ".build"), str(snapshot)], check=True)
        Path(f"{snapshot}.config").write_text(configuration()["id"])
        timings[variant] = {"clean_build_s": cold["build_s"], "null_build_s": null["build_s"]}
        print(variant, timings[variant], flush=True)
    record.write_text(json.dumps(timings, indent=1))
    write_manifest(timings)


def control(_args):
    """The tests of every target used in the experiment, on the unedited commit."""
    targets = sorted({t for e in json.loads(EDITS.read_text()) if e["applies_in_reverse"] for t in e["test_targets"]})
    logs = STATE / "logs" / "control"
    logs.mkdir(parents=True, exist_ok=True)
    found = []
    for variant in ("default", "native"):
        restore_sources()
        restore_build(variant)
        rec = {"build_system": "native" if variant == "native" else "swiftbuild", "test_targets": targets}
        rec.update(build(variant, logs / f"{variant}.build.log"))
        rec.update(test(variant, targets, logs / variant))
        rec["complete"] = complete(rec)
        found.append(rec)
        print(json.dumps(rec), flush=True)
    CONTROL.write_text(json.dumps(found, indent=1) + "\n")


# --------------------------------------------------------------------------
# Edits


def edits(_args):
    """One edit per swift-collections PR whose tests caught the reverted fix in Phase 0."""
    pin()  # everything below reads the checkout, so it has to be the commit the trials use
    described = json.loads(phase0.out(["swift", "package", "describe", "--type", "json"], cwd=REPO_DIR))
    targets = {t["name"]: t for t in described["targets"]}
    found = []
    for line in (ROOT / "experiments" / "phase0" / "results.jsonl").read_text().splitlines():
        rec = json.loads(line)
        if rec["repo"] != REPO or rec["category"] not in ("A", "A2"):
            continue
        paths = [p for p in rec["files"]["source"] if p.endswith(".swift")]
        patch = git("diff", rec["base"], rec["head"], "--", *paths)
        applies = subprocess.run(["git", "apply", "-R", "--check", "-"], cwd=REPO_DIR, input=patch,
                                 capture_output=True, text=True).returncode == 0
        witnesses = [w["id"] for w in rec["witnesses"] if w.get("confirmed") is not False]
        scope = sorted({w.removeprefix("st:").split(".")[0] for w in witnesses})
        edited = sorted({name for name, t in targets.items() for p in paths if p.startswith(t["path"] + "/")})
        visible, enclosing = enclosing_declarations(patch) if applies else ([], [])
        found.append({"id": rec["pr"], "title": rec["title"], "base": rec["base"], "head": rec["head"],
                      "paths": paths, "edited_targets": edited, "test_targets": scope,
                      "phase0_witnesses": sorted(witnesses), "inlinable_attributes": visible,
                      "edited_declarations": enclosing,
                      "applies_in_reverse": applies})
    EDITS.write_text(json.dumps(found, indent=1, ensure_ascii=False) + "\n")
    print(f"{len(found)} edits, {sum(e['applies_in_reverse'] for e in found)} apply in reverse on {COMMIT}")


DECLARATION = re.compile(
    r"^\s*(@\w+(\([^)]*\))?\s+)*((public|internal|private|fileprivate|package|open|static|class|mutating|nonmutating|"
    r"override|final|convenience|required|nonisolated|borrowing|consuming|unsafe)\s+)*"
    r"(func\b|init\b|deinit\b|subscript\b|var\s+\w+\s*:[^=]*\{)")
VISIBLE = re.compile(r"@(inlinable|_alwaysEmitIntoClient|_transparent)\b")


def enclosing_declarations(patch):
    """For each changed line, the nearest declaration above it and that declaration's attributes.

    A body is compiled into other modules when its declaration is marked
    @inlinable, @_alwaysEmitIntoClient or @_transparent. This is a line scan:
    it does not check where a declaration ends, so a line added between two
    declarations is credited to the one above. It labels the edits for the
    report. No result depends on it.
    """
    pin()
    subprocess.run(["git", "apply", "-R", "-"], cwd=REPO_DIR, input=patch, check=True, text=True)
    diff = git("diff", "-U0", "--no-color")
    pin()
    found, attributes = [], set()
    for section in re.split(r"^diff --git ", diff, flags=re.M)[1:]:
        path = re.search(r"^--- a/(.+)$", section, re.M).group(1).rstrip("\t")
        lines = (REPO_DIR / path).read_text().split("\n")
        for hunk in re.finditer(r"^@@ -(\d+)(?:,(\d+))? ", section, re.M):
            start, count = int(hunk.group(1)), int(hunk.group(2) or 1)
            for number in range(start, start + max(count, 1)):
                i = min(number - 1, len(lines) - 1)
                while i >= 0 and not DECLARATION.match(lines[i]):
                    i -= 1
                if i < 0:
                    continue
                above, j = [], i - 1
                while j >= 0 and re.match(r"\s*(@|#if|#else|#endif|$)", lines[j]):
                    above.append(lines[j])
                    j -= 1
                marks = sorted(set(VISIBLE.findall(" ".join(above + [lines[i]]))))
                attributes.update(marks)
                entry = f"{path}:{i + 1}: {lines[i].strip()[:70]}" + (f"  [{', '.join(marks)}]" if marks else "")
                if entry not in found:
                    found.append(entry)
    return sorted(attributes), found


def dependents(edited):
    """Targets that depend, directly or not, on any edited target.

    An edited target is included when it depends on another edited target. The
    graph is the one `swift package describe` prints, which takes no traits.
    """
    described = json.loads(phase0.out(["swift", "package", "describe", "--type", "json"], cwd=REPO_DIR))
    deps = {t["name"]: set(t.get("target_dependencies") or []) for t in described["targets"]}
    paths = {t["name"]: t["path"] for t in described["targets"]}
    found, grew = set(), True
    while grew:
        more = {name for name, uses in deps.items() if uses & (set(edited) | found)} - found
        found |= more
        grew = bool(more)
    return sorted(found), paths


def apply_edit(edit):
    patch = git("diff", edit["base"], edit["head"], "--", *edit["paths"])
    subprocess.run(["git", "apply", "-R", "-"], cwd=REPO_DIR, input=patch, check=True, text=True)


def touch(files):
    for i in range(0, len(files), 500):
        subprocess.run(["touch", "--", *files[i:i + 500]], cwd=REPO_DIR, check=True)


# --------------------------------------------------------------------------
# Trials


def trial(edit, strategy):
    variant, from_snapshot, _, _ = STRATEGIES[strategy]
    logs = STATE / "logs" / str(edit["id"])
    logs.mkdir(parents=True, exist_ok=True)
    restore_sources()
    restore_build(variant, from_snapshot)
    apply_edit(edit)
    rec = {"edit": edit["id"], "strategy": strategy, "config": configuration()["id"], "touched_files": 0}
    if strategy == "touch-tests":
        files = swift_files("Tests/")
    elif strategy == "touch-dependents":
        names, paths = dependents(edit["edited_targets"])
        rec["dependent_targets"] = names
        files = [f for name in names for f in swift_files(paths[name] + "/")]
    elif strategy == "touch-all":
        files = swift_files()
    else:
        files = []
    touch(files)
    rec["touched_files"] = len(files)
    rec.update(build(variant, logs / f"{strategy}.build.log"))
    if rec["build_ok"]:
        rec.update(test(variant, edit["test_targets"], logs / strategy))
    return rec


def run(args):
    todo = [e for e in json.loads(EDITS.read_text()) if e["applies_in_reverse"]]
    if args.edit:
        todo = [e for e in todo if e["id"] in args.edit]
    records = STATE / "records"
    records.mkdir(parents=True, exist_ok=True)
    for edit in todo:
        for strategy in args.strategy or MAIN:
            target = records / f"{edit['id']}.{strategy}.json"
            if target.exists() and not args.force:
                continue
            rec = trial(edit, strategy)
            target.write_text(json.dumps(rec) + "\n")
            print(f"#{edit['id']} {strategy}: build {rec['build_s']}s ok={rec['build_ok']} "
                  f"failed={len(rec.get('failed', []))}/{rec.get('tests_run')}", flush=True)
    restore_sources()


def judge(rec, clean):
    """Compare one trial with its clean reference. Anything incomplete is unknown."""
    if clean is None:
        return "unknown: no clean reference"
    if not complete(clean):
        return "unknown: the clean reference is incomplete"
    if not complete(rec):
        return "unknown: the trial is incomplete"
    if rec["config"] != clean["config"]:
        return "unknown: the trial and its reference were run under different configurations"
    return "same" if rec["outcomes"] == clean["outcomes"] else "different"


def collect(_args):
    listed = json.loads(EDITS.read_text())
    edits_by_id = {e["id"]: e for e in listed}
    recs = [json.loads(p.read_text()) for p in sorted((STATE / "records").glob("*.json"))]
    for r in recs:
        if r.get("build_ok") and "outcomes" not in r:
            # Written before every outcome was recorded: read them back from the saved xUnit files.
            r.update(summarise(STATE / "logs" / str(r["edit"]) / f"{r['strategy']}.xml"))
            r.setdefault("test_rc", None)
    by_key = {(r["edit"], r["strategy"]): r for r in recs}
    order = list(STRATEGIES)
    recs.sort(key=lambda r: (list(edits_by_id).index(r["edit"]), order.index(r["strategy"])))
    for r in recs:
        r.pop("build_steps", None)
        r["judgement"] = judge(r, by_key.get((r["edit"], STRATEGIES[r["strategy"]][3])))
        r["same_as_clean"] = {"same": True, "different": False}.get(r["judgement"])
        r["inlinable"] = bool(edits_by_id[r["edit"]]["inlinable_attributes"])
    missing = [(e["id"], s) for e in listed if e["applies_in_reverse"]
               for s in MAIN + NATIVE if (e["id"], s) not in by_key]
    RESULTS.write_text("".join(json.dumps(r) + "\n" for r in recs))
    print(f"{len(recs)} records -> {RESULTS.relative_to(ROOT)}")
    if missing:
        sys.exit(f"the matrix is incomplete, {len(missing)} trials missing: {missing[:8]}")
    if len({r["config"] for r in recs}) != 1:
        sys.exit("records come from more than one configuration")


def tally(rows):
    same = sum(r["judgement"] == "same" for r in rows)
    unknown = sum(r["judgement"].startswith("unknown") for r in rows)
    return f"{same} of {len(rows)}" + (f" ({unknown} unknown)" if unknown else "")


def report(_args):
    recs = [json.loads(line) for line in RESULTS.read_text().splitlines()]
    edits_by_id = {e["id"]: e for e in json.loads(EDITS.read_text())}
    ids = [i for i in edits_by_id if any(r["edit"] == i for r in recs)]
    cell = {(r["edit"], r["strategy"]): r for r in recs}
    median = lambda values: round(statistics.median(values), 1)
    print("| strategy | agrees with its clean build | edits to a body visible to other modules | other edits | "
          "median build s | max build s | median test s | median Swift files touched |\n|---|---|---|---|---|---|---|---|")
    for s in MAIN + NATIVE:
        rows = [cell[i, s] for i in ids if (i, s) in cell]
        if rows:
            print(f"| {s} | {tally(rows)} | {tally([r for r in rows if r['inlinable']])} | "
                  f"{tally([r for r in rows if not r['inlinable']])} | {median(r['build_s'] for r in rows)} | "
                  f"{max(r['build_s'] for r in rows)} | {median(r['test_s'] for r in rows)} | "
                  f"{median(r['touched_files'] for r in rows)} |")
    for name, rows in (("all default-build-system trials", [r for r in recs if r["strategy"] in MAIN]),
                       ("all native trials", [r for r in recs if r["strategy"] in NATIVE])):
        print(f"\nMedian test run, {name} ({len(rows)}): {median(r['test_s'] for r in rows)} s")

    def shown(r):
        if r is None:
            return ""
        if not r["build_ok"]:
            return "build failed"
        word = {"same": "same", "different": "DIFFERENT"}.get(r["judgement"], "unknown")
        return f"{word} ({len(r['failed'])} of {r['tests_run']} failed, {r['build_s']} s)"

    for title, strategies, reference in (("", [s for s in MAIN if s != "clean"], "clean"),
                                         ("native ", ["native-incremental"], "native-clean")):
        print(f"\n| edit | body visible to other modules | {title}clean: failed of run | "
              + " | ".join(strategies) + " |\n|---|---|---|" + "---|" * len(strategies))
        for i in ids:
            clean = cell.get((i, reference))
            if clean:
                print(f"| #{i} | {', '.join(edits_by_id[i]['inlinable_attributes']) or 'no'} | "
                      f"{len(clean['failed'])} of {clean['tests_run']} ({clean['build_s']} s) | "
                      + " | ".join(shown(cell.get((i, s))) for s in strategies) + " |")
    extra = [r for r in recs if r["strategy"] in SUPPLEMENTARY]
    if extra:
        print("\n| edit | strategy | compared with the ordinary clean build |\n|---|---|---|")
        for r in extra:
            print(f"| #{r['edit']} | {r['strategy']} | {shown(r)} |")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, fn in (("edits", edits), ("control", control), ("collect", collect), ("report", report)):
        sub.add_parser(name).set_defaults(fn=fn)
    prepare_parser = sub.add_parser("prepare")
    prepare_parser.add_argument("--variant", action="append", choices=list(VARIANTS))
    prepare_parser.set_defaults(fn=prepare)
    run_parser = sub.add_parser("run")
    run_parser.add_argument("--edit", type=int, action="append")
    run_parser.add_argument("--strategy", action="append", choices=list(STRATEGIES))
    run_parser.add_argument("--force", action="store_true")
    run_parser.set_defaults(fn=run)
    args = parser.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
