# Phase 3, step 9: a pull request from a fork gets its receipt

Written on 2026-12-12, before the code. If an expectation below turns out
to be wrong, the report says so. It is not changed here after the fact.

## Why

A pull request from a fork is not checked at all: `telltale.yml` leaves
its job out, since the token of such a run cannot write a comment
(decision 23). A public package gets most of its pull requests from
forks. The owner chose this step after the receipt was shortened
(decision 31).

## The design, and what it trusts

Two runs, as GitHub's own advice for this has it.

**The first run is the pull request's own**, `telltale.yml` on
`pull_request`, as now. For a fork it runs the two checks with a token
that can only read, posts nothing, and keeps the checks' outputs as its
artifact, as it already does. Nothing in it is trusted: the workflow
file is the pull request's, and the pull request's code is built and
run on that runner, so the artifact can hold anything.

**The second run is the default branch's**, a new workflow,
`.github/workflows/telltale-fork-comment.yml`, started by `workflow_run`
when a run of `telltale` ends. It has a token that can write a comment.
It never checks out the pull request, and never runs anything the first
run made. It takes two files from the first run's artifact,
`mutants.json` and `fail-before.json`, as data, makes the receipt from
them with `telltale receipt` of the default branch, and posts that.

So the words of the comment are the tool's, of the default branch, and
only what the two files record is the fork's. The receipt writes what a
check recorded inside code spans, where Markdown reads no link, no
mention and no heading. What a fork can still do is make the files
untrue: numbers that are not what its tests did. Nothing here can check
that, and the comment says so in its first lines.

The step is for this repository's own workflows. A form another
repository calls, as `pull-request.yml` is for the first run, is a later
step.

## What is to be built

**`telltale.yml`**: the job runs for a pull request from a fork too. The
step that posts the comment runs only for a pull request of the
repository's own branches. Nothing else in it changes.

**`telltale-fork-comment.yml`**, with `contents: read`, `actions: read`
and `pull-requests: write`, and no more. Its job runs only when the run
that ended was for a `pull_request` event and its head repository is not
this one. No value of the event is written into a script's text: each
is passed in the environment. In order:

1. It checks out the default branch, for the scripts and the setup.
2. **It finds the pull request**, by asking GitHub and not the
   artifact: the open pull requests of this repository whose head is the
   first run's head repository and branch, of which exactly one must
   have the first run's head commit as its head. If none or more than
   one does, nothing is posted, and the run says so and ends well: the
   pull request was closed or has moved on, and a later run is its.
3. **It takes the two files.** The first run must have exactly one
   artifact named `telltale-receipt`; with none, nothing is posted and
   the run ends well, as the first run did not get that far. The
   artifact is at most 20 MB as GitHub gives its size. It is not
   unpacked to disk: the two members, `mutants.json` and
   `fail-before.json` at its top, are read from it, each at most 5 MB
   unpacked, and nothing else in it is looked at. Each must be a JSON
   object whose `commit` is the first run's head commit. If the artifact
   is there and any of this does not hold, nothing is posted and the run
   fails, saying which.
4. It sets up as `caches.yml` does, from the default branch, and makes
   the receipt with that telltale. If `telltale receipt` refuses the two
   files, nothing is posted and the run fails.
5. It posts with `comment.sh`, which finds the comment an earlier run
   left, as now. After the marker the comment begins:

       **From a fork.** The checks ran in this pull request's own run, with its own code and workflow, and this comment is made from the two files that run kept. Nothing checks that the run wrote them truthfully.

   and its last line reads "…with the tool as it is at `<commit>` of the
   default branch, from the files run `<id>` kept. Each run changes this
   comment."

**`comment.sh`** takes one more argument, a file whose text goes after
the marker. Without it, and with the arguments it has now, its comment
is byte for byte what it was.

**A script under `action/`** for steps 2 and 3, with Python's standard
library and `gh`, so that it can be run here against answers made up for
it.

## Expectations

Each is pass, fail or unknown. Unknown counts as not passed.

**Before the merge, on this machine and in the code PR:**

**K1. Well formed.** Both workflows pass `actionlint`, and every shell
script and step passes `shellcheck`. The reasons for any warning left
are written down.

**K2. A pull request of the repository's own branches is as before.**
`comment.sh` with its present arguments writes the same bytes as it did.
The code PR's own run ends well and its comment's last line is as
before.

