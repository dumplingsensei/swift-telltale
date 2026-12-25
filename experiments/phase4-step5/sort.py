#!/usr/bin/env python3
"""Step 5 of Phase 4, part two of the harness: the sheet, the owner's answers, the forms, the counts and the end.

    python3 experiments/phase4-step5/sort.py sheet [--unfinished]
    python3 experiments/phase4-step5/sort.py answers [--unfinished]
    python3 experiments/phase4-step5/sort.py forms [--telltale <path>]
    python3 experiments/phase4-step5/sort.py forms-answers [--unfinished]
    python3 experiments/phase4-step5/sort.py tally
    python3 experiments/phase4-step5/sort.py check
    python3 experiments/phase4-step5/sort.py self-test

It was written before any data was there, so that how the answers are counted and what they come to is not shaped by
them. The rules are RULES.md and SORT_SHEET_TEMPLATE.md beside this file, which are locked: every command first holds
them to lock.json, and the texts of the two sheets and of the tallies are read from the template and are not here. Part
one, replay.py, is used as a module.

Until sort.json is committed no command prints or writes anything about what a receipt says. An error then names no file of a
row, no field and no number, which .work/phase4-step5/errors.log does; but what the owner's own sheet lacks is told by row and
column. `forms`, `tally` and `check` refuse until then.

The order, from the rows on, with what is committed when. What comes before is in the docstring of replay.py, and all of
this is done on the owner's machine:

  1. `replay.py unpack`, with the archive that `replay.py keep` and `pack` made where the rows were run. Commit rows/ and
     runs/.
  2.     python3 experiments/phase4-step5/sort.py sheet
     Commit sheet.md, before a word is written in it.
  3. The owner fills sheet.md.
  4.     python3 experiments/phase4-step5/sort.py answers
     By hand: statement.json. Commit sheet.md, sort.json and statement.json together.
  5.     python3 experiments/phase4-step5/replay.py keep --rest
         python3 experiments/phase4-step5/sort.py forms
     Commit rows/, runs/, second-runs/, forms/ and sheet-forms.md. `forms` uses the telltale that `replay.py setup` built.
     Where that was not run on this machine it takes one of a checkout of the frozen commit, built with the Swift that is here:
         git clone . .work/frozen
         git -C .work/frozen checkout --detach 2426005eea1c86e87934f548d95c57b2de2a7332
         swift build --package-path .work/frozen -c release -j 4 --product telltale
         python3 experiments/phase4-step5/sort.py forms --telltale .work/frozen/.build/release/telltale
  6. The owner fills sheet-forms.md.
  7.     python3 experiments/phase4-step5/sort.py forms-answers
     Commit sheet-forms.md and forms.json.
  8. Everything under rows/, runs/ and second-runs/ is read through for a person or something else that is private, which no
     scan finds in running text. By hand: privacy.json. Commit it.
  9.     python3 experiments/phase4-step5/sort.py tally
         python3 experiments/phase4-step5/sort.py check
     Commit decision.json, tallies.md and runs/check.json.

`check`, and `tally` with it, needs the clones of part one on the machine it runs on (`replay.py clones`), and runs the
harness's self-test, some minutes.

answers. The parts of the sheet that are not the owner's must be what `sheet` writes: a table by its cells, which an
editor may pad or align anew, and all else byte for byte but for white space at the end of a line. An answer is read
whatever its case and with "*", "`" and spaces around it; any other word is unclear, and an empty cell is missing. A
note has what stands behind the eighth "|" of its row, further "|" too. It writes sort.json, or lists what is missing or
unclear and writes nothing; --unfinished writes what is there, and "missing" or "unclear" for the rest. A sort.json that
is unfinished is committed only where the sort ends like that: after its commit it does not change, and T8 fails.

forms. A form is recognised by both files of a receipt, and by neither alone: by the fixed words its first paragraph in
receipt.md begins with (FORM_WORDS), and by the counts in receipt.json, asked in the order in which Receipt.swift,
`lead` and `outcome(of:)`, picks the words. Where the two do not agree the form is not known, is counted as not read, and
is named. The self-test holds the words to that source file, to each form of the tool's own unit tests, and to every
receipt under regression/expected/receipt/.

These files are written by hand; a fifth, other-machine.json, is in the docstring of replay.py. reviews.json, a list with
one entry for each outside review of the harness, before GitHub is asked:

    [{"date": "2026-12-26", "commit": "<40 digits>", "findings": 7, "answered": 7, "beforeThePilot": true}]

statement.json, committed with the answers:

    {"date": "2027-01-20", "modelReadReceiptOrOutputBeforeTheAnswers": false, "statedBy": "the session"}

privacy.json, committed after `replay.py keep --rest` has put everything in place, and before `tally`:

    {"date": "2027-01-21", "keptFilesReadThrough": true, "personFound": false, "otherPrivateFound": false,
     "statedBy": "the session"}

ADDENDA.md, only where a rule was departed from or left something open. It has a short introduction (ten lines at most) and
then nothing but entries, each with one of these two headings and its reason below it:

    ## Departure, 2027-01-05

    What was done otherwise than the rule says, and why.

    ## Left open, 2027-01-06

    What the rules do not say, and what was done.

How each of "What must hold" is judged: what is measured here, and what is only stated.

  T1   Measured: the rule applied again to the kept answers and the clones, and the sample made again from candidates.json
       and pilot.json, byte for byte, which it can be only of a pilot with every row of its schedule. By git's history:
       sample.json is in one commit, that no later one changes, it is as at HEAD, and every commit that touches rows/ comes
       after that one. That GitHub was asked once, and that nobody looked at a pull request to choose it, is stated.
  T2   Measured, once what was held back is kept and is what the SHA-256 of before the answers says: the kept rows are rows
       1 to N of the sample, and there is no folder of another; each has one outcome, held to its receipt.json, read again,
       and to how its script ended, the reason of an O4 to its status and last line; N is where the stop rule stops by the
       receipts themselves, and the record of the stop says the same N and K; the record of the starts is in the order of the
       rows, and gives each exactly one with its outcome, or three without for O5, and no more than three in all; a clock that
       was set back is said, and is no fault; and the second runs are those that the rule, applied again to each kept first
       output, calls for, each with the verdict the two kept outputs give, or, where the harness failed in it three times, with
       the causes of those starts.
  T3   Measured: nothing under the frozen paths differs from the frozen commit at the lock's commit, at the commit each
       row was run at, at HEAD and in the working tree; and the record of each row and of each second run, that of `setup`
       and that of the pilot have the same two checksums, telltale's in a checkout of the frozen commit. That the program was
       built from that checkout is `setup`'s doing and is not shown by a checksum.
  T4   Measured: the same of the mutation tool's record, its commit and its checksum. The same is stated.
  T5   Measured: the record of each row and of each second run has the machine token, the Swift line and the macOS of
       `setup`, and that Swift is the one the rules ask for.
  T6   Measured: part one's scan of every file of this folder that is committed or would be, and no key of an object that
       is a title, an author, a login, a user, a name, a body, an e-mail, assignees or reviewers, but the names of
       programs and steps that telltale's own outputs have. Left out are the six locked files and the two parts of the
       harness, which hold paths such as those of a shell, were written before any row, and are for a reader to look at.
       A person named in running text is not found by it: that the kept files were read through, and that none was found, is
       taken from privacy.json, which is committed once all of them are kept: as stated. Without it T6 is unknown.
  T7   Measured: sheet.md, as the first commit that has it has it, is what `sheet` makes; no commit up to that of sort.json
       has under rows/, runs/ or second-runs/ more than each row's receipt.md and row.json, runs/stop.json and
       runs/held-back.json, each with the keys it is to have and no other, and none of these is changed later; and every commit
       that touches the forms or the tallies comes after that of sort.json. What was said to the owner besides, or what
       somebody opened on the machine of the run, is not seen by it.
  T8   Measured: three answers for every receipt, each note that the template asks for, sort.json equal to what sheet.md
       says and in one commit that no later one changes. That no model read a receipt or an output before is taken from
       statement.json, which that commit has to hold: as stated.
  T9   Stated: from ADDENDA.md. Not there and never committed is a pass, "none is written down".
  T10  Measured: the self-test of both parts now, and in the pilot of the sample; a harness changed after it was tested
       before a row was run with it. From reviews.json: that a review was made before the pilot, held to the history, and
       that each finding was answered, as stated. It decides nothing.

What is read here where the rules leave a choice. Each is the reading closest to the words, and is said in the report:

  1. sheet.md begins with "How to sort". The template's own title and introduction are of the template. The braces under
     "Finished" are left for the owner. In sheet-forms.md the row of a form that is read above keeps its empty cells; an
     answer given there all the same is one, and "misleading" in it fails Z5.
  2. End 3, "where yes alone reaches a quarter": of the K, or of all receipts sorted. Either is enough.
  3. T8: an answer that lacks the note the template asks for (act, wrong: yes, misleading) is not whole, and is counted
     among "an answer missing" beside its word.
  4. T5: another macOS on the same machine with the same Swift is neither "one machine" nor two by the rule's words, and
     is unknown.
  5. T8: a statement committed after the answers is unknown, and one that says true is a fail.
  6. T9: an ADDENDA.md that is empty of entries, or was committed and is gone, is unknown. An entry in any version of it
     that was committed stays one.
  7. Step 3's own rule is worked out by step 3's own function (tally_counts) with N as the rows covered. Under 12 rows,
     and where an answer is missing, its end is that nothing is recommended.
  8. Where no receipt is there to sort, "every receipt sorted is clear" holds of none, and Z5 rests on the eight forms.
"""
import argparse
import contextlib
import hashlib
import importlib.util
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def load_replay():
    before, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec = importlib.util.spec_from_file_location("phase4_step5_replay", Path(__file__).resolve().with_name("replay.py"))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = before
    return module


replay = load_replay()
step3, Refused, RELATIVE = replay.step3, replay.Refused, replay.RELATIVE
dump, now, read_json, git = replay.dump, replay.now, replay.read_json, replay.git

DO, WRONG, WORDS = step3.DO, step3.WRONG, ("clear", "misleading", "not read")
QUESTIONS = (("do", "Do", DO), ("wrong", "Wrong", WRONG), ("words", "Words", WORDS))
MISSING, UNCLEAR = "missing", "unclear"
FEWEST = 8                       # "K is under 8"
NAMES = tuple(f"T{number}" for number in range(1, 11))
DECIDING = NAMES[:-1]
PASS, FAIL, UNKNOWN = "pass", "fail", "unknown"
CODE = ("replay.py", "sort.py")


# ------------------------------------------------------------------------------------------------- git's history

def committed(step, name, commit="HEAD"):
    """A file of this folder as a commit has it, in bytes, or None where it has none."""
    done = subprocess.run(["git", "--no-optional-locks", "show", f"{commit}:{RELATIVE}/{name}"], cwd=step.root,
                          capture_output=True, env=replay.child_environment(step))
    return done.stdout if done.returncode == 0 else None


def comes_before(step, one, other):
    """Whether a commit is an ancestor of another and not the same."""
    return one != other and git(step, step.root, "merge-base", "--is-ancestor", one, other, check=False).returncode == 0


def in_history(step, commit):
    return (isinstance(commit, str) and step3.FULL_COMMIT.fullmatch(commit) is not None
            and git(step, step.root, "merge-base", "--is-ancestor", commit, "HEAD", check=False).returncode == 0)


def changed_by(step, name):
    """The commits in the history of HEAD that change a file or a folder of this folder, oldest first. A merge that has
    it as one of its parents has it changes nothing."""
    path, found = f"{RELATIVE}/{name}", []

    def there(commit):
        return git(step, step.root, "rev-parse", "--verify", "--quiet", f"{commit}:{path}", check=False).stdout.strip()
    for commit in git(step, step.root, "rev-list", "--full-history", "--topo-order", "--reverse", "HEAD", "--", path).stdout.split():
        parents = git(step, step.root, "rev-list", "--parents", "-n", "1", commit).stdout.split()[1:]
        if there(commit) not in {there(one) for one in parents} if parents else there(commit):
            found.append(commit)
    return found


def answers_committed(step):
    return replay.committed_problem(step, ("sort.json",)) is None


def need_answers(step):
    if not answers_committed(step):
        raise Refused("sort.json is not committed as it is, and nothing of what a receipt says is told before it is")


# ------------------------------------------------------------------------------------------------- the scan

class PublicPaths:
    """The absolute paths that stand in the public files of a row's pull request (replay.public_paths), looked up in the
    clones only where the scan finds a path. None where a clone is not there."""

    def __init__(self, step):
        self.step, self.known = step, {}
        self.rows = {row["row"]: row for row in (read_json(step.kept("sample.json")) or {}).get("rows", [])}

    def of(self, number):
        if number not in self.known:
            row, self.known[number] = self.rows.get(number), None
            if row is not None and self.step.clone_of(row["package"]).is_dir():
                with contextlib.suppress(step3.GitFailed):
                    self.known[number] = replay.public_paths(self.step, self.step.clone_of(row["package"]), row)
        return self.known[number]

    def for_file(self, name):
        """For a file of this folder: those of its row, or those of every kept row for a file that is of no row."""
        parts = Path(name).parts
        numbers = ([int(parts[1])] if parts[0] in ("rows", "second-runs") and len(parts) > 1 and parts[1].isdigit() else
                   sorted(int(one.name) for one in (self.step.step / "rows").glob("[0-9]*")))
        found = [self.of(number) for number in numbers]
        return None if None in found else [path for one in found for path in one]


def scanned(name, text, patterns, public):
    """(hits, whether what is left can only be told with the clones) of a file that is kept or is to be."""
    hits = replay.private_hits(text, name, patterns)
    if hits and all(what == step3.PATH for _, _, what in hits):
        known = public.for_file(name)
        if known is None:
            return hits, True
        hits = replay.private_hits(text, name, patterns, known)
    return hits, False


def told(hits):
    return "; ".join(f"{name}, {field}: {what}" for name, field, what in hits[:20])


def write_kept(step, texts):
    """Writes files of this folder, {name: text}, or none of them where one holds what may not be kept."""
    patterns, public = replay.scan_patterns(step)[0], PublicPaths(step)
    hits = [hit for name, text in texts.items() for hit in scanned(name, text, patterns, public)[0]]
    if hits:
        raise Refused(f"nothing is written, since it would hold what may not be kept; {replay.IN_THE_LOG}", told(hits))
    for name, text in texts.items():
        replay.write_durably(step.step / name, text)


# ------------------------------------------------------------------------------------------------- the template

BRACES = re.compile(r"\{[^{}]*\}")
MADE_UP_LINES = "The three lines below are made up, and show the form alone."


def template_lines(step, begin, end=None):
    """The lines of the template from a heading up to another line, without blank ones at the end."""
    lines = (step.step / "SORT_SHEET_TEMPLATE.md").read_text().split("\n")
    found = lines[lines.index(begin):]
    found = found[:found.index(end)] if end else found
    while found and not found[-1].strip():
        found.pop()
    return found


def filled(line, values):
    """A line of the template with each of its braces filled, which are to be those of `values`, {brace: text}."""
    return BRACES.sub(lambda one: values[one.group(0)[1:-1]], line)


def link_of(row):
    return {"owner/package": row["package"], "number": str(row["pullRequest"]),
            "address": f"https://github.com/{row['package']}/pull/{row['pullRequest']}"}


def render_sheet(step, rows):
    """sheet.md: the first part of the template, with a line for each kept row and nothing else of it."""
    lines = template_lines(step, "## How to sort", "---")
    at = lines.index(MADE_UP_LINES)
    del lines[at:at + 2]
    made_up = [index for index, line in enumerate(lines) if line.startswith("| {")]
    with_receipt, _, without = [lines[index] for index in made_up]
    out = [filled(with_receipt, {"1": str(row["row"]), "01": f"{row['row']:02d}", **link_of(row)}) if record["receipt"] else
           filled(without, {"3": str(row["row"]), "reason": step3.cell(record["reason"]), **link_of(row)})
           for row, record, _ in rows]
    lines[made_up[0]:made_up[-1] + 1] = out
    return "\n".join(lines) + "\n"


def sheet(step, unfinished=False):
    path = step.step / "sheet.md"
    if path.exists():
        raise Refused("sheet.md is there, and may hold answers: it is not written over")
    rows, stop = replay.kept_rows(step), read_json(step.step / "runs/stop.json")
    if not unfinished and (not isinstance(stop, dict) or stop.get("rows") != len(rows)):
        raise Refused("the rows up to the stop are not kept: `replay.py keep` does that once the run has stopped. For a run "
                      "that was given up, give --unfinished")
    write_kept(step, {"sheet.md": render_sheet(step, rows)})
    print(f"sheet.md has {len(rows)} rows. Commit it before a word is written in it.")
    return 0


# ------------------------------------------------------------------------------------------------- a filled sheet

def cells_of(line, columns=None):
    """The cells of a row of a table, without the spaces around them. "\\|" is no end of a cell. With `columns`, the last
    one has all that is left, so that a "|" in a note does not cut it."""
    line, cells, current, at = line.strip()[1:], [], "", 0
    while at < len(line):
        if line[at] == "\\":
            current += line[at:at + 2]
            at += 2
            continue
        if line[at] == "|" and (columns is None or len(cells) < columns - 1):
            cells.append(current.strip())
            current = ""
        else:
            current += line[at]
        at += 1
    if columns is None:
        return cells + ([current.strip()] if current.strip() else [])
    current = current.strip()
    if current.endswith("|") and not current.endswith("\\|"):
        current = current[:-1].strip()
    return [*cells, current]


ALIGNMENT = re.compile(r"(:?)-+(:?)")


def is_rule(cells):
    return bool(cells) and all(ALIGNMENT.fullmatch(one) for one in cells)


def owners_cells(wanted, given, columns, first, what):
    """The cells of the owner's in a filled sheet, [(the row's cells as they were given, the same as filled)], where all
    else is as it was given; or Refused, with the line that is not. A row is the owner's to fill from the column `first`
    on, where that cell was given as "[ ]"."""
    ours, theirs = ([line.rstrip() for line in text.rstrip().split("\n")] for text in (wanted, given))
    if len(ours) != len(theirs):
        raise Refused(f"{what} has {len(theirs)} lines where {len(ours)} were given: a line was put in or taken out")
    found = []
    for number, (one, other) in enumerate(zip(ours, theirs), 1):
        if not one.startswith("|"):
            if one != other:
                raise Refused(f"{what}: line {number} is not as it was given")
            continue
        cells = cells_of(one)
        where = f"line {number}" if is_rule(cells) or not cells[0].isdigit() else f"row {cells[0]}"
        seen = cells_of(other, len(cells)) if other.lstrip().startswith("|") else []
        if len(seen) != len(cells):
            raise Refused(f"{what}: {where} has not its {len(cells)} cells")
        if is_rule(cells):
            same = is_rule(seen) and all(ALIGNMENT.fullmatch(a).groups() == ALIGNMENT.fullmatch(b).groups()
                                         for a, b in zip(cells, seen))
            fixed = 0 if same else 1
        else:
            fixed = first if len(cells) == columns and cells[first] == "[ ]" else len(cells)
            same = cells[:fixed] == seen[:fixed]
        if not same:
            column = next((index for index in range(fixed) if cells[index] != seen[index]), 0) + 1
            raise Refused(f"{what}: {where}, column {column} is not as it was given")
        if fixed == first and len(cells) == columns:
            found.append((cells, seen))
    return found


def word_in(cell, allowed):
    word = cell.strip(" \t*`").lower()
    return MISSING if not word else word if word in allowed else UNCLEAR


def is_marked(cell):
    return re.fullmatch(r"\[\s*[xX\u2713\u2714]\s*\]|[xX\u2713\u2714]|[yY]es", cell) is not None


def says_something(note):
    return re.search(r"\w", note) is not None


def as_text(given):
    """A sheet without what an editor may leave in it: other line ends, spaces at the end of a line, a mark before the text."""
    return "\n".join(line.rstrip() for line in given.removeprefix("\ufeff").split("\n"))


