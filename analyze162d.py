# -*- coding: utf-8 -*-
"""컨테이너162 슬롯 96-150 JP/KR 대조 + JP 글리프 직독 렌더.
설정화면 후반 행 라벨(ドライブバイ/見通し/後進カメラ 등)의 슬롯 위치와
KR 오정렬/공백 여부 확인."""
import struct, json, sys, io
from PIL import Image, ImageDraw
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

OFF = 0x834800
TCB = 0x7a3200; STRIDE = 15
GLYPH_LO = TCB + 604*4; GLYPH_HI = 0x7a7f60

def read_cont(path):
    raw = open(path, 'rb').read()
    n = struct.unpack_from('<H', raw, OFF+6)[0]
    p = OFF + 8; strs = []
    for _ in range(n):
        ln = struct.unpack_from('<H', raw, p)[0]; p += 2
        strs.append(list(struct.unpack_from('<%dH' % ln, raw, p))); p += 2*ln
    return raw, strs

jpraw, jp = read_cont(r'gtactw_jp.nds')
_, kr = read_cont(r'gtactw_jp_KR_149on.nds')
a = json.load(open('kr_assign.json', encoding='utf-8'))
rev = {v: k for k, v in a.items()}
def kr_dec(sym): return ''.join(rev.get(c, '<%04x>' % c) for c in sym)

cmapj = json.load(open('nds_container_map.json', encoding='utf-8'))
sm = {int(k): v for k, v in cmapj['162']['strmap'].items()}
tr = json.load(open('translations.json', encoding='utf-8'))['162']

def glyph_cols(code):
    slot = (code & ~0xc000) - 0x23
    if slot < 0 or slot >= 604: return None
    w, fl, off = struct.unpack_from('<BBH', jpraw, TCB + slot*4)
    xs = 3 if w >= 16 else 0
    b = TCB + off - xs
    if not (2 <= w <= 40) or b < GLYPH_LO or b + 2*STRIDE > GLYPH_HI: return None
    return w, [jpraw[b+x] | (jpraw[b+STRIDE+x] << 8) for x in range(STRIDE)]

LO, HI = 96, 150
rows = []
for si in range(LO, HI):
    codes = jp[si]
    im = Image.new('L', (620, 18), 0)
    d = ImageDraw.Draw(im)
    px = im.load()
    cx = 2
    for c in codes[:38]:
        if 0x20 <= c < 0x7f:
            d.text((cx, 3), chr(c), fill=255); cx += 8; continue
        if c < 0x4000:
            d.text((cx, 3), '.', fill=140); cx += 6; continue
        g = glyph_cols(c)
        if not g:
            d.text((cx, 3), '?', fill=180); cx += 9; continue
        w, cols = g
        for x in range(min(w, STRIDE)):
            v = cols[x]
            for y in range(16):
                if v >> y & 1: px[cx+x, y+1] = 255
        cx += w + 1
    im = im.crop((0, 0, min(cx+4, 620), 18))
    rows.append((si, im))

SCALE = 2
label_w = 320
H = sum(im.height*SCALE + 4 for _, im in rows)
W = max(im.width for _, im in rows)*SCALE + label_w
sheet = Image.new('L', (W, H), 25)
d = ImageDraw.Draw(sheet)
y = 0
lines = []
for si, im in rows:
    krtxt = kr_dec(kr[si])[:28]
    info = 'n%d jsi=%s KR:%s' % (si, sm.get(si), krtxt)
    lines.append('%3d | jsi=%3s | jplen=%2d | KR: %s' % (si, sm.get(si), len(jp[si]), kr_dec(kr[si])[:40]))
    d.text((2, y+6), info[:52], fill=255)
    sheet.paste(im.resize((im.width*SCALE, im.height*SCALE), Image.NEAREST), (label_w, y))
    y += im.height*SCALE + 4
sheet.save(r'scratchpad\jp162_96_150.png')
open(r'scratchpad\c162_96_150.txt', 'w', encoding='utf-8').write('\n'.join(lines))
print('saved sheet + txt')
