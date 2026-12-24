# Phase 4, step 5: how the packages of the second sort are screened

Written on 2026-12-25, before any package was looked at and before any
query was made for this step. If a rule below turns out not to work, an
addendum with its date says what was seen and what is changed, and is
committed before the changed rule is applied. The rules themselves are
not edited after the fact.

## Why

Step 5 is a second replay of the tool on merged pull requests, sorted
by the owner. The first (`experiments/phase4-step3/`) used three
packages the tool was built against. This one uses packages the tool
has never been run on. So that no package is chosen for what the tool
might find in it, they are chosen here by rule, from what GitHub says
of each repository and from its files.

No pull request is chosen here. The rule that chooses them is written
in this step's `ACCEPTANCE.md`, after this.

`screen.py` beside this file applies the rules up to the order. Its
`self-test` checks them on made-up data. The hand checks are made by
reading the repository's files.

## What is not looked at

The number of eligible pull requests is one of the rules, so the script
has to ask for them. It asks for the time of the merge, the time of the
last change, the number of files and up to ten paths. It does not ask
for a title, a body, an author or a number. It handles the answer in
memory, and prints and keeps counts for each repository and nothing
else. Nobody looks at a pull request by hand, and no package is chosen
or left out for what its pull requests hold.

## The pool

GitHub's search for repositories: language Swift, public, not archived,
not a fork, 300 stars or more, pushed to on or after 2026-10-01. The
search gives at most 1,000 results for one query, so the query is split
by stars until each part has 1,000 or fewer. The queries, what each
said it had, what was read of it, and the moment asked are kept.

Everything after that is read at the commit the default branch had when
the pool was asked for, but for the pull requests, which are read as
they are when asked.

## The filters

In this order. Each is mechanical, and each count is given with what it
is out of.

- **F1, not on the exclusion list.** Names are compared without regard
  to case, and by the name GitHub gives now, so that a repository that
  has moved is still found.
  - Sampled in Phase 0 and replayed in step 3:
    `apple/swift-argument-parser`, `apple/swift-collections`,
    `swiftlang/swift-markdown`.
  - Named as a candidate in `PLAN.md`: `apple/swift-algorithms`.
  - Named in this repository's files, and upstream of the tool:
    `swiftlang/swift-build`, `swiftlang/swift-package-manager`,
    `swiftlang/swift-testing`, `swiftlang/swift-syntax`,
    `swiftlang/swift-driver`.
  - Every repository of the accounts `dumplingsensei` and
    `Joseph-Cursio`.
  - The mutation tools `muter-mutation-testing/muter`,
    `jwp23/swift-mutation-testing`, `ericodx/swift-mutation-testing`
    and `joeoct-oss/Understudy`, and every other repository that
    `PLAN.md` links to.
  - What the pinned mutation tool depends on or was tried on:
    `swiftlang/swift-format`, `onevcat/Rainbow`, `dduan/Pathos`,
    `johnsundell/plot`, `krzysztofzablocki/Difference`, `jpsim/Yams`,
    `pointfreeco/swift-snapshot-testing`,
    `pointfreeco/swift-custom-dump`,
    `pointfreeco/swift-issue-reporting` (also under its older name,
    `xctest-dynamic-overlay`), `mxcl/Version`, `apple/swift-crypto`,
    `apple/swift-asn1`, `swiftlang/swift-cmark`, `realm/jazzy`,
    `realm/SwiftLint`, `fcanas/FFCParserCombinator`,
    `Rightpoint/BonMot`, `nalexn/ViewInspector`,
    `x-sheep/swift-property-based`, `apple/swift-numerics`,
    `apple/swift-async-algorithms`, `TitouanVanBelle/XCTestHTMLReport`,
    `Carthage/Carthage`, `johnno1962/injectionforxcode`.
- **F2, the licence**, by the SPDX id GitHub gives: MIT, Apache-2.0,
  BSD-2-Clause, BSD-3-Clause, ISC, 0BSD, Zlib or Unlicense. No id, or
  `NOASSERTION`, fails.
- **F3, the manifest.** A `Package.swift` at the root of the default
  branch, with a tools version of 6.4 or lower. No tools version fails.
  If it gives `platforms`, they name macOS. A `platforms` inside a
  `.when(...)` is a condition and not the package's platforms. Only
  `Package.swift` is read here, and not a `Package@swift-6.0.swift`
  beside it; for a finalist that has one, the hand checks read it too.
