#!/usr/bin/env python3
"""Q1 of ACCEPTANCE.md: what the tool gave in an earlier step, does it give it now?

    python3 experiments/phase4-step1/q1.py       # writes runs/q1.json

It reads files only, and runs nothing. For each case of regression/run.py
with an output an earlier step kept, it compares what the tool gives now,
as regression/expected/ holds it, with that kept output, byte for byte once
the commit ids and the hash of the mutation tool's binary are set aside:
the kept output's commit and merge base are put in place by the ones of now,
and both hashes by one placeholder. The bytes decide: any difference in bytes
is a difference, a line break or a last line break among them. To say what it
is, it then lists each field of a JSON output that differs, or each line of a
receipt that differs with its line break, with the value then and now; a
difference in bytes that neither shows is listed as "(bytes)", from the first
byte that differs. An output there only then or only now is a difference too.
It compares the exit status too, where the earlier step's acceptance.json
recorded it; a case with no output then or now is compared by its exit status
alone. Each difference names the step whose report accounts for it, from
ACCOUNTED below; a difference with no entry there is listed as unaccounted.
"""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EXPECTED = ROOT / "regression" / "expected"
EXPERIMENTS = ROOT / "experiments"
PLACEHOLDER = "<the sha256 of the mutation tool's binary>"

STEP9 = ["printed-quiet", "printed-noticed", "printed-skip", "crash-xctest", "crash-swift-testing", "same-name",
         "skips-itself", "skips-without", "skips-without-printed", "exits-early", "split-declaration", "tests-in-library",
         "st-touched", "st-left-out", "odd-declarations", "nested-class", "st-switched-off", "inherited-in-support",
         "inherited-across-targets", "fixture-outside", "fixture-alone", "root-tests",
         "failing-with", "tests-not-run", "added-file", "tests-only", "one-left-out"]
STEP4 = ["fixture", "early", "no-coverage", "resumed", "capture", "failing", "unblamable", "other-baseline"]
NOTHING = ["text-only", "tests-only", "comment-only", "source", "broken-manifest"]


def kept_cases():
    """(case of regression/run.py, the step, the kept file or None, its file name now, the step's name of the run)."""
    cases = [(f"fail-before/{name}", "phase1-step9", f"outputs/{name}.json", "fail-before.json", name) for name in STEP9]
    cases += [(f"mutants/{name}", "phase1-step4", f"outputs/{name}.json", "mutants.json", name) for name in STEP4]
    for name in NOTHING:
        for check in ("fail-before", "mutants"):
            cases.append((f"{check}/p3-{name}", "phase3-step3", f"outputs/{name}.{check}.json", f"{check}.json", f"{name}.{check}"))
    for name in ("text-only", "tests-only"):
        cases.append((f"receipt/p3-{name}", "phase3-step3", f"outputs/{name}.receipt.md", "receipt.md", None))
    return cases


# What accounts for a difference: (case, field) -> the step and what its report says. Filled in from the
# reports after the differences were seen; a difference with no entry here is unaccounted.
IMPORT = ("step 1 of Phase 3 (experiments/phase3/REPORT.md, 'Test code is told by an import'): the reason says "
          "'names XCTest or Testing in an import' since then; experiments/phase3-step3/REPORT.md ('The words of one "
          "reason') found the same difference in these three outputs")
NOTHING_TO_UNDO = ("step 3 of Phase 3 (experiments/phase3-step3/REPORT.md): a change with nothing to undo is not built "
                   "and counts 0 of 0 tests; that report names it for this output ('The count of tests of a fixture "
                   "changed alone' and 'of a change to tests only')")
ACCOUNTED = {
    ("fail-before/tests-in-library", "reason"): IMPORT,
    ("fail-before/inherited-in-support", "reason"): IMPORT,
    ("fail-before/inherited-across-targets", "reason"): IMPORT,
    ("fail-before/fixture-alone", "tests.passedWithTheChange"): NOTHING_TO_UNDO,
    ("fail-before/fixture-alone", "tests.withTheChange"): NOTHING_TO_UNDO,
    ("fail-before/tests-only", "tests.passedWithTheChange"): NOTHING_TO_UNDO,
    ("fail-before/tests-only", "tests.withTheChange"): NOTHING_TO_UNDO,
    ("receipt/p3-text-only", "line 7"): (
        "step 5 of Phase 3 (experiments/phase3-step5/REPORT.md): the reason of a change with nothing to undo is one "
        "code span where its line fits; in the receipts of steps 3 and 4 it was two spans"),
}


