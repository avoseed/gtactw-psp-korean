# -*- coding: utf-8 -*-
"""노랑/베이지 청크 글자 텍스처 후보 (PAUSE/미션타이틀 색)."""
import glob, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
SRC=r"C:\Users\Shin\Documents\PPSSPP\PSP\TEXTURES\ULJM05604\new"
OUT=r"E:\claude session\scratchpad\montage"
cands=[]
for f in sorted(glob.glob(os.path.join(SRC,"*.png"))):
    try: im=Image.open(f).convert("RGBA")
    except: continue
    w,h=im.size
    if w<64 or h<16: continue
    a=np.asarray(im).astype(int)
    al=a[:,:,3]; op=al>128
    nop=op.sum()
    if nop<60: continue
    r=a[:,:,0]; g=a[:,:,1]; b=a[:,:,2]
    # 노랑/베이지 밝은 글자: R,G 높고 B 낮음
    yellow=op & (r>170) & (g>130) & (b<140) & ((r.astype(int)-b)>40)
    yr=yellow.sum()/max(nop,1)
    cov=op.mean()
    if yr>0.35 and 0.01<cov<0.5:
        cands.append((f,w,h,cov,yr,int(yellow.sum())))
cands.sort(key=lambda t:-t[5])
print("yellow-text candidates:",len(cands))
for f,w,h,cov,yr,ys in cands[:30]:
    print("%s %dx%d cov%.2f yr%.2f ycount%d"%(os.path.basename(f),w,h,cov,yr,ys))
# montage top 24
try: fnt=ImageFont.truetype("C:\\Windows\\Fonts\\consola.ttf",13)
except: fnt=ImageFont.load_default()
top=cands[:24]; CW=290; RH=175; COLS=4; rows=math.ceil(len(top)/COLS) if top else 0
if top:
    sheet=Image.new("RGB",(COLS*CW+20,rows*RH+20),(35,35,55)); d=ImageDraw.Draw(sheet)
    for i,(f,w,h,cov,yr,ys) in enumerate(top):
        rr,c=divmod(i,COLS); x=10+c*CW; y=10+rr*RH
        sc=min((CW-14)/w,(RH-30)/h,4.0); tw,th=int(w*sc),int(h*sc)
        im=Image.open(f).convert("RGBA").resize((tw,th),Image.LANCZOS)
        bg=Image.new("RGBA",(tw,th),(0,0,0,255)); bg.alpha_composite(im)
        sheet.paste(bg.convert("RGB"),(x,y))
        d.text((x,y+RH-16),"%s %dx%d"%(os.path.basename(f)[8:16],w,h),fill=(230,230,140),font=fnt)
    p=os.path.join(OUT,"yellowtext.png"); sheet.save(p); print("saved",p)
