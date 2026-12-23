# swift-telltale

A tool that shows which changed lines in a Swift pull request no test would
notice breaking. Read `PLAN.md` first: it holds the goal, the design
principles, the current status and the next action. Update its status line
when the state changes.

## Rules

- Everything committed here is written in English and must be fit to publish.
  The repository is public (since 2026-12-11).
- This file is for any agent that works here. `CLAUDE.md` takes it in
  and adds only what is Claude Code's own; a rule that holds for every
  agent is written here and not there.
- The history before 2026-12-11 is not in this repository (decision 26
  in `PLAN.md`): commit ids, pull request numbers and run ids that a
  report cites before that day are of the earlier history. Never push a
  commit of that history here.
- Sample data comes from public repositories only. Never run the tool on, or
  name, a private or employer repository, and never name a person, in any
  file, commit message or experiment output. A public repository is referred
  to by its owner and name or its URL, even when the owner's handle is a
  person's name; do not add anything about the person beyond that.
- Commit and push only when the owner asks. The same goes for creating the
  GitHub repository or changing its visibility.
- Do not weaken a design principle in `PLAN.md` to make a result look better.
  In particular: unknown is never reported as pass, every count carries its
  denominator, and no model decides a result.
- A decision rule for an experiment is written down before the experiment
  runs. If the rule turns out to be wrong, say so in the report; do not
  quietly change it.

## Layout

- `PLAN.md`: the brief and roadmap.
- `Package.swift`, `Sources/`, `Tests/`: the tool. `TelltaleCore` holds the
  logic and `telltale` the command line. No dependencies.
- `experiments/phaseN/` and `experiments/phaseN-stepM/`: one folder per
  experiment. Each holds what that experiment has of these: its harness
  or runner, its sample or cases, the outputs it kept, `ACCEPTANCE.md`
  with what was expected, written before the run, and `REPORT.md` once
  it is done. Not every folder has each.
- `regression/`: one set of checks for the tool as it is.
  `regression/run.py` makes its own small packages, runs the tool on them
  and compares each output byte for byte with the files under
  `regression/expected/`; `regression/stand_in.py` stands in for the
  mutation tool in two of its cases, and `stand_in_lists.py` in four;
  `stand_in_waits.py` stands in for that tool and for `swift` in the six
  of a time limit. Its docstring says how to run one
  part or one case, and how the expected files are recorded again.
- `AGENTS.md` and `CLAUDE.md`: what an agent is to know before it works
  here.
- `action/` and `.github/`: the two scripts and the workflow that run the
  checks on a pull request, and the configuration they read from the base
  branch. That configuration, `.github/telltale.json`, may name the checks
  to run under `"checks"`: `mutants`, `fail-before` or both, and both
  without the key. With `fail-before` alone the setup leaves the mutation
  tool out. The workflow keeps fail-before's times as an artifact of their
  own, `telltale-times`, and the logs, of a run that succeeds too, as
  `telltale-logs`: `checks.sh` copies into them what each run of the tests
  and of the mutation tool wrote, 500 files at most, the last 5 MB of each
  and 100 MB in all, and says how many of how many it cut or left out.
  Fail-before runs first. The workflow's
  first step sets a deadline for both checks, 41 of the job's 45 minutes,
  in `TELLTALE_DEADLINE`, and `checks.sh` gives each check what is left of
  it; a check that runs out of time says so in the receipt.
  `action/setup/` is what a runner needs for them,
  with the pins and the caches' keys, and a second workflow runs it on the
  default branch to make the caches every pull request reads. A third,
  `telltale-fork-comment.yml`, posts the receipt of a pull request from
  a fork, with `action/fork-outputs.py` and `action/fork-note.md`: it
  runs as the default branch has it and reads the fork's run as data
  only. `pull-request.yml` and `caches-call.yml` are the first two in
  the form another repository calls; that form leaves out a pull request
  from a fork. A push to the branch of an open pull request starts a run
  on a macOS runner if the pull request has the workflow file, merges
  without conflict, and its last commit's message has no `[skip ci]`.
  The repository is public, so a
  run on a standard runner costs nothing, but it still takes the
  machine for minutes: put `[skip ci]` in the message of a commit that
  needs none.
