#!/usr/bin/env python3
"""Auto-resolve ctw_render_pc.log -> exact render function + disassembly.
Run after the DeSmuME trap produces the log:  py analyze_log.py [logpath]
Parses lines like:
  PC=0x021F1234  reads=512  example_readaddr=0x02ABCDEF  bytes@0x021F1214=<128 hexchars>
"""
import re, struct, os, sys
from capstone import *

LOG = sys.argv[1] if len(sys.argv) > 1 else "ctw_render_pc.log"

raw = open("gtactw_jp.nds", "rb").read()
u = lambda o: struct.unpack_from("<I", raw, o)[0]
A9RAM, A9SZ, OVT = u(0x28), u(0x2C), u(0x50)

OVS = []
for i in range(192):
    ram = struct.unpack_from("<I", raw, OVT+i*32+4)[0]
    ramsz = struct.unpack_from("<I", raw, OVT+i*32+8)[0]
    OVS.append((f"ov{i:03d}", f"ov/ov{i:03d}.bin", ram, ramsz))

def identify(pc, dump_at=None, dump=None):
    """Return list of (name, path, base) candidates; byte-match if dump given."""
    cands = []
    if A9RAM <= pc < A9RAM + A9SZ:
        cands.append(("arm9", "arm9_main.bin", A9RAM))
    for name, path, ram, ramsz in OVS:
        if ram <= pc < ram + ramsz:
            cands.append((name, path, ram))
    if dump and dump_at is not None and len(cands) > 1:
        blob = bytes.fromhex(dump)
        narrowed = []
        for name, path, base in cands:
            if not os.path.exists(path):
                continue
            data = open(path, "rb").read()
            fo = dump_at - base
            if 0 <= fo and fo + len(blob) <= len(data) and data[fo:fo+len(blob)] == blob:
                narrowed.append((name, path, base))
        if narrowed:
            cands = narrowed
    return cands

def disasm_window(path, base, center, before=0x40, after=0x60, thumb=True):
    code = open(path, "rb").read()
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB if thumb else CS_MODE_ARM)
    out = []
    off = 0; L = len(code); step = 2 if thumb else 4
    insns = []
    while off < L:
        got = False
        for ins in md.disasm(code[off:], base + off):
            insns.append(ins); off += ins.size; got = True
        if not got:
            off += step
    for ins in insns:
        if center - before <= ins.address <= center + after:
            out.append(ins)
    return out

def main():
    if not os.path.exists(LOG):
        print(f"log not found: {LOG}\nRun the DeSmuME trap (RUN_TRAP.md) first.")
        return
    txt = open(LOG, encoding="utf-8", errors="replace").read()
    print(txt.split("--- top reading PCs")[0])  # echo header (font base etc.)
    rows = re.findall(
        r"PC=0x([0-9A-Fa-f]+)\s+reads=(\d+)\s+example_readaddr=0x([0-9A-Fa-f]+)"
        r"(?:\s+bytes@0x([0-9A-Fa-f]+)=([0-9A-Fa-f]+))?", txt)
    if not rows:
        print("No PC lines parsed. Paste the log or check format.")
        return
    print(f"\n{len(rows)} PC entries. Resolving top candidates...\n")
    for pcs, cnt, ra, dat_at, dump in rows[:6]:
        pc = int(pcs, 16); cnt = int(cnt)
        dat_at_i = int(dat_at, 16) if dat_at else None
        cands = identify(pc, dat_at_i, dump)
        tag = cands[0][0] if len(cands) == 1 else f"{len(cands)} cands"
        print(f"== PC 0x{pc:08x}  reads={cnt}  -> {tag} ==")
        for name, path, base in cands[:1]:
            print(f"   {name} base 0x{base:08x} fileoff 0x{pc-base:x}")
            # r15 in thumb leads by 4; show a bit before
            for ins in disasm_window(path, base, pc):
                mk = " <== r15" if ins.address == pc else (" <~ likely read insn" if ins.address in (pc-4, pc-2) else "")
                print(f"     0x{ins.address:08x}: {ins.bytes.hex():<8} {ins.mnemonic:<7} {ins.op_str}{mk}")
        if len(cands) > 1:
            print(f"   (ambiguous: {[c[0] for c in cands]} - need byte dump to disambiguate)")
        print()

if __name__ == "__main__":
    main()
