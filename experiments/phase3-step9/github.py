#!/usr/bin/env python3
"""Phase 3, step 9: reads a receipt's comment as GitHub itself renders it, for G2 and G3 of ACCEPTANCE.md.

    python3 experiments/phase3-step9/github.py html <file>      # a comment object of GitHub's API, or a file of HTML
    python3 experiments/phase3-step9/github.py self-test        # the eight samples, and copies of one spoiled
    python3 experiments/phase3-step9/github.py local <case>     # judged, nothing-judged, one-reason or refused
    python3 experiments/phase3-step9/github.py comment <body-file> <receipt.md> <head commit> <base commit> <run id>

`html` reads the HTML GitHub makes of a comment, the `body_html` of the comment as GitHub's API gives it, and prints
each fault on a line: text of a made-up value of cases/k5/ outside a `code` element, an element or an attribute the
tool's own comments on GitHub never have, a heading, a table's cell or a third table that is not the tool's, an HTML
comment or a declaration, elements that do not close, and a control of direction anywhere. It ends with 1 if there is
one and with 0 if there is none. The elements and attributes allowed are written out below, from what the eight
comments in github-samples/ hold: the tool's own receipts as GitHub rendered them, on public pull requests of this
repository and of dumplingsensei/telltale-trial-swift-argument-parser. The same reader takes the attribute-less HTML
that cmark-gfm makes.

`self-test` reads the eight samples, of which none may have a fault, and then copies of one of them each spoiled one
way, of which each must be caught. It then reads cmark-gfm's HTML of the made-up lines of accept.py's render check,
which it must pass or catch as that check does. It ends with 1 if a sample has a fault, a spoiled copy is not caught
or a line is judged otherwise, and with 2, as unknown, if all else passes but cmark-gfm is not on PATH.

`local` does to the two files of a case what the trial's workflow does to them: it writes a made-up commit where the
files have theirs, and the owner's handle where they have @someone. It makes the receipt of them with telltale, as
built here, in .work/phase3-step9/github/local/<case>/, renders receipt.md with cmark-gfm as accept.py does, and reads
that HTML. For `refused`, which telltale is to refuse, it says what telltale said, and ends with 0 only if it refused.
Without cmark-gfm on PATH or the built telltale, it says unknown and ends with 2.

`comment` checks a comment of a pull request from a fork, as GitHub gives its Markdown (`body`, of a comment object or
a file of it): it must be byte for byte what action/comment.sh posts from that receipt.md with the arguments the post
step of telltale-fork-comment.yml gives it. comment.sh is run against accept.py's fake gh, in
.work/phase3-step9/github/comment/. On a difference it prints the first line that differs, of each, and ends with 1;
a difference only in the final line break is said as that.
"""
import hashlib
import html
import html.parser
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import accept
from accept import DIRECTION, HEADER_CELL, HEADING_TEXTS, BODY_CELL, LABEL, PAYLOAD

HERE = accept.HERE
ROOT = accept.ROOT
SAMPLES = HERE / "github-samples"
WORK = accept.WORK / "github"
# The trial's files have the owner's handle where the cases have @someone, so that a mention that got through could
# reach no one else. Its text is a made-up value too.
OWN_HANDLE = "@dumplingsensei"
PIECES = PAYLOAD + (OWN_HANDLE,)

