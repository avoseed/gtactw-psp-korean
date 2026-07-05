#!/usr/bin/env python3
"""레코드 인덱스 라벨 + full width 렌더로 문자 매핑 확정."""
import struct, sys
from PIL import Image, ImageDraw
wad = open('psp/ROM.WAD', 'rb').read()
base = 0x423200
ng = struct.unpack_from('<H', wad, base + 2)[0]
recs = [struct.unpack_from('<BBH', wad, base + 4 + i * 4) for i in range(ng)]
lo = int(sys.argv[1]) if len(sys.argv) > 1 else 0
hi = int(sys.argv[2]) if len(sys.argv) > 2 else 48
S = 8
CW, CH = 14, 16
cols = 12
n = hi - lo
rows = (n + cols - 1) // cols
img = Image.new('RGB', (cols * CW * S, rows * CH * S), (18, 18, 24))
d = ImageDraw.Draw(img)
for k in range(n):
    idx = lo + k
    w, fl, off = recs[idx]
    gx = (k % cols) * CW * S
    gy = (k // cols) * CH * S
    d.text((gx + 1, gy + 1), str(idx), fill=(120, 170, 120))
    for x in range(min(w, 13)):
        v = wad[base + off + x]
        for y in range(8):
            if (v >> y) & 1:
                px = gx + x * S; py = gy + 8 * S + y * S
                d.rectangle([px, py, px + S - 1, py + S - 1], fill=(240, 240, 250))
img.save('idxsheet.png')
print('wrote idxsheet.png idx %d..%d' % (lo, hi-1))
