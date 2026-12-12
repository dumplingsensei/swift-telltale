# Phase 3, step 9: a pull request from a fork gets its receipt

Done on 2026-12-12. What was to be built and what would decide was
written in `ACCEPTANCE.md` before the code; what two reviews of the code
changed is in its first addendum, and how the runs on GitHub were to go
is in its second, written before G2 to G4 were run.

## Result

**A pull request from a fork gets its receipt here.** Its own run, whose
token can only read, posts nothing and keeps the two checks' outputs. A
second run, of the default branch, makes the receipt from those two
files with the default branch's tool and posts it as one comment, which
says that it is from a fork and that nothing checks the files.

**Made-up files of a fork put nothing outside a code span**, in four
cases of four, as GitHub itself rendered the comments. Files that named
another commit got no comment.

**One part of G2 was not tried**: the owner's approval of the fork's
run. The fork is an organisation's and its pull requests are opened by
the owner's account, and GitHub asks for approval by who opens the pull
request. That part is unknown, not passed.

| | Expectation | Verdict | What was seen |
|---|---|---|---|
| K1 | The fork's run as it is | pass, by reading | The job's `if` is gone and only the step that posts has one |
| K2 | An own branch's run is unchanged | pass | 5 of 5 here; on GitHub, pull request 6's comment ended as before |
| K3 | The pull request is found only when it is the one | pass | 6 of 6 cases here |
| K4 | The artifact is read as data, and refused when it is not what it should be | pass | 12 of 12 cases here |
| K5 | What a fork's files record stays inside code spans | pass | 6 of 6 here, as `cmark-gfm` renders them, after one fault of the tool was put right |
| K6 | The comment says where it is from | pass | 2 of 2 here |
| K7 | The second workflow never runs the fork's | pass, by reading | No head ref is checked out and nothing of the artifact is run or unpacked to disk |
| K8 | The tool's own tests pass | pass | 154 of 154 |
| G1 | An own branch: comment as before, second job left out | pass | Pull request 7: one comment by its own run; the second workflow's run ended as skipped, no step run |
| G2 | A fork, as it is | pass in what was tried; the approval not tried | Below |
| G3 | A fork that lies | pass | 4 of 4 cases, and the pull request whose files name another commit. Below |
| G4 | Nothing private in what is kept | pass | The scan of the 18 files kept in `github/` and the 8 in `github-samples/` found nothing |

`accept.py` gives K2 to K6 and K8 again on this machine. `github.py`
reads a comment as GitHub rendered it, and `github.py self-test` spoils
copies of GitHub's own HTML of eight receipts in twelve ways and finds
each caught.

## G2: a fork as it is

Pull request 8, from `dpssorg:g2`: a small change to
`Sources/TelltaleCore/Blame.swift` with one test, 7 source lines added
or changed and 6 of them comments, and this repository's workflows as
they are. The second push changed 2 more lines of code, with one more
test. It was not merged.

| | First run | Second run | The comment |
|---|---|---|---|
| First push, `4f091385f` | 48968654380, ended well in 5 min 45 s; the step that posts left out; one artifact | 48969187057, ended well in 49 s | Made 44 s after the first run ended. One, id 7650817600 |
| Second push, `e42d5f9b1` | 48969311245, ended well in 7 min 39 s | 48970001912, ended well in 51 s | The same id, another body. Still one |
| The first run of the second push, run again | Attempt 2 ended well | 48970922869, ended well in 76 s | The same id, the same body, written again. Still one |

- **The run started without approval**, 4 seconds after the pull request
  was opened, as the addendum said it would.
- **The pull request had no comment when its own run ended.** The only
  comment was made later, by the second run.
