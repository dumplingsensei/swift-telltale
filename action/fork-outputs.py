#!/usr/bin/env python3
"""Finds the pull request from a fork that a run of telltale was for, and takes the outputs of the two
checks from that run's artifact, as data. Or, with --still, asks whether that pull request is still the
one, just before its receipt is posted.

    fork-outputs.py <repository> <run id> <run attempt> <head repository> <head branch> <head commit> <out folder>
    fork-outputs.py --still <repository> <pull request number> <head repository> <head branch> <head commit>

<repository> is the repository the workflow runs in, as owner/name. The next five are of the run that
ended, as GitHub gives them in the workflow_run event. <out folder> must not be there yet: it is made,
and mutants.json and fail-before.json are written into it and nowhere else.

The pull request is found by asking GitHub, and not the artifact: of the open pull requests of
<repository> whose head is that repository and branch, exactly one must have the head commit.

Then GitHub is asked for the run as it is now, which must have the head commit. If it is at a later
attempt than the event names, the run was run again: that attempt is under way or done, and its own
event is the one that posts, so nothing is posted for this one. If it is at an earlier attempt, or
gives none, the run is refused. GitHub lists the artifacts of every attempt of a run, so only those
the attempt made are looked at: the ones made since GitHub says it started. What is left: GitHub gives
these times to the second, so an artifact of the earlier attempt made in the same second as this
attempt started would be counted as this one's. That ends in a refusal, as two are then found, or in
a receipt of the same commit, as every attempt of a run is of its one head commit and each file is
checked to be of it; never in a receipt of another commit.

Of the artifacts the attempt made, exactly one must be named telltale-receipt, of at most 20 MB. It
is read in memory and never unpacked to disk, and of it only mutants.json and fail-before.json at
its top are read, each at most 1 MB unpacked. Each must be a JSON object whose
"commit" is the head commit, with no string longer than 4096 characters, nothing nested deeper than
32, and no number that is not finite. What is written is each object as it was read, written out
again by this script, compactly and in at most 1 MB, so that the tool that reads it reads what was
checked here, and is given no more than this allows.

It ends with 0 when the two files are written, and when there is rightly nothing to post: no open pull
request has that head, or more than one has, or the run has been run again since this attempt, or the
attempt kept no artifact. It ends with 1 when the run is not as the event says, when the artifact is
there and is not what it should be, and when GitHub's API does not answer. It says why in
one sentence. For a workflow it writes post=true or post=false to GITHUB_OUTPUT, and the pull
request's number as number=<n> when there is something to post.

With --still it asks GitHub for that one pull request, and writes post=true only if it is open, its
head is still that repository, branch and commit, and its base is <repository>. If not, it says so,
writes post=false and ends with 0: the pull request moved on or was closed while the run worked, and
a later run is its. It ends with 1 when GitHub's API does not answer.

Nothing that the event or the artifact holds is printed. A runner takes a line of a step's output for
a command, and a branch's name or a file of the fork's could be written to be one.

It needs `gh`, and a token in GH_TOKEN that can read the repository's pull requests and its runs'
artifacts. `gh` is given its arguments as a list, and never through a shell.
"""
import datetime
import io
import json
import math
import os
import re
import stat
import subprocess
import sys
import threading
import zipfile

ARTIFACT = "telltale-receipt"
MEMBERS = ("mutants.json", "fail-before.json")
# As GitHub gives the artifact's size, and as each member is when unpacked and when written again. A
# megabyte is a million bytes. The two checks' outputs of the runs so far were at most 16 kB.
ARTIFACT_LIMIT = 20_000_000
MEMBER_LIMIT = 1_000_000
# What a member may hold, once read. The receipt quotes its strings, and the tool reads it with
# recursion. The runs so far had strings of at most 420 characters, nested at most 8 deep.
STRING_LIMIT = 4096
DEPTH_LIMIT = 32
# An answer of GitHub's API that is one object, as for one pull request or one attempt of a run.
ONE_LIMIT = 1_000_000
# An answer of GitHub's API that is a list, of all its pages. A hundred pull requests are about a megabyte.
LISTING_LIMIT = 50_000_000


class Nothing(Exception):
    """There is rightly nothing to post. The run ends well."""


class Refused(Exception):
    """Something is not as it should be, and nothing is posted. The run fails."""


