#!/usr/bin/env python3
"""Phase 3, step 9: checks K2 to K6 and K8 of ACCEPTANCE.md on this machine, against answers of GitHub made up here.

    swift build -j 4
    python3 experiments/phase3-step9/accept.py                 # a few seconds, and swift test, about ten more
    python3 experiments/phase3-step9/accept.py --no-swift-test # K8 is then unknown
    python3 experiments/phase3-step9/accept.py make-cases      # writes cases/k5/ again from step 7's outputs

It runs the second workflow's path as telltale-fork-comment.yml has it: action/fork-outputs.py, then, if that
says there is something to post, `telltale receipt` on the two files it wrote, then action/comment.sh with the
note and the last line that workflow gives it. Those last two steps are written out again here, after the
workflow's text. A fake `gh`, first on PATH, serves made-up answers of GitHub's API and records every call it
gets, so that "nothing is posted" is seen as no POST, PATCH or DELETE recorded. The made-up artifacts are zips
made here and served from .work. The inputs of K5 are files, in cases/k5/, made from step 7's outputs of the
runner by make-cases; the run checks that they are what make-cases makes.

K2 runs comment.sh as it was before this step, at the commit named below, and as it is, with the same arguments,
and compares the calls and the comments' bytes.

What it makes is in .work/phase3-step9/, whose cases and zips it removes first. One line for each expectation,
with its count of cases, and a line for each case under it. It ends with 1 if one is not met. K1 (actionlint and
shellcheck) and K7 (reading the workflow) are not run here.
"""
import base64
import io
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import warnings
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WORK = ROOT / ".work" / "phase3-step9"
TELLTALE = ROOT / ".build" / "out" / "Products" / "Debug" / "telltale"
SCRIPT = ROOT / "action" / "fork-outputs.py"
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


def artifacts_answer(artifacts):
    # Two pages, as `gh api --paginate` writes them: one JSON value after another.
    pages = [{"total_count": len(artifacts), "artifacts": artifacts[:1]},
             {"total_count": len(artifacts), "artifacts": artifacts[1:]}]
    return {"method": "GET", "path": f"repos/{REPOSITORY}/actions/runs/{RUN}/artifacts", "fields": {"per_page": "100"},
            "stdout": "".join(json.dumps(page) for page in pages)}


def artifact(name="telltale-receipt", size=1000, number=ARTIFACT_ID, expired=False):
    return {"id": number, "name": name, "size_in_bytes": size, "expired": expired}


def zip_answer(path, number=ARTIFACT_ID):
    return {"method": "GET", "path": f"repos/{REPOSITORY}/actions/artifacts/{number}/zip", "fields": {},
            "file": str(path)}


def comments_answer(stdout="", number=NUMBER):
    return {"method": "GET", "path": f"repos/{REPOSITORY}/issues/{number}/comments", "fields": {}, "stdout": stdout}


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


# ---------------------------------------------------------------------------------------------- the path


def run(command, case, env=None, **kwargs):
    return subprocess.run(command, capture_output=True, env={**os.environ, **case["env"], **(env or {})}, **kwargs)


def new_case(name, answers):
    folder = WORK / "cases" / name
    folder.mkdir(parents=True)
    (folder / "cwd").mkdir()
    (folder / "tmp").mkdir()
    (folder / "answers.json").write_text(json.dumps(answers))
    env = {"PATH": f"{WORK / 'bin'}:{os.environ['PATH']}", "FAKE_GH_LOG": str(folder / "gh.log"),
           "FAKE_GH_ANSWERS": str(folder / "answers.json"), "GITHUB_ACTIONS": "true",
           "GITHUB_OUTPUT": str(folder / "github-output"), "TMPDIR": str(folder / "tmp")}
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


def fork_path(case, branch=BRANCH, head=HEAD_911, head_repository=HEAD_REPOSITORY):
    """The steps of telltale-fork-comment.yml after the checkout, as it runs them. The setup is this build."""
    folder = case["folder"]
    found = run(["python3", "-I", str(SCRIPT), REPOSITORY, RUN, head_repository, branch, head, str(folder / "out")],
                case, cwd=folder / "cwd")
    outputs = dict(line.split("=", 1) for line in (folder / "github-output").read_text().splitlines()) \
        if (folder / "github-output").exists() else {}
    result = {"status": found.returncode, "stdout": found.stdout.decode(), "stderr": found.stderr.decode(),
              "outputs": outputs, "receipt": None, "comment": None}
    if found.returncode != 0 or outputs.get("post") != "true":
        return result
    made = run([str(TELLTALE), "receipt", "--mutants", str(folder / "out" / "mutants.json"), "--fail-before",
                str(folder / "out" / "fail-before.json"), "--out-dir", str(folder / "receipt")], case, cwd=folder / "cwd")
    result["receipt"] = made.returncode
    if made.returncode != 0:
        result["receipt-said"] = made.stderr.decode()
        return result
    posting = run(["bash", str(COMMENT), REPOSITORY, outputs["number"], str(folder / "receipt" / "receipt.md"), head,
                   tool_commit(), f"of the default branch, from the files run {RUN} kept", str(NOTE)], case,
                  cwd=folder / "cwd")
    result["comment"] = posting.returncode
    result["comment-said"] = posting.stdout.decode() + posting.stderr.decode()
    return result


