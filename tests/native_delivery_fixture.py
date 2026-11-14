"""Disposable native delivery fixture; caller owns target draft/clipboard restoration.

Usage: python3 tests/native_delivery_fixture.py TEMP_DIRECTORY TEST_TEXT
Runs the actual finishing/GTK/paste path with stubbed ASR, never a microphone,
hotkey or second speech worker. It does not send Enter or write personal history.
The GUI remains alive briefly after paste so selection transfer can complete.
"""
import sys,threading,tempfile,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
import dictation as d
from native_ui import NativeUI
from app_store import AppStore
# Exercise real finishing, GUI handoff and clipboard/key delivery. Only speech
# inference is stubbed; real model/capture checks are performed independently.
root=Path(sys.argv[1]);expected=sys.argv[2]
d.app_store=AppStore(root)
d.save_transcript=lambda text:None
d.apply_dictionary=lambda text:text
d.state.update(recording=False,busy=True,continuous=False,model_ready=True)
class Conn:
 def send(self,msg):pass
 def recv(self):return 'text',expected
sess=d.AsrSession(Conn(),threading.Lock())
sess.frames=[np.random.default_rng(2).normal(0,.04,16000).astype('float32')]
sess._cursor=1;sess.submit(sess.frames[0]);d.session=sess;d.active_take_id=sess.id
ui=NativeUI(d.app_store,{'cancel':d.cancel},lambda:{})
d.overlay=ui

if len(sys.argv)<4 or sys.argv[3]!='none':ui.show('processing')
def finish():threading.Thread(target=d._finish_take,args=(sess,),daemon=True).start()
def poll():
 d.pump_ui(ui)
 if not d.state['busy']:
  (root/'result.json').write_text(json.dumps({'hidden':not ui.win.get_visible(),'status':d.app_store.recent()[0]['status']}))
  ui.after(1800,ui.destroy);return
 ui.after(30,poll)
ui.after(800,finish);ui.after(30,poll);ui.after(10000,ui.destroy)
ui.mainloop()
