# Phase 3, step 6: where the time of the slow checks goes

Run on 2026-12-11: three runs of the checks on this machine for each of
two commits, and one run on GitHub, on a `macos-15` runner, arm64, with
Xcode 26.3 for its SDK and the toolchain of Swift 6.4.2. What would
decide was written in `ACCEPTANCE.md` before any measurement, and two
addenda to it before the run on GitHub. The tool and the default
branch's workflows are not changed by this step.

## Result

**The time goes to `swift package describe`.** On GitHub, with telltale
from the cache, the first pass of the two checks took 8.456 and 7.165
seconds, and the pass after the build 1.507 and 3.451. Of the 10.663
seconds between them, summed over the two checks, 10.611 (99.5 %) were
in `swift package describe`, which each check runs once, in its clone of
the project. The rule names a kind of call that holds at least 70 %.

- In the first pass the two describes took 7.215 and 4.376 seconds. In
  the four describes after them, two in each later pass, 0.515, 0.480,
  0.506 and 0.474.
- Inside the two slow describes, the sampler saw `xcrun` look up a tool
  five times each (`--show-sdk-platform-path`, `--find libtool`,
  `vtool`, `--find xctest`, `--find metal`), and each time an
  `xcodebuild -sdk … -find …` or `-version` under it, one of them seen
  across 0.851 seconds of samples. In the first describe it also saw the
  manifest compiled: `swiftc`, `swift-frontend` on `Package.swift`,
  `clang` and `ld`, for about 3.5 seconds. In the four later describes,
  each in 2 samples, it saw no `xcodebuild`, which does not show that
  none ran: one shorter than the time between samples could fall
  between them. In pass C's first it saw a `swiftc`, whose arguments as
  kept do not name its input, with a child `swift-frontend`. These are
  given as seen, not as causes.
- **Whether it is paid once in a job, the rule does not say.** Pass B's
  checks took 1.693 and 3.626 seconds: fail-before was between the two
  bounds, 3.5 and 5. The bounds were set on the whole check before the
  pull request's own shape was known, and that shape puts fail-before
  near 3.5 without its describe (see "What the rules got wrong"). What
  was seen is two slow describes, the second after the first had ended,
  and then four fast ones. That one describe makes the next fast is not
  what was seen.
- **What a build does, the run does not say.** By the first addendum,
  pass C's rule is read only if pass B is slow, and B was not.
- Pass A was slow: both checks over 3.5 seconds.
- On this machine the slowdown did not show, with `HOME` set to a new
  empty folder either.
- One run on GitHub, of the two the step allows.

| Expectation | Result | Evidence |
|---|---|---|
| M1. The wrappers see every call | pass | On this machine, for the commit of one changed file: each check's `git clone` and `swift package describe` logged, and at most 0.911 seconds of a check covered by no call, under the bound of 1 (`by-hand/local-checks.md`) |
| M2. The floor on this machine | pass | Three runs: mutants 1.572 and fail-before 1.527 seconds at the median, by kind in the same file |
| M3. One try at a cold start on this machine | pass | Made: 1.641 and 1.463 seconds, so not reproduced, and this machine was not used further for it. The folder given as `HOME` was still empty after it, so the try is not shown to have been any colder |
| M4. One run on GitHub | pass | Run 1, on pull request 27: telltale from the cache under `telltale-53fed48197501daf-…`, "the cache had all three", three passes, the wrappers' logs and the samples of each kept (`runs/`) |

| Rule | Outcome |
|---|---|
| Where the time goes | `swift package describe`: 10.611 of A − C's 10.663 seconds, 99.5 % |
| Once or every time | Neither is said: pass B 1.693 and 3.626 seconds |
| What a build does | Not read: pass B was not slow |
| If pass A is not slow | Does not apply: pass A 8.456 and 7.165 seconds |
| Runs on GitHub | 1 of at most 2 |

## The run on GitHub

Run 1 (48640386945), on pull request 27, which is not for merging. Its
workflow file is the pull request's own, with the three passes in it
(`runs/run1-workflow.diff`); the setup, the scripts and the tool were
main's at 437f27e. Its head commit, 6bf00fc, changes 11 files, none a
target's, so both checks end early, as for any such change. The job
took 181 seconds and ended well. Its comment on the pull request is
pass A's receipt (`runs/pr27-comments-after-run1.json`).

The setup found all three caches: "Made in this run: nothing, the cache
had all three", and "telltale is from the cache: a build of the
manifests and Sources that 437f27e… has". So pass A is the case of steps
4 and 5, and not the one that built first.

Each pass ran `action/checks.sh` of main through `pass.sh`, with new
folders for the outputs and the work, wrappers of `git`, `swift` and
`telltale` first on PATH, and the sampler going. Pass B came right after
pass A. Between B and C, `swift build -c release -j 4 --product
telltale` in the checkout of main took 37 seconds; pass C then ran the
same telltale from the cache as A and B. No pass warned that it measured
less than it should. Each logged 54 calls, with no two at depth 1
overlapping, and each check ended as it should: mutants with status 0,
fail-before with 1, and a receipt made.

