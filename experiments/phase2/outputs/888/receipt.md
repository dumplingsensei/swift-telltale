# Receipt for 172e2d0ef, against 187c38b16

Tests were run with `swift test --traits UnstableHashedContainers,UnstableContainersPreview,UnstableSortedCollections --filter ^(ContainersTests)\.`.

## Without the change

**The tests notice the change.** 58 of 58 tests succeed with the change. Without it, of those 58:

- 2 fail:
  - `-[ContainersTests.Container_SpanwiseZip_Tests test_earlyExitWithinSpan]`
  - `-[ContainersTests.Container_SpanwiseZip_Tests test_spanLayouts]`
- 0 are cut short, as by a crash
- 0 do not run, which shows nothing either way

Files of the change undone for this: 1 of 2. The others are tests and manifests, and were kept.

## With each changed line changed

2 lines were added or changed in source files:

- 0 of 2 are blank or a comment;
- on 0 of 2 nothing was tried, which says nothing about their tests;
- on 2 of 2 a small change was made, to see whether a test fails.

| Of those 2 of 2 lines | Lines | Changes tried |
|---|---|---|
| a test failed for every change | 2 of 2 | 4 of 4 |
| no test noticed a change | 0 of 2 | 0 of 4 |
| not determinable | 0 of 2 | 0 of 4 |

