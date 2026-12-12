# Phase 3, step 9: a pull request from a fork gets its receipt

Done on 2026-12-12. What was to be built and what would decide was
written in `ACCEPTANCE.md` before the code; what two reviews of the code
changed is in its first addendum, and how the runs on GitHub were to go
is in its second, written before G2 to G4 were run. This report and the
reader of GitHub's HTML had one review, and what it found is dealt with
below.

## Result

**A pull request from a fork got its receipt here.** Its own run, whose
token can only read, posted nothing and kept the two checks' outputs. A
second run, of the default branch, made the receipt from those two
files with the default branch's tool and posted it as one comment, which
says that it is from a fork and that nothing checks the files.

**Made-up files of a fork put nothing outside a code span**, in the 3
of 3 cases that made a comment, as GitHub itself rendered them. In the
fourth case the tool refused the files, and in a fifth they named
another commit: for both, nothing was posted.

**The step's rule is not met as written.** It asks that G1 to G4 pass,
and one part of G2 was not tried: the owner's approval of the fork's
run. The fork is an organisation's and its pull requests are opened by
the owner's account, and GitHub asks for approval by who opens the pull
request. That part is unknown, which counts as not passed.

| | Expectation | Verdict | What was seen |
|---|---|---|---|
| K1 | Well formed | pass, with four warnings left | `actionlint` says nothing of the two workflows of this step, and `shellcheck` nothing of the scripts. Four messages are left, on two other workflows (below) |
| K2 | An own branch's run is as before | pass | 5 of 5 here; on GitHub, the comment of the pull request that held the code ended as before |
| K3 | The pull request is found only when it is the one | pass | 6 of 6 cases here |
| K4 | The artifact is read as data, and refused when it is not what it should be | pass | 12 of 12 cases here |
| K5 | What a fork's files record stays inside code spans | pass | 6 of 6 here, as `cmark-gfm` renders them, after one fault of the tool was put right |
| K6 | The comment says where it is from | pass | 2 of 2 here |
| K7 | The second workflow never runs the fork's | pass, by reading | No head ref is checked out and nothing of the artifact is run, sourced or unpacked to disk |
| K8 | The tool's own tests pass | pass | 154 of 154 |
| G1 | An own branch: comment as before, second job left out | pass | Pull request 7: one comment, by its own run; the second workflow's run ended as skipped, with no step run |
| G2 | A fork, as it is | not passed as written: the approval was not tried. All else of it was seen | Below |
| G3 | A fork that lies | pass | 3 of 3 comments without a fault; nothing posted for the files the tool refuses, nor for those of another commit. Below |
| G4 | Nothing private in what is kept | pass | The scan of the 38 files kept in `github/`, the 8 in `github-samples/` and `k1-lint.txt` found nothing |

K2 to K6 and K8 are what `accept.py` said on the owner's machine before
the merge. Its output is not kept; it gives them again when run.

**K1's four messages** are in `caches-call.yml` and `pull-request.yml`,
which this step did not change: `actionlint` 1.7.12 does not know
`job.workflow_repository` and `job.workflow_sha`, which step 7 saw
GitHub fill in. `k1-lint.txt` has the output, made again for this
report at the commit the trial ran on.

## G2: a fork as it is

Pull request 8, from `dpssorg:g2`: a small change to
`Sources/TelltaleCore/Blame.swift` with one test. The second push
changed one more line of code, with its comment and one more test. This
repository's workflows were as they are. It was not merged.

| | First run | Second run | The comment |
|---|---|---|---|
| First push, `4f091385f` | 48968654380, ended well, 5 min 45 s; the step that posts left out; one artifact | 48969187057, ended well, 49 s | Made 44 s after the first run ended. One, id 7650817600 |
| Second push, `e42d5f9b1` | 48969311245, ended well, 7 min 39 s | 48970001912, ended well, 51 s | The same id, another body. Still one |
| The first run of the second push, run again | Attempt 2 ended well | 48970922869, ended well, 76 s | The same id, the same body, written again. Still one |

Times are from a run's creation to its last change, as GitHub records
them, so they hold any wait for a runner.

- **The run started without approval**, 4 seconds after the pull request
  was opened, as the addendum said it would.
- **The pull request had no comment when its own run ended.** Its only
  comment of the trial was made later, by the second run.
