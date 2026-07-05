#!/usr/bin/env python3
"""읽히는 글리프 스트립 + 레코드 경계/idx 마커 → idx↔문자 확정."""
import struct, sys
from PIL import Image, ImageDraw
wad = open('psp/ROM.WAD', 'rb').read()
base = 0x423200
ng = struct.unpack_from('<H', wad, base + 2)[0]
recs = [struct.unpack_from('<BBH', wad, base + 4 + i * 4) for i in range(ng)]
d0 = min(r[2] for r in recs)            # data start offset (rel base)
# 표시할 데이터 컬럼 범위
c0 = int(sys.argv[1]) if len(sys.argv) > 1 else 0
c1 = int(sys.argv[2]) if len(sys.argv) > 2 else 300
S = 6
W = (c1 - c0)
img = Image.new('RGB', (W * S, 8 * S + 26), (16, 16, 22))
d = ImageDraw.Draw(img)
# 글리프 픽셀 (연속 바이트 = 컬럼)
for x in range(W):
    v = wad[base + d0 + c0 + x]
    for y in range(8):
        if (v >> y) & 1:
            px = x * S; py = 22 + y * S
            d.rectangle([px, py, px + S - 1, py + S - 1], fill=(240, 240, 250))
# 레코드 경계: off-d0 가 [c0,c1) 안인 record idx
for idx in range(ng):
    col = recs[idx][2] - d0
    if c0 <= col < c1:
        x = (col - c0) * S
        d.line([(x, 20), (x, 22 + 8 * S)], fill=(220, 80, 80))
        if idx % 1 == 0:
            d.text((x + 1, 1 + (idx % 2) * 9), str(idx), fill=(200, 200, 120))
img.save('stripmark.png')
print('wrote stripmark.png cols %d..%d (data off rel base 0x%x)' % (c0, c1, d0))
