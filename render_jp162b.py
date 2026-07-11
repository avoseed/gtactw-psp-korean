# -*- coding: utf-8 -*-
"""개선판: ASCII는 PIL 텍스트로 인라인, 렌더불가 글리프는 ? 표시. 슬롯별 코드도 출력."""
import struct, sys, io
from PIL import Image, ImageDraw
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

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
    return w, [raw[b+x] | (raw[b+STRIDE+x] << 8) for x in range(STRIDE)]

SLOTS = [24, 25, 26, 44, 45, 46, 47, 48]
SCALE = 3
rows = []
for si in SLOTS:
    codes = strs[si]
    print('nds%d codes: %s' % (si, ' '.join('%04x' % c for c in codes)))
    im = Image.new('L', (500, 18), 0)
    d = ImageDraw.Draw(im)
    px = im.load()
    cx = 2
    for c in codes:
        if 0x20 <= c < 0x7f:
            d.text((cx, 3), chr(c), fill=255); cx += 8; continue
        if c < 0x4000:
            d.text((cx, 3), '<%x>' % c, fill=180); cx += 24; continue
        g = glyph_cols(c)
        if not g:
            d.text((cx, 3), '?', fill=180); cx += 9; continue
        w, cols = g
        for x in range(min(w, STRIDE)):
            v = cols[x]
            for y in range(16):
                if v >> y & 1: px[cx+x, y+1] = 255
        cx += w + 1
    im = im.crop((0, 0, min(cx+4, 500), 18))
    rows.append((si, im.resize((im.width*SCALE, im.height*SCALE), Image.NEAREST)))

label_w = 70
H = sum(im.height + 6 for _, im in rows)
W = max(im.width for _, im in rows) + label_w
sheet = Image.new('L', (W, H), 30)
d = ImageDraw.Draw(sheet)
y = 0
for si, im in rows:
    d.text((4, y + im.height//2 - 6), 'nds%d' % si, fill=255)
    sheet.paste(im, (label_w, y))
    y += im.height + 6
sheet.save(r'scratchpad\jp162_slots2.png')
print('saved scratchpad/jp162_slots2.png', sheet.size)
