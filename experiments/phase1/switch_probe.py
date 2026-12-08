#!/usr/bin/env python3
"""Phase 1, step 1b: does a runtime switch work where a rebuild went stale?

A mutation tool can compile every mutant once behind a switch that is read at
run time, so no mutant needs its own rebuild. This probe hand-writes one such
switch into `_spanwiseZip`, the `@_alwaysEmitIntoClient` function whose edit
went stale in `rebuild.py`, and asks three things:

1. Built from no build folder, does the switch turn the mutant on and off?
2. Built on top of an existing build folder, does it still? And on top of a
   build that is already instrumented, after the switch is renumbered?
3. How does the switch have to be declared?

A test run only counts when it is complete, and its result is named by what
failed: the two tests known to catch this bug ("mutant on"), nothing ("mutant
off"), or anything else ("unexpected"). An incomplete run is "unknown".

    switch_probe.py            run the probe and write switch-probe.json

Needs the pristine snapshots made by `rebuild.py prepare`. Throwaway code.
"""

import json
import os
import re
from pathlib import Path

import rebuild as rb

FILE = "Sources/ContainersPreview/Protocols/Container/Container+SpanwiseZip.swift"
ENV = "TELLTALE_ACTIVE_MUTANT"
TARGETS = ["ContainersTests"]
OUT = Path(__file__).resolve().parent / "switch-probe.json"
LOGS = rb.STATE / "logs" / "switch"
# The tests that catch the bug the switch selects (PR #888 in edits.json).
WITNESSES = next(e["phase0_witnesses"] for e in json.loads(rb.EDITS.read_text()) if e["id"] == 888)
DECLARATIONS = {
    "@usableFromInline internal": "@usableFromInline\ninternal",
    "public": "public",
    "internal": "internal",
}


def instrument(declared):
    """Put the bug that PR #888 fixed back behind a switch, in place."""
    path = rb.REPO_DIR / FILE
    text = path.read_text()
    for fixed in ("ca - a.count", "cb - b.count"):
        at = text.rindex(f"offsetBy: {fixed}")  # the fix changed the last use of each
        text = text[:at] + f"offsetBy: (__telltaleActiveMutant == 1 ? c : {fixed})" + text[at + len(f"offsetBy: {fixed}"):]
    support = (f"\n{DECLARATIONS[declared]} let __telltaleActiveMutant: Int = "
               f'Int(ProcessInfo.processInfo.environment["{ENV}"] ?? "") ?? 0\n')
    path.write_text("import Foundation\n" + text + support)


def select(variant, name, mutant):
    """Run the tests with one mutant number selected. 0 selects none."""
    os.environ[ENV] = str(mutant)  # always set, so nothing is inherited from the caller
    try:
        rec = rb.test(variant, TARGETS, LOGS / f"{name}.selected-{mutant}")
    finally:
        os.environ.pop(ENV, None)
    if not rb.complete({**rec, "build_ok": True}):
        reading = "unknown"
    elif rec["failed"] == WITNESSES:
        reading = "mutant on"
    elif not rec["failed"]:
        reading = "mutant off"
    else:
        reading = "unexpected"
    return {"reading": reading, "failed": len(rec["failed"]), "tests_run": rec["tests_run"]}


def build_errors(name):
    log = re.sub(r"\x1b\[[0-9;]*m", "", (LOGS / f"{name}.build.log").read_text(errors="replace"))
    errors = [re.sub(r"^.*?/\.work/repos/[^/]+/", "", line.strip()) for line in log.splitlines() if ": error: " in line]
    return sorted(set(errors))[:3]


def case(name, variant, from_snapshot, declared):
    rb.restore_sources()
    rb.restore_build(variant, from_snapshot)
    instrument(declared)
    rec = {"case": name, "build_system": "native" if variant == "native" else "swiftbuild",
           "starts_from": "uninstrumented build folder" if from_snapshot else "no build folder",
           "switch_declared": declared}
    rec.update(rb.build(variant, LOGS / f"{name}.build.log"))
    if rec["build_ok"]:
        rec["selected_0"] = select(variant, name, 0)
        rec["selected_1"] = select(variant, name, 1)
        readings = (rec["selected_0"]["reading"], rec["selected_1"]["reading"])
        rec["result"] = ("correct" if readings == ("mutant off", "mutant on")
                         else "unknown" if "unknown" in readings else "wrong")
    else:
        rec["build_errors"] = build_errors(name)
        rec["result"] = "does not compile"
    print(json.dumps(rec), flush=True)
    return rec


def renumbered(variant):
    """Change only the switch's number in an already instrumented build, then rebuild on top.

    This is what a tool does when it keeps an instrumented sandbox between runs
    and the mutant numbering shifts: the support declaration is already there,
    so the edit changes a function body and nothing else. The same source is
    then built from no build folder, as the reference.
    """
    name = "renumbered" + ("-native" if variant == "native" else "")
    rb.restore_sources()
    rb.restore_build(variant, True)
    instrument("@usableFromInline internal")
    rec = {"case": name, "build_system": "native" if variant == "native" else "swiftbuild",
           "starts_from": "build folder instrumented with mutant 1",
           "switch_declared": "@usableFromInline internal"}
    first = rb.build(variant, LOGS / f"{name}.first.build.log")
    rec["before_renumbering_selected_1"] = select(variant, f"{name}.before", 1) if first["build_ok"] else None
    path = rb.REPO_DIR / FILE
    path.write_text(path.read_text().replace("__telltaleActiveMutant == 1", "__telltaleActiveMutant == 2"))
    rec.update(rb.build(variant, LOGS / f"{name}.build.log"))
    rec["build_ok"] = rec["build_ok"] and first["build_ok"]
    if rec["build_ok"]:
        rec["selected_1"] = select(variant, name, 1)
        rec["selected_2"] = select(variant, name, 2)
        rb.remove(rb.REPO_DIR / ".build")
        clean = rb.build(variant, LOGS / f"{name}.clean.build.log")
        rec["clean_build_ok"] = clean["build_ok"]
        if clean["build_ok"]:
            rec["clean_selected_1"] = select(variant, f"{name}.clean", 1)
            rec["clean_selected_2"] = select(variant, f"{name}.clean", 2)
            got = (rec["selected_1"]["reading"], rec["selected_2"]["reading"])
            want = (rec["clean_selected_1"]["reading"], rec["clean_selected_2"]["reading"])
            usable = want == ("mutant off", "mutant on") and rec["before_renumbering_selected_1"]["reading"] == "mutant on"
            rec["result"] = ("unknown" if not usable or "unknown" in got
                             else "correct" if got == want else "wrong")
    rec.setdefault("result", "unknown")
    print(json.dumps(rec), flush=True)
    return rec


def main():
    LOGS.mkdir(parents=True, exist_ok=True)
    results = [
        case("clean", "default", False, "@usableFromInline internal"),
        case("warm", "default", True, "@usableFromInline internal"),
        case("warm-native", "native", True, "@usableFromInline internal"),
        case("public", "default", False, "public"),
        case("internal", "default", False, "internal"),
        renumbered("default"),
        renumbered("native"),
    ]
    rb.restore_sources()
    OUT.write_text(json.dumps(results, indent=1) + "\n")


if __name__ == "__main__":
    main()
