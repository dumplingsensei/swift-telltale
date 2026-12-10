# Phase 3, step 2: caches that every pull request reads

Run on 2026-12-10, on GitHub: `macos-15` runners, arm64, with Xcode 26.3
for its SDK and the toolchain of Swift 6.4.2. What this step had to show
was fixed in `ACCEPTANCE.md` before the code was written.

## Result

**Five of the six expectations pass. C3 fails.**

- **C3 fails as written.** The run that was to make the caches started
  by itself, as expected. It did not end well and kept neither of the two
  caches: a download took twenty minutes in it, and the run was then
  cancelled from outside. See "The run that kept nothing".
- **What was done in its place.** The download was given limits, which
  was a change to the setup, and the push of that change started a
  second run of the same workflow. That one ended well and kept both
  caches. It is not the run C3 names, and does not make C3 pass.
- **The rule for a failed C3 did not fit, and was not followed as
  written.** It was written for GitHub doing something else with caches
  than was expected, and asks what GitHub does in its place. GitHub did
  what was expected. What failed was a download with no limit and a run
  cancelled too soon. Its other question is whether anything of the step
  is worth keeping: the setup and the workflow are kept, since the second
  run made the caches and a pull request's run after it read them.
- **C6 is met with nothing to spare**: four runs, the most it allows. Of
  their 44 minutes 32 seconds, 26 minutes 10 seconds are the run that
  kept nothing.

| Expectation | Result | Evidence |
|---|---|---|
| C1. One place | pass | The two workflow files name no pin, no key of a cache and no path of one. Both use `./base/action/setup`: of the checkout of the pull request's base branch, and of the branch the run is on |
| C2. A pull request's run with the setup from its base, before any cache of the default branch | pass | Run 1, on pull request 18, whose base was then the branch with the setup: it ended well and left one comment. The toolchain was installed and the mutation tool built, and a notice says so. The log names the signer: `Developer ID Installer: Swift Open Source (V9AUD2URP3)` |
| C3. The default branch makes the caches | **fail** | Run 2 started for the push of pull request 17's merge with no one starting it, was cancelled, and kept 0 of the 2 caches. In its place: run 3 started the same way for the push of pull request 19's merge and ended well, and the repository then had 2 of 2 caches of `refs/heads/main`: the toolchain's, 1,388,008,355 bytes, and the mutation tool's, 7,869,834 bytes (`runs/caches-after-run3.json`) |
| C4. A pull request opened after that reads them | pass | Run 4, on pull request 20, opened after run 3 had ended: both caches were found, nothing was installed and the mutation tool was not built, there is no notice of something built, and the job took 2 minutes 15 seconds. No cache of `refs/pull/20/merge` is in the list after it (`runs/caches-after-run4.json`) |
| C5. Nothing else of a run changed | pass | Runs 1 and 4 each posted the receipt as one comment and kept the artifact. Neither pull request changes a source line, so the step that prints the annotations had none to print: that a line no test noticed is still marked was not tried in this step |
| C6. The runs were few | pass | 4 of the 4 it allows, each tried once. See the table |

`runs/` holds the record of the four runs, the lines of their logs the
expectations are judged by, the comments, the annotations and the list of
caches after runs 3 and 4. `by-hand/` holds what was tried by hand.

## What was built

- **`action/setup/action.yml`**, a composite action. It chooses the
  newest Xcode the runner has that is no beta, installs the pinned Swift
  release if the cache does not have it, and builds the mutation tool at
  its pinned commit if the cache does not have that. The two pins, the
  keys of the two caches and their paths are in this file and nowhere
  else. It holds the run to the pinned toolchain: if `swift --version`
  does not name the release, or the toolchain's name cannot be read, it
  stops. It prints the line of the package's signature that names the
  signer, and stops without it.
- **`.github/workflows/caches.yml`** runs the setup on the default branch
  when a push there changes the setup or that workflow, and when it is
  started by hand. Where both caches are there it makes nothing. Started
  by hand on another branch, it warns that few runs read what it makes.
- **`.github/workflows/telltale.yml`** uses the setup of the pull
  request's base branch, as it does the tool and the scripts. A run that
  had to make what no cache had says so in a notice that names the other
  workflow. A run whose base branch has no setup fails with an error that
  says why.
- **The download of the toolchain has limits**, since run 2: a try slower
  than 5 MB a second for half a minute is given up, so is one not done in
  six minutes, and it is made once more if no more than six minutes have
  gone by.

## The four runs

