# Receipt for `0d766697b`, against `c4375d694`

**No test noticed 6 of the 6 small changes listed, on 4 of the 12 changed lines counted in Swift source files:**

- `Sources/Lib/Lib.swift:14`, lines 13 to 14: `log.note(`
  - `log.note( "héllo", times: 2)` to `removed line`: no test fails; with nothing changed, code on this line ran
- `Sources/Lib/Lib.swift:22`, lines 20 to 22: `log.each(3) {`
  - `log.each(3) { log.note("one", times: 1) }` to `removed line`: no test fails; with nothing changed, code on this line ran
- `Sources/Lib/Lib.swift:24` `log.note("two", times: 1)`
  - `log.note("two", times: 1)` to `removed line`: no test fails; with nothing changed, code on this line ran
- `Sources/Lib/Lib.swift:25` `log.note("three", times: 1) } }`
  - `log.note("three", times: 1)` to `removed line`: no test fails; with nothing changed, code on this line ran
- `Sources/Lib/Lib.swift:25`, lines 23 to 25: `log.each(3) {`
  - `log.each(3) { log.note("two", times: 1) log.note("three", t…` to `removed line`: no test fails; with nothing changed, code on this line ran
- `Sources/Lib/Lib.swift:25`, lines 19 to 25: `log.each(2) {`
  - `// Twice. log.each(2) { log.each(3) { log.note("one", times…` to `removed line`: no test fails; with nothing changed, code on this line ran

A change no test noticed is not proof of a missing test. Some changes cannot alter what the code does.

No test arguments were given.

## Without the change

Not run. Lines only removed and files that are not Swift are not judged here, and not counted below.

## With a small change on each changed line

12 changed lines are in Swift files of library, executable and macro targets: 2 of 12 are blank or start with `//`; 6 of 12 are other lines with no
small change listed, which says nothing about their tests; 4 of 12 have small changes listed, 6 in all. Not counted: 7 lines in test files.

| Of those 4 of 12 lines | Lines |
|---|---|
| a test caught every change listed for the line | 0 of 4 |
| no test noticed some change on the line | 4 of 4 |
| neither, and some change is not determinable | 0 of 4 |

| Of the changes listed, 6 in all | Changes |
|---|---|
| a test caught it | 0 of 6 |
| no test noticed it | 6 of 6 |
| not determinable | 0 of 6 |
