#!/usr/bin/env python3
"""Writes the process list five times a second until it is stopped, to the file it is given.

    python3 sample.py <file> &

Each sample starts with a line `@ <seconds since the epoch>`. Of the processes, those are kept whose
program's name is one of the tools the checks start, with the first 300 characters of their command, and
those that use at least 5 % of a core, with the name of their program only: their arguments are no
business of the checks, and could hold anything. A sample that `ps` could not take is a line
`! ps ended with status <status>`.
"""
import os
import re
import subprocess
import sys
import time

NAMES = re.compile(r"swift|git|telltale|xcrun|xcode|clang|^ld|sandbox|syspolicy|XProtect|amfid|trustd|mds|codesign")
with open(sys.argv[1], "w") as out:
    while True:
        listed = subprocess.run(["ps", "-axo", "pid=,ppid=,pcpu=,rss=,etime=,command="], capture_output=True, text=True)
        out.write(f"@ {time.time():.3f}\n")
        if listed.returncode != 0:
            out.write(f"! ps ended with status {listed.returncode}\n")
        for line in listed.stdout.splitlines():
            fields = line.split(None, 5)
            if len(fields) != 6 or "sample.py" in fields[5]:
                continue
            program = os.path.basename(fields[5].split()[0]) if fields[5].split() else ""
            if NAMES.search(program):
                out.write(line.strip()[:300] + "\n")
            elif float(fields[2]) >= 5:
                out.write(" ".join(fields[:5] + [program]) + "\n")
        out.flush()
        time.sleep(0.2)
