#!/usr/bin/env python3
"""Phase 3, step 5: Q2 and Q3 of ACCEPTANCE.md. Receipts of every output of the two checks kept in this
repository, made by main's tool and by this step's, compared.

    git worktree add --detach .work/phase3-step5/main <main's commit>
    (cd .work/phase3-step5/main && swift build -j 4 --product telltale)
    swift build -j 4 --product telltale
    python3 experiments/phase3-step5/compare.py      # writes comparison.json; a few seconds, builds nothing

Each output is made into a receipt alone, and each pair kept together is made into one receipt. An
output is found by the schema it names.
"""
import difflib
import json
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WORK = ROOT / ".work" / "phase3-step5"
OLD = WORK / "main" / ".build" / "debug" / "telltale"
NEW = ROOT / ".build" / "debug" / "telltale"
WIDTH = 150
LEADS = ("**Not determinable.** ", "**Nothing was judged.** ")
NOT_TAKEN = {}  # JSON files under experiments/ that are not outputs of the two checks, with why


def kind(path):
    """"mutants" or "fail-before" for an output of the two checks, and otherwise why the file is not one."""
    try:
        data = json.loads(path.read_text())
    except (ValueError, UnicodeDecodeError) as error:
        return f"not read: {type(error).__name__}"
    schema = data.get("schema", "") if isinstance(data, dict) else ""
    if schema.startswith("telltale.mutants/"):
        return "mutants"
    if schema.startswith("telltale.failBefore/"):
        return "fail-before"
    return f"schema {schema or 'none'}"


def cases():
    """Each output alone, and each pair kept together: in one folder as <name>.mutants.json and
    <name>.fail-before.json, or as mutants.json and fail-before.json."""
    found = {}
    for path in sorted((ROOT / "experiments").rglob("*.json")):
        what = kind(path)
        if what in ("mutants", "fail-before"):
            found[path] = what
        else:
            NOT_TAKEN[str(path.relative_to(ROOT))] = what
    out = [({what: path}, str(path.relative_to(ROOT))) for path, what in found.items()]
    for path, what in found.items():
        if what != "mutants":
            continue
        for partner in (path.with_name(path.name.replace("mutants", "fail-before")),):
            if partner != path and found.get(partner) == "fail-before":
                out.append(({"mutants": path, "fail-before": partner}, f"{path.relative_to(ROOT)} with {partner.name}"))
    return out


def receipt(tool, inputs, folder):
    arguments = [str(tool), "receipt", "--out-dir", str(folder)]
    for what, path in inputs.items():
        arguments += [f"--{what}", str(path)]
    done = subprocess.run(arguments, capture_output=True, text=True)
    # A message names the output by its path: kept relative to the repository, so no path of this machine is kept.
    return done.returncode, done.stderr.strip().replace(str(ROOT) + "/", "")


def spans(text):
    """The contents of the code spans `text` is made of, one space between each two, as Markdown reads
    them; None if it is not only that."""
    contents, at = [], 0
    while True:
        fence = len(text[at:]) - len(text[at:].lstrip("`"))
        if fence == 0:
            return None
        end = at + fence
        while True:
            close = text.find("`" * fence, end)
            if close < 0:
                return None
            # The closing run must be of exactly that many backticks.
            if text[close + fence:close + fence + 1] != "`":
                break
            end = close + len(text[close:]) - len(text[close:].lstrip("`"))
        content = text[at + fence:close]
        if len(content) > 1 and content[0] == " " and content[-1] == " " and content.strip(" "):
            content = content[1:-1]
        contents.append(content)
        at = close + fence
        if at == len(text):
            return contents
        if text[at] != " ":
            return None
        at += 1


def code_span(content):
    """A code span of `content` as `Receipt.code` makes one of a text it does not cut."""
    longest = run = 0
    for character in content:
        run = run + 1 if character == "`" else 0
        longest = max(longest, run)
    fence = "`" * (longest + 1)
    pad = " " if content[:1] in ("`", " ") or content[-1:] in ("`", " ") else ""
    return fence + pad + content + pad + fence


