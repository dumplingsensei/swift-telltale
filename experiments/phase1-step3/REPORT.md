# Phase 1, step 3: the wrapper

Run on 2026-12-09. Swift 6.4.2 (Xcode 27.2), macOS 27.2.1, arm64, four build
jobs. SwiftMutator as in step 2: `Joseph-Cursio/SwiftMutator`, built from a
clone at `29ed9407`. What the wrapper had to reproduce was fixed in
`ACCEPTANCE.md` before any of it was written.

## Result

**A1 to A7 pass**, with the wrapper as it stands after one review. The
wrapper that first met them was wrong in ways they did not look at, and one
sentence of `ACCEPTANCE.md` was wrong. Both are under "What the review
found".

| Expectation | Result | Evidence |
|---|---|---|
| A1. The fixture | pass | 17 mutants: 7 killed, 3 survived, 2 not reached, 5 not determinable, each as the table in `ACCEPTANCE.md`. Two attempts; the first ended at a failed build and left a results file with one `stopped` line |
| A2. swift-collections #888 | pass | 4 mutants, all killed, each a mutant of step 2's run G |
| A3. swift-collections #885 | pass | 27 mutants, 15 killed and 12 survived, each as in step 2's run E |
| A4. Lines | pass | #885: 34 changed source lines (12 and 22 by file), mutants on 10, 13 blank or comment, 11 code with no mutant; the 15 test-file lines not counted. #888: 2 |
| A5. The baseline check | pass | 5, 58 and 129 tests, the same names in the wrapper's own log and in the tool's baseline log, all passed |
| A6. It refuses when it should | pass | Three runs end with nothing judged and say why; a fourth is refused before anything is built; the four demotions are among 53 unit tests |
| A7. Nothing private in the output | pass | The six outputs hold none of this machine's folders or names |

`acceptance.json` holds the evidence for each, and `outputs/` the wrapper's
JSON for the six cases that leave one. `accept.py check` reads the logs and
folders the runs left, and uses the wrapper's own report only where there is
no other source.

What this covers is what step 2 covered: one package, two merged PRs, 31
mutants, debug builds, one worker, and a 17-mutant package made for the
cases the PRs do not show.

## What was built

`telltale mutants --base <ref> --tool <swift-mutator> [-- <swift test arguments>]`,
a Swift package at the repository's root with no dependencies. For a commit
with nothing uncommitted, it works in a folder of its own:

1. **The unchanged project.** A clone at the commit, built from nothing and
   tested with `swift test`. If that fails, names no test, or its totals
   disagree with its tests, nothing is judged.
2. **The lines.** The lines the change added or changed, from `git diff`
   against the merge base, asked for as the tool asks. Only Swift files of
   library, executable and macro targets count, by `swift package describe`.
3. **The plan.** In a second clone the tool lists the mutants on those lines
   and writes a copy with every switch in it (`mutate-without-running`).
4. **One build, one run.** The tool builds the copy from an empty build
   folder and tests it as it is (`run-without-mutating`). This path stops at
   a compile error. Step 2 ran the tool's `run`, which takes the mutant out
   and builds again in the same folder; rule 4 forbids that.
5. **If the build fails**, the compiler's error is traced to the switch on
   the nearest line above it, that mutant's line is no longer offered, and
   steps 3 and 4 start again from a new clone. At most four attempts.
6. **The two baselines.** The tool's baseline, in the build with the
   switches in it, has to name the tests of step 1 with the same outcomes.
   If not, nothing is judged.
7. **Each mutant** is judged from its result line and its own test log.

### How the tool is told which lines

The code under test is never edited. In the clone the wrapper makes two
commits: a base whose files are the commit's less the offered lines, and on
top of it a commit with exactly the commit's tree, which is checked out. The
tool is given the base as `--since`, so "the lines changed since" are the
offered lines. Leaving a line out is not offering it.

Git has to show those lines in one way only. If a line that stays reads the
same as a line that goes, git may pair it with either and report another
line as the changed one. So lines are offered by their text: every line of
the file that reads as a changed line does. The wrapper then checks that git
shows the offered lines and no others.

That has a cost, and #888 shows it. Its two changed lines each read the same
as a line in a twin function that did not change. The tool tested 8 mutants,
and 4 are reported. The other 4 are counted as `testedButNotReported`. The
run took 88 seconds where the first version of the wrapper took 76.

### What a verdict rests on

| Verdict | Needs |
|---|---|
| killed | The tool reports a failed run and `activated: true`, and the mutant's own log names a test that passed in the baseline and here failed, or started and has no outcome |
| survived | The tool reports a pass, a run that ended by itself with status 0 and `activated: true`, and the mutant's log names every test of the baseline with the outcome it had, with totals that agree and no test left unfinished |
| not reached | As survived, with `activated: false`, and some mutant of the same run that is itself judged killed or survived has `activated: true` |
| not determinable | Everything else, with one of 13 reasons |

How a mutant was killed is not reported, as the owner decided in step 2.

The tool keeps no line per test in a mutant's log unless the test command
sets a verbosity, so the wrapper adds `--verbose` to the test arguments.

## Time

