# The checks of this step made on this machine

Made on 2026-12-11 with Swift 6.4.2 (swiftlang-6.4.2.1.9), at commit
86b0d3d, against main at c599940. That is the code after its review; the
commits after it change files under `experiments/phase3-step5/` only.

## Q1. The unit tests

`swift test -j 4`: 143 tests in 17 suites passed, among them the two new
ones, `aReasonThatFitsOnItsLineIsOneCodeSpan` and
`aBacktickWithACombiningMarkIsStillABacktickToMarkdown`.

With `Receipt.swift` as main has it and the tests of this step, the
tests build, and the two new tests fail on 6 expectations:

- the reason of a change with nothing to undo, 107 characters, as one
  span (this said 104 until a review of the report counted it);
- a reason of 126 characters, which makes a line of exactly 150, as one
  span;
- a reason of 109 characters after "**Nothing was judged.**" as one span;
- three of a backtick with a combining mark after it: `Receipt.code`
  fences such a text with two backticks, pads one that starts with it,
  and a reason with it is fenced so in the summary.

Their other expectations pass there too. Those of a reason that does
not fit are what main already does. The one of a reason's spaces guards
against what the first version of this step did, which the review
found, and main already did it.

## Q2 and Q3. Every kept output's receipt

`compare.py` made a receipt of each output of the two checks kept in
this repository, alone, and of each pair kept together, with main's tool
and with this step's. Its output is `comparison.json`. It reads a
reason's spans as Markdown does, and rebuilds the one span it expects by
the rule `Receipt.code` has. It measures a line in code points, of which
a line has at least as many as the characters `wrapped` counts.

| | of 148 |
| --- | --- |
| Made by both tools | 72 |
| Refused by both, with the same message | 76 |
| Refused by one only, or with different messages | 0 |

Of the 76 refused, 67 are of `telltale.failBefore/1` and 9 of an older
output of step 5 of Phase 1, which this version of the receipt does not
read. Of the JSON files under `experiments/`, 69 are no output of the
two checks: 49 have no schema and 20 are receipts. All 69 were read as
JSON. The 148 include this step's own Q4 outputs, below, and their pair.

| Of the 72 made | count |
| --- | --- |
| `receipt.json` and `receipt.sarif` the same bytes | 72 |
| `receipt.md` the same | 65 |
| `receipt.md` different, only as Q2 allows | 7 |
| `receipt.md` different otherwise | 0 |
| A changed line longer than 150 | 0 |
| A summary with more lines than main's | 0 |

The seven, each one line, where main's tool made two spans of the reason
and this step's makes one:

| Output | Lead | Line |
| --- | --- | --- |
| `phase1-step3/outputs/unblamable.json` | Nothing was judged. | 134 |
| `phase1-step4/outputs/unblamable.json` | Nothing was judged. | 134 |
| `phase1-step9/outputs/failing-with.json` | Not determinable. | 125 |
| `phase1-step9/outputs/fixture-alone.json` | Not determinable. | 131 |
| `phase3-step3/outputs/broken-manifest.fail-before.json` | Not determinable. | 125 |
| `phase3-step3/outputs/text-only.fail-before.json` | Not determinable. | 131 |
| `phase3-step3/outputs/text-only` (the pair) | Not determinable. | 131 |

No kept output has a reason too long for one line, or a backtick with a
combining mark, so those are tried by the unit tests only.

The runner's own reading was tried on four made-up summaries: one span
with "`` ` ` ``" inside a fence of two is left as it is; two spans are
joined into one; a span with backticks in it and a second span are
joined under a fence of two; and a line replaced by a copy of a long
line elsewhere in the summary is found as changed.

## Q4. Main's tool on this step's change

main's `telltale` (release build of c599940) and the SwiftMutator build
under `.work/tools/`, on this repository at 86b0d3d, against main, with
no test arguments, as `.github/telltale.json` has it. The outputs are
`mutants.json` and `fail-before.json` here.

**`telltale mutants`**: judged, in 36 seconds. 24 lines added or changed
in source files: 11 blank or comment only, 6 with a small change, 7 with
none. 16 small changes, all 16 killed:

| Line of `Receipt.swift` | Column | Change | Verdict |
| --- | --- | --- | --- |
| 249 | 13 | `scalar == "`"` to `true` | killed |
| 249 | 26 | `scalar == "`"` to `false` | killed |
| 249 | 33 | `+` to `-` | killed |
| 249 | 40 | the two results of `?:` swapped | killed |
| 254 | 34 | `\|\|` to `&&` | killed |
| 254 | 66 | the pad `" "` to `""` | killed |
| 283 | 61 | the two results of `?:` swapped | killed |
| 285 | 12 | `whole.count <= lineWidth` to `true` | killed |
| 285 | 12 | the whole expression to `""` | killed |
| 285 | 24 | `<=` to `<` | killed |
| 285 | 24 | `<=` to `==` | killed |
| 285 | 68 | the two results of `?:` swapped | killed |
| 399 | 62 | `check.reason ?? "…"` to `"…"` | killed |
| 399 | 104 | the line removed | killed |
| 434 | 62 | `check.reason ?? "…"` to `"…"` | killed |
| 434 | 104 | the line removed | killed |

**`telltale fail-before`**: the tests notice, in 28 seconds. With the
change 143 of 143 tests pass. Without it, 2 fail: the two new tests.

Run 1 is to give these sixteen verdicts and this result.

The code before the review, at 8b43f13, gave 9 small changes, all 9
killed, and 1 of 142 tests failing without it.

## Q6. The key run 2 is to keep

The setup's step "Say what telltale is built from", run on a clone of
86b0d3d: `53fed48197501daf`. On main at c599940 it gives
`9a0cdc6e2c8da843`, the key of the cache run 1 is to read. With the
toolchain's part of step 4's runs, run 2 is to keep
`telltale-53fed48197501daf-macOS-ARM64-775126a7c505`, if the merge has
the manifests and `Sources/` of 86b0d3d and the runner's Xcode is the
same.