def left_behind(case, posts):
    """What the case's folder holds that the path should not have written."""
    folder = case["folder"]
    allowed = {"answers.json", "gh.log", "github-output", "cwd", "tmp"}
    if posts:
        allowed |= {"out", "out/mutants.json", "out/fail-before.json", "receipt", "receipt/receipt.md",
                    "receipt/receipt.json", "receipt/receipt.sarif"}
    there = {str(path.relative_to(folder)) for path in folder.rglob("*")}
    return sorted(there - allowed)


def said_one_sentence(result, kind, words):
    lines = result["stdout"].splitlines()
    return (len(lines) == 1 and lines[0].startswith(f"::{kind} title=No receipt is posted::") and words in lines[0]
            and result["stderr"] == "")


# ---------------------------------------------------------------------------------------------- K3


def k3():
    found_listing = [pull()]
    odd = "it's a b&c$(touch ran)"
    cases = {
        "found": ([found_listing], BRANCH, True),
        "none": ([[]], BRANCH, False),
        "two": ([[pull(), pull(number=NUMBER + 1)]], BRANCH, False),
        "another head commit": ([[pull(sha="1" * 40)]], BRANCH, False),
        "same branch name, another repository": ([[pull(head_repository="another/fork")]], BRANCH, False),
        "a quote, a space, $(...) and & in the branch's name": ([[]], odd, False),
    }
    failed, rows = [], []
    for name, (listings, branch, posts) in cases.items():
        answers = [pulls_answer(listings[0], branch), artifacts_answer([artifact()]), comments_answer()]
        path = WORK / "zips" / "real-911.zip"
        answers.append(zip_answer(path))
        case = new_case("k3-" + re.sub(r"[^a-z0-9]+", "-", name), answers)
        result = fork_path(case, branch=branch)
        heads = [call["fields"].get("head") for call in calls(case) if call["path"] == f"repos/{REPOSITORY}/pulls"]
        good = (result["status"] == 0 and heads == [f"someone:{branch}"]
                and not (case["folder"] / "cwd" / "ran").exists() and not left_behind(case, posts)
                and branch not in result["stdout"])
        if posts:
            good = good and result["outputs"] == {"post": "true", "number": str(NUMBER)} and result["comment"] == 0 \
                and [(call["method"], call["path"]) for call in writes(case)] == [("POST", f"repos/{REPOSITORY}/issues/{NUMBER}/comments")]
        else:
            good = good and result["outputs"] == {"post": "false"} and not writes(case) \
                and result["stdout"].startswith("::notice title=No receipt is posted::") \
                and not any("artifacts" in (call["path"] or "") for call in calls(case))
        rows.append(f"    {'pass' if good else 'FAIL'}  {name}: status {result['status']}, outputs {result['outputs']}, "
                    f"{len(writes(case))} writes; {result['stdout'].strip()}")
        if not good:
            failed.append(name)
    # Not one of K3's cases, and not counted in it: the same odd name, with GitHub answering that a pull request has
    # it as its head. It shows the name reaches GitHub whole and the pull request is then found.
    case = new_case("k3-extra-odd-name-found", [pulls_answer([pull(branch=odd)], odd), artifacts_answer([artifact()]),
                                                zip_answer(WORK / "zips" / "real-911.zip"), comments_answer()])
    result = fork_path(case, branch=odd)
    extra = (result["status"] == 0 and result["outputs"].get("number") == str(NUMBER) and len(writes(case)) == 1
             and not (case["folder"] / "cwd" / "ran").exists() and odd not in result["stdout"])
    rows.append(f"    {'pass' if extra else 'FAIL'}  (extra, not counted) the odd name, with a pull request that has it: "
                f"{len(writes(case))} posted to number {result['outputs'].get('number')}")
    return failed, len(cases), rows, extra


# ---------------------------------------------------------------------------------------------- K4


