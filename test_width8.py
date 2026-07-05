#!/usr/bin/env python3
"""결정적 테스트: width=8 단일 타일 글리프가 {5,6,7} 드롭 없이 1:1 렌더되는가?

가설: 드롭은 width>8 글리프의 2-타일 합성(tile0=cols0-7, tile1=cols8,9)에서 발생.
       cols 8,9가 화면 +6,+7에 오는 [0-4,gap,8,9] 패턴이 그 증거.
검증: 글리프 레코드 width를 8로 바꾸고 8컬럼만 채워 단일 타일로 만든 뒤 화면 관찰.
  - 모든 8컬럼 1:1로 뜨면 → 드롭은 2-타일 문제 → 한글을 width 8로 설계하면 해결(달무리 native!).
  - cols 5,6,7이 여전히 사라지면 → 타일당 드롭 → §7-4 엔진 패치 필요.

인트로 대사 앞 3글자 슬롯에 진단 패턴 배치(레코드 width=8로 변경 + 픽셀 기록):
  slot 780(pos0): 컬럼 계단자 — col c = (c+1)px 위에서. 화면에서 몇 계단 보이는지 = 살아남는 컬럼.
  slot 781(pos1): solid 8x8 (전 컬럼 0xff) — 깔끔한 8px 블록인지 가운데 빠지는지.
  slot 167(pos2): 달무리 '가' width8 — 가독 확인.
출력: gtactw_jp_W8TEST.nds
"""
import struct
from kr_poc import font_base, read_recs

def set_glyph(raw, fa, recs, slot, width, cols):
    w, fl, off = recs[slot]
    # 레코드 width 바이트 변경: 레코드 = fa+4+slot*4 = {u8 width,u8 flag,u16 off}
    raw[fa + 4 + slot * 4] = width
    for x in range(width):
        raw[fa + off + x] = cols[x] if x < len(cols) else 0

def main():
    raw = bytearray(open('gtactw_jp.nds', 'rb').read())
    fa = font_base(raw); n, recs = read_recs(raw, fa)

    staircase = [ (1 << (c + 1)) - 1 for c in range(8) ]   # col c = c+1 px from top
    solid = [0xff] * 8
    from dalmoori_extract import cols_of, measure_cell
    t, h = measure_cell()
    ga = cols_of('가', 8, t, h)[:8]

    set_glyph(raw, fa, recs, 780, 8, staircase)
    set_glyph(raw, fa, recs, 781, 8, solid)
    set_glyph(raw, fa, recs, 167, 8, ga)

    open('gtactw_jp_W8TEST.nds', 'wb').write(raw)
    print('wrote gtactw_jp_W8TEST.nds')
    print('  slot 780 (pos0) = staircase width8:', ' '.join('%02x' % c for c in staircase))
    print('  slot 781 (pos1) = solid    width8:', ' '.join('%02x' % c for c in solid))
    print('  slot 167 (pos2) = 달무리 가 width8:', ' '.join('%02x' % c for c in ga))
    print('관찰 포인트: pos0 계단이 8단 전부 보이나? pos1 블록 가운데(col5-7) 빠지나? pos2 가 읽히나?')

if __name__ == '__main__':
    main()
