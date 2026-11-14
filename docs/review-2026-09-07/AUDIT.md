# Parakeet reliability audit and redesign proposal

7 September 2026 · source baseline `b742a49`

The two reported symptoms have credible causes in the shared code. Short final
audio can be discarded at a segment boundary, and a partially failed recognition
can still be delivered as a complete transcript. Linux paste has no way to tell
its caller whether the destination received anything. The user reports missed
pastes in several apps, so the shared delivery path takes priority over an
app-specific workaround.

This is an audit and interactive design proposal. No runtime source, service,
shortcut, personal dictionary or transcript history was changed. The prototype
does not record audio or drive another application.

## Evidence and limits

- All six existing `tests/test_*.py` scripts passed with the installed Python
  and NumPy. There are 47 named test functions across those scripts.
- [reproduce.py](reproduce.py) exercises 13 distinct defects or failure paths
  using synthetic audio and mocks. [Results](reproduction-results.json) contain
  no real dictation content. Assertions deliberately describe baseline defects;
  they are audit reproductions, not a regression suite asserting correct behavior.
- Local log metadata from 8 August through 7 September contained 2,929 segment
  completions, including 148 empty results and 442 reported as 20.0 seconds.
  Empty results can represent silence; these counts do **not** prove 148 lost
  phrases. There were 55 empty-transcript warnings, zero reported ydotool failures,
  and zero reported ASR roundtrip errors in that inspected snapshot.
- The latest logged overlay initialization selects tkinter. The GTK overlay is
  opt-in. Its historic focus/stacking problems must not be treated as proof that
  it caused the current missed pastes.
- No real microphone/model recognition or native cross-app paste was exercised
  in this audit. The exact cause of any individual past incident cannot be
  recovered from text-only logs. No audit can establish that every bug is found.

Reproduce the isolated findings:

```sh
python3 docs/review-2026-09-07/reproduce.py
```

## Prioritized findings

### A01 · High · A voiced final tail shorter than 300 ms is discarded

Location: `dictation.py:555–572`, `603–611`.

`Segmenter.finalize()` applies the minimum duration both to classified speech
and to its fallback energy check. That threshold is appropriate for rejecting
an accidental whole recording, but a tail after a previous segment can contain
part of a legitimate final word. A synthetic 20.2-second take emitted 20.01
seconds and discarded the remaining 0.18 seconds of continuing sound.

The whole-take fallback does not run when earlier segments returned text. This
is a concrete mechanism for an intermittent missing ending. It does not prove
that every missing multiword ending comes from this exact threshold.

Repair: preserve every captured sample needed at the ending. Recognize a short
tail with preceding context, or merge/re-recognize the last chunk; distinguish
the minimum *whole take* from the minimum independent ASR input. Simply deleting
the threshold does not solve recognition of an isolated half-word.

### A02 · High · Missing segments become an apparently successful partial transcript

Location: `dictation.py:884–886`, `931–964`, `1157–1171`.

An empty result, ASR error, readiness timeout or connection exception has no
required completion record. `ordered_texts()` filters it away. The stop path
retries the whole take only when **every** text is absent. The harness submitted
two segments, made the second empty or erroneous, and received just the first.

Repair: record one outcome for every segment. Retry a failed or suspicious empty
voiced segment with context; if recovery fails, keep the text explicitly marked
incomplete and expose a recovery action. Do not equate a silent segment with a
failed recognition request.

### A03 · High · A stalled worker can leave processing stuck indefinitely

Location: `dictation.py:931–952`, `1155`, `1163–1167`, `1959–1962`.

The readiness event has a timeout, but `conn.recv()` and the stop path's consumer
join do not. A worker that stays alive but never answers holds `worker_lock`
and leaves `busy=True`. The harness proved the consumer remains blocked until
its fake worker is explicitly released. The fallback also ignores a false
return from `worker_ready_evt.wait()`, then touches the pipe anyway. Shutdown
can wait for the same held lock.

Repair: bound the entire request, including the IPC exchange, and give each
worker generation exclusive ownership of its connection. On timeout, retire
that worker/pipe, retain the recording, and offer retry. Never reuse a pipe with
an unread late reply. Release both pipe endpoints appropriately during lifecycle
transitions and make quit independent of an indefinitely held worker lock.

### A04 · High · Paste command success is mistaken for delivery success

