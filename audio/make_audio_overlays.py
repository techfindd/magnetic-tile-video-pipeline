#!/usr/bin/env python3
"""Castle ep: voice + music bed + clicks -> audio-mix.wav; overlay PNGs 1080x1920.
fix17: no countdown segment (36.4s), voice 0.35s earlier, clicks on tile
arrive times, tally overlay in upper blank area. End SAVE/@ baked in Blender."""
import pathlib, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).parent
SR = 48000
# fix17: voice shifted 0.35s earlier (audio lagged); countdown line removed
LINES = {"hook":0.15,"step1":4.55,"step2":8.15,"step3":11.40,"step4":15.35,
         "step5":18.95,"step6":22.55,"step7":26.15,"end":30.20}
DUR = 36.4

def load_mp3(p):
    raw = subprocess.check_output(["ffmpeg","-v","error","-i",str(p),
        "-f","f32le","-ac","1","-ar",str(SR),"-"])
    return np.frombuffer(raw,dtype=np.float32).copy()

mix = np.zeros(int(DUR*SR),dtype=np.float32)
for name,start in LINES.items():
    a = load_mp3(ROOT/f"voice/{name}.mp3")
    i = int(start*SR); mix[i:i+len(a)] += a*0.95
    print(name, start, round(len(a)/SR,2))

music = np.zeros_like(mix)
def add_at(buf,t0,tone):
    i=int(t0*SR); n=min(len(tone),len(buf)-i)
    if n>0: buf[i:i+n]+=tone[:n]
chords = [[261.63,329.63,392.0],[196.0,246.94,392.0],[220.0,261.63,329.63],[174.61,220.0,349.23]]
beat = 0.5
for bar in range(int(DUR/(beat*4))+1):
    chord = chords[bar % 4]
    for b in range(4):
        t0 = bar*beat*4 + b*beat
        if t0 >= DUR: break
        for j,f in enumerate(chord):
            tt = t0 + j*0.02
            n = int(0.9*SR); t = np.arange(n)/SR
            tone = (np.sin(2*np.pi*f*t)*0.6 + np.sin(2*np.pi*f*2*t)*0.18) * np.exp(-t*4.5)
            add_at(music,tt,tone.astype(np.float32)*0.10)
        if b in (0,2):
            f = chord[0]/2; n = int(1.0*SR); t = np.arange(n)/SR
            tone = np.sin(2*np.pi*f*t)*np.exp(-t*3.0)
            add_at(music,t0,tone.astype(np.float32)*0.07)
voice_env = np.abs(mix.copy())
win = SR//5
env = np.convolve(voice_env, np.ones(win)/win, mode='same')
duck = 1.0 - 0.65*np.clip(env*6,0,1)
arc=np.ones_like(music)
# fix17: brief dip into the reveal, then lift for the end card
i0,i1=int(29.2*SR),int(29.8*SR); arc[i0:i1]=0.35
arc[i1:int(30.4*SR)]=np.linspace(0.35,1.15,int(30.4*SR)-i1)
arc[int(30.4*SR):]=1.15
mix = mix + music*duck*arc

rng = np.random.default_rng(7)
def click(t0, amp=0.20, pitch=1.0):
    n = int(0.07*SR); t = np.arange(n)/SR
    body = np.sin(2*np.pi*2100*pitch*t)*np.exp(-t*90) + np.sin(2*np.pi*3400*pitch*t)*np.exp(-t*140)
    noise = rng.standard_normal(n)*np.exp(-t*220)*0.5
    add_at(mix,t0,((body+noise)*amp).astype(np.float32))
COUNTS=[8,8,8,5,2,3,8]
STEP_ANIM=[4.6,8.2,11.8,15.4,19.0,22.6,26.2]
for s in range(7):
    # fix17: click exactly when each tile lands (castle_anim arrive
    # formula STEP_T0+(s)*3.6+0.55+order*0.16), not spread over 2.4s
    k_n = COUNTS[s]
    for k in range(k_n):
        click(STEP_ANIM[s]+0.55+k*0.16, 0.22 if k==k_n-1 else 0.14, pitch=0.85+0.05*k+0.05*s)
# reveal chime + warm chord at 29.8 (fix17 end card)
for j,f in enumerate((1046.5,1318.5,1568.0,2093.0)):
    n=int(1.1*SR); t=np.arange(n)/SR
    tone=(np.sin(2*np.pi*f*t)*0.5+np.sin(2*np.pi*f*2*t)*0.15)*np.exp(-t*3.2)
    add_at(mix,29.8+j*0.09,(tone*0.11).astype(np.float32))
