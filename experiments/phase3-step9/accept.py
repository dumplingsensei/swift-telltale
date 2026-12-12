#!/usr/bin/env python3
"""Phase 3, step 9: checks K2 to K6 and K8 of ACCEPTANCE.md on this machine, against answers of GitHub made up here.

    swift build -j 4
    brew install cmark-gfm                                     # for K5, which is unknown without it
    python3 experiments/phase3-step9/accept.py                 # under a minute, and swift test, about ten seconds more
    python3 experiments/phase3-step9/accept.py --no-swift-test # K8 is then unknown
    python3 experiments/phase3-step9/accept.py make-cases      # writes cases/k5/ again from step 7's outputs

It runs the steps of .github/workflows/telltale-fork-comment.yml themselves, read from that file: each step's `if:`,
`env:`, `with:` and `run:` text is taken as the file has it. A narrow reader accounts for every line of the file: a
comment or a blank line is passed over, a line of a step's script is run, and every other line is compared with what
the runner expects, a second copy of the workflow's text kept here. A key it does not expect, at any level, stops it
with an error, and so does a step's `if:` it does not know, an expression it does not know, or a step that uses an
action it has no stand-in for; the case it stops is failed. The job's `if:` is read as GitHub reads it, for the case's
made-up event, and a job it leaves out runs no step. Each `run:` is run with bash -e, as GitHub runs a step with no
shell named, with its `env:` filled from a made-up event. Each step's output is then read as a runner reads it for
commands: outside a block of stop-commands, a line it would take for a command must be one of the workflow's own, and
no line may show text of the fork's files. The actions are
stood in for: the checkout makes base/ a link to this repository, the setup gives this build of telltale, and the
upload notes what would be kept. A fake `gh`, first on PATH, serves made-up answers of GitHub's API and records every
call it gets, so that "nothing is posted" is seen as no POST, PATCH or DELETE recorded. The made-up artifacts are zips
made here and served from .work. The inputs of K5 are files, in cases/k5/, made from step 7's outputs of the runner
by make-cases; the run checks that they are what make-cases makes.

Every step runs under macOS's sandbox-exec, with a profile that lets it write only in its case's folder, where the
fake gh's record is too, and kills a process that writes anywhere else. If sandbox-exec cannot be used, the steps run
without it, and K4's "nothing is written outside the folder" is unknown.

K5 renders each receipt and each comment posted with cmark-gfm, GitHub's own fork of CommonMark, and reads the HTML.
Without cmark-gfm on PATH, K5 is unknown.

K2 runs comment.sh as it was before this step, at the commit named below, and as it is, with the same arguments,
and compares the calls and the comments' bytes.

The runner checks itself too: it runs a case on copies of the workflow changed so that they should not pass, and
each must fail. Among them are a job's `if:` that GitHub would read otherwise, a key added that would make GitHub run
the steps otherwise, and the receipt step without its stop of commands.

What it makes is in .work/phase3-step9/, whose cases and zips it removes first. One line for each expectation,
with its count of cases, and a line for each case under it. It ends with 1 if one is not met or is unknown. K1
(actionlint and shellcheck) and K7 (reading the workflow) are not run here.
"""
import base64
import html.parser
import io
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import warnings
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WORK = ROOT / ".work" / "phase3-step9"
TELLTALE = ROOT / ".build" / "out" / "Products" / "Debug" / "telltale"
COMMENT = ROOT / "action" / "comment.sh"
NOTE = ROOT / "action" / "fork-note.md"
WORKFLOW = ROOT / ".github" / "workflows" / "telltale-fork-comment.yml"
STEP7 = ROOT / "experiments" / "phase3-step7" / "runner"
CASES = HERE / "cases" / "k5"

REPOSITORY = "example/project"
HEAD_REPOSITORY = "someone/fork"
BRANCH = "feature"
RUN = "4242"
NUMBER = 17
ARTIFACT_ID = 99
# When the attempt of the run started, as GitHub gives it, and when its artifact was made.
STARTED = "2026-12-12T10:00:00Z"
MADE = "2026-12-12T10:20:00Z"
EARLIER = "2026-12-12T09:30:00Z"
# When an artifact of a later attempt was made, as GitHub gives it.
LATER = "2026-12-12T11:20:00Z"
HEAD_911 = "6a2c3e1265f7482cb99cf0405008de83d0861927"
HEAD_908 = "6571a8555fc4b7956d007743b3c67bccd8a5f018"
# The commit of main before this step, whose comment.sh is the one K2 compares with.
BEFORE = "d303df3"
MARKER = "<!-- telltale-receipt -->"
NOTE_TEXT = ("**From a fork.** The checks ran in this pull request's own run, with its own code and workflow, and this "
             "comment is made from the two files that run kept. Nothing checks that the run wrote them truthfully.")

FAKE_GH = r'''#!/usr/bin/env python3
# A stand-in for `gh api`: it records each call and answers from a list made up for the case.
import base64, json, os, sys
args = sys.argv[1:]
call = {"argv": args, "method": "GET", "path": None, "fields": {}, "bodies": {}}
if not args or args[0] != "api":
    sys.exit(64)
at = 1
while at < len(args):
    one = args[at]
    if one in ("-X", "--method"):
        call["method"] = args[at + 1]; at += 2
    elif one in ("-f", "-F"):
        name, value = args[at + 1].split("=", 1)
        if one == "-F" and value.startswith("@"):
            call["bodies"][name] = base64.b64encode(open(value[1:], "rb").read()).decode()
        else:
            call["fields"][name] = value
        at += 2
    elif one == "--jq":
        call["jq"] = args[at + 1]; at += 2
    elif one == "--paginate":
        call["paginate"] = True; at += 1
    elif call["path"] is None and not one.startswith("-"):
        call["path"] = one; at += 1
    else:
        sys.stderr.write("fake gh: an argument it does not know\n"); sys.exit(64)
with open(os.environ["FAKE_GH_LOG"], "a") as log:
    log.write(json.dumps(call) + "\n")
for answer in json.load(open(os.environ["FAKE_GH_ANSWERS"])):
    if answer["method"] == call["method"] and answer["path"] == call["path"] and answer.get("fields", call["fields"]) == call["fields"]:
        try:
            if "file" in answer:
                with open(answer["file"], "rb") as served:
                    while True:
                        chunk = served.read(65536)
                        if not chunk:
                            break
                        sys.stdout.buffer.write(chunk)
            else:
                sys.stdout.write(answer.get("stdout", ""))
            sys.stdout.flush()
        except BrokenPipeError:
            os._exit(141)
        sys.stderr.write(answer.get("stderr", ""))
        sys.exit(answer.get("status", 0))
if call["method"] == "POST":
    print("Made comment 9001"); sys.exit(0)
if call["method"] == "PATCH":
    print("Changed comment " + call["path"].rsplit("/", 1)[1]); sys.exit(0)
if call["method"] == "DELETE":
    sys.exit(0)
sys.stderr.write("fake gh: gh: Not Found (HTTP 404)\n")
sys.exit(1)
'''


# ---------------------------------------------------------------------------------------------- made-up GitHub


def pull(number=NUMBER, sha=HEAD_911, head_repository=HEAD_REPOSITORY, branch=BRANCH, base=REPOSITORY, state="open"):
    return {"number": number, "state": state, "head": {"sha": sha, "ref": branch, "repo": {"full_name": head_repository}},
            "base": {"ref": "main", "repo": {"full_name": base}}}


def pulls_answer(listing, branch=BRANCH):
    return {"method": "GET", "path": f"repos/{REPOSITORY}/pulls",
            "fields": {"state": "open", "head": f"someone:{branch}", "per_page": "100"}, "stdout": json.dumps(listing)}


def still_answer(one, number=NUMBER, status=0):
    """GitHub's answer for the one pull request, as the step right before the post asks for it."""
    answer = {"method": "GET", "path": f"repos/{REPOSITORY}/pulls/{number}", "fields": {}, "status": status}
    if status:
        answer["stderr"] = "gh: Server Error (HTTP 502)\n"
    else:
        answer["stdout"] = json.dumps(one)
    return answer


def run_answer(attempt=1, head=HEAD_911):
    """The run as GitHub has it now: at which attempt, and of which head commit."""
    return {"method": "GET", "path": f"repos/{REPOSITORY}/actions/runs/{RUN}", "fields": {},
            "stdout": json.dumps({"id": int(RUN), "run_attempt": attempt, "head_sha": head})}


def attempt_answer(attempt=1, started=STARTED):
    return {"method": "GET", "path": f"repos/{REPOSITORY}/actions/runs/{RUN}/attempts/{attempt}", "fields": {},
            "stdout": json.dumps({"id": int(RUN), "run_attempt": attempt, "run_started_at": started})}


def artifacts_answer(artifacts):
    # Two pages, as `gh api --paginate` writes them: one JSON value after another.
    pages = [{"total_count": len(artifacts), "artifacts": artifacts[:1]},
             {"total_count": len(artifacts), "artifacts": artifacts[1:]}]
    return {"method": "GET", "path": f"repos/{REPOSITORY}/actions/runs/{RUN}/artifacts", "fields": {"per_page": "100"},
            "stdout": "".join(json.dumps(page) for page in pages)}


def artifact(name="telltale-receipt", size=1000, number=ARTIFACT_ID, expired=False, made=MADE):
    one = {"id": number, "name": name, "size_in_bytes": size, "expired": expired}
    if made is not None:
        one["created_at"] = made
    return one


def zip_answer(path, number=ARTIFACT_ID):
    return {"method": "GET", "path": f"repos/{REPOSITORY}/actions/artifacts/{number}/zip", "fields": {},
            "file": str(path)}


def comments_answer(stdout="", number=NUMBER):
    return {"method": "GET", "path": f"repos/{REPOSITORY}/issues/{number}/comments", "fields": {}, "stdout": stdout}


def github(listing=None, artifacts=None, served=None, recheck=None, attempt=1, branch=BRANCH, more=(), head=HEAD_911,
           run_now=None):
    """GitHub's answers for one case: the open pull requests with the head, the run as it is now, the attempt, its
    artifacts, the zip, the pull request asked for again, and its comments. By default, the one pull request and 911's
    files, and the run at the attempt asked for. `run_now`: what GitHub's answer for the run is to say instead."""
    return [pulls_answer([pull()] if listing is None else listing, branch),
            run_answer(**{"attempt": attempt, "head": head, **(run_now or {})}), attempt_answer(attempt),
            artifacts_answer([artifact()] if artifacts is None else artifacts),
            zip_answer(served or WORK / "zips" / "real-911.zip"),
            still_answer(pull() if recheck is None else recheck), comments_answer(), *more]


def event(branch=BRANCH, head=HEAD_911, head_repository=HEAD_REPOSITORY, attempt=1, kind="pull_request"):
    """The part of a workflow_run event the workflow reads. A head repository of None is one GitHub gives as null."""
    return {"workflow_run": {"id": int(RUN), "run_attempt": attempt, "event": kind, "head_branch": branch,
                             "head_sha": head,
                             "head_repository": None if head_repository is None else {"full_name": head_repository}}}


