"""Isolated, same-audio model comparison; never records or changes live settings.

Run sequentially in a bounded scope. Native assets are explicitly supplied;
no downloads or remote code loading. Use --stream for native cached streaming.
"""
import argparse
import dataclasses
import json
import os
import multiprocessing as mp
from pathlib import Path
import resource
import sys
import tempfile
import threading
import time
import wave
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from smoke_prompt_quality import CASES, make_audio, errors, words
from benchmark_speech_models import CHALLENGES, challenge_audio


def read_audio(path):
    with wave.open(str(path)) as w:
        assert w.getframerate()==16000 and w.getnchannels()==1 and w.getsampwidth()==2
        return np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype('float32')/32768


def streaming_audio(args,td):
    clauses=CASES['deadline'] if args.long_stream else ['Please simplify the settings and keep the important controls within reach. Keep the final words.']
    audio=make_audio(td,clauses)
    take=audio if args.long_stream else np.concatenate([audio,np.zeros(16000,dtype='float32'),audio])
    if args.abrupt_stop:
        # Keep every nonzero speech sample and 100ms of trailing quiet.
        voiced=np.flatnonzero(np.abs(take)>1e-5)
        if voiced.size:take=take[:min(len(take),voiced[-1]+1+1600)]
    return take


def load_model(args):
    if args.model=='parakeet':
        os.environ['HF_HUB_OFFLINE']='1'
        from speech_models import load_speech_model
        model=load_speech_model('parakeet',Path(__file__).resolve().parents[1])
        return model,lambda a,lang:model.recognize(a,sample_rate=16000),lambda:None
    sys.path.insert(0,str(args.assets/'python'))
    os.environ['TRANSCRIBE_LIBRARY']=str(args.assets/'runtime/transcribe-native-linux-x86_64-cpu-vulkan/libtranscribe.so')
    import transcribe_cpp as t
    model=t.Model(args.gguf,backend=args.backend)
    session=model.session(n_threads=args.threads)
    def close():session.close();model.close()
    def language(lang):
        if args.language is not None:return args.language
        return {'en':'en-US','de':'de-DE'}.get(lang,lang) if args.model.startswith('nemotron') else lang
    def options():
        if args.decode_interval_ms is not None:
            return {'family':t.MoonshineStreamingOptions(min_decode_interval_ms=args.decode_interval_ms)}
        return {'family':t.ParakeetStreamOptions(att_context_right=args.right_context)} if args.right_context is not None else {}
    def recognize(audio,lang):
        if args.stream_corpus:
            with session.stream(language=language(lang),**options()) as stream:
                for i in range(0,len(audio),2560):stream.feed(audio[i:i+2560])
                stream.finalize()
                return stream.text().full
        return session.run(audio,language=language(lang),timestamps='none').text
    session.benchmark_language=language
    session.benchmark_options=options
    print(json.dumps(dict(runtime=t.native_version(),commit=t.native_commit(),backend=model.backend,
                          variant=model.variant,capabilities=dataclasses.asdict(model.capabilities))),flush=True)
    return session,recognize,close


