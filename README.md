# swift-telltale

Shows which changed lines in a Swift pull request no test would notice
breaking.

A tell-tale is the strip glued across a crack in a wall, which snaps if the
wall moves. A good test snaps when the code moves. This tool checks whether
the tests are tell-tales.

## What it does

Two checks and one report, for one pull request of a Swift package:

1. **Changed-line mutation** (`telltale mutants`). A small deliberate break is
   made on each changed source line, the tests are run, and the lines where
   no test failed are listed.
2. **Fail-before** (`telltale fail-before`). The pull request's source change
   is undone while its tests are kept. If the tests still pass, they do not
   show that the change did anything.
3. **Receipt** (`telltale receipt`). One short report of what was checked,
   what was caught, what was missed, and what could not be checked at all.

What could not be checked is never reported as passed, every count carries
its denominator, and no model decides a result.

## Status

Experimental. The checks run on pull requests of this repository through
`.github/workflows/telltale.yml`, which posts the receipt as one comment. It
is not yet packaged for other repositories. `PLAN.md` holds the goal, the
design principles, what each step found, and what comes next.

## Asking for one check

The workflow reads `.github/telltale.json` of the pull request's base
branch. Without `"checks"` in it, both checks run. To run fail-before
alone, which needs no mutation tool, name it:

```json
{
  "testArguments": [],
  "checks": ["fail-before"]
}
```

`"checks"` is a list of `"mutants"`, `"fail-before"` or both. A list that
is empty, names anything else or names one twice stops the run before any
check, and says why. With one check named, the receipt says "Not run."
for the other, and the workflow does not set the mutation tool up unless
`mutants` is named. A pull request from a fork gets no comment when one
check is named, fail-before or mutants: the workflow that posts for a fork
asks for the outputs of both.

## Time and logs

A job on GitHub that is stopped at its limit keeps nothing. So the
workflow gives the two checks 41 of its 45 minutes, counted from the job's
start. Fail-before runs first and the other check has what is left. A
check that runs out of time ends there and judges nothing, and the receipt
says so with the limit.

Every run keeps its logs as the artifact `telltale-logs`, with what each
run of the tests wrote, so that what a failed test said can be read. Of
the files the checks leave, 500 at most are kept, the last 5 MB of each and
100 MB in all, and the run says how many of how many are cut or left out.

## Building and running

It needs a Swift toolchain (the workflow pins 6.4.2), `git`, and for
`telltale mutants` a build of SwiftMutator from the commit the trial pinned
(`experiments/phase1-step2/REPORT.md` says how).

```sh
swift build
swift test
swift run telltale mutants --base <ref> --tool <swift-mutator> \
  --project <clean checkout> -- <swift test arguments>
swift run telltale fail-before --base <ref> \
  --project <clean checkout> [--times <file>] -- <swift test arguments>
swift run telltale receipt --mutants <file> --fail-before <file> \
  --out-dir <folder>
```

Both checks clone the project into a work folder and build there, so the
project's own checkout and build folder are left alone.

Nothing is built and no test is run where a check has nothing to judge: for
both, a change that touches no source file, or alters those the check would
look at in blank and `//` comment lines alone, and for `telltale mutants` also
one for which the mutation tool lists nothing on a changed line. The output
says so. Such a change was not measured, and is not one that passed.
Fail-before still builds where the change has another file to undo, such as a
resource. A file with a multi-line string, a block comment and the like is
never taken for one changed in comments alone
(`Sources/TelltaleCore/CommentsAlone.swift` has the rule).

With `--time-limit <seconds>`, a check takes no longer than that, but for
the seconds in which what it started is ended. Git's first commands, which
find the commits and, for fail-before, the names of the changed files, are
not held to it, and a command that ends by itself just as the limit comes
keeps its result. With `--times`, fail-before
also writes how long each of its parts took:
git's commands, each build, each run and listing of the tests, what is
left over, and the whole.

## Licence

MIT. See `LICENSE`.
