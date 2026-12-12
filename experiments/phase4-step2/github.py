#!/usr/bin/env python3
"""Step 2 of Phase 4: keeps what the runs on GitHub left, and judges B8 and measures B9 of ACCEPTANCE.md.

    python3 experiments/phase4-step2/github.py fetch <trial> <pull request> <run id> <attempt> [--repo <owner/name>]
    python3 experiments/phase4-step2/github.py keep <trial>
    python3 experiments/phase4-step2/github.py check <trial> [--folder <kept folder>] [--out <folder>]
                                                            [--telltale <file>]

`fetch` reads, through `gh`, what one attempt of a run left, into .work/phase4-step2/github/<trial>/pr<N>/attempt<A>/:
the attempt's record (run.json), its jobs and their steps (jobs.json), the run's artifacts (artifacts.json, and their
files under artifacts/<name>/), the job's log with a timestamp on every line (job.log), the pull request's comments as
they are at that moment (comments.json), and the base branch's .github/telltale.json at the commit the run used
(configuration.json, from this checkout's git if it has that commit, and from GitHub if not). It changes nothing on
GitHub. `gh run download` gives the artifacts of the run's latest attempt, so it first sees that the latest attempt is
the one asked for and that it has ended, and again after the download; if not, it says so, ends with 1 and writes no
folder. A folder that is there already is not written over. The repository is the one this checkout's `origin` names,
or --repo. It is the one command that uses the network. The trial's folder also holds trial.json, written by hand: the
trial's two pull requests ("pullRequests"), the step's own ("ownPullRequest"), and a line on the runs of this machine
("local"), which are in local/run<K>/ beside it, with what `telltale fail-before` wrote there (fail-before.json,
fail-before-times.json, status.txt).

`keep` makes experiments/phase4-step2/github/<trial>/ from that folder, with no network: trial.json; for each attempt
run.json, job.json and artifacts.json trimmed to the fields that are read (no account, no avatar, no address of
e-mail), every file of the artifacts as it is, comments.json with each comment's id, author's login, times and the name
of a file comment-<id>.md that holds its body byte for byte, configuration.json as it is, and log-lines.txt: the lines
of the job's log that `check` reads or a report quotes, each as it is, with its timestamp (LOG_LINES). For each run of
this machine, its three files. It stops with 1, and leaves no folder, if anything it would keep holds a path of this
machine, an address of e-mail or what looks like a token.

`check` reads only the kept folder (or --folder) and runs telltale receipt (this checkout's .build/debug/telltale, or
--telltale). It writes runs/b8-<trial>.json and runs/b9-<trial>.json under experiments/phase4-step2/ (or --out) and
prints a summary. Which of the two pull requests is B8's is read from the configuration each of their runs used: the one
whose configuration names fail-before alone is B8's, the one that names both, or no checks, is the other. Anything it
cannot read is unknown, and unknown is never pass. It ends with 0 only if every bullet of B8 is pass for both attempts,
B9's parts of all four jobs sum to each job's time to within five seconds, 4 of 4, and nothing it measures is unknown;
with 1 otherwise.

B8, for each attempt of the pull request of fail-before alone:
    a  the mutation tool's steps were not run. GitHub's record of the job's steps lists the setup as one step and not
       the steps inside it, so this is read from the log: the setup's "Look for the mutation tool in the cache" and
       "Build the mutation tool" do not start or end skipped, no line names a cache of the mutation tool, and the setup
       says "The mutation tool was not asked for, and is not set up." The same is recorded for the other pull request.
    b  the artifacts hold fail-before.json and receipt/ (receipt.md, receipt.json, receipt.sarif) and no mutants.json.
    c  the pull request has one comment, by github-actions[bot]; the receipt.md that telltale receipt --fail-before makes
       here of the run's fail-before.json is byte for byte the artifact's; and the comment's body is byte for byte what
       action/comment.sh of this checkout posts from that receipt.md, for the run's head commit and the base commit the
       run's log names, run with a stand-in for gh that answers that the pull request has no comment. For the other
       pull request the same, with --mutants.
    d  fail-before.json is the same bytes in every pair of the six files: the two pull requests' of each attempt, the
       local runs', and each of the four against each local one. Each pair is given with its two sha256, and where two
       differ, what differs, read from the JSON. An attempt's d is pass only if every pair with a file of that attempt
       in it, and the two local files with each other, are the same.
B9, for each of the four jobs: the job's time and each step's, from GitHub's record of the steps (to the second); the
setup's inner steps from the log's start-action and end-action lines, each from the one line's timestamp to the other's
(duration_ms is given beside it), summed as the toolchain, the mutation tool, telltale and the setup's other steps;
within the checks step, from the log's timestamps, its start (its "Run" line) to the line of telltale mutants, from
there to "telltale fail-before ended", from there to "The receipt is made.", and from there to the next step's "Run"
line; the times file's parts summed by name, its whole, and the whole less the log's time of fail-before; the comment
step; the rest, the sum of the recorded times of every other step; and the sum of the setup, the checks, the comment and
the rest against the job's time.

The step's own pull request is recorded apart, in b8-<trial>.json, with no verdict: its warnings, what its setup did,
each check's status as its log gives it, the results in its outputs, whether it kept times, and its times.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STEP = ROOT / "experiments" / "phase4-step2"
RAW = ROOT / ".work" / "phase4-step2" / "github"
KEPT = STEP / "github"
RUNS = STEP / "runs"
TELLTALE = ROOT / ".build" / "debug" / "telltale"
COMMENT_SH = ROOT / "action" / "comment.sh"

SETUP_STEP = "Set up, from the base branch"
CHECKS_STEP = "Run the checks the configuration names and make the receipt"
COMMENT_STEP = "Post the receipt on the pull request"
MUTATOR_STEPS = ("Look for the mutation tool in the cache", "Build the mutation tool")
NOT_ASKED = "The mutation tool was not asked for, and is not set up."
BOT = "github-actions[bot]"
MARKER = "<!-- telltale-receipt -->"
INNER_GROUPS = {
    "toolchain": ("Look for the Swift toolchain in the cache", "Install the Swift toolchain",
                  "Use that toolchain in every step that follows", "Say which toolchain this is"),
    "mutation tool": MUTATOR_STEPS,
    "telltale": ("Say what telltale is built from", "Look for telltale in the cache", "Build telltale"),
}

# The lines of a job's log that are kept: each is matched on what follows the timestamp.
LOG_LINES = [
    r"##\[(start|end)-action ",
    r"##\[group\]Run ",
    r"##\[(warning|error|notice)\]",
    r"  ref: ",
    r"telltale (mutants|fail-before) (ended with status|was not run|wrote no|could not be run)",
    r"The receipt (is made|could not be made)",
    r"The configuration (names|could not be read|is not a file)",
    r"mutants is among the checks",
    r"The mutation tool (is set up|was not asked for)",
    r"Made in this run: ",
    r"telltale is (from|built in this step)",
    r"At [0-9a-f]{40}, telltale is built from:",
    r"Chosen: ",
    r"Apple Swift version ",
    r"Xcode \d",
    r"Cache (hit for|restored|not found|saved|Size|hit occurred)",
    r"Failed to (save|restore)",
    r"(Made|Changed|Removed) comment ",
    r"With the provided path, there will be ",
    r"No files were found with the provided path",
    r"Artifact .* has been successfully uploaded",
    r"Post job cleanup\.",
    r"Cleaning up orphan processes",
]
LOG_LINE = re.compile(r"^(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(?:\.(\d+))?Z (.*)$")
KEPT_LINE = re.compile("|".join(f"(?:{one})" for one in LOG_LINES))

# What may not be kept: a path of this machine, an address of e-mail, a token. GitHub's runner's paths may.
PRIVATE = [re.compile(one) for one in (
    r"/Users/(?!runner/)", r"/Volumes/", r"/private/", r"/var/folders", r"/home/(?!runner/)",
    r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[a-z]{2,}", r"gh[pousr]_[A-Za-z0-9]{20,}",
    r"github_pat_[A-Za-z0-9_]{20,}")]


def dump(data):
    return json.dumps(data, indent=1, ensure_ascii=False) + "\n"


def sha256(data):
    return hashlib.sha256(data).hexdigest()


TIME = re.compile(r"^(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(?:\.(\d+))?Z")


def when(text):
    """The time a text starts with: one of GitHub's records (to the second) or a log line's (to a tenth of a
    microsecond, read to the microsecond)."""
    found = TIME.match(text) if isinstance(text, str) else None
    if not found:
        raise ValueError(text)
    fraction = (found.group(2) or "0")[:6].ljust(6, "0")
    return datetime.datetime.fromisoformat(found.group(1)).replace(microsecond=int(fraction))


def seconds(start, end):
    return round((end - start).total_seconds(), 3)


# ------------------------------------------------------------------------------------------------------------ fetch


def default_repository():
    url = subprocess.run(["git", "-C", str(ROOT), "remote", "get-url", "origin"], capture_output=True,
                         text=True).stdout.strip()
    found = re.search(r"github\.com[:/]([^/]+/[^/]+?)(?:\.git)?/?$", url)
    return found.group(1) if found else None


def gh(*args):
    done = subprocess.run(["gh", *args], capture_output=True)
    if done.returncode != 0:
        raise SystemExit(f"gh {' '.join(args[:3])} … ended with {done.returncode}: "
                         f"{done.stderr.decode(errors='replace').strip()[:300]}")
    return done.stdout


def latest_attempt(repository, run):
    record = json.loads(gh("api", f"repos/{repository}/actions/runs/{run}"))
    return record["run_attempt"], record["status"]


def base_commit_of(log_text):
    found = re.findall(r"The base of the pull request is ([0-9a-f]{40})\.", log_text)
    return found[-1] if found else None


def configuration_at(commit, repository=None):
    """The base branch's .github/telltale.json at the commit, and where it was read: this checkout's git, or GitHub."""
    done = subprocess.run(["git", "-C", str(ROOT), "show", f"{commit}:.github/telltale.json"], capture_output=True)
    if done.returncode == 0:
        return done.stdout, f"git show {commit}:.github/telltale.json, in this checkout"
    if repository:
        data = gh("api", "-H", "Accept: application/vnd.github.raw",
                  f"repos/{repository}/contents/.github/telltale.json?ref={commit}")
        return data, f"GitHub's contents of .github/telltale.json at {commit}"
    return None, None


def fetch(trial, number, run, attempt, repository):
    repository = repository or default_repository()
    if not repository:
        print("No repository: this checkout's origin is not on GitHub. Give --repo <owner/name>.")
        return 1
    folder = RAW / trial / f"pr{number}" / f"attempt{attempt}"
    if folder.exists():
        print(f"{folder.relative_to(ROOT)} is there already; it is not written over.")
        return 1
    latest, status = latest_attempt(repository, run)
    if latest != attempt or status != "completed":
        print(f"Run {run}'s latest attempt is {latest}, {status}: gh run download would give its artifacts, and "
              f"attempt {attempt} is asked for, which has to be the latest and to have ended. Nothing is written.")
        return 1
    partial = folder.parent / f".attempt{attempt}.partial"
    shutil.rmtree(partial, ignore_errors=True)
    partial.mkdir(parents=True)
    try:
        api = f"repos/{repository}/actions/runs/{run}"
        record = gh("api", f"{api}/attempts/{attempt}")
        if not any(one.get("number") == number for one in json.loads(record).get("pull_requests", [])):
            print(f"Attempt {attempt} of run {run} does not name pull request {number}. Nothing is written.")
            return 1
        (partial / "run.json").write_bytes(record)
        (partial / "jobs.json").write_bytes(gh("api", f"{api}/attempts/{attempt}/jobs"))
        (partial / "artifacts.json").write_bytes(gh("api", f"{api}/artifacts"))
        gh("run", "download", str(run), "-R", repository, "-D", str(partial / "artifacts"))
        jobs = json.loads((partial / "jobs.json").read_bytes())["jobs"]
        if len(jobs) != 1:
            print(f"Attempt {attempt} of run {run} has {len(jobs)} jobs, where the workflow has one. Nothing is written.")
            return 1
        (partial / "job.log").write_bytes(gh("api", f"repos/{repository}/actions/jobs/{jobs[0]['id']}/logs"))
        comments = gh("api", "-H", "Accept: application/vnd.github.full+json",
                      f"repos/{repository}/issues/{number}/comments?per_page=100")
        if len(json.loads(comments)) >= 100:
            print(f"Pull request {number} has 100 comments or more, more than one page. Nothing is written.")
            return 1
        (partial / "comments.json").write_bytes(comments)
        base = base_commit_of((partial / "job.log").read_text(encoding="utf-8-sig", errors="replace"))
        if base:
            data, source = configuration_at(base, repository)
            (partial / "configuration.json").write_bytes(data)
            (partial / "configuration-from.txt").write_text(source + "\n")
        latest, status = latest_attempt(repository, run)
        if latest != attempt:
            print(f"Run {run} has an attempt {latest} now, started while this one was read: the artifacts downloaded "
                  f"may be of it. Nothing is written.")
            return 1
        partial.rename(folder)
    finally:
        shutil.rmtree(partial, ignore_errors=True)
    summary = json.loads((folder / "run.json").read_bytes())
    job = json.loads((folder / "jobs.json").read_bytes())["jobs"][0]
    files = sorted(str(one.relative_to(folder / "artifacts")) for one in (folder / "artifacts").rglob("*")
                   if one.is_file())
    print(f"Kept attempt {summary['run_attempt']} of run {summary['id']}, {summary['status']} "
          f"{summary['conclusion']}, head {summary['head_sha'][:9]}: job {job['started_at']} to {job['completed_at']}, "
          f"{len(json.loads((folder / 'comments.json').read_bytes()))} comments, artifacts {files}, "
          f"in {folder.relative_to(ROOT)}.")
    return 0


# ------------------------------------------------------------------------------------------------------------- keep


def trimmed_run(record):
    keys = ("id", "name", "path", "event", "status", "conclusion", "run_number", "run_attempt", "head_branch",
            "head_sha", "created_at", "run_started_at", "updated_at")
    kept = {key: record.get(key) for key in keys}
    kept["pull_requests"] = [{"number": one["number"],
                              "base": {"ref": one["base"]["ref"], "sha": one["base"]["sha"]},
                              "head": {"ref": one["head"]["ref"], "sha": one["head"]["sha"]}}
                             for one in record.get("pull_requests", [])]
    return kept


def trimmed_jobs(record):
    keys = ("id", "run_id", "run_attempt", "name", "workflow_name", "status", "conclusion", "created_at", "started_at",
            "completed_at", "head_sha", "labels")
    steps = ("number", "name", "status", "conclusion", "started_at", "completed_at")
    return {"total_count": record.get("total_count"),
            "jobs": [dict({key: job.get(key) for key in keys},
                          steps=[{key: step.get(key) for key in steps} for step in job.get("steps", [])])
                     for job in record.get("jobs", [])]}


def trimmed_artifacts(record):
    keys = ("id", "name", "size_in_bytes", "digest", "created_at", "expired")
    return {"total_count": record.get("total_count"),
            "artifacts": [dict({key: one.get(key) for key in keys},
                               workflow_run={key: one.get("workflow_run", {}).get(key)
                                             for key in ("id", "head_branch", "head_sha")})
                          for one in record.get("artifacts", [])]}


def kept_log_lines(text):
    lines = []
    for line in text.lstrip("\ufeff").splitlines():
        found = LOG_LINE.match(line)
        if found and KEPT_LINE.match(found.group(3)):
            lines.append(line)
    return "".join(line + "\n" for line in lines)


def keep_attempt(source, target):
    target.mkdir(parents=True)
    (target / "run.json").write_text(dump(trimmed_run(json.loads((source / "run.json").read_bytes()))))
    (target / "job.json").write_text(dump(trimmed_jobs(json.loads((source / "jobs.json").read_bytes()))))
    (target / "artifacts.json").write_text(dump(trimmed_artifacts(json.loads((source / "artifacts.json").read_bytes()))))
    if (source / "artifacts").is_dir():
        shutil.copytree(source / "artifacts", target / "artifacts")
    comments = []
    for one in json.loads((source / "comments.json").read_bytes()):
        name = f"comment-{one['id']}.md"
        (target / name).write_bytes(one["body"].encode("utf-8"))
        comments.append({"id": one["id"], "login": one["user"]["login"],
                         "pull request": int(one["issue_url"].rsplit("/", 1)[1]),
                         "created_at": one["created_at"], "updated_at": one["updated_at"], "body": name})
    (target / "comments.json").write_text(dump(comments))
    log = (source / "job.log").read_text(encoding="utf-8-sig")
    (target / "log-lines.txt").write_text(kept_log_lines(log))
    if (source / "configuration.json").is_file():
        data = (source / "configuration.json").read_bytes()
        where = (source / "configuration-from.txt").read_text().strip()
    else:
        base = base_commit_of(log)
        data, where = configuration_at(base) if base else (None, None)
    if data is not None:
        (target / "configuration.json").write_bytes(data)
        (target / "configuration-from.txt").write_text(where + "\n")


def private_hits(folder):
    hits = []
    for path in sorted(folder.rglob("*")):
        if path.is_file():
            text = path.read_bytes().decode("utf-8", errors="replace")
            for pattern in PRIVATE:
                for found in pattern.finditer(text):
                    if found.group(0) == BOT or found.group(0).endswith("[bot]"):
                        continue
                    hits.append(f"{path.relative_to(folder)}: {found.group(0)[:60]!r}")
    return hits


def keep(trial):
    source, target = RAW / trial, KEPT / trial
    if not (source / "trial.json").is_file():
        print(f"{(source / 'trial.json').relative_to(ROOT)} is not there: it says which pull requests are the trial's.")
        return 1
    partial = target.parent / f".{trial}.partial"
    shutil.rmtree(partial, ignore_errors=True)
    partial.mkdir(parents=True)
    try:
        shutil.copy(source / "trial.json", partial / "trial.json")
        for pull in sorted(source.glob("pr*")):
            for attempt in sorted(pull.glob("attempt*")):
                keep_attempt(attempt, partial / pull.name / attempt.name)
        for run in sorted((source / "local").glob("run*")):
            (partial / "local" / run.name).mkdir(parents=True)
            for name in ("fail-before.json", "fail-before-times.json", "status.txt"):
                if (run / name).is_file():
                    shutil.copy(run / name, partial / "local" / run.name / name)
        hits = private_hits(partial)
        if hits:
            print("Not kept: what would be kept holds what may not be:")
            for hit in hits:
                print("  " + hit)
            return 1
        shutil.rmtree(target, ignore_errors=True)
        partial.rename(target)
    finally:
        shutil.rmtree(partial, ignore_errors=True)
    files = [one for one in target.rglob("*") if one.is_file()]
    print(f"Kept {len(files)} files, {sum(one.stat().st_size for one in files)} bytes, in {target.relative_to(ROOT)}.")
    return 0


# ------------------------------------------------------------------------------------------------------------ check


class Unknowns:
    def __init__(self):
        self.items = []

    def add(self, what):
        self.items.append(what)
        return None


def read_json(path, unknowns, what):
    try:
        return json.loads(Path(path).read_bytes())
    except (OSError, ValueError) as error:
        return unknowns.add(f"{what}: {Path(path).name} cannot be read ({type(error).__name__})")


class Attempt:
    """One attempt's kept files, read."""

    def __init__(self, folder, number, attempt, unknowns):
        self.folder, self.number, self.attempt, self.u = folder, number, attempt, unknowns
        self.name = f"pull request {number}, attempt {attempt}"
        self.run = read_json(folder / "run.json", unknowns, self.name) or {}
        jobs = (read_json(folder / "job.json", unknowns, self.name) or {}).get("jobs", [])
        self.job = jobs[0] if len(jobs) == 1 else unknowns.add(f"{self.name}: {len(jobs)} jobs in job.json, not one")
        self.artifact_names = [one["name"] for one in
                               (read_json(folder / "artifacts.json", unknowns, self.name) or {}).get("artifacts", [])]
        self.comments = read_json(folder / "comments.json", unknowns, self.name)
        self.lines = []
        try:
            for line in (folder / "log-lines.txt").read_text().splitlines():
                found = LOG_LINE.match(line)
                if found:
                    self.lines.append((when(line), found.group(3)))
        except OSError:
            unknowns.add(f"{self.name}: log-lines.txt cannot be read")
        try:
            self.configuration = json.loads((folder / "configuration.json").read_bytes())
        except (OSError, ValueError):
            self.configuration = None
        self.artifacts = folder / "artifacts"
        self.files = (sorted(str(one.relative_to(self.artifacts)) for one in self.artifacts.rglob("*") if one.is_file())
                      if self.artifacts.is_dir() else None)

    def identity(self):
        """What says that the files are of this attempt of this pull request. One that does not hold is unknown."""
        if hasattr(self, "holds"):
            return self.holds
        self.holds = holds = {
            "run.json is of this attempt": self.run.get("run_attempt") == self.attempt,
            "run.json's run has ended": self.run.get("status") == "completed",
            "run.json names this pull request": any(one["number"] == self.number
                                                    for one in self.run.get("pull_requests", [])),
            "job.json's job is of this attempt": bool(self.job) and self.job.get("run_attempt") == self.attempt
                                                 and self.job.get("run_id") == self.run.get("id"),
        }
        for what, held in holds.items():
            if not held:
                self.u.add(f"{self.name}: not so that {what}")
        return holds

    def texts(self, pattern):
        return [(at, text) for at, text in self.lines if re.match(pattern, text)]

    def first(self, pattern):
        found = self.texts(pattern)
        return found[0] if found else (None, None)

    def base_commit(self):
        for at, text in self.lines:
            found = re.search(r"The base of the pull request is ([0-9a-f]{40})\.", text)
            if found:
                return found.group(1)
        return None

    def base_branch(self):
        for one in self.run.get("pull_requests", []):
            if one["number"] == self.number:
                return one["base"]["ref"], one["base"]["sha"]
        return None, None

    def step(self, name):
        if not self.job:
            return None
        found = [one for one in self.job.get("steps", []) if one.get("name") == name]
        return found[0] if len(found) == 1 else None

    def actions(self, prefix="setup."):
        """The composite action's inner steps, from the log's start-action and end-action lines."""
        starts, ends = {}, {}
        for at, text in self.lines:
            found = re.match(r"##\[start-action display=(.*);id=([^;\]]+)\]$", text)
            if found and found.group(2).startswith(prefix):
                starts[found.group(2)] = (at, found.group(1))
            found = re.match(r"##\[end-action id=([^;\]]+);outcome=([^;\]]*);conclusion=([^;\]]*);duration_ms=(\d+)\]$",
                             text)
            if found and found.group(1).startswith(prefix):
                ends[found.group(1)] = (at, found.group(2), found.group(3), int(found.group(4)))
        actions = []
        for key, (start, display) in starts.items():
            end = ends.get(key)
            actions.append({"name": display, "id": key, "started": start.isoformat(),
                            "ended": end[0].isoformat() if end else None, "outcome": end[1] if end else None,
                            "seconds": seconds(start, end[0]) if end else None,
                            "duration_ms": end[3] if end else None})
        return actions


