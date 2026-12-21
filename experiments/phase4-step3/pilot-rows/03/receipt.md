# Receipt for `f7a559ec0`, against `679b5310a`

No test arguments were given.

## Without the change

**Not shown this way.** Without the change the tests do not build, so none of them can say anything:

- `Tests/MarkdownTests/Visitors/MarkupFormatterTests.swift:1642: extra argument 'adjacentDoxygenCommandsSpacing' in call`
- `Tests/MarkdownTests/Visitors/MarkupFormatterTests.swift:1642: cannot infer contextual base in reference to member 'singleNewline'`
- `Tests/MarkdownTests/Visitors/MarkupFormatterTests.swift:1671: extra argument 'adjacentDoxygenCommandsSpacing' in call`

Files of the change undone for this: 1 of 2. The others are tests and manifests, and were kept.

## With a small change on each changed line

48 lines were added or changed in source files:

- 13 of 48 are blank or a comment;
- for 22 of 48 no small change was listed, which says nothing about their tests;
- for 13 of 48 small changes were listed, 21 in all, to see whether a test fails.

| Of those 13 of 48 lines | Lines |
|---|---|
| a test caught every change listed for the line | 12 of 13 |
| no test noticed some change on the line | 1 of 13 |
| neither, and some change is not determinable | 0 of 13 |

| Of the changes listed, 21 in all | Changes |
|---|---|
| a test caught it | 20 of 21 |
| no test noticed it | 1 of 21 |
| not determinable | 0 of 21 |

9 of the 30 changes tried were on lines that did not change, and are not among these 21 of 30.

**No test noticed some change on 1 of 13 lines:**

- `Sources/Markdown/Walker/Walkers/MarkupFormatter.swift:39` `guard let parent, indexInParent > 0 else {`
  - `>` to `!=`: no test fails; with nothing changed, code on this line ran

A change no test noticed is not proof of a missing test. Some changes cannot alter what the code does.
