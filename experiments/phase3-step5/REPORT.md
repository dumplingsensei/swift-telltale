# Phase 3, step 5: a reason that fits on its line is one code span

Run on 2026-12-11, on GitHub: `macos-15` runners, arm64, with Xcode 26.3
for its SDK and the toolchain of Swift 6.4.2. What this step had to show
was fixed in `ACCEPTANCE.md` before the code was written. What a review
of the code found was added to it, below the rest, before any run on
GitHub.

## Result

**All ten expectations pass.**

- The reason of a change with nothing to undo is one code span in the
  comment of pull request 26, on a line of 131 characters. In the three
  comments of steps 3 and 4 that have it, it was two spans, on a line of
  133. The reason is 107 characters. `ACCEPTANCE.md` says 104, and a
  line of 127: that was miscounted, and so was a comment in the new
  test, which is put right.
- A telltale from the cache checked a change with source lines, this
  step's own, and gave the verdict of each of its 16 small changes and
  the result of the other check that main's tool gave on this machine.
- The merge started `caches.yml` through a change to `Sources/` alone,
  and that run kept telltale under the key written down before the
  merge. The next pull request's run read it.
- The review of the code found a fault older than this step: a backtick
  with a combining mark after it could end a code span early, in a
  reason of any length, and so let text of the project be read as
  Markdown. It is fixed in this step.
- The slow checks of step 4 were seen again, in the one run of this step
  that could show them: 7.5 and 5.2 seconds. Why is not found out.
- Three runs on GitHub, the most Q10 allows, each of its first attempt.

| Expectation | Result | Evidence |
|---|---|---|
| Q1. The unit tests | pass | 143 of 143. The two new tests build with `Receipt.swift` as main has it and fail there, on 6 expectations (`by-hand/local-checks.md`) |
| Q2. Only the reasons change | pass | 151 receipts, of every kept output of the two checks alone and of each pair, run again after run 1's outputs were kept: 75 made by both tools, 76 refused by both with the same message, 0 otherwise. Of the 75, `receipt.json` and `receipt.sarif` the same bytes in 75; `receipt.md` the same in 68, and in 7 different in one reason line each, where main's tool made two spans and this step's one (`comparison.json`). The run before, at 86b0d3d, had 148 and gave the same 7 |
| Q3. No line made longer than the width | pass | Of the 7 changed lines the longest is 134 characters. No summary has more lines than main's |
| Q4. Main's tool on this change, on this machine | pass | At 86b0d3d: 24 lines added or changed in source files, of which 11 blank or comment only, 7 with no small change, and 6 with 16 small changes in all, 16 of 16 killed. The tests notice: 2 of 143 fail without the change, the two new tests |
| Q5. This step's own pull request | pass | Run 1, on pull request 25: "the cache had all three", telltale of main from the cache under `telltale-9a0cdc6e2c8da843-…`. Ended well, one comment. Its kept `mutants.json` gives the verdict Q4 gave for 16 of 16 small changes, on the same 6 of 24 lines, and its `fail-before.json` the same tests as Q4's (`runs/run1-artifact/`) |
| Q6. The merge starts `caches.yml` | pass | Run 2, started by the push of the merge, b656451. Of the files the merge changes, only `Sources/TelltaleCore/Receipt.swift` is among those that start it. "Made in this run: telltale.", the other two found, and `telltale-53fed48197501daf-macOS-ARM64-775126a7c505` kept: the key written down from 86b0d3d (`runs/caches-after-run2.json`) |
| Q7. The report's pull request | pass | Run 3, on pull request 26, opened 31 s after run 2 kept the cache: telltale found under that key, nothing made. The comment's reason line is one span, 131 characters (`runs/pr26-comments-after-run3.json`) |
| Q8. The two checks in run 3 | pass: seen again | 7.5 s to `telltale mutants` ending, 5.2 s more to `telltale fail-before` ending. Both at least 5 s, which the rule calls seen again |
| Q9. Nothing private | pass | The kept records were searched for paths of this machine and an address: none. The comments, annotations and lists of caches name this repository, its runs, pull requests and commits, by their URLs among other things, as step 4's records do. This repository is the project, private now and to be made public; no other private repository is named |
| Q10. The runs were few | pass | 3 of the 3 it allows. See the table below |

`runs/` holds the record of the three runs (`runs.json`), the lines of
their logs the expectations are judged by, with times to the thousandth
of a second, the two comments, the annotations, the list of caches after
runs 2 and 3, and the outputs run 1 kept.

