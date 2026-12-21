#!/usr/bin/env python3
"""Build deterministic, fully parameter-bound native MPC skins.

No screenshot is used as a background: labels, values, controls and meters are
separate components. Film strips supply the metal surfaces, never the values.
"""
from pathlib import Path
import sys,json,math,shutil
import numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import gen_ui as u
O=u.obj
AMBER=(229,99,137,255); TEXT='ffeceaf2'; MUTED='ffa8a5b5'
STYLE=dict(accent='ffe56389',background='ff17171f',text=TEXT,muted=MUTED)
FRAMES=49
def font(n,bold=False):return ImageFont.truetype(str(ROOT/'tools/fonts'/('TitilliumWeb-SemiBold.ttf' if bold else 'TitilliumWeb-Regular.ttf')),n)
def rect(x,y,w,h):return f'{x} {y} {w} {h}'
def put(o,k,v):
    for i,(key,_) in enumerate(o):
        if key==k:o[i]=(k,v);return
    o.append((k,v))
def get(o,k):return next(v for key,v in o if key==k)
def image_data(file,frames=1):return O(('version',2),('imageType','FilmStrip'),('image',file),('numFrames',frames),('handleName','Data'),('colour','0'))
def label(name,text,bounds,size=24,colour=TEXT,param=0,kind='Text',center=False):
    return u.entry(name,'Label',u.label_data(kind,colour,size,'horizontallyCentred verticallyCentred' if center else 'left',text if kind=='Text' else None,weight='SemiBold'),bounds,'No','Show','Always',remap=[] if param is None else [('Data',f'Parameter {param}')])
def pic(name,file,bounds,param=0,frames=1,invalidating=None):return u.entry(name,'Image',image_data(file,frames),bounds,'No','Show','Always',remap=[('Data',f'Parameter {param}')],invalidating=invalidating)
def panel(draw,box):draw.rounded_rectangle(box,radius=12,fill=(31,31,33,230),outline=(99,99,101,255),width=2)
def write_texture(out):
    im=Image.new('RGBA',(1280,628),(23,23,31,255));d=ImageDraw.Draw(im)
    for y in range(90,628):
        v=int(26+8*y/628);d.line((0,y,1280,y),fill=(v,v,v+9,255))
    d.line((24,88,1256,88),fill=(76,74,91,255),width=1)
    # Original perspective grid; no Waves artwork is reused.
    for x in range(-800,2200,100):d.line((640,260,x,628),fill=(32,65,75,255),width=1)
    for y in [420,452,492,544,612]:d.line((0,y,1280,y),fill=(32,65,75,255),width=1)
    im.save(out/'surface.png')
