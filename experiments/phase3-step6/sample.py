#!/usr/bin/env python3
"""Writes the process list five times a second until it is stopped, to the file it is given.

    python3 sample.py <file> &

Each sample starts with a line `@ <seconds since the epoch>`. Of the processes, those are kept whose
command names one of the tools the checks start, or that use at least 5 % of a core.
"""
import re
import subprocess
import sys
import time

NAMES = re.compile(r"swift|git|telltale|xcrun|xcode|clang|ld\b|sandbox|syspolicy|XProtect|amfid|trustd|mds|codesign")
with open(sys.argv[1], "w") as out:
    while True:
        listed = subprocess.run(["ps", "-axo", "pid=,ppid=,pcpu=,rss=,etime=,command="], capture_output=True, text=True).stdout
        out.write(f"@ {time.time():.3f}\n")
        for line in listed.splitlines():
            fields = line.split(None, 5)
            if len(fields) == 6 and "sample.py" not in fields[5] and (NAMES.search(fields[5]) or float(fields[2]) >= 5):
                out.write(line.strip()[:300] + "\n")
        out.flush()
        time.sleep(0.2)
