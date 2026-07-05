#!/usr/bin/env python3
"""ROM.WAD 내 PNG 추출 — 폰트 텍스처 아틀라스 후보 확인."""
wad = open('psp/ROM.WAD', 'rb').read()
sig = b'\x89PNG\r\n\x1a\n'
iend = b'IEND\xaeB`\x82'
pos = 0; n = 0
while True:
    i = wad.find(sig, pos)
    if i < 0:
        break
    j = wad.find(iend, i)
    if j < 0:
        pos = i + 8; continue
    end = j + 8
    data = wad[i:end]
    # 크기 추출 (IHDR: width/height at offset 16,20 big-endian)
    import struct
    w = struct.unpack_from('>I', wad, i + 16)[0]
    h = struct.unpack_from('>I', wad, i + 20)[0]
    name = 'wadpng_%d_%dx%d.png' % (n, w, h)
    open(name, 'wb').write(data)
    print('PNG[%d] @0x%08x  %dx%d  %d bytes -> %s' % (n, i, w, h, len(data), name))
    n += 1
    pos = end
print('total %d PNG' % n)
