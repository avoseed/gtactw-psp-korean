#!/usr/bin/env python3
"""PSP 폰트 글리프 포맷 분석 — 한글 글리프 제작 가능성 확인."""
import struct, sys

wad = open('psp/ROM.WAD', 'rb').read()

def examine(base, label):
    t, ng = struct.unpack_from('<HH', wad, base)
    print('\n=== %s @0x%08x  type=%d nGlyphs=%d ===' % (label, base, t, ng))
    # NDS 가정: 레코드 = {u8 w, u8 fl, u16 off} × ng, off는 폰트 base 기준 절대
    recs = []
    for g in range(ng):
        w, fl, off = struct.unpack_from('<BBH', wad, base + 4 + g * 4)
        recs.append((w, fl, off))
    ws = [r[0] for r in recs]
    offs = [r[2] for r in recs]
    print('  width range %d..%d  offset range 0x%x..0x%x' % (min(ws), max(ws), min(offs), max(offs)))
    # 레코드 영역 끝
    rec_end = base + 4 + ng * 4
    print('  record area ends @0x%x  (firstGlyphOff=0x%x abs=0x%x)' % (rec_end, offs[0], base + offs[0]))
    # 처음 8개 레코드
    for g in range(8):
        w, fl, off = recs[g]
        print('    glyph[%d] w=%d fl=0x%02x off=0x%x' % (g, w, fl, off))
    # 글리프 데이터 추정: 두 연속 글리프 off 차이로 bytes/glyph 추정
    diffs = sorted(set(offs[g+1]-offs[g] for g in range(min(50, ng-1)) if offs[g+1] > offs[g]))[:8]
    print('  consecutive offset diffs (bytes/glyph hints):', diffs)
    # 첫 글리프 픽셀 덤프 (w 바이트 가정, 여러 높이 가설로 표시)
    g0 = recs[1] if recs[0][0] == 0 else recs[0]
    w, fl, off = g0
    gp = base + off
    print('  glyph#(w=%d) raw @0x%x:' % (w, gp), ' '.join('%02x' % wad[gp + k] for k in range(min(w * 4, 48))))

# 명령행으로 base 지정 가능, 없으면 주요 후보들
if len(sys.argv) > 1:
    examine(int(sys.argv[1], 16), 'custom')
else:
    for base, lbl in [(0x001d5a00, 'small~NDS유사 1799'),
                      (0x001d3d00, 'type2 768'),
                      (0x061f3800, 'BIG type2 4382 w17'),
                      (0x001b6100, 'type1 4609 w16')]:
        examine(base, lbl)
