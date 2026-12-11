"""Checks E1 to E4 and E7 of ACCEPTANCE.md on the receipts kept in before/ and after/.

    python3 experiments/phase3-step8/check.py

It makes nothing again: it reads the receipts in before/<pull request>/ and after/<pull request>/,
and step 7's outputs of the two checks in experiments/phase3-step7/runner/<pull request>/ for what
908's receipt is to say. One line for each expectation. It ends with 1 if one is not met.
"""
import json
import pathlib
import re
import sys

here = pathlib.Path(__file__).parent
runner = here.parent / "phase3-step7" / "runner"
PRS = ["977", "966", "964", "911", "908"]
HEADING = "## With a small change on each changed line"


def read(folder, pr, name="receipt.md"):
    return (here / folder / pr / name).read_bytes()


def lines(folder, pr):
    return read(folder, pr).decode().rstrip("\n").split("\n")


def outside_code(line):
    """A line of a summary without its code spans, which never run across lines."""
    return re.sub(r"(`+).+?\1", " ", line)


def e1():
    said = lines("after", "908")
    mutants = json.loads((runner / "908" / "mutants.json").read_text())
    reason = mutants["reason"]
    changes = sum(len(line["mutants"]) for file in mutants["files"] for line in file["lines"])
    listed = [line for line in said if line.startswith("  - ")]
    wrong = []
    if sum(line.count(reason) for line in said) != 1 or f"**Nothing was judged.** `{reason}`" not in said:
        wrong.append("the reason is not given once, where nothing was judged")
    if "**Not determinable on 5 of 5 lines, each change for the reason above:**" not in said:
        wrong.append("no heading that says 'for the reason above'")
    # A change with no reason is one line that ends with its second span: a reason would follow it, or a line of its own.
    if len(listed) != changes or not all(line.endswith("`") and "`: " not in line for line in listed) \
            or any(line.startswith("    ") for line in said):
        wrong.append(f"{len(listed)} changes listed, of {changes}, not each one line with no reason")
    if "None of them gave an answer: 7 of 7 changes are not determinable, on 5 of 5 lines." not in said \
            or any(line.startswith("|") for line in said):
        wrong.append("not the sentence of L2 in place of the tables")
    return not wrong, "; ".join(wrong) or f"reason once; 'for the reason above'; {len(listed)} of {changes} changes one line each, no reason; L2's sentence, no table"


def e2():
    tables = [line for line in lines("after", "966") if line.startswith("|")]
    return not tables, f"{len(tables)} lines of a table in 966's receipt after"


def e3():
    same_md = [pr for pr in ("977", "964", "911") if read("before", pr) == read("after", pr)]
    same_rest = [pr for pr in PRS if all(read("before", pr, name) == read("after", pr, name) for name in ("receipt.json", "receipt.sarif"))]
    return len(same_md) == 3 and len(same_rest) == 5, (
        f"receipt.md the same bytes for {len(same_md)} of 3 (977, 964, 911); receipt.json and receipt.sarif for {len(same_rest)} of 5")


def e4():
    counts = {pr: (len(lines("before", pr)), len(lines("after", pr))) for pr in PRS}
    short = [pr for pr, (_, after) in counts.items() if after <= 47]
    return len(short) == 5, f"{len(short)} of 5 at most 47 lines: " + ", ".join(f"{pr} {b}->{a}" for pr, (b, a) in counts.items())


def denominators(said):
    """R4 of Phase 2: in the mutation section, outside code, every number is a part with its whole on its line (the part
    no more than the whole), or the whole the section opens with, or the whole of a list ("N in all")."""
    wrong = []
    for line in said[said.index(HEADING):]:
        rest = outside_code(line)
        for part, whole in re.findall(r"\b(\d+) of (?:the |those |these )?(\d+)\b", rest):
            if int(part) > int(whole):
                wrong.append(f"{part} of {whole}")
        rest = re.sub(r"\b\d+ of (?:the |those |these )?\d+\b", "", rest)
        rest = re.sub(r"^\d+ lines were added or changed|\b\d+ in all\b", "", rest)
        if re.search(r"\d", rest):
            wrong.append(line.strip()[:80])
    return wrong


def e7():
    counted = [pr for pr in PRS if not denominators(lines("after", pr))]
    word = re.compile(r"\b(pass|passed|score)\b", re.I)
    # A line of the receipt's own words with one of them is new if the receipt before had no such line.
    new = {pr: [line for line in map(outside_code, lines("after", pr)) if word.search(line)
                and line not in map(outside_code, lines("before", pr))] for pr in PRS}
    kept = [pr for pr in PRS if not new[pr]]
    return len(counted) == 5 and len(kept) == 5, (
        f"every number in the mutation section has its whole in {len(counted)} of 5; no new line with pass, passed or score "
        f"in {len(kept)} of 5" + "".join(f"; {pr}: {new[pr]}" for pr in PRS if new[pr]))


def main():
    met = True
    for name, check in [("E1", e1), ("E2", e2), ("E3", e3), ("E4", e4), ("E7", e7)]:
        ok, evidence = check()
        met &= ok
        print(f"{name} {'pass' if ok else 'fail'}: {evidence}")
    return 0 if met else 1


if __name__ == "__main__":
    sys.exit(main())
