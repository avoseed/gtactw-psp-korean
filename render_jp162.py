# -*- coding: utf-8 -*-
"""JP 원본 ROM의 컨테이너162 특정 슬롯 문자열을 타이틀폰트 글리프로 렌더 → PNG.
포맷: rec=<BBH>(w,fl,off)@TCB+slot*4, base=TCB+off-xshift(w), 컬럼팩 stride=15,
      byte[b+x]=상단8행 col x, byte[b+15+x]=하단8행 col x."""
import struct, sys
from PIL import Image

TCB = 0x7a3200; C0 = 0x4023; STRIDE = 15
GLYPH_LO = TCB + 604*4; GLYPH_HI = 0x7a7f60
raw = open(r'gtactw_jp.nds', 'rb').read()

OFF = 0x834800
n = struct.unpack_from('<H', raw, OFF+6)[0]
p = OFF + 8; strs = []
for _ in range(n):
    ln = struct.unpack_from('<H', raw, p)[0]; p += 2
    strs.append(list(struct.unpack_from('<%dH' % ln, raw, p))); p += 2*ln

def glyph_cols(code):
    slot = (code & ~0xc000) - 0x23
    if slot < 0 or slot >= 604: return None
    w, fl, off = struct.unpack_from('<BBH', raw, TCB + slot*4)
    xs = 3 if w >= 16 else 0
    b = TCB + off - xs
    if not (2 <= w <= 40) or b < GLYPH_LO or b + 2*STRIDE > GLYPH_HI: return None
    cols = []
    for x in range(STRIDE):
        v = raw[b+x] | (raw[b+STRIDE+x] << 8)
        cols.append(v)
    return w, cols

SLOTS = [8, 9, 16, 17, 18, 19, 24, 25, 26, 38, 46, 47, 48, 49, 86, 87]
SCALE = 3
imgs = []
from PIL import ImageDraw
for si in SLOTS:
    codes = strs[si]
    W = sum((glyph_cols(c)[0] if (c >= 0x4000 and glyph_cols(c)) else 8) + 1 for c in codes) + 4
    im = Image.new('L', (max(W, 10), 18), 0)
    px = im.load()
    cx = 2
    for c in codes:
        if c < 0x4000:
            # ASCII/etc: 자리 표시(문자코드 그대로 아래 텍스트로)
            cx += 9
            continue
        g = glyph_cols(c)
        if not g:
            cx += 9; continue
        w, cols = g
        for x in range(min(w, STRIDE)):
            v = cols[x]
            for y in range(16):
                if v >> y & 1:
                    px[cx+x, y+1] = 255
        cx += w + 1
    im = im.resize((im.width*SCALE, im.height*SCALE), Image.NEAREST)
    imgs.append((si, im, ''.join(chr(c) if 0x20 <= c < 0x7f else '' for c in codes)))

# 세로로 합치기 + 슬롯번호 라벨
label_w = 90
H = sum(im.height + 6 for _, im, _ in imgs)
W = max(im.width for _, im, _ in imgs) + label_w
sheet = Image.new('L', (W, H), 30)
d = ImageDraw.Draw(sheet)
y = 0
for si, im, ascii_part in imgs:
    d.text((4, y + im.height//2 - 6), 'nds%d %s' % (si, ascii_part), fill=255)
    sheet.paste(im, (label_w, y))
    y += im.height + 6
sheet.save(r'scratchpad\jp162_slots.png')
print('saved scratchpad/jp162_slots.png', sheet.size)
