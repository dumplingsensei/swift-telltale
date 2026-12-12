#!/usr/bin/env python3
"""Phase 3, step 9: reads a receipt's comment as GitHub itself renders it, for G2 and G3 of ACCEPTANCE.md.

    python3 experiments/phase3-step9/github.py html <file>      # a comment object of GitHub's API, or a file of HTML
    python3 experiments/phase3-step9/github.py self-test        # the eight samples, spoiled copies and made-up inputs
    python3 experiments/phase3-step9/github.py local <case>     # judged, nothing-judged, one-reason or refused
    python3 experiments/phase3-step9/github.py comment <body-file> <receipt.md> <head commit> <base commit> <run id>

`html` reads the HTML GitHub makes of a comment, the `body_html` of the comment as GitHub's API gives it, and prints
each fault on a line, with its kind first. It ends with 1 if there is one and with 0 if there is none. The HTML is
read into a tree, and the tree is held to the shape of the tool's own comments, from what the eight comments in
github-samples/ hold: the tool's own receipts as GitHub rendered them, on public pull requests of this repository and
of dumplingsensei/telltale-trial-swift-argument-parser. The same reader takes the attribute-less HTML that cmark-gfm
makes. The rules are written out below by hand, from the samples and from Sources/TelltaleCore/Receipt.swift,
action/comment.sh and action/fork-note.md, and not learnt from the samples when this runs. The kinds of fault:

    element      an element the tool's comments never have, such as an image, a quote or a part that opens
    attribute    an attribute, or a value of one, that the tool's comments never have
    nesting      an element, or text, where the tool's comments never put one: a heading in a list, text in a table
                 outside a cell, a link outside the last line
    link         a link that is not the tool's
    mention      a mention, as GitHub makes one
    reference    a reference to an issue or a pull request, as GitHub makes one
    commit-link  a link to a commit anywhere but the last line, or one whose addresses and text do not agree
    made-up      text of a made-up value of cases/k5/ outside a `code` element: a label (F001, R001) or a piece the
                 made-up values hold (the links, the mentions @someone and @dumplingsensei, #1, headings, tags,
                 table rows, the runner commands, $x$). Text outside `code` is read with inline elements flattened,
                 each block by itself; then the whole document's in order; then that with every `code` element left
                 out, characters that show nothing (soft hyphens, joiners, combining marks) taken away, compatible
                 forms made plain (a full-width @ is @), runs of spaces made one, and case ignored. Character
                 references (&#64;) are read as the characters they stand for.
    heading      a heading that is not one of the tool's three, one inside another, one that holds an element other
                 than the `code` elements of the first, one given twice, one missing, or the three out of order
    order        something before the first heading other than the note of a comment from a fork
    strong       bold text that is not one of the tool's leads ("Tests fail without the change." and the others)
    table        a table that is not of the shape of one of the tool's two, a number of tables other than none or
                 two, or the two out of order
    cell         a table's cell whose text is none the tool writes: the header cells and row names of its two
                 tables, and counts "N of M"
    last-line    a <sub> line that is not comment.sh's last line, is not alone in the document's last paragraph, or
                 has a link anywhere but at the two commits. Each of the two commits may be a link GitHub made or
                 plain text, the run's id is digits, and there is at most one such line
    malformed    an end of an element that does not close the element open, elements left open, a file that is not
                 UTF-8, or anything else that stopped the reader: no input makes it raise
    comment      an HTML comment, a declaration or a processing instruction
    direction    a control of direction anywhere, in a code element and in an attribute too, as the character or as a
                 reference to it

What it still cannot see: it knows the made-up values by their labels and their pieces. Text of a fork's that is
neither, in a paragraph or a list item where the tool writes prose of its own, is found only by the checks of shape
above, which hold elements, attributes, headings, bold text, tables and the last line to the tool's, but not the
words of a paragraph.

`self-test` reads the eight samples, of which none may have a fault. Then each way of spoiling a comment is applied to
every sample it can be applied to, and each copy must be caught by the kind of fault the spoiling names; a spoiling
that leaves a copy as it was, or that can be applied to none of the samples, is an error of the self-test. Then it
reads inputs written out here as HTML, the reviewer's among them, each of which must be caught by its own kind. Then
it reads cmark-gfm's HTML of the made-up lines of accept.py's render check, which it must pass or catch as that check
does; a line is a piece of a receipt and not a whole one, so the rules that only a whole comment meets (each heading
there, and the note or nothing before the first) are not asked of it. It ends with 1 if anything of that is not so,
and with 2, as unknown, if all else passes but cmark-gfm is not on PATH.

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
import collections
import hashlib
import html
import html.parser
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

import accept
from accept import COMMANDS, DIRECTION, HEADING_TEXTS, PAYLOAD, REFUSED_LABEL

HERE = accept.HERE
ROOT = accept.ROOT
SAMPLES = HERE / "github-samples"
WORK = accept.WORK / "github"
# The trial's files have the owner's handle where the cases have @someone, so that a mention that got through could
# reach no one else. Its text is a made-up value too.
OWN_HANDLE = "@dumplingsensei"
# What the made-up values of cases/k5/ hold, of which none may be outside a code element: the pieces of accept.py's
# render check, the owner's handle, the start of a link and of a second-level heading, and the start of each runner
# command of accept.COMMANDS.
RUNNER = ("::error", "::set-output", "::add-mask", "::stop-commands", "##[")
assert all(any(line.startswith(command) for line in COMMANDS.split("\n")) for command in RUNNER)
assert all(any(line.startswith(command) for command in RUNNER) for line in COMMANDS.split("\n") if line)
PIECES = PAYLOAD + (OWN_HANDLE, "https://", "](", "## ") + RUNNER
# Each value's label: F and three digits, and the one of the files telltale refuses.
LABEL = re.compile(r"F\d{3}|" + re.escape(REFUSED_LABEL), re.IGNORECASE)
CODE_LABEL = accept.LABEL

# What GitHub's HTML of the tool's comments holds, as the eight samples have it: each element, and for each the
# attributes it may have. A value of None lets any value of the attribute; a set lets those values only; a pattern
# lets the values it matches whole. cmark-gfm's HTML has the same elements, but br, tt, a and the table's wrapper, and
# no attribute.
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
DOCUMENT = "#document"
# Where each element may be: for each element, and for the document itself, the elements it may hold.
CHILDREN = {
    DOCUMENT: {"h1", "h2", "p", "ul", "markdown-accessiblity-table", "table"},
    "h1": {"code"},
    "h2": set(),
    "p": {"strong", "code", "br", "sub"},
    "ul": {"li"},
    "li": {"code", "br", "ul"},
    "strong": set(),
    "code": set(),
    "br": set(),
    "sub": {"a"},
    "a": {"tt"},
    "tt": set(),
    "markdown-accessiblity-table": {"table"},
    "table": {"thead", "tbody"},
    "thead": {"tr"},
    "tbody": {"tr"},
    "tr": {"th", "td"},
    "th": set(),
    "td": set(),
}
# The elements that may hold text other than spaces and line breaks.
TEXT_HOLDERS = {"h1", "h2", "p", "li", "strong", "code", "sub", "tt", "th", "td"}
# Elements read as blocks: the text of each is read by itself, with the inline elements in it flattened. Any element
# not named here, the tool's or not, is read as inline.
BLOCKS = {DOCUMENT, "h1", "h2", "h3", "h4", "h5", "h6", "p", "ul", "ol", "li", "table", "thead", "tbody", "tr", "th",
          "td", "markdown-accessiblity-table", "div", "blockquote", "pre", "details", "summary", "dl", "dt", "dd",
          "hr", "section", "article", "figure", "figcaption", "math-renderer"}
HEADINGS = ("h1", "h2", "h3", "h4", "h5", "h6")
# HTML's elements that have no end: the parser keeps none of them open. Of them, only br is allowed.
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
# What the elements GitHub makes of what is not the tool's are, to say what was found.
ELEMENT_NAMES = {"a": "a link", "img": "an image", "g-emoji": "an emoji", "input": "a box of a task list",
                 "video": "a video", "picture": "a picture", "svg": "a drawing", "iframe": "a frame",
                 "details": "a part that opens", "math-renderer": "mathematics", "pre": "a block of code",
                 "blockquote": "a quote", "h3": "a heading", "h4": "a heading", "h5": "a heading", "h6": "a heading"}
# The tool's three headings, in the order it writes them.
HEADING_ORDER = (("h1", "Receipt for \0, against \0"), ("h2", "Without the change"),
                 ("h2", "With a small change on each changed line"))
assert set(HEADING_ORDER) == HEADING_TEXTS
# The bold leads Receipt.swift writes, and the note's.
STRONG = re.compile(r"From a fork\.|Tests fail without the change\.|No test fails without the change\.|"
                    r"Not shown this way\.|Not determinable\.|Nothing was judged\.|"
                    r"No test noticed some change on \d+ of \d+ lines:|"
                    r"Not determinable on \d+ of \d+ lines(:|, each change for the reason above:|"
                    r", each change for one reason:)")
# What may be before the first heading: the note of a comment from a fork, as its paragraph's text.
NOTE_TEXT = " ".join(accept.NOTE.read_text(encoding="utf-8").replace("**", "").split())
# The tool's two tables, as Receipt.swift writes them: the header's two cells, with the number every count's
# denominator is, and the rows' names in order.
TABLES = (
    {"name": "the table of lines", "header": re.compile(r"Of those (\d+) of \d+ lines"), "second": "Lines",
     "rows": ("a test caught every change listed for the line", "no test noticed some change on the line",
              "neither, and some change is not determinable")},
    {"name": "the table of changes", "header": re.compile(r"Of the changes listed, (\d+) in all"), "second": "Changes",
     "rows": ("a test caught it", "no test noticed it", "not determinable")},
)
COUNT = re.compile(r"(\d+) of (\d+)")
TOOL_CELLS = {table["second"] for table in TABLES} | {row for table in TABLES for row in table["rows"]}
# The comment's last line, as comment.sh writes it: each commit as GitHub shows it, a link (marked here \1 and \2 around
# the text it shows) or plain, and the run's id as digits.
COMMIT_SHOWN = r"(\x01[0-9a-f]{7}\x02|[0-9a-f]{7,9})"
LAST_LINE = re.compile(rf"Made by telltale for commit {COMMIT_SHOWN}, with the tool as it is at {COMMIT_SHOWN} "
                       r"(of the base branch|of [A-Za-z0-9-]+/[A-Za-z0-9._-]+|"
                       r"of the default branch, from the files run \d+ kept)\. Each run changes this comment\.")


class Node:
    """An element of the tree, and the elements and text it holds, in order."""

    def __init__(self, tag, attrs, parent):
        self.tag, self.attrs, self.parent, self.children = tag, attrs, parent, []

    def elements(self):
        return [child for child in self.children if isinstance(child, Node)]

    def where(self):
        path, node, depth = [], self, 0
        while node is not None and node.tag != DOCUMENT:
            if len(path) < 8:
                path.append(node.tag)
            depth += 1
            node = node.parent
        return ("…/" if depth > len(path) else "") + "/".join(reversed(path)) or "the top"

    def ancestors(self):
        node = self.parent
        while node is not None:
            yield node
            node = node.parent


def events(root):
    """The tree in document order, without recursion: ("open", node), ("text", text) and ("close", node)."""
    iterators, path = [iter(root.children)], [root]
    while iterators:
        child = next(iterators[-1], None)
        if child is None:
            iterators.pop()
            node = path.pop()
            if iterators:
                yield "close", node
        elif isinstance(child, str):
            yield "text", child
        else:
            yield "open", child
            iterators.append(iter(child.children))
            path.append(child)


def nodes(root):
    return [item for kind, item in events(root) if kind == "open"]


def flat(node, code="\0", blocks=True, masked=None):
    """The text in a node outside code elements, each code element as `code`. With blocks False, a block inside it is a
    line break and its text is left out, being read by itself. A node in `masked` gives the text it maps to."""
    out, skip = [], 0
    for kind, item in events(node):
        if kind == "open":
            if skip:
                skip += 1
            elif masked and item in masked:
                out.append(masked[item])
                skip = 1
            elif item.tag == "code":
                out.append(code)
                skip = 1
            elif not blocks and item.tag in BLOCKS:
                out.append("\n")
                skip = 1
        elif kind == "close":
            skip = max(skip - 1, 0)
        elif not skip:
            out.append(item)
    return "".join(out)


def all_text(node):
    return "".join(item for kind, item in events(node) if kind == "text")


class Tree(html.parser.HTMLParser):
    """Reads the HTML into a tree of Nodes, noting what is malformed on the way."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node(DOCUMENT, [], None)
        self.open = [self.root]
        self.found = []

    def fault(self, kind, what):
        self.found.append((kind, what))

    def handle_starttag(self, tag, attrs):
        node = Node(tag, attrs, self.open[-1])
        self.open[-1].children.append(node)
        if tag not in VOID:
            self.open.append(node)

    def handle_startendtag(self, tag, attrs):
        if tag not in VOID:
            self.fault("element", f"an element that is not the tool's, closed as it opens: <{tag} />")
        self.open[-1].children.append(Node(tag, attrs, self.open[-1]))

    def handle_endtag(self, tag):
        if tag in VOID or self.open[-1].tag != tag:
            self.fault("malformed", f"an end of <{tag}> that does not close the element open, "
                                    f"in {self.open[-1].where()}")
            return
        self.open.pop()

    def handle_data(self, data):
        # A NUL is shown as U+FFFD, as a browser shows it; so the only NUL in text read below is a code element's mark.
        self.open[-1].children.append(data.replace("\0", "\ufffd"))

    def handle_comment(self, data):
        self.fault("comment", f"an HTML comment: {data[:40]!r}")

    def handle_decl(self, decl):
        self.fault("comment", f"a declaration: {decl[:40]!r}")

    def handle_pi(self, data):
        self.fault("comment", f"a processing instruction: {data[:40]!r}")

    def unknown_decl(self, data):
        self.fault("comment", f"a declaration: {data[:40]!r}")


