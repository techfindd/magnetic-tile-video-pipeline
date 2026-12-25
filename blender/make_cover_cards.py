#!/usr/bin/env python3
"""Cover + 8 step cards 1080x1350 from raw Blender frames, tree-ep card style."""
import pathlib, subprocess
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ROOT=pathlib.Path(__file__).parent
FB="/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
FR="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
def font(sz,b=True): return ImageFont.truetype(FB if b else FR,sz)
INK=(45,52,68); MUT=(110,102,90)
def frame(t):
    p=ROOT/f"qa/cardframe-{t}.png"
    subprocess.run(["ffmpeg","-y","-v","error","-ss",str(t),"-i",str(ROOT/"castle-42-raw-v3.mp4"),
                    "-frames:v","1",str(p)],check=True)
    return Image.open(p).convert("RGB")
def center(d,y,s,f,fill,stroke=0):
    bb=d.textbbox((0,0),s,font=f)
    d.text(((1080-(bb[2]-bb[0]))/2-bb[0],y-bb[1]),s,font=f,fill=fill,
           stroke_width=stroke,stroke_fill=(255,255,255))
def crop1350(img,y0=330):
    return img.crop((0,y0,1080,y0+1350))
def dots(d,idx):
    for k in range(8):
        x=540+(k-3.5)*44
        d.ellipse([x-9,1292,x+9,1310],fill=INK if k==idx else (216,203,180))
def block(d,cx,y,shape,col,num):
    f=font(58); bb=d.textbbox((0,0),num,font=f); tw,th=bb[2]-bb[0],bb[3]-bb[1]
    total=tw+14+th; x=cx-total/2
    d.text((x-bb[0],y-bb[1]),num,font=f,fill=col,stroke_width=5,stroke_fill=(255,255,255))
    ix=x+tw+14
    if shape=="sq": d.rounded_rectangle([ix,y,ix+th,y+th],9,fill=col+(70,),outline=col+(255,),width=7)
    else: d.polygon([(ix+th/2,y),(ix,y+th),(ix+th,y+th)],fill=col+(70,),outline=col+(255,),width=7)

out=ROOT/"step-cards"; out.mkdir(exist_ok=True)
# cover.jpg (video cover 1080x1920) + card-00
hero=frame(1.6)
cov=hero.copy(); d=ImageDraw.Draw(cov)
center(d,252,"CASTLE",font(110),INK,stroke=6)
center(d,392,"42 pieces · 7 easy steps",font(46,False),MUT,stroke=4)
cov.save(ROOT/"cover.jpg",quality=92); print("cover.jpg")
card=crop1350(hero,300); d=ImageDraw.Draw(card)
center(d,22,"MAGNETIC TILES",font(40),(160,120,60),stroke=4)
center(d,72,"CASTLE",font(96),INK,stroke=5)
center(d,1150,"42 pieces · 7 easy steps",font(42),MUT,stroke=4)
s="SAVE & BUILD IT TOGETHER"; f=font(34); bb=d.textbbox((0,0),s,font=f); w=bb[2]-bb[0]+72
d.rounded_rectangle([540-w/2,1228,540+w/2,1228+64],32,fill=INK)
d.text((540-(bb[2]-bb[0])/2-bb[0],1228+15-bb[1]),s,font=f,fill=(255,255,255))
card.save(out/"card-00.jpg",quality=92); print("card-00")

TITLES=['Tower bases','Second storey','Third storey','The wall + gate','Tower roofs','Wall battlements','Tower battlements']
CAPS=['8 squares','8 squares','8 squares','5 squares','2 squares','3 triangles','8 triangles']
for i in range(7):
    t=4.6+3.6*(i+1)-0.25
    img=crop1350(frame(round(t,2)),330); d=ImageDraw.Draw(img)
    center(d,26,f"STEP {i+1} / 7",font(34),(160,140,109),stroke=4)
    center(d,74,TITLES[i],font(64),INK,stroke=5)
    if i<6:
        center(d,1196,CAPS[i],font(44),(92,86,72),stroke=4)
    else:
        # final card: translucent frosted panel in upper blank area,
        # premium hierarchy; castle stays fully visible below
        PX0,PY0,PX1,PY1=86,168,994,512
        frost=img.crop((PX0,PY0,PX1,PY1)).filter(ImageFilter.GaussianBlur(14))
        frost=Image.blend(frost,Image.new("RGB",frost.size,(255,253,248)),0.82)
        mask=Image.new("L",frost.size,0)
        ImageDraw.Draw(mask).rounded_rectangle([0,0,frost.size[0]-1,frost.size[1]-1],34,fill=255)
        shadow=Image.new("RGBA",(1080,1350),(0,0,0,0))
        ImageDraw.Draw(shadow).rounded_rectangle([PX0,PY0+10,PX1,PY1+10],34,fill=(90,70,45,70))
        img.paste(Image.alpha_composite(img.convert("RGBA"),
                  shadow.filter(ImageFilter.GaussianBlur(12))).convert("RGB"),(0,0))
        img.paste(frost,(PX0,PY0),mask)
        d=ImageDraw.Draw(img)
        d.rounded_rectangle([PX0,PY0,PX1,PY1],34,outline=(232,222,204),width=2)
        # tally line, large and aligned
        block(d,408,PY0+30,"sq",(196,84,52),"31"); block(d,672,PY0+30,"tri",(26,128,180),"11")
        d.line([PX0+64,PY0+122,PX1-64,PY0+122],fill=(224,212,192),width=2)
        # step list: two aligned columns, muted numbers, right-aligned counts
        rows=[("1","Tower bases","8 □"),("2","Second storey","8 □"),
              ("3","Third storey","8 □"),("4","Wall + gate","5 □"),
              ("5","Tower roofs","2 □"),("6","Wall battlements","3 △"),
              ("7","Tower battlements","8 △")]
        fn,fs,fc=font(27),font(30,False),font(30)
        for j,(num,name,cnt) in enumerate(rows):
            col,row=j//4,j%4
            x0=PX0+58+col*438; x1=x0+380; y=PY0+142+row*44
            d.text((x0,y),num,font=fn,fill=(172,152,118))
            d.text((x0+34,y-2),name,font=fs,fill=INK)
            bb=d.textbbox((0,0),cnt,font=fc)
            d.text((x1-(bb[2]-bb[0])-bb[0],y-2-bb[1]),cnt,font=fc,fill=(92,86,72))
        # account name below the panel, not inside it
        center(d,PY1+14,"@papanojikken",font(28,False),(110,102,90),stroke=3)
    dots(d,i+1)
    img.save(out/f"card-0{i+1}.jpg",quality=92); print(f"card-0{i+1}",t)
print("cards done")