Location: `linux_backend.py:118–125`, `217–234`; `dictation.py:1274–1277`.

`_chord()` checks the ydotool process exit status. A zero exit code causes an
immediate return without observing the target. AT-SPI is only tried when
injection itself fails. Clipboard failure, unverified injection, successful
fallback and total failure all become the same `None` return to the caller.
The UI hides afterward in each case.

There is no modifier-release check or destination policy. If Ctrl/Alt from the
stop shortcut is still physically held, the injected chord can be interpreted
differently; this is a plausible explanation for sporadic misses, not a live
reproduction. Focus changes, applications needing Ctrl+Shift+V, and rejected
clipboard delivery are other unobserved possibilities. Zero ydotool error logs
cannot rule these out.

Repair: return a structured result: clipboard failed, clipboard ready, injection
requested, insertion confirmed, or delivery uncertain. Check readiness and
modifiers through the appropriate desktop integration; do not forcibly release
the user's physical keys. Observe the target when supported. Use an explicit
terminal paste profile where needed. If insertion is uncertain, preserve the
text and offer manual paste without automatically duplicating it.

### A05 · High · Enter still fires after a failed or unconfirmed paste

Location: `dictation.py:1193–1204`, `1392–1396`.

Continuous mode invokes `press_command_key()` regardless of delivery outcome.
The full stop-path mock confirmed Enter is invoked after a paste returns no
success result. This can submit old text or an empty message.

Repair: distinguish a deliberately bare command from text-plus-command.
Text-plus-command must require a suitable confirmed-delivery outcome; uncertain
delivery should retain a pending action for explicit completion.

### A06 · High · Cancel does nothing after recording stops

Location: `dictation.py:1411–1433`; Windows hook at `1932–1935`.

`cancel()` only acts when `recording` is true. During processing the session
remains capable of pasting, while cancel silently does nothing. A mocked busy
session received no cancellation call. This is especially problematic if the
user leaves the original text field while a slow transcript is pending.

Repair: cancel by session identity throughout capture, processing and pending
delivery. Drain or retire in-flight worker requests safely, but suppress later
paste and command effects. Define whether cancellation also exits hands-free
mode; the current recording cancellation automatically re-arms it.

### A07 · High · A stale inline command can send a sentence that continues afterward

Location: `dictation.py:896–909`, `1378–1387`.

The feeder treats the latest completed ASR segment as if it were the end of
speech. If it hears “Please send”, it stops capture. If the final tail adds
“the example tomorrow”, the handler deliberately reinstates the old `enter`
action after its final grammar check correctly finds no command. The harness
confirmed that this complete ordinary sentence still fires Enter.

Repair: finalize command intent only against the current completed utterance,
with a defined pause/endpoint policy and session identity. A contradicted
earlier guess must not survive the final check.

### A08 · Medium · Continuous command grammar does not match the documented contract

Location: `dictation.py:102–104`, `1343–1351`; `tests/test_commands.py:41–48`.

The documentation promises *bare* digit words, but any sentence ending in a
number word is changed. “choose the other one” becomes “choose the other” plus
a synthetic `1`. Conversely, “send!” and “send?” are not recognized because only
one period or comma is allowed. Variants including “sent” and “sand” also
interpret ordinary sentence endings as Enter. Existing tests explicitly encode
some of the mismatch, so a green suite does not establish the intended behavior.

Repair: use an explicit, separately configurable command grammar. Require the
whole utterance for bare-number shortcuts, handle trailing punctuation
consistently, and avoid ambiguous send homophones by default. Capture the mode
on the session; toggling a global mode during processing should not reinterpret
an already recorded utterance.

### A09 · Medium · Text cleanup removes meaningful words

Location: `dictation.py:127–148`.

The English/German filler regex removes German “um”: “Wir treffen uns um acht”
loses the word. Duplicate removal changes grammatical “I had had enough” to
“I had enough”. This can look like failed recognition even when ASR was correct.

Repair: make cleanup conservative and language-aware, or default to preserving
the original wording. Retain the raw and final versions so transformations can
be compared and undone. Do not treat all consecutive repeated words as errors.

### A10 · Medium · The GNOME shortcut installer exits when no conflict exists

Location: `install-gnome-hotkeys.sh:23`, `58–62`, `67`.

