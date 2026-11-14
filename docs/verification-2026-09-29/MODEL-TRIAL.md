# English speech-model trial — 2026-09-29

User authorized a newer local speech model and confirmed English-only is fine
for the trial. Selected **Parakeet Unified English 0.6B INT8** as the practical
candidate to try alongside existing Parakeet TDT v3. This is not evidence of a
universal winner or an established improvement on the user's voice.

## Why this candidate

- [NVIDIA Parakeet Unified](https://huggingface.co/nvidia/parakeet-unified-en-0.6b)
  was released April 7, 2026. It supports English, punctuation, offline and
  buffered streaming recognition. NVIDIA reports stronger aggregate benchmark
  accuracy than its previous transducer models. The current app decodes buffered
  segments with the offline graph; it does not implement NVIDIA's subsecond
  streaming configuration or promise its advertised minimum latency.
- A [community INT8 ONNX export](https://huggingface.co/eschmidbauer/parakeet-unified-en-0.6b-onnx)
  works with the existing onnx-asr 0.12 runtime. About 664 MB download and 1.43 GiB
  peak process RSS in this test fit this CPU-only laptop. No second language
  model or recognition service is needed. Installer pins revision and SHA-256
  hashes and executes no remote Python code.
- [Nemotron English](https://huggingface.co/nvidia/nemotron-speech-streaming-en-0.6b)
  and [Nemotron 3.5 multilingual](https://huggingface.co/nvidia/nemotron-3.5-asr-streaming-0.6b)
  were also installed and measured through NVIDIA's
  [NeMo-Speech.cpp v0.1.0](https://github.com/NVIDIA/NeMo-Speech.cpp/releases/tag/v0.1.0)
  CPU runtime, Q8 weights, automatic punctuation and maximum right context.
  They did not outperform the old model on this small test. This tests their
  completed-segment recognition in this app's use case, not the best possible
  implementation of their cache-aware streaming architectures.
- [Qwen3-ASR](https://github.com/QwenLM/Qwen3-ASR) and
  [Cohere Transcribe](https://cohere.com/blog/transcribe) are alternatives with
  promising published results. Their generative/heavier deployment paths were
  not benchmarked here; there is no measured CPU advantage justifying replacing
  the working lightweight runtime in this trial.

## Same-audio measurements

Ryzen 7 5700U, CPU only, warm model, four inference threads, each test in a
separate process capped at 3 GiB RAM / no swap / 400% CPU. Six public LibriSpeech
clips: 71.465 seconds, 174 words, one reader. Three generated prompt fixtures:
66.429 seconds, 147 words. One second of silence. No private microphone audio
or transcripts were sent to any service.

| Model | Public clip word errors | Decode time | Generated prompt word errors | Decode time | Peak RSS MiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| Existing Parakeet v3 INT8 | 4 / 174 | 11.280 s | 3 / 147 | 8.877 s | 1373.4 |
| Parakeet Unified INT8 | 5 / 174 | 15.264 s | 2 / 147 | 12.075 s | 1463.3 |
| Nemotron English Q8 | 9 / 174 | 16.959 s | 2 / 147 | 16.180 s | 1118.7 |
| Nemotron 3.5 Q8 | 13 / 174 | 28.701 s | 17 / 147 | 27.078 s | 1179.0 |

All returned empty text for silence. Unified's two synthetic errors are British
versus American spelling (colour/color, behaviour/behavior). Word comparison
ignores case and punctuation, but counts spelling and word-form differences.
On natural speech Unified is not better than baseline in this tiny sample.
It is roughly 35% slower in total decoding here, but still faster than speech.
These are whole-clip recognition times, not extra waiting after the hotkey.
Synthetic voices and one audiobook reader cannot establish the user's accuracy.
See the four adjacent JSON files for references, output and individual timings.

## App integration and checks

`speech_model` is persisted and passed explicitly to the existing separate
worker. Default remains `parakeet` for other installations. `parakeet-unified`
loads local assets and errors explicitly if unavailable. Original INT8/fp32
fallback is retained only for baseline. No change to recording segmentation,
paste, dictionary, cancellation, history or shortcuts. Cleanup/light_edit stay
false. Experimental native Nemotron adapter is benchmark-only under tools/.

Ten unit/regression scripts pass, including seven new checks for persisted
selection/rollback, missing/partial assets, correct local loader and no hidden
fallback, original fp32 fallback, worker failure, checksum failure preserving
existing assets, and Unicode vocabulary conversion.

Real worker/session test passed for Unified: short and long utterances retained
the ending, a hard-boundary 1.6-second tail retained all three repeated phrases,
and recognition completed a chunk while feeding at microphone speed. The
15.65-second streaming fixture finished remaining recognition **1.954 seconds
after stop**, versus **1.463 seconds** for v3 on the same generated streaming
fixture. Both passed all ending checks. This measures text readiness, not actual clipboard insertion or
human microphone accuracy. See unified-streaming.txt. It is not a latency SLA.

Live build **61332bbb2cd6** was independently verified ready and idle after
restart: model `nvidia/parakeet-unified-en-0.6b`, editor disabled, cleanup=false,
light_edit=false. Main PID 317198, worker 317233. Original Mic1 environment and
launcher are retained. Awaiting user microphone trial.

## Reproduction and rollback

Use the existing app Python and setup steps in [Linux docs](../LINUX.md#speech-model-trial).
`tools/prepare_speech_benchmark.py` downloads the six public fixtures via the
Hugging Face datasets API and converts them to 16 kHz PCM with ffmpeg.
`tests/benchmark_speech_models.py --model parakeet` and `--model parakeet-unified`
run the same clips. Optional Nemotron benchmark assets can be prepared with
`tools/setup_speech_model.py --model nemotron-en` or `--model nemotron-3.5`.
Each model runs separately; on this workstation use:

```sh
systemd-run --user --scope --quiet --collect --expand-environment=no \
  -p MemoryMax=3G -p MemorySwapMax=0 -p CPUQuota=400% \
  /usr/bin/python3 tests/benchmark_speech_models.py --model parakeet-unified
```

The end-to-end worker fixture is `tests/smoke_voice.py --model parakeet-unified`,
under the same bounds. It never opens the microphone or pastes. Unit checks:
run each `tests/test_*.py` with the app Python. Windows/package validation has
not been performed; no release has been published.

Rollback: quit while idle, set `speech_model` to `parakeet` with AppStore, then
relaunch with the existing environment. Original v3 weights remain cached.
Do not enable cleanup or light_edit as part of switching speech models.

## User reading test

Read naturally, without speaking the punctuation:

> Please review the settings page before changing anything. Keep the existing
> keyboard shortcuts and do not deploy the application. Change the recording
> pill to blue. No, sorry, make that red instead. Set the timeout to forty-two
> seconds, but leave the retry limit at three. The microphone should keep working
> while I speak. If a test fails, explain the cause before editing another file.
> Preserve every instruction, especially these final words.

Compare the returned text with this reference for dropped/changed words,
negation, numbers, final words and punctuation. Both the blue request and red
correction should remain: this is transcription, not instruction rewriting.
Then try a spontaneous coding prompt. Old chat text can reveal recurring
problems qualitatively, but without its source audio/intended wording it cannot
give a fair numerical comparison. A controlled comparison uses the same audio
through both models, or less precisely repeated readings of the same passage.
