#!/usr/bin/env python3
"""Phase 1, step 1b: does a runtime switch work where a rebuild went stale?

A mutation tool can compile every mutant once behind a switch that is read at
run time, so no mutant needs its own rebuild. This probe hand-writes one such
switch into `_spanwiseZip`, the `@_alwaysEmitIntoClient` function whose edit
went stale in `rebuild.py`, and asks three things:

1. Built clean, does the switch turn the mutant on and off?
2. Built on top of an existing build folder, as a tool that copies the
   project together with `.build` would do, does it still?
3. Does the switch have to be `@usableFromInline`?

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


def instrument(attribute):
    """Put the bug that PR #888 fixed back behind a switch, in place."""
    path = rb.REPO_DIR / FILE
    text = path.read_text()
    for fixed in ("ca - a.count", "cb - b.count"):
        at = text.rindex(f"offsetBy: {fixed}")  # the fix changed the last use of each
        text = text[:at] + f"offsetBy: (__telltaleActiveMutant == 1 ? c : {fixed})" + text[at + len(f"offsetBy: {fixed}"):]
    support = (f"\n{attribute}\ninternal let __telltaleActiveMutant: Int = "
               f'Int(ProcessInfo.processInfo.environment["{ENV}"] ?? "") ?? 0\n')
    path.write_text("import Foundation\n" + text + support)


def tests(variant, stem, mutant):
    if mutant:
        os.environ[ENV] = str(mutant)
    try:
        return rb.test(variant, TARGETS, stem)["failed"]
    finally:
        os.environ.pop(ENV, None)


def case(name, variant, from_snapshot, attribute):
    logs = rb.STATE / "logs" / "switch"
    logs.mkdir(parents=True, exist_ok=True)
    rb.restore_sources()
    rb.restore_build(variant, from_snapshot)
    instrument(attribute)
    rec = {"case": name, "build_system": "native" if variant == "native" else "swiftbuild",
           "starts_from": "existing build folder" if from_snapshot else "no build folder",
           "switch_declared": attribute or "internal, no attribute"}
    rec.update(rb.build(variant, logs / f"{name}.build.log"))
    if rec["build_ok"]:
        rec["failed_with_switch_off"] = tests(variant, logs / f"{name}.off", 0)
        rec["failed_with_switch_on"] = tests(variant, logs / f"{name}.on", 1)
    else:
        log = re.sub(r"\x1b\[[0-9;]*m", "", (logs / f"{name}.build.log").read_text(errors="replace"))
        errors = [re.sub(r"^.*?/\.work/repos/[^/]+/", "", l.strip()) for l in log.splitlines() if ": error: " in l]
        rec["build_errors"] = sorted(set(errors))[:3]
    print(json.dumps(rec), flush=True)
    return rec


def renumbered(variant):
    """Change only the switch's number in an already instrumented build, then rebuild on top.

    This is what a tool does when it keeps an instrumented sandbox between runs
    and the mutant numbering shifts: the support declaration is already there,
    so the edit changes a function body and nothing else.
    """
    name = "renumbered" + ("-native" if variant == "native" else "")
    logs = rb.STATE / "logs" / "switch"
    rb.restore_sources()
    rb.restore_build(variant, True)
    instrument("@usableFromInline")
    first = rb.build(variant, logs / f"{name}.first.build.log")
    path = rb.REPO_DIR / FILE
    path.write_text(path.read_text().replace("__telltaleActiveMutant == 1", "__telltaleActiveMutant == 2"))
    rec = {"case": name, "build_system": "native" if variant == "native" else "swiftbuild",
           "starts_from": "instrumented build of mutant 1", "switch_declared": "@usableFromInline"}
    rec.update(rb.build(variant, logs / f"{name}.build.log"))
    rec["build_ok"] = rec["build_ok"] and first["build_ok"]
    if rec["build_ok"]:
        rec["failed_with_old_number_1"] = tests(variant, logs / f"{name}.old", 1)
        rec["failed_with_new_number_2"] = tests(variant, logs / f"{name}.new", 2)
    print(json.dumps(rec), flush=True)
    return rec


def main():
    results = [
        case("clean", "default", False, "@usableFromInline"),
        case("warm", "default", True, "@usableFromInline"),
        case("warm-native", "native", True, "@usableFromInline"),
        case("not-usable-from-inline", "default", False, ""),
        renumbered("default"),
        renumbered("native"),
    ]
    rb.restore_sources()
    OUT.write_text(json.dumps(results, indent=1) + "\n")


if __name__ == "__main__":
    main()
