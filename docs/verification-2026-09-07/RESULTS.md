# Native redesign verification — 7 September 2026

The approved concept is implemented and running locally. This is a development
build, not a published release or a claim that every intermittent defect is gone.

## Automated checks

- All seven `tests/test_*.py` scripts passed. The 19 reliability cases cover tail
  retention, session isolation, empty voiced results, bounded worker send,
  cancellation, partial-result recovery, uncertain paste without Enter,
  conservative commands/cleanup, settings/history persistence and the installer.
- Final `python3 tests/test_reliability.py`: 19 passed.
- Python compilation of the four core modules and `git diff --check`: passed.
- Installer shell syntax and the no-conflict fake-gsettings regression: passed.
- `tests/smoke_voice.py`, with the cached model and networking disabled, passed
  under a scope limited to 2 GB RAM, no swap and two CPU equivalents. Its 7.33 s
  and 22.61 s generated speech recordings both retained “Keep the final words.”
  The test ended with `VOICE_SMOKE_OK`; its worker exited afterward.

The original review's reproduce.py intentionally asserts old defects. It is an
audit artifact, not the current regression suite.

## Native interface

The disposable GTK fixture ran on the isolated GNOME desktop. Actual rendered
screenshots are [panel](native-panel.png) and [recovery](native-recovery.png).
Checks exercised tab navigation, adding a dictionary word and reading it back,
selected-text replacement, and a non-focusable capsule. Fixture processes were
closed. These screenshots contain sample text, not personal transcription data.

On the primary desktop, the new app opened the actual Mic1 input, showed live
levels and remained visible above a fullscreen application without taking focus.
The take was cancelled, with recording and processing returning to idle. No text
was delivered from this check. [Capture screenshot](live-capsule.png) predates
the final friendly microphone label; the running source includes that polish.

## Actual automatic paste

The real linux_backend.paste_text path used wl-copy, modifier release checks,
ydotool and accessibility verification against a disposable GTK text field on
the primary desktop. The expected replacement was:

> Parakeet delivery verification: yz äö. Keep the final words.

The backend returned `inserted`. An independent TextBuffer change handler wrote
the destination's contents to a temporary fixture file; exact comparison passed.
The temporary window/file were removed and the original text clipboard and
focused window were restored.

An earlier check immediately after opening the target returned `uncertain`.
That attempt was not independently read back and is not counted as a successful
insertion. The follow-up allowed focus/selection to settle and added independent
readback. Unsupported or unsettled accessibility can still produce an amber
result even when text was inserted. The app deliberately avoids automatic retry.

## Running source identity

After the final display edit, the idle task-owned service was restarted. Its
status response was:

```json
{
  "recording": false,
  "busy": false,
  "model_ready": true,
  "continuous": false,
  "version": "0.2.0-dev",
  "build": "dc18cf7178ad",
  "pid": 1185494,
  "worker_pid": 1185585
}
```

The build hash matched dictation.py, linux_backend.py, native_ui.py and
app_store.py on disk. The existing autostart entry still points at this source;
the existing Ctrl+Alt+Space integration was preserved. No second live dictation
instance, remote push or release was created.

## Remaining limits

Generated speech is not a substitute for the user's natural voice and timing.
A live microphone-to-transcription-to-paste take across several everyday apps
has not been verified here. Electron/terminal accessibility and paste shortcuts
vary; unconfirmed insertion remains a supported recovery state. Windows running
behavior and fresh packaged installation were not tested on this Linux machine.
Commercial distribution still needs compatibility trials and a dependency
license inventory. See ../COMMERCIAL.md for the proposed validation experiment.
