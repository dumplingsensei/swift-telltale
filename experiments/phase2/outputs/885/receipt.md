# Receipt for 02363b16b, against aaba16c8c

Tests were run with `swift test --traits UnstableHashedContainers,UnstableContainersPreview,UnstableSortedCollections --filter
^(BitCollectionsTests)\.`.

## Without the change

**The tests notice the change.** 129 of 129 tests succeed with the change. Without it, of those 129:

- 0 fail
- 1 is cut short, as by a crash:
  - `-[BitCollectionsTests.BitSetCountedTests test_isEqual]`
- 67 do not run, which shows nothing either way

Files of the change undone for this: 3 of 4. The others are tests and manifests, and were kept.

## With each changed line changed

34 lines were added or changed in source files:

- 13 of 34 are blank or a comment;
- on 11 of 34 nothing was tried, which says nothing about their tests;
- on 10 of 34 a small change was made, to see whether a test fails.

| Of those 10 of 34 lines | Lines | Changes tried |
|---|---|---|
| a test failed for every change | 2 of 10 | 15 of 27 |
| no test noticed a change | 8 of 10 | 12 of 27 |
| not determinable | 0 of 10 | 0 of 27 |

**No test noticed a change on 8 of 10 lines:**

- Sources/BitCollections/BitSet/BitSet.Counted.swift:925 `guard let c = other._count, self.count == c else { return false }`
  - `self.count == c` to `true`: a test runs code on this line, and none fails
- Sources/BitCollections/BitSet/BitSet.Counted.swift:1004 `guard self.count <= c else { return false }`
  - `self.count <= c` to `true`: a test runs code on this line, and none fails
  - `<=` to `<`: a test runs code on this line, and none fails
- Sources/BitCollections/BitSet/BitSet.Counted.swift:1006 `return _bits.isSubset(of: other)`
  - `_bits.isSubset(of: other)` to `true`: a test runs code on this line, and none fails
- Sources/BitCollections/BitSet/BitSet.Counted.swift:1087 `guard let c = other._count, self.count >= c else { return false }`
  - `self.count >= c` to `true`: a test runs code on this line, and none fails
  - `>=` to `>`: a test runs code on this line, and none fails
- Sources/BitCollections/BitSet/BitSet.Counted.swift:1088 `return _bits.isSuperset(of: other)`
  - `_bits.isSuperset(of: other)` to `true`: a test runs code on this line, and none fails
- Sources/BitCollections/BitSet/BitSet.Counted.swift:1179 `guard self.count < c else { return false }`
  - `<` to `<=`: a test runs code on this line, and none fails
  - `<` to `!=`: a test runs code on this line, and none fails
- Sources/BitCollections/BitSet/BitSet.Counted.swift:1270 `guard let c = other._count, self.count > c else { return false }`
  - `>` to `>=`: a test runs code on this line, and none fails
  - `>` to `!=`: a test runs code on this line, and none fails
- Sources/BitCollections/BitSet/BitSet.Counted.swift:1271 `return _bits.isStrictSuperset(of: other)`
  - `_bits.isStrictSuperset(of: other)` to `true`: a test runs code on this line, and none fails

A change no test noticed is not proof of a missing test. Some changes cannot alter what the code does.