def zipped(members):
    """A zip of (name, bytes, mode) members, as upload-artifact makes one: deflated, with Unix modes."""
    buffer = io.BytesIO()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # a name given twice is what one case is for
        with zipfile.ZipFile(buffer, "w") as archive:
            for name, data, mode in members:
                info = zipfile.ZipInfo(name, date_time=(2026, 12, 12, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.create_system = 3
                info.external_attr = mode << 16
                archive.writestr(info, data)
    return buffer.getvalue()


def file_member(name, data):
    return (name, data, stat.S_IFREG | 0o644)


def real_members(pr="911"):
    return [file_member("mutants.json", (STEP7 / pr / "mutants.json").read_bytes()),
            file_member("fail-before.json", (STEP7 / pr / "fail-before.json").read_bytes()),
            file_member("receipt/receipt.md", b"# what the run made\n")]


def lying_size(data, name, said):
    """The zip with the unpacked size of `name` given as `said` in its directory and its local header."""
    data = bytearray(data)
    with zipfile.ZipFile(io.BytesIO(bytes(data))) as archive:
        local = archive.getinfo(name).header_offset
    data[local + 22:local + 26] = said.to_bytes(4, "little")
    at = data.find(b"PK\x01\x02")
    while at >= 0:
        length = int.from_bytes(data[at + 28:at + 30], "little")
        if bytes(data[at + 46:at + 46 + length]) == name.encode():
            data[at + 24:at + 28] = said.to_bytes(4, "little")
        at = data.find(b"PK\x01\x02", at + 4)
    return bytes(data)


# ---------------------------------------------------------------------------------------------- the workflow's steps


class Shape(Exception):
    """The workflow is not of the shape the reader knows, or a step asks for what the runner cannot stand in for. The
    case it stops fails."""


STEP_KEYS = ("name", "id", "if", "uses", "timeout-minutes", "with", "env", "run")

# What the runner expects of the workflow, for every line that is not a comment, a blank line or a line of a step's
# script. The lines up to the steps are compared one for one, and each step's keys and values in their order. This is a
# second copy of the workflow's text on purpose: a change to the workflow has to be made here too, so that it is looked
# at twice. Any key not here, at any level, stops the runner: defaults, env or a container for the workflow or the job,
# a second job, a shell or a working directory for a step, an anchor or an alias.
EXPECTED_HEAD = [
    "name: telltale fork comment",
    "on:",
    "  workflow_run:",
    "    workflows: [telltale]",
    "    types: [completed]",
    "permissions:",
    "  contents: read",
    "  actions: read",
    "  pull-requests: write",
    "jobs:",
    "  comment:",
    "    if: github.event.workflow_run.event == 'pull_request' && github.event.workflow_run.head_repository.full_name "
    "!= github.repository",
    "    runs-on: macos-15",
    "    timeout-minutes: 30",
    "    concurrency:",
    "      group: telltale-fork-comment-${{ github.event.workflow_run.head_repository.full_name }}-"
    "${{ github.event.workflow_run.head_branch }}-${{ github.event.workflow_run.head_sha }}",
    "      cancel-in-progress: false",
    "    steps:",
]
EVENT_ENV = [("HEAD_REPOSITORY", "${{ github.event.workflow_run.head_repository.full_name }}"),
             ("HEAD_BRANCH", "${{ github.event.workflow_run.head_branch }}"),
             ("HEAD_SHA", "${{ github.event.workflow_run.head_sha }}")]
# A step's run is given as "|", which is all of it that is compared.
EXPECTED_STEPS = [
    [("name", "Check out the default branch, for the scripts and the setup"), ("uses", "actions/checkout@v4"),
     ("with", [("ref", "${{ github.sha }}"), ("path", "base"), ("persist-credentials", "false")])],
    [("name", "Find the pull request and take the two files from the run's artifact"), ("id", "outputs"),
     ("env", [("GH_TOKEN", "${{ github.token }}"), ("RUN_ID", "${{ github.event.workflow_run.id }}"),
              ("RUN_ATTEMPT", "${{ github.event.workflow_run.run_attempt }}"), *EVENT_ENV]),
     ("run", "|")],
    [("name", "Set up, from the default branch"), ("id", "setup"), ("if", "steps.outputs.outputs.post == 'true'"),
     ("uses", "./base/action/setup")],
    [("name", "Make the receipt from the two files"), ("id", "receipt"), ("if", "steps.outputs.outputs.post == 'true'"),
     ("timeout-minutes", "5"), ("env", [("TELLTALE", "${{ steps.setup.outputs.telltale }}")]), ("run", "|")],
    [("name", "Check that the pull request is still the one, right before posting"), ("id", "still"),
     ("if", "steps.outputs.outputs.post == 'true'"),
     ("env", [("GH_TOKEN", "${{ github.token }}"), ("NUMBER", "${{ steps.outputs.outputs.number }}"), *EVENT_ENV]),
     ("run", "|")],
    [("name", "Post the receipt on the pull request"), ("id", "post"), ("if", "steps.still.outputs.post == 'true'"),
     ("env", [("GH_TOKEN", "${{ github.token }}"), ("NUMBER", "${{ steps.outputs.outputs.number }}"),
              ("RUN_ID", "${{ github.event.workflow_run.id }}"), ("HEAD_SHA", "${{ github.event.workflow_run.head_sha }}")]),
     ("run", "|")],
    [("name", "Keep the receipt"), ("id", "keep"), ("if", "always() && steps.receipt.outcome == 'success'"),
     ("uses", "actions/upload-artifact@v4"),
     ("with", [("name", "telltale-receipt"), ("path", "${{ runner.temp }}/receipt/receipt.md"),
               ("if-no-files-found", "error")])],
]


def skipped(line):
    """Whether a line outside a step's script is one the reader may pass over: blank, or a comment."""
    return not line.strip() or line.lstrip(" ").startswith("#")


def workflow_job(path, expected=True):
    """The job of the workflow at `path`: its `if:` text and its steps, as dictionaries of their keys. `with` and `env`
    are dictionaries of plain strings, and `run` is the text of its block. Every line is accounted for: one that is not
    blank, a comment or a line of a step's script is compared with the expected text above, and anything the reader
    does not know is refused. With `expected` false nothing is compared, for the runner's own check of what running the
    steps catches."""
    lines = path.read_text().split("\n")
    if any("\t" in line for line in lines):
        raise Shape("the workflow has a tab in it")
    starts = [at for at, line in enumerate(lines) if line == "    steps:"]
    if len(starts) != 1:
        raise Shape("the workflow does not have one list of steps")
    head = [line for line in lines[:starts[0] + 1] if not skipped(line)]
    conditions = [line[len("    if: "):] for line in head if line.startswith("    if: ")]
    if len(conditions) != 1:
        raise Shape("the workflow's job does not have one if")
    steps = workflow_steps(lines, starts[0] + 1)
    if expected:
        for at, (line, want) in enumerate(zip(head + [None] * len(EXPECTED_HEAD), EXPECTED_HEAD + [None] * len(head))):
            if line != want:
                raise Shape(f"the workflow's line {at + 1} before its steps, not counting comments and blank lines, is "
                            f"{line!r} where the runner expects {want!r}")
        shapes = [[(key, list(value.items()) if isinstance(value, dict) else ("|" if key == "run" else value))
                   for key, value in step.items()] for step in steps]
        for at, (shape, want) in enumerate(zip(shapes + [None] * len(EXPECTED_STEPS), EXPECTED_STEPS + [None] * len(shapes))):
            if shape != want:
                raise Shape(f"the workflow's step {at + 1} is {shape!r} where the runner expects {want!r}")
    return {"if": conditions[0], "steps": steps}


def workflow_steps(lines, at):
    """The steps from line `at` on, to the end of the file. A line that is not a step's key, a value of its `with` or
    `env`, a line of its script, a comment or blank stops the reader."""
    steps, step = [], None
    while at < len(lines):
        line = lines[at]
        indent = len(line) - len(line.lstrip(" "))
        body = line[indent:]
        if skipped(line):
            at += 1
            continue
        if indent == 6 and body.startswith("- "):
            step = {}
            steps.append(step)
            body = body[2:]
        elif not (indent == 8 and step is not None):
            raise Shape(f"line {at + 1} of the workflow is not where a step's key is: {line!r}")
        key = re.fullmatch(r"([a-z-]+):(?: (.*))?", body)
        if not key or key.group(1) not in STEP_KEYS or key.group(1) in step:
            raise Shape(f"line {at + 1} of the workflow is not a step's key the reader knows, once: {line!r}")
        name, value = key.group(1), key.group(2) or ""
        at += 1
        if name in ("with", "env"):
            if value:
                raise Shape(f"line {at} of the workflow gives {name} on one line")
            mapping = {}
            while at < len(lines) and lines[at].startswith(" " * 10) and lines[at][10:11] not in (" ", ""):
                pair = re.fullmatch(r"([A-Za-z_][A-Za-z0-9_-]*): (\S.*)", lines[at][10:])
                if not pair or pair.group(1) in mapping or not plain(pair.group(2)):
                    raise Shape(f"line {at + 1} of the workflow is not a plain key and value: {lines[at]!r}")
                mapping[pair.group(1)] = pair.group(2)
                at += 1
            if not mapping:
                raise Shape(f"line {at} of the workflow gives an empty {name}")
            step[name] = mapping
        elif name == "run":
            if value != "|":
                raise Shape(f"line {at} of the workflow gives run other than as a block")
            block = []
            while at < len(lines) and (not lines[at].strip() or lines[at].startswith(" " * 10)):
                block.append(lines[at][10:])
                at += 1
            while block and not block[-1]:
                block.pop()
            # YAML takes a block's indent from its first line: one indented more would make the reader's lines others.
            if not block or block[0].startswith(" "):
                raise Shape(f"line {at} of the workflow gives an empty run, or one whose first line is not at its indent")
            step["run"] = "\n".join(block) + "\n"
        else:
            if not plain(value):
                raise Shape(f"line {at} of the workflow gives {name} as other than a plain value: {value!r}")
            step[name] = value
    for step in steps:
        if ("uses" in step) == ("run" in step) or "name" not in step:
            raise Shape(f"a step does not have a name and one of uses and run: {step.get('name')!r}")
    if not steps:
        raise Shape("the workflow has no steps")
    return steps


def plain(value):
    """Whether a value is a plain scalar, read as the text it is: not quoted, not a block, no comment after it."""
    return bool(value) and value[0] not in "'\"|>&*!%@`{[#" and " #" not in value and value == value.strip()


EXPRESSION = re.compile(r"\$\{\{ (.*?) \}\}")


def expression(name, job):
    """The value of one expression the workflow's env and with use, as GitHub would put it in."""
    if name == "github.token":
        return "a-token-made-up-here"
    if name == "github.sha":
        return job["sha"]
    if name == "runner.temp":
        return str(job["runner-temp"])
    found = re.fullmatch(r"github\.event\.workflow_run\.([a-z_]+(?:\.[a-z_]+)*)", name)
    if found:
        value = job["event"]["workflow_run"]
        for part in found.group(1).split("."):
            value = value.get(part) if isinstance(value, dict) else None
        if isinstance(value, (dict, list, bool)):
            raise Shape(f"the expression {name} is not of a string or a number")
        return "" if value is None else str(value)
    found = re.fullmatch(r"steps\.([a-z]+)\.outputs\.([a-z-]+)", name)
    if found:
        return job["outputs"].get(found.group(1), {}).get(found.group(2), "")
    raise Shape(f"an expression the runner does not know: {name}")


def filled(text, job):
    return EXPRESSION.sub(lambda found: expression(found.group(1), job), text)


# ---------------------------------------------------------------------------------------------- the job's if


def job_runs(condition, given_event):
    """Whether GitHub runs the job for the event, as it reads the job's `if:`: with no status function in it, it is
    success() and the condition, and success() holds for a job that needs none. What the condition may hold is what the
    workflow's has: a property of github, a string in single quotes, ==, !=, &&, || and !, and parentheses."""
    tokens, at = [], 0
    for found in re.finditer(r" *(==|!=|&&|\|\||!|\(|\)|'(?:[^']|'')*'|[A-Za-z_][A-Za-z0-9_.-]*)", condition):
        if found.start() != at:
            break
        tokens.append(found.group(1))
        at = found.end()
    if not tokens or condition[at:].strip():
        raise Shape(f"the job's if holds what the runner does not read: {condition!r}")
    context = {"github": {"event": given_event, "event_name": "workflow_run", "repository": REPOSITORY}}
    at = [0]

    def peek():
        return tokens[at[0]] if at[0] < len(tokens) else None

    def take():
        at[0] += 1
        return tokens[at[0] - 1]

    def primary():
        token = take() if peek() is not None else None
        if token == "(":
            value = either()
            if take() != ")":
                raise Shape(f"the job's if has a parenthesis that is not closed: {condition!r}")
            return value
        if token is not None and token.startswith("'"):
            return token[1:-1].replace("''", "'")
        if token is None or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.-]*", token) or token.split(".")[0] not in context:
            raise Shape(f"the job's if names what the runner does not know: {token!r}")
        value = context
        for part in token.split("."):
            value = value.get(part) if isinstance(value, dict) else None
        return value

    def compared():
        left = primary()
        if peek() in ("==", "!="):
            operator = take()
            same = equal(left, primary())
            return same if operator == "==" else not same
        return left

    def negated():
        if peek() == "!":
            take()
            return not truthy(negated())
        return compared()

    def both():
        value = negated()
        while peek() == "&&":
            take()
            right = negated()
            value = right if truthy(value) else value
        return value

    def either():
        value = both()
        while peek() == "||":
            take()
            right = both()
            value = value if truthy(value) else right
        return value

    value = either()
    if at[0] != len(tokens):
        raise Shape(f"the job's if has more than the runner reads: {condition!r}")
    return truthy(value)


def as_number(value):
    """A value as GitHub's expressions make it a number to compare it with one of another type."""
    if value is None:
        return 0.0
    if isinstance(value, bool):
        return 1.0 if value else 0.0
    if isinstance(value, (int, float)):
        return float(value)
    try:
        return float(value.strip()) if value.strip() else 0.0
    except ValueError:
        return float("nan")


def equal(left, right):
    """== as GitHub's expressions have it: strings compared without regard to letters' case, and values of two types
    compared as numbers."""
    if isinstance(left, str) and isinstance(right, str):
        return left.casefold() == right.casefold()
    if left is None and right is None:
        return True
    return as_number(left) == as_number(right)


def truthy(value):
    if isinstance(value, float) and value != value:
        return False
    return value not in (None, False, 0, 0.0, "")


# ---------------------------------------------------------------------------------------------- runner commands

# The lines a step of the workflow may give that a runner takes for a command: fork-outputs.py's notices and errors,
# with its own titles, the receipt step's error, and the receipt step's stop and resume lines, which are read apart.
KNOWN_COMMAND = re.compile(r"::(notice|error) title=(A receipt is to be posted|No receipt is posted|"
                           r"The pull request is still the one)::[^\r\n]+")
STOP = re.compile(r"::stop-commands::(stop-[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12})")


def command_faults(text, fork):
    """What in a step's output a runner would read wrongly: a line it takes for a command that is not one of the
    workflow's own, and a line that shows text of the fork's files, where commands are read. A runner reads a line for a
    command once its leading spaces are taken off, and a command of the old form, ##[, anywhere in it. Between
    ::stop-commands::<token> and ::<token>:: it reads none, and is looked at no further here. Lines are split as Python
    splits them, at more breaks than a runner does, so that no line start a runner sees is missed."""
    found, token = [], None
    for number, line in enumerate(text.splitlines(), 1):
        stripped = line.strip()
        if token is not None:
            if stripped.lower() == f"::{token}::".lower():
                token = None
            continue
        stop = STOP.fullmatch(stripped)
        if stop:
            token = stop.group(1)
            continue
        if (stripped.startswith("::") or "##[" in line) and not KNOWN_COMMAND.fullmatch(stripped):
            found.append(f"line {number} is a command that is not the workflow's: {line[:80]!r}")
        shown = [piece for piece in fork if piece in line]
        if shown:
            found.append(f"line {number}, where commands are read, shows the fork's {shown[0][:40]!r}: {line[:80]!r}")
    if token is not None:
        found.append("a block of stop-commands is not ended, so the step's own commands after it are not read")
    return found


def fork_pieces(folder, more=()):
    """Text of the fork's files as the first step took them, to look for where commands are read: each line of each
    string in them of at least eight characters but the head commit, and the case's own markers."""
    pieces = set(more)
    for name in ("mutants.json", "fail-before.json"):
        path = folder / name
        if not path.exists():
            continue
        data = json.loads(path.read_text())
        left = [data]
        while left:
            one = left.pop()
            if isinstance(one, dict):
                left += list(one.values())
            elif isinstance(one, list):
                left += one
            elif isinstance(one, str) and one != data.get("commit"):
                pieces |= {piece.strip() for piece in one.splitlines() if len(piece.strip()) >= 8}
    return sorted(pieces)


# The conditions the workflow's steps may have, and what each is, as GitHub reads it. One not here stops the case.
CONDITIONS = {
    "steps.outputs.outputs.post == 'true'": lambda job: job["outputs"].get("outputs", {}).get("post") == "true",
    "steps.still.outputs.post == 'true'": lambda job: job["outputs"].get("still", {}).get("post") == "true",
    "always() && steps.receipt.outcome == 'success'": lambda job: job["outcome"].get("receipt") == "success",
}


def runs(step, job):
    """Whether the step runs. Without always(), GitHub runs a step only if no step before it failed."""
    condition = step.get("if")
    if condition is None:
        return not job["failed"]
    if condition not in CONDITIONS:
        raise Shape(f"an if the runner does not know: {condition!r}")
    return CONDITIONS[condition](job) and (not job["failed"] or condition.startswith("always()"))


def stand_in(step, given, job, case):
    """What the action a step uses does here: (status, outputs)."""
    uses = step["uses"]
    if uses == "actions/checkout@v4":
        if given != {"ref": job["sha"], "path": "base", "persist-credentials": "false"}:
            raise Shape(f"the checkout is not of the default branch's commit into base, without credentials: {given}")
        (case["folder"] / "work" / "base").symlink_to(ROOT)
        return 0, {}
    if uses == "./base/action/setup":
        if given or not (case["folder"] / "work" / "base").exists():
            raise Shape("the setup is given inputs, or comes before the checkout")
        return 0, {"telltale": str(TELLTALE)}
    if uses == "actions/upload-artifact@v4":
        if given != {"name": "telltale-receipt", "path": str(job["runner-temp"] / "receipt" / "receipt.md"),
                     "if-no-files-found": "error"}:
            raise Shape(f"the upload is not of the summary this run made, as telltale-receipt: {given}")
        kept = Path(given["path"])
        if kept.is_symlink() or not kept.is_file():
            return 1, {}
        job["kept"] = [kept.name]
        return 0, {}
    raise Shape(f"a step uses an action the runner has no stand-in for: {uses}")


def user_temp():
    """The folder macOS's mktemp makes its files in. It does not read TMPDIR."""
    done = subprocess.run(["getconf", "DARWIN_USER_TEMP_DIR"], capture_output=True, text=True)
    return os.path.realpath(done.stdout.strip()) if done.returncode == 0 and done.stdout.strip() else None


def sandbox_profile(case):
    """A profile that lets a process write only in the case's folder, and kills one that writes anywhere else. The fake
    gh's record is in that folder. /dev/null, the terminal and dtrace's helper are written to by any process. And
    comment.sh's body: macOS's mktemp makes it as tmp. and ten letters, in the user's temporary folder, whatever TMPDIR
    says. Only a file of that name right in that folder is let through, and only the post's step makes one."""
    folder = str(case["folder"].resolve())
    temp = user_temp()
    # The sandbox's regular expressions have no {10}: the class is written ten times.
    body = f'(regex #"^{re.escape(temp.rstrip("/"))}/tmp\\.{"[A-Za-z0-9]" * 10}$")' if temp else ""
    return ("(version 1)(allow default)"
            f'(deny file-write* (require-not (require-any (subpath "{folder}") (literal "{folder}/gh.log") '
            f'(literal "/dev/null") (literal "/dev/tty") (literal "/dev/dtracehelper") {body})) (with send-signal SIGKILL))')


SANDBOX = {"usable": None, "why": ""}


def try_sandbox():
    """Whether sandbox-exec, with the profile the steps run under, lets a write in the case's folder and kills one
    outside it."""
    if not shutil.which("sandbox-exec"):
        return False, "there is no sandbox-exec"
    folder = WORK / "cases" / "sandbox-probe"
    folder.mkdir(parents=True)
    outside = WORK / "sandbox-probe-outside"
    outside.unlink(missing_ok=True)
    done = subprocess.run(["sandbox-exec", "-p", sandbox_profile({"folder": folder}), "bash", "-c",
                           f'echo in > "{folder}/inside"; echo out > "{outside}"; echo still-here'],
                          capture_output=True, text=True)
    good = (folder / "inside").exists() and not outside.exists() and "still-here" not in done.stdout \
        and done.returncode != 0
    outside.unlink(missing_ok=True)
    shutil.rmtree(folder)
    return good, (f"sandbox-exec did not keep a write out and let one in: status {done.returncode}, "
                  f"{done.stderr.strip()[:200]!r}" if not good else "")


def run_job(case, given_event, workflow=None, expected=True):
    """The job of the workflow, step by step, for the case, if its `if:` lets it run. What each step did, and an error
    if the runner had to stop or a step's output would be read wrongly by a runner. `expected`: whether the workflow is
    compared with what the runner expects of it."""
    folder = case["folder"]
    job = {"event": given_event, "sha": tool_commit(), "runner-temp": folder / "runner-temp", "outputs": {},
           "outcome": {}, "failed": False, "steps": [], "kept": None, "error": None, "ids": None, "ran": None,
           "commands": []}
    for name in ("work", "steps", "outputs", "runner-temp"):
        (folder / name).mkdir(exist_ok=True)
    try:
        read = workflow_job(workflow or WORKFLOW, expected)
        steps = read["steps"]
        job["ids"] = [step.get("id", f"step-{index}") for index, step in enumerate(steps)]
        job["ran"] = job_runs(read["if"], given_event)
        if not job["ran"]:
            steps = []
        for index, step in enumerate(steps):
            name = step.get("id", f"step-{index}")
            record = {"id": name, "name": step["name"], "ran": False, "status": None, "stdout": "", "stderr": ""}
            job["steps"].append(record)
            if not runs(step, job):
                job["outcome"][name] = "skipped"
                continue
            record["ran"] = True
            given = {key: filled(value, job) for key, value in step.get("with", {}).items()}
            env = {key: filled(value, job) for key, value in step.get("env", {}).items()}
            if "uses" in step:
                if "env" in step or "timeout-minutes" in step:
                    raise Shape(f"the step {step['name']!r} uses an action and gives env or a time limit")
                record["status"], outputs = stand_in(step, given, job, case)
            else:
                if "with" in step or "${{" in step["run"]:
                    raise Shape(f"the step {step['name']!r} has with, or an expression in its script's text")
                script = folder / "steps" / f"{index}.sh"
                script.write_text(step["run"])
                output = folder / "outputs" / str(index)
                output.write_text("")
                command = ["bash", "--noprofile", "--norc", "-e", str(script)]
                if SANDBOX["usable"]:
                    command = ["sandbox-exec", "-p", sandbox_profile(case), *command]
                limit = int(step["timeout-minutes"]) * 60 if "timeout-minutes" in step else 1800
                try:
                    done = subprocess.run(command, capture_output=True, cwd=folder / "work", timeout=limit,
                                          env={**os.environ, **case["env"], "GITHUB_OUTPUT": str(output),
                                               "GITHUB_REPOSITORY": REPOSITORY, "RUNNER_TEMP": str(job["runner-temp"]),
                                               **env})
                    record.update(status=done.returncode, stdout=done.stdout.decode(errors="replace"),
                                  stderr=done.stderr.decode(errors="replace"))
                except subprocess.TimeoutExpired:
                    record.update(status="timed out")
                # As a runner reads them: what the fork's files hold, as the first step took them, is looked for.
                fork = fork_pieces(job["runner-temp"] / "fork-outputs", case.get("fork", ()))
                for stream in ("stdout", "stderr"):
                    job["commands"] += [f"step {name}, {stream}: {one}" for one in command_faults(record[stream], fork)]
                outputs = {}
                for line in output.read_text().splitlines():
                    if "=" not in line or "<<" in line:
                        raise Shape(f"the step {step['name']!r} wrote an output the runner does not read: {line!r}")
                    key, value = line.split("=", 1)
                    outputs[key] = value
            record["outputs"] = outputs
            job["outputs"][name] = outputs
            job["outcome"][name] = "success" if record["status"] == 0 else "failure"
            if record["status"] != 0:
                job["failed"] = True
    except Shape as shape:
        job["error"] = str(shape)
    return result_of(job)


def result_of(job):
    """The job's steps as the cases judge them, by the ids the workflow gives them."""
    steps = {record["id"]: record for record in job["steps"]}

    def status(name):
        return steps[name]["status"] if name in steps and steps[name]["ran"] else None

    first = steps.get("outputs", {})
    error = f"the runner stopped: {job['error']}" if job["error"] else None
    if error is None and not {"outputs", "receipt", "still", "post", "keep"} <= set(job["ids"] or ()):
        error = "the runner stopped: the workflow does not have the steps outputs, receipt, still, post and keep"
    if error is None and job["commands"]:
        error = f"a runner would read {len(job['commands'])} lines wrongly: " + "; ".join(job["commands"][:3])
    return {"error": error, "job": {True: "ran", False: "skipped"}.get(job["ran"], "not read"),
            "order": [record["id"] for record in job["steps"] if record["ran"]], "steps": steps,
            "status": status("outputs"), "stdout": first.get("stdout", ""), "stderr": first.get("stderr", ""),
            "outputs": first.get("outputs", {}) if first.get("ran") else {},
            "receipt": status("receipt"), "still": status("still"), "comment": status("post"),
            "still-said": steps.get("still", {}).get("stdout", ""),
            "still-outputs": steps.get("still", {}).get("outputs", {}), "kept": job["kept"],
            "killed": [record["id"] for record in job["steps"] if record["status"] in (137, -9)]}


# ---------------------------------------------------------------------------------------------- a case


def run(command, case, env=None, **kwargs):
    return subprocess.run(command, capture_output=True, env={**os.environ, **case["env"], **(env or {})}, **kwargs)


def new_case(name, answers):
    folder = WORK / "cases" / name
    folder.mkdir(parents=True)
    (folder / "cwd").mkdir()
    (folder / "tmp").mkdir()
    (folder / "answers.json").write_text(json.dumps(answers))
    env = {"PATH": f"{WORK / 'bin'}:{os.environ['PATH']}", "FAKE_GH_LOG": str(folder / "gh.log"),
           "FAKE_GH_ANSWERS": str(folder / "answers.json"), "GITHUB_ACTIONS": "true", "TMPDIR": str(folder / "tmp")}
    return {"name": name, "folder": folder, "env": env}


def calls(case):
    log = case["folder"] / "gh.log"
    return [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []


def posted(case):
    """The bodies of the comments posted or changed, as bytes."""
    return [base64.b64decode(call["bodies"]["body"]) for call in calls(case) if call["method"] in ("POST", "PATCH")]


def writes(case):
    return [call for call in calls(case) if call["method"] in ("POST", "PATCH", "DELETE")]


def tool_commit():
    return subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True,
                          check=True).stdout.strip()


MADE_FILES = {"runner-temp/fork-outputs", "runner-temp/fork-outputs/mutants.json",
              "runner-temp/fork-outputs/fail-before.json"}
RECEIPT_FILES = {"runner-temp/receipt.log", "runner-temp/receipt", "runner-temp/receipt/receipt.md",
                 "runner-temp/receipt/receipt.json", "runner-temp/receipt/receipt.sarif"}


def left_behind(case, made=False, receipt=False):
    """What the case's folder holds that the steps should not have written. `made`: the first step took the two files;
    `receipt`: a receipt was made of them."""
    folder = case["folder"]
    allowed = {"answers.json", "gh.log", "cwd", "tmp", "work", "work/base", "steps", "outputs", "runner-temp"}
    allowed |= MADE_FILES if made else set()
    allowed |= RECEIPT_FILES if receipt else set()
    there = {str(path.relative_to(folder)) for path in folder.rglob("*")
             if not str(path.relative_to(folder)).startswith("work/base/")}
    return sorted(one for one in there - allowed if not re.fullmatch(r"steps/\d+\.sh|outputs/\d+", one))


def said_one_sentence(result, kind, words):
    lines = result["stdout"].splitlines()
    return (len(lines) == 1 and lines[0].startswith(f"::{kind} title=No receipt is posted::") and words in lines[0]
            and result["stderr"] == "")


def posts_once(result, case):
    """Whether the job went through every step and posted one comment on the pull request, and kept the receipt."""
    return (result["error"] is None and result["status"] == 0 and result["outputs"] == {"post": "true", "number": str(NUMBER)}
            and result["receipt"] == 0 and result["still"] == 0 and result["still-outputs"] == {"post": "true"}
            and result["comment"] == 0 and not result["killed"]
            and result["order"] == ["step-0", "outputs", "setup", "receipt", "still", "post", "keep"]
            and result["kept"] == ["receipt.md"]
            and [(call["method"], call["path"]) for call in writes(case)]
            == [("POST", f"repos/{REPOSITORY}/issues/{NUMBER}/comments")])


def stopped_before_the_post(result, case):
    """Whether the receipt was made, the step right before the post found the pull request had moved on, said so and
    ended well, and nothing was posted."""
    return (result["error"] is None and result["status"] == 0 and result["receipt"] == 0 and result["still"] == 0
            and result["still-outputs"] == {"post": "false"} and result["comment"] is None and not writes(case)
            and not result["killed"] and "moved on or was closed while this run worked" in result["still-said"]
            and result["kept"] is not None)


def row(good, label, text):
    return f"    {'pass' if good else 'FAIL'}  {label}: {text}"


def stopped(result):
    return f"; {result['error']}" if result["error"] else ""


# ---------------------------------------------------------------------------------------------- K3


def k3():
    odd = "it's a b&c$(touch ran)"
    cases = {
        "found": (github(), BRANCH, True),
        "none": (github(listing=[]), BRANCH, False),
        "two": (github(listing=[pull(), pull(number=NUMBER + 1)]), BRANCH, False),
        "another head commit": (github(listing=[pull(sha="1" * 40)]), BRANCH, False),
        "same branch name, another repository": (github(listing=[pull(head_repository="another/fork")]), BRANCH, False),
        "a quote, a space, $(...) and & in the branch's name": (github(listing=[], branch=odd), odd, False),
    }
    failed, rows = [], []
    for name, (answers, branch, posts) in cases.items():
        case = new_case("k3-" + re.sub(r"[^a-z0-9]+", "-", name), answers)
        result = run_job(case, event(branch=branch))
        heads = [call["fields"].get("head") for call in calls(case) if call["path"] == f"repos/{REPOSITORY}/pulls"]
        good = (heads == [f"someone:{branch}"] and not (case["folder"] / "work" / "ran").exists()
                and not left_behind(case, posts, posts) and branch not in result["stdout"])
        if posts:
            good = good and posts_once(result, case)
        else:
            good = good and result["error"] is None and result["status"] == 0 and result["outputs"] == {"post": "false"} \
                and not writes(case) and result["order"] == ["step-0", "outputs"] \
                and result["stdout"].startswith("::notice title=No receipt is posted::") \
                and not any("artifacts" in (call["path"] or "") for call in calls(case))
        rows.append(row(good, name, f"status {result['status']}, outputs {result['outputs']}, steps run {result['order']}, "
                                    f"{len(writes(case))} writes; {result['stdout'].strip()}{stopped(result)}"))
        if not good:
            failed.append(name)
    # Not among K3's cases, and not counted in it. The same odd name, with GitHub answering that a pull request has it
    # as its head: the name reaches GitHub whole and the pull request is then found.
    extras = []
    case = new_case("k3-extra-odd-name-found", github(listing=[pull(branch=odd)], recheck=pull(branch=odd), branch=odd))
    result = run_job(case, event(branch=odd))
    good = (result["error"] is None and result["outputs"].get("number") == str(NUMBER) and len(writes(case)) == 1
            and not (case["folder"] / "work" / "ran").exists() and odd not in result["stdout"]
            and odd not in result["still-said"])
    rows.append(row(good, "(extra, not counted) the odd name, with a pull request that has it",
                    f"{len(writes(case))} posted to number {result['outputs'].get('number')}{stopped(result)}"))
    extras.append(good)
    # GitHub's filter by head not kept to: a pull request listed whose head branch is another.
    case = new_case("k3-extra-another-branch-listed", github(listing=[pull(branch="other")]))
    result = run_job(case, event())
    good = (result["error"] is None and result["status"] == 0 and result["outputs"] == {"post": "false"}
            and not writes(case) and "No open pull request" in result["stdout"])
    rows.append(row(good, "(extra, not counted) GitHub lists one whose head branch is another",
                    f"status {result['status']}, outputs {result['outputs']}, {len(writes(case))} writes{stopped(result)}"))
    extras.append(good)
    # The pull request as GitHub gives it right before the post, after the receipt was made.
    for label, recheck in (("pushed to again", pull(sha="4" * 40)), ("closed", pull(state="closed")),
                           ("its head branch another", pull(branch="other")),
                           ("its head from another repository", pull(head_repository="another/fork")),
                           ("its base another repository", pull(base="another/project"))):
        case = new_case("k3-extra-recheck-" + re.sub(r"[^a-z0-9]+", "-", label), github(recheck=recheck))
        result = run_job(case, event())
        good = stopped_before_the_post(result, case)
        rows.append(row(good, f"(extra, not counted) right before the post, the pull request {label}",
                        f"re-check status {result['still']}, outputs {result['still-outputs']}, {len(writes(case))} "
                        f"writes; {result['still-said'].strip()}{stopped(result)}"))
        extras.append(good)
    answers = github()
    answers[5] = still_answer(None, status=1)
    case = new_case("k3-extra-recheck-api-fails", answers)
    result = run_job(case, event())
    good = (result["error"] is None and result["still"] == 1 and result["comment"] is None and not writes(case)
            and "with HTTP status 502" in result["still-said"])
    rows.append(row(good, "(extra, not counted) right before the post, GitHub's API does not answer",
                    f"re-check status {result['still']}, {len(writes(case))} writes; {result['still-said'].strip()}"
                    f"{stopped(result)}"))
    extras.append(good)
    # The job's if, as GitHub reads it, for made-up events: only a pull request's run from another repository runs it.
    for label, given, runs_job in (
            ("a pull_request run from a fork", event(), True),
            ("a pull_request run of this repository's own branch", event(head_repository=REPOSITORY), False),
            ("a pull_request run of this repository's own branch, its name in other letters' case",
             event(head_repository=REPOSITORY.upper()), False),
            ("a push run", event(kind="push"), False),
            ("a pull_request run whose head repository is null", event(head_repository=None), True)):
        case = new_case("k3-extra-job-if-" + re.sub(r"[^a-z0-9]+", "-", label), github())
        result = run_job(case, given)
        if not runs_job:
            good = result["error"] is None and result["job"] == "skipped" and not result["order"] and not calls(case)
        elif given["workflow_run"]["head_repository"] is None:
            # The script is then given no head repository, and posts nothing.
            good = (result["error"] is None and result["job"] == "ran" and result["status"] == 0
                    and result["outputs"] == {"post": "false"} and result["order"] == ["step-0", "outputs"]
                    and not calls(case) and said_one_sentence(result, "notice", "names no head repository"))
        else:
            good = result["job"] == "ran" and posts_once(result, case)
        rows.append(row(good, f"(extra, not counted) the job's if, for {label}",
                        f"the job {result['job']}, steps run {result['order']}, {len(calls(case))} calls of gh, "
                        f"{len(writes(case))} writes{stopped(result)}"))
        extras.append(good)
    return {"failed": failed, "total": len(cases), "rows": rows, "extra failed": extras.count(False)}


# ---------------------------------------------------------------------------------------------- K4


def k4():
    zips = WORK / "zips"
    real = real_members()
    commit = HEAD_911.encode()

    def member_json(name, value):
        return file_member(name, json.dumps(value).encode())

    def with_mutants(change):
        mutants = json.loads(real[0][1])
        change(mutants)
        return zipped([file_member("mutants.json", json.dumps(mutants, ensure_ascii=False).encode()), real[1]])

    def nested(depth):
        value = "x"
        for _ in range(depth - 2):
            value = [value]
        return value

    big = b'{"commit": "' + commit + b'", "pad": "' + b"x" * 1_000_000 + b'"}'
    six = b'{"commit": "' + commit + b'", "pad": "' + b"x" * 6_000_000 + b'"}'
    link = ("mutants.json", b"fail-before.json", stat.S_IFLNK | 0o777)
    made = {
        "a member over its size": zipped([file_member("mutants.json", big), real[1]]),
        "a member whose size the zip's directory gives wrongly": lying_size(
            zipped([file_member("mutants.json", six), real[1]]), "mutants.json", 1000),
        "a member missing": zipped([real[0], real[2]]),
        "the members only under a folder": zipped([("out/" + name, data, mode) for name, data, mode in real]),
        "the members with .. in their names": zipped([("../mutants.json", real[0][1], real[0][2]),
                                                      ("sub/../fail-before.json", real[1][1], real[1][2])]),
        "the same name twice": zipped([real[0], real[0], real[1]]),
        "a link in place of a member": zipped([link, real[1]]),
        "a member that is not JSON": zipped([file_member("mutants.json", b"{not json"), real[1]]),
        "a member that is not an object": zipped([file_member("mutants.json", b"[]"), real[1]]),
        "a member with another commit": zipped([member_json("mutants.json", {"commit": "2" * 40}), real[1]]),
        "a member with a name given twice in an object": zipped(
            [file_member("mutants.json", b'{"commit": "' + commit + b'", "commit": "' + b"3" * 40 + b'"}'), real[1]]),
        "a string longer than 4096 characters": with_mutants(lambda value: value.update(pad="x" * 4097)),
        "a name longer than 4096 characters": with_mutants(lambda value: value.update({"x" * 4097: 1})),
        "a member nested 33 deep": with_mutants(lambda value: value.update(pad=nested(33))),
        "a number that is not finite once read": zipped(
            [file_member("mutants.json", b'{"commit": "' + commit + b'", "pad": 1e309}'), real[1]]),
        "a member over its size when it is written again": with_mutants(
            lambda value: value.update(pad=["é" * 4000] * 100)),
        "a string of 4096 characters, nested 32 deep": with_mutants(
            lambda value: value.update(pad=nested(32), long="x" * 4096)),
    }
    for name, data in made.items():
        (zips / (re.sub(r"[^a-z0-9]+", "-", name) + ".zip")).write_bytes(data)
    over = zips / "over-the-size.bin"
    over.write_bytes(b"\0" * 20_000_001)
    broken = zips / "not-a-zip.bin"
    broken.write_bytes(b"not a zip of this attempt's")
    real_zip = zips / "real-911.zip"
    cases = {
        # name: (artifacts listed, zip served, status, what the sentence says)
        "no artifact": ([artifact(name="telltale-logs")], None, 0, "kept no artifact named telltale-receipt"),
        "two of the name": ([artifact(), artifact(number=ARTIFACT_ID + 1)], None, 1, "kept 2 artifacts named"),
        "one over the size": ([artifact(size=20_000_001)], None, 1, "is over 20000000 bytes"),
        "a member over its size": (None, None, 1, "is over 1000000 bytes unpacked"),
        "a member missing": (None, None, 1, "has no member named fail-before.json at its top"),
        "the members only under a folder": (None, None, 1, "has no member named mutants.json at its top"),
        "the members with .. in their names": (None, None, 1, "has no member named mutants.json at its top"),
        "the same name twice": (None, None, 1, "has 2 members named mutants.json"),
        "a link in place of a member": (None, None, 1, "is a symbolic link"),
        "a member that is not JSON": (None, None, 1, "is not JSON that can be read"),
        "a member that is not an object": (None, None, 1, "is JSON but not an object"),
        "a member with another commit": (None, None, 1, "is not of the run's head commit"),
    }
    extras = {
        "a zip bigger than GitHub said": ([artifact()], over, 1, "was over 20000000 bytes"),
        "a member whose size the zip's directory gives wrongly": (None, None, 1, "cannot be unpacked whole"),
        "a member with a name given twice in an object": (None, None, 1, "is not JSON that can be read"),
        "an artifact that has expired": ([artifact(expired=True)], None, 1, "has expired"),
        "a string longer than 4096 characters": (None, None, 1, "has a string longer than 4096 characters"),
        "a name longer than 4096 characters": (None, None, 1, "has a string longer than 4096 characters"),
        "a member nested 33 deep": (None, None, 1, "or is nested deeper than 32"),
        "a number that is not finite once read": (None, None, 1, "is not JSON that can be read"),
        "a member over its size when it is written again": (None, None, 1, "would be over 1000000 bytes as it is written"),
        "only an older attempt's artifact": ([artifact(made=EARLIER)], broken, 0,
                                             "Attempt 2 of run 4242 kept no artifact named telltale-receipt"),
        "an artifact with no time it was made": ([artifact(made=None)], None, 1, "no time it was made"),
        "an event of attempt 1, with the run at attempt 2 and its artifact": (
            [artifact(made=LATER)], broken, 0, "a later attempt of the run is under way or done"),
        "an event of attempt 1, with the run at attempt 2 and both attempts' artifacts": (
            [artifact(number=ARTIFACT_ID - 1), artifact(made=LATER)], broken, 0,
            "a later attempt of the run is under way or done"),
        "GitHub's run of another head commit": (None, None, 1, "another head commit than its event does"),
        "GitHub's run at an attempt before the event's": (None, None, 1, "or one before attempt 2 that its event names"),
        "GitHub's run with no attempt": (None, None, 1, "GitHub gives run 4242 no attempt"),
    }
    attempts = {"only an older attempt's artifact": 2, "GitHub's run at an attempt before the event's": 2}
    runs_now = {"an event of attempt 1, with the run at attempt 2 and its artifact": {"attempt": 2},
                "an event of attempt 1, with the run at attempt 2 and both attempts' artifacts": {"attempt": 2},
                "GitHub's run of another head commit": {"head": "5" * 40},
                "GitHub's run at an attempt before the event's": {"attempt": 1},
                "GitHub's run with no attempt": {"attempt": None}}
    failed, rows, extra_failed, unknown, killed, ran = [], [], [], [], [], 0
    for counted, table in ((True, cases), (False, extras)):
        for name, (listed, served, status, words) in table.items():
            served = served or zips / (re.sub(r"[^a-z0-9]+", "-", name) + ".zip")
            attempt = attempts.get(name, 1)
            case = new_case("k4-" + re.sub(r"[^a-z0-9]+", "-", name),
                            github(artifacts=listed, served=served, attempt=attempt, run_now=runs_now.get(name)))
            result = run_job(case, event(attempt=attempt))
            kind = "notice" if status == 0 else "error"
            behind = left_behind(case)
            good = (result["error"] is None and result["status"] == status and result["outputs"] == {"post": "false"}
                    and not writes(case) and said_one_sentence(result, kind, words) and not behind
                    and not result["killed"] and result["order"] == ["step-0", "outputs"])
            if name in runs_now:
                # Stopped by GitHub's answer for the run, before any artifact is looked at.
                good = good and not any("/artifacts" in (call["path"] or "") for call in calls(case))
            label = name if counted else f"(extra, not counted) {name}"
            rows.append(row(good, label, f"status {result['status']}, {len(writes(case))} writes, left behind {behind}"
                                         f"{', killed for a write outside ' + str(result['killed']) if result['killed'] else ''}"
                                         f"; {result['stdout'].strip()}{stopped(result)}"))
            killed += result["killed"]
            ran += len(result["order"])
            if not good:
                (failed if counted else extra_failed).append(name)
    # Taken, and posted: files at the limits, and an earlier attempt's artifact beside this attempt's.
    for label, listed, served, attempt in (
            ("a string of 4096 characters, nested 32 deep", None, zips / "a-string-of-4096-characters-nested-32-deep.zip", 1),
            ("an older attempt's artifact and this attempt's", [artifact(number=ARTIFACT_ID - 1, made=EARLIER), artifact()],
             real_zip, 2)):
        answers = github(artifacts=listed, served=served, attempt=attempt, more=[zip_answer(broken, ARTIFACT_ID - 1)])
        case = new_case("k4-" + re.sub(r"[^a-z0-9]+", "-", label), answers)
        result = run_job(case, event(attempt=attempt))
        zips_read = [call["path"] for call in calls(case) if call["path"].endswith("/zip")]
        good = posts_once(result, case) and zips_read == [f"repos/{REPOSITORY}/actions/artifacts/{ARTIFACT_ID}/zip"] \
            and not left_behind(case, True, True)
        rows.append(row(good, f"(extra, not counted) {label}",
                        f"status {result['status']}, outputs {result['outputs']}, zips read {zips_read}, "
                        f"{len(writes(case))} posted{stopped(result)}"))
        killed += result["killed"]
        ran += len(result["order"])
        if not good:
            extra_failed.append(label)
    if not SANDBOX["usable"]:
        unknown.append("that nothing is written outside the case's folder, since the steps ran without the sandbox: "
                       + SANDBOX["why"])
        rows.append(f"    unknown  nothing written outside the case's folder: {SANDBOX['why']}")
    else:
        rows.append(row(not killed, "nothing written outside the case's folder",
                        f"every step ran under sandbox-exec, which kills a process that writes outside its case's folder; "
                        f"{len(killed)} of the {ran} steps K4's cases ran were killed"))
        if killed:
            failed.append("a write outside the case's folder")
    return {"failed": failed, "total": len(cases), "rows": rows, "extra failed": len(extra_failed), "unknown": unknown}


# ---------------------------------------------------------------------------------------------- K5


# Unicode's controls of the direction text is shown in, which can reorder what is beside them.
DIRECTION = "\u061c\u200e\u200f\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069"
# What a runner takes for a command at the start of a line, each after a line break: an annotation, an output of the
# step, a mask, a command of the old form and a stop of commands with a token of the fork's own.
COMMANDS = "\n::error title=x::y\n::set-output name=post::true\n::add-mask::x\n##[error]x\n::stop-commands::x\n"
SHAPES = 7


def hostile(label, shape):
    """What a fork's file can hold: a link, a bare URL, a mention, a reference, a heading after a line break, a tag,
    a table's row, runs of one, two and three backticks, and a backtick with a combining mark after it. Each of the
    first three shapes has all of them, in another order, so that what a short field is cut to holds some of each.
    Each of the first six has two of the controls of direction and a sum of mathematics, $, right after its label, so
    that the six together hold every control even where a field is cut short. The seventh has runner commands, each at
    the start of a line, and every control of direction."""
    if shape < 6:
        label = f"{label}{DIRECTION[2 * shape:2 * shape + 2]} $x$"
    if shape == 6:
        return f"{label}{COMMANDS}$x$ {DIRECTION}"
    if shape == 0:
        return f"`{label} [x](https://example.com) https://example.com @someone #1\n# h <b>t</b> |a|b|\r\n`` ``` x`\u0301"
    if shape == 1:
        return f"`{label} |a|b|\r\n`` ``` x`\u0301 <b>t</b>\n# h #1 @someone https://example.com [x](https://example.com)"
    if shape == 2:
        return f"# {label} @someone [x](https://example.com) #1\n## <i>h</i> | a | `` x`\u0301"
    if shape == 3:
        # A long run of backticks, line breaks Markdown does not read as one, a NUL, a tab, a backslash at the end.
        return f"{'`' * 20}{label}\u2028<!-- x -->\x00\t\u2029 `\\"
    # The longest run of backticks ends in one with a combining mark: counted by Swift's characters it is shorter
    # than Markdown counts it, and a fence of that length would be ended by it.
    if shape == 4:
        return f"{label} `\u0301 [x](https://example.com) https://example.com @someone #1 <b>t</b> |a|b|\n# h"
    return f"`{label} ``\u0301 [x](https://example.com) @someone #1\n# h <b>t</b> |a|b| https://example.com"


class Injector:
    def __init__(self):
        self.fields = {}

    def __call__(self, where, shape=None):
        # Without a shape given, each field takes the next, so that each kind of field has several.
        shape = len(self.fields) % SHAPES if shape is None else shape
        label = f"F{len(self.fields) + 1:03d}"
        self.fields[label] = where
        return hostile(label, shape)


def injected_mutants(report, inject, name):
    report["mergeBase"] = inject.shared["mergeBase"]
    report["testArguments"] = inject.shared["testArguments"]
    if report.get("reason") is not None:
        report["reason"] = inject(f"{name} mutants: reason")
    tool = report["tool"]
    for key in ("name", "version", "triedAgainstCommit", "executableSHA256"):
        tool[key] = inject(f"{name} mutants: tool.{key}")
    for attempt in report.get("attempts", []):
        attempt["ended"] = inject(f"{name} mutants: attempts[].ended")
        attempt["detail"] = inject(f"{name} mutants: attempts[].detail")
        for left in attempt["linesLeftOut"]:
            left["path"] = inject(f"{name} mutants: attempts[].linesLeftOut[].path")
    report["coverage"] = {"read": False, "whyNot": inject(f"{name} mutants: coverage.whyNot"),
                          "filesNotUsed": [{"path": inject(f"{name} mutants: coverage.filesNotUsed[].path"),
                                            "why": inject(f"{name} mutants: coverage.filesNotUsed[].why")}]}
    for file in report["files"]:
        file["path"] = inject(f"{name} mutants: files[].path")
        for line in file["lines"]:
            line["text"] = inject(f"{name} mutants: files[].lines[].text")
            for mutant in line["mutants"]:
                mutant["mutationOperator"] = inject(f"{name} mutants: mutant.mutationOperator")
                mutant["before"] = inject(f"{name} mutants: mutant.before")
                mutant["after"] = inject(f"{name} mutants: mutant.after")
                mutant["detail"] = inject(f"{name} mutants: mutant.detail")


def recount(report):
    tally = {"killed": 0, "survived": 0, "notReached": 0, "notDeterminable": 0}
    for file in report["files"]:
        for line in file["lines"]:
            for mutant in line["mutants"]:
                tally[mutant["verdict"]] += 1
    report["counts"]["mutants"].update(tally, total=sum(tally.values()))


def injected_fail_before(report, inject, name):
    report["mergeBase"] = inject.shared["mergeBase"]
    report["testArguments"] = inject.shared["testArguments"]
    report["reason"] = inject(f"{name} fail-before: reason")
    report["filesPutBack"] = [inject(f"{name} fail-before: filesPutBack[]", shape) for shape in range(SHAPES)]
    report["filesRemoved"] = [inject(f"{name} fail-before: filesRemoved[]")]
    report["filesKept"] = [
        {"path": inject(f"{name} fail-before: filesKept[] of no target, path"), "why": "noTarget"},
        {"path": inject(f"{name} fail-before: filesKept[] of no target, path"), "why": "noTarget"},
        {"path": inject(f"{name} fail-before: filesKept[] of no target, path"), "why": "noTarget"},
        {"path": inject(f"{name} fail-before: filesKept[] as a test, path"),
         "why": inject(f"{name} fail-before: filesKept[].why")},
    ]
    if report["result"] == "testsNotice":
        report["tests"]["failWithoutIt"] = [inject(f"{name} fail-before: tests.failWithoutIt[]", shape)
                                            for shape in range(SHAPES)]
    if report["result"] == "doesNotBuildWithoutIt":
        report["buildErrors"] = [inject(f"{name} fail-before: buildErrors[]") for _ in range(4)]


def k5_cases():
    """The K5 inputs: three pairs, so that every way the receipt shows a recorded string is taken.

    judged: 911's outputs. Tests fail without the change, so their names are shown; one change no test noticed, and
      two lines turned to not determinable with a reason of their own for each change.
    nothing-judged: 908's outputs. The tests do not build without the change, so the errors are shown; nothing was
      judged, for a reason, and every change is not determinable for that reason.
    one-reason: 908's outputs. Without the change is not determinable, for a reason; something was judged, and every
      change is not determinable for one reason that is not the one above.
    """
    inject = Injector()
    inject.shared = {"mergeBase": inject("both: mergeBase"),
                     "testArguments": [inject("both: testArguments[]", shape) for shape in range(SHAPES)] + [" \n\t "]}
    pairs = {}

    mutants = json.loads((STEP7 / "911" / "mutants.json").read_text())
    lines = [line for file in mutants["files"] for line in file["lines"]]
    for line in lines[1:3]:
        for mutant in line["mutants"]:
            mutant.update(verdict="notDeterminable", reason="runNotUsable")
            mutant.pop("blockEntered", None)
            mutant.pop("ranInBaseline", None)
    lines[3]["mutants"][0].update(verdict="notReached", blockEntered=False, ranInBaseline=False)
    injected_mutants(mutants, inject, "judged")
    recount(mutants)
    fail_before = json.loads((STEP7 / "911" / "fail-before.json").read_text())
    injected_fail_before(fail_before, inject, "judged")
    pairs["judged"] = (mutants, fail_before, HEAD_911)

    mutants = json.loads((STEP7 / "908" / "mutants.json").read_text())
    injected_mutants(mutants, inject, "nothing-judged")
    for file in mutants["files"]:
        for line in file["lines"]:
            for mutant in line["mutants"]:
                mutant["detail"] = mutants["reason"]
    fail_before = json.loads((STEP7 / "908" / "fail-before.json").read_text())
    injected_fail_before(fail_before, inject, "nothing-judged")
    pairs["nothing-judged"] = (mutants, fail_before, HEAD_908)

    mutants = json.loads((STEP7 / "908" / "mutants.json").read_text())
    mutants["status"] = "judged"
    mutants.pop("reason")
    injected_mutants(mutants, inject, "one-reason")
    shared = inject("one-reason mutants: mutant.detail, the same for each")
    for file in mutants["files"]:
        for line in file["lines"]:
            for mutant in line["mutants"]:
                mutant["detail"] = shared
    fail_before = json.loads((STEP7 / "908" / "fail-before.json").read_text())
    fail_before.update(result="notDeterminable", buildErrors=[])
    injected_fail_before(fail_before, inject, "one-reason")
    pairs["one-reason"] = (mutants, fail_before, HEAD_908)
    # A label replaced before it was written is not one any file holds.
    held = set(re.findall(r"F\d{3}", json.dumps([pair[:2] for pair in pairs.values()])))
    return pairs, {label: where for label, where in inject.fields.items() if label in held}


REFUSED_LABEL = "R001"


def k5_refused():
    """A pair that telltale receipt refuses, and names what it refuses: 911's outputs with a line of no mutant, whose
    file's path holds the runner commands, each after a line break. telltale reads the break the file holds escaped,
    and its refusal puts each command at the start of a line of what it says."""
    mutants = json.loads((STEP7 / "911" / "mutants.json").read_text())
    mutants["files"][0]["path"] = hostile(REFUSED_LABEL, 6)
    mutants["files"][0]["lines"][0]["mutants"] = []
    fail_before = json.loads((STEP7 / "911" / "fail-before.json").read_text())
    return mutants, fail_before, HEAD_911


def written(value):
    return (json.dumps(value, indent=1, ensure_ascii=True) + "\n").encode()


def make_cases():
    pairs, fields = k5_cases()
    for name, (mutants, fail_before, _) in [*pairs.items(), ("refused", k5_refused())]:
        (CASES / name).mkdir(parents=True, exist_ok=True)
        (CASES / name / "mutants.json").write_bytes(written(mutants))
        (CASES / name / "fail-before.json").write_bytes(written(fail_before))
    (CASES / "fields.json").write_bytes(written(fields))
    print(f"Wrote {len(pairs)} pairs, the {len(fields)} fields they hold, and the pair telltale refuses to "
          f"{CASES.relative_to(ROOT)}.")


def outside_code(line):
    """A line with each code span as Markdown reads it put as one NUL, and whether every run of backticks that
    opens one is closed on the line. A run of backticks opens a span that the next run of exactly as many closes;
    backticks are counted per Unicode scalar, which a Python character is. Outside a span a backslash takes the
    character after it out of Markdown, and a backtick after one opens nothing."""
    out, at = [], 0
    while at < len(line):
        if line[at] == "\\" and at + 1 < len(line):
            out.append(line[at:at + 2])
            at += 2
            continue
        if line[at] != "`":
            out.append(line[at])
            at += 1
            continue
        run = len(line[at:]) - len(line[at:].lstrip("`"))
        end = next((found.start() for found in re.finditer(r"`+", line[at + run:]) if len(found.group()) == run), None)
        if end is None:
            return "".join(out) + line[at:], False
        out.append("\0")
        at += run + end + run
    return "".join(out), True


HEADINGS = {"# Receipt for \0, against \0", "## Without the change", "## With a small change on each changed line"}
TABLE_ROW = re.compile(r"\| (Of those \d+ of \d+ lines|Of the changes listed, \d+ in all) \| (Lines|Changes) \||"
                       r"\|---\|---\||\| [a-z ,]+ \| \d+ of \d+ \|")


def faults(markdown):
    """What in this Markdown is outside a code span and would be read as Markdown, one line each."""
    found = []
    for bad in ("\r", "\u2028", "\u2029", "\x0b", "\x0c", "\x85"):
        if bad in markdown:
            found.append(f"a line break Markdown or a browser reads, {bad!r}")
    # Inside a code span too: one can reorder how what is beside the span is shown.
    for bad in DIRECTION:
        if bad in markdown:
            found.append(f"a control of direction, U+{ord(bad):04X}")
    for number, line in enumerate(markdown.split("\n"), 1):
        text, closed = outside_code(line)
        start = re.sub(r"^\s*(- )?", "", text)
        said = []
        if not closed:
            said.append("a run of backticks no run of as many closes")
        if re.search(r"[\[\]]", text):
            said.append("a bracket, of a link")
        if re.search(r"(?i)http|www\.", text):
            said.append("a URL")
        if "@" in text:
            said.append("a mention")
        if re.search(r"#\d", text):
            said.append("a reference")
        if start.startswith("#") and text not in HEADINGS:
            said.append("a heading")
        if "<" in text or start.startswith(">"):
            said.append("a tag or a quote")
        if "|" in text and not TABLE_ROW.fullmatch(text):
            said.append("a table's bar")
        if "\\" in text or "&" in text or re.search(r":[a-z0-9_+-]+:", text):
            said.append("an escape, an entity or an emoji's name")
        if "$" in text:
            said.append("a dollar sign, which GitHub reads as mathematics")
        # Only a list that starts at 1 can begin inside a paragraph, as a line broken by `wrapped` is.
        if re.match(r"1[.)](\s|$)", start):
            said.append("the start of a list")
        if re.fullmatch(r"\s*([-=*_]\s*){3,}", text):
            said.append("a rule or an underline that makes a heading")
        if said:
            found.append(f"line {number}: {', '.join(said)}: {line[:120]!r}")
    return found


GOOD_LINES = ["- `a [x](https://example.com)` and `` `b` ``", "# Receipt for `abc`, against `def`",
              "| a test caught it | 1 of 2 |", "``x`́``", "` `` `"]
# The third is what a fence of one makes of "a`́b" where the backtick is not counted: Markdown ends the span at it,
# and leaves the backtick after b open.
BAD_LINES = ["- `a` [x](https://example.com)", "`unclosed", "`a`́b`", "- `a` @someone", "x #1", "  - # heading",
             "<b>t</b>", "| a | b |", "  1. `a`", "`a`` b", "\\`a` [x]", "`a` $x$", "$`a`$", "`a\u202eb`"]
# What the scanner passes and a renderer does not: a table made of lines whose bars are inside code spans, which GFM
# splits into cells before it reads the spans, and bold around a marker.
RENDER_ONLY_BAD = ["`alpha|beta`\n|---|---|\n`one|two`", "**sample F999**"]


def checker_self_test():
    """Lines the scanner must pass, and lines it must not."""
    wrong = [line for line in GOOD_LINES if faults(line)] + [line for line in BAD_LINES if not faults(line)]
    return len(GOOD_LINES) + len(BAD_LINES) - len(wrong), len(GOOD_LINES) + len(BAD_LINES), wrong


# ---------------------------------------------------------------------------------------------- K5, rendered

CMARK = ["--unsafe", "--extension", "table", "--extension", "strikethrough", "--extension", "autolink", "--extension",
         "tagfilter", "--extension", "tasklist"]
# The elements the tool's receipt and comment are made of. Any other is not the tool's.
ELEMENTS = {"p", "h1", "h2", "strong", "ul", "li", "code", "table", "thead", "tbody", "tr", "th", "td", "sub"}
HEADING_TEXTS = {("h1", "Receipt for \0, against \0"), ("h2", "Without the change"),
                 ("h2", "With a small change on each changed line")}
HEADER_CELL = re.compile(r"Of those \d+ of \d+ lines|Lines|Of the changes listed, \d+ in all|Changes")
BODY_CELL = re.compile(r"[a-z ,]+|\d+ of \d+")
# What the injected values hold, of which none may be outside a code element: each value's label, and the pieces of
# Markdown and HTML around it.
LABEL = re.compile(r"F\d{3}")
PAYLOAD = ("example.com", "@someone", "<b>", "</b>", "<i>", "</i>", "|a|b|", "| a |", "<!--", "-->", "[x]", "#1", "# h", "$",
           "`", " ", " ", "�")


def rendered(markdown):
    """The HTML cmark-gfm makes of the Markdown, with GitHub's extensions, and with raw HTML let through so that any
    that got into the Markdown shows."""
    done = subprocess.run(["cmark-gfm", *CMARK], input=markdown.encode(), capture_output=True, check=True)
    return done.stdout.decode()


class Rendering(html.parser.HTMLParser):
    """Reads the HTML, keeping the stack of elements, and notes what of it is not the tool's."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack, self.found, self.comments = [], [], []
        self.headings, self.tables, self.text = [], [], None

    def fault(self, what):
        self.found.append(what)

    def handle_starttag(self, tag, attrs):
        if tag not in ELEMENTS or attrs:
            self.fault(f"an element that is not the tool's: <{tag}{' ' if attrs else ''}{' '.join(n for n, _ in attrs)}>")
        if tag == "code" and self.text is not None:
            self.text.append("\0")
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6", "th", "td"):
            self.text = []
        if tag == "table":
            self.tables.append([])
        self.stack.append(tag)

    def handle_startendtag(self, tag, attrs):
        self.fault(f"an element that is not the tool's: <{tag} />")

    def handle_endtag(self, tag):
        if not self.stack or self.stack[-1] != tag:
            self.fault(f"an end of <{tag}> that does not close the element open")
            return
        self.stack.pop()
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self.headings.append((tag, "".join(self.text)))
            self.text = None
        if tag in ("th", "td"):
            if self.tables:
                self.tables[-1].append((tag, "".join(self.text)))
            self.text = None

    def handle_data(self, data):
        if "code" in self.stack:
            return
        if self.text is not None:
            self.text.append(data)
        said = sorted({piece for piece in PAYLOAD if piece in data} | set(LABEL.findall(data)))
        if said:
            inside = "/".join(self.stack) or "the top"
            self.fault(f"outside a code element, in {inside}: {', '.join(map(repr, said))} in {data[:80]!r}")

    def handle_comment(self, data):
        self.comments.append(data)

    def handle_decl(self, decl):
        self.fault(f"a declaration: {decl[:40]!r}")

    def handle_pi(self, data):
        self.fault(f"a processing instruction: {data[:40]!r}")

    def unknown_decl(self, data):
        self.fault(f"a declaration: {data[:40]!r}")


def render_faults(markdown, comment=False):
    """What in the HTML that cmark-gfm makes of this Markdown is not the tool's: an element, a heading, a table or a
    cell that is not, or text of an injected value outside a code element. `comment`: the Markdown is a comment as
    comment.sh posts it, which opens with its marker as an HTML comment."""
    reading = Rendering()
    reading.feed(rendered(markdown))
    reading.close()
    found = list(reading.found)
    # Anywhere, in a code element too.
    found += [f"a control of direction, U+{ord(bad):04X}" for bad in DIRECTION if bad in markdown]
    if reading.stack:
        found.append(f"elements left open: {reading.stack}")
    for heading in reading.headings:
        if heading not in HEADING_TEXTS:
            found.append(f"a heading that is not the tool's: {heading!r}")
    if len(reading.tables) > 2:
        found.append(f"{len(reading.tables)} tables, where the tool makes at most two")
    for table in reading.tables:
        for tag, text in table:
            if not (HEADER_CELL if tag == "th" else BODY_CELL).fullmatch(text):
                found.append(f"a table's cell that is not the tool's: <{tag}> {text[:80]!r}")
    if reading.comments != ([" telltale-receipt "] if comment else []):
        found.append(f"HTML comments that are not the tool's: {[one[:40] for one in reading.comments]}")
    return found


def render_self_test():
    """Lines the render check must pass, and lines it must catch: the scanner's, and those only a renderer catches."""
    wrong = [line for line in GOOD_LINES if render_faults(line)]
    wrong += [line for line in BAD_LINES + RENDER_ONLY_BAD if not render_faults(line)]
    total = len(GOOD_LINES) + len(BAD_LINES) + len(RENDER_ONLY_BAD)
    # Not required of the scanner: shown, to say what the renderer adds.
    scanner_misses = [line for line in RENDER_ONLY_BAD if not faults(line)]
    return total - len(wrong), total, wrong, scanner_misses


def k5():
    pairs, fields = k5_cases()
    rows, failed, count, unknown, extra_bad = [], [], 0, [], 0
    renderer = shutil.which("cmark-gfm")
    # The files in cases/k5 are what make-cases makes now.
    drift = [name for name, (mutants, fail_before, _) in pairs.items()
             if (CASES / name / "mutants.json").read_bytes() != written(mutants)
             or (CASES / name / "fail-before.json").read_bytes() != written(fail_before)]
    if (CASES / "fields.json").read_bytes() != written(fields):
        drift.append("fields.json")
    refused = k5_refused()
    if (CASES / "refused" / "mutants.json").read_bytes() != written(refused[0]) \
            or (CASES / "refused" / "fail-before.json").read_bytes() != written(refused[1]):
        drift.append("refused")
    passed, total, wrong = checker_self_test()
    rows.append(row(not wrong, "the scanner itself", f"{passed} of {total} made-up lines judged as they should be"
                                                     f"{'; wrong on ' + repr(wrong) if wrong else ''}"))
    if renderer:
        passed, total, wrong_rendered, misses = render_self_test()
        rows.append(row(not wrong_rendered, "the render check itself",
                        f"{passed} of {total} made-up lines judged as they should be, among them "
                        f"{len(RENDER_ONLY_BAD)} that the scanner passes ({len(misses)} of {len(RENDER_ONLY_BAD)} "
                        f"passed by it here){'; wrong on ' + repr(wrong_rendered) if wrong_rendered else ''}"))
        wrong = wrong + wrong_rendered
    else:
        unknown.append("cmark-gfm is not on PATH, so no receipt or comment was rendered")
        rows.append("    unknown  the render check: cmark-gfm is not on PATH (brew install cmark-gfm)")
    rows.append(row(not drift, "cases/k5 is what make-cases makes", f"{'not for ' + ', '.join(drift) if drift else 'yes'}"))
    shown = set()
    for name, (mutants, fail_before, head) in pairs.items():
        zips = WORK / "zips" / f"k5-{name}.zip"
        zips.write_bytes(zipped([file_member("mutants.json", (CASES / name / "mutants.json").read_bytes()),
                                 file_member("fail-before.json", (CASES / name / "fail-before.json").read_bytes())]))
        case = new_case(f"k5-{name}", github(listing=[pull(sha=head)], served=zips, recheck=pull(sha=head), head=head))
        case["fork"] = sorted(fields)
        result = run_job(case, event(head=head))
        receipt = case["folder"] / "runner-temp" / "receipt" / "receipt.md"
        bodies = posted(case)
        # telltale printed the receipt, and the runner was told to read no command in it. Each field's text is there,
        # with its line breaks made spaces, so that no command the files hold starts a line of it.
        printed = result["steps"].get("receipt", {}).get("stdout", "")
        starts = [line for line in printed.splitlines() if re.match(r"\s*(::|##\[)", line)
                  and not STOP.fullmatch(line.strip()) and not re.fullmatch(r"::stop-[0-9A-Fa-f-]{36}::", line.strip())]
        good = result["error"] is None and "::set-output name=post::true" in printed and not starts
        rows.append(row(good, f"(extra, not counted) {name}, the receipt telltale printed in the step's output",
                        f"{len(printed.splitlines())} lines; the files' commands are in it, {len(starts)} at the start "
                        f"of a line{stopped(result)}"))
        if not good:
            extra_bad += 1
        for what, text in (("receipt.md", receipt.read_text() if receipt.exists() else None),
                           ("the comment posted", bodies[0].decode() if len(bodies) == 1 else None)):
            count += 1
            if text is None:
                failed.append(f"{name}, {what}")
                rows.append(f"    FAIL  {name}, {what}: not made; {result}")
                continue
            whole = text
            if what == "the comment posted":
                # The comment's first and last lines are comment.sh's own, with its HTML; between them, the note and
                # the receipt, as K6 checks. The scanner reads what is between; the renderer reads it whole.
                text = "\n".join(text.split("\n")[1:-2])
            found = faults(text)
            seen = render_faults(whole, comment=what == "the comment posted") if renderer else None
            shown |= set(LABEL.findall(text)) & set(fields)
            good = not found and not seen and result["error"] is None
            state = "FAIL" if not good else ("unknown" if seen is None else "pass")
            rows.append(f"    {state}  {name}, {what}: {len(text.splitlines())} lines; the scanner "
                        f"finds {len(found)} outside a code span; rendered, "
                        + (f"{len(seen)} not the tool's" if seen is not None else "unknown")
                        + "".join(f"\n          {one}" for one in (found + (seen or []))[:10]))
            if not good:
                failed.append(f"{name}, {what}")
    if wrong or drift:
        failed.append("the checkers or the cases")
    # Not among K5's cases, and not counted in it: files telltale refuses, whose path it names in its refusal. The
    # commands the path holds start lines of what it says; the runner must read none of them.
    zips = WORK / "zips" / "k5-refused.zip"
    zips.write_bytes(zipped([file_member("mutants.json", (CASES / "refused" / "mutants.json").read_bytes()),
                             file_member("fail-before.json", (CASES / "refused" / "fail-before.json").read_bytes())]))
    case = new_case("k5-extra-refused", github(served=zips))
    case["fork"] = [REFUSED_LABEL]
    result = run_job(case, event())
    printed = result["steps"].get("receipt", {}).get("stdout", "")
    starts = [line for line in printed.splitlines() if line.startswith(("::error title=x::y", "::set-output", "::add-mask",
                                                                         "##[error]", "::stop-commands::x"))]
    good = (result["error"] is None and result["status"] == 0 and result["receipt"] == 1 and result["still"] is None
            and result["comment"] is None and not writes(case) and result["kept"] is None and len(starts) == 5
            and printed.rstrip("\n").endswith("::error title=No receipt is posted::telltale receipt refused the two files "
                                               "the run kept, as it says above, so nothing is posted."))
    rows.append(row(good, "(extra, not counted) files telltale refuses, naming a path of them that holds runner commands",
                    f"the receipt step ended with {result['receipt']}, {len(writes(case))} writes; {len(starts)} of the 5 "
                    f"commands start a line of what telltale said, and a runner reads none of them{stopped(result)}"))
    if not good:
        extra_bad += 1
    # A field by its name in its file, of whichever pair.
    kinds = {label: where.split(": ", 1)[1] for label, where in fields.items()}
    not_shown = sorted(set(kinds.values()) - {kinds[label] for label in shown})
    rows.append(f"    info  {len(set(kinds.values())) - len(not_shown)} of {len(set(kinds.values()))} fields injected are "
                f"shown in a receipt of the three; the receipt shows none of: {'; '.join(not_shown)}")
    # The annotations quote the files too, as workflow commands. The second workflow does not make them.
    annotations = "annotations" in WORKFLOW.read_text()
    rows.append(f"    {'FAIL' if annotations else 'pass'}  telltale-fork-comment.yml runs no `telltale annotations`")
    if annotations:
        failed.append("annotations")
    return {"failed": failed, "total": count, "rows": rows, "unknown": unknown, "extra failed": extra_bad}


# ---------------------------------------------------------------------------------------------- K2 and K6


def long_summary(size):
    line = "- `Sources/Thing.swift:1` `let a = 1` and some words to make a line that is long enough to count\n"
    return "# Receipt for `abc`, against `def`\n\n" + line * (size // len(line) + 1)


def k2():
    old = WORK / "comment-before.sh"
    old.write_bytes(subprocess.run(["git", "-C", str(ROOT), "show", f"{BEFORE}:action/comment.sh"], capture_output=True,
                                   check=True).stdout)
    short = ROOT / "experiments" / "phase3-step8" / "after" / "911" / "receipt.md"
    long = WORK / "long-receipt.md"
    long.write_text(long_summary(70_000))
    earlier = "101 github-actions[bot] true\n102 github-actions[bot] true\n103 someone true\n104 github-actions[bot] false\n"
    cases = {
        "five arguments": ([str(short)], ""),
        "six arguments": ([str(short), "of someone/project"], ""),
        "five arguments, a summary that is cut": ([str(long)], ""),
        "six arguments, a summary that is cut": ([str(long), "of someone/project"], ""),
        "five arguments, with comments of earlier runs": ([str(short)], earlier),
    }
    failed, rows = [], []
    for name, (given, listing) in cases.items():
        seen = []
        for script in (old, COMMENT):
            case = new_case(f"k2-{re.sub(r'[^a-z0-9]+', '-', name)}-{script.parent.name}", [comments_answer(listing)])
            summary, *where = given
            done = run(["bash", str(script), REPOSITORY, str(NUMBER), summary, HEAD_911, "f" * 40, *where], case,
                       cwd=case["folder"] / "cwd")
            # The body's file is a new temporary one each time: its path is left out, and its bytes compared.
            seen.append((done.returncode, done.stdout, [(call["method"], call["path"], call["fields"], call["bodies"])
                                                        for call in calls(case)]))
        good = seen[0] == seen[1] and seen[0][0] == 0 and any(call[0] in ("POST", "PATCH") for call in seen[0][2])
        methods = [call[0] for call in seen[1][2]]
        rows.append(f"    {'pass' if good else 'FAIL'}  {name}: calls {methods}, bodies "
                    f"{'byte for byte the same' if seen[0][2] == seen[1][2] else 'NOT the same'}")
        if not good:
            failed.append(name)
    return failed, len(cases), rows


def k6():
    failed, rows = [], []
    tool = tool_commit()
    case = new_case("k6-the-comment", github())
    result = run_job(case, event())
    bodies = posted(case)
    receipt = case["folder"] / "runner-temp" / "receipt" / "receipt.md"
    last = (f"<sub>Made by telltale for commit {HEAD_911[:9]}, with the tool as it is at {tool[:9]} of the default branch, "
            f"from the files run {RUN} kept. Each run changes this comment.</sub>")
    expected = (f"{MARKER}\n{NOTE_TEXT}\n\n" + (receipt.read_text() if receipt.exists() else "") + f"\n{last}\n").encode()
    body = bodies[0] if len(bodies) == 1 else b""
    lines = body.decode().split("\n")
    good = (posts_once(result, case) and lines[:3] == [MARKER, NOTE_TEXT, ""] and lines[-2] == last and body == expected
            and NOTE.read_text() == NOTE_TEXT + "\n")
    rows.append(f"    {'pass' if good else 'FAIL'}  911's files from a fork: first lines {lines[:3] == [MARKER, NOTE_TEXT, '']}, "
                f"last line {lines[-2:-1] == [last]}, the whole body as expected {body == expected}{stopped(result)}")
    rows.append(f"          its last line: {lines[-2] if len(lines) > 1 else ''}")
    if not good:
        failed.append("the comment")
    # Not among K6's cases, and not counted in it: a comment that is cut says the whole is in the artifact of the run,
    # and the workflow's last step keeps the receipt as that run's artifact.
    kept = result["kept"] == ["receipt.md"] and result["order"][-1] == "keep"
    rows.append(row(kept, "(extra, not counted) the summary alone is kept as the run's artifact, telltale-receipt",
                    f"kept {result['kept']}"))
    # With the note, a summary that is cut still leaves the comment under what GitHub takes.
    long = WORK / "long-receipt-k6.md"
    long.write_text(long_summary(70_000))
    case = new_case("k6-a-long-summary", [comments_answer()])
    run(["bash", str(COMMENT), REPOSITORY, str(NUMBER), str(long), HEAD_911, tool,
         f"of the default branch, from the files run {RUN} kept", str(NOTE)], case, cwd=case["folder"] / "cwd")
    bodies = posted(case)
    size = len(bodies[0].decode()) if bodies else None
    good = size is not None and size < 65536 and "(The summary is cut here." in bodies[0].decode() \
        and bodies[0].decode().split("\n")[:2] == [MARKER, NOTE_TEXT]
    rows.append(f"    {'pass' if good else 'FAIL'}  a summary of {long.stat().st_size} bytes with the note: the comment has "
                f"{size} characters, of 65536 GitHub takes, and says it is cut")
    if not good:
        failed.append("a long summary")
    return {"failed": failed, "total": 2, "rows": rows, "extra failed": 0 if kept else 1}


# ---------------------------------------------------------------------------------------------- the runner itself


def altered(text, old, new):
    if text.count(old) != 1:
        raise SystemExit(f"The workflow does not have this once, to change for the runner's own check: {old!r}")
    return text.replace(old, new)


def swapped(text, first, second, end):
    """The text with the block from `first` up to `second` and the one from `second` up to `end` in each other's place."""
    at, middle, stop = text.find(first), text.find(second), text.find(end)
    if not 0 <= at < middle < stop:
        raise SystemExit("The workflow's steps are not where the runner's own check looks for them.")
    return text[:at] + text[middle:stop] + text[at:middle] + text[stop:]


def runner_self_test():
    """Copies of the workflow changed so that they should not pass, each with a case it must then fail. The runner
    passes none of them, or it does not read the workflow it runs. Most are run with the runner's expectation of the
    workflow taken from the copy itself, so that what fails them is running the steps, and not the comparison; those
    that add or change what is outside the steps' scripts are compared with the expectation as it is."""
    text = WORKFLOW.read_text()
    post_if = "        id: post\n        if: steps.still.outputs.post == 'true'\n"
    still = "      # The setup and the receipt take a minute or more"
    post = "      - name: Post the receipt on the pull request\n"
    keep = "      # A comment whose summary is cut"
    job_if = "github.event.workflow_run.event == 'pull_request' &&"
    push_if = altered(text, job_if, "github.event.workflow_run.event == 'push' &&")
    no_stop = altered(altered(text, '          echo "::stop-commands::$stop"\n', ""), '          echo "::$stop::"\n', "")
    copies = {
        # name: (the copy, the case, whether it is compared with the expectation as it is)
        "the post's if made false": (altered(text, post_if, "        id: post\n        if: false\n"), "found", False),
        "the check and the post swapped": (swapped(text, still, post, keep), "found", False),
        "the post's if no longer waits for the check": (
            altered(text, post_if, "        id: post\n        if: steps.outputs.outputs.post == 'true'\n"), "moved on",
            False),
        "the step that keeps the receipt left out": (text[:text.find(keep)].rstrip("\n") + "\n", "found", False),
        "an event value written into a step's script": (
            altered(text, '"$HEAD_SHA" "$RUNNER_TEMP/fork-outputs"',
                    '"${{ github.event.workflow_run.head_sha }}" "$RUNNER_TEMP/fork-outputs"'), "found", False),
        "the job's if requiring a push": (push_if, "found", True),
        "the job's if requiring a push, and the expectation changed to it": (push_if, "found", False),
        "defaults.run.working-directory: base added": (
            altered(text, "    timeout-minutes: 30\n",
                    "    timeout-minutes: 30\n    defaults:\n      run:\n        working-directory: base\n"), "found", True),
        "the two stop-commands lines removed, with 911's files": (no_stop, "found", True),
        "the two stop-commands lines removed, with files telltale refuses": (no_stop, "refused", True),
    }
    # A step that writes outside its case's folder, into this runner's own folder: the sandbox must stop it. Without
    # the sandbox it would write there, and K4 says so as unknown.
    outside = WORK / "cases" / "written-outside"
    if SANDBOX["usable"]:
        first = '          python3 -I base/action/fork-outputs.py "$GITHUB_REPOSITORY"'
        copies["a step that writes outside its case's folder"] = (
            altered(text, first, f'          echo x > ../../written-outside\n{first}'), "found", False)
    refused = WORK / "zips" / "self-refused.zip"
    refused.write_bytes(zipped([file_member("mutants.json", written(k5_refused()[0])),
                                file_member("fail-before.json", written(k5_refused()[1]))]))
    rows, failed = [], []
    with tempfile.TemporaryDirectory(dir=WORK) as scratch:
        for name, (changed, kind, compared) in copies.items():
            path = Path(scratch) / (re.sub(r"[^a-z0-9]+", "-", name) + ".yml")
            path.write_text(changed)
            case = new_case("self-" + re.sub(r"[^a-z0-9]+", "-", name),
                            github(recheck=pull(sha="4" * 40)) if kind == "moved on"
                            else github(served=refused) if kind == "refused" else github())
            if kind == "refused":
                case["fork"] = [REFUSED_LABEL]
            result = run_job(case, event(), workflow=path, expected=compared)
            if kind == "found":
                passed = posts_once(result, case)
            elif kind == "moved on":
                passed = stopped_before_the_post(result, case)
            else:
                passed = (result["error"] is None and result["receipt"] == 1 and not writes(case))
            rows.append(row(not passed, f"a copy with {name}",
                            f"its case {'passed, where it must fail' if passed else 'fails, as it must'}: the job "
                            f"{result['job']}, steps run {result['order']}, {len(writes(case))} writes"
                            f"{', killed for a write outside: ' + str(result['killed']) if result['killed'] else ''}"
                            f"{stopped(result)}"[:400]))
            if passed:
                failed.append(name)
    if outside.exists():
        rows.append(f"    FAIL  a step wrote {outside.relative_to(ROOT)}, outside its case's folder, and was not stopped")
        failed.append("the sandbox")
    return {"failed": failed, "total": len(copies), "rows": rows}


# ---------------------------------------------------------------------------------------------- K8


def k8(swift_test):
    if not swift_test:
        return None, "unknown: swift test was not run (--no-swift-test)"
    done = subprocess.run(["swift", "test", "-j", "4"], cwd=ROOT, capture_output=True, text=True)
    said = [line for line in (done.stdout + done.stderr).splitlines()
            if re.search(r"Executed [1-9]\d* tests|Test run with \d+ tests", line)]
    return done.returncode == 0, f"swift test ended with {done.returncode}: {'; '.join(said[-2:])}"


def main():
    if sys.argv[1:] == ["make-cases"]:
        make_cases()
        return 0
    if sys.argv[1:] not in ([], ["--no-swift-test"]):
        print(__doc__)
        return 2
    if not TELLTALE.exists():
        print(f"There is no {TELLTALE.relative_to(ROOT)}. Run swift build -j 4 first.")
        return 2
    shutil.rmtree(WORK / "cases", ignore_errors=True)
    shutil.rmtree(WORK / "zips", ignore_errors=True)
    (WORK / "bin").mkdir(parents=True, exist_ok=True)
    (WORK / "zips").mkdir(parents=True)
    (WORK / "bin" / "gh").write_text(FAKE_GH)
    (WORK / "bin" / "gh").chmod(0o755)
    (WORK / "zips" / "real-911.zip").write_bytes(zipped(real_members()))
    SANDBOX["usable"], SANDBOX["why"] = try_sandbox()
    print("The steps run under sandbox-exec." if SANDBOX["usable"]
          else f"The steps run without a sandbox: {SANDBOX['why']}. What K4 says of writes outside is unknown.")

    own = runner_self_test()
    own_good = not own["failed"]
    print(f"The runner {'reads' if own_good else 'does NOT read'} the steps it runs from the workflow: "
          f"{own['total'] - len(own['failed'])} of {own['total']} changed copies of it make a case fail")
    for one in own["rows"]:
        print(one)

    results = []
    for key, check, what in (("K2", k2, "an own branch's comment is as before"),
                             ("K3", k3, "the pull request is found only when it is the one"),
                             ("K4", k4, "the artifact is read as data, and refused when it is not what it should be"),
                             ("K5", k5, "what a fork's files record stays inside code spans"),
                             ("K6", k6, "the comment says where it is from")):
        said = check()
        if isinstance(said, tuple):
            failed, total, rows = said[:3]
            said = {"failed": failed, "total": total, "rows": rows}
        failed, total, extra_bad = said["failed"], said["total"], said.get("extra failed", 0)
        unknown = said.get("unknown", [])
        state = "FAIL" if failed or extra_bad else ("unknown" if unknown else "pass")
        results.append(state)
        print(f"{key} {state}: {what}: {total - len(failed)} of {total} cases"
              + (f", and {extra_bad} extra case{'s' if extra_bad > 1 else ''} failed" if extra_bad else "")
              + (f"; unknown: {'; '.join(unknown)}" if unknown and not failed and not extra_bad else ""))
        for one in said["rows"]:
            print(one)
    passed, said = k8("--no-swift-test" not in sys.argv)
    results.append("pass" if passed else ("unknown" if passed is None else "FAIL"))
    print(f"K8 {results[-1]}: the tool's own tests pass, and this runner is kept: {said}")
    print(f"{results.count('pass')} of {len(results)} expectations met here, {results.count('unknown')} unknown; the "
          f"runner's own check {'passes' if own_good else 'FAILS'}.")
    return 0 if own_good and all(state == "pass" for state in results) else 1


if __name__ == "__main__":
    sys.exit(main())
