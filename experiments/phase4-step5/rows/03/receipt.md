# Receipt for `c757e0b3b`, against `03360ef74`

**No test noticed 6 of the 27 small changes listed, on 6 of the 66 changed lines counted in Swift source files:**

- `Sources/OpenAI/Private/Networking/HTTPLineDecoder.swift:16` `pending.removeAll(keepingCapacity: true)`
  - `true` to `false`: no test fails; with nothing changed, code on this line ran
- `Sources/OpenAI/Private/Networking/HTTPLineDecoder.swift:27` `defer { pending.removeAll(keepingCapacity: true) }`
  - `true` to `false`: no test fails; with nothing changed, code on this line ran
- `Sources/OpenAI/Private/Networking/HTTPLineDecoder.swift:32` `private var previousWasCR = false`
  - `false` to `true`: no test fails; with nothing changed, code on this line ran
- `Sources/OpenAI/Private/Networking/HTTPLineDecoder.swift:48` `try Task.checkCancellation()`
  - `try Task.checkCancellation()` to `removed line`: no test fails; with nothing changed, code on this line ran
- `Sources/OpenAI/Private/Networking/HTTPLineDecoder.swift:53` `try Task.checkCancellation()`
  - `try Task.checkCancellation()` to `removed line`: no test fails; with nothing changed, code on this line ran
- `Sources/OpenAI/Private/Networking/HTTPLineDecoder.swift:54` `if let tail = decoder.finish() { continuation.yield(tail) }`
  - `continuation.yield(tail)` to `removed line`: no test enters the block this is in

A change no test noticed is not proof of a missing test. Some changes cannot alter what the code does. 2 of the 27 are not determinable.

No test arguments were given.

## Without the change

**Not shown this way.** Without the change the tests do not build, so none of them can say anything:

- `Tests/OpenAITests/HTTPLineDecoderTests.swift:52: cannot find 'HTTPLineStream' in scope`

Files of the change undone for this: 2 of 3. The other is a test, and was kept. Lines only removed and files that are not Swift are not judged here,
and not counted below.

## With a small change on each changed line

66 changed lines are in Swift files of library, executable and macro targets: 13 of 66 are blank or start with `//`; 35 of 66 are other lines with no
small change listed, which says nothing about their tests; 18 of 66 have small changes listed, 27 in all. Not counted: 83 lines in test files.

| Of those 18 of 66 lines | Lines |
|---|---|
| a test caught every change listed for the line | 10 of 18 |
| no test noticed some change on the line | 6 of 18 |
| neither, and some change is not determinable | 2 of 18 |

| Of the changes listed, 27 in all | Changes |
|---|---|
| a test caught it | 19 of 27 |
| no test noticed it | 6 of 27 |
| not determinable | 2 of 27 |

**Not determinable on 2 of 18 lines, each change for one reason:** `its test run was stopped at the time limit of 20 s`

- `Sources/OpenAI/Private/Networking/HTTPLineDecoder.swift:55` `continuation.finish()`
  - `continuation.finish()` to `removed line`
- `Sources/OpenAI/Private/Networking/HTTPLineDecoder.swift:57` `continuation.finish(throwing: error)`
  - `continuation.finish(throwing: error)` to `removed line`