def say(kind, title, sentence):
    # Both are this script's own words and numbers, with no line break, and no comma or colon in the title.
    print(f"::{kind} title={title}::{sentence}" if os.environ.get("GITHUB_ACTIONS") == "true" else sentence)
    sys.stdout.flush()


def gh(arguments, limit, what):
    """What `gh api` writes to standard output for these arguments, cut off and refused past `limit` bytes."""
    try:
        process = subprocess.Popen(["gh", "api", *arguments], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE)
    except OSError:
        raise Refused(f"gh could not be started to ask GitHub for {what}.")
    # Read beside standard output, so that neither can fill and stop gh. Only its HTTP status is ever used.
    errors = []
    reader = threading.Thread(target=lambda: errors.append(process.stderr.read(65536)), daemon=True)
    reader.start()
    chunks, size = [], 0
    while True:
        chunk = process.stdout.read(65536)
        if not chunk:
            break
        size += len(chunk)
        if size > limit:
            process.kill()
            process.wait()
            raise Refused(f"GitHub's answer for {what} was over {limit} bytes, more than it should be.")
        chunks.append(chunk)
    status = process.wait()
    reader.join(5)
    if status != 0:
        # gh's own words could quote the branch's name. Only the HTTP status is taken from them.
        found = re.search(rb"HTTP (\d{3})", b"".join(errors))
        http = f" with HTTP status {found.group(1).decode()}" if found else ""
        raise Refused(f"GitHub's API did not answer for {what}{http}: gh ended with status {status}.")
    return b"".join(chunks)


def unique(pairs):
    """An object of JSON with no name twice. Two parsers can take different ones of a name given twice."""
    out = {}
    for name, value in pairs:
        if name in out:
            raise ValueError("a name is given twice in one object")
        out[name] = value
    return out


def no_constant(name):
    raise ValueError("NaN and Infinity are not JSON")


def finite(text):
    """A number with a fraction or an exponent, refused if it is not finite once read, as 1e309 is not."""
    value = float(text)
    if not math.isfinite(value):
        raise ValueError("a number is not finite once read")
    return value


def parsed(text):
    return json.loads(text, object_pairs_hook=unique, parse_constant=no_constant, parse_float=finite)


def within(value):
    """Whether no string of `value`, name or value, is longer than STRING_LIMIT, and nothing in it is nested deeper
    than DEPTH_LIMIT. The value itself is at depth 1. Walked without recursion."""
    left = [(value, 1)]
    while left:
        one, depth = left.pop()
        if depth > DEPTH_LIMIT:
            return False
        if isinstance(one, str):
            if len(one) > STRING_LIMIT:
                return False
        elif isinstance(one, dict):
            for name, inner in one.items():
                if len(name) > STRING_LIMIT:
                    return False
                left.append((inner, depth + 1))
        elif isinstance(one, list):
            left.extend((inner, depth + 1) for inner in one)
    return True


def pages(data, what):
    """The JSON values `gh api --paginate` wrote one after another, one for each page."""
    try:
        text = data.decode("utf-8")
        decoder = json.JSONDecoder(object_pairs_hook=unique, parse_constant=no_constant)
        out, at = [], 0
        while True:
            while at < len(text) and text[at] in " \t\r\n":
                at += 1
            if at == len(text):
                return out
            value, at = decoder.raw_decode(text, at)
            out.append(value)
    except (UnicodeDecodeError, ValueError, RecursionError):
        raise Refused(f"GitHub's answer for {what} is not JSON that can be read.")


def field(value, *names):
    for name in names:
        if not isinstance(value, dict):
            return None
        value = value.get(name)
    return value


def number(value):
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def the_one(one, repository, head_repository, branch, head):
    """Whether the pull request `one`, as GitHub gives it, is open, has that head and is of `repository`."""
    return (field(one, "state") == "open" and field(one, "head", "sha") == head
            and field(one, "head", "ref") == branch
            and field(one, "head", "repo", "full_name") == head_repository
            and field(one, "base", "repo", "full_name") == repository)


