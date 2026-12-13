# Receipt for `e446400ae`, against `4661b550c`

No test arguments were given.

## Without the change

**Tests fail without the change.** With the change, 307 of 307 tests pass. Without it, of those 307 by name:

- 2 fail:
  - `-[MarkdownTests.CommonMarkConverterTests testTrulyDeepNestingStackUnwind]`
  - `-[MarkdownTests.RawMarkupTests testTrulyDeepNestingDeallocation]`
- 0 are in no report of the tests, which shows nothing either way

Files of the change undone for this: 2 of 4. The others are tests and manifests, and were kept.

## With a small change on each changed line

252 lines were added or changed in source files:

- 44 of 252 are blank or a comment;
- for 170 of 252 no small change was listed, which says nothing about their tests;
- for 38 of 252 small changes were listed, 52 in all, to see whether a test fails.

| Of those 38 of 252 lines | Lines |
|---|---|
| a test caught every change listed for the line | 20 of 38 |
| no test noticed some change on the line | 17 of 38 |
| neither, and some change is not determinable | 1 of 38 |

| Of the changes listed, 52 in all | Changes |
|---|---|
| a test caught it | 33 of 52 |
| no test noticed it | 17 of 52 |
| not determinable | 2 of 52 |

20 of the 72 changes tried were on lines that did not change, and are not among these 52 of 72.

**No test noticed some change on 17 of 38 lines:**

- `Sources/Markdown/Base/RawMarkup.swift:177` `elements.deinitialize(count: header.childCount)`
  - `elements.deinitialize(count: header.childCount)` to `removed line`: no test fails; with nothing changed, code on this line ran
- `Sources/Markdown/Base/RawMarkup.swift:178` `}`
  - `self.withUnsafeMutablePointerToElements { elements in // Re…` to `removed line`: no test fails; with nothing changed, code on this line ran
- `Sources/Markdown/Base/RawMarkup.swift:189` `elements.deinitialize(count: node.header.childCount)`
  - `elements.deinitialize(count: node.header.childCount)` to `removed line`: no test fails; with nothing changed, code on this line ran
- `Sources/Markdown/Base/RawMarkup.swift:190` `}`
  - `node.withUnsafeMutablePointerToElements { elements in for i…` to `removed line`: no test fails; with nothing changed, code on this line ran
- `Sources/Markdown/Parser/CommonMarkConverter.swift:322` `precondition(state.event == CMARK_EVENT_EXIT, "Expected EXIT event when closing a contain…`
  - `state.event == CMARK_EVENT_EXIT` to `true`: no test fails; with nothing changed, code on this line ran
- `Sources/Markdown/Parser/CommonMarkConverter.swift:323` `precondition(state.nodeType == frame.nodeType, "MarkupConverterState nodeType does not ma…`
  - `state.nodeType == frame.nodeType` to `true`: no test fails; with nothing changed, code on this line ran
- `Sources/Markdown/Parser/CommonMarkConverter.swift:396` `precondition(state.pendingTableBody == nil)`
  - `state.pendingTableBody == nil` to `true`: no test fails; with nothing changed, code on this line ran
- `Sources/Markdown/Parser/CommonMarkConverter.swift:434` `var state = MarkupConverterState(source: source, iterator: cmark_iter_new(rawDocument), e…`
  - `false` to `true`: no test fails; with nothing changed, code on this line ran
- `Sources/Markdown/Parser/CommonMarkConverter.swift:436` `precondition(state.event == CMARK_EVENT_ENTER)`
  - `state.event == CMARK_EVENT_ENTER` to `true`: no test fails; with nothing changed, code on this line ran
- `Sources/Markdown/Parser/CommonMarkConverter.swift:437` `precondition(state.nodeType == .document)`
  - `state.nodeType == .document` to `true`: no test fails; with nothing changed, code on this line ran
- `Sources/Markdown/Parser/CommonMarkConverter.swift:460` `} else if state.event == CMARK_EVENT_EXIT {`
  - `state.event == CMARK_EVENT_EXIT` to `true`: no test fails; with nothing changed, code on this line ran
  - `state.event == CMARK_EVENT_EXIT` to `false`: not determinable: `its test run was stopped at the time limit of 20 s`
- `Sources/Markdown/Parser/CommonMarkConverter.swift:464` `precondition(frame.node == node)`
  - `frame.node == node` to `true`: no test fails; with nothing changed, code on this line ran
- `Sources/Markdown/Parser/CommonMarkConverter.swift:469` `precondition(frame.nodeType == .document)`
  - `frame.nodeType == .document` to `true`: no test fails; with nothing changed, code on this line ran
- `Sources/Markdown/Parser/CommonMarkConverter.swift:472` `cmark_iter_free(iterator)`
  - `cmark_iter_free(iterator)` to `removed line`: no test fails; with nothing changed, code on this line ran
- `Sources/Markdown/Parser/CommonMarkConverter.swift:473` `cmark_node_free(rawDocument)`
  - `cmark_node_free(rawDocument)` to `removed line`: no test fails; with nothing changed, code on this line ran
- `Sources/Markdown/Parser/CommonMarkConverter.swift:474` `cmark_parser_free(parser)`
  - `cmark_parser_free(parser)` to `removed line`: no test fails; with nothing changed, code on this line ran
- `Sources/Markdown/Parser/CommonMarkConverter.swift:481` `state = state.next(clearPendingTableBody: nodeType == .table)`
  - `nodeType == .table` to `false`: no test fails; with nothing changed, code on this line ran

A change no test noticed is not proof of a missing test. Some changes cannot alter what the code does.

**Not determinable on 1 of 38 lines:**

- `Sources/Markdown/Parser/CommonMarkConverter.swift:450` `if state.event == CMARK_EVENT_ENTER {`
  - `state.event == CMARK_EVENT_ENTER` to `false`: not determinable: `its test run was stopped at the time limit of 20 s`
