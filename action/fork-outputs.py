#!/usr/bin/env python3
"""Finds the pull request from a fork that a run of telltale was for, and takes the outputs of the two
checks from that run's artifact, as data.

    fork-outputs.py <repository> <run id> <head repository> <head branch> <head commit> <out folder>

<repository> is the repository the workflow runs in, as owner/name. The next four are of the run that
ended, as GitHub gives them in the workflow_run event. <out folder> must not be there yet: it is made,
and mutants.json and fail-before.json are written into it and nowhere else.

The pull request is found by asking GitHub, and not the artifact: of the open pull requests of
<repository> whose head is that repository and branch, exactly one must have the head commit. The run
must have kept exactly one artifact named telltale-receipt, of at most 20 MB. It is read in memory and
never unpacked to disk, and of it only mutants.json and fail-before.json at its top are read, each at
most 5 MB unpacked. Each must be a JSON object whose "commit" is the head commit. What is written is
each object as it was read, written out again by this script, so that the tool that reads it reads
what was checked here.

It ends with 0 when the two files are written, and when there is rightly nothing to post: no open pull
request has that head, or more than one has, or the run kept no artifact. It ends with 1 when the
artifact is there and is not what it should be, and when GitHub's API does not answer. It says why in
one sentence. For a workflow it writes post=true or post=false to GITHUB_OUTPUT, and the pull
request's number as number=<n> when there is something to post.

Nothing that the event or the artifact holds is printed. A runner takes a line of a step's output for
a command, and a branch's name or a file of the fork's could be written to be one.

It needs `gh`, and a token in GH_TOKEN that can read the repository's pull requests and its runs'
artifacts. `gh` is given its arguments as a list, and never through a shell.
"""
import io
import json
import os
import re
import stat
import subprocess
import sys
import threading
import zipfile

ARTIFACT = "telltale-receipt"
MEMBERS = ("mutants.json", "fail-before.json")
# As GitHub gives the artifact's size, and as each member is when unpacked. A megabyte is a million bytes.
ARTIFACT_LIMIT = 20_000_000
MEMBER_LIMIT = 5_000_000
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


def parsed(text):
    return json.loads(text, object_pairs_hook=unique, parse_constant=no_constant)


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
    # GitHub's filter is not relied on: each of the three is compared here.
    found = [one for one in pulls
             if field(one, "state") == "open" and field(one, "head", "sha") == head
             and field(one, "head", "repo", "full_name") == head_repository
             and field(one, "base", "repo", "full_name") == repository]
    if not found:
        raise Nothing("No open pull request of this repository has the run's head repository, branch and commit as its "
                      "head, so nothing is posted: it was closed or has moved on, and a later run is its.")
    if len(found) > 1:
        raise Nothing(f"{len(found)} open pull requests of this repository have the run's head repository, branch and "
                      "commit as their head, so nothing is posted: which one the receipt is for is not known.")
    if not number(found[0].get("number")):
        raise Refused("GitHub's answer gives the pull request no number.")
    return found[0]["number"]


def artifact(repository, run):
    """The zip of the run's one artifact named telltale-receipt, as bytes, or Nothing if it kept none."""
    what = f"the artifacts of run {run}"
    data = gh(["--method", "GET", f"repos/{repository}/actions/runs/{run}/artifacts", "-f", "per_page=100",
               "--paginate"], LISTING_LIMIT, what)
    named = []
    for page in pages(data, what):
        if not isinstance(field(page, "artifacts"), list):
            raise Refused(f"GitHub's answer for {what} has no list of artifacts.")
        named += [one for one in page["artifacts"] if field(one, "name") == ARTIFACT]
    if not named:
        raise Nothing(f"Run {run} kept no artifact named {ARTIFACT}, so nothing is posted: the run did not get that far.")
    if len(named) > 1:
        raise Refused(f"Run {run} kept {len(named)} artifacts named {ARTIFACT}, where one is made, so nothing is posted.")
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
    # Held to the limit as it is read too, and not only by the size the zip's directory gives.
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
    if value.get("commit") != head:
        raise Refused(f"The artifact's {name} is not of the run's head commit, so nothing is posted.")
    return value


def main(arguments):
    if len(arguments) != 6:
        raise Refused("It takes six arguments: repository, run id, head repository, head branch, head commit and out "
                      "folder.")
    repository, run, head_repository, branch, head, out = arguments
    name = re.compile(r"[A-Za-z0-9-]+/[A-Za-z0-9._-]+")
    if not name.fullmatch(repository):
        raise Refused("The repository is not given as owner/name.")
    if not re.fullmatch(r"[1-9][0-9]{0,19}", run):
        raise Refused("The run id is not a number.")
    if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", head):
        raise Refused("The head commit is not a commit's full name.")
    if not name.fullmatch(head_repository) or not branch:
        raise Nothing("The run names no head repository or branch, as when the fork was deleted, so no pull request can "
                      "be found for it, and nothing is posted.")
    if head_repository == repository:
        raise Nothing("The run is of a branch of this repository, whose own run posts its receipt, so nothing is posted "
                      "here.")
    if os.path.lexists(out):
        raise Refused("The out folder is there already. Give one that is not.")

    found = pull_request(repository, head_repository, branch, head)
    data = artifact(repository, run)
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except Exception:
        raise Refused(f"The artifact {ARTIFACT} of run {run} is not a zip that can be read, so nothing is posted.")
    values = {name: member(archive, name, head) for name in MEMBERS}

    # Both are checked before either is written. Each is written new, and not through a link.
    os.mkdir(out)
    for name, value in values.items():
        made = os.open(os.path.join(out, name), os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644)
        with os.fdopen(made, "w", encoding="ascii") as file:
            json.dump(value, file, ensure_ascii=True, indent=1)
            file.write("\n")
    return found


if __name__ == "__main__":
    outputs = os.environ.get("GITHUB_OUTPUT")
    lines, status = ["post=false"], 0
    try:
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
