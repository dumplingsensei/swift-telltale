#!/usr/bin/env python3
"""Step 2 of Phase 4: keeps what the runs on GitHub left, and judges B8 and measures B9 of ACCEPTANCE.md.

    python3 experiments/phase4-step2/github.py fetch <trial> <pull request> <run id> <attempt> [--repo <owner/name>]
    python3 experiments/phase4-step2/github.py keep <trial>
    python3 experiments/phase4-step2/github.py check <trial> [--folder <kept folder>] [--out <folder>]
                                                            [--telltale <file>]
    python3 experiments/phase4-step2/github.py self-test [--script <file>] [--trial <kept folder>] [--telltale <file>]

`fetch` reads, through `gh`, what one attempt of a run left, into .work/phase4-step2/github/<trial>/pr<N>/attempt<A>/:
the attempt's record (run.json), its jobs and their steps (jobs.json), the run's artifacts (artifacts.json, and their
files under artifacts/<name>/), the job's log with a timestamp on every line (job.log), the pull request's comments as
they are at that moment (comments.json), and the base branch's .github/telltale.json at the commit the run used
(configuration.json, from this checkout's git if it has that commit, and from GitHub if not). It changes nothing on
GitHub. `gh run download` gives the artifacts of the run's latest attempt, so it first sees that the latest attempt is
the one asked for and that it has ended, and again after the download; if not, it says so, ends with 1 and writes no
folder. It also sees that the artifacts are that attempt's: the job's log names, in the lines of its upload steps, each
artifact it uploaded with its id, and those names and ids must be the ones artifacts.json lists, each of this run and
head commit, and the folders downloaded must be the ones of those names; if the log names none, or they do not agree,
it ends with 1 and writes no folder. A folder that is there already is not written over. The repository is the one
this checkout's `origin` names, or --repo. It is the one command that uses the network. The trial's folder also holds
trial.json, written by hand: the trial's two pull requests ("pullRequests"), the step's own ("ownPullRequest"), a line
on the runs of this machine ("local"), and for each of those runs, by its folder's name, the base commit it was made
against with --base and its head commit ("localRuns"). The runs are in local/run<K>/ beside it, with what `telltale
fail-before` wrote there (fail-before.json, fail-before-times.json, status.txt).

`keep` makes experiments/phase4-step2/github/<trial>/ from that folder, with no network: trial.json; for each attempt
run.json, job.json and artifacts.json trimmed to the fields that are read (no account, no avatar, no address of
e-mail; the artifacts' ids are kept), every file of the artifacts as it is, comments.json with each comment's id,
author's login, times and the name of a file comment-<id>.md that holds its body byte for byte, configuration.json as
it is, and log-lines.txt: the lines of the job's log that `check` reads or a report quotes, each as it is, with its
timestamp (LOG_LINES), among them those of the upload steps that name each artifact's id. For each run of this
machine, its three files. It stops with 1, and leaves no folder, if anything it would keep holds a path of this
machine, an address of e-mail or what looks like a token (PRIVATE). Each file is read as UTF-8 text, and a file that is
not UTF-8 is not kept at all: every file kept here is JSON, Markdown, SARIF or plain text, so no other kind is let
through to be inspected some other way. The text is scanned as it is and with JSON's escaped slash read as a slash,
and the strings of a file that parses as JSON, its keys too, are scanned again as JSON decodes them; a file named
.json or .sarif that does not parse is not kept. An address of e-mail is matched whatever the case of its letters,
and so are the paths.

`check` reads only the kept folder (or --folder) and runs telltale receipt (this checkout's .build/debug/telltale, or
--telltale). It writes runs/b8-<trial>.json and runs/b9-<trial>.json under experiments/phase4-step2/ (or --out) and
prints a summary. It removes the two records first and writes them only once everything is read, so that a record is
never one of an earlier run. Which of the two pull requests is B8's is read from the configuration each of their runs
used: the one whose configuration names fail-before alone is B8's, the one that names both, or no checks, is the
other. Anything it cannot read is unknown, and unknown is never pass. It ends with 0 only if every bullet of B8 is pass
for both attempts, B9's parts of all four jobs sum to each job's time to within five seconds, 4 of 4, and nothing it
reads is unknown; with 1 otherwise.

Before any bullet is read, `check` sees that the kept files hold together (EVIDENCE). For each of the four attempts:
run.json is of that attempt, has ended and names the pull request; job.json has one job, of that run, attempt and head
commit; the log checks out the base branch run.json gives for that pull request and then the head commit; every line
of the log that names the base commit names the one run.json gives; configuration.json was read at that commit; every
line that starts comment.sh names that pull request's number; every comment is on that pull request, and the comment
the log says it made or changed is among them; the artifacts artifacts.json lists are those the log says the job
uploaded, by name and id, of that run and head commit, and the folders kept are those artifacts. Across them: each pull
request has its attempts 1 and 2 and no other; the two attempts of a pull request are of one run, and the two pull
requests' runs are two; the four jobs are four; all four are of one head commit; a pull request's two attempts have one
base branch and base commit, and the two pull requests' differ; a pull request's two attempts read one configuration;
the two pull requests' comments are not the same. And for the runs of this machine: trial.json gives each its base
commit, each named is kept and each kept is named, and each fail-before.json is of the runs' head commit. What does not
hold makes every bullet read from it unknown, and B9's sum of every job read from it; a bullet that is read as fail
stays fail, beside what does not hold. B8 is pass only if all eight bullets are, fail if one is fail, and unknown
otherwise. Each failure is in the record's "unknown" list.

B8, for each attempt of the pull request of fail-before alone:
    a  the mutation tool's steps were not run. GitHub's record of the job's steps lists the setup as one step and not
       the steps inside it, so this is read from the log: the setup's inner steps are there, each with one start-action
       line and one end-action line, and they are the steps of action/setup/action.yml in its order (SETUP_STEPS):
       every step of a composite action has its two lines in the log, whether it runs or is skipped. Of them, "Look
       for the mutation tool in the cache" and "Build the mutation tool" both ended skipped, no line names a cache of
       the mutation tool, and the setup says "The mutation tool was not asked for, and is not set up." If the setup's
       inner steps do not hold together as B9 reads them, a is unknown. The same is recorded for the other pull request.
    b  the artifacts hold fail-before.json and receipt/ (receipt.md, receipt.json, receipt.sarif) and no mutants.json.
    c  the pull request has one comment, by github-actions[bot]; the receipt.md that telltale receipt --fail-before makes
       here of the run's fail-before.json is byte for byte the artifact's; and the comment's body is byte for byte what
       action/comment.sh of this checkout posts from that receipt.md, for the run's head commit and the base commit the
       run's log names, run with a stand-in for gh that answers that the pull request has no comment. For the other
       pull request the same, with --mutants.
    d  fail-before.json is the same bytes in the two pull requests' files of the attempt and in every run of this
       machine, and among the runs of this machine there is one made against each pull request's own base commit. Every
       pair of the kept and local files is given with its two sha256, and where two differ, what differs, read from the
       JSON. An attempt's d is fail if a pair of its files differs, unknown if a file cannot be read or no run of this
       machine was made against a pull request's base commit, and pass otherwise.
B9, for each of the four jobs: the job's time and each step's, from GitHub's record of the steps (to the second); the
setup's inner steps from the log's start-action and end-action lines, each from the one line's timestamp to the other's
(duration_ms is given beside it), summed as the toolchain, the mutation tool, telltale and the setup's other steps;
within the checks step, from the log's timestamps, its start (its "Run" line) to the line of telltale mutants, from
there to "telltale fail-before ended", from there to "The receipt is made.", and from there to the next step's "Run"
line; the times file's parts summed by name, its whole, and the whole less the log's time of fail-before; the comment
step; the rest, the sum of the recorded times of every other step; and the sum of the setup, the checks, the comment and
the rest against the job's time. Before the sum is judged, what it rests on is checked (job_problems): the log's lines
are in the order of their times; the setup's inner steps are as bullet a says, each in order, inside the setup step as
GitHub records it (to the second, so a second is given either side), each line-to-line time within a second of its
duration_ms, and together within a second of the setup's time from the log; the checks step's lines are there once
each, in order, inside the checks step; a check the configuration names has its "ended with status" line, and one it
does not has "was not run" and no time; and the times file is of its schema, has parts, each of a known name with
seconds of 0 or more, what is left over last and once, sums to its whole to a hundredth of a second, and its whole is
within a second of fail-before's time from the log. A job for which any of that does not hold, or whose folder is not
there, is unknown and counts as not met; the count is of the four jobs expected.

The step's own pull request is recorded apart, in b8-<trial>.json, with no verdict: its warnings, what its setup did,
each check's status as its log gives it, the results in its outputs, whether it kept times, and its times. It must
have at least one attempt kept, and each must be of its run and name that pull request, or that is unknown.

`self-test` runs the cases of the review of this script (SELF_TEST) with no network, in a temporary folder that it
removes: copies of the kept trial (trial1, or --trial) and of a control made from it, in which the pull request that
names both checks is given the other's fail-before.json, with its receipt and comment made again, so that every bullet
can pass; each changed as the case says and judged by `check`; `keep` of the kept files made raw again, with and
without what may not be kept; and `fetch` against a stand-in for gh that answers from the kept files. It prints each
case, what it gave and whether that is as it should be, and ends with 0 only if every case is. With --script it runs
the cases with another version of this script, laid out in the temporary folder as this checkout is, to show what
that version gives.
"""
import argparse
import datetime
import hashlib
import json
import math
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
SETUP_YML = ROOT / "action" / "setup" / "action.yml"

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
# The steps of action/setup/action.yml, in its order. A composite action's every step has a start-action and an
# end-action line in the log, also one that is skipped, so these are what the log of a setup holds. The self-test
# sees that this is still the list of the action's steps.
SETUP_STEPS = ("Say what is pinned", "Choose the newest Xcode the runner has, for its SDK",
               "Look for the Swift toolchain in the cache", "Install the Swift toolchain",
               "Use that toolchain in every step that follows", "Say which toolchain this is",
               "Look for the mutation tool in the cache", "Build the mutation tool", "Say what telltale is built from",
               "Look for telltale in the cache", "Build telltale", "Say what was made")
EXPECTED_ATTEMPTS = (1, 2)
EXPECTED_JOBS = 2 * len(EXPECTED_ATTEMPTS)
TIMES_SCHEMA = "telltale.failBeforeTimes/0"
TIMES_NAMES = ("git", "clone", "describe", "build", "tests", "list", "other", "leftOver")
SECOND = datetime.timedelta(seconds=1)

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
UPLOADED = re.compile(r"Artifact (\S+) has been successfully uploaded! .*Artifact ID is (\d+)\s*$")
START_ACTION = re.compile(r"##\[start-action display=(.*);id=([^;\]]+)\]$")
END_ACTION = re.compile(r"##\[end-action id=([^;\]]+);outcome=([^;\]]*);conclusion=([^;\]]*);duration_ms=(\d+)\]$")
COMMENT_SH_LINE = re.compile(r'##\[group\]Run bash base/action/comment\.sh "\$GITHUB_REPOSITORY" "(\d+)"')
BASE_LINE = re.compile(r"The base of the pull request is ([0-9a-f]{40})\.")
BUILT_AT = re.compile(r"At ([0-9a-f]{40}), telltale is built from:")
MADE_COMMENT = re.compile(r"(?:Made|Changed) comment (\d+)$")
COMMIT = re.compile(r"[0-9a-f]{40}")