def steps_seconds(step):
    try:
        return seconds(when(step["started_at"]), when(step["completed_at"]))
    except (KeyError, TypeError, ValueError):
        return None


def checks_named(configuration):
    if not isinstance(configuration, dict):
        return None
    checks = configuration.get("checks", ["mutants", "fail-before"])
    return sorted(checks) if isinstance(checks, list) else None


# B8 ---------------------------------------------------------------------------------------------------------------


def mutation_tool_steps(attempt):
    actions = attempt.actions()
    record = {"read from": "the job's log (log-lines.txt), its start-action and end-action lines of the setup and "
                           "what the setup prints: GitHub's record of the job's steps lists the setup as the one step "
                           f"'{SETUP_STEP}', and not the steps inside it"}
    if not actions:
        record["verdict"] = "unknown"
        record["why"] = "the log has no start-action line of the setup"
        return record
    steps = {}
    for name in MUTATOR_STEPS:
        found = [one for one in actions if one["name"] == name]
        steps[name] = ("did not start" if not found else
                       ", ".join(f"started, ended {one['outcome']}" if one["outcome"] else "started, no end"
                                 for one in found))
    not_run = all(value == "did not start" or value == "started, ended skipped" for value in steps.values())
    says = [text for at, text in attempt.lines if text == NOT_ASKED]
    caches = [text for at, text in attempt.lines if text.startswith("Cache ") and "swift-mutator" in text]
    record.update({"the setup's steps of the mutation tool": steps,
                   "the setup says": says[0] if says else None,
                   "lines that name a cache of the mutation tool": caches,
                   "made in this run": next((text for at, text in attempt.lines if text.startswith("Made in this run")),
                                            None)})
    if any("no end" in value for value in steps.values()):
        record["verdict"] = "unknown"
        record["why"] = "a step of the mutation tool starts in the log and does not end there"
    else:
        record["verdict"] = "pass" if not_run and says and not caches else "fail"
    return record


