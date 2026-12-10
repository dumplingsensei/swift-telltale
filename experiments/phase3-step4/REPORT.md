# Phase 3, step 4: telltale kept in the cache

Run on 2026-12-11, on GitHub: `macos-15` runners, arm64, with Xcode 26.3
for its SDK and the toolchain of Swift 6.4.2. What this step had to show
was fixed in `ACCEPTANCE.md` before the code was written. Four things a
review of the code found were added to it, below the rest, before any
run on GitHub.

## Result

**All eight expectations pass.**

- A pull request with nothing to check took **44 seconds** for its job,
  where step 3's run of such a pull request took 79. telltale came from
  the cache, and the step that builds it was skipped.
- The run that the merge started on the default branch built telltale
  in 33 seconds and kept it, and found the other two in the cache.
- This step's own pull request ran with the setup of before, as its base
  had it: the step kept for that built telltale, and the run ended well.
  It was also the first run on GitHub of a change to tests only.
- One thing that was not expected: the two checks took **13 seconds** in
  the run that took telltale from the cache, where they took 4 in this
  step's own run and 5 in step 3's. Each check took about three times as
  long. See "The two checks took longer".
- Three runs on GitHub, the most K8 allows, each tried once.

| Expectation | Result | Evidence |
|---|---|---|
| K1. The unit tests | pass | 141 of 141, with `theSummarySaysWhenNoSourceLineChanged`. That test failed for each of two changes made to the code it tests and undone after (`by-hand/local-checks.md`) |
| K2. The executable outside its build folder | pass | Of 4 of 4 pairs of step 3's kept outputs, the copy made the receipt that the build in place made, all three files the same |
| K3. The key is of the contents | pass | The 5 commits from step 3's merge to this step's start give one key, which the last commit to change `Sources/` and the one after it have too; the 2 before that change give another. A `Package@swift-6.swift` added in a clone changes it, and so does a line of `Sources/`; a line of `Tests/` does not |
| K4. This step's own pull request | pass | Run 1, on pull request 23: the setup said "the cache had both", the step that uses the setup's telltale was skipped and the one that builds it ran, 41 s. One comment: the sentence of a change with no source line, no table, and "Not determinable" with nothing to undo |
| K5. The run that makes the caches | pass | Run 2, started by the push of pull request 23's merge: "Made in this run: telltale.", both other caches found, and `telltale-9a0cdc6e2c8da843-macOS-ARM64-775126a7c505` of `refs/heads/main` in the list after it (`runs/caches-after-run2.json`) |
| K6. A pull request with nothing to check, after the merge | pass | Run 3, on pull request 24, opened after run 2 had ended: telltale's cache found, "Made in this run: nothing, the cache had all three.", the step that builds telltale skipped, the line about the tool says it is from the cache. 44 s, under the 55 the expectation gives |
| K7. Nothing private | pass | The kept records were searched for paths of this machine and for an address: none. They name this repository, its runs and its commits |
| K8. The runs were few | pass | 3 of the 3 it allows. See the table below |

`runs/` holds the record of the three runs (`runs.json`), the lines of
their logs the expectations are judged by, the two comments, the
annotations, and the list of caches after runs 2 and 3.

## What was built

- **`action/setup/action.yml`** builds telltale after the mutation tool,
  from the repository the action is in: the base branch in a run for a
  pull request, the default branch in `caches.yml`. It keeps the
  executable alone, in a folder of the workspace outside the build
  folder, and gives its path, what it is of, and whether it had to be
  built. The key is made of git's names for every manifest SwiftPM may
  choose, `Package.resolved` if there is one, and `Sources/`, with the
  toolchain's key. No key matches by its beginning.
- **`.github/workflows/caches.yml`** also starts when a push to the
  default branch changes those files.
- **`.github/workflows/telltale.yml`** uses the setup's telltale if there
  is one, and otherwise builds it as before. The workflow is the pull
  request's own and the setup is the base branch's, so a pull request
  can have the one of this step and the other of before.
- **`Tests/TelltaleCoreTests/JudgementTests.swift`** has a test of the
  sentence that `telltale mutants` prints for a change with no line in a
  source file. The sentence is written out in it, and three cases that
  must not print it are tried.

## The three runs on GitHub

| Run | What started it | Job | Rounded up | telltale | The two checks |
|---|---|---|---|---|---|
| 1 | pull request 23 opened: this step's code | 1 min 12 s | 2 min | built in the step kept for that, 41 s | 4 s |
| 2 | the push of pull request 23's merge, `caches.yml` | 1 min 20 s | 2 min | built in the setup, 33 s of compiling | none |
| 3 | pull request 24 opened: this report's first commit | 44 s | 1 min | from the cache, under a second | 13 s |

