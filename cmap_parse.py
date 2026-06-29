import struct
data = open("cmap_full.bin","rb").read()
n = len(data)//4
recs = struct.unpack("<%dI" % n, data)
known = {0x4153:780,0x016b:167,0x44cd:315,0x0172:328,0x40d0:186}
nz = sum(1 for r in recs if r)
widths = {}
for r in recs:
    if r:
        w = r & 0xff
        widths[w] = widths.get(w,0)+1
print("entries", n, "non-zero", nz)
print("width histogram:", dict(sorted(widths.items())))
print("sample known codes:")
for c,idx in known.items():
    r = recs[c & 0x3fff]
    print("  code 0x%04X off=0x%04X w=%d fl=0x%02X (handoff %d)" % (c, r>>16, r&0xff, (r>>8)&0xff, idx))
# offset range
offs = [r>>16 for r in recs if r]
print("offset min 0x%x max 0x%x" % (min(offs), max(offs)))
# how many distinct offsets (glyphs)
print("distinct glyph offsets:", len(set(offs)))
# write a CSV of non-zero
with open("cmap_full.csv","w") as f:
    f.write("code,offset,width,flags\n")
    for c in range(n):
        r = recs[c]
        if r:
            f.write("%04X,%04X,%d,%02X\n" % (c, r>>16, r&0xff, (r>>8)&0xff))
print("wrote cmap_full.csv")