def finished_line(step, text):
    """What the owner filled in under "Finished", {"date", "answered"}, a part that was left as it was given as None; and
    the sheet without that part."""
    heading = "\n## Finished\n"
    if text.count(heading) != 1:
        raise Refused("sheet.md: the heading Finished is not there once")
    above, below = text.split(heading)
    form = " ".join(" ".join(template_lines(step, "## Finished", "---")[1:]).split())
    pattern = "".join(re.escape(piece) if index % 2 == 0 else "(.+)" for index, piece in
                      enumerate(re.split(r"(\{[^{}]*\})", form)))
    found = re.fullmatch(pattern.removesuffix(re.escape(".")) + r"\.?", " ".join(below.split()))
    if found is None:
        raise Refused("sheet.md: what stands under Finished is not the template's line, filled")
    date, whole = (None if one.rstrip(".") in BRACES.findall(form) else one.rstrip(".") for one in found.groups())
    return {"date": date, "answered": whole}, above


def read_sheet(step, wanted, given):
    """(sort.json's data from a filled sheet, what is missing or unclear [(row, what)], the rows without the mark in
    "Read"); or Refused, where a part that is not the owner's is not as `sheet` made it."""
    finished, above = finished_line(step, as_text(given))
    problems, unmarked, answers = [], [], []
    for cells, seen in owners_cells(finished_line(step, wanted)[1], above, 9, 4, "sheet.md"):
        number, note = int(cells[0]), seen[8]
        one = {"row": number, "read": is_marked(seen[4]),
               **{key: word_in(cell, allowed) for (key, _, allowed), cell in zip(QUESTIONS, seen[5:8])}, "note": note}
        for key, name, _ in QUESTIONS:
            if one[key] in (MISSING, UNCLEAR):
                problems.append((number, f"{name} has no answer" if one[key] == MISSING else
                                 f"{name} has none of its answers: what is there is not one of them"))
        asks = [text for key, word, text in (("do", "act", "act, which line or sentence and what you would do"),
                                             ("wrong", "yes", "wrong: yes, what is wrong"),
                                             ("words", "misleading", "misleading, which sentence")) if one[key] == word]
        if asks and not says_something(note):
            one["noteMissing"] = True
            problems.append((number, f"the note does not say, for {'; for '.join(asks)}"))
        if not one["read"]:
            unmarked.append(number)
        answers.append(one)
    return {"rule": f"{RELATIVE}/RULES.md, The sorting", "finished": finished, "answers": answers}, problems, unmarked


def listed(numbers):
    return ", ".join(map(str, numbers)) or "none"


def answers(step, unfinished=False):
    path, rows = step.step / "sheet.md", replay.kept_rows(step)
    if not path.is_file():
        raise Refused("sheet.md is not there: `sheet` makes it")
    wanted, first = render_sheet(step, rows), changed_by(step, "sheet.md")
    if not first or committed(step, "sheet.md", first[0]) != wanted.encode():
        raise Refused("sheet.md was not committed as `sheet` made it, before it was filled, and T7 rests on that")
    data, problems, unmarked = read_sheet(step, wanted, path.read_text())
    before = committed(step, "sort.json")
    if before is not None and before != dump(data).encode():
        raise Refused("sort.json is committed, and sheet.md now says otherwise: answers that are committed are not changed")
    for number, what in problems:
        print(f"row {number}: {what}")
    if problems and not unfinished:
        print(f"Nothing is written: {len({number for number, _ in problems})} of {len(data['answers'])} rows with a receipt "
              f"are not answered in full.")
        return 1
    patterns, public = replay.scan_patterns(step)[0], PublicPaths(step)
    private = [f"row {one['row']}: the note has what may not be kept: {hit[2]}" for one in data["answers"]
               for hit in scanned("note", one["note"], patterns, public)[0]]
    if private:
        print("\n".join([*private, "Nothing is written."]))
        return 1
    write_kept(step, {"sort.json": dump(data)})
    whole = len(data["answers"]) - len({number for number, _ in problems})
    print(f"sort.json has {len(data['answers'])} rows, {whole} of {len(data['answers'])} answered in full. "
          f"Rows without the mark in Read: {listed(unmarked)}. The line under Finished: "
          + ("filled." if None not in data["finished"].values() else "not filled in full."))
    if problems:
        print("The sort is not finished. Commit it only if it ends here: once committed it does not change, and the end is 1.")
    return 0


def sheet_says(step, rows, commit="HEAD"):
    """sort.json's data as the committed sheet.md gives it; or Refused."""
    text = committed(step, "sheet.md", commit)
    if text is None:
        raise Refused("sheet.md is not committed")
    return read_sheet(step, render_sheet(step, rows), text.decode())[0]


# ------------------------------------------------------------------------------------------------- the eight forms

SOME_UNNOTICED, NONE_UNNOTICED, NOT_DETERMINED, NONE_LISTED, COMMENTS, NO_LINE, NOT_JUDGED, NOT_RUN = FORMS = (
    "some unnoticed", "some listed, none unnoticed", "none could be determined", "none listed", "every line a comment",
    "no line in a source file", "nothing judged", "not run")
LISTED_CHANGES = r"(\d+ of the \d+ small changes? listed|the 1 small change listed)"
COUNTED_LINES = r"changed lines? counted in Swift source files"
# The fixed words the first paragraph of receipt.md begins with, and the same as they stand in Receipt.swift: a "…" is
# for what the source puts together there.
FORM_WORDS = (
    (SOME_UNNOTICED, rf"\*\*No test noticed {LISTED_CHANGES}, on .+?:\*\*", ("**No test noticed …, on …:**",)),
    (NONE_UNNOTICED, rf"\*\*A test caught {LISTED_CHANGES} for ", ("**A test caught … for ….**",)),
    (NOT_DETERMINED, r"\*\*(The 1 small change listed gave no answer:\*\* it is|None of the \d+ small changes listed gave an "
     r"answer:\*\* they are) not determinable, on ", ("**The 1 small change listed gave no answer:** it is",
                                                     "**None of the … small changes listed gave an answer:** they are",
                                                     " not determinable, on ….")),
    (NONE_LISTED, rf"\*\*No small change was listed on (the 1|any of the \d+) {COUNTED_LINES}, so nothing is said here of "
     r"whether a test would notice one\.\*\*", ("**No small change was listed on …, ",
                                                "so nothing is said here of whether a test would notice one.**")),
    (COMMENTS, rf"\*\*(The 1|Each of the \d+) {COUNTED_LINES} is blank or starts with `//`, so no small change was listed, and "
     r"nothing is said here of whether a test would notice one\.\*\*",
     ("**… is blank or starts with `//`, so no small change was listed, and nothing is said here of whether a test would "
      "notice one.**",)),
    (NO_LINE, r"No line was added or changed in a Swift file of a library, executable or macro target, so there was no line to "
     r"try a small change on, and this check says nothing of the change\.",
     ("No line was added or changed in a Swift file of a library, executable or macro target, so there was no line to try a "
      "small change on, and this check says nothing of the change.",)),
    (NOT_JUDGED, r"\*\*No small change to a changed line was judged\.\*\* ",
     ("**No small change to a changed line was judged.** ",)),
    (NOT_RUN, r"\*\*Whether a test would notice a small change to a changed line was not looked at:\*\* that check was not run\.",
     ("**Whether a test would notice a small change to a changed line was not looked at:** that check was not run.",)),
)


def form_by_words(markdown):
    """The form by what a receipt says first, below its title; or None."""
    title, _, rest = markdown.partition("\n")
    first = " ".join(rest.split())
    found = [form for form, pattern, _ in FORM_WORDS if re.match(pattern, first)]
    return found[0] if title.startswith("# Receipt for ") and len(found) == 1 else None


def form_by_counts(receipt):
    """The form by receipt.json, asked in the order of Receipt.swift; or None where a count cannot be read."""
    if not isinstance(receipt, dict) or receipt.get("schema") != "telltale.receipt/2":
        return None
    each = receipt.get("withEachLineChanged")
    if each is None:
        return NOT_RUN
    try:
        lines, changes = each["lines"], each["mutants"]
        numbers = [lines["changed"], lines["blankOrComment"], *(changes[key] for key in ("survived", "notReached", "killed", "total"))]
        if not all(step3.whole_number(one) and one >= 0 for one in numbers) or not isinstance(each["judged"], bool):
            return None
        changed, comments, survived, not_reached, killed, total = numbers
        if not each["judged"]:
            return NOT_JUDGED
        if bool(each["unnoticed"]) != (survived + not_reached > 0):
            return None
    except (KeyError, TypeError):
        return None
    return (SOME_UNNOTICED if survived + not_reached else NONE_UNNOTICED if killed else NOT_DETERMINED if total else
            NO_LINE if not changed else COMMENTS if comments == changed else NONE_LISTED)


def form_of(folder):
    """The form of the receipt in a folder, by both of its files; or None."""
    try:
        words = form_by_words((Path(folder) / "receipt.md").read_text())
    except (OSError, ValueError):
        return None
    return words if words is not None and words == form_by_counts(read_json(Path(folder) / "receipt.json")) else None


MADE_FROM = re.compile(r"\{made from `(regression/expected/mutants/([\w-]+)/mutants\.json)`\}")


def template_forms(step):
    """[(the form, the folder of the receipt to read, the mutants.json it is made from or None)] by the template's table."""
    found = []
    for line in template_lines(step, "## The forms (Z5)", "## Tallies"):
        cells = cells_of(line) if line.startswith("|") else []
        if len(cells) >= 3 and cells[2] not in ("Receipt to read",) and not is_rule(cells):
            made = MADE_FROM.fullmatch(cells[2])
            link = re.fullmatch(r"\[[\w-]+\]\(\.\./\.\./(regression/expected/receipt/[\w-]+)/receipt\.md\)", cells[2])
            found.append((cells[0], step.step / "forms" / made.group(2) if made else step.root / link.group(1),
                          made.group(1) if made else None))
    if tuple(one[0] for one in found) != FORMS:
        raise Refused("the template's forms are not the eight this file knows")
    return found


def render_forms(step, above):
    """sheet-forms.md: the second part of the template up to the tallies. above: the forms read in the sort."""
    lines = template_lines(step, "## The forms (Z5)", "## Tallies")
    for index, line in enumerate(lines):
        cells = cells_of(line) if line.startswith("|") else []
        if cells and cells[0] in FORMS:
            line = line.replace("{yes or no}", "yes" if cells[0] in above else "no")
            lines[index] = MADE_FROM.sub(lambda one: f"[{one.group(2)}](forms/{one.group(2)}/receipt.md), made from `{one.group(1)}`",
                                         line)
    return "\n".join(lines) + "\n"


def forms_above(step, rows, data):
    """(the forms read in the sort, the rows with such an answer whose form is not known)."""
    words = {one["row"]: one["words"] for one in data["answers"]}
    found = {row["row"]: form_of(folder) for row, record, folder in rows
             if record["receipt"] and words.get(row["row"]) in ("clear", "misleading")}
    return {form for form in found.values() if form not in (None, NOT_RUN)}, sorted(
        number for number, form in found.items() if form in (None, NOT_RUN))


def telltale_record(step, given):
    """The program `forms` uses, and its record: setup's, or the one given, in a checkout of the frozen commit with
    nothing differing."""
    program = Path(given).absolute() if given else step.telltale
    if not program.is_file():
        raise Refused("telltale is not there: `replay.py setup` builds it, or name one with --telltale")
    top = git(step, program.parent, "rev-parse", "--show-toplevel", check=False)
    if top.returncode != 0:
        raise Refused("the telltale given is in no git checkout")
    record = replay.program_record(step, program, Path(top.stdout.strip()))
    if record["commit"] != step.frozen or record["trackedFilesThatDiffer"]:
        raise Refused("the telltale given is not in a checkout of the frozen commit with nothing differing")
    return program, record


def forms(step, telltale=None):
    need_answers(step)
    if replay.committed_problem(step, ("sheet.md",)):
        raise Refused("sheet.md is not committed as it is")
    if (step.step / "sheet-forms.md").exists():
        raise Refused("sheet-forms.md is there, and may hold answers: it is not written over")
    rows, data = replay.full_rows(step), read_json(step.step / "sort.json")
    if sheet_says(step, rows) != data:
        raise Refused("sort.json is not what the committed sheet.md says")
    problem = replay.frozen_problem(step)
    if problem:
        raise Refused(problem)
    program, record = telltale_record(step, telltale)
    texts = {}
    with tempfile.TemporaryDirectory(prefix="telltale-forms-") as scratch:
        for form, folder, source in template_forms(step):
            if source:
                made = Path(scratch) / folder.name
                done = subprocess.run([str(program), "receipt", "--mutants", str(step.root / source), "--out-dir", str(made)],
                                      capture_output=True, env=replay.child_environment(step), cwd=scratch)
                if done.returncode != 0:
                    raise Refused(f"telltale made no receipt from {source}")
                texts |= {f"forms/{folder.name}/{name}": (made / name).read_text() for name in replay.RECEIPT_FILES}
                folder = made
            if form_of(folder) != form:
                raise Refused(f"the receipt to read for \"{form}\" does not have that form")
    differ = [name for name, text in texts.items() if (step.step / name).exists() and (step.step / name).read_text() != text]
    if differ:
        raise Refused(f"a file that is there would change: {', '.join(differ)}")
    above, strange = forms_above(step, rows, data)
    setup = read_json(step.step / "runs/setup.json") or {}
    write_kept(step, {**texts, "forms/made.json": dump({
        "made": now(), "telltale": record, "from": [source for _, _, source in template_forms(step) if source],
        "sameProgramAsTheRows": ((setup.get("programs") or {}).get("telltale") or {}).get("sha256") == record["sha256"]}),
        "sheet-forms.md": render_forms(step, above)})
    print(f"sheet-forms.md: {len(above)} of {len(FORMS)} forms are read above; to read: "
          f"{', '.join(form for form in FORMS if form not in above)}.")
    if strange:
        print(f"Rows whose form is not known, which make none read: {listed(strange)}.")
    return 0


def read_forms(step, rows, data, given):
    """(forms.json's data from a filled sheet-forms.md, what is missing or unclear)."""
    above, _ = forms_above(step, rows, data)
    problems, found = [], []
    for cells, seen in owners_cells(render_forms(step, above), as_text(given), 6, 3, "sheet-forms.md"):
        words, note = word_in(seen[4], WORDS), seen[5]
        one = {"form": cells[0], "readAbove": cells[0] in above, "read": is_marked(seen[3]), "words": words, "note": note}
        if words == UNCLEAR or words == MISSING and not one["readAbove"]:
            problems.append((cells[0], "Words has no answer" if words == MISSING else "Words has none of its answers"))
        if words == "misleading" and not says_something(note):
            one["noteMissing"] = True
            problems.append((cells[0], "the note does not say which sentence is misleading"))
        if words == MISSING and one["readAbove"]:
            one["words"] = None
        found.append(one)
    return {"rule": f"{RELATIVE}/RULES.md, The second half of Z5", "forms": found}, problems


def forms_answers(step, unfinished=False):
    need_answers(step)
    path = step.step / "sheet-forms.md"
    if not path.is_file():
        raise Refused("sheet-forms.md is not there: `forms` makes it")
    data, problems = read_forms(step, replay.full_rows(step), read_json(step.step / "sort.json"), path.read_text())
    before = json.loads(committed(step, "forms.json") or "{}")
    for one, other in zip(before.get("forms", []), data["forms"]):
        if one["words"] in WORDS and one != other:
            raise Refused(f"forms.json is committed with an answer for \"{one['form']}\", and sheet-forms.md now says otherwise")
    for form, what in problems:
        print(f"{form}: {what}")
    if problems and not unfinished:
        print("Nothing is written.")
        return 1
    write_kept(step, {"forms.json": dump(data)})
    print(f"forms.json has {len(data['forms'])} forms, {len({form for form, _ in problems})} of them not answered in full.")
    return 0


# ------------------------------------------------------------------------------------------------- the counts

def of(count, whole):
    return {"n": count, "of": whole}


def share(one):
    return "-" if one is None else f"{one['n']} of {one['of']}"


def receipt_lists(folder):
    """How many small changes no test noticed, by a kept receipt itself; or None."""
    try:
        return replay.read_receipt(folder)[1]
    except replay.Unread:
        return None


def facts(rows, data, seconds):
    """What the counts are made of, a row each. rows: replay.full_rows; data: sort.json; seconds: kept_second_runs."""
    given = {one["row"]: one for one in data["answers"]}
    found = []
    for row, record, folder in rows:
        number, count = row["row"], receipt_lists(folder) if record["receipt"] else None
        built, second = record["built"] or {}, seconds.get(row["row"]) or {}
        found.append({
            "row": number, "package": row["package"], "pullRequest": row["pullRequest"], "outcome": record["outcome"],
            "reason": record["reason"], "causes": record.get("causes"), "receipt": record["receipt"],
            "lists": count is not None and count >= 1, "form": form_of(folder) if record["receipt"] else None,
            "answer": given.get(number), "second": second.get("verdict"), "secondWhy": second.get("why"),
            "secondHasTheSameBytes": second.get("sameBytes"), "secondsOtherFieldsThatDiffer": second.get("otherFieldsThatDiffer"),
            "seconds": record["seconds"]["script"],
            "nothingBuilt": built.get("nothing"), "startsWithNoOutcome": record["startsWithNoOutcome"]})
    return found


def answered(row, key, *words):
    return (row["answer"] or {}).get(key) in words


def lacks(row):
    """Whether a receipt lacks one of the three answers, or the note one of them asks for."""
    one = row["answer"] or {}
    return row["receipt"] and (one.get("do") not in DO or one.get("wrong") not in WRONG or one.get("words") not in WORDS
                               or bool(one.get("noteMissing")))


LINES = (
    *((word, lambda row, word=word: answered(row, "do", word)) for word in DO),
    ("no receipt", lambda row: not row["receipt"]),
    *((f"wrong: {word}", lambda row, word=word: answered(row, "wrong", word)) for word in WRONG),
    *((f"words: {word}", lambda row, word=word: answered(row, "words", word)) for word in WORDS),
    ("an answer missing", lacks),
)


def table_of(rows):
    """{a line of the template's table: {"ofN", "ofK"}} of some rows; "no receipt" is of N alone."""
    listing = [row for row in rows if row["lists"]]
    return {name: {"ofN": of(sum(map(holds, rows)), len(rows)),
                   "ofK": None if name == "no receipt" else of(sum(map(holds, listing)), len(listing))}
            for name, holds in LINES}


def number_of(rows, holds):
    return sum(1 for row in rows if holds(row))


def largest_of(rows):
    """The largest of nothing, lean and unreadable, or each that is as large; none where all are 0."""
    counts = {word: number_of(rows, lambda row: answered(row, "do", word)) for word in ("nothing", "lean", "unreadable")}
    most = max(counts.values())
    return [word for word, count in counts.items() if count == most and most > 0], counts


def the_end(rows, not_passed):
    """"What decides": the first of the six that holds. rows: facts(); not_passed: those of T1 to T9 that do not pass."""
    listing, receipts = [row for row in rows if row["lists"]], [row for row in rows if row["receipt"]]
    k, n = len(listing), len(rows)

    def end(number, says, **more):
        return {"number": number, "says": says, **more}
    if not_passed:
        return end(1, f"{', '.join(not_passed)} did not pass, so the counts are given and nothing is recommended",
                   notPassed=list(not_passed))
    if k < FEWEST:
        return end(2, f"K is {k}, under {FEWEST}: too few to say. No outside project is asked yet. The check had something to "
                      f"say in {k} of {n} rows, and how rarely that is is what the next step is about")
    yes = number_of(listing, lambda row: answered(row, "wrong", "yes"))
    not_looked = number_of(listing, lambda row: answered(row, "wrong", "not looked"))
    yes_of_all = number_of(receipts, lambda row: answered(row, "wrong", "yes"))
    of_the_k, of_all = (yes + not_looked) * 4 >= k, yes_of_all * 4 >= len(receipts)
    if of_the_k or of_all:
        alone = yes * 4 >= k or of_all
        parts = ([f"\"wrong: yes\" and \"not looked\" together are {yes + not_looked} of the {k} of the K"] if of_the_k else []) + (
            [f"\"wrong: yes\" is {yes_of_all} of the {len(receipts)} receipts sorted"] if of_all else [])
        return end(3, f"something is wrong, or was not looked at: {', and '.join(parts)}, a quarter or more. Not yet. The next "
                      f"step is " + ("what was found wrong" if alone else "to look at those that were not looked at"),
                   ofTheK=of(yes + not_looked, k) if of_the_k else None, ofAllSorted=of(yes_of_all, len(receipts)) if of_all else None,
                   yesAloneIsAQuarter=alone)
    act = [row for row in listing if answered(row, "do", "act")]
    if len(act) * 2 < k:
        largest, _ = largest_of(listing)
        return end(4, f"\"act\" is {len(act)} of the {k}, fewer than half. Not yet. The next step is about "
                      + " and about ".join(f"\"{one}\"" for one in largest) + (", which are equally large" if len(largest) > 1 else ""),
                   largest=largest)
    packages = sorted({row["package"] for row in act})
    if len(packages) == 1:
        return end(5, f"the {len(act)} \"act\" among the {k} are all of {packages[0]}. Not yet. The next step is a sort of other "
                      f"packages", package=packages[0])
    return end(6, "go: the report recommends asking an outside project")


