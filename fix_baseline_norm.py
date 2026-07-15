# -*- coding: utf-8 -*-
"""대사(메인)폰트 baseline 정규화 (2026-07-15, 사용자 '대사폰트 크기 불균일').

배경: dalmoori 8px에서 ㅗ/ㅡ계열 가로모음 음절(고·그·노·도·로·오·으 등 28/112자 측정)은
모음 가로줄이 row6에서 끝나 row7이 비어 1px 짧다 → 다른 글자보다 위로 떠 보여 불균일.
(ㅜ계열은 세로가 row7까지라 8px로 이미 균일; ㅏㅓㅣ 등 세로모음도 8px.)

해법: 한글 글리프 중 하단행이 row6(=7px)이고 상단이 row0이면 전체를 1px 아래로 시프트해
baseline(row7)에 맞춤. 실제 문장 렌더로 하단정렬 균일도 개선 확인(norm_sentence.png).
nds_full_kr.glyph_cols에도 NORM_BASELINE(기본 ON)로 반영—전체 리빌드 시 자동 적용, 이 스크립트는
전체 리빌드 없이 정본에 직접 적용(idempotent: bot=6만 대상이라 재실행해도 재시프트 안 함).

사용: py fix_baseline_norm.py [정본rom]  (기본 gtactw_jp_KR_149on.nds)
"""
import sys, io, json, struct, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('KR_FONT', 'dalmoori')
from nds_full_kr import font_base, BIAS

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
        rows = [y for y in range(8) if any((c >> y) & 1 for c in cols)]
        if not rows or max(rows) != 6 or min(rows) != 0:
            continue                      # 7px(하단 row6, 상단 row0)만 대상
        for x in range(w):
            raw[cb + off + x] = (cols[x] << 1) & 0xff   # 1px 아래로 시프트
        fixed.append(ch)
    open(rom, 'wb').write(bytes(raw))
    print('baseline 정규화 %d자(ㅗ/ㅡ 가로모음): %s → %s'
          % (len(fixed), ''.join(fixed[:40]) + ('…' if len(fixed) > 40 else ''), rom))

if __name__ == '__main__':
    main()