| Case | Wall time | Of which |
|---|---|---|
| Fixture | 47 s | Two attempts, and one mutant that runs into the tool's 20-second limit |
| #888 | 88 s | 8 mutants tested for 4 reported |
| #885 | 363 s | 27 mutants. Step 2's run E took 321 s without the wrapper's own baseline build |

## What the review found

The first version met A1 to A7 as its own checker read them. A review by
Codex (GPT 6.2 Sol, high effort, in a checkout of its own) made eleven
findings. All were checked against the code. All eleven led to changes, one
of them (8) only in part.

1. **A test argument could put every build in one folder.** With
   `--scratch-path` the retry after a failed build landed on the failed
   build's folder, and the wrapper judged mutants from it. The reviewer ran
   this. Rule 4 was broken by an option the wrapper passed through. Now the
   arguments that move or skip the build are refused, and each build folder
   is checked to hold what a build leaves.
2. **"Killed" took the tool's word.** The tool gives the same label to any
   test command that ends with an error after its failure patterns find
   nothing. A kill now needs a baseline test that failed or was cut short,
   in the mutant's log.
3. **"Survived" compared counts.** A run with another test in place of one
   had the same count for each test class and passed as the baseline's run.
   The reviewer found that the tool keeps the test-by-test lines when the
   test command is verbose, which made a comparison by name possible.
4. **The record of running could be vouched for by a result that was itself
   thrown out**, and two mutants that share a switch were judged apart.
5. **The plan was trusted.** A plan tracked in the project would have been
   read as this run's, and the copy's path was taken from it.
6. **A7 failed on ordinary input.** A path in a test argument went into the
   report as it was. Texts are now scrubbed of the work folder, the project
   folder, the home folder and the host name. A path elsewhere that the
   user passes as a test argument is kept, and `Report.swift` says so.
7. **The results file was read loosely**: lines of three sessions read as
   one run, a number read as a truth value, and a stale report left in
   place when the run threw.
8. **Leaving a line out changed the program.** This is where
   `ACCEPTANCE.md` was wrong. It says the wrapper leaves a line out with the
   tool's `// muter:disable-next-line`, and that "a wrong guess at the
   mutant at fault costs mutants, not a wrong verdict". A comment line moves
   every line below it, which changes what `#line` gives, and the baseline
   check would not see that. The mechanism above replaced it, and with it
   the sentence holds: nothing the wrapper does on a retry touches the code
   that is built. The part of this finding not acted on: the guess at the
   mutant at fault is still the nearest switch above the error, and can
   still be wrong. It costs mutants.
9. **Line endings and git settings.** Swift reads a carriage return and a
   line feed as one character, so splitting at "\n" does not cut a CRLF
   file's lines. The reviewer showed a diff that lost a file that way. Lines
   are now cut at line feeds as bytes, and the diff is asked for with its
   options fixed.
10. **A child process could outlive a timeout**, and reading through a pipe
    could wait on a child that held it open. Commands now run in a process
    group of their own, which is killed at a timeout and when the command
    ends, and nothing is read through a pipe.
11. **The checker could pass for the wrong reason.** It passed the run of
    finding 1. It now reads the attempts' folders and logs, compares the two
    baseline logs itself, checks commits and arguments, and records which
    code each run was made with. The stand-in tool's two cases were made
    harder: its unblamable error now has a switch below it, and its other
    baseline has the right number of tests with one renamed.

One mistake of the new checker, found on its first use: it took the tool's
copy for the clone, because the copy holds a `.git` folder too, and reported
that the sources had been edited. They had not.

## Limits

- **A line is the unit of leaving out.** On the fixture, two mutants that
  would compile are lost with the two on their line that do not. The tool
  has no way to leave out one mutant.
- **Blaming is a guess.** Nearest switch above the error. A wrong guess
  leaves out a line that could have been tested.
- **A crash outside any test is not a kill.** If no test of the baseline is
  seen to fail or to start and not finish, the mutant is not determinable.
- **Flaky tests are not handled.** A test that fails by chance kills a
  mutant, and one that fails in the baseline stops the run. The tool has
  control runs and reruns for this; the wrapper does not use them.
- **A parameterised Swift Testing test is one name.** Its arguments are not
  compared. No such test was in the sample.
- **Which lines hold code is a text test**: blank, or starting with `//`.
- **Nothing ties the tool's executable to a commit.** The report gives its
  SHA-256 and the commit the wrapper was tried against.
- **The work folder is left behind**, with a build folder for the baseline
  and one per attempt: about 1 GB for swift-collections.
- **Not covered**, and refused or untested: Xcode projects, Linux, a project
  in a subfolder of its repository, submodules, more than one worker,
  release builds, `swift test --parallel`.

## Reproducing

```sh
swift build -j 4
python3 experiments/phase1-step3/accept.py run unit fixture 888 885
python3 experiments/phase1-step3/accept.py run failing unblamable other-baseline scratch-path
python3 experiments/phase1-step3/accept.py check
```

It needs step 2's SwiftMutator binary, clone of swift-collections and
fixture package under `.work/` (`experiments/phase1-step2/REPORT.md`). The
whole takes about ten minutes.
