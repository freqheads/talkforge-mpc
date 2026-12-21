#!/usr/bin/env python3
"""Stable parameter inventory shared by code, skin generation and documentation."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]
def continuous(id,name,lo,hi,default,unit='',decimals=1,log=False):
    return dict(id=id,name=name,kind='log' if log else 'float',min=lo,max=hi,default=default,unit=unit,decimals=decimals)
def choice(id,name,choices,default=0):return dict(id=id,name=name,kind='choice',choices=choices,default=default)
def switch(id,name):return dict(id=id,name=name,kind='bool',default=0)
BUS=[f'Bus {i}' for i in range(1,9)]
MAIN=[continuous('output','Effect Out',-60,12,-1,'dB'),continuous('mic','Mic In',-60,24,-6,'dB'),continuous('instrument','Instrument In',-60,24,-9,'dB'),
choice('mode','Program',['NuVo','NuWah','TazMania','TalkBox','Alien','AutoTalk']),choice('bus','Voice Receive',BUS),
switch('conditioning','Conditioning'),continuous('high_pass','High-pass',20,1000,80,'Hz',0,True),continuous('gate','Gate',-80,0,-48,'dB'),continuous('attack','Attack',.1,100,5,'ms',1,True),continuous('release','Release',10,2000,140,'ms',0,True),
switch('pre_shaping','Pre-shaping'),continuous('low_cut','Low Cut',20,1000,20,'Hz',0,True),continuous('high_cut','High Cut',1000,20000,18000,'Hz',0,True),continuous('drive','Drive',0,100,0,'%',0),continuous('tone','Tone',-12,12,0,'dB'),
switch('shaping','Shaping'),continuous('shift','Shift',-12,12,0,'st'),continuous('tilt','Spectral Tilt',-12,12,0,'dB'),continuous('emphasis','Emphasis',0,100,0,'%',0),continuous('smoothing','Smoothing',0,100,0,'%',0),
choice('source','Instrument Source',['Plugin input']),choice('missing','Missing Voice',['Silence wet signal','Dry instrument'])]
SEND=[continuous('send','Send Level',-60,12,0,'dB'),choice('bus','Destination',BUS),choice('track_output','Track Output',['Mute','Thru'])]
def telemetry(params,send=False):
    for id,name in [('input_peak','Input Peak'),('instrument_peak','Inst Peak'),('output_peak','Output Peak')]:
        params.append(dict(continuous(id,name,0,1,0,'',3),telemetry=True))
    params.append(dict(choice('connection','Connection',['Disconnected','Connected','Bus busy','Unavailable']),telemetry=True))
    for i in range(16):params.append(dict(continuous(f'band_{i}',f'Band {i+1}',0,1,0,'',3),telemetry=True))
    for channel in ['voice','carrier']:
        for i in range(32):params.append(dict(continuous(f'{channel}_wave_{i}',f'{channel.title()} {i+1}',0,1,0,'',3),telemetry=True))
    return params
# Append after the 0.1 telemetry region: existing automation indices never move.
RESYNTH=[
choice('voice_source','Voice Input',['Track','Send Bus']),
choice('synth_source','Synth Input',['Internal','Track']),
choice('note_source','Note Source',['Voice','Fixed','MIDI','Auto']),
continuous('fixed_note','Fixed Note',36,84,60,'MIDI',0),
choice('root','Root',['C','C#','D','D#','E','F','F#','G','G#','A','A#','B']),
choice('scale','Scale',['Chromatic','Major','Minor','Pentatonic']),
continuous('glide','Glide',1,500,35,'ms',0,True),
continuous('tracking','Confidence',0.2,0.95,0.65,'',2),
continuous('tune1','Layer 1 Tune',-24,24,0,'st',0),continuous('tune2','Layer 2 Tune',-24,24,12,'st',0),
continuous('formant1','Layer 1 Formant',-12,12,0,'st'),continuous('formant2','Layer 2 Formant',-12,12,0,'st'),
continuous('level1','Layer 1 Gain',-60,6,0,'dB'),continuous('level2','Layer 2 Gain',-60,6,-12,'dB'),
choice('wave1','Layer 1 Shape',['Sine','Triangle','Saw','Pulse'],2),choice('wave2','Layer 2 Shape',['Sine','Triangle','Saw','Pulse'],3),
continuous('fine1','Layer 1 Fine',-100,100,0,'ct',0),continuous('fine2','Layer 2 Fine',-100,100,7,'ct',0),
continuous('width1','Layer 1 Pulse',5,95,50,'%',0),continuous('width2','Layer 2 Pulse',5,95,50,'%',0),
continuous('focus','Focus',500,5000,1800,'Hz',0,True),continuous('resonance','Formant Q',0.3,4,1.4,'',2),
continuous('speed','Formant Speed',0.1,500,10,'ms',1,True),continuous('dynamics','Voice Dynamics',0,200,100,'%',0),
continuous('dry_voice','Voice',-60,6,-60,'dB'),continuous('dry_synth','Synth',-60,6,-60,'dB'),continuous('wet','Resynth',-60,6,0,'dB'),
continuous('sibilance','Sibilance',-60,6,-18,'dB'),
continuous('pan1','Layer 1 Pan',-100,100,-15,'%',0),continuous('pan2','Layer 2 Pan',-100,100,15,'%',0),
continuous('lfo_rate','LFO Rate',0.05,20,0.5,'Hz',2,True),continuous('lfo_depth','LFO Amount',0,100,0,'%',0),
choice('lfo_target','LFO Target',['Formant','Pitch','Pan']),
continuous('env_depth','Envelope Amount',-12,12,0,'st'),
choice('chord','Chord',['Single','Octave','Fifth','Major','Minor']),
continuous('arp_rate','Arp Rate',0.25,16,2,'Hz',2,True),choice('arp','Arpeggiator',['Off','Up','Down']),
continuous('detected_note','Detected Note',0,127,0,'MIDI',1),continuous('pitch_confidence','Pitch Confidence',0,1,0,'',2),
]
for p in RESYNTH[-2:]:p['telemetry']=True
def declaration(p):
    q=lambda v:json.dumps(v)
    if p['kind']=='choice':return f'mpc::choiceParam({q(p["id"])},{q(p["name"])},{{{",".join(map(q,p["choices"]))}}},{p["default"]})'
    if p['kind']=='bool':return f'mpc::boolParam({q(p["id"])},{q(p["name"])},false)'
    f='logParam' if p['kind']=='log' else 'floatParam'
    return f'mpc::{f}({q(p["id"])},{q(p["name"])},{float(p["min"])}f,{float(p["max"])}f,{float(p["default"])}f,{q(p["unit"])},{p["decimals"]})'
def write(name,params):
    project=ROOT/'plugins'/name
    (project/'parameters.json').write_text(json.dumps(params,indent=2)+'\n')
    out=['// Generated by scripts/define_parameters.py. Do not reorder released IDs.','#pragma once','#include "mpc_plugin.h"','namespace controls {','enum Index {']
    out += [f'    {p["id"]} = {i},' for i,p in enumerate(params)]
    out += [f'    count = {len(params)}','};','inline void declare(mpc::Plugin& plugin) {']
    for p in params:
        if p.get('telemetry'):out += [f'    {{ auto p={declaration(p)}; p.automatable=false; p.readOnly=true; plugin.addParam(p); }}']
        else:out += [f'    plugin.addParam({declaration(p)});']
    out += ['}','} // namespace controls']
    (project/'src/Parameters.h').write_text('\n'.join(out)+'\n')
    manifest=json.loads((project/'plugin.json').read_text());manifest.update(version='0.2.0',url='https://github.com/freqheads/talkforge-mpc',description='Voice-driven dual-layer resynthesis; experimental OVox comparison target.' if name=='TalkForge' else 'Companion voice send for TalkForge.')
    names={p['id']:i for i,p in enumerate(params)}
    ids=['mic','tune1','formant1'] if name=='TalkForge' else ['send','bus','track_output']
    manifest['knobs']=[dict(parameter=names[id],label={'instrument':'Inst','track_output':'TrackOut'}.get(id,id.title())) for id in ids]
    manifest['shiftKnobs']=[dict(parameter=names[id],label=id.title()) for id in (['output','bus','missing'] if name=='TalkForge' else [])]
    (project/'plugin.json').write_text(json.dumps(manifest,indent=2)+'\n')
if __name__=='__main__':
    write('TalkForge',telemetry(MAIN)+RESYNTH);write('TalkForge Send',telemetry(SEND,True))
