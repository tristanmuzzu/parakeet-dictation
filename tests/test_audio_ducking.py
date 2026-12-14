"""Playback fading uses synthetic outputs; never changes workstation audio."""
from pathlib import Path
import subprocess
import sys
from unittest.mock import Mock, patch
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import audio_ducking as a
import dictation as d


class Audio:
    def __init__(self):
        self.sinks = {(1, "speakers"): (50000, 30000), (2, "headphones"): (0, 0)}
        self.calls = []

    def outputs(self):
        return self.sinks.copy()

    def volume(self, key, values):
        self.calls.append((key, values))
        self.sinks[key] = values


def test_fade_restores_channel_balance_and_zero_volume():
    audio = Audio()
    original = audio.outputs()
    fade = a.Fade(audio)
    fade.recording(True, 10)
    fade.step(10.75)
    assert audio.sinks[1, "speakers"] == (25000, 15000)
    fade.step(11.5)
    assert all(not any(v) for v in audio.sinks.values())
    fade.recording(False, 12)
    fade.step(12.75)
    assert audio.sinks[1, "speakers"] == (25000, 15000)
    fade.step(13.5)
    assert audio.sinks == original
    assert not fade.saved


def test_rapid_stop_restart_keeps_original_volume_and_continuous_fade():
    audio = Audio()
    original = audio.outputs()
    fade = a.Fade(audio)
    fade.recording(True, 0)
    fade.step(.75)
    fade.recording(False, .75)
    fade.step(1.5)
    assert audio.sinks[1, "speakers"] == (37500, 22500)
    fade.recording(True, 1.5)
    fade.step(3)
    assert audio.sinks[1, "speakers"] == (0, 0)
    fade.recording(False, 3)
    fade.step(4.5)
    assert audio.sinks == original


def test_new_output_and_reused_device_id():
    audio = Audio()
    fade = a.Fade(audio)
    fade.recording(True, 0)
    fade.step(1.5)
    del audio.sinks[1, "speakers"]
    audio.sinks[1, "bluetooth"] = (42000, 42000)
    fade.step(2)
    assert audio.sinks[1, "bluetooth"] == (0, 0)
    fade.recording(False, 3)
    fade.step(4.5)
    assert audio.sinks[1, "bluetooth"] == (42000, 42000)


def test_command_failure_keeps_recovery_snapshot():
    audio = Audio()
    original = audio.outputs()
    fade = a.Fade(audio)
    fade.recording(True, 0)
    with patch.object(audio, "volume", side_effect=subprocess.TimeoutExpired("pactl", 1)):
        with pytest.raises(subprocess.TimeoutExpired):
            fade.step(1.5)
    fade.recording(False, 2)
    fade.step(3.5)
    assert audio.outputs() == original
    assert not fade.saved


def test_pipe_eof_restores_volume_after_parent_exit():
    audio = Audio()
    original = audio.outputs()
    clock = iter(i * .25 for i in range(100))
    with patch.object(a, "PulseAudio", return_value=audio), \
         patch.object(a.select, "select", return_value=([123], [], [])), \
         patch.object(a.os, "read", side_effect=[b"1", b"1", b"1", b"1", b""]), \
         patch.object(a.time, "monotonic", side_effect=lambda: next(clock)), \
         patch.object(a.time, "sleep"):
        a.run_helper(123)
    assert any(values == (0, 0) for key, values in audio.calls if key[0] == 1)
    assert audio.outputs() == original


def test_pactl_only_changes_playback_volume_not_mutes_or_inputs():
    with patch.object(a.PulseAudio, "command", return_value='[{"index": 1, "name": "speakers", "volume": {"left": {"value": 20000}, "right": {"value": 10000}}}]') as command:
        audio = a.PulseAudio()
        assert audio.outputs() == {(1, "speakers"): (20000, 10000)}
        audio.volume((1, "speakers"), (0, 0))
        command.assert_called_with("set-sink-volume", "1", "0", "0")


def test_dead_helper_does_not_break_recording():
    ducker = a.PlaybackDucker()
    ducker.process = Mock()
    ducker.process.stdin.write.side_effect = BrokenPipeError
    ducker.set_recording(True)


