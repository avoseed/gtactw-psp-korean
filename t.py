from capstone import *
code = open("arm9_main.bin","rb").read()
print("len", len(code))
md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
n=0
for ins in md.disasm(code, 0x02000000):
    if 0x02000b84 <= ins.address <= 0x02000bd0:
        print("0x%08x %-8s %-7s %s" % (ins.address, ins.bytes.hex(), ins.mnemonic, ins.op_str))
    n+=1
    if n>200000: break
print("total insns iterated:", n)
