#!/usr/bin/env python3
"""폰트 글리프 시트 PNG — idx 0..N 을 격자로 렌더해 인코딩/포맷 눈으로 확정.
사용: python psp_fontsheet.py <base_hex> [height] [packbytes] [msb0/1]
"""
import struct, sys
from PIL import Image, ImageDraw

wad = open('psp/ROM.WAD', 'rb').read()
base = int(sys.argv[1], 16)
H = int(sys.argv[2]) if len(sys.argv) > 2 else 8
PB = int(sys.argv[3]) if len(sys.argv) > 3 else 1
MSB = (len(sys.argv) > 4 and sys.argv[4] == '1')
t, ng = struct.unpack_from('<HH', wad, base)
N = min(128, ng)
S = 4  # scale
CW, CH = 18, H + 6   # cell grid in glyph px
cols = 16
rows = (N + cols - 1) // cols
img = Image.new('RGB', (cols * CW * S, rows * CH * S), (20, 20, 26))
d = ImageDraw.Draw(img)
for idx in range(N):
    w, fl, off = struct.unpack_from('<BBH', wad, base + 4 + idx * 4)
    gx = (idx % cols) * CW * S
    gy = (idx // cols) * CH * S
    # 예상 ASCII 문자 (char = idx + 0x20)
    ch = idx + 0x20
    d.text((gx + 1, gy + 1), chr(ch) if 32 <= ch < 127 else '?', fill=(120, 120, 140))
    for x in range(min(w, CW)):
        cb = base + off + x * PB
        if cb + PB > len(wad):
            break
        v = wad[cb] if PB == 1 else struct.unpack_from('<H', wad, cb)[0]
        for y in range(H):
            bit = ((v >> (H - 1 - y)) & 1) if MSB else ((v >> y) & 1)
            if bit:
                px = gx + x * S
                py = gy + 6 * S + y * S
                d.rectangle([px, py, px + S - 1, py + S - 1], fill=(235, 235, 245))
out = 'fontsheet_%x_h%d_pb%d_%s.png' % (base, H, PB, 'msb' if MSB else 'lsb')
img.save(out)
print('wrote', out, ' (%d glyphs, type=%d ng=%d)' % (N, t, ng))
