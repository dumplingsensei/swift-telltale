# Phase 3, step 4: telltale kept in the cache

Written on 2026-12-11, before the code. If an expectation below turns out
to be wrong, the report says so. It is not changed here after the fact.

## Why

Every run for a pull request builds telltale from the base branch. In the
one run of step 3 with nothing to check, that took 42 of the job's 79
seconds, where the two checks took 5. The toolchain and the mutation tool
are already kept in the cache (step 2); telltale is the largest cost that
every run still pays.

## What is to be built

**In `action/setup`.** After the mutation tool, telltale is looked for in
the cache and built if it is not there, from the repository the setup is
in: the base branch in a run for a pull request, the default branch in
the run that makes the caches. The executable alone is kept, outside the
build folder, as the mutation tool is. The setup gives its path as an
output, and says when it had to build it, as it does for the other two.

The key is made of what the build reads, and not of the commit: git's
names for the contents of `Package.swift` and of `Sources/`, with the
toolchain's key that the mutation tool's key has. A commit that changes
neither, such as a report, keeps the key. There is no key that matches
by its beginning: a cache of other sources is never taken.

**In `telltale.yml`.** The workflow is the pull request's own, and the
setup is the base branch's. So the step that builds telltale stays, and
runs only when the setup gave no telltale: for this step's own pull
request, whose base has the setup of before, and for any pull request
whose base branch has it. The line that says what the tool was built
from says whether it was built or taken from the cache.

**In `caches.yml`.** It also runs when a push to the default branch
changes `Package.swift` or `Sources/`. A cache made in a run for a pull
request is that pull request's alone, so without this every pull request
would build telltale after each merge that changes it.

**A unit test** for the sentence that `telltale mutants` prints for a
change with no line in a source file, with the sentence written out in
the test, and three cases that must not print it: a change with a run of
the unchanged project, one with a line in a source file, and one that
judged nothing.

## Expectations

Each is pass, fail or unknown. Unknown counts as not passed.

**K1. The unit tests pass**, with the new ones.

**K2. The executable runs outside its build folder.** On this machine, a
release build of telltale copied into a folder of its own makes, of
step 3's kept outputs, a receipt that is byte for byte the one the build
in place makes.

**K3. The key is of the contents.** The command that makes the key,
run on this machine on the commits of the default branch from step 3's
merge to this step's start, gives one key for those that change neither
`Package.swift` nor `Sources/`, and another for the one before that
changes `Sources/`.

**K4. This step's own pull request.** Its run on GitHub, with the setup
of the base branch as it was before this step, builds telltale in the
step that stays for that, ends well, and posts the receipt. The pull
request changes no source file and changes a test file. So this is also
the first run on GitHub of a change to tests only: the part of the check
that changes lines is the sentence, with no table, and the check that
undoes the change is not determinable with nothing to undo.

**K5. The run that makes the caches.** The push of this step's merge to
the default branch starts `caches.yml`. It ends well, says that it made
telltale and that the cache had the other two, and the list of the
repository's caches then has one for telltale of the default branch.

**K6. A pull request with nothing to check, after the merge.** Its run
takes telltale from the cache: the setup says it made nothing, the step
that builds telltale is skipped, and the line about the tool says it was
taken from the cache. The job takes under 55 seconds, where step 3's run
of such a pull request took 79. That is one run against one run.

**K7. Nothing private** in the outputs that are kept.

**K8. The runs on GitHub were few.** Three at most, and three are
planned: K4, K5 and K6.

## What decides

All pass: telltale is built once for each change to it, and a run of a
pull request that has nothing to check takes well under a minute.

K6 fails on the time: say what the time went to, step by step, against
step 3's run.

K5 or K6 shows that the cache was not made or not read: this step's
fault. Find out why before another run.

## Known beforehand, and not covered

- **The new trigger of `caches.yml` is not tried.** This step's merge
  starts it because it changes the setup. A merge that changes
  `Sources/` alone comes with a later step.
- **A pull request opened just after a merge that changes telltale**,
  before `caches.yml` has made its cache, builds telltale itself. The
  setup says so, as it does for the other two.
- **Each merge that changes telltale costs a run of `caches.yml`** on a
  macOS runner: setup from the cache and one build, about a minute and a
  half.
- **A cache made in a pull request's run is kept after that run's own
  tests ran**, as the mutation tool's is. What the pull request's code
  does on the runner can so reach a later run of the same pull request,
  and of no other. That is within what anyone who can push a branch here
  can do already (see the head of `telltale.yml`).
- **The function that runs a whole check still has no unit test**, in
  either check. This step adds the test of one sentence only.

## Added after a review of the code, before any run on GitHub

Nothing above is changed. A review of the code on 2026-12-11 showed
four things the list above does not say.

- **`Package.swift` is not the only manifest SwiftPM may read.** A
  `Package@swift-6.swift` beside it is chosen over it by a toolchain of
  that version, and the code under review left it out of the key and out
  of what starts `caches.yml`. The key is now made of every file at the
  root named `Package.swift`, `Package@swift-<version>.swift` or
  `Package.resolved`, and of `Sources/`, and `caches.yml` starts for a
  push that changes any of those. "`Package.swift`" in K3 and above
  reads as those files. `Tests/` stays out of the key: the executable is
  not built from it, but a change there can make the build fail, and a
  run that takes the executable from the cache does not find that out.
- **K6 is started only once K5's run has ended** and the list of caches
  has telltale's. A pull request opened while K5 still runs builds
  telltale itself, as "Known beforehand" says, and that would say
  nothing of the cache. If it happens anyway, it is not counted as a
  failure of K6, and it is not run again within K8's three.
- **A run started again by hand, of a run from before the merge, builds
  telltale twice over.** It keeps its workflow, which builds telltale,
  and takes the setup of the base branch as it is now, which has taken
  it from the cache. It still gives the right receipt.
- **K4 needs a head commit without the mark that starts no run.** The
  commits of the code have it. The commit pushed last does not.
