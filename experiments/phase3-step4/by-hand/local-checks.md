# The checks of this step made on this machine

Made on 2026-12-11 with Swift 6.4.2 (swiftlang-6.4.2.1.9). K1 and K2 were
made at commit 067865b. The change after the review touched no Swift
file.

## K1. The unit tests

`swift test -j 4`: 141 tests in 17 suites passed, among them the new
`theSummarySaysWhenNoSourceLineChanged`.

The new test was tried against two changes to `Report.swift`, each undone
after: the sentence cut short after "nothing was built", and the
condition without `baseline == nil`. The test failed for each.

## K2. The executable outside its build folder

`swift build -c release -j 4 --product telltale` took 14 seconds here. The
executable was copied into a folder of its own. It links system libraries
only (`/System/Library/Frameworks/...`, `/usr/lib/...`,
`/usr/lib/swift/...`), and nothing in `Sources/` looks for a file beside
the executable.

Of each of four pairs of step 3's kept outputs, `telltale receipt` made a
receipt with the build in place and one with the copy. `diff -r` found
them the same, all three files of each:

| outputs in `experiments/phase3-step3/outputs/` | receipts |
| --- | --- |
| `text-only` | same |
| `tests-only` | same |
| `source` | same |
| `comment-only` | same |

## K3. The key is of the contents

The commands of the setup's step "Say what telltale is built from" were
run in a fresh clone at each commit below, after the review's change to
the key (it now has every manifest SwiftPM may choose, and
`Package.resolved`). The key's part that comes from the repository:

| commit | part of the key | what the commit is |
| --- | --- | --- |
| 8921872 | `09e9793c1f8e00bd` | step 3's code, first version |
| b30c623 | `09e9793c1f8e00bd` | step 3's runner, a change of no source |
| def1763 | `9a0cdc6e2c8da843` | step 3's code after its review: changes `Sources/` |
| 288c205 | `9a0cdc6e2c8da843` | a record of runs |
| a3b3cf1 | `9a0cdc6e2c8da843` | the merge of step 3 |
| 19650a7 | `9a0cdc6e2c8da843` | a record of runs |
| 73f2b3d | `9a0cdc6e2c8da843` | the report |
| e5d6d4f | `9a0cdc6e2c8da843` | the report after its review |
| e09355f | `9a0cdc6e2c8da843` | the merge of the report, this step's start |

Every commit from step 3's merge to this step's start has one key. The
expectation speaks of "the one before that changes `Sources/`": def1763
is the last commit to change it, and has the same key as those after it,
since they have its sources. The commits before its change, 8921872 and
b30c623, have another key. The code before the review gave the same
grouping, with other values (`8e1cb0770599b0b2` and `04cd6da38c76a312`).

The commits above that are not of the default branch are 8921872,
b30c623, def1763 and 288c205: they are of step 3's branch. Of the
default branch itself, the commit before step 3's merge, its first
parent 7da0dbe (the merge of step 2's report), was added after a review
of this report:

| commit | part of the key | what the commit is |
| --- | --- | --- |
| 7da0dbe | `977cb9f42d032b35` | the default branch before step 3's merge, which changed `Sources/` |

Three commits made on top of e09355f, in the clone only:

| on top of e09355f | part of the key |
| --- | --- |
| a `Package@swift-6.swift` beside `Package.swift` | `cd343766ec12933f`, another |
| a line added to a file in `Tests/` | `9a0cdc6e2c8da843`, the same |
| a line added to `Sources/telltale/main.swift` | `34d5a0ddfcfb5b35`, another |

## The setup's account of what it made

The step "Say what was made" was run with each of the eight answers the
three caches can give. Its two lines, for each:

| toolchain, mutation tool, telltale found | Made in this run | telltale is from |
| --- | --- | --- |
| all three | nothing, the cache had all three | the cache |
| not the toolchain | the Swift toolchain | the cache |
| not the mutation tool | the mutation tool | the cache |
| not telltale | telltale | the commit, built in this run |
| neither of the first two | the Swift toolchain and the mutation tool | the cache |
| neither of the last two | the mutation tool and telltale | the commit, built in this run |
| only the mutation tool | the Swift toolchain and telltale | the commit, built in this run |
| none | the Swift toolchain, the mutation tool and telltale | the commit, built in this run |

With no executable at the path, the step ends with status 1.
