# Receipt for `15250281d`, against `4edec2bba`

**No test noticed 20 of the 22 small changes listed, on 15 of the 85 changed lines counted in Swift source files:**

- `Sources/OpenAI/Private/Audio/AudioPCMPlayer.swift:24` `self.playerNode.stop()`
  - `self.playerNode.stop()` to `removed line`: no test enters the block this is in
- `Sources/OpenAI/Private/Audio/AudioPCMPlayer.swift:33`, lines 31 to 33: `queue.async {`
  - `queue.async { self.playerNode.stop() }` to `removed line`: no test enters the block this is in
- `Sources/OpenAI/Private/Audio/AudioPCMPlayer.swift:79` `audioEngine.connect(node, to: audioEngine.mainMixerNode, format: playableFormat)`
  - `// Route through the main mixer: connecting a 24 kHz mono f…` to `removed line`: no test enters the block this is in
- `Sources/OpenAI/Private/Audio/AudioPCMPlayer.swift:92` `hasActivePlayback`
  - `hasActivePlayback` to `true`: no test enters the block this is in
  - `hasActivePlayback` to `false`: no test enters the block this is in
- `Sources/OpenAI/Private/Audio/AudioPCMPlayer.swift:168` `await playerNodeStopper.stop()`
  - `await playerNodeStopper.stop()` to `removed line`: no test enters the block this is in
- `Sources/OpenAI/Private/Audio/AudioPCMPlayer.swift:180` `await playerNodeStopper.stop()`
  - `await playerNodeStopper.stop()` to `removed line`: no test enters the block this is in
- `Sources/OpenAI/Private/Audio/AudioPCMPlayer.swift:185` `playbackGeneration += 1`
  - `+=` to `-=`: no test enters the block this is in
- `Sources/OpenAI/Private/Audio/AudioPCMPlayer.swift:187` `resumePlaybackWaiters()`
  - `resumePlaybackWaiters()` to `removed line`: no test enters the block this is in
- `Sources/OpenAI/Private/Audio/AudioPCMPlayer.swift:189` `hasActivePlayback = false`
  - `false` to `true`: no test enters the block this is in
- `Sources/OpenAI/Private/Audio/AudioPCMPlayer.swift:192` `playerNodeStopper.stopWithoutWaiting()`
  - `playerNodeStopper.stopWithoutWaiting()` to `removed line`: no test enters the block this is in
- `Sources/OpenAI/Private/Audio/MicrophonePCMSampleVendorAE.swift:78` `guard outputFormat.sampleRate > 0 else {`
  - `>` to `>=`: no test enters the block this is in
  - `>` to `!=`: no test enters the block this is in
  - `outputFormat.sampleRate > 0` to `false`: no test enters the block this is in
- `Sources/OpenAI/Public/Shared/AudioController.swift:55` `if modes.contains(.playback) {`
  - `modes.contains(.playback)` to `!(modes.contains(.playback))`: no test enters the block this is in
- `Sources/OpenAI/Public/Shared/AudioController.swift:91` `audioPCMPlayer?.isPlaybackActive ?? false`
  - `audioPCMPlayer?.isPlaybackActive ?? false` to `true`: no test enters the block this is in
  - `audioPCMPlayer?.isPlaybackActive ?? false` to `false`: no test enters the block this is in
  - `false` to `true`: no test enters the block this is in
- `Sources/OpenAI/Public/Shared/AudioController.swift:121` `audioPCMPlayer?.stop()`
  - `audioPCMPlayer?.stop()` to `removed line`: no test enters the block this is in
- `Sources/OpenAI/Public/Shared/AudioController.swift:151` `return await audioPCMPlayer.interruptPlayback()`
  - `await audioPCMPlayer.interruptPlayback()` to `nil`: no test enters the block this is in

A change no test noticed is not proof of a missing test. Some changes cannot alter what the code does.

No test arguments were given.

## Without the change

**Not shown this way.** Without the change the tests do not build, so none of them can say anything:

- `Tests/OpenAITests/RealtimeAudioConversionTests.swift:10: type 'MicrophonePCMSampleVendorAE' has no member 'makeMonoTapFormat'`
- `Tests/OpenAITests/RealtimeAudioConversionTests.swift:12: type 'Equatable' has no member 'pcmFormatInt16'`

Files of the change undone for this: 3 of 4. The other is a test, and was kept. Lines only removed and files that are not Swift are not judged here,
and not counted below.

## With a small change on each changed line

85 changed lines are in Swift files of library, executable and macro targets: 20 of 85 are blank or start with `//`; 48 of 85 are other lines with no
small change listed, which says nothing about their tests; 17 of 85 have small changes listed, 22 in all. Not counted: 10 lines in test files.

| Of those 17 of 85 lines | Lines |
|---|---|
| a test caught every change listed for the line | 2 of 17 |
| no test noticed some change on the line | 15 of 17 |
| neither, and some change is not determinable | 0 of 17 |

| Of the changes listed, 22 in all | Changes |
|---|---|
| a test caught it | 2 of 22 |
| no test noticed it | 20 of 22 |
| not determinable | 0 of 22 |

6 of the 28 changes tried were on lines that did not change, and are not among the 22 of 28 counted here.
