import json,struct
from PIL import Image
import numpy as np
NEW=r'C:\Users\Shin\Documents\PPSSPP\PSP\TEXTURES\ULJM05604\new\08f0e2906bafc90f416a2dd6.png'
GOUT=r'C:\Users\Shin\Documents\PPSSPP\PSP\TEXTURES\ULJM05604\08f0e2906bafc90f416a2dd6.png'
ISO=r'E:\claude session\Grand Theft Auto - Chinatown Wars (Japan).iso';WADBASE=0x18f80000;C0=0x4162;PERROW=42
import sys
START=int(sys.argv[1]) if len(sys.argv)>1 else 0
orig=Image.open(NEW).convert('RGBA');W,H=orig.size
al=np.asarray(orig.split()[3]);rs=(al>40).sum(axis=1);bands=[];y=0
while y<H:
    if rs[y]>55:
        y0=y
        while y<H and rs[y]>25:y+=1
        if 6<=y-y0<=13:bands.append((y0,y))
    else:y+=1
kb=bands[4:]
base=orig.copy();px=base.load()
# pure-green, brightness = row (robust to col bleed since whole row same G)
for r,(y0,y1) in enumerate(kb):
    Gc=min(255,40+r*6)
    for c in range(PERROW):
        cx=1+c*12
        for yy in range(y0,y1):
            for xx in range(cx,cx+12):
                if xx<W: px[xx,yy]=(0,Gc,0,255)
base.save(GOUT)
cells=list(range(START,START+360,6))  # 60 cells
JP=json.load(open('gxt_JP.json',encoding='utf-8'));cont=JP[162];strings=[list(s) for s in cont['strings']];origsize=cont['end']-cont['off']
syms=[]
for cell in cells: syms+=[C0+cell,0x20,0x20,0x20]  # 3 spaces
strings[46]=syms
out=bytearray(b'DS_GXT');out+=struct.pack('<H',len(strings))
for s in strings:
    out+=struct.pack('<H',len(s))
    for sym in s:out+=struct.pack('<H',sym&0xFFFF)
out=bytes(out);out=out+b'\x00'*(origsize-len(out))
with open(ISO,'r+b') as fp:fp.seek(WADBASE+cont['off']);fp.write(out)
json.dump(cells,open('probe_cells.json','w'))
print('probe %d cells from %d, G=20+row*6'%(len(cells),START))