n=int(1.8*SR); t=np.arange(n)/SR
hit=sum(np.sin(2*np.pi*f*t)*np.exp(-t*2.0) for f in (523.25,659.25,783.99,1046.5))*0.05
add_at(mix,29.9,hit.astype(np.float32))
# fade out last 0.8s
fade=int(0.8*SR); mix[-fade:]*=np.linspace(1,0,fade).astype(np.float32)
mix = np.clip(mix,-0.98,0.98)
stereo = np.stack([mix,mix],axis=1).astype(np.float32)
subprocess.run(["ffmpeg","-y","-v","error","-f","f32le","-ac","2","-ar",str(SR),
  "-i","-","-c:a","pcm_s16le",str(ROOT/"audio-mix.wav")],
  input=stereo.tobytes(),check=True)
print("audio-mix.wav done")

FB="/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
FR="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
def font(sz,b=True): return ImageFont.truetype(FB if b else FR,sz)
INK=(52,58,72,255); MUT=(122,114,100,255); CX=540
def center(d,y,s,f,fill=INK,cx=CX):
    bb=d.textbbox((0,0),s,font=f); d.text((cx-(bb[2]-bb[0])/2-bb[0],y-bb[1]),s,font=f,fill=fill)
def pill(d,y,s,f,bg=INK,fg=(255,255,255,255),padx=44,pady=18):
    bb=d.textbbox((0,0),s,font=f); w=bb[2]-bb[0]+padx*2; h=bb[3]-bb[1]+pady*2
    d.rounded_rectangle([CX-w/2,y,CX+w/2,y+h],h/2,fill=bg)
    d.text((CX-(bb[2]-bb[0])/2-bb[0],y+pady-bb[1]),s,font=f,fill=fg)
    return y+h
def card(d,y,lines):
    ws=[];hs=[]
    for s,f,_,_ in lines:
        bb=d.textbbox((0,0),s,font=f); ws.append(bb[2]-bb[0]); hs.append(bb[3]-bb[1])
    w=max(ws)+110; h=sum(hs)+sum(g for *_,g in lines)+64
    d.rounded_rectangle([CX-w/2,y,CX+w/2,y+h],36,fill=(255,255,255,238))
    cy=y+32
    for (s,f,fill,gap),hh in zip(lines,hs):
        center(d,cy,s,f,fill); cy+=hh+gap
    return y+h

out=ROOT/"overlays"; out.mkdir(exist_ok=True)
def save(name,draw_fn):
    img=Image.new("RGBA",(1080,1920),(0,0,0,0)); d=ImageDraw.Draw(img)
    draw_fn(d); img.save(out/f"{name}.png"); print("overlay",name)

save("hook",lambda d:(center(d,252,"CASTLE",font(96)),
                      center(d,372,"42 pieces · 7 easy steps",font(42,False),MUT),
                      pill(d,444,"BUILD IT TOGETHER",font(34))))
TITLES=['Tower bases','Second storey','Third storey','The wall + gate','Tower roofs','Wall battlements','Tower battlements']
CAPS=['8 squares','8 squares','8 squares','5 squares','2 squares','3 triangles','8 triangles']
for i in range(7):
    def fn(d,i=i):
        y=card(d,262,[(f"STEP {i+1} / 7",font(32),(160,140,109,255),10),
                       (TITLES[i],font(58),INK,0)])
        center(d,y+26,CAPS[i],font(42),(92,86,72,255))
        for k in range(7):
            x=CX+(k-3)*52
            d.ellipse([x-11,y+104,x+11,y+126],fill=INK if k<=i else (216,203,180,255))
    save(f"step{i+1}",fn)
# fix17: count3/2/1 overlays removed with the countdown segment
def end_fn(d):
    # tally only; SAVE & BUILD IT + @papanojikken baked in Blender at top
    def block(cx,shape,col,num):
        f=font(76); bb=d.textbbox((0,0),num,font=f)
        tw,th=bb[2]-bb[0],bb[3]-bb[1]; sz=th
        total=tw+16+sz; x=cx-total/2; y=300  # fix17: upper blank area, above SAVE & BUILD IT
        d.text((x-bb[0],y-bb[1]),num,font=f,fill=col,stroke_width=9,stroke_fill=(255,255,255,240))
        ix=x+tw+16
        if shape=="sq":
            d.rounded_rectangle([ix-7,y-7,ix+sz+7,y+sz+7],14,outline=(255,255,255,240),width=13)
            d.rounded_rectangle([ix,y,ix+sz,y+sz],10,fill=col[:3]+(90,),outline=col,width=8)
        else:
            d.polygon([(ix+sz/2,y-9),(ix-9,y+sz+7),(ix+sz+9,y+sz+7)],outline=(255,255,255,240),width=13)
            d.polygon([(ix+sz/2,y),(ix,y+sz),(ix+sz,y+sz)],fill=col[:3]+(90,),outline=col,width=8)
    block(CX-130,"sq",(196,84,52,255),"31")
    block(CX+130,"tri",(26,128,180,255),"11")
save("end",end_fn)
print("overlays done")