def k4():
    zips = WORK / "zips"
    real = real_members()
    commit = HEAD_911.encode()

    def member_json(name, value):
        return file_member(name, json.dumps(value).encode())

    big = b'{"commit": "' + commit + b'", "pad": "' + b"x" * 5_000_000 + b'"}'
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
    }
    for name, data in made.items():
        (zips / (re.sub(r"[^a-z0-9]+", "-", name) + ".zip")).write_bytes(data)
    over = zips / "over-the-size.bin"
    over.write_bytes(b"\0" * 20_000_001)
    cases = {
        # name: (artifacts listed, zip served, status, what the sentence says)
        "no artifact": ([artifact(name="telltale-logs")], None, 0, "kept no artifact named telltale-receipt"),
        "two of the name": ([artifact(), artifact(number=ARTIFACT_ID + 1)], None, 1, "kept 2 artifacts named"),
        "one over the size": ([artifact(size=20_000_001)], None, 1, "is over 20000000 bytes"),
        "a member over its size": (None, None, 1, "is over 5000000 bytes unpacked"),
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
    }
    failed, rows, extra_failed = [], [], []
    for counted, table in ((True, cases), (False, extras)):
        for name, (listed, served, status, words) in table.items():
            served = served or zips / (re.sub(r"[^a-z0-9]+", "-", name) + ".zip")
            answers = [pulls_answer([pull()]), artifacts_answer(listed or [artifact()]), zip_answer(served),
                       comments_answer()]
            case = new_case("k4-" + re.sub(r"[^a-z0-9]+", "-", name), answers)
            result = fork_path(case)
            kind = "notice" if status == 0 else "error"
            good = (result["status"] == status and result["outputs"] == {"post": "false"} and not writes(case)
                    and said_one_sentence(result, kind, words) and not left_behind(case, False))
            label = name if counted else f"(extra, not counted) {name}"
            rows.append(f"    {'pass' if good else 'FAIL'}  {label}: status {result['status']}, {len(writes(case))} writes, "
                        f"left behind {left_behind(case, False)}; {result['stdout'].strip()}")
            if not good:
                (failed if counted else extra_failed).append(name)
    return failed, len(cases), rows, extra_failed


# ---------------------------------------------------------------------------------------------- K5


def hostile(label, shape):
    """What a fork's file can hold: a link, a bare URL, a mention, a reference, a heading after a line break, a tag,
    a table's row, runs of one, two and three backticks, and a backtick with a combining mark after it. Each of the
    first three shapes has all of them, in another order, so that what a short field is cut to holds some of each."""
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
        shape = len(self.fields) % 6 if shape is None else shape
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
    report["filesPutBack"] = [inject(f"{name} fail-before: filesPutBack[]", shape) for shape in range(6)]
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
                                            for shape in range(6)]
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
                     "testArguments": [inject("both: testArguments[]", shape) for shape in range(6)] + [" \n\t "]}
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


def written(value):
    return (json.dumps(value, indent=1, ensure_ascii=True) + "\n").encode()


def make_cases():
    pairs, fields = k5_cases()
    for name, (mutants, fail_before, _) in pairs.items():
        (CASES / name).mkdir(parents=True, exist_ok=True)
        (CASES / name / "mutants.json").write_bytes(written(mutants))
        (CASES / name / "fail-before.json").write_bytes(written(fail_before))
    (CASES / "fields.json").write_bytes(written(fields))
    print(f"Wrote {len(pairs)} pairs and the {len(fields)} fields they hold to {CASES.relative_to(ROOT)}.")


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
        # Only a list that starts at 1 can begin inside a paragraph, as a line broken by `wrapped` is.
        if re.match(r"1[.)](\s|$)", start):
            said.append("the start of a list")
        if re.fullmatch(r"\s*([-=*_]\s*){3,}", text):
            said.append("a rule or an underline that makes a heading")
        if said:
            found.append(f"line {number}: {', '.join(said)}: {line[:120]!r}")
    return found


def checker_self_test():
    """Lines the checker must pass, and lines it must not."""
    good = ["- `a [x](https://example.com)` and `` `b` ``", "# Receipt for `abc`, against `def`", "| a test caught it | 1 of 2 |",
            "``x`\u0301``", "` `` `"]
    # The third is what a fence of one makes of "a`\u0301b" where the backtick is not counted: Markdown ends the
    # span at it, and leaves the backtick after b open.
    bad = ["- `a` [x](https://example.com)", "`unclosed", "`a`\u0301b`", "- `a` @someone", "x #1", "  - # heading",
           "<b>t</b>", "| a | b |", "  1. `a`", "`a`` b", "\\`a` [x]"]
    wrong = [line for line in good if faults(line)] + [line for line in bad if not faults(line)]
    return len(good) + len(bad) - len(wrong), len(good) + len(bad), wrong


