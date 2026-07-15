# -*- coding: utf-8 -*-
"""대사(메인)폰트 baseline 정규화 — fill 방식, in-place (2026-07-15, 사용자 '대사폰트 크기 불균일').

배경: dalmoori 8px에서 ㅗ/ㅡ계열 가로모음 음절(고·그·보·도·로·소·오·으 등)은 모음 가로줄이
row6에서 끝나 row7이 비어 1px 짧다(7px) → 다른 글자보다 위로 떠 불균일.

해법(fill): 자음은 위(row0)에 두고, 하단바를 row7로 내리고 세로획을 row6까지 연장해 셀을 채운다.
(초기 shift-down 방식은 상단 gap 유발='보 위가 비어 작아보임' 지적 → fill로 교체.)

★in-place 변환: ROM의 현재 글리프를 읽어 '한글이고 하단행=row6(7px)'일 때만 fill 적용해 되쓴다.
  glyph_cols 재생성이 아니므로 ae 간격 등 다른 후처리(ㅐ 음절=8px, 여기서 건드리지 않음)를 보존.
  idempotent: 이미 fill된 글자(row7 채워짐)는 max!=6이라 재적용되지 않음.
  nds_full_kr.glyph_cols의 NORM_BASELINE(fill, 기본 ON)과 동일 로직 — 전체 리빌드 시 자동 반영.

사용: py fix_baseline_norm.py [정본rom]  (기본 gtactw_jp_KR_149on.nds)
"""
import sys, io, json, struct, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('KR_FONT', 'dalmoori')
from nds_full_kr import font_base, BIAS

def fill_cols(cols):
    """7px(하단바 row6, 상단 row0) 글리프를 fill: 하단바 row6->row7, 세로획 row5->row6 연장."""
    out = []
    for c in cols:
        nc = c
        if (c >> 6) & 1:
            nc = (nc & ~(1 << 6)) | (1 << 7)   # 하단바 row6 -> row7
        if (c >> 5) & 1:
            nc |= (1 << 6)                       # 세로획(row5) 있으면 row6까지 연장
        out.append(nc)
    return out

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
        idx = code & 0x3fff
        if idx == 0:
            continue
        w, fl, off = mrec(idx)
        if w <= 0 or off <= 0:
            continue
        cols = [raw[cb + off + x] for x in range(w)]
        rr = [y for y in range(8) if any((c >> y) & 1 for c in cols)]
        if not (rr and max(rr) == 6 and min(rr) == 0):
            continue                              # 7px ㅗ/ㅡ 아님 → 건드리지 않음
        nc = fill_cols(cols)
        if nc == cols:
            continue
        for x in range(w):
            raw[cb + off + x] = nc[x]
        fixed.append(ch)
    open(rom, 'wb').write(bytes(raw))
    print('baseline fill 정규화 %d자(ㅗ/ㅡ 가로모음): %s → %s'
          % (len(fixed), ''.join(fixed[:40]) + ('…' if len(fixed) > 40 else ''), rom))

if __name__ == '__main__':
    main()
