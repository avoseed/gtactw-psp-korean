import json, struct
from PIL import Image, ImageFont, ImageDraw
import numpy as np
NEW=r'C:\Users\Shin\Documents\PPSSPP\PSP\TEXTURES\ULJM05604\new\08f0e2906bafc90f416a2dd6.png'
GOUT=r'C:\Users\Shin\Documents\PPSSPP\PSP\TEXTURES\ULJM05604\08f0e2906bafc90f416a2dd6.png'
ISO=r'E:\claude session\Grand Theft Auto - Chinatown Wars (Japan).iso'; WADBASE=0x18f80000
KF=r'E:\claude session\fonts\ext\Galmuri9.ttf'; C0=0x4160
orig=Image.open(NEW).convert('RGBA'); W,H=orig.size
al=np.asarray(orig.split()[3]); rs=(al>40).sum(axis=1); bands=[]; y=0
while y<H:
    if rs[y]>55:
        y0=y
        while y<H and rs[y]>25: y+=1
        if 6<=y-y0<=13: bands.append((y0,y))
    else: y+=1
kb=bands[4:]
# paint distinctive markers at KNOWN mypos indices; scan codepoints around them
markers={20:'가', 30:'나', 40:'다'}   # mypos index -> glyph
base=orig.copy(); px=base.load(); f=ImageFont.truetype(KF,10)
for idx,ch in markers.items():
    r=idx//43; c=idx%43; y0,y1=kb[r]; cellx=1+c*12
    for yy in range(y0-3,y1+3):
        for xx in range(cellx-1,cellx+12):
            if 0<=xx<W and 0<=yy<H: px[xx,yy]=(255,255,255,0)
    t=Image.new('L',(16,16),0); ImageDraw.Draw(t).text((1,1),ch,font=f,fill=255)
    arr=(np.array(t)>=128).astype(np.uint8); ys2,xs2=np.where(arr>0)
    gx0,gy0,gx1,gy1=xs2.min(),ys2.min(),xs2.max(),ys2.max(); gh=gy1-gy0+1
    py0=y0+((y1-y0)-gh)//2
    for yy in range(gy0,gy1+1):
        for xx in range(gx0,gx1+1):
            if arr[yy,xx]>0:
                X=cellx+(xx-gx0);Y=py0+(yy-gy0)
                if 0<=X<W and 0<=Y<H: px[X,Y]=(255,255,255,255)
base.save(GOUT)
# scan string: codepoints idx 16..44 in order (spans all 3 markers)
scan=list(range(16,45))
syms=[C0+k for k in scan]
# patch into container 162 string [48] (short, visible)
JP=json.load(open('gxt_JP.json',encoding='utf-8'))
cont=JP[162]; strings=[list(s) for s in cont['strings']]; origsize=cont['end']-cont['off']
strings[46]=syms
out=bytearray(b'DS_GXT'); out+=struct.pack('<H',len(strings))
for s in strings:
    out+=struct.pack('<H',len(s))
    for sym in s: out+=struct.pack('<H',sym&0xFFFF)
out=bytes(out)+b'\x00'*(origsize-len(bytearray(b'DS_GXT')+struct.pack('<H',len(strings))+b''.join(struct.pack('<H',len(s))+b''.join(struct.pack('<H',x&0xFFFF) for x in s) for s in strings)))
# simpler recompute
out=bytearray(b'DS_GXT'); out+=struct.pack('<H',len(strings))
for s in strings:
    out+=struct.pack('<H',len(s))
    for sym in s: out+=struct.pack('<H',sym&0xFFFF)
out=bytes(out); out=out+b'\x00'*(origsize-len(out))
with open(ISO,'r+b') as fp: fp.seek(WADBASE+cont['off']); fp.write(out)
print('markers at mypos',list(markers.items()))
print('scan string [48] = codepoints idx',scan[0],'..',scan[-1])
print('=> read screen: position where 가/나/다 appear reveals offset')