With `set -euo pipefail`, the `grep` pipeline in `owner=$(...)` returns nonzero
when there is no match. The function also ends in a false `[[ -n ... ]]` in that
case. Calling it directly from `add()` aborts installation on the normal
conflict-free path. A fake read-only `gsettings` reproduced exit 1 before any
write was attempted.

Repair: explicitly treat no match as normal and return 0 after the optional
warning. Also quote executable/repository paths in the generated GNOME command
and use the selected runtime consistently. The checked-in defaults differ
from the user's current Ctrl+Alt+Space binding; don't overwrite that preference.

### A11 · Medium · Immediate speech pollutes noise calibration

Location: `dictation.py:574–591`.

The first 300 ms are assumed to represent the noise floor, even when the user
is already speaking. In a synthetic four-second voiced input without leading
silence, just 0.27 seconds was classified as speech. The finalization fallback
can save an entire take, but silence cuts and quiet endings become unreliable.
The original segmenter fixtures all start with leading silence, avoiding this
case by construction.

Repair: use a floor estimator robust to speech at startup and varying voice
levels. Test immediate onset, trailing quiet speech and background noise.
Evaluate on bounded real speech fixtures before choosing a new threshold or VAD.

### A12 · Medium · Audio buffers are global rather than owned by a session

Location: `dictation.py:911–928`, `1050–1071`, `1411–1427`.

An old feeder reads the global `frames`, which the next recording replaces.
Cancel sets a flag but does not wait for that feeder to finish. The harness
demonstrates that a pending drain from a cancelled session can consume the
replacement buffer. This proves the ownership gap, not that cancelled text is
pasted: the consumer usually discards cancelled results. A related unchecked
two-second feeder join allows `stop_feeding()` to operate on the segmenter even
if the feeder is still alive.

Repair: let each recording own its capture buffer, cursor, segmenter and stop
barrier. Once capture closes, join the feeder successfully before finalizing or
closing its queue. Discard UI and worker events whose session IDs are obsolete.

### A13 · High · Fuzzy dictionary replacement can erase numbers inside a phrase

Location: `dictation.py:382–417`.

Word tokenization ignores digits and punctuation. A phrase match replaces the
entire character span between its first and last word. With the synthetic
dictionary entry “stable release”, the input “stable 42 release” becomes
“stable release”, deleting `42`. No personal dictionary was used in this check.

Repair: constrain permitted separators between words; never consume intervening
numbers, sentence boundaries or code punctuation as an incidental fuzzy match.
Record which transformation changed the text and preserve the original.

## Additional source findings to validate

These are not counted among the 13 isolated reproductions.

- **Hard cuts have no shared context.** At 20 seconds (10 in continuous mode),
  audio is split regardless of word boundaries and text is joined with a space.
  Even when neither chunk is dropped, independent recognition can damage a word
  at the join. Use overlapping audio with timestamp-based reconciliation or
  re-recognize the boundary region; never blindly concatenate overlap outputs.
- **Microphone overflows are invisible.** The callback ignores `status`; stream
  stop/close exceptions are swallowed. Log capture discontinuities without
  logging private audio, and mark a take incomplete when frames were lost.
  `_open()` also doesn't close an allocated stream if `s.start()` raises.
- **Idle unload can race recording startup.** `ensure_worker()` releases the
  spawn lock before `session` or `recording` is set. A monitor already committed
  to unloading can acquire the lock in that gap and tear the worker down.
  `unload_idle_worker()` doesn't recheck the activity timestamp despite its
  comment. Claim a session atomically with the worker lifecycle decision.
- **Accessibility fallback has incomplete paste semantics.** It inserts at a
  caret, without replacing an existing selection, and verifies substring
  presence anywhere rather than the exact before/after edit. Existing identical
  text can make the check misleading. Test selected text and non-ASCII inputs
  against a real editable widget before relying on this route.
- **Timer and focus restoration work can outlive the state that scheduled it.**
  Untagged `hide`/`inline_cmd` messages and GTK's delayed focus restores have no
  session generation. They can affect later activity. GTK additionally depends
  on a machine-specific shell helper; it remains opt-in and is not the logged
  active overlay. Do not enable it just because its standalone rendering looks
  better.
