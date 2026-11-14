# Codex paste and final-word investigation — 7 September 2026

This follow-up supersedes earlier claims that standalone GTK paste trials covered
the user's actual Codex prompt field. The capsule-only workflow remains the scope.

## Reported takes

At 17:29, a 69.2-second recording ended with a 20-second chunk followed by a
1.6-second chunk that returned zero characters. The short-tail context rule only
covered tails below one second, so this ending was silently omitted. The saved
raw text already contained the reported wrong final word. There is no saved audio
for that take; the exact missing speech cannot be reconstructed from the log.

At 17:30, the 64.2-second take spent 6.8 seconds decoding its final 8.9-second
chunk; total stop-to-dispatch was 7.6 seconds. Both takes were marked dispatched
in history. The old timing log misleadingly called that inserted, without proof
that the destination received it. That log now preserves the actual delivery state.

The live worker had approximately 226 MB swapped out. The workstation also
showed variable CPU pressure and a 92°C thermal-zone reading during testing.
These observations can explain variable timings but do not isolate a single
cause for every slow take. No unrelated processes or power settings were changed.

## Clipboard experiments in the actual Codex prompt field

Tests used temporary unsent text and restored the original draft, clipboard and
focused window. No message was submitted. Automatic approval review rejected an
earlier wrapper lacking explicit restoration; the corrected wrapper completed
restoration in finally, including on failures.

- A direct backend paste while the capsule was visible failed twice; a direct
  paste with no capsule succeeded. This initially suggested an overlay-only issue.
- The full finishing/GTK handoff fixture still failed after hiding the capsule.
  Longer settling, window activation and a different key-injection experiment did
  not establish a fix. Those speculative changes were not adopted.
- Keeping clipboard ownership on the GTK/XWayland connection succeeded in the
  otherwise equivalent full fixture. Timing also mattered: publishing immediately
  on hide failed, while publishing on the GUI thread after the unmap settled passed.
- Final production sequence: hide capsule → 80 ms GUI handoff → GTK clipboard
  set/store → existing modifier wait and one Ctrl+V. The backend is told clipboard
  ownership is already established, so it does not overwrite it with wl-copy.
- Two consecutive final-source fixture runs passed exact Codex readback, with the
  capsule hidden and history marked dispatched. No insertion confirmation screen,
  focus-stealing destination activation, automatic second paste or Enter was added.

The fixture is tests/native_delivery_fixture.py. It uses actual finishing, GTK,
clipboard and key delivery with stubbed ASR. Real inference is tested separately.
It is not evidence of a live microphone-to-ASR-to-Codex take in a single trial.

## Ending recovery

Final tails below three seconds now get preceding context. The initial decode
uses the preceding four seconds, instead of re-encoding an entire twenty-second
chunk. Three exact words must uniquely align near the old ending before replacing
that ending. Ambiguous/repeated/mismatching text falls back to the complete prior
chunk plus tail. This avoids guessed joins and duplicate context text.

The real-model smoke test forced a hard boundary leaving a 1.6-second tail.
All three repeated sentences and all three occurrences of the ending survived.
The test's queued 20.4-second chunk took 8.8 seconds under that load; the contextual
5.6-second decode took 2.7 seconds. Total batch finalization was 11.493 seconds,
which includes both queued jobs and is not a fast-stop claim. A separate 15.65-second
microphone-speed stream completed one chunk before stop, then finished in 2.827 s.
VOICE_SMOKE_OK. Generated speech cannot prove the original missing words recovered.

Comparing thread pools under changing workstation load did not support switching
the default again: two-thread short trials were 2.246/2.002 s; subsequent four-thread
trials were 1.244/1.154 s. Four non-spinning threads remain. The live service was
restarted with MemorySwapMax=0 and MemoryLow=1200M; final MemorySwapCurrent was zero.
These are runtime service properties. The existing direct-Python login entry is
unchanged, so these service-specific memory controls do not persist through logout.

## Verification and handover

All seven regression scripts passed; test_reliability.py now has 27 checks,
including the reported tail length, bounded context, ambiguous anchors, ordered
GUI clipboard handoff, and no wl-copy overwrite of the native clipboard. Python
compilation and git diff whitespace checks passed. Cancel invalidates a scheduled
clipboard publication. Stop logs now include buffered capture delay and separate
recognition timing for the next real-world report.

Final running build 030af24e4667, PID 1403711 / worker 1403776 matched source and
reported model_ready=true, recording=false, busy=false. Actual microphone opening
and cancellation passed after restart; capsule hidden, no callback errors observed.
No second real dictation instance or test worker remained. No commit/push/release.