# What may not be kept: a path of this machine, an address of e-mail, a token. GitHub's runner's paths may. The paths
# and the address are matched whatever the case of their letters.
PRIVATE = [re.compile(r"/Users/(?!runner/)", re.I), re.compile(r"/Volumes/", re.I), re.compile(r"/private/", re.I),
           re.compile(r"/var/folders", re.I), re.compile(r"/home/(?!runner/)", re.I),
           re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}", re.I),
           re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"), re.compile(r"github_pat_[A-Za-z0-9_]{20,}")]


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


def is_commit(value):
    return isinstance(value, str) and COMMIT.fullmatch(value) is not None


def uploads(texts):
    """The artifacts a job's log says its upload steps uploaded, by name, with their ids; and what does not hold."""
    found, problems = {}, []
    for text in texts:
        one = UPLOADED.search(text)
        if one:
            if one.group(1) in found:
                problems.append(f"the log says that {one.group(1)} was uploaded more than once")
            found[one.group(1)] = int(one.group(2))
    return found, problems


def artifacts_disagree(uploaded, manifest, downloaded, run_id, head):
    """What does not agree between the artifacts the job's log says it uploaded, those the manifest lists (each of
    the run and head commit) and the folders downloaded. Nothing if all agree."""
    problems = []
    if not uploaded:
        problems.append("the job's log names no artifact that it uploaded")
    listed = {}
    for one in manifest:
        name = one.get("name")
        if name in listed:
            problems.append(f"artifacts.json lists {name} more than once")
        listed[name] = one.get("id")
        run = one.get("workflow_run") or {}
        if run.get("id") != run_id or head is None or run.get("head_sha") != head:
            problems.append(f"artifacts.json's {name} is of run {run.get('id')} and head {run.get('head_sha')}, and "
                            f"not of run {run_id} and head {head}")
    if listed != uploaded:
        problems.append(f"artifacts.json lists {listed}, and the job's log says it uploaded {uploaded}")
    if downloaded is not None and sorted(downloaded) != sorted(listed, key=str):
        problems.append(f"the folders of the artifacts are {sorted(downloaded)}, and artifacts.json lists "
                        f"{sorted(listed, key=str)}")
    return problems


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


def downloaded_artifacts(partial):
    """The folders gh run download made, one for each artifact, and anything else it left there."""
    folder = partial / "artifacts"
    if not folder.is_dir():
        return [], []
    return ([one.name for one in folder.iterdir() if one.is_dir()],
            [one.name for one in folder.iterdir() if not one.is_dir()])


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
        if jobs[0].get("run_id") != run or jobs[0].get("run_attempt") != attempt:
            print(f"The job of attempt {attempt} of run {run} says it is of attempt {jobs[0].get('run_attempt')} of "
                  f"run {jobs[0].get('run_id')}. Nothing is written.")
            return 1
        (partial / "job.log").write_bytes(gh("api", f"repos/{repository}/actions/jobs/{jobs[0]['id']}/logs"))
        # The artifacts downloaded are the run's latest; that they are this attempt's is seen from the job's own log,
        # whose upload steps name each artifact with its id.
        log_text = (partial / "job.log").read_text(encoding="utf-8-sig", errors="replace")
        uploaded, problems = uploads(found.group(3) for found in map(LOG_LINE.match, log_text.splitlines()) if found)
        folders, others = downloaded_artifacts(partial)
        if others:
            problems.append(f"gh run download left files that are no artifact's folder: {sorted(others)}")
        head = json.loads(record).get("head_sha")
        problems += artifacts_disagree(uploaded, json.loads((partial / "artifacts.json").read_bytes()).get(
            "artifacts", []), folders, run, head)
        if problems:
            print(f"The artifacts downloaded are not shown to be those of attempt {attempt} of run {run}: "
                  f"{'; '.join(problems)}. Nothing is written.")
            return 1
        comments = gh("api", "-H", "Accept: application/vnd.github.full+json",
                      f"repos/{repository}/issues/{number}/comments?per_page=100")
        if len(json.loads(comments)) >= 100:
            print(f"Pull request {number} has 100 comments or more, more than one page. Nothing is written.")
            return 1
        (partial / "comments.json").write_bytes(comments)
        base = base_commit_of(log_text)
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
          f"{len(json.loads((folder / 'comments.json').read_bytes()))} comments, artifacts {uploaded} as the log "
          f"names them, files {files}, in {folder.relative_to(ROOT)}.")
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


def strings_of(value):
    """Every string in a value read from JSON, the keys of its objects too."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, one in value.items():
            yield key
            yield from strings_of(one)
    elif isinstance(value, list):
        for one in value:
            yield from strings_of(one)


def private_hits(folder):
    hits = []
    for path in sorted(folder.rglob("*")):
        if not path.is_file():
            continue
        name = path.relative_to(folder)
        try:
            text = path.read_bytes().decode("utf-8")
        except UnicodeDecodeError:
            hits.append(f"{name}: not UTF-8 text, and no file that is not is kept")
            continue
        texts = [text, text.replace("\\/", "/")]
        try:
            texts += list(strings_of(json.loads(text)))
        except ValueError:
            if path.suffix in (".json", ".sarif"):
                hits.append(f"{name}: not JSON, as its name says it is, so its strings cannot be read as JSON gives them")
        found_here = set()
        for one in texts:
            for pattern in PRIVATE:
                for found in pattern.finditer(one):
                    if found.group(0) == BOT or found.group(0).endswith("[bot]"):
                        continue
                    found_here.add(found.group(0)[:60])
        hits += [f"{name}: {one!r}" for one in sorted(found_here)]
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
        if what not in self.items:
            self.items.append(what)
        return None

    def extend(self, items):
        for one in items:
            self.add(one)


COMMENT_KEYS = {"id", "login", "pull request", "created_at", "updated_at", "body"}


class Attempt:
    """One attempt's kept files, read. What is missing or cannot be read is in `problems`."""

    def __init__(self, folder, number, attempt):
        self.folder, self.number, self.attempt = Path(folder), number, attempt
        self.name = f"pull request {number}, attempt {attempt}"
        self.problems = []
        self.present = self.folder.is_dir()
        if not self.present:
            self.problems.append(f"{self.name}: its folder is not kept")
        self.run = self.read("run.json", dict) or {}
        jobs = (self.read("job.json", dict) or {}).get("jobs")
        if isinstance(jobs, list) and len(jobs) == 1 and isinstance(jobs[0], dict):
            self.job = jobs[0]
        else:
            self.job = None
            if self.present:
                self.problems.append(f"{self.name}: {len(jobs) if isinstance(jobs, list) else 'no'} jobs in job.json, "
                                     "not one")
        manifest = (self.read("artifacts.json", dict) or {}).get("artifacts")
        self.manifest = [one for one in manifest if isinstance(one, dict)] if isinstance(manifest, list) else []
        self.artifact_names = [one.get("name") for one in self.manifest]
        self.comments = self.read("comments.json", list)
        if self.comments is not None and not all(isinstance(one, dict) and COMMENT_KEYS <= set(one)
                                                 for one in self.comments):
            self.problems.append(f"{self.name}: comments.json has a comment without its {sorted(COMMENT_KEYS)}")
            self.comments = None
        self.lines = []
        if self.present:
            try:
                for line in (self.folder / "log-lines.txt").read_text().splitlines():
                    found = LOG_LINE.match(line)
                    if found:
                        self.lines.append((when(line), found.group(3)))
            except (OSError, ValueError):
                self.problems.append(f"{self.name}: log-lines.txt cannot be read")
        try:
            self.configuration = json.loads((self.folder / "configuration.json").read_bytes())
        except (OSError, ValueError):
            self.configuration = None
        try:
            self.configuration_from = (self.folder / "configuration-from.txt").read_text()
        except OSError:
            self.configuration_from = None
        self.artifacts = self.folder / "artifacts"
        self.files = (sorted(str(one.relative_to(self.artifacts)) for one in self.artifacts.rglob("*") if one.is_file())
                      if self.artifacts.is_dir() else None)
        self.folders = (sorted(one.name for one in self.artifacts.iterdir() if one.is_dir())
                        if self.artifacts.is_dir() else [])

    def read(self, name, kind):
        if not self.present:
            return None
        try:
            data = json.loads((self.folder / name).read_bytes())
        except (OSError, ValueError) as error:
            self.problems.append(f"{self.name}: {name} cannot be read ({type(error).__name__})")
            return None
        if not isinstance(data, kind):
            self.problems.append(f"{self.name}: {name} is not a JSON {kind.__name__}")
            return None
        return data

    def entry(self):
        """run.json's record of this pull request, or None."""
        found = [one for one in self.run.get("pull_requests", []) if isinstance(one, dict)
                 and one.get("number") == self.number]
        return found[0] if len(found) == 1 else None

    def base_branch(self):
        entry = self.entry()
        try:
            return entry["base"]["ref"], entry["base"]["sha"]
        except (TypeError, KeyError):
            return None, None

    def base(self):
        """The base branch and commit, if run.json's record of this pull request and the log agree on it."""
        branch, commit = self.base_branch()
        return (branch, commit) if self.base_commit() == commit and is_commit(commit) and branch else None

    def identity(self):
        """What says that the files are of this attempt of this pull request. One that does not hold is unknown."""
        if hasattr(self, "holds"):
            return self.holds
        run, job = self.run, self.job or {}
        branch, commit = self.base_branch()
        head = run.get("head_sha")
        refs = [text[len("  ref: "):] for at, text in self.lines if text.startswith("  ref: ")]
        bases = {found.group(1) for at, text in self.lines for found in [BASE_LINE.search(text)] if found}
        built = {found.group(1) for at, text in self.lines for found in [BUILT_AT.match(text)] if found}
        named = [int(found.group(1)) for at, text in self.lines for found in [COMMENT_SH_LINE.match(text)] if found]
        made = [int(found.group(1)) for at, text in self.lines for found in [MADE_COMMENT.match(text)] if found]
        uploaded, upload_problems = uploads(text for at, text in self.lines)
        disagree = upload_problems + artifacts_disagree(uploaded, self.manifest, self.folders, run.get("id"),
                                                        head if is_commit(head) else None)
        self.holds = holds = {
            "run.json is of this attempt": run.get("run_attempt") == self.attempt,
            "run.json's run has ended": run.get("status") == "completed",
            "run.json names this pull request": self.entry() is not None,
            "job.json's job is of this attempt": bool(job) and job.get("run_attempt") == self.attempt
                                                 and run.get("id") is not None and job.get("run_id") == run.get("id"),
            "job.json's job is of run.json's head commit": bool(job) and is_commit(head) and job.get("head_sha") == head,
            "the log checks out the base branch run.json gives for this pull request, then the head commit":
                bool(branch) and refs == [f"refs/heads/{branch}", head],
            "every line of the log that names the base commit names the one run.json gives for this pull request":
                is_commit(commit) and bases == {commit} and built == {commit},
            "configuration.json was read at that base commit": self.configuration is not None and is_commit(commit)
                                                               and commit in (self.configuration_from or ""),
            "every line of the log that starts comment.sh names this pull request": bool(named)
                                                                                    and set(named) == {self.number},
            "every comment is on this pull request": self.comments is not None and all(
                one["pull request"] == self.number for one in self.comments),
            "the comment the log says was made or changed is in comments.json": bool(made) and self.comments is not None
                                                                                and set(made) <= {one["id"] for one in
                                                                                                  self.comments},
            "the artifacts are those the job's log says it uploaded, by name and id, of this run and head commit, "
            "and the folders kept are theirs": not disagree,
        }
        for what, held in holds.items():
            if not held:
                self.problems.append(f"{self.name}: not so that {what}")
        for one in disagree:
            self.problems.append(f"{self.name}: {one}")
        return holds

    def texts(self, pattern):
        return [(at, text) for at, text in self.lines if re.match(pattern, text)]

    def first(self, pattern):
        found = self.texts(pattern)
        return found[0] if found else (None, None)

    def base_commit(self):
        for at, text in self.lines:
            found = BASE_LINE.search(text)
            if found:
                return found.group(1)
        return None

    def step(self, name):
        if not self.job:
            return None
        found = [one for one in self.job.get("steps", []) if isinstance(one, dict) and one.get("name") == name]
        return found[0] if len(found) == 1 else None

    def actions(self, prefix="setup."):
        """The composite action's inner steps, from the log's start-action and end-action lines, as they are."""
        starts, ends = {}, {}
        for at, text in self.lines:
            found = START_ACTION.match(text)
            if found and found.group(2).startswith(prefix):
                starts[found.group(2)] = (at, found.group(1))
            found = END_ACTION.match(text)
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


