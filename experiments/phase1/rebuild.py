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
is incomplete is judged "unknown", never "agrees". Complete means: the results
file holds the cases it declares, the tests that ran are exactly the tests the
unedited control ran for those targets, and the runner's exit status fits.

    rebuild.py edits                    write edits.json from the Phase 0 results
    rebuild.py prepare                  build the pristine snapshots (slow, once)
    rebuild.py control                  run the tests on the unedited commit
    rebuild.py run [--edit N] [--strategy S] [--force]
    rebuild.py collect                  merge records into results.jsonl
    rebuild.py report                   print the tables as Markdown

Throwaway code. Stdlib only. It borrows the process and xUnit helpers from the
Phase 0 harness. State lives under .work/phase1/, which is not committed.
"""

import argparse
import fcntl
import functools
import hashlib
import json
import os
import platform
import re
import shutil
import statistics
import subprocess
import sys
import xml.etree.ElementTree as ET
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
    "no-incremental-imports": ("no-incremental-imports", True, "nothing", "no-incremental-imports-clean"),
    "touch-tests": ("default", True, "touch every Swift file under Tests/", "clean"),
    "touch-dependents": ("default", True, "touch every Swift file of the targets that depend on an edited target", "clean"),
    "touch-all": ("default", True, "touch every Swift file in the package", "clean"),
    "clean": ("default", False, "delete the build folder", "clean"),
    # Judged against the ordinary clean build: does the flag change the right answer?
    "no-incremental-imports-clean": ("no-incremental-imports", False, "delete the build folder", "clean"),
    "native-incremental": ("native", True, "nothing", "native-clean"),
    "native-clean": ("native", False, "delete the build folder", "native-clean"),
}
MAIN = ["incremental", "touch-tests", "touch-dependents", "touch-all", "clean"]
FLAG = ["no-incremental-imports", "no-incremental-imports-clean"]
NATIVE = ["native-incremental", "native-clean"]
MATRIX = MAIN + FLAG + NATIVE  # every edit needs a record for each of these


def git(*args, **kwargs):
    return subprocess.run(["git", *args], cwd=REPO_DIR, check=True, capture_output=True, text=True, **kwargs).stdout


def swift_files(prefix=""):
    """Tracked Swift files that exist. An edit can delete one, and touching it would bring it back empty."""
    return [f for f in git("ls-files", "-z", "*.swift").split("\0")
            if f and f.startswith(prefix) and not phase0.MANIFEST.match(f) and (REPO_DIR / f).is_file()]


def exclusive():
    """Hold the one checkout and build folder for this process. Released when it exits."""
    STATE.mkdir(parents=True, exist_ok=True)
    handle = open(STATE / "lock", "w")
    try:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        sys.exit(f"another run holds {STATE / 'lock'}; two runs cannot share the checkout")
    return handle


def build_flags(variant):
    return TRAITS + VARIANTS[variant]


def remove(path):
    """Delete a folder and make sure it is gone. A clean build that is not clean proves nothing."""
    if path.exists():
        shutil.rmtree(path)
    if path.exists():
        sys.exit(f"could not remove {path}")


@functools.cache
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
    # Swift Build's log names no source files, so it gives no measure of what was recompiled.
    return {"build_ok": code == 0 and not timed_out, "build_s": secs}


FORBIDDEN_IN_XML = re.compile("[^\\x09\\x0A\\x0D\\x20-\\uD7FF\\uE000-\\uFFFD]")


def read_xunit(path, prefix):
    """Every test case in one xUnit file as (id, status), one entry per case.

    None when the file is missing, cannot be parsed, or does not hold the
    number of cases its suites declare.
    """
    if not path.exists():
        return None
    text = path.read_text(errors="replace")
    try:
        root = ET.fromstring(text)
    except ET.ParseError:
        try:  # captured test output can hold characters XML 1.0 forbids
            root = ET.fromstring(FORBIDDEN_IN_XML.sub("", text))
        except ET.ParseError:
            return None
    cases = []
    for case in root.iter("testcase"):
        if case.find("failure") is not None or case.find("error") is not None:
            status = "fail"
        elif case.find("skipped") is not None:
            status = "skip"
        else:
            status = "pass"
        cases.append((f"{prefix}{case.get('classname')}/{case.get('name')}", status))
    declared = [suite.get("tests") for suite in root.iter("testsuite")]
    if any(d is None or not d.isdigit() for d in declared) or sum(map(int, declared)) != len(cases):
        return None
    return cases


def digest(value):
    return hashlib.sha256(json.dumps(value).encode()).hexdigest()[:16]


def target_of(test_id):
    return test_id.removeprefix("st:").split(".")[0]


def summarise(xml):
    """Every test's outcome from the xUnit files of one run, reduced to what a comparison needs."""
    cases, parsed = [], True
    for path, prefix in zip(phase0.xunit_paths(xml), ("", "st:")):
        found = read_xunit(path, prefix)
        if found is None:
            parsed = False  # both files are written by every run, the second one often empty
        cases += found or []
    cases.sort()
    count = lambda status: sum(1 for _, s in cases if s == status)
    return {"results_parsed": parsed, "tests_run": len(cases),
            "passed": count("pass"), "skipped": count("skip"),
            "failed": sorted({t for t, s in cases if s == "fail"}),
            # Equal exactly when the same cases ran with the same outcomes.
            "outcomes": digest(cases),
            # Per test target, which cases ran, whatever their outcome.
            "roster": {target: digest([t for t, _ in cases if target_of(t) == target])
                       for target in sorted({target_of(t) for t, _ in cases})}}