def squeezed(text):
    """Text as it reads: compatible forms made plain, what shows nothing taken away, runs of spaces made one, case
    ignored."""
    plain = unicodedata.normalize("NFKC", text)
    plain = "".join(one for one in plain if unicodedata.category(one) not in ("Cf", "Mn", "Me", "Cc") or one.isspace())
    return " ".join(plain.split()).casefold()


def pieces_in(text):
    folded = text.casefold()
    return sorted({piece for piece in PIECES if piece.casefold() in folded} | set(LABEL.findall(text)))


def heading_shown(heading):
    """A heading as (tag, text), with each code element's mark shown as <code>."""
    return f"<{heading[0]}> {heading[1][:80].replace(chr(0), '<code>')!r}"


class Reader:
    """The checks of a tree, each fault with its kind."""

    def __init__(self, root, fragment):
        self.root, self.fragment, self.found = root, fragment, []
        self.all = nodes(root)

    def fault(self, kind, what):
        self.found.append((kind, what))

    def run(self):
        self.elements_and_attributes()
        self.links()
        self.nesting()
        self.headings()
        self.before_the_first_heading()
        self.strong()
        self.tables()
        masked = self.last_line()
        self.made_up(masked)

    def elements_and_attributes(self):
        for node in self.all:
            if node.tag not in ALLOWED:
                name = ELEMENT_NAMES.get(node.tag, "an element")
                self.fault("element", f"{name} that is not the tool's: <{node.tag}"
                                      f"{''.join(' ' + name for name, _ in node.attrs)}>, in {node.parent.where()}")
                continue
            allowed = ALLOWED[node.tag]
            names = [name for name, _ in node.attrs]
            if len(names) != len(set(names)):
                self.fault("attribute", f"<{node.tag}> with an attribute given twice: {names}")
            for name, value in node.attrs:
                rule = allowed.get(name, False)
                if rule is False:
                    self.fault("attribute", f"<{node.tag}> with an attribute that is not allowed: "
                                            f"{name}={(value or '')[:80]!r}")
                elif isinstance(rule, set) and value not in rule:
                    self.fault("attribute", f"<{node.tag}> with {name}={(value or '')[:80]!r}, which is not one allowed")
                elif isinstance(rule, re.Pattern) and not rule.fullmatch(value or ""):
                    self.fault("attribute", f"<{node.tag}> with {name}={(value or '')[:80]!r}, which is not of the "
                                            f"form allowed")

    def links(self):
        places = sorted({re.sub(r"/commit/.*", "", dict(node.attrs).get("href") or "") for node in self.all
                         if node.tag == "a" and dict(node.attrs).get("class") == "commit-link"})
        if len(places) > 1:
            self.fault("commit-link", f"links to commits of {len(places)} repositories, where GitHub links only "
                                      f"commits of the comment's own: {[place[:80] for place in places]}")
        for node in self.all:
            if node.tag != "a":
                continue
            given = dict(node.attrs)
            classes = (given.get("class") or "").split()
            if "user-mention" in classes:
                self.fault("mention", f"a mention, as GitHub makes one: {all_text(node)[:80]!r}")
            elif "issue-link" in classes:
                self.fault("reference", f"a reference to an issue or a pull request, as GitHub makes one: "
                                        f"{all_text(node)[:80]!r}")
            elif given.get("class") != "commit-link":
                self.fault("link", f"a link that is not the tool's: {(given.get('href') or '')[:80]!r}, "
                                   f"in {node.parent.where()}")
            if given.get("class") != "commit-link":
                continue
            if node.parent.tag != "sub":
                self.fault("commit-link", f"a link to a commit outside the comment's last line, "
                                          f"in {node.parent.where()}")
            hover, href = given.get("data-hovercard-url") or "", given.get("href") or ""
            if not href or hover != href + "/hovercard":
                self.fault("commit-link", f"a link to a commit whose two addresses do not agree: {href[:80]!r}")
            inner = node.elements()
            loose = any(isinstance(child, str) and child.strip() for child in node.children)
            shown = all_text(inner[0]) if [child.tag for child in inner] == ["tt"] and not nodes(inner[0]) else None
            sha = href.rsplit("/", 1)[-1]
            if loose or shown is None or not re.fullmatch(r"[0-9a-f]{7}", shown) or not sha.startswith(shown):
                self.fault("commit-link", f"a link to a commit that does not show that commit, in one <tt>: "
                                          f"{all_text(node)[:80]!r}")

    def nesting(self):
        for node in [self.root] + self.all:
            if node.tag not in CHILDREN:
                continue
            for child in node.children:
                if isinstance(child, str):
                    if child.strip() and node.tag not in TEXT_HOLDERS:
                        self.fault("nesting", f"text where the tool puts none, in {node.where()}: "
                                              f"{child.strip()[:80]!r}")
                elif child.tag not in CHILDREN[node.tag]:
                    self.fault("nesting", f"<{child.tag}> where the tool puts none, in {node.where()}")

    def headings(self):
        seen = []
        for node in self.all:
            if node.tag not in HEADINGS:
                continue
            if any(above.tag in HEADINGS for above in node.ancestors()):
                self.fault("heading", f"a heading inside a heading, in {node.parent.where()}")
            inside = {child.tag for child in nodes(node)} - ({"code"} if node.tag == "h1" else set())
            if inside:
                self.fault("heading", f"a <{node.tag}> that holds {', '.join(f'<{tag}>' for tag in sorted(inside))}")
            heading = (node.tag, flat(node))
            if heading not in HEADING_TEXTS:
                self.fault("heading", f"a heading that is not the tool's: {heading_shown(heading)}")
            else:
                seen.append(heading)
        counted = collections.Counter(seen)
        for heading in HEADING_ORDER:
            if counted[heading] > 1:
                self.fault("heading", f"the heading {heading_shown(heading)} {counted[heading]} times, where the tool "
                                      f"writes it once")
            elif counted[heading] == 0 and not self.fragment:
                self.fault("heading", f"no heading {heading_shown(heading)}, which the tool always writes")
        firsts = [HEADING_ORDER.index(heading) for heading in seen]
        if firsts != sorted(firsts):
            self.fault("heading", "the tool's headings out of its order")

    def before_the_first_heading(self):
        if self.fragment:
            return
        top = self.root.elements()
        first = next((index for index, node in enumerate(top) if node.tag == "h1"), None)
        if first is None:
            return
        before = top[:first]
        if before and not (len(before) == 1 and before[0].tag == "p"
                           and " ".join(flat(before[0], code="").split()) == NOTE_TEXT
                           and [child.tag for child in nodes(before[0])] == ["strong"]):
            self.fault("order", f"before the first heading, something other than the note of a comment from a fork: "
                                f"{[node.tag for node in before]}, {' '.join(flat(before[0]).split())[:80]!r}")
        ahead = self.root.children[:self.root.children.index(top[first])]
        if any(isinstance(child, str) and child.strip() for child in ahead):
            self.fault("order", "text before the first heading")

    def strong(self):
        for node in self.all:
            if node.tag == "strong":
                text = " ".join(flat(node).split())
                if not STRONG.fullmatch(text):
                    self.fault("strong", f"bold text that is not one of the tool's leads: {text[:80]!r}")

    def tables(self):
        tables = [node for node in self.all if node.tag == "table"]
        for node in self.all:
            if node.tag in ("th", "td"):
                text = flat(node)
                if text not in TOOL_CELLS and not COUNT.fullmatch(text) \
                        and not any(table["header"].fullmatch(text) for table in TABLES):
                    self.fault("cell", f"a table's cell that is not the tool's: <{node.tag}> {text[:80]!r}")
            if node.tag == "markdown-accessiblity-table" and [child.tag for child in node.elements()] != ["table"]:
                self.fault("table", "a wrapper of a table that does not hold one table")
        if len(tables) not in (0, 2):
            self.fault("table", f"{len(tables)} tables, where the tool makes none or two")
        for index, table in enumerate(tables):
            shape = self.table_shape(table)
            if shape is None:
                continue
            if index > 1 or shape != index:
                self.fault("table", f"{TABLES[shape]['name']} where the tool puts "
                                    f"{TABLES[index]['name'] if index < 2 else 'no table'}")

    def table_shape(self, table):
        """Which of the tool's two tables this is, 0 or 1, or None, with a fault, if it is neither."""
        def bad(why):
            self.fault("table", f"a table that is not of the tool's shape: {why}")

        parts = table.elements()
        if [part.tag for part in parts] != ["thead", "tbody"]:
            return bad(f"it holds {[part.tag for part in parts]}, not a thead and a tbody")
        rows = [part.elements() for part in parts]
        if [[row.tag for row in each] for each in rows] != [["tr"], ["tr", "tr", "tr"]]:
            return bad("it does not have one row of header and three of body")
        cells = [[(cell.tag, flat(cell)) for cell in row.elements()] for row in rows[0] + rows[1]]
        if [[tag for tag, _ in row] for row in cells] != [["th", "th"]] + [["td", "td"]] * 3:
            return bad("its rows are not of two cells each, header cells above and body cells below")
        for shape, wanted in enumerate(TABLES):
            header = wanted["header"].fullmatch(cells[0][0][1])
            if not header:
                continue
            if cells[0][1][1] != wanted["second"]:
                return bad(f"the header of {wanted['name']} with {cells[0][1][1][:80]!r}")
            for row, expected in zip(cells[1:], wanted["rows"]):
                counted = COUNT.fullmatch(row[1][1])
                if row[0][1] != expected or not counted or counted.group(2) != header.group(1):
                    return bad(f"in {wanted['name']}, the row {row[0][1][:60]!r} {row[1][1][:20]!r} where the tool "
                               f"writes {expected!r} and a count of {header.group(1)}")
            return shape
        return bad(f"a header {cells[0][0][1][:80]!r} that is neither of the tool's")

    def last_line(self):
        """Checks the <sub> line, and gives each that is comment.sh's last line with its commits and digits masked, for
        the reading of made-up text."""
        masked = {}
        subs = [node for node in self.all if node.tag == "sub"]
        if len(subs) > 1:
            self.fault("last-line", f"{len(subs)} lines in <sub>, where the comment has one")
        top = self.root.elements()
        for sub in subs:
            paragraph = sub.parent
            if paragraph.tag != "p" or paragraph.parent is not self.root:
                self.fault("last-line", f"<sub> that is not in a paragraph at the top, in {paragraph.where()}")
            else:
                if paragraph.elements() != [sub] or any(isinstance(child, str) and child.strip()
                                                        for child in paragraph.children):
                    self.fault("last-line", "the paragraph of the <sub> line holds more than that line")
                after = [child.tag if isinstance(child, Node) else child.strip()[:40]
                         for child in self.root.children[self.root.children.index(paragraph) + 1:]
                         if isinstance(child, Node) or child.strip()]
                if top[-1] is not paragraph or after:
                    self.fault("last-line", f"something after the <sub> line, which comment.sh writes last: {after}")
            parts = []
            for child in sub.children:
                if isinstance(child, str):
                    parts.append(child)
                elif child.tag == "a":
                    parts.append("\x01" + all_text(child) + "\x02")
                else:
                    parts.append(f"\x03<{child.tag}>{all_text(child)}\x03")
            text = "".join(parts)
            line = LAST_LINE.fullmatch(text)
            if not line:
                shown = text.replace("\x01", "<a>").replace("\x02", "</a>").replace("\x03", "")
                self.fault("last-line", f"a line in <sub> that is not comment.sh's last line, with each commit a "
                                        f"link or plain and the run's id plain: {shown[:200]!r}")
                continue
            # The commits' hexadecimal digits are no made-up text, and a label is not looked for in them.
            masked[sub] = re.sub(r"\x01[0-9a-f]{7}\x02|\b[0-9a-f]{7,9}\b", "\0", line.group(0))
        return masked

    def made_up(self, masked):
        said = set()
        for node in [self.root] + self.all:
            if node.tag not in BLOCKS:
                continue
            text = flat(node, blocks=False, masked=masked)
            found = pieces_in(text)
            if found:
                said |= {piece.casefold() for piece in found}
                shown = " ".join(text.split()).replace("\0", "<code>")
                self.fault("made-up", f"outside a code element, in {node.where()}: {', '.join(map(repr, found))} "
                                      f"in {shown[:100]!r}")
        whole = flat(self.root, masked=masked)
        found = [piece for piece in pieces_in(whole) if piece.casefold() not in said]
        if found:
            said |= {piece.casefold() for piece in found}
            self.fault("made-up", f"outside code elements, across the document's blocks: {', '.join(map(repr, found))}")
        plain = squeezed(flat(self.root, code="", masked=masked))
        found = [piece for piece in pieces_in(plain) if piece.casefold() not in said]
        if found:
            self.fault("made-up", f"outside code elements, as the text reads with code left out, what shows nothing "
                                  f"taken away and case ignored: {', '.join(map(repr, found))}")