def sentence(rows, end):
    """The decision with both denominators and how many were looked at for what is wrong, whatever the end is."""
    table, receipts = table_of(rows), [row for row in rows if row["receipt"]]
    looked = number_of(receipts, lambda row: answered(row, "wrong", "yes", "no"))
    return (f"End {end['number']}: {end['says']}; \"act\" is {share(table['act']['ofK'])} receipts that list a change no test "
            f"noticed (b), and {share(table['act']['ofN'])} rows attempted (a), and {looked} of the {len(receipts)} receipts were "
            f"looked at for what is wrong in them.")


def how_it_stopped(step, rows):
    n, k, whole = len(rows), number_of(rows, lambda row: row["lists"]), len(read_json(step.kept("sample.json"))["rows"])
    tenth = k == step.stop_at and rows[-1]["lists"]
    says = ("at the tenth such receipt" if tenth else f"after all {whole} rows" if n == whole else
            "at neither: the rows that are kept end before a stop of the rule")
    return {"says": says, "atTheTenth": tenth, "N": n, "K": k, "KofN": of(k, n),
            "withoutTheLast": of(k - 1, n - 1) if tenth else None}


SECOND_VERDICTS = ("the same", "a flake", "a disagreement", "unknown")


def judge_c5(rows, said_at):
    """C5 beside the end. said_at: when the harness said each notice; when the owner was told is not known to it."""
    second = [row for row in rows if row["second"]]
    counts = {name: of(number_of(second, lambda row: row["second"] == name), len(second)) for name in SECOND_VERDICTS}
    flakes, others = counts["a flake"]["n"], counts["a disagreement"]["n"]
    unknown = f"; {share(counts['unknown'])} second runs are unknown" if counts["unknown"]["n"] else ""
    if flakes:
        seen = f"a flake seen in {flakes} row{'' if flakes == 1 else 's'}, a disagreement in {others}"
        then = "C5 is the next step before all others"
    elif others:
        seen, then = f"a disagreement in {others}, and no flake", "what made the two runs differ is looked into first"
    else:
        seen, then = "neither", f"neither was seen in {len(second)} second runs"
    same = [row for row in second if row["second"] == "the same"]
    return {"seen": seen, "says": then + unknown, "secondRuns": counts, "saidByTheHarness": said_at,
            "saidForEachFlake": len(said_at) == flakes and None not in said_at,
            "theSameWithTheSameBytes": of(number_of(same, lambda row: row.get("secondHasTheSameBytes") is True), len(same)),
            "theSameWithOtherBytes": [{"row": row["row"], "otherFieldsThatDiffer": row.get("secondsOtherFieldsThatDiffer")}
                                      for row in same if row.get("secondHasTheSameBytes") is not True],
            "rows": {name: [row["row"] for row in second if row["second"] == name] for name in SECOND_VERDICTS}}


def judge_z5(rows, forms_data):
    receipts = [row for row in rows if row["receipt"]]
    below = {one["form"]: one["words"] for one in (forms_data or {}).get("forms", [])}
    read = {row["form"] for row in receipts if answered(row, "words", "clear", "misleading")} - {None, NOT_RUN}
    read |= {form for form, words in below.items() if words in ("clear", "misleading")}
    not_read = [form for form in FORMS if form not in read]
    clear = number_of(receipts, lambda row: answered(row, "words", "clear"))
    misleading = [f"row {row['row']}" for row in receipts if answered(row, "words", "misleading")] + [
        form for form, words in below.items() if words == "misleading"]
    verdict = FAIL if misleading else PASS if clear == len(receipts) and not not_read else UNKNOWN
    says = {FAIL: "the words are put right before an outside project is asked", PASS: "every receipt sorted is clear, and the eight "
            "forms are read", UNKNOWN: "what was not read is said"}[verdict]
    return {"verdict": verdict, "says": says, "clear": of(clear, len(receipts)), "misleading": misleading,
            "formsRead": of(len(read), len(FORMS)), "formsNotRead": not_read,
            "receiptsNotRead": [row["row"] for row in receipts if not answered(row, "words", "clear", "misleading")],
            "receiptsWhoseFormIsNotKnown": [row["row"] for row in receipts if row["form"] in (None, NOT_RUN)]}


def step3_rule(rows):
    """Step 3's own rule over (a), by its own function, with every row as covered; for comparison alone."""
    given = [{"row": row["row"], "do": row["answer"]["do"], "wrong": row["answer"]["wrong"], "note": row["answer"]["note"]}
             for row in rows if row["receipt"] and row["answer"] and not lacks(row)]
    said = step3.tally_counts(rows, {"answers": given}, len(rows))
    both = said["counts"]["act"]["n"] + said["counts"]["lean"]["n"]
    return {"actAndLean": of(both, len(rows)), "halfOrMore": both * 2 >= len(rows), "end": said["end"]["number"],
            "says": said["end"]["says"], "largest": said["largest"], "decides": "nothing here"}


def pilots_of(step):
    """What the report says of the pilots: every one, each gate, each repeat, and each package that was replaced."""
    kept, made = read_json(step.kept("pilot.json"))["pilots"], read_json(step.kept("sample.json"))
    return {
        "pilots": [{"pilot": one["pilot"], "state": one["state"], "P4": (one["P4"] or {}).get("verdict"),
                    "packages": [{"package": two["package"], "passed": two["passed"], "startedABuildByTheMutationTool":
                                  two["toolStartedABuild"]} for two in one["packages"]],
                    "rows": [{"package": two["package"], "rank": two["rank"], "runASecondTime": two["repeat"],
                              **({"compared": two["compared"]} if two["repeat"] else
                                 {gate: two[gate]["verdict"] for gate in ("P1", "P2", "P3")})} for two in one["rows"]],
                    "startsWithNoOutcome": one["startsWithNoOutcome"]} for one in kept],
        "ofTheSample": made["pilot"],
        "packagesReplaced": [one for one in step.locked["packages"]["primary"] if one not in made["packages"]]}


def decision_of(step, rows, second, said_at, forms_data, verdicts):
    """decision.json: all that "The two denominators", "What decides", "Beside the end" and "What is reported" ask of the
    counts."""
    packages, stopped = read_json(step.kept("sample.json"))["packages"], how_it_stopped(step, rows)
    not_passed = [name for name in DECIDING if verdicts[name]["verdict"] != PASS]
    end, listing = the_end(rows, not_passed), [row for row in rows if row["lists"]]
    receipts, timed = [row for row in rows if row["receipt"]], [row for row in rows if row["seconds"] is not None]
    act = [row for row in listing if answered(row, "do", "act")]
    return {
        "end": end, "decision": sentence(rows, end), "expectations": verdicts, "stopped": stopped,
        "table": table_of(rows),
        "byPackage": {one: table_of([row for row in rows if row["package"] == one]) for one in packages},
        "withoutPackage": {one: table_of([row for row in rows if row["package"] != one]) for one in packages},
        "withoutRowsWithAFlake": table_of([row for row in rows if row["second"] != "a flake"]),
        "outcomes": {name: of(number_of(rows, lambda row: row["outcome"] == name), len(rows)) for name in replay.OUTCOMES},
        "wrongYesOfAllReceiptsSorted": of(number_of(receipts, lambda row: answered(row, "wrong", "yes")), len(receipts)),
        "lookedAtForWhatIsWrong": of(number_of(receipts, lambda row: answered(row, "wrong", "yes", "no")), len(receipts)),
        "actAmongTheKByPackage": {one: of(number_of(act, lambda row: row["package"] == one), len(act)) for one in packages},
        "C5": judge_c5(rows, said_at), "Z5": judge_z5(rows, forms_data), "step3sRule": step3_rule(rows),
        "over446Seconds": of(number_of(timed, lambda row: row["seconds"] > replay.SLOW), len(timed)),
        "scriptsWithNoSeconds": of(len(rows) - len(timed), len(rows)),
        "nothingBuilt": {"rows": [row["row"] for row in rows if row["nothingBuilt"] is True],
                         "count": of(number_of(rows, lambda row: row["nothingBuilt"] is True), len(rows)),
                         "notKnown": [row["row"] for row in rows if row["nothingBuilt"] is None]},
        "reasonsOfO2ToO5": [{key: row[key] for key in ("row", "outcome", "reason")} for row in rows if row["outcome"] != "O1"],
        "startsWithNoOutcome": [{"row": row["row"], **one} for row in rows for one in (
            *row["startsWithNoOutcome"], *(second.get(row["row"]) or {}).get("startsWithNoOutcome", ()))],
        "leftOutByHeadAndBase": {one["package"]: one["leftOut"] for one in read_json(step.kept("candidates.json"))["packages"]},
        "pilot": pilots_of(step), "answersWithoutTheMarkInRead": [row["row"] for row in receipts if not (row["answer"] or {}).get("read")],
        "rows": [{key: value for key, value in row.items() if key != "startsWithNoOutcome"} for row in rows]}


# ------------------------------------------------------------------------------------------------- tallies.md

def render_table(head, table):
    """The template's table with its counts. head: its lines there, the braces still in them."""
    out = []
    for line in head:
        name = cells_of(line)[0]
        counts = iter([table[name]["ofN"], table[name]["ofK"]]) if name in table else None
        out.append(re.sub(r"\{n\} of \{[NK]\}", lambda _: share(next(counts)), line) if counts else line)
    return out


def plain_table(names, rows):
    return ["| " + " | ".join(names) + " |", "|" + "---|" * len(names),
            *("| " + " | ".join(str(one) for one in row) + " |" for row in rows)]


def render_tallies(step, decision):
    """tallies.md: the template's part "Tallies", filled, and below it what the rules ask for besides."""
    lines = template_lines(step, "## Tallies")
    table = [index for index, line in enumerate(lines) if line.startswith("|")]
    head, stopped, packages = [lines[index] for index in table], decision["stopped"], list(decision["byPackage"])
    outcomes, second = decision["outcomes"], decision["C5"]["secondRuns"]
    n, k = stopped["N"], stopped["K"]
    without = stopped["withoutTheLast"]
    values = [
        *(("package", one) for one in packages),
        ("at the tenth such receipt, or after all 48 rows", stopped["says"]), ("N", n), ("K", k), ("N", n),
        ("K-1", without["n"] if without else "-"), ("N-1", without["of"] if without else "-"),
        *(("n", outcomes[one]["n"]) for one in replay.OUTCOMES), ("N", n),
        ("n", decision["wrongYesOfAllReceiptsSorted"]["n"]), ("receipts", decision["wrongYesOfAllReceiptsSorted"]["of"]),
        *(("n", f"{share(decision['actAmongTheKByPackage'][one])} ({one})") for one in packages),
        *(("n", second[one]["n"]) for one in SECOND_VERDICTS), ("second runs", second["the same"]["of"]),
        ("pass, fail or unknown for each", ", ".join(f"{name} {one['verdict']}" for name, one in decision["expectations"].items())),
        ("1 to 6", decision["end"]["number"]),
        ("a flake seen in n rows, a disagreement in n, or neither", decision["C5"]["seen"]),
        ("pass, fail or unknown", decision["Z5"]["verdict"]), ("forms", ", ".join(decision["Z5"]["formsNotRead"]) or "none")]
    given = iter(values)

    def fill(found):
        brace, value = next(given)
        if " ".join(found.group(0)[1:-1].split()) != brace:
            raise Refused("the template's tallies are not what this file fills")
        return str(value)
    below = BRACES.sub(fill, "\n".join(lines[table[-1] + 1:])).split("\n")
    if next(given, None) is not None:
        raise Refused("the template's tallies are not what this file fills")
    at = next(index for index, line in enumerate(below) if line.startswith("The same table for each package"))
    each = [text for one in packages for text in ("", f"### {one}", "", *render_table(head, decision["byPackage"][one]))]
    out = [*lines[:table[0]], *render_table(head, decision["table"]), *below[:at + 1], *each, *below[at + 1:]]

    rows, flakes = decision["rows"], decision["C5"]["rows"]["a flake"]
    out += ["", "## Beside the template's tallies", "", decision["decision"], "",
            f"C5: {decision['C5']['says']}. The harness said it at: {', '.join(map(str, decision['C5']['saidByTheHarness'])) or 'no time'}. "
            f"When the owner was told is not known to the harness: whoever told the owner says it.", "",
            f"Z5: {decision['Z5']['says']}. Clear: {share(decision['Z5']['clear'])} receipts. Misleading: "
            f"{', '.join(decision['Z5']['misleading']) or 'none'}. Forms read: {share(decision['Z5']['formsRead'])}. Receipts whose "
            f"words were not read: {listed(decision['Z5']['receiptsNotRead'])}. Receipts whose form is not known: "
            f"{listed(decision['Z5']['receiptsWhoseFormIsNotKnown'])}.", "",
            f"Step 3's own rule over (a), for comparison, which decides nothing: act and lean together are "
            f"{share(decision['step3sRule']['actAndLean'])} rows; its end {decision['step3sRule']['end']}: "
            f"{decision['step3sRule']['says']}"
            + (f" ({', '.join(decision['step3sRule']['largest'])})" if decision["step3sRule"]["largest"] else "") + "."]
    out += ["", "### Without the rows that have a flake", "", f"Rows with a flake: {listed(flakes)}. The table above has them.", "",
            *render_table(head, decision["withoutRowsWithAFlake"])]
    for one in packages:
        out += ["", f"### Without {one}", "", *render_table(head, decision["withoutPackage"][one])]
    out += ["", "### Every row", "", *plain_table(
        ("Row", "Package", "Pull request", "Outcome", "Lists a change no test noticed", "Do", "Wrong", "Words", "Read", "Note",
         "Second run", "Seconds", "Nothing built"),
        [(row["row"], row["package"], "[{number}]({address})".format(**link_of(row)), row["outcome"],
          ("yes" if row["lists"] else "no") if row["receipt"] else "-",
          *((row["answer"] or {}).get(key, MISSING) if row["receipt"] else "-" for key in ("do", "wrong", "words")),
          ("yes" if (row["answer"] or {}).get("read") else "no") if row["receipt"] else "-",
          re.sub(r"(?<!\\)\|", r"\\|", (row["answer"] or {}).get("note") or "-"), row["second"] or "-", "-" if row["seconds"] is None else row["seconds"],
          {True: "yes", False: "no", None: "not known"}[row["nothingBuilt"]]) for row in rows])]

    def items(found):
        return found or ["- none"]
    built = decision["nothingBuilt"]
    out += ["", f"Scripts that took more than {replay.SLOW} seconds, without the second run: {share(decision['over446Seconds'])}; "
                f"rows with no seconds: {share(decision['scriptsWithNoSeconds'])}. Rows where nothing was built: {share(built['count'])}; "
                f"rows for which that is not known: {listed(built['notKnown'])}.",
            "", "### O2 to O5, with the reason", "",
            *items([f"- row {one['row']}, {one['outcome']}: {step3.cell(one['reason'])}" for one in decision["reasonsOfO2ToO5"]]),
            "", "### Second runs that are not the same", "",
            *items([f"- row {row['row']}, {row['second']}: {row['secondWhy']}" for row in rows
                    if row["second"] not in (None, "the same")]),
            "", "### Second runs that are the same", "",
            f"The bytes of the two outputs are the same too in {share(decision['C5']['theSameWithTheSameBytes'])} of them.", "",
            *items([f"- row {one['row']}, other bytes; fields that differ beside `result` and `tests`: "
                    f"{', '.join(one['otherFieldsThatDiffer'] or ()) or 'none'}" for one in decision["C5"]["theSameWithOtherBytes"]]),
            "", "### Starts with no outcome", "",
            *items([f"- row {one['row']}, {one['part']}, {one['started']}: {one['cause']}" for one in decision["startsWithNoOutcome"]]
                   + [f"- pilot {pilot['pilot']}, its row {one['pilot']}, {one['part']}, {one['started']}: {one['cause']}"
                      for pilot in decision["pilot"]["pilots"] for one in pilot["startsWithNoOutcome"]]),
            "", "### Left out by head and base", "",
            *[f"- {name}: " + ", ".join(f"{count} {reason}" for reason, count in counts.items())
              for name, counts in decision["leftOutByHeadAndBase"].items()],
            "", "### The pilots", "",
            *[f"- pilot {one['pilot']}: {one['state']}, P4 {one['P4']}; " + (", ".join(
                f"{two['package']} {'passes' if two['passed'] else 'fails'}" for two in one["packages"]) or "no package judged")
              for one in decision["pilot"]["pilots"]],
            f"- packages replaced: {', '.join(decision['pilot']['packagesReplaced']) or 'none'}",
            "", "### What must hold", "",
            *[f"- {name}, {one['verdict']}: {step3.cell(one['seen'])}" for name, one in decision["expectations"].items()]]
    return "\n".join(out) + "\n"


def tally(step):
    need_answers(step)
    rows, data = replay.full_rows(step), read_json(step.step / "sort.json")
    if not rows:
        raise Refused("no row is kept")
    second, said_at = replay.kept_second_runs(step), read_json(step.step / "runs/c5.json")["saidByTheHarness"]
    forms_data, filled_forms = read_json(step.step / "forms.json"), step.step / "sheet-forms.md"
    if forms_data is not None and (not filled_forms.is_file() or read_forms(step, rows, data, filled_forms.read_text())[0] != forms_data):
        raise Refused("forms.json is not what sheet-forms.md says: `forms-answers` reads it")
    decision = decision_of(step, facts(rows, data, second), second, said_at, forms_data,
                           judge(step, rewriting=("decision.json", "tallies.md")))
    write_kept(step, {"decision.json": dump(decision), "tallies.md": render_tallies(step, decision)})
    print(decision["decision"])
    print(", ".join(f"{name} {one['verdict']}" for name, one in decision["expectations"].items()) + ".")
    print(f"C5: {decision['C5']['seen']}; {decision['C5']['says']}. Z5: {decision['Z5']['verdict']}; forms not read: "
          f"{', '.join(decision['Z5']['formsNotRead']) or 'none'}.")
    return 0


# ------------------------------------------------------------------------------------------------- what must hold

def weighed(fails, unknowns, good):
    """(verdict, what was seen): a fail before an unknown, and pass where there is neither."""
    if fails or unknowns:
        return (FAIL if fails else UNKNOWN), "; ".join([*fails, *unknowns])
    return PASS, good


def judge_t1(step):
    try:
        candidates = replay.read_candidates(step)
        missing = replay.missing_commits(step, candidates)
    except Refused as why:
        return UNKNOWN, str(why)
    fails, unknowns = [], []
    if missing:
        unknowns.append("the rule could not be applied again: commits that candidates.json names are not in the clones here")
    else:
        with contextlib.redirect_stdout(io.StringIO()):
            same = replay.candidates_check(step) == 0
        if not same:
            fails.append("the rule applied again does not give the kept files")
    if not replay.sample_as_made(step):
        fails.append("sample.json is not what candidates.json and pilot.json give")
    if git(step, step.root, "rev-parse", "--is-shallow-repository").stdout.strip() != "false":
        return weighed(fails, [*unknowns, "the history here is not whole"], "")
    made, rows = changed_by(step, "sample.json"), changed_by(step, "rows")
    if not made:
        (fails if rows else unknowns).append("sample.json is in no commit" + (", and rows are" if rows else ""))
    elif len(made) > 1 or replay.committed_problem(step, ("sample.json",)):
        fails.append("sample.json was changed after the commit that added it")
    if made and not rows:
        unknowns.append("no commit holds a row")
    elif made and not all(comes_before(step, made[0], one) for one in rows):
        fails.append("a row was committed with or before sample.json")
    return weighed(fails, unknowns, "the rule applied again with no network gives the kept files, byte for byte; sample.json is in "
                   f"commit {made[0][:9] if made else ''}, which no later one changes, and the first that holds a row, "
                   f"{rows[0][:9] if rows else ''}, comes after it")