def as_comparison(record):
    """A bullet's record for the other pull request, which is not judged: its verdict is said as what it would be."""
    record = dict(record)
    if "verdict" in record:
        record["as the bullet would judge it, which is no verdict here"] = record.pop("verdict")
    return record


RECEIPT_FILES = ("telltale-receipt/fail-before.json", "telltale-receipt/receipt/receipt.md",
                 "telltale-receipt/receipt/receipt.json", "telltale-receipt/receipt/receipt.sarif")


def kept_outputs(attempt, mutants_expected):
    record = {"read from": "the files of the artifacts as downloaded (artifacts/), and artifacts.json's names"}
    if attempt.files is None:
        record["verdict"] = "unknown"
        record["why"] = "the attempt has no artifacts folder"
        return record
    mutants = [one for one in attempt.files if Path(one).name == "mutants.json"]
    missing = [one for one in RECEIPT_FILES if one not in attempt.files]
    record.update({"artifacts named": attempt.artifact_names, "files": attempt.files,
                   "missing of fail-before.json and the receipt": missing, "mutants.json": mutants})
    if "telltale-receipt" not in attempt.artifact_names:
        record["verdict"] = "fail"
    elif mutants_expected:
        record["verdict"] = "pass" if not missing and mutants else "fail"
    else:
        record["verdict"] = "pass" if not missing and not mutants else "fail"
    return record


