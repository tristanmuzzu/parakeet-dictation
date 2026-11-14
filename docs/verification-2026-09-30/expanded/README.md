# Expanded local speech comparison — 2026-09-30

Status: comparison complete; Cohere Transcribe Q8 Vulkan is active for the
English user trial. Original Parakeet remains cached.
Goal: improve recognition without restoring the long wait experienced with the
Qwen CPU trial. A local comparison establishes a practical candidate, not a
universal best model or guaranteed accuracy on this user's microphone.

## Conditions

Ryzen 7 5700U; original ONNX INT8 runtime versus pinned transcribe.cpp 0.2.4
(commit 4807eda), Q8 and selected Q4 weights. Four inference threads and a 400%
CPU quota, 4500 MiB process/cgroup memory ceiling, no swapping for benchmark
jobs. One inference job at a time; ordinary desktop and live dictation continue.
Some first-pass CPU runs overlapped asset downloads; repeat finalist timings
without downloads. No private microphone recording, cloud inference or changes
to live recognition settings during comparison.

Host Vulkan exposes AMD Radeon Graphics (RADV RENOIR). The sandbox exposes only
software Vulkan; tests explicitly request the hardware backend on the host.
GPU process RSS excludes driver/shared GPU allocations and is **not** total
model memory. Missing display information in vulkaninfo was a surface-query
issue: unsetting DISPLAY and checking on the host verified hardware access.

36 public LibriSpeech clips, eight speakers, 744 reference words, 291.025 seconds:
six prior reference clips, plus five clips at offsets 0/500/1000 in each of the
clean and other test sets. This is still a small audiobook sample, not a
conversational speech benchmark. Generated instruction fixtures add negation,
long clauses, endings and German. Same waveform for every configuration.
English-only models skip German. Cohere requires an explicit language hint;
Nemotron uses en-US/de-DE. Those conditions must remain visible in any verdict.

Word-error counts ignore case/punctuation but count spelling and segmentation
(e.g. Mr/Mister, neo platonists/neoplatonists). Preserve raw counts and inspect
meaning separately. Plain lowercase output is not a punctuation pass. Silence
and low-amplitude seeded noise are included, even though the app's audio gate
normally excludes them. Do not hide raw hallucinations by deleting words.

Native streaming feeds 160ms blocks according to their audio availability.
Stop-to-text includes accumulated processing backlog; it does not reset the
clock after the last expensive feed. Buffered streaming uses the existing
AsrSession, serial model requests, 2048-sample input blocks and its existing
ending repair. The generated fixture for these expanded checks is 16.796s;
compare with expanded baseline, not the older 15.65s fixture. Text readiness
is not proof of delivery into a live application's text field.

## Recognition results

All rows below use the same 36 natural English clips, 744 reference words and
291.025 seconds of audio. Times exclude model loading. Lower raw word errors
are better, but these numbers include harmless formatting differences.

| Configuration | Raw word errors | Total decode time |
|---|---:|---:|
| Original Parakeet v3 ONNX INT8 CPU | 24 | 43.455 s |
| Granite 5.0 TurboCTC Q8 CPU / Vulkan | 27 / 27 | 47.204 / 19.961 s |
| Moonshine medium Q8 CPU / Vulkan | 26 / 26 | 74.605 / 45.728 s |
| Cohere Transcribe Q8 CPU / Vulkan | 14 / 14 | 141.813 / 62.163 s |
| Cohere Transcribe Q4 Vulkan | 15 | 46.251 s |
| Qwen3-ASR 1.7B Q4 Vulkan | 24 | 102.533 s |
| Whisper large-v3-turbo Q8 Vulkan | 29 | 178.552 s |

Cohere Q4's one additional error versus Q8 was Mr/Mister formatting. Manual
inspection of the original-v3/Q4 differences found actual corrections too:
“has suffered” → “had suffered”, added “an England” → “England”, “faults” →
“forts”, and removal of an invented “said”. Neither model is uniformly better:
Cohere also introduced a name-spelling error. Case and punctuation were not
scored; some Cohere passages have weak capitalization. Do not translate the
raw-count reduction into a claimed percentage improvement in real dictation.

