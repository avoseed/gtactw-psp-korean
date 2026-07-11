# -*- coding: utf-8 -*-
"""정본 KR 롬에서 '받은편지함' 각 글자 글리프 + 이웃 슬롯(파편원 후보)을 렌더.
'받'(slot182)이 이중렌더/밭처럼 보이는 원인이 (a)글리프 데이터 자체인지
(b)이웃 슬롯 tail 잉크(2차렌더 파편)인지 판별."""
import struct, sys
from PIL import Image, ImageDraw

TCB = 0x7a3200; STRIDE = 15
GLYPH_LO = TCB + 604*4; GLYPH_HI = 0x7a7f60

def load(path):
    return open(path, 'rb').read()

def glyph(raw, slot):
    if slot < 0 or slot >= 604: return None
    w, fl, off = struct.unpack_from('<BBH', raw, TCB + slot*4)
    xs = 3 if w >= 16 else 0
    b = TCB + off - xs
    if not (2 <= w <= 40) or b < GLYPH_LO or b + 2*STRIDE > GLYPH_HI: return None
    cols = [raw[b+x] | (raw[b+STRIDE+x] << 8) for x in range(STRIDE)]
    return w, fl, off, cols

def render_slot(raw, slot, scale=8):
    g = glyph(raw, slot)
    im = Image.new('RGB', (STRIDE*scale, 16*scale), (20, 20, 30))
    d = ImageDraw.Draw(im)
    if g:
        w, fl, off, cols = g
        for x in range(STRIDE):
            for y in range(16):
                on = cols[x] >> y & 1
                col = (255, 255, 255) if x < (w if w <= STRIDE else STRIDE) else (255, 120, 120)
                if on:
                    d.rectangle([x*scale, y*scale, x*scale+scale-1, y*scale+scale-1], fill=col)
        # w 경계선(advance)
        wl = min(w, STRIDE)
        d.line([wl*scale, 0, wl*scale, 16*scale], fill=(80, 200, 80))
    return im, g

for name, path in [('KR', r'gtactw_jp_KR_149on.nds'), ('JP', r'gtactw_jp.nds')]:
    raw = load(path)
    # 받=182. 이웃: 181,183. 은편지함
    targets = [('bad-1(181)', 181), ('bad(182)', 182), ('bad+1(183)', 183),
               ('eun(422)', 422), ('pyeon(504)', 504)]
    ims = []
    for lbl, slot in targets:
        im, g = render_slot(raw, slot)
        info = '%s w=%s fl=%s off=%s' % (lbl, g[0] if g else '-', ('%02x'%g[1]) if g else '-', ('%04x'%g[2]) if g else '-')
        ims.append((info, im))
        print('%s %s' % (name, info))
    # 합치기
    pad = 20
    W = sum(im.width for _, im in ims) + pad*(len(ims)+1)
    H = ims[0][1].height + 40
    sheet = Image.new('RGB', (W, H), (10, 10, 15))
    d = ImageDraw.Draw(sheet)
    x = pad
    for info, im in ims:
        sheet.paste(im, (x, 30))
        d.text((x, 4), info.split()[0], fill=(200, 200, 200))
        x += im.width + pad
    sheet.save(r'scratchpad\badat_%s.png' % name)
    print('saved scratchpad/badat_%s.png' % name)