def pull_request(repository, head_repository, branch, head):
    """The number of the one open pull request of `repository` with that head, or Nothing."""
    owner = head_repository.split("/")[0]
    what = "the open pull requests with the run's head"
    # The head is given as a field, which gh encodes into the query, and not written into the path.
    data = gh(["--method", "GET", f"repos/{repository}/pulls", "-f", "state=open", "-f", f"head={owner}:{branch}",
               "-f", "per_page=100", "--paginate"], LISTING_LIMIT, what)
    pulls = []
    for page in pages(data, what):
        if not isinstance(page, list):
            raise Refused(f"GitHub's answer for {what} is not a list.")
        pulls += page
    # GitHub's filter is not relied on: each of the four is compared here.
    found = [one for one in pulls if the_one(one, repository, head_repository, branch, head)]
    if not found:
        raise Nothing("No open pull request of this repository has the run's head repository, branch and commit as its "
                      "head, so nothing is posted: it was closed or has moved on, and a later run is its.")
    if len(found) > 1:
        raise Nothing(f"{len(found)} open pull requests of this repository have the run's head repository, branch and "
                      "commit as their head, so nothing is posted: which one the receipt is for is not known.")
    if not number(found[0].get("number")):
        raise Refused("GitHub's answer gives the pull request no number.")
    return found[0]["number"]


def moment(value):
    """A time as GitHub's API gives it, such as 2026-12-11T17:28:52Z, or None if it is not one."""
    if not isinstance(value, str):
        return None
    try:
        return datetime.datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return None


def latest(repository, run, attempt, head):
    """Nothing if GitHub has the run at a later attempt than `attempt` now. The run must have the head commit, and be at
    that attempt or a later one."""
    what = f"run {run}"
    answer = pages(gh(["--method", "GET", f"repos/{repository}/actions/runs/{run}"], ONE_LIMIT, what), what)
    one = answer[0] if len(answer) == 1 else None
    if not (number(field(one, "id")) and one["id"] == int(run)):
        raise Refused(f"GitHub's answer for {what} is not of that run.")
    if field(one, "head_sha") != head:
        raise Refused(f"GitHub gives run {run} another head commit than its event does, so nothing is posted.")
    now = field(one, "run_attempt")
    if not number(now) or now < int(attempt):
        raise Refused(f"GitHub gives run {run} no attempt, or one before attempt {attempt} that its event names, so "
                      "nothing is posted.")
    if now > int(attempt):
        raise Nothing(f"Run {run} is at attempt {now} and this event is of attempt {attempt}, so nothing is posted: a later "
                      "attempt of the run is under way or done, and its own event is the one that posts.")


def started(repository, run, attempt):
    """When GitHub says the attempt of the run started."""
    what = f"attempt {attempt} of run {run}"
    answer = pages(gh(["--method", "GET", f"repos/{repository}/actions/runs/{run}/attempts/{attempt}"], ONE_LIMIT, what),
                   what)
    one = answer[0] if len(answer) == 1 else None
    if not (number(field(one, "id")) and one["id"] == int(run) and number(field(one, "run_attempt"))
            and one["run_attempt"] == int(attempt)):
        raise Refused(f"GitHub's answer for {what} is not of that attempt of that run.")
    when = moment(field(one, "run_started_at"))
    if when is None:
        raise Refused(f"GitHub's answer for {what} gives no time it started.")
    return when


def artifact(repository, run, attempt, head):
    """The zip of the one artifact named telltale-receipt that the attempt of the run made, as bytes, or Nothing if it
    made none or the run has been run again since."""
    latest(repository, run, attempt, head)
    since = started(repository, run, attempt)
    what = f"the artifacts of run {run}"
    data = gh(["--method", "GET", f"repos/{repository}/actions/runs/{run}/artifacts", "-f", "per_page=100",
               "--paginate"], LISTING_LIMIT, what)
    named = []
    for page in pages(data, what):
        if not isinstance(field(page, "artifacts"), list):
            raise Refused(f"GitHub's answer for {what} has no list of artifacts.")
        named += [one for one in page["artifacts"] if field(one, "name") == ARTIFACT]
    # The artifacts of every attempt of the run are listed. One an earlier attempt made is not this attempt's, and is
    # left alone: the comment is of what this attempt ran.
    if any(moment(field(one, "created_at")) is None for one in named):
        raise Refused(f"GitHub's answer gives an artifact named {ARTIFACT} of run {run} no time it was made, so which "
                      "attempt made it is not known, and nothing is posted.")
    named = [one for one in named if moment(one["created_at"]) >= since]
    if not named:
        raise Nothing(f"Attempt {attempt} of run {run} kept no artifact named {ARTIFACT}, so nothing is posted: the run "
                      "did not get that far.")
    if len(named) > 1:
        raise Refused(f"Attempt {attempt} of run {run} kept {len(named)} artifacts named {ARTIFACT}, where one is made, "
                      "so nothing is posted.")
    one = named[0]
    if not number(one.get("id")):
        raise Refused(f"GitHub's answer gives the artifact {ARTIFACT} of run {run} no id.")
    if one.get("expired") is not False:
        raise Refused(f"The artifact {ARTIFACT} of run {run} has expired, or GitHub does not say it has not, so nothing "
                      "is posted.")
    size = one.get("size_in_bytes")
    if not (isinstance(size, int) and not isinstance(size, bool) and 0 <= size <= ARTIFACT_LIMIT):
        raise Refused(f"The artifact {ARTIFACT} of run {run} is over {ARTIFACT_LIMIT} bytes, or GitHub gives no size for "
                      "it, so nothing is posted.")
    # Held to the same size as it is read: what GitHub gave as its size is not relied on.
    return gh([f"repos/{repository}/actions/artifacts/{one['id']}/zip"], ARTIFACT_LIMIT, f"the artifact of run {run}")


