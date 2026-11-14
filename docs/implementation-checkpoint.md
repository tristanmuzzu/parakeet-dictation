# Dictation checkpoint

Scope: one recording capsule, background recognition, automatic paste on second
Ctrl+Alt+Space, then hidden. No panels/tray/confirmation window; selling deferred.

## Current: thinking-pause context live, 2026-09-30

User clarified that mid-sentence pauses are intentional. Fragments alone are
not evidence of dropped speech. Normal Linux Cohere dictation now includes up
to four seconds of preceding audio with each next chunk, retaining the pause.
A unique exact suffix protects all previously recognized words; only boundary
punctuation may change. Ambiguous/changed words cause independent current-chunk
decoding. The 600 ms pause cut and 20 s cap remain, so recognition continues
while speaking. Continuous mode, other models and existing short-tail repair
are unchanged. No second text model, whole-recording pass or preference change.

Generated actual-worker comparisons fixed all three mid-sentence continuations;
true sentence endings, negations, corrections and final words were retained.
All 14 regression scripts passed; the final matching refinement passed all 11
context tests again. Paired strict voice smoke passed on both versions. Same
15.65 s speech-speed fixture under current workstation load: stop-to-text
2.740 s without context / 3.281 s with context (+0.541 s). Other paced cases
added 0.514/0.709 s before the repetition-only matching refinement. These are
synthetic text-readiness measurements, not a live microphone/paste test or a
latency guarantee; ambiguous matches can add another decode.

One short synthetic case loses one of three identical instructions with BOTH
baseline and contextual decoding. The initial strict assertion failed; its log
is retained. This is a pre-existing Q8 recognition omission, not authentication,
authorization or a new join loss. The comparison explicitly reports that error;
the separate voice smoke still strictly requires all three repetitions and
passes. No claim of perfect recognition. Evidence and full caveats:
`docs/verification-2026-09-30/sentence-context/README.md`.

Idle activation preserved original command/environment, Mic1, shortcuts and
preferences. Independent status: ready/idle, Q8 English, editor disabled,
cleanup/light_edit false, build c5d2e9329605, main 309807 / worker 309844.
No recorded microphone audio, deployment or model download. Bounded single-model
tests temporarily unloaded only the idle owned app because RAM was low, then
restored it automatically. Root disk is nearly full (~156 MB); no files deleted.
Next: user voice trial with natural thinking pauses; judge sentence continuity
and perceived paste delay. Baseline source snapshot is in
`/tmp/sentence-context-before/` (temporary recovery only).

## Previous: Cohere Q8 Vulkan English trial live, 2026-09-30

User authorized broad local comparisons, retaining original Parakeet. Tested
seven alternatives plus native v3, CPU/GPU runtimes and Q4/Q8 variants. Evidence:
`docs/verification-2026-09-30/expanded/README.md`, pinned assets, raw comparisons,
regressions and live-status JSON. No old models needed deletion (25 GB remained
on the data partition). No deployment, cloud audio, polishing or hotkey changes.

Selected `cohere-transcribe-en`: Cohere Transcribe 03-2026 Q8 via pinned
transcribe.cpp 0.2.4, hardware AMD Vulkan, **fixed English** language hint.
This is not automatic multilingual dictation. Original v3 remains default and
cached for rollback. Cleanup/light_edit false. Native DLL lives inside the
existing separate warm ASR worker; no additional server or silent CPU fallback.
Installer `tools/setup_transcribe_speech.py` verifies immutable assets and never
overwrites mapped runtime files. Manifest `.local-speech/cohere-transcribe-en.json`.

36 public clips / eight speakers / 744 words: v3 24 raw word errors, Cohere Q8
14, Q4 15, Qwen Q4 24, Granite 27, Moonshine 26, Whisper 29. Counts include
harmless spelling/formatting; manual review also found real word corrections.
Audiobook sample is small, not proof of best accuracy on personal dictation.
Natural German APIs failed HTTP 500/404; do not claim natural German validation.

Crucial rejection: Q4 failed the real-worker repeated-sentence/hard-boundary
smoke. Direct diagnosis showed its 20.381 s ASR prefix dropped two repetitions
before merging; Q8 preserved them. Full 21.981 s Q4 input also worked. This is
a boundary-sensitive recognition failure, not authentication/authorization.
Do not weaken the test, reinstate Q4 or hide loss with text cleanup. Other
rejected routes and silence hallucinations are detailed in expanded/README.md.

