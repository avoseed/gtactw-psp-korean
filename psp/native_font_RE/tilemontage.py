# -*- coding: utf-8 -*-
import io,sys,struct,zlib
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
import numpy as np
from PIL import Image, ImageDraw
D="C:/Users/Shin/AppData/Local/Temp/claude/E--claude-session/59cae3bc-6439-4587-bb80-4dbe0c210404/scratchpad"
pak=open(r"E:\claude session\psp\GAME.PAK","rb").read()
MAGIC=b'10SA';p=0;tiles=[]
while len(tiles)<48:
    i=pak.find(MAGIC,p)
    if i<0:break
    p=i+4
    comp,dec=struct.unpack_from('<II',pak,i+4)
    if not(0<comp<20000 and dec==16+512+64):continue  # 정확히 32x32 4bpp+CLUT
    try: raw=zlib.decompress(pak[i+12:i+12+comp+64])
    except:continue
    if len(raw)<592 or struct.unpack_from('<I',raw,0)[0]!=4 or raw[4]!=5 or raw[5]!=5:continue
    tiles.append((i,raw))
print("32x32 타일 %d개"%len(tiles))
def unsw4(seg,wb,h):
    o=np.empty(wb*h,dtype=np.uint8);k=0
    for by in range(0,h,8):
        for bx in range(0,wb,16):
            for y in range(8):
                r=(by+y)*wb+bx
                if k+16<=len(seg):o[r:r+16]=seg[k:k+16];k+=16
    return o
def render(raw,swz):
    px=np.frombuffer(raw[16:16+512],dtype=np.uint8)
    clut=np.frombuffer(raw[16+512:16+512+64],dtype=np.uint8).reshape(16,4); aramp=clut[:,3]
    seg=unsw4(px,16,32) if swz else px
    lo=seg&0xf;hi=seg>>4;p=np.empty(1024,dtype=np.uint8);p[0::2]=lo;p[1::2]=hi
    return aramp[p.reshape(32,32)]
for swz in (True,False):
    cols=8;rows=(len(tiles)+cols-1)//cols;S=2
    cv=Image.new("L",(cols*(32*S+3),rows*(32*S+3)),30)
    for idx,(i,raw) in enumerate(tiles):
        img=render(raw,swz)
        im=Image.fromarray(img.astype(np.uint8),"L").resize((32*S,32*S),Image.NEAREST)
        cv.paste(im,((idx%cols)*(32*S+3),(idx//cols)*(32*S+3)))
    cv.save(D+"/montage32_%s.png"%("swz" if swz else "lin"))
print("saved montage32_swz/lin.png")