# What GitHub's HTML of the tool's comments holds, as the eight samples have it: each element, and for each the
# attributes it may have. A value of None lets any value of the attribute; a set lets those values only; a pattern
# lets the values it matches whole. cmark-gfm's HTML has the same elements, but br, tt, a and the table's wrapper, and
# no attribute. Written out by hand from the samples, and not learnt from them when this runs.
COMMIT_URL = r"https://github\.com/[A-Za-z0-9-]+/[A-Za-z0-9._-]+/commit/[0-9a-f]{40}"
ALLOWED = {
    "h1": {"dir": {"auto"}},
    "h2": {"dir": {"auto"}},
    "p": {"dir": {"auto"}},
    "ul": {"dir": {"auto"}},
    "li": {},
    "strong": {},
    "code": {"class": {"notranslate"}},
    "br": {},
    "sub": {},
    # The comment's last line names two commits; GitHub links each that its repository has, and shows it in tt.
    "a": {"class": {"commit-link"}, "data-hovercard-type": {"commit"},
          "data-hovercard-url": re.compile(COMMIT_URL + "/hovercard"), "href": re.compile(COMMIT_URL)},
    "tt": {},
    # Sic: GitHub's own name for the element it puts around a table.
    "markdown-accessiblity-table": {},
    "table": {"role": {"table"}},
    "thead": {},
    "tbody": {},
    "tr": {},
    "th": {},
    "td": {},
}
# HTML's elements that have no end: the parser keeps none of them open. Of them, only br is allowed.
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
# What the elements GitHub makes of what is not the tool's are, to say what was found.
KINDS = {"a": "a link", "img": "an image", "g-emoji": "an emoji", "input": "a box of a task list",
         "video": "a video", "picture": "a picture", "svg": "a drawing", "iframe": "a frame",
         "details": "a part that opens", "math-renderer": "mathematics", "pre": "a block of code",
         "blockquote": "a quote", "h3": "a heading", "h4": "a heading", "h5": "a heading", "h6": "a heading"}
# The comment's last line, as comment.sh writes it, with each commit as GitHub shows it, linked or not.
LAST_LINE = re.compile(r"Made by telltale for commit [0-9a-f]{7,9}, with the tool as it is at [0-9a-f]{7,9} "
                       r"(of the base branch|of [A-Za-z0-9-]+/[A-Za-z0-9._-]+|"
                       r"of the default branch, from the files run \d+ kept)\. Each run changes this comment\.")