All 13 regression scripts, compile/diff checks and Q8 actual separate-worker
short/long/hard-tail/microphone-speed tests passed. Same 15.65 s fixture:
stop-to-text v3 0.961 s, Cohere Q8 1.038 s; deliberately queued hard-tail case
3.000 / 3.194 s. Interleaved abrupt-stop 15.880 s short / 29.259 s long / short
runs: v3 1.023/1.132/0.930 s; Q8 1.152/1.446/1.215 s. All retained endings and
completed recognition while speaking. Both can still misrecognize a clause
near a boundary; no perfect-transcription claim. No actual mic/paste test yet.

Idle activation preserved original command/environment, Mic1 and all unrelated
preferences. Old app and owned workers exited first. Independent status:
ready, idle, model CohereLabs/cohere-transcribe-03-2026 (English, Vulkan Q8),
build c1026bfb3f55, main 168840 / worker 168879, editor disabled. BUILD_ID hashes
eight files including transcribe_speech.py. The next useful step is the user's
English voice trial: assess words, unwanted additions, endings and perceived
paste delay. Roll back by selecting parakeet and restarting while idle with
the existing launcher/environment if natural usage regresses.

## Previous: original Parakeet v3 restored, 2026-09-30

User found Qwen recognition-to-paste delay roughly 2–4 times longer than before.
Restored `speech_model=parakeet` while idle, preserving original command and
environment, Mic1, shortcuts, dictionary, clipboard/history and all other
preferences. Cleanup/light_edit remain false. No source behavior changes.
Old main, worker and owned Qwen runtime exited before relaunch; no Qwen native
runtime belongs to the replacement worker. Build bae913fcc4aa, main PID 92085,
worker 92131, model nemo-parakeet-tdt-0.6b-v3 verified ready and idle.

Controlled streaming evidence already showed 7.154s after stop for Qwen versus
1.463s for original v3; these are fixture text-readiness timings, not measurements
of the user's paste. User confirmed the PostgreSQL stumble was spoken, so do
not score it as an ASR error. Keep the added canonical dictionary entry. Qwen
assets and comparison code remain available but inactive. No deployment.

## Previous: Qwen multilingual trial live, 2026-09-30

User reports unwanted words with Unified; wait times are acceptable. Authorized
alternative multilingual models and removal of unsuccessful trial downloads.
Qwen3-ASR 1.7B Q8 is now active, using pinned llama.cpp b11146 CPU inference.
English/German supported; cleanup/light_edit remain false. This is the speech
recognizer, not the previous Qwen text-polishing model. Original Parakeet v3
remains cached and is still the default for other installs / rollback.

Compared original v3, Qwen 0.6B, Qwen 1.7B on six public English clips, three
synthetic prompts, three English/German challenges and silence/noise. No overall
accuracy win over v3 established. Larger Qwen preserved the long prompt where
0.6B changed Preserve to Remove; both returned empty silence/noise. German test
was synthetic only (public German dataset API failed). Whisper Turbo CPU INT8
beam-5 took 35.011s/5.855s audio and 33.973s/4.815s audio; stopped that owned job
as unsuitable for this flow. Do not generalize to all Whisper configurations.

Qwen 1.7B passed the real worker/session short, long, hard-tail and microphone-
speed tests, retaining all endings. Stop-to-text 7.154s on a 15.65s fixture;
queued hard-tail finalization 24.285s. Peak aggregate RSS ~3542 MiB. Heavier/slower
than v3; natural user-voice evaluation remains necessary. No private audio was
saved or uploaded. Empty dictionary and identical raw/delivered recent history
provided no evidence of rewriting as the source of reported added words.

Twelve regression scripts pass, including eight model/installer selection
checks, nine Qwen protocol/lifecycle checks and five benchmark-only Whisper
checks. Linux parent-death exec wrapper verified to kill a runtime when its
worker is forcibly retired. Installer now extracts separately and verifies an
existing immutable runtime before reuse, avoiding overwrites of mapped files.
Compilation and whitespace checks passed. Source changes are limited to model
selection/loader/build identity, new backend/setup/test files and documentation;
pre-existing uncommitted Linux work retained. No commit/push/release requested.

Live source build bae913fcc4aa: main PID 66003, ASR worker 66040, owned speech
runtime 66042. Independently verified ready and idle with model
Qwen/Qwen3-ASR-1.7B, cleanup=false, light_edit=false, editor=disabled. Restart
preserved original command/environment, Mic1, autostart and GNOME shortcuts;
old main/children exited before launch. No UI or segmentation changes.

Uninstalled only this turn's rejected Qwen 0.6B weights and Whisper weights/
isolated Python runtime: 3,072,718,740 bytes freed. Kept active Qwen 1.7B, shared
runtime, original v3 and older optional assets. Benchmark setup/code/evidence
remain reproducible; failed candidates are not active app choices.