**Run 3 against the last run of its kind.** Run 2 of step 3 was of the
same kind of change, to no source file, with the toolchain and the
mutation tool from the cache, and telltale built.

| | Run 2 of step 3 | Run 1 of this step | Run 3 of this step |
|---|---|---|---|
| The setup | 22 s | 18 s | 22 s |
| telltale | built, 42 s | built, 41 s | from the cache, in the setup |
| The two checks and the receipt | 5 s | 4 s | 13 s |
| The job | 1 min 19 s | 1 min 12 s | 44 s |

This is one run of each, on three runners. Of run 3's 44 seconds, 22 are
the setup, and 17 of those are the toolchain's cache of 1.3 GB being
fetched and unpacked.

**What the three runs cost was not read from the account.** At the price
step 3 used, $0.062 for a minute of this kind of runner, the 5 minutes
are $0.31.

## The two checks took longer

| | Run 1 | Run 3 |
|---|---|---|
| From the step's start to `telltale mutants` ending | 1.9 s | 6.9 s |
| From there to `telltale fail-before` ending | 2.5 s | 6.0 s |

Both checks end early for such a change, after they have read the
package's description, which compiles its manifest. In run 1, `swift
build` had built telltale on that runner just before. In run 3 nothing
had been compiled on the runner before the checks. That the first
compile of a manifest on a fresh runner is the difference is a guess:
it was not tried, and one run of each cannot tell it from a slower
runner. The job is still 35 seconds shorter than run 1's, and K6 does
not depend on it.

## The receipt's reason in two code spans

In both comments of this step, as in step 3's, the reason that the check
undoing the change gives is cut at the end of a line into two code
spans: `` `…so there is nothing` `to undo` ``. That is how the receipt
writes a reason too long for one line, and was not changed in this
step. It is in the list of what is open.

## What the review found

One review of the code, on 2026-12-11, before any run on GitHub, made
four findings. All four were right.

1. **A manifest other than `Package.swift`.** A
   `Package@swift-6.swift` is chosen over `Package.swift` by a toolchain
   of that version, and the code left it out of the key and of what
   starts `caches.yml`. The key now has every such manifest and
   `Package.resolved`, and the paths of `caches.yml` have
   `Package*.swift` and `Package.resolved`. K3 passed before the change
   too: no commit of this repository has a second manifest, so K3's
   commits could not show it.
2. **K4 needs a head commit without `[skip ci]`.** The commits of the
   code had it. The last commit pushed did not, and run 1 started.
3. **A run of before the merge, started again by hand, builds telltale
   twice over.** It keeps its own workflow and takes the setup of the
   base branch as it is now. This was not tried. It costs a build, and
   the receipt is the same.
4. **K6 had to wait for K5.** A pull request opened while the run that
   makes the cache is going builds telltale itself, and says nothing of
   the cache. Pull request 24 was opened after run 2 had ended and the
   cache was in the list.

## Limits

- **The new trigger of `caches.yml` was not tried.** Run 2 started
  because the merge changed the setup. A merge that changes `Sources/`
  alone comes with a later step that changes the tool.
- **One run of each kind.** The 44 seconds of run 3 and the 13 seconds
  of its checks are one runner's.
- **A base branch other than the default branch** was not tried. A pull
  request whose base is another branch reads that branch's caches and
  the default branch's. Unless the sources are the default branch's, it
  finds telltale in neither and builds it in its setup.
- **`Tests/` is not in the key.** A change there can make telltale's
  build fail, and a run that takes telltale from the cache does not find
  that out.
- **A cached telltale has not run a change with source lines.** On this
  machine the copy was tried with `telltale receipt` only. On GitHub,
  run 3 ran both checks and the receipt with it, for a change that ends
  both before a build. A change that builds and tests the project has
  not been checked with a telltale from the cache.

## Open after this step

- The two checks took 13 seconds in run 3, where they took 4 and 5 in
  runs that had built telltale first. Not looked into.
- The receipt cuts a long reason into two code spans.
- The setup's 22 seconds are now most of a run with nothing to check,
  and 17 of them are the toolchain's cache.
- Carried from step 3: a manifest that does not compile ends a run with
  no receipt; the function that runs a whole check has no unit test, in
  either check; the list of build errors for `apple/swift-collections`
  pull request 827 differs from run to run.

## Reproducing

The checks made on this machine are in `by-hand/local-checks.md`, with
the commands. The unit tests:

```sh
swift test -j 4
```

The record of a run on GitHub, for its number in `runs/runs.json`:

```sh
gh api repos/<owner>/<repository>/actions/runs/<run>/jobs
gh run view <run> --log
gh api repos/<owner>/<repository>/issues/<pull request>/comments
gh cache list --json key,ref,sizeInBytes,createdAt
```
