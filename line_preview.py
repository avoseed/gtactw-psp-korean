#!/usr/bin/env python3
"""인트로 라인 화면 예측 미리보기 — KRPOC2.nds 의 17 슬롯을 대사 순서로 합성."""
from kr_poc import font_base, read_recs, INTRO
from render_sim import to_screen
from PIL import Image, ImageDraw
S = 10
raw = bytearray(open('gtactw_jp_KRPOC2.nds', 'rb').read())
fa = font_base(raw); n, recs = read_recs(raw, fa)
cells = []
for slot, ch in INTRO:
    w, fl, off = recs[slot]
    cols = [raw[fa + off + x] for x in range(w)]
    cells.append((ch, to_screen(cols, w)))
gap = 4
cw = max(len(c[1]) for c in cells)
W = sum(len(c[1]) * S + gap for c in cells) + 8
H = 8 * S + 28
img = Image.new('RGB', (W, H), (18, 18, 24))
d = ImageDraw.Draw(img)
x0 = 4
for ch, scr in cells:
    for x in range(len(scr)):
        for y in range(8):
            on = (scr[x] >> y) & 1
            px, py = x0 + x * S, 24 + y * S
            d.rectangle([px, py, px + S - 1, py + S - 1], outline=(40, 40, 52))
            if on:
                d.rectangle([px + 1, py + 1, px + S - 1, py + S - 1], fill=(235, 235, 245))
    x0 += len(scr) * S + gap
d.text((4, 6), '인트로 라인 ON-SCREEN 예측: 아버지가 죽다 쿠룽에서 암살당한 거였다', fill=(170, 210, 170))
img.save('line_preview.png')
print('wrote line_preview.png  (cells=%d)' % len(cells))
