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

The first run's mutants check was the slowest, by 0.7 seconds over the
other two, in its clone and its describe. It is one run of three; this
step says nothing of it.

## M3. One try at a cold start on this machine

The same once more, with `HOME` set to a new empty folder: mutants
1.641 seconds (`git clone` 0.285, other `git` 0.135,
`swift package describe` 0.650, the rest 0.571), fail-before 1.463
(0.302, 0.141, 0.469, the rest 0.551). `checks.sh` took 3.188 seconds.

Neither check took 5 seconds. By the rule, the slowdown is not
reproduced here, and this machine is not used further for it.

What this try did not do: the folder given as `HOME` was still empty
after it. Nothing the checks ran wrote under it, so what they keep in
the user's folders, if anything, was found some other way than by
`HOME`, and was there as before. The try was colder than the runs
before it by nothing that this record can name.

## What differs on the runner

Two things this machine does not have, named here for the run on
GitHub, and not tested:

- The runner's `swift` is `/usr/bin/swift` with `TOOLCHAINS` naming the
  toolchain the setup installed under the home folder, Swift 6.4.2 from
  swift.org. Here it is Xcode's.
- On the runner, telltale is a file the cache step has just written.
  Here it was built on this machine and had been run before.

## A test of `pass.sh`

`pass.sh`, which runs one pass on GitHub, was run once here on the
first run's commit before it was committed: mutants 1.911 seconds,
fail-before 1.543. It is not one of the runs above.
