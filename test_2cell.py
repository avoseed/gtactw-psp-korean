#!/usr/bin/env python3
"""경로 B 테스트: 한 음절을 2개 글자 슬롯(좌4컬럼+우4컬럼)으로 그려 풀 한글 복원.

확정: 각 셀은 화면에 cols 0-4만 표시(5,6,7 드롭). cols 0-3만 쓰면 온전 표시.
설계: 달무리 음절 native 8px → 좌=cols0-3 → slotL(width4, cols0-3), 우=cols4-7 → slotR(width4, cols0-3).
      화면에서 두 셀이 붙으면 4+4=8px 음절 복원. 자간(advance) 확인이 핵심.

인트로 앞 4슬롯에 2음절(2셀씩) 배치:
  slot780(pos0)+781(pos1) = '아'
  slot167(pos2)+470(pos3) = '가'
출력: gtactw_jp_KRPOC2.nds (기존 세이브로 인트로 즉시), + gtactw_jp_2CELL.nds
"""
import struct
from kr_poc import font_base, read_recs
from dalmoori_extract import cols_of, measure_cell

WIDTH = 4  # 각 반쪽 셀 폭 (advance 검증용; 붙지 않으면 조정)

def set_glyph(raw, fa, recs, slot, width, cols):
    w, fl, off = recs[slot]
    raw[fa + 4 + slot * 4] = width            # 레코드 width 바이트
    for x in range(width):
        raw[fa + off + x] = cols[x] if x < len(cols) else 0

def two_cell(raw, fa, recs, ch, slotL, slotR, t, h):
    g = cols_of(ch, 8, t, h)        # 8 cols
    left = g[0:4]                    # 음절 좌반
    right = g[4:8]                   # 음절 우반
    set_glyph(raw, fa, recs, slotL, WIDTH, left)
    set_glyph(raw, fa, recs, slotR, WIDTH, right)
    return g, left, right

def main():
    raw = bytearray(open('gtactw_jp.nds', 'rb').read())
    fa = font_base(raw); n, recs = read_recs(raw, fa)
    t, h = measure_cell()
    for ch, sL, sR in [('아', 780, 781), ('가', 167, 470)]:
        g, l, r = two_cell(raw, fa, recs, ch, sL, sR, t, h)
        print('%s: full=%s | L(slot%d)=%s R(slot%d)=%s' % (
            ch, ' '.join('%02x'%b for b in g), sL, ' '.join('%02x'%b for b in l),
            sR, ' '.join('%02x'%b for b in r)))
    for name in ('gtactw_jp_2CELL.nds', 'gtactw_jp_KRPOC2.nds'):
        open(name, 'wb').write(raw)
    print('wrote gtactw_jp_2CELL.nds + gtactw_jp_KRPOC2.nds (width=%d/cell)' % WIDTH)
    print('관찰: pos0+1이 붙어서 "아", pos2+3이 "가"로 읽히나? 가운데 갭/겹침은?')

if __name__ == '__main__':
    main()
