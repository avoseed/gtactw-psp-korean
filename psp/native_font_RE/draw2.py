# -*- coding: utf-8 -*-
import io,sys,struct
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
from capstone import *
d=open(r"C:\Users\Shin\Documents\PPSSPP\PSP\SYSTEM\DUMP\ULJM05604_CTW.BIN","rb").read()
OFF=0x1018; VBASE=0x8804040
def v2f(va): return va-VBASE+OFF
md=Cs(CS_ARCH_MIPS,CS_MODE_MIPS32|CS_MODE_LITTLE_ENDIAN)
def dump(va,n=130,label=""):
    print("===== %s %#x ====="%(label,va))
    fo=v2f(va); code=d[fo:fo+n*4]
    for ins in md.disasm(code,va):
        print("  %#010x %-9s %s"%(ins.address,ins.mnemonic,ins.op_str))
        if ins.mnemonic=="jr" and ins.op_str=="$ra": break
dump(0x8a87e64,140,"DRAW func")
