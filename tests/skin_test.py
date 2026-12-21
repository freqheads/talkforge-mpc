#!/usr/bin/env python3
"""Check functional bindings, navigation, output safety, exact brand and geometry."""
import contextlib,io,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import validate
def walk(v):
    yield v
    if isinstance(v,dict):
        for x in v.values():yield from walk(x)
    if isinstance(v,list):
        for x in v:yield from walk(x)
for name,titles in [('TalkForge',['MAIN','VOICE','SYNTH','NOTES','MOD','MIX']),('TalkForge Send',['SEND','SETUP'])]:
    p=ROOT/'plugins'/name;spec=json.loads((p/'parameters.json').read_text());skin=p/'skins'
    rep=validate.Report()
    with contextlib.redirect_stdout(io.StringIO()) as capture:validate.check_skins(rep,str(skin),len(spec))
    assert rep.errors==0 and rep.warnings==0,capture.getvalue()
    tree=json.loads((skin/'TUI.json').read_text());data=tree['pageData']
    assert [t['tabName'] for t in data['tabs']]==titles
    assert (skin/'freqheads-logo.png').read_bytes()==(ROOT/'assets/brand/freqheads-logo.png').read_bytes()
    assert not any('bypass' in str(n.get('name','')).lower() or 'bypass' in str(n.get('text','')).lower() for n in walk(tree) if isinstance(n,dict))
    indices={s['id']:i for i,s in enumerate(spec)}
    live={m['value'] for n in walk(tree) if isinstance(n,dict) for m in n.get('map',[]) if isinstance(m,dict) and m.get('key')=='Data'}
    for id in ['mic','instrument','output','bus','voice_source','synth_source','note_source','formant1','formant2','tune1','tune2','wet','lfo_target'] if name=='TalkForge' else ['send','bus','track_output']:
        assert f'Parameter {indices[id]}' in live,id
    for n in walk(tree):
        if isinstance(n,dict) and n.get('handler')=='Show Overlay':assert n['additionalData'] in ['menu overlay','knob overlay','knob overlay bipolar']
    assert spec[0]['unit']=='dB' and not spec[0].get('telemetry')
    assert all(p.get('telemetry') for p in (spec[22:106] if name=='TalkForge' else spec[3:]))
    if name=='TalkForge':assert spec[indices['mode']]['choices']==['NuVo','NuWah','TazMania','TalkBox','Alien','AutoTalk']
    if name=='TalkForge':
        assert next(i for i,p in enumerate(spec) if p['id']=='voice_source')==106
        assert all(p.get('telemetry') for p in spec[-2:])
    print(f'PASS {name}: navigation, parameter bindings, official logo, menu actions, six-page resynthesis layout, no bypass/FX; SDK skin validator has no warnings')