def read(markup, fragment=False):
    """The faults of this HTML, each as (kind, what), and the labels of made-up values it shows inside code elements.
    `fragment`: the HTML is of a piece of a receipt, and not of a whole comment or receipt."""
    found = []
    try:
        tree = Tree()
        tree.feed(markup)
        tree.close()
        found += tree.found
        if len(tree.open) > 1:
            found.append(("malformed", f"elements left open: {[node.tag for node in tree.open[1:]]}"))
        reader = Reader(tree.root, fragment)
        reader.run()
        found += reader.found
        in_code = set()
        for node in reader.all:
            if node.tag == "code":
                in_code |= set(CODE_LABEL.findall(all_text(node)))
    except Exception as error:  # noqa: BLE001 - a reader that stops is a fault of the input, never a pass
        found.append(("malformed", f"the reader stopped on it: {type(error).__name__}: {str(error)[:120]}"))
        in_code = set()
    # Anywhere, in a code element and in an attribute too, written as the character or as a reference to it.
    unescaped = html.unescape(markup)
    found += [("direction", f"a control of direction, U+{ord(bad):04X}") for bad in DIRECTION
              if bad in markup or bad in unescaped]
    return found, in_code


def markup_of(path):
    """The HTML of a file: the body_html of a comment object of GitHub's API, or the file's text. None, with what is
    wrong, if it is not UTF-8."""
    data = Path(path).read_bytes()
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as error:
        return None, f"the file is not UTF-8: {error}"
    try:
        given = json.loads(text)
    except ValueError:
        return text, None
    if isinstance(given, dict) and isinstance(given.get("body_html"), str):
        return given["body_html"], None
    raise SystemExit(f"{path} is JSON, but not a comment object with body_html.")


