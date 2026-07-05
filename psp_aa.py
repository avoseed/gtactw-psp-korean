#!/usr/bin/env python3
"""AA 폰트 위치·포맷 파악."""
import struct
from PIL import Image
wad = open('psp/ROM.WAD', 'rb').read()
toc = open('psp/ROM.TOC', 'rb').read()
N = len(toc)//12
ent = [struct.unpack_from('<III', toc, k*12) for k in range(N)]

# 1) AA 후보들이 속한 TOC 서브파일 찾기
targets = [0x05cbf000, 0x05fc7600, 0x061f3800, 0x0638db00, 0x063f6500, 0x065c8f00, 0x065e6f00]
print('[AA 후보 -> 포함 TOC 서브파일]')
packs = {}
for tgt in targets:
    for h, o, s in ent:
        if o <= tgt < o + s:
            print('  0x%08x  in subfile off=0x%08x size=0x%x (%.1fMB)  rel=0x%x' % (tgt, o, s, s/1048576, tgt-o))
            packs.setdefault((o, s), []).append(tgt)
            break
    else:
        print('  0x%08x  NOT in any TOC subfile' % tgt)

# 2) 0x061f3800 AA 폰트 헤더/레코드 hexdump
base = 0x061f3800
t, ng = struct.unpack_from('<HH', wad, base)
print('\n[0x%x] type=%d ng=%d' % (base, t, ng))
print(' header+rec hex:')
for r in range(0, 48, 16):
    print('  +%03x: %s' % (r, ' '.join('%02x' % wad[base+r+k] for k in range(16))))

# 3) 데이터 영역을 그레이스케일 이미지로 (레코드 뒤부터). 글리프 보이는지.
rec_end = base + 4 + ng*4
W = 480
H = 220
img = Image.new('L', (W, H), 0)
px = img.load()
for i in range(W*H):
    if rec_end + i < len(wad):
        px[i % W, i // W] = wad[rec_end + i]
img.save('aa_graydump.png')
print('\nwrote aa_graydump.png (그레이스케일 raw, rec_end=0x%x)' % rec_end)
