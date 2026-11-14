"""Same-audio warm CPU comparison. Public fixtures + generated prompt cases.

Run each model in its own memory/CPU-limited process. Does not record, paste,
change preferences or download assets. Reports WER, time and peak resident RAM.
"""
import argparse
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import tempfile
import time
import wave
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from smoke_prompt_quality import CASES, make_audio, errors, words

CHALLENGES = (
    ('negation','en-gb','Do not delete the backup. Disable the preview, but do not disable authentication. Explain the cause before editing another file. Keep the final words.'),
    ('german','de','Bitte ändere nur die Farbe der Schaltfläche. Lösche keine Dateien und veröffentliche die Anwendung noch nicht. Prüfe zuerst die Tastenkombinationen. Erkläre die Ursache, bevor du eine andere Datei bearbeitest.'),
    ('german_correction','de','Stelle das Zeitlimit auf zweiundvierzig Sekunden. Nein, ich meine vierundzwanzig Sekunden. Die Anzahl der Versuche bleibt bei drei. Bewahre die letzten Wörter.'),
)


def challenge_audio(directory, voice, text):
    original,wav=directory/'challenge.wav',directory/'challenge16.wav'
    subprocess.run(['espeak-ng','-v',voice,'-s','155','-w',str(original),text],check=True,timeout=10)
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',str(original),'-ar','16000','-ac','1',str(wav)],check=True,timeout=10)
    with wave.open(str(wav)) as w:
        return np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype('float32')/32768


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model',choices=('parakeet','parakeet-unified','nemotron-3.5','nemotron-en','qwen-asr-0.6b','qwen-asr-1.7b','whisper-turbo'),required=True)
    parser.add_argument('--fixtures',type=Path,default=Path('.local-speech/benchmark/fixtures.json'))
    args=parser.parse_args()
    if not args.fixtures.is_file():
        parser.error('Missing public fixtures; run tools/prepare_speech_benchmark.py first')
    started=time.monotonic()
    if args.model in ('parakeet','parakeet-unified'):
        os.environ['HF_HUB_OFFLINE']='1'
        from speech_models import load_speech_model
        model=load_speech_model(args.model,Path(__file__).resolve().parents[1])
    elif args.model=='whisper-turbo':
        from whisper_speech import WhisperSpeech
        model=WhisperSpeech(Path(__file__).resolve().parents[1])
    elif args.model.startswith('qwen-asr-'):
        from qwen_speech import QwenSpeech
        model=QwenSpeech(Path(__file__).resolve().parents[1],args.model)
    else:
        from native_speech import NativeSpeech
        model=NativeSpeech(Path('.local-speech')/(args.model+'.json'))
    model.recognize(np.zeros(16000,dtype='float32'),sample_rate=16000)
    print(json.dumps(dict(event='ready',model=args.model,seconds=round(time.monotonic()-started,3))),flush=True)
    rows=[]
    try:
        with tempfile.TemporaryDirectory(prefix='parakeet-model-bench-') as td:
            samples=[]
            if args.fixtures.exists():
                for f in json.loads(args.fixtures.read_text()):
                    with wave.open(f['wav']) as w:
                        audio=np.frombuffer(w.readframes(w.getnframes()),dtype='int16').astype('float32')/32768
                    samples.append((f['id'],'natural',f['text'],audio))
            for name,clauses in CASES.items():
                samples.append((name,'synthetic',' '.join(clauses),make_audio(Path(td),clauses)))
            for name,voice,reference in CHALLENGES:
                samples.append((name,'challenge',reference,challenge_audio(Path(td),voice,reference)))
            samples.append(('silence','silence','',np.zeros(16000,dtype='float32')))
            samples.append(('quiet_noise','silence','',np.random.default_rng(7).normal(0,.002,32000).astype('float32')))
            for name,kind,reference,audio in samples:
                t=time.monotonic();text=model.recognize(audio,sample_rate=16000);elapsed=time.monotonic()-t
                row=dict(case=name,kind=kind,model=args.model,reference=reference,text=text,
                         audio_seconds=round(len(audio)/16000,3),seconds=round(elapsed,3),
                         word_errors=errors(words(reference),words(text)),reference_words=len(words(reference)))
                rows.append(row);print(json.dumps(row),flush=True)
            rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
            if hasattr(model,'process') and model.process is not None:
                # Include the native runtime, not just its tiny Python client.
                for line in Path(f'/proc/{model.process.pid}/status').read_text().splitlines():
                    if line.startswith('VmHWM:'): rss+=int(line.split()[1])/1024
            for kind in ('natural','synthetic','challenge','silence'):
                group=[r for r in rows if r['kind']==kind]
                print(json.dumps(dict(summary=kind,model=args.model,
                    word_errors=sum(r['word_errors'] for r in group),reference_words=sum(r['reference_words'] for r in group),
                    seconds=round(sum(r['seconds'] for r in group),3),audio_seconds=round(sum(r['audio_seconds'] for r in group),3),
                    peak_rss_mib=round(rss,1))),flush=True)
    finally:
        if hasattr(model,'close'):model.close()


if __name__=='__main__':main()