| Run | Workflow, and what started it | Job | Rounded up | What it showed |
|---|---|---|---|---|
| 1 | for pull requests, pull request 18 opened | 8 min 51 s | 9 min | C2 and C5. The setup took 408 seconds |
| 2 | caches, the push of pull request 17's merge | 26 min 10 s, cancelled | 27 min | That the push starts it. No cache was kept |
| 3 | caches, the push of pull request 19's merge | 7 min 16 s | 8 min | What was done in place of C3. The setup took 406 seconds, and keeping the two caches 23 |
| 4 | for pull requests, pull request 20 opened | 2 min 15 s | 3 min | C4. The setup took 20 seconds |

44 minutes 32 seconds of a macOS runner, and 47 minutes with each job
rounded up to a whole minute, as GitHub counts them.

**What that costs was not read from the account.** GitHub's price for a
minute of this kind of runner is $0.062, against $0.006 for its smallest
Linux runner, and a private repository's runs are taken from an amount
that comes with the account, $12 a month for a free one. By that price the
47 minutes are $2.91, and run 2's 27 are $1.67 of it. The field of
GitHub's API for what a run is billed is zero for all four, and the
account's own figures could not be read. `ACCEPTANCE.md`, and step 1
before it, say that a minute here "is paid for ten times over": that is
how GitHub counted before, in minutes with a multiplier, and the two
prices still stand about ten to one.

**One pull request's first run with the caches, and one without.** Runs
1 and 4 are of the same kind of change, to no source file, and differ in
whether a cache could be read: 8 minutes 51 seconds and 2 minutes 15
seconds. Most of the difference is the setup, 408 seconds against 20, and
18 seconds for keeping the caches against none. The rest did not differ
by the caches: telltale was built in 27 and in 37 seconds, and the two
checks took 67 seconds in both. This is one run of each kind. A change to
source files makes the checks longer in both, and what a second run of
the same pull request takes was not measured in this step.

A pull request's run that finds both caches keeps none of its own. One
that does not find them still builds, and keeps what it built for that
pull request alone, as run 1 did. Three pull requests have each kept a
toolchain of 1.29 GiB so: the list after run 4 holds 5.20 GiB, 3.90 GiB
of it caches of pull requests that are merged or closed.

## The run that kept nothing

Run 2 was the first of `caches.yml`. In it, twenty minutes and thirty-one
seconds went by between the start of the step that downloads the
toolchain, 1.6 GB, and the line that names its signer. In runs 1 and 3,
within the hour around it, the same took twenty-one and twenty seconds.
`curl` had no limit of speed or of time, and waited.

The run was watched through GitHub's API, which gives the state of a
run's steps: the setup "in progress", from the third second on. The API
and `gh` give a run's log only once the run has ended. GitHub's page for
the job shows the log while it runs, and that page was not looked at. The
setup had taken under seven minutes in run 1, and the job's limit was
thirty. In the twenty-seventh minute the run was cancelled as one that
hung, to stop its minutes.

It did not hang. The log shows the download done by 03:05:58, the
toolchain installed at 03:06:25, and the mutation tool's build at 518 of
530 at 03:11:00. The run was cancelled half a minute after that line,
with just under four minutes of the job's limit left
(`runs/run2-log-lines.txt`). Whether it would have ended within the limit
is not known: the build was near its end by that count, and the two
caches then take about twenty seconds to keep. A cancelled run keeps no
cache.

Two things follow.

- **A step that can wait has limits of its own.** The download has them
  now. On GitHub they have not been met: run 3's download was fast. They
  were tried by hand, with the same version of `curl` the runner's image
  lists: with a floor no connection meets, two tries and a failure in
  eleven seconds; with the time for a second try gone by, one try
  (`by-hand/download-limits.txt`).
- **A run is read before it is cancelled, or left to its limits.** How
  long a step has been "in progress" does not say whether it hangs. The
  log on the job's page does.

## What the reviews found

Two reviews of the code, each before it was pushed, and one of this
report. The reviewer could not run a workflow. The reviews themselves are
not kept in the repository: what is said of them here is its record.

**Of the setup and the two workflows**, six findings.

1. **The plan for trying it could miss both runs it needed.** Every
   commit had the mark that starts no run, so the second pull request
   needed a last commit without it, and the first pull request a merge
   commit. Whether GitHub looks at the commits inside a merge was not
   known. In the two merges of this step it did not: runs 2 and 3 each
   started for a merge commit with a plain message and marked commits
   inside it. That is two pushes, and no rule for every push.
2. **The signer's line was not printed**, though C2 asks for it in the
   log: the check was silent, and the four lines that were shown end
   before it. It is printed now.
3. **A pull request whose base branch has no setup would fail with
   nothing said.** It fails with an error that says why.
