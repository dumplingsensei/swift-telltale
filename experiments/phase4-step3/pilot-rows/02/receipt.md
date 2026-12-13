# Receipt for `ddfa78f92`, against `1fafba020`

Test arguments given: `--traits` `UnstableHashedContainers,UnstableContainersPreview,UnstableSortedCollections`

## Without the change

**Tests fail without the change.** With the change, 1255 of 1255 tests pass. Without it, of those 1255 by name:

- 4 fail:
  - `-[BasicContainersTests.RigidArrayTests test_replace_consuming_full]`
  - `-[BasicContainersTests.RigidArrayTests test_replace_consuming_partial]`
  - `-[DequeTests.RigidDequeTests test_replace_consuming_addingCount_full]`
  - `-[DequeTests.RigidDequeTests test_replace_consuming_addingCount_partial]`
- 0 are in no report of the tests, which shows nothing either way

Files of the change undone for this: 3 of 5. The others are tests and manifests, and were kept.

## With a small change on each changed line

14 lines were added or changed in source files:

- 12 of 14 are blank or a comment;
- for 0 of 14 no small change was listed, which says nothing about their tests;
- for 2 of 14 small changes were listed, 2 in all, to see whether a test fails.

| Of those 2 of 14 lines | Lines |
|---|---|
| a test caught every change listed for the line | 2 of 2 |
| no test noticed some change on the line | 0 of 2 |
| neither, and some change is not determinable | 0 of 2 |

| Of the changes listed, 2 in all | Changes |
|---|---|
| a test caught it | 2 of 2 |
| no test noticed it | 0 of 2 |
| not determinable | 0 of 2 |
