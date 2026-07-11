# -*- coding: utf-8 -*-
"""전 타이틀 슬롯 stride 파편 스캔 (off간격 기준).
각 슬롯의 실효 stride = (다음슬롯off - 이번off)//2.
저장 STRIDE=15로 쓰므로, col >= eff_stride 컬럼에 잉크가 있으면
다음 슬롯 영역 침범 → 그 슬롯 파편 or 이번 슬롯 꼬리가 이웃에 샘.
'받'류 파편을 전수 파악."""
import struct, json, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

TCB = 0x7a3200; N = 604; C0 = 0x4023; STRIDE = 15
GLYPH_LO = TCB + N*4; GLYPH_HI = 0x7a7f60
raw = open(r'gtactw_jp_KR_149on.nds', 'rb').read()
a = json.load(open('kr_assign.json', encoding='utf-8'))

painted = {}
for ch, c in a.items():
    if c >= 0x4000 and 0 <= (c-C0) < N and 0xAC00 <= ord(ch) <= 0xD7A3:
        painted[c-C0] = ch

def xshift(w): return 3 if w >= 16 else 0
recs = [struct.unpack_from('<BBH', raw, TCB + s*4) for s in range(N)]

gap_hist = {}
frag = []
for s in sorted(painted):
    ch = painted[s]
    w, fl, off = recs[s]
    if not (2 <= w <= 40): continue
    b = TCB + off - xshift(w)
    if b < GLYPH_LO or b + 2*STRIDE > GLYPH_HI: continue
    cols = [raw[b+x] | (raw[b+STRIDE+x] << 8) for x in range(STRIDE)]
    gap = (recs[s+1][2] - off) if s+1 < N else STRIDE*2
    gap_hist[gap] = gap_hist.get(gap, 0) + 1
    eff = gap // 2  # 실효 stride
    # eff..STRIDE-1 컬럼(다음슬롯 영역)에 잉크?
    over = [x for x in range(eff, STRIDE) if cols[x]]
    if over:
        frag.append((s, ch, w, gap, eff, over, ['%04x'%cols[x] for x in over]))

print('off간격 분포:', dict(sorted(gap_hist.items())))
print('=== 다음슬롯 영역(col>=eff) 침범 잉크 슬롯: %d개 ===' % len(frag))
for s, ch, w, gap, eff, over, vals in frag:
    print('slot%3d %s w=%d gap=%d eff=%d 침범col=%s vals=%s' % (s, ch, w, gap, eff, over, vals))
