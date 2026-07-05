#!/usr/bin/env python3
"""'10SA'+zlib 파일 전수 추출 → 폰트 식별."""
import struct, zlib
d = open('psp/GAME.PAK', 'rb').read()
MAGIC = b'10SA'
locs = []
p = 0
while True:
    i = d.find(MAGIC, p)
    if i < 0: break
    locs.append(i); p = i + 4
print('"10SA" 파일 %d개' % len(locs))

fonts = []
big = []
ok = 0
for i in locs:
    comp = struct.unpack_from('<I', d, i+4)[0]
    dec = struct.unpack_from('<I', d, i+8)[0]
    if not (0 < comp < 50_000_000 and 0 < dec < 100_000_000):
        continue
    try:
        out = zlib.decompress(d[i+12:i+12+comp+16])
    except Exception:
        try: out = zlib.decompressobj().decompress(d[i+12:i+12+comp+64])
        except Exception: continue
    ok += 1
    # 폰트 판정
    t, ng = struct.unpack_from('<HH', out, 0) if len(out)>=4 else (0,0)
    head = out[:8]
    is_font = (t in (1,2,3) and 500 <= ng <= 8000 and out[4] in range(1,64))
    pgf = b'PGF' in out[:80]
    if is_font or pgf:
        fonts.append((i, len(out), t, ng, pgf, head.hex()))
    if len(out) > 100000:
        big.append((i, len(out), t, ng, head.hex()))

print('압축해제 성공 %d개' % ok)
print('\n[폰트 후보]')
for i, sz, t, ng, pgf, hd in sorted(fonts, key=lambda x:-x[1])[:30]:
    print('  10SA@0x%08x  unpacked=%d  type=%d ng=%d pgf=%s hd=%s' % (i, sz, t, ng, pgf, hd))
print('\n[대형 파일 >100KB (top20)]')
for i, sz, t, ng, hd in sorted(big, key=lambda x:-x[1])[:20]:
    print('  10SA@0x%08x  unpacked=%8d  type=0x%x ng=%d hd=%s' % (i, sz, t, ng, hd))