- **F4, pure Swift.** At least one `.swift` file under `Sources/` and
  one under `Tests/`; no C-family or assembler file (`.c`, `.cc`,
  `.cpp`, `.cxx`, `.m`, `.mm`, `.h`, `.hpp`, `.s`, `.S`) under
  `Sources/`; and no system library, binary, macro or plugin target in
  the manifest. This makes them pure Swift packages, so that no module
  map and no C build is in play. Using another package's plugin is not
  a plugin target.
- **F5, the size.** The `.swift` files under `Sources/` are 60,000 to
  1,000,000 bytes in all, and those under `Tests/` the same, by the
  sizes in the git tree. For scale, at their default branches as cloned
  here: `swift-argument-parser` has 483,547 and 455,690,
  `swift-markdown` 329,992 and 266,183, `swift-collections` 3,073,878
  and 1,484,790. A tree that GitHub cuts short fails here, and is not
  judged by F4.
- **F6, the dependencies.** At most 3 package dependencies in the root
  manifest, `swift-docc-plugin` not counted, and none of them
  `swiftlang/swift-syntax`, whose build alone takes minutes. Every
  `.package(...)` in the manifest counts, one that stands under a
  condition too, and the same package twice counts once.
- **F7, the tests run in its own checks.** A workflow file under
  `.github/workflows/` contains the text `swift test`, or calls
  `swift_package_test.yml` of `swiftlang/github-workflows`.
- **F8, enough pull requests.** 24 or more that are eligible: merged
  into the default branch from 2025-06-08T00:00:00Z on and before
  2026-12-25T00:00:00Z; 1 to 10 changed files as GitHub counts them; at
  least one of them under `Sources/` with a name ending in `.swift`. 24
  is 18, which this step can use of one package, and a margin for those
  whose merge commit turns out not to be the pull request's change,
  which only a clone can tell.

## The order and the finalists

By the number of eligible pull requests, most first, and ties by name
without regard to case. At most one package of one account: the first.
The others of that account stay out, also if the first is dropped by a
hand check. The first six are the finalists.

## The hand checks

Each from the repository's files at the commit above, and each written
down as pass or fail with the file it rests on. A finalist that fails
one is dropped and listed with the reason, and the next in order is
checked, until six have passed or none is left.

- **H1, no Apple UI.** No file in `Sources/` imports UIKit, AppKit,
  Cocoa, SwiftUI, WatchKit or another Apple UI framework but inside
  `#if canImport(...)` or `#if os(...)`.
- **H2, plain `swift test` runs the tests on macOS**, by its workflow
  or its contributing notes. No server, database, network, simulator,
  secret, environment variable that changes the manifest, or Xcode
  project is needed.
- **H3, a library**, or a tool with its logic in a library target under
  `Sources/` that its tests import. Not a sample or a collection of
  exercises.
- **H4, squash or merge commits.** The repository allows one of them,
  as far as GitHub's metadata says. A package that only rebases is
  dropped. Unknown is written as unknown and does not drop it.

The first three finalists that pass are the primary packages, the
fourth is the backup, and the fifth and sixth are listed as screened
only. The owner approves them or does not; nothing is locked by this
file.

## What this cannot show

- No package is built here. Whether it builds with Swift 6.4.2, whether
  its tests pass and how long they take is for the pilot.
- Packages with many small pull requests are favoured, by F8 and by the
  order.
- The 300 stars and the other numbers here are choices. They follow
  from nothing that was measured.
- F3, F4 and F6 read the manifest as text and do not run it. A manifest
  that builds its lists in code can be read wrongly.

## Addendum of 2026-12-25: two readings of the manifest put right

Written after the first run and before the second. The rules stay as
they are. What the script made of them for F3 was wrong in two ways,
which showed when the manifests it had dropped were read again:

- It looked for the tools version only at the very start of the file.
  Four manifests have a comment or an import before that line, and were
  dropped as having no tools version. It now takes the first line that
  gives one, wherever it stands.
- It took `.macOS(...)` for a platform only with a literal version. One
  manifest gives the version by a constant, and was dropped as not
  naming macOS. It now takes any version.

