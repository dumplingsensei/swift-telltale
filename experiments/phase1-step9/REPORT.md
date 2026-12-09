# Phase 1, step 9: a changed file that is no target's is kept

Run on 2026-12-09 and 2026-12-10. Swift 6.4.2 (Xcode 27.2), macOS 27.2.1,
arm64, four build jobs. What this step had to show was fixed in
`ACCEPTANCE.md` before the code was written.

## Result

**F1 to F10 pass.** On the first run F2, F4 and F7 were reported as
failed, by a check and not by the tool: see "What failed first". The tool
these results are of is the one after a review of this step: see "What the
review found".

| Expectation | Result | Evidence |
|---|---|---|
| F1. The four pull requests | pass | As X1 to X4 of step 6. None of the four touches a file of no target. But for the schema, the outputs for #885, #888 and #825 are step 6's |
| F2. A fixture outside the test target's folder | pass | `noTestNotices`, 7 of 7 tests. `Fixtures/expected.txt` is kept as `noTarget`, and one file is put back. Step 8's tool on that commit: `testsNotice`, with `-[LibTests.LibTests testSnapshot]` and the fixture put back |
| F3. A change of such a file alone | pass | `notDeterminable`: nothing to undo. The file is in the list of kept files |
| F4. A test target at the package's root | pass | `noTestNotices`, with `notes.txt` kept as `noTarget`. Before, such a change was `notDeterminable` |
| F5. The receipt says what was kept | pass | The summary and `receipt.json` name the fixture, of a result that is not determinable too. A receipt of an output with no such file says nothing of them. An output of `telltale.failBefore/1` is refused |
| F6. Step 8's cases | pass | L2 to L6 and the three cases added after its reviews |
| F7. Undone as said, nothing private | pass | 25 of 31 cases undid something, each exactly the files it lists. 31 outputs hold none of this machine's folders or names |
| F8. The other check | pass | `telltale mutants` gives what step 4 recorded for both packages |
| F9. The receipt's checks | pass | W1, W2, W3 and W5 of step 2 of Phase 2 |
| F10. The unit tests | pass | 137 tests in 17 suites |

`acceptance.json` holds the evidence and `outputs/` the tool's JSON for the
31 fail-before cases.

## What was built

By the owner's decision 20.

- **A changed file that is no target's is kept** as the change has it. It
  is no target's if it is no target's source or resource and in no
  target's folder. It is in the output's list of kept files as `noTarget`.
- **The receipt names such files**, two at most and then how many more,
  and says: "A file that is no target's is not undone, since what it is
  for is not known. If the code reads it, that part of the change was not
  tried." Where there is none, the summary is as it was.
- **A test target at the package's root** no longer stops a change that
  touches a file that is nobody's. That file is no target's like any
  other, unless the change removed it: see "What the review found".
- **A change of such files only** has nothing to undo, as a change of
  tests only has.
- The schemas are `telltale.failBefore/2` and `telltale.receipt/2`. The
  receipt has a new field, `filesKeptOfNoTarget`, and its count of kept
  files is of tests and manifests.

## What failed first

**F2, F4 and F7, by step 5's check of what was undone.** That check holds
a kept file to be a test or a manifest, and said of the two new cases that
a file was "kept for another reason". The tool had done what it was to.
This step's runner now gives that check a file kept as no target's as one
it knows, so that the rest of it holds for such a file too: it is not
among the files undone, and what was built does not differ from the commit
in it.

## What the review found

One review, by a second model, on ordinary packages. Seven findings, each
held against the code. Two gave a wrong result, and both were of a target
at the package's root, whose folder is the whole package.

1. **A source or resource that the change removed or renamed, of a target
   at the root, was kept as no target's.** The package's description is of
   the package as the change has it, so a file the change removed is in
   nobody's list. For a library at the root, a renamed source gave
   `doesNotBuildWithoutIt`: the new file was removed and the old one not
   put back. For a test target at the root, a removed test file was no
   longer the tests', and `noTestNotices` could be given for a change that
   touched tests that did not run.
2. **A public header of a C target at the root was kept as no target's.**
   The description lists sources, and a header is not among them. The
   change to the header was not undone, and the result was
   `noTestNotices`.

   For both: with a target at the root that is no test target, a file
   that is nobody's by the description is that target's again, and
   undone, as it was before this step. With a test target at the root
   such a file is no target's and kept, which is right whether it is the
   tests' or not, unless the change removed it: then whose it was is not
   to be told, and the result is `notDeterminable`. With both kinds at the
   root it is not to be told either. Unit tests hold these. No case of
   the runner does: the cases are of packages with no target at the root,
   and one with a test target there.
3. **The receipt did not name the kept files of a result that is not
   determinable**, and the reason of a change of tests only spoke of files
   that are no target's when there were none. Both put right, and F5
   checks both now.
4. **Three checks of the runner held less than they could.** They took
   the tool's word for a file being no target's and did not look that
   nothing else was kept. F2, F3 and F4 now need the one kept file to be
   the one expected, and F3 that no second build was made.
5. **A compiler flag with an absolute path in it is in the output as
   given.** Known since step 7: a test argument is the user's own text.
6. **Many kept files made a summary longer than a screen.** The names and
   the explanation are one paragraph now, with two names at most, each cut
   short. A summary with such files is two lines longer than one without,
   however many there are: a unit test holds that. A receipt that was at
   sixty lines goes over.
7. **The printed summary gave counts of files with no whole**, and said
   "kept: 0" of a run that had stopped before it looked at the files. It
   gives the whole now, and says nothing of files in that case.

Also: an output of an older schema is told which schema is read and to
make the output again.

## Limits

- **With a library at the package's root, no file is no target's.**
  Every file that is nobody's by the description is taken for the
  library's and undone, a README and a fixture too. That is what the tool
  did before this step for every package.

- **A file of no target that the code reads is kept too**: a
  configuration read when the code runs, an input of a build plugin. That
  part of the change is not tried, and `noTestNotices` says nothing of it.
  The output and the receipt name the file. This is the price of the
  decision.
- **A file in a target's folder that is not its source or resource** is
  that target's, and undone if the target is no test target. A fixture
  kept in a library's folder is such a file.
- **`telltale fail-before` prints how many files were kept as no
  target's, and not which.** The output file has them, and the receipt
  names them.
- The limits of step 8 stand.

## Reproducing

```sh
swift build -j 4
python3 experiments/phase1-step9/accept.py run unit printed-quiet printed-noticed printed-skip crash-xctest \
    crash-swift-testing same-name skips-itself skips-without skips-without-printed exits-early \
    split-declaration tests-in-library st-touched st-left-out odd-declarations nested-class st-switched-off \
    inherited-in-support inherited-across-targets fixture-outside fixture-alone root-tests failing-with \
    tests-not-run added-file tests-only one-left-out
python3 experiments/phase1-step9/accept.py run 888 885 825 827
python3 experiments/phase1-step9/accept.py run mutants-fixture mutants-early
python3 experiments/phase1-step9/accept.py old
python3 experiments/phase1-step9/accept.py check
```

About seventeen minutes in all. It needs what step 8's runner needs. `old`
makes a worktree of this repository at `231daa9`, under `.work/step9/old`,
and builds step 8's tool there. Step 8's own runner looks for the schema
before this one, and so passes only with the tool of the commit its
`acceptance.json` names.