def step_interval(step):
    """When a step ran, as GitHub records it, to the second: a second is given either side."""
    try:
        return when(step["started_at"]) - SECOND, when(step["completed_at"]) + SECOND
    except (KeyError, TypeError, ValueError):
        return None


def checks_named(configuration):
    if not isinstance(configuration, dict):
        return None
    checks = configuration.get("checks", ["mutants", "fail-before"])
    return sorted(checks) if isinstance(checks, list) else None


def setup_inner(attempt):
    """The setup's inner steps from the log, each with its start and end, and what does not hold of them: each step
    has one start-action line and one end-action line, they are SETUP_STEPS in that order, one after the other from
    the setup's "Run" line, inside the setup step as GitHub records it, each line-to-line time within a second of its
    duration_ms, and together within a second of the setup's time from the log. Returns the steps as the record
    gives them, their start, end and conclusion, the problems and the setup's time from the log."""
    problems = []
    starts, ends, order = {}, {}, []
    for at, text in attempt.lines:
        found = START_ACTION.match(text)
        if found and found.group(2).startswith("setup."):
            starts.setdefault(found.group(2), []).append((at, found.group(1)))
            order += [found.group(2)] if found.group(2) not in order else []
        found = END_ACTION.match(text)
        if found and found.group(1).startswith("setup."):
            ends.setdefault(found.group(1), []).append((at, found.group(2), found.group(3), int(found.group(4))))
            order += [found.group(1)] if found.group(1) not in order else []
    actions, inner = [], []
    for key in order:
        start, end = starts.get(key, []), ends.get(key, [])
        if len(start) != 1 or len(end) != 1:
            problems.append(f"the setup's inner step {key} has {len(start)} start-action lines and {len(end)} "
                            "end-action lines, not one of each")
        start, end = (start[0] if start else None), (end[0] if end else None)
        actions.append({"name": start[1] if start else None, "id": key,
                        "started": start[0].isoformat() if start else None,
                        "ended": end[0].isoformat() if end else None, "outcome": end[1] if end else None,
                        "seconds": seconds(start[0], end[0]) if start and end else None,
                        "duration_ms": end[3] if end else None})
        inner.append({"name": start[1] if start else None, "start": start[0] if start else None,
                      "end": end[0] if end else None, "outcome": end[1] if end else None,
                      "conclusion": end[2] if end else None, "duration_ms": end[3] if end else None})
    names = [one["name"] for one in actions]
    if names != list(SETUP_STEPS):
        problems.append(f"the setup's inner steps in the log are {names}, and not the {len(SETUP_STEPS)} steps of "
                        "action/setup/action.yml in its order")
    runs = attempt.texts(r"##\[group\]Run \./base/action/setup")
    interval = step_interval(attempt.step(SETUP_STEP))
    if len(runs) != 1:
        problems.append(f"the log has {len(runs)} lines that start the setup ('##[group]Run ./base/action/setup'), "
                        "not one")
    if interval is None:
        problems.append(f"GitHub's record of the steps has no start or end of '{SETUP_STEP}'")
    begin = runs[0][0] if len(runs) == 1 else None
    if begin and interval and not interval[0] <= begin <= interval[1]:
        problems.append("the line that starts the setup is not inside the setup step as GitHub records it")
    previous = begin
    for one in inner:
        if one["start"] is None or one["end"] is None:
            continue
        if one["end"] < one["start"]:
            problems.append(f"the setup's inner step '{one['name']}' ends before it starts")
        if previous and one["start"] < previous:
            problems.append(f"the setup's inner step '{one['name']}' starts before the one before it ends, or before "
                            "the setup starts")
        previous = one["end"]
        if interval and not (interval[0] <= one["start"] and one["end"] <= interval[1]):
            problems.append(f"the setup's inner step '{one['name']}' is not inside the setup step as GitHub records it")
        if abs(seconds(one["start"], one["end"]) - one["duration_ms"] / 1000) > 1:
            problems.append(f"the setup's inner step '{one['name']}' takes {seconds(one['start'], one['end'])} s from "
                            f"line to line, and its duration_ms says {one['duration_ms']}")
    ended = [one["end"] for one in inner if one["end"] is not None]
    log_seconds = seconds(begin, max(ended)) if begin and ended else None
    if log_seconds is not None and all(one["seconds"] is not None for one in actions):
        total = round(sum(one["seconds"] for one in actions), 3)
        if abs(total - log_seconds) > 1:
            problems.append(f"the setup's inner steps sum to {total} s, and the setup takes {log_seconds} s in the log")
    return actions, inner, problems, log_seconds


# B8 ---------------------------------------------------------------------------------------------------------------


def judged(record, problems):
    """A bullet's record, held to what its evidence says: if that does not hold together, the bullet is unknown,
    unless it was read as fail, which stays fail."""
    if problems:
        record["the evidence it is read from does not hold together"] = list(problems)
        if record.get("verdict") != "fail":
            record["as read, if the evidence held"] = record.get("verdict")
            record["verdict"] = "unknown"
    return record


def mutation_tool_steps(attempt):
    actions, inner, problems, _ = setup_inner(attempt)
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
    says = [text for at, text in attempt.lines if text == NOT_ASKED]
    caches = [text for at, text in attempt.lines if text.startswith("Cache ") and "swift-mutator" in text]
    record.update({"the setup's steps of the mutation tool": steps,
                   "the setup says": says[0] if says else None,
                   "lines that name a cache of the mutation tool": caches,
                   "made in this run": next((text for at, text in attempt.lines if text.startswith("Made in this run")),
                                            None),
                   "the setup's inner steps hold together": problems or True})
    if problems:
        record["verdict"] = "unknown"
        record["why"] = "the setup's inner steps in the log do not hold together, so what is not there is not known"
        return record
    skipped = all(len([one for one in inner if one["name"] == name]) == 1 and
                  all(one["outcome"] == "skipped" and one["conclusion"] == "skipped"
                      for one in inner if one["name"] == name) for name in MUTATOR_STEPS)
    record["verdict"] = "pass" if skipped and says and not caches else "fail"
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
        if not is_commit(head) or not tool:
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
        except (OSError, TypeError):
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


def local_runs(folder, description, head):
    """The runs of this machine, each with the base commit trial.json says it was made against, and what does not
    hold: each named is kept and each kept is named, with a base commit, and each fail-before.json is of the head
    commit of the runs on GitHub."""
    problems = []
    listed = description.get("localRuns")
    if not isinstance(listed, dict):
        problems.append("trial.json does not give the base commit each run of this machine was made against "
                        "(localRuns)")
        listed = {}
    kept = sorted(one.name for one in (folder / "local").glob("run*") if one.is_dir())
    runs = {}
    for name in sorted(set(kept) | set(listed)):
        about = listed.get(name) if isinstance(listed.get(name), dict) else {}
        path = folder / "local" / name / "fail-before.json"
        record = {"made against the base commit": about.get("base"), "head commit, as trial.json gives it":
                  about.get("head"), "file": path}
        if name not in kept:
            problems.append(f"trial.json names the run of this machine {name}, which is not kept")
        if name not in listed:
            problems.append(f"the run of this machine {name} is kept, and trial.json does not name it")
        elif not is_commit(about.get("base")):
            problems.append(f"trial.json gives no base commit for the run of this machine {name}")
        try:
            data = path.read_bytes()
            record["sha256"] = sha256(data)
            record["commit, as its fail-before.json gives it"] = json.loads(data).get("commit")
        except (OSError, ValueError, AttributeError):
            record["sha256"] = None
            record["commit, as its fail-before.json gives it"] = None
            if name in kept:
                problems.append(f"the run of this machine {name} has no fail-before.json that can be read")
        try:
            record["status"] = (folder / "local" / name / "status.txt").read_text().strip()
        except OSError:
            record["status"] = None
        if record["sha256"] and (head is None or record["commit, as its fail-before.json gives it"] != head
                                 or about.get("head") not in (None, head)):
            problems.append(f"the run of this machine {name} is of {record['commit, as its fail-before.json gives it']}"
                            f", and not of the one head commit of the runs on GitHub, {head}")
        runs[name] = record
    return runs, problems


# B9 ---------------------------------------------------------------------------------------------------------------


def times_problems(times, log_seconds):
    """What does not hold of a times file, against fail-before's time from the log.

    The whole is to be within one second of fail-before's time from the log: the bound B3 holds the whole to against
    the command's time measured from outside, on this machine. In the four jobs of the first trial the log's time is
    0.02 to 0.09 s longer than the whole. It is not held to be longer: the log's timestamps are when the runner read a
    line, and a line may be read a moment after it was written. A times file of another job of the same check is
    seconds or tens of seconds off, which a second does not hide; nothing tighter is asked, so that a slow runner does
    not make a good file unknown."""
    if not isinstance(times, dict) or times.get("schema") != TIMES_SCHEMA:
        return [f"the times file is not of the schema {TIMES_SCHEMA}"]
    parts, whole = times.get("parts"), times.get("whole")
    number = lambda value: (isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)
                            and value >= 0)
    if not isinstance(parts, list) or not parts:
        return ["the times file has no parts"]
    problems = []
    wrong = [one for one in parts if not (isinstance(one, dict) and one.get("name") in TIMES_NAMES
                                          and number(one.get("seconds")))]
    if wrong:
        problems.append(f"the times file has parts that are not a name of its schema with seconds of 0 or more: "
                        f"{wrong[:3]}")
    if [isinstance(one, dict) and one.get("name") == "leftOver" for one in parts] != [False] * (len(parts) - 1) + [True]:
        problems.append("the times file does not have what is left over as its last part, and only there")
    if not number(whole):
        problems.append("the times file's whole is not a number of 0 or more")
    if problems:
        return problems
    total = sum(one["seconds"] for one in parts)
    if abs(total - whole) > 0.01 + 1e-9:
        problems.append(f"the times file's parts sum to {round(total, 3)} s, and its whole is {whole} s: not to a "
                        "hundredth of a second")
    if log_seconds is None:
        problems.append("fail-before's time from the log is not known, to hold the times file's whole to")
    elif abs(log_seconds - whole) > 1:
        problems.append(f"the times file's whole, {whole} s, is not within one second of fail-before's time from the "
                        f"log, {log_seconds} s")
    return problems