Seconds, from the wrappers (`runs/run1-pass*/summary.json`):

| Pass | Check | Whole | `git clone` | other `git` | `swift package describe` | The rest |
|---|---|---|---|---|---|---|
| A | mutants | 8.456 | 0.067 | 0.248 (10 calls) | 7.215 | 0.926 |
| A | fail-before | 7.165 | 0.065 | 0.422 (31 calls) | 4.376 | 2.302 |
| B | mutants | 1.693 | 0.073 | 0.146 (10 calls) | 0.515 | 0.959 |
| B | fail-before | 3.626 | 0.068 | 0.435 (31 calls) | 0.480 | 2.643 |
| C | mutants | 1.507 | 0.072 | 0.156 (10 calls) | 0.506 | 0.773 |
| C | fail-before | 3.451 | 0.054 | 0.448 (31 calls) | 0.474 | 2.475 |

`checks.sh` as a whole took 15.835, 5.418 and 5.044 seconds. `telltale
receipt` took 0.015, 0.011 and 0.012. No `swift` call other than the
describes was made.

A − C, summed over the two checks, is 10.663 seconds: `swift package
describe` 10.611, other `git` 0.066, `git clone` 0.006, and the rest
−0.020. The rest was 0.153 seconds more in A's mutants than in C's, and
0.173 less in A's fail-before, so the −0.020 is a sum of two shifts that
cancel, not a rest that stayed the same. The run does not split the rest
into what the wrappers cost and telltale's own work.

**The rest is many short gaps.** It is the time between one logged
call's end and the next one's start, and before the first and after the
last: 13 gaps in mutants and 34 in fail-before, in each pass. Their
medians were 68 and 67.5 ms in A, 86 and 78.5 in B, 51 and 70 in C; the
longest was 145 ms, in C's fail-before. There is no long stretch in
which a call the wrappers miss could be hidden. On this machine the same
gaps were 40 to 48 ms at the median.

## What the sampler saw

The sampler listed the processes about every 0.27 seconds on the runner:
58 samples in pass A's 15.8 seconds, 21 in B's 5.4, 20 in C's 5.0. A
fast describe was in 2 samples, so what it shows of one is thin. The
samples are in `runs/run1-pass*/samples.txt`, with the runner's folders
replaced by names in angle brackets.

Pass A's first describe, 7.215 seconds, from its start (times as seen,
to the nearest sample):

| Seen from | to | Process |
|---|---|---|
| 0.2 | 7.2 | `swift-package describe --type json` |
| 0.2 | 0.4 | `xcrun --sdk macosx --show-sdk-platform-path`, and `xcodebuild -sdk …/MacOSX26.2.sdk -version PlatformPath` |
| 1.0 | 1.0 | `xcrun --find libtool`, and `xcodebuild … -find libtool` |
| 1.2 | 1.7 | `xcrun vtool -show-build …/libPackageDescription.dylib`, and `xcodebuild … -find vtool` |
| 2.0 | 2.0 | `xcrun --sdk macosx --find xctest`, and `xcodebuild … -find xctest` |
| 2.3 | 3.1 | `xcrun --find metal`, and `xcodebuild … -find metal` |
| 3.4 | 3.4 | `xcrun --kill-cache`, three of them, each with parent 1 |
| 3.4 | 6.9 | `swiftc`, and in it `swift-frontend -frontend -c -primary-file …/Package.swift` (3.7 to 5.6), `clang` (5.9 to 6.9) and `ld` (6.1 to 6.9), with an `xcodebuild … -find ld` (6.1 to 6.6) |

The three SwiftPM calls of `git` in the clone came at 7.0 to 7.1, after
all of it.

Pass A's second describe, in fail-before, 4.376 seconds: before
`swift-package` was seen, `xcodebuild -sdk macosx -version Path` (0.2 to
0.5) and `xcodebuild … -find swift` (0.7 to 1.0); then `swift-package`
from 1.3 to 4.2, with the same five lookups of `xcrun`, each with its
`xcodebuild`, each seen for 0.3 seconds, from 1.3 to 3.9. No compile of
the manifest was seen in it.

In B's two describes, one sample each listed an `xcrun`, and none an
`xcodebuild`. In C's, the samples listed neither. In C's first, one
sample listed a `swiftc`, whose arguments as kept do not name its
input, with a child `(swift-frontend)`, and
in C's second one listed `swift-frontend -frontend -print-target-info`.
In A's two describes, 17 of 683 listed lines, in 27 samples, and 14 of
338, in 15 samples, named `xcodebuild`. In each of the four later
describes, 0 of 30 to 52 lines in 2 samples did.

Spotlight's processes (`mds`, `mds_stores`, `mdworker_shared`, `mdsync`)
were busy in every pass: summed over those listed, 111 % and 263 % of a
core per sample in A's two describes, over 27 and 15 samples, 247 % and
351 % in B's and 165 % and 205 % in C's, over 2 samples each. The
sampler lists `mdworker_shared` only at 5 % of a core or more, so these
sums leave out its quieter processes. They were as busy in the fast
describes as in the slow ones.

