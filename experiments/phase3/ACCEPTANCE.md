# Phase 3, step 1: the checks on a pull request of this repository

Written on 2026-12-10, before the code. If an expectation below turns out
to be wrong, the report says so. It is not changed here after the fact.

## Why

The plan's third phase: run the two checks on a pull request and post the
receipt as one comment that is updated in place. The owner decided three
things for the first step (decisions 21 to 23 in `PLAN.md`).

- It is tried on pull requests of this repository, on GitHub's own macOS
  runners. The repository is private, so a run costs ten times its
  minutes, and the runs are to be few: fewer than ten for this step.
- A finding never fails the check. Only the tool not being able to run
  does.
- Pull requests from the repository's own branches only. One from a fork
  has no token that can write a comment, and the safe way to post for it
  takes a second workflow. That is a later step.

## What was looked at first

Both checks were run by hand on a past change of this repository,
`fa5d2c8`, in a clean clone, with the tool as step 9 left it.

1. The mutation check works on this repository: 14 changed lines, 10
   mutants, all killed, in about half a minute.
2. Fail-before does not: `notDeterminable`, because
   `Sources/TelltaleCore/FailBefore.swift` "names XCTest or Testing in its
   code, as test code does". It does, in strings and patterns: the file is
   the code that looks for test code. And every target of this package
   depends on that one, so no change to this repository would be judged.
3. `telltale` ends with status 0 when it gave a result and 1 when it
   judged nothing, and with 2 when it was used wrongly.

## What is to be built

**In the tool.**

- **Test code is told by an import.** A file holds test code if it has a
  line that imports XCTest or Testing: `import XCTest`, with attributes
  before it or a kind after `import`, and for the C family `#import
  <XCTest/…>`, `#include <XCTest/…>` and `@import XCTest`. A file that
  names XCTest in a string, a pattern or a block comment does not. A file
  cannot use XCTest without importing it, or without another file of its
  target or of a target it depends on doing so, and those are looked at as
  before.
- **`telltale annotations`** reads `receipt.json` and prints one GitHub
  workflow command for each line no test noticed, ten at most, which
  GitHub shows on the line in the pull request. Text of the project is
  escaped as workflow commands need it.

**A workflow**, `.github/workflows/telltale.yml`, for pull requests of
the repository's own branches:

- The tool is built from the pull request's base branch, not from the
  pull request. So is the configuration read: `.github/telltale.json` of
  the base branch, with the arguments for `swift test`. A pull request
  cannot change how it is checked.
- The mutation tool is built from its pinned commit and kept in the
  runner's cache.
- It runs `telltale mutants`, `telltale fail-before` and `telltale
  receipt` on the pull request's head commit against the base branch.
- It posts the receipt's summary as a comment on the pull request. If a
  comment of an earlier run is there, that one is changed, and no second
  one is made.
- It prints the annotations, and keeps the three receipt files and the two
  outputs as an artifact of the run.
- While the tool runs, the runner is told not to take anything it prints
  for a command.
- The run fails only if a check wrote no output or the receipt could not
  be made.

## Expectations

Each is pass, fail or unknown. Unknown counts as not passed.

**P1. Fail-before judges this repository.** On the change of `fa5d2c8`,
run by hand as before: a result with a reason that is not of test code.
Which of the results it is, is not known beforehand, and the report says.

**P2. Nothing else moves in fail-before.** Step 9's runner, run again:
F1 to F10 pass. Among them are the cases of test code in a library, in a
support library and over two targets, which are still not judged.

**P3. `telltale annotations`.** For the receipt of swift-collections #885
of step 9: eight commands, one for each line no test noticed, each with
its file and line. For a receipt with more than ten such lines: ten, and
one more line that says how many are not shown. Unit tests hold the
escaping: a line of the project with `%`, a line end, `::` and a comma in
it cannot end a command or start another.

**P4. A run on a pull request.** A pull request of this repository made
for the purpose changes a line of the tool that no test notices, and a
line that one does. Its run ends well. The pull request has one comment
of the workflow, with the receipt's summary, which names the first line
as one no test noticed and does not name the second.

**P5. The comment is updated in place.** A second commit pushed to that
pull request starts a second run. Afterwards the pull request has one
comment of the workflow, the same one by its id, and its text is of the
second commit.

**P6. The annotation.** The run of P4 has a warning at the file and line
of the line no test noticed.

**P7. The base branch decides how a pull request is checked.** A pull
request that changes `.github/telltale.json`, and one that changes the
tool's code, are checked with the configuration and the tool of their
base: the receipt gives the base's test arguments, and the run's log the
base's commit for the tool it built.

**P8. A finding does not fail the run, and a tool that cannot run does.**
The run of P4 ends well with a line no test noticed. The steps that
decide this are run by hand with a check that writes no output, and end
with a status that is not 0.

**P9. Nothing private.** The comment and the artifact hold no path of the
runner or of this machine and no name of either.

**P10. The runs were few.** Fewer than ten runs of the workflow for this
step, and the report says how many and how long each took.

## What decides

All pass: the receipt reaches a pull request, and the next step can be
the second workflow for pull requests from forks.

P4, P5 or P6 fails for something of GitHub's that the workflow cannot
change: say what, and what was done in its place.

Anything else fails: fix and run again, within P10, and say in the report
what failed first.

## Known beforehand, and not covered

- **Pull requests from forks get no comment.**
- **The workflow file is the pull request's own.** GitHub runs the
  workflow as the pull request has it. What comes from the base branch is
  the tool and the configuration. For the repository's own branches that
  is who can write to it anyway.
- **SARIF is not uploaded.** GitHub takes it for code scanning, which a
  private repository does not have without a paid feature. The file is in
  the artifact, and the annotations are printed in its place.
- **GitHub shows ten annotations of a kind for a step.** More lines than
  that are in the comment and not on the diff.
- **No policy, no in-toto statement.** The check never fails for what it
  finds.
- **Which toolchain the runner has** is not known before the first run.