def job_times(attempt, named, held):
    """B9's record of one job, and what does not hold of what its sum rests on. `named` is the checks the
    configuration names; `held` is what does not hold of the attempt's files, which makes the sum unknown too."""
    name = attempt.name
    problems = list(held)
    record = {"read from": "GitHub's record of the job's steps (job.json, to the second), the log's timestamps "
                           "(log-lines.txt) and the run's times file"}
    job = attempt.job
    if not job:
        problems.append(f"B9 {name}: no job")
        record["sum"] = {"verdict": "unknown", "why": problems}
        return record, problems
    try:
        start, end = when(job["started_at"]), when(job["completed_at"])
    except (KeyError, TypeError, ValueError):
        problems.append(f"B9 {name}: the job's start or end")
        record["sum"] = {"verdict": "unknown", "why": problems}
        return record, problems
    record["job"] = {"started": job["started_at"], "completed": job["completed_at"], "seconds": seconds(start, end)}
    record["steps"] = [{"number": one.get("number"), "name": one.get("name"), "conclusion": one.get("conclusion"),
                        "started": one.get("started_at"), "completed": one.get("completed_at"),
                        "seconds": steps_seconds(one)}
                       for one in job.get("steps", []) if isinstance(one, dict)]
    picked = {}
    for key, title in (("setup", SETUP_STEP), ("checks", CHECKS_STEP), ("comment", COMMENT_STEP)):
        step = attempt.step(title)
        picked[key] = steps_seconds(step) if step else None
        if picked[key] is None:
            problems.append(f"B9 {name}: the step '{title}'")
    rest = [one for one in record["steps"] if one["name"] not in (SETUP_STEP, CHECKS_STEP, COMMENT_STEP)]
    if any(one["seconds"] is None for one in rest):
        problems.append(f"B9 {name}: a step's start or end")
    rest_seconds = None if any(one["seconds"] is None for one in rest) else round(sum(one["seconds"] for one in rest), 3)
    checked = {}
    times_at = [at for at, text in attempt.lines]
    checked["the log's lines are in the order of their times"] = (
        True if all(a <= b for a, b in zip(times_at, times_at[1:])) else False)
    if not checked["the log's lines are in the order of their times"]:
        problems.append(f"B9 {name}: the log's lines are not in the order of their times")

    # The setup, and its inner steps from the log.
    actions, inner, setup_problems, log_seconds = setup_inner(attempt)
    setup = {"seconds, from the steps' record": picked["setup"]}
    if actions and log_seconds is not None:
        setup["log"] = {"from": "the line '##[group]Run ./base/action/setup' to the last end-action line of the setup",
                        "seconds": log_seconds}
        setup["inner steps, each from its start-action line's timestamp to its end-action line's"] = actions
        groups = {}
        for key, names in INNER_GROUPS.items():
            groups[key] = round(sum(one["seconds"] or 0 for one in actions if one["name"] in names), 3)
        groups["the setup's other steps"] = round(sum(one["seconds"] or 0 for one in actions
                                                     if not any(one["name"] in names
                                                                for names in INNER_GROUPS.values())), 3)
        setup["summed"] = groups
        setup["the other steps are"] = sorted({str(one["name"]) for one in actions
                                               if not any(one["name"] in names for names in INNER_GROUPS.values())})
        setup["log, outside the inner steps"] = round(setup["log"]["seconds"] - sum(groups.values()), 3)
    else:
        setup_problems = setup_problems or ["the log has no setup with its inner steps"]
    checked["the setup's inner steps"] = setup_problems or True
    problems += [f"B9 {name}: {one}" for one in setup_problems]
    record["setup"] = setup

    # The checks step, from the log.
    checks = {"seconds, from the steps' record": picked["checks"]}
    check_problems = []
    begins = attempt.texts(r"##\[group\]Run bash base/action/checks\.sh")
    mutants_lines = attempt.texts(r"telltale mutants (ended with status|was not run)")
    before_lines = attempt.texts(r"telltale fail-before (ended with status|was not run)")
    receipt_lines = attempt.texts(r"The receipt is made\.")
    for what, found in (("start the checks step ('##[group]Run bash base/action/checks.sh')", begins),
                        ("say how telltale mutants ended or that it was not run", mutants_lines),
                        ("say how telltale fail-before ended or that it was not run", before_lines),
                        ("say 'The receipt is made.'", receipt_lines)):
        if len(found) != 1:
            check_problems.append(f"the log has {len(found)} lines that {what}, not one")
    ran = {}
    if not check_problems:
        (begin, _), (mutants_at, mutants_text), (before_at, before_text), (receipt_at, _) = (
            begins[0], mutants_lines[0], before_lines[0], receipt_lines[0])
        following = [at for at, text in attempt.lines if text.startswith("##[group]Run ") and at > receipt_at]
        ran = {"mutants": mutants_text.startswith("telltale mutants ended"),
               "fail-before": before_text.startswith("telltale fail-before ended")}
        checks["log"] = {"the step's 'Run' line": begin.isoformat(), "the line of telltale mutants": mutants_text,
                         "the line of telltale fail-before": before_text}
        checks["mutants"] = seconds(begin, mutants_at) if ran["mutants"] else None
        if not ran["mutants"]:
            checks["before fail-before, mutants not run (reading the configuration)"] = seconds(begin, mutants_at)
        checks["fail-before"] = seconds(mutants_at, before_at) if ran["fail-before"] else None
        checks["the receipt"] = seconds(before_at, receipt_at)
        checks["after 'The receipt is made.', to the next step's 'Run' line"] = (
            seconds(receipt_at, following[0]) if following else None)
        if not following:
            check_problems.append("the log has no step after the checks step")
        moments = [begin, mutants_at, before_at, receipt_at] + following[:1]
        if any(b < a for a, b in zip(moments, moments[1:])):
            check_problems.append("the checks step's lines are not in order: its start, telltale mutants, telltale "
                                  "fail-before, the receipt, the next step")
        interval = step_interval(attempt.step(CHECKS_STEP))
        if interval is None or not all(interval[0] <= one <= interval[1] for one in moments):
            check_problems.append("the checks step's lines are not inside the checks step as GitHub records it")
        if named is None:
            check_problems.append("which checks the configuration names is not known")
        else:
            for one in ("mutants", "fail-before"):
                if ran[one] != (one in named):
                    check_problems.append(f"the log says telltale {one} {'ended' if ran[one] else 'was not run'}, and "
                                          f"the configuration {'names' if one in named else 'does not name'} it")
    checked["the checks step's lines"] = check_problems or True
    problems += [f"B9 {name}: {one}" for one in check_problems]
    record["checks"] = checks

    # Within fail-before, the times file.
    times = None
    path = attempt.artifacts / "telltale-times" / "fail-before-times.json"
    if path.is_file():
        try:
            times = json.loads(path.read_bytes())
        except ValueError:
            times = None
    times_wrong = []
    if ran.get("fail-before") is False:
        if path.is_file():
            times_wrong.append("a times file is kept where the log says fail-before was not run")
    elif not path.is_file() or times is None:
        times_wrong.append("the artifact telltale-times has no times file that can be read")
    else:
        if attempt.texts(r"telltale fail-before wrote no"):
            times_wrong.append("a times file is kept where the log says fail-before wrote none")
        times_wrong += times_problems(times, checks.get("fail-before"))
    if isinstance(times, dict) and isinstance(times.get("parts"), list) and "whole" in times and all(
            isinstance(part, dict) and isinstance(part.get("name"), str)
            and isinstance(part.get("seconds"), (int, float)) for part in times["parts"]):
        by_name = {}
        for part in times["parts"]:
            by_name[part["name"]] = round(by_name.get(part["name"], 0) + part["seconds"], 3)
        whole = times["whole"] if isinstance(times["whole"], (int, float)) else None
        record["fail-before's parts"] = {
            "summed by name": by_name, "whole": times["whole"], "sum of the parts": round(sum(by_name.values()), 3),
            "the log's fail-before less the whole": (round(checks["fail-before"] - whole, 3)
                                                     if checks.get("fail-before") is not None and whole is not None
                                                     else None)}
    else:
        record["fail-before's parts"] = "unknown: the artifact telltale-times has no times file that can be read"
    checked["the times file"] = times_wrong or True
    problems += [f"B9 {name}: {one}" for one in times_wrong]
    record["checked before the sum is judged"] = checked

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
    if problems and record["sum"]["verdict"] != "unknown":
        record["sum"]["as read, if what it rests on held"] = record["sum"]["verdict"]
        record["sum"]["verdict"] = "unknown"
    if problems:
        record["sum"]["why"] = problems

    record["caches"] = {
        "made in this run": next((text for at, text in attempt.lines if text.startswith("Made in this run")), None),
        "telltale is from": next((text for at, text in attempt.lines if text.startswith("telltale is from")), None),
        "restored": [text.split(": ", 1)[1] for at, text in attempt.lines if text.startswith("Cache restored from key")],
        "not found": [text.split(": ", 1)[1] for at, text in attempt.lines if text.startswith("Cache not found")],
        "saved": [text.split(": ", 1)[1] for at, text in attempt.lines if text.startswith("Cache saved with key")],
        "not saved, as there was a hit": [text for at, text in attempt.lines if "not saving cache" in text]}
    return record, problems


# The step's own pull request ---------------------------------------------------------------------------------------