def k5():
    pairs, fields = k5_cases()
    rows, failed, count = [], [], 0
    # The files in cases/k5 are what make-cases makes now.
    drift = [name for name, (mutants, fail_before, _) in pairs.items()
             if (CASES / name / "mutants.json").read_bytes() != written(mutants)
             or (CASES / name / "fail-before.json").read_bytes() != written(fail_before)]
    if (CASES / "fields.json").read_bytes() != written(fields):
        drift.append("fields.json")
    passed, total, wrong = checker_self_test()
    rows.append(f"    {'pass' if not wrong else 'FAIL'}  the checker itself: {passed} of {total} made-up lines judged as "
                f"they should be{'; wrong on ' + repr(wrong) if wrong else ''}")
    rows.append(f"    {'pass' if not drift else 'FAIL'}  cases/k5 is what make-cases makes"
                f"{'; not for ' + ', '.join(drift) if drift else ''}")
    shown = set()
    for name, (mutants, fail_before, head) in pairs.items():
        zips = WORK / "zips" / f"k5-{name}.zip"
        zips.write_bytes(zipped([file_member("mutants.json", (CASES / name / "mutants.json").read_bytes()),
                                 file_member("fail-before.json", (CASES / name / "fail-before.json").read_bytes())]))
        case = new_case(f"k5-{name}", [pulls_answer([pull(sha=head)]), artifacts_answer([artifact()]), zip_answer(zips),
                                       comments_answer()])
        result = fork_path(case, head=head)
        receipt = (case["folder"] / "receipt" / "receipt.md")
        bodies = posted(case)
        for what, text in (("receipt.md", receipt.read_text() if receipt.exists() else None),
                           ("the comment posted", bodies[0].decode() if len(bodies) == 1 else None)):
            count += 1
            if text is None:
                failed.append(f"{name}, {what}")
                rows.append(f"    FAIL  {name}, {what}: not made; {result}")
                continue
            if what == "the comment posted":
                # The comment's first and last lines are comment.sh's own, with its HTML; between them, the note and
                # the receipt, as K6 checks.
                text = "\n".join(text.split("\n")[1:-2])
            found = faults(text)
            shown |= set(re.findall(r"F\d{3}", text)) & set(fields)
            rows.append(f"    {'pass' if not found else 'FAIL'}  {name}, {what}: {len(text.splitlines())} lines, "
                        f"{len(found)} outside a code span" + "".join(f"\n          {one}" for one in found[:10]))
            if found:
                failed.append(f"{name}, {what}")
    if wrong or drift:
        failed.append("the checker or the cases")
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
    return failed, count, rows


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
    case = new_case("k6-the-comment", [pulls_answer([pull()]), artifacts_answer([artifact()]),
                                       zip_answer(WORK / "zips" / "real-911.zip"), comments_answer()])
    fork_path(case)
    bodies = posted(case)
    receipt = case["folder"] / "receipt" / "receipt.md"
    last = (f"<sub>Made by telltale for commit {HEAD_911[:9]}, with the tool as it is at {tool[:9]} of the default branch, "
            f"from the files run {RUN} kept. Each run changes this comment.</sub>")
    expected = (f"{MARKER}\n{NOTE_TEXT}\n\n" + (receipt.read_text() if receipt.exists() else "") + f"\n{last}\n").encode()
    body = bodies[0] if len(bodies) == 1 else b""
    lines = body.decode().split("\n")
    good = (len(bodies) == 1 and lines[:3] == [MARKER, NOTE_TEXT, ""] and lines[-2] == last and body == expected
            and NOTE.read_text() == NOTE_TEXT + "\n")
    rows.append(f"    {'pass' if good else 'FAIL'}  911's files from a fork: first lines {lines[:3] == [MARKER, NOTE_TEXT, '']}, "
                f"last line {lines[-2:-1] == [last]}, the whole body as expected {body == expected}")
    rows.append(f"          its last line: {lines[-2] if len(lines) > 1 else ''}")
    if not good:
        failed.append("the comment")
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
    return failed, 2, rows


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

    results = []
    for key, check, what in (("K2", k2, "an own branch's comment is as before"),
                             ("K3", k3, "the pull request is found only when it is the one"),
                             ("K4", k4, "the artifact is read as data, and refused when it is not what it should be"),
                             ("K5", k5, "what a fork's files record stays inside code spans"),
                             ("K6", k6, "the comment says where it is from")):
        failed, total, rows, *extra = check()
        extra_bad = extra and extra[0] not in (True, [])
        good = not failed and not extra_bad
        results.append(good)
        print(f"{key} {'pass' if good else 'FAIL'}: {what}: {total - len(failed)} of {total} cases"
              + (", and an extra case failed" if extra_bad else ""))
        for row in rows:
            print(row)
    passed, said = k8("--no-swift-test" not in sys.argv)
    results.append(passed is True)
    print(f"K8 {'pass' if passed else ('unknown' if passed is None else 'FAIL')}: the tool's own tests pass, and this runner "
          f"is kept: {said}")
    print(f"{sum(results)} of {len(results)} expectations met here.")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