def starts_problems(starts, rows, seconds):
    """Where the record of every start does not agree with what the rows and the second runs came to: a part that has an
    outcome has it in its last start and in no other, one with none has three starts without, and none has more than three;
    in the order of the rows; and there is no start of anything else."""
    wanted = {}
    for row, record, _ in rows:
        wanted[row["row"], replay.PART_CHECKS] = None if record["outcome"] == "O5" else record["outcome"]
        if row["row"] in seconds:
            second = seconds[row["row"]]
            wanted[row["row"], replay.PART_SECOND] = second["verdict"] if second["state"] == "made" else None
    order = {part: number for number, part in enumerate(wanted)}
    found = [(one.get("row"), one.get("part")) for one in starts]
    if set(found) != set(wanted) or [order[one] for one in found] != sorted(order[one] for one in found):
        return ["the starts that are recorded are not those of these rows, in their order"]
    problems = []
    for (number, part), outcome in wanted.items():
        came_to = [one["outcome"] for one in starts if (one["row"], one["part"]) == (number, part)]
        if len(came_to) > replay.STARTS or came_to != [None] * (len(came_to) - 1) + [outcome] or outcome is None and \
                len(came_to) != replay.STARTS:
            problems.append(f"row {number}, {part}: what its starts came to is not its outcome")
    return problems


def judge_t2(step):
    whole = len(read_json(step.kept("sample.json"))["rows"])
    if not (step.step / replay.MANIFEST).is_file():
        return UNKNOWN, "what was held back is not kept yet, and the outcomes are in it"
    try:
        rows, seconds = replay.full_rows(step), replay.kept_second_runs(step)
    except Refused as why:
        return FAIL, why.detail or str(why)
    if not rows:
        return UNKNOWN, "no row is kept"
    starts, fails, unknowns, k, stops_at, last = read_json(step.step / "runs/starts.json"), [], [], 0, None, None
    n, set_back = len(rows), 0
    strange = {path.name for path in (step.step / "rows").iterdir() if not replay.is_nothing(path.name)} - {folder.name for _, _, folder in rows}
    if strange:
        fails.append(f"rows/ holds what is no row of the sample: {', '.join(sorted(strange))}")
    for row, record, folder in rows:
        number, outcome = row["row"], record["outcome"]
        if record["receipt"]:
            try:
                ran_out, count = replay.read_receipt(folder)
            except replay.Unread:
                unknowns.append(f"row {number}: what its receipt.json lists cannot be read")
                continue
            if outcome != ("O2" if ran_out else "O1") or record["scriptStatus"] != 0 or record["endedAtLimit"] is not False:
                fails.append(f"row {number}: its outcome is not what its receipt and its script give")
            if record["listsUnnoticed"] is not (count >= 1) or record["countedForTheStop"] != count:
                fails.append(f"row {number}: what was counted for the stop is not what its receipt.json lists")
            k += count >= 1
        elif {"O3": record["endedAtLimit"] is not True,
              "O4": record["endedAtLimit"] is not False or not step3.whole_number(record["scriptStatus"])
              or record["reason"] != step3.status_reason(record["scriptStatus"], record["scriptLastLine"]),
              "O5": len(record.get("causes") or ()) != replay.STARTS}[outcome]:
            fails.append(f"row {number}: its outcome is not what how its script ended gives")
        started = step3.parse_time(record["scriptStarted"])
        if (started is None) is not (outcome == "O5"):
            fails.append(f"row {number}: it does not say when its script started" if started is None else
                         f"row {number}: a script started, and its outcome is that none ended")
        if started is not None:
            set_back += last is not None and started <= last
            last = started
        rule = None if outcome == "O5" else step3.second_run_rule(read_json(folder / "fail-before.json"))
        if record["secondFailBeforeRule"] != rule:
            fails.append(f"row {number}: whether fail-before runs a second time is not what the rule gives of its first output")
        failed = [replay.failed_of(starts, row, part) for part in (replay.PART_CHECKS, replay.PART_SECOND)]
        causes = [[one["cause"] for one in part] for part in failed]
        second = seconds.get(number, {"startsWithNoOutcome": failed[1], "state": "made"})
        if record["startsWithNoOutcome"] != failed[0] or outcome == "O5" and record["causes"] != causes[0] or (
                second["startsWithNoOutcome"] != failed[1] or second["state"] == "failed" and second.get("causes") != causes[1]):
            fails.append(f"row {number}: the starts with no outcome that it names are not those of runs/starts.json")
        if stops_at is None and (k == step.stop_at or number == whole):
            stops_at = number
    fails += starts_problems(starts, rows, seconds)
    if not unknowns and stops_at != n:
        fails.append(f"{n} rows are kept, and the rule stops " + (f"at row {stops_at}" if stops_at else "at none of them"))
    stop, how = read_json(step.step / replay.STOP), read_json(step.step / replay.STOPPED_HOW)
    if stop != {"rows": n} or (how or {}).get("rows") != n or how.get("receiptsThatListAChange") != k and not unknowns:
        fails.append("the record of the stop does not say that the run stopped there")
    return weighed(fails, unknowns, f"rows 1 to {n} of {whole}, each with one outcome, and the stop is the rule's: {k} of {n} list a "
                                    f"change no test noticed, by their receipt.json; the {len(starts)} starts that are recorded "
                                    f"came to these outcomes, in the order of the rows, and fail-before ran again for the {len(seconds)} "
                                    f"rows the rule gives" + (f"; by the machine's clock {set_back} of the rows began before the one above, "
                                                              f"which is a clock that was set back" if set_back else ""))


def programs_seen(step, rows, name):
    """(fails, unknowns, the first digits of its checksum) for one of the two programs, by the record of each row and of each
    second run, that of `setup` and that of the pilot."""
    setup, made = read_json(step.step / "runs/setup.json"), read_json(step.kept("sample.json"))
    pilot = next((one for one in read_json(step.kept("pilot.json"))["pilots"] if one["pilot"] == made["pilot"]), None)
    records = [("runs/setup.json", (setup or {}).get("programs")), ("the pilot", ((pilot or {}).get("setup") or {}).get("programs")),
               *((f"row {row['row']}", record.get("programs")) for row, record, _ in rows),
               *((f"the second run of row {number}", one.get("programs")) for number, one in replay.kept_second_runs(step).items()
                 if one["state"] == "made")]
    unknowns = [f"{where} has no record of the two programs" for where, one in records if not isinstance(one, dict)
                or not all(step3.SHA256.fullmatch(str((one.get(key) or {}).get("sha256"))) for key in ("telltale", "swiftMutator"))]
    records = [(where, one) for where, one in records if isinstance(one, dict) and all(one.get(key) for key in ("telltale", "swiftMutator"))]
    fails = []
    if any(len({one[key].get("sha256") for _, one in records}) > 1 for key in ("telltale", "swiftMutator")):
        fails.append("the two checksums are not the same in every row, in every second run, in `setup` and in the pilot")
    commit = {"telltale": step.frozen, "swiftMutator": step.pinned}[name]
    if any(one[name].get("commit") != commit for _, one in records):
        fails.append(f"{name} is not from the commit that lock.json names")
    if any(set(one[name].get("trackedFilesThatDiffer") or ()) - {"Package.resolved"} for _, one in records):
        fails.append(f"tracked files of {name}'s checkout differed from its commit")
    return fails, unknowns, str(records[0][1][name].get("sha256"))[:12] if records else ""


def judge_t3(step):
    rows = replay.full_rows(step)
    if not rows:
        return UNKNOWN, "no row is kept"
    fails, unknowns, digest = programs_seen(step, rows, "telltale")
    if not in_history(step, step.frozen):
        return weighed(fails, [*unknowns, "the frozen commit is not in this history"], "")
    lock = changed_by(step, "lock.json")
    places = {"the lock": lock[-1] if lock else None} | {commit: commit for commit in sorted({str(record.get("head")) for _, record, _ in rows})}
    for where, commit in places.items():
        if not in_history(step, commit):
            unknowns.append(f"{where if where == 'the lock' else 'the commit a row was run at'} is not in this history")
        elif git(step, step.root, "diff", "--name-only", "--no-renames", step.frozen, commit, "--", *replay.FROZEN_PATHS).stdout.strip():
            fails.append(f"the frozen paths differ at {'the lock' if where == 'the lock' else 'the commit a row was run at'}")
    problem = replay.frozen_problem(step)
    if problem:
        fails.append(problem)
    if (read_json(step.step / replay.STOPPED_HOW) or {}).get("frozenAtTheEnd") is not True:
        unknowns.append(f"{replay.STOPPED_HOW} does not say that the tool was the frozen one at the end")
    return weighed(fails, unknowns, f"nothing under the {len(replay.FROZEN_PATHS)} frozen paths differs from {step.frozen[:9]} at the lock, "
                   f"at the {len(places) - 1} commit{'' if len(places) == 2 else 's'} the rows were run at, at HEAD and in the working "
                   f"tree; telltale has SHA-256 {digest} in {len(rows)} of {len(rows)} rows, every second run, the setup and the pilot")


def judge_t4(step):
    rows = replay.full_rows(step)
    if not rows:
        return UNKNOWN, "no row is kept"
    fails, unknowns, digest = programs_seen(step, rows, "swiftMutator")
    return weighed(fails, unknowns, f"the mutation tool is in a checkout at {step.pinned[:9]} and has SHA-256 {digest} in {len(rows)} of "
                                    f"{len(rows)} rows, every second run, the setup and the pilot")


def judge_t5(step):
    rows, setup = replay.full_rows(step), read_json(step.step / "runs/setup.json")
    if not rows or not isinstance(setup, dict):
        return UNKNOWN, "no row is kept, or the record of the setup is not"
    wanted, fails, unknowns = replay.machine_of(setup), set(), set()
    seconds = [one for one in replay.kept_second_runs(step).values() if one["state"] == "made"]
    for record in [*(record for _, record, _ in rows), *seconds]:
        one, number = record.get("machine"), record["row"]
        if not isinstance(one, dict) or not one.get("token") or not one.get("swift"):
            unknowns.add(f"row {number} does not record its machine and its Swift")
        elif (one["token"], one["swift"]) != (wanted["token"], wanted["swift"]):
            fails.add(f"row {number} was run on another machine or with another Swift than the setup's")
        elif one.get("macOS") != wanted["macOS"]:
            unknowns.add(f"row {number} was run with another macOS than the setup's, and the rule does not say whether that is one machine")
    if setup["swift"]["version"] != step.swift:
        fails.add(f"the Swift is not {step.swift}")
    return weighed(sorted(fails), sorted(unknowns), f"{len(rows)} of {len(rows)} rows and {len(seconds)} second runs were made on one "
                                                    f"machine, by its token, with "
                                                    f"{wanted['swift']} and macOS {wanted['macOS']['version']}")


# Keys the tool's own outputs have: the names of a program and of a part that was timed.
NAMES_LET_THROUGH = {("mutants.json", "$.tool"), ("receipt.sarif", "$.runs[].tool.driver"), ("fail-before-times.json", "$.parts[]")}


def keys_of_a_person(name, text):
    try:
        data = json.loads(text)
    except ValueError:
        return []
    found = []
    for field, key in step3.strings_with_fields(data):
        if field.endswith(" (a key)") and "(as JSON)" not in field and key.lower() in step3.FORBIDDEN_KEYS:
            where = re.sub(r"\[\d+\]", "[]", field.removesuffix(" (a key)"))
            if not (key == "name" and (Path(name).name, where) in NAMES_LET_THROUGH):
                found.append((name, where, f"a key \"{key}\""))
    return found


def judge_privacy(step):
    """(fails, unknowns, who stated it and when) of privacy.json: that somebody read through what is kept, since no scan finds
    a person named in running text. It is committed after the rest is, which it is of."""
    stated = read_json(step.step / "privacy.json")
    if stated is None:
        return [], ["whether a person or something private stands in running text is not stated: there is no privacy.json"], ""
    found = [stated.get(key) for key in ("keptFilesReadThrough", "personFound", "otherPrivateFound")] if isinstance(stated, dict) else []
    if True in found[1:]:
        return ["as stated in privacy.json, a person or something private was found in what is kept"], [], ""
    if found != [True, False, False] or not re.fullmatch(r"\d{4}-\d\d-\d\d", str(stated.get("date"))) or not stated.get("statedBy"):
        return [], ["privacy.json does not say, in its form, that the kept files were read through and what was found"], ""
    made = changed_by(step, "privacy.json")
    if replay.committed_problem(step, ("privacy.json",)) or committed(step, replay.MANIFEST, made[-1]) is None:
        return [], ["privacy.json is not committed as it is, or was before all of what is kept was there"], ""
    return [], [], f"{stated['statedBy']} on {stated['date']}"


def judge_t6(step, rewriting=(), about=None):
    """about: files that are to be written, {name: text}, in place of those that are there."""
    listed_files = [one for which in ("--cached", "--others") for one in git(
        step, step.step, "ls-files", which, "--exclude-standard", "-z", "--", ".").stdout.split("\0")
        if one and (which == "--cached" or not replay.is_nothing(one))]
    patterns, public = replay.scan_patterns(step)[0], PublicPaths(step)
    texts, hits, unsure, aside = dict(about or {}), [], [], {*replay.SOURCE_FILES, *CODE}
    for name in sorted(set(listed_files) - aside - set(rewriting) - set(texts)):
        path = step.step / name
        if not path.is_file() or path.is_symlink():
            if path.is_symlink():
                hits.append((name, "the file", "a link"))
            continue
        try:
            texts[name] = path.read_bytes().decode()
        except UnicodeDecodeError:
            hits.append((name, "the file", "text that is not UTF-8"))
    for name, text in texts.items():
        found, needs_clones = scanned(name, text, patterns, public)
        (unsure if needs_clones else hits).extend(found)
        if name.endswith((".json", ".sarif")):
            hits += keys_of_a_person(name, text)
    fails, unknowns, by = judge_privacy(step)
    return weighed([*([f"what may not be kept: {told(hits)}"] if hits else []), *fails],
                   [*([f"paths that can be told from a public file's only with the clones: {told(unsure)}"] if unsure else []), *unknowns],
                   f"{len(texts)} files hold no path of this machine, address, name of a machine or token, and no key of a title or a "
                   f"person; the {len(aside)} files that were written before any row are aside; and, as stated by {by}, the kept "
                   f"files were read through and hold no person and nothing else that is private")


AFTER_THE_ANSWERS = ("sheet-forms.md", "forms", "forms.json", "tallies.md", "decision.json")
OF_THE_RUN = ("rows", "runs", "second-runs")
SHOWN_BEFORE = re.compile(r"rows/\d\d/(receipt\.md|row\.json)|runs/(stop|held-back)\.json")


def too_much(step, commit):
    """The files of the run in a commit that hold more than what may be there before the answers."""
    names = git(step, step.step, "ls-tree", "-r", "--name-only", "-z", commit, "--", *OF_THE_RUN).stdout.split("\0")
    found = []
    for name in filter(None, names):
        fine = SHOWN_BEFORE.fullmatch(name) is not None
        if fine and name.endswith(".json"):
            try:
                data = json.loads(committed(step, name, commit))
            except ValueError:
                data = None
            fine = replay.says_no_more(data) if name.startswith("rows/") else isinstance(data, dict) and set(data) == {
                "rows" if name == replay.STOP else "sha256"}
        if not fine:
            found.append(name)
    return found


def judge_t7(step):
    sheets, sorts = changed_by(step, "sheet.md"), changed_by(step, "sort.json")
    if not sheets or not sorts:
        return (FAIL if sorts else UNKNOWN), f"{'sheet.md' if not sheets else 'sort.json'} is in no commit"
    fails = []
    if committed(step, "sheet.md", sheets[0]) != render_sheet(step, replay.kept_rows(step)).encode():
        fails.append("sheet.md as it was first committed is not what `sheet` makes")
    early = [name for name in AFTER_THE_ANSWERS if not all(comes_before(step, sorts[0], one) for one in changed_by(step, name))]
    if early:
        fails.append(f"committed with or before the answers: {', '.join(early)}")
    before = {sorts[0], *(one for name in OF_THE_RUN for one in changed_by(step, name) if not comes_before(step, sorts[0], one))}
    more = sorted({name for commit in before for name in too_much(step, commit)})
    if more:
        fails.append(f"committed with or before the answers, and says more than may be known then: {', '.join(more[:10])}")
    changed = sorted({name for commit in before for name in git(
        step, step.step, "diff", "--name-only", "--no-renames", "--diff-filter=a", "--relative", commit, "--", *OF_THE_RUN).stdout.split()})
    if changed:
        fails.append(f"changed since the owner was given it: {', '.join(changed[:10])}")
    return weighed(fails, [], f"sheet.md, as commit {sheets[0][:9]} first has it, is the template with each row's number, package, "
                              f"link and receipt or reason, and nothing else; no commit up to that of the answers, {sorts[0][:9]}, has "
                              f"of the run more than each row's receipt.md and row.json, the number of rows and the SHA-256 of what "
                              f"was held back, and that has not changed; the forms and the tallies are in none of them")


def judge_t8(step):
    sorts = changed_by(step, "sort.json")
    if not sorts:
        return UNKNOWN, "sort.json is in no commit"
    rows, data = replay.kept_rows(step), read_json(step.step / "sort.json")
    fails, unknowns = [], []
    if len(sorts) > 1 or not answers_committed(step):
        fails.append("sort.json was changed after the commit that added it")
    try:
        if sheet_says(step, rows, sorts[0]) != data or sheet_says(step, rows) != data:
            fails.append("sort.json is not what the committed sheet.md says")
    except Refused as why:
        fails.append(str(why))
    receipts = [row["row"] for row, record, _ in rows if record["receipt"]]
    given = {one["row"]: {"receipt": True, "answer": one} for one in (data or {}).get("answers", [])}
    lacking = [number for number in receipts if number not in given or lacks(given[number])]
    if lacking:
        fails.append(f"{len(lacking)} of {len(receipts)} receipts do not have the three answers in full: rows {listed(lacking)}")
    text = committed(step, "statement.json", sorts[0])
    try:
        stated = json.loads(text) if text is not None else None
    except ValueError:
        stated = None
    said = stated.get("modelReadReceiptOrOutputBeforeTheAnswers") if isinstance(stated, dict) else None
    if said is True:
        fails.append("as stated in statement.json, a model read a receipt or an output before the answers were committed")
    elif text is None:
        unknowns.append("that no model read a receipt before is not stated: the commit of the answers has no statement.json")
    elif said is not False or not re.fullmatch(r"\d{4}-\d\d-\d\d", str(stated.get("date"))) or not stated.get("statedBy"):
        unknowns.append("statement.json does not say, in its form, whether a model read a receipt before")
    if replay.committed_problem(step, ("statement.json",)) and text is not None:
        unknowns.append("statement.json is not as it was committed")
    return weighed(fails, unknowns, f"{len(receipts)} of {len(receipts)} receipts have the three answers, sort.json is what sheet.md says "
                                    f"and is in commit {sorts[0][:9]}, which no later one changes; and, as stated by "
                                    f"{(stated or {}).get('statedBy')} on {(stated or {}).get('date')}, no model read a receipt or an "
                                    f"output before")


ENTRY = re.compile(r"## (Departure|Left open), (\d{4}-\d\d-\d\d)")
INTRODUCTION = 10                # lines that are not blank


def read_addenda(text):
    """(the entries [(kind, date)], whether anything else is in it)."""
    lines, entries, other, body, introduction = text.split("\n"), [], False, True, 0
    for line in lines:
        found = ENTRY.fullmatch(line.rstrip())
        if found:
            other = other or not body
            entries.append(found.groups())
            body = False
        elif line.strip():
            heading = re.match(r"#{1,6}\s", line) is not None
            if entries:
                other = other or heading
                body = True
            else:
                introduction += 1
                other = other or heading and introduction > 1
    return entries, other or not body or introduction > INTRODUCTION