def own_pull_request(attempt):
    record = {"pull request": attempt.number, "attempt": attempt.attempt, "run": attempt.run.get("id"),
              "head commit": attempt.run.get("head_sha"), "base branch": attempt.base_branch()[0],
              "base commit, as the log names it": attempt.base_commit(),
              "verdict": "none is asked of it: the mixed case of a workflow of after the step with a base branch of "
                         "before it"}
    record["warnings"] = [text for at, text in attempt.lines if text.startswith("##[warning]")]
    step = attempt.step(SETUP_STEP)
    record["setup"] = {"conclusion": step.get("conclusion") if step else None,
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
    record["times"] = job_times(attempt, checks_named(attempt.configuration), [])[0]
    # What says the files are of this attempt of this pull request: the checks that hold for a run of any workflow.
    holds = attempt.identity()
    record["what says the files are of this attempt"] = {key: holds[key] for key in (
        "run.json is of this attempt", "run.json's run has ended", "run.json names this pull request",
        "job.json's job is of this attempt", "job.json's job is of run.json's head commit",
        "every line of the log that starts comment.sh names this pull request", "every comment is on this pull request",
        "the artifacts are those the job's log says it uploaded, by name and id, of this run and head commit, "
        "and the folders kept are theirs")}
    problems = [f"the step's own pull request, attempt {attempt.attempt}: not so that {key}"
                for key, held in record["what says the files are of this attempt"].items() if not held]
    return record, problems


def trial_identity(attempts, numbers, folder):
    """What says that the kept files are of two runs, one for each pull request, each with its attempts 1 and 2."""
    # An attempt whose folder is not there is a problem of its own (Attempt), which makes what is read from it
    # unknown; what is held here is held among the attempts that are there, so that the others are still read.
    keys = [(n, a) for n in numbers for a in EXPECTED_ATTEMPTS if attempts[(n, a)].present]
    extra = sorted(f"pr{n}/{one.name}" for n in numbers for one in (folder / f"pr{n}").glob("attempt*")
                   if one.name not in {f"attempt{a}" for a in EXPECTED_ATTEMPTS})
    present = {n: [a for a in EXPECTED_ATTEMPTS if (n, a) in keys] for n in numbers}
    runs = {n: [attempts[(n, a)].run.get("id") for a in present[n]] for n in numbers}
    jobs = [(attempts[key].job or {}).get("id") for key in keys]
    heads = ({attempts[key].run.get("head_sha") for key in keys}
             | {(attempts[key].job or {}).get("head_sha") for key in keys})
    bases = {n: [attempts[(n, a)].base() for a in present[n]] for n in numbers}
    configurations = {n: {json.dumps(checks_named(attempts[(n, a)].configuration)) for a in present[n]}
                      for n in numbers}
    comments = {n: {one["id"] for a in present[n] for one in (attempts[(n, a)].comments or [])} for n in numbers}
    one_base = {n: (bases[n][0] if bases[n] and None not in bases[n] and len(set(bases[n])) == 1 else None)
                for n in numbers}
    holds = {
        "trial.json names two pull requests of the trial": len(numbers) == 2,
        "each pull request has its attempts 1 and 2, and no other": not extra and len(keys) == EXPECTED_JOBS,
        "a pull request's two attempts are of one run": all(None not in ids and len(set(ids)) <= 1
                                                            for ids in runs.values()),
        "the two pull requests' runs are two runs": len(numbers) == 2 and not (
            set(runs[numbers[0]]) & set(runs[numbers[1]])),
        "the four jobs are four": None not in jobs and len(set(jobs)) == len(jobs),
        "all four are of one head commit": len(heads) == 1 and is_commit(next(iter(heads))),
        "a pull request's two attempts have one base branch and base commit, as run.json and the log give them":
            all(one is not None for one in one_base.values()),
        "the two pull requests' base branches and base commits differ": len(numbers) == 2 and all(
            one_base.values()) and one_base[numbers[0]][0] != one_base[numbers[1]][0]
            and one_base[numbers[0]][1] != one_base[numbers[1]][1],
        "a pull request's two attempts read one configuration": all(len(one) == 1 and "null" not in one
                                                                    for one in configurations.values() if one),
        "the two pull requests' comments are not the same comments": len(numbers) == 2 and not (
            comments[numbers[0]] & comments[numbers[1]]),
    }
    # That an attempt is missing is said by that attempt; that one more is kept is said here.
    problems = [f"the trial: not so that {what}" for what, held in holds.items()
                if not held and not (what.startswith("each pull request has") and not extra)]
    if extra:
        problems.append(f"the trial: attempts kept beyond 1 and 2: {extra}")
    head = next(iter(heads)) if len(heads) == 1 and is_commit(next(iter(heads))) else None
    return holds, problems, head, {n: one_base[n] for n in numbers}


def check(trial, folder, out, telltale):
    folder = Path(folder) if folder else KEPT / trial
    out = Path(out) if out else RUNS
    records = (out / f"b8-{trial}.json", out / f"b9-{trial}.json")
    # A record is written only once everything is read: one of an earlier run is never left in its place.
    for one in records:
        one.unlink(missing_ok=True)
    try:
        b8, b9, lines, status = judge(trial, folder, telltale)
    except Exception as error:  # what is not foreseen ends with 1 and no record, and says what it was
        print(f"check could not read {folder}: {type(error).__name__}: {error}. No record is written.")
        return 1
    out.mkdir(parents=True, exist_ok=True)
    records[0].write_text(dump(b8))
    records[1].write_text(dump(b9))
    print("\n".join(lines))
    print(f"Written: {records[0]} and {records[1]}".replace(str(ROOT) + "/", ""))
    return status


def judge(trial, folder, telltale):
    unknowns = Unknowns()
    description = read_trial(folder, unknowns)
    numbers = description.get("pullRequests")
    if not (isinstance(numbers, list) and len(numbers) == 2 and all(isinstance(n, int) for n in numbers)
            and len(set(numbers)) == 2):
        unknowns.add(f"trial.json does not name two pull requests of the trial: {numbers!r}")
        numbers = [n for n in numbers if isinstance(n, int)] if isinstance(numbers, list) else []
    own = description.get("ownPullRequest")
    found = sorted(int(one.name[2:]) for one in folder.glob("pr*") if one.name[2:].isdigit())
    if sorted(numbers + ([own] if isinstance(own, int) else [])) != found:
        unknowns.add(f"trial.json names pull requests {numbers} and {own}, and the folder has {found}")
    attempts = {(n, a): Attempt(folder / f"pr{n}" / f"attempt{a}", n, a) for n in numbers for a in EXPECTED_ATTEMPTS}
    for one in attempts.values():
        one.identity()
    trial_holds, trial_problems, head, bases = trial_identity(attempts, numbers, folder)
    runs_here, local_problems = local_runs(folder, description, head)
    unknowns.extend(trial_problems)
    for one in attempts.values():
        unknowns.extend(one.problems)
    unknowns.extend(local_problems)

    # Which pull request is B8's, from the configuration its runs used.
    roles = {}
    for number in numbers:
        named = {json.dumps(checks_named(attempts[(number, a)].configuration)) for a in EXPECTED_ATTEMPTS
                 if attempts[(number, a)].present}
        roles[number] = (json.loads(named.pop()) if len(named) == 1 else None)
    alone = [n for n, c in roles.items() if c == ["fail-before"]]
    both = [n for n, c in roles.items() if c == ["fail-before", "mutants"]]
    subject, other = (alone[0], both[0]) if len(alone) == 1 and len(both) == 1 else (None, None)
    if subject is None:
        unknowns.add(f"which pull request names fail-before alone: the configurations name {roles}")

    b8 = {"what": "B8 of experiments/phase4-step2/ACCEPTANCE.md, read from experiments/phase4-step2/github/"
                  f"{trial}/ by experiments/phase4-step2/github.py check",
          "trial": description.get("what"),
          "the pull request of fail-before alone": subject, "the other pull request": other,
          "how they are told apart": "configuration.json of each attempt: the base branch's .github/telltale.json at "
                                     "the base commit the run's log names, read from git (configuration-from.txt)",
          "checks each configuration names": {str(n): c for n, c in roles.items()},
          "what says the kept files are of two runs, one for each pull request": trial_holds,
          "this machine's runs, each with the base commit it was made against": {
              name: {key: value for key, value in record.items() if key != "file"}
              for name, record in runs_here.items()},
          "attempts": {}}
    verdicts = {}
    local = {f"this machine, {name}": record["file"] for name, record in runs_here.items()}
    for a in EXPECTED_ATTEMPTS:
        if subject is None:
            verdicts[a] = {key: "unknown" for key in "abcd"}
            b8["attempts"][f"attempt {a}"] = {"why": "which pull request names fail-before alone is not known"}
            continue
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
                "job": {key: (one.job or {}).get(key) for key in ("id", "started_at", "completed_at", "conclusion")},
                "what says the files are of this attempt": one.identity()}
        held = trial_problems + mine.problems
        entry["a"] = judged(mutation_tool_steps(mine), held)
        entry["b"] = judged(kept_outputs(mine, False), held)
        entry["c"] = judged(the_comment(mine, telltale, False), held)
        files = {f"pull request {subject}, attempt {a}": mine.artifacts / RECEIPT_FILES[0],
                 f"pull request {other}, attempt {a}": theirs.artifacts / RECEIPT_FILES[0], **local}
        pairs = same_files(files, unknowns)
        against = {str(n): sorted(name for name, record in runs_here.items()
                                  if bases.get(n) and record["made against the base commit"] == bases[n][1])
                   for n in (subject, other)}
        missing = [f"B8 d: no run of this machine was made against pull request {n}'s base commit "
                   f"{bases.get(int(n), (None, None))[1] if bases.get(int(n)) else '(not known)'}"
                   for n, names in against.items() if not names]
        unknowns.extend(missing)
        d_verdict = ("fail" if any(p["same bytes"] is False for p in pairs) else
                     "unknown" if any(p["same bytes"] is None for p in pairs) or missing or not local else "pass")
        d = {"read from": "the bytes of each fail-before.json: the two runs' artifacts of this attempt and every run "
                          "of this machine (local/), and which base commit each of those was made against "
                          "(trial.json's localRuns)",
             "the runs of this machine made against each pull request's base commit": against,
             "pairs": pairs, "verdict": d_verdict}
        if missing:
            d["why"] = missing
        entry["d"] = judged(d, held + theirs.problems + local_problems)
        entry[f"for comparison, pull request {other}"] = {
            "a, the mutation tool's steps": as_comparison(mutation_tool_steps(theirs)),
            "b, its outputs (mutants.json expected)": as_comparison(kept_outputs(theirs, True)),
            "c, its comment (with --mutants)": as_comparison(the_comment(theirs, telltale, True))}
        b8["attempts"][f"attempt {a}"] = entry
        verdicts[a] = {key: entry[key]["verdict"] for key in "abcd"}
    every = {f"pull request {n}, attempt {a}": one.artifacts / RECEIPT_FILES[0] for (n, a), one in sorted(attempts.items())}
    every.update(local)
    b8["d: every pair of the kept and local fail-before.json"] = same_files(every, Unknowns())
    b8["verdicts"] = {f"attempt {a}": v for a, v in verdicts.items()}
    every_verdict = [v for one in verdicts.values() for v in one.values()]
    b8["B8"] = ("pass" if every_verdict and all(v == "pass" for v in every_verdict) else
                "fail" if "fail" in every_verdict else "unknown")
    for a, one in verdicts.items():
        for key, value in one.items():
            if value == "unknown":
                unknowns.add(f"B8 attempt {a}, bullet {key}: unknown")

    # B9: the four jobs expected, whether their folders are there or not.
    b9 = {"what": "B9 of experiments/phase4-step2/ACCEPTANCE.md, read from experiments/phase4-step2/github/"
                  f"{trial}/ by experiments/phase4-step2/github.py check",
          "how": "Each step's seconds are from GitHub's record of the job's steps, to the second. The setup's inner "
                 "steps are each from its start-action line's timestamp to its end-action line's, in the log; "
                 "duration_ms is given beside. The checks step's parts are from the log's timestamps. The rest is the "
                 "sum of the recorded times of every step but the setup, the checks and the comment, so that the sum "
                 "is a check and not true by construction. Before the sum is judged, what it rests on is checked "
                 "(the docstring of github.py says what); a job for which that does not hold is unknown.",
          "jobs": {}}
    sums = []
    for (n, a), one in sorted(attempts.items()):
        record, problems = job_times(one, roles.get(n), trial_problems + one.problems)
        unknowns.extend(problems)
        record["pull request"] = n
        record["checks named"] = roles.get(n)
        b9["jobs"][one.name] = record
        sums.append(record.get("sum", {}).get("verdict", "unknown"))
    sums += ["unknown"] * (EXPECTED_JOBS - len(sums))
    b9["the sum within five seconds"] = f"{sums.count('pass')} of {EXPECTED_JOBS}"
    b9["jobs not met"] = {"unknown": sums.count("unknown"), "fail": sums.count("fail")}
    b9_met = len(sums) == EXPECTED_JOBS and all(v == "pass" for v in sums)

    # The step's own pull request.
    if isinstance(own, int):
        kept = sorted((folder / f"pr{own}").glob("attempt*"))
        if not kept:
            unknowns.add(f"the step's own pull request {own} has no attempt kept")
        for path in kept:
            try:
                number = int(path.name[len("attempt"):])
            except ValueError:
                unknowns.add(f"the step's own pull request {own}: a folder {path.name} that is no attempt")
                continue
            one = Attempt(path, own, number)
            record, problems = own_pull_request(one)
            # Only what holds of a run of any workflow is asked of it: its setup and checks are of before the step.
            unknowns.extend(problems)
            b8.setdefault("the step's own pull request", []).append(record)
    else:
        unknowns.add("trial.json names no own pull request of the step")

    b8["unknown"] = b9["unknown"] = unknowns.items
    met = b8["B8"] == "pass"

    lines = [f"B8, pull request {subject} (fail-before alone) against {other} (both):"]
    for a, v in verdicts.items():
        lines.append(f"  attempt {a}: " + "  ".join(f"{key} {value}" for key, value in v.items()))
    for pair in b8["d: every pair of the kept and local fail-before.json"]:
        mark = "same" if pair["same bytes"] else "DIFFER" if pair["same bytes"] is False else "unknown"
        lines.append(f"    {mark:7} {pair['first']} ({(pair.get('first sha256') or '?')[:8]}) / {pair['second']} "
                     f"({(pair.get('second sha256') or '?')[:8]})")
    lines.append("  this machine's runs: " + ", ".join(
        f"{name} against {str(record['made against the base commit'])[:9]}" for name, record in runs_here.items()))
    lines.append(f"  B8: {b8['B8']}")
    lines.append(f"B9, the sum within five seconds: {b9['the sum within five seconds']}")
    lines += table(b9["jobs"])
    if unknowns.items:
        lines.append("Unknown:")
        lines += ["  " + item for item in unknowns.items]
    return b8, b9, lines, 0 if met and b9_met and not unknowns.items else 1


