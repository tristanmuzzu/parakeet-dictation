"""Compare warm post-stop editing with speculative edits during timed speech.

Invented text only; same model, prompt and final input in both modes. This
isolates editor delay and does not simulate ASR load or measure microphone WER.
"""
import json
from pathlib import Path
import sys
import time
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from prompt_editor import PromptEditor, LiveEdit

CHUNKS = [
    "Um yeah, let's test this now. I I want to see how the editing works.",
    "Does it use a separate model? I'm not sure how much longer it takes.",
    "If it takes twelve seconds to rephrase everything, I might as well just send the original.",
    "I would like it to polish while I'm talking, because I don't want to wait after I stop.",
    "Also, can we make the capsule blue, no actually red? Please keep everything else unchanged.",
]


def main():
    editor = PromptEditor(Path(__file__).resolve().parents[1])
    live = None
    try:
        editor.start()
        assert editor.ready.wait(65), editor.state
        original = " ".join(CHUNKS)
        baseline = editor.edit(original)
        print(json.dumps(dict(mode="after_stop", **baseline.__dict__)), flush=True)
        live = LiveEdit(editor)
        started = time.monotonic()
        for i in range(len(CHUNKS)):
            while time.monotonic() < started + i * 8:
                time.sleep(.02)
            live.update(" ".join(CHUNKS[:i+1]))
        result = live.finish(original)
        print(json.dumps(dict(mode="while_speaking", **result.__dict__)), flush=True)
        print(json.dumps(dict(completed=[dict(chars=len(source), reason=item.reason,
                                             seconds=round(item.seconds, 3))
                                         for source, item in live._completed])), flush=True)
        assert result.seconds < LiveEdit.STOP_WAIT + .3, result.seconds
        assert result.reason in ("edited", "edited_prefix"), result.reason
        assert result.text != original
        assert "I I" not in result.text
        assert "Please keep everything else unchanged." in result.text
        assert "not sure" in result.text and "don't want" in result.text
        print("LIVE_EDIT_SMOKE_OK", flush=True)
    finally:
        if live:
            live.close()
            if live._thread:
                live._thread.join(2)
        editor.close()


if __name__ == "__main__":
    main()
