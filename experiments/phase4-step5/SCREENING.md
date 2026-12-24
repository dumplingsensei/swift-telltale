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
