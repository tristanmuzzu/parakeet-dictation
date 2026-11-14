"""Isolated native UI fixture, no microphone/model/global hotkeys/clipboard."""
import json
import math
from pathlib import Path
import sys
import tempfile
import time
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app_store import AppStore
from native_ui import NativeUI, Gtk, GLib

directory = Path(sys.argv[1]) if len(sys.argv)>1 else Path(tempfile.mkdtemp(prefix="parakeet-ui-"))
store=AppStore(directory)
window=Gtk.Window(title="Parakeet focus test")
window.set_default_size(680,360)
field=Gtk.TextView();field.get_buffer().set_text("A disposable text field for the native focus check.")
window.add(field);window.show_all();field.grab_focus()
ui=NativeUI(store,{},lambda:{"level":.02+.06*(1+math.sin(time.monotonic()*4))/2,"device":"Built-in microphone"})
ui.after(700,lambda:ui.show("recording"))
control=directory/"command.json"
last=None
def poll():
    global last
    try:
        text=control.read_text()
        if text!=last:
            last=text;command=json.loads(text)
            if command["action"]=="show":ui.show(command["mode"])
            elif command["action"]=="hide":ui.hide()
            elif command["action"]=="quit":ui.destroy();return False
    except (OSError,ValueError):pass
    return True
GLib.timeout_add(100,poll)
ui.after(600000,ui.destroy)
ui.mainloop()