- `.work/`: clones, build products, logs and per-PR records. Not committed.
  Safe to delete; the harness recreates what it needs except the clones (see
  the experiment's report for how they were made).

## Building and running the tool

```sh
swift build -j 4
swift test -j 4
swift run -j 4 telltale mutants --base <ref> --tool <swift-mutator> \
  --project <clean checkout> -- <swift test arguments>
swift run -j 4 telltale fail-before --base <ref> \
  --project <clean checkout> [--times <file>] -- <swift test arguments>
# both take --time-limit <seconds>, of the whole command
swift run -j 4 telltale receipt --mutants <file> --fail-before <file> \
  --out-dir <folder>
```

After a change to the tool, run the set in `regression/`:

```sh
swift build -j 4
python3 regression/run.py run --tool <swift-mutator>
```

It needs a Swift toolchain, this checkout's build of telltale, the
SwiftMutator binary below for the cases that use it (without `--tool`
those cases, and the receipts made from their outputs, are unknown and
the run ends with 1; the cases that use a stand-in need none), and
`cmark-gfm` on PATH and macOS's `sandbox-exec` for its
case of `experiments/phase3-step9/accept.py` (without either, that case
is unknown). It needs no network and no clone
of another package. Its 56 cases took 12 minutes (735.2 s) in a new
clone here, with four jobs (`experiments/phase4-step1/REPORT.md`); step
2 of Phase 4 made them 61, which took 12.7 minutes (763.4 s) in this
checkout (`experiments/phase4-step2/runs/b1.txt`), and 772.2 s once the
tests that time commands had margins of whole seconds. Step 4 of Phase 4
makes them 84, whose time is not measured yet. It ends with 0 only if
every case is as expected, and leaves `git status` as it was.

`telltale mutants` needs a SwiftMutator binary built from the commit the
trial pinned (`experiments/phase1-step2/REPORT.md` says how). It clones the
project into a work folder and builds there, so the project's own checkout
and build folder are left alone. It asks that tool for its list first, and
builds nothing if the list holds nothing on a changed line. `telltale
fail-before` works the same way
and needs no other tool. It runs the tests with `--parallel --num-workers 1
--xunit-output` and reads which failed from the report files that writes.
Neither builds anything for a change that alters the source files it would
look at in blank and comment lines alone, by the rule in
`Sources/TelltaleCore/CommentsAlone.swift`; fail-before still builds where
there is another file to undo, such as a resource.
With `--time-limit <seconds>` either check ends when that time is over:
what it started is ended, everything of its session, and the output judges
nothing and gives the limit as its reason. Git's first commands, which
find the commits and, for fail-before, the names of the changed files, are
not held to it, and a command that ends by itself just as the limit comes
keeps its result.
With `--times <file>` fail-before also writes, as JSON, how long each of
its parts took, from the commands it starts, and changes nothing of its
result.
`experiments/phase4-step2/check.py` checks that, and `checks.sh` with
each configuration of the checks; its docstring gives the commands. Of its
B4, the three cases of both checks compare with the script of before that
step, which ran mutants first, and so no longer hold.
`github.py` beside it fetches what a run on GitHub left, keeps it
trimmed, and judges that step's two trials from the kept files alone.
`experiments/phase4-step3/replay.py` is the harness of the replay the
owner sorted. Its `tally` and `check` read the kept files and the
clones of its three packages under `.work/repos/`, and need no network
or build; its rows are not run again, and its docstring says how each
was run.
`experiments/phase4-step4/accept.py` has the checks of that step that need
only kept files, clones and small packages: `z1` holds the rule on
comments to the 24 rows of the replay, and builds nothing. `z7` runs
`checks.sh` on small packages with too little time, and `z8` looks at the
logs it leaves; both take `--tool <swift-mutator>`, and about 3 minutes
and one. `z4` makes the
receipts of the 22 rows that have one again from the kept outputs, and
holds them to what comes first, to their length, and to the same bytes in
all but `receipt.md`; it needs this checkout's build and no clone.
`z9` holds the rule for the line a removed call starts on
(`Sources/TelltaleCore/RemovedCall.swift`) to the 29 such calls in the
kept rows; it needs the clones, `--repos <folder>` if they are elsewhere,
and builds no package. `z12` holds the limit on the kept logs with a
stand-in for telltale, and needs no build and no mutation tool.
Each step's `accept.py` under `experiments/phase1-step3/` to `phase1-step9/`
runs the tool on that step's acceptance cases, the later ones with the
helpers of the earlier; the docstrings give the commands, and some say how
long a case takes. An earlier step's runner records what the tool was at that step,
and most no longer pass with the tool as it is: they look for an output
schema, reasons and wording that later steps changed. Step 9's runner
runs the cases of steps 6 to 8 again, but for one of step 7's, with the
tool as it is now. Like the other runners under `experiments/`, it is
a record of what the tool was at its step, and not what to run after a
change to the tool: that is `regression/run.py`.
One check of it, F3, expects 7 of 7 tests where the tool has counted
none since step 3 of Phase 3: a change with nothing to undo is no longer
built. Another, F2, needs a run of the tool as it was at a commit of the
earlier history, which a new clone does not have: there it is unknown,
as are the comparisons with an older tool in steps 4, 6 and 8 of Phase 1
and step 3 of Phase 3. The runner's `check` writes `outputs/` and
`acceptance.json` in its folder again, which are committed files: look
at `git status` afterwards. `experiments/phase3-step3/accept.py` has the cases of a change with
nothing for the checks to look at. Its S5 has a change of comments alone
built and tested, which step 4 of Phase 4 turned round.
`experiments/phase2-step2/accept.py` has the receipt's checks. Step 9's
runner runs four of its six, W1, W2, W3 and W5, on receipts made from
its own outputs of fail-before. Run by itself it stops
at its first case, before any check
(`experiments/phase3-step8/REPORT.md`). For the receipt as it is now,
`experiments/phase3-step8/check.py` reads the receipts that step kept,
and `experiments/phase3-step9/accept.py` runs the steps of the workflow
for forks on this machine against made-up answers of GitHub; each
docstring gives the commands.

## Running the Phase 0 harness

```sh
python3 experiments/phase0/harness.py run --repo apple/swift-collections --pr 888
python3 experiments/phase0/harness.py collect
python3 experiments/phase0/harness.py report
```

`collect` writes `experiments/phase0/results.jsonl` again from the
records under `.work/`, whichever are there: with fewer records than the
sample it replaces the committed file with fewer lines. Do not commit
that.

Phase 1 has its own scripts and reproduction steps in
`experiments/phase1/REPORT.md` (the rebuild rule) and
`experiments/phase1-step2/REPORT.md` (the SwiftMutator trial, which also
needs a build of that tool under `.work/tools/`).

Keep the machine cool: builds and tests default to four jobs
(`TELLTALE_JOBS`), and only one build runs at a time.

It needs `gh` (logged in), `git`, a Swift toolchain and clones of the sampled
packages under `.work/repos/`. Two runs for the same repository can never go
at once, because they share one checkout and one `.build` folder.
