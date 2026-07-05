import struct, zlib
import numpy as np
from PIL import Image
# dumped atlas binary fingerprint
im=Image.open(r'C:\Users\Shin\Documents\PPSSPP\PSP\TEXTURES\ULJM05604\new\08f0e2906bafc90f416a2dd6.png').convert('RGBA')
al=np.asarray(im.split()[3])  # 512x512 alpha
fp=(al>40).astype(np.uint8)   # binary ink map
# distinctive region: rows 60-120 (kanji rows 0-2), cols 0-256
region=fp[60:130,0:256]
print('fingerprint region sum=%d'%region.sum())
d=open('jp/GAME.PAK','rb').read()
locs=[];p=0
while True:
    i=d.find(b'10SA',p)
    if i<0: break
    locs.append(i);p=i+4
print('scanning %d blocks for 512x512 8-bit texture matching atlas...'%len(locs))
hits=0
for i in locs:
    comp=struct.unpack_from('<I',d,i+4)[0]; dec=struct.unpack_from('<I',d,i+8)[0]
    if not (260000<dec<270000): continue   # ~263184 type5
    try: out=zlib.decompress(d[i+12:i+12+comp+64])
    except Exception:
        try: out=zlib.decompressobj().decompress(d[i+12:i+12+comp+128])
        except Exception: continue
    if len(out)<263184: continue
    t=struct.unpack_from('<I',out,0)[0]
    # try pixel data at offset 16 (after 16B header), 512x512 8-bit
    for pxoff in (16,):
        if pxoff+262144>len(out): continue
        px=np.frombuffer(out[pxoff:pxoff+262144],dtype=np.uint8).reshape(512,512)
        pbin=(px>40).astype(np.uint8)
        preg=pbin[60:130,0:256]
        match=(preg==region).mean()
        if match>0.9:
            print('*** MATCH 10SA@0x%08x declen=%d type=%d pxoff=%d match=%.3f'%(i,len(out),t,pxoff,match))
            open('jp_atlasfile.bin','wb').write(out)
            print('   saved jp_atlasfile.bin'); hits+=1
    if hits>=1: break
print('done hits=%d'%hits)