4. **A run of `caches.yml` can end well and have kept no cache**: a cache
   is kept after the last step, and one that could not be kept is a
   warning. Not changed. The caches are looked for in the list.
5. **Started by hand on another branch, `caches.yml` makes caches of that
   branch.** It warns now. A comment said a pull request reads no other
   branch's caches, which is too wide: it reads its base branch's.
6. **A toolchain's name that could not be read was written as an empty
   one**, and the runner's own Swift would have been used unseen. The
   read is on a line of its own now and fails the step.

It found C1 to hold as the files stand, and that the two workflows ask
for the caches by the same key and the same path.

**Of the download's limits**, three findings.

1. **The first limits could still wait fifteen minutes and longer**:
   three tries of five minutes each, and a wait the server may ask for
   between them. The whole is bounded now.
2. **The limit of five minutes gave up a steady download just above the
   floor.** The package is 1,591,283,484 bytes: five minutes and eighteen
   seconds at the floor of 5 MB a second. The limit is six minutes now.
3. **`--retry-all-errors` also tries again what another try cannot
   help**, such as a package that is not there. Not changed: that costs
   seconds, and without the option a connection that breaks in the middle
   is not tried again.

**Of this report**, seven findings, all taken. The first three changed
what it says most.

1. **C3 had two results**: "fail as written, then pass". It fails. The
   second run is what was done in its place.
2. **The account of the cancelled run said more than is known.** It said
   that a run's log cannot be read before the run ends, which is so for
   the API and not for GitHub's page of the job; and that the run would
   likely have ended in time, which the last line of a build does not
   show.
3. **It said what the runs were "paid for", ten times over.** That is
   not how GitHub counts now, and what was billed was not read.
4. **The gain was said of every pull request**, from one run with the
   caches and one without, and it was said that a pull request's run no
   longer keeps a toolchain, which holds only for one that finds the
   caches.
5. **Seven days and 10 GB were given as fixed.** They are what a
   repository starts with, and a cache can be removed sooner where the
   store is full. The sizes were in units of a thousand.
6. **The records held the path of Xcode on the runner**, and one line was
   cut short with nothing to mark it. The path is taken out and the line
   is whole.
7. **Smaller things**: that the newest Xcode chosen is the newest that is
   no beta; that the trials by hand were not kept, which they are now;
   that two merges do not make a rule; a download speed and a time that
   did not belong together; which runs used which action; and a sentence
   in `PLAN.md` that still said step 1's rework had not been run.

## Limits

- **A cache not read for seven days is removed**, by the setting a
  repository starts with. A pull request's run that reads one keeps it.
  After a week with no run, the next one builds and says so, until
  `caches.yml` is started by hand.
- **A cache can be removed sooner.** A repository has 10 GB of caches
  unless that is changed, and GitHub makes room by removing caches, the
  ones read longest ago first. The settings of this repository could not
  be read.
- **A new Xcode on the runner changes the key of the mutation tool's
  cache.** `caches.yml` does not start for that. Runs build the tool, and
  say so, until it is started by hand. A run on a schedule would make
  such gaps shorter, for the price of a run a week. It would not close
  them: there is the time until it runs, and it can fail or keep nothing.
- **Starting `caches.yml` by hand was not tried**, nor its warning on
  another branch.
- **The download's limits were not met on GitHub**, as said above.
- **A run of `caches.yml` that ends well is no proof of a cache.** The
  list of caches is.
- **The steps inside the setup are not shown one by one** in the list of
  a run's steps that the API gives, only in its log. What the setup made
  is in its last line and in the notice.
- **A pull request that changes the setup is checked with the setup of
  its base.** Its own first runs on the default branch after it is
  merged. Pull request 19 was that case, and was pushed with the mark
  that starts no run.
- **Pull requests from forks are not run**, as in step 1, so nothing
  here is of them.
- **GitHub warns that the actions the workflows use are made for a
  version of Node.js it no longer runs**, and runs them on a newer one:
  `actions/checkout@v4` and `actions/cache@v4` in all four runs, and
  `actions/upload-artifact@v4` in the two for pull requests. They did
  what was asked of them. Not changed in this step.
- **telltale itself is built in every run for a pull request**, about
  half a minute.
- **The two checks take 67 seconds for a change to no source file**, half
  for each, to say that there is nothing to check.
- **The workflow file is the pull request's own**, as in step 1.

## Reproducing

The record of a run, for its number in `runs/runs.json`:

```sh
gh api repos/<owner>/<repository>/actions/runs/<run>/jobs
gh run view <run> --log
gh api repos/<owner>/<repository>/actions/caches
```

To make the caches again, on the default branch, which was not tried:

```sh
gh workflow run caches.yml --ref main
```
