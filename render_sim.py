#!/usr/bin/env python3
"""렌더 시뮬레이터 — 패치된 ROM의 글리프가 '화면에 도달하는 픽셀'을 코드로 재현.

라이브 에뮬레이터(수동 병목) 없이, RULER 프로브로 확정된 가로 변환을 그대로 적용해
slot 글리프가 대사 띠에 어떻게 보일지 예측 PNG를 만든다. (live-hardware 증명 아님 —
확정된 변환의 충실한 시뮬레이션. 최종 확인은 DeSmuME GUI 1회.)

확정 변환(HANDOFF, RULER):
  - 글리프: 1 byte/col, 8px, bit y=row y(lsb=top), 폭=record.width.
  - 가로: src 컬럼 {5,6,7} 누락. 폭10 화면 셀 = [s0,s1,s2,s3,s4, 빈칸, s8, s9] (8열).
  - 세로: 1:1 (8행 보존).

사용:
  python render_sim.py 470 gtactw_jp_KRPOC2.nds   # 슬롯 470 의 화면 예측 + 원본 대비
산출: render_slot<N>.png  (좌: ROM 글리프 폭w, 우: 화면 도달 모습)
"""
import sys, struct
from kr_poc import font_base, read_recs, DROP

SCALE = 16


def glyph_cols(raw, fa, rec):
    w, fl, off = rec
    return w, [raw[fa + off + x] for x in range(w)]


def to_screen(cols, w):
    """확정 가로 변환. 폭10: [s0..s4, blank, s8, s9]. 일반화 동일 규칙."""
    left = cols[:min(5, w)]
    right = cols[8:w]  # src 8.. (5,6,7 누락)
    return left + [0] + right  # +5 위치 빈칸


def render(grid, w, h=8):
    from PIL import Image
    img = Image.new('RGB', (w * SCALE, h * SCALE), (24, 24, 32))
    px = img.load()
    for x in range(w):
        for y in range(h):
            on = (grid[x] >> y) & 1
            if on:
                for dx in range(SCALE):
                    for dy in range(SCALE):
                        px[x * SCALE + dx, y * SCALE + dy] = (235, 235, 245)
            # 격자선
            for dy in range(SCALE):
                px[x * SCALE, y * SCALE + dy] = (50, 50, 64)
            for dx in range(SCALE):
                px[x * SCALE + dx, y * SCALE] = (50, 50, 64)
    return img


def main():
    slot = int(sys.argv[1]); rom = sys.argv[2] if len(sys.argv) > 2 else 'gtactw_jp_KRPOC2.nds'
    raw = bytearray(open(rom, 'rb').read())
    fa = font_base(raw); n, recs = read_recs(raw, fa)
    w, cols = glyph_cols(raw, fa, recs[slot])
    scr = to_screen(cols, w)
    print('slot %d  width=%d  flags=0x%02X' % (slot, w, recs[slot][1]))
    print('ROM cols (hex): ' + ' '.join('%02x' % c for c in cols))
    print('screen cols    : ' + ' '.join('%02x' % c for c in scr) + '   (len %d, {5,6,7} dropped)' % len(scr))
    print('\nASCII 화면 미리보기 (행0=top):')
    for y in range(8):
        print('  ' + ''.join('#' if (scr[x] >> y) & 1 else '.' for x in range(len(scr))))

    from PIL import Image
    gi = render(cols, w)
    si = render(scr, len(scr))
    gap = 24
    canvas = Image.new('RGB', (gi.width + gap + si.width, max(gi.height, si.height) + 28), (16, 16, 20))
    from PIL import ImageDraw
    d = ImageDraw.Draw(canvas)
    canvas.paste(gi, (0, 24)); canvas.paste(si, (gi.width + gap, 24))
    d.text((2, 6), 'ROM glyph (w=%d)' % w, fill=(180, 180, 200))
    d.text((gi.width + gap + 2, 6), 'ON SCREEN ({5,6,7} drop)', fill=(180, 220, 180))
    out = 'render_slot%d.png' % slot
    canvas.save(out)
    print('\nwrote', out)


if __name__ == '__main__':
    main()
