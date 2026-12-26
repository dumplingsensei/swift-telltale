# Receipt for `03360ef74`, against `b61ac3cce`

**No small change was listed on any of the 5 changed lines counted in Swift source files, so nothing is said here of whether a test would notice
one.** Not counted: lines that were only removed, files that are not Swift, and 8 changed lines in other Swift files, such as a manifest, a plugin's
file or one of no target.

No test arguments were given.

## Without the change

**No test fails without the change.** With the change, 94 of 94 tests pass. Without it, every one of them is reported again and none failed.

Files of the change undone for this: 2 of 5. Kept: 1 of 5 as manifests (`Package.swift`), and 2 of 5 as no target's: `.github/workflows/ci.yml`
`Examples/SwiftOpenAIExample/SwiftOpenAIExample/SharedUI/Cha…`. A file that is no target's is not undone, since what it is for is not known. If the
code reads it, that part of the change was not tried.

## With a small change on each changed line

5 changed lines are in Swift files of library, executable and macro targets: 0 of 5 are blank or start with `//`; 5 of 5 are other lines with no small
change listed, which says nothing about their tests; 0 of 5 have a small change listed. Nothing was built for this check and no test was run.
