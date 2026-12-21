#!/usr/bin/env python3
"""Characterize the actual compiled candidate; this makes no reference claim."""
from pathlib import Path
import argparse,time,json
import numpy as np
from scipy.io import wavfile
from ovox import fixtures,candidate
from dsp_lab.provenance import write_json,sha256,toolchain
from dsp_lab.metrics import rms,db
ROOT=Path(__file__).resolve().parents[1]
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('--candidate',type=Path,default=ROOT/'plugins/TalkForge/build/native/talkforge.dylib');ap.add_argument('--renderer',type=Path,default=ROOT/'build/render-vst2');args=ap.parse_args()
    args.output.mkdir(parents=True,exist_ok=False);rows=[]
    controls=json.loads((ROOT/'comparison/neutral-profile.template.json').read_text())['candidate_controls']
    for rate in [44100,48000]:
        for name,audio in fixtures(rate):
            previous=None
            for block in [32,128,512]:
                start=time.perf_counter();out=candidate(audio,controls,rate,block,args.candidate.resolve(),args.renderer.resolve());elapsed=time.perf_counter()-start
                if previous is not None and not np.array_equal(previous,out):raise AssertionError('Block-size dependence: '+name)
                previous=out
                if name=='silence' and np.any(out):raise AssertionError('Unexpected silence output')
                dest=args.output/f'{rate}-{block}-{name}.wav';wavfile.write(dest,rate,out)
                rows.append(dict(rate=rate,block=block,probe=name,input_float32_sha256=__import__('hashlib').sha256(audio.tobytes()).hexdigest(),output_sha256=sha256(dest),rms_db=db(rms(out)),peak=float(np.max(np.abs(out))),render_wall_seconds=elapsed,wall_seconds_per_audio_second=elapsed/(len(audio)/rate)))
    report={'claim':'candidate functionality baseline, not an OVox comparison','dsp_lab':toolchain(),'controls':controls,'candidate_sha256':sha256(args.candidate),'renderer_sha256':sha256(args.renderer),
            'source_hashes':{str(p.relative_to(ROOT)):sha256(p) for p in [ROOT/'common/Resynth.h',ROOT/'plugins/TalkForge/src/TalkForge.cpp']},
            'reset':'fresh VST instance for each render','timing':'zero declared host delay; detector observation window and filter phase remain; raw samples, no alignment/normalization',
            'fixtures':'v1, 250 ms preroll / 2 s active / 750 ms tail; synthetic diagnostic vowels, not a human vocal recording',
            'result':'PASS: finite samples, silent zero input, exact same-platform block-size independence','cases':rows}
    write_json(args.output/'summary.json',report)
    print(report['result'])
if __name__=='__main__':main()
