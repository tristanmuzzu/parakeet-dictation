"""Bounded audit reproductions, not regression tests asserting desired behavior.

Run from the repository: python3 docs/review-2026-09-07/reproduce.py
Uses synthetic audio, mock delivery and a mock settings CLI. No model, mic,
clipboard, live service or personal dictionary is accessed. Assertions describe
the defects at b742a49; turn these into regression tests when fixing them.
"""
import json
import logging
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
logging.basicConfig(handlers=[logging.NullHandler()])
logging.disable(logging.CRITICAL)
import numpy as np
import dictation as d
import linux_backend as linux

findings = []


def found(name, evidence):
    findings.append({"finding": name, "evidence": evidence})


class Conn:
    def __init__(self, replies):
        self.replies = iter(replies)
        self.sent = []

    def send(self, msg):
        self.sent.append(msg[0])

    def recv(self):
        return next(self.replies)


def session(replies):
    s = d.AsrSession(Conn(replies), threading.Lock())
    for _ in replies:
        s.submit(np.ones(16000, dtype="float32"))
    s.close()
    s.join_consumer(2)
    assert not s._consumer.is_alive()
    return s


rng = np.random.default_rng(2)
sr = d.SAMPLE_RATE
seg = d.Segmenter()
cuts = seg.push(np.concatenate([
    np.zeros(int(.4 * sr)), .1 * rng.standard_normal(int(19.8 * sr))
]).astype("float32"))
remaining = seg._seg_len / sr
assert len(cuts) == 1 and seg.finalize() is None
found("A01 short voiced tail discarded", {"cut_seconds": cuts[0].size / sr,
      "discarded_tail_seconds": remaining})

for kind, payload in [("text", ""), ("asr_error", "mock failure")]:
    s = session([("text", "Keep this"), (kind, payload)])
    assert s.ordered_texts() == ["Keep this"]
    found("A02 partial transcript hides missing segment", {"last_reply": kind,
          "submitted": s._submitted, "returned_texts": s.ordered_texts()})

class HungConn(Conn):
    def __init__(self):
        super().__init__([])
        self.entered = threading.Event()
        self.release = threading.Event()

    def recv(self):
        self.entered.set()
        self.release.wait(3)  # bounded mock; real recv has no timeout
        return "text", "Recovered"

c = HungConn()
s = d.AsrSession(c, threading.Lock())
s.submit(np.ones(sr, dtype="float32"))
s.close()
assert c.entered.wait(1)
s.join_consumer(.05)
assert s._consumer.is_alive()
c.release.set()
s.join_consumer(1)
found("A03 worker reply has no deadline", "consumer stays blocked until mock worker released")

for value in [False, True]:
    with patch.object(linux, "copy_to_clipboard", return_value=value), \
         patch.object(linux, "_chord", return_value=True) as chord, \
         patch.object(linux, "_atspi_insert", return_value=True) as fallback, \
         patch.object(linux.time, "sleep"):
        result = linux.paste_text("Synthetic example")
        assert result is None and not fallback.called
        found("A04 delivery result unavailable", {"clipboard_ok": value,
              "injection_called": chord.called, "result": result,
              "target_checked": False})

