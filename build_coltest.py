import struct, shutil
from probes import base_rom, font_base, read_recs, save

# intro glyph indices (ROM gtafontjp record indices) = verified pairs' glyph indices
INTRO = [780,781,167,470,238,187,253,326,315,321,194,565,342,176,231,186,328]

raw = base_rom()
fa = font_base(raw)
n, recs = read_recs(raw, fa)

# test pattern per glyph: col0 & col9 = edge dots (rows0+7 = 0x81),
# cols 5,6,7 = SOLID (0xFF). all other cols = 0.
for g in INTRO:
    w, fl, off = recs[g]
    for x in range(w):
        if x == 0 or x == w-1:
            v = 0x81
        elif x in (5,6,7):
            v = 0xFF
        else:
            v = 0x00
        raw[fa+off+x] = v
save(raw, "gtactw_jp_COLTEST.nds")
print("COLTEST: intro glyphs = edge dots (col0,colW-1) + solid block cols 5,6,7")
