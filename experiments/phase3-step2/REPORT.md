# Phase 3, step 2: caches that every pull request reads

Run on 2026-12-10, on GitHub: `macos-15` runners, arm64, with Xcode 26.3
for its SDK and the toolchain of Swift 6.4.2. What this step had to show
was fixed in `ACCEPTANCE.md` before the code was written.

## Result

**C1, C2, C4, C5 and C6 pass. C3 failed as written, and passes for a
second run of the same kind, after a change.**

- **C3 failed first.** The run that was to make the caches started by
  itself, as expected. It did not end well and kept no cache: a download
  took twenty minutes in it, and the run was then cancelled from outside
  as one that hung, which it was not. See "The run that kept nothing".
- **The rule for a failed C3 did not fit.** It was written for GitHub
  doing something else than expected with caches. GitHub did what was
  expected. What failed was a download with no limit and a wrong reading
  of a run in progress. The download was given limits and the run made
  again, within C6.
- **C6 is met with nothing to spare**: four runs, the most it allows. Of
  the 47 minutes of a macOS runner they are paid for, 27 are the run that
  kept nothing.

| Expectation | Result | Evidence |
|---|---|---|
| C1. One place | pass | The two workflow files name no pin, no key of a cache and no path of one. Both use `./base/action/setup`, of the checkout of the pull request's base and of the branch the run is on |
| C2. A pull request's run with the setup from its base, before any cache of the default branch | pass | Run 1, on pull request 18: it ended well and left one comment. The toolchain was installed and the mutation tool built, and a notice says so. The log names the signer: `Developer ID Installer: Swift Open Source (V9AUD2URP3)` |
| C3. The default branch makes the caches | fail as written, then pass | Run 2 started for the push of pull request 17's merge with no one starting it, was cancelled in its twenty-seventh minute, and kept nothing. Run 3 started the same way for pull request 19's merge and ended well. After it the repository has two caches of `refs/heads/main`: the toolchain's, 1.39 GB, and the mutation tool's, 7.9 MB (`runs/caches-after-run3.json`) |
| C4. A pull request opened after that reads them | pass | Run 4, on pull request 20: both caches were found, nothing was installed or built, there is no notice of something built, and the job took 2 minutes 15 seconds. No cache of `refs/pull/20/merge` is in the list after it (`runs/caches-after-run4.json`) |
| C5. Nothing else of a run changed | pass | Runs 1 and 4 each posted the receipt as one comment and kept the artifact. Neither pull request changes a source line, so there was no annotation to print |
| C6. The runs were few | pass | Four runs. See the table |

`runs/` holds the record of the four runs, the lines of their logs the
expectations are judged by, the comments, the annotations and the list of
caches after runs 3 and 4.

## What was built

- **`action/setup/action.yml`**, a composite action. It chooses the
  runner's newest Xcode, installs the pinned Swift release if the cache
  does not have it, and builds the mutation tool at its pinned commit if
  the cache does not have that. The two pins, the keys of the two caches
  and their paths are in this file and nowhere else. It holds the run to
  the pinned toolchain: if `swift --version` does not name the release, or
  the toolchain's name cannot be read, it stops. It prints the line of
  the package's signature that names the signer, and stops without it.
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

| Run | Workflow, and what started it | Job | Paid for | What it showed |
|---|---|---|---|---|
| 1 | for pull requests, pull request 18 opened | 8 min 51 s | 9 min | C2 and C5. The setup took 408 seconds, nearly all of it the mutation tool's build |
| 2 | caches, the push of pull request 17's merge | 26 min 10 s, cancelled | 27 min | That the push starts it. Nothing else: no cache was kept |
| 3 | caches, the push of pull request 19's merge | 7 min 16 s | 8 min | C3. The download took twenty seconds. Keeping the two caches took 23 seconds |
| 4 | for pull requests, pull request 20 opened | 2 min 15 s | 3 min | C4. The setup took 20 seconds |

47 minutes of a macOS runner, which this private repository pays for ten
times over.

**What a pull request's first run costs now.** Runs 1 and 4 are of the
same kind of change, to no source file, and differ in the caches: 8
minutes 51 seconds without them and 2 minutes 15 seconds with. The
difference is the setup, 408 seconds against 20. The rest is the same in
both: about half a minute to build telltale and 67 seconds for the two
checks.

