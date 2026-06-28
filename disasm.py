#!/usr/bin/env python3
"""Capstone disasm + font-render signature scanner for arm9 main and overlays."""
import struct, os, sys, glob
from capstone import *

# ---- address space model ----
def load_addr_map():
    raw = open("gtactw_jp.nds", "rb").read()
    u = lambda o: struct.unpack_from("<I", raw, o)[0]
    a9ram = u(0x28)
    items = [("arm9", "arm9_main.bin", a9ram)]
    ovt_off, ovt_sz = u(0x50), u(0x54)
    for i in range(ovt_sz // 32):
        o = ovt_off + i*32
        ram = struct.unpack_from("<I", raw, o+4)[0]
        items.append((f"ov{i:03d}", f"ov/ov{i:03d}.bin", ram))
    return items

def disasm_all(path, base, thumb=True):
    code = open(path, "rb").read()
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB if thumb else CS_MODE_ARM)
    md.detail = False
    insns = []
    step = 2 if thumb else 4
    off = 0
    L = len(code)
    while off < L:
        got = False
        for ins in md.disasm(code[off:], base + off):
            insns.append(ins)
            off += ins.size
            got = True
        if not got:
            off += step
    return code, insns

# ---- signature scoring ----
def scan_font_idioms(name, base, insns):
    """Find windows with font-record decode + alignment idioms."""
    hits = []
    n = len(insns)
    for i, ins in enumerate(insns):
        m, op = ins.mnemonic, ins.op_str
        # idiom A: ldrh rX, [rY, #2]  (record.offset at rec+2)
        if m == "ldrh" and ", #2]" in op:
            hits.append((ins.address, "ldrh+2", op))
        # idiom B: align to 4 -> bic rX, rY, #3  /  and rX,#3 not; look for "#3" with bic/and
        if m in ("bic",) and op.endswith("#3"):
            hits.append((ins.address, "bic#3", op))
        # idiom C: add rX, rY, #3 (part of align)
        if m == "adds" and op.endswith("#3"):
            hits.append((ins.address, "adds#3", op))
        # idiom D: compare/test against small col constants 5,7,8 (column drop)
        if m in ("cmp",) and (op.endswith("#5") or op.endswith("#7") or op.endswith("#8")):
            hits.append((ins.address, "cmp_col", op))
    return hits

def density(hits, win=0x60):
    """cluster hits by proximity, score clusters with mixed idiom types."""
    hits = sorted(hits)
    clusters = []
    cur = []
    for h in hits:
        if cur and h[0] - cur[-1][0] > win:
            clusters.append(cur); cur = []
        cur.append(h)
    if cur: clusters.append(cur)
    scored = []
    for c in clusters:
        types = set(t for _, t, _ in c)
        # interesting if it has both record-access and align/col idioms
        score = len(c) + 3*len(types)
        has_align = ("bic#3" in types or "adds#3" in types)
        has_rec = "ldrh+2" in types
        has_col = "cmp_col" in types
        bonus = (has_align*4) + (has_rec*4) + (has_col*5)
        scored.append((score+bonus, c[0][0], c[-1][0], sorted(types), len(c)))
    scored.sort(reverse=True)
    return scored

