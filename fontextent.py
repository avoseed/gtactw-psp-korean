import struct
raw = open("gtactw_jp.nds", "rb").read()
u = lambda o: struct.unpack_from("<I", raw, o)[0]
fat_off = u(0x48); wad_s = u(fat_off + 194*8)
fa = wad_s + 0x1efc00
typ = struct.unpack_from("<H", raw, fa)[0]
n = struct.unpack_from("<H", raw, fa+2)[0]
print("type", typ, "nglyphs", n, "fa(cart) 0x%x" % fa)
rec0 = fa + 4
data_off_min = 4 + n*4   # relative to font base
maxend = 0
minoff = 1 << 30
for g in range(n):
    w, fl, off = struct.unpack_from("<BBH", raw, rec0 + g*4)
    stride = (w + 3) & ~3
    end = off + stride
    if off < minoff and off >= data_off_min - 4: minoff = off
    if end > maxend: maxend = end
print("records end (rel) = 0x%x (%d)" % (data_off_min, data_off_min))
print("glyph-data min offset (rel) = 0x%x" % minoff)
print("glyph-data max end   (rel) = 0x%x (%d)" % (maxend, maxend))
print("=> watch from rel 0x%x len 0x%x" % (data_off_min, maxend - data_off_min))
# also report the intro glyphs' data offsets to confirm they fall in range
intro = [780,781,167,470,238,187,253,326,315,321,194,565,342,176,231,186,328]
print("intro glyph data offsets:")
for g in intro:
    w, fl, off = struct.unpack_from("<BBH", raw, rec0 + g*4)
    print("  idx %4d width %2d off 0x%04x stride %d" % (g, w, off, (w+3)&~3))
