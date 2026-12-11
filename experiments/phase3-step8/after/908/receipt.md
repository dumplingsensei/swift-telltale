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

None of them gave an answer: 7 of 7 changes are not determinable, on 5 of 5 lines.

**Not determinable on 5 of 5 lines, each change for the reason above:**

- `Sources/ArgumentParser/Parsing/CommandParser.swift:308` `self.rootCommand is AsyncParsableCommand.Type,`
  - `self.rootCommand is AsyncParsableCommand.Type` to `!(self.rootCommand is AsyncParsableCommand.Type)`
- `Sources/ArgumentParser/Parsing/CommandParser.swift:309` `self.rootCommand.asyncCompletions(`
  - `self.rootCommand.asyncCompletions( parent: nil, propertyPat…` to `true`
- `Sources/ArgumentParser/Parsing/CommandParser.swift:312` `).isEmpty == false`
  - `false` to `true`
  - `self.rootCommand.asyncCompletions( parent: nil, propertyPat…` to `false`
- `Sources/ArgumentParser/Parsing/CommandParser.swift:322` `""")`
  - `configurationFailure( """ This command uses asynchronous cu…` to `removed line`
- `Sources/ArgumentParser/Validators/AsyncCompletionsValidator.swift:39` `guard type is ParsableCommand.Type, !(type is AsyncParsableCommand.Type)`
  - `type is ParsableCommand.Type` to `!(type is ParsableCommand.Type)`
  - `!(type is AsyncParsableCommand.Type)` to `!(!(type is AsyncParsableCommand.Type))`
