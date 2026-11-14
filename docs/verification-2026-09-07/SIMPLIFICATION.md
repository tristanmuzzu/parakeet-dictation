# Capsule-only correction — 7 September 2026

Supersedes the earlier panel/recovery workflow. User reported severe latency and
unwanted extra UI. Selling is out of scope. The interface is recording → finishing
→ hidden after one paste dispatch, with clipboard retained for manual Ctrl+V.
Panels and tray were removed, and normal delivery no longer performs accessibility
queries. Genuine recognition errors briefly use the existing capsule.

## Measured cause and fix

Actual prior runtime log: a 4.2-second recording took 21.7 seconds from stop to
delivery, after a ten-minute idle unload; reload and warmup consumed 17.5 seconds.
The live app had also inherited a two-CPU test quota from the previous handover.

Controlled cached int8 model experiment on this Ryzen 7 5700U workstation used
identical generated audio, a 2 GB memory limit, no swap and a 100-second deadline.
Each profile loaded a fresh model and warmed it on five seconds of silence.

| Configuration | 7.33 s speech, trial 1 | Trial 2 | 21.98 s speech |
|---|---:|---:|---:|
| Default ONNX pools, 200% CPU ceiling | 13.402 s | 14.700 s | 37.499 s |
| Default ONNX pools, 800% CPU ceiling | 5.714 s | 5.301 s | 12.415 s |
| Four threads, no spinning, 800% ceiling | 1.374 s | 1.272 s | 4.433 s |

All speech outputs retained the final words. The first comparison isolates the
quota; the second isolates inference thread settings. Host contention can affect
absolute timings. Linux now uses the last configuration and keeps the model warm
by default; Windows inference settings remain unchanged. The live service has an
800% ceiling, 2500 MB memory limit and 256 MB swap allowance.

The real worker/session smoke test then fed 15.65 seconds of generated speech at
microphone speed. One chunk finished while recording; remaining work finished
1.446 seconds after stop. Final words were retained. Short and long fixtures also
passed; VOICE_SMOKE_OK. This measures recognition, not microphone-to-paste latency.

Shortcut client startup previously measured 0.375 / 0.297 / 0.282 seconds. Exiting
before application/NumPy imports reduced it to 0.114 / 0.122 / 0.126 seconds.

## Verification

- Seven regression scripts passed; reliability suite now contains 22 checks.
  New cases prove background work completes before stop, normal paste avoids
  accessibility, and both success and uncertainty hide the capsule.
- Native fixture on the private GNOME desktop rendered the capsule without taking
  focus, and hid on the former recovery outcome. No panel appeared. Screenshot:
  simple-capsule.png. Task-owned fixture process closed.
- Live GTK destination readback passed six consecutive automatic paste trials,
  including selected-text replacement, accented characters and final words.
  Dispatch-to-readback times were 0.317, 0.317, 0.319, 0.318, 0.321 and 0.318 s.
  Clipboard held the expected transcript. Original clipboard/focus restored and
  the disposable target/file removed.
- An initial newly-created GTK target did not show replacement at the fixed
  300 ms readback point. That target was closed before longer observation, so
  the cause is unresolved. Follow-up instrumented target confirmed Ctrl+V key
  events and polled independently for content; six repeated trials passed.
  This does not prove all intermittent paste failures are eliminated.
- Actual Ctrl+Alt+Space triggered recording through the existing GNOME extension;
  microphone capture and capsule display worked. The verification take was
  cancelled and the capsule hid. A preliminary 500 ms observation was too early
  on one trial; a bounded poll confirmed the shortcut later.
- Final Python compilation and git diff whitespace checks passed.

## Local handover

Final status: version 0.2.0-dev, build df669caca428, PID 1271218, worker 1271390;
model_ready=true, recording=false, busy=false, continuous=false. Source hash
matched; no app window was visible. Existing login entry and shortcut integration
were preserved. No remote commit, push or release was made.

Natural voice, varying microphones and arbitrary application behavior still need
ongoing use. The tests establish substantially lower measured latency and the
requested simple workflow, not universal accuracy or guaranteed paste acceptance.
