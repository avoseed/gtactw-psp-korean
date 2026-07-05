#!/usr/bin/env python3
"""폰트+인코딩+bit순서 스윕 — 어느 조합이 'ABC...'를 읽히게 렌더하나."""
import struct
wad = open('psp/ROM.WAD', 'rb').read()

def try_font(base, text='ABCDEFG', off0=0x20, msb=False, h=8, pb=1):
    t, ng = struct.unpack_from('<HH', wad, base)
    glyphs = []
    maxw = 0
    for ch in text:
        idx = ord(ch) - off0
        if not (0 <= idx < ng):
            glyphs.append((0, [])); continue
        w, fl, off = struct.unpack_from('<BBH', wad, base + 4 + idx * 4)
        cols = []
        for x in range(w):
            cb = base + off + x * pb
            if cb + pb > len(wad): break
            v = wad[cb] if pb == 1 else struct.unpack_from('<H', wad, cb)[0]
            cols.append(v)
        glyphs.append((w, cols)); maxw = max(maxw, w)
    # 가로로 이어 렌더
    out = []
    for y in range(h):
        line = ''
        for w, cols in glyphs:
            for x in range(w):
                v = cols[x] if x < len(cols) else 0
                bit = ((v >> (h-1-y)) & 1) if msb else ((v >> y) & 1)
                line += '#' if bit else ' '
            line += '|'
        out.append(line)
    return out

import sys
base = int(sys.argv[1], 16)
for off0 in (0x20, 0):
    for msb in (False, True):
        print('=== base=0x%x off0=0x%x msb=%s (8px,1B/col) ===' % (base, off0, msb))
        for line in try_font(base, 'ABCDEF', off0, msb, 8, 1):
            print(line)
        print()