Five repositories are touched. They go through F3 again and through
what follows it; the answers GitHub gave for the others are not asked
for again. In the first run 421 of 826 passed F3, then 174, 78, 59, 39
and 13. The finalists' tools version is now also kept as it is written,
and of a workflow's run only the jobs that have to do with tests. Neither
changes what a filter decides.

## Result

Of 2026-12-25. The pool was asked for at 2026-12-24T17:34:06Z, and the
pull requests were counted between 17:48 and 17:51 that day, about six
hours before the window ends. What was merged in those hours is not
counted. Every value is in `screening.json`.

The search gave 1,251 repositories in two queries, 476 with 300 to 600
stars and 775 with 601 or more, and all 1,251 were read.

| Filter | Left | What dropped the others |
|---|---|---|
| Pool | 1,251 | |
| F1, exclusion list | 1,229 of 1,251 | 22 on the list |
| F2, licence | 826 of 1,229 | 159 GPL-3.0, 118 `NOASSERTION`, 50 AGPL-3.0, 35 none, 41 others |
| F3, manifest | 426 of 826 | 313 no `Package.swift` at the root, 87 platforms without macOS |
| F4, pure Swift | 177 of 426 | 103 C family or assembler, 72 no Swift file in `Sources/`, 38 none in `Tests/`, 36 a kind of target |
| F5, size | 80 of 177 | `Sources/` 38 too large, 30 too small; `Tests/` 5 too large, 23 too small; 1 tree cut short |
| F6, dependencies | 61 of 80 | 19 with more than 3 |
| F7, `swift test` in a workflow | 39 of 61 | 22 without |
| F8, 24 eligible pull requests | 13 of 39 | 26 with fewer |

A repository is counted under the first reason that dropped it. One of
the 13, `rryam/VecturaKit`, is the second of its account and is left
out, so 12 stand in the order. One repository dropped by F7 is kept in
`screening.json` as "name left out": its name is that of a product this
repository does not name.

### The hand checks

Six of the 12 fail H1 and one fails H2, so the whole order was checked,
and five pass. There is no sixth. A package that failed one check was
not checked for the rest.

| In order | Package | Eligible | Outcome |
|---|---|---|---|
| 1 | `openclaw/AXorcist` | 69 | fails H1 |
| 2 | `ldomaradzki/xcsift` | 59 | passes |
| 3 | `crossoverJie/SkillDeck` | 37 | fails H1 |
| 4 | `ntd4996/agentpet` | 37 | fails H1 |
| 5 | `apple/swift-log` | 33 | passes |
| 6 | `steipete/Trimmy` | 29 | fails H1 |
| 7 | `elementary-swift/elementary` | 27 | fails H2 |
| 8 | `nmdias/FeedKit` | 27 | passes |
| 9 | `fuji-mak/Capsomnia` | 26 | fails H1 |
| 10 | `jamesrochabrun/SwiftOpenAI` | 26 | passes |
| 11 | `rryam/MusadoraKit` | 26 | fails H1 |
| 12 | `tuist/XcodeProj` | 24 | passes |

Dropped by H1, each for an import under no condition:

- `openclaw/AXorcist`: AppKit in 17 files, such as
  `Sources/AXorcist/Core/AXApp.swift`.
- `crossoverJie/SkillDeck`: SwiftUI in 30 files and AppKit in 10, such
  as `Sources/SkillDeck/App/SkillDeckApp.swift`.
- `ntd4996/agentpet`: SwiftUI in 33 files and AppKit in 25, such as
  `Sources/App/AgentIcons.swift`.
- `steipete/Trimmy`: SwiftUI and AppKit in 12 files each, such as
  `Sources/Trimmy/AccessibilityPermissionCallout.swift`.
- `fuji-mak/Capsomnia`: AppKit in 16 files, such as
  `Sources/Capsomnia/AppConstants.swift`.
- `rryam/MusadoraKit`: SwiftUI in one file,
  `Sources/MusadoraKit/Extension/Artwork.swift`.

Dropped by H2:

- `elementary-swift/elementary`. H1 passes: the one import of
  Foundation is under `#if os(iOS)`, and there is no UI framework.
  `.github/workflows/ci.yaml` runs plain `swift test`, but on Linux
  alone, and so do all five of its workflows. Neither `README.md` nor
  `AGENTS.md` nor the contributing guide of its account, which
  `AGENTS.md` names, says how the tests are run. The manifest names
  macOS 14. So nothing in its files shows that the tests run on macOS,
  which is what H2 asks for. Nothing shows that they do not, either. If
  the owner reads H2 more widely, it is the third primary package,
  `nmdias/FeedKit` the backup, and the other two are screened only.

