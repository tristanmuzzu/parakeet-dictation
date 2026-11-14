# Prompt dictation improvement

The user authorized improvements for speaking prompts to AI models, preserving
the existing local capsule and automatic paste workflow.

Finish conditions:
- Enable conservative filler cleanup while preserving prompt meaning, literal
  identifiers, numbers, negations, intentional repetitions and quoted text.
- Avoid cutting words at the chunk deadline where
  a nearby short pause is available; retain background transcription.
- Pass regression checks and cached-model speech checks, comparing the previous
  chunk settings with the proposed settings on generated public test prompts.
- Load the verified build in the existing app when idle and verify readiness.
  Natural-voice accuracy remains for the user's test; generated speech is not
  proof of an improvement on their voice.

Keep Parakeet v3 unless a measured alternative justifies replacing it. Since the
destination is an AI model, faithful instructions and low latency take priority
over an additional generative rewrite of the prompt.

Baseline: build 030af24e4667, Parakeet v3 INT8, onnx-asr 0.12.0, system Python
3.14; cleanup false. Launch is the GNOME autostart scope, not the historical
native service. Existing uncommitted Linux UI/reliability work predates this task.
Pre-edit copies of dictation.py, app_store.py, settings.json and smoke_voice.py
are in /tmp/parakeet-prompt-baseline-20260925.

The first comparison tested a six-second speech minimum against the existing
three seconds. It introduced a word error on the context fixture ("cause" became
"clause"); the change was rejected. The three-second minimum and existing short
tail context repair remain. The candidate now changes only the deadline rule:
in the last four seconds of a chunk, accept a 180 ms pause before a forced cut.

The narrower candidate passed all seven regression scripts (29 reliability
cases). The generated-prompt comparison passed:

| Fixture | Audio | Previous word errors | Current word errors | Previous / current processing |
| --- | --- | --- | --- | --- |
| Instructions | 18.984s | 2 | 2 | 3.267s / 3.032s |
| Context | 17.270s | 0 | 0 | 3.223s / 2.908s |
| Deadline | 30.175s | 3 | 0 | 3.885s / 3.858s |

The first fixture's errors are US/UK spelling differences (color/colour and
behavior/behaviour), counted literally. The deadline fixture previously produced
"replace the report. Place the names"; the candidate preserved "replace the
names". These are generated test sentences, not personal recordings. Batch
processing times are single-run observations, not stop-to-paste measurements or
a claim of a general speed improvement.

The comparison used system Python and the cached INT8 model in a systemd scope
with MemoryMax=3G, MemorySwapMax=0, CPUQuota=400%. No live app was stopped for
these tests, and test workers were closed afterward.

The existing `tests/smoke_voice.py` also passed: short and repeated takes,
hard-boundary 1.6-second ending, and microphone-speed streaming. One chunk
completed before stop; the remaining stop-to-text time was 1.326s on that
15.65-second generated take. This does not measure clipboard insertion latency.

Cleanup tests additionally cover quoted literals, unclosed code fences,
identifiers/paths/flags/URLs, uppercase abbreviations, numbers, negations,
intentional repetition, line breaks, and original-text retention in history.
Compilation, syntax and diff whitespace checks passed. The final diff was
reviewed against the pre-task copy so earlier uncommitted work was preserved.

The app was idle before restart. Its existing executable, working directory and
environment (including Mic1) were reused; autostart and shortcuts were untouched.
Status confirmed build b9125a54751b, Parakeet v3, cleanup=true, model_ready=true,
recording=false, busy=false, PID 84105 / worker 84144. No microphone recording or
paste was triggered during verification. No commit, push or release was made.

Status: implemented, verified and running. Next: the user's natural-voice test.
If a phrase is wrong, compare the local raw and cleaned history before attributing
it to recognition or cleanup. Disabling cleanup requires setting it false and
restarting while idle; the chunk policy can be compared with boundary_window=0
using the generated-prompt check. Pre-task copies remain at the path above.
