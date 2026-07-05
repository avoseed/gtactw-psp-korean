import struct, zlib
import numpy as np
from PIL import Image
im=Image.open(r'C:\Users\Shin\Documents\PPSSPP\PSP\TEXTURES\ULJM05604\new\08f0e2906bafc90f416a2dd6.png').convert('RGBA')
al=np.asarray(im.split()[3]); fp=(al>40)
def unswizzle8(buf,W=512,Hh=512):
    b=np.frombuffer(buf[:W*Hh],dtype=np.uint8)
    ys,xs=np.mgrid[0:Hh,0:W]
    O=(((ys//8)*(W//16)+(xs//16))*128)+((ys%8)*16+(xs%16))
    return b[O]
d=open('jp/GAME.PAK','rb').read()
locs=[];p=0
while True:
    i=d.find(b'10SA',p)
    if i<0:break
    locs.append(i);p=i+4
best=[]
checked=0
for i in locs:
    comp=struct.unpack_from('<I',d,i+4)[0]; dec=struct.unpack_from('<I',d,i+8)[0]
    if not (262144<=dec<400000): continue
    try: out=zlib.decompress(d[i+12:i+12+comp+64])
    except Exception:
        try: out=zlib.decompressobj().decompress(d[i+12:i+12+comp+128])
        except Exception: continue
    if len(out)<262144: continue
    checked+=1
    for pxoff in (16,0,32):
        if pxoff+262144>len(out): continue
        raw=np.frombuffer(out[pxoff:pxoff+262144],dtype=np.uint8)
        for mode in ('sw','lin'):
            g = unswizzle8(out[pxoff:pxoff+262144]) if mode=='sw' else raw.reshape(512,512)
            gb=(g>40)
            m=(gb==fp).mean()
            if m>0.7 or (1-m)>0.7:   # match or inverse-match
                best.append((max(m,1-m),i,pxoff,mode,round(m,3)))
best.sort(reverse=True)
print('checked %d type5; top matches:'%checked)
for s,i,pxoff,mode,m in best[:8]:
    print('  score=%.3f 10SA@0x%08x pxoff=%d %s (raw=%.3f)'%(s,i,pxoff,mode,m))
if not best: print('  no match >0.7')
