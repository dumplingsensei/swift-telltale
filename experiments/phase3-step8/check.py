"""Checks E1 to E4 and E7 of ACCEPTANCE.md on the receipts kept in before/ and after/.

    python3 experiments/phase3-step8/check.py
    python3 experiments/phase3-step8/check.py --self-test

It makes nothing again: it reads the receipts in before/<pull request>/ and after/<pull request>/,
and step 7's outputs of the two checks in experiments/phase3-step7/runner/<pull request>/ for what
908's receipt is to say. One line for each expectation. It ends with 1 if one is not met.

With --self-test it reads the same files, spoils copies of them in memory in ways a receipt could be
wrong, and runs on each copy the expectation that is to catch it. One line for each; it ends with 1
if a spoiled copy still passes, or if the files as they are do not.
"""
import json
import pathlib
import re
import sys

here = pathlib.Path(__file__).parent
runner = here.parent / "phase3-step7" / "runner"
PRS = ["977", "966", "964", "911", "908"]
HEADING = "## With a small change on each changed line"
NAMES = ["receipt.md", "receipt.json", "receipt.sarif"]


def kept():
    """The kept files, by "<folder>/<pull request>/<name>", as bytes."""
    return {f"{folder}/{pr}/{name}": (here / folder / pr / name).read_bytes()
            for folder in ("before", "after") for pr in PRS for name in NAMES}


def lines(files, folder, pr):
    """The lines of a receipt.md, which ends with one line break: the last empty piece after it is not a line."""
    text = files[f"{folder}/{pr}/receipt.md"].decode()
    said = text.split("\n")
    return said[:-1] if said and said[-1] == "" else said


def receipt(files, folder, pr):
    return json.loads(files[f"{folder}/{pr}/receipt.json"])


def outside_code(line):
    """A line without its code spans, as Markdown reads them: a run of backticks opens one that the next run of as many
    ends, and a run with no such end is text. Python's characters are Unicode scalars, which is how Markdown counts
    backticks. The receipt never lets a span run across lines."""
    out, i = [], 0
    while i < len(line):
        if line[i] != "`":
            out.append(line[i])
            i += 1
            continue
        run = len(line[i:]) - len(line[i:].lstrip("`"))
        end = next((m.start() for m in re.finditer(r"`+", line[i + run:]) if len(m.group()) == run), None)
        if end is None:
            out.append(line[i:i + run])
            i += run
        else:
            out.append(" ")
            i += run + end + run
    return "".join(out)


# What the receipt writes for a line and a change, as Receipt.code and Receipt.change write them. The text here is
# ASCII and has no line break, so a character is a scalar and a Swift character alike.
def code(text, at_most=90):
    plain = "".join(" " if c in "\n\r\x0b\x0c\x85  " or ord(c) < 32 or 127 <= ord(c) < 160 else c for c in text)
    if len(plain) > at_most:
        plain = plain[:at_most - 1] + "…"
    if plain.strip(" ") == "":
        return "(nothing)"
    longest = max((len(run) for run in re.findall(r"`+", plain)), default=0)
    fence = "`" * (longest + 1)
    pad = " " if plain[0] in "` " or plain[-1] in "` " else ""
    return fence + pad + plain + pad + fence


def change(before, after, at_most=60):
    if len(before) > at_most or len(after) > at_most:
        common = 0
        for b, a in zip(before, after):
            if b != a:
                break
            common += 1
        cut = max(0, common - 12)
        if cut > 0:
            before, after = "…" + before[cut:], "…" + after[cut:]
    return code(before, at_most) + " to " + code(after, at_most)


def table_lines(said):
    """Lines of a table in any form: a pipe outside code, which every row and delimiter row of a table has, with
    leading pipes or without, or a count of nought, which no line of the receipt has but a table's."""
    return [line for line in said if "|" in outside_code(line) or re.search(r"\b\d+ of 0\b", outside_code(line))]


def e1(files):
    said = lines(files, "after", "908")
    reason = json.loads((runner / "908" / "mutants.json").read_text())["reason"]
    check = receipt(files, "after", "908")["withEachLineChanged"]
    counts, total = check["lines"], check["mutants"]["total"]
    unknown = check["notDeterminable"]
    changes = [c for line in unknown for c in line["changes"]]
    wrong = []
    if sum(line.count(reason) for line in said) != 1 or f"**Nothing was judged.** `{reason}`" not in said:
        wrong.append("the reason is not given once, where nothing was judged")
    heading = f"**Not determinable on {len(unknown)} of {counts['withMutants']} lines, each change for the reason above:**"
    # The list as the receipt renders the lines and changes receipt.json records, each change on one line with nothing
    # after it, and the same as the list before this step with each change's reason taken off.
    rendered = []
    for line in unknown:
        rendered.append("- " + code(f"{line['path']}:{line['line']}", 120) + " " + code(line["text"]))
        rendered += ["  - " + change(c["before"], c["after"]) for c in line["changes"]]
    old = lines(files, "before", "908")
    start = old.index(f"**Not determinable on {len(unknown)} of {counts['withMutants']} lines:**") + 2
    stripped = [re.sub(r": not determinable:.*$", "", line) for line in old[start:] if not line.startswith("    ")]
    if heading not in said:
        wrong.append("no heading that says 'for the reason above'")
    elif said[said.index(heading) + 1:] != [""] + rendered or rendered != stripped:
        wrong.append("the list is not the lines and the "
                     f"{len(changes)} changes receipt.json records, each change one line with no reason, and nothing after")
    sentence = (f"None of them gave an answer: {check['mutants']['notDeterminable']} of {total} changes are not determinable, "
                f"on {counts['notDeterminable']} of {counts['withMutants']} lines.")
    opening = (f"- for {counts['withMutants']} of {counts['changed']} small changes were listed, {total} in all, "
               "to see whether a test fails.")
    at = said.index(opening) if opening in said else -1
    if at < 0 or said[at + 1:at + 5] != ["", sentence, "", heading] or table_lines(said):
        wrong.append("not the sentence of L2 in the tables' place, with no table")
    return not wrong, "; ".join(wrong) or (
        f"reason once; 'for the reason above'; the {len(changes)} changes receipt.json records, one line each with no "
        f"reason, as before less their reasons; L2's sentence where the tables were, no table")