def read_trial(folder, unknowns):
    try:
        description = json.loads((folder / "trial.json").read_bytes())
    except (OSError, ValueError) as error:
        unknowns.add(f"trial: trial.json cannot be read ({type(error).__name__})")
        return {}
    if not isinstance(description, dict):
        unknowns.add("trial: trial.json is not a JSON object")
        return {}
    return description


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
    lines = [f"  {'':30}" + "".join(f"{title:>10}" for title in titles)]
    for label, keys in rows:
        values = [get(record, *keys) for record in jobs.values()]
        shown = ["-" if value is None else f"{value:.2f}" if isinstance(value, float) else str(value)
                 for value in values]
        lines.append(f"  {label:30}" + "".join(f"{one:>10}" for one in shown))
    for name, record in jobs.items():
        caches = record.get("caches", {})
        lines.append(f"  {name}: {caches.get('made in this run')} "
                     f"Restored: {', '.join(caches.get('restored', [])) or 'none'}."
                     f" Not found: {', '.join(caches.get('not found', [])) or 'none'}."
                     f" Saved: {', '.join(caches.get('saved', [])) or 'none'}.")
    return lines


# -------------------------------------------------------------------------------------------------------- self-test
#
# The cases of the outside review of this script, and controls that show the checks do not refuse good evidence. Each
# runs a copy of the script under test, laid out in a temporary folder as this checkout is, so that another version of
# it (--script) can be run on the same cases to show what it gives. Made-up values stand for what may not be kept;
# they are put together from pieces, so that this file does not hold them as they are.

MADE_UP_HOME = "/" + "Users" + "/" + "somebody"
MADE_UP_ADDRESS = "somebody" + "@" + "Example" + ".INVALID"

FAKE_GH_FOR_FETCH = r'''#!PYTHON
# A stand-in for gh for fetch: it answers from the files FAKE_GH_ANSWERS names, and changes nothing anywhere.
import json, os, re, shutil, sys
answers = json.load(open(os.environ["FAKE_GH_ANSWERS"]))
args = sys.argv[1:]
if args[:2] == ["run", "download"]:
    shutil.copytree(answers["download"], args[args.index("-D") + 1], dirs_exist_ok=True)
    sys.exit(0)
if args[:1] == ["api"]:
    path = next(one for one in args[1:] if one.startswith("repos/")).split("?")[0]
    for pattern, key in ((r"/actions/runs/\d+$", "latest"), (r"/attempts/\d+$", "run"), (r"/attempts/\d+/jobs$", "jobs"),
                         (r"/actions/runs/\d+/artifacts$", "artifacts"), (r"/actions/jobs/\d+/logs$", "log"),
                         (r"/issues/\d+/comments$", "comments"), (r"/contents/\.github/telltale\.json$", "configuration")):
        if re.search(pattern, path):
            if key == "latest":
                print(json.dumps(answers["latest"]))
            else:
                sys.stdout.buffer.write(open(answers[key], "rb").read())
            sys.exit(0)
print("the stand-in for gh has no answer for " + " ".join(args), file=sys.stderr)
sys.exit(1)
'''


def subject_and_other(folder):
    """The two pull requests of a kept trial: the one whose configuration names fail-before alone, and the other."""
    numbers = json.loads((folder / "trial.json").read_bytes())["pullRequests"]
    named = {n: checks_named(json.loads((folder / f"pr{n}" / "attempt1" / "configuration.json").read_bytes()))
             for n in numbers}
    alone = [n for n in numbers if named[n] == ["fail-before"]][0]
    return alone, [n for n in numbers if n != alone][0]


def make_control(base, target, telltale):
    """A copy of the kept trial in which the pull request that names both checks is given the other's
    fail-before.json, and its receipt and comment are made again from it as the run would have: so that every bullet
    can pass, and the checks are seen not to refuse evidence that holds together."""
    shutil.copytree(base, target)
    alone, both = subject_and_other(target)
    for a in EXPECTED_ATTEMPTS:
        mine, theirs = target / f"pr{alone}" / f"attempt{a}", target / f"pr{both}" / f"attempt{a}"
        shutil.copy(mine / "artifacts" / RECEIPT_FILES[0], theirs / "artifacts" / RECEIPT_FILES[0])
        attempt = Attempt(theirs, both, a)
        with tempfile.TemporaryDirectory(prefix="telltale-control-") as scratch:
            made, how = receipt_made_here(telltale, attempt, Path(scratch), True)
            if made is None:
                raise SystemExit(f"The control cannot be made: {how}")
            for name in ("receipt.md", "receipt.json", "receipt.sarif"):
                shutil.copy(made / name, theirs / "artifacts" / "telltale-receipt" / "receipt" / name)
            body = body_of_comment_sh(made / "receipt.md", both, attempt.run["head_sha"], attempt.base_commit(),
                                      Path(scratch) / "comment")
            if body is None:
                raise SystemExit("The control cannot be made: comment.sh made no body")
            comment = json.loads((theirs / "comments.json").read_bytes())[0]
            (theirs / comment["body"]).write_bytes(body)


def edit_json(path, change):
    data = json.loads(path.read_bytes())
    change(data)
    path.write_text(dump(data))


def edit_lines(path, change):
    path.write_text("".join(one + "\n" for one in change(path.read_text().splitlines())))


def renumber(folder, mapping):
    """The trial with its pull requests' numbers changed, as `mapping` says, in every file that names them."""
    for old in mapping:
        (folder / f"pr{old}").rename(folder / f".pr{old}")
    for old, new in mapping.items():
        (folder / f".pr{old}").rename(folder / f"pr{new}")
        for attempt in (folder / f"pr{new}").glob("attempt*"):
            def runs(data):
                for one in data["pull_requests"]:
                    one["number"] = mapping.get(one["number"], one["number"])
            edit_json(attempt / "run.json", runs)
            edit_json(attempt / "comments.json",
                      lambda data: [one.update({"pull request": mapping[one["pull request"]]}) for one in data])
            edit_lines(attempt / "log-lines.txt", lambda lines: [
                re.sub(r'(comment\.sh "\$GITHUB_REPOSITORY" )"(\d+)"',
                       lambda found: f'{found.group(1)}"{mapping.get(int(found.group(2)), found.group(2))}"', one)
                for one in lines])
    edit_json(folder / "trial.json", lambda data: data.update(
        pullRequests=[mapping.get(n, n) for n in data["pullRequests"]]))


def shifted(line, by):
    """A log line with its timestamp moved by `by` seconds."""
    found = LOG_LINE.match(line)
    moment = when(line) + datetime.timedelta(seconds=by)
    return moment.strftime("%Y-%m-%dT%H:%M:%S.%f") + "0Z " + found.group(3)


def raw_from_kept(kept, raw, repository="the/repository"):
    """A raw trial as fetch leaves one, made from a kept trial: what keep makes of it is the kept trial again."""
    raw.mkdir(parents=True)
    shutil.copy(kept / "trial.json", raw / "trial.json")
    for attempt in sorted(kept.glob("pr*/attempt*")):
        target = raw / attempt.parent.name / attempt.name
        target.mkdir(parents=True)
        shutil.copy(attempt / "run.json", target / "run.json")
        shutil.copy(attempt / "job.json", target / "jobs.json")
        shutil.copy(attempt / "artifacts.json", target / "artifacts.json")
        if (attempt / "artifacts").is_dir():
            shutil.copytree(attempt / "artifacts", target / "artifacts")
        shutil.copy(attempt / "log-lines.txt", target / "job.log")
        comments = [{"id": one["id"], "user": {"login": one["login"]},
                     "issue_url": f"https://api.github.com/repos/{repository}/issues/{one['pull request']}",
                     "created_at": one["created_at"], "updated_at": one["updated_at"],
                     "body": (attempt / one["body"]).read_bytes().decode("utf-8")}
                    for one in json.loads((attempt / "comments.json").read_bytes())]
        (target / "comments.json").write_text(json.dumps(comments, ensure_ascii=False))
        for name in ("configuration.json", "configuration-from.txt"):
            if (attempt / name).is_file():
                shutil.copy(attempt / name, target / name)
    for run in sorted(kept.glob("local/run*")):
        shutil.copytree(run, raw / "local" / run.name)


def same_tree(first, second):
    files = lambda root: {str(one.relative_to(root)): one.read_bytes() for one in root.rglob("*") if one.is_file()}
    return files(first) == files(second)


class Case:
    def __init__(self, name, kind, base, change, expect, detail=None):
        self.name, self.kind, self.base, self.change, self.expect, self.detail = name, kind, base, change, expect, detail


def expect_check(exit, b8, b9=None, reason=None, subject=None, bullets=None, no_unknown=False):
    """What a case of check is to give: its exit status, B8, B9's count, a text that must be among what it says is
    unknown or does not hold, which pull request is B8's, the bullets of each attempt, and that nothing is unknown."""
    def judge(status, records, said):
        if records is None:
            return False
        one8, one9 = records
        text = json.dumps(one8.get("unknown", [])) + json.dumps(one8) + json.dumps(one9)
        return (status == exit and one8.get("B8") == b8 and (b9 is None or one9.get("the sum within five seconds") == b9)
                and (reason is None or reason in text)
                and (subject is None or one8.get("the pull request of fail-before alone") == subject)
                and (bullets is None or one8.get("verdicts") == bullets)
                and (not no_unknown or not one8.get("unknown")))
    said = [f"exit {exit}", f"B8 {b8}"] + ([f"B9 {b9}"] if b9 else []) + ([f"pull request {subject} is B8's"]
                                                                           if subject else [])
    said += ([f"bullets {bullets}"] if bullets else []) + (["nothing unknown"] if no_unknown else [])
    said += [f"and says {reason!r}"] if reason else []
    return judge, ", ".join(said)


def times_detail(name):
    def detail(records):
        job = records[1]["jobs"].get(name, {})
        parts = job.get("fail-before's parts")
        if not isinstance(parts, dict):
            return f"{name}: {parts}"
        less = parts.get("the log's fail-before less the whole")
        return f"{name}: the log's fail-before less the whole {less}, sum of the parts {parts.get('sum of the parts')}"
    return detail


