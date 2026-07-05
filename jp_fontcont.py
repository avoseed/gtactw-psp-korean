import struct
from PIL import Image
import numpy as np
wad=open('jp/ROM.WAD','rb').read()
BASE=0x05aef800; SIZE=0x5868d5
ne=struct.unpack_from('<I',wad,BASE)[0]//4
offs=[struct.unpack_from('<I',wad,BASE+i*4)[0] for i in range(ne)]
subs=[(i,offs[i],(offs[i+1] if i+1<ne else SIZE)-offs[i]) for i in range(ne)]
print('container entries=%d'%ne)
# find font-like subs: type header {u16 type in 1,2,3, u16 ng} + records
fonts=[]
for i,o,sz in subs:
    if sz<2000: continue
    ao=BASE+o
    t,ng=struct.unpack_from('<HH',wad,ao)
    if t in (1,2,3) and 100<=ng<=8000:
        # check records plausible (w 0-40, off nondecreasing)
        try:
            ws=[wad[ao+4+k*4] for k in range(min(ng,100))]
            ofs=[struct.unpack_from('<H',wad,ao+4+k*4+2)[0] for k in range(min(ng,100))]
        except: continue
        nz=[k for k in range(len(ws)) if ws[k]]
        if nz and all(0<=w<=40 for w in ws):
            fonts.append((i,ao,sz,t,ng))
print('font subresources:',len(fonts))
for i,ao,sz,t,ng in fonts:
    print('  sub[%d] @0x%08x size=0x%x type=%d ng=%d hdr=%s'%(i,ao,sz,t,ng,wad[ao:ao+8].hex()))
# also list the LARGEST subs (font glyph data might be large)
big=sorted(subs,key=lambda s:-s[2])[:10]
print('\nlargest subresources:')
for i,o,sz in big:
    ao=BASE+o;t,ng=struct.unpack_from('<HH',wad,ao)
    print('  sub[%d] @0x%08x size=0x%x  hdr type=%d ng=%d  %s'%(i,ao,sz,t,ng,wad[ao:ao+8].hex()))