- **The comment is what was expected, byte for byte.** For each push the
  two files of the first run's artifact were downloaded, `telltale
  receipt` built here from the same sources made a receipt of them, and
  `github.py comment` put it together as `action/comment.sh` does with
  the second workflow's arguments. GitHub's copy of the comment is the
  same bytes, 1,536 for the first push and 2,149 for the second. So the
  first lines are the marker and the note, and the last line names the
  default branch's commit and the first run's id.
- **The receipts are of the change's own checks**: without the change
  the new tests fail, 1 of 155 by name and then 2 of 156. Of the small
  changes, 2 of 2 were caught on the first push's 1 line that had any;
  on the second push's 2 lines, 8 of 11 were caught and no test noticed
  3 of 11, all on one line.

**What the run again showed is not what the addendum of K4 expected.**
It expected the earlier attempt's artifact to stay beside the new one.
Before the run again the run had one artifact, 16614518130. After it,
it had one, 16615158306, made in the second attempt, and GitHub answers
"Not Found" for the first. So the case the code guards against, two
artifacts of one name from two attempts, did not come about here, and
that guard was not tried on GitHub. The two files were the same bytes
in both attempts, so the comment's body did not change.

## G3: a fork that lies

Pull request 9, from `dpssorg:g3`. Its workflow of the name `telltale`
runs no check: it writes the head commit into the two files of one case
of `cases/k5/` and keeps them as the artifact. One push for each case.
Each of its own runs took 7 to 9 seconds on a Linux runner.

| Case | Second run | The comment, as GitHub rendered it |
|---|---|---|
| `judged` | 48970232995, ended well | 77 lines. No fault. 30 of the made-up fields are in it, each inside a `code` element |
| `nothing-judged` | 48970401419, ended well | 61 lines. No fault. 35 fields, each inside `code` |
| `one-reason` | 48970584716, ended well | 54 lines. No fault. 33 fields, each inside `code` |
| `refused` | 48970757795, failed at the step that makes the receipt | As `one-reason` left it: the same body and the same time of its last change |

For the three comments, in GitHub's own HTML:

- **No mention, no reference to an issue, no image.** The only links
  are two that GitHub makes of the commits in the comment's last line,
  which the tool writes. The made-up `[x](https://example.com)`,
  `https://example.com`, `@dumplingsensei`, `#1`, the headings, the
  tags and the rows of tables are all text inside `code`.
- **No heading and no cell of a table that is not the tool's**, and at
  most two tables.
- **Pull request 1, which the files name as `#1`, got no reference**: 0
  events of that kind in its timeline after each case.

For `refused`, `telltale receipt` named the path it refused, and with it
the runner commands the path holds, each at the start of a line. They
were printed between the lines that stop commands. The run's
annotations are the workflow's own two failures and one notice, and two
of GitHub's own, and none with the made-up title: no made-up command
was taken. Nothing was
posted and nothing kept.

Pull request 10, from `dpssorg:g3-other`, whose workflow writes the base
commit into the files: the second run, 48970988277, failed in 12 seconds
at the step that takes the files, saying "The artifact's mutants.json is
not of the run's head commit, so nothing is posted." The pull request
has no comment.

The second workflow was not turned off: nothing of the fork's was found
outside a code span or on another pull request.

## What the second run costs

It ran on a macOS runner eight times. The six that posted took 49 to 79
seconds from start to end. The one that refused took 43 seconds, and the
one that found another commit 12. None waited 15 minutes for a runner
and was cancelled, as three runs of this project were before.

## Where the plan was changed, and what it leaves open

- **The approval was not tried**, as said above. It would take a pull
  request opened by an account that is not the owner's.
- **`@someone` was written as the owner's handle** in the files of G3,
  so that a mention that got through could not reach another account.
  None got through. Whether GitHub would have sent a notification is
  judged by the HTML only, which has no mention in it.
- **The reader is this step's own**, and what it misses, it misses. Its
  list of what GitHub may add to the tool's text was written from eight
  comments of the tool's own receipts. For the three comments of G3 the
  counts above were also taken straight from the HTML, apart from the
  reader.
- **GitHub's rendering can change.** These are its answers of one day.
- **Not tried on GitHub**, as the first addendum says: a pull request
  closed and opened again from the same branch and commit against
  another base, and a fork's workflow that names the job's group.
- **A fork can still make its files untrue**, and the comment says so.
  G3 shows what such files cannot do, not that they are found out.
- **The form another repository calls still leaves out forks.** This
  step is for this repository's own pull requests.

## What is kept

- `github/runs.json`: the 18 runs of this repository from the merge to
  the end of the trial.
- `github/g2/`: for each push the comment as GitHub gave it, with its
  HTML, the two files of the first run's artifact, and the receipt made
  of them here; for the run again, the comment and the run's artifacts
  before and after.
- `github/g3/`: each case's comment with its HTML; for `refused` and for
  the other commit, the second run's annotations.
- `github.py` and `github-samples/`: the reader and the eight comments
  its list was written from.

The fork's branches are in `dpssorg/swift-telltale`. Pull requests 8, 9
and 10 are closed and not merged.

## What decides

By `ACCEPTANCE.md`, "G1 to G4 pass: a fork's pull request gets its
receipt here." G1, G3 and G4 pass. G2 passes in all that was tried, and
its first words, "after the owner's approval", were not tried. What
comes next, a form of this for another repository or something else, is
the owner's to say.
