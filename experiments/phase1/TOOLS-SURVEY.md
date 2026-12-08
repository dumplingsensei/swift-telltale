# Desk survey: existing Swift mutation tools

Read on 2026-12-08 from source and docs. **Nothing was built or run.** Each
claim is marked *source* (read in the code), *docs* (read in the project's own
documentation) or *inferred*. Five claims were checked a second time against
the source and are marked *checked*.

Commits read:

| Repository | Commit | Date |
|---|---|---|
| muter-mutation-testing/muter | `4b81d78a` | 2026-12-01 |
| Joseph-Cursio/SwiftMutator | `29ed9407` | 2026-12-01 |
| ericodx/swift-mutation-testing | `603509a9` (v1.7.1) | 2026-11-06 |
| jwp23/swift-mutation-testing | `2b1ab482` | 2026-09-19 |
| joeoct-oss/Understudy | `3a004f3f` | 2026-12-07 |

Two corrections to `PLAN.md`'s list:

- `jwp23/swift-mutation-testing` is a fork of `ericodx/swift-mutation-testing`
  (*checked*), 129 commits ahead and 867 behind. Both are covered because they
  differ on the points that matter.
- Understudy is a test-doubles library, not a mutation tool (*checked*). Its
  PR #114 changes `scripts/mutate.py`, a script that mutation-tests the
  library's own sources in CI.

## Why the mechanism matters

`REPORT.md` in this folder shows that an incremental SwiftPM build after a
source edit can leave the tests behaving as if the old body of an
`@_alwaysEmitIntoClient` or `@_transparent` function were still in place. A
tool is exposed to that in one of two ways:

- **Rebuild per mutant.** Each mutant is an edit followed by a build. If the
  build is incremental, the tool is exposed.
- **Runtime switch.** Every mutant is compiled once into an instrumented copy,
  and an environment variable or file chooses one at run time. There is no
  rebuild per mutant, so no staleness, provided the one build is fresh. But
  the inserted switch sits inside the mutated body, and inside an
  `@inlinable`, `@_alwaysEmitIntoClient` or `@_transparent` body Swift only
  allows references to `public` or `@usableFromInline` declarations. A switch
  declared any other way does not compile there.

## Comparison

| Tool | How mutants are built | Exposed to stale inlined bodies | Scopes to changed lines | Plain SwiftPM | Per-mutant structured output | Licence, release |
|---|---|---|---|---|---|---|
| Muter | Runtime switch. One cold build of a copy that leaves out `.build`, then `swift test --skip-build` per mutant | No, but it cannot run: its switch is `fileprivate` and does not compile in an inlinable body, which aborts the whole run | No. Whole files only (`--files-to-mutate`) | Yes, needs `muter.conf.yml` | JSON: file, line, column, operator, outcome. A mutant that does not compile aborts the run | MIT. Release 17, 2026-11-25 |
| SwiftMutator | Runtime switch. One build of a copy that **includes** `.build`, then `swift test --skip-build` or the test bundles directly | Probably not. The switch compiles in inlinable bodies. The copied `.build` makes the one build incremental, which a hand-written switch survived (see below); untested with the tool | Yes: `run --since <ref> --changed-lines` | Yes, config optional | `results.jsonl`: path, line, column, operator, outcome (`failed`, `runtimeError`, `passed`, `timeout`, `buildError`), `activated` | MIT. No release; pin a commit |
| swift-mutation-testing, upstream | Runtime switch for mutants inside function bodies. Incremental rebuild per mutant for the rest (default arguments, stored-property initialisers, globals) | Partly. The switch compiles, but several incremental paths remain, and sandboxes are reused between runs | No | Yes, macOS 15+ | Stryker-style JSON with `Killed`, `Survived`, `CompileError`, `Timeout`, `NoCoverage`, plus `activated` | MIT. v1.7.1, 2026-11-06 |
| swift-mutation-testing, fork | Same hybrid, but the switch is a plain internal global | Yes. Mutants in inlinable bodies fail the shared build and fall back to incremental rebuilds | Yes: `--since`, `--scope-lines` | Yes | Same, without `activated` | MIT. No release, dormant since 2026-09 |
| Understudy `scripts/mutate.py` | Rebuild per mutant, in place, incremental | Yes | `--changed-since <commit>` | No. Hard-coded to its own targets | TSV. A timeout counts as killed | MIT. Internal script |

## Evidence for the key claims