Evidence, sources, reading passages: verification-2026-09-30/MULTILINGUAL-TRIAL.md.
Setup/rollback: docs/LINUX.md#qwen-multilingual-trial. Next: user's difficult
English passage and separate German passage; compare intended/spoken words,
negation, numbers and endings. Do not claim perfect accuracy from model age.

## Previous: English Unified trial live, 2026-09-29

User requested a practical newer downloadable model and explicitly accepted an
English-only trial. NVIDIA Parakeet Unified English 0.6B INT8 is now selected.
It runs in the existing separate warm worker with onnx-asr 0.12.0; no second
text model, cleanup or polishing. Existing hotkeys, Mic1, segmentation,
clipboard/history and dictionary are unchanged. Baseline multilingual v3 remains
cached and is still the default for other installations.

Primary-source research and bounded same-audio tests covered v3, Unified,
Nemotron English and Nemotron 3.5. No clear accuracy improvement established:
Unified 5/174 natural-speech word errors versus v3 4/174; synthetic prompts 2/147
versus 3/147. Unified was about 35% slower in batch recognition. Real-time
fixture stop-to-text was 1.954s versus v3 1.463s; both passed short/long/hard-tail
checks. Nemotron candidates performed worse on natural clips and were slower.
Do not describe this as a proven upgrade or a universal best. Await the user's
natural-voice reading and spontaneous prompt before judging.

Ten regression scripts pass (including seven model/installer failure checks),
compilation and whitespace checks pass. Pinned download/manifest/vocabulary
setup and idle-restart rollback documented in docs/LINUX.md. Weights are on the
data partition; app selects through settings.json speech_model=parakeet-unified.
Installer does not change the active preference. Benchmark-only native runtime
support lives under tools/; it is not used by the application.

Live source build 61332bbb2cd6, main PID 317198 / worker 317233 independently
verified ready and idle after restart; model=nvidia/parakeet-unified-en-0.6b,
cleanup=false, light_edit=false, editor=disabled. Original main/child processes
exited before relaunch. Same launch command, environment, Mic1 and autostart.
No commit, push, Windows verification or packaged release performed.

Evidence, sources, reproduction and reading passage:
verification-2026-09-29/MODEL-TRIAL.md. Old chat transcripts can show recurring
issues but cannot establish numerical accuracy without the original audio or
intended wording. No private chats/audio were sent to cloud models.

## Previous: original dictation behavior restored, 2026-09-26

The user found the second-model experiment slower and sometimes worse, and
requested returning to the behavior before this conversation. Set cleanup=false
and light_edit=false; restored BOUNDARY_WINDOW=0 (original segmentation timing).
No new speech model installed. Original Parakeet v3, dictionary, microphone,
short-tail context repair, native paste/history and hotkeys are retained.
Optional editing code/assets remain inactive rather than deleting unrelated
uncommitted Linux work. The pre-task /tmp backups no longer exist, so this is a
behavioral rollback, not a byte-identical restoration of the entire source tree.

All nine regression scripts pass, including a check that the default segmenter
again reaches the original hard deadline across a brief late pause. Build
547b3cb4ebfd, main PID 19428 / worker 19494, independently verified ready and idle,
cleanup=false, light_edit=false, editor=disabled. The previous model processes
exited; no editor child is running. Restart used the unchanged GNOME login
command with Mic1. Do not re-enable prompt rewriting without a new request.

