# Receipt for `6571a8555`, against `d9ebf7127`

No test arguments were given.

## Without the change

**Not shown this way.** Without the change the tests do not build, so none of them can say anything:

- `Tests/ArgumentParserUnitTests/CompletionScriptTests.swift:202: value of type 'any AsyncParsableCommand.Type' has no member 'asyncParse'`

Files of the change undone for this: 3 of 5. Kept: 1 of them as tests or manifests, and 1 as no target's: `.github/workflows/pull_request.yml`. A file
that is no target's is not undone, since what it is for is not known. If the code reads it, that part of the change was not tried.

## With a small change on each changed line

**Nothing was judged.** `the build with the switches in it failed again at a line that was already left out`

32 lines were added or changed in source files:

- 3 of 32 are blank or a comment;
- for 24 of 32 no small change was listed, which says nothing about their tests;
- for 5 of 32 small changes were listed, 7 in all, to see whether a test fails.

| Of those 5 of 32 lines | Lines |
|---|---|
| a test caught every change listed for the line | 0 of 5 |
| no test noticed some change on the line | 0 of 5 |
| neither, and some change is not determinable | 5 of 5 |

| Of the changes listed, 7 in all | Changes |
|---|---|
| a test caught it | 0 of 7 |
| no test noticed it | 0 of 7 |
| not determinable | 7 of 7 |

**Not determinable on 5 of 5 lines:**

- `Sources/ArgumentParser/Parsing/CommandParser.swift:308` `self.rootCommand is AsyncParsableCommand.Type,`
  - `self.rootCommand is AsyncParsableCommand.Type` to `!(self.rootCommand is AsyncParsableCommand.Type)`: not determinable:
    `the build with the switches in it failed again at a line that was already left out`
- `Sources/ArgumentParser/Parsing/CommandParser.swift:309` `self.rootCommand.asyncCompletions(`
  - `self.rootCommand.asyncCompletions( parent: nil, propertyPat…` to `true`: not determinable:
    `the build with the switches in it failed again at a line that was already left out`
- `Sources/ArgumentParser/Parsing/CommandParser.swift:312` `).isEmpty == false`
  - `false` to `true`: not determinable: `the build with the switches in it failed again at a line that was already left out`
  - `self.rootCommand.asyncCompletions( parent: nil, propertyPat…` to `false`: not determinable:
    `the build with the switches in it failed again at a line that was already left out`
- `Sources/ArgumentParser/Parsing/CommandParser.swift:322` `""")`
  - `configurationFailure( """ This command uses asynchronous cu…` to `removed line`: not determinable:
    `the build with the switches in it failed again at a line that was already left out`
- `Sources/ArgumentParser/Validators/AsyncCompletionsValidator.swift:39` `guard type is ParsableCommand.Type, !(type is AsyncParsableCommand.Type)`
  - `type is ParsableCommand.Type` to `!(type is ParsableCommand.Type)`: not determinable:
    `the build with the switches in it failed again at a line that was already left out`
  - `!(type is AsyncParsableCommand.Type)` to `!(!(type is AsyncParsableCommand.Type))`: not determinable:
    `the build with the switches in it failed again at a line that was already left out`
