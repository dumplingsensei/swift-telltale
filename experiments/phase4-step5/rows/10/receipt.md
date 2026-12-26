# Receipt for `7ba732d34`, against `2bcee2953`

**No test noticed 21 of the 71 small changes listed, on 9 of the 87 changed lines counted in Swift source files:**

- `Sources/XCSiftCore/LineParser.swift:101` `line.utf8.count > maximumLineBytes ? line : TextLines.withoutEscapeSequences(line)`
  - `>` to `>=`: no test fails; with nothing changed, code on this line ran
- `Sources/XCSiftCore/TextLines.swift:30` `while index < input.count {`
  - `<` to `!=`: no test fails; with nothing changed, code on this line ran
- `Sources/XCSiftCore/TextLines.swift:44` `guard index < input.count else { return index }`
  - `<` to `!=`: no test fails; with nothing changed, code on this line ran
  - `index` to `0`: not determinable: `its test run was stopped at the time limit of 85 s`
- `Sources/XCSiftCore/TextLines.swift:50` `while index < input.count, (0x20 ... 0x3F).contains(input[index]) { index += 1 }`
  - `<` to `<=`: no test fails; with nothing changed, code on this line ran
  - `<` to `!=`: no test fails; with nothing changed, code on this line ran
- `Sources/XCSiftCore/TextLines.swift:51` `if index < input.count, (0x40 ... 0x7E).contains(input[index]) { index += 1 }`
  - `<` to `<=`: no test fails; with nothing changed, code on this line ran
  - `<` to `!=`: no test fails; with nothing changed, code on this line ran
- `Sources/XCSiftCore/TextLines.swift:56` `while index < input.count {`
  - `<` to `!=`: no test fails; with nothing changed, code on this line ran
- `Sources/XCSiftCore/TextLines.swift:61` `let terminated = index + 1 < input.count && input[index + 1] == UInt8(ascii: "\\")`
  - `+` to `-`: no test fails; with nothing changed, code on this line ran
  - `<` to `<=`: no test fails; with nothing changed, code on this line ran
  - `<` to `!=`: no test fails; with nothing changed, code on this line ran
  - `index + 1 < input.count` to `false`: no test fails; with nothing changed, code on this line ran
  - `+` to `-`: no test fails; with nothing changed, code on this line ran
  - and 2 more of these 7 on this line, in `receipt.json`
- `Sources/XCSiftCore/TextLines.swift:71` `while index < input.count, (0x20 ... 0x2F).contains(input[index]) { index += 1 }`
  - `<` to `<=`: no test fails; with nothing changed, code on this line ran
  - `<` to `!=`: no test fails; with nothing changed, code on this line ran
  - `index < input.count` to `false`: no test fails; with nothing changed, code on this line ran
  - `+=` to `-=`: no test enters the block this is in
- `Sources/XCSiftCore/TextLines.swift:72` `if index < input.count, (0x30 ... 0x7E).contains(input[index]) { index += 1 }`
  - `<` to `<=`: no test fails; with nothing changed, code on this line ran
  - `<` to `!=`: no test fails; with nothing changed, code on this line ran

A change no test noticed is not proof of a missing test. Some changes cannot alter what the code does. 11 of the 71 are not determinable.

No test arguments were given.

## Without the change

**Not shown this way.** Without the change the tests do not build, so none of them can say anything:

- `Tests/XCSiftCoreTests/EscapeSequenceTests.swift:66: type 'TextLines' has no member 'withoutEscapeSequences'`
- `Tests/XCSiftCoreTests/EscapeSequenceTests.swift:71: type 'TextLines' has no member 'withoutEscapeSequences'`
- `Tests/XCSiftCoreTests/EscapeSequenceTests.swift:74: type 'TextLines' has no member 'withoutEscapeSequences'`

Files of the change undone for this: 5 of 8. Kept: 2 of 8 as tests, and 1 of 8 as no target's: `CLAUDE.md`. A file that is no target's is not undone,
since what it is for is not known. If the code reads it, that part of the change was not tried. Lines only removed and files that are not Swift are
not judged here, and not counted below.

## With a small change on each changed line

87 changed lines are in Swift files of library, executable and macro targets: 26 of 87 are blank or start with `//`; 33 of 87 are other lines with no
small change listed, which says nothing about their tests; 28 of 87 have small changes listed, 71 in all. Not counted: 152 lines in test files.

| Of those 28 of 87 lines | Lines |
|---|---|
| a test caught every change listed for the line | 9 of 28 |
| no test noticed some change on the line | 9 of 28 |
| neither, and some change is not determinable | 10 of 28 |

| Of the changes listed, 71 in all | Changes |
|---|---|
| a test caught it | 39 of 71 |
| no test noticed it | 21 of 71 |
| not determinable | 11 of 71 |

**Not determinable on 10 of 28 lines, each change for one reason:** `its test run was stopped at the time limit of 85 s`

- `Sources/XCSiftCore/TextLines.swift:35` `index += 1`
  - `+=` to `-=`
- `Sources/XCSiftCore/TextLines.swift:46` `index += 1`
  - `+=` to `-=`
- `Sources/XCSiftCore/TextLines.swift:52` `return index`
  - `index` to `0`
- `Sources/XCSiftCore/TextLines.swift:59` `return index + 1`
  - `index + 1` to `0`
- `Sources/XCSiftCore/TextLines.swift:62` `return terminated ? index + 2 : index`
  - `terminated ? index + 2 : index` to `0`
- `Sources/XCSiftCore/TextLines.swift:64` `index += 1`
  - `+=` to `-=`
- `Sources/XCSiftCore/TextLines.swift:67` `return index`
  - `index` to `0`
- `Sources/XCSiftCore/TextLines.swift:73` `return index`
  - `index` to `0`
- `Sources/XCSiftCore/TextLines.swift:76` `return index  // a two-byte sequence`
  - `index` to `0`
- `Sources/XCSiftCore/TextLines.swift:78` ``return start + 1  // a lone `ESC`: the byte after it stays``
  - `start + 1` to `0`