## What was built

- **`Receipt.reasonLine`** gives a check's reason after "**Not
  determinable.**" or "**Nothing was judged.**" as one code span where
  the whole line fits in the width the summary is broken at, and cut by
  `quoted` as before where it does not. Its spaces are those `quoted`
  leaves: a line break is a space, and spaces in a row or at the ends
  are not kept.
- **`Receipt.lineWidth`**, 150, names the width once; `wrapped` uses it.
- **`Receipt.code` counts backticks as Unicode scalars**, as Markdown
  does, for its fence and for whether a text needs a space inside it.
  The addendum to `ACCEPTANCE.md` says that a text with no backtick
  followed by a combining mark does not change. A review of this report
  found that too broad either way. A text that starts or ends with a
  space or backtick followed by a combining mark now has a space inside
  each fence, which Markdown takes out again, so it reads the same. And
  a text with such a backtick keeps its fence where a longer run of
  plain backticks already decides it. No kept output has either.
- **Two unit tests**, through `Receipt(...).markdown()` and
  `Receipt.code`, which main has.
- **`compare.py`**, the runner of Q2 and Q3, with its output,
  `comparison.json`.

## The three runs on GitHub

| Run | What started it | Job | Rounded up | telltale | The two checks |
|---|---|---|---|---|---|
| 1 | pull request 25 opened: this step's code | 4 min 3 s | 5 min | main's, from the cache | 3 min 7 s, for 16 small changes |
| 2 | the push of pull request 25's merge, `caches.yml` | 1 min 10 s | 2 min | built: 40 s for the step, of which SwiftPM counts 26 s | none |
| 3 | pull request 26 opened: this report's first commit | 41 s | 1 min | this step's, from the cache | 12.7 s |

**Run 1's setup took 43 seconds**, where the other three runs for pull
requests in steps 4 and 5 took 18 to 22. Fetching and unpacking the
toolchain's cache took 37.3 of them, where it took 14.2 to 20.4 in the
other five runs of steps 4 and 5. telltale's own
cache took under half a second.

**What the three runs cost was not read from the account.** At the
price steps 3 and 4 used, $0.062 for a minute of this kind of runner,
the 8 minutes are $0.50.

## The two checks were slow again

Of the runs of a change with nothing to check since step 3, with the
times from the lines of their logs:

| Run | telltale | `telltale mutants` | `telltale fail-before` | The setup |
|---|---|---|---|---|
| Step 4, run 1 | built on the runner just before | 1.9 s | 2.5 s | 18 s |
| Step 4, run 3 | from the cache | 6.9 s | 6.0 s | 22 s |
| Step 5, run 3 | from the cache | 7.5 s | 5.2 s | 19 s |

Step 3's run of such a change, with telltale built on the runner, took
5 seconds for the two together; its log was not kept to the
thousandth of a second, and is not in the table.

The rule of Q8 says the slow checks are seen again, and no more. What
the table adds is this, and it is not an answer:

- In the two runs with telltale from the cache, both checks were slow,
  and the setup took as long as in the others. That fits the second
  explanation in `ACCEPTANCE.md`, something each check does with nothing
  on the runner to reuse, and not the first, something done once.
- In the run where telltale had just been built on the runner, both
  were fast. If the build leaves something on the runner that both
  checks then use, that would fit both columns. It was not tried.
- A slower runner, the third explanation, would have to come twice, in
  just the two runs with telltale from the cache, with setups of the
  usual length. That is not ruled out by two runs.

## The rule, as applied

"What decides" in `ACCEPTANCE.md`:

- **All pass:** "a reason that fits on its line reads as one, and the
  two parts of the cache that had not been seen work." All ten pass, so
  this is what the rule gives. The runs show each part once: one
  reason, in one comment; one change of source lines checked with a
  telltale from the cache; one start of `caches.yml` by `Sources/`.
- **Q2 or Q3 shows a difference not named:** none. The change to
  `Receipt.code` is one that `ACCEPTANCE.md` did not name before the
  review, and the addendum names it. No kept output has such a
  backtick, so Q2 could not show it.
- **Q5 gives another verdict than Q4's:** it did not.
- **Q6 does not start, or keeps another key:** it started and kept the
  key.
- **Q8 cannot say why:** it does not. See above.

## What the reviews found

A review of the code, on 2026-12-11, before any run on GitHub, made five
findings. All five were right.

