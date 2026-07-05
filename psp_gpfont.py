#!/usr/bin/env python3
"""GAME.PAK AA 폰트 검사 — 헤더/레코드 + 그레이스케일 렌더로 자막 폰트 확인."""
import struct, sys
from PIL import Image
d = open('psp/GAME.PAK', 'rb').read()
base = int(sys.argv[1], 16) if len(sys.argv) > 1 else 0x11de00
t, ng = struct.unpack_from('<HH', d, base)
print('GAME.PAK font @0x%x type=%d ng=%d' % (base, t, ng))
print('header+rec hex:')
for r in range(0, 48, 16):
    print('  +%03x: %s' % (r, ' '.join('%02x' % d[base+r+k] for k in range(16))))
# 레코드 {u8 w,u8 fl,u16 off} 가정
recs = [struct.unpack_from('<BBH', d, base+4+i*4) for i in range(min(ng, 4368))]
ws = [r[0] for r in recs[:300]]
offs = [r[2] for r in recs[:300]]
print('first widths:', ws[:16])
print('first offs:', ['0x%x'%o for o in offs[:16]])
rec_end = 4 + ng*4
print('rec_end rel=0x%x (abs=0x%x)' % (rec_end, base+rec_end))
# 글리프 데이터 영역을 그레이스케일 raw 이미지로
W = 512; H = 256
img = Image.new('L', (W, H), 0); px = img.load()
ds = base + rec_end
for i in range(W*H):
    if ds+i < len(d):
        px[i % W, i // W] = d[ds+i]
img.save('gpfont_gray.png')
print('wrote gpfont_gray.png (raw grayscale from data start)')
