# Receipt for `f339d8afd`, against `2020df0a8`

No test arguments were given.

## Without the change

**Tests fail without the change.** With the change, 312 of 312 tests pass. Without it, of those 312 by name:

- 3 fail:
  - `-[MarkdownTests.BacktickTests testBacktickInCodeVoiceWithDoubleBacktickDelimiters]`
  - `-[MarkdownTests.BacktickTests testBacktickInCodeVoiceWithTripleBacktickDelimiters]`
  - `-[MarkdownTests.BacktickTests testMultipleBackticksInCodeVoice]`
- 0 are in no report of the tests, which shows nothing either way

Files of the change undone for this: 1 of 2. The others are tests and manifests, and were kept.

## With a small change on each changed line

2 lines were added or changed in source files:

- 0 of 2 are blank or a comment;
- for 0 of 2 no small change was listed, which says nothing about their tests;
- for 2 of 2 small changes were listed, 4 in all, to see whether a test fails.

| Of those 2 of 2 lines | Lines |
|---|---|
| a test caught every change listed for the line | 1 of 2 |
| no test noticed some change on the line | 1 of 2 |
| neither, and some change is not determinable | 0 of 2 |

| Of the changes listed, 4 in all | Changes |
|---|---|
| a test caught it | 2 of 4 |
| no test noticed it | 2 of 4 |
| not determinable | 0 of 4 |

**No test noticed some change on 1 of 2 lines:**

- `Sources/Markdown/Parser/CommonMarkConverter.swift:267` `cmark_node_get_backtick_count(state.node) > 1,`
  - `>` to `>=`: no test fails; with nothing changed, code on this line ran
  - `>` to `!=`: no test fails; with nothing changed, code on this line ran

A change no test noticed is not proof of a missing test. Some changes cannot alter what the code does.