def judge_t9(step):
    path = step.step / "ADDENDA.md"
    before = [text.decode(errors="replace") for commit in changed_by(step, "ADDENDA.md")
              if (text := committed(step, "ADDENDA.md", commit)) is not None]
    now_there = path.read_text() if path.is_file() else None
    if now_there is None and not before:
        return PASS, "none is written down: ADDENDA.md is not there"
    entries = {entry for text in (*before, now_there or "") for entry in read_addenda(text)[0]}
    departures, left_open = (sorted(date for kind, date in entries if kind == one) for one in ("Departure", "Left open"))
    unknowns = [f"left open by the rules: {', '.join(left_open)}"] if left_open else []
    if now_there is None:
        unknowns.append("ADDENDA.md was committed and is not there")
    elif read_addenda(now_there)[1]:
        unknowns.append("ADDENDA.md holds more than a short introduction and entries of its two kinds, each with its reason")
    elif not entries:
        unknowns.append("ADDENDA.md is there and has no entry")
    return weighed([f"departures from a rule: {', '.join(departures)}"] if departures else [], unknowns, "")


def judge_t10(step):
    made = read_json(step.kept("sample.json"))
    kept = read_json(step.kept("pilot.json"))["pilots"]
    pilot = next(one for one in kept if one["pilot"] == made["pilot"])
    fails, unknowns = [], []
    try:
        tested = replay.run_p4(step, step.work / "check")
        cases = " of ".join(map(str, tested["cases"] or ())) or "no count of cases"
        if tested["verdict"] != PASS:
            fails.append(f"the self-test does not pass here: {cases}")
    except replay.CannotGoOn as why:
        cases = ""
        unknowns.append(str(why))
    if (pilot["P4"] or {}).get("verdict") != PASS:
        fails.append("P4 of the sample's pilot did not pass")
    tests = read_json(step.step / "runs/harness-tests.json")
    good = {pilot["harness"], *(one["harness"] for one in tests or () if one["verdict"] == PASS)}
    others = {record["harness"] for _, record, _ in replay.full_rows(step)}
    if others - good:
        fails.append("rows were run with a harness that is neither the pilot's nor one that passed its test before them")
    reviews = read_json(step.step / "reviews.json")
    form = {"date": str, "commit": str, "findings": int, "answered": int, "beforeThePilot": bool}
    if not isinstance(reviews, list) or not reviews or any(not isinstance(one, dict) or any(
            not isinstance(one.get(key), kind) or kind is int and isinstance(one[key], bool) for key, kind in form.items()) for one in reviews):
        unknowns.append("reviews.json is not there in its form, so what was reviewed is not known")
        reviews = []
    before = []
    for one in reviews:
        if not in_history(step, one["commit"]):
            unknowns.append(f"the commit reviewed on {one['date']} is not in this history")
        elif one["beforeThePilot"]:
            head = kept[0]["head"]
            if one["commit"] != head and not comes_before(step, one["commit"], head):
                fails.append(f"the review of {one['date']} is said to be before the pilot, and its commit is not before the pilot's")
            elif any(committed(step, name, one["commit"]) is None for name in CODE):
                fails.append(f"the commit reviewed on {one['date']} does not have both parts of the harness")
            else:
                before.append(one)
        if one["answered"] != one["findings"]:
            fails.append(f"the review of {one['date']}: {one['answered']} of {one['findings']} findings are answered")
    if reviews and not before and not fails and not unknowns:
        fails.append("no review was before the pilot")
    return weighed(fails, unknowns, f"the self-test of both parts passes here, {cases} cases, and passed in the pilot; {len(before)} of "
                                    f"{len(reviews)} reviews were before the pilot, by the history, and all "
                                    f"{sum(one['findings'] for one in reviews)} findings are answered, as stated")


JUDGES = {"T1": judge_t1, "T2": judge_t2, "T3": judge_t3, "T4": judge_t4, "T5": judge_t5, "T6": judge_t6, "T7": judge_t7, "T8": judge_t8,
          "T9": judge_t9, "T10": judge_t10}


def judge(step, names=NAMES, rewriting=()):
    """{T: {"verdict", "seen"}}. What cannot be looked at is unknown. rewriting: the files T6 does not read, since they
    are about to be written again; what is written in their place goes through the same scan."""
    verdicts, patterns = {}, replay.scan_patterns(step)[0]
    for name in names:
        try:
            verdict, seen = judge_t6(step, rewriting) if name == "T6" else JUDGES[name](step)
        except Refused as why:
            verdict, seen = UNKNOWN, f"it could not be looked at: {why.detail or why}"
        except Exception as why:            # what it says is for this machine alone
            replay.note_error(step, f"{name}: {type(why).__name__}: {why}")
            verdict, seen = UNKNOWN, "it could not be looked at"
        if replay.private_hits(seen, "", patterns):
            seen = step3.NOT_WRITTEN
        verdicts[name] = {"verdict": verdict, "seen": seen}
    return verdicts


def check(step):
    need_answers(step)
    verdicts = judge(step, rewriting=("runs/check.json",))
    verdict, seen = judge_t6(step, about={"runs/check.json": dump(verdicts)})
    verdicts["T6"] = {"verdict": verdict, "seen": seen}
    write_kept(step, {"runs/check.json": dump(verdicts)})
    for name, one in verdicts.items():
        print(f"{name}: {one['verdict']}: {one['seen']}")
    passed = sum(one["verdict"] == PASS for one in verdicts.values())
    print(f"{passed} of {len(verdicts)} pass. T10 does not decide.")
    return 0 if passed == len(verdicts) else 1


# ------------------------------------------------------------------------------------------------- self-test

ROOT = replay.ROOT
case, said_by, quiet_git = replay.case, replay.said_by, replay.quiet_git
OUTPUTS = ("mutants/sorted-otherwise/mutants.json", "mutants/unchanged-line/mutants.json", *(
    f"receipt/{name}/{file}" for name in ("mixed-line", "p3-source", "p3-comment-only", "p3-tests-only", "over-the-limit",
                                          "fail-before-alone-tests-notice") for file in replay.RECEIPT_FILES))
STAND_IN = r'''#!@PYTHON@
import importlib.util, sys
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("sort_stand_in", "@SORT@")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
sys.exit(module.stand_in_telltale(sys.argv[1:]))
'''
MADE_UP_LEADS = {
    SOME_UNNOTICED: "**No test noticed {n} of the 3 small changes listed, on 1 of the 4 changed lines counted in Swift source files:**",
    NONE_UNNOTICED: "**A test caught 3 of the 3 small changes listed for 1 of the 4 changed lines counted in Swift source files.**",
    NOT_DETERMINED: "**None of the 3 small changes listed gave an answer:** they are not determinable, on 1 of the 4 changed lines "
                    "counted in Swift source files.",
    NONE_LISTED: "**No small change was listed on any of the 4 changed lines counted in Swift source files, so nothing is said here of "
                 "whether a test would notice one.** Not counted: lines that were only removed, and files that are not Swift.",
    COMMENTS: "**Each of the 4 changed lines counted in Swift source files is blank or starts with `//`, so no small change was listed, "
              "and nothing is said here of whether a test would\nnotice one.** Not counted: lines that were only removed, and files that "
              "are not Swift.",
    NO_LINE: "No line was added or changed in a Swift file of a library, executable or macro target, so there was no line to try a small "
             "change on, and this check\nsays nothing of the change. Not counted: lines that were only removed, and files that are not Swift.",
    NOT_JUDGED: f"**No small change to a changed line was judged.** `{replay.OVER}`",
}


def made_up_receipt(form, unnoticed=1, fail_before=None):
    """(receipt.md, receipt.json) of a form, made up in the tool's words."""
    survived = unnoticed if form == SOME_UNNOTICED else 0
    total = 3 if form in (SOME_UNNOTICED, NONE_UNNOTICED, NOT_DETERMINED) else 0
    each = {"judged": form != NOT_JUDGED, "lines": {"changed": 0 if form == NO_LINE else 4, "withMutants": 1 if total else 0,
                                                    "blankOrComment": 4 if form == COMMENTS else 1 if form != NO_LINE else 0},
            "mutants": {"total": total, "survived": survived, "notReached": 0,
                        "killed": 0 if form == NOT_DETERMINED else total - survived, "notDeterminable": 0},
            "unnoticed": [{"path": "Sources/A/a.swift", "line": 1}] if survived else []}
    if form == NOT_JUDGED:
        each["reason"] = replay.OVER
    return (f"# Receipt for `a`, against `b`\n\n{MADE_UP_LEADS[form].format(n=survived)}\n\nNo test arguments were given.\n",
            {"schema": "telltale.receipt/2", "withoutTheChange": fail_before or {"result": "noTestNotices"}, "withEachLineChanged": each})


def stand_in_telltale(arguments):
    """What the stand-in for telltale does of `receipt --mutants`: the form of the two outputs that are kept."""
    given = dict(zip(arguments[1::2], arguments[2::2]))
    total = json.loads(Path(given["--mutants"]).read_text())["counts"]["mutants"]["total"]
    folder = Path(given["--out-dir"])
    folder.mkdir()
    markdown, receipt = made_up_receipt(NOT_DETERMINED if total else NONE_LISTED)
    for name, text in zip(replay.RECEIPT_FILES, (markdown, dump(receipt), "{}\n")):
        (folder / name).write_text(text)
    print(markdown)
    return 0


def form_cases():
    """How a form is recognised, held to the tool: its source, its own unit tests, and every receipt that is kept."""
    source = re.sub(r'"\s*\n\s*\+ "', "", (ROOT / "Sources/TelltaleCore/Receipt.swift").read_text())

    def in_source(words):
        return re.search(r"[^\n]*?".join(re.escape(piece) for piece in words.split("…")), source) is not None
    tests = (ROOT / "Tests/TelltaleCoreTests/ReceiptTests.swift").read_text().split("static let forms: [Form] = [")[1].split("\n  ]\n")[0]
    found = re.findall(r'Form\(\s*testDescription: "([^"]+)".*?lead: (?:"""\n(.*?)\n\s*"""|"((?:[^"\\]|\\.)*)")', tests, re.S)
    starts = (("some unnoticed", SOME_UNNOTICED), ("each caught", NONE_UNNOTICED), ("some caught", NONE_UNNOTICED),
              ("changes listed, and lines", NONE_UNNOTICED), ("listed, and none determinable", NOT_DETERMINED),
              ("none listed for lines of code", NONE_LISTED), ("none listed for comments", COMMENTS), ("one line of a comment", COMMENTS),
              ("no line", NO_LINE), ("nothing judged", NOT_JUDGED), ("not run", NOT_RUN))
    by_test = {name: (form_by_words("# Receipt for `c`, against `b`\n\n" + (block or line)),
                      next((form for start, form in starts if name.startswith(start)), "no form is named for it"))
               for name, block, line in found}
    kept = {folder.name: form_of(folder) for folder in (ROOT / "regression/expected/receipt").iterdir()}
    markdown, receipt = made_up_receipt(COMMENTS)
    other = made_up_receipt(NONE_LISTED)[1]
    each = receipt["withEachLineChanged"]
    old = [(replay.read_receipt(folder)[1], (read_json(folder / "row.json")["withEachLineChanged"] or {}).get("unnoticed"))
           for folder in sorted((ROOT / "experiments/phase4-step3/rows").iterdir()) if (folder / "receipt.json").is_file()]
    return [
        case("the words of each form are in Receipt.swift", [words for _, _, all_words in FORM_WORDS for words in all_words
                                                            if not in_source(words)], []),
        case("each form of the tool's own unit tests is recognised by its first words, and all eight are among them",
             (len(by_test), {name: one for name, one in by_test.items() if one[0] != one[1]}, {one for one, _ in by_test.values()}),
             (tests.count("testDescription:"), {}, set(FORMS))),
        case("each receipt under regression/expected/receipt/ has the form it was made for, by its words and its counts", kept, {
            "fail-before-alone-does-not-build": NOT_RUN, "fail-before-alone-no-test-notices": NOT_RUN, "fail-before-alone-not-determinable":
            NOT_RUN, "fail-before-alone-tests-notice": NOT_RUN, "fixture": SOME_UNNOTICED, "mixed-line": SOME_UNNOTICED, "no-time-left":
            NOT_JUDGED, "over-the-limit": NOT_JUDGED, "p3-comment-only": COMMENTS, "p3-source": NONE_UNNOTICED, "p3-tests-only": NO_LINE,
            "p3-text-only": NO_LINE, "removed-calls": SOME_UNNOTICED}),
        case("each made-up receipt has its form, one change listed and one line among them",
             [(form_by_words(made_up_receipt(form)[0]), form_by_counts(made_up_receipt(form)[1])) for form in MADE_UP_LEADS],
             [(form, form) for form in MADE_UP_LEADS]),
        case("words that do not begin the receipt, no title, another schema, a count that is none: no form",
             (form_by_words(markdown.replace("**Each", "So: **Each")), form_by_words(markdown.split("\n", 2)[2]),
              form_by_counts({**receipt, "schema": "telltale.receipt/3"}), form_by_counts({**other, "withEachLineChanged": {
                  **each, "mutants": {**each["mutants"], "killed": None}}}), form_by_counts({**receipt, "withEachLineChanged": {}})),
             (None,) * 5),
        case("what no test noticed is read of the 22 receipts step 3 kept as step 3 read it", (len(old), [one for one in old if one[0] != (one[1] or 0)]),
             (22, [])),
    ]


def made_up_rows(among_k, others=(), without=0):
    """facts() of made-up rows. Each of the first two is a list of (do, wrong, words[, package])."""
    found = []
    for lists, answers_given in ((True, among_k), (False, others)):
        for one in answers_given:
            do, wrong, words, package = (*one, None)[:4]
            number = len(found) + 1
            found.append({"row": number, "package": package or f"made/{number % 3}", "receipt": True, "lists": lists, "second": None,
                          "form": SOME_UNNOTICED if lists else COMMENTS,
                          "answer": {"row": number, "do": do, "wrong": wrong, "words": words, "note": "line 3", "read": True}})
    return found + [{"row": len(found) + 1 + index, "package": "made/0", "receipt": False, "lists": False, "answer": None, "second": None,
                     "form": None} for index in range(without)]


def end_cases():
    """The six ends and their order, at each threshold."""
    ACT, LEAN, NOTHING, UNREADABLE = ((do, "no", "clear") for do in ("act", "lean", "nothing", "unreadable"))
    wrong, unlooked = ("act", "yes", "clear"), ("act", "not looked", "clear")

    def end(among_k, others=(), without=0, not_passed=()):
        return the_end(made_up_rows(among_k, others, without), not_passed)

    def number(*given, **named):
        return end(*given, **named)["number"]
    held = end([wrong, *[unlooked] * 2, *[ACT] * 7], [LEAN] * 2)
    by_all = end([ACT] * 10, [("nothing", "yes", "clear")] * 5)
    exact = end([*[wrong] * 2, *[ACT] * 6])
    tie = end([*[ACT] * 3, *[NOTHING] * 3, *[LEAN] * 3, UNREADABLE])
    one_package = [("act", "no", "clear", "made/one")]
    say = sentence(made_up_rows([ACT] * 6 + [LEAN] * 4, [ACT, ("nothing", "not looked", "clear")], 3), end([ACT] * 10))
    third = step3_rule(made_up_rows([LEAN] * 6, [NOTHING] * 4, 2))
    return [
        case("K at 7 is the second end, at 8 not, and at 10 not", [number([ACT] * k) for k in (7, 8, 10)], [2, 6, 6]),
        case("no receipt at all, and none that lists a change, are the second end", (number([], (), 48), number([], [ACT] * 48)), (2, 2)),
        case("wrong and not looked together: 2 of 8 are a quarter, 2 of 9 and 2 of 10 are not, 3 of 10 are; 1 of 8 is not",
             [number([wrong, unlooked, *[ACT] * more]) for more in (6, 7, 8)] + [number([unlooked, unlooked, wrong, *[ACT] * 7]),
                                                                                 number([wrong, *[ACT] * 7])], [3, 6, 6, 3, 6]),
        case("wrong: yes of all receipts: 5 of 20 are a quarter, 4 of 20 are not, whichever receipts they are of",
             (number([ACT] * 10, [("nothing", "yes", "clear")] * 5 + [NOTHING] * 5), number([ACT] * 10, [("nothing", "yes", "clear")] * 4 + [NOTHING] * 6),
              number([wrong, wrong, *[ACT] * 8], [("nothing", "yes", "clear")] * 3 + [NOTHING] * 7)), (3, 6, 3)),
        case("rows with no receipt are not among the receipts sorted: 3 of 12 are a quarter whatever N is", number(
            [wrong, *[ACT] * 9], [("nothing", "yes", "clear")] * 2, 30), 3),
        case("\"not looked\" outside the K is in neither part", number([ACT] * 10, [("nothing", "not looked", "clear")] * 30), 6),
        case("end 3 says which part held and whether yes alone is a quarter",
             [(one["number"], one.get("ofTheK"), one.get("ofAllSorted"), one.get("yesAloneIsAQuarter"), one["says"].split("next step is ")[-1])
              for one in (held, by_all, exact)],
             [(3, of(3, 10), None, False, "to look at those that were not looked at"), (3, None, of(5, 15), True, "what was found wrong"),
              (3, of(2, 8), of(2, 8), True, "what was found wrong")]),
        case("act: half exactly goes on, one below is the fourth end, of an even and of an odd K",
             [number([*[ACT] * acts, *[LEAN] * (k - acts)]) for k, acts in ((10, 5), (10, 4), (8, 4), (8, 3), (9, 5), (9, 4))], [6, 4, 6, 4, 6, 4]),
        case("an act outside the K does not make the half, nor a second package",
             (number([*[ACT] * 4, *[NOTHING] * 6], [ACT] * 20), number(one_package * 6 + [("lean", "no", "clear", "made/two")] * 4,
                                                                      [("act", "no", "clear", "made/two")] * 5)), (4, 5)),
        case("end 4 names the largest of three in the K, and each that is as large", (tie["number"], tie.get("largest"), end(
            [*[ACT] * 3, *[UNREADABLE] * 4, *[LEAN] * 3], [NOTHING] * 9).get("largest")), (4, ["nothing", "lean"], ["unreadable"])),
        case("the acts all of one package are the fifth end, and with one of another they are not",
             (end(one_package * 10).get("package"), number(one_package * 9 + [("act", "no", "clear", "made/two")])), ("made/one", 6)),
        case("the order: an expectation that did not pass comes first, then K under 8, then what is wrong, then act, then the package",
             [number(*one, **named) for one, named in (
                 (([wrong] * 3, ()), {"not_passed": ["T5"]}), (([wrong] * 7,), {}), (([("nothing", "yes", "clear", "made/one")] * 10,), {}),
                 ((one_package * 4 + [("lean", "no", "clear", "made/one")] * 6,), {}), ((one_package * 5 + [("lean", "no", "clear", "made/two")] * 5,), {}))],
             [1, 2, 3, 4, 5]),
        case("the sentence has (b) and (a), and how many were looked at", ("6 of 10 receipts" in say, "7 of 15 rows" in say, "11 of the 12 receipts" in say),
             (True,) * 3),
        case("step 3's own rule over (a): half of all rows, by its own function; with fewer than 12 rows it recommends nothing",
             (third["actAndLean"], third["halfOrMore"], third["end"], step3_rule(made_up_rows([LEAN] * 5, [NOTHING] * 5, 2))["largest"],
              step3_rule(made_up_rows([ACT] * 11))["end"]), (of(6, 12), True, 3, ["nothing"], 1)),
    ]


