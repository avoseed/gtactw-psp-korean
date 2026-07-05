#!/usr/bin/env python3
"""대사 폰트 파악 + 번역 가능성: 자막 텍스트가 GXT에 있나 + 폰트 서브파일 전수."""
import struct

wad = open('psp/ROM.WAD', 'rb').read()
toc = open('psp/ROM.TOC', 'rb').read()

# 1) 자막 문자열 "Kowloon" 이 GXT(편집가능 텍스트)에 있나? (u16-LE 인코딩)
needle = 'Kowloon'.encode('utf-16-le')
hits = []
pos = 0
while True:
    i = wad.find(needle, pos)
    if i < 0:
        break
    hits.append(i)
    pos = i + 2
print('[번역경로] "Kowloon" (u16) found at %d location(s):' % len(hits))
for i in hits[:5]:
    # 앞쪽에서 가장 가까운 DS_GXT 헤더 찾기
    g = wad.rfind(b'DS_GXT', max(0, i - 0x20000), i)
    print('   @0x%08x  (nearest DS_GXT @0x%x)  ctx=%r' % (
        i, g, wad[i-2:i+40].decode('utf-16-le', 'replace')))

# 전체 문장 확인
for phrase in ['My father is dead', 'avenge him', 'philandering']:
    n = wad.find(phrase.encode('utf-16-le'))
    print('   %r -> %s' % (phrase, ('@0x%x'%n) if n>=0 else 'NOT FOUND'))

# 2) TOC 폰트 서브파일 전수 (type 1/2/3, ng 합리적, 레코드가 size 안에)
N = len(toc) // 12
ent = [struct.unpack_from('<III', toc, k * 12) for k in range(N)]
print('\n[폰트 후보 — TOC 기반]')
print(' %-10s %-10s %-8s %s' % ('off', 'size', 'type/ng', 'bytes/glyph(avg)'))
fonts = []
for h, o, s in ent:
    if not (0 < o < len(wad) and 8 < s < 5_000_000 and o + s <= len(wad)):
        continue
    t, ng = struct.unpack_from('<HH', wad, o)
    if t in (1, 2, 3) and 30 <= ng <= 8000:
        rec_end = 4 + ng * 4
        if rec_end < s:
            data_bytes = s - rec_end
            bpg = data_bytes / ng
            # 레코드 width 분포 표본
            ws = [wad[o + 4 + g*4] for g in range(0, min(ng, 200))]
            wmax = max(ws); wcommon = max(set(ws), key=ws.count)
            fonts.append((o, s, t, ng, bpg, wmax, wcommon))
fonts.sort(key=lambda f: -f[3])
for o, s, t, ng, bpg, wmax, wc in fonts:
    print('  0x%08x 0x%-8x t%d/ng%-5d  bpg=%.1f wMax=%d wCommon=%d' % (o, s, t, ng, bpg, wmax, wc))
print('총 %d개 폰트형 서브파일' % len(fonts))
