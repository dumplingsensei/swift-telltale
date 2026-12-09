# Receipt for `02363b16b`, against `aaba16c8c`

Test arguments given: `--traits` `UnstableHashedContainers,UnstableContainersPreview,UnstableSortedCollections` `--filter` `^(BitCollectionsTests)\.`

## Without the change

**Tests fail without the change.** With the change, 129 of 129 tests pass. Without it, of those 129 by name:

- 2 fail:
  - `-[BitCollectionsTests.BitSetCountedTests test_isEqual]`
  - `-[BitCollectionsTests.BitSetCountedTests test_isStrictSubset]`
- 0 are in no report of the tests, which shows nothing either way

Files of the change undone for this: 3 of 4. The others are tests and manifests, and were kept.

## With a small change on each changed line

34 lines were added or changed in source files:

- 13 of 34 are blank or a comment;
- for 11 of 34 no small change was listed, which says nothing about their tests;
- for 10 of 34 small changes were listed, 27 in all, to see whether a test fails.

| Of those 10 of 34 lines | Lines |
|---|---|
| a test caught every change listed for the line | 2 of 10 |
| no test noticed some change on the line | 8 of 10 |
| neither, and some change is not determinable | 0 of 10 |

| Of the changes listed, 27 in all | Changes |
|---|---|
| a test caught it | 15 of 27 |
| no test noticed it | 12 of 27 |
| not determinable | 0 of 27 |

**No test noticed some change on 8 of 10 lines:**

- `Sources/BitCollections/BitSet/BitSet.Counted.swift:925` `guard let c = other._count, self.count == c else { return false }`
  - `self.count == c` to `true`: no test fails; with nothing changed, code on this line ran
- `Sources/BitCollections/BitSet/BitSet.Counted.swift:1004` `guard self.count <= c else { return false }`
  - `self.count <= c` to `true`: no test fails; with nothing changed, code on this line ran
  - `<=` to `<`: no test fails; with nothing changed, code on this line ran
- `Sources/BitCollections/BitSet/BitSet.Counted.swift:1006` `return _bits.isSubset(of: other)`
  - `_bits.isSubset(of: other)` to `true`: no test fails; with nothing changed, code on this line ran
- `Sources/BitCollections/BitSet/BitSet.Counted.swift:1087` `guard let c = other._count, self.count >= c else { return false }`
  - `self.count >= c` to `true`: no test fails; with nothing changed, code on this line ran
  - `>=` to `>`: no test fails; with nothing changed, code on this line ran
- `Sources/BitCollections/BitSet/BitSet.Counted.swift:1088` `return _bits.isSuperset(of: other)`
  - `_bits.isSuperset(of: other)` to `true`: no test fails; with nothing changed, code on this line ran
- `Sources/BitCollections/BitSet/BitSet.Counted.swift:1179` `guard self.count < c else { return false }`
  - `<` to `<=`: no test fails; with nothing changed, code on this line ran
  - `<` to `!=`: no test fails; with nothing changed, code on this line ran
- `Sources/BitCollections/BitSet/BitSet.Counted.swift:1270` `guard let c = other._count, self.count > c else { return false }`
  - `>` to `>=`: no test fails; with nothing changed, code on this line ran
  - `>` to `!=`: no test fails; with nothing changed, code on this line ran
- `Sources/BitCollections/BitSet/BitSet.Counted.swift:1271` `return _bits.isStrictSuperset(of: other)`
  - `_bits.isStrictSuperset(of: other)` to `true`: no test fails; with nothing changed, code on this line ran

A change no test noticed is not proof of a missing test. Some changes cannot alter what the code does.
