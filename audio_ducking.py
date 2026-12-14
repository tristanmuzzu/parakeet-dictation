"""Fade Linux playback during capture, without touching microphone or mute state.

A small, independent helper owns the saved volumes. Closing its command pipe
(including when the recorder crashes) restores playback. No audio-server calls
run on the recorder's UI or microphone threads.
"""
import atexit
import json
import logging
import os
from pathlib import Path
import select
import shutil
import signal
import subprocess
import sys
import time

log = logging.getLogger("dictation.audio")
FADE_SECONDS = 1.5
TICK_SECONDS = 0.075


class PlaybackDucker:
    def __init__(self):
        self.process = None

    def start(self):
        if not sys.platform.startswith("linux") or not shutil.which("pactl"):
            log.warning("Playback fading unavailable (requires Linux and pactl)")
            return
        try:
            self.process = subprocess.Popen(
                [sys.executable, str(Path(__file__).resolve()), "--helper"],
                stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL, start_new_session=True,
            )
            atexit.register(self.close)
        except OSError:
            log.exception("Could not start playback fading helper")

    def set_recording(self, recording):
        if self.process is None:
            return
        try:
            self.process.stdin.write(b"1" if recording else b"0")
            self.process.stdin.flush()
        except (OSError, ValueError):
            # Audio controls must never break recording, stopping or pasting.
            log.warning("Playback fading helper unavailable")

    def close(self):
        process, self.process = self.process, None
        if process is None:
            return
        try:
            process.stdin.close()
        except OSError:
            pass
        try:
            process.wait(timeout=8)
        except subprocess.TimeoutExpired:
            # Do not kill the process that still owns volume recovery.
            log.warning("Playback volume recovery is still running")


class PulseAudio:
    @staticmethod
    def command(*args):
        return subprocess.run(["pactl", *args], check=True, capture_output=True,
                              text=True, timeout=1).stdout

    def outputs(self):
        sinks = json.loads(self.command("--format=json", "list", "sinks"))
        return {(sink["index"], sink["name"]):
                tuple(channel["value"] for channel in sink["volume"].values())
                for sink in sinks}

    def volume(self, key, values):
        self.command("set-sink-volume", str(key[0]), *map(str, values))

    def app_recording(self, binary):
        """True while a capture stream belongs to a process named `binary`."""
        streams = json.loads(self.command("--format=json", "list", "source-outputs"))
        return any(binary in (s.get("properties", {}).get("application.process.binary") or "")
                   for s in streams)


class Fade:
    """One reversible envelope for all playback outputs, including new devices."""
    def __init__(self, audio):
        self.audio = audio
        self.saved = {}
        self.level = 1.0
        self.target = 1.0
        self.started = 0.0
        self.origin = 1.0

    def value(self, now):
        elapsed = min(1.0, max(0.0, (now - self.started) / FADE_SECONDS))
        return self.origin + (self.target - self.origin) * elapsed

    def recording(self, active, now):
        target = 0.0 if active else 1.0
        if target != self.target:
            self.origin = self.value(now)
            self.started = now
            self.target = target

    def step(self, now):
        self.level = self.value(now)
        if self.target == 1.0 and not self.saved:
            return
        outputs = self.audio.outputs()
        for key in list(self.saved):
            if key not in outputs:
                # Never apply a disconnected device's volume to a reused ID.
                del self.saved[key]
        for key, current in outputs.items():
            if key not in self.saved:
                if self.target == 1.0:
                    continue
                self.saved[key] = current
            desired = tuple(round(v * self.level) for v in self.saved[key])
            if current != desired:
                # Retain recovery data even if a command times out after applying.
                self.audio.volume(key, desired)
            if self.target == 1.0 and self.level == 1.0:
                del self.saved[key]


def run_helper(fd):
    fade = Fade(PulseAudio())
    closing = False
    deadline = None
    try:
        while True:
            readable = select.select([fd], [], [], TICK_SECONDS)[0] if not closing else []
            if closing:
                time.sleep(TICK_SECONDS)
            if readable:
                commands = os.read(fd, 4096)
                if not commands:
                    closing = True
                    deadline = time.monotonic() + 5
                    fade.recording(False, time.monotonic())
                else:
                    # Collapse rapid toggles to the most recent requested state.
                    fade.recording(commands[-1:] == b"1", time.monotonic())
            try:
                fade.step(time.monotonic())
            except (OSError, ValueError, subprocess.SubprocessError):
                log.warning("Playback fade command failed", exc_info=True)
            if closing and (not fade.saved or time.monotonic() >= deadline):
                break
    finally:
        # Best-effort final recovery if a server failure interrupted the fade.
        for key, values in fade.saved.items():
            try:
                if key in fade.audio.outputs():
                    fade.audio.volume(key, values)
            except (OSError, ValueError, subprocess.SubprocessError):
                log.exception("Could not restore playback volume")


# Hold mode: fade for another app's dictation (dictate-route starts this for the
# Claude desktop mic). Restores on SIGTERM, when that app's mic stream closes,
# when the mic never opens within HOLD_GRACE, or after HOLD_LIMIT, so a missed
# stop never leaves the desktop silent.
HOLD_LIMIT = 15 * 60
HOLD_GRACE = 6.0      # no mic stream from the app by then: its take never started
HOLD_GAP = 1.0        # a mic stream gone this long means the app stopped recording


def run_hold(binary, audio=None, clock=time.monotonic, sleep=time.sleep):
    audio = audio or PulseAudio()
    fade = Fade(audio)
    stop = []
    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        signal.signal(sig, lambda *_: stop.append(sig))
    start = clock()
    fade.recording(True, start)
    seen = False
    last_seen = start
    deadline = None
    try:
        while True:
            now = clock()
            if deadline is None:
                try:
                    if audio.app_recording(binary):
                        seen, last_seen = True, now
                except (OSError, ValueError, subprocess.SubprocessError):
                    pass
                reason = ("signal" if stop else
                          "mic closed" if seen and now - last_seen > HOLD_GAP else
                          "mic never opened" if not seen and now - start > HOLD_GRACE else
                          "limit" if now - start > HOLD_LIMIT else None)
                if reason:
                    log.info("hold ended: %s", reason)
                    fade.recording(False, now)
                    deadline = now + FADE_SECONDS + 3
            try:
                fade.step(now)
            except (OSError, ValueError, subprocess.SubprocessError):
                log.warning("Playback fade command failed", exc_info=True)
            if deadline is not None and (not fade.saved or now >= deadline):
                break
            sleep(TICK_SECONDS)
    finally:
        for key, values in fade.saved.items():
            try:
                if key in fade.audio.outputs():
                    fade.audio.volume(key, values)
            except (OSError, ValueError, subprocess.SubprocessError):
                log.exception("Could not restore playback volume")


if __name__ == "__main__" and sys.argv[1:2] in (["--helper"], ["--hold"]):
    logging.basicConfig(filename=Path(__file__).with_name("dictation.log"),
                        level=logging.WARNING,
                        format="%(asctime)s %(levelname)s [audio-helper] %(message)s")
    if sys.argv[1] == "--helper":
        run_helper(sys.stdin.fileno())
    else:
        run_hold(sys.argv[2] if len(sys.argv) > 2 else "claude-desktop")
