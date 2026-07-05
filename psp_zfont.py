#!/usr/bin/env python3
"""GAME.PAK zlib 블롭 전수 추출 → 폰트 후보 탐지."""
import zlib, struct
d = open('psp/GAME.PAK', 'rb').read()
hdrs = (0x9c, 0x01, 0xda, 0x5e)
found = []
n_try = 0
# 0x100 정렬로 스캔 (파일 경계 추정)
for off in range(0, len(d)-2, 0x100):
    if d[off] == 0x78 and d[off+1] in hdrs:
        n_try += 1
        try:
            out = zlib.decompress(d[off:off+20_000_000])
        except zlib.error:
            try:
                out = zlib.decompressobj().decompress(d[off:off+20_000_000])
            except Exception:
                continue
        except Exception:
            continue
        if len(out) < 2000:
            continue
        # 폰트 판정: 헤더 type∈{1,2,3} + ng, 또는 PGF, 또는 grayscale 글리프 패턴
        t, ng = struct.unpack_from('<HH', out, 0) if len(out) >= 4 else (0,0)
        is_font = (t in (1,2,3) and 200 <= ng <= 8000)
        pgf = (b'PGF' in out[:64]) or (out[4:8] == b'PGF0')
        found.append((off, len(out), t, ng, is_font, pgf, out[:12].hex()))
print('zlib 시도 %d, 성공 블롭 %d개:' % (n_try, len(found)))
# 폰트 후보 우선
fonts = [f for f in found if f[4] or f[5]]
print('\n[폰트 후보]')
for off, sz, t, ng, isf, pgf, hd in sorted(fonts, key=lambda x:-x[1])[:20]:
    print('  @0x%08x  unpacked=%d  type=%d ng=%d pgf=%s hd=%s' % (off, sz, t, ng, pgf, hd))
print('\n[큰 블롭(>50KB) 전체]')
for off, sz, t, ng, isf, pgf, hd in sorted(found, key=lambda x:-x[1])[:25]:
    print('  @0x%08x  unpacked=%d  type=0x%x ng=%d hd=%s' % (off, sz, t, ng, hd))