def e2(files):
    said = lines(files, "after", "966")
    changed = receipt(files, "after", "966")["withEachLineChanged"]["lines"]["changed"]
    last = f"- for 0 of {changed} small changes were listed, 0 in all, to see whether a test fails."
    tables = table_lines(said)
    written = [line for line in said if line.strip()]
    wrong = []
    if tables:
        wrong.append(f"{len(tables)} lines of a table")
    if not written or written[-1] != last:
        wrong.append("something after the line that says 0 in all")
    if any(line.startswith("None of them") for line in said):
        wrong.append("the sentence of L2")
    return not wrong, "; ".join(wrong) or "no line of a table in 966's receipt after, and nothing after the line that says 0 in all"


def e3(files):
    same_md = [pr for pr in ("977", "964", "911") if files[f"before/{pr}/receipt.md"] == files[f"after/{pr}/receipt.md"]]
    same_rest = [pr for pr in PRS
                 if all(files[f"before/{pr}/{name}"] == files[f"after/{pr}/{name}"] for name in ("receipt.json", "receipt.sarif"))]
    return len(same_md) == 3 and len(same_rest) == 5, (
        f"receipt.md the same bytes for {len(same_md)} of 3 (977, 964, 911); receipt.json and receipt.sarif for {len(same_rest)} of 5")


def e4(files):
    # Lines as `wc -l` counts them: every line break, so that blank lines at the end count too.
    counts = {pr: tuple(files[f"{folder}/{pr}/receipt.md"].count(b"\n") for folder in ("before", "after")) for pr in PRS}
    short = [pr for pr, (_, after) in counts.items() if after <= 47]
    return len(short) == 5, f"{len(short)} of 5 at most 47 lines: " + ", ".join(f"{pr} {b}->{a}" for pr, (b, a) in counts.items())


def denominators(said):
    """R4 of Phase 2, on the whole receipt: outside code, every number is a part with its whole on its line (the part no
    more than the whole), or the whole the mutation section opens with, or the whole of a list ("N in all"). Three
    phrases of the first section give a whole that is not written "N of M", and are let through narrowly:

    - "Without it, of those N by name:" where the same line has "N of M tests pass": N is that part, and the whole of
      the list that follows;
    - that list's items, "- K fail:", "- K fails:", "- K is in no report ..." and "- K are in no report ...": parts of
      that N, each at most N, and together at most N;
    - "Kept: C of them as tests or manifests, and D as no target's" after "undone for this: A of B" on the same line:
      parts of B, with A + C + D equal to B.
    """
    wrong, by_name, named = [], None, 0
    for line in said:
        rest = outside_code(line)
        if by_name is not None:
            item = re.match(r"^- (\d+) (?:fails?:|(?:is|are) in no report of the tests\b)", rest)
            if item:
                named += int(item.group(1))
                if named > by_name:
                    wrong.append(f"{named} by name of {by_name}")
                rest = rest[item.end():]
            elif rest.strip() and not rest.startswith("  - "):
                by_name = None
        name = re.search(r"\b(\d+) of (\d+) tests pass\. Without it, of those (\d+) by name:", rest)
        if name:
            if name.group(1) != name.group(3):
                wrong.append(f"of those {name.group(3)}, of {name.group(1)}")
            by_name, named = int(name.group(3)), 0
            rest = rest.replace(name.group(0), f"{name.group(1)} of {name.group(2)} tests pass.")
        kept = re.search(r"undone for this: (\d+) of (\d+)\. Kept: (\d+) of them as tests or manifests, and (\d+) as no target's", rest)
        if kept:
            a, b, c, d = map(int, kept.groups())
            if a + c + d != b:
                wrong.append(f"{a} undone, {c} and {d} kept, of {b}")
            rest = rest.replace(kept.group(0), f"undone for this: {a} of {b}.")
        for part, whole in re.findall(r"\b(\d+) of (?:the |those |these )?(\d+)\b", rest):
            if int(part) > int(whole):
                wrong.append(f"{part} of {whole}")
        rest = re.sub(r"\b\d+ of (?:the |those |these )?\d+\b", "", rest)
        rest = re.sub(r"^\d+ lines were added or changed|\b\d+ in all\b", "", rest)
        if re.search(r"\d", rest):
            wrong.append(line.strip()[:80])
    return wrong