def main():
    amap = load_addr_map()
    mode = sys.argv[1] if len(sys.argv) > 1 else "scan"
    if mode == "scan":
        results = []
        for name, path, base in amap:
            if not os.path.exists(path):
                continue
            for thumb in (True, False):
                code, insns = disasm_all(path, base, thumb)
                hits = scan_font_idioms(name, base, insns)
                sc = density(hits)
                for s in sc[:4]:
                    if s[0] >= 18:
                        results.append((s[0], name, "T" if thumb else "A", s))
        results.sort(reverse=True)
        print(f"{'score':>5} {'bin':>6} {'m':>1} {'start':>10} {'end':>10}  types  nhits")
        for r in results[:50]:
            sc, name, mo, s = r
            print(f"{sc:>5} {name:>6} {mo:>1} 0x{s[1]:08x} 0x{s[2]:08x}  {s[3]} {s[4]}")
    elif mode == "matchbytes":
        # matchbytes <ramaddr_of_first_byte> <hexbytes>  -> unique overlay by content
        at = int(sys.argv[2], 16); hexb = sys.argv[3]
        blob = bytes.fromhex(hexb)
        raw = open("gtactw_jp.nds", "rb").read()
        u = lambda o: struct.unpack_from("<I", raw, o)[0]
        a9ram = u(0x28); a9sz = u(0x2C); ovt_off = u(0x50)
        cands = [("arm9", "arm9_main.bin", a9ram)]
        for i in range(192):
            ram = struct.unpack_from("<I", raw, ovt_off+i*32+4)[0]
            ramsz = struct.unpack_from("<I", raw, ovt_off+i*32+8)[0]
            cands.append((f"ov{i:03d}", f"ov{i:03d}.bin", ram, ramsz))
        matches = []
        for c in cands:
            name = c[0]; base = c[2] if len(c) > 2 else c[2]
            base = c[2]; path = os.path.join("ov", c[1]) if name != "arm9" else "arm9_main.bin"
            if not os.path.exists(path): continue
            data = open(path, "rb").read()
            fo = at - base
            if 0 <= fo and fo + len(blob) <= len(data) and data[fo:fo+len(blob)] == blob:
                matches.append((name, base, fo))
        print(f"bytes match {len(matches)} bin(s):")
        for m in matches:
            print(f"  {m[0]} base 0x{m[1]:08x} fileoff 0x{m[2]:x}")
    elif mode == "pc2loc":
        # pc2loc <ramaddr>  -> which bin(s) contain it; disasm around it (thumb)
        pc = int(sys.argv[2], 16)
        raw = open("gtactw_jp.nds", "rb").read()
        u = lambda o: struct.unpack_from("<I", raw, o)[0]
        a9ram = u(0x28); a9sz = u(0x2C)
        cands = []
        if a9ram <= pc < a9ram + a9sz:
            cands.append(("arm9", "arm9_main.bin", a9ram))
        ovt_off = u(0x50)
        for i in range(192):
            o = ovt_off + i*32
            ram = struct.unpack_from("<I", raw, o+4)[0]
            ramsz = struct.unpack_from("<I", raw, o+8)[0]
            if ram <= pc < ram + ramsz:
                cands.append((f"ov{i:03d}", f"ov/ov{i:03d}.bin", ram))
        print(f"PC 0x{pc:08x} -> {len(cands)} candidate bin(s):")
        for name, path, base in cands:
            print(f"  {name} base 0x{base:08x} fileoff 0x{pc-base:x}")
        # disasm a window around it in the first candidate, thumb
        if cands:
            name, path, base = cands[0]
            lo = (pc - base) - 0x40
            for thumb in (True,):
                code, insns = disasm_all(path, base, thumb)
                print(f"\n--- {name} thumb around 0x{pc:08x} ---")
                for ins in insns:
                    if base + (pc - base) - 0x40 <= ins.address <= pc + 0x40:
                        mark = " <===" if ins.address == pc else ""
                        print(f"0x{ins.address:08x}: {ins.bytes.hex():<8} {ins.mnemonic:<7} {ins.op_str}{mark}")
    elif mode == "dump":
        # dump <binname> <thumb0/1> <ramaddr> <count>
        target = sys.argv[2]; thumb = sys.argv[3] == "1"
        addr = int(sys.argv[4], 16); count = int(sys.argv[5]) if len(sys.argv) > 5 else 80
        ent = [a for a in amap if a[0] == target][0]
        code, insns = disasm_all(ent[1], ent[2], thumb)
        started = False; shown = 0
        for ins in insns:
            if ins.address >= addr:
                started = True
            if started:
                print(f"0x{ins.address:08x}: {ins.bytes.hex():<8} {ins.mnemonic:<7} {ins.op_str}")
                shown += 1
                if shown >= count: break

if __name__ == "__main__":
    main()
