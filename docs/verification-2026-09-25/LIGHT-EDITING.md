# Local light editing

User feedback: conservative cleanup was still essentially verbatim. The user
explicitly wants light editing of spoken AI prompts: remove hesitation/stutters,
repair phrasing and resolve explicit corrections, while retaining their thoughts.
This supersedes the earlier choice to avoid a language-model editing step.

Acceptance:
- A local editor produces a clean version of the supplied kind of example,
  including resolving an explicit colour correction, without answering the prompt.
- Instructions, numbers, named entities, negations and quoted/code literals are
  retained. Original transcripts remain recoverable in local history.
- Failure, timeout, excessive input or rejected output falls back to the existing
  transcript; cancellation never pastes a late result.
- Existing capsule, hotkeys, local-only operation and separate ASR worker remain.
- Measure real editing quality and latency on this laptop; pass relevant tests,
  then restart the idle app and verify the enabled editor is available.

Ownership: a separate prompt_editor module owns the model process, local request,
deadline and output checks. dictation's finalization calls it after recognition;
app_store owns the opt-in setting. No generative text work runs in the UI thread.
Runtime/model files remain ignored local assets. Default remains off on other
installations until their editor assets are installed. Disabling the setting
restores existing cleanup. No cloud requests carry transcripts.

Implemented: Qwen3.5-2B Q4_K_M with pinned llama.cpp b11146, an owned warm
process, authenticated loopback requests, immutable literal placeholders, output
checks, a 20-second deadline, cancellation and original-text fallback. History is
written before editing starts; only its displayed text is updated on completion.

The first model prompts did not consistently resolve corrections or preserve
literal spacing. Literal placeholders and stronger examples fixed the evaluated
cases. Explicit correction-target checks also reject keeping the wrong choice.
These are conservative checks, not a guarantee of equivalent meaning. Numeric
corrections that remove a value intentionally fall back rather than guessing.

Nine invented English/German cases were evaluated on the real model, including
literal code/paths, names, questions, hedging, explicit corrections, and preserving
German "um acht". Final accepted edits took about 2.7–6.6 seconds; the two guarded
fallbacks are described below.

The user's supplied example was checked locally through `_finish_take`, with a
fake ASR response and stubbed paste, isolated history, and the real editor.
After a further prompt adjustment it removed hesitation/stutters and retained
only the final colour choice. Original text was preserved and paste was called
exactly once. This took 11.651s after recognition; no microphone or real clipboard
was used. Raw conversation text is not copied into this report.

All eight regression scripts passed, including nine editor test methods and 33
reliability cases. Unit checks cover cancellation, HTTP failure, truncation,
missing assets, input limits, process ownership, rejected edits, raw-history
retention before inference, and fallback even for an unexpected editor exception.
The existing ASR engine/boundary code is unchanged from the earlier verified run.

The initial download exhausted the nearly full root filesystem; its incomplete
file was removed immediately. Assets now live under
`/home/tristan/data/parakeet-dictation/editor`, selected after checking free space.
Installer verifies SHA-256, checks available space and removes incomplete files.
`.local-editor/runtime.json` is the ignored pointer; no global runtime or service
was installed. Sources: https://github.com/ggml-org/llama.cpp/releases/tag/b11146
and https://huggingface.co/unsloth/Qwen3.5-2B-GGUF (derived from Qwen/Qwen3.5-2B).
The pinned URLs and hashes are in tools/setup_prompt_editor.py.

Pre-change source/settings copies: /tmp/parakeet-light-edit-baseline-20260925.
Final-prompt evaluation retained the successful colour, date, literal, German and
question cases. It attempted to remove "not the font size" in the hedged-request
fixture; the negation check rejected that result and kept the complete original.
The smoke fixture now explicitly checks that observed fallback, not successful
polishing. Final evaluation: seven accepted edits/unchanged clear requests and
two guarded fallbacks (the adversarial instruction and the hedged constraint).
This limitation is retained as a regression case rather than hidden by weakening
the negation check. The user's actual example passed separately as described above.

Final fallback-focused check passed: the rejected hedged request retained every
word, including the negative constraint. Syntax/compilation and whitespace checks
passed. The final diff was reviewed against the pre-change copies.

Enabled `light_edit` atomically in local settings, preserving other preferences.
Restarted only after confirming the app was idle, reusing its executable, working
directory and environment. Build 0b4dd55b36c6 is running as PID 114631 with ASR
worker 114724. Status confirmed model_ready=true, light_edit=true, editor=ready,
cleanup=true, recording=false, busy=false. Both models are warm. Autostart and
shortcuts are unchanged, so future launches also load the enabled editor.

Status: implemented, verified and running. Next: normal-voice user testing with
the existing hotkey. Expected extra wait is visible as "Polishing your wording".
No commit/push/release or cloud transcript upload was performed. Temporary scripts
containing the supplied example were removed after testing; raw live history is
retained by the application's existing recovery design.