A smaller six-clip screen (174 words, 71.465 seconds) covered the remaining
runtime/streaming routes. Baseline on these six clips: 4 errors, 15.145 seconds.
Native Parakeet v3 Q8 had 5 errors (CPU 11.237 s / Vulkan 5.303 s). Native Qwen
Q8 had 10 / 7 errors (CPU 65.473 s / Vulkan 31.688 s). Nemotron 3.5 cached
streaming had 8 errors (CPU 22.955 s / Vulkan 21.544 s). Unified cached streaming
had 8 errors (CPU 47.588 s / Vulkan 26.770 s). These short screens did not
establish an accuracy upgrade; do not compare their counts with the 744-word
column above.

## Failed or unsuitable routes

- Moonshine's default partial decoding repeats the decoder from the beginning
  every 240 ms in this runtime. Paced 16.796-second audio accumulated 72.472 s
  CPU / 36.000 s Vulkan of post-stop work. A 2000 ms decode interval reduced
  that to 25.481 / 3.635 s, but accuracy still did not beat baseline.
- Nemotron cached streaming finalized quickly (0.413 s CPU / 0.476 s Vulkan),
  but had substantial synthetic instruction errors and 36/75 English/German
  challenge errors. The German number/correction prompt was empty. Offline
  Vulkan diagnosis reproduced the 36/75 result, so cached streaming alone does
  not explain it. The cause within this conversion/runtime remains unresolved;
  this is not proof the upstream model cannot recognize German.
- Unified cached streaming finalized in 1.671 s CPU / 1.168 s Vulkan, but the
  screened natural audio did not beat baseline. The test used its default
  5.6 s left / 1.04 s chunk / 1.04 s right context.
- Qwen and Whisper remained slower without an overall natural-English accuracy
  gain in these configurations. Their earlier CPU results do not imply GPU
  acceleration is unavailable; it was separately exercised here.
- Raw silence/noise elicited “Thank you” from Cohere, “thank”/“thank you” from
  Granite, “Okay”/“Yeah” from native Qwen, and “you”/punctuation from Whisper.
  Original Parakeet, Unified, Nemotron and Moonshine returned empty results.
  The application audio gate normally rejects these inputs; noisy real rooms
  still need a user trial. No output blacklist was introduced.

## Finalist verification

The repeated comparison trims final silence to 100 ms, keeping all nonzero
speech samples. This avoids presenting time spent in a trailing artificial
pause as zero-cost finalization. Short/long/short rounds are interleaved by
model, with no model downloads or other benchmark inference running.

| Configuration | Short take, 15.880 s (two runs) | Long take, 29.259 s |
|---|---:|---:|
| Original Parakeet v3 CPU | 1.023 / 0.930 s | 1.132 s |
| Cohere Q4 Vulkan | 1.197 / 1.145 s | 1.182 s |
| Cohere Q8 Vulkan | 1.152 / 1.215 s | 1.446 s |

These are stop-to-text times, not clipboard/paste measurements. Every run
completed at least one chunk before stop, reported no recognition error and
retained the final words. Q4 adds roughly 0.05–0.22 s on these fixtures versus
baseline, substantially less than the earlier slow CPU trial. Both baseline
and Cohere stumble around a phrase crossing a chunk boundary in the long test;
keeping the ending does not mean perfect transcription of every word.

In the generated critical-instruction checks, both preserve negations, the
42→24 correction, three retries and final words. Numeric word-error differences
are formatting (digits versus spelled-out numbers). Parakeet changes “backup”
to “markup”; Cohere correctly transcribes the complete technical instruction.