- **Continuous startup and display topology remain under-tested.** Enabling
  continuous mode before the first worker is ready never schedules a re-arm on
  readiness. The screen scaling calculation divides the first physical panel's
  width by the full X screen width, which does not describe every monitor in an
  extended desktop. Test these transitions on the intended machine.
- **Documentation and installation are incomplete for Linux.** `AGENTS.md` and
  README still call the app Windows-only; Linux packaging, native dependencies,
  service setup and the actual shortcut need one maintained guide. The local
  user's current request supersedes that old platform restriction for this audit.

## Repair sequence and acceptance criteria

1. **Protect the words.** Address A01, A02, A11, A13 and hard-cut boundaries.
   Build fixtures with known final phrases, short endings after a cut, quiet
   speech, immediate onset and numeric dictionary phrases. Compare expected
   final words, not just character counts. Preserve the original text and
   segment outcomes. Reuse the existing worker process separation.
2. **Make delivery observable.** Address A04–A08. Treat copying, requesting paste
   and confirming insertion as distinct outcomes. Test a browser text box,
   Codex, a native editor and a terminal, including a held stop shortcut,
   selected text, focus changes and unavailable key injection. An uncertain
   result must remain recoverable; no duplicate retry and no unintended Enter.
3. **Make sessions finish reliably.** Address A03, A12 and the idle race. Test
   worker death and hang, cancel while processing, rapid cancel/start, reload
   during the first new take and quit while waiting. Verify a finite exit and
   zero late paste from a cancelled session.
4. **Implement the chosen visual direction.** First prove that a tiny overlay
   is visible, stays above the target and does not take focus on the actual
   GNOME setup. Then implement the capsule and panel on top of explicit state
   events. Keep Windows working. Do not mix a large toolkit rewrite into the
   first audio/delivery repair.

The key ownership change is small in concept: a recording owns its audio and
results; a delivery component owns clipboard and insertion outcomes; the overlay
renders those outcomes. A single controller serializes transitions and tags
events with a session ID. A broad rewrite or an embedded web runtime is not
required to obtain these properties.

## Visual proposal

Open [the interactive concept](concept.html). The design uses an obsidian capsule,
lime voice activity, muted green surroundings and amber recovery. It is meant
to feel like a small desktop instrument. The large background is an illustrative
workspace, not a new full-screen dictation app.

![Listening concept](concept-listening.png)

![Recovery panel detail](concept-detail.png)

The normal footprint is a tray icon when idle and a roughly 350 × 60 logical
pixel capsule while recording. The 340-pixel panel is opened deliberately for
history, vocabulary or settings. The design separates six moments:

| Moment | What appears | Behavior to implement |
|---|---|---|
| Ready | Tray icon; temporary onboarding hint | Microphone off; show the user's configured shortcut |
| Listening | Waveform, duration, microphone, stop | Real capture levels; focus stays in the user's app |
| Finishing | Still waveform replaced by activity ring | Microphone off; remaining audio is being processed; cancel remains possible |
| Inserted | Brief checkmark | Show only when insertion is verifiable, then fade |
| Recovery | Amber “Ready to paste” plus Recent | Preserve text; explain uncertainty; deliberate copy or retry |
| Mic issue | “No sound detected” plus Settings | Choose an input and run a meaningful level check |

The waveform and timer in the prototype are illustrative, not live data. Its
“Paste into demo” button writes only into its own sample text field. “Copy text”
copies the selected fictional transcript when clicked. Vocabulary and settings
are page-local examples. Native focus behavior, true capture levels, ASR progress,
history storage and system shortcuts still need production implementation.

No unsolicited live transcript is shown while talking: current recognition
arrives in chunks and a flickering partial transcript would distract. A raw/final
comparison and retry for incomplete recognition belong in an expanded recovery
detail. These are recommended follow-on views, not implemented prototype screens.

## Visual verification

The standalone HTML was rendered in isolated Chromium and inspected as images
at 1440px desktop and 390px narrow widths. Thirteen check groups passed with zero
page/console errors, including all six states, the complete finish sequence, cancellation during processing,
recovery insertion, history selection, keyboard tab navigation, vocabulary,
microphone choice, reduced motion and mocked clipboard success/failure.

[Verification output](visual-verification.json) and [script](verify-concept.cjs)
are included. The script uses this workstation's existing bundled Playwright
and Chrome paths, so another machine must adjust those paths. Browser checks
establish prototype behavior only; they do not establish native app reliability.