def test(variant, targets, stem):
    xml = Path(f"{stem}.xml")
    for path in phase0.xunit_paths(xml):
        path.unlink(missing_ok=True)
    cmd = ["swift", "test", "--skip-build", "--parallel", "--num-workers", JOBS, *build_flags(variant),
           "--filter", "^(" + "|".join(targets) + r")\.", "--xunit-output", str(xml)]
    code, secs, timed_out = phase0.logged(cmd, REPO_DIR, Path(f"{stem}.test.log"), TEST_TIMEOUT)
    return {"test_s": secs, "test_rc": code, "test_timed_out": timed_out, **summarise(xml)}


def expected_roster(variant, targets):
    """Which cases the unedited control ran for these test targets, or None if the control cannot say."""
    if not CONTROL.exists():
        return None
    system = "native" if variant == "native" else "swiftbuild"
    for rec in json.loads(CONTROL.read_text()):
        if rec["build_system"] == system and rec.get("complete") and rec.get("config") == configuration()["id"]:
            return {t: rec["roster"].get(t) for t in sorted(targets)}
    return None


def incomplete(rec, expected):
    """Why a run's test results cannot be used as evidence, or None if they can.

    `expected` is the roster the run has to match. A test that fails or
    crashes still has its case in the results file, so a run that is missing
    cases was cut short, however it exited.
    """
    if not rec.get("build_ok"):
        return "the build failed"
    if rec.get("test_timed_out"):
        return "the test run timed out"
    if not rec.get("results_parsed"):
        return "a results file is missing, unreadable or short of the cases it declares"
    if not rec.get("tests_run"):
        return "no test ran"
    if expected is None or rec.get("roster") != expected:
        return "the tests that ran are not the tests the control ran"
    code = rec.get("test_rc")  # not recorded by the first runs of this experiment
    if code is not None and code != (1 if rec["failed"] else 0):
        return "the runner's exit status does not fit its results"
    return None


# --------------------------------------------------------------------------
# Pristine state


def pin():
    # Without this, git would walk up to the enclosing repository and change that instead.
    top = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=REPO_DIR if REPO_DIR.is_dir() else ROOT,
                         capture_output=True, text=True)
    if not REPO_DIR.is_dir() or top.returncode or Path(top.stdout.strip()).resolve() != REPO_DIR.resolve():
        sys.exit(f"{REPO_DIR} is not the root of a git checkout")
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
        if not made_for.exists() or made_for.read_text() != configuration()["id"]:
            sys.exit(f"{snapshot} is missing or was built for another configuration; run `prepare` again")
        # -c clones on APFS, so a snapshot costs seconds and almost no space.
        subprocess.run(["cp", "-Rcp", str(snapshot), str(REPO_DIR / ".build")], check=True)