def flat(value, path=""):
    """A JSON value as {path: leaf value}."""
    if isinstance(value, dict):
        out = {}
        for key, item in value.items():
            out.update(flat(item, f"{path}.{key}" if path else key))
        return out or {path: {}}
    if isinstance(value, list):
        out = {}
        for index, item in enumerate(value):
            out.update(flat(item, f"{path}[{index}]"))
        return out or {path: []}
    return {path: value}


def loaded(data):
    """The JSON value of the bytes, or None if they are not JSON."""
    try:
        return json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return None


def set_aside_json(data, then, now):
    """The kept bytes with their commit ids put in place by the ones of now, and the binary's hash by the
    placeholder. `then` and `now` are the two outputs' JSON values, or None where an output is not JSON."""
    then, now = then if isinstance(then, dict) else {}, now if isinstance(now, dict) else {}
    for key in ("commit", "mergeBase"):
        if isinstance(then.get(key), str) and isinstance(now.get(key), str) and then[key]:
            data = data.replace(then[key].encode(), now[key].encode())
    found = (then.get("tool") or {}).get("executableSHA256") if isinstance(then.get("tool"), dict) else None
    if isinstance(found, str) and found:
        data = data.replace(found.encode(), PLACEHOLDER.encode())
    return data


def short_ids(step, base):
    """The commit and merge base of the kept fail-before output of a receipt's case, and of the expected one, as
    [(then, now)] of their first nine characters; and a note if they cannot be had."""
    then = loaded(((EXPERIMENTS / step / "outputs" / f"{base}.fail-before.json").read_bytes())
                  if (EXPERIMENTS / step / "outputs" / f"{base}.fail-before.json").is_file() else b"")
    now = loaded(((EXPECTED / f"fail-before/p3-{base}" / "fail-before.json").read_bytes())
                 if (EXPECTED / f"fail-before/p3-{base}" / "fail-before.json").is_file() else b"")
    pairs = []
    for key in ("commit", "mergeBase"):
        if isinstance(then, dict) and isinstance(now, dict) and isinstance(then.get(key), str) \
                and isinstance(now.get(key), str) and then[key]:
            pairs.append((then[key][:9], now[key][:9]))
    note = None if len(pairs) == 2 else "the commit ids could not all be had from the fail-before outputs then and now, so not all were set aside"
    return pairs, note


def status_then(step, run_name):
    runs = json.loads((EXPERIMENTS / step / "acceptance.json").read_text())["runs"]
    return runs.get(run_name, {}).get("exit_status")


def line_differences(then, now):
    """The lines that differ, each with its line break, so that a line break that differs is a difference too."""
    a = then.decode("utf-8", errors="replace").splitlines(keepends=True)
    b = now.decode("utf-8", errors="replace").splitlines(keepends=True)
    out = []
    for index in range(max(len(a), len(b))):
        x = a[index] if index < len(a) else "(absent)"
        y = b[index] if index < len(b) else "(absent)"
        if x != y:
            out.append({"field": f"line {index + 1}", "then": x.rstrip("\n") if x.endswith("\n") and y.endswith("\n") else x,
                        "now": y.rstrip("\n") if x.endswith("\n") and y.endswith("\n") else y})
    return out


def first_byte_that_differs(then, now):
    for index, (x, y) in enumerate(zip(then, now)):
        if x != y:
            return index
    return min(len(then), len(now))


