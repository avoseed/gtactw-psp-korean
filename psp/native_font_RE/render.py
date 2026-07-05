# -*- coding: utf-8 -*-
import io,sys,struct
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
from capstone import *
d=open(r"C:\Users\Shin\Documents\PPSSPP\PSP\SYSTEM\DUMP\ULJM05604_CTW.BIN","rb").read()
OFF=0x1018; VBASE=0x8804040
def v2f(va): return va-VBASE+OFF
md=Cs(CS_ARCH_MIPS,CS_MODE_MIPS32|CS_MODE_LITTLE_ENDIAN)
va=0x8a87918; fo=v2f(va)
code=d[fo:fo+180*4]
for ins in md.disasm(code,va):
    print("  %#010x %-9s %s"%(ins.address,ins.mnemonic,ins.op_str))
    if ins.mnemonic=="jr" and ins.op_str=="$ra":
        break
