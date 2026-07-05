import json,struct
from PIL import Image,ImageDraw
import numpy as np
NEW=r'C:\Users\Shin\Documents\PPSSPP\PSP\TEXTURES\ULJM05604\new\08f0e2906bafc90f416a2dd6.png'
GOUT=r'C:\Users\Shin\Documents\PPSSPP\PSP\TEXTURES\ULJM05604\08f0e2906bafc90f416a2dd6.png'
ISO=r'E:\claude session\Grand Theft Auto - Chinatown Wars (Japan).iso';WADBASE=0x18f80000;C0=0x4162;PERROW=42
orig=Image.open(NEW).convert('RGBA');W,H=orig.size
al=np.asarray(orig.split()[3]);rs=(al>40).sum(axis=1);bands=[];y=0
while y<H:
    if rs[y]>55:
        y0=y
        while y<H and rs[y]>25:y+=1
        if 6<=y-y0<=13:bands.append((y0,y))
    else:y+=1
kb=bands[4:]
# distinct bright colors per row 0-9, gray beyond
palette=[(255,0,0),(0,255,0),(0,0,255),(255,255,0),(255,0,255),(0,255,255),(255,255,255),(255,128,0),(128,0,255),(0,128,128)]
base=orig.copy();px=base.load()
for r,(y0,y1) in enumerate(kb):
    col=palette[r] if r<len(palette) else (80,80,80)
    for yy in range(y0,y1):
        for xx in range(0,W):
            px[xx,yy]=(col[0],col[1],col[2],255)
base.save(GOUT)
# display row-start codepoints 0,42,...,9 rows, spaced
scan=[]
for r in range(10):
    cell=r*PERROW; scan.append(C0+cell)
JP=json.load(open('gxt_JP.json',encoding='utf-8'));cont=JP[162];strings=[list(s) for s in cont['strings']];origsize=cont['end']-cont['off']
syms=[]
for cp in scan: syms+=[cp,0x20,0x20]
strings[46]=syms
out=bytearray(b'DS_GXT');out+=struct.pack('<H',len(strings))
for s in strings:
    out+=struct.pack('<H',len(s))
    for sym in s:out+=struct.pack('<H',sym&0xFFFF)
out=bytes(out);out=out+b'\x00'*(origsize-len(out))
with open(ISO,'r+b') as fp:fp.seek(WADBASE+cont['off']);fp.write(out)
print('rows colored: 0=RED 1=GREEN 2=BLUE 3=YELLOW 4=MAGENTA 5=CYAN 6=WHITE 7=ORANGE 8=PURPLE 9=TEAL')
print('displaying row-start codepoints for rows 0-9; read the 10 colors in order')