The five that pass:

- `ldomaradzki/xcsift`
  - H1 pass: 33 files in `Sources/`, no UI framework.
  - H2 pass: `.github/workflows/ci.yml` runs `swift test` on macOS with
    five toolchains, Swift 6.4 among them. The tests start processes of
    their own, such as the built tool and `/bin/sh`
    (`Tests/xcsiftTests/`), and some are skipped if `jq` is not
    installed (`Tests/xcsiftTests/PluginFilesTests.swift`).
  - H3 pass: a tool with a library target, `XCSiftCore`, which
    `Tests/XCSiftCoreTests` imports. By bytes 221,098 of 421,022 are
    in the library, and the rest in the executable target, which
    `Tests/xcsiftTests` imports.
  - H4 pass: squash, merge and rebase are allowed.
- `apple/swift-log`
  - H1 pass: 12 files, only the platforms' C libraries, each under
    `#if`.
  - H2 pass: `CONTRIBUTING.md` asks for plain `swift test` on one's own
    platform. `.github/workflows/main.yml` calls `package_test.yml` of
    `swiftlang/github-workflows` 0.0.19, whose command for macOS is
    `xcrun swift test`.
  - H3 pass: a library, by `Package.swift`.
  - H4 pass: squash alone is allowed.
- `nmdias/FeedKit`
  - H1 pass: 122 files, Foundation alone.
  - H2 pass: `.github/workflows/ci.yml` runs `swift test` on macOS. The
    tests read files of the package.
    `Tests/FeedKitTests/Tests/PlatformNetworkingTests.swift` names the
    initializers that use the network and does not call them. There is
    a `Package@swift-5.9.swift`, which Swift 6.4 does not take, since
    `Package.swift` has the later tools version, 6.0.
  - H3 pass: two libraries, by `Package.swift`.
  - H4 pass: squash, merge and rebase are allowed.
- `jamesrochabrun/SwiftOpenAI`
  - H1 pass: UIKit and AppKit in 4 files, each under
    `#if canImport(...)`, and WatchKit in one under `#if os(watchOS)`.
  - H2 pass: `.github/workflows/ci.yml` runs `swift test -q` on macOS.
    A search of the tests finds no client that sends a request.
  - H3 pass: a library, by `Package.swift`.
  - H4 pass: squash, merge and rebase are allowed.
- `tuist/XcodeProj`
  - H1 pass: 116 files, no UI framework.
  - H2 pass: `.github/workflows/xcodeproj.yml` runs the task
    `.mise/tasks/test` on macOS, which is `swift test`. Three test
    files run `git` in a temporary folder, and one of them,
    `Tests/XcodeProjTests/Scheme/XCSchemeManagementTests.swift`, makes
    a commit without giving a name for it, so git has to have one.
  - H3 pass: a library, by `Package.swift`.
  - H4 pass: squash, merge and rebase are allowed.

### The packages the rules give

- **Primary:** `ldomaradzki/xcsift`, `apple/swift-log`,
  `nmdias/FeedKit`.
- **Backup:** `jamesrochabrun/SwiftOpenAI`.
- **Screened only:** `tuist/XcodeProj`.

The owner approves them or does not.

