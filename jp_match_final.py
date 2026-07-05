import struct, zlib
import numpy as np
from PIL import Image
im=Image.open(r'C:\Users\Shin\Documents\PPSSPP\PSP\TEXTURES\ULJM05604\new\08f0e2906bafc90f416a2dd6.png').convert('RGBA')
al=np.asarray(im.split()[3]); fp=(al>40)
reg=(slice(96,300),slice(0,300)); target=fp[reg]
def unsw8(buf,W=512):
    b=np.frombuffer(buf[:W*W],dtype=np.uint8);ys,xs=np.mgrid[0:W,0:W]
    return b[(((ys//8)*(W//16)+(xs//16))*128)+((ys%8)*16+(xs%16))]
def unsw4(buf,W=512):
    # 4-bit: 2px/byte, block 32px(16byte)x8row
    b=np.frombuffer(buf[:W*W//2],dtype=np.uint8)
    px=np.empty(W*W,dtype=np.uint8);px[0::2]=b&0xf;px[1::2]=b>>4
    px=px.reshape(W,W)  # linear 4-bit
    return px
d=open('jp/GAME.PAK','rb').read()
locs=[];p=0
while True:
    i=d.find(b'10SA',p)
    if i<0:break
    locs.append(i);p=i+4
best=[]
for i in locs:
    comp=struct.unpack_from('<I',d,i+4)[0]; dec=struct.unpack_from('<I',d,i+8)[0]
    if dec<131072 or dec>600000: continue
    try: out=zlib.decompress(d[i+12:i+12+comp+64])
    except Exception:
        try: out=zlib.decompressobj().decompress(d[i+12:i+12+comp+128])
        except Exception: continue
    for pxoff in (16,0,32):
        # 8-bit
        if pxoff+262144<=len(out):
            for g,mode in ((unsw8(out[pxoff:pxoff+262144]).reshape(512,512),'8sw'),
                           (np.frombuffer(out[pxoff:pxoff+262144],dtype=np.uint8).reshape(512,512),'8lin')):
                m=((g>40)[reg]==target).mean(); best.append((max(m,1-m),i,pxoff,mode,round(m,3)))
        # 4-bit
        if pxoff+131072<=len(out):
            g=unsw4(out[pxoff:pxoff+131072]); m=((g>2)[reg]==target).mean(); best.append((max(m,1-m),i,pxoff,'4lin',round(m,3)))
best.sort(reverse=True)
print('top matches (score, addr, pxoff, mode, raw):')
for s,i,pxoff,mode,m in best[:10]:
    print('  %.3f @0x%08x off=%d %s (%.3f)'%(s,i,pxoff,mode,m))
