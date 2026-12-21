# A model's reading of the same receipts

This file is not part of the sort and nothing in it is counted. It is
kept because the owner saw it and it is part of what happened.

After sorting the 22 receipts, the owner gave the answers to a language
model and asked it for its own reading of the same rows. The model is
not the session that ran this step. It read the kept files of the rows,
`mutants.json` and `row.json` among them, which the sheet does not give
the owner. Its answers and its remarks came back to the owner, who
passed both tables to this session on 2026-12-21. The rules of this
step have one reader, the owner, and no model sorts a receipt
(`ACCEPTANCE.md`), so `sort.json` holds the owner's answers alone and
`decision.json` is counted from those.

The table is the model's, with its notes put into English and
shortened. "Edge" is the model's own word for an answer it gave as
close to another.

| Row | Do | Wrong | The model's note |
| ---: | --- | --- | --- |
| 1 | nothing | no | A new validator; that the tests do not compile without it is to be expected. The one change no test noticed, `$0 > 1` to `!= 1`, makes no difference, since the count starts at 0 and is raised by 1, but it takes a look at the loop to see that. |
| 2 | nothing (edge: lean) | no | One line, `deinitialize(count: 1)`; 1 of 1 caught and 2 tests fail without it. The diff is one line that would be read anyway, and the row took 29.7 minutes. |
| 3 | nothing | no | Four lines that move when `currentTableColumn += 1` happens; 1 of 1 caught. Reading the four lines is faster. |
| 4 | nothing (edge: lean) | no | A change to a string template, no change listed. Three Fish completion tests fail without it, which is some comfort, but the escaping still has to be read. |
| 5 | (no receipt) | | Ended at 40 minutes; `mutants` alone took 36.2 minutes. |
| 6 | act | no | Line 267, `backtick_count > 1` to `>=` and to `!=`, both unnoticed, and the line is run. No test holds that one backtick stays inline code with symbol links turned on. Would ask the author for that test. |
| 7 | nothing | no | A repeated `validate()` removed; one line, no change listed, one test fails without it. |
| 8 | nothing | no | One line, `scalarIndex(roundingDown:)`, no change listed, one test fails without it; 16.4 minutes. |
| 9 | nothing | no | Three lines, now `descendInto(heading)`; 1 of 1 caught, one test fails without it. |
| 10 | act (edge: nothing) | no | A test helper is moved. Line 54, `didRunExpectation.fulfill()`, is entered by no test; line 27, `fulfilled = false` to `true`, goes unnoticed. Fail-before says not determinable. |
| 11 | (no receipt) | | Ended at 40 minutes, before `mutants` was done. |
| 12 | nothing | no | One line, `Equatable` to `Hashable`; no test changed, no change listed. |
| 13 | lean (edge: nothing) | no | The fix for `--opt=`: all three lines of logic have changes and 4 of 4 are caught, and 2 tests fail without it. It adds confidence in `hasEqualSign \|\| !value.isEmpty`. |
| 14 | nothing | no | 34 of 34 lines are comments; 16.6 minutes to say that no code changed. |
| 15 | act | no | A change of 252 lines and a receipt of 81. Most of the 17 lines left unnoticed are noise (preconditions, calls that free memory, two closing braces), and two are not: `CommonMarkConverter.swift:434`, `headerSeen: false` to `true`, and `:481`, `clearPendingTableBody: nodeType == .table` to `false`. |
| 16 | nothing | no | One line of a documentation comment; 84 seconds. |
| 17 | nothing | no | 40 of 40 lines are comments; 16.9 minutes. |
| 18 | nothing | no | The fix with `htmlEscaped()`; 10 of the 11 lines that are not comments give no change, 1 of 1 caught. |
| 19 | nothing (edge: act) | no | A test helper is moved; a receipt of 68 lines. Nearly all that goes unnoticed is in the branch that records snapshots and in the helper's own comparisons, which a passing run would not test in any case. |
| 20 | nothing | no | `#if` with `!hasFeature(Embedded)` and a Python file, rightly said to be no target's and not undone; 15.0 minutes. |
| 21 | nothing | no | One line, `min(...)` holding a bound; 1 of 1 caught, one test fails without it. |
| 22 | nothing | no | 7 of 7 lines are comments; 136 seconds. |
| 23 | nothing | no | Three assignments, `p.pointee.key = ...`; no change listed, one test fails without it; 15.1 minutes. |
| 24 | nothing | no | One line, `dropFirst`, `prefix`, `reduce`; 1 of 1 caught, 2 tests fail without it. |

## Beside the owner's answers

The model set its answers beside the owner's. These counts are its
own and were checked against the two tables.

| | The owner | The model |
| --- | ---: | ---: |
| act | 3 of 24 (rows 6, 15, 19) | 3 of 24 (rows 6, 10, 15) |
| lean | 3 of 24 (rows 4, 13, 23) | 1 of 24 (row 13) |
| nothing | 16 of 24 | 18 of 24 |
| unreadable | 0 of 24 | 0 of 24 |
| no receipt | 2 of 24 | 2 of 24 |
| wrong: yes | 1 of 24 (row 15) | 0 of 24 |

The first answer is the same for 18 of the 22 receipts (rows 4, 10, 19
and 23 differ) and the second for 21 of 22 (row 15 differs). Counted
as the rule counts the owner's, the model's answers reach the same end,
the fourth.

## The model's remarks on the owner's answers

1. What the owner found wrong in row 15 is in row 19 too. In both, the
   removal of a call that spans several lines is filed under the
   call's last line: `RawMarkup.swift:178` and `:190`, whose text is
   `}`, and `TestHelpers+SwiftTesting.swift:151` and `:199`, whose text
   is `sourceLocation: sourceLocation)`. This session read the two
   rows' `mutants.json` and it is so. Asked, the owner left both
   answers as given (`REPORT.md`).
2. Row 23, which the owner gave "lean": the change adds one assignment
   in each of three branches, and no small change is listed for any.
   Fail-before undoes all three at once, so a test that fails shows
   that at least one of the three is tested, and not that each is.
3. Row 10, where the model had "act" and the owner "nothing": the model
   took the owner's reading for the closer one, since the diff itself
   shows that nothing calls `run()`.
4. Row 15: beside the two lines the owner named, the two lines of
   `CommonMarkConverter.swift` in the table above went unnoticed.