| | xcsift | swift-log | FeedKit | SwiftOpenAI | XcodeProj | elementary (dropped) |
|---|---|---|---|---|---|---|
| Stars | 536 | 4,067 | 1,361 | 664 | 2,229 | 518 |
| Licence | MIT | Apache-2.0 | MIT | MIT | MIT | Apache-2.0 |
| Tools version | 6.0 | 6.2.3 | 6.0 | 5.9 | 6.0.0 | 6.2 |
| Platforms given | macOS | none | macOS and 4 more | macOS and 2 more | macOS, iOS | macOS and 3 more |
| Default branch | `master` | `main` | `main` | `main` | `main` | `main` |
| Its commit | `577f1ea` | `acdb8ec` | `165cd41` | `3beeb77` | `87947e7` | `531acc5` |
| Last push | 2026-12-22 | 2026-12-09 | 2026-12-24 | 2026-10-05 | 2026-12-24 | 2026-11-17 |
| `Sources/`, Swift files | 33 | 12 | 122 | 145 | 116 | 45 |
| `Sources/`, bytes | 421,022 | 182,984 | 576,332 | 829,104 | 687,402 | 202,850 |
| `Tests/`, Swift files | 34 | 19 | 53 | 10 | 86 | 16 |
| `Tests/`, bytes | 594,522 | 182,059 | 222,390 | 144,652 | 431,311 | 76,642 |
| Test targets | 2 | 2 | 2 | 1 | 1 | 1 |
| Test files with `XCTestCase` | 32 | 0 | 0 | 10 | 58 | 0 |
| Test files that import Testing | 1 | 18 | 39 | 0 | 12 | 16 |
| Dependencies counted | 3 | 0 | 0 | 2 | 3 | 0 |
| Merged in the window | 81 | 114 | 40 | 37 | 234 | 38 |
| Eligible | 59 | 33 | 27 | 26 | 24 | 27 |
| Eligible, last 6 months | 23 | 15 | 19 | 6 | 13 | 14 |

The one file of xcsift that imports Testing is a sample the manifest
leaves out of its test target.

How long the tests take on GitHub, as a rough sign only: a job on macOS
of a recent successful run on the default branch, and its step that
runs the tests. Such a job may start from a cache, and a check runs the
tests many times.

| Package | Runner's label | Day | Job | Test step |
|---|---|---|---|---|
| xcsift, Swift 6.4 | `xcode-27` | 2026-12-22 | 152 s | 57 s |
| swift-log, "current" | `self-hosted`, `macos` and others | 2026-12-09 | 103 s | not known |
| FeedKit | `macos-26` | 2026-10-29 | 104 s | 45 s, with the build |
| SwiftOpenAI | `macos-latest` | 2026-10-05 | 153 s | 48 s |
| XcodeProj | `macos-latest` | 2026-12-24 | 100 s | 86 s, with the build |
| elementary | `ubuntu-latest`, Linux only | 2026-11-04 | 51 s | 1 s, after the build |

### What the run showed of the rules

- F7 looks for the text `swift test` and for one shared workflow. At
  least five of the 22 it dropped run their checks through another
  shared workflow and never write the text: `apple/swift-certificates`,
  `apple/swift-nio-ssh`, `apple/swift-nio-transport-services`,
  `GraphQLSwift/GraphQL` and `GraphQLSwift/Graphiti`. The rule was not
  changed, since enough packages passed. How many eligible pull
  requests they have was not asked.
- `apple/swift-log` calls a newer shared workflow, `package_test.yml`,
  which F7 does not name. It passed because its command for Windows
  has the text.
- F4 asks for pure Swift of the package itself and says nothing of its
  dependencies. `mattt/swift-toml`, which `xcsift` depends on, has a
  C++ target, and `swift-nio`, which `SwiftOpenAI` depends on for Linux
  alone, brings further packages with it. Neither is of the package's
  own sources, but the first is built with it.

No title, author, number or file name of a pull request was read or
kept. The script asked for the paths, held them in memory to count, and
wrote the counts.

## Addendum of 2026-12-25: the name of the file of rules

The file of rules that this file calls `ACCEPTANCE.md` is `RULES.md`.
Nothing else changes.

## Second addendum of 2026-12-25: after an outside review

No rule, no count and no package changes. A review of this file before
the lock found three things said too broadly or not kept:

- **What F1 compared with** was not kept, so F1 could not be checked
  later against a `PLAN.md` that has changed. `screening.json` now has it
  under `exclusion`, from the answers kept from the run: the 49 names as
  GitHub gave them then, the two accounts, the commit whose `PLAN.md` was
  read, and the 22 repositories of the pool that F1 dropped. One of the
  49 is given as a link of `PLAN.md` and not by name. The part of the
  list on the pinned mutation tool was made by reading its files at the
  pinned commit: its manifest, its resolved packages, its vendored
  projects and its documents. What its history before that commit was
  tried on is not known.
- **"Pure Swift"** under F4 is of a package's own files under `Sources/`
  and the kinds of target in its manifest, and of nothing else. Module
  maps were not looked for, and a dependency can have C or C++ in it, as
  one of `xcsift` does.
- **H2** rests on workflow files and notes. That plain `swift test` runs
  the tests of the commits that are sampled is for the pilot to show.
