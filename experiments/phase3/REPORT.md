# Phase 3, step 1: the checks on a pull request of this repository

Run on 2026-12-09 and 2026-12-10. Locally: Swift 6.4.2 (Xcode 27.2), macOS
27.2.1, arm64. On GitHub: a `macos-15` runner, arm64, with Xcode 26.3 for
its SDK and the toolchain of Swift 6.4.2 installed by the workflow. What
this step had to show was fixed in `ACCEPTANCE.md` before the code was
written.

## Result

**P1 to P10 pass, as the workflow stood after nine runs**, with three
things to say of that.

- **P5 and P7 failed as written before they passed**: P5 at the sixth run
  and P7 at the eighth, each for a fault in what was built. They pass for
  the workflow as it was put right. See "What failed first".
- **P10 counts runs, and one run was tried twice.** Nine runs, ten tries.
- **The workflow was changed again after the ninth run**, by a review,
  and those changes have not been run on GitHub. See "What the review
  found".

| Expectation | Result | Evidence |
|---|---|---|
| P1. Fail-before judges this repository | pass | On the change of `fa5d2c8`: `testsNotice`, with two tests. Before: `notDeterminable`, for test code |
| P2. Nothing else moves in fail-before | pass | Step 9's runner, run again with the changed tool: F1 to F10 pass (`step9-again.json`) |
| P3. `telltale annotations` | pass | Eight commands for the receipt of swift-collections #885, each with its file and line. Unit tests hold the limit of ten and the escaping |
| P4. A run on a pull request | pass | Run 5, on pull request 16: it ended well, and left one comment with the receipt's summary, which names `Sources/TelltaleCore/Trial.swift:11` as a line no test noticed, and not the other line |
| P5. The comment is updated in place | pass, after a fault | Run 6 made a second comment. With the fault put right: run 7 changed the comment of pull request 14, by the same id, and run 9 changed the first comment of pull request 16 and removed the two that should not have been made |
| P6. The annotation | pass | Run 5 has a warning at `Sources/TelltaleCore/Trial.swift`, line 11: "No test noticed a change to this line" |
| P7. The base branch decides | pass, after a fault | The trial's later commits change `.github/telltale.json` to ask for a filter, and every receipt says "No test arguments were given". Run 8 built the tool from the base commit the pull request was opened against, which the base branch had left behind. With that put right, run 9 built it from the base branch's tip, `58c2bf9` |
| P8. A finding does not fail the run | pass | Run 5 ended well with a line no test noticed. By hand: the script ends with status 1 if a check writes no output, is used wrongly, finds an earlier run's results in its way, or the configuration cannot be read, and with 0 for the trial's finding (`by-hand/checks-by-hand.txt`) |
| P9. Nothing private | pass | The comments and the receipt artifacts of runs 5 and 9 hold no path of the runner or of this machine and no name of either. The logs a failed run keeps do hold the runner's paths: see "Limits" |
| P10. The runs were few | pass | Nine runs. The last change to the workflow was pushed without a run of its own. See the table of runs |

`runs/` holds the record of the nine runs, the comments as they stood after
runs 5 to 9, the annotations of run 5, and the artifacts of runs 5 and 9.
`by-hand/` holds the outputs of the runs made by hand.

## What was built

**In the tool.**

- **Test code is told by an import.** A file holds test code if it has a
  line that imports XCTest or Testing, in Swift or in the C family. Before,
  a file that named XCTest anywhere did, and the tool's own code names it
  in the strings and patterns that look for test code. Every target of
  this package depends on that code, so fail-before judged no change to
  this repository.
- **`telltale annotations --receipt <file>`** prints one GitHub workflow
  command for each line no test noticed, ten at most, and a notice of how
  many more there are. The project's text is escaped.

**For a pull request.**

- `action/checks.sh` runs the two checks and makes the receipt. It ends
  well whatever they find, and with status 1 if a check wrote no output,
  the receipt could not be made, or the configuration could not be read.
- `action/comment.sh` posts the summary as a comment, or changes the one
  an earlier run left. A comment of an earlier run is known by its first
  line and by the account a workflow's token writes as. If earlier runs
  left more than one, the first is changed and the others are removed.