**Muter's switch is `fileprivate`** (*source, checked*).
`Sources/muterCore/Rewriters/MuterRewriter.swift:35` appends
`fileprivate enum __SwiftMutator { static let activeMutant = … }` to every
rewritten file. No file in `Sources/` mentions `inlinable`,
`usableFromInline`, `alwaysEmitIntoClient` or `transparent`. SwiftMutator's
docs report the resulting error on Muter's identical enum: `enum
'__SwiftMutator' is fileprivate and cannot be referenced from an '@inlinable'
function` (*docs*). swift-collections has such attributes in 437 source files.

**SwiftMutator's switch is `@usableFromInline`** (*source, checked*).
`Sources/muterCore/Rewriters/MuterRewriter.swift:59` emits
`@usableFromInline internal enum …` with `@usableFromInline nonisolated static
let` members, and the comment at line 27 gives the reason in the same words as
above. Its tests compile and run mutated `@inlinable`,
`@_alwaysEmitIntoClient` and `@_transparent` functions and a public default
argument (*source*). The active mutant is named in a file, not an environment
variable, because SwiftPM keys its manifest cache on the environment (*source*).

**SwiftMutator copies the build folder** (*source, checked*).
`Sources/muterCore/MutationSteps/CopyProjectToTempDirectory.swift` copies the
whole project directory and then removes only the Clang module caches; its
comment says this "keeps the rest of the build directory warm". Nothing in the
sources touches files or forces a recompile (*source*). So when the project
already has a `.build`, the instrumented build is an incremental build on top
of it. Whether that goes stale was not tested with SwiftMutator itself.
`REPORT.md`, experiment 2, tested a nearby situation with a hand-written
switch, and it came out right. That test rebuilt in place, where SwiftMutator
builds a copy at a new path, and why it came out right was not established.
A fresh CI checkout has no `.build` and is not exposed either way.

**SwiftMutator has an activation marker** (*source, docs*). Each switch
records that its code ran. A mutant whose switch never ran is reported with
`activated: false`, so a stale test module would show up as "not covered"
rather than as a false survivor. Its `outcome` field still says `passed`.

**Upstream swift-mutation-testing** (*docs*) documents its incremental paths
itself: schema batches "rewrite their files in the same sandbox, so their
builds are incremental"; a fallback builds one file's schema at a time
incrementally; mutants outside function bodies get an incremental rebuild
each; and sandboxes under `$TMPDIR` are reused between runs unless
`--no-warm-sandbox` is given. `REPORT.md`, experiment 2, shows with a
hand-written switch what a reused instrumented build can do: after the switch
was renumbered and rebuilt on top, the test module still answered to the old
number. It runs three operators by default and seven with
`--operator-tier experimental`.

## Operators

- Muter: relational, conditional boundary, logical connector, ternary swap,
  boolean literal, range operator, arithmetic, remove side effects.
- SwiftMutator: those without the range operator, plus negate conditional,
  replace boolean value, replace return value, replace nil-coalescing. Eleven,
  all on by default.
- swift-mutation-testing: arithmetic, boolean literal, logical, negate
  conditional, relational, remove side effects, ternary swap.

## Test selection

- Muter and SwiftMutator run every test for every mutant. Coverage data is
  used only to drop mutants in uncovered regions.
- Upstream swift-mutation-testing records, in its baseline run, which tests
  reached each function body, and runs only those per mutant.

## Not determined

- Whether the inferred stale cases happen in practice. That needs a build.
- Whether the coverage step in Muter and SwiftMutator counts an inlinable body
  that runs from the test module's copy. If it does not, those mutants are
  dropped as uncovered without being tested.
- Time for about 30 mutants, for every tool.
- Whether a package's traits can be passed through to both the coverage build
  and the mutant runs.

## Reading

Of the four tools surveyed (five codebases, counting the fork), SwiftMutator
is the one worth a hands-on trial. It has a switch that compiles in inlinable
bodies, changed-line scoping, per-mutant output that
keeps build errors, timeouts and not-covered apart, and an MIT licence. It has
no release, so a trial pins a commit.

The trial has to establish what reading could not:

1. Plant a mutant that a test is known to catch in an `@_alwaysEmitIntoClient`
   body. Run once with a built `.build` in the project and once without.
   Compare with a clean build.
2. Check whether the coverage step drops that mutant. Compare with
   `--skip-coverage`.
3. Time about 30 mutants on a real PR with `--since --changed-lines`.
4. Check that traits reach every build and test invocation.
5. Check what is reported when the shared build fails.

A wrapper has to keep two things visible that the tool itself plays down. A
mutant whose switch never ran has `outcome: passed` and `activated: false`;
it must not be counted as survived. And mutants dropped by the coverage step
before any run must still be listed. Whether either may be called "not
reached by any test" or only "not determinable" is rule 2 in `PLAN.md`; for
the coverage step it is "not determinable" until the second open point above
is settled.
