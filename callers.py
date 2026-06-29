import struct
from capstone import *
base = 0x02000000
code = open("arm9_main.bin","rb").read()
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)

# 1) entry/setup of the 8-row blit: disasm 0x02000C00..0x02000C84
print("=== entry region 0x02000C00..0x02000C84 ===")
lo,hi=0x02000C00,0x02000C84
for ins in md.disasm(code[lo-base:hi-base], lo):
    print("0x%08x: %08x  %-7s %s" % (ins.address, int.from_bytes(ins.bytes,'little'), ins.mnemonic, ins.op_str))

# 2) find BL callers targeting the blit family (0x02000C00..0x020015F4)
TLO,THI = 0x02000C00, 0x020015F4
print("\n=== BL callers into blit family ===")
n=len(code)//4
for i in range(n):
    w = struct.unpack_from("<I", code, i*4)[0]
    cond = w>>28
    if (w>>24)&0xF == 0xB and cond==0xE:  # BL, AL
        imm = w & 0xFFFFFF
        if imm & 0x800000: imm -= 0x1000000
        addr = base + i*4
        tgt = addr + 8 + (imm<<2)
        if TLO <= tgt <= THI:
            print("caller 0x%08x -> 0x%08x" % (addr, tgt))
