# Editing during speech — 2026-09-25

## Request and finish condition

The user reported unchanged wording despite waiting for the polishing phase and
asked for editing during speech. Finish condition: ASR schedules editing before
stop, final delivery reuses valid completed work with at most 1.5 seconds of
additional editor wait, revised endings/cancellation cannot publish stale work,
and the idle native application runs the changed source with both models ready.

## Cause and change

The reported take logged a 20.041-second editor timeout, followed by the original
437-character transcript. Its total stop-to-delivery time was 23.1 seconds;
2.747 seconds were final recognition. Timeout fallback explains both the long
wait and unchanged wording. No audio recording was retained for replay.

Qwen3.5-2B remains the separate local editor; Parakeet remains the speech model.
`LiveEdit` runs off the ASR consumer and GUI threads. ASR submits normalized text
snapshots, keeping one active request and replacing pending snapshots with the
latest version. Stop waits at most 1.5 seconds after final recognition, then
interrupts unfinished editing. A completed full edit wins; otherwise a matching,
sentence-complete edited prefix can be joined to the exact remaining original.
Unfinished generated text is never used. Revised ASR text invalidates mismatched
prefixes, and protected literals cannot straddle a reused boundary.

Raw history is saved before final selection and paste; speculative editing starts
earlier. Existing semantic guards, continuous-mode bypass, incomplete-take
handling, native clipboard delivery, hotkeys and microphone remain in place.
An optional scheduling failure cannot mark successful ASR as failed.

## Evidence

- Nine `tests/test_*.py` scripts passed. Editor transport/guard tests remain
  unchanged; six new streaming tests cover early work, coalescing, bounded wait,
  raw tail retention, revised endings, open quotes, failures and cancellation.
  Reliability now has 35 cases, including actual ASR-to-editor scheduling before
  finalization and exactly one paste with original history preserved.
- `tests/smoke_live_edit.py` passed with the real warm local model in a scope
  limited to 3 GiB RAM, no swap and four CPU cores. Same invented 408-character
  prompt and model in both modes; five snapshots eight seconds apart, final
  snapshot available only at stop. Post-stop-only editing took **14.732 s**.
  Background editing added **1.500 s** at stop and returned an accepted edited
  prefix plus the complete original tail. Stutters were removed; questions,
  negative constraints and the final instruction remained.
- Completed background snapshots: 68 chars / 2.700 s, 137 chars / 5.038 s,
  228 chars / 7.437 s. Later generation was interrupted at the final deadline.
  The final spoken colour correction remained in its original wording, rather
  than being silently omitted. This is partial polishing, not a claim of full
  editing at zero latency.
- This comparison isolates editor latency with timed text snapshots. It does not
  measure simultaneous live ASR/editor CPU contention or human speech accuracy.
  Existing speech inference and segmentation algorithms were not changed.
- Running result: build e5410269409a, main PID 130751 / ASR worker 130806,
  independently queried after the restart launcher exited. Both models ready,
  idle, cleanup/light_edit enabled. Original Mic1 environment preserved.
- Task diff reviewed against `/tmp/parakeet-streaming-baseline-20260925`;
  `git diff --check` passed. No commit, push, hotkey reinstall or cloud service.

## Limits and recovery

The last part may remain unpolished, especially for a short take or an ASR tail
revision. A model rejection can also retain the original. Large prompts remain
bounded by the existing per-request input limits; full snapshots cost more CPU
as a recording grows. Final ASR and clipboard timing are outside the 1.5-second
editor wait. Natural-voice testing is the next quality/latency check.

Disable `light_edit` and restart while idle for transcription-only behavior.
The task baseline in `/tmp/parakeet-streaming-baseline-20260925` preserves the
previous two source files for comparison; do not overwrite subsequent work.

## User preference adjustment: seven-second final wait

After another short take fell back at the 1.5-second cutoff, the user explicitly
preferred allowing seven to ten seconds for a completed edit. `STOP_WAIT` is now
7.0 seconds after final recognition. Background scheduling is unchanged, and a
completed final edit returns immediately rather than waiting the full allowance.
The earlier measurements above describe the initial setting only.

The live-edit, editor and reliability regression scripts pass. A controlled
fake-editor completion at 2.001 seconds was accepted using the default wait,
confirming it is no longer interrupted at the old 1.5-second cutoff. This is a
wait-policy check, not a new model-speed or quality benchmark.

Activated and independently verified build f3e9d79828ad, PID 148173 / ASR worker
148271, idle with both models ready and light editing enabled.