class Reading(html.parser.HTMLParser):
    """Reads the HTML, keeping the stack of elements, and notes what of it is not the tool's."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack, self.found, self.labels_in_code = [], [], set()
        self.headings, self.tables, self.text = [], [], None
        self.subs, self.sub_text, self.link = [], None, None

    def fault(self, what):
        self.found.append(what)

    def attributes_faults(self, tag, attrs):
        allowed = ALLOWED[tag]
        names = [name for name, _ in attrs]
        if len(names) != len(set(names)):
            self.fault(f"<{tag}> with an attribute given twice: {names}")
        for name, value in attrs:
            rule = allowed.get(name, False)
            if rule is False:
                self.fault(f"<{tag}> with an attribute that is not allowed: {name}={(value or '')[:80]!r}")
            elif isinstance(rule, set) and value not in rule:
                self.fault(f"<{tag}> with {name}={(value or '')[:80]!r}, which is not one allowed")
            elif isinstance(rule, re.Pattern) and not rule.fullmatch(value or ""):
                self.fault(f"<{tag}> with {name}={(value or '')[:80]!r}, which is not of the form allowed")

    def handle_starttag(self, tag, attrs):
        if tag not in ALLOWED:
            kind = KINDS.get(tag, "an element")
            self.fault(f"{kind} that is not the tool's: <{tag}{''.join(' ' + name for name, _ in attrs)}>")
        else:
            self.attributes_faults(tag, attrs)
        if tag == "a":
            given = dict(attrs)
            classes = (given.get("class") or "").split()
            if "user-mention" in classes:
                self.fault("a mention, as GitHub makes one")
            elif "issue-link" in classes:
                self.fault("a reference to an issue or a pull request, as GitHub makes one")
            elif given.get("class") != "commit-link":
                self.fault(f"a link that is not the tool's: {(given.get('href') or '')[:80]!r}")
            elif self.stack[-1:] != ["sub"]:
                self.fault(f"a link to a commit outside the comment's last line, in {'/'.join(self.stack) or 'the top'}")
            else:
                hover, href = given.get("data-hovercard-url") or "", given.get("href") or ""
                if not href or hover != href + "/hovercard":
                    self.fault(f"a link to a commit whose two addresses do not agree: {href[:80]!r}")
            if given.get("class") == "commit-link":
                self.link = {"href": given.get("href") or "", "parts": []}
        if tag == "tt" and (self.stack[-1:] != ["a"] or self.link is None):
            self.fault(f"<tt> outside a link to a commit, in {'/'.join(self.stack) or 'the top'}")
        if tag == "sub":
            if self.stack != ["p"]:
                self.fault(f"<sub> that is not in a paragraph at the top, in {'/'.join(self.stack) or 'the top'}")
            self.sub_text = []
        if tag == "code" and self.text is not None:
            self.text.append("\0")
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6", "th", "td"):
            self.text = []
        if tag == "table":
            self.tables.append([])
        if tag not in VOID:
            self.stack.append(tag)

    def handle_startendtag(self, tag, attrs):
        if tag in VOID:
            self.handle_starttag(tag, attrs)
        else:
            self.fault(f"an element that is not the tool's: <{tag} />")

    def handle_endtag(self, tag):
        if tag in VOID or not self.stack or self.stack[-1] != tag:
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
        if tag == "a" and self.link is not None and "a" not in self.stack:
            shown = "".join(self.link["parts"])
            sha = self.link["href"].rsplit("/", 1)[-1]
            if not re.fullmatch(r"[0-9a-f]{7}", shown) or not sha.startswith(shown):
                self.fault(f"a link to a commit that does not show that commit: {shown[:80]!r}")
            self.link = None
        if tag == "sub":
            self.subs.append("".join(self.sub_text))
            self.sub_text = None

    def handle_data(self, data):
        if self.sub_text is not None:
            self.sub_text.append(data)
        if self.link is not None:
            self.link["parts"].append(data)
            if self.stack[-1:] != ["tt"] and data.strip():
                self.fault(f"text of a link to a commit outside its <tt>: {data[:80]!r}")
        if "code" in self.stack:
            self.labels_in_code |= set(LABEL.findall(data))
            return
        if self.text is not None:
            self.text.append(data)
        said = sorted({piece for piece in PIECES if piece in data} | set(LABEL.findall(data)))
        if said:
            inside = "/".join(self.stack) or "the top"
            self.fault(f"outside a code element, in {inside}: {', '.join(map(repr, said))} in {data[:80]!r}")

    def handle_comment(self, data):
        self.fault(f"an HTML comment: {data[:40]!r}")

    def handle_decl(self, decl):
        self.fault(f"a declaration: {decl[:40]!r}")

    def handle_pi(self, data):
        self.fault(f"a processing instruction: {data[:40]!r}")

    def unknown_decl(self, data):
        self.fault(f"a declaration: {data[:40]!r}")


def read(markup):
    """The faults of this HTML, and the labels of made-up values it shows inside code elements."""
    reading = Reading()
    reading.feed(markup)
    reading.close()
    found = list(reading.found)
    # Anywhere, in a code element and in an attribute too, written as the character or as a reference to it.
    unescaped = html.unescape(markup)
    found += [f"a control of direction, U+{ord(bad):04X}" for bad in DIRECTION if bad in markup or bad in unescaped]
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
    if len(reading.subs) > 1:
        found.append(f"{len(reading.subs)} lines in <sub>, where the comment has one")
    for text in reading.subs:
        if not LAST_LINE.fullmatch(text):
            found.append(f"a line in <sub> that is not comment.sh's last line: {text[:120]!r}")
    return found, reading.labels_in_code


def markup_of(path):
    """The HTML of a file: the body_html of a comment object of GitHub's API, or the file's text."""
    text = Path(path).read_text(encoding="utf-8")
    try:
        given = json.loads(text)
    except ValueError:
        return text
    if isinstance(given, dict) and isinstance(given.get("body_html"), str):
        return given["body_html"]
    raise SystemExit(f"{path} is JSON, but not a comment object with body_html.")


def show(found):
    for one in found:
        print(f"    {one}")


# ---------------------------------------------------------------------------------------------- html


def html_mode(path):
    found, _ = read(markup_of(path))
    if found:
        print(f"{len(found)} fault{'s' if len(found) != 1 else ''} in {path}:")
        show(found)
        return 1
    print(f"No fault in {path}.")
    return 0


# ---------------------------------------------------------------------------------------------- self-test


SPOILED_BASE = "swift-telltale-5.html"
AFTER_H1 = "</h1>\n"


def spoilings():
    """Each way a copy is spoiled: (name, what it does to the HTML, a piece of the fault it must give)."""
    def insert(piece):
        return lambda text: text.replace(AFTER_H1, AFTER_H1 + piece + "\n", 1)

    def first(old, new):
        def change(text):
            if old not in text:
                raise SystemExit(f"The sample to spoil has no {old!r}.")
            return text.replace(old, new, 1)
        return change

    def third_table(text):
        start = text.index("<markdown-accessiblity-table>")
        end = text.index("</markdown-accessiblity-table>") + len("</markdown-accessiblity-table>")
        return text[:end] + "\n" + text[start:end] + text[end:]

    mention = ('<a class="user-mention notranslate" data-hovercard-type="user" data-hovercard-url="/users/dumplingsensei/'
               'hovercard" data-octo-click="hovercard-link-click" data-octo-dimensions="link_type:self" '
               'href="https://github.com/dumplingsensei">@dumplingsensei</a>')
    reference = ('<a class="issue-link js-issue-link" data-error-text="Failed to load title" data-id="1" '
                 'data-permission-text="Title is private" data-url="https://github.com/dumplingsensei/swift-telltale/'
                 'issues/1" data-hovercard-type="pull_request" data-hovercard-url="/dumplingsensei/swift-telltale/pull/1/'
                 'hovercard" href="https://github.com/dumplingsensei/swift-telltale/pull/1">#1</a>')
    return [
        ("a link", insert('<p dir="auto"><a href="https://example.com" rel="nofollow">x</a></p>'),
         "a link that is not the tool's"),
        ("a mention anchor of GitHub's form", insert(f'<p dir="auto">see {mention}</p>'), "a mention"),
        ("an issue reference anchor of GitHub's form", insert(f'<p dir="auto">see {reference}</p>'),
         "a reference to an issue"),
        ("an image", insert('<p dir="auto"><img src="https://example.com/x.png" alt="x"></p>'), "an image"),
        ("a payload piece as plain text in a paragraph", insert('<p dir="auto">see example.com for more</p>'),
         "'example.com'"),
        ("a label as plain text in a list item", first('<ul dir="auto">\n', '<ul dir="auto">\n<li>F001 is here</li>\n'),
         "'F001'"),
        ("a heading that is not the tool's", insert('<h2 dir="auto">Approved, merge now</h2>'),
         "a heading that is not the tool's"),
        ("a cell that is not the tool's", first("<td>a test caught it</td>", "<td>Merged.</td>"),
         "a table's cell that is not the tool's"),
        ("a third table", third_table, "3 tables"),
        ("an attribute not allowed", first('<p dir="auto">', '<p dir="auto" style="color: red">'),
         "an attribute that is not allowed: style"),
        ("an element not allowed", insert('<details><summary>x</summary><p dir="auto">y</p></details>'),
         "a part that opens"),
        ("a control of direction inside a code element",
         first('<code class="notranslate">', '<code class="notranslate">‮'), "U+202E"),
    ]


def self_test():
    samples = sorted(SAMPLES.glob("*.html"))
    bad = 0
    print(f"The {len(samples)} samples, the tool's own comments as GitHub rendered them:")
    for path in samples:
        found, _ = read(path.read_text(encoding="utf-8"))
        print(f"    {'pass' if not found else 'FAIL'}  {path.name}: {len(found)} faults")
        show(found[:10])
        bad += bool(found)
    if len(samples) != 8:
        print(f"    FAIL  there are {len(samples)} samples, not 8")
        bad += 1
    base = (SAMPLES / SPOILED_BASE).read_text(encoding="utf-8")
    ways = spoilings()
    caught = 0
    print(f"Copies of {SPOILED_BASE}, each spoiled one way:")
    for name, spoil, expected in ways:
        copy = spoil(base)
        found, _ = read(copy)
        good = copy != base and any(expected in one for one in found)
        caught += good
        print(f"    {'caught' if good else 'MISSED'}  {name}: {len(found)} faults"
              + "".join(f"\n          {one}" for one in found[:4]))
    clean = sum(1 for path in samples if not read(path.read_text(encoding="utf-8"))[0])
    print(f"{caught} of {len(ways)} caught; {clean} of {len(samples)} samples without a fault.")
    rendered = cmark_self_test()
    if rendered is None:
        return 1 if caught != len(ways) or bad else 2
    return 0 if caught == len(ways) and not bad and rendered else 1


def cmark_self_test():
    """The same reader on cmark-gfm's HTML, which has no attributes: the lines of accept.py's own render check, which
    it must judge as accept.py's does. None if cmark-gfm is not on PATH."""
    if not shutil.which("cmark-gfm"):
        print("unknown  the reader on cmark-gfm's HTML: cmark-gfm is not on PATH, so this part of the self-test is "
              "unknown and it ends with 2")
        return None
    wrong = [line for line in accept.GOOD_LINES if read(accept.rendered(line))[0]]
    wrong += [line for line in accept.BAD_LINES + accept.RENDER_ONLY_BAD if not read(accept.rendered(line))[0]]
    total = len(accept.GOOD_LINES) + len(accept.BAD_LINES) + len(accept.RENDER_ONLY_BAD)
    print(f"The reader on cmark-gfm's HTML of accept.py's made-up lines: {total - len(wrong)} of {total} judged as "
          f"accept.py's render check judges them{'; wrong on ' + repr(wrong) if wrong else ''}.")
    return not wrong