def beside_cases():
    """C5, Z5, the two denominators, and the counts without some rows."""
    good = ("act", "no", "clear")
    rows = made_up_rows([good, ("lean", "yes", "misleading"), ("nothing", "not looked", "not read")], [good, ("nothing", "no", "clear")], 2)
    table = table_of(rows)

    def c5(*verdicts):
        made = made_up_rows([good] * 5)
        for row, verdict in zip(made, verdicts):
            row["second"] = verdict
        found = judge_c5(made, [])
        return found["seen"], found["says"]

    def z5(answers_given, below, form=SOME_UNNOTICED):
        made = made_up_rows([("act", "no", words) for words in answers_given])
        for row in made:
            row["form"] = form
        found = judge_z5(made, {"forms": [{"form": one, "words": words} for one, words in below.items()]})
        return found["verdict"], found["formsNotRead"]
    rest = {form: "clear" for form in FORMS[1:]}
    lacking = made_up_rows([good, ("act", MISSING, "clear"), ("act", "no", UNCLEAR), good])
    lacking[3]["answer"] = None
    lacking[0]["answer"]["noteMissing"] = True
    return [
        case("each count of N and of K, and no receipt of N alone",
             [share(table[name][whole]) for name in ("act", "lean", "nothing", "no receipt", "wrong: yes", "wrong: no", "wrong: not looked",
                                                     "words: clear", "words: misleading", "words: not read") for whole in ("ofN", "ofK")],
             ["2 of 7", "1 of 3", "1 of 7", "1 of 3", "2 of 7", "1 of 3", "2 of 7", "-", "1 of 7", "1 of 3", "3 of 7", "1 of 3", "1 of 7", "1 of 3",
              "3 of 7", "1 of 3", "1 of 7", "1 of 3", "1 of 7", "1 of 3"]),
        case("an answer missing: no answer, one that is missing, one that is unclear, a note that is asked for",
             share(table_of(lacking)["an answer missing"]["ofK"]), "4 of 4"),
        case("C5: a flake before all; a disagreement alone; neither, with how many second runs; unknown is said and is not the same",
             [c5("a flake", "a disagreement"), c5("a disagreement", "the same"), c5("the same", "the same"), c5("the same", "unknown")],
             [("a flake seen in 1 row, a disagreement in 1", "C5 is the next step before all others"),
              ("a disagreement in 1, and no flake", "what made the two runs differ is looked into first"),
              ("neither", "neither was seen in 2 second runs"), ("neither", "neither was seen in 2 second runs; 1 of 2 second runs are unknown")]),
        case("Z5: all clear and eight forms read; one not clear; a form not read; misleading in either sheet; one whose form is not known",
             [z5(["clear"], rest), z5(["clear", "not read"], rest), z5(["clear"], {**rest, NOT_RUN: "not read"}), z5(["misleading"], rest),
              z5(["clear"], {**rest, NO_LINE: "misleading"}), z5(["clear"], rest, None), z5([], {**rest, SOME_UNNOTICED: "clear"})],
             [(PASS, []), (UNKNOWN, []), (UNKNOWN, [NOT_RUN]), (FAIL, []), (FAIL, []), (UNKNOWN, [SOME_UNNOTICED]), (PASS, [])]),
        case("a receipt in the sort never makes \"not run\" read", z5(["clear"], {form: "clear" for form in FORMS[:-1]}, NOT_RUN), (UNKNOWN, [NOT_RUN])),
    ]


def addenda_cases():
    entry = "## Departure, 2027-01-05\n\nA row was run on another day.\n"
    left = "## Left open, 2027-01-06\n\nThe rule does not say.\n"
    return [case("ADDENDA.md: the two kinds, a long introduction, another heading, a heading with no date, an entry with no reason, a heading "
                 "below the first", [read_addenda(text) for text in (
                     f"# Addenda\n\nWhat was departed from.\n\n{entry}\n{left}", "x\n" * 11 + entry, f"{entry}\n## Another\n\nx\n", "## Departure\n\nx\n",
                     "## Left open, 2027-01-06\n", f"# Addenda\n\n## Notes\n\n{left}")],
                 [([("Departure", "2027-01-05"), ("Left open", "2027-01-06")], False), ([("Departure", "2027-01-05")], True),
                  ([("Departure", "2027-01-05")], True), ([], False), ([("Left open", "2027-01-06")], True), ([("Left open", "2027-01-06")], True)])]


# A made-up run that stops at row 18, the tenth that lists a change no test noticed. Rows 1, 4, 7, 10 and 13 are of made/one.
TENTH = {**{number: SOME_UNNOTICED for number in (1, 2, 3, 4, 5, 7, 9, 10, 13, 18)}, 6: NOT_JUDGED, 8: "O3", 11: "O4", 12: "O5",
         14: NONE_UNNOTICED, 15: COMMENTS, 16: NO_LINE, 17: NONE_LISTED}
SECONDS = {3: "a flake", 4: "the same", 5: "a disagreement", 7: "unknown", 13: "the same"}
FEW = {number: SOME_UNNOTICED if number <= 7 else COMMENTS for number in range(1, 49)}


def lay_rows(step, plan, seconds=()):
    """The files of a made-up run under .work/, as run_checks, run_second and run_rows leave them."""
    rows, failing = read_json(step.kept("sample.json"))["rows"], {"result": "testsNotice", "reason": None, "tests": replay.tests_of(["a"])}
    replay.note_versions(step)
    lists, starts = 0, []

    def started(row, part, at, failed, outcome):
        """The starts of a part: those that failed, and the one that gave an outcome, if one did."""
        starts.extend({"row": row["row"], "package": row["package"], "pullRequest": row["pullRequest"], "part": part, "started": at,
                       "outcome": one, "cause": None if one else step3.CAUSE_CLONE, "ended": at}
                      for one in [*[None] * failed, *([outcome] if outcome else [])])
    for row in rows[:len(plan)]:
        number, kind = row["row"], plan[row["row"]]
        folder = replay.row_folder(step, row)
        (folder / "out/receipt").mkdir(parents=True)
        at = f"2027-01-{1 + number // 24:02d}T{number % 24:02d}"
        fail_before = failing if number in seconds else {"result": "noTestNotices", "reason": None, "tests": replay.tests_of()}
        rule = step3.second_run_rule(fail_before)
        result = {**{key: row[key] for key in ("row", "rank", *step3.IDENTITY)}, "head": step.head_now, "harness": step.harness_now,
                  "programs": step.programs_now, "machine": step.machine_now, "scriptStarted": f"{at}:00:00Z", "ended": f"{at}:20:00Z",
                  "status": 0, "endedAtLimit": False, "seconds": 446.0 + (number == 1), "lastLine": "It ended | with `this` {n}.",
                  "lineBeforeTheNote": None, "checkSeconds": None, "toolStartedABuild": True, "secondRule": rule, "second": None,
                  "publicPaths": [], "environment": ["HOME", "PATH"]}
        if kind == "O5":
            step.programs_now, step.machine_now = result["programs"], result["machine"]
            shutil.rmtree(folder)
            replay.record_o5(step, row, folder, [step3.CAUSE_CLONE] * 3)
            started(row, replay.PART_CHECKS, f"{at}:00:00Z", 3, None)
            continue
        (folder / "out/fail-before.json").write_text(dump(fail_before))
        (folder / "out/fail-before-times.json").write_text(dump({"parts": [{"name": "build", "seconds": 1}]}))
        (folder / "out/mutants.json").write_text(dump({"status": "judged", "baseline": {"tests": 7}, "tool": {"name": "made up"}}))
        status, at_limit = {"O3": (None, True), "O4": (1, False)}.get(kind, (0, False))
        if kind not in ("O3", "O4"):
            markdown, receipt = made_up_receipt(kind, 2, fail_before)
            for name, text in zip(replay.RECEIPT_FILES, (markdown, dump(receipt), "{}\n")):
                (folder / "out/receipt" / name).write_text(text)
        found = replay.outcome_of(status, at_limit, [(1.0, result["lastLine"])], folder / "out/receipt")
        result.update({**found, "status": status, "endedAtLimit": at_limit,
                       "listsUnnoticed": None if found["unnoticed"] is None else found["unnoticed"] >= 1})
        lists += result["listsUnnoticed"] is True
        started(row, replay.PART_CHECKS, f"{at}:00:00Z", number == 2, result["outcome"])
        if number in seconds:
            other = {"a flake": {**failing, "tests": replay.tests_of(["b"])}, "a disagreement": {**failing, "tests": replay.tests_of(["a"], unreported=1)},
                     "the same": failing, "unknown": None}[seconds[number]]
            (folder / "second").mkdir()
            if other:
                (folder / "second/fail-before.json").write_text(dump({**other, "seconds": 9} if number == 13 else other))
            verdict, why = replay.compare_runs(fail_before, other, False)
            result["second"] = {"state": "made", "started": f"{at}:30:00Z", "machine": step.machine_now, "programs": step.programs_now, "status": 0,
                                "endedAtLimit": False, "seconds": 9.0, "verdict": verdict, "why": why, "ended": f"{at}:40:00Z",
                                **replay.beyond_the_verdict(folder / "out/fail-before.json", folder / "second/fail-before.json")}
            started(row, replay.PART_SECOND, f"{at}:30:00Z", number == 4, verdict)
        (folder / "result.json").write_text(dump(result))
    for name, data in (("starts.json", starts), ("c5.json", [{"row": 3, "seen": "2027-01-01T03:40:00Z", "saidByTheHarness":
                                                              "2027-01-01T03:41:00Z"}] if seconds else []), ("stop.json", {
            "stopped": "2027-01-03T00:00:00Z", "rows": len(plan), "receiptsThatListAChange": lists, "why": "x", "frozenAtTheEnd": True})):
        (step.work / name).write_text(dump(data))
    replay.adopt(step)


def commit_at(step, message):
    quiet_git(step.root, "add", "-A")
    quiet_git(step.root, "commit", "-q", "--allow-empty", "-m", message)
    return quiet_git(step.root, "rev-parse", "HEAD").strip()


def step_of(base, root, work, **other):
    whole = replay.world_step(base)
    return replay.Step(root, work, **{**{key: getattr(whole, key) for key in (
        "lock_sha256", "environ", "read_uuid", "remote", "gh", "keep_awake", "interval", "end_wait", "disk_needed", "self_test_command")}, **other})


def copied(base, step, name, **other):
    """The same checkout once more, to go on from in another way, with the same work folder."""
    root = base / name
    shutil.copytree(step.root, root, symlinks=True, ignore=shutil.ignore_patterns(".work"))
    return step_of(base, root, other.pop("work", step.work), **other)


def make_sorted_world(base):
    """The made-up world of part one up to a run that has stopped, with real history: the lock, the harness, the sample, and
    the rows and the blank sheet of two runs, one that stopped at the tenth and one of all 48 rows."""
    replay.make_world(base, (18, 18, 18, 18), {f"regression/expected/{name}": (ROOT / "regression/expected" / name).read_bytes() for name in OUTPUTS},
                      {"SORT_SHEET_TEMPLATE.md": (ROOT / RELATIVE / "SORT_SHEET_TEMPLATE.md").read_text()},
                      STAND_IN.replace("@SORT@", str(Path(__file__).resolve())))
    step = replay.world_step(base)
    shutil.copyfile(Path(__file__).resolve(), step.step / "sort.py")
    harness = commit_at(step, "The harness")
    (step.step / "reviews.json").write_text(dump([{"date": "2026-12-26", "commit": harness, "findings": 7, "answered": 7, "beforeThePilot": True}]))
    commit_at(step, "The review")
    for function in (replay.ask, replay.setup):
        with contextlib.redirect_stdout(io.StringIO()):
            function(step)
    replay.note_versions(step)
    candidates, record, done = replay.read_candidates(step), replay.read_setup(step), []
    while (row := replay.next_pilot_row(step, candidates, done)) is not None:
        one = candidates[row["package"]][row["rank"] - 1]
        done.append({"pilot": len(done) + 1, **row, **{key: one[key] for key in ("pullRequest", "mergeCommit", "firstParent")},
                     "toolStartedABuild": True, **({"compared": {"verdict": "the same"}} if row["repeat"] else {
            gate: {"verdict": PASS, "why": []} for gate in ("P1", "P2", "P3")})})
    replay.write_durably(replay.pilot_folder(step, 1) / "pilot.json", dump({
        "pilot": 1, "began": "2026-12-27T00:00:00Z", "ended": "2026-12-27T09:00:00Z", "state": replay.MADE, "harness": step.harness_now, "head": step.head_now,
        "setup": record, "environment": [], "P4": {"verdict": PASS}, "rows": done, "packages": replay.package_verdicts(step, candidates, done),
        "startsWithNoOutcome": []}))
    replay.adopt(step)
    with contextlib.redirect_stdout(io.StringIO()):
        replay.sample(step)
    commit_at(step, "The sample")
    few = copied(base, step, "few", work=replay.beside(base, "few-work").work)
    said = ""
    for one, plan, seconds in ((step, TENTH, SECONDS), (few, FEW, ())):
        lay_rows(one, plan, seconds)
        kept = said_by(replay.keep, one)
        commit_at(one, "The rows")
        made = said_by(sheet, one)
        commit_at(one, "The sheet")
        if (kept[0], made[0]) != (0, 0):
            raise RuntimeError(f"{kept} {made}")
        said += made[1]
    return step, few, said


def fill(text, given, finished=("2027-01-20", "yes")):
    """A sheet as an owner fills it. given: {a row's first cell: its last cells}."""
    out = []
    for line in text.split("\n"):
        cells = cells_of(line) if line.startswith("|") else []
        if cells and cells[0] in given and "[ ]" in cells:
            at = cells.index("[ ]")
            line = "| " + " | ".join([*cells[:at], *given[cells[0]]]) + " |"
        out.append(line)
    text = "\n".join(out)
    return text.replace("{Date}", finished[0]).replace("{yes, or the rows that do not}", finished[1]) if finished else text


def as_an_editor_does(text):
    """The tables aligned anew, spaces at the ends of lines, and line ends of two characters."""
    out = []
    for line in text.split("\n"):
        if line.startswith("|"):
            cells = cells_of(line, len(cells_of(line)))
            line = "| " + " | ".join(re.sub(r"-+", "-----", one) if is_rule(cells) else one.ljust(14) for one in cells) + " |"
        out.append(line + "  ")
    return "\r\n".join(out) + "\r\n\r\n"


CLEAR = ("no", "clear", "")
GO = {**{number: ("act", "no", "clear", "line 3: I would ask for a test") for number in (1, 2, 3, 4, 5, 6 + 1)}, 9: ("lean", *CLEAR), 10: ("lean", *CLEAR),
      13: ("nothing", *CLEAR), 18: ("unreadable", *CLEAR), **{number: ("nothing", *CLEAR) for number in (6, 14, 15, 16, 17)}}


PRIVACY = {"date": "2027-01-21", "keptFilesReadThrough": True, "personFound": False, "otherPrivateFound": False, "statedBy": "the session"}


def rows_given(answers_given, mark="[x]"):
    return {str(number): (mark, *one) for number, one in answers_given.items()}


def sort_out(step, answers_given, unfinished=False, forms_words="clear"):
    """The whole of the order in the docstring, from the committed blank sheet to the decision. Returns the steps' results."""
    path, codes, said = step.step / "sheet.md", [], ""

    def do(function, *arguments, **named):
        nonlocal said
        code, words = said_by(function, *arguments, **named)
        codes.append(code)
        said += words
    path.write_text(fill(path.read_text(), rows_given(answers_given)))
    do(answers, step, unfinished)
    (step.step / "statement.json").write_text(dump({"date": "2027-01-20", "modelReadReceiptOrOutputBeforeTheAnswers": False, "statedBy": "the session"}))
    commit_at(step, "The answers")
    do(replay.keep_rest, step)
    do(forms, step)
    commit_at(step, "The rest and the forms")
    path = step.step / "sheet-forms.md"
    path.write_text(fill(path.read_text(), {form: ("[x]", forms_words, "") for form in FORMS if f"| {form} | no |" in path.read_text()}))
    do(forms_answers, step)
    commit_at(step, "The forms are read")
    (step.step / "privacy.json").write_text(dump(PRIVACY))
    commit_at(step, "The kept files are read through")
    do(tally, step)
    do(check, step)
    commit_at(step, "The counts")
    return codes, said, read_json(step.step / "decision.json"), (step.step / "tallies.md").read_text()


def sheet_cases(step, said):
    """The blank sheet, and what is read of a filled one."""
    rows = replay.kept_rows(step)
    wanted = render_sheet(step, rows)
    template = (step.step / "SORT_SHEET_TEMPLATE.md").read_text()
    table = [cells_of(line, 9) for line in wanted.split("## The rows")[1].split("\n") if line.startswith("| ") and "Package" not in line]

    def read(text):
        try:
            data, problems, unmarked = read_sheet(step, wanted, text)
        except Refused as why:
            return str(why).removeprefix("sheet.md: ")
        return ({one["row"]: tuple(one[key] for key in ("do", "wrong", "words")) for one in data["answers"]}, problems, unmarked, data)
    whole = fill(wanted, rows_given(GO))
    good = read(whole)
    kind = read(fill(wanted, rows_given({**GO, 1: ("**Act**", " `NO` ", "*Clear*", "a || b \\| c, `x | y`"), 2: ("ACT", "Not Looked", "NOT READ", "line 3")}, "[X]")))
    odd = read(fill(wanted, {**rows_given(GO), "3": ("[ ]", "", "no", "clear", ""), "4": ("[x]", "no", "act", "clear", "x"), "5": ("[x]", "maybe", "not  looked", "", ""),
                             "7": ("[ ]", "act", "yes", "misleading", " - ")}, None))
    blank = read(wanted)
    notes = {one["row"]: one["note"] for one in kind[3]["answers"]}
    return [
        case("the sheet is the template's part one, without what is made up, and with nothing of part two",
             (wanted.startswith("## How to sort\n"), wanted.split("## The rows")[0] in template, "made up" in wanted, "Part two" in wanted,
              wanted.endswith(template.split("\n---\n")[0].split("## Finished")[1].rstrip() + "\n"), len(table)), (True, True, False, False, True, 18)),
        case("a row has its number, package, link and receipt, and one whose check ran out of time is not marked",
             (table[0], table[5][3:]), (["1", "made/one", f"[17](https://github.com/made/one/pull/17)", "[rows/01/receipt.md](rows/01/receipt.md)",
                                         "[ ]", "", "", "", ""], ["[rows/06/receipt.md](rows/06/receipt.md)", "[ ]", "", "", "", ""])),
        case("a row with no receipt has its reason and dashes, and a \"|\" or a brace in it breaks nothing",
             [table[index][3:] for index in (7, 10, 11)],
             [[f"no receipt: {reason}", *"-----"] for reason in ("ended at 45 minutes", "the script ended with status 1: It ended \\| with `this` {n}.",
                                                                 f"the harness failed in 3 starts: {'; '.join([step3.CAUSE_CLONE] * 3)}")]),
        case("what is printed is how many rows there are, and that it is to be committed", said.splitlines()[0],
             "sheet.md has 18 rows. Commit it before a word is written in it."),
        case("it is not written over", "not written over" in str(said_by(sheet, step)[0]), True),
        case("a filled sheet is read whole, with the line under Finished", (good[0], good[1], good[2], good[3]["finished"]),
             ({number: one[:3] for number, one in GO.items()}, [], [], {"date": "2027-01-20", "answered": "yes"})),
        case("whatever its case, with stars, backticks and spaces; a \"|\" in the note is the note's", (kind[0][1], kind[0][2], kind[1], notes[1]),
             (("act", "no", "clear"), ("act", "not looked", "not read"), [], "a || b \\| c, `x | y`")),
        case("an editor's tables, spaces and line ends change nothing", read(as_an_editor_does(whole))[:3], good[:3]),
        case("an empty answer is missing, and any other word, or one of another column, is unclear; the notes that are asked for; no mark in Read; "
             "Finished as it was given", ({number: odd[0][number] for number in (3, 4, 5, 7)}, [(number, what.split(",")[0]) for number, what in odd[1]], odd[2],
                                          odd[3]["finished"]),
             ({3: (MISSING, "no", "clear"), 4: (UNCLEAR, UNCLEAR, "clear"), 5: (UNCLEAR, UNCLEAR, MISSING), 7: ("act", "yes", "misleading")},
              [(3, "Do has no answer"), *((4, f"{name} has none of its answers: what is there is not one of them") for name in ("Do", "Wrong")),
               *((5, f"{name} has none of its answers: what is there is not one of them") for name in ("Do", "Wrong")), (5, "Words has no answer"),
               (7, "the note does not say")], [3, 7], {"date": None, "answered": None})),
        case("a blank sheet has every answer missing, and never \"not read\"", (len(blank[1]), {one for given in blank[0].values() for one in given}),
             (3 * 15, {MISSING})),
        case("a row's link, package, number or receipt that was altered, a dash that was written over, a row taken out, one put in, two in another "
             "order, text above the table, another heading, the line under Finished: each is refused and named",
             [read(changed) if isinstance(read(changed), str) else "read" for changed in (
                 whole.replace("pull/17)", "pull/16)", 1), whole.replace("| 2 | made/two", "| 2 | made/one"), whole.replace("| 9 |", "| 19 |"),
                 whole.replace("(rows/04/", "(rows/05/"), whole.replace("ended at 45 minutes | - | -", "ended at 45 minutes | - | act"),
                 "\n".join(line for line in whole.split("\n") if not line.startswith("| 3 |")), whole.replace("| 3 |", "| 3 |\n| 3 |", 1),
                 "\n".join((lambda lines, at: [*lines[:at], lines[at + 1], lines[at], *lines[at + 2:]])(whole.split("\n"), whole.split("\n").index(
                     next(line for line in whole.split("\n") if line.startswith("| 1 |"))))),
                 whole.replace("open beside it", "open"), whole.replace("|---:|", "|---|", 1), whole.replace("has its three answers", "has answers"),
                 whole.replace("| **Do**", "| **Doing**"))],
             ["row 1, column 3 is not as it was given", "row 2, column 2 is not as it was given", "row 9, column 1 is not as it was given",
              "row 4, column 4 is not as it was given", "row 8, column 6 is not as it was given", "sheet.md has 52 lines where 53 were given: a line was put in or "
              "taken out", "sheet.md has 54 lines where 53 were given: a line was put in or taken out", "row 1, column 1 is not as it was given",
              "line 4 is not as it was given", "line 35, column 1 is not as it was given", "what stands under Finished is not the template's line, filled",
              "line 8, column 1 is not as it was given"]),
    ]