1. **A backtick with a combining mark after it.** To Swift it is one
   character that is not "`"; to Markdown it is a backtick. A text with
   two such backticks around `*marked*` (U+0060 followed by U+0301) got
   a fence of one backtick, which Markdown closes at the first of them,
   so `*marked*` was read as Markdown.
   The review made the case with a long reason. With a short one, main
   does the same, so the fault is older than this step. `Receipt.code`
   now counts backticks by Unicode scalar.
2. **`compare.py` read "`` ` ` ``" as a gap between spans wherever it
   was**, so it could pass a change inside one span. It now reads spans
   as Markdown does, and rebuilds the span it expects by `code`'s rule.
3. **`compare.py` passed over a file it could not read** without saying
   so. It now lists every JSON file under `experiments/` it does not
   take, with why: 69, all read as JSON, none an output of the two
   checks.
4. **`compare.py` could miss a changed line** that copied a line found
   elsewhere in the summary, and measured lines in code points where
   `wrapped` counts characters. It now finds changed lines with a diff.
   It still measures in code points, of which a line has at least as
   many as characters, so a line it passes is within the width.
5. **A reason kept whole kept its spaces**, where `quoted` takes spaces
   in a row and at the ends out. It now has them as `quoted` leaves
   them.

With the fixes, main's tool on the change gave 16 small changes, all
killed, where it gave 9, all killed, before them.

A review of this report, on 2026-12-11, made seven findings. All seven
were right, and each is dealt with above:

1. `comparison.json` was of 148 receipts, made before run 1's outputs
   were kept in `runs/`, so it was not of every kept output. It was run
   again: 151, with the same result for each of the 148.
2. Q9 said less than the records hold: they name this repository. It
   now says so, as step 4's report did.
3. "A reason too long for its line is tried by the unit tests only" was
   wrong: 18 kept reasons are too long, and are cut as before.
4. What the change to `Receipt.code` changes was put too narrowly. See
   "What was built".
5. "Three times as long or more" was not so: the two checks together
   took 2.9 times as long, and the second check alone 2.0 and 2.3 times.
6. The reason is 107 characters and its line in steps 3 and 4 was 133,
   not 104 and 127.
7. The count of small changes was given without the lines it is of.

## Limits

- **Each new thing was seen once on GitHub**: one reason in one comment,
  one change of source lines checked with a telltale from the cache,
  one start of `caches.yml` by `Sources/`.
- **A backtick with a combining mark** is tried by the unit tests
  only. No kept output has one. A reason too long for its line is in
  the kept outputs: of the 30 reason lines in the 75 receipts made, 18
  are still cut, and are the same as main's.
- **76 of the 151 kept outputs were read by neither tool**: older
  schemas of fail-before's output, which this version of the receipt
  does not read. That both refused them alike is all Q2 says of them.
- **A line is counted in characters, not in how wide it shows.** A
  character that takes two columns on a screen, or none, counts one.
  That was so before this step.

## Open after this step

- The two checks are slower when telltale comes from the cache: 12.9
  and 12.7 seconds together, 2.9 times the 4.4 of the one run where it
  was built on the runner first. `telltale mutants` took 3.6 and 4.0
  times as long, `telltale fail-before` 2.3 and 2.0 times. 2 of 2 such
  runs, against 1 of 1. Not looked into.
- Fetching the toolchain's cache took 37.3 seconds in one run and 14.2
  to 20.4 in five others.
- Carried from step 4: GitHub's warning of Node.js 20, in every run.
- Carried from step 3: a manifest that does not compile ends a run with
  no receipt; the function that runs a whole check has no unit test, in
  either check; the list of build errors for `apple/swift-collections`
  pull request 827 differs from run to run.

## Reproducing

The checks made on this machine, with the commands, are in
`by-hand/local-checks.md`. Q2 and Q3:

```sh
git worktree add --detach .work/phase3-step5/main c599940
(cd .work/phase3-step5/main && swift build -j 4 --product telltale)
swift build -j 4 --product telltale
python3 experiments/phase3-step5/compare.py
```

The record of a run on GitHub, for its number in `runs/runs.json`:

```sh
gh api repos/<owner>/<repository>/actions/runs/<run>/jobs
gh run view <run> --log
gh run download <run> -n telltale-receipt
gh api repos/<owner>/<repository>/issues/<pull request>/comments
gh cache list --json key,ref,sizeInBytes,createdAt
```
