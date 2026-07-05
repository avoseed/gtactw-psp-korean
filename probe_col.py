import json,struct,sys
from PIL import Image
import numpy as np
NEW=r'C:\Users\Shin\Documents\PPSSPP\PSP\TEXTURES\ULJM05604\new\08f0e2906bafc90f416a2dd6.png'
GOUT=r'C:\Users\Shin\Documents\PPSSPP\PSP\TEXTURES\ULJM05604\08f0e2906bafc90f416a2dd6.png'
ISO=r'E:\claude session\Grand Theft Auto - Chinatown Wars (Japan).iso';WADBASE=0x18f80000;C0=0x4162
ROW=int(sys.argv[1]) if len(sys.argv)>1 else 1
ROWSTART=[0,42,84,132,174,216,258,300,342,384,426,468,510,552,600,642,684,726,768,810,852,894,936,978,1020,1062,1104,1146,1188,1230,1272,1314,1356,1398,1440]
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
# encode col in BLUE brightness, constant green marker
for r,(y0,y1) in enumerate(kb):
    for c in range(42):
        cx=1+c*12;Bc=min(255,30+c*5)
        for yy in range(y0,y1):
            for xx in range(cx,cx+12):
                if xx<W: px[xx,yy]=(20,120,Bc,255)
base.save(GOUT)
# display all cells of ROW (rowstart..rowstart+width)
width=ROWSTART[ROW+1]-ROWSTART[ROW]
cells=list(range(ROWSTART[ROW],ROWSTART[ROW]+width))
JP=json.load(open('gxt_JP.json',encoding='utf-8'));cont=JP[162];strings=[list(s) for s in cont['strings']];origsize=cont['end']-cont['off']
syms=[]
for cell in cells: syms+=[C0+cell,0x20,0x20,0x20]
strings[46]=syms
out=bytearray(b'DS_GXT');out+=struct.pack('<H',len(strings))
for s in strings:
    out+=struct.pack('<H',len(s))
    for sym in s:out+=struct.pack('<H',sym&0xFFFF)
out=bytes(out);out=out+b'\x00'*(origsize-len(out))
with open(ISO,'r+b') as fp:fp.seek(WADBASE+cont['off']);fp.write(out)
json.dump(cells,open('probe_cells.json','w'))
print('col-probe row%d: cells %d..%d (%d), B=30+col*5'%(ROW,cells[0],cells[-1],width))