def write_manifest(timings):
    config = configuration()
    stale = [v for v in VARIANTS if timings.get(v, {}).get("config") != config["id"]]
    if stale:
        sys.exit(f"no pristine build under this configuration for {stale}; run `prepare` for them too")
    xcode = " ".join(phase0.out(["xcodebuild", "-version"]).split())
    MANIFEST.write_text(json.dumps({"configuration": config, "xcode": xcode, "pristine_builds": timings}, indent=1) + "\n")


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
        timings[variant] = {"clean_build_s": cold["build_s"], "null_build_s": null["build_s"],
                            "config": configuration()["id"]}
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
        rec = {"build_system": "native" if variant == "native" else "swiftbuild", "test_targets": targets,
               "config": configuration()["id"]}
        rec.update(build(variant, logs / f"{variant}.build.log"))
        if rec["build_ok"]:
            rec.update(test(variant, targets, logs / variant))
        # The control defines the roster, so it is held to everything else: a full, passing, clean exit.
        rec["complete"] = bool(rec["build_ok"] and rec["results_parsed"] and not rec["test_timed_out"]
                               and rec["test_rc"] == 0 and rec["tests_run"] and not rec["failed"]
                               and sorted(rec["roster"]) == targets) if rec["build_ok"] else False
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
    rec = {"edit": edit["id"], "edit_ref": f"{edit['base']}..{edit['head']}", "strategy": strategy,
           "config": configuration()["id"], "touched_files": 0}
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
                old = json.loads(target.read_text())
                ref = f"{edit['base']}..{edit['head']}"
                if old.get("config") != configuration()["id"] or old.get("edit_ref", ref) != ref:
                    sys.exit(f"{target.name} was recorded for another configuration or edit; rerun it with --force")
                continue
            # Gone before the trial overwrites its logs, so an interrupted rerun leaves a gap, not a mismatch.
            target.unlink(missing_ok=True)
            rec = trial(edit, strategy)
            target.write_text(json.dumps(rec) + "\n")
            print(f"#{edit['id']} {strategy}: build {rec['build_s']}s ok={rec['build_ok']} "
                  f"failed={len(rec.get('failed', []))}/{rec.get('tests_run')}", flush=True)
    restore_sources()


def judge(rec, clean, expected):
    """Compare one trial with its clean reference. Anything incomplete is unknown."""
    if clean is None:
        return "unknown: no clean reference"
    if why := incomplete(clean, expected):
        return f"unknown: the clean reference is incomplete ({why})"
    if why := incomplete(rec, expected):
        return f"unknown: the trial is incomplete ({why})"
    if rec["config"] != clean["config"]:
        return "unknown: the trial and its reference were run under different configurations"
    return "same" if rec["outcomes"] == clean["outcomes"] else "different"


def collect(_args):
    listed = json.loads(EDITS.read_text())
    edits_by_id = {e["id"]: e for e in listed}
    recs = [json.loads(p.read_text()) for p in sorted((STATE / "records").glob("*.json"))]
    for r in recs:
        if r.get("build_ok"):
            # Results are always read from the saved xUnit files. The first runs recorded only
            # failures; later ones recorded a digest, which has to match what the files say now.
            fresh = summarise(STATE / "logs" / str(r["edit"]) / f"{r['strategy']}.xml")
            if r.get("outcomes", fresh["outcomes"]) != fresh["outcomes"]:
                sys.exit(f"the saved results of #{r['edit']} {r['strategy']} are not the ones its record was made from")
            r.update(fresh)
            r.setdefault("test_rc", None)
    by_key = {(r["edit"], r["strategy"]): r for r in recs}
    order = list(STRATEGIES)
    recs.sort(key=lambda r: (list(edits_by_id).index(r["edit"]), order.index(r["strategy"])))
    for r in recs:
        r.pop("build_steps", None)
        variant, _, _, reference = STRATEGIES[r["strategy"]]
        r["judged_against"] = reference
        r["judgement"] = judge(r, by_key.get((r["edit"], reference)),
                               expected_roster(variant, edits_by_id[r["edit"]]["test_targets"]))
        r["same_as_clean"] = {"same": True, "different": False}.get(r["judgement"])
        r["inlinable"] = bool(edits_by_id[r["edit"]]["inlinable_attributes"])
    # Nothing is published unless the matrix is whole and from the configuration the manifest describes.
    missing = [(e["id"], s) for e in listed if e["applies_in_reverse"] for s in MATRIX if (e["id"], s) not in by_key]
    if missing:
        sys.exit(f"the matrix is incomplete, {len(missing)} trials missing: {missing[:8]}")
    manifest = json.loads(MANIFEST.read_text())["configuration"]["id"]
    if {r["config"] for r in recs} != {manifest}:
        sys.exit(f"not every record comes from the configuration in {MANIFEST.name}")
    RESULTS.write_text("".join(json.dumps(r) + "\n" for r in recs))
    print(f"{len(recs)} records -> {RESULTS.relative_to(ROOT)}")