def before_cases(base, step):
    """What is refused and what is said before the answers are committed."""
    here = copied(base, step, "before")
    refused = [said_by(function, here) for function in (forms, forms_answers, tally, check, replay.keep_rest)]
    here_sheet = here.step / "sheet.md"
    whole = here_sheet.read_text()
    here_sheet.write_text(fill(whole, rows_given({**GO, 2: ("act", "", "clear", ""), 3: ("lean", *CLEAR)})))
    short = said_by(answers, here), (here.step / "sort.json").exists()
    part = said_by(answers, here, unfinished=True), {one["row"]: one for one in read_json(here.step / "sort.json")["answers"]}
    uncommitted = [said_by(function, here)[0] for function in (forms, tally, check)]
    here_sheet.write_text(fill(whole, rows_given({**GO, 1: ("act", "no", "clear", "see /Users/" + "someone/x.swift")})))
    private = said_by(answers, here)
    here_sheet.write_text(fill(whole, rows_given(GO)))
    done = said_by(answers, here)
    commit_at(here, "The answers")
    again = said_by(answers, here)[0]
    here_sheet.write_text(fill(whole, rows_given({**GO, 1: ("lean", *CLEAR)})))
    changed = said_by(answers, here)[0]
    other = said_by(forms, here)[0]
    # A row of which something is not as it is to be: `sheet` and `answers` say so and no more, and errors.log says what.
    unlike, told = copied(base, step, "unlike-before"), []
    (unlike.step / "sheet.md").rename(unlike.step / "sheet.aside")
    for name, change in (("rows/03/row.json", lambda text: text.replace('"rank"', '"rang"')), ("rows/03/receipt.md", None), ("rows/11/row.json", lambda text: text.replace(
            "the script ended", "/Users/" + "someone/x.swift"))):
        text = (unlike.step / name).read_text()
        (unlike.step / name).unlink() if change is None else (unlike.step / name).write_text(change(text))
        for function in (sheet, answers):
            told.append(said_by(carried_out, unlike, lambda: function(unlike)))
        (unlike.step / name).write_text(text)
    log = (unlike.work / "errors.log").read_text()
    never = copied(base, step, "never")
    quiet_git(never.root, "reset", "-q", "HEAD~1")
    (never.step / "sheet.md").write_text(fill(whole, rows_given(GO)))
    not_committed = said_by(answers, never)[0]

    def broken():
        raise ValueError("3 small changes unnoticed")
    unforeseen = said_by(carried_out, never, broken)
    in_the_log = "3 small changes unnoticed" in (never.work / "errors.log").read_text()
    lock, template = said_by(carried_out, never, lambda: 0), never.step / "SORT_SHEET_TEMPLATE.md"
    template.write_text(template.read_text() + "\n")
    unlocked = said_by(carried_out, never, lambda: 0)
    words = "".join(one[1] for one in (*refused, short[0], part[0], done))
    return [
        case("no form, no count and no check before sort.json is committed, and nothing is printed", [
            (isinstance(code, str) and ("nothing of what a receipt says is told" in code or "held back" in code), text) for code, text in refused],
             [(True, "")] * 5),
        case("nor while it is there and not committed", ["not committed" in str(one) for one in uncommitted], [True] * 3),
        case("before the answers `sheet` and `answers` name no file of a row that is not what it is to be, no field and no number: errors.log does", (
            [one for one in told if one[0] != 1 or not replay.names_nothing(one[1].replace("Not done: ", "").replace("sheet.md", ""))],
            [words in log for words in ("rows/03: its row.json", "rows/03: receipt.md is not there", f"sheet.md, line ")]), ([], [True] * 3)),
        case("an answer that is missing: which row lacks which, and nothing is written", (short[0][0], short[0][1].splitlines(), short[1]),
             (1, ["row 2: Wrong has no answer", "row 2: the note does not say, for act, which line or sentence and what you would do",
                  "Nothing is written: 1 of 15 rows with a receipt are not answered in full."], False)),
        case("--unfinished writes what is there, the missing as missing", (part[0][0], part[1][2]["wrong"], part[1][2]["do"], part[1][2]["noteMissing"],
                                                                           part[1][3]["do"]), (0, MISSING, "act", True, "lean")),
        case("a note with a path of this machine is refused, by its row", private, (1, f"row 1: the note has what may not be kept: {step3.PATH}\nNothing is "
                                                                                      f"written.\n")),
        case("no line that is printed says what a receipt lists", [word for word in ("noticed", "unnoticed", "small change", "O2", "flake") if word in words], []),
        case("answers that are committed are not changed, and the same sheet says the same", (again, "are not changed" in str(changed), "sheet.md is not committed"
                                                                                            in str(other)), (0, True, True)),
        case("an error nobody foresaw is told by its kind alone; a locked file that was changed stops every command", (
            unforeseen[0], "ValueError" in unforeseen[1], "unnoticed" in unforeseen[1], in_the_log, lock[0], unlocked),
             (1, True, False, True, 0, (1, "Not done: what was locked is not as it was at the lock: SORT_SHEET_TEMPLATE.md.\n"))),
        case("a sheet that was never committed blank is refused", "was not committed as `sheet` made it" in str(not_committed), True),
    ]


def flow_cases(base, step, few):
    """The whole order in a repository with its history, for each of the six ends."""
    results = {}
    one = {number: ("act", "no", "clear", "line 3: I would ask") if number in (1, 4, 7, 10, 13) else ("lean", *CLEAR) for number in GO}
    plans = {6: (step, GO, {}), 5: (step, one, {}), 4: (step, {**GO, 1: ("lean", *CLEAR), 2: ("nothing", *CLEAR), 3: ("nothing", *CLEAR)}, {}),
             3: (step, {**GO, 1: ("act", "not looked", "clear", "line 3"), 2: ("act", "yes", "misleading", "line 3 is false"),
                        3: ("act", "not looked", "not read", "line 3")}, {}),
             2: (few, {number: ("act", "no", "clear", "line 3") for number in FEW}, {}),
             1: (step, {**GO, 2: ("act", "", "clear", "line 3")}, {"unfinished": True})}
    steps = {}
    for number, (begin, given, named) in plans.items():
        steps[number] = copied(base, begin, f"end-{number}")
        results[number] = sort_out(steps[number], given, **named)
    codes, said, decision, tallies = results[6]
    verdicts = {number: {name: one["verdict"] for name, one in result[2]["expectations"].items()} for number, result in results.items()}
    kept_check = read_json(steps[6].step / "runs/check.json")
    again = said_by(tally, steps[6])[0], read_json(steps[6].step / "decision.json")
    again[1]["expectations"]["T6"] = decision["expectations"]["T6"]          # which says how many files it read
    commit_at(steps[6], "The counts again")
    rows = decision["rows"]

    def end_where(name, verdict):
        """The end of the good case with one expectation judged otherwise."""
        kept, last = replay.full_rows(steps[6]), steps[6].step
        return decision_of(steps[6], facts(kept, read_json(last / "sort.json"), replay.kept_second_runs(steps[6])),
                           replay.kept_second_runs(steps[6]), [], read_json(last / "forms.json"),
                           {**decision["expectations"], name: {"verdict": verdict, "seen": ""}})["end"]
    lines, made = tallies.split("\n"), made_up_rows([GO[1]] * 10, [("nothing", *CLEAR)] * 38)
    none = [{**row, "receipt": False, "lists": False, "answer": None, "second": None, "form": None} for row in
            facts(replay.full_rows(steps[6]), read_json(steps[6].step / "sort.json"), {})]
    no_receipt = decision_of(steps[6], none, {}, [], None, decision["expectations"])
    unlike = base / "unlike-words"
    shutil.copytree(steps[6].step / "rows/14", unlike)
    (unlike / "receipt.md").write_text(made_up_receipt(COMMENTS)[0])
    return steps[6], [
        case("the tenth in row 48 is a stop at the tenth", [how_it_stopped(step, rows_there)[key] for rows_there in (
            [*made[10:], *made[:10]], [*made[10:], *made[1:10]]) for key in ("says", "KofN", "withoutTheLast")],
             ["at the tenth such receipt", of(10, 48), of(9, 47), "at neither: the rows that are kept end before a stop of the rule", of(9, 47), None]),
        case("no receipt at all: the second end, a table of dashes and noughts, and Z5 unknown", (
            no_receipt["end"]["number"], share(no_receipt["table"]["no receipt"]["ofN"]), no_receipt["Z5"]["verdict"],
            "| act | 0 of 18 | 0 of 0 |" in render_tallies(steps[6], no_receipt)), (2, "18 of 18", UNKNOWN, True)),
        case("a receipt whose words are of one form and whose counts are of another has none that is known",
             (form_of(steps[6].step / "rows/14"), form_of(unlike)), (NONE_UNNOTICED, None)),
        case("every command of the good case ends with 0, and T1 to T10 pass", (codes, verdicts[6]), ([0] * 6, {name: PASS for name in NAMES})),
        case("each of the six ends is reached from the files", {number: result[2]["end"]["number"] for number, result in results.items()},
             {number: number for number in plans}),
        case("the other ends rest on expectations that pass, and the first on the answer that is missing",
             [[name for name, one in verdicts[number].items() if one != PASS] for number in (5, 4, 3, 2, 1)], [[], [], [], [], ["T8"]]),
        case("each of T1 to T9 makes the first end by itself, as a fail and as unknown, and T10 does not", (
            [(end_where(name, verdict)["number"], end_where(name, verdict).get("notPassed")) for name in DECIDING for verdict in (FAIL, UNKNOWN)],
            [end_where("T10", verdict)["number"] for verdict in (FAIL, UNKNOWN)]), ([(1, [name]) for name in DECIDING for _ in range(2)], [6, 6])),
        case("`check` says the same as `tally`, and is kept", {name: one["verdict"] for name, one in kept_check.items()}, verdicts[6]),
        case("and `tally` again gives the same", (again[0], again[1] == decision), (0, True)),
        case("how it stopped: at the tenth, with (K-1) of (N-1); and after all 48", (results[6][2]["stopped"], results[2][2]["stopped"]),
             ({"says": "at the tenth such receipt", "atTheTenth": True, "N": 18, "K": 10, "KofN": of(10, 18), "withoutTheLast": of(9, 17)},
              {"says": "after all 48 rows", "atTheTenth": False, "N": 48, "K": 7, "KofN": of(7, 48), "withoutTheLast": None})),
        case("act of N and of K, of each package, and without each in turn", (
            [share(decision["table"]["act"][key]) for key in ("ofN", "ofK")], [share(one["act"]["ofK"]) for one in decision["byPackage"].values()],
            [share(one["act"]["ofK"]) for one in decision["withoutPackage"].values()], [share(one["no receipt"]["ofN"]) for one in decision["byPackage"].values()]),
             (["6 of 18", "6 of 10"], ["3 of 5", "2 of 2", "1 of 3"], ["3 of 5", "4 of 8", "5 of 7"], ["0 of 6", "2 of 6", "1 of 6"])),
        case("with the row that has a flake and without it", (share(decision["withoutRowsWithAFlake"]["act"]["ofK"]), decision["C5"]["rows"]["a flake"]),
             ("5 of 9", [3])),
        case("the outcomes, the reasons, the seconds over 446, the starts, what was left out",
             ({name: one["n"] for name, one in decision["outcomes"].items()}, [one["row"] for one in decision["reasonsOfO2ToO5"]],
              decision["over446Seconds"], [(one["row"], one["part"]) for one in decision["startsWithNoOutcome"]], len(decision["leftOutByHeadAndBase"])),
             ({"O1": 14, "O2": 1, "O3": 1, "O4": 1, "O5": 1}, [6, 8, 11, 12], of(1, 17), [(2, replay.PART_CHECKS), (4, replay.PART_SECOND), *[(12, replay.PART_CHECKS)] * 3], 4)),
        case("C5 beside the end, with when the harness said it and that this is not when the owner was told, and Z5", (
            decision["C5"]["seen"], decision["C5"]["saidByTheHarness"], decision["C5"]["saidForEachFlake"], "The harness said it at: 2027-01-01T03:41:00Z. "
            "When the owner was told is not known to the harness" in tallies, [key for key in decision["C5"] if "old" in key],
            decision["Z5"]["verdict"], results[3][2]["Z5"]["verdict"], results[1][2]["Z5"]["verdict"]),
             ("a flake seen in 1 row, a disagreement in 1", ["2027-01-01T03:41:00Z"], True, True, [], PASS, FAIL, PASS)),
        case("a second run that is the same: whether its bytes are too, and which other field differs", (
            decision["C5"]["theSameWithTheSameBytes"], decision["C5"]["theSameWithOtherBytes"], [(row["secondHasTheSameBytes"], row["secondsOtherFieldsThatDiffer"])
                                                                                              for row in rows if row["row"] in (4, 13)],
            "the same too in 1 of 2 of them." in tallies, "- row 13, other bytes; fields that differ beside `result` and `tests`: seconds" in tallies),
             (of(1, 2), [{"row": 13, "otherFieldsThatDiffer": ["seconds"]}], [(True, []), (False, ["seconds"])], True, True)),
        case("the forms that the sort read, by the receipts themselves", ([row["form"] for row in rows if row["receipt"]][-5:],
                                                                         "6 of 8 forms are read above; to read: none could be determined, not run." in said),
             ([NONE_UNNOTICED, COMMENTS, NO_LINE, NONE_LISTED, SOME_UNNOTICED], True)),
        case("tallies.md is the template's part, filled, with no brace left, and every row once", (
            [line for line in lines if line.startswith("| act |")][:2], "- K of N" in tallies, "How the run stopped: at the tenth such receipt,\n  after 18 rows. K of N: 10 of 18."
            in tallies, BRACES.findall(tallies.replace("{n}", "")), sum(re.match(r"\| \d+ \| made/", line) is not None for line in lines)),
             (["| act | 6 of 18 | 6 of 10 |", "| act | 3 of 6 | 3 of 5 |"], False, True, [], 18)),
        case("the decision has both denominators in one sentence", (decision["decision"].startswith("End 6: go"), "6 of 10" in decision["decision"],
                                                                  "6 of 18" in decision["decision"], "15 of the 15 receipts" in decision["decision"]), (True,) * 4),
    ]


