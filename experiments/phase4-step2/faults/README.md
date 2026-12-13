# The two faults of B7

Each patch puts one fault into the tool, as B7 of `../ACCEPTANCE.md` names
them. They were written, and committed, before `../check.py` or any case of
the set ran with one of them in. The patch of fault (b) was only built
first, to see that it compiles.

A patch is the output of `git diff` in a checkout of the commit that adds
this folder, and goes in with `git apply <patch>` at that commit.
`python3 experiments/phase4-step2/check.py --tool <swift-mutator> b7` puts
each into a worktree of its own, builds it, and runs there what could
notice it. Its first records ran the B4 of `../check.py` for both, and for
fault (b) also the set's case `fail-before/printed-noticed-with-times`, and
counted any difference as the fault caught. After the outside review it
counts only what the fault changes: fault (a) is caught if B4's case of
fail-before alone, or of mutants alone, started the check that was not
named; fault (b) if a `fail-before.json` made with `--times` differs from
the one made without, in that case of the set or in the B2 of
`../check.py`. The patches are as they were written. What differed is in
`../runs/b7.json`, written after the runs.

| Patch | The fault, in ACCEPTANCE.md's words | File and place changed |
|---|---|---|
| `01-mutants-run-when-not-named.patch` | (a) `checks.sh` runs `telltale mutants` though only `fail-before` is named. | `action/checks.sh`: the list of checks is no longer emptied before the configuration's checks are read into it, so the checks it names are added to the default of both, and `mutants` is always among them. |
| `02-times-change-fail-before-json.patch` | (b) `--times` changes what `fail-before.json` holds. | `Sources/telltale/main.swift`, `finish(summary:json:gaveAResult:)`: with `--times`, the times are put into the result as a key `times` before it is written, as if they belonged to it. |