A pull request's run no longer keeps a copy of the toolchain for itself
either. Three earlier pull requests each kept one of 1.39 GB; the list
after run 4 holds 5.6 GB of the 10 GB a repository has, 4.2 GB of it
caches of pull requests that are merged or closed. GitHub removes a cache
that was not read for seven days.

## The run that kept nothing

Run 2 was the first of `caches.yml`. In it the download of the toolchain,
1.6 GB, took twenty minutes and thirty seconds. Runs 1 and 3, within the
hour around it, had the same file in about twenty seconds. `curl` had no limit
of speed or of time, and waited.

What could be seen of the run from outside was the state of its steps:
the setup "in progress", from the first second on. The log of a run can
only be read once the run has ended. The setup was expected to take seven
minutes and the job's limit was thirty. In the twenty-seventh minute the
run was cancelled as one that hung, to stop paying for it.

That was wrong. The log, read afterwards, shows the download done at
minute twenty-one and the mutation tool's build at 518 of 530 when the
run was cancelled (`runs/run2-log-lines.txt`). It would likely have ended
within the limit. A cancelled run keeps no cache: the step that keeps one
runs only for a job that ended well.

Two things follow, and the first is in the code.

- **A step that can wait has limits of its own.** The download has them
  now. On GitHub they have not been met: run 3's download was fast. They
  were tried by hand with the runner's version of `curl`: with a floor no
  connection meets, two tries and a failure in eleven seconds; with the
  time for a second try gone by, one try.
- **A run is left to its limits.** How long a step has been "in progress"
  does not say whether it hangs. With limits in the steps and on the job,
  a run ends by itself, and its log says why.

## What the reviews found

Two reviews, both of the code before it was pushed. The reviewer could
not run a workflow.

**Of the setup and the two workflows**, six findings.

1. **The plan for trying it could miss both runs it needed.** Every
   commit had the mark that starts no run, so the second pull request
   needed a last commit without it, and the first pull request a merge
   commit. Whether GitHub looks at the commits inside a merge was not
   known. It does not: runs 2 and 3 each started for a merge commit with a
   plain message and marked commits inside it.
2. **The signer's line was not printed**, though C2 asks for it in the
   log: the check was silent, and the four lines that were shown end
   before it. It is printed now.
3. **A pull request whose base branch has no setup would fail with
   nothing said.** It fails with an error that says why.
4. **A run of `caches.yml` can end well and have kept no cache**: a cache
   is kept after the last step, and one that could not be kept is a
   warning. Not changed. C3 is judged by the list of caches.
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
   floor of 5 MB a second**, which takes five minutes and six seconds for
   this file. The limit is six minutes now.
3. **`--retry-all-errors` also tries again what another try cannot
   help**, such as a package that is not there. Not changed: that costs
   seconds, and without the option a connection that breaks in the middle
   is not tried again.

## Limits

- **A cache not read for seven days is removed.** A pull request's run
  that reads one keeps it. After a week with no run, the next one builds
  and says so, until `caches.yml` is started by hand.
- **A new Xcode on the runner changes the key of the mutation tool's
  cache.** `caches.yml` does not start for that. Runs build the tool, and
  say so, until it is started by hand. A run on a schedule would close
  both this and the one above, for the price of a run a week.
- **Starting `caches.yml` by hand was not tried**, nor its warning on
  another branch.
- **The download's limits were not met on GitHub**, as said above.
- **A run of `caches.yml` that ends well is no proof of a cache.** The
  list of caches is.
- **The steps inside the setup are not shown one by one** in a run's list
  of steps, only in its log. What the setup made is in its last line and
  in the notice.
- **A pull request that changes the setup is checked with the setup of
  its base.** Its own first runs on the default branch after it is
  merged. Pull request 19 was that case, and was pushed with the mark
  that starts no run.
- **GitHub warns that the three actions the workflows use,
  `actions/checkout@v4`, `actions/cache@v4` and
  `actions/upload-artifact@v4`, are made for a version of Node.js it no
  longer runs**, and runs them on a newer one. They worked in all four
  runs. Not changed in this step.
- **telltale itself is built in every run**, half a minute.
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

To make the caches again, on the default branch:

```sh
gh workflow run caches.yml --ref main
```