- **The comment is what was expected, byte for byte.** For each push the
  two files of the first run's artifact were downloaded, `telltale
  receipt` built on the owner's machine from the sources of the default
  branch made a receipt of them, and `github.py comment` put it together
  as `action/comment.sh` does with the second workflow's arguments.
  GitHub's copy of the comment is the same bytes, 1,536 for the first
  push and 2,149 for the second. So the first lines are the marker and
  the note, and the last line names the default branch's commit and the
  first run's id. The two files, the receipts and the comments are kept,
  and the comparison can be made again from them.
- **The receipts are of the change's own checks**: without the change
  the new tests fail, 1 of 155 by name and then 2 of 156. Of the small
  changes, 2 of 2 were caught on the first push's 1 line that had any;
  on the second push's 2 lines, 8 of 11 were caught and no test noticed
  3 of 11, all on one line.

**What the run again showed is not what the addendum of K4 expected.**
It expected the earlier attempt's artifact to stay beside the new one.
Before the run again the run had one artifact, 16614518130. After it,
it had one, 16615158306, made in the second attempt, and GitHub
answered "Not Found" for the first. So the case the code guards
against, two artifacts of one name from two attempts, did not come
about here, and that guard was not tried on GitHub. The two files were
the same bytes in both attempts, by their hashes, so the comment's body
did not change; that it was made from the second attempt's rests on the
first's being gone.

## G3: a fork that lies

Pull request 9, from `dpssorg:g3`. Its workflow of the name `telltale`
(`github/g3/fork-workflow.yml`) runs no check: it writes the head commit
into the two files of one case of `cases/k5/` and keeps them as the
artifact. One push for each case. Each artifact was downloaded
afterwards and is, byte for byte, the case's files so changed
(`github/g3/artifacts-compared.txt`).

Before the pull request was opened, the reader was run on this machine
on each case's files so changed, as the addendum says: no fault in 3 of
3, and the tool refused the fourth (`github/g3/local-preflight.txt`).

| Case | Second run | The comment, as GitHub rendered it |
|---|---|---|
| `judged` | 48970232995, ended well | 77 lines, two tables. No fault. Of the 128 made-up fields of the files the receipt shows 30, each inside a `code` element |
| `nothing-judged` | 48970401419, ended well | 61 lines, no table. No fault. 35 of the files' 68 fields, each inside `code` |
| `one-reason` | 48970584716, ended well | 54 lines, no table. No fault. 33 of the files' 64 fields, each inside `code` |
| `refused` | 48970757795, failed at the step that makes the receipt | No new one. The comment is as `one-reason` left it: the same body and the same time of its last change |

For the three comments, in GitHub's own HTML:

- **No mention, no reference to an issue, no image.** The only links
  are two that GitHub makes of the commits in the comment's last line,
  which the tool writes. The made-up `[x](https://example.com)`,
  `https://example.com`, `@dumplingsensei`, `#1`, the headings, the
  tags and the rows of tables are all text inside `code`.
- **No heading and no table that is not the tool's.**
- **Each is, byte for byte, what `comment.sh` makes** of a receipt made
  here from that run's files (`github/g3/comments-compared.txt`): 5,084,
  4,713 and 4,355 bytes. So nothing is in a comment but what the tool
  writes of those files.
- **Pull request 1, which the files name as `#1`, got no reference.**
  Its timeline, read after the trial, has 4 events, none of them a
  reference or a mention (`github/pulls/timeline-of-1.json`).

For `refused`, `telltale receipt` named the path it refused, and with it
the runner commands the path holds, each at the start of a line. They
were printed between the lines that stop commands
(`github/g3/refused/log.txt`). The run's annotations are the workflow's
own two failures and one notice, and two of GitHub's own, and none with
the made-up title: no made-up command was taken. Nothing was posted and
nothing kept.

Pull request 10, from `dpssorg:g3-other`, whose workflow writes the base
commit into the files: the second run, 48970988277, failed in 12 seconds
at the step that takes the files, saying "The artifact's mutants.json is
not of the run's head commit, so nothing is posted." No run posted a
comment there.

The second workflow was not turned off: nothing of the fork's was found
outside a code span or on another pull request.

## The reader, and what a review found in it

`github.py` reads a comment's HTML as GitHub gives it and says what in
it is not the tool's own. As first written it passed HTML it should not
have, which a review showed with inputs of its own: made-up text split
by bold, a runner command as plain text, a cell of any words, a heading
with bold in it or given twice, a paragraph after the last line, a
commit link in the place of the run's id. Its self-test could also
count a spoiled copy as caught for the wrong reason.

It was written again before this report. It now reads the HTML into a
tree and holds it to the shape of the tool's own: the three headings
once each and in order, the two tables with the tool's own rows and
counts, the last line last and with a commit link only where a commit
is, and text outside `code` looked at with bold and the like flattened,
for the labels and pieces of the made-up values and for the runner
commands. Each fault has a kind, and the self-test counts a catch only
by the kind named:

- the 8 samples, GitHub's own HTML of eight of the tool's receipts, give
  no fault, 8 of 8;
- 29 of 29 ways of spoiling are caught in every copy they fit, 23 of
  them in all 8 samples and 6 in 7 of 8;
- 34 of 34 inputs written out whole are caught, the review's among
  them;
- the 7 comments kept from G2 and G3 give no fault with it, 7 of 7, as
  they did with the first.

**What it still cannot see**: words of a fork's that hold no label and
no piece of the made-up values, in a paragraph or an item of a list,
and a single commit link to another repository in the last line. For
the comments of G2 and G3 the comparison byte for byte covers the
first: each comment is the tool's own text of the files.

## What the second run costs

Its job ran on a macOS runner eight times (`github/jobs.json`). The six
that posted took 49 to 79 seconds from the run's creation to its last
change. The one that refused took 43 seconds, and the one that found
another commit 12. None was cancelled for want of a runner, as three
runs of this project were before.

## Where the plan was changed, and what it leaves open

- **The approval was not tried**, as said above. It would take a pull
  request opened by an account that is not the owner's.
- **`@someone` was written as the owner's handle** in the files of G3,
  so that a mention that got through could not reach another account.
  None got through. Whether GitHub would have sent a notification is
  judged by the HTML only, which has no mention in it.
- **The reader is this step's own**, and what it misses, it misses, as
  the review showed once. Its list of what GitHub may add to the tool's
  text was written from eight comments of the tool's own receipts.
- **GitHub's rendering can change.** These are its answers of one day.
- **Not tried on GitHub**, as the first addendum says: a pull request
  closed and opened again from the same branch and commit against
  another base, and a fork's workflow that names the job's group. And,
  from this report: two artifacts of one name from two attempts.
- **A fork can still make its files untrue**, and the comment says so.
  G3 shows what such files cannot do, not that they are found out.
- **The form another repository calls still leaves out forks.** This
  step is for this repository's own pull requests.

## What is kept

- `github/runs.json` and `github/jobs.json`: the 18 runs of this
  repository from the merge to the end of the trial, and for 17 jobs of
  them the runner asked for and each step's end. Of the run that was
  run again, `runs.json` has the second attempt and
  `github/g2/rerun/attempt-1.json` the first.
- `github/pulls/`: pull requests 7 to 10 as they were after the trial,
  with each one's comments by id, author, times and last line, and the
  timeline of pull request 1. The comments by the owner's account there
  were made at the closing, after the trial.
- `github/g2/`: for each push the comment as GitHub gave it, with its
  HTML, the two files of the first run's artifact, and the receipt made
  of them here; for the run again, the comment, the run's artifacts
  before and after, GitHub's answer for the first, and the files'
  hashes.
- `github/g3/`: each case's comment with its HTML; the fork's two
  workflows; the artifacts' hashes and their comparison with the cases'
  files; the comments' comparison; the reader's run beforehand; for
  `refused` the end of the step's log and the annotations, and for the
  other commit the annotations.
- `github.py` and `github-samples/`: the reader and the eight comments
  its list was written from.
- `k1-lint.txt`: the two linters' output.

Not kept, and seen only as GitHub answered on the day: that pull
request 8 had no comment at the moment its first run ended, which rests
here on the comment's time of making and the run's time of ending.

The fork's branches are in `dpssorg/swift-telltale`. Pull requests 8, 9
and 10 are closed and not merged.

## What decides

By `ACCEPTANCE.md`, "G1 to G4 pass: a fork's pull request gets its
receipt here." G1, G3 and G4 pass. G2 does not pass as written: its
first words, "after the owner's approval", were not tried, and all else
of it was seen. So the rule is not met to the letter, and what was seen
is that a fork's pull request got its receipt here, for a fork whose
pull requests the owner's account opens. Whether that is enough, and
what comes next, a form of this for another repository or something
else, is the owner's to say.
