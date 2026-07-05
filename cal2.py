import json,struct
from PIL import Image,ImageFont,ImageDraw
import numpy as np
NEW=r'C:\Users\Shin\Documents\PPSSPP\PSP\TEXTURES\ULJM05604\new\08f0e2906bafc90f416a2dd6.png'
GOUT=r'C:\Users\Shin\Documents\PPSSPP\PSP\TEXTURES\ULJM05604\08f0e2906bafc90f416a2dd6.png'
ISO=r'E:\claude session\Grand Theft Auto - Chinatown Wars (Japan).iso';WADBASE=0x18f80000
KF=r'E:\claude session\fonts\ext\Galmuri9.ttf';C0=0x4162;PERROW=42
orig=Image.open(NEW).convert('RGBA');W,H=orig.size
al=np.asarray(orig.split()[3]);rs=(al>40).sum(axis=1);bands=[];y=0
while y<H:
    if rs[y]>55:
        y0=y
        while y<H and rs[y]>25:y+=1
        if 6<=y-y0<=13:bands.append((y0,y))
    else:y+=1
kb=bands[4:]
# markers at row starts (cell = row*42) rows 0..8
marks='가나다라마바사아자'  # row0..8 markers
base=orig.copy();px=base.load();f=ImageFont.truetype(KF,10)
arr=np.array(base);ytop=kb[0][0]-2;ybot=kb[-1][1]+2;arr[ytop:ybot,:,:3]=255;arr[ytop:ybot,:,3]=0
base=Image.fromarray(arr).copy();px=base.load()
scan=[]
for r,ch in enumerate(marks):
    cell=r*PERROW; cp=C0+cell; scan.append(cp)
    c=cell%PERROW;y0,y1=kb[cell//PERROW];cellx=1+c*12
    t=Image.new('L',(16,16),0);ImageDraw.Draw(t).text((1,1),ch,font=f,fill=255)
    a2=(np.array(t)>=128).astype(np.uint8);ys,xs=np.where(a2>0)
    gx0,gy0,gx1,gy1=xs.min(),ys.min(),xs.max(),ys.max();gh=gy1-gy0+1;py0=y0+((y1-y0)-gh)//2
    for yy in range(gy0,gy1+1):
        for xx in range(gx0,gx1+1):
            if a2[yy,xx]>0:
                X=cellx+(xx-gx0);Y=py0+(yy-gy0)
                if 0<=X<W and 0<=Y<H:px[X,Y]=(255,255,255,255)
base.save(GOUT)
# put markers as a string in [48] AND [46] separated by spaces so I can read them
JP=json.load(open('gxt_JP.json',encoding='utf-8'));cont=JP[162];strings=[list(s) for s in cont['strings']];origsize=cont['end']-cont['off']
# interleave codepoints with spaces
syms=[]
for cp in scan: syms+= [cp,0x20]
strings[46]=syms
out=bytearray(b'DS_GXT');out+=struct.pack('<H',len(strings))
for s in strings:
    out+=struct.pack('<H',len(s))
    for sym in s:out+=struct.pack('<H',sym&0xFFFF)
out=bytes(out);out=out+b'\x00'*(origsize-len(out))
open(ISO,'r+b').close()
with open(ISO,'r+b') as fp:fp.seek(WADBASE+cont['off']);fp.write(out)
print('markers 가나다라마바사아자 at row starts 0-8, codepoints:',[hex(c) for c in scan])
print('read [46]: should show 가 나 다 라 마 바 사 아 자 if PERROW=42 correct across rows')
