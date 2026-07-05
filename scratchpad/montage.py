# -*- coding: utf-8 -*-
"""덤프 텍스처 몽타주(썸네일 격자) 생성 — 글자 든 텍스처 육안 조사용."""
import glob, os, sys, math
from PIL import Image, ImageDraw, ImageFont
SRC=r"C:\Users\Shin\Documents\PPSSPP\PSP\TEXTURES\ULJM05604\new"
OUT=r"E:\claude session\scratchpad\montage"
os.makedirs(OUT, exist_ok=True)
DIM=int(sys.argv[1]) if len(sys.argv)>1 else 512   # filter by this dimension
THUMB=180; COLS=6; ROWS=6; PER=COLS*ROWS
GAP=22
files=[]
for f in sorted(glob.glob(os.path.join(SRC,"*.png"))):
    try:
        im=Image.open(f); w,h=im.size
    except: continue
    if w==DIM and h==DIM: files.append(f)
print("matched %dx%d: %d files"%(DIM,DIM,len(files)))
try: fnt=ImageFont.truetype("C:\\Windows\\Fonts\\consola.ttf",12)
except: fnt=ImageFont.load_default()
nsheet=math.ceil(len(files)/PER)
for s in range(nsheet):
    chunk=files[s*PER:(s+1)*PER]
    W=COLS*(THUMB+GAP)+GAP; H=ROWS*(THUMB+GAP+14)+GAP
    sheet=Image.new("RGB",(W,H),(30,30,30)); d=ImageDraw.Draw(sheet)
    for i,f in enumerate(chunk):
        r,c=divmod(i,COLS)
        x=GAP+c*(THUMB+GAP); y=GAP+r*(THUMB+GAP+14)
        try:
            im=Image.open(f).convert("RGBA")
            bg=Image.new("RGBA",(THUMB,THUMB),(0,0,0,255))
            im2=im.resize((THUMB,THUMB),Image.LANCZOS)
            bg.alpha_composite(im2)
            sheet.paste(bg.convert("RGB"),(x,y))
        except Exception as e: pass
        name=os.path.basename(f)[8:16]   # short id part
        d.text((x,y+THUMB+1),name,fill=(200,200,200),font=fnt)
    p=os.path.join(OUT,"sheet_%dx%d_%02d.png"%(DIM,DIM,s))
    sheet.save(p)
    print("saved",p)
print("done: %d sheets"%nsheet)