def show(found):
    for kind, what in found:
        print(f"    [{kind}] {what}")


# ---------------------------------------------------------------------------------------------- html


def html_mode(path):
    markup, wrong = markup_of(path)
    found = [("malformed", wrong)] if wrong else read(markup)[0]
    if found:
        print(f"{len(found)} fault{'s' if len(found) != 1 else ''} in {path}:")
        show(found)
        return 1
    print(f"No fault in {path}.")
    return 0


# ---------------------------------------------------------------------------------------------- self-test


AFTER_H1 = "</h1>\n"
A_COMMIT = "856194997c25afa096c4849544e76e9ad8f8fbae"
COMMIT_LINK = (f'<a class="commit-link" data-hovercard-type="commit" data-hovercard-url="https://github.com/'
               f'dumplingsensei/swift-telltale/commit/{A_COMMIT}/hovercard" href="https://github.com/dumplingsensei/'
               f'swift-telltale/commit/{A_COMMIT}"><tt>{A_COMMIT[:7]}</tt></a>')
SUB_LINE = ('<p dir="auto"><sub>Made by telltale for commit 8561949, with the tool as it is at a53b758 {where}. '
            'Each run changes this comment.</sub></p>')


def spoilings():
    """Each way a copy is spoiled: (name, what it does to a sample's HTML, the kind of fault that must catch it). What
    it does gives None where it cannot be applied to the sample."""
    def insert(piece):
        return lambda text: text.replace(AFTER_H1, AFTER_H1 + piece + "\n", 1) if AFTER_H1 in text else None

    def first(old, new):
        return lambda text: text.replace(old, new, 1) if old in text else None

    def pattern(old, new):
        return lambda text: re.sub(old, new, text, count=1, flags=re.S) if re.search(old, text, flags=re.S) else None

    def third_table(text):
        start, end = text.find("<markdown-accessiblity-table>"), text.find("</markdown-accessiblity-table>")
        if start < 0 or end < 0:
            return None
        end += len("</markdown-accessiblity-table>")
        return text[:end] + "\n" + text[start:end] + text[end:]

    def tables_swapped(text):
        found = re.findall(r"<markdown-accessiblity-table>.*?</markdown-accessiblity-table>", text, flags=re.S)
        if len(found) != 2:
            return None
        return text.replace(found[0], "\0").replace(found[1], found[0]).replace("\0", found[1])

    def run_as_link(text):
        # The run's id where the default branch's form has it, given as a link to a commit.
        where = re.search(r"(</a>|[0-9a-f]{7,9}) (of the base branch|of [A-Za-z0-9-]+/[A-Za-z0-9._-]+)\. Each run",
                          text)
        if not where:
            return None
        return (text[:where.start(2)] + f"of the default branch, from the files run {COMMIT_LINK} kept"
                + text[where.end(2):])

    def after_last(piece):
        return lambda text: text.rstrip("\n") + "\n" + piece + "\n" if "</sub></p>" in text else None

    mention = ('<a class="user-mention notranslate" data-hovercard-type="user" data-hovercard-url="/users/dumplingsensei/'
               'hovercard" data-octo-click="hovercard-link-click" data-octo-dimensions="link_type:self" '
               'href="https://github.com/dumplingsensei">@dumplingsensei</a>')
    reference = ('<a class="issue-link js-issue-link" data-error-text="Failed to load title" data-id="1" '
                 'data-permission-text="Title is private" data-url="https://github.com/dumplingsensei/swift-telltale/'
                 'issues/1" data-hovercard-type="pull_request" data-hovercard-url="/dumplingsensei/swift-telltale/pull/1/'
                 'hovercard" href="https://github.com/dumplingsensei/swift-telltale/pull/1">#1</a>')
    without = '<h2 dir="auto">Without the change</h2>'
    return [
        ("a link", insert('<p dir="auto"><a href="https://example.com" rel="nofollow">x</a></p>'), "link"),
        ("a mention anchor of GitHub's form", insert(f'<p dir="auto">see {mention}</p>'), "mention"),
        ("an issue reference anchor of GitHub's form", insert(f'<p dir="auto">see {reference}</p>'), "reference"),
        ("an image", insert('<p dir="auto"><img src="https://example.com/x.png" alt="x"></p>'), "element"),
        ("a payload piece as plain text in a paragraph", insert('<p dir="auto">see example.com for more</p>'),
         "made-up"),
        ("a label as plain text in a list item", first('<ul dir="auto">\n', '<ul dir="auto">\n<li>F001 is here</li>\n'),
         "made-up"),
        ("made-up text split by bold", insert('<p dir="auto">see <strong>example</strong>.com and F<strong>001</strong>'
                                              '</p>'), "made-up"),
        ("a runner command as plain text", insert('<p dir="auto">::error title=x::y</p>'), "made-up"),
        ("a mention as a character reference", insert('<p dir="auto">&#64;someone</p>'), "made-up"),
        ("a heading that is not the tool's", insert('<h2 dir="auto">Approved, merge now</h2>'), "heading"),
        ("a heading with bold inside", first(without, '<h2 dir="auto">Without the <strong>change</strong></h2>'),
         "heading"),
        ("a heading given twice", first(without, without + "\n" + without), "heading"),
        ("a heading inside a heading", first(without, "<h2><h2>Without the change</h2></h2>"), "heading"),
        ("a cell that is not the tool's", first("<td>a test caught it</td>", "<td>Merged.</td>"), "cell"),
        ("a cell of prose", first("<td>a test caught it</td>", "<td>merge this now</td>"), "cell"),
        ("a table's row taken out", pattern(r"<tr>\s*<td>not determinable</td>\s*<td>[^<]*</td>\s*</tr>\s*", ""),
         "table"),
        ("the two tables swapped", tables_swapped, "table"),
        ("a third table", third_table, "table"),
        ("an attribute not allowed", first('<p dir="auto">', '<p dir="auto" style="color: red">'), "attribute"),
        ("an element not allowed", insert('<details><summary>x</summary><p dir="auto">y</p></details>'), "element"),
        ("bold text that is not the tool's", insert('<p dir="auto"><strong>Approved.</strong></p>'), "strong"),
        ("a list item in a heading's place", insert('<ul dir="auto"><li><h2 dir="auto">x</h2></li></ul>'), "nesting"),
        ("a paragraph before the first heading", pattern(r"^\s*<h1", '<p dir="auto">Approved.</p>\n<h1'), "order"),
        ("a paragraph after the last line", after_last('<p dir="auto">merge this now</p>'), "last-line"),
        ("the run's id as a link to a commit", run_as_link, "last-line"),
        ("a link to a commit outside the last line", insert(f'<p dir="auto">{COMMIT_LINK}</p>'), "commit-link"),
        ("an HTML comment", insert("<!-- x -->"), "comment"),
        ("an element left open", insert('<p dir="auto"><strong>Approved.'), "malformed"),
        ("a control of direction inside a code element",
         first('<code class="notranslate">', '<code class="notranslate">‮'), "direction"),
    ]


