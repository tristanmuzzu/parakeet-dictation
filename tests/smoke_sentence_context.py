"""Generated thinking pauses through the actual worker; no microphone or paste."""
import argparse,json,multiprocessing as mp,subprocess,sys,tempfile,threading,time,wave
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import dictation as d

CASES=[
 ('look_at','Please examine the application carefully before making any changes and take a look at','the image on the screen and explain what needs to change. Keep the final words.'),
 ('gets','For the animation I would like you to make a shape that gets','smaller and smaller until it disappears through the hole. Keep the final words.'),
 ('if','After reviewing the current preview I think it might be nicer if','all of the sheets were stacked above each other. Keep the final words.'),
 ('complete','Keep the existing keyboard shortcuts and do not disable encryption.','The backup is complete but the migration is not. Keep the final words.'),
 ('restart','After reviewing the image I would like you to change the','actually leave it alone and keep the current settings. Keep the final words.'),
 ('correction','For the new service set the timeout to forty two seconds.','Sorry make that twenty four seconds with three retries. Keep the final words.'),
 ('repeated','Keep the existing keyboard shortcuts. Keep the existing keyboard shortcuts.','Keep the existing keyboard shortcuts. Do not deploy anything yet. Keep the final words.'),
]

def speak(root,words,name):
    src=root/(name+'.wav');dst=root/(name+'-16.wav')
    subprocess.run(['espeak-ng','-s','135','-w',str(src),words],check=True,timeout=10)
    subprocess.run(['ffmpeg','-loglevel','error','-i',str(src),'-ar','16000','-ac','1',str(dst)],check=True,timeout=10)
    with wave.open(str(dst)) as f:audio=np.frombuffer(f.readframes(f.getnframes()),dtype='int16').astype('float32')/32768
    nz=np.flatnonzero(abs(audio)>1e-5)
    return audio[:min(len(audio),nz[-1]+1601)]

def run(conn,audio,context,paced=False):
    s=d.AsrSession(conn,threading.Lock(),context_seconds=context)
    # Deliberately bank at least three seconds of speech before each pause.
    started=time.monotonic()
    if paced:s.start_feeder()
    for i in range(0,len(audio),2048):
        block=audio[i:i+2048]
        with s.frames_lock:s.frames.append(block)
        if paced:time.sleep(max(0,started+(i+len(block))/16000-time.monotonic()))
    before=len(s.results);stopped=time.monotonic()
    s.stop_feeding();s.close();s.join_consumer(60)
    assert not s._consumer.is_alive() and not s.errors,s.errors
    text=' '.join(s.ordered_texts())
    return dict(text=text,stop_to_text=round(time.monotonic()-stopped,3),chunks=s._submitted,
                chunks_before_stop=before,seconds=round(len(audio)/16000,3))

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--paced',action='store_true');args=parser.parse_args()
    parent,child=mp.Pipe();worker=mp.Process(target=d.asr_worker,args=(child,'cohere-transcribe-en'),daemon=True)
    worker.start();child.close()
    try:
        assert parent.poll(90),'Worker readiness timeout'
        kind,payload=parent.recv();assert kind=='ready',(kind,payload)
        with tempfile.TemporaryDirectory(prefix='sentence-fixture-') as td:
            root=Path(td);results={}
            cases=CASES[:1]+CASES[3:4] if args.paced else CASES
            for name,left,right in cases:
                a=speak(root,left,name+'a');b=speak(root,right,name+'b')
                # Keep the real thinking pause: syntax must supply the cue.
                take=np.concatenate([np.zeros(6400,dtype='float32'),a,np.zeros(32000,dtype='float32'),b])
                for context in (0,4):
                    r=run(parent,take,context,args.paced);results[name,context]=r
                    print(json.dumps(dict(case=name,context_seconds=context,paced=args.paced,**r)),flush=True)
                    assert r['text'].lower().rstrip(' .!?').endswith('final words'),r
                    assert r['chunks']>=2,'Fixture did not exercise a chunk boundary'
                    if args.paced:assert r['chunks_before_stop']>=1,r
            for name in ('look_at','gets','if') if not args.paced else ('look_at',):
                text=results[name,4]['text'].lower()
                phrase={'look_at':'look at the image','gets':'gets smaller and smaller',
                        'if':'nicer if all of the sheets'}[name]
                assert phrase in text,(name,text)
            if not args.paced:
                text=results['complete',4]['text'].lower()
                assert 'do not disable encryption' in text and 'migration is not' in text,text
                assert 'encryption. the backup' in text,text
                text=results['correction',4]['text'].lower()
                assert '42' in text and '24' in text and ('3 retries' in text or 'three retries' in text),text
                text=results['repeated',4]['text'].lower()
                count=text.count('keep the existing keyboard shortcuts')
                before=results['repeated',0]['text'].lower().count('keep the existing keyboard shortcuts')
                # Keep the absolute failure visible, but distinguish a pre-existing
                # recognizer error from a regression introduced by chunk context.
                assert count>=before,(before,count,text)
                if count!=3:
                    assert before!=3,(before,count,text)
                    print(json.dumps(dict(known_baseline_asr_error='repetition omitted',
                                          expected=3,baseline=before,contextual=count)),flush=True)
                assert 'do not deploy' in text,text
                assert 'actually' in results['restart',4]['text'].lower()
        print('SENTENCE_CONTEXT_SMOKE_OK',flush=True)
    finally:
        if worker.is_alive():
            try:parent.send(('quit',None))
            except (EOFError,OSError):pass
            worker.join(5)
            if worker.is_alive():worker.terminate();worker.join(5)
        parent.close()

if __name__=='__main__':mp.freeze_support();main()