def member(archive, name, head):
    """The JSON object of the member `name` at the top of the zip, checked."""
    # By the name as the zip has it: zipfile cuts a name at a NUL, and two names that differ there would look alike.
    same = [info for info in archive.infolist() if info.orig_filename == name or info.filename == name]
    if not same:
        raise Refused(f"The artifact has no member named {name} at its top, so nothing is posted.")
    if len(same) > 1:
        raise Refused(f"The artifact has {len(same)} members named {name}, so which is meant is not known, and nothing is "
                      "posted.")
    info = same[0]
    if info.orig_filename != name:
        raise Refused(f"The artifact has a member whose name only looks like {name}, so nothing is posted.")
    mode = info.external_attr >> 16
    if stat.S_ISLNK(mode):
        raise Refused(f"The artifact's {name} is a symbolic link and not a file, so nothing is posted.")
    if (mode and not stat.S_ISREG(mode)) or info.is_dir():
        raise Refused(f"The artifact's {name} is not a plain file, so nothing is posted.")
    if info.flag_bits & 0x1 or info.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
        raise Refused(f"The artifact's {name} is encrypted or packed in a way this does not read, so nothing is posted.")
    if info.file_size > MEMBER_LIMIT:
        raise Refused(f"The artifact's {name} is over {MEMBER_LIMIT} bytes unpacked, so nothing is posted.")
    # The size the zip's directory gives is held to the limit above, and zipfile stops reading the member at that
    # size, so no more than the limit is ever read: bytes past it are not looked at. A member whose bytes up to it are
    # not what the CRC the directory gives says is refused by zipfile's check of it, as reading ends.
    try:
        with archive.open(info) as opened:
            data = opened.read(MEMBER_LIMIT + 1)
    except Exception:
        raise Refused(f"The artifact's {name} cannot be unpacked whole: the zip is damaged or not what it says it is, so "
                      "nothing is posted.")
    if len(data) > MEMBER_LIMIT:
        raise Refused(f"The artifact's {name} is over {MEMBER_LIMIT} bytes unpacked, so nothing is posted.")
    try:
        value = parsed(data.decode("utf-8"))
    except (UnicodeDecodeError, ValueError, RecursionError):
        raise Refused(f"The artifact's {name} is not JSON that can be read, so nothing is posted.")
    if not isinstance(value, dict):
        raise Refused(f"The artifact's {name} is JSON but not an object, so nothing is posted.")
    if not within(value):
        raise Refused(f"The artifact's {name} has a string longer than {STRING_LIMIT} characters or is nested deeper than "
                      f"{DEPTH_LIMIT}, so nothing is posted.")
    if value.get("commit") != head:
        raise Refused(f"The artifact's {name} is not of the run's head commit, so nothing is posted.")
    return value


def compact(value, name):
    """The member as it is written again: compactly, in ASCII, and no larger than it may be read."""
    text = json.dumps(value, ensure_ascii=True, allow_nan=False, separators=(",", ":")) + "\n"
    if len(text) > MEMBER_LIMIT:
        raise Refused(f"The artifact's {name} would be over {MEMBER_LIMIT} bytes as it is written again, so nothing is "
                      "posted.")
    return text