def samples(args,td):
    for fixture in json.loads(args.fixtures.read_text()):
        yield fixture['id'],fixture.get('kind','natural'),fixture.get('language','en'),fixture['text'],read_audio(fixture['wav'])
    for name,clauses in CASES.items():
        yield name,'synthetic','en',' '.join(clauses),make_audio(td,clauses)
    for name,voice,reference in CHALLENGES:
        if args.english_only and voice=='de':continue
        yield name,'challenge','de' if voice=='de' else 'en',reference,challenge_audio(td,voice,reference)
    if args.critical:
        for name,reference in (
            ('numbers','Set the timeout to forty-two seconds. No, make it twenty-four seconds with three retries. Change the button to blue. Sorry, make it red. Do not disable encryption. Keep these final five words.'),
            ('technical','The backup is complete, but the migration is not. Before editing another file, explain whether the failure comes from authentication or authorization. Preserve the existing keyboard shortcuts. Do not deploy anything yet.')):
            yield name,'critical','en',reference,challenge_audio(td,'en-gb',reference)
    yield 'silence','silence','en','',np.zeros(16000,dtype='float32')
    yield 'quiet_noise','silence','en','',np.random.default_rng(7).normal(0,.002,32000).astype('float32')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--model',required=True)
    p.add_argument('--assets',type=Path,default=Path('/home/tristan/data/parakeet-dictation/speech/expanded-2026-09-30'))
    p.add_argument('--gguf',type=Path)
    p.add_argument('--backend',default='cpu',choices=['cpu','vulkan'])
    p.add_argument('--threads',type=int,default=4)
    p.add_argument('--fixtures',type=Path,default=Path('.local-speech/benchmark/fixtures.json'))
    p.add_argument('--english-only',action='store_true')
    p.add_argument('--stream',action='store_true')
    p.add_argument('--stream-corpus',action='store_true')
    p.add_argument('--right-context',type=int)
    p.add_argument('--decode-interval-ms',type=int)
    p.add_argument('--buffered-stream',action='store_true')
    p.add_argument('--stream-only',action='store_true')
    p.add_argument('--case',action='append',help='Run only these named cases for diagnosis')
    p.add_argument('--language',help='Override all language hints; use auto only when supported')
    p.add_argument('--critical',action='store_true')
    p.add_argument('--abrupt-stop',action='store_true')
    p.add_argument('--long-stream',action='store_true')
    args=p.parse_args();started=time.monotonic()
    print(json.dumps(dict(configuration={k:str(v) if isinstance(v,Path) else v for k,v in vars(args).items()})),flush=True)
    model,recognize,close=load_model(args)
    rows=[]
    try:
        recognize(np.zeros(16000,dtype='float32'),'en')
        print(json.dumps(dict(event='ready',model=args.model,seconds=time.monotonic()-started)),flush=True)
        with tempfile.TemporaryDirectory(prefix='dictation-public-bench-') as td:
            for name,kind,lang,reference,audio in ([] if args.stream_only else samples(args,Path(td))):
                if args.case and name not in args.case:continue
                started=time.monotonic()
                try:text=recognize(audio,lang);failure=None
                except Exception as e:text='';failure=type(e).__name__+': '+str(e)
                row=dict(case=name,kind=kind,model=args.model,reference=reference,text=text,failure=failure,
                         audio_seconds=round(len(audio)/16000,3),seconds=round(time.monotonic()-started,3),
                         word_errors=errors(words(reference),words(text)),reference_words=len(words(reference)))
                rows.append(row);print(json.dumps(row,ensure_ascii=False),flush=True)
                if failure:break
            if args.buffered_stream:
                import dictation as d
                parent,child=mp.Pipe()
                def worker():
                    try:
                        while True:
                            msg=child.recv();kind=msg[0]
                            if kind=='quit':break
                            try:
                                audio,sr=msg[1:]
                                child.send(('text',recognize(audio,'en')))
                            except Exception as e:child.send(('asr_error',str(e)))
                    finally:child.close()
                thread=threading.Thread(target=worker,daemon=True);thread.start()
                session=None
                try:
                    take=streaming_audio(args,Path(td))
                    session=d.AsrSession(parent,threading.Lock());session.start_feeder();started=time.monotonic()
                    for i in range(0,len(take),2048):
                        block=take[i:i+2048]
                        with session.frames_lock:session.frames.append(block)
                        time.sleep(max(0,started+(i+len(block))/16000-time.monotonic()))
                    before=len(session.results);stopped=time.monotonic()
                    session.stop_feeding();session.close();session.join_consumer(90)
                    assert not session._consumer.is_alive(),'Buffered consumer unfinished'
                    text=' '.join(session.ordered_texts())
                    print(json.dumps(dict(buffered_stream=True,model=args.model,audio_seconds=len(take)/16000,
                        stop_to_text=time.monotonic()-stopped,chunks_before_stop=before,errors=session.errors,
                        text=text,ending_preserved=text.lower().rstrip(' .!?').endswith('final words'))),flush=True)
                finally:
                    if session is not None:
                        session.stop_feeding();session.close();session.join_consumer(90)
                    parent.send(('quit',None));thread.join(5);parent.close()
                    assert not thread.is_alive(),'Owned model thread did not exit'
            if args.stream:
                # Pace calls against audio availability, recording any backlog rather
                # than hiding it by sleeping after inference. Native feeds are serial.
                take=streaming_audio(args,Path(td))
                with model.stream(language=model.benchmark_language('en'),**model.benchmark_options()) as stream:
                    started=time.monotonic();updates=0;feed_compute=0
                    for i in range(0,len(take),2560):
                        block=take[i:i+2560]
                        time.sleep(max(0,started+(i+len(block))/16000-time.monotonic()))
                        t0=time.monotonic();u=stream.feed(block);feed_compute+=time.monotonic()-t0
                        updates+=int(u.result_changed)
                    audio_end=started+len(take)/16000
                    before=stream.text().full
                    stream.finalize();after=time.monotonic();text=stream.text().full
                    print(json.dumps(dict(stream=True,model=args.model,audio_seconds=len(take)/16000,
                        stop_to_text=after-audio_end,feed_compute=feed_compute,updates=updates,
                        before_stop=before,text=text,ending_preserved=text.lower().rstrip(' .!?').endswith('final words'))),flush=True)
        for kind in sorted(set(r['kind'] for r in rows)):
            rs=[r for r in rows if r['kind']==kind]
            print(json.dumps(dict(summary=kind,model=args.model,word_errors=sum(r['word_errors'] for r in rs),
                reference_words=sum(r['reference_words'] for r in rs),seconds=round(sum(r['seconds'] for r in rs),3),
                audio_seconds=round(sum(r['audio_seconds'] for r in rs),3),failures=sum(bool(r['failure']) for r in rs),
                peak_rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)),flush=True)
    finally:close()

if __name__=='__main__':main()