- `.github/telltale.json` holds what follows `swift test`.
- `.github/workflows/telltale.yml` runs them for pull requests of the
  repository's own branches. It checks out the pull request's head commit
  and, by its name, the base branch. The tool is built from the base
  branch, and the two scripts and the configuration are the base branch's.
  It installs the toolchain of Swift 6.4.2 and builds the mutation tool at
  its pinned commit, and keeps both in the cache. It prints the
  annotations and keeps the receipt and the two outputs as an artifact.

## The nine runs

| Run | Pull request, commit | Time of the job | What happened |
|---|---|---|---|
| 1 | 14, `2b623fb` | no step ran | Asked for `macos-latest`. No runner was acquired in fifteen minutes, and none in a second try |
| 2 | 14, `aad363b` | 53 s | Asked for `macos-15`, and a runner was had at once. The runner's Swift, 6.1.2, cannot resolve the mutation tool's dependencies |
| 3 | 14, `125ec28` | 4 min 43 s | With the runner's newest Xcode, 26.3, and its Swift 6.2.4: the mutation tool does not compile, "unable to type-check this expression in reasonable time" |
| 4 | 14, `f2f7907` | 9 min 1 s | With the toolchain of Swift 6.4.2 installed. The first run to its end, and the first comment |
| 5 | 16, `dc27a2e` | 10 min 32 s | The trial. One comment, one annotation. The caches of run 4 were not found |
| 6 | 16, `9a777e7` | 3 min 19 s | The caches were found. A second comment was made |
| 7 | 14, `9bd977d` | 2 min 13 s | The comment of run 4 was changed, by the same id |
| 8 | 16, `54c3595` | 3 min 33 s | A third comment was made: the run used the script of the base as it was when the pull request was opened |
| 9 | 16, `30503ae` | 3 min 28 s | The first comment was changed and the two others removed. The tool was built from the base branch's tip |

About 38 minutes of macOS runner in all, which a private repository pays
for ten times over. With the caches, a run on this repository takes two to
four minutes. Without them it takes ten, six of them to build the mutation
tool.

## What failed first

**No runner (run 1).** The newest macOS image had none to give. A named
older image did. The workflow names `macos-15`.

**The runner's Swift (runs 2 and 3).** The mutation tool needs Swift 6.2
to resolve its dependencies, and does not compile with 6.2.4. And the
checks read what `swift test` of 6.4.2 writes. So the workflow installs
that release, in the runner's home, with its signature looked at, and
uses it for every step.

**P5: a second comment (run 6).** To find its earlier comment, the script
asked GitHub which account it was. A workflow's token may not ask that.
GitHub's refusal came on standard output, and was taken for the account's
name. No comment was that name's, so a new one was made each time. Run 5
had the same fault and did not show it, since no earlier comment was
there. The script was not tried by hand against GitHub before it ran
there, as the other script was. It was afterwards: made, changed, and a
second one removed, on the trial pull request.

**P7: the base as it was (run 8).** The workflow checked out the commit
that the pull request's event names as its base. That is the base branch
as it was when the pull request was opened, and it does not move when the
base branch does. So run 8 used a script that the base branch had already
put right. The base branch is now checked out by its name, and the checks
are run against the commit that gives. This is the fault that matters
most of the four: a project that changes its configuration or the tool in
its base branch would have gone on checking its open pull requests the old
way.

It showed only because the pull requests of this step are stacked, so
that the trial's base moved while the trial was open.

Neither fault needed GitHub to be found. A stand-in for the GitHub client
that refuses the question shows the first, and two copies of a repository
show the second. They were found on GitHub because neither was looked for
by hand first.

## What the review found

One review, by a second model, of the tool's part and the workflow, after
the ninth run. It could not run the workflow. Eight findings.

1. **A pull request of the repository's own branches can change how it is
   checked**, whatever comes from the base branch: the workflow file is
   its own, and its code is built and tested on the runner that then posts
   the comment. Right, and not changed: it is what someone who can push to
   the repository can do anyway, and it is why pull requests from forks
   are left out. The workflow file now says so at its top. Keeping it out
   takes a workflow of the base branch that posts, which is the next step.
2. **The import was looked for at the start of a line only.** Five ways
   of writing one were missed: behind another statement on its line, with
   a comment or a line end between its words, in backticks, with a word of
   access before it. A file with such an import was not taken for test
   code. The pattern now finds an import wherever the language lets it be.
   It still cannot see a module of another package that passes XCTest on,
   or a header that is not among a target's sources.
