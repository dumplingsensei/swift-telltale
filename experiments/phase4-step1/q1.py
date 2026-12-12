#!/usr/bin/env python3
"""Q1 of ACCEPTANCE.md: what the tool gave in an earlier step, does it give it now?

    python3 experiments/phase4-step1/q1.py       # writes runs/q1.json

It reads files only, and runs nothing. For each case of regression/run.py
with an output an earlier step kept, it compares what the tool gives now,
as regression/expected/ holds it, with that kept output, byte for byte once
the commit ids and the hash of the mutation tool's binary are set aside:
the kept output's commit and merge base are put in place by the ones of now,
and both hashes by one placeholder. It compares the exit status too, where
the earlier step's acceptance.json recorded it. Where they differ it lists
each field that differs, with the value then and now, and the step whose
report accounts for it, from ACCOUNTED below; a difference with no entry
there is listed as unaccounted.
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


def set_aside_json(text, then, now):
    """The kept text with its commit ids put in place by the ones of now, and the binary's hash by the placeholder."""
    for key in ("commit", "mergeBase"):
        if key in then and key in now:
            text = text.replace(then[key], now[key])
    for document in (then,):
        found = (document.get("tool") or {}).get("executableSHA256")
        if found:
            text = text.replace(found, PLACEHOLDER)
    return text


def ids_of(step, check_name):
    """The commit and merge base of a kept output, and of the expected one, for a receipt's short ids."""
    then = json.loads((EXPERIMENTS / step / "outputs" / f"{check_name}.fail-before.json").read_text())
    return then


def status_then(step, run_name):
    runs = json.loads((EXPERIMENTS / step / "acceptance.json").read_text())["runs"]
    return runs.get(run_name, {}).get("exit_status")


def compare(case, step, kept, name, run_name):
    now_folder = EXPECTED / case
    now_path = now_folder / name
    entry = {"case": case, "kept": f"experiments/{step}/{kept}"}
    status = status_then(step, run_name) if run_name else None
    status_now = int((now_folder / "exit-status").read_text()) if (now_folder / "exit-status").exists() else None
    differences = []
    if status is not None and status != status_now:
        differences.append({"field": "exit status", "then": status, "now": status_now})
    entry["exit status"] = {"then": status, "now": status_now} if status is not None else "not recorded then"
    kept_path = EXPERIMENTS / step / kept
    if not kept_path.exists():
        recorded = json.loads((EXPERIMENTS / step / "acceptance.json").read_text())["runs"].get(run_name, {})
        entry["kept output"] = "none: the earlier step kept no output for this run"
        if now_path.exists():
            differences.append({"field": name, "then": "no output was written", "now": "an output is written"})
        entry["result"] = "same" if not differences else "differs"
        entry["differences"] = differences
        entry["note"] = f"the earlier run's record says it ended with {recorded.get('exit_status')} and kept no output"
        return entry
    if not now_path.exists():
        differences.append({"field": name, "then": "an output was written", "now": "no output is written"})
        entry.update({"result": "differs", "differences": differences})
        return entry
    then_text, now_text = kept_path.read_text(), now_path.read_text()
    if name.endswith(".json"):
        then, now = json.loads(then_text), json.loads(now_text)
        then_text = set_aside_json(then_text, then, now)
        now_text = now_text.replace((now.get("tool") or {}).get("executableSHA256") or PLACEHOLDER, PLACEHOLDER)
        if then_text != now_text:
            a, b = flat(json.loads(then_text)), flat(json.loads(now_text))
            for path in sorted(set(a) | set(b)):
                if a.get(path, "(absent)") != b.get(path, "(absent)"):
                    differences.append({"field": path, "then": a.get(path, "(absent)"), "now": b.get(path, "(absent)")})
            if not differences:
                differences.append({"field": "(bytes)", "then": "the same values", "now": "written otherwise"})
    else:
        base = case.split("/p3-")[1]
        then = ids_of(step, base)
        now = json.loads((EXPECTED / f"fail-before/p3-{base}" / "fail-before.json").read_text())
        for key in ("commit", "mergeBase"):
            then_text = then_text.replace(then[key][:9], now[key][:9])
        if then_text != now_text:
            a, b = then_text.splitlines(), now_text.splitlines()
            for index in range(max(len(a), len(b))):
                x = a[index] if index < len(a) else "(absent)"
                y = b[index] if index < len(b) else "(absent)"
                if x != y:
                    differences.append({"field": f"line {index + 1}", "then": x, "now": y})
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
    record = {"compared": len(entries), "same": same, "differ": len(entries) - same,
              "differ, every difference accounted for": len(entries) - same - len(unaccounted),
              "differ, with a difference no report accounts for": len(unaccounted),
              "cases with a difference no report accounts for": unaccounted,
              "set aside": "the commit and merge base of each output (in a receipt, their first nine characters), "
                           "and the hash of the mutation tool's binary",
              "cases": entries}
    (HERE / "runs").mkdir(exist_ok=True)
    (HERE / "runs" / "q1.json").write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n")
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
