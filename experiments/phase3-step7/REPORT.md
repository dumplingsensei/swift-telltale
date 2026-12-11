# Phase 3, step 7: the checks on a pull request of another package

Run on 2026-12-11. The copy is
`dumplingsensei/telltale-trial-swift-argument-parser`, a public repository
that holds the files of `apple/swift-argument-parser` without their
history. Its pull requests 1 to 5 replay upstream pull requests 977, 966,
964, 911 and 908, and call `pull-request.yml` of this repository at
`9db68e9aa8d755f98307512534511182c5e9d1e7`, the merge of the code PR. What
would decide was written in `ACCEPTANCE.md` before the code. Two addenda
followed the code's: how the copy is made, before S3, and S9's bounds, after S3 and
before the first run on GitHub.

## Result

**On GitHub, the checks give this machine's answer for all five pull
requests.** Fail-before gives the same verdict, reason and tests named,
5 of 5. Mutants give the same small changes with the same verdicts and
counts, 5 of 5. The receipt is the same, line for line, 5 of 5. That
the two machines agree is not that the checks judged much: fail-before
named tests that fail without the change in 2 of 5, found the tests do
not build without it in 2, and could not tell in 1; mutants judged small
changes in 3 of 5, since 966's changed lines gave none to try and 908's
seven could not be built (below). Each
comment names the pinned commit and this repository, and each run's log
shows the tool was built from that commit's manifests and `Sources`.

**S9 fails on time and on length.** No job came near its limit: they
took 7 minutes 9 seconds to 14 minutes 32 seconds, of 45. But 4 of the 10 checks took more than four
times as long on the runner as here, which was the bound. One comment,
908's, has 58 lines, more than a screen; the addendum said beforehand
that it would.

**S4 gives 4 of 5.** For 964 Phase 0 found that the tests do not build
without the change. telltale says it cannot tell, for another reason: it
does not undo the file the tests fail to build without.

| | Expectation | Verdict | What was seen |
|---|---|---|---|
| S1 | The two new workflows are well formed | pass | Given in the code PR, as `ACCEPTANCE.md` says. `actionlint`'s one warning is the `job` context's two newer properties, and the runs read both |
| S2 | This repository's own check still works | pass | The code PR's run ended well. Its comment's last line was as before, and no other workflow ran |
| S3 | The answer on this machine, first | pass | Both checks on each of the five, in 89 to 323 seconds. Kept in `local/` |
| S4 | Phase 0's category and this machine's answer | 4 of 5 | 966 and 911, category A: "tests fail without the change", each naming Phase 0's 3 witnesses. 977 and 908, category C: the tests do not build without the change. 964, category C: not determinable, but for another reason (below) |
| S5 | The copy's caches | pass | Three caches made on the copy's default branch. telltale's key, `telltale-53fed48197501daf-macOS-ARM64-775126a7c505`, is the one this repository has. Each of the five pull requests' runs restored all three, as its log says, and the setup built neither tool nor the toolchain; the checks then built the project, as they do. It took a second attempt (below) |
| S6 | Fail-before on the runner gives this machine's answer | 5 of 5 | The two outputs are the same, byte for byte, for each of the five |
| S7 | Mutants on the runner give this machine's answer | 5 of 5 | `compare.py` finds every small change the same, with all it says, and every count, file by file and in all. Two fields differ and are not judged (below). No small change on either machine did not finish in time |
| S8 | The receipt names its tool | 5 of 5 | Each comment ends "with the tool as it is at 9db68e9aa of dumplingsensei/swift-telltale". Each log says "telltale is dumplingsensei/swift-telltale at 9db68e9a…" and "telltale is from the cache: a build of the manifests and Sources that 9db68e9a… has" |
| S9 | A job's length, and the receipt's | fail | Jobs: 5 of 5 within 30 minutes. Checks: 6 of 10 within four times their time here. Comments: 4 of 5 within 50 lines, each three more than its receipt, as the addendum said |
| S10 | Nothing private | pass | The scan of what is kept, in this repository and in the copy, found nothing (below) |

## The times

Times here are in `local/times.jsonl`, in whole seconds, kept before the
runs on GitHub. The ratios use the same times to a hundredth, in
`local/times-from-logs.jsonl`: from the moment `checks.sh` made its
folder of logs to the last change of each check's log, as this machine's
files record them. That file was written after the runs, from the same
files, when a review found the rounding mattered for one check. Times on
the runner run from the step's start to the line that says a check
ended, as the log stamps them (`runner/times.jsonl`).

| Pull request | Mutants here | On the runner | Times | Fail-before here | On the runner | Times | Job |
|---|---|---|---|---|---|---|---|
| 977 | 77.37 | 308.2 | 3.98 | 44.37 | 139.3 | 3.14 | 8 min 26 s |
| 966 | 30.85 | 161.1 | **5.22** | 57.40 | 212.4 | 3.70 | 7 min 9 s |
| 964 | 64.23 | 306.3 | **4.77** | 30.45 | 122.9 | **4.04** | 8 min 8 s |
| 911 | 197.06 | 543.7 | 2.76 | 125.86 | 272.8 | 2.17 | 14 min 32 s |
| 908 | 56.10 | 301.9 | **5.38** | 77.34 | 227.2 | 2.94 | 10 min 8 s |