3. **`checks.sh` could make a receipt of an earlier run's results.** If
   the folder for the results had them already, the tool refused to write
   over them, and the script saw files that were not empty and went on. It
   now refuses such a folder, and ends with status 1 for a check that was
   used wrongly. A path for the configuration that is there and is no file
   is a fault too.
4. **The two checkouts could be of two states of the base branch.** The
   head was checked out first, with its history, and the base branch
   after: a base branch that moved between the two was not in the head's
   history. The base branch is checked out first now. A run does not start
   again when only the base branch moves, so the comment can be of an
   older base until the pull request is pushed to.
5. **The signature of the toolchain was shown and not held to.** The step
   went on whatever `pkgutil` said. It now needs the Swift project's
   signer to be named. The key of the mutation tool's cache now has the
   Xcode in it beside the Swift.
6. **Text of the pull request reaches the job's log outside the block
   that keeps the runner from taking it for commands**: the checkout step
   prints the head commit's subject. Not changed, and within what finding
   1 says. And the logs kept of a failed run have the runner's paths.
7. **A summary longer than a comment can be would fail the posting.** It
   is cut at a line end now, and says so. A comment is known by its whole
   first line.
8. **An annotation named the first three changes on a line, whatever they
   were**, so that with three changes that are not determinable before
   one that no test noticed, it named none of what it was for. It names
   the changes no test noticed now, and counts the others.

Of this report it found three things said too widely, which are put right
above: that all ten pass, with no word of how; that the two faults could
only be shown on GitHub; and how a cache is kept.

**The workflow as it is now was not run.** After the ninth run it changed
in the order of its two checkouts, in the check of the signature and in
the key of one cache. The scripts' changes were tried by hand.

## What the trial showed of the checks

The trial adds two small functions with their tests, in four commits.

- With a test of one value far from the edge of `lines > 60`, the receipt
  names two changes no test noticed: to `>=` and to `!=`.
- With tests at the edge added, 60 and 61, it still names one: to `!=`.
  That is right, and was not foreseen when the tests were written. Only a
  value under the edge tells the two apart.
- With such a value added, no line is left.
- Fail-before says each time: "Without the change the tests do not build",
  with the compiler's errors. The tests name the functions the change
  adds. That is what a change that adds code with its tests gets.

## Limits

- **Pull requests from forks get no comment.** The job does not run for
  them.
- **The workflow file is the pull request's own.** What comes from the
  base branch is the tool, the scripts and the configuration.
- **A cache made in one pull request is not another's.** A run for a
  pull request keeps its caches for that pull request, and reads those of
  its base branch and of the default branch. So the first run of every
  pull request builds the mutation tool anew, for six minutes, until a
  run on the default branch has made the caches. No workflow does that
  yet.
- **Whoever can push a branch to the repository can change how a pull
  request is checked**, as the first finding of the review says.
- **The logs kept of a run that failed hold the runner's paths.** They
  are for finding the fault, and are in an artifact of their own.
- **The toolchain is a download of 1.6 GB** where no cache has it: under a
  minute on the runner.
- **A receipt of a change to no source file is mostly noughts.** Pull
  request 14 changes a workflow file only, and its comment has two tables
  of "0 of 0". One sentence would say it.
- **SARIF is not uploaded.** It is in the artifact. The annotations are
  printed in its place, and GitHub shows ten of a kind for a step.
- **`macos-15` is named**, and the newest Xcode on it is chosen for its
  SDK. What a later image has is not known.
- **The workflow as it is now was not run**, as said above. The one
  before it ran once, on the trial.
- **No policy, no in-toto statement.**

## Reproducing

By hand, in a clean clone of a repository at the commit to check:

```sh
swift build -j 4
bash action/checks.sh .build/debug/telltale <swift-mutator> <clone> <base commit> .github/telltale.json out work
.build/debug/telltale annotations --receipt out/receipt/receipt.json
TELLTALE_COMMENT_AUTHOR=<your login> bash action/comment.sh <owner/repository> <number> out/receipt/receipt.md <head> <tool commit>
```

On GitHub, the workflow runs when a pull request of one of the
repository's own branches is opened or pushed to. A commit whose message
has `[skip ci]` in it starts no run.