def expected(old):
    """What this step is to make of main's summary: a reason after one of the two leads that main cut
    into several spans is one span, where the whole line then fits. Nothing else changes."""
    lines, out, index = old.split("\n"), [], 0
    while index < len(lines):
        line = lines[index]
        if line.startswith(LEADS):
            end = index + 1
            while end < len(lines) and lines[end] != "":
                end += 1
            lead = next(one for one in LEADS if line.startswith(one))
            # A line is broken at a space, which the break takes out; these lines have no indent to add.
            parts = spans(" ".join(lines[index:end])[len(lead):])
            whole = lead + code_span(" ".join(parts)) if parts and len(parts) > 1 else None
            if whole is not None and len(whole) <= WIDTH:
                out.append(whole)
            else:
                out += lines[index:end]
            index = end
        else:
            out.append(line)
            index += 1
    return "\n".join(out)


def main():
    # Receipts of an earlier run of this, which `telltale receipt` would not write over.
    shutil.rmtree(WORK / "receipts", ignore_errors=True)
    results = []
    for number, (inputs, name) in enumerate(cases()):
        folders = {side: WORK / "receipts" / side / str(number) for side in ("old", "new")}
        made = {side: receipt(tool, inputs, folders[side]) for side, tool in (("old", OLD), ("new", NEW))}
        result = {"case": name, "status": [made["old"][0], made["new"][0]]}
        if made["old"][0] != 0 or made["new"][0] != 0:
            result["same"] = made["old"] == made["new"]
            result["refused"] = made["old"][1][:200]
            results.append(result)
            continue
        old, new = ((folders[side] / "receipt.md").read_text() for side in ("old", "new"))
        result["jsonAndSarifSame"] = all(
            (folders["old"] / f).read_bytes() == (folders["new"] / f).read_bytes() for f in ("receipt.json", "receipt.sarif"))
        result["mdSame"] = old == new
        result["mdAsExpected"] = new == expected(old)
        # The lines of the new summary that are not where main's has them. A line's length is counted in code
        # points, of which a line has at least as many as the characters `wrapped` counts.
        matcher = difflib.SequenceMatcher(a=old.split("\n"), b=new.split("\n"), autojunk=False)
        changed = [line for tag, _, _, start, end in matcher.get_opcodes() if tag != "equal" for line in new.split("\n")[start:end]]
        result["changedLines"] = len(changed)
        result["longestChangedLine"] = max((len(line) for line in changed), default=0)
        result["lines"] = [old.count("\n"), new.count("\n")]
        results.append(result)

    read = [r for r in results if "mdSame" in r]
    refused = [r for r in results if "refused" in r]
    summary = {
        "JSON files under experiments/ that are no output of the two checks": len(NOT_TAKEN),
        "of them not read as JSON": [path for path, why in NOT_TAKEN.items() if why.startswith("not read")],
        "receipts": len(results),
        "made by both": len(read),
        "refused by both alike": sum(r["same"] for r in refused),
        "refused otherwise": [r["case"] for r in refused if not r["same"]],
        "receipt.json and receipt.sarif the same": sum(r["jsonAndSarifSame"] for r in read),
        "receipt.md the same": sum(r["mdSame"] for r in read),
        "receipt.md as Q2 allows": sum(r["mdAsExpected"] for r in read),
        "receipt.md not as Q2 allows": [r["case"] for r in read if not r["mdAsExpected"]],
        "changed lines longer than the width": [r["case"] for r in read if r["longestChangedLine"] > WIDTH],
        "summaries with more lines than main's": [r["case"] for r in read if r["lines"][1] > r["lines"][0]],
    }
    (HERE / "comparison.json").write_text(json.dumps({"summary": summary, "results": results, "notTaken": NOT_TAKEN}, indent=1) + "\n")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