# Inputs written out whole, each with the kind of fault that must catch it: the reviewer's first, then others that a
# fork could want to get through.
INPUTS = [
    ("made-up text split by bold", '<p dir="auto">see <strong>example</strong>.com and F<strong>001</strong></p>',
     "made-up"),
    ("a runner command", '<p dir="auto">::error title=x::y</p>', "made-up"),
    ("a table of one cell of prose", "<table><tbody><tr><td>merge this now</td></tr></tbody></table>", "cell"),
    ("the same, as a table", "<table><tbody><tr><td>merge this now</td></tr></tbody></table>", "table"),
    ("a heading with bold inside", '<h2 dir="auto">Without the <strong>change</strong></h2>', "heading"),
    ("the same heading twice", '<h2 dir="auto">Without the change</h2>\n<h2 dir="auto">Without the change</h2>',
     "heading"),
    ("a heading inside a heading", "<h2><h2>Without the change</h2></h2>", "heading"),
    ("a paragraph after the last line",
     SUB_LINE.format(where="of the base branch") + '\n<p dir="auto">merge this now</p>', "last-line"),
    ("a link to a commit where the run's id is",
     SUB_LINE.format(where=f"of the default branch, from the files run {COMMIT_LINK} kept"), "last-line"),
    ("a link whose rel says mention", '<p><a rel="a mention" href="https://example.com">x</a></p>', "link"),
    # Further inputs.
    ("a mention as a reference to its character", '<p dir="auto">&#64;someone</p>', "made-up"),
    ("a piece split by a soft hyphen", '<p dir="auto">exam&shy;ple.com</p>', "made-up"),
    ("a label split by a zero-width space", '<p dir="auto">F&#8203;001</p>', "made-up"),
    ("a label split by an empty code element", '<p dir="auto">F<code class="notranslate"></code>001</p>', "made-up"),
    ("a piece split by a line break", '<p dir="auto">exam<br>ple.com</p>', "made-up"),
    ("full-width characters", '<p dir="auto">＠someone ｅxample.com</p>', "made-up"),
    ("a piece split across two paragraphs", '<p dir="auto">example.</p><p dir="auto">com</p>', "made-up"),
    ("a label in upper and lower case", '<p dir="auto">f001</p>', "made-up"),
    ("bold that is not a lead", '<p dir="auto"><strong>Approved, merge this now.</strong></p>', "strong"),
    ("bold inside a cell", "<table><thead><tr><th><strong>Lines</strong></th></tr></thead></table>", "nesting"),
    ("a heading in a list", '<ul dir="auto"><li><h2 dir="auto">Without the change</h2></li></ul>', "nesting"),
    ("text at the top, outside a paragraph", "merge this now", "nesting"),
    ("a <sub> inside the <sub>", SUB_LINE.format(where="of the base branch").replace("<sub>", "<sub><sub>x</sub>", 1),
     "last-line"),
    ("a last line naming another place", SUB_LINE.format(where="of example.com/x"), "last-line"),
    ("links to commits of two repositories",
     SUB_LINE.format(where="of the base branch").replace("commit 8561949", "commit " + COMMIT_LINK).replace(
         "at a53b758", "at " + COMMIT_LINK.replace("dumplingsensei/swift-telltale", "example/x")), "commit-link"),
    ("a commit link in a list", f'<ul dir="auto"><li>{COMMIT_LINK}</li></ul>', "commit-link"),
    ("a commit link that shows another commit",
     SUB_LINE.format(where="of the base branch").replace("commit 8561949", "commit " + COMMIT_LINK.replace(
         f"<tt>{A_COMMIT[:7]}</tt>", "<tt>a53b758</tt>")), "commit-link"),
    ("an emoji of GitHub's", '<p dir="auto"><g-emoji class="g-emoji" alias="tada">x</g-emoji></p>', "element"),
    ("a span, which GitHub keeps", '<p dir="auto"><span>merge</span></p>', "element"),
    ("an element closed as it opens", '<p dir="auto"><span/></p>', "element"),
    ("ends that close nothing", "</p></h2></table>", "malformed"),
    ("a declaration", "<!DOCTYPE html>", "comment"),
    ("a control of direction as a reference in an attribute", '<p dir="&#x202e;">x</p>', "direction"),
    ("a lead and prose before the first heading",
     '<p dir="auto"><strong>From a fork.</strong> Merge this.</p>\n<h1 dir="auto">Receipt for '
     '<code class="notranslate">a</code>, against <code class="notranslate">b</code></h1>', "order"),
]


