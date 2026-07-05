#!/usr/bin/env python3
"""압축해제된 7391 파일에서 폰트(PGF/glyph) 검색 + 헤더 분포."""
import struct, zlib
from collections import Counter
d = open('psp/GAME.PAK', 'rb').read()
locs = []
p=0
while True:
    i=d.find(b'10SA',p)
    if i<0: break
    locs.append(i); p=i+4

files=[]
for i in locs:
    comp=struct.unpack_from('<I',d,i+4)[0]; dec=struct.unpack_from('<I',d,i+8)[0]
    if not (0<comp<50_000_000 and 0<dec<100_000_000): continue
    try: out=zlib.decompress(d[i+12:i+12+comp+64])
    except Exception:
        try: out=zlib.decompressobj().decompress(d[i+12:i+12+comp+128])
        except Exception: continue
    files.append((i,out))
print('files=%d' % len(files))

# PGF/폰트 시그니처 검색
print('\n[PGF / 폰트 시그니처 포함 파일]')
hits=0
for i,out in files:
    for sig in (b'PGF', b'.pgf', b'Type1', b'FontType', b'NewRoman', b'sceFont', b'.fnt', b'GIM\x00', b'.GIM'):
        if sig in out[:200000]:
            j=out.find(sig)
            print('  10SA@0x%08x size=%d  %r@%d ctx=%r' % (i,len(out),sig,j,out[max(0,j-4):j+16]))
            hits+=1
            break
    if hits>40: break
print('  PGF/폰트 시그니처 히트:', hits)

# 헤더 첫 4바이트 분포 (포맷군 파악)
hdrs=Counter(bytes(out[:4]) for _,out in files)
print('\n[헤더 첫 4B 분포 top20]')
for h,c in hdrs.most_common(20):
    pr=''.join(chr(x) if 32<=x<127 else '.' for x in h)
    print('  %s %r : %d' % (h.hex(),pr,c))

# 8px 폰트류(첫바이트 01/02, 그뒤 ng) 후보 — ng 범위 넓게
print('\n[type1/2 헤더 + ng 100~12000]')
fc=0
for i,out in files:
    if len(out)<16: continue
    t,ng=struct.unpack_from('<HH',out,0)
    if t in (1,2) and 100<=ng<=12000:
        w0=out[4]
        if 0<w0<=64:
            fc+=1
            if fc<=20: print('  10SA@0x%08x size=%d type=%d ng=%d w0=%d hd=%s'%(i,len(out),t,ng,w0,out[:8].hex()))
print('  후보:',fc)