FAKE_GH = """#!/bin/bash
# A stand-in for gh api, for comment.sh: the pull request has no comment, and a comment that is made is copied.
method=GET body=
while [ $# -gt 0 ]; do
  case $1 in
    --method) method=$2; shift 2 ;;
    -F) body=${2#body=@}; shift 2 ;;
    *) shift ;;
  esac
done
case $method in
  GET) exit 0 ;;
  POST) cp "$body" "$FAKE_GH_BODY"; echo "Made comment 1" ;;
  *) echo "the stand-in for gh takes no $method" >&2; exit 1 ;;
esac
"""


def receipt_made_here(telltale, attempt, scratch, with_mutants):
    out = scratch / "receipt"
    arguments = [str(telltale), "receipt", "--fail-before", str(attempt.artifacts / RECEIPT_FILES[0])]
    if with_mutants:
        arguments += ["--mutants", str(attempt.artifacts / "telltale-receipt" / "mutants.json")]
    arguments += ["--out-dir", str(out)]
    done = subprocess.run(arguments, capture_output=True)
    if done.returncode != 0 or not (out / "receipt.md").is_file():
        return None, f"telltale receipt ended with {done.returncode}: {done.stderr.decode(errors='replace')[:200]}"
    return out, " ".join(["telltale receipt --fail-before <the artifact's fail-before.json>"]
                         + (["--mutants <the artifact's mutants.json>"] if with_mutants else [])
                         + ["--out-dir <a temporary folder>"])


