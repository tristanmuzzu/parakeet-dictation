"""Compare chunk policies using cached ASR and generated, non-private prompts.

No microphone, clipboard, downloads or text rewriting. Run in a bounded scope.
Synthetic speech checks regressions; it cannot predict accuracy on a user's voice.
"""
import json
import multiprocessing as mp
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading
import time
import wave

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ["HF_HUB_OFFLINE"] = "1"
import dictation as d


CASES = {
    "instructions": [
        "Please change the button colour.",
        "Do not change the login behaviour.",
        "Keep the existing keyboard shortcuts.",
        "Actually make the button green instead of blue.",
        "Run the tests before you finish.",
        "Do not deploy anything yet.",
    ],
    "context": [
        "There is a problem with the way",
        "the application handles the last few words",
        "when I stop speaking in the middle of a sentence.",
        "Please investigate the cause and preserve every instruction.",
        "Keep the final words.",
    ],
    "deadline": [
        "Please examine the application carefully and identify the problem with the keyboard shortcuts "
        "before making any changes to the way it records audio and sends the final words to the editor. "
        "Preserve the existing settings and make sure the application keeps working while I speak. "
        "Do not remove any instructions or replace the names with different words. "
        "Run the tests and explain exactly what changed and what still needs to be checked. "
        "Keep the final words.",
    ],
}


def words(text):
    return re.findall(r"\w+", text.lower())


def errors(reference, hypothesis):
    old = list(range(len(hypothesis) + 1))
    for i, word in enumerate(reference, 1):
        row = [i]
        for j, other in enumerate(hypothesis, 1):
            row.append(min(row[-1]+1, old[j]+1, old[j-1]+(word != other)))
        old = row
    return old[-1]


def make_audio(directory, clauses):
    parts = [np.zeros(6400, dtype="float32")]
    for clause in clauses:
        original = directory / "original.wav"
        wav = directory / "speech.wav"
        subprocess.run(["espeak-ng", "-s", "155", "-w", str(original), clause],
                       check=True, timeout=10)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(original),
                        "-ar", "16000", "-ac", "1", str(wav)], check=True, timeout=10)
        with wave.open(str(wav)) as source:
            parts.append(np.frombuffer(source.readframes(source.getnframes()),
                                       dtype="int16").astype("float32") / 32768)
        parts.append(np.zeros(10400, dtype="float32"))
    return np.concatenate(parts)


def main():
    parent, child = mp.Pipe()
    worker = mp.Process(target=d.asr_worker, args=(child,), daemon=True)
    worker.start()
    child.close()
    rows = []
    try:
        assert parent.poll(90), "Worker readiness deadline exceeded"
        kind, payload = parent.recv()
        assert kind == "ready", (kind, payload)
        d.worker_ready_evt.set()
        with tempfile.TemporaryDirectory(prefix="parakeet-prompt-speech-") as td:
            for name, clauses in CASES.items():
                audio = make_audio(Path(td), clauses)
                reference = " ".join(clauses)
                for policy in ("previous", "prompt"):
                    session = d.AsrSession(parent, threading.Lock())
                    if policy == "previous":
                        session.segmenter = d.Segmenter(min_seg=3, boundary_window=0)
                    session.frames = [audio[i:i+2048] for i in range(0, len(audio), 2048)]
                    started = time.monotonic()
                    session.stop_feeding()
                    session.close()
                    session.join_consumer(90)
                    assert not session._consumer.is_alive(), "Recognition deadline exceeded"
                    assert not session.errors, session.errors
                    text = " ".join(session.ordered_texts())
                    assert text, "Lost the prompt"
                    row = dict(case=name, policy=policy, text=text, reference=reference,
                               audio_seconds=round(len(audio)/d.SAMPLE_RATE, 3),
                               processing_seconds=round(time.monotonic()-started, 3),
                               chunks=session._submitted,
                               word_errors=errors(words(reference), words(text)),
                               reference_words=len(words(reference)))
                    rows.append(row)
                    print(json.dumps(row), flush=True)
        previous = sum(r["word_errors"] for r in rows if r["policy"] == "previous")
        prompt = sum(r["word_errors"] for r in rows if r["policy"] == "prompt")
        assert prompt <= previous, ("Prompt policy regressed on these fixtures", rows)
        print("PROMPT_QUALITY_SMOKE_OK", flush=True)
    finally:
        if worker.is_alive():
            try:
                parent.send(("quit", None))
            except (EOFError, OSError):
                pass
            worker.join(3)
            if worker.is_alive():
                worker.terminate()
                worker.join(3)
        parent.close()


if __name__ == "__main__":
    mp.freeze_support()
    main()