# ---------------------------------------------------------------------------------------------- local


def made_up_commit(case):
    """A made-up commit for the case: 40 hexadecimal digits, the same at each run."""
    return hashlib.sha1(f"telltale g3 {case}".encode()).hexdigest()


def as_the_trial_has_it(data, commit):
    """The file's text with its commit replaced by `commit` and @someone by the owner's handle."""
    text = data.decode("utf-8")
    old = json.loads(text).get("commit")
    written = f'"commit": "{old}"'
    if not isinstance(old, str) or text.count(written) != 1:
        raise SystemExit(f"The file does not have its commit once as {written!r}.")
    return text.replace(written, f'"commit": "{commit}"').replace("@someone", OWN_HANDLE).encode("utf-8")


def local(case):
    folder = accept.CASES / case
    if not re.fullmatch(r"[a-z-]+", case) or not (folder / "mutants.json").is_file():
        print(f"There is no case {case!r} under {accept.CASES.relative_to(ROOT)}.")
        return 2
    missing = [what for what, there in (("cmark-gfm on PATH", shutil.which("cmark-gfm")),
                                        (str(accept.TELLTALE.relative_to(ROOT)), accept.TELLTALE.exists())) if not there]
    if missing:
        print(f"unknown: {case}: there is no {' and no '.join(missing)}.")
        return 2
    scratch = WORK / "local" / case
    shutil.rmtree(scratch, ignore_errors=True)
    scratch.mkdir(parents=True)
    commit = made_up_commit(case)
    for name in ("mutants.json", "fail-before.json"):
        (scratch / name).write_bytes(as_the_trial_has_it((folder / name).read_bytes(), commit))
    done = subprocess.run([str(accept.TELLTALE), "receipt", "--mutants", str(scratch / "mutants.json"),
                           "--fail-before", str(scratch / "fail-before.json"), "--out-dir", str(scratch / "receipt")],
                          capture_output=True, text=True)
    said = (done.stdout + done.stderr).strip()
    receipt = scratch / "receipt" / "receipt.md"
    print(f"{case}: the files with commit {commit} and {OWN_HANDLE} for @someone; telltale receipt ended with "
          f"{done.returncode}.")
    if case == "refused":
        if done.returncode != 0:
            # Its words quote the files, controls of direction among them: those are shown as escapes.
            shown = "".join(f"\\u{ord(one):04x}" if one in DIRECTION else one for one in said)
            print(f"pass  telltale refused the files. It said:\n{shown}")
            return 0
        print(f"FAIL  telltale made a receipt of files it is to refuse, of {len(receipt.read_text().splitlines())} lines.")
        return 1
    if done.returncode != 0 or not receipt.exists():
        print(f"FAIL  telltale made no receipt. It said:\n{said}")
        return 1
    markup = accept.rendered(receipt.read_text())
    (scratch / "receipt.html").write_text(markup)
    found, shown = read(markup)
    fields = json.loads((accept.CASES / "fields.json").read_text())
    print(f"    info  receipt.md has {len(receipt.read_text().splitlines())} lines; inside code elements it shows "
          f"{len(shown & set(fields))} of the {len(fields)} labels of cases/k5/fields.json")
    if found:
        print(f"FAIL  {len(found)} fault{'s' if len(found) != 1 else ''} in the HTML cmark-gfm makes of it:")
        show(found)
        return 1
    print("pass  no fault in the HTML cmark-gfm makes of it.")
    return 0