def body_of_comment_sh(receipt, number, head, tool, scratch):
    (scratch / "bin").mkdir(parents=True)
    (scratch / "tmp").mkdir()
    (scratch / "bin" / "gh").write_text(FAKE_GH)
    (scratch / "bin" / "gh").chmod(0o755)
    body = scratch / "body.md"
    env = dict(os.environ, PATH=f"{scratch / 'bin'}:{os.environ['PATH']}", FAKE_GH_BODY=str(body),
               TMPDIR=str(scratch / "tmp"))
    env.pop("TELLTALE_COMMENT_AUTHOR", None)
    done = subprocess.run(["bash", str(COMMENT_SH), "the/repository", str(number), str(receipt), head, tool],
                          capture_output=True, env=env, cwd=scratch)
    if done.returncode != 0 or not body.is_file():
        return None
    return body.read_bytes()


def the_comment(attempt, telltale, with_mutants):
    record = {"read from": "comments.json and the comment's body file, the artifact's receipt/receipt.md and "
                          "fail-before.json, run.json's head commit and the log's line that names the base commit"}
    comments = attempt.comments
    if comments is None:
        record.update(verdict="unknown", why="comments.json cannot be read")
        return record
    record["comments"] = [{key: one[key] for key in ("id", "login", "created_at", "updated_at")} for one in comments]
    record["what the log of the comment step says, not judged"] = [
        f"{at.isoformat()}Z {text}" for at, text in attempt.texts(r"(Made|Changed|Removed) comment ")]
    head, tool = attempt.run.get("head_sha"), attempt.base_commit()
    with tempfile.TemporaryDirectory(prefix="telltale-github-") as scratch:
        scratch = Path(scratch)
        if not Path(telltale).is_file() or attempt.files is None or RECEIPT_FILES[0] not in attempt.files:
            record.update(verdict="unknown", why="no telltale to make the receipt with, or no fail-before.json")
            return record
        made, how = receipt_made_here(telltale, attempt, scratch, with_mutants)
        if made is None:
            record.update(verdict="unknown", why=how)
            return record
        ours = (made / "receipt.md").read_bytes()
        theirs_path = attempt.artifacts / RECEIPT_FILES[1]
        theirs = theirs_path.read_bytes() if theirs_path.is_file() else None
        record["receipt.md"] = {
            "compared": f"receipt.md made here ({how}) with the artifact's telltale-receipt/receipt/receipt.md",
            "made here sha256": sha256(ours), "artifact's sha256": sha256(theirs) if theirs is not None else None,
            "same bytes": ours == theirs}
        others = {}
        for name in ("receipt.json", "receipt.sarif"):
            path = attempt.artifacts / "telltale-receipt" / "receipt" / name
            others[name] = path.is_file() and path.read_bytes() == (made / name).read_bytes()
        record["beside it, not judged: receipt.json and receipt.sarif the same bytes as made here"] = others
        if not head or not tool:
            record.update(verdict="unknown", why="no head commit in run.json, or no base commit in the log")
            return record
        expected = body_of_comment_sh(made / "receipt.md", attempt.number, head, tool, scratch / "comment")
        if expected is None:
            record.update(verdict="unknown", why="action/comment.sh did not make a body")
            return record
        if len(comments) != 1:
            record.update(verdict="fail", why=f"{len(comments)} comments on the pull request, where one is expected")
            return record
        try:
            given = (attempt.folder / comments[0]["body"]).read_bytes()
        except OSError:
            record.update(verdict="unknown", why="the comment's body file cannot be read")
            return record
        record["body"] = {
            "compared": f"the comment's body ({comments[0]['body']}) with what action/comment.sh of this checkout "
                        f"posts from the receipt.md made here, for pull request {attempt.number}, head {head} and the "
                        f"tool's commit {tool} (the base commit the log names), against a stand-in for gh that "
                        f"answers that the pull request has no comment",
            "comment.sh's sha256": sha256(COMMENT_SH.read_bytes()),
            "given sha256": sha256(given), "expected sha256": sha256(expected), "same bytes": given == expected}
        if given != expected:
            a, b = given.split(b"\n"), expected.split(b"\n")
            at = next((i for i in range(max(len(a), len(b))) if i >= len(a) or i >= len(b) or a[i] != b[i]), None)
            record["body"]["first line that differs"] = {
                "line": at + 1, "given": a[at].decode(errors="replace") if at < len(a) else None,
                "expected": b[at].decode(errors="replace") if at < len(b) else None}
        by_bot = comments[0]["login"] == BOT
        record["by " + BOT] = by_bot
        record["verdict"] = "pass" if by_bot and ours == theirs and given == expected else "fail"
    return record


def differences(a, b, path=""):
    if isinstance(a, dict) and isinstance(b, dict):
        found = []
        for key in sorted(set(a) | set(b)):
            where = f"{path}.{key}" if path else key
            if key not in a or key not in b:
                found.append({"key": where, "first": a.get(key, "(no such key)"), "second": b.get(key, "(no such key)")})
            else:
                found += differences(a[key], b[key], where)
        return found
    return [] if a == b else [{"key": path, "first": a, "second": b}]


def same_files(files, unknowns):
    """Every pair of the named fail-before.json files: their sha256, and what differs."""
    data = {}
    for name, path in files.items():
        try:
            data[name] = Path(path).read_bytes()
        except OSError:
            unknowns.add(f"B8 d: {name}'s fail-before.json cannot be read")
    names = list(files)
    pairs = []
    for i, first in enumerate(names):
        for second in names[i + 1:]:
            if first not in data or second not in data:
                pairs.append({"first": first, "second": second, "same bytes": None})
                continue
            one = {"first": first, "second": second, "first sha256": sha256(data[first]),
                   "second sha256": sha256(data[second]), "same bytes": data[first] == data[second]}
            if not one["same bytes"]:
                try:
                    one["what differs"] = differences(json.loads(data[first]), json.loads(data[second]))
                except ValueError:
                    one["what differs"] = "one of the two is not JSON"
            pairs.append(one)
    return pairs


# B9 ---------------------------------------------------------------------------------------------------------------