def setup_detail(name, which):
    def detail(records):
        job = records[1]["jobs"].get(name, {})
        summed = (job.get("setup") or {}).get("summed")
        bullet = (records[0].get("attempts", {}).get(which, {}).get("a") or {})
        steps = bullet.get("the setup's steps of the mutation tool")
        return f"{name}: setup summed {summed}; bullet a {bullet.get('verdict')}, the mutation tool's steps {steps}"
    return detail


def checks_detail(name):
    def detail(records):
        checks = records[1]["jobs"].get(name, {}).get("checks", {})
        return f"{name}: fail-before {checks.get('fail-before')} s, mutants line {checks.get('log', {}).get('the line of telltale mutants')!r}"
    return detail


def identity_detail(name, which):
    def detail(records):
        entry = records[0].get("attempts", {}).get(which, {}).get(name, {})
        holds = entry.get("what says the files are of this attempt", {})
        return f"{name}: what does not hold of it: {[key for key, held in holds.items() if not held]}"
    return detail


def check_cases(alone, both):
    mine, theirs = f"pr{alone}", f"pr{both}"
    job = lambda n, a: f"pull request {n}, attempt {a}"

    def copy_over(folder):
        for a in EXPECTED_ATTEMPTS:
            target = folder / theirs / f"attempt{a}"
            keep_files = {name: (target / name).read_bytes() for name in ("configuration.json",
                                                                         "configuration-from.txt")}
            shutil.rmtree(target)
            shutil.copytree(folder / mine / f"attempt{a}", target)
            for name, data in keep_files.items():
                (target / name).write_bytes(data)

    def other_run(folder):
        attempt = folder / mine / "attempt2"
        edit_json(attempt / "run.json", lambda data: data.update(id=4242))
        edit_json(attempt / "job.json", lambda data: data["jobs"][0].update(run_id=4242))
        edit_json(attempt / "artifacts.json", lambda data: [one["workflow_run"].update(id=4242)
                                                            for one in data["artifacts"]])

    def other_head(folder):
        attempt, head = folder / theirs / "attempt1", "1" * 40
        old = json.loads((attempt / "run.json").read_bytes())["head_sha"]
        edit_json(attempt / "run.json", lambda data: data.update(head_sha=head))
        edit_json(attempt / "job.json", lambda data: data["jobs"][0].update(head_sha=head))
        edit_json(attempt / "artifacts.json", lambda data: [one["workflow_run"].update(head_sha=head)
                                                            for one in data["artifacts"]])
        edit_lines(attempt / "log-lines.txt", lambda lines: [one.replace(f"  ref: {old}", f"  ref: {head}")
                                                             for one in lines])

    def comment_elsewhere(folder):
        edit_json(folder / mine / "attempt1" / "comments.json", lambda data: data[0].update({"pull request": both}))

    def attempts_one_and_three(folder):
        for n in (mine, theirs):
            (folder / n / "attempt2").rename(folder / n / "attempt3")
            edit_json(folder / n / "attempt3" / "run.json", lambda data: data.update(run_attempt=3))
            edit_json(folder / n / "attempt3" / "job.json", lambda data: data["jobs"][0].update(run_attempt=3))

    def times(change):
        def edit(folder):
            path = folder / mine / "attempt1" / "artifacts" / "telltale-times" / "fail-before-times.json"
            change(folder, path)
        return edit

    def empty_parts(folder, path):
        edit_json(path, lambda data: data.update(parts=[]))

    def times_of_attempt_two(folder, path):
        shutil.copy(folder / mine / "attempt2" / "artifacts" / "telltale-times" / "fail-before-times.json", path)

    def only_the_first(with_its_end):
        def edit(folder):
            def lines(given):
                kept = []
                for one in given:
                    text = LOG_LINE.match(one).group(3)
                    start, end = START_ACTION.match(text), END_ACTION.match(text)
                    if end and end.group(1).startswith("setup.") and not (with_its_end and end.group(1) == "setup.pins"):
                        continue
                    if start and start.group(2).startswith("setup.") and start.group(2) != "setup.pins":
                        continue
                    kept.append(one)
                return kept
            edit_lines(folder / mine / "attempt1" / "log-lines.txt", lines)
        return edit

    def end_before_start(folder):
        def lines(given):
            start = next(when(one) for one in given if "telltale mutants was not run" in one)
            return [shifted(one, (start - when(one)).total_seconds() - 1.05) if "telltale fail-before ended" in one
                    else one for one in given]
        edit_lines(folder / mine / "attempt1" / "log-lines.txt", lines)

    def not_run(folder):
        edit_lines(folder / mine / "attempt1" / "log-lines.txt", lambda lines: [
            re.sub(r"telltale fail-before ended with status \d+",
                   "telltale fail-before was not run: the configuration does not name it among the checks.", one)
            for one in lines])

    def remove(*parts):
        return lambda folder: shutil.rmtree(folder.joinpath(*parts))

    def own_removed(folder):
        own = json.loads((folder / "trial.json").read_bytes())["ownPullRequest"]
        for one in (folder / f"pr{own}").glob("attempt*"):
            shutil.rmtree(one)

    def run_attempt_wrong(folder):
        edit_json(folder / mine / "attempt2" / "run.json", lambda data: data.update(run_attempt=1))

    def no_local_run_against(which):
        def edit(folder):
            n = alone if which == "alone" else both
            base = json.loads((folder / f"pr{n}" / "attempt1" / "run.json").read_bytes())
            commit = [one["base"]["sha"] for one in base["pull_requests"] if one["number"] == n][0]
            description = json.loads((folder / "trial.json").read_bytes())
            for name, about in dict(description.get("localRuns", {})).items():
                if about.get("base") == commit:
                    shutil.rmtree(folder / "local" / name)
                    del description["localRuns"][name]
            (folder / "trial.json").write_text(dump(description))
        return edit

    def no_local_bases(folder):
        edit_json(folder / "trial.json", lambda data: data.pop("localRuns", None))

    def local_differs(folder):
        last = sorted((folder / "local").glob("run*"))[-1]
        edit_json(last / "fail-before.json", lambda data: data["tests"].update(passedWithTheChange=168))

    pass_all = {f"attempt {a}": {key: "pass" for key in "abcd"} for a in EXPECTED_ATTEMPTS}
    trial1 = {f"attempt {a}": {"a": "pass", "b": "pass", "c": "pass", "d": "fail"} for a in EXPECTED_ATTEMPTS}
    return [
        Case("the kept trial as it is", "check", "kept", None,
             expect_check(1, "fail", "4 of 4", bullets=trial1, no_unknown=True)),
        Case("control: the other pull request given the same fail-before.json, its receipt and comment made again",
             "check", "control", None, expect_check(0, "pass", "4 of 4", subject=alone, bullets=pass_all,
                                                    no_unknown=True)),
        Case(f"control renumbered: {alone} as 91 and {both} as 37", "check", "control",
             lambda folder: renumber(folder, {alone: 91, both: 37}),
             expect_check(0, "pass", "4 of 4", subject=91, bullets=pass_all, no_unknown=True)),
        Case(f"1: pull request {alone}'s files copied over {both}'s, but for {both}'s configuration", "check", "kept",
             copy_over, expect_check(1, "unknown", "0 of 4", reason="the two pull requests' runs are two runs")),
        Case(f"1: pull request {alone}'s attempt 2 of another run", "check", "control", other_run,
             expect_check(1, "unknown", "0 of 4", reason="a pull request's two attempts are of one run")),
        Case(f"1: pull request {both}'s attempt 1 of another head commit", "check", "control", other_head,
             expect_check(1, "unknown", "0 of 4", reason="all four are of one head commit")),
        Case(f"1: pull request {alone}'s comment said to be on {both}", "check", "control", comment_elsewhere,
             expect_check(1, "unknown", reason="every comment is on this pull request")),
        Case("1: attempts 1 and 3 in place of 1 and 2", "check", "control", attempts_one_and_three,
             expect_check(1, "unknown", "0 of 4", reason="each pull request has its attempts 1 and 2, and no other")),
        Case(f"2: pull request {alone}'s attempt 1 with a times file of no parts", "check", "control",
             times(empty_parts), expect_check(1, "pass", "3 of 4", reason="the times file has no parts"),
             times_detail(job(alone, 1))),
        Case(f"2: pull request {alone}'s attempt 1 with attempt 2's times file", "check", "control",
             times(times_of_attempt_two),
             expect_check(1, "pass", "3 of 4", reason="is not within one second of fail-before's time from the log"),
             times_detail(job(alone, 1))),
        Case(f"2: pull request {alone}'s attempt 1 with only the setup's first start-action line", "check", "control",
             only_the_first(False),
             expect_check(1, "unknown", "3 of 4", reason="not the 12 steps of action/setup/action.yml"),
             setup_detail(job(alone, 1), "attempt 1")),
        Case(f"2: pull request {alone}'s attempt 1 with only the setup's first inner step, its start and end lines",
             "check", "control", only_the_first(True),
             expect_check(1, "unknown", "3 of 4", reason="not the 12 steps of action/setup/action.yml"),
             setup_detail(job(alone, 1), "attempt 1")),
        Case(f"2: pull request {alone}'s attempt 1 with fail-before's end line before its start", "check", "control",
             end_before_start, expect_check(1, "pass", "3 of 4", reason="the checks step's lines are not in order"),
             checks_detail(job(alone, 1))),
        Case(f"2: pull request {alone}'s attempt 1 says fail-before was not run", "check", "control", not_run,
             expect_check(1, "pass", "3 of 4", reason="the log says telltale fail-before was not run"),
             checks_detail(job(alone, 1))),
        Case(f"2: pull request {both}'s attempt 2 not kept", "check", "control", remove(theirs, "attempt2"),
             expect_check(1, "unknown", "3 of 4", reason="its folder is not kept")),
        Case(f"5: pull request {both}'s attempt 1 not kept", "check", "control", remove(theirs, "attempt1"),
             expect_check(1, "unknown", "3 of 4", reason="its folder is not kept")),
        Case(f"5: pull request {alone}'s attempt 2 with a run.json of attempt 1", "check", "control",
             run_attempt_wrong, expect_check(1, "unknown", reason="not so that run.json is of this attempt"),
             identity_detail(job(alone, 2), "attempt 2")),
        Case("5: the step's own pull request's only attempt not kept", "check", "control", own_removed,
             expect_check(1, "pass", "4 of 4", reason="the step's own pull request 13 has no attempt kept")),
        Case(f"8: no run of this machine against pull request {alone}'s base commit", "check", "control",
             no_local_run_against("alone"),
             expect_check(1, "unknown", "4 of 4", reason=f"no run of this machine was made against pull request {alone}")),
        Case(f"8: no run of this machine against pull request {both}'s base commit", "check", "control",
             no_local_run_against("both"),
             expect_check(1, "unknown", "4 of 4", reason=f"no run of this machine was made against pull request {both}")),
        Case("8: trial.json without the base commit of each run of this machine", "check", "control", no_local_bases,
             expect_check(1, "unknown", "4 of 4", reason="(localRuns)")),
        Case("8: the last run of this machine with another fail-before.json", "check", "control", local_differs,
             expect_check(1, "fail", "4 of 4")),
    ]


