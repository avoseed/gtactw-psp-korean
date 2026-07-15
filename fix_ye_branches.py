# -*- coding: utf-8 -*-
"""ㅕ/ㅖ 두 곁가지 보호 리페인트 (2026-07-15, 사용자 '명의 ㅕ가 ㅓ처럼 보임').

배경: _boost_left_tick(LEFTBOOST)은 ㅓ의 단일 곁가지를 위로 1px 늘려 2px로 강화(더↔디 구별).
하지만 ㅕ/ㅖ(idx 6/7)의 '두 곁가지'(예: row2·row4, gap row3)에도 적용돼 각각 위로 늘리다
둘을 붙여버려 ㅓ처럼 한 덩어리로 보였다. → nds_full_kr._boost_left_tick에 '곁가지가 비연속이면
스킵' 조건 추가. 이 스크립트는 그 수정된 glyph_cols로 ㅕ(6)/ㅖ(7) 음절만 정본에 리페인트한다.

★파이프라인 순서: 이 스크립트 후 fix_ae_spacing 재실행(ㅖ의 ㅐ계열 자간 재적용). fix_baseline_norm은
  ㅕ/ㅖ가 7px 아니라 무영향이나 idempotent. 사용: py fix_ye_branches.py [정본rom]
"""
import sys, io, json, struct, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('KR_FONT', 'dalmoori')
from nds_full_kr import font_base, BIAS, glyph_cols, _medial

def main():
    rom = sys.argv[1] if len(sys.argv) > 1 else 'gtactw_jp_KR_149on.nds'
    raw = bytearray(open(rom, 'rb').read())
    fa = font_base(raw); cb = fa + BIAS
    a = json.load(open('kr_assign.json', encoding='utf-8'))
    def mrec(i): return struct.unpack_from('<BBH', raw, cb + i * 4)
    fixed = []
    for ch, code in a.items():
        if not (0xAC00 <= ord(ch) <= 0xD7A3):
            continue
        if _medial(ch) not in (6, 7):          # ㅕ(6)/ㅖ(7)만
            continue
        idx = code & 0x3fff
        if idx == 0:
            continue
        w, fl, off = mrec(idx)
        if w <= 0 or off <= 0:
            continue
        cols = glyph_cols(ch, w)
        cols = (list(cols) + [0] * w)[:w]
        cur = [raw[cb + off + x] for x in range(w)]
        if cols == cur:
            continue
        for x in range(w):
            raw[cb + off + x] = cols[x]
        fixed.append(ch)
    open(rom, 'wb').write(bytes(raw))
    print('ㅕ/ㅖ 곁가지 리페인트 %d자: %s → %s'
          % (len(fixed), ''.join(fixed[:50]) + ('…' if len(fixed) > 50 else ''), rom))

if __name__ == '__main__':
    main()
