# Receipt for `d6bd1b7f9`, against `b584f0739`

No test arguments were given.

## Without the change

**Not shown this way.** Without the change the tests do not build, so none of them can say anything:

- `Tests/TelltaleCoreTests/TimesTests.swift:10: cannot find type 'FailBeforeTimes' in scope`

Files of the change undone for this: 3 of 51. Kept: 1 of them as tests or manifests, and 47 as no target's: `.github/workflows/pull-request.yml`
`.github/workflows/telltale.yml` and 45 more of these 47. A file that is no target's is not undone, since what it is for is not known. If the code
reads it, that part of the change was not tried.

## With a small change on each changed line

**Nothing was judged.** `the tool's baseline failed (baselineTestFailed) with no compiler error in the copy; see the tool's`
`baseline log in the work folder`

367 lines were added or changed in source files:

- 107 of 367 are blank or a comment;
- for 180 of 367 no small change was listed, which says nothing about their tests;
- for 80 of 367 small changes were listed, 163 in all, to see whether a test fails.

None of them gave an answer: 163 of 163 changes are not determinable, on 80 of 80 lines.

**Not determinable on 80 of 80 lines, each change for the reason above:**

- `Sources/TelltaleCore/Shell.swift:61` `let watch = clock.map { $0.timesBuild(executable, arguments) } == true`
  - `clock.map { $0.timesBuild(executable, arguments) } == true` to `true`
  - `true` to `false`
  - `clock.map { $0.timesBuild(executable, arguments) } == true` to `false`
- `Sources/TelltaleCore/Shell.swift:62` `? LineWatch(files: [output] + (errors.map { [$0] } ?? []), test: CommandClock.saysBuildCo…`
  - `errors.map { [$0] } ?? []` to `[]`
  - `…} == true ? LineWatch(files: [output] + (errors.map { [$0]…` to `…} == true ? nil :  LineWatch(files: [output] + (errors.map…`
- `Sources/TelltaleCore/Shell.swift:98` `watch?.start()`
  - `watch?.start()` to `removed line`
- `Sources/TelltaleCore/Shell.swift:109` `_ = watch?.finish(ended: .now)`
  - `_ = watch?.finish(ended: .now)` to `removed line`
- `Sources/TelltaleCore/Shell.swift:129` `clock?.ran(executable, arguments, from: begun, to: ended, built: built)`
  - `clock?.ran(executable, arguments, from: begun, to: ended, b…` to `removed line`
- `Sources/TelltaleCore/Shell.swift:146` `private(set) var skipping = false`
  - `false` to `true`
- `Sources/TelltaleCore/Shell.swift:155` `mutating func take(_ bytes: UnsafeBufferPointer<UInt8>, atTheEnd: Bool = false) -> Bool {`
  - `false` to `true`
- `Sources/TelltaleCore/Shell.swift:157` `while from < bytes.count {`
  - `<` to `<=`
  - `<` to `!=`
  - `from < bytes.count` to `false`
- `Sources/TelltaleCore/Shell.swift:160` `let end = from + (UnsafeRawPointer(found) - UnsafeRawPointer(tail.baseAddress!))`
  - `+` to `-`
  - `-` to `+`
- `Sources/TelltaleCore/Shell.swift:162` `defer { from = end + 1 }`
  - `+` to `-`
- `Sources/TelltaleCore/Shell.swift:163` `if skipping {`
  - `skipping` to `!(skipping)`
- `Sources/TelltaleCore/Shell.swift:164` `skipping = false`
  - `false` to `true`
- `Sources/TelltaleCore/Shell.swift:167` `if rest.isEmpty {`
  - `rest.isEmpty` to `!(rest.isEmpty)`
- `Sources/TelltaleCore/Shell.swift:168` `if looksAt(line) { return true }`
  - `looksAt(line)` to `!(looksAt(line))`
  - `true` to `false`
- `Sources/TelltaleCore/Shell.swift:170` `rest.append(contentsOf: line)`
  - `rest.append(contentsOf: line)` to `removed line`
- `Sources/TelltaleCore/Shell.swift:172` `rest.removeAll(keepingCapacity: true)`
  - `true` to `false`
  - `rest.removeAll(keepingCapacity: true)` to `removed line`
- `Sources/TelltaleCore/Shell.swift:173` `if whole.withUnsafeBufferPointer({ looksAt($0) }) { return true }`
  - `whole.withUnsafeBufferPointer({ looksAt($0) })` to `!(whole.withUnsafeBufferPointer({ looksAt($0) }))`
  - `true` to `false`
- `Sources/TelltaleCore/Shell.swift:176` `if !skipping && from < bytes.count {`
  - `!skipping && from < bytes.count` to `!(!skipping && from < bytes.count)`
  - `&&` to `||`
  - `<` to `<=`
  - `<` to `!=`
  - `from < bytes.count` to `false`
- `Sources/TelltaleCore/Shell.swift:177` `if rest.count + (bytes.count - from) > Self.longest {`
  - `+` to `-`
  - `-` to `+`
  - `>` to `>=`
  - `>` to `!=`
  - `rest.count + (bytes.count - from) > Self.longest` to `false`
- `Sources/TelltaleCore/Shell.swift:178` `rest.removeAll()`
  - `rest.removeAll()` to `removed line`
- and 60 more of these 80 lines, in `receipt.json`
