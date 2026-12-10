# The checks of this step made on this machine

Made on 2026-12-11 on a Mac with Apple silicon, macOS 27.2.1, git
2.51.2 and Xcode's Swift 6.4.2 (swiftlang-6.4.2.1.9), which `swift` on
PATH runs here. The telltale was main's at 437f27e, built with `swift
build -c release --product telltale` in a worktree of it. The commit
with nothing to check was made by `measure.sh` on this branch at
4235b63: one line added to a text file in a new clone.

Each run below is `measure.sh` with new folders for the outputs and the
work, one after the other. The times are the wrappers' (`wrap/wrapper`),
in seconds. "The rest" is the time of a check that no logged call
covers: telltale's own work, and the wrappers'.

## M1. The wrappers see every call

Each run logged 34 calls: the three of telltale; in them 23 of `git`, 2
of them clones, and 2 of `swift package describe`; and in each describe
3 of `git` that SwiftPM made in the clone (`describe --exact-match
--tags`, `rev-parse --verify HEAD`, `status -s`, 10 to 24 ms each).
Each check has its `git clone` and its `swift package describe`. The
split below counts the calls telltale made; SwiftPM's are in the time
of its describe.

The rest was at most 0.911 seconds, in the first run's mutants check of
2.271 seconds. The bound is 1 second, since 20 % of any check here is
less. **Pass.**

## M2. The floor on this machine

| Run | Check | Whole | `git clone` | other `git` | `swift package describe` | The rest |
|---|---|---|---|---|---|---|
| 1 | mutants | 2.271 | 0.539 | 0.141 (10 calls) | 0.680 | 0.911 |
| 1 | fail-before | 1.527 | 0.309 | 0.149 (11 calls) | 0.490 | 0.579 |
| 2 | mutants | 1.462 | 0.297 | 0.140 (10 calls) | 0.470 | 0.555 |
| 2 | fail-before | 1.547 | 0.302 | 0.146 (11 calls) | 0.491 | 0.608 |
| 3 | mutants | 1.572 | 0.347 | 0.135 (10 calls) | 0.500 | 0.590 |
| 3 | fail-before | 1.509 | 0.294 | 0.151 (11 calls) | 0.482 | 0.582 |

The medians of the three runs:

| Check | Whole | `git clone` | other `git` | `swift package describe` | The rest |
|---|---|---|---|---|---|
| mutants | 1.572 | 0.347 | 0.140 | 0.500 | 0.590 |
| fail-before | 1.527 | 0.302 | 0.149 | 0.490 | 0.582 |

`telltale receipt` took 0.014, 0.011 and 0.012 seconds. No other
`swift` call was made. `checks.sh` as a whole took 4.111, 3.092 and
3.168 seconds.

The first run's mutants check was the slowest, by 0.7 to 0.8 seconds
over the other two: 0.2 to 0.24 of it in its clone, 0.18 to 0.21 in its
describe, and 0.32 to 0.36 in the rest. It is one run of three; this
step says nothing of it.

## M3. One try at a cold start on this machine

The same once more, with `HOME` set to a new empty folder: mutants
1.641 seconds (`git clone` 0.285, other `git` 0.135,
`swift package describe` 0.650, the rest 0.571), fail-before 1.463
(0.302, 0.141, 0.469, the rest 0.551). `checks.sh` took 3.188 seconds.

Neither check took 5 seconds. By the rule, the slowdown is not
reproduced here, and this machine is not used further for it.

What this try shows less of than its name: the folder given as `HOME`
was still empty after it, so nothing was left under it. Whether the
checks read anything that earlier runs had kept, under the home folder
or anywhere else, this record does not say. That the try was colder
than the runs before it is not shown.

## What differs on the runner

Two things this machine does not have, named here for the run on
GitHub, and not tested:

- The runner's `swift` is `/usr/bin/swift` with `TOOLCHAINS` naming the
  toolchain the setup installed under the home folder, Swift 6.4.2 from
  swift.org. Here it is Xcode's.
- On the runner, telltale is a file the cache step has just written.
  Here it was built on this machine and had been run before.

## The shape of the pull request

Added after M3, as the addendum to `ACCEPTANCE.md` says. The commit of
M1 to M3 changes one file. This step's pull request changes 11, none a
target's, and fail-before makes two calls of `git` for each. A commit
with this step's workflow and scripts as they were before the review,
2d7b1cc (rewritten when the review's findings were folded in, and kept
by no branch), was cloned anew and checked three times against main at
437f27e with that commit's own `pass.sh`, the way the run on GitHub
does it. The review changed what `pass.sh` and the sampler write, and
not how the checks are run. Each ended as on GitHub it should: mutants with status 0,
fail-before with 1, a receipt made, and the clone left with nothing
that git does not track.

| Run | Check | Whole | `git clone` | other `git` | `swift package describe` | The rest |
|---|---|---|---|---|---|---|
| 1 | mutants | 1.969 | 0.529 | 0.155 (10 calls) | 0.694 | 0.591 |
| 1 | fail-before | 2.676 | 0.287 | 0.397 (31 calls) | 0.485 | 1.507 |
| 2 | mutants | 1.775 | 0.560 | 0.139 (10 calls) | 0.492 | 0.584 |
| 2 | fail-before | 2.644 | 0.292 | 0.406 (31 calls) | 0.471 | 1.475 |
| 3 | mutants | 1.567 | 0.312 | 0.135 (10 calls) | 0.509 | 0.611 |
| 3 | fail-before | 2.689 | 0.302 | 0.366 (31 calls) | 0.493 | 1.528 |

`checks.sh` as a whole took 4.744, 4.514 and 4.351 seconds.

Fail-before's rest is over 1 second here, where M1 allows at most 1.
It is not one long stretch that a call the wrappers miss could fill: it
is 34 gaps, before, between and after fail-before's 33 logged calls,
of 14 to 100 ms, 42 to 44 ms at the median. Mutants has 13 such gaps,
of 13 to 101 ms, 40 to 48 at the median, which make its 0.58 to 0.61.
Each gap holds a wrapper's clock read and its log line, a shell and a
clock read of the next wrapper, and telltale's own work between the two
calls. Telltale's work includes a wait: it looks whether a command has
ended every 50 ms (`Shell.swift`), so it sees each end up to 50 ms
late. The runs here do not split these.

Three runs of the same without the wrappers, `checks.sh` alone, took
3.974, 4.050 and 3.971 seconds, where with them it took 4.351 to 4.744:
the wrappers and the sampler together added 0.3 to 0.8 seconds to a
pass in which the wrappers logged 54 calls. These runs do not split the
two. A pass on GitHub logs as many calls, but that the wrappers cost
as much in each pass is not shown: one that ends a little later can
cost a whole wait of 50 ms more. The report gives the gaps of each pass
on GitHub, so that what of A − C is in them can be seen.

## A test of `pass.sh`

`pass.sh`, which runs one pass on GitHub, was run once here on the
first run's commit before it was committed: mutants 1.911 seconds,
fail-before 1.543. It is not one of the runs above.