def e7(files):
    faults = {pr: denominators(lines(files, "after", pr)) for pr in PRS}
    counted = [pr for pr in PRS if not faults[pr]]
    word = re.compile(r"\b(pass|passed|score)\b", re.I)
    # A line of the receipt's own words with one of them is new if the receipt before had no such line.
    new = {pr: [line for line in map(outside_code, lines(files, "after", pr)) if word.search(line)
                and line not in map(outside_code, lines(files, "before", pr))] for pr in PRS}
    kept = [pr for pr in PRS if not new[pr]]
    return len(counted) == 5 and len(kept) == 5, (
        f"every number outside code has its whole in {len(counted)} of 5; no new line with pass, passed or score "
        f"in {len(kept)} of 5" + "".join(f"; {pr}: {faults[pr]}" for pr in PRS if faults[pr])
        + "".join(f"; {pr}: {new[pr]}" for pr in PRS if new[pr]))


CHECKS = [("E1", e1), ("E2", e2), ("E3", e3), ("E4", e4), ("E7", e7)]


def main():
    files, met = kept(), True
    for name, check in CHECKS:
        ok, evidence = check(files)
        met &= ok
        print(f"{name} {'pass' if ok else 'fail'}: {evidence}")
    return 0 if met else 1


def spoiled(files, key, edit):
    """A copy of the files with one receipt.md changed by `edit`, which takes and gives its text."""
    copy = dict(files)
    text = copy[key].decode()
    changed = edit(text)
    assert changed != text, f"the edit of {key} changed nothing"
    copy[key] = changed.encode()
    return copy


def replace(old, new):
    def edit(text):
        assert old in text, f"no {old!r} to replace"
        return text.replace(old, new, 1)
    return edit


def self_test():
    files = kept()
    expectations = dict(CHECKS)
    plain = [name for name, check in CHECKS if not check(files)[0]]
    print(f"as kept: {len(CHECKS) - len(plain)} of {len(CHECKS)} expectations pass" + (f" (not {', '.join(plain)})" if plain else ""))
    tamperings = [
        ("E1", "908: one change's after text is another", "after/908/receipt.md",
         replace("  - `false` to `true`\n", "  - `false` to `false`\n")),
        ("E1", "908: one change line left out and another given twice, still seven", "after/908/receipt.md",
         replace("  - `false` to `true`\n", "  - `type is ParsableCommand.Type` to `!(type is ParsableCommand.Type)`\n")),
        ("E1", "908: a reason after one change", "after/908/receipt.md",
         replace("  - `false` to `true`\n", "  - `false` to `true`: not determinable: `a reason`\n")),
        ("E1", "908: the sentence of L2 after the list, not in the tables' place", "after/908/receipt.md",
         lambda text: text.replace(
             "None of them gave an answer: 7 of 7 changes are not determinable, on 5 of 5 lines.\n\n", "", 1)
         + "\nNone of them gave an answer: 7 of 7 changes are not determinable, on 5 of 5 lines.\n"),
        ("E2", "966: a table with no leading pipes after the last line", "after/966/receipt.md",
         lambda text: text + "\nOf those 0 of 7 lines | Lines\n---|---\na test caught every change listed for the line | 0 of 0\n"),
        ("E2", "966: rows of noughts with no pipe at all", "after/966/receipt.md",
         lambda text: text + "\na test caught it: 0 of 0\n"),
        ("E2", "966: the sentence of L2 in the tables' place", "after/966/receipt.md",
         lambda text: text + "\nNone of them gave an answer: 0 of 0 changes are not determinable, on 0 of 0 lines.\n"),
        ("E4", "966: 25 blank lines after its end", "after/966/receipt.md",
         lambda text: text + "\n" * 25),
        ("E7", "966: 'undone for this: 1 of 7' as 'undone for this: 1'", "after/966/receipt.md",
         replace("undone for this: 1 of 7.", "undone for this: 1.")),
        ("E7", "966: '572 of 572 tests pass' as '572 tests pass'", "after/966/receipt.md",
         replace("With the change, 572 of 572 tests pass.", "With the change, 572 tests pass.")),
        ("E7", "908: a kept file left out of the count of files", "after/908/receipt.md",
         replace("and 1 as no target's", "and 2 as no target's")),
    ]
    missed = 0
    for name, what, key, edit in tamperings:
        ok, evidence = expectations[name](spoiled(files, key, edit))
        missed += ok
        print(f"{'caught' if not ok else 'NOT CAUGHT'} by {name}: {what}" + (f" ({evidence})" if not ok else ""))
    print(f"{len(tamperings) - missed} of {len(tamperings)} spoiled copies caught")
    return 1 if missed or plain else 0


if __name__ == "__main__":
    sys.exit(self_test() if sys.argv[1:] == ["--self-test"] else main())