def job_times(attempt, unknowns):
    name = attempt.name
    record = {"read from": "GitHub's record of the job's steps (job.json, to the second), the log's timestamps "
                           "(log-lines.txt) and the run's times file"}
    job = attempt.job
    if not job:
        unknowns.add(f"B9 {name}: no job")
        return record
    try:
        start, end = when(job["started_at"]), when(job["completed_at"])
    except (KeyError, TypeError, ValueError):
        unknowns.add(f"B9 {name}: the job's start or end")
        return record
    record["job"] = {"started": job["started_at"], "completed": job["completed_at"], "seconds": seconds(start, end)}
    record["steps"] = [{"number": one["number"], "name": one["name"], "conclusion": one["conclusion"],
                        "started": one["started_at"], "completed": one["completed_at"], "seconds": steps_seconds(one)}
                       for one in job.get("steps", [])]
    picked = {}
    for key, title in (("setup", SETUP_STEP), ("checks", CHECKS_STEP), ("comment", COMMENT_STEP)):
        step = attempt.step(title)
        picked[key] = steps_seconds(step) if step else None
        if picked[key] is None:
            unknowns.add(f"B9 {name}: the step '{title}'")
    rest = [one for one in record["steps"] if one["name"] not in (SETUP_STEP, CHECKS_STEP, COMMENT_STEP)]
    if any(one["seconds"] is None for one in rest):
        unknowns.add(f"B9 {name}: a step's start or end")
    rest_seconds = None if any(one["seconds"] is None for one in rest) else round(sum(one["seconds"] for one in rest), 3)

    # The setup, and its inner steps from the log.
    actions = attempt.actions()
    setup = {"seconds, from the steps' record": picked["setup"]}
    setup_start = attempt.first(r"##\[group\]Run \./base/action/setup")[0]
    if actions and setup_start:
        ends = attempt.texts(r"##\[end-action id=setup\.")
        setup_end = ends[-1][0] if ends else None
        setup["log"] = {"from": "the line '##[group]Run ./base/action/setup' to the last end-action line of the setup",
                        "seconds": seconds(setup_start, setup_end) if setup_end else None}
        setup["inner steps, each from its start-action line's timestamp to its end-action line's"] = actions
        if any(one["seconds"] is None for one in actions):
            unknowns.add(f"B9 {name}: an inner step of the setup without its end")
        groups = {}
        for key, names in INNER_GROUPS.items():
            groups[key] = round(sum(one["seconds"] or 0 for one in actions if one["name"] in names), 3)
        groups["the setup's other steps"] = round(sum(one["seconds"] or 0 for one in actions
                                                     if not any(one["name"] in names
                                                                for names in INNER_GROUPS.values())), 3)
        setup["summed"] = groups
        setup["the other steps are"] = sorted({one["name"] for one in actions
                                               if not any(one["name"] in names for names in INNER_GROUPS.values())})
        if setup["log"]["seconds"] is not None:
            setup["log, outside the inner steps"] = round(setup["log"]["seconds"] - sum(groups.values()), 3)
    else:
        unknowns.add(f"B9 {name}: the setup's inner steps in the log")
    record["setup"] = setup

    # The checks step, from the log.
    checks = {"seconds, from the steps' record": picked["checks"]}
    begin = attempt.first(r"##\[group\]Run bash base/action/checks\.sh")[0]
    mutants_at, mutants_text = attempt.first(r"telltale mutants (ended with status|was not run)")
    before_at = attempt.first(r"telltale fail-before (ended with status|was not run)")
    receipt_at = attempt.first(r"The receipt is made\.")[0]
    following = [at for at, text in attempt.lines if text.startswith("##[group]Run ") and begin and receipt_at
                 and at > receipt_at]
    if begin and mutants_at and before_at[0] and receipt_at:
        mutants_ran = mutants_text.startswith("telltale mutants ended")
        checks["log"] = {
            "the step's 'Run' line": begin.isoformat(), "the line of telltale mutants": mutants_text,
            "the line of telltale fail-before": before_at[1]}
        checks["mutants"] = (seconds(begin, mutants_at) if mutants_ran else None)
        if not mutants_ran:
            checks["before fail-before, mutants not run (reading the configuration)"] = seconds(begin, mutants_at)
        checks["fail-before"] = seconds(mutants_at, before_at[0])
        checks["the receipt"] = seconds(before_at[0], receipt_at)
        checks["after 'The receipt is made.', to the next step's 'Run' line"] = (
            seconds(receipt_at, following[0]) if following else None)
        if not following:
            unknowns.add(f"B9 {name}: the line after the checks step")
    else:
        unknowns.add(f"B9 {name}: the checks step's lines in the log")
    record["checks"] = checks

    # Within fail-before, the times file.
    times = None
    path = attempt.artifacts / "telltale-times" / "fail-before-times.json"
    if path.is_file():
        try:
            times = json.loads(path.read_bytes())
        except ValueError:
            times = None
    if isinstance(times, dict) and isinstance(times.get("parts"), list) and "whole" in times:
        by_name = {}
        for part in times["parts"]:
            by_name[part["name"]] = round(by_name.get(part["name"], 0) + part["seconds"], 3)
        record["fail-before's parts"] = {
            "summed by name": by_name, "whole": times["whole"], "sum of the parts": round(sum(by_name.values()), 3),
            "the log's fail-before less the whole": (round(checks["fail-before"] - times["whole"], 3)
                                                     if checks.get("fail-before") is not None else None)}
    else:
        record["fail-before's parts"] = "unknown: the artifact telltale-times has no times file that can be read"
        unknowns.add(f"B9 {name}: fail-before's parts")

    record["comment"] = picked["comment"]
    record["rest"] = {"seconds": rest_seconds, "steps": [f"{one['number']} {one['name']}: {one['seconds']}"
                                                          for one in rest]}
    parts = [picked["setup"], picked["checks"], picked["comment"], rest_seconds]
    if None in parts:
        record["sum"] = {"verdict": "unknown"}
    else:
        total = round(sum(parts), 3)
        difference = round(record["job"]["seconds"] - total, 3)
        record["sum"] = {"setup + checks + comment + rest": total, "job": record["job"]["seconds"],
                         "job less the sum": difference, "within five seconds": abs(difference) <= 5,
                         "verdict": "pass" if abs(difference) <= 5 else "fail"}
        job_seconds = record["job"]["seconds"]
        record["share of the job, from the steps' record"] = (
            {"setup": round(picked["setup"] / job_seconds, 3), "checks step": round(picked["checks"] / job_seconds, 3),
             "comment": round(picked["comment"] / job_seconds, 3), "rest": round(rest_seconds / job_seconds, 3)}
            if job_seconds else None)

    record["caches"] = {
        "made in this run": next((text for at, text in attempt.lines if text.startswith("Made in this run")), None),
        "telltale is from": next((text for at, text in attempt.lines if text.startswith("telltale is from")), None),
        "restored": [text.split(": ", 1)[1] for at, text in attempt.lines if text.startswith("Cache restored from key")],
        "not found": [text.split(": ", 1)[1] for at, text in attempt.lines if text.startswith("Cache not found")],
        "saved": [text.split(": ", 1)[1] for at, text in attempt.lines if text.startswith("Cache saved with key")],
        "not saved, as there was a hit": [text for at, text in attempt.lines if "not saving cache" in text]}
    return record