The real separate-worker baseline passed. Cohere Q4 **failed** the hard-boundary
repeated-sentence check: only one of three uttered repetitions remained. Direct
ASR diagnosis found Q4's 20.381-second prefix already omitted the earlier two
repetitions; the existing tail merger then extended that incomplete text. Q8
preserved all three repetitions on exactly the same input. Full 21.981-second
Q4 input also worked. This is a boundary-sensitive recognition error in this Q4
configuration, not a transport, authentication or authorization problem. The
assertion was not weakened. See `cohere-q4-worker-FAILED.log` and
`cohere-repetition-diagnosis.jsonl`.

The prepared profile now uses Q8. Its actual separate-worker regression passed
short and long takes, the strict three-repetition hard-boundary case, and audio
fed at microphone speed. On the same 15.65-second fixture, stop-to-text was
**1.038 s for Cohere Q8 versus 0.961 s for original Parakeet**. The deliberately
queued hard-boundary case took 3.194 versus 3.000 s. Both completed a chunk while
speech was still being fed. These exercise the real worker/pipes/session but
never open the microphone or paste into another application. Logs:
`cohere-transcribe-en-worker.log` and `parakeet-worker.log`.

Cohere Q8 is the selected candidate: strongest measured word accuracy among
these local configurations, with a small observed finalization overhead and
without Q4's observed repetition loss. This is an English-only profile despite
the upstream model's multilingual capabilities. Personal voice quality and
actual delivery latency still need the user's next live trial.

## Activation and regression status

All 13 `tests/test_*.py` scripts passed with the app's `/usr/bin/python3`;
`regression.json` and `regression.log` preserve outcomes. Compile checks and
`git diff --check` passed. The selected backend's tests cover missing assets,
rejected CPU fallback, invalid audio, incomplete native output, cleanup on
failure, exact transcript preservation and immutable runtime reuse.

The idle app was restarted with its original command/environment. Old main
and owned workers exited first. Mic1, keyboard shortcuts, dictionary, clipboard,
history and all preferences except speech_model were retained. Independent
command-channel status confirmed ready on Cohere Q8, build `c1026bfb3f55`, main
PID 168840 / worker 168879, cleanup and light_edit false, editor disabled.
See `live-status.json`. No deployment, private audio recording or cloud speech
service was involved. Microphone capture and actual paste with this candidate
remain for the user's next dictation; readiness is not a claim of that live test.

## Reproducibility and evidence

- `assets.json`: immutable model revisions, SHA-256 hashes, sizes and runtime pin.
- `*.jsonl`: exact public/generated references, hypotheses, timings and errors.
- `*.stderr`: runtime diagnostics and any failures.
- `tests/benchmark_expanded_speech.py`: isolated model/streaming test harness.
- Public fixtures remain ignored under `.local-speech/benchmark/`.

Model weights and runtime are installed on the data partition; no disk cleanup
was needed. The source/default Parakeet cache and personal dictionary are retained.

Public German fixture APIs for google/fleurs and facebook/voxpopuli returned
HTTP 500. The attempted TED dataset endpoint returned HTTP 404. These are dataset
service/configuration failures, not authentication or authorization failures.
German accuracy evidence is therefore synthetic plus earlier qualitative user
feedback; it is not a scored natural-German comparison.

## Sources

- [IBM Granite 5.0 TurboCTC](https://huggingface.co/ibm-granite/granite-speech-5.0-470m-turboctc)
- [Moonshine Streaming medium](https://huggingface.co/moonshine-ai/moonshine-streaming-medium)
- [Cohere Transcribe](https://huggingface.co/CohereLabs/cohere-transcribe-03-2026)
- [Qwen3-ASR](https://github.com/QwenLM/Qwen3-ASR)
- [NVIDIA Unified](https://huggingface.co/nvidia/parakeet-unified-en-0.6b)
- [NVIDIA Nemotron 3.5](https://huggingface.co/nvidia/nemotron-3.5-asr-streaming-0.6b)
- [Pinned native runtime](https://github.com/handy-computer/transcribe.cpp/releases/tag/v0.2.4)
