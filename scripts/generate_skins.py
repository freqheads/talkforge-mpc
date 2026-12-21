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
AMBER=(255,180,25,255); TEXT='fff4f2eb'; MUTED='ffbcbcc0'
STYLE=dict(accent='ffffb419',background='ff202022',text=TEXT,muted=MUTED)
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
    rng=np.random.default_rng(22)
    base=np.zeros((628,1280,4),dtype=np.uint8);noise=rng.normal(0,1,(628,1))+rng.normal(0,.55,(628,1280))
    for c,v in enumerate([33,33,35]):base[:,:,c]=np.clip(v+noise,0,255)
    base[:,:,3]=255
    im=Image.fromarray(base);d=ImageDraw.Draw(im)
    d.line((0,88,1280,88),fill=(78,78,80),width=1)
    im.save(out/'surface.png')
def knob_strip(out,size,bipolar=False):
    yy,xx=np.mgrid[0:size,0:size];cx=cy=(size-1)/2;r=np.hypot(xx-cx,yy-cy);t=np.arctan2(yy-cy,xx-cx)
    radius=size*.36;face=r<radius;rim=(r<radius+size*.06)&~face
    light=152+39*np.cos(2*t+.25)+19*np.cos(t-1)+1.2*np.sin(r*5.5)+.4*np.sin(r*15)
    base=np.zeros((size,size,4),dtype=np.uint8)
    for c in range(3):base[:,:,c]=np.where(face,np.clip(light+c*1.2,0,255),np.where(rim,25+13*np.cos(t*72),0)).astype('uint8')
    base[:,:,3]=np.where(face|rim,255,0)
    frame0=Image.fromarray(base)
    canvas=Image.new('RGBA',(size,size*FRAMES))
    for i in range(FRAMES):
        f=frame0.copy();d=ImageDraw.Draw(f);b=size*.035;end=135+270*i/(FRAMES-1)
        d.arc((b,b,size-b,size-b),135,405,fill=(61,61,66,255),width=max(4,size//30))
        start=270 if bipolar else 135
        if abs(end-start)>.1:d.arc((b,b,size-b,size-b),min(start,end),max(start,end),fill=AMBER,width=max(4,size//30))
        d.ellipse((cx-radius,cy-radius,cx+radius,cy+radius),outline=(215,215,220,255),width=1)
        angle=math.radians(end);inner=radius*.52;outer=radius*.9
        d.line((cx+inner*math.cos(angle),cy+inner*math.sin(angle),cx+outer*math.cos(angle),cy+outer*math.sin(angle)),fill=(250,250,245,255),width=max(3,size//45))
        canvas.alpha_composite(f,(0,i*size))
    canvas.save(out/f'knob-{size}-{"bi" if bipolar else "uni"}.png')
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
                d.rectangle((0,y0,w-1,y0+h-1),fill=(18,18,20,255));top=y0+h-int((h-8)*level)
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
    for size in [136,176]:
        for bi in [False,True]:knob_strip(out,size,bi)
    for w,h in [(176,64),(680,80)]:fader_strip(out,w,h)
    for w,h in [(928,72),(464,72),(928,64),(440,64),(288,64),(760,72),(224,64),(280,64)]:
        for on in [False,True]:button(out,w,h,on)
    Image.new('RGBA',(8,8),(0,0,0,0)).save(out/'hit_area.png')
    Image.new('RGBA',(1,2),(0,0,0,0)).save(out/'invisible.png')
    Image.new('RGBA',(1,1),(22,22,24,145)).save(out/'disabled.png')
    shutil.copyfile(ROOT/'assets/brand/freqheads-logo.png',out/'freqheads-logo.png')
    chev=Image.new('RGBA',(32,24));ImageDraw.Draw(chev).line((3,5,16,18,29,5),fill=(246,245,240,255),width=4);chev.save(out/'chevron.png')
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
        child=[u.focus_child(STYLE,(w,h)),label('caption',p['name'].upper(),rect(0,0,w,36),24,center=True),label('value',None,rect(0,38,w,44),32,kind='Value',center=True,param=None),u.entry('metal knob','Knob',u.knob_filmstrip_data(f'knob-{size}-{"bi" if bipolar else "uni"}.png',FRAMES),rect((w-size)//2,84,size,size),'No','Show','Always')]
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
        children=[pic('surface','surface.png','0 0 1280 628'),label('product','TalkForge Send' if send else 'TalkForge','32 2 620 70',70),pic('official FreqHeads logo','freqheads-logo.png','1008 14 248 72')]
        text(children,subtitle or 'VOCODER + TALKBOX',36,66,900,30,22,MUTED)
        if not send:spectrum(children)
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
        c=header();text(c,'PROGRAM',40,104,900,36,24);dropdown(c,'mode',40,144)
        for id,x in [('mic',56),('instrument',368),('output',680)]:knob(c,id,x,256,w=272,h=268,size=176)
        meters(c)
        qlinks.append(add_tab('MAIN',c,['mic','instrument','output',None,'mode'],[[48,248,912,284],[32,96,944,128]]))
        c=header('VOICE / INPUT CONDITIONING');text(c,'SOURCE: TALKFORGE SEND',40,112,560,40);dynamic(c,'connection',624,112,360,40)
        wave(c);toggle(c,'conditioning',280,320)
        for i,id in enumerate(['high_pass','gate','attack','release']):knob(c,id,40+i*240,396,h=224,size=136)
        dim(c,'conditioning',32,388,968,236)
        qlinks.append(add_tab('VOICE',c,['high_pass','gate','attack','release','conditioning'],[[32,388,968,236],[272,312,456,76]]))
        c=header('INSTRUMENT / CARRIER');text(c,'SOURCE: PLUGIN INPUT',40,112,800,40)
        wave(c,'carrier');toggle(c,'pre_shaping',280,320)
        for i,id in enumerate(['low_cut','high_cut','drive','tone']):knob(c,id,40+i*240,396,h=224,size=136)
        dim(c,'pre_shaping',32,388,968,236)
        qlinks.append(add_tab('CARRIER',c,['low_cut','high_cut','drive','tone','pre_shaping'],[[32,388,968,236],[272,312,456,76]]))
        c=header('FORMANT / ADVANCED SHAPING');toggle(c,'shaping',552,112)
        graph=Image.new('RGBA',(960,176));d=ImageDraw.Draw(graph);panel(d,(1,1,958,174))
        for x in [80,320,640,880]:d.line((x,20,x,144),fill=(65,65,69),width=1)
        for y in [48,96,144]:d.line((24,y,936,y),fill=(65,65,69),width=1)
        # Neutral analysis guide; the eventual response renderer is an engine hook.
        d.line((24,110,936,110),fill=(205,205,210),width=2)
        graph.save(out/'response.png');c.append(pic('neutral formant guide','response.png','32 196 960 176'))
        text(c,'200 Hz',64,332,180,32,22,MUTED);text(c,'1 kHz',448,332,180,32,22,MUTED);text(c,'5 kHz',800,332,180,32,22,MUTED)
        for i,id in enumerate(['shift','tilt','emphasis','smoothing']):knob(c,id,40+i*240,396,h=224,size=136)
        dim(c,'shaping',32,388,968,236)
        qlinks.append(add_tab('FORMANT',c,['shift','tilt','emphasis','smoothing','shaping'],[[32,388,968,236],[544,104,456,80]]))
        c=header('AUDIO ROUTING');text(c,'VOICE RECEIVE',40,112,440,36);text(c,'INSTRUMENT SOURCE',536,112,440,36)
        dropdown(c,'bus',40,160,440);panel_image(c,'instrument-source',536,160,440,72);text(c,'PLUGIN INPUT',560,176,400,40,28)
        text(c,'STATUS',40,252,440,36);dynamic(c,'connection',40,292,928,40,30)
        text(c,'MISSING VOICE',40,356,928,36);dropdown(c,'missing',40,400)
        meters(c)
        qlinks.append(add_tab('CONF',c,['bus','missing'],[[32,152,944,328]]))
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