def tally(rows):
    same = sum(r["judgement"] == "same" for r in rows)
    unknown = sum(r["judgement"].startswith("unknown") for r in rows)
    return f"{same} of {len(rows)}" + (f" ({unknown} unknown)" if unknown else "")


def median(values):
    """Median of times recorded to 0.1 s. Shown exactly: an even count can land on a 0.05."""
    values = list(values)
    if not values:
        return "n/a"
    m = statistics.median(values)
    return f"{m:.1f}" if abs(m * 10 - round(m * 10)) < 1e-6 else f"{m:.2f}"


def report(_args):
    recs = [json.loads(line) for line in RESULTS.read_text().splitlines()]
    edits_by_id = {e["id"]: e for e in json.loads(EDITS.read_text())}
    ids = [i for i in edits_by_id if any(r["edit"] == i for r in recs)]
    cell = {(r["edit"], r["strategy"]): r for r in recs}
    times = lambda rows, key: [r[key] for r in rows if key in r]
    print("| strategy | judged against | agrees | edits to a body visible to other modules | other edits | "
          "median build s | max build s | median test s | median Swift files touched |\n|---|---|---|---|---|---|---|---|---|")
    for s in MATRIX:
        rows = [cell[i, s] for i in ids if (i, s) in cell]
        if rows:
            own = STRATEGIES[s][3] == s
            agrees = [f"reference, {len(rows)} trials", "", ""] if own else [
                tally(rows), tally([r for r in rows if r["inlinable"]]), tally([r for r in rows if not r["inlinable"]])]
            print(f"| {s} | {'' if own else STRATEGIES[s][3]} | " + " | ".join(agrees) + f" | {median(times(rows, 'build_s'))} | "
                  f"{max(times(rows, 'build_s'))} | {median(times(rows, 'test_s'))} | "
                  f"{median(times(rows, 'touched_files'))} |")
    swiftbuild = [r for r in recs if r["strategy"] in MAIN + FLAG]
    for name, rows in (("the five flag-free Swift Build strategies", [r for r in recs if r["strategy"] in MAIN]),
                       ("all Swift Build trials", swiftbuild),
                       ("all native trials", [r for r in recs if r["strategy"] in NATIVE])):
        print(f"\nMedian test run, {name} ({len(times(rows, 'test_s'))} trials): {median(times(rows, 'test_s'))} s")
    unknown = sum(r["judgement"].startswith("unknown") for r in recs)
    print(f"\nUnknown judgements: {unknown} of {len(recs)}. Exit status recorded: "
          f"{sum(r.get('test_rc') is not None for r in recs)} of {len(recs)}.")
    for a, b in (("touch-dependents", "clean"), ("incremental", "clean")):
        both = lambda s: [cell[i, s]["build_s"] + cell[i, s]["test_s"] for i in ids if "test_s" in cell[i, s]]
        print(f"Median build plus test: {a} {median(both(a))} s, {b} {median(both(b))} s")

    def shown(r):
        if r is None:
            return ""
        if not r["build_ok"]:
            return "build failed"
        word = {"same": "same", "different": "DIFFERENT"}.get(r["judgement"], "unknown")
        return f"{word} ({len(r['failed'])} of {r['tests_run']} failed, {r['build_s']} s)"

    for title, strategies, reference in (
            ("", [s for s in MAIN if s != "clean"] + ["no-incremental-imports-clean"], "clean"),
            ("flag ", ["no-incremental-imports"], "no-incremental-imports-clean"),
            ("native ", ["native-incremental"], "native-clean")):
        print(f"\n| edit | body visible to other modules | {title}clean: failed of run | "
              + " | ".join(strategies) + " |\n|---|---|---|" + "---|" * len(strategies))
        for i in ids:
            clean = cell.get((i, reference))
            if clean and clean["build_ok"]:
                print(f"| #{i} | {', '.join(edits_by_id[i]['inlinable_attributes']) or 'no'} | "
                      f"{len(clean['failed'])} of {clean['tests_run']} ({clean['build_s']} s) | "
                      + " | ".join(shown(cell.get((i, s))) for s in strategies) + " |")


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
    held = exclusive() if args.command in ("edits", "prepare", "control", "run") else None
    args.fn(args)
    del held


if __name__ == "__main__":
    main()