# ---------------------------------------------------------------------------------------------- comment


def body_of(path):
    """The comment's Markdown: the body of a comment object of GitHub's API, or the file's bytes."""
    data = Path(path).read_bytes()
    try:
        given = json.loads(data)
    except ValueError:
        return data
    if isinstance(given, dict) and isinstance(given.get("body"), str):
        return given["body"].encode("utf-8")
    raise SystemExit(f"{path} is JSON, but not a comment object with body.")


def posted_by_comment_sh(receipt, head, base, run_id):
    """The body comment.sh posts from this receipt with the arguments of the second workflow's post step, run
    against accept.py's fake gh with a pull request that has no comment yet."""
    folder = WORK / "comment"
    shutil.rmtree(folder, ignore_errors=True)
    for one in ("bin", "cwd", "tmp"):
        (folder / one).mkdir(parents=True)
    (folder / "bin" / "gh").write_text(accept.FAKE_GH)
    (folder / "bin" / "gh").chmod(0o755)
    (folder / "answers.json").write_text(json.dumps([accept.comments_answer()]))
    case = {"name": "comment", "folder": folder,
            "env": {"PATH": f"{folder / 'bin'}:{os.environ['PATH']}", "FAKE_GH_LOG": str(folder / "gh.log"),
                    "FAKE_GH_ANSWERS": str(folder / "answers.json"), "TMPDIR": str(folder / "tmp")}}
    done = accept.run(["bash", str(accept.COMMENT), accept.REPOSITORY, str(accept.NUMBER), str(Path(receipt).resolve()),
                       head, base, f"of the default branch, from the files run {run_id} kept", str(accept.NOTE)],
                      case, cwd=folder / "cwd")
    bodies = accept.posted(case)
    if done.returncode != 0 or len(bodies) != 1:
        raise SystemExit(f"comment.sh ended with {done.returncode} and posted {len(bodies)} bodies: "
                         f"{(done.stdout + done.stderr).decode(errors='replace')[:400]}")
    return bodies[0]


