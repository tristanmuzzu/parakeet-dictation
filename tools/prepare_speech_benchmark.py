"""Download six public LibriSpeech test clips; never access private recordings.

Requires ffmpeg. References/IDs are stored with the fixtures for repeat runs.
"""
import json
from pathlib import Path
import subprocess
import urllib.request

ROOT = Path(__file__).resolve().parents[1]/'.local-speech'/'benchmark'
URL = ('https://datasets-server.huggingface.co/rows?dataset='
       'hf-internal-testing/librispeech_asr_dummy&config=clean&split=validation&offset=0&length=6')


def main():
    ROOT.mkdir(parents=True,exist_ok=True)
    with urllib.request.urlopen(URL,timeout=30) as response:
        rows = json.load(response)['rows']
    fixtures = []
    for entry in rows:
        row = entry['row']
        # API IDs become filenames; reject anything other than the known format.
        name = row['id']
        if not name or any(c not in '0123456789-' for c in name):
            raise ValueError('Unexpected public sample ID')
        source = ROOT/(name+'.source')
        wav = ROOT/(name+'.wav')
        with urllib.request.urlopen(row['audio'][0]['src'],timeout=30) as response:
            source.write_bytes(response.read())
        subprocess.run(['ffmpeg','-y','-loglevel','error','-i',str(source),
                        '-ac','1','-ar','16000','-c:a','pcm_s16le',str(wav)],check=True,timeout=30)
        source.unlink()
        fixtures.append(dict(id=name,text=row['text'],wav=str(wav)))
    (ROOT/'fixtures.json').write_text(json.dumps(fixtures,indent=2)+'\n')
    print('Prepared',len(fixtures),'public clips in',ROOT)


if __name__ == '__main__': main()