NAME = re.compile(r"[A-Za-z0-9-]+/[A-Za-z0-9._-]+")
COMMIT = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")


def still(arguments):
    """Whether the pull request is still the one the receipt was made for. Nothing if it is not."""
    if len(arguments) != 5:
        raise Refused("With --still it takes five arguments: repository, pull request number, head repository, head "
                      "branch and head commit.")
    repository, pr, head_repository, branch, head = arguments
    if not NAME.fullmatch(repository) or not NAME.fullmatch(head_repository):
        raise Refused("A repository is not given as owner/name.")
    if not re.fullmatch(r"[1-9][0-9]{0,9}", pr) or not branch or not COMMIT.fullmatch(head):
        raise Refused("The pull request's number, head branch or head commit is not given as it should be.")
    what = f"pull request {pr}"
    answer = pages(gh(["--method", "GET", f"repos/{repository}/pulls/{pr}"], ONE_LIMIT, what), what)
    one = answer[0] if len(answer) == 1 else None
    if not (number(field(one, "number")) and one["number"] == int(pr)):
        raise Refused(f"GitHub's answer for {what} is not of that pull request.")
    if not the_one(one, repository, head_repository, branch, head):
        raise Nothing(f"Pull request {pr} is no longer open with the run's head repository, branch and commit as its "
                      "head, so nothing is posted: it moved on or was closed while this run worked, and a later run is "
                      "its.")
    return int(pr)


def main(arguments):
    if len(arguments) != 7:
        raise Refused("It takes seven arguments: repository, run id, run attempt, head repository, head branch, head "
                      "commit and out folder.")
    repository, run, attempt, head_repository, branch, head, out = arguments
    if not NAME.fullmatch(repository):
        raise Refused("The repository is not given as owner/name.")
    if not re.fullmatch(r"[1-9][0-9]{0,19}", run):
        raise Refused("The run id is not a number.")
    if not re.fullmatch(r"[1-9][0-9]{0,4}", attempt):
        raise Refused("The run attempt is not a number.")
    if not COMMIT.fullmatch(head):
        raise Refused("The head commit is not a commit's full name.")
    if not NAME.fullmatch(head_repository) or not branch:
        raise Nothing("The run names no head repository or branch, as when the fork was deleted, so no pull request can "
                      "be found for it, and nothing is posted.")
    if head_repository == repository:
        raise Nothing("The run is of a branch of this repository, whose own run posts its receipt, so nothing is posted "
                      "here.")
    if os.path.lexists(out):
        raise Refused("The out folder is there already. Give one that is not.")

    found = pull_request(repository, head_repository, branch, head)
    data = artifact(repository, run, attempt, head)
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except Exception:
        raise Refused(f"The artifact {ARTIFACT} of run {run} is not a zip that can be read, so nothing is posted.")
    texts = {name: compact(member(archive, name, head), name) for name in MEMBERS}

    # Both are checked before either is written. Each is written new, and not through a link.
    os.mkdir(out)
    for name, text in texts.items():
        made = os.open(os.path.join(out, name), os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644)
        with os.fdopen(made, "w", encoding="ascii") as file:
            file.write(text)
    return found


if __name__ == "__main__":
    outputs = os.environ.get("GITHUB_OUTPUT")
    lines, status = ["post=false"], 0
    try:
        if sys.argv[1:2] == ["--still"]:
            found = still(sys.argv[2:])
            lines = ["post=true"]
            say("notice", "The pull request is still the one", f"Pull request {found} is still open with the run's head as "
                "its head, so the receipt is posted.")
        else:
            found = main(sys.argv[1:])
            lines = ["post=true", f"number={found}"]
            say("notice", "A receipt is to be posted", f"The two files of the run are taken for pull request {found}.")
    except Nothing as nothing:
        say("notice", "No receipt is posted", str(nothing))
    except Refused as refused:
        say("error", "No receipt is posted", str(refused))
        status = 1
    except Exception as error:
        # Its message is not printed: it could quote what was read.
        say("error", "No receipt is posted", f"The script stopped on an error it does not look for, {type(error).__name__}.")
        status = 1
    if outputs:
        with open(outputs, "a", encoding="ascii") as file:
            file.write("".join(line + "\n" for line in lines))
    sys.exit(status)