# The step's own pull request ---------------------------------------------------------------------------------------


def own_pull_request(attempt, unknowns):
    record = {"pull request": attempt.number, "attempt": attempt.attempt, "run": attempt.run.get("id"),
              "head commit": attempt.run.get("head_sha"), "base branch": attempt.base_branch()[0],
              "base commit, as the log names it": attempt.base_commit(),
              "verdict": "none is asked of it: the mixed case of a workflow of after the step with a base branch of "
                         "before it"}
    record["warnings"] = [text for at, text in attempt.lines if text.startswith("##[warning]")]
    step = attempt.step(SETUP_STEP)
    record["setup"] = {"conclusion": step["conclusion"] if step else None,
                       "inner steps": [f"{one['name']}: {one['outcome']}" for one in attempt.actions()],
                       "says": [text for at, text in attempt.lines
                                if text.startswith(("Made in this run", "telltale is from", "The mutation tool"))]}
    record["checks, as the log gives them"] = [text for at, text in attempt.lines
                                               if re.match(r"telltale (mutants|fail-before) (ended|was not run)", text)
                                               or text.startswith("The receipt")]
    outputs = {}
    for name, key in (("fail-before.json", "result"), ("mutants.json", "status")):
        path = attempt.artifacts / "telltale-receipt" / name
        try:
            data = json.loads(path.read_bytes())
            outputs[name] = {key: data.get(key), "reason": data.get("reason"), "sha256": sha256(path.read_bytes())}
        except (OSError, ValueError):
            outputs[name] = "not there, or not JSON"
    record["outputs"] = outputs
    record["a times artifact"] = {"artifacts named": attempt.artifact_names,
                                  "telltale-times there": "telltale-times" in attempt.artifact_names,
                                  "what the upload said": [text for at, text in attempt.lines
                                                           if text.startswith(("With the provided path",
                                                                               "No files were found"))]}
    record["times"] = job_times(attempt, Unknowns())
    return record


def check(trial, folder, out, telltale):
    folder = Path(folder) if folder else KEPT / trial
    out = Path(out) if out else RUNS
    unknowns = Unknowns()
    description = read_json(folder / "trial.json", unknowns, "trial") or {}
    numbers = description.get("pullRequests", [])
    own = description.get("ownPullRequest")
    found = sorted(int(one.name[2:]) for one in folder.glob("pr*") if one.name[2:].isdigit())
    if sorted(numbers + ([own] if own else [])) != found:
        unknowns.add(f"trial.json names pull requests {numbers} and {own}, and the folder has {found}")
    attempts = {}
    for number in numbers:
        for path in sorted((folder / f"pr{number}").glob("attempt*")):
            one = Attempt(path, number, int(path.name[len("attempt"):]), unknowns)
            attempts[(number, one.attempt)] = one
    for one in attempts.values():
        one.identity()

    # Which pull request is B8's, from the configuration its runs used.
    roles = {}
    for number in numbers:
        named = {json.dumps(checks_named(one.configuration)) for (n, a), one in attempts.items() if n == number}
        roles[number] = (json.loads(named.pop()) if len(named) == 1 else None)
    alone = [n for n, c in roles.items() if c == ["fail-before"]]
    both = [n for n, c in roles.items() if c == ["fail-before", "mutants"]]
    subject, other = (alone[0], both[0]) if len(alone) == 1 and len(both) == 1 else (None, None)
    if subject is None:
        unknowns.add(f"which pull request names fail-before alone: the configurations name {roles}")
    numbers_of_attempts = sorted({a for (n, a) in attempts if n == subject}) if subject else []
    if subject and numbers_of_attempts != sorted({a for (n, a) in attempts if n == other}):
        unknowns.add("the two pull requests do not have the same attempts")

    b8 = {"what": "B8 of experiments/phase4-step2/ACCEPTANCE.md, read from experiments/phase4-step2/github/"
                  f"{trial}/ by experiments/phase4-step2/github.py check",
          "trial": description.get("what"),
          "the pull request of fail-before alone": subject, "the other pull request": other,
          "how they are told apart": "configuration.json of each attempt: the base branch's .github/telltale.json at "
                                     "the base commit the run's log names, read from git (configuration-from.txt)",
          "checks each configuration names": {str(n): c for n, c in roles.items()},
          "attempts": {}}
    verdicts = {}
    local = {f"this machine, {run.name}": run / "fail-before.json" for run in sorted((folder / "local").glob("run*"))}
    if len(local) != 2:
        unknowns.add(f"B8 d: {len(local)} runs of this machine, where two are kept")
    for a in numbers_of_attempts:
        mine, theirs = attempts[(subject, a)], attempts[(other, a)]
        entry = {}
        for one in (mine, theirs):
            branch, branch_sha = one.base_branch()
            entry[one.name] = {
                "run": one.run.get("id"), "attempt": one.run.get("run_attempt"), "event": one.run.get("event"),
                "status": one.run.get("status"), "conclusion": one.run.get("conclusion"),
                "head commit": one.run.get("head_sha"), "base branch": branch,
                "base branch's commit, as the pull request gives it": branch_sha,
                "base commit, as the log names it": one.base_commit(),
                "job": {key: (one.job or {}).get(key) for key in ("started_at", "completed_at", "conclusion")},
                "what says the files are of this attempt": one.identity()}
        a_mine = mutation_tool_steps(mine)
        b_mine = kept_outputs(mine, False)
        c_mine = the_comment(mine, telltale, False)
        files = {f"pull request {subject}, attempt {a}": mine.artifacts / RECEIPT_FILES[0],
                 f"pull request {other}, attempt {a}": theirs.artifacts / RECEIPT_FILES[0], **local}
        pairs = same_files(files, unknowns)
        d_verdict = ("unknown" if any(p["same bytes"] is None for p in pairs) or len(local) != 2 else
                     "pass" if all(p["same bytes"] for p in pairs) else "fail")
        d = {"read from": "the bytes of each fail-before.json: the two runs' artifacts of this attempt and this "
                          "machine's two runs (local/)",
             "pairs": pairs, "verdict": d_verdict}
        entry["a"] = a_mine
        entry["b"] = b_mine
        entry["c"] = c_mine
        entry["d"] = d
        entry[f"for comparison, pull request {other}"] = {
            "a, the mutation tool's steps": as_comparison(mutation_tool_steps(theirs)),
            "b, its outputs (mutants.json expected)": as_comparison(kept_outputs(theirs, True)),
            "c, its comment (with --mutants)": as_comparison(the_comment(theirs, telltale, True))}
        b8["attempts"][f"attempt {a}"] = entry
        verdicts[a] = {key: entry[key]["verdict"] for key in "abcd"}
    all_six = {f"pull request {n}, attempt {a}": one.artifacts / RECEIPT_FILES[0]
               for (n, a), one in sorted(attempts.items())}
    all_six.update(local)
    b8["d: every pair of the six fail-before.json"] = same_files(all_six, Unknowns())
    b8["verdicts"] = {f"attempt {a}": v for a, v in verdicts.items()}
    met = bool(verdicts) and len(verdicts) == 2 and all(v == "pass" for one in verdicts.values() for v in one.values())
    b8["B8"] = "pass" if met else ("unknown" if any(v == "unknown" for one in verdicts.values()
                                                      for v in one.values()) or not verdicts else "fail")

    # B9.
    b9 = {"what": "B9 of experiments/phase4-step2/ACCEPTANCE.md, read from experiments/phase4-step2/github/"
                  f"{trial}/ by experiments/phase4-step2/github.py check",
          "how": "Each step's seconds are from GitHub's record of the job's steps, to the second. The setup's inner "
                 "steps are each from its start-action line's timestamp to its end-action line's, in the log; "
                 "duration_ms is given beside. The checks step's parts are from the log's timestamps. The rest is the "
                 "sum of the recorded times of every step but the setup, the checks and the comment, so that the sum "
                 "is a check and not true by construction.",
          "jobs": {}}
    sums = []
    for (n, a), one in sorted(attempts.items()):
        if n not in (subject, other):
            continue
        record = job_times(one, unknowns)
        record["pull request"] = n
        record["checks named"] = roles.get(n)
        b9["jobs"][one.name] = record
        sums.append(record.get("sum", {}).get("verdict", "unknown"))
    b9["the sum within five seconds"] = f"{sums.count('pass')} of {len(sums)}"
    b9_met = len(sums) == 4 and all(v == "pass" for v in sums)

    # The step's own pull request.
    if own:
        for path in sorted((folder / f"pr{own}").glob("attempt*")):
            one = Attempt(path, own, int(path.name[len("attempt"):]), unknowns)
            b8.setdefault("the step's own pull request", []).append(own_pull_request(one, unknowns))

    b8["unknown"] = b9["unknown"] = unknowns.items
    out.mkdir(parents=True, exist_ok=True)
    (out / f"b8-{trial}.json").write_text(dump(b8))
    (out / f"b9-{trial}.json").write_text(dump(b9))

    print(f"B8, pull request {subject} (fail-before alone) against {other} (both):")
    for a, v in verdicts.items():
        print(f"  attempt {a}: " + "  ".join(f"{key} {value}" for key, value in v.items()))
    for pair in b8["d: every pair of the six fail-before.json"]:
        mark = "same" if pair["same bytes"] else "DIFFER" if pair["same bytes"] is False else "unknown"
        print(f"    {mark:7} {pair['first']} ({(pair.get('first sha256') or '?')[:8]}) / {pair['second']} "
              f"({(pair.get('second sha256') or '?')[:8]})")
    print(f"  B8: {b8['B8']}")
    print(f"B9, the sum within five seconds: {b9['the sum within five seconds']}")
    table(b9["jobs"])
    if unknowns.items:
        print("Unknown:")
        for item in unknowns.items:
            print("  " + item)
    print(f"Written: {(out / f'b8-{trial}.json')} and {(out / f'b9-{trial}.json')}".replace(str(ROOT) + "/", ""))
    return 0 if met and b9_met and not unknowns.items else 1


