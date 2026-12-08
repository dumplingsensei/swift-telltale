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
the affected test targets and records which fail. A strategy is sound for an
edit if the failing tests are the same as after a clean build.

    rebuild.py edits                    write edits.json from the Phase 0 results
    rebuild.py prepare                  build the pristine snapshots (slow, once)
    rebuild.py run [--edit N] [--strategy S]
    rebuild.py collect                  merge records into results.jsonl
    rebuild.py report                   print the tables as Markdown

Throwaway code. Stdlib only. It borrows the process and xUnit helpers from the
Phase 0 harness. State lives under .work/phase1/, which is not committed.
"""

import argparse
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "experiments" / "phase0"))
import harness as phase0  # noqa: E402

WORK = ROOT / ".work"
REPO = "apple/swift-collections"
REPO_DIR = WORK / "repos" / "swift-collections"
COMMIT = "1fafba0208"  # default branch when the Phase 0 sample was taken
STATE = WORK / "phase1"
EDITS = HERE / "edits.json"
RESULTS = HERE / "results.jsonl"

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
    "touch-dependents": ("default", True, "touch every Swift file of the targets that depend on the edited target", "clean"),
    "touch-all": ("default", True, "touch every Swift file in the package", "clean"),
    "clean": ("default", False, "delete the build folder", "clean"),
    "native-incremental": ("native", True, "nothing", "native-clean"),
    "native-clean": ("native", False, "delete the build folder", "native-clean"),
}
MAIN = [s for s in STRATEGIES if not s.startswith("native")]


def git(*args, **kwargs):
    return subprocess.run(["git", *args], cwd=REPO_DIR, check=True, capture_output=True, text=True, **kwargs).stdout


def swift_files(prefix=""):
    return [f for f in git("ls-files", "-z", "*.swift").split("\0")
            if f and f.startswith(prefix) and not phase0.MANIFEST.match(f)]


def build_flags(variant):
    return TRAITS + VARIANTS[variant]


def build(variant, log):
    code, secs, timed_out = phase0.logged(
        ["swift", "build", "--build-tests", "-j", JOBS, *build_flags(variant)], REPO_DIR, log, BUILD_TIMEOUT)
    text = log.read_text(errors="replace")
    del text  # the log names no files, so there is no measure of how much was recompiled
    return {"build_ok": code == 0 and not timed_out, "build_s": secs}


def test(variant, targets, stem):
    xml = stem.with_suffix(".xml")
    for path in phase0.xunit_paths(xml):
        path.unlink(missing_ok=True)
    cmd = ["swift", "test", "--skip-build", "--parallel", "--num-workers", JOBS, *build_flags(variant),
           "--filter", "^(" + "|".join(targets) + r")\.", "--xunit-output", str(xml)]
    code, secs, timed_out = phase0.logged(cmd, REPO_DIR, stem.with_suffix(".test.log"), TEST_TIMEOUT)
    results = {}
    for path, prefix in zip(phase0.xunit_paths(xml), ("", "st:")):
        results.update(phase0.parse_xunit(path, prefix) or {})
    return {"test_s": secs, "test_timed_out": timed_out, "tests_run": len(results),
            "failed": sorted(t for t, r in results.items() if r["status"] == "fail")}


# --------------------------------------------------------------------------
# Pristine state


def restore_sources():
    git("checkout", "-q", "-f", "--detach", COMMIT)
    git("clean", "-q", "-fd", "-e", ".build")
    for path, stamp in json.loads((STATE / "mtimes.json").read_text()).items():
        os.utime(REPO_DIR / path, ns=(stamp, stamp))


def restore_build(variant, from_snapshot=True):
    shutil.rmtree(REPO_DIR / ".build", ignore_errors=True)
    if from_snapshot:
        # -c clones on APFS, so a snapshot costs seconds and almost no space.
        subprocess.run(["cp", "-Rcp", str(STATE / f"pristine-{variant}"), str(REPO_DIR / ".build")], check=True)


def prepare(args):
    STATE.mkdir(parents=True, exist_ok=True)
    git("checkout", "-q", "-f", "--detach", COMMIT)
    git("clean", "-q", "-fd", "-e", ".build")
    stamps = {f: (REPO_DIR / f).stat().st_mtime_ns for f in git("ls-files", "-z").split("\0") if f and (REPO_DIR / f).is_file()}
    if not (STATE / "mtimes.json").exists():
        (STATE / "mtimes.json").write_text(json.dumps(stamps))
    restore_sources()
    record = STATE / "prepare.json"
    timings = json.loads(record.read_text()) if record.exists() else {}
    for variant in args.variant or VARIANTS:
        shutil.rmtree(REPO_DIR / ".build", ignore_errors=True)
        cold = build(variant, STATE / f"prepare-{variant}.cold.log")
        null = build(variant, STATE / f"prepare-{variant}.null.log")
        if not cold["build_ok"] or not null["build_ok"]:
            sys.exit(f"pristine build failed for {variant}; see {STATE}")
        snapshot = STATE / f"pristine-{variant}"
        shutil.rmtree(snapshot, ignore_errors=True)
        subprocess.run(["cp", "-Rcp", str(REPO_DIR / ".build"), str(snapshot)], check=True)
        timings[variant] = {"clean_build_s": cold["build_s"], "null_build_s": null["build_s"]}
        print(variant, timings[variant], flush=True)
    record.write_text(json.dumps(timings, indent=1))


# --------------------------------------------------------------------------
# Edits


def edits(_args):
    """One edit per swift-collections PR whose tests caught the reverted fix in Phase 0."""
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
    """For each changed line, the declaration it sits in and that declaration's attributes.

    A body is compiled into other modules when its declaration is marked
    @inlinable, @_alwaysEmitIntoClient or @_transparent. Line-based, so it is
    a label for the report and not something a result depends on.
    """
    restore_checkout = lambda: git("checkout", "-q", "-f", "--detach", COMMIT)
    restore_checkout()
    subprocess.run(["git", "apply", "-R", "-"], cwd=REPO_DIR, input=patch, check=True, text=True)
    diff = git("diff", "-U0", "--no-color")
    restore_checkout()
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
    """Targets that depend, directly or not, on any edited target."""
    described = json.loads(phase0.out(["swift", "package", "describe", "--type", "json"], cwd=REPO_DIR))
    deps = {t["name"]: set(t.get("target_dependencies") or []) for t in described["targets"]}
    paths = {t["name"]: t["path"] for t in described["targets"]}
    hit, grew = set(edited), True
    while grew:
        more = {name for name, uses in deps.items() if uses & hit} - hit
        hit |= more
        grew = bool(more)
    return sorted(hit - set(edited)), paths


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
    rec = {"edit": edit["id"], "strategy": strategy, "touched_files": 0}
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


def collect(_args):
    edits_by_id = {e["id"]: e for e in json.loads(EDITS.read_text())}
    recs = [json.loads(p.read_text()) for p in sorted((STATE / "records").glob("*.json"))]
    by_key = {(r["edit"], r["strategy"]): r for r in recs}
    order = list(STRATEGIES)
    recs.sort(key=lambda r: (list(edits_by_id).index(r["edit"]), order.index(r["strategy"])))
    for r in recs:
        r.pop("build_steps", None)
        clean = by_key.get((r["edit"], STRATEGIES[r["strategy"]][3]))
        r["same_as_clean"] = None if clean is None or not r["build_ok"] else (
            not r["test_timed_out"] and r["failed"] == clean["failed"])
        r["inlinable"] = bool(edits_by_id[r["edit"]]["inlinable_attributes"])
    RESULTS.write_text("".join(json.dumps(r) + "\n" for r in recs))
    print(f"{len(recs)} records -> {RESULTS.relative_to(ROOT)}")


def report(_args):
    recs = [json.loads(line) for line in RESULTS.read_text().splitlines()]
    edits_by_id = {e["id"]: e for e in json.loads(EDITS.read_text())}
    ids = [i for i in edits_by_id if any(r["edit"] == i for r in recs)]
    cell = {(r["edit"], r["strategy"]): r for r in recs}
    print("| strategy | sound | sound, inlinable edits | sound, other edits | median build s | max build s | median Swift files touched |\n|---|---|---|---|---|---|---|")
    for s in STRATEGIES:
        rows = [cell[i, s] for i in ids if (i, s) in cell]
        if s.startswith("native"):
            continue

        def share(group):
            judged = [r for r in group if r["same_as_clean"] is not None]
            return f"{sum(r['same_as_clean'] for r in judged)} of {len(judged)}"
        times = [r["build_s"] for r in rows]
        if rows:
            print(f"| {s} | {share(rows)} | {share([r for r in rows if r['inlinable']])} | "
                  f"{share([r for r in rows if not r['inlinable']])} | {statistics.median(times)} | {max(times)} | "
                  f"{statistics.median(r['touched_files'] for r in rows)} |")
    print("\n| edit | body visible to other modules | clean: failed / run | " + " | ".join(s for s in MAIN if s != "clean") + " |\n|---|---|---|" + "---|" * (len(MAIN) - 1))
    for i in ids:
        clean = cell.get((i, "clean"))
        row = []
        for s in MAIN:
            if s == "clean":
                continue
            r = cell.get((i, s))
            row.append("" if r is None else "build failed" if not r["build_ok"] else
                       f"{'same' if r['same_as_clean'] else 'DIFFERENT'} ({len(r['failed'])} failed, {r['build_s']} s)")
        print(f"| #{i} | {', '.join(edits_by_id[i]['inlinable_attributes']) or 'no'} | "
              f"{len(clean['failed'])} / {clean['tests_run']} ({clean['build_s']} s) | " + " | ".join(row) + " |")
    native = [i for i in ids if (i, "native-clean") in cell]
    if native:
        print("\n| edit | native clean: failed / run | native incremental |\n|---|---|---|")
        for i in native:
            clean, r = cell[i, "native-clean"], cell[i, "native-incremental"]
            print(f"| #{i} | {len(clean['failed'])} / {clean['tests_run']} ({clean['build_s']} s) | "
                  f"{'same' if r['same_as_clean'] else 'DIFFERENT'} ({len(r['failed'])} failed, {r['build_s']} s) |")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, fn in (("edits", edits), ("collect", collect), ("report", report)):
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
