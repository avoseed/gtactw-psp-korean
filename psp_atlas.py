#!/usr/bin/env python3
"""262KB 압축해제 파일을 그레이스케일 텍스처로 렌더 → 폰트 아틀라스 확인."""
import struct, zlib, sys
from PIL import Image
d = open('psp/GAME.PAK', 'rb').read()

def decomp_at(off):
    comp=struct.unpack_from('<I',d,off+4)[0]
    try: return zlib.decompress(d[off+12:off+12+comp+64])
    except Exception: return zlib.decompressobj().decompress(d[off+12:off+12+comp+128])

targets = [int(x,16) for x in sys.argv[1:]] or [0x00306000, 0x008b6800, 0x00c8a800]
for off in targets:
    out = decomp_at(off)
    print('10SA@0x%x unpacked=%d head16=%s' % (off, len(out), out[:16].hex()))
    # 여러 (skip,width) 조합으로 그레이스케일 렌더
    for skip, W in [(0,512),(16,512),(0,256),(32,512),(0,1024)]:
        n = len(out)-skip
        H = n//W
        if H < 64 or H > 2048: continue
        img = Image.new('L',(W,min(H,512)))
        px=img.load()
        for y in range(min(H,512)):
            for x in range(W):
                px[x,y]=out[skip+y*W+x]
        fn='atlas_%x_s%d_w%d.png'%(off,skip,W)
        img.save(fn)
        print('  wrote %s (%dx%d)'%(fn,W,min(H,512)))
        break  # 첫 합리적 조합만