Research on 2026-09-26 found newer streaming speech models:
- [Parakeet Unified English](https://huggingface.co/nvidia/parakeet-unified-en-0.6b),
  released April 2026, supports offline and buffered streaming recognition.
- [Nemotron ASR English](https://huggingface.co/nvidia/nemotron-speech-streaming-en-0.6b),
  updated March 2026, supports streaming with cached context.
- [Nemotron 3.5](https://huggingface.co/nvidia/nemotron-3.5-asr-streaming-0.6b),
  released June 2026, extends streaming to multiple languages including German.

No benchmark
on this workstation or the user's voice establishes a better replacement yet.
Prefer a controlled single-speech-model comparison before any future switch.

## Previous: editing during speech, 2026-09-25

The reported unchanged take hit the 20-second editor timeout and delivered after
23.1 seconds. Editing now starts on ASR snapshots while speaking; newer snapshots
replace pending work. The user found the initial 1.5-second cutoff too aggressive
and explicitly preferred allowing seven to ten seconds. Stop now waits up to
seven seconds after final recognition, returning sooner when editing finishes,
then uses a validated complete edit or a matching edited prefix plus the exact
original tail. Revisions invalidate stale prefixes; cancellation interrupts work.
Some ending words may remain unpolished. Qwen3.5-2B and Parakeet are unchanged.

Finish condition: background scheduling before stop, bounded final wait, safe
history/paste/cancellation, and the new build running idle with both models ready.
Nine regression scripts pass (six streaming cases, 35 reliability cases). A real
warm-model timed-text comparison reduced editor wait from 14.732 to 1.500 seconds
with an accepted partial edit; simultaneous ASR contention remains unmeasured.
The 14.732/1.500-second comparison above measured the initial cutoff, not the
revised seven-second setting. Build f3e9d79828ad, main PID 148173 / ASR worker
148271, verified idle with both models ready after restart. The three affected
regression scripts pass; a two-second fake edit completes under the new default.
Mic1 environment and preferences retained.
No commit/push/release requested.
Evidence: verification-2026-09-25/STREAMING-EDITING.md. Next: natural-voice test.

## Previous: light prompt editing, 2026-09-25

The user explicitly requested light rewriting after the conservative cleanup
remained too literal. `light_edit=true` now runs Qwen3.5-2B Q4_K_M via a separate,
warm llama.cpp process. The capsule shows "Polishing your wording" before the
existing one-shot paste. Model/runtime assets are on the data partition, with
the ignored .local-editor/runtime.json manifest pointing to them.

Raw history is saved before editing. Literal checks, numeric/negation/correction
checks, cancellation and a 20-second deadline retain the original on failure.
These checks reduce errors rather than proving equivalent meaning. Continuous
command mode and incomplete takes bypass editing. Eight regression scripts pass
(nine editor methods, 33 reliability cases). Real-model evaluation: seven accepted
results and two safe fallbacks. The supplied example passed through isolated
finalization with real editing and stubbed paste, taking 11.7 seconds.

Current build 0b4dd55b36c6, PID 114631 / ASR worker 114724, verified idle with both
models ready and cleanup/light_edit enabled. Original launch environment, Mic1,
autostart and GNOME shortcuts retained. No commit/push/release requested.
Next: user's natural-voice test. Evidence and rollback:
verification-2026-09-25/LIGHT-EDITING.md and docs/LINUX.md.

## Previous: prompt tuning, 2026-09-25

User authorized improvements for dictating prompts to AI models. Conservative
cleanup is enabled locally, with literal/code protection and raw-history retention.
Normal chunks now prefer a 180 ms pause between 16 and 20 seconds before the
hard deadline. Three-second minimum, short-ending context repair, continuous-mode
timing, Parakeet v3 INT8, shortcuts and paste behavior are retained. A tested
six-second minimum was rejected after an accuracy regression.

All seven regression scripts passed (29 reliability cases), generated prompt
comparison passed, and the real-model ending/streaming check passed. Current
build b9125a54751b runs from the original direct-Python launch command and
environment, PID 84105 / worker 84144, verified ready, idle, cleanup=true. The
historical native service was absent; autostart and its Mic1 setting are unchanged.
No commit/push/release requested. Next: user's natural-voice test.
Evidence: verification-2026-09-25/PROMPT-DICTATION.md.

## Previous: Codex paste and endings, 2026-09-07

Latest reported failures were in the actual Codex prompt field. The 17:29 take's
1.6-second final chunk returned no words and fell outside the old <1s context
rule. The 17:30 take spent 6.8s recognizing its final chunk. Saved audio is not
available for those takes; exact lost speech cannot be reconstructed.

Completed: GTK clipboard publication on the main GUI thread after hiding the
capsule and waiting 80ms, followed by one synthetic paste. Do not overwrite that
native clipboard via wl-copy: equivalent full-UI tests failed with that helper
but passed with the native path. Two consecutive final-source fixture runs passed
exact unsent-text readback in Codex; drafts/clipboard/focus restored. Earlier
standalone GTK tests were insufficient. Tests/native_delivery_fixture.py preserves
the reproducible delivery path with stubbed ASR; real inference checked separately.

Short endings <3s use four preceding seconds and an exact, unique word anchor to
replace the old ending, falling back to full prior context if ambiguous. All
sentences/final words survived the real-model hard-boundary test. Queueing a long
chunk still costs time: that batch test took 11.493s; real-time feed finished 2.827s
after stop. Do not promise constant latency or universal ASR accuracy.

All seven regression scripts passed (27 reliability cases), compilation and
whitespace checks passed. Latest source build 030af24e4667 runs as
parakeet-dictation-native.service, PID 1403711 / worker 1403776, ready and idle;
actual mic open/cancel passed, capsule hidden. Runtime MemorySwapMax=0 and
MemoryLow=1200M, zero swap at handover. Existing direct-Python autostart is unchanged,
so service memory controls are session-only. No commit/push/release requested.

Evidence: verification-2026-09-07/CODEX-PASTE-AND-ENDINGS.md. Next validation: user's
natural voice in Codex. If another ending is missing, use capture-delay and
recognition timing logs; don't silently filter empty tails or add recovery windows.