def compare(case, step, kept, name, run_name):
    """Compares the output kept then with the expected file now, by their bytes once the commit ids and the hash are
    set aside; any difference in bytes is a difference, and the fields or lines that differ are listed to say what
    it is. Where neither then nor now is there an output, the exit status alone is compared."""
    now_folder = EXPECTED / case
    now_path = now_folder / name
    kept_path = EXPERIMENTS / step / kept
    entry = {"case": case, "kept": f"experiments/{step}/{kept}"}
    status = status_then(step, run_name) if run_name else None
    status_now = None
    if (now_folder / "exit-status").is_file():
        text = (now_folder / "exit-status").read_text().strip()
        status_now = int(text) if text.lstrip("-").isdigit() else text
    differences = []
    if status is not None and status != status_now:
        differences.append({"field": "exit status", "then": status, "now": status_now})
    entry["exit status"] = {"then": status, "now": status_now} if status is not None else "not recorded then"
    has_then, has_now = kept_path.is_file(), now_path.is_file()
    entry["compared by"] = ("the bytes of the output" if has_then and has_now else
                            "the exit status alone: there is no output then or now" if not has_then and not has_now else
                            "the output's presence: there is one only " + ("then" if has_then else "now"))
    if not has_then:
        entry["kept output"] = "none: the earlier step kept no output for this run"
        if run_name:
            entry["note"] = f"the earlier run's record says it ended with {status} and kept no output"
    if has_then and not has_now:
        differences.append({"field": name, "then": "an output was written", "now": "no output is written"})
    elif has_now and not has_then:
        differences.append({"field": name, "then": "no output was written", "now": "an output is written"})
    elif not has_then and not has_now and status is None:
        differences.append({"field": "(nothing)", "then": "no output and no exit status recorded",
                            "now": "nothing to compare with"})
    elif has_then and has_now:
        then_bytes, now_bytes = kept_path.read_bytes(), now_path.read_bytes()
        if name.endswith(".json"):
            then, now = loaded(then_bytes), loaded(now_bytes)
            then_bytes = set_aside_json(then_bytes, then, now)
            hash_now = (now.get("tool") or {}).get("executableSHA256") if isinstance(now, dict) and isinstance(now.get("tool"), dict) else None
            if isinstance(hash_now, str) and hash_now:
                now_bytes = now_bytes.replace(hash_now.encode(), PLACEHOLDER.encode())
            if then is None or now is None:
                entry["note"] = "the output " + ("then" if then is None else "now") + " is not JSON; its lines are compared"
        else:
            pairs, note = short_ids(step, case.split("/p3-")[1])
            for old, new in pairs:
                then_bytes = then_bytes.replace(old.encode(), new.encode())
            if note:
                entry["note"] = note
        if then_bytes != now_bytes:
            explained = []
            if name.endswith(".json") and loaded(then_bytes) is not None and loaded(now_bytes) is not None:
                a, b = flat(loaded(then_bytes)), flat(loaded(now_bytes))
                for path in sorted(set(a) | set(b)):
                    if a.get(path, "(absent)") != b.get(path, "(absent)"):
                        explained.append({"field": path, "then": a.get(path, "(absent)"), "now": b.get(path, "(absent)")})
            else:
                explained = line_differences(then_bytes, now_bytes)
            if not explained:
                at = first_byte_that_differs(then_bytes, now_bytes)
                explained = [{"field": "(bytes)", "then": f"{len(then_bytes)} bytes, from byte {at}: {then_bytes[at:at + 40]!r}",
                              "now": f"{len(now_bytes)} bytes, from byte {at}: {now_bytes[at:at + 40]!r}"}]
            differences += explained
    for difference in differences:
        why = ACCOUNTED.get((case, difference["field"])) or ACCOUNTED.get((case, "*"))
        difference["accounted for by"] = why or "UNACCOUNTED: no report found that says why"
    entry["result"] = "same" if not differences else "differs"
    entry["differences"] = differences
    return entry


def main():
    entries = [compare(*case) for case in kept_cases()]
    same = sum(1 for e in entries if e["result"] == "same")
    unaccounted = sorted({e["case"] for e in entries for d in e["differences"]
                          if d["accounted for by"].startswith("UNACCOUNTED")})
    by = [e["compared by"] for e in entries]
    record = {"compared": len(entries),
              "of them, with an output file kept by an earlier step": sum(1 for e in entries if "kept output" not in e),
              "of them, compared by their exit status alone, since neither then nor now is there an output":
                  by.count("the exit status alone: there is no output then or now"),
              "of them, with an output only then or only now": sum(1 for b in by if b.startswith("the output's presence")),
              "same": same, "differ": len(entries) - same,
              "differ, every difference accounted for": len(entries) - same - len(unaccounted),
              "differ, with a difference no report accounts for": len(unaccounted),
              "cases with a difference no report accounts for": unaccounted,
              "set aside": "the commit and merge base of each output (in a receipt, their first nine characters), "
                           "and the hash of the mutation tool's binary",
              "cases": entries}
    (HERE / "runs").mkdir(exist_ok=True)
    (HERE / "runs" / "q1.json").write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n")
    print(f"compared: {len(entries)} cases; {record['of them, with an output file kept by an earlier step']} with an "
          f"output file kept by an earlier step, {by.count('the exit status alone: there is no output then or now')} "
          f"by their exit status alone")
    print(f"same: {same} of {len(entries)}; differ: {len(entries) - same} of {len(entries)}; "
          f"with a difference no report accounts for: {len(unaccounted)} of {len(entries)}")
    for e in entries:
        if e["differences"]:
            print(e["case"])
            for d in e["differences"]:
                print(f"   {d['field']}: {json.dumps(d['then'], ensure_ascii=False)[:150]} -> "
                      f"{json.dumps(d['now'], ensure_ascii=False)[:150]}  [{d['accounted for by'][:60]}]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