def knob_strip(out,size,bipolar=False,violet=False):
    canvas=Image.new('RGBA',(size,size*FRAMES));cx=(size-1)/2;pad=size*.12
    for i in range(FRAMES):
        im=Image.new('RGBA',(size,size));d=ImageDraw.Draw(im);end=135+270*i/(FRAMES-1)
        d.ellipse((pad+2,pad+7,size-pad+2,size-pad+7),fill=(5,5,9,200))
        d.ellipse((pad,pad,size-pad,size-pad),fill=(19,19,26,255),outline=(95,89,108,255),width=2)
        d.arc((3,3,size-4,size-4),135,405,fill=(71,66,84,255),width=5)
        a=270 if bipolar else 135
        if abs(end-a)>.01:d.arc((3,3,size-4,size-4),min(a,end),max(a,end),fill=(179,146,209,255) if violet else AMBER,width=5)
        inset=pad+size*.065
        for y in range(int(inset),int(size-inset)):
            # Pink and mauve family, matching the dual-layer visual hierarchy.
            t=(y-inset)/(size-2*inset);color=(int(146-37*t),int(101-20*t),int(169-34*t),255) if violet else (int(193-54*t),int(76-15*t),int(117-18*t),255)
            half=math.sqrt(max(0,((size-2*inset)/2)**2-(y-cx)**2));d.line((cx-half,y,cx+half,y),fill=color)
        angle=math.radians(end);r=size*.29
        d.line((cx, cx,cx+r*math.cos(angle),cx+r*math.sin(angle)),fill=(14,13,22,255),width=max(3,size//30))
        canvas.alpha_composite(im,(0,i*size))
    canvas.save(out/f'{"violet-" if violet else ""}knob-{size}-{"bi" if bipolar else "uni"}.png')
def fader_strip(out,w,h):
    im=Image.new('RGBA',(w,h*FRAMES))
    for i in range(FRAMES):
        f=Image.new('RGBA',(w,h));d=ImageDraw.Draw(f);y=h//2;x=16+(w-32)*i/(FRAMES-1)
        d.rounded_rectangle((8,y-5,w-8,y+5),radius=5,fill=(8,8,10,255),outline=(95,95,100,255))
        d.rounded_rectangle((9,y-4,max(10,x),y+4),radius=3,fill=AMBER)
        for px in range(-10,11):
            v=int(140+65*math.cos(px/14));d.line((x+px,y-23,x+px,y+23),fill=(v,v,v+2,255))
        d.rounded_rectangle((x-11,y-24,x+11,y+24),radius=4,outline=(235,235,235,255),width=1)
        im.alpha_composite(f,(0,i*h))
    im.save(out/f'fader-{w}-{h}.png')
def button(out,w,h,on=False):
    im=Image.new('RGBA',(w,h));d=ImageDraw.Draw(im)
    for y in range(h):
        v=int(54-20*y/h);d.line((0,y,w,y),fill=(v,v,v+2,255))
    mask=Image.new('L',(w,h));ImageDraw.Draw(mask).rounded_rectangle((0,0,w-1,h-1),radius=10,fill=255);im.putalpha(mask)
    d.rounded_rectangle((1,1,w-2,h-2),radius=10,outline=AMBER if on else (160,160,165,255),width=2)
    im.save(out/f'button-{w}-{h}-{"on" if on else "off"}.png')
def telemetry_strips(out):
    for name,w,h,vertical in [('spectrum',10,312,True),('wave',22,112,True),('meter',264,24,False)]:
        im=Image.new('RGBA',(w,h*FRAMES))
        for i in range(FRAMES):
            d=ImageDraw.Draw(im);y0=i*h;level=i/(FRAMES-1)
            if name=='spectrum':
                d.rectangle((0,y0,w-1,y0+h-1),fill=(18,22,22,255));top=y0+h-int((h-8)*level)
                if level:d.rectangle((1,top,w-2,y0+h-1),fill=AMBER);d.line((0,max(y0,top-5),w-1,max(y0,top-5)),fill=(255,215,100,255),width=2)
            elif name=='wave':
                mid=y0+h//2;amp=max(1,int((h//2-2)*level));d.rounded_rectangle((2,mid-amp,w-3,mid+amp),radius=2,fill=AMBER)
            else:
                for bar in range(44):
                    x=bar*6;d.rounded_rectangle((x,y0+2,x+3,y0+h-3),radius=1,fill=AMBER if bar<level*44 else (62,62,65,255))
        im.save(out/f'{name}.png')
def build(name):
    project=ROOT/'plugins'/name;out=project/'skins';out.mkdir(exist_ok=True)
    specs=json.loads((project/'parameters.json').read_text());P={p['id']:i for i,p in enumerate(specs)}
    write_texture(out)
    for size in [128,136,176]:
        for bi in [False,True]:
            knob_strip(out,size,bi);knob_strip(out,size,bi,True)
    for w,h in [(176,64),(680,80)]:fader_strip(out,w,h)
    for w,h in [(928,72),(464,72),(928,64),(440,64),(288,64),(760,72),(224,64),(280,64)]:
        for on in [False,True]:button(out,w,h,on)
    Image.new('RGBA',(8,8),(0,0,0,0)).save(out/'hit_area.png')
    Image.new('RGBA',(1,2),(0,0,0,0)).save(out/'invisible.png')
    Image.new('RGBA',(1,1),(22,22,24,145)).save(out/'disabled.png')
    shutil.copyfile(ROOT/'assets/brand/freqheads-logo.png',out/'freqheads-logo.png')
    chev=Image.new('RGBA',(32,24));ImageDraw.Draw(chev).line((3,5,16,22,29,5),fill=(246,245,240,255),width=4);chev.save(out/'chevron.png')
    telemetry_strips(out)
    defs=[];bindings=[];tabs=[];contracts=[]
    def define(key,children,actions=(),ignore=False):defs.append((key,u.component_definition(list(actions),children,'00000000',ignore_mouse=ignore)))
    def component(key,idx,box,visible=None):return u.entry(key,key,O(('version',1),('handleName','Data')),box,'Yes','Hide','Always',remap=[('Data',f'Parameter {idx}')],invalidating=visible)
    def text(children,text,x,y,w,h=36,size=24,color=TEXT,center=False):children.append(label(text,text,rect(x,y,w,h),size,color,center=center))
    def dynamic(children,id,x,y,w,h=36,size=26,kind='Value',center=False):children.append(label(id,None,rect(x,y,w,h),size,param=P[id],kind=kind,center=center))
    def panel_image(children,key,x,y,w,h):
        im=Image.new('RGBA',(w,h));panel(ImageDraw.Draw(im),(1,1,w-2,h-2));im.save(out/(key+'.png'));children.append(pic(key,key+'.png',rect(x,y,w,h)))
    def knob(children,id,x,y,w=232,h=224,size=136):
        idx=P[id];p=specs[idx];bipolar=p.get('min',0)<0 and p.get('max',0)>0 and p.get('default')==0
        key=f'control-{id}-{w}-{h}'
        child=[u.focus_child(STYLE,(w,h)),label('caption',(p['name'].upper() if w>200 else p['name'].upper().replace('LAYER 1 ','').replace('LAYER 2 ','')),rect(0,0,w,36),24,center=True),label('value',None,rect(0,38,w,44),32,kind='Value',center=True,param=None),u.entry('metal knob','Knob',u.knob_filmstrip_data(f'{"violet-" if id.endswith("2") else ""}knob-{size}-{"bi" if bipolar else "uni"}.png',FRAMES),rect((w-size)//2,84,size,size),'No','Show','Always')]
        define(key,child,u.control_actions('knob overlay bipolar' if bipolar else 'knob overlay'))
        children.append(component(key,idx,rect(x,y,w,h)));bindings.append((id,[x,y,w,h]))
    def dropdown(children,id,x,y,w=928,h=72):
        idx=P[id];key=f'dropdown-{id}-{w}-{h}';bw=928 if w==928 else 440 if w==440 else 288
        # scalable FilmStrip image is intentional: ordinary button art is native-size only.
        childs=[u.focus_child(STYLE,(w,h)),pic('dropdown surface',f'button-{bw}-{64 if bw!=928 else 72}-off.png',rect(0,0,w,h)),label('selected',None,rect(24,8,w-88,h-16),32,kind='Value',param=None),pic('chevron','chevron.png',rect(w-60,(h-24)//2,32,24)),u.entry('menu hit','Knob',u.knob_filmstrip_data('invisible.png',2),rect(0,0,w,h),'No','Show','Always')]
        define(key,childs,[u.action('Mouse Down','Q-Link','Data',''),u.action('Mouse Down','Show Overlay','Data','menu overlay'),u.action('Enter Pressed','Show Overlay','Data','menu overlay')])
        children.append(component(key,idx,rect(x,y,w,h)));bindings.append((id,[x,y,w,h]))
    def toggle(children,id,x,y,w=440,h=64):
        idx=P[id];key=f'switch-{id}';bw=w
        childs=[u.focus_child(STYLE,(w,h)),u.entry('switch','Button',u.button_data(f'button-{bw}-{h}-on.png',f'button-{bw}-{h}-off.png',1,1),rect(0,0,w,h),'No','Show','Always'),label('switch name',specs[idx]['name'].upper(),rect(12,8,w-100,h-16),24),label('switch value',None,rect(w-88,8,72,h-16),26,kind='Value',center=True,param=None),u.hit_button('switch tap',1,1,rect(0,0,w,h))]
        define(key,childs,u.control_actions('menu overlay',False));children.append(component(key,idx,rect(x,y,w,h)));bindings.append((id,[x,y,w,h]))
    def fader(children,id,x,y,w=232,h=184,large=False):
        idx=P[id];fw,fh=(680,80) if large else (176,64);key=f'fader-{id}'
        childs=[u.focus_child(STYLE,(w,h)),label('name',specs[idx]['name'].upper(),rect(0,0,w,36),24,center=True),label('value',None,rect(0,36,w,44),32,kind='Value',center=True,param=None),u.entry('metal fader','Knob',u.knob_filmstrip_data(f'fader-{fw}-{fh}.png',FRAMES,'Horizontal'),rect((w-fw)//2,100,fw,fh),'No','Show','Always')]
        define(key,childs,u.control_actions('knob overlay'));children.append(component(key,idx,rect(x,y,w,h)));bindings.append((id,[x,y,w,h]))
    def dim(children,id,x,y,w,h):children.append(pic('disabled controls','disabled.png',rect(x,y,w,h),invalidating=[f'IndexedEnabling/0/2/Parameter {P[id]}']))
    def spectrum(children):
        text(children,'BAND ACTIVITY',1040,128,220,40,24,center=True)
        for i in range(16):children.append(pic(f'frequency band {i+1}','spectrum.png',rect(1044+i*13,196,10,312),P[f'band_{i}'],FRAMES))
    def wave(children,channel='voice',x=40,y=184,w=928):
        panel_image(children,f'{channel}-scope-{len(tabs)}',x,y,w,128)
        for i in range(32):children.append(pic(f'{channel} wave {i}','wave.png',rect(x+12+i*28,y+8,22,112),P[f'{channel}_wave_{i}'],FRAMES))
    def meters(children,y=552):
        panel_image(children,'meters',32,y,960,64)
        text(children,'MIC',52,y+12,76,40,24);children.append(pic('mic meter','meter.png',rect(132,y+20,264,24),P['input_peak'],FRAMES))
        text(children,'INST',508,y+12,76,40,24);children.append(pic('instrument meter','meter.png',rect(596,y+20,264,24),P['instrument_peak'],FRAMES))
    def header(subtitle='',send=False):
        children=[pic('surface','surface.png','0 0 1280 628'),label('product','TalkForge Send' if send else 'TalkForge','28 6 620 56',52),pic('official FreqHeads logo','freqheads-logo.png','1008 14 248 72')]
        text(children,subtitle or 'VOICE RESYNTHESIZER',30,58,900,26,22,MUTED)
        return children
    def add_tab(title,children,mapping,groups):
        tabs.append(O(('version',1),('tabName',title),('fnKeyIndex',len(tabs)),('fnKeySubIndex',0),('componentDefinition',u.component_definition([],children,STYLE['background'])),('qlinkBoundsData',[rect(*r) for r in groups])))
        # Hardware numbers follow the SDK's physical 4x4 mapping, row orientation.
        q={}
        for i,id in enumerate(mapping):
            if id is not None:q[u.slot_qlink(i//4,i%4)]=P[id]
        bindings_map=O(*[(f'Q-Link {i}',q.get(i,-1)) for i in range(1,17)])
        contracts.append(dict(page=title,parameters=[id for id in mapping if id],bounds=[b for _,b in bindings]))
        bindings.clear()
        bindings_map=O(('Tab',len(tabs)),('SubTab',1),('Bank Direction','RowTopDown'),('Q-Links',bindings_map));return bindings_map
    qlinks=[]
    if name=='TalkForge':
        c=header()
        for id,x in [('voice_source',24),('note_source',448),('synth_source',872)]:
            text(c,specs[P[id]]['name'].upper(),x,98,384,30,22);dropdown(c,id,x,132,384,64)
        for k,x in [(1,24),(2,752)]:
            panel_image(c,f'layer-{k}',x,220,504,312)
            text(c,f'RESYNTH {k}',x+24,230,456,40,30,'ffe56389' if k==1 else 'ffb392d1')
            for j,id in enumerate([f'tune{k}',f'formant{k}',f'level{k}']):knob(c,id,x+8+j*164,286,w=160,h=232,size=128)
        text(c,'VOICE PRINT',548,228,184,40,22,center=True)
        for i in range(16):c.append(pic(f'voice print {i}','spectrum.png',rect(550+i*11,296,8,190),P[f'band_{i}'],FRAMES))
        dynamic(c,'detected_note',552,492,176,36,26,center=True)
        text(c,'DETECTED NOTE',548,536,188,28,22,MUTED,True)
        text(c,'VOICE',32,572,92,32,22);c.append(pic('voice level','meter.png',rect(128,576,264,24),P['input_peak'],FRAMES))
        text(c,'OUTPUT',856,572,112,32,22);c.append(pic('output level','meter.png',rect(984,576,264,24),P['output_peak'],FRAMES))
        qlinks.append(add_tab('MAIN',c,['tune1','formant1','level1',None,'tune2','formant2','level2',None,'voice_source','note_source','synth_source'],[[16,212,520,328],[744,212,520,328],[16,94,1248,110]]))
        def bank_page(title,subtitle,rows,top=None):
            c=header(subtitle);mapping=[];bounds=[]
            if top:
                for id,x in top:
                    text(c,specs[P[id]]['name'].upper(),x,90,592,22,22);dropdown(c,id,x,112,592,64)
                start=180;step=216;size=128;h=216
            else:start=132;step=240;size=136;h=224
            for row,ids in enumerate(rows):
                for col,id in enumerate(ids):knob(c,id,24+col*312,start+row*step,w=296,h=h,size=size)
                mapping+=ids;bounds.append([16,start+row*step,1248,h])
            if top:mapping+=[id for id,x in top];bounds.append([16,88,1248,90])
            qlinks.append(add_tab(title,c,mapping,bounds))
        bank_page('VOICE','INPUT / DETECTION / ARTICULATION',[
            ['mic','high_pass','gate','tracking'],['attack','release','sibilance','glide']])
        bank_page('SYNTH','DUAL CARRIERS / OSCILLATOR SHAPE',[
            ['fine1','width1','pan1','tune1'],['fine2','width2','pan2','tune2']], [('wave1',24),('wave2',664)])
        c=header('NOTE MAPPER / HARMONY / ARP - MPC: VOICE OR FIXED NOTES')
        for id,x,y in [('note_source',24,132),('root',664,132),('scale',24,234),('chord',664,234),('arp',24,336),('synth_source',664,336)]:
            text(c,specs[P[id]]['name'].upper(),x,y-28,592,28,22);dropdown(c,id,x,y,592,64)
        for j,id in enumerate(['fixed_note','glide','arp_rate','tracking']):knob(c,id,24+j*312,410,w=296,h=216,size=128)
        qlinks.append(add_tab('NOTES',c,['fixed_note','glide','arp_rate','tracking','note_source','root','scale','chord','arp','synth_source'],[[16,402,1248,224],[16,98,1248,308]]))
        bank_page('MOD','FORMANT FILTER / MOVEMENT',[
            ['focus','resonance','speed','dynamics'],['lfo_rate','lfo_depth','env_depth','formant2']], [('lfo_target',24),('synth_source',664)])
        c=header('MIXER / ROUTING')
        for id,x in [('voice_source',24),('bus',664)]:
            text(c,specs[P[id]]['name'].upper(),x,90,592,22,22);dropdown(c,id,x,112,592,64)
        for row,ids in enumerate([['dry_voice','dry_synth','wet','output'],['sibilance','level1','level2','instrument']]):
            for j,id in enumerate(ids):knob(c,id,24+j*312,180+row*216,w=296,h=216,size=128)
        qlinks.append(add_tab('MIX',c,['dry_voice','dry_synth','wet','output','sibilance','level1','level2','instrument','voice_source','bus'],[[16,180,1248,216],[16,396,1248,216],[16,88,1248,90]]))
    else:
        c=header('VOICE ROUTING',True);text(c,'DESTINATION',40,112,928,36);dropdown(c,'bus',40,156)
        text(c,'STATUS',40,248,200,36);dynamic(c,'connection',264,248,712,36,28)
        text(c,'INPUT',32,302,96,40,24,center=True)
        c.append(pic('input level','spectrum.png',rect(68,352,24,128),P['input_peak'],FRAMES))
        fader(c,'send',144,292,w=736,h=188,large=True)
        text(c,'TRACK OUTPUT',40,488,928,36,24,center=True)
        # Two choices with complete caption hit areas, both feeding ONE parameter.
        for i,name_ in enumerate(['MUTE','THRU']):
            idx=P['track_output'];x=48+i*472
            c.append(u.entry(name_,'Button',u.button_data('button-464-72-on.png','button-464-72-off.png',i,2),rect(x,536,464,72),'Yes','Show','Always',remap=[('Data',f'Parameter {idx}')]))
            c.append(label(name_+' label',name_,rect(x,536,464,72),30,center=True))
            c.append(u.hit_button(name_+' tap',i,2,rect(x,536,464,72),remap=[('Data',f'Parameter {idx}')]))
        text(c,'SEND ACTIVITY',1040,128,216,40,24,center=True)
        for i in range(16):c.append(pic(f'send band {i}','spectrum.png',rect(1044+i*13,196,10,312),P[f'band_{i}'],FRAMES))
        qlinks.append(add_tab('SEND',c,['send',None,None,None,'bus','track_output'],[[136,284,752,204]]))
        c=header('VOICE ROUTING / SETUP',True);text(c,'DESTINATION',40,120,928,36);dropdown(c,'bus',40,168)
        text(c,'STATUS',40,272,928,36);dynamic(c,'connection',40,320,928,40,30)
        text(c,'Mute silences this track; the voice send stays active.',40,416,928,40,26)
        text(c,'Choose the same bus in TalkForge CONF.',40,472,928,40,26)
        qlinks.append(add_tab('SETUP',c,['bus'],[[32,160,944,88]]))
    defs.extend([('knob overlay',u.overlay_component('KnobOverlay',u.knob_overlay_data(False),STYLE['background'])),('knob overlay bipolar',u.overlay_component('KnobOverlay',u.knob_overlay_data(True),STYLE['background'])),('menu overlay',u.overlay_component('MenuOverlay',u.menu_overlay_data(),STYLE['background']))])
    replacements=[O(('key',f'Parameter {i}'),('value',p.get('choices',['Off','On']))) for i,p in enumerate(specs) if p['kind'] in ('choice','bool')]
    tui=O(('pageData',O(('version',1),('componentDefinitions',O(('version',2),('importFiles',[]),('localComponentDefinitions',[O(('key',k),('value',v)) for k,v in defs]))),('replacementStrings',replacements),('info',O(('version',1),('type','CompleteDescription'))),('tabs',tabs))))
    (out/'TUI.json').write_text(u.dump_json(tui)+'\n')
    q=O(('version',4),('info',O(('version',1),('type','CompleteDescription'))),('Screen Mode Q-Links',O(('version',4),('map',qlinks))),('Program Mode Q-Links',O(*[(f'Q-Link {i}',i-1 if i<=len(specs) else -1) for i in range(1,17)])))
    (out/'Q-Links.json').write_text(u.dump_json(q)+'\n')
    (project/'ui-contract.json').write_text(json.dumps(contracts,indent=2)+'\n')
    # The custom skins are authoritative. Remove scaffold ui.json to avoid two sources.
    (project/'ui.json').unlink(missing_ok=True)
    print(f'{name}: {len(tabs)} pages, official logo, {len(specs)} bound controls/telemetry channels')
if __name__=='__main__':
    build('TalkForge');build('TalkForge Send')
