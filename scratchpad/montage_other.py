# -*- coding: utf-8 -*-
"""256²/512² 아닌 나머지(비정사각·소형) 텍스처 몽타주 — 워드아트/폰트스트립 후보."""
import glob, os, math
from PIL import Image, ImageDraw, ImageFont
SRC=r"C:\Users\Shin\Documents\PPSSPP\PSP\TEXTURES\ULJM05604\new"
OUT=r"E:\claude session\scratchpad\montage"
os.makedirs(OUT, exist_ok=True)
items=[]
for f in sorted(glob.glob(os.path.join(SRC,"*.png"))):
    try: w,h=Image.open(f).size
    except: continue
    if (w,h) in ((256,256),(512,512)): continue
    items.append((f,w,h))
print("other textures:",len(items))
try: fnt=ImageFont.truetype("C:\\Windows\\Fonts\\consola.ttf",13)
except: fnt=ImageFont.load_default()
CW=270; RH=150; COLS=4; PER=COLS*6
n=math.ceil(len(items)/PER)
for s in range(n):
    chunk=items[s*PER:(s+1)*PER]
    rows=math.ceil(len(chunk)/COLS)
    W=COLS*CW+20; H=rows*RH+20
    sheet=Image.new("RGB",(W,H),(40,40,40)); d=ImageDraw.Draw(sheet)
    for i,(f,w,h) in enumerate(chunk):
        r,c=divmod(i,COLS); x=10+c*CW; y=10+r*RH
        sc=min((CW-14)/w,(RH-30)/h,4.0)
        tw,th=max(1,int(w*sc)),max(1,int(h*sc))
        try:
            im=Image.open(f).convert("RGBA").resize((tw,th),Image.NEAREST)
            bg=Image.new("RGBA",(tw,th),(0,0,0,255)); bg.alpha_composite(im)
            sheet.paste(bg.convert("RGB"),(x,y))
        except: pass
        d.text((x,y+RH-16),"%s %dx%d"%(os.path.basename(f)[8:16],w,h),fill=(210,210,210),font=fnt)
    p=os.path.join(OUT,"other_%02d.png"%s); sheet.save(p); print("saved",p)