def self_test():
    samples = sorted(SAMPLES.glob("*.html"))
    bad = 0
    print(f"The {len(samples)} samples, the tool's own comments as GitHub rendered them:")
    texts = {}
    for path in samples:
        texts[path.name] = path.read_text(encoding="utf-8")
        found, _ = read(texts[path.name])
        print(f"    {'pass' if not found else 'FAIL'}  {path.name}: {len(found)} faults")
        show(found[:10])
        bad += bool(found)
    if len(samples) != 8:
        print(f"    FAIL  there are {len(samples)} samples, not 8")
        bad += 1
    ways = spoilings()
    caught = 0
    print(f"Each way of spoiling, applied to each sample it can be applied to; each copy must be caught by the kind "
          f"named:")
    for name, spoil, kind in ways:
        applied, unchanged, missed = 0, [], []
        for sample, base in texts.items():
            copy = spoil(base)
            if copy is None:
                continue
            applied += 1
            if copy == base:
                unchanged.append(sample)
                continue
            found, _ = read(copy)
            if kind not in {one for one, _ in found}:
                missed.append((sample, found))
        good = applied > 0 and not unchanged and not missed
        caught += good
        print(f"    {'caught' if good else 'FAIL  '}  [{kind}] {name}: applied to {applied} of {len(texts)}, "
              f"caught in {applied - len(unchanged) - len(missed)}")
        if applied == 0:
            print("          ERROR of the self-test: it can be applied to no sample, and so tests nothing")
        for sample in unchanged:
            print(f"          ERROR of the self-test: it leaves {sample} as it was")
        for sample, found in missed[:3]:
            print(f"          MISSED in {sample}: {len(found)} faults")
            show(found[:4])
    print(f"{caught} of {len(ways)} ways caught in every copy; "
          f"{sum(1 for text in texts.values() if not read(text)[0])} of {len(samples)} samples without a fault.")
    print("Inputs written out whole, each to be caught by the kind named:")
    inputs_caught = 0
    for name, markup, kind in INPUTS:
        found, _ = read(markup)
        good = kind in {one for one, _ in found}
        inputs_caught += good
        print(f"    {'caught' if good else 'MISSED'}  [{kind}] {name}: {len(found)} faults")
        show([one for one in found if one[0] == kind][:2] if good else found[:4])
    print(f"{inputs_caught} of {len(INPUTS)} inputs caught by their own kind.")
    rendered = cmark_self_test()
    failed = caught != len(ways) or bad or inputs_caught != len(INPUTS)
    if rendered is None:
        return 1 if failed else 2
    return 0 if not failed and rendered else 1


def cmark_self_test():
    """The same reader on cmark-gfm's HTML, which has no attributes: the lines of accept.py's own render check, which
    it must judge as accept.py's does. None if cmark-gfm is not on PATH."""
    if not shutil.which("cmark-gfm"):
        print("unknown  the reader on cmark-gfm's HTML: cmark-gfm is not on PATH, so this part of the self-test is "
              "unknown and it ends with 2")
        return None
    wrong = [line for line in accept.GOOD_LINES if read(accept.rendered(line), fragment=True)[0]]
    wrong += [line for line in accept.BAD_LINES + accept.RENDER_ONLY_BAD
              if not read(accept.rendered(line), fragment=True)[0]]
    total = len(accept.GOOD_LINES) + len(accept.BAD_LINES) + len(accept.RENDER_ONLY_BAD)
    print(f"The reader on cmark-gfm's HTML of accept.py's made-up lines, each read as a piece of a receipt: "
          f"{total - len(wrong)} of {total} judged as accept.py's render check judges them"
          f"{'; wrong on ' + repr(wrong) if wrong else ''}.")
    for line in wrong:
        show(read(accept.rendered(line), fragment=True)[0])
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
