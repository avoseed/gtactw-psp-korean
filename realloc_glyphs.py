# -*- coding: utf-8 -*-
"""타이틀 글리프 재배치: 실제 쓰이는 슬롯만 stride15(30B) 독립간격 배치.
목적: w15 슬롯(off간격28) col14에 옆글자 잉크 겹치는 파편(받/면/역 등) 근본제거.
방법: 각 슬롯을 30B 독립창에 저장 → col14가 자기 빈영역 → 침범0.
- 한글 슬롯: Galmuri9(주의=Galmuri14) 재렌더(파편없는 순수), MAXW=13 클립.
- 비한글 타이틀 슬롯(28): 원본 글리프 보존(클리어 전 추출).
- rec.w/fl 불변(크래시 회피), off만 갱신. 미사용 167슬롯은 버림.
사용: py -X utf8 realloc_glyphs.py <src> <out>
"""
import struct, json, sys
from title_font_kr import render_cell_bdf_baseline

TCB = 0x7a3200; N = 604; C0 = 0x4023
GLYPH_LO = TCB + N*4; GLYPH_HI = 0x7a7f60
STRIDE = 15; MAXW = 13
FONT9 = 'fonts/ext/Galmuri9.bdf'; FONT14 = 'fonts/ext/Galmuri14.bdf'
def xshift(w): return 3 if w >= 16 else 0

SRC, OUT = sys.argv[1], sys.argv[2]
raw = bytearray(open(SRC, 'rb').read())
assign = json.load(open('kr_assign.json', encoding='utf-8'))

# 실제 쓰이는 타이틀 슬롯 스캔
used = set()
pos = 0
while True:
    i = raw.find(b'DS_GXT', pos)
    if i < 0: break
    pos = i + 1
    n = struct.unpack_from('<H', raw, i+6)[0]
    if not (0 < n <= 4000): continue
    p = i + 8; ok = True
    for _ in range(n):
        if p+2 > len(raw): ok = False; break
        ln = struct.unpack_from('<H', raw, p)[0]; p += 2
        if ln > 2000 or p+ln*2 > len(raw): ok = False; break
        for k in range(ln):
            c = struct.unpack_from('<H', raw, p+2*k)[0]
            if c >= 0x4000:
                slot = (c & ~0xc000) - 0x23
                if 0 <= slot < N: used.add(slot)
        p += ln*2

painted = {}
for ch, c in assign.items():
    if c >= 0x4000 and 0 <= (c-C0) < N and 0xAC00 <= ord(ch) <= 0xD7A3:
        painted[c-C0] = ch

keep = sorted(used | set(painted))
assert len(keep)*2*STRIDE <= GLYPH_HI - GLYPH_LO, '공간부족'

# 1) 비한글 슬롯 원본 글리프 추출(클리어 전)
orig = {}
for s in keep:
    if s in painted: continue
    w, fl, off = struct.unpack_from('<BBH', raw, TCB + s*4)
    pb = TCB + off - xshift(w)
    if GLYPH_LO <= pb and pb + 2*STRIDE <= GLYPH_HI:
        orig[s] = [raw[pb+x] | (raw[pb+STRIDE+x] << 8) for x in range(STRIDE)]
    else:
        orig[s] = [0]*STRIDE

# 2) 글리프영역 클리어 — 재배치 사용영역만(뒷부분 부팅데이터 보존 실험)
clear_end = GLYPH_LO + len(keep)*2*STRIDE
for p in range(GLYPH_LO, clear_end):
    raw[p] = 0
print('클리어 범위 0x%x..0x%x (뒤 0x%x..0x%x 보존)' % (GLYPH_LO, clear_end, clear_end, GLYPH_HI))

# 3) 재배치
BIG = set('주의')
painted_cnt = 0; kept_cnt = 0
for i, s in enumerate(keep):
    w, fl, off_old = struct.unpack_from('<BBH', raw, TCB + s*4)
    pb = GLYPH_LO + i*30
    assert pb + 2*STRIDE <= GLYPH_HI
    new_off = (pb - TCB) + xshift(w)
    assert new_off <= 0xffff
    if s in painted:
        ch = painted[s]
        fp = FONT14 if ch in BIG else FONT9
        cols = render_cell_bdf_baseline(fp, ch, BASE=14) or []
        if len(cols) > MAXW: cols = cols[:MAXW]
        painted_cnt += 1
    else:
        cols = orig[s]; kept_cnt += 1
    for x in range(STRIDE):
        v = cols[x] if x < len(cols) else 0
        raw[pb+x] = v & 0xff
        raw[pb+STRIDE+x] = (v >> 8) & 0xff
    struct.pack_into('<H', raw, TCB + s*4 + 2, new_off)

open(OUT, 'wb').write(bytes(raw))
last_off = (GLYPH_LO + (len(keep)-1)*30 - TCB) + 3
print('재배치 완료: %d슬롯(한글 %d + 비한글 %d), off 0x%x..0x%x, out=%s'
      % (len(keep), painted_cnt, kept_cnt, GLYPH_LO-TCB+3, last_off, OUT))
# 검증: 받(182) col14 확인
w, fl, off = struct.unpack_from('<BBH', raw, TCB + 182*4)
pb = TCB + off - xshift(w)
cols = [raw[pb+x] | (raw[pb+STRIDE+x] << 8) for x in range(STRIDE)]
print("검증 slot182('받') new_off=0x%x col9-14=%s" % (off, ['%04x'%cols[x] for x in range(9,15)]))
