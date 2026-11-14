# Multilingual alternatives — 2026-09-30

The user reports unwanted words during extended Parakeet Unified use. Waiting
time is acceptable, but accuracy and multilingual recognition matter. They
authorized testing alternative local models and removing unsuccessful downloads.

**Trial outcome: original Parakeet v3 restored.** The user's English/German
reading retained the important negations and numeric correction, but subsequent
feedback reported recognition-to-paste waits roughly 2–4 times longer. The
PostgreSQL stumble was confirmed to be spoken, not an ASR error. No private
audio was retained, so this is qualitative feedback rather than a scored
same-audio comparison. Qwen's latency trade-off was unacceptable in daily use.
The prior controlled streaming check measured 7.154s after stop for Qwen versus
1.463s for v3. Restored v3 while idle; verified ready on build bae913fcc4aa,
main PID 92085 / worker 92131, with cleanup and light editing disabled. The old
Qwen processes exited; its assets remain installed but inactive.

**Model tested: Qwen3-ASR 1.7B Q8**, a different speech-recognition family. It is
not the previous Qwen prompt editor. No rewriting model is enabled. This is a
candidate for a personal voice trial; the tests do not show an overall accuracy
win over original Parakeet v3. The smaller Qwen model changed a significant
instruction; Whisper Turbo was much too slow in the tested CPU configuration.

## Sources and practical fit

