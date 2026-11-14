# Thinking-pause context verification — 2026-09-30

Implemented in local build `c5d2e9329605`, with Cohere Transcribe Q8 Vulkan
English. A pause is not necessarily a sentence ending. Each normal dictation
chunk can now hear up to four seconds of the preceding chunk. A unique exact
word suffix allows only the previous boundary punctuation to change; ambiguity
or changed words triggers independent decoding of the current chunk. No text
editor, whole-recording final pass or sentence-end waiting is introduced.
Existing pause cuts, 20-second cap and short-final-tail repair remain.

## Method and results

All audio was generated locally with espeak-ng and resampled to 16 kHz. The
fixtures include a two-second thinking pause. No microphone audio was recorded
and no test pasted text into another application. Tests used the actual separate
warm worker and active Q8 assets. Jobs were sequential and bounded to 4.5 GB RAM,
four CPU cores and 180 seconds. Only the idle dictation app was temporarily
unloaded to fit available RAM, then restored with its original command and
environment. Busy workstation conditions make these paired results more useful
than comparing absolute timings to earlier model trials.

| Check | Outcome |
| --- | --- |
| Three incomplete phrases across pauses | All joined correctly with context; baseline inserted punctuation after “look at”, “gets”, and “if” |
| Genuine sentence ending | Sentence boundary preserved |
| Negations, explicit 42→24 correction, three retries | Retained |
| Spoken restart and final words | Retained |
| Existing strict short/long/hard-tail voice smoke | Passed without and with context; all required repetitions retained |
| Separate short repeated-instruction fixture | One of three identical instructions omitted in both versions; known model failure, described below |
| Unit/regression scripts | All 14 passed; all 11 context tests passed again after matching refinement |

`sentences.log` records the final paired sentence comparisons. These feed audio
immediately; their elapsed times include queued inference and are **not** live
stop-to-text latency. `probe.jsonl` and `probe.stderr` are initial direct probes.
`regression.json` and `regression.log` record regression results.

## Added waiting time

Speech-speed feeding demonstrates that at least one chunk completes while the
fixture is still being spoken. Timings below measure text readiness after stop,
excluding UI paste delivery.

| Speech-speed fixture | Audio length | Context off | Context on | Difference |
| --- | ---: | ---: | ---: | ---: |
| Final standard worker smoke | 15.65 s | 2.740 s | 3.281 s | +0.541 s |
| Paused continuation | 14.143 s | 2.702 s | 3.216 s | +0.514 s |
| Complete sentences | 12.843 s | 2.571 s | 3.280 s | +0.709 s |

The first row is the final implementation (`voice-baseline.log` and
`voice-final.log`). The other rows are from the preceding implementation
(`paced.log`); the later refinement only changed matching when a phrase repeats
in newly spoken audio, which those fixtures do not exercise. These are single
paired measurements, not distributions or latency guarantees. Long recordings,
system load and independent-decode fallbacks can add more delay.

The initial conservative matcher unnecessarily retried when an old phrase
appeared again later in new speech. `voice.log` records its 5.595-second result.
The final matcher requires uniqueness in the old words and the new look-behind
prefix, allowing later repetitions to survive without a redundant decode. Unit
coverage checks both retained repetitions and competing prefix rejection.
`conservative-sentences.log` retains the earlier comparison.

## Failed test and limits

The initial short repeated-instruction assertion failed: Q8 returned two copies
of an instruction spoken three times. Independent baseline decoding did the
same. `initial-repetition-failure.log` preserves the original failure. The final
comparison explicitly emits `known_baseline_asr_error` and requires no regression
against baseline; it does **not** count this as perfect recognition. The existing
standard voice smoke retains its strict three-repetition assertion and passes.
The failure is an underlying recognition omission, not authentication,
authorization or a new chunk-join error. The context change does not fix it.

These synthetic cases support improved boundary punctuation, not perfect
sentence detection or a general accuracy gain for all speech. Previously
recognized words are intentionally not rewritten to resolve disagreements.
An ambiguous overlap may retain the old punctuation and take an extra decode.
Natural microphone use and end-to-end paste latency still need user evaluation.

## Running state

`live-status.json` confirms ready/idle, English Q8, build `c5d2e9329605`, main
PID 309807 and worker 309844, cleanup/light_edit off and editor disabled.
Independent command-channel status confirmed the same after the managed runner
finished. Original Mic1 environment and settings were retained. No deployment,
shortcut change, model download or private conversation export was performed.
