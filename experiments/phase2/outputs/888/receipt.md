# Receipt for `172e2d0ef`, against `187c38b16`

Test arguments given: `--traits` `UnstableHashedContainers,UnstableContainersPreview,UnstableSortedCollections` `--filter` `^(ContainersTests)\.`

## Without the change

**Tests fail without the change.** With the change, 58 of 58 tests succeed. Without it, of those 58 by name:

- 2 fail:
  - `-[ContainersTests.Container_SpanwiseZip_Tests test_earlyExitWithinSpan]`
  - `-[ContainersTests.Container_SpanwiseZip_Tests test_spanLayouts]`
- 0 are cut short, as by a crash
- 0 do not run, which shows nothing either way

Files of the change undone for this: 1 of 2. The others are tests and manifests, and were kept.

## With each changed line changed

2 lines were added or changed in source files:

- 0 of 2 are blank or a comment;
- for 0 of 2 no small change was listed, which says nothing about their tests;
- for 2 of 2 small changes were listed, 4 in all, to see whether a test fails.

| Of those 2 of 2 lines | Lines |
|---|---|
| a test caught every change listed for the line | 2 of 2 |
| no test noticed some change on the line | 0 of 2 |
| neither, and some change is not determinable | 0 of 2 |

| Of the changes listed, 4 in all | Changes |
|---|---|
| a test caught it | 4 of 4 |
| no test noticed it | 0 of 4 |
| not determinable | 0 of 4 |

4 of the 8 changes tried were on lines that did not change, and are not among these 4 of 8.