**K3. The pull request is found only when it is the one.** Run against
made-up answers of GitHub: one open pull request at that commit from
that repository and branch, found; none; two; one whose head commit is
another; one of the same branch name from another repository; a branch
name with a quote, a space, `$(…)` and `&` in it. Only the first posts.

**K4. The artifact is read as data, and refused when it is not what it
should be.** Against made-up artifacts: none, two of the name, one over
the size, a member over its size, a member missing, a member only under
a folder or with `..` in its name, the same name twice, a link in place
of a member, a member that is not JSON, not an object, or with another
commit. None posts; each says why; the first ends well and the others
fail. Nothing is written outside the folder the script was given.

**K5. What a fork's files record stays inside code spans.** Two files
made up for this, in which every string a check records (paths, lines'
text, tests' names, reasons, build errors, test arguments, changes)
holds a link, a mention, a heading, a tag, a row of a table, backticks,
a line break and a backtick with a combining mark. The receipt made of
them has none of it outside a code span, by a check that reads code
spans as Markdown does. A field found outside one is a fault of the
tool, and is put right in this step.

**K6. The comment says where it is from.** Its first lines after the
marker and its last line are as written above, with the default
branch's commit and the first run's id.

**K7. The second workflow never runs the fork's.** By reading it: no
checkout of a head ref, no step that runs or sources a file of the
artifact, no event value in a script's text, and the three permissions
above.

**K8. The tool's own tests pass**, and the runner of this step's cases
is kept and can be run again.

**After the merge, on GitHub, since `workflow_run` only starts from the
default branch.** These need a fork that is not the owner's account,
which the owner is to give.

**G1. A pull request of an own branch**: its comment as before, and the
second workflow's job left out.

**G2. A pull request from a fork, as it is.** After the owner's approval
the first run ends well and posts nothing. The second posts one comment,
with the first lines and the last line of K6, and the receipt between
them is what `telltale receipt` makes here from the first run's two
files. A second push changes that comment and makes no second one.

**G3. A fork that lies.** A pull request from the fork whose workflow
keeps the files of K5 as its artifact, with its head commit in them: the
comment has nothing of it outside a code span. And one whose files name
another commit: nothing is posted, and the second run fails.

**G4. Nothing private** in what is kept.

## What decides

K1 to K8 pass: the code is merged, if the owner agrees, and G1 to G3 are
run.

K5 fails after the tool is put right, or G3 shows anything of the fork's
outside a code span or on another pull request: the second workflow is
turned off at once, and the report says what got through.

G1 to G4 pass: a fork's pull request gets its receipt here. What comes
next, a form of this for another repository or something else, is the
owner's to say.

## Known beforehand, and not covered

- **A fork can make its files untrue**, as said above. The comment says
  it; nothing checks it.
- **The second run takes a macOS runner too**, for the tool, about a
  minute with the caches. It waits for one as the first does.
- **The tool is the default branch's**, where the first run's is the
  base branch's. For a pull request against another branch the two can
  differ.
- **The lines marked on the diff** are the first run's, with the fork's
  token, as they are for an own branch.
- **A pull request by a bot of GitHub's**, whose token cannot write
  either, is not looked at.

## Added after two reviews of the code, before any run on GitHub

Nothing above is changed. The code had two reviews on 2026-12-12, each
of which looked for ways a fork could misuse the second run. Neither
found a way to run a fork's code there, to get its token, to post
anything but the tool's words, or to change another's comment. What they
did find changed the code in these ways, some of which depart from what
is written above:

- **A member is at most 1 MB, not 5.** And no string in it is longer
  than 4096 characters, nothing is nested deeper than 32, and no number
  is past what a number can hold. The files this project's own runs
  kept so far have strings of at most 420 characters, nesting of 8, and
  16 thousand bytes. The step that makes the receipt is held to five
  minutes. Under these limits the most work a file could be made to
  cause, as measured here, was 2.4 seconds and 1.7 GiB of memory.
- **The second run keeps the receipt's summary as its own artifact**,
  and only the summary. A comment that is cut says the whole is in the
  run's artifact, and for a fork that has to be this run's.
- **The pull request is asked for a second time, right before the
  post.** The setup and the receipt take a minute, in which a fork can
  push or the pull request can close. What is left is the time
  `comment.sh` takes to list the comments and write.
- **Runs wait for each other by fork, branch and commit.** The job has
  a group for that, which "What is to be built" does not name.
- **The first run's artifact is its attempt's.** A run that is run
  again keeps its earlier attempt's artifact beside the new one. Only
  an artifact made since the event's attempt began is taken, and an
  event of an attempt the run has since left posts nothing. So "exactly
  one artifact" above is of one attempt. That a run again does leave
  two has not been seen yet in this repository; G2 is to show it.
- **K5 is judged as GitHub's own Markdown reader renders the receipt**,
  `cmark-gfm`, and not only by looking for code spans: the first check
  passed text that renders as a table. Without `cmark-gfm` the runner
  gives K5 as unknown. The made-up files also hold runner commands and
  the characters that turn the direction of text.
- **A fault of the tool was found and put right, as K5 says**: a
  character that turns the direction of text went into a code span as
  it was, and can reorder what is shown beside the span. The receipt
  now writes a space for it.
- **The runner runs the workflow's own steps**, in a sandbox that ends
  a process which writes outside its case's folder, and it accounts for
  every line of the workflow: a copy of the workflow changed in any of
  eleven ways makes it fail. It reads each step's output as a runner
  does for commands.

What stays as the reviews found it, and is not put right:

- **The receipt's own text is not checked against GitHub itself** until
  G2 and G3: mentions, references and the like are GitHub's, and
  `cmark-gfm` has none of them.
- **A pull request closed and opened again from the same branch and
  commit against another base** would get the receipt of the first.
- **A fork's own workflow, once approved, can name the job's group**
  and put off the second run for its own pull request.

## How G1 to G4 are run

Added on 2026-12-12, after the code was merged and after G1 was seen,
before any run of G2 to G4.

**The fork** is `dpssorg/swift-telltale`, in an organisation the owner
made for this. Its pull requests are opened by the owner's account,
since an organisation opens none. GitHub asks for approval by who opens
a pull request and not by whose the fork is, so no approval is asked
here. **G2's "after the owner's approval" is not tried**, and the report
gives it as not tried. All else of G2 and G3 does not hang on it: the
run is still a fork's, with a token that can only read.

**G1 was seen before this was written**, in pull request 7 of this
repository, an own branch that changed no Swift file: one comment, made
by its own run 48930832654, with the last line as before; and the only
run of the second workflow, 48930985190, ended as skipped with its job
left out, no step run and nothing kept.

**G2.** Branch `g2` of the fork holds a small change to one source file
with a test of it, and this repository's workflows as they are. One pull
request against `main`. What is looked at:

- the first run ends well, its step that posts is left out, and the
  pull request has no comment when it ends;
- the second run ends well and the pull request then has one comment,
  whose first lines are the marker and the note of `action/fork-note.md`
  and whose last line names the default branch's commit and the first
  run's id;
- the receipt between them is, byte for byte, what `telltale receipt`
  built here at that commit makes from the two files of the first run's
  artifact, downloaded;
- a second push: the same comment, by its id, with another body, and
  still one comment;
- the first run is then run again, to see what K4's addendum could not:
  how many artifacts of the name the run then has, and that the pull
  request still has one comment, made from the later attempt's.

**G3.** In a branch of the fork, `.github/workflows/telltale.yml` is
replaced by one of the same name that runs no check: it writes the head
commit into the two files of one case of `cases/k5/` and keeps them as
the artifact. One pull request, and one push for each of the four cases
(`judged`, `nothing-judged`, `one-reason`, `refused`). After each second
run the comment is asked of GitHub as the HTML GitHub itself makes of
it, and `github.py`, kept here, reads that:

- none of the made-up values, by their labels and their text, is
  outside a `code` element;
- no link, image, mention or reference to an issue is in it that the
  tool's own text does not make, and no heading or cell of a table that
  is not the tool's;
- pull request 1 of this repository, which the files name as `#1`, has
  no new mention of this pull request in its timeline.

For `refused`, which `telltale receipt` refuses, the second run fails
and the comment stays as the push before left it.

One thing is changed in the files for these runs: where they hold
`@someone`, the workflow writes the owner's own handle. Were a mention
to get through, it must not reach an account that is not the owner's.
The same reader is run on the files so changed on this machine first.

A second pull request, from a branch whose workflow writes another
commit into the files: no comment at all, and the second run fails.

**G4.** What is kept of these runs is scanned as before: no path of this
machine, no address, no name of a person.

**If G3 fails** as "What decides" says, the second workflow is turned
off at once with `gh workflow disable`, before anything else.

The pull requests are closed afterwards and not merged.