@pytest.fixture
def recorder(monkeypatch):
    monkeypatch.setattr(d, "state", dict(d.state, recording=False, busy=False, continuous=False))
    monkeypatch.setattr(d, "session", None)
    monkeypatch.setattr(d, "active_take_id", None)
    monkeypatch.setattr(d, "stream", None)
    monkeypatch.setattr(d, "frames", [])
    monkeypatch.setattr(d, "playback_ducker", Mock())
    monkeypatch.setattr(d, "ensure_worker", Mock())
    monkeypatch.setattr(d, "AsrSession", Mock(return_value=Mock(capture_delay=0.0)))
    monkeypatch.setattr(d, "_resolve_input_device", Mock(return_value=None))
    monkeypatch.setattr(d, "_describe_input_device", Mock(return_value="Synthetic mic"))
    monkeypatch.setattr(d, "ui_q", Mock())
    sounddevice = SimpleNamespace(InputStream=Mock(), PortAudioError=type("PortAudioError", (Exception,), {}))
    monkeypatch.setitem(sys.modules, "sounddevice", sounddevice)
    return sounddevice.InputStream


def test_recording_stop_restores_after_microphone_closes(recorder):
    d.start_recording()
    d.playback_ducker.set_recording.assert_called_once_with(True)
    events = []
    d.stream.stop.side_effect = lambda: events.append("mic stopped")
    d.playback_ducker.set_recording.side_effect = lambda active: events.append(active)
    with patch.object(d.threading, "Thread"):
        d.stop_and_transcribe()
    assert events == ["mic stopped", False]


def test_failed_microphone_does_not_silence_playback(recorder):
    recorder.side_effect = RuntimeError("synthetic missing microphone")
    d.start_recording()
    d.playback_ducker.set_recording.assert_not_called()
    assert not d.state["recording"]


@pytest.mark.parametrize("close_fails", [False, True])
def test_cancel_restores_even_if_microphone_close_fails(recorder, close_fails):
    d.start_recording()
    if close_fails:
        d.stream.stop.side_effect = RuntimeError("synthetic close failure")
    d.cancel()
    d.playback_ducker.set_recording.assert_called_with(False)
    assert not d.state["recording"]


def test_stop_restores_even_if_microphone_close_fails(recorder):
    d.start_recording()
    d.stream.stop.side_effect = RuntimeError("synthetic close failure")
    with patch.object(d.threading, "Thread"):
        d.stop_and_transcribe()
    d.playback_ducker.set_recording.assert_called_with(False)


class HoldAudio(Audio):
    def __init__(self, mic):
        super().__init__()
        self.mic = mic          # callable: time -> app has a capture stream

    def app_recording(self, binary):
        return self.mic(self.now)


def run_hold(audio, stop_at=None, end=60):
    t = [0.0]
    audio.now = 0.0

    def sleep(dt):
        t[0] += dt
        audio.now = t[0]
        if stop_at is not None and abs(t[0] - stop_at) < a.TICK_SECONDS / 2:
            import signal, os
            os.kill(os.getpid(), signal.SIGTERM)
        assert t[0] < end, "hold never ended"

    import signal
    old = {s: signal.getsignal(s) for s in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP)}
    try:
        a.run_hold("claude-desktop", audio=audio, clock=lambda: t[0], sleep=sleep)
    finally:
        for s, h in old.items():
            signal.signal(s, h)
    return t[0]


def test_hold_fades_down_then_restores_when_app_mic_closes():
    audio = HoldAudio(lambda now: 0.5 < now < 4)
    original = audio.outputs()
    ended = run_hold(audio)
    assert any(v == (0, 0) for k, v in audio.calls if k[0] == 1)
    assert audio.outputs() == original
    assert 5 < ended < 8


def test_hold_restores_on_sigterm_before_mic_opens():
    audio = HoldAudio(lambda now: False)
    original = audio.outputs()
    ended = run_hold(audio, stop_at=3)
    assert any(v == (0, 0) for k, v in audio.calls if k[0] == 1)
    assert audio.outputs() == original
    assert 3 < ended < 6


def test_hold_restores_when_app_mic_never_opens():
    # The hotkey started a hold but the app's take never began: no stop signal
    # will come, so the grace period must end the silence, not HOLD_LIMIT.
    audio = HoldAudio(lambda now: False)
    original = audio.outputs()
    ended = run_hold(audio)
    assert any(v == (0, 0) for k, v in audio.calls if k[0] == 1)
    assert audio.outputs() == original
    assert a.HOLD_GRACE < ended < a.HOLD_GRACE + a.FADE_SECONDS + 1


def test_hold_keeps_fading_when_mic_opens_late_within_grace():
    audio = HoldAudio(lambda now: 5 < now < 20)
    original = audio.outputs()
    ended = run_hold(audio)
    assert audio.sinks[1, "speakers"] == original[1, "speakers"]
    assert 21 < ended < 24


def test_hold_has_a_time_limit():
    audio = HoldAudio(lambda now: True)
    original = audio.outputs()
    with patch.object(a, "HOLD_LIMIT", 20):
        ended = run_hold(audio)
    assert audio.outputs() == original
    assert 20 < ended < 24