977's mutants are within the bound by the time to a hundredth, 77.37
seconds, and 0.2 seconds over it by the rounded 77 that was kept before
the runs. By that file alone, it is 5 or 6 checks of 10 within the bound;
S9 fails either way.

Three of the four over the bound are mutants, the first check in a
job; the fourth is 964's fail-before, at 4.04. The four were checks of
30 to 64 seconds here, and 911's, the longest, took 2.2 and 2.8 times as
long. But the length here does not order them: 977's fail-before, 44
seconds here, took 3.14 times as long, and 964's mutants, 64 seconds,
4.77. This step does not show where the runner's extra time goes. Step 6 found `swift package describe` took 7.2 and
4.4 seconds on the runner, against about 0.5 here.

The S9 addendum said step 6 saw the runner take one to two and a half
times as long as this machine. That was for the passes after the first.
Step 6's first pass on the runner took 8.456 seconds for mutants, at
least 3.7 times its time here; the addendum left it out.

## Not as expected

- **964 is "not determinable" for another reason.** The change touches
  `Sources/ArgumentParserTestHelpers/TestHelpers+SwiftTesting.swift`,
  which is in no test target. It imports `Testing`, as test code does.
  Fail-before undoes no such file, since undoing it could change which
  tests there are. Phase 0 undid it, and the tests did
  not build. So both say they cannot tell, for different reasons. S4
  asked for the reason "the tests do not build", so 964 does not agree.
  Whether this is a fault of the tool is the owner's to say.
- **908's mutants judged nothing.** Its seven small changes are all "not
  determinable": "the build with the switches in it failed again at a
  line that was already left out". The mutation tool's build of the
  change does not compile, at a line of
  `Sources/ArgumentParser/Validators/AsyncCompletionsValidator.swift`.
  It is the same on the runner, so S7 counts it as the same. But it is
  an answer of nothing for one of five pull requests. The list of its
  seven changes, each with that reason, is 18 of the receipt's 55 lines.
  The S9 addendum said "most of them", which overstated it.
- **Two fields of mutants differ, and are not judged.** The mutation
  tool's executable has another checksum on each machine, since each
  built it. And for 964 both machines say the record of which code ran
  could not be read, naming another file of the project as the one that
  could not: `ArgumentSet.swift` here, `ArgumentDefinition.swift` on the
  runner. Without that record on either machine, nothing judged depends
  on it. Every other field of the five pairs is the same.
- **Two runs got no runner.** The copy's first caches run and its first
  run for pull request 1 each waited 15 minutes and were then cancelled:
  "The job was not acquired by Runner of type hosted even after multiple
  attempts", with a notice that macOS arm64 runners were short. Neither
  ran a step. Each was started again with nothing changed, and the
  second attempt is the one reported. The other four pull requests' runs
  got a runner the first time.

## Nothing private

These were scanned for this machine's paths, the owner's address, the
host's name, and attribution to an assistant:

- the 11 commit messages of the copy, before they were pushed;
- the copy's five pull requests, their comments and the copy's
  description, which were also scanned for `@`, `#` before a number and
  URLs, and have none;
- every file this step keeps here.

The scan of the commit messages also looked for `#` before a number,
`@` and URLs. The copy's branches leave out the file of code owners and
the update bot's configuration. Upstream's two workflows were turned off
before any pull request was opened, and the list of workflows shows
them as turned off by hand.

## What decides

`ACCEPTANCE.md` says: "A job runs out of its time, or S9 fails on time:
the next step is to limit what one job tries, before anything else is
built on the trial." S9 fails on time, so by its rule the next step is
to limit what one job tries.

The bound that failed is the one on each check, four times its time
here. I set it in the addendum from step 6, which had nothing to build.
No job came near its own limit, and the longest took a third of it. The
checks over the bound are the short ones. The rule may be wrong in the
case it met: it was written for a job too long for its limit, and that
is not what happened. It is not changed here. Whether to follow it is
the owner's to say.

S9 also fails on length, for 908's comment, and "What decides" has no
rule for that. So S9 fails even if the rule on time is set aside, "All
pass" does not apply, and going on to pull requests from forks would be
a new decision of the owner's.

S4 differs for one of five. By its rule, that does not stop the step,
and the owner says whether 964 is a fault of the tool.

## What this step leaves

- `ACCEPTANCE.md`: the expectations and four addenda, the last two
  written in this step.
- `local/`: this machine's two outputs and receipt for each pull
  request, `times.jsonl`, and `times-from-logs.jsonl` (above).
- `runner/`: the same from each run's artifact, and `times.jsonl` with
  each run's id, attempt, job time, check times and comment lines.
- `compare.py`: the comparison for S6 and S7. A review found that its
  first form compared too little: not each small change's reason, nor
  each file's counts, nor the baseline's. It now compares every field,
  and the result is the same.
- The copy, with its five pull requests open, not to be merged.
