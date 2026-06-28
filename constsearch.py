#!/usr/bin/env python3
"""Search arm9 + overlays for literal-pool constants: font filename ptr & jenkins hashes."""
import struct, glob, os

def jk(s):
    if isinstance(s, str): s = s.encode()
    h = 0
    for c in s.upper():
        h = (h + c) & 0xFFFFFFFF; h = (h + (h << 10)) & 0xFFFFFFFF; h ^= (h >> 6)
    h = (h + (h << 3)) & 0xFFFFFFFF; h ^= (h >> 11); h = (h + (h << 15)) & 0xFFFFFFFF
    return h & 0xFFFFFF

# candidate constants
consts = {
    "fontname_ptr@201ec58": 0x0201ec58,
    "helvname_ptr@201ec5c": 0x0201ec5c,
}
for nm in ["gtafontjp", "gtafontjp.bin", "GTAFONTJP", "helv_16x16", "helv_16x16.bin"]:
    consts[f"jk({nm})"] = jk(nm)

bins = [("arm9", "arm9_main.bin")] + [(f"ov{i:03d}", f"ov/ov{i:03d}.bin") for i in range(192)]

# load ram bases for reporting
raw = open("gtactw_jp.nds", "rb").read()
u = lambda o: struct.unpack_from("<I", raw, o)[0]
bases = {"arm9": u(0x28)}
ovt_off = u(0x50)
for i in range(192):
    bases[f"ov{i:03d}"] = struct.unpack_from("<I", raw, ovt_off + i*32 + 4)[0]

for cname, cval in consts.items():
    needle = struct.pack("<I", cval)
    print(f"\n=== {cname} = 0x{cval:08x}  (bytes {needle.hex()}) ===")
    found = 0
    for name, path in bins:
        if not os.path.exists(path): continue
        data = open(path, "rb").read()
        start = 0
        while True:
            i = data.find(needle, start)
            if i < 0: break
            ram = bases[name] + i
            print(f"  {name:>6} fileoff 0x{i:06x} ram 0x{ram:08x}")
            found += 1; start = i + 1
            if found > 40: break
    if found == 0:
        print("  (none)")
