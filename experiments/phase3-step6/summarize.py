#!/usr/bin/env python3
"""Splits the time of each wrapped telltale call by the calls made inside it.

    python3 summarize.py <wrap log> [<label>]

For each call of telltale at depth 0, of its subcommand (`mutants`, `fail-before`, `receipt`): its time,
and the time of the calls inside it at depth 1, by kind: `git clone`, other `git`, `swift package
describe`, other `swift`. What no logged call covers is "the rest", telltale's own work and the wrappers'.
Prints JSON.
"""
import json
import sys


def kind(name, arguments):
    words = arguments.split()
    if name == "git":
        return "git clone" if "clone" in words else "other git"
    if name == "swift":
        return "swift package describe" if words[:2] == ["package", "describe"] else "other swift"
    return name


def calls(path):
    out = []
    for line in open(path):
        name, depth, start, end, status, folder, arguments = (line.rstrip("\n").split("\t") + [""] * 7)[:7]
        out.append({"name": name, "depth": int(depth), "start": float(start), "end": float(end),
                    "status": int(status), "arguments": arguments})
    return out


def main():
    logged = calls(sys.argv[1])
    checks = []
    for check in (c for c in logged if c["name"] == "telltale" and c["depth"] == 0):
        inside = [c for c in logged if c["depth"] == 1 and check["start"] <= c["start"] and c["end"] <= check["end"]]
        split = {}
        for c in inside:
            k = kind(c["name"], c["arguments"])
            split.setdefault(k, {"calls": 0, "seconds": 0.0})
            split[k]["calls"] += 1
            split[k]["seconds"] = round(split[k]["seconds"] + c["end"] - c["start"], 3)
        total = round(check["end"] - check["start"], 3)
        covered = round(sum(c["end"] - c["start"] for c in inside), 3)
        checks.append({"check": check["arguments"].split()[0], "status": check["status"], "seconds": total,
                       "byKind": split, "rest": round(total - covered, 3),
                       "slowest": sorted(({"call": f'{c["name"]} {c["arguments"][:80]}', "seconds": round(c["end"] - c["start"], 3)}
                                          for c in inside), key=lambda c: -c["seconds"])[:3]})
    print(json.dumps({"label": sys.argv[2] if len(sys.argv) > 2 else sys.argv[1], "checks": checks}, indent=1))


main()
