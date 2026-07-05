# -*- coding: utf-8 -*-
"""워드아트/텍스트 텍스처 후보 필터: 낮은 알파커버리지 + 밝은 픽셀(글자 특징)."""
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
    if w<64 or h<32: continue
    a=np.asarray(im)
    al=a[:,:,3]
    cov=(al>40).mean()
    if cov==0 or cov>0.45: continue      # 워드아트는 대체로 성긴 편
    op=al>128
    if op.sum()<40: continue
    rgb=a[:,:,:3][op].astype(float)
    bright=(rgb.max(axis=1)>150).mean()  # 밝은 글자 비율
    # 글자 후보: 밝은 opaque 다수 + 커버리지 중간
    if bright>0.4:
        cands.append((f,w,h,cov,bright))
cands.sort(key=lambda t:(-t[1]*t[2] if False else t[3]))
print("word-art candidates:",len(cands))
# montage
try: fnt=ImageFont.truetype("C:\\Windows\\Fonts\\consola.ttf",13)
except: fnt=ImageFont.load_default()
CW=280; RH=170; COLS=4; PER=COLS*6
n=math.ceil(len(cands)/PER) if cands else 0
for s in range(n):
    chunk=cands[s*PER:(s+1)*PER]; rows=math.ceil(len(chunk)/COLS)
    sheet=Image.new("RGB",(COLS*CW+20,rows*RH+20),(35,35,55)); d=ImageDraw.Draw(sheet)
    for i,(f,w,h,cov,br) in enumerate(chunk):
        r,c=divmod(i,COLS); x=10+c*CW; y=10+r*RH
        sc=min((CW-14)/w,(RH-30)/h,3.0); tw,th=int(w*sc),int(h*sc)
        im=Image.open(f).convert("RGBA").resize((tw,th),Image.LANCZOS)
        bg=Image.new("RGBA",(tw,th),(0,0,0,255)); bg.alpha_composite(im)
        sheet.paste(bg.convert("RGB"),(x,y))
        d.text((x,y+RH-16),"%s %dx%d c%.2f"%(os.path.basename(f)[8:16],w,h,cov),fill=(220,220,220),font=fnt)
    p=os.path.join(OUT,"wordart_%02d.png"%s); sheet.save(p); print("saved",p)