def table(jobs):
    def get(record, *keys):
        for key in keys:
            if not isinstance(record, dict) or key not in record:
                return None
            record = record[key]
        return record

    rows = [("job", ("job", "seconds")),
            ("setup (steps' record)", ("setup", "seconds, from the steps' record")),
            ("  setup (log)", ("setup", "log", "seconds")),
            ("  toolchain", ("setup", "summed", "toolchain")),
            ("  mutation tool", ("setup", "summed", "mutation tool")),
            ("  telltale", ("setup", "summed", "telltale")),
            ("  setup's other steps", ("setup", "summed", "the setup's other steps")),
            ("  outside inner steps", ("setup", "log, outside the inner steps")),
            ("checks step (steps' record)", ("checks", "seconds, from the steps' record")),
            ("  mutants", ("checks", "mutants")),
            ("  before fail-before", ("checks", "before fail-before, mutants not run (reading the configuration)")),
            ("  fail-before", ("checks", "fail-before")),
            ("  the receipt", ("checks", "the receipt")),
            ("  to the next step", ("checks", "after 'The receipt is made.', to the next step's 'Run' line"))]
    names = sorted({name for record in jobs.values() if isinstance(record.get("fail-before's parts"), dict)
                    for name in record["fail-before's parts"]["summed by name"]})
    rows += [(f"    {name}", ("fail-before's parts", "summed by name", name)) for name in names]
    rows += [("    times file's whole", ("fail-before's parts", "whole")),
             ("    log less the whole", ("fail-before's parts", "the log's fail-before less the whole")),
             ("comment", ("comment",)), ("rest", ("rest", "seconds")),
             ("sum", ("sum", "setup + checks + comment + rest")), ("job less the sum", ("sum", "job less the sum")),
             ("within five seconds", ("sum", "verdict"))]
    titles = [name.replace("pull request ", "pr").replace(", attempt ", "/a") for name in jobs]
    print(f"  {'':30}" + "".join(f"{title:>10}" for title in titles))
    for label, keys in rows:
        values = [get(record, *keys) for record in jobs.values()]
        shown = ["-" if value is None else f"{value:.2f}" if isinstance(value, float) else str(value)
                 for value in values]
        print(f"  {label:30}" + "".join(f"{one:>10}" for one in shown))
    for name, record in jobs.items():
        caches = record.get("caches", {})
        print(f"  {name}: {caches.get('made in this run')} Restored: {', '.join(caches.get('restored', [])) or 'none'}."
              f" Not found: {', '.join(caches.get('not found', [])) or 'none'}."
              f" Saved: {', '.join(caches.get('saved', [])) or 'none'}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("fetch")
    one.add_argument("trial")
    one.add_argument("pull_request", type=int)
    one.add_argument("run", type=int)
    one.add_argument("attempt", type=int)
    one.add_argument("--repo")
    one = commands.add_parser("keep")
    one.add_argument("trial")
    one = commands.add_parser("check")
    one.add_argument("trial")
    one.add_argument("--folder")
    one.add_argument("--out")
    one.add_argument("--telltale", default=str(TELLTALE))
    arguments = parser.parse_args()
    if arguments.command == "fetch":
        return fetch(arguments.trial, arguments.pull_request, arguments.run, arguments.attempt, arguments.repo)
    if arguments.command == "keep":
        return keep(arguments.trial)
    return check(arguments.trial, arguments.folder, arguments.out, arguments.telltale)


if __name__ == "__main__":
    sys.exit(main())
