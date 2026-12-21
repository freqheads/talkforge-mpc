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
for name,titles in [('TalkForge',['MAIN','VOICE','CARRIER','FORMANT','CONF']),('TalkForge Send',['SEND','SETUP'])]:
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
    for id in ['mode','mic','instrument','output','bus','conditioning','pre_shaping','shaping','missing'] if name=='TalkForge' else ['send','bus','track_output']:
        assert f'Parameter {indices[id]}' in live,id
    for n in walk(tree):
        if isinstance(n,dict) and n.get('handler')=='Show Overlay':assert n['additionalData'] in ['menu overlay','knob overlay','knob overlay bipolar']
    assert spec[0]['unit']=='dB' and not spec[0].get('telemetry')
    assert all(s.get('telemetry') for s in spec[22 if name=='TalkForge' else 3:])
    if name=='TalkForge':assert spec[indices['mode']]['choices']==['NuVo','NuWah','TazMania','TalkBox','Alien','AutoTalk']
    # Source-defined enabled/disabled panels must have both matching bindings.
    if name=='TalkForge':
        for id in ['conditioning','pre_shaping','shaping']:
            assert any(isinstance(n,str) and n==f'IndexedEnabling/0/2/Parameter {indices[id]}' for n in walk(tree))
    print(f'PASS {name}: navigation, parameter bindings, official logo, menu actions, disabled panels, no bypass/FX; SDK skin validator has no warnings')