saved_state = dict(d.state)
old_session, old_frames, old_stream = d.session, d.frames, d.stream
try:
    # Drive the complete stop path with fake ASR and delivery functions.
    d.state.update(recording=True, busy=False, continuous=True, model_ready=True)
    fake = Mock(cancelled=False)
    fake.ordered_texts.return_value = ["Example message send"]
    d.session, d.stream = fake, Mock()
    d.frames = [np.ones(sr, dtype="float32")]
    finished = threading.Event()
    with patch.object(d, "apply_dictionary", side_effect=lambda t: t), \
         patch.object(d, "save_transcript"), \
         patch.object(d, "paste_text", return_value=None) as paste, \
         patch.object(d, "press_command_key") as command, \
         patch.object(d, "touch_activity", side_effect=finished.set):
        d.stop_and_transcribe()
        assert finished.wait(2)
        assert paste.called and command.call_args.args == ("enter",)
        found("A05 sends Enter despite unconfirmed delivery", "stop path calls Enter after paste returns None")

    d.state.update(recording=False, busy=True, continuous=False)
    d.session = Mock()
    d.cancel()
    assert not d.session.cancel.called
    found("A06 cancel ignored during processing", "busy session receives no cancel call")

    # A command in a completed segment must be revalidated against the tail.
    d.state.update(recording=True, busy=False, continuous=True)
    fake = Mock(cancelled=False, _cmd_action="enter")
    fake.ordered_texts.return_value = ["Please send", "the example tomorrow"]
    d.session, d.stream = fake, Mock()
    finished.clear()
    with patch.object(d, "apply_dictionary", side_effect=lambda t: t), \
         patch.object(d, "save_transcript"), patch.object(d, "paste_text"), \
         patch.object(d, "press_command_key") as command, \
         patch.object(d, "touch_activity", side_effect=finished.set):
        d.handle_inline_command()
        assert finished.wait(2)
        assert command.call_args.args == ("enter",)
        found("A07 stale inline command survives trailing speech", "'Please send the example tomorrow' fires Enter")
finally:
    d.state.clear()
    d.state.update(saved_state)
    d.session, d.frames, d.stream = old_session, old_frames, old_stream

assert d.detect_and_strip_command("choose the other one") == ("choose the other", "1")
assert d.detect_and_strip_command("send!") == ("send!", None)
found("A08 command grammar corrupts ordinary endings", "'choose the other one' types digit; 'send!' is not a command")
assert d.clean_text("I had had enough") == "I had enough"
assert d.clean_text("Wir treffen uns um acht") == "Wir treffen uns acht"
found("A09 cleanup deletes meaningful speech", "removes grammatical 'had had' and German 'um'")

with tempfile.TemporaryDirectory(prefix="parakeet-audit-") as td:
    binary = Path(td) / "gsettings"
    binary.write_text("#!/bin/sh\ncase \"$1\" in\nget) echo '@as []';;\nlist-recursively) echo \"sample schema ['<Super>x']\";;\nset) echo UNEXPECTED_MUTATION;;\nesac\n")
    binary.chmod(0o755)
    env = dict(os.environ, PATH=td + os.pathsep + os.environ["PATH"])
    r = subprocess.run(["bash", str(ROOT / "install-gnome-hotkeys.sh")],
                       env=env, capture_output=True, text=True, timeout=5)
    assert r.returncode != 0 and "UNEXPECTED_MUTATION" not in r.stdout
    found("A10 installer aborts on non-conflicting shortcut", {"exit_status": r.returncode,
          "writes_attempted": False})

# Wrong calibration: user speaks immediately, then keeps speaking.
seg = d.Segmenter()
seg.push((.08 * rng.standard_normal(sr * 4)).astype("float32"))
classified = seg._speech_samples / sr
assert classified < .5
found("A11 calibration learns speech as noise", {"voiced_input_seconds": 4,
      "classified_speech_seconds": classified})

# A previous feeder still owns a reference to the mutable global buffer.
old_frames = d.frames
s = d.AsrSession(Conn([]), threading.Lock())
try:
    s._cursor = 1
    d.frames = [np.ones(480, dtype="float32") * i for i in (2, 3)]
    with patch.object(s.segmenter, "push", return_value=[]) as consume:
        s.cancel()
        s._drain_frames()
        assert consume.call_count == 1
        found("A12 cancelled feeder can read next session audio",
              "a pending drain reads the replacement global frames; no session ownership check")
finally:
    d.frames = old_frames
    s.close()
    s.join_consumer(1)

_, entries, _, _ = d._parse_dictionary("stable release")
out, count = d._apply_fuzzy("stable 42 release", entries)
assert out == "stable release" and count == 1
found("A13 fuzzy dictionary erases intervening numbers",
      "synthetic entry 'stable release' changes 'stable 42 release' to 'stable release'")

print(json.dumps(findings, indent=2))
