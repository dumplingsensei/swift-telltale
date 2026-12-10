# Phase 3, step 3: a change with nothing for the checks to look at

Written on 2026-12-10, before the code. If an expectation below turns out
to be wrong, the report says so. It is not changed here after the fact.

## Why

Many pull requests change no source file: a report, a workflow, a
document. Of the four runs of step 2, two were for such pull requests.
Each got a comment with a list and two tables in which every number is
"0 of 0", and each spent 67 seconds on the two checks to arrive at it:
both checks build the project and run its tests before they look at what
the change touches.

The same holds for a change to tests only. The check that changes lines
has no line of it to change, and the check that undoes the change has
nothing of it to undo.

## What is to be built

**In `telltale mutants`.** Before anything is built, the changed lines
are sorted by the kind of file they are in, which takes the package's
description and no build. If none is in a source file, the check ends
there: with the result it has given for such a change so far, lines
counted by kind and none in a source file, and with no run of the
unchanged project in its output, since there was none.

**In `telltale fail-before`.** Before anything is built, the files of the
change are sorted into what would be undone and what is kept. If nothing
would be undone, the check ends there, with the result and the reason it
has given so far: not determinable, nothing to undo. Its output then
counts no test, since none was run.

In both, if the sorting cannot be done before a build, or finds anything
else, the check goes on as it did.

**In the receipt.** Where no line was added or changed in a source file,
the part of the check that changes lines is one sentence, which says so
and says that the check looks at nothing else. The list and the two
tables are not shown.

## Expectations

Each is pass, fail or unknown. Unknown counts as not passed.

**S1. A change to no Swift file.** On a package made for it, a change to
a text file at its root: `telltale mutants` ends with status 0, counts 0
lines in source files, and has no run of the unchanged project and no
attempt in its output. `telltale fail-before` gives `notDeterminable`
with "nothing to undo", and 0 of 0 tests. Neither work folder holds a
build.

**S2. A change to tests only.** The same, and the output of `telltale
mutants` counts the changed lines as lines of test files.

**S3. A change that has something to look at gives what it gave.**
Step 9's runner, run again with this tool: every check of it passes but
the one this step changes on purpose, which is the count of tests in F3,
a change of a fixture alone: 0 of 0 now, where it was 7 of 7.

**S4. The receipt.** Of the outputs of S1 and of S2: the part of the
check that changes lines has the sentence, and no table, and "0 of 0" is
nowhere in the summary. Of outputs of a change with lines in source
files, the summary is byte for byte what the tool before this step
makes of the same two outputs.

**S5. A source file with comments only is not such a change.** A change
that adds a comment line to a source file is built and tested as before:
the output has the run of the unchanged project.

**S6. Where the package's description cannot be had, the checks go on as
before.** On a package whose manifest does not compile, with a change to
a text file: `telltale mutants` judges nothing, since the unchanged
project does not build, and `telltale fail-before` is not determinable,
since the project does not build with the change. Both end with status
1, and not with 2.

**S7. The unit tests pass**, with new ones for the sentence.

**S8. On GitHub.** After this is merged, a pull request that changes no
source file is run. Its comment has the sentence and no table, and the
step that runs the two checks takes under twenty seconds.

**S9. Nothing private** in the outputs that are kept.

**S10. The runs on GitHub were few.** Three at most, and two are
planned: this step's own pull request, which changes source files and is
checked by the tool as the base branch has it, and the one of S8.

## What decides

All pass: a change with nothing to look at costs seconds and says so in
a sentence.

S3 or S4 shows a difference that is not named above: that is a fault of
this step. Fix it, and say in the report what it was.

S8 fails on the time: say what the time went to.

## Known beforehand, and not covered

- **For such a change, telltale no longer says that the project does not
  build or that its tests fail.** Until now both checks found that out
  first and gave it as their reason. That was never what they are for,
  and the receipt of such a change claimed nothing of the tests either
  way. A project's own workflow says whether it builds.
- **A change to tests only still gets a receipt that says little.** The
  sentence says that the check looks at source lines only. Signals for
  tests that were weakened are a later step of the plan.
- **A change whose only source lines are blank or comments is still
  built and tested.** Whether a line is one of those is found with the
  rest.
- **The output of `telltale mutants` for such a change has no run of the
  unchanged project.** Whoever reads the output has to take that. The
  receipt does.
- **The two checks are still two commands**, and each makes its own
  clone and reads the package's description.

## Added after a review of the code, before any run on GitHub

Nothing above is changed. A review of the code on 2026-12-10 showed
three things the list above does not say.

- **The sorting before a build reads the package as the commit has it.**
  Until now the files were sorted after the tests had run, in the same
  clone. A run of the tests that writes over the manifest could so
  change which files count as source: the review made a package whose
  manifest leaves a file out and whose test puts it back in, and the
  tool before this step counted that file's lines as source lines and
  undid it, where this step's ends early with none. Such a change gets
  the early end now. What the tests do to their own clone no longer
  decides it.
- **A mutation tool that cannot run is not found out for such a
  change.** With no line to try, the tool is not started. Before this
  step it was, and a tool that failed gave "nothing judged".
- **S4 says "one sentence", and the code under review had two.** That
  was a fault of the code, and it was made one sentence before any run
  on GitHub.
