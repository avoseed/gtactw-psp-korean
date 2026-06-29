import struct
from capstone import *
base = 0x02000000
code = open("arm9_main.bin","rb").read()
# dump entry of the 8-row routine
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
lo, hi = 0x02000B80, 0x02000C88
for ins in md.disasm(code[lo-base:hi-base], lo):
    print("0x%08x: %08x  %-7s %s" % (ins.address, int.from_bytes(ins.bytes,'little'), ins.mnemonic, ins.op_str))
# read the cmap-base literal: ldr r1,[pc,#-0x7c] at 0x02000CD4 -> literal at 0x02000CD4+8-0x7c
for site, disp in [(0x02000CD4,-0x7c),(0x02000C74,-0x218)]:
    la = site + 8 + disp
    val = struct.unpack_from("<I", code, la-base)[0]
    print("literal @0x%08x (from site 0x%08x) = 0x%08x" % (la, site, val))