def expectation_cases(base, good, blank):
    """Each expectation by a fault of its own, planted in the good case, whose others it leaves as they are."""
    count = iter(range(1000))

    def edited(name, change):
        def do(step):
            file = step.step / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(change(file.read_text() if file.is_file() else ""))
        return do

    def field(name, change):
        def do(text):
            data = json.loads(text)
            change(data)
            return dump(data)
        return edited(name, do)

    def judged(name, *faults, commit=False, frozen=None, **other):
        """What one expectation comes to where the good case has faults. frozen: whether what is held back is as the SHA-256 of
        before the answers says, as if the fault had been there then: otherwise that is all that would be seen of it."""
        here = copied(base, good, f"fault-{next(count)}", **other)
        for fault in faults:
            fault(here)
            if commit:
                commit_at(here, "A fault")
        if frozen if frozen is not None else name in ("T2", "T3", "T4", "T5", "T10"):
            manifest = dump({"random": "", "files": [{"path": one, "sha256": replay.sha256_of(here.step / one)} for one in replay.held_back_names(here)]})
            (here.step / replay.MANIFEST).write_text(manifest)
            (here.step / replay.DIGEST).write_text(dump({"sha256": hashlib.sha256(manifest.encode()).hexdigest()}))
            quiet_git(here.root, "commit", "-q", "--allow-empty", "-m", "Frozen again", "--", str(here.step / replay.DIGEST))
        return judge(here, (name,))[name]

    def seen(name, *faults, **other):
        return judged(name, *faults, **other)["verdict"]

    def told_why(name, faults):
        """[(the verdict, whether the text says why)] of faults {words of the text: fault}."""
        found = [(words, judged(name, *(fault if isinstance(fault, tuple) else (fault,)))) for words, fault in faults]
        return [(one["verdict"], words if words in one["seen"] else one["seen"]) for words, one in found]

    def in_one(step):
        first = changed_by(step, "sample.json")[0]
        quiet_git(step.root, "reset", "-q", "--soft", f"{first}~1")
        commit_at(step, "All in one")

    def merged(step):
        tip = quiet_git(step.root, "rev-parse", "HEAD").strip()
        quiet_git(step.root, "checkout", "-q", "-b", "other", changed_by(step, "lock.json")[0])
        (step.root / "README.md").write_text("Something else.\n")
        commit_at(step, "Something else")
        quiet_git(step.root, "merge", "-q", "--no-ff", "-m", "The step", tip)
    empty = base / "empty-work"
    empty.mkdir()
    (empty / "tool").symlink_to(good.work / "tool")

    def no_test(row):
        def do(step):
            field(f"rows/{row:02d}/receipt.json", lambda data: data["withEachLineChanged"]["mutants"].update(survived=0))(step)
            field(f"rows/{row:02d}/record.json", lambda data: data.update(listsUnnoticed=False, countedForTheStop=0))(step)
        return do

    first_sheet = copied(base, blank, "filled-first")
    quiet_git(first_sheet.root, "reset", "-q", "--soft", "HEAD~1")
    shutil.copyfile(good.step / "sheet.md", first_sheet.step / "sheet.md")
    commit_at(first_sheet, "The sheet, filled")
    shutil.copyfile(good.step / "sort.json", first_sheet.step / "sort.json")
    commit_at(first_sheet, "The answers")
    together = copied(base, blank, "together")
    for name in ("sheet.md", "sort.json", "sheet-forms.md"):
        shutil.copyfile(good.step / name, together.step / name)
    commit_at(together, "The answers and the forms")

    stated = json.loads((good.step / "statement.json").read_text())

    def answers_again(statement):
        """The commit of the answers with another statement, on the blank sheet."""
        here = copied(base, blank, f"stated-{next(count)}")
        for name in ("sheet.md", "sort.json"):
            shutil.copyfile(good.step / name, here.step / name)
        if statement is not None:
            (here.step / "statement.json").write_text(statement)
        commit_at(here, "The answers")
        return here

    def t8(here):
        return judge(here, ("T8",))["T8"]["verdict"]
    def early(name, text):
        """What T7 comes to, and whether it names the file, where a commit between the rows and the sheet had this in it and the
        next one took it away."""
        here = copied(base, blank, f"early-{next(count)}")
        path = here.step / name
        whole = path.read_text() if path.is_file() else None
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text if isinstance(text, str) else text(whole))
        commit_at(here, "Too much")
        path.unlink() if whole is None else path.write_text(whole)
        commit_at(here, "Taken away")
        for one in ("sheet.md", "sort.json", "statement.json"):
            shutil.copyfile(good.step / one, here.step / one)
        commit_at(here, "The answers")
        found = judge(here, ("T7",))["T7"]
        return found["verdict"], f"says more than may be known then: {name}" in found["seen"]
    too_early = answers_again(dump(stated))
    (too_early.step / "privacy.json").write_text(dump(PRIVACY))
    commit_at(too_early, "The kept files are read through, too early")
    with contextlib.redirect_stdout(io.StringIO()):
        replay.keep_rest(too_early)
    commit_at(too_early, "The rest")
    late = answers_again(None)
    shutil.copyfile(good.step / "statement.json", late.step / "statement.json")
    commit_at(late, "The statement")
    unlike = copied(base, good, "unlike")
    (unlike.step / "sheet.md").write_text((unlike.step / "sheet.md").read_text().replace("| lean |", "| act |"))
    commit_at(unlike, "Another answer")
    row, starts = "rows/02/record.json", "runs/starts.json"

    def at_start(number, change, part=replay.PART_CHECKS):
        """Changes the last start of a part of a row in runs/starts.json."""
        def do(data):
            change(data, [index for index, one in enumerate(data) if (one["row"], one["part"]) == (number, part)][-1])
        return field(starts, do)

    def strange_row(step):
        (step.step / "rows/49").mkdir()
        shutil.copyfile(step.step / "rows/17/row.json", step.step / "rows/49/row.json")

    def no_second(number):
        """A row whose record says that the rule calls for no second run, and which has none."""
        def do(step):
            field(f"rows/{number:02d}/record.json", lambda data: data["secondFailBeforeRule"].update(runsAgain=False))(step)
            shutil.rmtree(step.step / f"second-runs/{number:02d}")
            field(starts, lambda data: data.__setitem__(slice(None), [one for one in data if (one["row"], one["part"]) != (number, replay.PART_SECOND)]))(step)
        return do
    def given_up(causes):
        """The second run of row 4 as one that the harness failed in three times, with these causes in its record."""
        def do(step):
            def three(data, at):
                data[at].update(outcome=None, cause=step3.CAUSE_CLONE)
                data.insert(at, data[at])
            at_start(4, three, replay.PART_SECOND)(step)
            failed = [one for one in json.loads((step.step / starts).read_text()) if (one["row"], one["part"]) == (4, replay.PART_SECOND)]
            (step.step / "second-runs/04/fail-before.json").unlink(missing_ok=True)
            field("second-runs/04/second.json", lambda data: data.update(state="failed", verdict="unknown", causes=causes, startsWithNoOutcome=[
                {key: one[key] for key in ("part", "started", "cause")} for one in failed]))(step)
        return do

    def both(change):
        """A row's record and its row.json, which has to say the same."""
        return field("rows/11/record.json", change), field("rows/11/row.json", change)

    def left_there(step):
        """What the Finder and an interrupted write of a file of this folder leave."""
        for name in ("rows/.DS_Store", "rows/01/.DS_Store", "runs/.DS_Store", "second-runs/.DS_Store", "second-runs/04/.DS_Store", ".DS_Store"):
            (step.step / name).write_bytes(b"\0\0\0\1Bud1\xff")
        for name in ("runs/check.json.partial", "rows/02/record.json.partial", "second-runs/04/second.json.partial", "tallies.md.partial"):
            (step.step / name).write_text("me@" + "example.org")
    program = {"sha256": "0" * 64}
    review = {"date": "2026-12-26", "commit": quiet_git(good.root, "rev-parse", "HEAD").strip(), "findings": 1, "answered": 1, "beforeThePilot": True}
    a_path = "// /Users/" + "dev/App/a.swift"
    public_row = read_json(good.kept("sample.json"))["rows"][0]
    letting = PublicPaths(good)
    letting.known[1] = [a_path[3:]]
    return [
        case("T1: a candidate that is not the rule's; sample.json changed later; the sample and the rows in one commit; a sample that is not the "
             "pilot's; no clones; merged with another line of commits it still holds",
             [seen("T1", field("candidates.json", lambda data: data["packages"][0]["candidates"][0].update(rank=7))),
              seen("T1", edited("sample.json", lambda text: text + "\n"), edited("sample.json", lambda text: text[:-1]), commit=True),
              seen("T1", in_one), seen("T1", field("sample.json", lambda data: data["rows"][0].update(pullRequest=1))),
              seen("T1", work=empty), seen("T1", merged)], [FAIL, FAIL, FAIL, FAIL, UNKNOWN, PASS]),
        case("T2: a row that is not there; one behind the stop; a receipt that lists none where one was counted; both changed, so that the rule stops "
             "elsewhere; no record of the stop; an outcome that is not its receipt's; a receipt that cannot be read; a clock that was set back is no fault, and is said",
             [seen("T2", lambda step: shutil.rmtree(step.step / "rows/05")), seen("T2", lambda step: shutil.rmtree(step.step / "rows/18")),
              seen("T2", field("rows/01/receipt.json", lambda data: data["withEachLineChanged"]["mutants"].update(survived=0))), seen("T2", no_test(1)),
              seen("T2", lambda step: (step.step / "runs/stop.json").unlink()), seen("T2", field("rows/06/record.json", lambda data: data.update(outcome="O1"))),
              seen("T2", edited("rows/02/receipt.json", lambda _: "{}\n")),
              "1 of the rows began before the one above" in judged("T2", field(row, lambda data: data.update(scriptStarted="2026-01-01T00:00:00Z")))["seen"],
              seen("T2", field(row, lambda data: data.update(scriptStarted="2026-01-01T00:00:00Z")))], [FAIL] * 6 + [UNKNOWN, True, PASS]),
        case("T2: what was held back is not what the SHA-256 is of; it is not kept yet",
             [seen("T2", field(row, lambda data: data.update(reason="x")), frozen=False), seen("T2", lambda step: (step.step / replay.MANIFEST).unlink(), frozen=False)],
             [FAIL, UNKNOWN]),
        case("T2: O4 with no status, O4 and O3 with no time of starting, O5 with two causes, O5 with a script; each says why", told_why("T2", [
            ("row 11: its outcome is not what how its script ended gives", field("rows/11/record.json", lambda data: data.update(scriptStatus=None))),
            ("row 11: it does not say when its script started", field("rows/11/record.json", lambda data: data.update(scriptStarted=None))),
            ("row 8: it does not say when its script started", field("rows/08/record.json", lambda data: data.update(scriptStarted="soon"))),
            ("row 12: its outcome is not what how its script ended gives", field("rows/12/record.json", lambda data: data["causes"].pop())),
            ("row 12: a script started", field("rows/12/record.json", lambda data: data.update(scriptStarted="2027-01-01T12:00:00Z")))]),
             [(FAIL, words) for words in (
                 "row 11: its outcome is not what how its script ended gives", "row 11: it does not say when its script started",
                 "row 8: it does not say when its script started", "row 12: its outcome is not what how its script ended gives", "row 12: a script started")]),
        case("T2: the reason of an O4 is what its status and its last line give; a second run is made or failed and nothing else, is of its row's two "
             "commits, and one that failed has the causes of its three starts", [*told_why("T2", [
                 ("row 11: its outcome is not what how its script ended gives", both(lambda data: data.update(reason="the script ended with status 1: x"))),
                 ("second-runs/04 does not hold", field("second-runs/04/second.json", lambda data: data.update(state="given up"))),
                 ("second-runs/04 does not hold", field("second-runs/04/second.json", lambda data: data.update(mergeCommit="1" * 40))),
                 ("second-runs/04 does not hold", field("second-runs/04/second.json", lambda data: data.update(firstParent="1" * 40))),
                 ("row 4: the starts with no outcome that it names", given_up(["x"] * 3))]), seen("T2", given_up([step3.CAUSE_CLONE] * 3))],
             [(FAIL, words) for words in ("row 11: its outcome is not what how its script ended gives", *["second-runs/04 does not hold"] * 3,
                                          "row 4: the starts with no outcome that it names")] + [PASS]),
        case("T2, T6, T7: what the Finder and an interrupted write of a file of this folder left is nothing, and a name that is not one of the harness's is something",
             [*(seen(name, left_there, frozen=False) for name in ("T2", "T6", "T7")),
              seen("T2", edited("runs/notes.partial", lambda _: "x"), frozen=False), seen("T6", edited("runs/notes.partial", lambda _: "me@" + "example.org"))],
             [PASS, PASS, PASS, FAIL, FAIL]),
        case("T2: a folder under rows/ or second-runs/ that is of no row up to the stop, or of one with no second run", told_why("T2", [
            ("rows/ holds what is no row of the sample: 49", strange_row),
            ("second-runs/ does not hold the rows the rule called for one of: 06", lambda step: shutil.copytree(step.step / "second-runs/04", step.step / "second-runs/06"))]),
             [(FAIL, "rows/ holds what is no row of the sample: 49"), (FAIL, "second-runs/ does not hold the rows the rule called for one of: 06")]),
        case("T2: the record of starts: one that gave an outcome is gone, one is there twice, a fourth, another outcome, a start of a row behind the stop, two "
             "out of order, one that failed left out of the row's record", told_why("T2", [
                 ("the starts that are recorded are not those", at_start(6, lambda data, at: data.pop(at))),
                 ("row 6, the checks: what its starts", at_start(6, lambda data, at: data.insert(at, data[at]))),
                 ("row 2, the checks: what its starts", at_start(2, lambda data, at: data.__setitem__(slice(at, at), [data[at - 1]] * 2))),
                 ("row 8, the checks: what its starts", at_start(8, lambda data, at: data[at].update(outcome="O4"))),
                 ("the starts that are recorded are not those", at_start(18, lambda data, at: data.append({**data[at], "row": 19}))),
                 ("the starts that are recorded are not those", at_start(9, lambda data, at: data.insert(0, data.pop(at)))),
                 ("row 2: the starts with no outcome that it names", field(row, lambda data: data.update(startsWithNoOutcome=[])))]),
             [(FAIL, words) for words in (
                 "the starts that are recorded are not those", "row 6, the checks: what its starts", "row 2, the checks: what its starts",
                 "row 8, the checks: what its starts", *["the starts that are recorded are not those"] * 2, "row 2: the starts with no outcome that it names")]),
        case("T2: a second run the rule calls for is not there, or its row says it calls for none; another verdict; another record of what else differs; "
             "another number of receipts at the stop", told_why("T2", [
                 ("second-runs/ does not hold", lambda step: shutil.rmtree(step.step / "second-runs/03")),
                 ("row 3: whether fail-before runs a second time is not", no_second(3)),
                 ("second-runs/03: its verdict is not", field("second-runs/03/second.json", lambda data: data.update(verdict="the same"))),
                 ("second-runs/13: what differs beside", field("second-runs/13/second.json", lambda data: data.update(sameBytes=True))),
                 ("the record of the stop does not say", field("runs/how-it-stopped.json", lambda data: data.update(receiptsThatListAChange=9)))]),
             [(FAIL, words) for words in ("second-runs/ does not hold", "row 3: whether fail-before runs a second time is not", "second-runs/03: its verdict is not",
                                          "second-runs/13: what differs beside", "the record of the stop does not say")]),
        case("T3: a frozen file changed in the working tree, and at HEAD; another checksum in one row; a row run at a commit that is not in this history; "
             "a row with no record; nothing said of the end; another checksum in a second run alone, and a second run with no record",
             [seen("T3", lambda step: (step.root / "Sources/T/t.swift").write_text("x\n")), seen("T3", lambda step: (step.root / "action/more.sh").write_text("x\n"), commit=True),
              seen("T3", field(row, lambda data: data["programs"]["telltale"].update(program))), seen("T3", field(row, lambda data: data.update(head="1" * 40))),
              seen("T3", field(row, lambda data: data.update(programs=None))), seen("T3", field("runs/how-it-stopped.json", lambda data: data.pop("frozenAtTheEnd"))),
              seen("T3", field("second-runs/04/second.json", lambda data: data["programs"]["telltale"].update(program))),
              seen("T3", field("second-runs/04/second.json", lambda data: data.pop("programs")))],
             [FAIL, FAIL, FAIL, UNKNOWN, UNKNOWN, UNKNOWN, FAIL, UNKNOWN]),
        case("T4: another commit in one row, another checksum, a tracked file that differed; Package.resolved may; another commit in a second run alone",
             [seen("T4", field(name, lambda data: data["programs"]["swiftMutator"].update(change))) for name, change in (
                 (row, {"commit": "1" * 40}), (row, program), (row, {"trackedFilesThatDiffer": ["Sources/a.swift"]}),
                 (row, {"trackedFilesThatDiffer": ["Package.resolved"]}), ("second-runs/04/second.json", {"commit": "1" * 40}))],
             [FAIL, FAIL, FAIL, PASS, FAIL]),
        case("T5: another machine, another Swift, no record of it, another macOS, a second run elsewhere",
             [seen("T5", field(name, change)) for name, change in (
                 (row, lambda data: data["machine"].update(token="1" * 16)), (row, lambda data: data["machine"].update(swift="Apple Swift version 6.4.4 (x)")),
                 (row, lambda data: data.pop("machine")), (row, lambda data: data["machine"].update(macOS={"version": "1", "build": "1"})),
                 ("second-runs/04/second.json", lambda data: data["machine"].update(token="1" * 16)))], [FAIL, FAIL, UNKNOWN, UNKNOWN, FAIL]),
        case("T6: an address; a token; a key of an author, in whatever case; the name of a program is none, elsewhere it is; a path, with the clones and "
             "without; a file of the harness itself is aside",
             [seen("T6", edited(name, lambda _, text=text: text)) for name, text in (
                 ("REPORT.md", "me@" + "example.org"), ("runs/x.txt", "gh" + "p_" + "x" * 30), ("runs/x.json", '{"a": [{"Author": 1}]}'),
                 ("rows/02/mutants.json", '{"tool": {"name": "x"}}'), ("rows/02/row.json", '{"name": "x"}'), ("rows/01/receipt.md", a_path))] + [
                     seen("T6", edited("rows/01/receipt.md", lambda _: a_path), work=empty), seen("T6", edited("sort.py", lambda _: a_path))],
             [FAIL, FAIL, FAIL, PASS, FAIL, FAIL, UNKNOWN, PASS]),
        case("a path that stands in the public files of the row's pull request is let through, in that row and in a file of no row",
             (scanned("rows/01/receipt.md", a_path, step3.PRIVATE, letting)[0], len(scanned("rows/02/receipt.md", a_path, step3.PRIVATE, letting)[0]),
              public_row["row"]), ([], 1, 1)),
        case("T6: privacy.json is not there, or not whole, or not committed, or was committed before the rest was kept: unknown; a person or something else that "
             "is private was found: a fail; what is seen says that it is as stated",
             [seen("T6", lambda step: (step.step / "privacy.json").unlink()), seen("T6", field("privacy.json", lambda data: data.pop("personFound")), commit=True),
              seen("T6", field("privacy.json", lambda data: data.update(keptFilesReadThrough=False)), commit=True),
              seen("T6", field("privacy.json", lambda data: data.update(statedBy="another"))), judge(too_early, ("T6",))["T6"]["verdict"],
              seen("T6", field("privacy.json", lambda data: data.update(personFound=True)), commit=True),
              seen("T6", field("privacy.json", lambda data: data.update(otherPrivateFound=True)), commit=True),
              "as stated by the session on 2027-01-21" in judged("T6")["seen"]], [UNKNOWN] * 5 + [FAIL] * 2 + [True]),
        case("T7: a sheet that was filled when it was first committed; the forms with the answers; the sheet alone",
             [judge(here, ("T7",))["T7"]["verdict"] for here in (first_sheet, together, blank)], [FAIL, FAIL, UNKNOWN]),
        case("T7: before the answers a commit has a full record, another key in a row.json, more of the stop, a second run, a time of C5, a list of what is held "
             "back: each is a fail that names it, also where a later commit takes it away again",
             [early(*one) for one in (
                 ("rows/02/record.json", "{}\n"), ("rows/02/row.json", lambda text: dump({**json.loads(text), "outcome": "O1"})),
                 ("runs/stop.json", lambda text: dump({**json.loads(text), "receiptsThatListAChange": 10})), ("second-runs/04/second.json", "{}\n"),
                 ("runs/c5.json", "{}\n"), ("runs/held-back.json", lambda text: dump({**json.loads(text), "files": 3})), ("runs/more.txt", "x\n"))],
             [(FAIL, True)] * 7),
        case("T7: a receipt the owner was given, a row.json, or the number of rows is changed later: a fail",
             [seen("T7", edited(name, lambda text: text + "\n"), commit=commit) for name in ("rows/02/receipt.md", "rows/02/row.json", "runs/stop.json")
              for commit in (True, False)], [FAIL] * 6),
        case("T8: as stated; true; no statement; one that came later; one without a date; sort.json changed later; a sheet that says otherwise",
             [t8(answers_again(dump(one) if one else None)) for one in (stated, {**stated, "modelReadReceiptOrOutputBeforeTheAnswers": True}, None)]
             + [t8(late), t8(answers_again(dump({**stated, "date": None}))), seen("T8", edited("sort.json", lambda text: text + "\n"), commit=True), t8(unlike)],
             [PASS, FAIL, UNKNOWN, UNKNOWN, UNKNOWN, FAIL, FAIL]),
        case("T9: a departure; something left open; both; other text; a departure that was taken out again",
             [seen("T9", edited("ADDENDA.md", lambda _, text=text: text)) for text in (
                 "## Departure, 2027-01-05\n\nx\n", "## Left open, 2027-01-05\n\nx\n", "## Left open, 2027-01-05\n\nx\n\n## Departure, 2027-01-05\n\nx\n", "x\n")]
             + [seen("T9", edited("ADDENDA.md", lambda _: "## Departure, 2027-01-05\n\nx\n"), lambda step: (step.step / "ADDENDA.md").unlink(), commit=True)],
             [FAIL, UNKNOWN, FAIL, UNKNOWN, FAIL]),
        case("T10: the self-test fails; no reviews.json; a finding that is not answered; a review whose commit is behind the pilot; one said to be behind it; a "
             "commit that is not here; rows run with a harness that was not tested, and with one that was",
             [seen("T10", self_test_command=["/bin/echo", "1 of 2 cases as they should be."]),
              seen("T10", lambda step: (step.step / "reviews.json").unlink()), seen("T10", field("reviews.json", lambda data: data[0].update(answered=6))),
              seen("T10", field("reviews.json", lambda data: data.append(review))), seen("T10", field("reviews.json", lambda data: data[0].update(beforeThePilot=False))),
              seen("T10", field("reviews.json", lambda data: data[0].update(commit="1" * 40))), seen("T10", field(row, lambda data: data.update(harness="1" * 64))),
              seen("T10", field(row, lambda data: data.update(harness="1" * 64)), edited("runs/harness-tests.json", lambda _: dump([{"harness": "1" * 64, "verdict": PASS}])))],
             [FAIL, UNKNOWN, FAIL, FAIL, FAIL, UNKNOWN, FAIL, PASS]),
    ]


def cases():
    """Every case of this file, a list as replay.py's groups give."""
    found = [*form_cases(), *end_cases(), *beside_cases(), *addenda_cases()]
    with tempfile.TemporaryDirectory(prefix="telltale-step5-sort-") as scratch, replay.remembered():
        base = Path(scratch).resolve() / "world"
        step, few, said = make_sorted_world(base)
        found += sheet_cases(step, said) + before_cases(base, step)
        good, flows = flow_cases(base, step, few)
        return found + flows + expectation_cases(base, good, step)


def self_test():
    """The cases of this file alone. replay.py's self-test has them too."""
    return replay.counted_cases(replay.run_groups([cases]))


# ------------------------------------------------------------------------------------------------- main

def carried_out(step, command):
    """A command's result, with the lock looked at first."""
    try:
        replay.verify_lock(step)
        return command()
    except Exception as why:
        return replay.not_done(step, why)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("sheet", "answers", "forms-answers"):
        commands.add_parser(name).add_argument("--unfinished", action="store_true")
    commands.add_parser("forms").add_argument("--telltale")
    for name in ("tally", "check", "self-test"):
        commands.add_parser(name)
    given, step = parser.parse_args(), replay.Step()
    return carried_out(step, {
        "sheet": lambda: sheet(step, given.unfinished), "answers": lambda: answers(step, given.unfinished),
        "forms": lambda: forms(step, given.telltale), "forms-answers": lambda: forms_answers(step, given.unfinished),
        "tally": lambda: tally(step), "check": lambda: check(step), "self-test": self_test}[given.command])


if __name__ == "__main__":
    sys.exit(main())
