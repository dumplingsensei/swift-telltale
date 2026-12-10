# Phase 3, step 2: caches that every pull request can read

Written on 2026-12-10, before the code. If an expectation below turns out
to be wrong, the report says so. It is not changed here after the fact.

## Why

Step 1 left this open. A run for a pull request keeps its caches for that
pull request, and reads those of its base branch and of the default
branch. No run on the default branch makes any. So the first run of every
pull request installs the Swift toolchain and builds the mutation tool,
which took 50 seconds and 351 seconds in the fifth run of step 1, of a run
of ten and a half minutes. With both in the cache a run took about three
and a half minutes. On this repository a minute of a macOS runner is paid
for ten times over.

Each such run also keeps a copy of the toolchain, 1.4 GB, for its pull
request alone. A repository has 10 GB of caches.

And the workflow as step 1 left it has not been run: a review changed the
order of its two checkouts, the check of the toolchain's signature and the
key of one cache after its last run.

## What is to be built

- **One place for the setup.** `action/setup/action.yml`, a composite
  action: it chooses the runner's Xcode, installs the Swift release and
  builds the mutation tool, and keeps the last two in the cache. The two
  pins, the keys of the caches and their paths are in that file and
  nowhere else. A cache is found by its key and by the path it was kept
  with, so two workflows that each spelled them out would sooner or later
  spell them differently, and the one would make caches the other does not
  find, with no error.
- **A workflow that makes the caches**, `.github/workflows/caches.yml`. It
  runs the setup on the default branch: when a push there changes the
  setup or that workflow, and when it is started by hand. Where both
  caches are there it makes nothing.
- **The workflow for pull requests uses the same setup**, from the base
  branch like the tool and the scripts. When it had to make what no cache
  had, it says so in a notice that names the other workflow.

## Expectations

Each is pass, fail or unknown. Unknown counts as not passed.

**C1. One place.** The two workflow files name no pin, no key of a cache
and no path of one. Both use `action/setup` of a checkout of a branch
named by them: the pull request's base, and the default branch.

**C2. A pull request's run with the setup from its base, before any cache
of the default branch.** It ends well. The pull request has one comment
of the workflow. The run installed the toolchain and built the mutation
tool, and has a notice that says so. Its log has the line that names the
signer of the toolchain. This is also the first run of what the review of
step 1 changed.

**C3. The default branch makes the caches.** After the setup and the
workflow are merged, a run of `caches.yml` starts for that push without
anyone starting it, and ends well. The repository then has two caches
whose branch is the default branch: the toolchain's and the mutation
tool's.

**C4. A pull request opened after that reads them.** Its run finds both
caches, does not run the step that installs the toolchain or the step
that builds the mutation tool, has no notice of something built, and
takes under five minutes from start to end. It keeps no cache of its own.

**C5. Nothing else of a run changed.** The run of C2 posts the receipt,
prints the annotations if there are lines no test noticed, and keeps the
artifact, as in step 1.

**C6. The runs were few.** Four runs at most for this step, of both
workflows together, and the report says how many and how long each took.
Three are planned: C2, C3 and C4.

## What decides

All pass: the setup has one place, and a pull request's first run costs
what a later one does.

C2 fails: fix, and run again within C6. The setup is not merged before a
run with it ended well.

C3 or C4 fails: the caches are not what the default branch makes for
everyone. Say what GitHub does in place of what was expected, and whether
anything of this step is worth keeping.

## Known beforehand, and not covered

- **A cache not read for seven days is removed.** A pull request's run
  that reads one keeps it. After a week with no run, the next one builds,
  and says so.
- **A new Xcode on the runner changes the key of the mutation tool's
  cache**, which has the toolchain in it by the review of step 1. The
  workflow that makes the caches does not run for that: nothing in the
  repository changed. Runs build the tool, and say so, until that workflow
  is started by hand. A run on a schedule would close this, at the price
  of a run a week. That is the owner's to decide and is not built here.
- **Starting the workflow by hand is not tried.** It would be a fifth run.
- **telltale itself is built in every run**, 40 seconds. Keeping it would
  take a run on the default branch for every push there, which costs more
  than it saves.
- **A pull request that changes the setup is checked with the setup of
  its base.** Its own first runs on the default branch after it is merged.
  This step's own pull request is the case: so it is two, one on the
  other, and the second one's base has the setup.
- **The workflow file is the pull request's own**, as in step 1.

## Added after a review of the code, before any run

The expectations above stand as written. A review of the code, made
before anything was pushed, found these of the plan for trying them:

- **The commits of this step have `[skip ci]` in their messages**, so
  that the first pull request starts no run of the workflow as it is.
  C2 needs the last commit of the second pull request to be without it.
  C3 needs the first pull request to be merged with a merge commit, whose
  own message has no such mark. Whether GitHub then looks at the commits
  inside the merge is not known. If no run starts, C3 fails as written:
  the workflow is then started by hand, which is its other way in, and
  the report says so.
- **A run of the workflow that makes the caches can end well and have
  kept none.** A cache is kept after the last step, and one that could
  not be kept is a warning. C3 is judged by the list of the repository's
  caches, as it says, and not by how the run ended.
- **A pull request whose base branch has no setup cannot be checked.**
  The workflow as it was had the setup in itself. The run fails, with an
  error that says why.
- **Started by hand on another branch, the workflow makes caches of that
  branch**, which only pull requests to it read. The run says so in a
  warning.
