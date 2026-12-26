# Receipt for `66020388f`, against `15250281d`

**None of the 16 small changes listed gave an answer:** they are not determinable, on 10 of the 34 changed lines counted in Swift source files.

No test arguments were given.

## Without the change

**No test fails without the change.** With the change, 94 of 94 tests pass. Without it, every one of them is reported again and none failed.

Files of the change undone for this: 1 of 1.

## With a small change on each changed line

34 changed lines are in Swift files of library, executable and macro targets: 6 of 34 are blank or start with `//`; 18 of 34 are other lines with no
small change listed, which says nothing about their tests; 10 of 34 have small changes listed, 16 in all.

3 of the 19 changes tried were on lines that did not change, and are not among the 16 of 19 counted here.

**Not determinable on 10 of 10 lines, each change for one reason:** `the result does not say whether the changed code ran`

- `Sources/OpenAI/Private/Audio/AudioPCMPlayer.swift:102` `audioEngine.isRunning,`
  - `audioEngine.isRunning` to `!(audioEngine.isRunning)`
- `Sources/OpenAI/Private/Audio/AudioPCMPlayer.swift:103` `audioEngine.outputNode.lastRenderTime?.isSampleTimeValid == true`
  - `audioEngine.outputNode.lastRenderTime?.isSampleTimeValid ==…` to `true`
  - `true` to `false`
  - `audioEngine.outputNode.lastRenderTime?.isSampleTimeValid ==…` to `false`
- `Sources/OpenAI/Private/Audio/AudioPCMPlayer.swift:105` `logger.warning("Dropping assistant audio: engine is not rendering IO cycles")`
  - `logger.warning("Dropping assistant audio: engine is not ren…` to `removed line`
- `Sources/OpenAI/Private/Audio/AudioPCMPlayer.swift:152` `if !hasActivePlayback || activeItemID != itemID {`
  - `!hasActivePlayback || activeItemID != itemID` to `!(!hasActivePlayback || activeItemID != itemID)`
  - `||` to `&&`
  - `activeItemID != itemID` to `true`
  - `activeItemID != itemID` to `false`
- `Sources/OpenAI/Private/Audio/AudioPCMPlayer.swift:153` `hasActivePlayback = true`
  - `true` to `false`
- `Sources/OpenAI/Private/Audio/AudioPCMPlayer.swift:158` `scheduledFrameCount += AVAudioFramePosition(outPCMBuf.frameLength)`
  - `+=` to `-=`
- `Sources/OpenAI/Private/Audio/AudioPCMPlayer.swift:160` `pendingBufferCount += 1`
  - `+=` to `-=`
- `Sources/OpenAI/Private/Audio/AudioPCMPlayer.swift:171` `playerNode.play()`
  - `playerNode.play()` to `removed line`
- `Sources/OpenAI/Private/Audio/AudioPCMPlayer.swift:172` `if playbackStartSampleTime == nil {`
  - `playbackStartSampleTime == nil` to `true`
  - `playbackStartSampleTime == nil` to `false`
- `Sources/OpenAI/Private/Audio/AudioPCMPlayer.swift:173` `playbackStartSampleTime = currentSampleTime ?? 0`
  - `currentSampleTime ?? 0` to `0`
