#!/usr/bin/env python3
"""PSP 폰트 글리프 디코드 — 높이(8/16px)·인코딩(char-0x20) 확정."""
import struct, sys

wad = open('psp/ROM.WAD', 'rb').read()
base = int(sys.argv[1], 16) if len(sys.argv) > 1 else 0x423200
t, ng = struct.unpack_from('<HH', wad, base)
print('font @0x%x type=%d ng=%d' % (base, t, ng))

def rec(i):
    w, fl, off = struct.unpack_from('<BBH', wad, base + 4 + i * 4)
    return w, fl, off

def render(ch, height, packbytes):
    idx = ord(ch) - 0x20   # EU 선형 인코딩 가설
    if not (0 <= idx < ng):
        return
    w, fl, off = rec(idx)
    gp = base + off
    print(" '%s' idx=%d w=%d fl=0x%02x off=0x%x  height=%d packbytes=%d:" % (ch, idx, w, fl, off, height, packbytes))
    for y in range(height):
        row = ''
        for x in range(w):
            col_base = gp + x * packbytes
            if packbytes == 1:
                bit = (wad[col_base] >> y) & 1
            else:
                val = struct.unpack_from('<H', wad, col_base)[0]
                bit = (val >> y) & 1
            row += '#' if bit else '.'
        print('   ' + row)

# 'A' 'B' 를 8px(1byte/col)과 16px(2byte/col) 두 가설로
for ch in ['A', 'B', 'a']:
    print('--- assume 8px (1 byte/col) ---')
    render(ch, 8, 1)
    print('--- assume 16px (2 byte/col) ---')
    render(ch, 16, 2)