[Qwen's official implementation](https://github.com/QwenLM/Qwen3-ASR) describes
30 languages plus 22 Chinese dialects, including English and German. Released
January 2026. We use [llama.cpp's Q8 conversion](https://huggingface.co/ggml-org/Qwen3-ASR-1.7B-GGUF)
with the pinned b11146 CPU runtime and a separate audio encoder. Both recognize
speech together as one ASR model. About 2.52 GB of model/encoder downloads; no
cloud account, GPU, new system Python or global Python-package installation.
Model/runtime source licenses remain applicable (Qwen Apache 2.0, llama.cpp MIT).

[Whisper Turbo](https://huggingface.co/openai/whisper-large-v3-turbo) is an older
alternative, tested with [faster-whisper](https://github.com/SYSTRAN/faster-whisper)
1.2.1 / CTranslate2 4.8.2, CPU INT8, four threads, beam size five, automatic
language detection, no previous-text conditioning and speech activity filtering.
This result applies to that configuration on this laptop, not all Whisper
implementations or hardware.

## Controlled comparison

Ryzen 7 5700U, CPU only. Each inference job ran separately with four CPU threads,
400% CPU quota, no swap and a 3 GiB (v3) or 4 GiB (candidates) memory limit.
Same six public English audiobook clips (174 words, one speaker); same three
generated prompts (147 words); added three synthetic English/German challenges
(75 words), silence and seeded quiet noise. Public German dataset API requests
failed, so German evidence here is synthetic, not a human-voice benchmark.

| Configuration | Audiobook errors / 174 | Prompt errors / 147 | Challenge errors / 75 | Total speech decode time / 172.96 s audio |
| --- | ---: | ---: | ---: | ---: |
| Original Parakeet v3 INT8 | 4 | 3 | 6 | 24.29 s |
| Qwen3-ASR 0.6B Q8 | 7 | 8 | 9 | 63.38 s |
| Qwen3-ASR 1.7B Q8 | 7 | 2 | 4 | 133.13 s |

These literal word-error counts ignore case/punctuation but count formatting
differences. Treating Mr/Mister, colour/color, behaviour/behavior and German
number words/identical digits as equivalent yields respectively:

| Configuration | Audiobook | Prompts | Challenges |
| --- | ---: | ---: | ---: |
| Parakeet v3 | 4 | 1 | 3 |
| Qwen 0.6B | 6 | 6 | 9 |
| Qwen 1.7B | 6 | 0 | 4 |

Do not present the smaller raw challenge count as a clear Qwen advantage: v3
correctly writes number words as digits. Both Qwen models and v3 returned empty
text for silence and quiet noise. Qwen 0.6B changed "Preserve the existing
settings" to "Remove the existing settings" in the long synthetic prompt;
1.7B retained that instruction. All models misheard the synthetic "backup"
in the harder English fixture. Artificial speech cannot establish performance
on this user's voice. Adjacent JSON files preserve each public/generated input
reference, output and timing; no private audio or conversation is included.

Qwen 1.7B aggregate process peak RSS was approximately 3542 MiB (sum of Python
client and native-server high-water marks, not a simultaneous sampling). Qwen
0.6B was 2129 MiB; v3 was 1405 MiB. The larger model is meaningfully heavier.

Whisper's first two clips took **35.011 s for 5.855 s audio** and **33.973 s for
4.815 s audio**. Both were correct apart from Mr/Mister formatting. Stopped the
owned test scope after these results: this configuration cannot keep pace with
the current dictation flow. Remaining Whisper cases were not run and no full
accuracy score is claimed. See whisper-turbo-partial.json.

## Worker and delivery checks

Qwen 1.7B passed the actual ASR-worker/session smoke test: short and long speech,
hard-boundary short-tail recovery and microphone-speed feeding. All final words
survived. Work completed during speech; remaining recognition took **7.154 s
after stop** for the 15.65-second generated fixture. The deliberately queued
hard-tail scenario took **24.285 s**. These measure text readiness, not live
clipboard insertion or a guarantee for arbitrary prompts. See qwen-streaming.txt.

Twelve regression scripts pass. New checks cover speech-only requests without
conversation history, exact instruction preservation after protocol parsing,
incomplete-output rejection, invalid input, failed HTTP cleanup, missing assets,
owned-process cleanup and the actual Linux parent-death exec wrapper. The
runtime dies even when its ASR worker is forcibly retired; it cannot remain as
an orphan loading the model. Eight selection/installer checks pass, including
persisted selection and rollback. Five benchmark-only Whisper checks pass.

The native runtime installer initially overwrote mapped runtime files when
installing a second model alongside a running first-model benchmark. It now
extracts separately and reuses an identical existing runtime without touching
its files; mismatches fail explicitly. Regression verifies unchanged inode and
modification time. Clean Qwen comparisons and worker tests passed afterward.

At the initial investigation, the dictionary had no active entries, and the twenty most recent saved
takes had identical raw/delivered text. This check found no dictionary or prompt
rewriting explanation for the reported added words; it does not prove where
every recognition error occurred.

## Setup and reproducibility

See [Linux model setup](../LINUX.md#qwen-multilingual-trial) for the selected trial
and rollback. The installer pins revisions/hashes for the runtime, decoder and
encoder. Startup verifies identity/presence/size; re-running setup verifies full
hashes. Downloads execute no remote Python code.

`tests/benchmark_speech_models.py --model qwen-asr-1.7b` runs the shared public
fixtures and generated challenges. Install public fixtures with
`tools/prepare_speech_benchmark.py`; it requires ffmpeg and the tests require
espeak-ng. Each heavy test must run separately under the resource bounds above.
Use `tests/smoke_voice.py --model qwen-asr-1.7b` for the real worker/session test.

The small Qwen benchmark uses setup_qwen_asr.py --model qwen-asr-0.6b; it is
intentionally not an active app choice. Benchmark-only Whisper can be prepared
with tools/requirements-whisper.txt and tools/setup_whisper.py. Its optional
isolated package directory must use the same Python ABI as the benchmark.
Neither runtime requires sending microphone audio to an external service.
No Windows validation, packaged release, commit or push was performed.

## Initial trial activation and cleanup (before rollback)

Build **bae913fcc4aa** was activated: main PID 66003, ASR worker 66040, owned native
speech runtime 66042. Independently verified model_ready=true and model
Qwen/Qwen3-ASR-1.7B, editor disabled, cleanup/light_edit false, idle. The original
command/environment, Mic1 and existing shortcuts were preserved. No live user
microphone/paste test has been claimed; the user supplies that next.

Removed only the rejected Qwen 0.6B model/encoder and Whisper model/isolated
Python packages from this trial, freeing 3,072,718,740 bytes. Their inactive
manifests were removed too. Kept active Qwen 1.7B, its shared runtime, original
v3 rollback, source and comparison evidence. Reinstall benchmark-only assets
with the documented tools if future testing warrants it.

## Difficult reading test

Read these as separate recordings at a natural pace; do not speak punctuation.
If you depart from the wording, identify that afterward so we do not count your
spoken correction as a model error.

English:

> Do not reset the database. The backup is complete, but the migration is not.
> Disable the preview, not the encryption. Set the timeout to forty-two seconds.
> No, make that twenty-four seconds, with three retries. Before editing another
> file, explain whether the failure comes from authentication or authorization.
> The cache should expire on Thursday, not Tuesday. Keep PostgreSQL running,
> preserve the existing keyboard shortcuts, and do not deploy anything yet.
> Please include these final five words.

German:

> Bitte lösche keine Dateien. Ändere nur die Farbe der Schaltfläche von Blau zu
> Rot. Das Zeitlimit beträgt vierundzwanzig Sekunden, nicht zweiundvierzig.
> Prüfe zuerst die Anmeldung und erkläre die Ursache, bevor du eine andere Datei
> bearbeitest. Die Anwendung darf noch nicht veröffentlicht werden.

Judge negation, numbers, corrections, technical terms, missing/added words and
the ending. The speech model should retain explicit corrections; it is not
being asked to rewrite them. Repeat the exact passage with v3 if needed; the
same audio through both models is a stronger comparison than two readings.
