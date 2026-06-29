import sys
from capstone import *
base = 0x02000000
code = open("arm9_main.bin","rb").read()
lo = int(sys.argv[1],16) if len(sys.argv)>1 else 0x02000C80
hi = int(sys.argv[2],16) if len(sys.argv)>2 else 0x02001640
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
md.detail=False
off = lo-base
end = hi-base
# disasm linearly in ARM (4-byte) from lo
buf = code[off:end]
for ins in md.disasm(buf, lo):
    print("0x%08x: %08x  %-7s %s" % (ins.address, int.from_bytes(ins.bytes,'little'), ins.mnemonic, ins.op_str))