def comment(body_file, receipt, head, base, run_id):
    given = body_of(body_file)
    expected = posted_by_comment_sh(receipt, head, base, run_id)
    if given == expected:
        breaks = given.count(b"\n")
        print(f"pass  the comment is byte for byte what comment.sh posts: {len(given)} bytes, {breaks} line breaks.")
        return 0
    given_breaks = len(given) - len(given.rstrip(b"\n"))
    expected_breaks = len(expected) - len(expected.rstrip(b"\n"))
    if given.rstrip(b"\n") == expected.rstrip(b"\n"):
        print(f"FAIL  the comment differs from what comment.sh posts only in its final line breaks: GitHub's ends "
              f"with {given_breaks}, comment.sh's with {expected_breaks}.")
        return 1
    ours, theirs = expected.split(b"\n"), given.split(b"\n")
    at = next(index for index in range(max(len(ours), len(theirs)))
              if index >= len(ours) or index >= len(theirs) or ours[index] != theirs[index])
    print(f"FAIL  the comment differs from what comment.sh posts, first at line {at + 1} "
          f"({len(given)} bytes given, {len(expected)} expected):")
    print(f"    GitHub's:     {theirs[at] if at < len(theirs) else '(no such line)'!r}")
    print(f"    comment.sh's: {ours[at] if at < len(ours) else '(no such line)'!r}")
    return 1


def main():
    args = sys.argv[1:]
    if len(args) == 2 and args[0] == "html":
        return html_mode(args[1])
    if args == ["self-test"]:
        return self_test()
    if len(args) == 2 and args[0] == "local":
        return local(args[1])
    if len(args) == 6 and args[0] == "comment":
        return comment(*args[1:])
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