def run_check_case(case, root, script, telltale, bases):
    folder = root / "cases" / case.name.replace("/", "-")[:60]
    shutil.copytree(bases[case.base], folder)
    if case.change:
        case.change(folder)
    out = root / "out" / folder.name
    out.mkdir(parents=True)
    stale = '{"stale": "a record of an earlier run"}\n'
    for name in ("b8-case.json", "b9-case.json"):
        (out / name).write_text(stale)
    done = subprocess.run([sys.executable, "-I", str(script), "check", "case", "--folder", str(folder), "--out",
                           str(out), "--telltale", str(telltale)], capture_output=True, text=True, cwd=root)
    records, seen = None, [f"exit {done.returncode}"]
    try:
        records = tuple(json.loads((out / name).read_text()) for name in ("b8-case.json", "b9-case.json"))
        if any("stale" in one for one in records):
            seen.append("the records of an earlier run are left as they were")
            records = None
    except (OSError, ValueError):
        seen.append("no records")
    if records:
        one8, one9 = records
        seen.append(f"B8 {one8.get('B8')} {json.dumps(one8.get('verdicts'))}")
        seen.append(f"B9 {one9.get('the sum within five seconds')}")
        seen.append(f"pull request {one8.get('the pull request of fail-before alone')} is B8's")
        unknown = one8.get("unknown") or []
        seen.append(f"{len(unknown)} unknown" + (f", first: {unknown[0]!r}" if unknown else ""))
        if case.detail:
            try:
                seen.append(case.detail(records))
            except Exception as error:  # a detail is only shown; it judges nothing
                seen.append(f"(no detail: {type(error).__name__})")
    error = [one for one in done.stderr.strip().splitlines() if one]
    if error:
        seen.append(f"stderr ends: {error[-1][:200]}")
    judge, wanted = case.expect
    return judge(done.returncode, records, seen), "; ".join(seen), wanted


def keep_cases(alone):
    receipt_json = f"pr{alone}/attempt1/artifacts/telltale-receipt/receipt/receipt.json"
    receipt_md = f"pr{alone}/attempt1/artifacts/telltale-receipt/receipt/receipt.md"

    def address(raw):
        path = raw / f"pr{alone}" / "attempt1" / "comments.json"
        comments = json.loads(path.read_bytes())
        comments[0]["body"] += "\nWritten by " + MADE_UP_ADDRESS + "\n"
        path.write_text(json.dumps(comments, ensure_ascii=False))

    def escaped(form, in_key):
        def edit(raw):
            path = raw / receipt_json
            value = form.join(MADE_UP_HOME.split("/")) + form + "project"
            text = path.read_text()
            added = f'"{value}": 1, ' if in_key else f'"note": "{value}", '
            path.write_text(text.replace("{", "{" + added, 1))
            json.loads(path.read_text())
        return edit

    def not_utf8(raw):
        (raw / receipt_md).write_bytes(("See " + MADE_UP_HOME + "/project\n").encode("utf-16"))

    return [
        Case("3: keep of the kept trial made raw again", "keep", None, None, "kept, the same files"),
        Case("3: keep with an address of e-mail whose domain is in capitals, in a comment", "keep", None, address,
             "not kept"),
        Case("3: keep with a path of this machine written with JSON's escaped slash, in a value", "keep", None,
             escaped("\\/", False), "not kept"),
        Case("3: keep with a path of this machine written with JSON's \\u002F, in a key", "keep", None,
             escaped("\\u002F", True), "not kept"),
        Case("3: keep with a receipt.md that is not UTF-8 (UTF-16) and holds a path of this machine", "keep", None,
             not_utf8, "not kept"),
    ]


def run_keep_case(case, root, script, kept, number):
    trial = f"keep{number}"
    raw = root / ".work" / "phase4-step2" / "github" / trial
    raw_from_kept(kept, raw)
    if case.change:
        case.change(raw)
    done = subprocess.run([sys.executable, "-I", str(script), "keep", trial], capture_output=True, text=True, cwd=root)
    target = root / "experiments" / "phase4-step2" / "github" / trial
    seen = [f"exit {done.returncode}", "a folder kept" if target.exists() else "no folder kept"]
    lines = done.stdout.strip().splitlines()
    if len(lines) > 1:
        seen.append(f"it says: {lines[1].strip()[:160]}")
    if case.expect == "kept, the same files":
        same = target.exists() and same_tree(target, kept)
        seen.append("the same files as the kept trial" if same else "not the same files as the kept trial")
        ok = done.returncode == 0 and same
    else:
        ok = done.returncode == 1 and not target.exists()
    return ok, "; ".join(seen), "exit 0 and the same files as the kept trial" if case.expect.startswith("kept") \
        else "exit 1 and no folder kept"


def fetch_cases(alone):
    return [
        Case(f"4: fetch of pull request {alone}'s attempt 2, every answer of attempt 2", "fetch", None,
             {"run": 2, "jobs": 2, "log": 2, "artifacts": 2, "download": 2}, "kept"),
        Case(f"4: fetch of pull request {alone}'s attempt 2, with the artifacts' manifest and download of attempt 1",
             "fetch", None, {"run": 2, "jobs": 2, "log": 2, "artifacts": 1, "download": 1}, "not kept"),
        Case(f"4: fetch of pull request {alone}'s attempt 2, with a log of attempt 2 that names no artifact uploaded",
             "fetch", None, {"run": 2, "jobs": 2, "log": "none", "artifacts": 2, "download": 2}, "not kept"),
        Case(f"4: fetch of pull request {alone}'s attempt 2, with a download that has another artifact's folder too",
             "fetch", None, {"run": 2, "jobs": 2, "log": 2, "artifacts": 2, "download": "extra"}, "not kept"),
    ]


def run_fetch_case(case, root, script, kept, alone, number):
    trial = f"fetch{number}"
    answers_folder = root / "answers" / trial
    raw = answers_folder / "raw"
    raw_from_kept(kept, raw)
    attempt = lambda a: raw / f"pr{alone}" / f"attempt{a}"
    run = json.loads((attempt(2) / "run.json").read_bytes())
    answers = {"latest": {"run_attempt": 2, "status": "completed"},
               "comments": str(attempt(2) / "comments.json"),
               "configuration": str(attempt(2) / "configuration.json")}
    for key, name in (("run", "run.json"), ("jobs", "jobs.json"), ("artifacts", "artifacts.json")):
        answers[key] = str(attempt(case.change[key]) / name)
    if case.change["log"] == "none":
        log = answers_folder / "job.log"
        log.write_text("".join(one + "\n" for one in (attempt(2) / "job.log").read_text().splitlines()
                               if not UPLOADED.search(one)))
        answers["log"] = str(log)
    else:
        answers["log"] = str(attempt(case.change["log"]) / "job.log")
    if case.change["download"] == "extra":
        download = answers_folder / "download"
        shutil.copytree(attempt(2) / "artifacts", download)
        (download / "telltale-logs").mkdir()
        (download / "telltale-logs" / "log.txt").write_text("a log\n")
        answers["download"] = str(download)
    else:
        answers["download"] = str(attempt(case.change["download"]) / "artifacts")
    (answers_folder / "answers.json").write_text(json.dumps(answers))
    env = dict(os.environ, PATH=f"{root / 'bin'}:{os.environ['PATH']}",
               FAKE_GH_ANSWERS=str(answers_folder / "answers.json"))
    done = subprocess.run([sys.executable, "-I", str(script), "fetch", trial, str(alone), str(run["id"]), "2",
                           "--repo", "the/repository"], capture_output=True, text=True, cwd=root, env=env)
    target = root / ".work" / "phase4-step2" / "github" / trial / f"pr{alone}" / "attempt2"
    seen = [f"exit {done.returncode}", "a folder kept" if target.exists() else "no folder kept"]
    said = (done.stdout.strip() or done.stderr.strip()).splitlines()
    if said:
        seen.append(f"it says: {said[-1][:220]}")
    ok = (done.returncode == 0 and target.is_dir()) if case.expect == "kept" else (
        done.returncode == 1 and not target.exists())
    return ok, "; ".join(seen), "exit 0 and the folder kept" if case.expect == "kept" else "exit 1 and no folder kept"


def setup_steps_case():
    names = [found.group(1).strip() for found in re.finditer(r"^\s*- name: (.+)$", SETUP_YML.read_text(), re.M)]
    ok = names == list(SETUP_STEPS)
    return ok, f"action/setup/action.yml has {len(names)} steps" + ("" if ok else f": {names}"), \
        f"the {len(SETUP_STEPS)} of SETUP_STEPS, in their order"


def self_test(script, trial_folder, telltale):
    script = Path(script).resolve() if script else Path(__file__).resolve()
    kept = Path(trial_folder).resolve() if trial_folder else KEPT / "trial1"
    telltale = Path(telltale).resolve()
    if not telltale.is_file():
        print(f"No telltale at {telltale}: build it with swift build -j 4, or give --telltale. Nothing is run.")
        return 1
    print(f"Self-test of {script.name}" + ("" if script == Path(__file__).resolve() else ", a given version") +
          f", on {kept.name}{'' if trial_folder is None else ', a given kept trial'}:")
    results = []
    with tempfile.TemporaryDirectory(prefix="telltale-self-test-") as scratch:
        root = Path(scratch)
        (root / "experiments" / "phase4-step2").mkdir(parents=True)
        under_test = root / "experiments" / "phase4-step2" / "github.py"
        shutil.copy(script, under_test)
        (root / "action").mkdir()
        shutil.copy(COMMENT_SH, root / "action" / "comment.sh")
        (root / "bin").mkdir()
        (root / "bin" / "gh").write_text(FAKE_GH_FOR_FETCH.replace("PYTHON", sys.executable, 1))
        (root / "bin" / "gh").chmod(0o755)
        bases = {"kept": root / "bases" / "kept", "control": root / "bases" / "control"}
        shutil.copytree(kept, bases["kept"])
        make_control(bases["kept"], bases["control"], telltale)
        alone, both = subject_and_other(bases["kept"])

        ok, seen, wanted = setup_steps_case()
        results.append(("SETUP_STEPS are the steps of action/setup/action.yml", ok, seen, wanted))
        print_case(results[-1])
        for case in check_cases(alone, both):
            results.append((case.name, *run_check_case(case, root, under_test, telltale, bases)))
            print_case(results[-1])
        for number, case in enumerate(keep_cases(alone), 1):
            results.append((case.name, *run_keep_case(case, root, under_test, bases["kept"], number)))
            print_case(results[-1])
        for number, case in enumerate(fetch_cases(alone), 1):
            results.append((case.name, *run_fetch_case(case, root, under_test, bases["kept"], alone, number)))
            print_case(results[-1])
    good = sum(1 for one in results if one[1])
    print(f"{good} of {len(results)} cases as they should be.")
    return 0 if good == len(results) else 1


def print_case(result):
    name, ok, seen, wanted = result
    print(f"{'as it should be' if ok else 'NOT as it should be'}: {name}\n    gave: {seen}\n    wanted: {wanted}")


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
    one = commands.add_parser("self-test")
    one.add_argument("--script")
    one.add_argument("--trial")
    one.add_argument("--telltale", default=str(TELLTALE))
    arguments = parser.parse_args()
    if arguments.command == "fetch":
        return fetch(arguments.trial, arguments.pull_request, arguments.run, arguments.attempt, arguments.repo)
    if arguments.command == "keep":
        return keep(arguments.trial)
    if arguments.command == "self-test":
        return self_test(arguments.script, arguments.trial, arguments.telltale)
    return check(arguments.trial, arguments.folder, arguments.out, arguments.telltale)


if __name__ == "__main__":
    sys.exit(main())
