import struct, zlib
import numpy as np
from PIL import Image
# dumped atlas (unswizzled RGBA) binary fingerprint
im=Image.open(r'C:\Users\Shin\Documents\PPSSPP\PSP\TEXTURES\ULJM05604\new\08f0e2906bafc90f416a2dd6.png').convert('RGBA')
al=np.asarray(im.split()[3]); fp=(al>40).astype(np.uint8)   # 512x512 ink map
# PSP swizzle unswizzle for 8-bit 512-wide texture: 16-byte x 8-row blocks
def unswizzle8(buf, W=512, Hh=512):
    out=np.empty((Hh,W),dtype=np.uint8)
    bw=W//16
    b=np.frombuffer(buf[:W*Hh],dtype=np.uint8)
    # vectorized: for each linear (x,y) compute swizzled offset
    ys,xs=np.mgrid[0:Hh,0:W]
    bx=xs%16; by=ys%8; bcol=xs//16; brow=ys//8
    O=((brow*bw+bcol)*128)+(by*16+bx)
    out=b[O]
    return out
d=open('jp/GAME.PAK','rb').read()
locs=[];p=0
while True:
    i=d.find(b'10SA',p)
    if i<0:break
    locs.append(i);p=i+4
print('scanning %d blocks for atlas (swizzle-aware)...'%len(locs))
region_y=slice(60,130); region_x=slice(0,256)
target=fp[region_y,region_x]
hits=0;checked=0
for i in locs:
    comp=struct.unpack_from('<I',d,i+4)[0]; dec=struct.unpack_from('<I',d,i+8)[0]
    if not (260000<dec<270000): continue
    try: out=zlib.decompress(d[i+12:i+12+comp+64])
    except Exception:
        try: out=zlib.decompressobj().decompress(d[i+12:i+12+comp+128])
        except Exception: continue
    if len(out)<16+262144: continue
    checked+=1
    for pxoff in (16,32,48,0):
        if pxoff+262144>len(out): continue
        try:
            un=unswizzle8(out[pxoff:pxoff+262144])
        except Exception: continue
        pbin=(un>40).astype(np.uint8)
        m=(pbin[region_y,region_x]==target).mean()
        # also try non-swizzled (linear) interpretation
        lin=np.frombuffer(out[pxoff:pxoff+262144],dtype=np.uint8).reshape(512,512)
        ml=((lin>40).astype(np.uint8)[region_y,region_x]==target).mean()
        best=max(m,ml)
        if best>0.85:
            print('*** MATCH 10SA@0x%08x declen=%d pxoff=%d swizzle=%.3f linear=%.3f'%(i,len(out),pxoff,m,ml))
            open('jp_atlasfile.bin','wb').write(out); hits+=1
    if hits>=1: break
print('checked %d type5 textures, hits=%d'%(checked,hits))
