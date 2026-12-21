#!/usr/bin/env python3
"""OVox baseline adapter. DSP Lab owns hosting, signals, metrics and provenance."""
from pathlib import Path
import argparse,json,subprocess,sys
import numpy as np
from scipy.io import wavfile
from dsp_lab import signals
from dsp_lab.audio import read_float32_stereo
from dsp_lab.hosts import load_plugin,render_float32,apply_controls
from dsp_lab.provenance import write_json,sha256,toolchain,bundle_hashes
from dsp_lab.waveform import compare
ROOT=Path(__file__).resolve().parents[1]
REFERENCE='/Library/Audio/Plug-Ins/VST3/WaveShell1-VST3 17.1.vst3'

def fixtures(rate):
    # v1 is frozen: 250 ms silence + 2 s active + 750 ms tail, no normalization.
    t=signals.time_axis(rate,rate*2)
    vowel=sum(signals.tone(t,150*k,.12/k) for k in range(1,21))
    vowel*=signals.linear_fade(t,2,.02)
    probes={'vowel':signals.stereo(vowel),
            'tone':signals.generate('tone',sample_rate=rate,seconds=2,frequency=220,level_db=-18),
            'noise':signals.generate('noise',sample_rate=rate,seconds=2,level_db=-24,seed=4202),
            'silence':np.zeros((rate*2,2),np.float32)}
    for key,x in probes.items():
        yield key,np.concatenate([np.zeros((rate//4,2),np.float32),x,np.zeros((rate*3//4,2),np.float32)])

def inventory(args):
    # Runs as a child of the bounded discover command, so a hanging Waves scan
    # cannot stall a campaign or be mistaken for a valid reference capture.
    plugin=load_plugin(args.reference,plugin_name=args.component)
    result={'component':args.component,'is_instrument':plugin.is_instrument,'parameters':{}}
    for name,param in plugin.parameters.items():
        result['parameters'][name]={'value':str(getattr(plugin,name)),'descriptor':str(param)}
    write_json(args.output,result)

def candidate(audio,settings,rate,block,binary,renderer):
    spec=json.loads((ROOT/'plugins/TalkForge/parameters.json').read_text())
    names={p['id'] for p in spec if not p.get('telemetry')}
    if settings.keys()-names:raise ValueError('Unknown candidate controls: '+str(settings.keys()-names))
    values=[]
    for p in spec:
        v=settings.get(p['id'],p['default']);lo=p.get('min',0);hi=p.get('max',1 if p['kind']=='bool' else len(p.get('choices',[]))-1)
        if not isinstance(v,(int,float)) or not np.isfinite(v) or not lo<=v<=hi:raise ValueError('Invalid plain control: '+p['id'])
        values.append(str(v))
    # The renderer verifies plugin UID, channel/count contract and readback.
    return render_float32([renderer,binary,str(rate),str(block),*values],audio)

def capture_reference(args):
    # OVox-specific finite/raw-mute adapter. One host scan per suite, explicit
    # reset between cases; no Pedalboard automatic latency compensation.
    args.output.mkdir(parents=True,exist_ok=False)
    profile=json.loads(args.profile.read_text())
    plugin=load_plugin(args.reference,plugin_name=args.component)
    if plugin.is_instrument:raise ValueError('Expected OVox audio effect')
    hashes=bundle_hashes(args.reference)
    ovox_hashes=bundle_hashes('/Applications/Waves/Plug-Ins V17/OVox.bundle')
    for input_path in args.input:
        dest_dir=args.output/input_path.parent.name;dest_dir.mkdir()
        plugin.reset()
        readback=apply_controls(plugin,profile['reference_controls'],numeric_atol=profile.get('parameter_atol',.1))
        raw_readback={}
        for name in profile.get('reference_raw_mutes',[]):
            plugin.parameters[name].raw_value=0.
            raw_readback[name]=float(plugin.parameters[name].raw_value)
            if raw_readback[name]!=0:raise ValueError('Mute readback failed: '+name)
        audio=read_float32_stereo(input_path,args.rate)
        out=np.asarray(plugin(audio.T.copy(),args.rate,buffer_size=args.block,reset=False)).T
        if out.shape!=audio.shape or not np.isfinite(out).all():raise ValueError('Invalid OVox render')
        dest=dest_dir/'output.wav';wavfile.write(dest,args.rate,out.astype(np.float32))
        write_json(dest_dir/'manifest.json',{'status':'captured','dsp_lab':toolchain(),'plugin':args.reference,'component':args.component,
            'plugin_sha256':hashes,'ovox_bundle_sha256':ovox_hashes,
            'input_sha256':sha256(input_path),'output_sha256':sha256(dest),'sample_rate':args.rate,'block_size':args.block,
            'settings':profile['reference_controls'],'readback':readback,'raw_mute_readback':raw_readback,
            'reported_latency_samples':int(plugin.reported_latency_samples),'reset':'manual reset before case; one host instance per suite','host_latency_compensation':False,'normalization':'none',
            'initial_controls_snapshot':profile.get('reference_initial_snapshot',{})})

def main():
    ap=argparse.ArgumentParser();ap.add_argument('command',choices=['discover','_inventory','_capture','run'])
    ap.add_argument('--reference',default=REFERENCE);ap.add_argument('--component',default='OVox Stereo')
    ap.add_argument('--output',type=Path,required=True);ap.add_argument('--rate',type=int,default=48000);ap.add_argument('--block',type=int,default=128)
    ap.add_argument('--timeout',type=float,default=240);ap.add_argument('--profile',type=Path)
    ap.add_argument('--reference-archive',type=Path,help='Reuse this suite reference directory only after DSP Lab hash/settings validation')
    ap.add_argument('--input',type=Path,action='append',default=[])
    ap.add_argument('--candidate',type=Path,default=ROOT/'plugins/TalkForge/build/native/talkforge.dylib')
    ap.add_argument('--renderer',type=Path,default=ROOT/'build/render-vst2')
    args=ap.parse_args()
    if args.command=='_inventory':inventory(args);return
    if args.command=='_capture':capture_reference(args);return
    args.output.mkdir(parents=True,exist_ok=False)
    base={'dsp_lab':toolchain(),'source_revision':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
          'source_dirty':bool(subprocess.check_output(['git','status','--porcelain'],cwd=ROOT,text=True).strip()),
          'component':args.component,'reference':args.reference,'normalization':'none','fidelity_verdict':'baseline only; no equivalence threshold',
          'source_hashes':{str(p.relative_to(ROOT)):sha256(p) for p in [ROOT/'common/Resynth.h',ROOT/'plugins/TalkForge/src/TalkForge.cpp',Path(__file__)]}}
    try:
        if args.command=='discover':
            with (args.output/'host.log').open('wb') as log:
                subprocess.run([sys.executable,str(Path(__file__).resolve()),'_inventory','--reference',args.reference,'--component',args.component,'--output',str((args.output/'parameters.json').resolve())],stderr=log,stdout=log,timeout=args.timeout,check=True)
            write_json(args.output/'summary.json',{**base,'status':'discovered'});return
        if not args.profile:raise ValueError('Supply a reviewed profile with every reference control explicit; do not compare unknown defaults')
        profile=json.loads(args.profile.read_text())
        if profile.get('status')!='reviewed':raise ValueError('Profile has not been reviewed against actual host readbacks')
        # Explicit controls are validated by DSP Lab against the real host.
        base.update(profile=profile,sample_rate=args.rate,block_size=args.block,candidate_sha256=sha256(args.candidate),renderer_sha256=sha256(args.renderer),
                    reset='candidate fresh; reference manually reset between cases in one host instance',preroll_seconds=.25,tail_seconds=.75,latency_policy='raw timing; no gain, delay or polarity fitting')
        cases=list(fixtures(args.rate))
        cases += [(f'user-{i:02}',read_float32_stereo(p,args.rate)) for i,p in enumerate(args.input)]
        # Validate controls/binary before paying the cost of a Waves scan.
        candidate(np.zeros((1,2),np.float32),profile['candidate_controls'],args.rate,args.block,args.candidate.resolve(),args.renderer.resolve())
        inputs=[]
        for name,audio in cases:
            case=args.output/name;case.mkdir();input_path=(case/'input.wav').resolve();wavfile.write(input_path,args.rate,audio);inputs.append(input_path)
        command=[sys.executable,str(Path(__file__).resolve()),'_capture','--reference',args.reference,'--component',args.component,'--profile',str(args.profile.resolve()),'--rate',str(args.rate),'--block',str(args.block),'--output',str((args.output/'reference').resolve())]
        for p in inputs:command+=['--input',str(p)]
        reference_root=args.reference_archive.resolve() if args.reference_archive else args.output/'reference'
        if not args.reference_archive:
            with (args.output/'reference-host.log').open('wb') as log:subprocess.run(command,stdout=log,stderr=log,timeout=args.timeout,check=True)
        base['reference_archive']=str(reference_root.resolve())
        summaries=[]
        for (name,audio),input_path in zip(cases,inputs):
            case=args.output/name;reference_dir=reference_root/name
            from dsp_lab.archive import validate_capture_archive
            manifest=validate_capture_archive(reference_dir/'manifest.json',input_path,reference_dir/'output.wav',plugin_path=args.reference,
                expected={'settings':profile['reference_controls'],'sample_rate':args.rate,'block_size':args.block,'host_latency_compensation':False,'reset':'manual reset before case; one host instance per suite','normalization':'none','component':args.component},
                readback=profile['reference_controls'],numeric_atol=profile.get('parameter_atol',.1))
            if manifest['ovox_bundle_sha256']!=bundle_hashes('/Applications/Waves/Plug-Ins V17/OVox.bundle'):raise ValueError('OVox implementation changed since capture')
            if manifest['raw_mute_readback']!={k:0. for k in profile.get('reference_raw_mutes',[])}:raise ValueError('Raw mute policy mismatch')
            reference=read_float32_stereo(reference_dir/'output.wav',args.rate)
            rendered=candidate(audio,profile['candidate_controls'],args.rate,args.block,args.candidate.resolve(),args.renderer.resolve())
            wavfile.write(case/'candidate.wav',args.rate,rendered)
            raw=compare(reference,rendered,args.rate,0)
            row={'case':name,'input_sha256':sha256(input_path),'candidate_sha256':sha256(case/'candidate.wav'),'reported_reference_latency':manifest['reported_latency_samples'],'raw':raw}
            if 'measured_offset_frames' in profile:row['fixed_offset']=compare(reference,rendered,args.rate,int(profile['measured_offset_frames']))
            write_json(case/'comparison.json',row);summaries.append(row)
        write_json(args.output/'summary.json',{**base,'status':'measured','cases':summaries})
    except Exception as error:
        write_json(args.output/'failure.json',{**base,'status':'failed','error':str(error),'error_type':type(error).__name__});raise
if __name__=='__main__':main()