`xcrun --kill-cache`, by `man xcrun`, "Removes the cache. Causes all
values to be re-cached." Who started the three seen here is not known: their
parent was process 1 when they were sampled.

## On this machine

`by-hand/local-checks.md` has the runs. With one file changed, each
check took about 1.5 seconds, `swift package describe` about 0.5 of it.
With this step's own change of 11 files, mutants took 1.567 to 1.969
seconds and fail-before 2.644 to 2.689, the describe again about 0.5.
With `HOME` set to a new empty folder, 1.641 and 1.463. No describe here
took more than 0.694 seconds. Here `swift` is Xcode's, where on the
runner it is `/usr/bin/swift` with `TOOLCHAINS` naming the toolchain the
setup installed.

## What the rules got wrong

**The bounds of "once or every time" were set on the whole check**, 3.5
and 5 seconds, before the shape of this step's pull request was known.
That shape, 11 changed files, makes fail-before make 31 calls of `git`
besides its clone, and on the runner its rest alone was 2.302 to 2.643
seconds. Without its describe, fail-before took 2.789, 3.146 and 2.977
seconds in the three passes, so the rule could say "once" only if the
describe of B took at most about 0.35 seconds. The rule was not changed;
it says neither, and the describes' own times are given above, as seen,
without a rule.

**M1's bound was met only on the commit it was written for.** On this
step's own change, fail-before's rest was over a second, here and on the
runner, in many short gaps. M1 is written for the commit of one file,
and passes as written.

**`by-hand/local-checks.md` names the commit its runs of the pull
request's shape were made with**, 2d7b1cc, which had the step's workflow
and scripts as they were before the review. That commit was rewritten
when the review's findings were folded in, and no branch keeps it. What it ran is what the branch has at 6bf00fc but for what the
review changed in `pass.sh`, `sample.py` and `summarize.py`, which is
what they write, not how the checks are run.

## Open after this step

What to do about it is a later step, as `ACCEPTANCE.md` says. Not tried:

- Inside the slow describes, `xcrun` started `xcodebuild` for each tool
  it looked up, and in the fast ones, each in 2 samples, it was not seen
  to. Why `xcrun` did so on the runner is not known, nor whether it
  stopped or only ran too briefly to be sampled. The setup runs
  `swift --version; xcodebuild -version` before the checks, and that
  did not make the first describe fast.
- A compile of the manifest was seen in pass A's first describe, for
  about 3.5 seconds. In pass C's first, a `swiftc` was seen within 0.506
  seconds, whose input the kept arguments do not name. Why the compile
  took so long in A is not known.
- A step in the setup that runs one describe, or the same lookups,
  before the checks is not tried. Pass A's second describe was slow
  after the first had ended, so the run does not show that one would
  be enough, nor that the time would then be paid there and not in the
  checks.
- telltale looks whether a command has ended every 50 ms
  (`Sources/TelltaleCore/Shell.swift`). How much of the gaps, 2.3 to 2.6
  seconds of fail-before on this change, is that wait is not measured.
- The setup took 106 seconds in this run, where it took 18 to 43 in
  the runs for pull requests of steps 4 and 5. In the step of the
  toolchain's cache, 88.3 of them passed from "Cache hit" to "Cache
  restored from key", where 14.2 to 37.3 did in the six runs of steps 4
  and 5. "Cache restored successfully" came at 65.3; the log does not
  say what of the time was fetching and what unpacking. After it, `swift --version;
  xcodebuild -version` in "Say which toolchain this is" took about 16
  seconds, where it took about 4 in step 5's first run.
- GitHub's warning of Node.js 20, in every run, carried from step 4.

## Files

- `ACCEPTANCE.md`: what would decide, and the two addenda, each written
  before the run on GitHub.
- `wrap/`: the wrapper and its three names. `sample.py`: the sampler.
  `summarize.py`: the split of each check's time. `measure.sh`: a run on
  this machine. `pass.sh`: one pass on GitHub.
- `by-hand/local-checks.md`: M1 to M3, and the runs of the pull
  request's shape on this machine.
- `runs/runs.json` and `runs/run1-log-lines.txt`: the job and its steps,
  and the lines of its log with times. `runs/run1-pass{A,B,C}/`: each
  pass's wrapper log, samples, summary, and the start and end of
  `checks.sh`. `runs/run1-workflow.diff`: the workflow of pull request
  27 against main's. `runs/pr27-comments-after-run1.json`: its comment.

To run one pass on this machine, after `swift build -c release -j 4
--product telltale` and a build of SwiftMutator as
`experiments/phase1-step2/REPORT.md` says:

```sh
bash experiments/phase3-step6/pass.sh A <record folder> action/checks.sh \
  <telltale> <swift-mutator> <clean clone of a commit> <base commit> \
  .github/telltale.json <out folder> <work folder>
```

The record folder must be an absolute path outside the clone: the
wrappers write their log to it from the folders telltale starts them
in. A pass of a change with
nothing to check takes a few seconds and builds nothing.
